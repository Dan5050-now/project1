"""Two faults found while finishing R-75 to R-77, put right (R-78).

  1. THE TEAM DIALOG LOST A CLICK. A change there redraws the dialog, and it was applied
     the moment the field let go of the focus - in the middle of the press that took the
     focus away. A press on Remove, Add to team or a name under 'Most room' had its button
     replaced before the release, and the click went nowhere. Now a change waits until
     the press is over, and every button that acts applies it first.

  2. A SAVE THAT GREW A PROJECT INTO A MONTH A MANUAL FIGURE LACKS WENT THROUGH SILENTLY.
     V-31 is found by the calculation, after the Save; it was filed under Must fix, which
     promises a refusal it could never give. The plan always said V-31 is not a refusal,
     and the month it lacks may exist only once the Save has made it - so the honest thing
     is to ASK: V-31 is conditional, Save names it, and Data issues offers to fill it from
     the calculation.

What is checked, with each fault put back where a guard could pass without working:

  * A weight changed and Remove pressed on another row at once: both happen. With the
    change applied on the press again, the Remove is lost - so the check can fail.
  * The same for Add to team, a 'Most room' name, Save changes (the save includes the
    change) and Close (the change is kept, waiting for Save).
  * What is typed in Add somebody survives a change elsewhere, and is cleared by adding.
  * Enter in a date box, or a day picked, writes it and leaves the box.
  * A period added past a project's end, where one of its people's months are stated by
    hand: Save names V-31 and asks; 'Go back' saves nothing; 'Save anyway' saves, and the
    issue is May keep; 'Fill missing month(s)' on it fills the month from the calculation
    and the issue goes. With V-31 a must again, the same Save asks only about the period
    - V-31 goes through unasked, as reported - so the check can fail.
  * The Python reference classes V-31 the same way.

    python tools/test_r78.py
"""

import pathlib
import sys

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import prap_io  # noqa: E402

APP = (ROOT / "app" / "PRAP.html").as_uri()
CHROME = "/opt/pw-browsers/chromium-1194/chrome-linux/chrome"
DUMMY = ROOT / "templates" / "PRAP_SourceData_Dummy_v1.27.xlsx"

fails = []


def check(ok, label, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'} {label}{'   ' + detail if detail else ''}")
    if not ok:
        fails.append(label)


def load(pg):
    pg.goto(APP)
    pg.wait_for_timeout(300)
    pg.set_input_files("#picker", str(DUMMY))
    pg.wait_for_function("() => typeof S !== 'undefined' && S.model && S.model.raw", timeout=30000)
    pg.wait_for_timeout(1500)


def team(pg, pid):
    pg.evaluate("p => openTeam(p)", pid)
    pg.wait_for_timeout(700)


ROWS = """p => S.model.raw.Assignment.filter(a => a.project_id === p).map(a => a.__row)"""
WEIGHT = """r => { const a = S.model.raw.Assignment.find(x => x.__row === r); return a ? a.person_weight : null; }"""
# Rows the dialog will take off the team: no weight windows, no stated months pointing at them.
FREE = """p => S.model.raw.Assignment.filter(a => a.project_id === p
    && !REFS.assignment_id.some(([s, c]) => (S.model.raw[s] || []).some(x => x[c] === a.assignment_id)))
    .map(a => a.__row)"""
# The old way: a change applied on the press itself, before the queue sees it.
OLD_WAY = """() => el('teamdlg').addEventListener('change', e => {
    const f = e.target.closest('[data-tm]'); if (f) teamField(f); }, true)"""


def type_weight(pg, row, v):
    w = pg.locator(f"#teamBody input[data-tm='person_weight'][data-row='{row}']")
    w.click()
    pg.keyboard.press("Control+A")
    pg.keyboard.type(v)


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, headless=True)
    pg = b.new_page(viewport={"width": 1500, "height": 950})
    pg.set_default_timeout(25000)
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("dialog", lambda d: d.accept())

    # ------------------------------------------------------------------ 1
    print("\n1. a click right after a change in the team dialog")
    load(pg)
    pid = pg.evaluate("() => Object.keys(S.model.projects).find(p => "
                      "S.model.raw.Assignment.filter(a => a.project_id === p).length >= 3)")
    team(pg, pid)
    free = pg.evaluate(FREE, pid)
    rows = pg.evaluate(ROWS, pid)
    keep = next(r for r in rows if r != free[0])
    n0 = len(rows)
    type_weight(pg, keep, "0.35")
    pg.locator(f"#teamBody [data-tmdel='{free[0]}']").click()
    pg.wait_for_timeout(900)
    check(pg.evaluate(WEIGHT, keep) == 0.35 and len(pg.evaluate(ROWS, pid)) == n0 - 1,
          "A WEIGHT CHANGED AND REMOVE PRESSED AT ONCE: BOTH HAPPEN", f"{n0} → {len(pg.evaluate(ROWS, pid))}")

    load(pg)
    team(pg, pid)
    pg.evaluate(OLD_WAY)
    type_weight(pg, keep, "0.35")
    pg.locator(f"#teamBody [data-tmdel='{free[0]}']").click()
    pg.wait_for_timeout(900)
    check(pg.evaluate(WEIGHT, keep) == 0.35 and len(pg.evaluate(ROWS, pid)) == n0,
          "   (with the change applied on the press again, the Remove is lost — so the check above can fail)")

    load(pg)
    team(pg, pid)
    pg.select_option("#tmP", index=1)
    roles = pg.eval_on_selector_all("#tmRoles option", "es => es.map(e => e.value)")
    pg.fill("#tmR", roles[-1])                       # picked or typed since R-86
    pg.fill("#tmW", "0.4")
    type_weight(pg, keep, "0.45")
    form = pg.evaluate("() => [el('tmP').value, el('tmR').value, el('tmW').value]")
    pg.keyboard.press("Tab")
    pg.wait_for_timeout(700)
    after = pg.evaluate("() => [el('tmP').value, el('tmR').value, el('tmW').value]")
    check(pg.evaluate(WEIGHT, keep) == 0.45 and after == form,
          "WHAT IS TYPED IN ADD SOMEBODY SURVIVES A CHANGE ELSEWHERE", str(after))
    type_weight(pg, keep, "0.5")
    n1 = len(pg.evaluate(ROWS, pid))
    pg.click("#teamBody [data-tmadd]")
    pg.wait_for_timeout(900)
    cleared = pg.evaluate("() => [el('tmP').value, el('tmW').value]")
    check(pg.evaluate(WEIGHT, keep) == 0.5 and len(pg.evaluate(ROWS, pid)) == n1 + 1 and cleared == ["", "1"],
          "A CHANGE AND ADD TO TEAM AT ONCE: BOTH HAPPEN — and the form is cleared by the add", str(cleared))

    load(pg)
    team(pg, pid)
    type_weight(pg, keep, "0.55")
    chip = pg.locator("#teamBody [data-tmpick]").first
    who = chip.get_attribute("data-tmpick")
    chip.click()
    pg.wait_for_timeout(700)
    check(pg.evaluate(WEIGHT, keep) == 0.55 and pg.evaluate("() => el('tmP').value") == who,
          "a change and a 'Most room' name at once: both happen")

    type_weight(pg, keep, "0.6")
    saved0 = pg.evaluate("() => S.saved")
    pg.click("#teamSave")
    pg.wait_for_timeout(1200)
    st = pg.evaluate("() => [S.pending.length, S.saved, el('teamdlg').open]")
    check(pg.evaluate(WEIGHT, keep) == 0.6 and st[0] == 0 and st[1] > saved0 and not st[2],
          "A CHANGE AND SAVE CHANGES AT ONCE: THE SAVE INCLUDES IT", str(st))

    team(pg, pid)
    type_weight(pg, keep, "0.65")
    pg.click("#teamClose")
    pg.wait_for_timeout(700)
    check(pg.evaluate(WEIGHT, keep) == 0.65 and pg.evaluate("() => S.pending.length") >= 1,
          "a change and Close at once: the change is kept, waiting for Save")

    team(pg, pid)
    f = pg.locator(f"#teamBody input[data-tm='assign_end_date'][data-row='{keep}']")
    end = pg.evaluate(f"() => ymd(S.model.projects['{pid}'].end_date)")
    day = pg.evaluate("w => { const d = new Date(w + 'T00:00:00Z'); d.setUTCDate(d.getUTCDate() - 3); return ymd(d); }", end)
    f.click()
    pg.wait_for_timeout(300)
    pg.keyboard.press("Control+A")
    pg.keyboard.type(day.replace("-", ""))
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(700)
    got = pg.evaluate(f"() => ymd(S.model.raw.Assignment.find(a => a.__row === {keep}).assign_end_date)")
    st = pg.evaluate("() => [el('cal').hidden, document.activeElement.tagName]")
    check(got == day and st[0] and st[1] != "INPUT",
          "ENTER IN A DATE BOX WRITES IT AND LEAVES THE BOX — the calendar closed", f"{got}, {st}")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)

    # ------------------------------------------------------------------ 2
    print("\n2. a Save that grows a project into a month a manual figure lacks")

    def grow(pg):
        """A period added past the end of a project one of whose people is stated by hand."""
        pid = pg.evaluate("""() => Object.keys(S.model.projects).find(p => (S.model.periods[p] || []).length
            && S.model.assignments.some(a => a.project_id === p && !a.assign_end_date
               && S.model.isManual('assignment', a.assignment_id)))""")
        last = pg.evaluate("p => ymd(S.model.periods[p][S.model.periods[p].length - 1].period_end)", pid)
        span = pg.evaluate("""w => { const a = new Date(w + 'T00:00:00Z'), b = new Date(w + 'T00:00:00Z');
            a.setUTCDate(a.getUTCDate() + 1); b.setUTCDate(b.getUTCDate() + 30); return [ymd(a), ymd(b)]; }""", last)
        pg.evaluate("p => openCard('project', p)", pid)
        pg.wait_for_timeout(700)
        pg.click("#cardBody [data-cardadd='ProjectPeriod']")
        pg.wait_for_timeout(600)
        row = int(pg.evaluate("() => document.activeElement.dataset.row"))
        name = pg.evaluate("p => S.model.periods[p][S.model.periods[p].length - 1].period_name", pid)
        pg.keyboard.type("After close-out (extra)")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(400)
        for col, val in (("period_start", span[0]), ("period_end", span[1]), ("weight", "1")):
            c = pg.locator(f"#cardBody td[contenteditable='true'][data-sheet='ProjectPeriod']"
                           f"[data-row='{row}'][data-col='{col}']")
            c.click()
            pg.wait_for_timeout(150)
            pg.keyboard.press("Control+A")
            pg.keyboard.type(val)
            pg.keyboard.press("Enter")
            pg.wait_for_timeout(400)
        return pid, span, name

    load(pg)
    check(pg.evaluate("() => ruleClass('V-31')") == "conditional", "V-31 IS CONDITIONAL")
    end0 = None
    pid2, span, _ = grow(pg)
    end0 = pg.evaluate("p => ymd(S.model.projects[p].end_date)", pid2)
    pending0 = pg.evaluate("() => S.pending.length")
    pg.click("#cardSave")
    pg.wait_for_timeout(900)
    body = pg.evaluate("() => el('confirm').open ? el('cfBody').textContent : ''")
    check("V-31" in body and span[0][:7] in body,
          "SAVE NAMES V-31 AND ASKS — the month the project grows into, by name", span[0][:7])
    pg.click("#cfNo")
    pg.wait_for_timeout(600)
    check(pg.evaluate("p => ymd(S.model.projects[p].end_date)", pid2) == end0
          and pg.evaluate("() => S.pending.length") == pending0,
          "'Go back' saves nothing — the project's end is where it was", end0)
    pg.click("#cardSave")
    pg.wait_for_timeout(900)
    pg.click("#cfYes")
    pg.wait_for_timeout(1000)
    v31 = pg.evaluate("""p => issues().filter(i => i.rule === 'V-31' && i.msg.includes(p.slice(0, 7)))
        .map(i => ({level: i.lv, quick: issueQuick(i), msg: i.msg}))""", span[0])
    check(pg.evaluate("p => ymd(S.model.projects[p].end_date)", pid2) == span[1]
          and len(v31) == 1 and v31[0]["level"] == "keep",
          "'SAVE ANYWAY' SAVES, AND THE ISSUE IS MAY KEEP", f"{pid2} to {span[1]}")
    check(v31 and "estfill" in v31[0]["quick"] and "Fill missing month" in v31[0]["quick"]
          and "fill it from the calculation" in v31[0]["msg"],
          "and Data issues offers to fill the month from the calculation, as its message says")
    pg.click("#cardClose")
    pg.wait_for_timeout(300)
    pg.evaluate("""m => { const it = issues().find(i => i.rule === 'V-31' && i.msg.includes(m));
        const box = document.createElement('div'); box.innerHTML = issueQuick(it); document.body.appendChild(box);
        box.querySelector('[data-act=estfill]').click(); box.remove(); }""", span[0][:7])
    pg.wait_for_timeout(900)
    left = pg.evaluate("m => S.model.findings.filter(f => f.rule === 'V-31' && f.msg.includes(m)).length", span[0][:7])
    filled = pg.evaluate("m => S.model.raw.MonthlyEstimate.filter(r => r.month === m).length", span[0][:7])
    check(left == 0 and filled >= 1, "FILLING IT TAKES THE MONTH FROM THE CALCULATION, AND THE ISSUE GOES",
          f"{filled} figure(s) for {span[0][:7]}")

    load(pg)
    pg.evaluate("() => { RULE_CLASS['V-31'] = 'must'; }")
    grow(pg)
    pg.click("#cardSave")
    pg.wait_for_timeout(900)
    body = pg.evaluate("() => el('confirm').open ? el('cfBody').textContent : ''")
    check("V-31" not in body, "   (with V-31 a must again, Save asks only about the period — V-31 goes through "
          "unasked, as reported — so the check above can fail)")

    check(not errors, "no uncaught errors in the page", "; ".join(errors[:2]))
    js = pg.evaluate("() => { RULE_CLASS['V-31'] = 'conditional'; "
                     "return ['V-03', 'V-15', 'V-23', 'V-31', 'V-32', 'V-36'].map(ruleClass); }")
    b.close()

# ------------------------------------------------------------------ 3
print("\n3. the Python reference")
py = [prap_io.rule_class(r) for r in ["V-03", "V-15", "V-23", "V-31", "V-32", "V-36"]]
check(py == js and prap_io.rule_class("V-31") == "conditional",
      "THE PYTHON REFERENCE CLASSES V-31 AS THE APPLICATION DOES", str(py))

print()
print("FAILURES: " + (", ".join(fails) if fails else "none"))
sys.exit(1 if fails else 0)
