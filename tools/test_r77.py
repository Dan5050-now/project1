"""The team dialog keeps the caret where it was going (R-77), and the Python reference's
class register matches the application's.

Found finishing R-75, which made the team dialog's From and To typed boxes that take
yyyymmdd: every change there redraws the dialog - the loads beside the names move with
it - and the field the focus was on its way to was redrawn with the rest. A date typed
and Tab, a click into the next field, a new role chosen from its list: each left the
caret nowhere, and the next keys went to the page. A card's cells had the same fault put
right at R-69.

What is checked, with the fault put back where a guard could pass without working:

  * Typed as yyyymmdd and Tab: written, and the caret is in To, with its calendar open;
    the same from To to Weight; Shift+Tab goes back. The field the caret is in is a NEW
    copy - the one it was going to was redrawn away - so without the restore there would
    be nowhere for it to be, and the check can fail.
  * A click into another field after a change, in the same row and in another: the caret
    is there.
  * A role chosen from its list: the list keeps the caret, and Tab goes on from it.
  * A day picked from the calendar is written and does not take the caret back - which
    would open the calendar again.
  * The Python reference classes V-36 as the application does.

    python tools/test_r77.py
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


CARET = """() => { const a = document.activeElement;
  return {tag: a.tagName, tm: a.dataset.tm || a.id || '', row: a.dataset.row || '', live: a.isConnected,
          fresh: a.isConnected && !a.__old, cal: !el('cal').hidden}; }"""


def value(pg, row, col):
    return pg.evaluate(f"() => {{ const a = S.model.raw.Assignment.find(x => x.__row === {row}); "
                       f"const v = a['{col}']; return v instanceof Date ? ymd(v) : v; }}")


def shift(pg, day, n):
    return pg.evaluate("([w, n]) => { const d = new Date(w + 'T00:00:00Z'); d.setUTCDate(d.getUTCDate() + n); "
                       "return ymd(d); }", [day, n])


def mark_old(pg):
    """Tag every field the dialog has now, so a field met afterwards can be told apart."""
    pg.evaluate("() => document.querySelectorAll('#teamBody input, #teamBody select').forEach(x => x.__old = true)")


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, headless=True)
    pg = b.new_page(viewport={"width": 1500, "height": 950})
    pg.set_default_timeout(25000)
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("dialog", lambda d: d.accept())
    pg.goto(APP)
    pg.wait_for_timeout(300)
    pg.set_input_files("#picker", str(DUMMY))
    pg.wait_for_function("() => typeof S !== 'undefined' && S.model && S.model.raw", timeout=30000)
    pg.wait_for_timeout(1500)
    pg.evaluate("() => openCard('project', 'PRJ-001')")
    pg.wait_for_timeout(700)
    pg.click("#cardBody [data-team='PRJ-001']")
    pg.wait_for_timeout(700)
    rows = pg.evaluate("() => [...document.querySelectorAll(\"#teamBody input[data-tm='assign_start_date']\")]"
                       ".map(x => +x.dataset.row)")
    r0, r1 = rows[0], rows[1]
    box = lambda col, row: pg.locator(f"#teamBody [data-tm='{col}'][data-row='{row}']")

    # ------------------------------------------------------------------ 1
    print("\n1. typed, then Tab")
    start = value(pg, r0, "assign_start_date") or pg.evaluate("() => ymd(S.model.projects['PRJ-001'].start_date)")
    end = value(pg, r0, "assign_end_date") or pg.evaluate("() => ymd(S.model.projects['PRJ-001'].end_date)")
    s1, e1 = shift(pg, start, 1), shift(pg, end, -1)
    box("assign_start_date", r0).click()
    pg.wait_for_timeout(200)
    mark_old(pg)
    pg.keyboard.press("Control+A")
    pg.keyboard.type(s1.replace("-", ""))
    pg.keyboard.press("Tab")
    pg.wait_for_timeout(600)
    c = pg.evaluate(CARET)
    check(value(pg, r0, "assign_start_date") == s1 and c["tm"] == "assign_end_date" and c["row"] == str(r0)
          and c["cal"], "TYPED AS YYYYMMDD AND TAB: WRITTEN, AND THE CARET IS IN TO — its calendar open", str(c))
    check(c["fresh"], "   on a NEW copy of To — the one it was going to was redrawn away, so without the "
          "restore there was nowhere for it to be, and the check above can fail")
    mark_old(pg)
    pg.keyboard.press("Control+A")
    pg.keyboard.type(e1.replace("-", ""))
    pg.keyboard.press("Tab")
    pg.wait_for_timeout(600)
    c = pg.evaluate(CARET)
    check(value(pg, r0, "assign_end_date") == e1 and c["tm"] == "person_weight" and c["row"] == str(r0)
          and c["fresh"] and not c["cal"], "and on from To to Weight", str(c))
    w0 = value(pg, r0, "person_weight")
    pg.keyboard.press("Control+A")
    pg.keyboard.type(str(round(float(w0 or 1) + 0.05, 2)))
    pg.keyboard.press("Shift+Tab")
    pg.wait_for_timeout(600)
    c = pg.evaluate(CARET)
    check(c["tm"] == "assign_end_date" and c["row"] == str(r0) and c["live"],
          "SHIFT+TAB GOES BACK — to To", str(c))
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)

    # ------------------------------------------------------------------ 2
    print("\n2. a click into another field")
    box("assign_end_date", r0).click()
    pg.wait_for_timeout(200)
    pg.keyboard.press("Control+A")
    pg.keyboard.type(end.replace("-", ""))
    mark_old(pg)
    box("person_weight", r0).click()
    pg.wait_for_timeout(600)
    c = pg.evaluate(CARET)
    check(value(pg, r0, "assign_end_date") == end and c["tm"] == "person_weight" and c["row"] == str(r0) and c["fresh"],
          "A CLICK INTO WEIGHT AFTER A CHANGE PUTS THE CARET THERE", str(c))
    pg.keyboard.press("Control+A")
    pg.keyboard.type(str(w0 if w0 is not None else 1))
    mark_old(pg)
    box("assign_start_date", r1).click()
    pg.wait_for_timeout(600)
    c = pg.evaluate(CARET)
    check(c["tm"] == "assign_start_date" and c["row"] == str(r1) and c["fresh"] and c["cal"],
          "and a click into another row's From puts it there, with its calendar", str(c))
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)

    # ------------------------------------------------------------------ 3
    # Since R-86 the role is picked from its list or typed (an input with the role list),
    # not chosen from a select: committed with Enter, it keeps the caret all the same.
    print("\n3. a role picked from its list or typed")
    sel = box("role_name", r1)
    cur = sel.input_value()
    other = next(o for o in pg.eval_on_selector_all("#tmRoles option", "es => es.map(e => e.value)") if o != cur)
    sel.click()
    mark_old(pg)
    pg.keyboard.press("Control+A")
    pg.keyboard.type(other)
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(600)
    c = pg.evaluate(CARET)
    check(value(pg, r1, "role_name") == other and c["tag"] == "INPUT" and c["tm"] == "role_name"
          and c["row"] == str(r1) and c["fresh"], "THE ROLE KEEPS THE CARET — on its new copy", str(c))
    pg.keyboard.press("Tab")
    pg.wait_for_timeout(300)
    c = pg.evaluate(CARET)
    check(c["tm"] == "assign_start_date" and c["row"] == str(r1), "and Tab goes on from it, to From", str(c))
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)

    # ------------------------------------------------------------------ 4
    print("\n4. a day picked from the calendar")
    box("assign_start_date", r1).click()
    pg.wait_for_timeout(300)
    day = pg.locator("#cal .calgrid .d:not(.out)").nth(12)
    v = day.get_attribute("data-d")
    bb = day.bounding_box()
    pg.mouse.click(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
    pg.wait_for_timeout(700)
    c = pg.evaluate(CARET)
    check(value(pg, r1, "assign_start_date") == v and not c["cal"] and c["tm"] != "assign_start_date",
          "A DAY PICKED IS WRITTEN AND DOES NOT TAKE THE CARET BACK — the calendar stays closed", f"{v}, {c}")
    check(pg.evaluate("() => el('teamdlg').open && el('carddlg').open"), "the team dialog and the card stay open")

    check(not errors, "no uncaught errors in the page", "; ".join(errors[:2]))
    js = pg.evaluate("() => ['V-03', 'V-12', 'V-15', 'V-16', 'V-23', 'V-36', 'V-01'].map(ruleClass)")
    b.close()

# ------------------------------------------------------------------ 5
print("\n5. the Python reference's classes")
py = [prap_io.rule_class(r) for r in ["V-03", "V-12", "V-15", "V-16", "V-23", "V-36", "V-01"]]
check(py == js, "THE PYTHON REFERENCE CLASSES EVERY RULE AS THE APPLICATION DOES — V-36 incomplete included",
      f"{py}")

print()
print("FAILURES: " + (", ".join(fails) if fails else "none"))
sys.exit(1 if fails else 0)
