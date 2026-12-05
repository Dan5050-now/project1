"""R-83 - a period overlap that was not there, and taking a project's last person off.

Two requests from the field.

  1. "I got 'Save refused - this would break a rule that must hold: Project PRJ-xxx:
     periods overlap at Conduct (final)', but the dates I entered do not overlap." The
     periods were end to end. The check (V-06, and V-12 for a gap) walked the periods in
     period_seq order - and a period added after the others is given the NEXT number, so
     Conduct (final), typed after the two close-outs, was compared with After Close-out
     (final) and "overlapped" it, while a gap of 517 days was reported that did not exist.
     Now the periods are walked by their dates, each against the one reaching furthest so
     far, in the browser, the Python reference and the workbook verifier alike; a real
     overlap or gap is still caught, and its message names both periods with their dates.

  2. "When I take the last person off a project the application blocks it, because the
     project still requires resource. A user may want to assign somebody new later - let
     the last person be removed, and manage the project with nobody on it in Data issues."
     A manual project's stated months with nobody on them (V-32) were filed under Must
     fix - "Save is held while one stands" - although the rule, raised by the calculation,
     could never refuse anything. V-32 is now INCOMPLETE, beside V-36: Still to come on
     Data issues, with Change team beside it, named once at Save, never asked about. And
     Remove in the team dialog no longer refuses somebody with rows of their own (weight
     windows, stated months): it names them, and Remove with them takes them off together,
     every row a pending change that Leave without change puts back.

    python tools/test_r83.py
"""

import json
import pathlib
import sys
import tempfile

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import prap_io  # noqa: E402

APP = (ROOT / "app" / "PRAP.html").as_uri()
CHROME = "/opt/pw-browsers/chromium-1194/chrome-linux/chrome"
FIX = ROOT / "templates" / "PRAP_SourceData_Dummy_10x10_v1.19.xlsx"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="r83-"))
PID = "PRJ-003"                      # a NewDrug CT trial in the fixture

# The user's own milestones and periods, as reported.
MS = [("CTA submission", "2026-01-01"), ("First SIV", "2026-04-01"), ("1st SRC", "2026-08-07"),
      ("2nd SRC", "2026-12-09"), ("interim DB lock", "2027-10-31"), ("final DB lock", "2029-05-31")]
PER = {"Start-up": ("2025-12-01", "2026-03-31"),
       "Conduct (interim)": ("2026-04-01", "2027-08-31"),
       "Close-out (interim)": ("2027-09-01", "2027-10-31"),
       "Conduct (final)": ("2027-11-01", "2029-03-31"),
       "Close-out (final)": ("2029-04-01", "2029-05-31"),
       "After Close-out (final)": ("2029-06-01", "2029-07-31")}
# Conduct (final) typed after the others, so it carries the highest number - the report.
ADDED_LAST = ["Start-up", "Conduct (interim)", "Close-out (interim)", "Close-out (final)",
              "After Close-out (final)", "Conduct (final)"]

fails = []


def check(ok, label, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'} {label}{'   ' + detail if detail else ''}")
    if not ok:
        fails.append(label)


BASE = TMP / "base.prap.json"
prap_io.write_json(prap_io.read_xlsx(FIX), BASE)


def variant(name, names, change=None):
    """The fixture with PID's milestones and periods replaced by the user's - `names` in
    the order they were typed, numbered 1, 2, 3... in that order."""
    doc = json.loads(BASE.read_text())
    sh = doc["sheets"]
    w = {r["period_name"]: r["weight"] for r in sh["ProjectPeriod"] if r["project_id"] == PID}
    sh["Milestone"] = [r for r in sh["Milestone"] if r["project_id"] != PID] + [
        {"project_id": PID, "milestone_name": n, "milestone_date": d, "milestone_seq": i + 1}
        for i, (n, d) in enumerate(MS)]
    per = dict(PER, **(change or {}))
    sh["ProjectPeriod"] = [r for r in sh["ProjectPeriod"] if r["project_id"] != PID] + [
        {"project_id": PID, "period_name": n, "period_seq": i + 1, "period_start": per[n][0],
         "period_end": per[n][1], "weight": w.get(n, 1.0), "note_1": None}
        for i, n in enumerate(names)]
    out = TMP / f"{name}.prap.json"
    out.write_text(json.dumps(doc))
    return out


def load(pg, path):
    pg.goto(APP)
    pg.wait_for_timeout(300)
    pg.set_input_files("#picker", str(path))
    pg.wait_for_function("() => typeof S !== 'undefined' && S.model && S.calc", timeout=30000)
    pg.wait_for_timeout(1200)
    pg.click("#fAll")                 # every period and milestone in view
    pg.wait_for_timeout(800)


PERIOD_FINDINGS = """p => S.model.findings.filter(f => String(f.msg).includes('Project ' + p + ':')
    && (f.rule === 'V-06' || f.rule === 'V-12')).map(f => f.sev + '|' + f.rule + '|' + f.msg)"""

# What the check said before R-83: the periods in period_seq order, each against the one
# numbered before it.
OLD_WALK = """p => { const segs = S.model.raw.ProjectPeriod.filter(r => r.project_id === p)
      .slice().sort((a, b) => a.period_seq - b.period_seq);
    const out = []; let prev = null;
    for (const s of segs){
      if (prev){ const gap = Math.round((s.period_start - prev) / DAY);
        if (gap > 1) out.push('gap before ' + s.period_name);
        else if (gap < 1) out.push('overlap at ' + s.period_name); }
      prev = s.period_end; }
    return out; }"""


def team_msg(pg):
    return pg.evaluate("() => el('teamMsg') && !el('teamMsg').hidden ? el('teamMsg').textContent : ''")


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, headless=True)
    pg = b.new_page(viewport={"width": 1500, "height": 950})
    pg.set_default_timeout(25000)
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("dialog", lambda d: d.accept())

    # ================================================================== 1
    print("1. the periods the user entered - Conduct (final) added after the others")
    five = variant("five", [n for n in ADDED_LAST if n != "Conduct (final)"])
    load(pg, five)
    f5 = pg.evaluate(PERIOD_FINDINGS, PID)
    check(len(f5) == 1 and f5[0].startswith(f"warning|V-12|Project {PID}: 517 day(s) between "
                                             "'Close-out (interim)'"),
          "without Conduct (final) there IS a gap where it goes - said, between the two periods "
          "either side of it", f5[0][13:90] if f5 else "")
    pg.evaluate("p => openCard('project', p)", PID)
    pg.wait_for_timeout(1200)
    want_seq = pg.evaluate("p => nextSeq('ProjectPeriod', 'period_seq', 'project_id', p)", PID)
    pg.click("#cardBody [data-cardadd='ProjectPeriod']")
    pg.wait_for_timeout(1000)
    st = pg.evaluate("""() => { const a = document.activeElement,
        r = S.model.raw.ProjectPeriod.find(x => x.__row === +a.dataset.row);
        return {col: a.dataset.col, seq: r && r.period_seq}; }""")
    check(st["col"] == "period_name" and st["seq"] == want_seq == 6,
          "+ Add on the card's Periods gives the new row the NEXT number, 6, whatever its dates",
          str(st))
    for text in ("Conduct (final)", "2027-11-01", "2029-03-31"):
        pg.keyboard.type(text)
        pg.keyboard.press("Tab")
        pg.wait_for_timeout(900)
    row = pg.evaluate("""p => S.model.raw.ProjectPeriod.filter(r => r.project_id === p
        && r.period_name === 'Conduct (final)').map(r => [r.period_seq, ymd(r.period_start), ymd(r.period_end)])""",
        PID)
    msg = pg.evaluate("() => el('cardMsg').hidden ? '' : el('cardMsg').textContent")
    check(row == [[6, "2027-11-01", "2029-03-31"]] and "overlap" not in msg,
          "Conduct (final) typed in, 2027-11-01 to 2029-03-31, and the card says nothing of an overlap",
          f"{row} {msg[:80]!r}")
    old = pg.evaluate(OLD_WALK, PID)
    check(old[:2] == ["gap before Close-out (final)", "overlap at Conduct (final)"],
          "   (walked by number, as before R-83, it was 'overlap at Conduct (final)' and a gap that "
          "is not there - so the checks below can fail)", ", ".join(old))
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(500)
    # A row being typed is held out of the model until Save, which is where the check bit.
    pg.evaluate("() => { el('banner').textContent = ''; saveEdits(); }")
    pg.wait_for_timeout(1500)
    if pg.evaluate("() => el('confirm').open"):
        pg.click("#cfYes")
        pg.wait_for_timeout(1000)
    ban = pg.evaluate("() => el('banner').textContent")
    check("Save refused" not in ban and pg.evaluate("S.pending.length") == 0 and "Saved" in ban,
          "SAVE GOES THROUGH - the refusal the user got is gone", ban[:90])
    check(pg.evaluate(PERIOD_FINDINGS, PID) == [],
          "THE DATES ARE END TO END, AND NOTHING IS REPORTED - no overlap, no gap", "")
    order = pg.evaluate("p => S.model.periods[p].map(s => s.period_name)", PID)
    check(order == list(PER), "and the model holds the periods in the order they run, not by number",
          " > ".join(order))

    # ------------------------------------------------------------------ 1b
    print("\n1b. a real overlap and a real gap are still caught, by date")
    six = variant("six", ADDED_LAST)
    lap = variant("overlap", ADDED_LAST, {"Conduct (final)": ("2027-10-15", "2029-03-31")})
    gap = variant("gap", ADDED_LAST, {"Conduct (final)": ("2027-11-15", "2029-03-31")})
    inside = variant("inside", list(PER), {"Close-out (interim)": ("2027-06-01", "2027-07-31"),
                                            "Conduct (interim)": ("2026-04-01", "2027-10-31")})
    load(pg, lap)
    js_lap = pg.evaluate(PERIOD_FINDINGS, PID)
    check(js_lap == [f"error|V-06|Project {PID}: periods overlap at Conduct (final) - 'Close-out (interim)' "
                     f"(2027-09-01 to 2027-10-31) and 'Conduct (final)' (2027-10-15 to 2029-03-31) "
                     f"share 17 day(s)."],
          "AN OVERLAP OF 17 DAYS IS CAUGHT, naming both periods and their dates", js_lap[0][:70] if js_lap else "")
    pg.evaluate("p => openCard('project', p)", PID)
    pg.wait_for_timeout(1200)
    hit = pg.evaluate("""() => document.querySelectorAll("#cardBody td.ccell[data-sheet='ProjectPeriod']").length""")
    check(hit > 0, "   (the card lists the periods it is about)", str(hit))
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)
    load(pg, gap)
    js_gap = pg.evaluate(PERIOD_FINDINGS, PID)
    check(js_gap == [f"warning|V-12|Project {PID}: 14 day(s) between 'Close-out (interim)' "
                     f"(2027-09-01 to 2027-10-31) and 'Conduct (final)' (2027-11-15 to 2029-03-31) "
                     f"belong to no period. Those months are calculated at weight 1.00."],
          "A GAP OF 14 DAYS IS CAUGHT, between the two periods it lies between", "")
    load(pg, inside)
    js_in = pg.evaluate(PERIOD_FINDINGS, PID)
    check(len(js_in) == 1 and "overlap at Close-out (interim) - 'Conduct (interim)'" in js_in[0]
          and "share 61 day(s)" in js_in[0],
          "a period lying wholly inside another overlaps it too", js_in[0][40:120] if js_in else "")
    # A must-hold rule an edit would break is still refused at the cell.
    load(pg, six)
    sel = f"#t-proj"
    pg.evaluate("p => openCard('project', p)", PID)
    pg.wait_for_timeout(1200)
    cell = ("#cardBody td.ccell[data-sheet='ProjectPeriod'][data-col='period_start']")
    starts = pg.eval_on_selector_all(cell, "es => es.map(e => e.textContent.trim())")
    i = starts.index("2027-11-01")
    td = pg.locator(cell).nth(i)
    td.click()
    pg.wait_for_timeout(300)
    pg.keyboard.press("Control+A")
    pg.keyboard.type("2027-10-15")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(1000)
    st = pg.evaluate("""p => ({start: S.model.raw.ProjectPeriod.filter(r => r.project_id === p
          && r.period_name === 'Conduct (final)').map(r => ymd(r.period_start))[0],
        msg: el('cardMsg').hidden ? '' : el('cardMsg').textContent})""", PID)
    check(st["start"] == "2027-11-01" and "periods overlap at Conduct (final)" in st["msg"]
          and "'Close-out (interim)'" in st["msg"],
          "AN EDIT THAT MAKES A REAL OVERLAP IS STILL REFUSED, and says which two periods", st["msg"][:100])
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)

    # ------------------------------------------------------------------ 1c
    print("\n1c. the Python reference and the workbook verifier read the dates too")
    py = lambda path: sorted(f"{f['sev']}|{f['rule']}|{f['msg']}" for f in prap_io.Model(prap_io.read_json(path)).findings
                             if f["rule"] in ("V-06", "V-12") and f"Project {PID}:" in f["msg"])
    check(py(six) == [], "THE REFERENCE REPORTS NOTHING FOR THE USER'S PERIODS", str(py(six)))
    check(py(lap) == js_lap and py(gap) == js_gap and py(inside) == js_in,
          "and the same overlap, gap and contained period, word for word", "")
    M6 = prap_io.Model(prap_io.read_json(six))
    check([s["period_name"] for s in M6.periods[PID]] == list(PER),
          "the reference holds the periods in the order they run", "")
    sys.path.insert(0, str(ROOT / "tools"))
    import verify_source_workbook as vsw                        # noqa: E402
    check(hasattr(vsw, "d") and "OVERLAP - '" in (ROOT / "tools" / "verify_source_workbook.py").read_text()
          and "key=lambda r: (d(r[\"period_start\"])" in (ROOT / "tools" / "verify_source_workbook.py").read_text(),
          "the workbook verifier walks the periods by date as well", "")

    # ================================================================== 2
    print("\n2. taking a manual project's last person off")
    load(pg, BASE)
    MP = pg.evaluate("() => Object.keys(S.model.projects).find(p => S.model.isManual('project', p))")
    must0 = pg.evaluate("() => S.model.findings.filter(f => issueLevel(f) === 'must').length")
    pg.evaluate("p => openTeam(p)", MP)
    pg.wait_for_timeout(600)
    said = []
    while pg.locator("#teamdlg [data-tmdel]").count():
        n = pg.locator("#teamdlg [data-tmdel]").count()
        pg.locator("#teamdlg [data-tmdel]").first.click()
        pg.wait_for_timeout(600)
        if pg.locator("#teamdlg [data-tmdel]").count() == n:
            pg.locator("#teamdlg [data-tmdel].sure").first.click()
            pg.wait_for_timeout(600)
        said.append(team_msg(pg))
        if pg.locator("#teamdlg [data-tmdel]").count() == n:
            break
    left = pg.evaluate("p => S.model.raw.Assignment.filter(a => a.project_id === p).length", MP)
    check(left == 0 and "Nobody is on this project now" in said[-1] and "Data issues" in said[-1],
          "EVERY PERSON COMES OFF, THE LAST ONE TOO - and the dialog says the project stays, "
          "followed up on Data issues", said[-1][:90])
    pg.click("#teamSave")
    pg.wait_for_timeout(1500)
    asked = pg.evaluate("() => el('confirm').open")
    ban = pg.evaluate("() => el('banner').textContent")
    check(not asked and "Save refused" not in ban and pg.evaluate("S.pending.length") == 0,
          "SAVE KEEPS IT, AND ASKS NOTHING", ban[:80])
    check("Still to come: Project " + MP in ban and "manual figure" in ban,
          "and names, once, what is still to come - the stated months waiting", "")
    v32 = pg.evaluate("""p => S.model.findings.filter(f => f.rule === 'V-32' && f.msg.includes(p))
        .map(f => ({lv: issueLevel(f), cls: ruleClass(f.rule), refuses: refuses(f), msg: f.msg}))""", MP)
    check(len(v32) == 1 and v32[0]["lv"] == "soon" and v32[0]["cls"] == "incomplete" and not v32[0]["refuses"],
          "V-32 IS STILL TO COME, not Must fix - it never refuses or asks", str({k: v for k, v in (v32[0] if v32 else {}).items() if k != 'msg'}))
    check(v32 and "FTE-months stated and waiting" in v32[0]["msg"] and "Change team" in v32[0]["msg"],
          "   and it says how much is waiting, and how it is put right", v32[0]["msg"][110:200] if v32 else "")
    must1 = pg.evaluate("() => S.model.findings.filter(f => issueLevel(f) === 'must').length")
    check(must1 == must0, "THE MUST-FIX COUNT DOES NOT MOVE", f"{must0} -> {must1}")
    check(pg.evaluate("p => S.model.findings.some(f => f.rule === 'V-36' && f.msg.includes(p))", MP),
          "and V-36 says, as for any project, that nobody is assigned to it")

    pg.click('nav button[data-tab="t-issues"]')
    pg.wait_for_timeout(1000)
    row = pg.evaluate("""p => { const tr = [...document.querySelectorAll('#t-issues tr.iss')].find(t =>
          t.querySelector('.irule code').textContent === 'V-32' && t.textContent.includes(p));
        return tr ? {lv: tr.querySelector('.lvpill').textContent, id: tr.dataset.iss} : null; }""", MP)
    check(row and row["lv"] == "Still to come", "DATA ISSUES LISTS IT UNDER STILL TO COME", str(row))
    if row:
        pg.click(f"#t-issues [data-iss-open='{row['id']}']")
        pg.wait_for_timeout(800)
        team = pg.locator(f"#t-issues .issx [data-team='{MP}']")
        check(team.count() == 1, "with Change team beside it, the way to put somebody on")
        team.click()
        pg.wait_for_timeout(800)
        pick = pg.evaluate("() => [...el('tmP').options].map(o => o.value).filter(Boolean)[0]")
        pg.select_option("#tmP", pick)
        pg.wait_for_timeout(200)
        pg.locator("#teamdlg [data-tmadd]").click()
        pg.wait_for_timeout(1200)
        gone = pg.evaluate("p => !S.model.findings.some(f => (f.rule === 'V-32' || f.rule === 'V-36') && f.msg.includes(p))", MP)
        stated = pg.evaluate("""p => { const k = Object.keys(S.model.manual).find(k => k.startsWith('project|' + p + '|')
              && +S.model.manual[k] > 0); const mon = k.split('|')[2];
            const mk = (+mon.slice(0, 4)) * 12 + (+mon.slice(5, 7)) - 1;
            return [+S.model.manual[k], S.calc.projMonth.get(p + '|' + mk) || 0]; }""", MP)
        check(gone and abs(stated[0] - stated[1]) < 0.006,
              "SOMEBODY PUT ON, IT ANSWERS ITSELF - the stated months are given to them as stated",
              f"stated {stated[0]:.2f}, shown {stated[1]:.2f}")
        pg.click("#teamClose")
        pg.wait_for_timeout(400)
        pg.evaluate("discardEdits()")
        pg.wait_for_timeout(800)

    # ------------------------------------------------------------------ 2b
    print("\n2b. somebody with rows of their own comes off too")
    load(pg, BASE)
    held = pg.evaluate("""() => { const M = S.model;
        for (const a of M.raw.Assignment){
          const n = M.raw.MonthlyEstimate.filter(x => x.ref_id === a.assignment_id).length;
          if (n) return {pid: a.project_id, aid: a.assignment_id, row: a.__row, n}; } return null; }""")
    pg.evaluate("p => openTeam(p)", held["pid"])
    pg.wait_for_timeout(600)
    btn = f"#teamdlg [data-tmdel='{held['row']}']"
    pg.click(btn)
    pg.wait_for_timeout(600)
    st = pg.evaluate("""h => ({there: S.model.raw.Assignment.some(a => a.assignment_id === h.aid),
        rows: S.model.raw.MonthlyEstimate.filter(x => x.ref_id === h.aid).length,
        label: document.querySelector(`#teamdlg [data-tmdel='${h.row}']`).textContent.trim()})""", held)
    msg = team_msg(pg)
    check(st["there"] and st["rows"] == held["n"] and st["label"] == "Remove with them"
          and f"{held['n']} in Monthly estimation" in msg,
          "THE FIRST PRESS NAMES WHAT IS THEIRS AND TAKES NOTHING", msg[:90])
    pg.locator("#teamdlg [data-tm='person_weight']").last.fill("0.95")
    pg.locator("#teamdlg [data-tm='person_weight']").last.dispatch_event("change")
    pg.wait_for_timeout(900)
    check(pg.evaluate("r => document.querySelector(`#teamdlg [data-tmdel='${r}']`).textContent.trim()", held["row"])
          == "Remove", "another change in between, and it is asked afresh", "")
    n0 = pg.evaluate("S.pending.length")
    pg.click(btn)
    pg.wait_for_timeout(600)
    pg.click(btn)
    pg.wait_for_timeout(900)
    st = pg.evaluate("""h => ({there: S.model.raw.Assignment.some(a => a.assignment_id === h.aid),
        rows: S.model.raw.MonthlyEstimate.filter(x => x.ref_id === h.aid).length, pend: S.pending.length})""", held)
    check(not st["there"] and st["rows"] == 0 and st["pend"] == n0 + held["n"] + 1,
          "REMOVE WITH THEM TAKES THE ASSIGNMENT AND ITS OWN ROWS, each a change of its own",
          f"{held['n']} + 1 rows, {st['pend'] - n0} changes")
    pg.click("#teamClose")
    pg.wait_for_timeout(400)
    pg.evaluate("discardEdits()")
    pg.wait_for_timeout(900)
    st = pg.evaluate("""h => ({there: S.model.raw.Assignment.some(a => a.assignment_id === h.aid),
        rows: S.model.raw.MonthlyEstimate.filter(x => x.ref_id === h.aid).length})""", held)
    check(st["there"] and st["rows"] == held["n"], "and Leave without change puts every one back", str(st))
    pg.evaluate("r => deleteRow('Assignment', r)", held["row"])
    pg.wait_for_timeout(600)
    ban = pg.evaluate("() => el('banner').textContent")
    check("cannot be deleted" in ban and "Change team" in ban and "Remove with them" in ban,
          "a delete elsewhere still never cascades - and says where it can be done", ban[:90])

    # ------------------------------------------------------------------ 2c
    print("\n2c. the classes agree")
    check(prap_io.rule_class("V-32") == "incomplete" == pg.evaluate("ruleClass('V-32')")
          and prap_io.rule_class("V-36") == pg.evaluate("ruleClass('V-36')"),
          "the Python reference classes V-32 as the browser does")

    check(not errors, "no script error anywhere in the run", "; ".join(errors[:3]))
    b.close()

print()
print("FAILURES: " + (", ".join(fails) if fails else "none"))
sys.exit(1 if fails else 0)
