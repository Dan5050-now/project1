"""Four requests from the field (R-79). The third - the desktop edition keeping what was
confirmed when a team plan's hold lapses - is checked in tools/test_r79_desktop.py, which
needs the desktop edition's own server.

  1. The override for all of a person's assignments (R-72) could not be taken back or
     changed: it was written out as a window on every assignment, and nothing said those
     windows were one decision. Now it is KEPT as the one row it is - PersonPeriodWeightAll,
     schema 19 - shown in the Weight overrides section, changed in place or with Edit,
     taken back with the cross; the calculation applies it on top of each assignment's own
     weight.
  2. The project's status beside its name: on Overall in the Project timeline, Resource by
     project and Resource by person, and in the person's Project timeline.
  4. A Must fix can be accepted - and stays Must fix, marked as accepted, so it is still
     noticed until it is put right.

What is checked, with the fault put back where a guard could pass without working:

  * 1. Apply keeps one row, and every assignment in those months has its weight halved;
    one added later is covered too. Edit reopens it - its months, how and why filled in -
    and changes that row, not a second one. A cell changes it in place; switching from
    multiply to set in the cells goes through (both at once is only a warning). The cross
    takes it back and every weight returns. With the override left out of the calculation
    the halved weights are not there - so the check can fail. Two over the same months
    are refused, in the dialog and by V-06; a row that cannot apply is V-42, Must fix on
    Data issues under People. It survives Save, export and reading back, the Python
    reference gives the same figures, the results file and the month's derivation say
    where the weight came from, and a schema-18 file still opens.
  * 2. Every project row of the four places carries its status, as written on its row,
    in the colour of its kind; a project with no status carries none. With the status
    taken off, the mark goes - so the check reads the data.
  * 4. A Must fix offers Accept; accepted it is still listed and counted under Must fix,
    saying it is accepted and still to be fixed, and Undo takes it back. A May keep
    accepted still leaves the open count, as before. With an accepted must-fix treated as
    closed, it would leave the count - so the check can fail.

    python tools/test_r79.py
"""

import pathlib
import sys
import tempfile

from openpyxl import load_workbook
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import prap_io  # noqa: E402

APP = (ROOT / "app" / "PRAP.html").as_uri()
CHROME = "/opt/pw-browsers/chromium-1194/chrome-linux/chrome"
FIX = ROOT / "templates" / "PRAP_SourceData_Dummy_10x10_v1.19.xlsx"
OLD = ROOT / "templates" / "PRAP_SourceData_Dummy_10x10_v1.17.xlsx"   # schema 18
TMP = pathlib.Path(tempfile.mkdtemp(prefix="prap_r79_"))

fails = []


def check(ok, label, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'} {label}{'   ' + detail if detail else ''}")
    if not ok:
        fails.append(label)


def load(pg, path=FIX):
    pg.goto(APP)
    pg.wait_for_timeout(300)
    pg.set_input_files("#picker", str(path))
    pg.wait_for_function("() => typeof S !== 'undefined' && S.model && S.model.raw && S.calc",
                         timeout=30000)
    pg.wait_for_timeout(1200)
    # Expand to all projects: since R-81 the person tab lists the overrides in view, and the
    # months used here (2027) must be in view whatever day this runs on.
    pg.click("#fAll")
    pg.wait_for_timeout(600)


ROWS = """() => S.model.raw.PersonPeriodWeightAll.map(w => [w.person_id, ymd(w.period_start),
    ymd(w.period_end), w.multiply_by ?? null, w.set_to ?? null, w.reason ?? null])"""
WINS = """() => S.model.raw.PersonPeriodWeight.map(w => [w.assignment_id, ymd(w.period_start),
    ymd(w.period_end), w.weight_override]).sort()"""
# The weight of each of PSN-009's assignments in one month, from the calculation itself.
WEIGHTS = """k => Object.fromEntries(S.calc.lines.filter(l => l.person_id === 'PSN-009'
    && l.month === k).map(l => [l.assignment_id, l.person_weight]))"""
OWN = """() => Object.fromEntries(S.model.raw.Assignment.filter(a => a.person_id === 'PSN-009')
    .map(a => [a.assignment_id, a.person_weight]))"""
MAR27 = 2027 * 12 + 2          # March 2027, as the calculation keys a month


def open_dialog(pg, sel="#t-pers [data-act='ppwall']"):
    pg.click(sel)
    pg.wait_for_timeout(400)


def cell(pg, col, nth=0):
    return pg.locator(f"#t-pers td[data-sheet='PersonPeriodWeightAll'][data-col='{col}']").nth(nth)


def type_cell(pg, col, text, nth=0):
    td = cell(pg, col, nth)
    td.click()
    pg.keyboard.press("Control+A")
    if text:
        pg.keyboard.type(text)
    else:
        pg.keyboard.press("Delete")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(700)


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, headless=True)
    ctx = b.new_context(viewport={"width": 1500, "height": 950}, accept_downloads=True)
    pg = ctx.new_page()
    pg.set_default_timeout(25000)
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("dialog", lambda d: d.accept())

    # ================================================================== 1
    print("\n1. the override for all of a person's assignments, kept as one row")
    load(pg)
    pg.evaluate("() => { S.selPers = 'PSN-009'; renderAll(); showTab('t-pers'); }")
    pg.wait_for_timeout(700)
    own = pg.evaluate(OWN)
    wins0 = pg.evaluate(WINS)
    open_dialog(pg)
    pg.fill("#pwFrom", "2027-03")
    pg.fill("#pwTo", "2027-08")
    pg.fill("#pwWhy", "Part-time")
    pg.wait_for_timeout(300)
    pg.click("#pwYes")
    pg.wait_for_timeout(900)
    check(pg.evaluate(ROWS) == [["PSN-009", "2027-03-01", "2027-08-31", 0.5, None, "Part-time"]]
          and pg.evaluate(WINS) == wins0,
          "APPLY KEEPS ONE ROW — who, which months, how and why — and writes no window",
          str(pg.evaluate(ROWS)))
    w = pg.evaluate(WEIGHTS, MAR27)
    halved = {a: v for a, v in w.items() if abs(v - own[a] * 0.5) < 1e-12}
    check(len(w) == 6 and halved == w,
          "the calculation halves the weight of every assignment the person has in those months",
          f"{len(halved)}/{len(w)} halved")
    after = pg.evaluate(WEIGHTS, 2027 * 12 + 9)          # October 2027: outside
    check(after and all(abs(v - own[a]) < 1e-12 for a, v in after.items()),
          "and outside them every weight is its own")
    shown = pg.evaluate("""() => { const t = document.querySelector("#t-pers [data-panel='pers-ppw'] table.pwall");
        return t && {rows: t.querySelectorAll('tbody tr').length,
          cov: t.querySelector('.pwcov') && t.querySelector('.pwcov').textContent,
          tip: t.querySelector('.pwcov') && t.querySelector('.pwcov').dataset.tip,
          edit: !!t.querySelector("[data-act='ppwalledit']"), del: !!t.querySelector("[data-del='PersonPeriodWeightAll']")}; }""")
    check(shown and shown["rows"] == 1 and shown["cov"] == "6 assignments" and shown["edit"]
          and shown["del"] and shown["tip"].count("→") >= 6,
          "IT STAYS IN THE SECTION — one line, what it covers (each assignment's weight before "
          "and after on the pointer), Edit and the cross", str({k: v for k, v in (shown or {}).items() if k != "tip"}))

    # ---- the override left out of the calculation: the halving is gone ----------------
    fault = pg.evaluate("""k => { const m = S.model, keep = m.ppwAll; m.ppwAll = {};
        const C = calculate(m); m.ppwAll = keep;
        return Object.fromEntries(C.lines.filter(l => l.person_id === 'PSN-009' && l.month === k)
          .map(l => [l.assignment_id, l.person_weight])); }""", MAR27)
    check(all(abs(v - own[a]) < 1e-12 for a, v in fault.items()) and fault != w,
          "   (with the override left out of the calculation the weights are their own again — "
          "so the check above can fail)")

    # ---- an assignment added later is covered too ------------------------------------
    pg.evaluate("""() => { const r = newRow('Assignment', {assignment_id: 'ASG-990', person_id: 'PSN-009',
          project_id: 'PRJ-001', role_name: S.model.raw.Assignment.find(a => a.project_id === 'PRJ-001').role_name,
          assign_start_date: new Date('2027-01-01T00:00:00Z'), assign_end_date: new Date('2027-12-31T00:00:00Z'),
          person_weight: 0.4, estimation_type: 'automatic'}); delete r.__new; rebuild(true); renderAll(); }""")
    pg.wait_for_timeout(500)
    w = pg.evaluate(WEIGHTS, MAR27)
    check(abs(w.get("ASG-990", 0) - 0.2) < 1e-12,
          "AN ASSIGNMENT ADDED LATER, in those months, is covered too — 0.40 halved",
          str(w.get("ASG-990")))
    pg.evaluate("""() => { const A = S.model.raw.Assignment; A.splice(A.findIndex(a => a.assignment_id === 'ASG-990'), 1);
        rebuild(true); renderAll(); }""")
    pg.wait_for_timeout(500)

    # ---- Edit: the dialog on the row, changing that row ------------------------------
    open_dialog(pg, "#t-pers [data-act='ppwalledit']")
    pre = pg.evaluate("""() => ({from: el('pwFrom').value, to: el('pwTo').value, by: el('pwScale').value,
        set: el('pwSet').value, why: el('pwWhy').value, mode: document.querySelector("input[name='pwMode']:checked").value,
        yes: el('pwYes').textContent, title: el('pwTitle').textContent})""")
    check(pre["from"] == "2027-03" and pre["to"] == "2027-08" and pre["by"] == "0.5"
          and pre["mode"] == "scale" and pre["why"] == "Part-time" and pre["yes"].startswith("Change")
          and pre["title"].startswith("Change"),
          "EDIT REOPENS IT — its months, how and why already filled in", str(pre))
    pg.fill("#pwTo", "2027-10")
    pg.fill("#pwScale", "0.8")
    pg.wait_for_timeout(300)
    pg.click("#pwYes")
    pg.wait_for_timeout(900)
    check(pg.evaluate(ROWS) == [["PSN-009", "2027-03-01", "2027-10-31", 0.8, None, "Part-time"]],
          "and Change alters THAT row — no second one", str(pg.evaluate(ROWS)))
    log = pg.evaluate("() => S.pending.filter(x => x.sheet === 'PersonPeriodWeightAll').map(x => x.col)")
    check("period_end" in log and "multiply_by" in log,
          "each change is in the list of unsaved changes, column by column", ", ".join(log))
    w = pg.evaluate(WEIGHTS, MAR27)
    check(w and all(abs(v - own[a] * 0.8) < 1e-12 for a, v in w.items()),
          "the weights follow — × 0.8 now")
    pg.evaluate("saveEdits()")
    pg.wait_for_timeout(1200)
    check(pg.evaluate("S.pending.length") == 0 and len(pg.evaluate(ROWS)) == 1, "Save keeps it")

    # ---- in its cells: a figure, then multiply -> set ---------------------------------
    type_cell(pg, "multiply_by", "0.25")
    w = pg.evaluate(WEIGHTS, MAR27)
    check(w and all(abs(v - own[a] * 0.25) < 1e-12 for a, v in w.items()),
          "A CELL CHANGES IT IN PLACE — 0.25, and every weight follows")
    type_cell(pg, "set_to", "0.3")
    v42 = pg.evaluate("() => S.model.findings.filter(f => f.rule === 'V-42').map(f => f.sev)")
    w = pg.evaluate(WEIGHTS, MAR27)
    check(v42 == ["warning"] and w and all(abs(v - 0.3) < 1e-12 for v in w.values()),
          "typing set_to while multiply_by is there goes through — both at once is a warning "
          "(V-42), and set_to is used", str(v42))
    type_cell(pg, "multiply_by", "")
    check(pg.evaluate(ROWS)[0][3:5] == [None, 0.3]
          and not pg.evaluate("() => S.model.findings.filter(f => f.rule === 'V-42').length"),
          "and clearing multiply_by finishes the switch — set to 0.30, nothing to report")
    type_cell(pg, "set_to", "-1")
    check(pg.evaluate(ROWS)[0][4] == 0.3,
          "a weight below 0 is refused at the cell (V-42 must)", str(pg.evaluate(ROWS)[0]))

    # ---- the cross takes it back --------------------------------------------------------
    pg.click("#t-pers [data-del='PersonPeriodWeightAll']")
    pg.wait_for_timeout(800)
    w = pg.evaluate(WEIGHTS, MAR27)
    check(pg.evaluate(ROWS) == [] and w and all(abs(v - own[a]) < 1e-12 for a, v in w.items())
          and pg.evaluate(WINS) == wins0,
          "THE CROSS TAKES IT BACK — every assignment returns to its own weight, and no window "
          "was ever touched")
    pg.evaluate("saveEdits()")
    pg.wait_for_timeout(1000)
    check(pg.evaluate(ROWS) == [] and pg.evaluate("S.pending.length") == 0,
          "and Save keeps it taken back")

    # ---- two over the same months -------------------------------------------------------
    open_dialog(pg)
    pg.fill("#pwFrom", "2027-03")
    pg.fill("#pwTo", "2027-08")
    pg.fill("#pwScale", "0.5")
    pg.wait_for_timeout(200)
    pg.click("#pwYes")
    pg.wait_for_timeout(800)
    open_dialog(pg)
    pg.fill("#pwFrom", "2027-07")
    pg.fill("#pwTo", "2027-12")
    pg.fill("#pwSet", "0.1")
    pg.wait_for_timeout(300)
    st = pg.evaluate("() => ({dis: el('pwYes').disabled, say: el('pwBody').textContent})")
    check(st["dis"] and "already has one" in st["say"],
          "A SECOND OVERRIDE OVER THE SAME MONTHS IS NOT OFFERED — and the one already there is named",
          st["say"].strip()[:90])
    pg.fill("#pwFrom", "2027-09")
    pg.wait_for_timeout(300)
    check(not pg.evaluate("el('pwYes').disabled"), "the months after it are")
    pg.click("#pwYes")
    pg.wait_for_timeout(800)
    open_dialog(pg, "#t-pers [data-act='ppwalledit']")
    pg.fill("#pwScale", "0.6")
    pg.wait_for_timeout(300)
    check(not pg.evaluate("el('pwYes').disabled"), "a row edited does not clash with itself")
    pg.click("#pwNo")
    pg.wait_for_timeout(300)
    v06 = pg.evaluate("""() => { const r = newRow('PersonPeriodWeightAll', {person_id: 'PSN-009',
          period_start: new Date('2027-05-01T00:00:00Z'), period_end: new Date('2027-06-30T00:00:00Z'),
          multiply_by: 0.9}); delete r.__new;
        const n = rebuild().findings.filter(f => f.rule === 'V-06' && f.sheet === 'PersonPeriodWeightAll').length;
        S.model.raw.PersonPeriodWeightAll.splice(S.model.raw.PersonPeriodWeightAll.indexOf(r), 1);
        rebuild(true); return n; }""")
    check(v06 == 1, "   (and one arriving in a file is V-06, as two windows of one assignment are)")
    pg.evaluate("saveEdits()")
    pg.wait_for_timeout(1000)

    # ---- V-42: a row that cannot apply --------------------------------------------------
    pg.evaluate("""() => {
        const add = o => { const r = newRow('PersonPeriodWeightAll', o); delete r.__new; };
        add({person_id: 'PSN-009', period_start: new Date('2028-01-01T00:00:00Z'), period_end: new Date('2028-02-29T00:00:00Z')});
        add({person_id: 'PSN-999', period_start: new Date('2028-05-01T00:00:00Z'), period_end: new Date('2028-06-30T00:00:00Z'), multiply_by: 0.5});
        rebuild(true); renderAll(); }""")
    pg.wait_for_timeout(600)
    v42 = pg.evaluate("""() => issues().filter(i => i.rule === 'V-42').map(i => [i.lv, i.cat, i.rec.person.join(',')])""")
    check(sorted(v42) == [["must", "pers", ""], ["must", "pers", "PSN-009"]],
          "A ROW THAT CANNOT APPLY IS V-42 — no figure, or nobody it names — Must fix, under People",
          str(v42))
    na = pg.evaluate("""() => [...document.querySelectorAll("#t-pers table.pwall tbody tr")].map(tr => tr.textContent)""")
    check(any("not applied" in t for t in na), "and the section says it is not applied")
    pg.evaluate("""() => { const R = S.model.raw.PersonPeriodWeightAll;
        for (const w of R.filter(w => w.person_id === 'PSN-999' || ymd(w.period_start) === '2028-01-01'))
          R.splice(R.indexOf(w), 1);
        rebuild(true); renderAll(); }""")
    pg.wait_for_timeout(700)

    # ---- the month's derivation and the results file say where the weight came from -----
    pg.evaluate("() => { S.selAsg = 'ASG-010'; renderAll(); showTab('t-pers'); }")
    pg.wait_for_timeout(700)
    term = pg.evaluate("""() => { const L = S.calc.lines.find(l => l.assignment_id === 'ASG-010' && l.month === %d);
        return L ? weightTerm(L) : null; }""" % MAR27)
    check(term and "weight for all assignments" in term and "× 0.50" in term,
          "THE MONTH'S DERIVATION NAMES IT — the weight it started from, × 0.50", str(term))
    with pg.expect_download() as dl:
        pg.evaluate("exportResults()")
    res = TMP / "results.xlsx"
    dl.value.save_as(res)
    wb = load_workbook(res, read_only=True)
    ws = wb["Detail"] if "Detail" in wb.sheetnames else wb[wb.sheetnames[0]]
    rows = list(ws.iter_rows(values_only=True))
    hdr = next(r for r in rows if r and "person_weight_from" in r)
    i_from, i_asg, i_m = hdr.index("person_weight_from"), hdr.index("assignment_id"), hdr.index("month_iso")
    named = [r[i_from] for r in rows if r and r[i_asg] == "ASG-010" and r[i_m] == "2027-03"]
    check(named and "PersonPeriodWeightAll" in str(named[0]) and "x 0.5" in str(named[0]),
          "and so does the results file, on the detail row", str(named[:1]))

    # ---- export, read back, Python ----------------------------------------------------
    with pg.expect_download() as dl:
        pg.evaluate("exportWorkbook()")
    out = TMP / "plan.xlsx"
    dl.value.save_as(out)
    wb = load_workbook(out)
    sheet = [list(r) for r in wb["PersonPeriodWeightAll"].iter_rows(values_only=True)]
    schema = [r[1] for r in wb["Config"].iter_rows(values_only=True) if r[0] == "schema_version"]
    check(sheet[0] == ["person_id", "period_start", "period_end", "multiply_by", "set_to", "reason"]
          and len(sheet) == 3 and str(schema[0]) == str(pg.evaluate("SCHEMA_EXPECTED"))
          and wb.sheetnames.index("PersonPeriodWeightAll") == wb.sheetnames.index("PersonPeriodWeight") + 1,
          "EXPORTED as its own sheet, beside PersonPeriodWeight, in a workbook of the current "
          "schema (19 when it was added)",
          f"{len(sheet) - 1} rows")
    app_pm = pg.evaluate("() => Object.fromEntries([...S.calc.persMonth])")
    load(pg, out)
    check(len(pg.evaluate(ROWS)) == 2
          and pg.evaluate("() => Object.fromEntries([...S.calc.persMonth])") == app_pm,
          "READ BACK — the same rows, and every person-month the same")
    M = prap_io.Model(prap_io.read_xlsx(out))
    C = prap_io.calculate(M)
    ref = {f"{sid}|{k}": v for (sid, k), v in C["pers_month"].items()}
    bad = [k for k in set(ref) | set(app_pm) if abs(ref.get(k, 0) - app_pm.get(k, 0)) > 1e-6]
    check(not bad and len(M.ppw_all.get("PSN-009", [])) == 2,
          "THE PYTHON REFERENCE GIVES THE SAME FIGURES — every person-month", f"{len(ref)} compared")
    js_find = sorted(pg.evaluate("S.model.findings.map(f => f.sev + '|' + f.rule)"))
    py_find = sorted(f"{f['sev']}|{f['rule']}" for f in M.findings)
    check(js_find == py_find, "and the same findings", f"{len(py_find)}")
    bad_rows = TMP / "bad.prap.json"
    prap_io.write_json(prap_io.read_xlsx(out), bad_rows)
    import json
    doc = json.loads(bad_rows.read_text())
    doc["sheets"]["PersonPeriodWeightAll"] += [
        {"person_id": "PSN-009", "period_start": "2028-01-01", "period_end": "2028-02-29",
         "multiply_by": 0.5, "set_to": 0.2, "reason": None},
        {"person_id": "PSN-999", "period_start": "2028-05-01", "period_end": "2028-06-30",
         "multiply_by": 0.5, "set_to": None, "reason": None},
        {"person_id": "PSN-009", "period_start": "2027-05-01", "period_end": "2027-04-30",
         "multiply_by": 0.5, "set_to": None, "reason": None}]
    bad_rows.write_text(json.dumps(doc))
    M2 = prap_io.Model(prap_io.read_json(bad_rows))
    load(pg, bad_rows)
    js2 = sorted(f for f in pg.evaluate("S.model.findings.map(f => f.sev + '|' + f.rule)")
                 if f.endswith(("V-42", "V-05", "V-06")))
    py2 = sorted(f"{f['sev']}|{f['rule']}" for f in M2.findings
                 if f["rule"] in ("V-42", "V-05", "V-06"))
    check(js2 == py2 and "warning|V-42" in js2 and "error|V-42" in js2 and "error|V-05" in js2,
          "the reference reports the same V-42, V-05 and V-06 on rows that cannot apply", ", ".join(js2))

    # ---- a schema-18 file ------------------------------------------------------------------
    load(pg, OLD)
    st = pg.evaluate("""() => ({v09: S.model.findings.filter(f => f.rule === 'V-09').map(f => f.sev + ': ' + f.msg),
        hdr: S.headers.PersonPeriodWeightAll})""")
    check(any(m.startswith("information: This workbook has no PersonPeriodWeightAll sheet")
              and "overrides for all of a person" in m for m in st["v09"])
          and st["hdr"] == ["person_id", "period_start", "period_end", "multiply_by", "set_to", "reason"],
          "A SCHEMA-18 FILE STILL OPENS — saying it has no such overrides, and ready to take one")
    pg.evaluate("() => { S.selPers = 'PSN-009'; renderAll(); showTab('t-pers'); }")
    pg.wait_for_timeout(600)
    open_dialog(pg)
    pg.fill("#pwFrom", "2027-03")
    pg.fill("#pwTo", "2027-08")
    pg.wait_for_timeout(200)
    pg.click("#pwYes")
    pg.wait_for_timeout(800)
    pg.evaluate("saveEdits()")
    pg.wait_for_timeout(900)
    with pg.expect_download() as dl:
        pg.evaluate("exportWorkbook()")
    out2 = TMP / "old_plus.xlsx"
    dl.value.save_as(out2)
    rows = [list(r) for r in load_workbook(out2)["PersonPeriodWeightAll"].iter_rows(values_only=True)]
    check(len(rows) == 2 and rows[1][0] == "PSN-009", "and exporting it writes the new sheet")

    # ================================================================== 2
    print("\n2. the project's status beside its name")
    load(pg)
    STATUS = "() => Object.fromEntries(Object.values(S.model.projects).map(p => [p.project_id, p.status ?? null]))"
    status = pg.evaluate(STATUS)
    KIND = {"Planned": "pl", "Active": "ac", "On hold": "oh", "Completed": "co"}
    tl = pg.evaluate("""() => [...document.querySelectorAll("#t-overall [data-panel='timeline'] text.rowlab")]
        .map(t => { const s = t.querySelector('tspan.pstx');
          return [t.firstChild.textContent, s && s.textContent, s && s.className.baseVal]; })""")
    names = pg.evaluate("() => Object.fromEntries(Object.values(S.model.projects).map(p => [p.project_name, p.project_id]))")
    ok = tl and all(s == status[names[n]] and c == f"pstx {KIND[s]}" for n, s, c in tl if n in names)
    check(ok and len(tl) == len(status),
          "OVERALL — PROJECT TIMELINE: every project's row says its status, in its kind's colour",
          f"{len(tl)} rows")
    rp = pg.evaluate("""() => [...document.querySelectorAll("#t-overall [data-panel='table-proj'] tr.parent")]
        .map(tr => [tr.dataset.k.slice(2), (tr.querySelector('.pst') || {}).textContent ?? null])""")
    check(rp and all(s == status[pid] for pid, s in rp),
          "OVERALL — RESOURCE BY PROJECT: every project row", f"{len(rp)} rows")
    pg.evaluate("""() => { for (const tr of document.querySelectorAll("#t-overall [data-panel='table-pers'] tr.parent"))
        if (tr.getAttribute('aria-expanded') !== 'true') tr.click(); }""")
    pg.wait_for_timeout(600)
    rpe = pg.evaluate("""() => [...document.querySelectorAll("#t-overall [data-panel='table-pers'] .pst")]
        .map(s => [s.closest('tr').querySelector('[data-card=project]') && s.closest('tr').querySelector('[data-card=project]').dataset.cid, s.textContent])""")
    check(rpe and all(pid and s == status[pid] for pid, s in rpe),
          "OVERALL — RESOURCE BY PERSON: every project under a person", f"{len(rpe)} rows")
    pg.evaluate("() => { S.selPers = 'PSN-009'; renderAll(); showTab('t-pers'); }")
    pg.wait_for_timeout(700)
    ptl = pg.evaluate("""() => [...document.querySelectorAll("#t-pers [data-panel='pers-timeline'] text.rowlab")]
        .map(t => [t.firstChild.textContent, (t.querySelector('tspan.pstx') || {}).textContent ?? null])""")
    check(ptl and all(s == status[names[n]] for n, s in ptl if n in names),
          "SOURCE DATA (PERSON) — PROJECT TIMELINE: every project the person is on", f"{len(ptl)} rows")
    pid = next(iter(status))
    pg.evaluate("""pid => { S.model.raw.Project.find(p => p.project_id === pid).status = null;
        rebuild(true); renderAll(); showTab('t-overall'); }""", pid)
    pg.wait_for_timeout(700)
    gone = pg.evaluate("""pid => { const tr = document.querySelector(`#t-overall [data-panel='table-proj'] tr.parent[data-k='p-${pid}']`);
        return tr ? !tr.querySelector('.pst') : null; }""", pid)
    check(gone is True, "a project with no status carries none — the mark reads the data, so "
          "the checks above can fail")

    # ================================================================== 4
    print("\n4. a Must fix accepted is still a Must fix")
    load(pg)
    pg.evaluate("""() => { const r = newRow('PersonPeriodWeightAll', {person_id: 'PSN-999',
        period_start: new Date('2028-05-01T00:00:00Z'), period_end: new Date('2028-06-30T00:00:00Z'),
        multiply_by: 0.5}); delete r.__new; rebuild(true); renderAll(); showTab('t-issues'); }""")
    pg.wait_for_timeout(900)
    must0 = pg.evaluate("() => +el('bmMust').textContent")
    it = pg.evaluate("() => { const i = issues().find(x => x.rule === 'V-42'); return i && {id: i.id, lv: i.lv}; }")
    btn = pg.locator(f"#t-issues [data-iss-acc='{it['id']}']")
    check(it["lv"] == "must" and btn.count() == 1, "A MUST FIX OFFERS ACCEPT")
    btn.click()
    pg.wait_for_timeout(700)
    st = pg.evaluate("""id => { const i = issues().find(x => x.id === id); const tr = document.querySelector(`#t-issues tr[data-iss='${id}']`);
        return {lv: i.lv, acc: !!i.acc, open: issueOpen(i), row: !!tr, mark: tr && (tr.querySelector('.iacc') || {}).textContent,
          undo: !!(tr && tr.querySelector('[data-iss-unacc]')), must: +el('bmMust').textContent}; }""", it["id"])
    check(st["lv"] == "must" and st["acc"] and st["open"] and st["row"] and st["must"] == must0,
          "ACCEPTED, IT IS STILL LISTED AND COUNTED UNDER MUST FIX", f"must {st['must']} (was {must0})")
    check(st["mark"] and "Accepted" in st["mark"] and "still to be fixed" in st["mark"] and st["undo"],
          "saying it is accepted and still to be fixed — and Undo takes it back", str(st["mark"]))
    fault = pg.evaluate("""() => issues().filter(i => !i.acc && i.lv === 'must').length""")
    check(fault == must0 - 1,
          "   (an accepted must-fix treated as closed would leave the count — so the check can fail)")
    pg.locator(f"#t-issues [data-iss-unacc='{it['id']}']").click()
    pg.wait_for_timeout(600)
    check(not pg.evaluate("id => !!issues().find(x => x.id === id).acc", it["id"]), "Undo")
    # A role with no factor is V-03 - conditional, so May keep.
    pg.evaluate("""() => { const r = newRow('Assignment', {assignment_id: 'ASG-991', person_id: 'PSN-009',
          project_id: 'PRJ-001', role_name: 'A role with no factor', person_weight: 0.2,
          estimation_type: 'automatic'}); delete r.__new; rebuild(true); renderAll(); showTab('t-issues'); }""")
    pg.wait_for_timeout(800)
    keep = pg.evaluate("() => { const i = issues().find(x => x.lv === 'keep' && x.rule === 'V-03'); return i && i.id; }")
    n0 = pg.evaluate("() => +el('bmKeep').textContent")
    pg.locator(f"#t-issues [data-iss-acc='{keep}']").click()
    pg.wait_for_timeout(600)
    check(keep and n0 >= 1 and pg.evaluate("() => +el('bmKeep').textContent") == n0 - 1,
          "a May keep accepted still leaves the open count, as before", f"{n0} -> {n0 - 1}")

    check(not errors, "no uncaught errors in the page", "; ".join(errors[:2]))
    b.close()

print()
print("FAILURES: " + (", ".join(fails) if fails else "none"))
sys.exit(1 if fails else 0)
