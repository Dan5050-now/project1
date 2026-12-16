"""The Data issues rules, judged on what was entered - and each one checked for sense (R-87).

Asked for from the field:
  1. 'In the Data issues tab, the check for overlapping periods should be made on the
     period dates entered, not on the periods assumed to overlap.'
  2. 'For all check rules found in the Data issues tab, check that they make sense and
     are plausible.'

What was wrong, and is checked here, on the 10x10 example with one project per case:

  * A project WITH entered periods was still judged by the periods its milestones would
    derive: two DB locks typed in the wrong order were a Must-fix error ('the period
    derivation reads these in order') - refused at the cell - although the figures read
    the entered dates. Now a warning there; an error only where the periods ARE derived.
  * A project with NO period rows had its worked-out periods reported as an overlap to
    fix (V-06, Must fix) - in rows nobody typed. Now a warning about the milestones.
  * Entered periods: a real overlap is still V-06; a period ending before it starts is
    V-05 by name and no longer read as an overlap or a gap; a period with a date missing
    is said (it covered no month, silently); period_seq given twice is a warning (since
    R-83 it only orders a table).
  * Override windows - per assignment and for all assignments - are compared with the
    window reaching furthest so far: one inside a long window, after a short one, was
    missed.
  * V-07 checks the assignment's start as well as its end, and the person's employment
    window; V-05 checks employment dates; V-10 the fourth set-up value (DM_conduct); V-11
    every list-typed column of a project; V-39 no longer calls a period colour 'never
    drawn' when a project has a period of that name.
  * The Python reference raises exactly the same rules at the same severities.
  * Data issues offers 'derive the periods' only where none are entered.

    python tools/test_r87.py
"""

import json
import pathlib
from datetime import date, timedelta
import sys
import tempfile
from collections import Counter

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import prap_io  # noqa: E402

APP = (ROOT / "app" / "PRAP.html").as_uri()
FIX = ROOT / "templates" / "PRAP_SourceData_Dummy_10x10_v1.19.xlsx"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="prap_r87_"))
fails = []


def check(ok, label, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'} {label}{'   ' + detail if detail else ''}")
    if not ok:
        fails.append(label)


BASE = TMP / "base.prap.json"
prap_io.write_json(prap_io.read_xlsx(FIX), BASE)
doc = json.loads(BASE.read_text())
sh = doc["sheets"]


def rows(sheet, **match):
    return [r for r in sh[sheet] if all(r.get(k) == v for k, v in match.items())]


def ms(pid, name):
    return rows("Milestone", project_id=pid, milestone_name=name)[0]


def per(pid):
    return sorted(rows("ProjectPeriod", project_id=pid), key=lambda r: r["period_seq"])


# P1 entered periods, the two DB locks in the wrong order
a, b = ms("PRJ-001", "interim DB lock"), ms("PRJ-001", "final DB lock")
a["milestone_date"], b["milestone_date"] = b["milestone_date"], a["milestone_date"]
# P2 the same, with no period rows: its periods are worked out from the milestones
a, b = ms("PRJ-002", "interim DB lock"), ms("PRJ-002", "final DB lock")
a["milestone_date"], b["milestone_date"] = b["milestone_date"], a["milestone_date"]
sh["ProjectPeriod"] = [r for r in sh["ProjectPeriod"] if r["project_id"] != "PRJ-002"]
# P3 a real overlap between entered periods: the third starts ten days early
p3 = per("PRJ-003")
p3[2]["period_start"] = (date.fromisoformat(p3[2]["period_start"]) - timedelta(days=10)).isoformat()
# P4 the first period ends before it starts
p4 = per("PRJ-004")
p4[0]["period_start"], p4[0]["period_end"] = p4[0]["period_end"], p4[0]["period_start"]
# P5 a period with no end date
p5 = per("PRJ-005")
p5[-1]["period_end"] = None
# P6 period_seq given twice
p6 = per("PRJ-006")
p6[3]["period_seq"] = p6[2]["period_seq"]
# P7 a period of its own, 'Pilot', which a colour row names; and one for a name nobody has
p7 = per("PRJ-007")
p7[0]["period_name"] = "Pilot"
sh["PeriodHighlight"] += [{"period_name": "Pilot", "period_highlight": "Highlight (Teal)", "note_1": None},
                          {"period_name": "Nowhere", "period_highlight": "Highlight (Red)", "note_1": None}]
# P8 the fourth set-up value missing, and a system the list does not have
p8 = rows("Project", project_id="PRJ-008")[0]
p8["DM_conduct"] = None
p8["EDC_system"] = "Oracle InForm"
# Override windows: a long one, a short one inside its start, another inside it later
aid = sh["Assignment"][0]["assignment_id"]
sh["PersonPeriodWeight"] = [r for r in sh["PersonPeriodWeight"] if r["assignment_id"] != aid] + [
    {"assignment_id": aid, "period_start": s, "period_end": e, "weight_override": 0.5, "reason": None}
    for s, e in (("2026-01-01", "2026-12-31"), ("2026-02-01", "2026-02-28"), ("2026-05-01", "2026-05-31"))]
sh["PersonPeriodWeightAll"] = [
    {"person_id": "PSN-003", "period_start": s, "period_end": e, "multiply_by": 0.5, "set_to": None, "reason": None}
    for s, e in (("2026-01-01", "2026-12-31"), ("2026-02-01", "2026-02-28"), ("2026-05-01", "2026-05-31"))]
# V-07 / V-05: an assignment from before its project; a person leaving mid-assignment;
# a person whose employment ends before it starts
asg = next(r for r in sh["Assignment"] if r["project_id"] == "PRJ-006" and r["person_id"] != "PSN-002")
asg["assign_start_date"] = "2024-06-01"
leaver = next(r for r in sh["Assignment"] if r["project_id"] == "PRJ-007")["person_id"]
rows("Person", person_id=leaver)[0]["employment_end"] = "2026-03-31"
rows("Person", person_id="PSN-010")[0].update(employment_start="2026-01-01", employment_end="2025-01-01")

CASE = TMP / "r87.prap.json"
CASE.write_text(json.dumps(doc))

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1500, "height": 950})
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("dialog", lambda d: d.accept())
    pg.goto(APP)
    pg.wait_for_timeout(300)
    pg.set_input_files("#picker", str(CASE))
    pg.wait_for_function("() => typeof S !== 'undefined' && S.model && S.calc", timeout=30000)
    pg.wait_for_timeout(1500)
    F = pg.evaluate("""() => S.model.findings.map(f => ({sev: f.sev, rule: f.rule, msg: String(f.msg),
        cls: ruleClass(f.rule), lv: issueLevel(f)}))""")

    def on(pid, rule=None):
        return [f for f in F if (pid + ":" in f["msg"] or pid + " " in f["msg"])
                and (rule is None or f["rule"] == rule)]

    # ------------------------------------------------------------------ 1
    print("\n1. periods: judged on the dates entered")
    p1 = on("PRJ-001", "V-14")
    check(p1 and all(f["sev"] == "warning" and "periods are entered" in f["msg"] for f in p1),
          "DB LOCKS OUT OF ORDER ON A PROJECT WITH ENTERED PERIODS ARE A WARNING — the figures read "
          "the dates entered, not the order the derivation would", p1[0]["msg"][:90] if p1 else "")
    p2 = on("PRJ-002")
    check(any(f["rule"] == "V-14" and f["sev"] == "error" for f in p2)
          and not any(f["rule"] == "V-06" for f in p2)
          and any(f["rule"] == "V-12" and f["sev"] == "warning" and "worked out from its milestones" in f["msg"]
                  for f in p2),
          "WITH NO PERIOD ROWS, WORKED-OUT PERIODS THAT OVERLAP ARE A WARNING — not an overlap to fix "
          "in rows nobody typed; the milestone order is the error", "; ".join(f"{f['rule']} {f['sev']}" for f in p2))
    p3f = on("PRJ-003", "V-06")
    check(len(p3f) == 1 and p3f[0]["sev"] == "error" and p3f[0]["lv"] == "must",
          "A REAL OVERLAP BETWEEN ENTERED DATES IS STILL V-06, MUST FIX", p3f[0]["msg"][:90] if p3f else "none")
    p4f = on("PRJ-004")
    check(any(f["rule"] == "V-05" and "ends (" in f["msg"] and "'" in f["msg"] for f in p4f)
          and not any(f["rule"] in ("V-06", "V-12") for f in p4f),
          "A PERIOD ENDING BEFORE IT STARTS IS V-05, BY NAME — not also read as an overlap or a gap",
          "; ".join(f"{f['rule']}" for f in p4f))
    p5f = on("PRJ-005", "V-12")
    check(len(p5f) == 1 and "no end date yet" in p5f[0]["msg"] and p5f[0]["lv"] == "soon"
          and not on("PRJ-005", "V-05"),
          "A PERIOD WITH A DATE MISSING IS SAID — it covers no month — under Still to come; not as "
          "'ends before it starts', which an empty date was read as",
          p5f[0]["msg"][:90] if p5f else "nothing said")
    p6f = on("PRJ-006", "V-18")
    check(len(p6f) == 1 and p6f[0]["sev"] == "warning",
          "PERIOD_SEQ GIVEN TWICE IS A WARNING — it only orders a table since R-83", p6f[0]["msg"][:80] if p6f else "")

    # ------------------------------------------------------------------ 2
    print("\n2. the other rules, made to say what is so")
    ppw = [f for f in F if f["rule"] == "V-06" and f["msg"].startswith(aid + ":")]
    alls = [f for f in F if f["rule"] == "V-06" and f["msg"].startswith("PSN-003:")]
    check(len(ppw) == 2 and len(alls) == 2,
          "AN OVERRIDE WINDOW INSIDE A LONG ONE, AFTER A SHORT ONE, IS AN OVERLAP — per assignment and "
          "for all assignments (it was missed)", f"{len(ppw)} and {len(alls)}")
    v07 = [f["msg"] for f in F if f["rule"] == "V-07"]
    check(any(f"{asg['assignment_id']} starts on 2024-06-01, before project" in m for m in v07)
          and any("leaves on 2026-03-31" in m for m in v07),
          "V-07 ASKS ABOUT THE START TOO, AND THE PERSON'S EMPLOYMENT", f"{len(v07)} finding(s)")
    check(any(f["rule"] == "V-05" and f["msg"].startswith("PSN-010: employment ends") for f in F),
          "V-05 CHECKS THE EMPLOYMENT DATES")
    p8f = on("PRJ-008")
    check(any(f["rule"] == "V-10" and "DM_conduct" in f["msg"] for f in p8f)
          and any(f["rule"] == "V-11" and "EDC_system 'Oracle InForm'" in f["msg"] for f in p8f),
          "V-10 ASKS FOR THE FOURTH SET-UP VALUE; V-11 CHECKS EVERY LIST-TYPED COLUMN OF A PROJECT")
    v39 = [f["msg"] for f in F if f["rule"] == "V-39"]
    check(not any("'Pilot'" in m for m in v39) and any("'Nowhere'" in m and "no project has" in m for m in v39),
          "V-39 CALLS A COLOUR 'NEVER DRAWN' ONLY WHERE NO PROJECT HAS THE PERIOD", "; ".join(m[:50] for m in v39))

    # ------------------------------------------------------------------ 3
    print("\n3. the Python reference")
    M = prap_io.Model(prap_io.read_json(CASE))
    js = Counter(f"{f['sev']}|{f['rule']}" for f in F)
    py = Counter(f"{f['sev']}|{f['rule']}" for f in M.findings)
    check(js == py, "THE REFERENCE RAISES THE SAME RULES AT THE SAME SEVERITIES",
          f"{sum(js.values())} findings" if js == py else f"js-only {dict(js - py)}, py-only {dict(py - js)}")

    # ------------------------------------------------------------------ 4
    print("\n4. on the page")
    quick = pg.evaluate("""() => { const it = (pid, rule) => ({rule, rec: {project: [pid], assignment: []},
          sheet: 'ProjectPeriod', msg: 'Project ' + pid + ':', cat: 'proj'});
        return {entered: issueQuick(it('PRJ-003', 'V-06')), derived: issueQuick(it('PRJ-002', 'V-12'))}; }""")
    check("data-act" in quick["derived"] and "periodgen" not in quick["entered"].lower()
          and quick["entered"].count("data-act") < quick["derived"].count("data-act") + 1
          and quick["entered"] != quick["derived"],
          "DATA ISSUES OFFERS TO DERIVE THE PERIODS ONLY WHERE NONE ARE ENTERED — an overlap between "
          "entered dates is fixed in those dates")
    # An edit that puts a project's milestones out of order is no longer refused where its
    # periods are entered - it was a Must fix, refused at the cell.
    got = pg.evaluate("""() => { const r = S.model.raw.Milestone.find(m => m.project_id === 'PRJ-003'
          && m.milestone_name === 'final DB lock'), cut = S.model.raw.Milestone.find(m =>
          m.project_id === 'PRJ-003' && m.milestone_name === 'CTA submission');
        const td = document.createElement('td'), want = ymd(new Date(cut.milestone_date.getTime() - 86400000));
        applyEdit('Milestone', r.__row, 'milestone_date', want, td);
        return [ymd(S.model.raw.Milestone.find(m => m.__row === r.__row).milestone_date), want]; }""")
    check(got[0] == got[1], "AN EDIT PUTTING A PROJECT'S MILESTONES OUT OF ORDER IS TAKEN WHERE ITS PERIODS "
          "ARE ENTERED — and listed as a warning", str(got))
    check(not errors, "no uncaught errors in the page", "; ".join(errors[:2]))
    b.close()

print()
print("FAILURES: " + (", ".join(fails) if fails else "none"))
sys.exit(1 if fails else 0)
