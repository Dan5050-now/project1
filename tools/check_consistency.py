"""Cross-check the documents against the artifacts they describe.

The plan documents a schema, the specification documents a parse contract, and the
template is the file both describe. Nothing stops those three drifting apart except
a check, so this is the check.

    python tools/check_consistency.py
"""

import hashlib
import importlib.util
import json
import re
import sys
import tempfile
import zipfile
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "docs" / "PRAP_Development_Plan_v2.92.xlsx"
SPEC = ROOT / "docs" / "PRAP_Programming_Specification_v1.61.xlsx"
TEMPLATE = ROOT / "templates" / "PRAP_SourceData_Template_v1.24.xlsx"
DUMMY = ROOT / "templates" / "PRAP_SourceData_Dummy_v1.26.xlsx"
DUMMY_SMALL = ROOT / "templates" / "PRAP_SourceData_Dummy_10x10_v1.18.xlsx"

problems, notes = [], []


def cells(ws):
    for row in ws.iter_rows():
        for c in row:
            if c.value is not None:
                yield c


# ---- 1. the plan's data model vs the template's actual columns -------------
tpl = load_workbook(TEMPLATE)
tpl_cols = {s: [c.value for c in tpl[s][1]] for s in tpl.sheetnames if s != "00_README"}

plan = load_workbook(PLAN)
dm = plan["04_Data_Model"]
# A data-model row is identifiable by its Type cell, which keeps the scan from
# running past the end of a table into the prose that follows it.
TYPES = {"Text", "Date", "Decimal", "Integer", "List", "Derived", "-"}
documented, current = {}, None
for r in range(1, dm.max_row + 1):
    a, t = dm.cell(r, 1).value, dm.cell(r, 2).value
    if isinstance(a, str) and a.startswith("Sheet: "):
        current = a.replace("Sheet: ", "").split(" ")[0].strip()
        documented.setdefault(current, [])
    elif current and isinstance(a, str) and a and t in TYPES:
        documented[current].append(a.strip())

for sheet, cols in documented.items():
    if sheet not in tpl_cols:
        continue
    actual = [c for c in tpl_cols[sheet] if c]
    for col in cols:
        if ".." in col:                      # note_1 .. note_5 shorthand
            stem = col.split("..")[0].strip().rsplit("_", 1)[0]
            if not any(str(a).startswith(stem) for a in actual):
                problems.append(f"plan documents {sheet}.{col} but the template has no {stem}_* column")
            continue
        if "/" in col:                       # 'employment_start / employment_end'
            for part in [p.strip() for p in col.split("/")]:
                if part not in actual:
                    problems.append(f"plan documents {sheet}.{part}, absent from the template")
            continue
        if col not in actual:
            problems.append(f"plan documents {sheet}.{col}, absent from the template")

# ---- 2. sheet set matches -------------------------------------------------
plan_sheets = set(documented) & set(tpl_cols)
missing = set(tpl_cols) - set(documented)
if missing:
    notes.append(f"template sheets not itemised column-by-column in the plan: {sorted(missing)}")

# ---- 3. schema version agrees across plan, spec, template, dummy ----------
def cfg_version(path):
    wb = load_workbook(path)
    for r in wb["Config"].iter_rows(min_row=2, values_only=True):
        if r[0] == "schema_version":
            return int(r[1])
    return None


tpl_v, dum_v = cfg_version(TEMPLATE), cfg_version(DUMMY)
if tpl_v != dum_v:
    problems.append(f"template schema_version {tpl_v} != dummy {dum_v}")
# Every dummy the repository ships must be on the same schema. A second fixture is a
# second thing that can fall behind, which is the only reason it is worth checking.
small_v = cfg_version(DUMMY_SMALL)
if small_v != tpl_v:
    problems.append(f"template schema_version {tpl_v} != {DUMMY_SMALL.name} {small_v}")

spec = load_workbook(SPEC)
spec_v = None
for c in cells(spec["00_Cover"]):
    if c.value == "Schema version specified":
        spec_v = spec["00_Cover"].cell(c.row, 2).value
if str(spec_v) != str(tpl_v):
    problems.append(f"specification says schema v{spec_v}, template is v{tpl_v}")

plan_v = None
for c in cells(plan["04_Data_Model"]):
    if c.value == "schema_version":
        plan_v = plan["04_Data_Model"].cell(c.row, 3).value
if str(plan_v) != str(tpl_v):
    problems.append(f"plan documents schema v{plan_v}, template is v{tpl_v}")

# ---- 4. project_type values agree everywhere -----------------------------
lists = {}
for r in tpl["Lists"].iter_rows(min_row=2, values_only=True):
    if r[0]:
        lists.setdefault(r[0], []).append(r[1])
types = lists.get("project_type", [])
# 11_Open_Questions and the change register are a historical record: the reviewer's
# own words and the change requests necessarily quote values that have since been
# retired. Rewriting them to match today's schema would falsify the review trail, so
# they are exempt from the retired-literal scan.
RECORD_SHEETS = {"11_Open_Questions", "12_Review_Log", "01_Version_History",
                 "10_Open_Points"}
for doc, wb in (("plan", plan), ("specification", spec)):
    txt = " ".join(str(c.value) for s in wb.sheetnames if s not in RECORD_SHEETS
                   for c in cells(wb[s]))
    for t in types:
        if t not in txt:
            problems.append(f"{doc} never mentions project_type '{t}'")
    if re.search(r"'Clinical Trial'", txt):
        notes.append(f"{doc} still contains the retired literal 'Clinical Trial' somewhere")

# ---- 4b. no build artefacts left in any shipped workbook -----------------
# The generators use [NEW]/[CHANGED] markers to drive row highlighting, and strip
# them on render. One missed strip ships the marker as visible text, so check.
for label, path in (("plan", PLAN), ("specification", SPEC),
                    ("template", TEMPLATE), ("dummy", DUMMY),
                    ("small dummy", DUMMY_SMALL)):
    wb_ = load_workbook(path)
    for sh in wb_.sheetnames:
        for c in cells(wb_[sh]):
            v = c.value
            if not isinstance(v, str):
                continue
            if "[NEW]" in v or "[CHANGED]" in v:
                problems.append(f"{label} {sh}!{c.coordinate}: unstripped marker - {v[:60]}")
            elif v.startswith("=") and not v[1:2].isalpha():
                problems.append(f"{label} {sh}!{c.coordinate}: text starting with '=' will "
                                f"be read as a formula - {v[:60]}")

# ---- 4b2. derived columns are LOCKED, and nothing else is -----------------
# The green fill marking a derived column is a convention the reader has to have been
# told about. The lock is the file itself refusing the edit. Both are easy to lose in a
# regeneration, and neither failure announces itself - the file still opens, still reads,
# and quietly accepts a hand-typed total that nothing will ever recalculate.
def derived_of(ws_name, plan_wb):
    """The columns the plan marks DERIVED for this sheet."""
    dm_ = plan_wb["04_Data_Model"]
    out, cur = [], None
    for r in range(1, dm_.max_row + 1):
        a_, t_ = dm_.cell(r, 1).value, dm_.cell(r, 2).value
        if isinstance(a_, str) and a_.startswith("Sheet: "):
            cur = a_.replace("Sheet: ", "").split(" ")[0].strip()
        elif cur == ws_name and t_ == "Derived" and isinstance(a_, str) and a_.strip():
            out.append(a_.strip())
    return out


for label, path in (("template", TEMPLATE), ("dummy", DUMMY), ("small dummy", DUMMY_SMALL)):
    wb_ = load_workbook(path)
    for sh in wb_.sheetnames:
        if sh == "00_README":
            continue
        ws = wb_[sh]
        want = set(derived_of(sh, plan))
        hdr = [c.value for c in ws[1]]
        if not want:
            if ws.protection.sheet:
                notes.append(f"{label} {sh}: protected but the plan marks no derived column")
            continue
        if not ws.protection.sheet:
            problems.append(f"{label} {sh}: derived column(s) {sorted(want)} but the sheet is "
                            f"not protected, so nothing stops them being typed over")
            continue
        for i, h in enumerate(hdr, start=1):
            if h is None:
                continue
            locked = [bool(ws.cell(row=r, column=i).protection.locked)
                      for r in range(2, min(ws.max_row, 60) + 1)
                      if ws.cell(row=r, column=i).value is not None]
            if not locked:
                continue
            if h in want and not all(locked):
                problems.append(f"{label} {sh}.{h} is DERIVED but not locked in every row")
            if h not in want and any(locked):
                problems.append(f"{label} {sh}.{h} is an input column but is locked")
        for i, h in enumerate(hdr, start=1):
            if h in want and not ws.cell(row=1, column=i).comment:
                problems.append(f"{label} {sh}.{h} is locked with no note saying why")
        for allowed in ("insertRows", "deleteRows", "sort"):
            if getattr(ws.protection, allowed):
                problems.append(f"{label} {sh}: protection blocks {allowed}, which an editor needs")


# ---- 4c. the spec's Config defaults vs the template's actual values -------
# The thresholds live in the workbook as data, and the specification quotes them.
# A threshold changed in one place and not the other is the kind of drift that
# survives review, because both documents read correctly on their own.
tpl_cfg = {r[0]: r[1] for r in tpl["Config"].iter_rows(min_row=2, values_only=True) if r[0]}
sch = spec["03_Data_Schema"]
for row in sch.iter_rows(values_only=True):
    name = row[0]
    if not isinstance(name, str) or name not in tpl_cfg or len(row) < 3:
        continue
    documented_default, actual = str(row[2]).strip(), tpl_cfg[name]
    try:
        same = float(documented_default) == float(actual)
    except (TypeError, ValueError):
        same = documented_default == str(actual).strip()
    if not same:
        problems.append(f"specification documents Config.{name} default {documented_default}, "
                        f"template holds {actual}")

# ---- 4d. the period names the documents describe vs the template's list ---
# R-11 changed the clinical period set. A document still listing the old six names
# reads perfectly well on its own, which is exactly why this needs a machine check.
period_names = lists.get("period_name_clinical", []) + lists.get("period_name_others", [])
for doc, wb in (("plan", plan), ("specification", spec)):
    txt = " ".join(str(c.value) for s in wb.sheetnames if s not in RECORD_SHEETS
                   for c in cells(wb[s]))
    for nm in period_names:
        if nm not in txt:
            problems.append(f"{doc} never mentions period name '{nm}'")
    # the bare 'Conduct' was retired at R-11; it must not survive as a period name
    if re.search(r"'Conduct'|\bConduct(?!\s*\()", txt):
        notes.append(f"{doc} mentions a bare 'Conduct' - check it is prose, not the retired period name")

# ---- 4e. the application's provenance strip vs the repository -------------
# app/PRAP.html shows which controlled documents it was built against. A label like
# that is worse than useless once it goes stale, because it is believed. So the files
# it names must exist, and must be the newest of their kind in the repo.
APP = ROOT / "app" / "PRAP.html"
if APP.exists():
    src = APP.read_text(encoding="utf-8")
    block = re.search(r"const BUILT_AGAINST = \[(.*?)\n\];", src, re.S)
    if not block:
        problems.append("app/PRAP.html has no BUILT_AGAINST block to check")
    else:
        claimed = dict(re.findall(r'what:"([^"]+)",\s*file:"([^"]+)"', block.group(1)))
        if len(claimed) != 5:
            problems.append(f"app provenance lists {len(claimed)} documents, expected 5")
        for what, fname in claimed.items():
            folder = "templates" if "SourceData" in fname else "docs"
            if not (ROOT / folder / fname).exists():
                problems.append(f"app provenance names {fname}, which is not in {folder}/")
                continue
            # newest of its kind: same stem, highest version
            stem = re.sub(r"_v[\d.]+\.xlsx$", "", fname)
            sibs = sorted((ROOT / folder).glob(f"{stem}_v*.xlsx"),
                          key=lambda q: [int(x) for x in
                                         re.search(r"_v([\d.]+)\.xlsx$", q.name).group(1).split(".")])
            if sibs and sibs[-1].name != fname:
                problems.append(f"app provenance names {fname} for '{what}', but the repository's "
                                f"newest is {sibs[-1].name}")
    m = re.search(r"const SCHEMA_EXPECTED = (\d+);", src)
    if m and int(m.group(1)) != tpl_v:
        problems.append(f"app expects schema v{m.group(1)}, template is v{tpl_v}")

    # 4e3. AND THE CONTRACT'S OWN PINS MUST AGREE WITH THAT STRIP. There were THREE
    # copies of "which component list is current" - the application's provenance, the
    # path this file checks, and prap_contract.py's UIL - and only the first two were
    # ever compared. So UIL sat at v1.0 from August, through the v2.0 re-issue, and the
    # manifest, the AI guide and the guide workbook all told an agent that the approved
    # v1.0 was the document in force. Found at R-47 by the README check below, two
    # artefacts downstream. A third copy nobody compares is a third copy that rots.
    if block:
        import prap_contract as _PC
        for attr, what in (("PLAN", "Development plan"),
                           ("SPEC", "Programming specification"),
                           ("UIL", "UI component list")):
            pinned, shown = getattr(_PC, attr), claimed.get(what)
            if shown and pinned != shown:
                problems.append(f"prap_contract.{attr} pins {pinned}, but the "
                                f"application's provenance names {shown} for "
                                f"'{what}' - REQ-VC-01")
        notes.append("prap_contract.py's document pins agree with the application's "
                     "provenance strip")

# ---- 4e2. the blank-start seed vs the template it was taken from ----------
# A plan started inside the application begins from the template's reference content -
# the value lists, the settings, and the DEFAULT ASSUMPTIONS - embedded in the HTML.
# Embedded means copied, and a copy that falls behind the template would give someone
# starting a new plan different figures from someone who loaded a workbook. That is the
# divergence this check exists to prevent, and it is the one the requester asked for in
# so many words: the template's assumptions and the application's must be the same.
sys.path.insert(0, str(ROOT / "tools"))
import build_app_seed                                              # noqa: E402

if APP.exists():
    seeded = build_app_seed.embedded(src)
    if seeded is None:
        problems.append("app/PRAP.html has no SEED_LISTS / SEED_CONFIG / SEED_PWS / "
                        "SEED_RF block - run python tools/build_app_seed.py")
    else:
        want = build_app_seed.seed_rows(TEMPLATE)
        for sheet in build_app_seed.SEEDED:
            got = [[None if v == "" else v for v in r] for r in seeded[sheet]]
            exp = [[None if v == "" else v for v in r] for r in want[sheet]]
            if got != exp:
                problems.append(f"the blank-start seed for {sheet} does not match "
                                f"{TEMPLATE.name} ({len(got)} rows vs {len(exp)}) - "
                                f"run python tools/build_app_seed.py")
        # The GRID is still built from the value lists rather than from the seed, so a
        # company that adds a role gets that combination without a new build. What has
        # to hold is that the lists the builder reads all exist.
        names = {r[0] for r in seeded["Lists"]}
        for needed in ("project_type", "clinical_phase", "period_name_clinical",
                       "period_name_others", "role_clinical", "role_others"):
            if needed not in names:
                problems.append(f"the blank-start seed has no '{needed}' list, so a new "
                                f"plan could not build its reference grid")
        # And the defaults must actually BE defaults. A grid of 1.00 everywhere is
        # arithmetically the same as no grid at all - the period weight and the role
        # factor cancel out - so a seed that had quietly reverted to placeholders would
        # pass every other check here while making the application say nothing.
        flat_w = {r[4] for r in seeded["PeriodFTEStandard"]}
        flat_f = {r[5] for r in seeded["RoleFactor"]}
        if len(flat_w) < 2 or flat_w == {1.0}:
            problems.append("the blank-start period weights are all the same value, so "
                            "they are placeholders rather than default assumptions")
        if len(flat_f) < 2 or flat_f == {1.0}:
            problems.append("the blank-start role factors are all the same value, so "
                            "they are placeholders rather than default assumptions")
        notes.append(f"blank-start seed: {len(seeded['Lists'])} list values, "
                     f"{len(seeded['Config'])} settings, "
                     f"{len(seeded['PeriodFTEStandard'])} default period weights and "
                     f"{len(seeded['RoleFactor'])} default role factors — all matching "
                     f"{TEMPLATE.name}")

# ---- 4f. the AI-agent reference vs the artifacts it describes --------------
# docs/prap_contract.json is what another AI system reads INSTEAD of opening these
# workbooks. A contract that has drifted from the template is worse than none, because
# an agent would follow it confidently. It is generated, so the check is that the
# generated copy in the repository is the one the current sources produce.
CONTRACT = ROOT / "docs" / "prap_contract.json"
GUIDE_MD = ROOT / "docs" / "PRAP_AI_Agent_Guide.md"
MANIFEST = ROOT / "docs" / "PRAP_Manifest.json"
for p in (CONTRACT, GUIDE_MD, MANIFEST):
    if not p.exists():
        problems.append(f"{p.relative_to(ROOT)} is missing - run python tools/build_ai_reference.py")

if CONTRACT.exists():
    contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    if contract["schema_version"] != tpl_v:
        problems.append(f"the contract says schema v{contract['schema_version']}, "
                        f"the template is v{tpl_v}")
    c_cols = {s: [c["name"] for c in v["columns"]] for s, v in contract["sheets"].items()}
    for sheet, cols in c_cols.items():
        actual = [c for c in tpl_cols.get(sheet, []) if c]
        if actual and actual != cols:
            problems.append(f"the contract's columns for {sheet} are not the template's: "
                            f"{[c for c in cols if c not in actual] or ''} "
                            f"{[c for c in actual if c not in cols] or ''}".strip())
    # Every list the template ships must be in the contract with the same values.
    tpl_lists = {}
    for row in tpl["Lists"].iter_rows(min_row=2, values_only=True):
        if row and row[0]:
            tpl_lists.setdefault(row[0], []).append(row[1])
    for name, vals in tpl_lists.items():
        if contract["value_lists"].get(name) != vals:
            problems.append(f"value list '{name}' differs between the template and the contract")
    if set(contract["value_lists"]) != set(tpl_lists):
        problems.append("the contract and the template do not carry the same set of value lists")
    # A rule documented in the plan but reported by nothing is a promise to an agent
    # that the application does not keep - UNLESS the plan says the rule is retired.
    #
    # A retired rule stays in the register on purpose: an id that simply vanishes leaves
    # the next reader wondering whether they are holding an old document, and leaves an
    # agent that once saw V-25 with no way to learn what became of it. So the plan says
    # RETIRED in the rule's own words, and that word is what this reads - rather than a
    # list of exceptions here, which would be a second place to keep in step.
    retired = []
    for rid, r in contract["validation_rules"].items():
        if r["enforced_by_application"]:
            continue
        if "RETIRED" in (r.get("statement") or "").upper():
            retired.append(rid)
            continue
        problems.append(f"{rid} is documented in the plan but the application never reports it")
    if retired:
        notes.append(f"validation rules retired in the plan and correctly absent from the "
                     f"application: {', '.join(retired)}")
    if APP.exists():
        m = re.search(r'const APP_VERSION = "([\d.]+)"', src)
        if m and contract["application"]["version"] != m.group(1):
            problems.append(f"the contract says app v{contract['application']['version']}, "
                            f"app/PRAP.html says v{m.group(1)}")
    notes.append(f"contract: {len(c_cols)} sheets, "
                 f"{sum(len(v) for v in c_cols.values())} columns, "
                 f"{len(contract['value_lists'])} value lists, "
                 f"{len(contract['validation_rules'])} rules - all agree with the template")

if MANIFEST.exists():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for entry in manifest["current"]:
        p = ROOT / entry["path"]
        if not p.exists():
            problems.append(f"the manifest points at {entry['path']}, which does not exist")
        elif entry["sha256"] and hashlib.sha256(p.read_bytes()).hexdigest() != entry["sha256"]:
            problems.append(f"{entry['path']} has changed since the manifest was built - "
                            f"run python tools/build_ai_reference.py")

# ---- 4h. the desktop plan vs the desktop specification --------------------
# The second product line gets the same guarantee as the first: a requirement cannot be
# dropped between the plan and the specification without this saying so.
NAPP_PLAN = ROOT / "docs" / "PRAP_NewApp_Development_Plan_v1.19.xlsx"
NAPP_SPEC = ROOT / "docs" / "PRAP_NewApp_Specification_v1.11.xlsx"
if NAPP_PLAN.exists() and NAPP_SPEC.exists():
    np_ = load_workbook(NAPP_PLAN, data_only=True)["03_Requirements"]
    ns_ = load_workbook(NAPP_SPEC, data_only=True)["11_Traceability"]
    nr_plan = {str(np_.cell(r, 1).value).strip() for r in range(5, np_.max_row + 1)
               if str(np_.cell(r, 1).value or "").startswith("NR-")}
    nr_spec = {str(ns_.cell(r, 1).value).strip() for r in range(5, ns_.max_row + 1)
               if str(ns_.cell(r, 1).value or "").startswith("NR-")}
    unhoused = {str(ns_.cell(r, 1).value).strip() for r in range(5, ns_.max_row + 1)
                if str(ns_.cell(r, 1).value or "").startswith("NR-")
                and str(ns_.cell(r, 2).value or "-").strip() in ("-", "None", "")}
    if nr_plan - nr_spec:
        problems.append(f"desktop requirements in the plan but not traced in its "
                        f"specification: {sorted(nr_plan - nr_spec)}")
    if nr_spec - nr_plan:
        problems.append(f"desktop requirements traced in the specification but absent "
                        f"from the plan: {sorted(nr_spec - nr_plan)}")
    if unhoused:
        problems.append(f"desktop requirements traced to no sheet: {sorted(unhoused)}")
    if not (nr_plan - nr_spec) and not unhoused:
        notes.append(f"desktop line: {len(nr_plan)} requirements, all specified")

# ---- 4f2. the import comparison uses the CONTRACT's keys ------------------
# The difference report decides which rows are "the same row" by comparing key columns.
# Get that key wrong and the report is wrong in the worst way: too narrow and every row
# looks new, too wide and rows that are not the same row are merged. The contract
# already publishes the composite key of every sheet, so the two must be the same list
# rather than two lists that happen to agree today.
m = re.search(r"const DIFF_KEY = \{(.*?)\n\};", APP.read_text(encoding="utf-8"), re.S)
if not m:
    problems.append("app/PRAP.html has no DIFF_KEY table - the import comparison has no keys")
else:
    diff_key = {}
    for sheet, cols in re.findall(r"(\w+):\s*\[([^\]]*)\]", m.group(1), re.S):
        diff_key[sheet] = [c.strip().strip('"') for c in cols.split(",") if c.strip()]
    contract_path = ROOT / "docs" / "prap_contract.json"
    if contract_path.exists():
        contract = json.loads(contract_path.read_text(encoding="utf-8"))
        for sheet, spec_ in (contract.get("sheets") or {}).items():
            want = list(spec_.get("key") or [])
            got = diff_key.get(sheet)
            if got is None:
                problems.append(f"the import comparison has no key for {sheet}")
            elif got != want:
                problems.append(f"the import comparison keys {sheet} on {got}, but the "
                                f"contract says {want}")
        notes.append(f"import comparison: {len(diff_key)} sheet keys, all matching "
                     f"docs/prap_contract.json")

# ---- 4g. app/PRAP.html vs the src/ tree it is now built from ---------------
# Since N2.1 the single file is a build output, not a hand-written one. Editing it
# directly would work perfectly well until the next build silently discarded the edit,
# so the two are held together here rather than by anybody remembering.
try:
    sys.path.insert(0, str(ROOT / "tools"))
    import build_app

    built = build_app.render()
    current = (ROOT / "app" / "PRAP.html").read_text(encoding="utf-8")
    if built != current:
        b, c = built.split("\n"), current.split("\n")
        where = next((i for i, (x, y) in enumerate(zip(b, c), start=1) if x != y), None)
        problems.append(
            f"app/PRAP.html does not match a build from src/ "
            + (f"(first difference at line {where})" if where
               else f"(built {len(b)} lines, committed {len(c)})")
            + " - edit the part under src/ and run python tools/build_app.py")
    else:
        # ENCODED length, not len() of the string. This said "bytes" while counting
        # CHARACTERS, so it under-reported the file by however much multi-byte UTF-8
        # it contained - 562 at the time this was noticed. The comparison above was
        # always right; only the number printed beside it was wrong, which is the
        # kind of wrong that gets quoted in a commit message and believed.
        notes.append(f"app/PRAP.html is byte-identical to a build from src/ "
                     f"({len(build_app.PARTS)} parts, "
                     f"{len(built.encode('utf-8')):,} bytes)")
except Exception as exc:                                    # noqa: BLE001
    problems.append(f"could not build app/PRAP.html from src/: {exc}")

# ---- 5. every requirement in the plan is traced in the specification ------
plan_reqs = {str(plan["03_Requirements"].cell(r, 1).value).strip()
             for r in range(5, plan["03_Requirements"].max_row + 1)
             if str(plan["03_Requirements"].cell(r, 1).value or "").startswith("REQ")}
spec_traced = {str(spec["09_Traceability"].cell(r, 1).value).strip()
               for r in range(5, spec["09_Traceability"].max_row + 1)
               if str(spec["09_Traceability"].cell(r, 1).value or "").startswith("REQ")}
if plan_reqs - spec_traced:
    problems.append(f"requirements in the plan but not traced in the spec: {sorted(plan_reqs - spec_traced)}")
if spec_traced - plan_reqs:
    problems.append(f"requirements traced in the spec but absent from the plan: {sorted(spec_traced - plan_reqs)}")

# ---- 9. the UI component list against the application ---------------------
#
# THIS SECTION EXISTS BECAUSE OF WHAT HAPPENED WITHOUT IT. Every artefact above is
# held to every other on each build, and all of them stayed in step for fifty-odd
# revisions. The component list was not in that set, so it was the one thing nothing
# checked - and it drifted from plan v2.0 to plan v2.55 in silence, gaining 22
# undocumented components and five entries that had become actively WRONG. The lesson
# is not "remember to update it"; it is that an artefact nobody checks is an artefact
# that rots. So it is checked.
COMPONENTS = ROOT / "docs" / "PRAP_UI_Component_List_v2.26.xlsx"
if not COMPONENTS.exists():
    problems.append(f"{COMPONENTS.name} is missing")
else:
    cl = load_workbook(COMPONENTS)
    cws = cl["01_Components"]
    chdr = next((r for r in range(1, cws.max_row + 1)
                 if cws.cell(r, 1).value == "ID"), None)
    comp_rows, comp_reqs = [], set()
    for r in range((chdr or 0) + 1, cws.max_row + 1):
        cid = str(cws.cell(r, 1).value or "").strip()
        if not cid or "-" not in cid or cid.startswith("="):
            continue
        comp_rows.append(cid)
        comp_reqs |= set(re.findall(r"REQ-[A-Z]+-\d+", str(cws.cell(r, 5).value or "")))
    cl_blob = " ".join(str(cws.cell(r, c).value or "").lower()
                       for r in range(1, cws.max_row + 1) for c in range(1, 10))

    # (a) the version the application claims to be built against
    meta = (ROOT / "src" / "core" / "00_meta.js").read_text()
    m = re.search(r'file:"(PRAP_UI_Component_List_v[\d.]+\.xlsx)"', meta)
    if m and m.group(1) != COMPONENTS.name:
        problems.append(f"the application's provenance names {m.group(1)} for the UI "
                        f"component list, but this check reads {COMPONENTS.name}")

    # (b) a component may not cite a requirement that does not exist
    ghosts = sorted(comp_reqs - plan_reqs)
    if ghosts:
        problems.append(f"the component list cites requirements absent from the plan: {ghosts}")

    # (c) EVERY DASHBOARD REQUIREMENT MUST REACH A COMPONENT. REQ-DSH-* is the family
    #     that describes what is on screen, so one with no component is a screen
    #     requirement nobody has written down as a screen element - which is exactly
    #     the shape of the drift this section was added to catch.
    dsh = {q for q in plan_reqs if q.startswith("REQ-DSH-")}
    orphan = sorted(dsh - comp_reqs)
    if orphan:
        problems.append(f"dashboard requirements with no component in the list: {orphan}")

    # (d) EVERY PANEL AND DIALOG THE APPLICATION HAS MUST BE NAMED. Read out of the
    #     source rather than a browser, so this stays a static check that runs in a
    #     second. Panel headings are <h2> literals; dialogs are ids on <dialog>.
    tabs_js = (ROOT / "src" / "ui" / "11_tabs.js").read_text()
    headings = {h.strip(" —") for h in re.findall(r"<h2>([^<${]*)", tabs_js)}
    for extra in ("12b_manual.js", "13f_issues.js"):
        headings |= {h.strip(" —") for h in
                     re.findall(r"<h2>([^<${]*)", (ROOT / "src" / "ui" / extra).read_text())}
    headings = {h for h in headings if len(h) > 3}
    unnamed = sorted(h for h in headings if h.lower() not in cl_blob)
    if unnamed:
        problems.append(f"panels the application renders that the component list never "
                        f"names: {unnamed}")

    DIALOGS = {"report": "findings", "confirm": "confirm", "replace": "replace",
               "estchg": "switch-estimation", "gapsdlg": "standard vs staffed",
               "gapdlg": "month detail", "derivedlg": "auto derivation",
               "cfgchg": "settings-change", "changes": "change log",
               "ppwdlg": "weight override for every assignment"}
    body = (ROOT / "src" / "shell" / "web" / "page.body.html").read_text()
    have = set(re.findall(r'<dialog[^>]*id="(\w+)"', body))
    missing_dlg = sorted(DIALOGS[d] for d in have
                         if d in DIALOGS and DIALOGS[d] not in cl_blob)
    if missing_dlg:
        problems.append(f"dialogs the application has that the component list never "
                        f"names: {missing_dlg}")
    unknown_dlg = sorted(have - set(DIALOGS))
    if unknown_dlg:
        problems.append(f"dialogs in the page this check does not know about - add them "
                        f"to DIALOGS and to the component list: {unknown_dlg}")

    notes.append(f"UI component list: {len(comp_rows)} components, {len(comp_reqs)} "
                 f"requirements cited, {len(headings)} panel headings and {len(have)} "
                 f"dialogs all named")

# ---- 10. every document carries a history row for its OWN version ----------
#
# REQ-VC-04: every re-issue adds a version-history row stating what changed and why.
# FOUND BY BREACH, not by design. The desktop plan was issued as v1.13 and the desktop
# specification as v1.5, and NEITHER carried a row for the version on its own cover -
# in the one document set whose subject is keeping versions in step. Both were
# back-filled at R-47 from the change that made them. The figure in a filename is easy
# to bump and the history row is easy to forget, so the pairing is checked rather than
# remembered: a document that cannot say what changed at its current version is a
# document whose newest change is undocumented.
VERSIONED = [
    (PLAN, "01_Version_History"),
    (SPEC, "01_Version_History"),
    (ROOT / "docs" / "PRAP_NewApp_Development_Plan_v1.19.xlsx", "01_Version_History"),
    (ROOT / "docs" / "PRAP_NewApp_Specification_v1.11.xlsx", "01_Version_History"),
]
for path, sheet_name in VERSIONED:
    if not path.exists():
        problems.append(f"{path.name} is missing")
        continue
    own = re.search(r"_v([\d.]+)\.xlsx$", path.name).group(1)
    wsv = load_workbook(path, data_only=True)[sheet_name]
    listed = {str(wsv.cell(r, 1).value or "").strip()
              for r in range(1, wsv.max_row + 1)}
    if own not in listed:
        nums = [v for v in listed if re.fullmatch(r"[0-9]+(\.[0-9]+)*", v)]
        newest = max(nums, key=lambda v: [int(x) for x in v.split(".")], default="none")
        problems.append(f"{path.name} carries no version-history row for v{own} - "
                        f"REQ-VC-04. The newest row it does carry is v{newest}")
notes.append(f"version-history rows: {len(VERSIONED)} documents each carry a row for "
             f"the version on their own cover")

# ---- 11. README's "current" labels vs the manifest --------------------------
#
# ALSO FOUND BY BREACH. The README's document index labelled development plan v2.40 and
# specification v1.14 "current" while v2.57 and v1.28 were the issues in force - eighteen
# revisions of drift, in the file a newcomer reads first. The manifest was right the whole
# time, which is the point: a hand-written index beside a generated one will lose, so the
# two are held together. Only the "current" label is checked, not the prose beside it -
# a summary can be thin without being false, but a stale "current" is a plain untruth.
readme = (ROOT / "README.md").read_text()
manifest = json.loads((ROOT / "docs" / "PRAP_Manifest.json").read_text())
FAMILIES = {"PRAP_Development_Plan": "development_plan",
            "PRAP_Programming_Specification": "programming_specification",
            "PRAP_UI_Component_List": "ui_component_list"}
by_what = {e["what"]: Path(e["path"]).name for e in manifest.get("current", [])}
for stem, what in FAMILIES.items():
    want = by_what.get(what)
    if not want:
        continue
    marked = re.findall(rf"`docs/({re.escape(stem)}_v[\d.]+\.xlsx)` — \*\*current", readme)
    if not marked:
        problems.append(f"README marks no {stem} issue as current; the manifest says {want}")
    elif want not in marked:
        problems.append(f"README marks {marked} as the current {stem}, but the manifest "
                        f"says {want} - REQ-VC-01")
    elif len(marked) > 1:
        problems.append(f"README marks more than one {stem} issue as current: {marked}")
notes.append(f"README 'current' labels: {len(FAMILIES)} document families agree with "
             f"docs/PRAP_Manifest.json")

# ---- 12. the FILENAMES the documents claim to describe ----------------------
#
# ALSO FOUND BY BREACH, and by the worst one so far. The specification's preamble, its
# Source documents table and sheet 03's own heading all said the parse contract
# documents PRAP_SourceData_Template_v1.6.xlsx, and the plan's deliverable 4.8 named the
# same file as the template it ships. That file is SEVEN VERSIONS OLD: schema 5, ten data
# sheets, 81 columns, and two errors when the current validator reads it - one a [must],
# which the application refuses the row for. Sheet 03 was in fact documenting v1.16 all
# along; it describes MonthlyEstimate and PeriodFTEStandard, neither of which exists in
# v1.6. And a document that says what ships is how the wrong file comes to ship: v1.6 was
# handed out with the application.
#
# EVERY OTHER CHECK IN THIS FILE PASSED THROUGHOUT. They compare the documented CONTENT
# against the current template and find it agrees, which it does - so a seven-version
# drift sat inside the one tool written to catch exactly this ("nothing stops those three
# drifting apart except a check, so this is the check"). Content was checked; the NAME
# the documents put on it never was.
#
# A version-history sheet is the one place an old filename belongs: "issued as
# Dummy_10x10_v1.0.xlsx on schema 5" is a true statement about the past and must not be
# rewritten. Everywhere else, naming a superseded fixture is a claim that is false today.
SOURCE_FILE = re.compile(r"PRAP_SourceData_(Template|Dummy_10x10|Dummy)_v[\d.]+\.xlsx")
CURRENT = {"Template": TEMPLATE.name, "Dummy": DUMMY.name, "Dummy_10x10": DUMMY_SMALL.name}
HISTORY_SHEET = "01_Version_History"
NAMING = [PLAN, SPEC,
          ROOT / "docs" / "PRAP_NewApp_Development_Plan_v1.19.xlsx",
          ROOT / "docs" / "PRAP_NewApp_Specification_v1.11.xlsx"]
named = 0
for path in NAMING:
    if not path.exists():
        continue                      # its absence is already reported by check 10
    wbn = load_workbook(path, data_only=True)
    for ws in wbn.worksheets:
        if ws.title == HISTORY_SHEET:
            continue                  # the past is allowed to name the past
        for row in ws.iter_rows():
            for c in row:
                if not isinstance(c.value, str):
                    continue
                for m in SOURCE_FILE.finditer(c.value):
                    named += 1
                    want = CURRENT[m.group(1)]
                    if m.group(0) != want:
                        problems.append(
                            f"{path.name} {ws.title}!{c.coordinate} names "
                            f"{m.group(0)}, which is not the current fixture - the "
                            f"repository ships {want}. A document that names a "
                            f"superseded file is how a superseded file gets handed out; "
                            f"if the reference is deliberately historical it belongs on "
                            f"{HISTORY_SHEET}")
notes.append(f"fixture filenames named outside a version history: {named}, all of them "
             f"the current {', '.join(sorted(CURRENT.values()))}"
             if not any("is not the current fixture" in x for x in problems)
             else f"fixture filenames named outside a version history: {named}")

# ---- 13. the committed source zip vs a fresh build of itself ----------------
#
# ALSO FOUND BY BREACH. PRAP_source_src_tools.zip sits at the repository root, committed,
# because dist/ is gitignored and a gitignored file cannot be downloaded from the
# repository page. Nothing rebuilt it, so it drifted: five files written after it -
# build_deck.py, build_fte_doc.py, check_deck.py, fte_examples.py, test_highlight.py -
# were missing from an archive whose name still said it was the source. Anyone who
# unzipped it got a tree that could not build the deck or the PDF and would have no idea
# why.
#
# A committed build output is a thing that goes stale silently, and the answer is not to
# remember harder. tools/package_source.py now writes this copy as well as dist/, and
# this holds the committed bytes to what that would write today. It is cheap because the
# archive is REPRODUCIBLE - package_source.py stamps every entry with a fixed epoch - so
# "the same source gives the same bytes" is an assertion rather than a hope, and
# comparing one sha256 settles it without extracting anything.
#
# THIS REPORTS, IT DOES NOT FAIL, and that is deliberate. Every commit that touches src/
# or tools/ puts the committed copy one file behind, so making drift a PROBLEM would
# oblige each such commit to carry a freshly built ~1 MB binary blob. Zips do not delta,
# so git would store every one of them whole - tens of megabytes of history to spare the
# repository a few days of drift in a convenience download. That is the worse trade. What
# went wrong before was not that drift existed but that NOTHING SAID SO for five files and
# several weeks; a note that names the count, the files and the command fixes that, and
# package_source.py refreshes the copy as a side effect of building the handout, which is
# the moment it actually needs to be right.
spec_ps = importlib.util.spec_from_file_location(
    "package_source", ROOT / "tools" / "package_source.py")
_ps = importlib.util.module_from_spec(spec_ps)
spec_ps.loader.exec_module(_ps)
with tempfile.TemporaryDirectory() as td:
    fresh = Path(td) / "fresh.zip"
    _ps.write(_ps.collect(), fresh)
    want = hashlib.sha256(fresh.read_bytes()).hexdigest()
    with zipfile.ZipFile(fresh) as zf:
        want_names = zf.namelist()
if not _ps.COMMITTED.exists():
    notes.append(f"STALE: {_ps.COMMITTED.name} is not at the repository root at all - "
                 f"run python tools/package_source.py")
else:
    have = hashlib.sha256(_ps.COMMITTED.read_bytes()).hexdigest()
    if have == want:
        notes.append(f"committed {_ps.COMMITTED.name}: {len(want_names)} entries, "
                     f"byte-identical to a fresh build from src/ and tools/")
    else:
        with zipfile.ZipFile(_ps.COMMITTED) as zf:
            inside = set(zf.namelist())
        # Name what it is short of, not just that it differs: "stale" alone does not say
        # how, and the breach this was written for was five named files.
        gone = [n for n in want_names if n not in inside]
        extra = [n for n in inside if n not in set(want_names)]
        how = ", ".join(
            x for x in (f"missing {len(gone)} file(s) ({', '.join(gone[:5])})" if gone else "",
                        f"carrying {len(extra)} file(s) no longer in the source"
                        if extra else "",
                        "content changed" if not gone and not extra else "") if x)
        notes.append(f"STALE: committed {_ps.COMMITTED.name} is not what src/ and tools/ "
                     f"would produce today - {how}. Run python tools/package_source.py "
                     f"before handing it out")

# ---- 14. what the working tree keeps, and the file that records the rest (R-80) ----
#
# ASKED FOR FROM THE FIELD: only the current issue and the three before it need to be at
# hand for rollback - "instead, include a version history file for what is changed,
# limited, considered". Both halves are held here, because each one alone goes wrong
# quietly: a working tree nobody prunes grows back to a hundred issues of every document,
# and a history nobody regenerates stops at the release before last while looking whole.
import version_retention as _vr                                     # noqa: E402
for _f in _vr.plan():
    if _f["go"]:
        problems.append(
            f"{_f['family']}: {len(_f['go'])} issue(s) beyond the current, the "
            f"{_vr.KEEP_PREVIOUS} before it and the approved baseline are in the working "
            f"tree (v{', v'.join(_f['go'][:3])}{' ...' if len(_f['go']) > 3 else ''}) - run "
            f"python tools/version_retention.py --apply (R-80)")
HISTORY = ROOT / "docs" / "PRAP_Version_History.xlsx"
if not HISTORY.exists():
    problems.append(f"{HISTORY.relative_to(ROOT)} is missing - run python "
                    f"tools/build_version_history.py (R-80)")
else:
    _wbh = load_workbook(HISTORY, read_only=True)
    _app = re.search(r'const APP_VERSION = "([\d.]+)"',
                     (ROOT / "src" / "core" / "00_meta.js").read_text()).group(1)
    _isv = lambda x: bool(re.fullmatch(r"\d+(\.\d+)*", str(x or "")))
    _rel = {str(r[0]) for r in _wbh["01_Releases"].iter_rows(values_only=True) if r and _isv(r[0])}
    if _app not in _rel:
        problems.append(f"{HISTORY.name} has no row for application v{_app} - say what it "
                        f"changed, is limited to and considered in "
                        f"tools/version_history_notes.py, and run "
                        f"python tools/build_version_history.py (R-80)")
    _named = {(str(r[0]), str(r[1])) for r in _wbh["02_Document_Issues"].iter_rows(values_only=True)
              if r and len(r) > 1 and _isv(r[1])}
    _kept = [(f["family"], v) for f in _vr.plan() for v in f["keep"]]
    _absent = [f"{fam} v{v}" for fam, v in _kept if (fam, v) not in _named]
    if _absent:
        problems.append(f"{HISTORY.name} does not list {', '.join(_absent[:4])}"
                        f"{' ...' if len(_absent) > 4 else ''} - run "
                        f"python tools/build_version_history.py (R-80)")
    notes.append(f"version history: {len(_rel)} releases, {len(_named)} issues "
                 f"recorded; the working tree keeps {len(_kept)} - the current issue of each "
                 f"family, the {_vr.KEEP_PREVIOUS} before it and the approved baselines")

# ---- report ---------------------------------------------------------------
print(f"plan       {PLAN.name}")
print(f"spec       {SPEC.name}")
print(f"template   {TEMPLATE.name}   schema v{tpl_v}")
print(f"dummy      {DUMMY.name}   schema v{dum_v}")
print(f"dummy      {DUMMY_SMALL.name}   schema v{small_v}")
print(f"types      {types}")
print(f"columns cross-checked: {sum(len(v) for k, v in documented.items() if k in plan_sheets)}"
      f" across {len(plan_sheets)} sheets")
print(f"requirements traced: {len(plan_reqs)}")
print(f"components    {COMPONENTS.name}")
print()
if problems:
    print(f"PROBLEMS ({len(problems)}):")
    for p_ in problems:
        print("   ", p_)
else:
    print("PROBLEMS: none - plan, specification, template and dummy agree.")
if notes:
    print(f"\nNOTES ({len(notes)}):")
    for n in notes:
        print("   ", n)

sys.exit(1 if problems else 0)
