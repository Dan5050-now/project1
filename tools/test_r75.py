"""A pick in a card leaves the card where it was; the calendar keeps its size and its
place; a date can be typed as yyyymmdd (R-75).

Reported from the field:

  1. In a project's or a person's card, choosing a value from a value list - or a day
     from the calendar - put the user on another page: the card was gone, and the next
     click landed on whatever was behind it. The card has to stay until the editing is
     done.
  2. The calendar changed size from month to month, and moved with it. Make its size
     and its place fixed - and let a date be typed as yyyymmdd, e.g. 20261130.

Why the card went: the value list and the calendar chose on the PRESS. Choosing commits,
and a commit redraws the card - between the press and the release. A browser sends the
click to what the press and the release have in common, which in a card is the dialog
itself, and a click on the dialog itself was taken for a click on the backdrop.

What is checked, with the fault put back where a guard could pass without working:

  * Every pick in a project and a person card - value lists and calendars - keeps the
    card open on the same record, with the value written. Chosen on the press, as before,
    the click does land on the dialog itself; chosen on the click it lands on the option.
  * The backdrop still closes the card - a press and a release beside it - but a press
    in the card released beside it does not. Escape in a list closes the list only.
  * The calendar is one size and in one place over two years of months, below the cell
    and above it, with the arrows under the pointer and the caret in the cell; six
    weeks every month - with the days outside the month taken out, a four-week and a
    six-week month are different heights, so that check can fail. Those days are faint
    and can be picked.
  * yyyymmdd is a date - typed in a card, steering the calendar, read from a workbook as
    text or as a number, in the weight-override dialog, and in the Python reference;
    a day that does not exist is not one; the same day typed the other way is no change.

    python tools/test_r75.py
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
DUMMY = ROOT / "templates" / "PRAP_SourceData_Dummy_v1.27.xlsx"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="prap_r75_"))

fails = []


def check(ok, label, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'} {label}{'   ' + detail if detail else ''}")
    if not ok:
        fails.append(label)


def cell(pg, sheet, col, nth=0):
    return pg.locator(f"#cardBody td[contenteditable='true'][data-sheet='{sheet}'][data-col='{col}']").nth(nth)


def press_on(pg, loc):
    """A real click - press, release, click - in the middle of what `loc` finds."""
    b = loc.bounding_box()
    pg.mouse.click(b["x"] + b["width"] / 2, b["y"] + b["height"] / 2)


def open_card(pg, kind, rid):
    pg.evaluate("() => { const d = el('carddlg'); if (d && d.open) d.close(); }")
    pg.wait_for_timeout(150)
    pg.evaluate("([k, i]) => openCard(k, i)", [kind, rid])
    pg.wait_for_timeout(700)


def model_value(pg, sheet, row, col):
    return pg.evaluate("""([s, r, c]) => { const x = S.model.raw[s].find(o => o.__row === r);
        const v = x ? x[c] : undefined; return v instanceof Date ? ymd(v) : v; }""", [sheet, row, col])


CAL_STATE = """() => { const c = el('cal'), r = c.getBoundingClientRect(),
    n = c.querySelector('.cnav[data-step="1"]').getBoundingClientRect();
  return {month: c.querySelector('.cmon').textContent, box: [r.left, r.top, r.width, r.height].map(Math.round),
          next: [n.left, n.top].map(Math.round), days: c.querySelectorAll('.calgrid .d').length,
          out: c.querySelectorAll('.calgrid .d.out').length, hidden: c.hidden,
          caret: document.activeElement && document.activeElement.dataset.col}; }"""


def rewrite(src, out, edits):
    """A copy of a workbook with some date cells written another way: {sheet: (col, fn)}."""
    wb = load_workbook(src)
    for sheet, (col, fn) in edits.items():
        ws = wb[sheet]
        head = [c.value for c in ws[1]]
        j = head.index(col) + 1
        for r in range(2, ws.max_row + 1):
            c = ws.cell(r, j)
            if c.value is not None:
                c.value = fn(c.value)
                c.number_format = "General"
    wb.save(out)
    return out


def load(pg, path):
    pg.goto(APP)
    pg.wait_for_timeout(300)
    pg.set_input_files("#picker", str(path))
    pg.wait_for_function("() => typeof S !== 'undefined' && S.model && S.model.raw", timeout=30000)
    pg.wait_for_timeout(1500)
    # Since R-82 a card lists only the milestones inside the horizon. This test needs
    # every milestone of PRJ-001 on screen, so it shows the whole span first.
    pg.click("#fAll")
    pg.wait_for_timeout(900)


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, headless=True)
    pg = b.new_page(viewport={"width": 1500, "height": 950})
    pg.set_default_timeout(25000)
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("dialog", lambda d: d.accept())
    load(pg, DUMMY)

    # ------------------------------------------------------------------ 1
    print("\n1. a pick in a card leaves the card where it was")
    trials = [("project", "PRJ-001", "Assignment", "role_name", 0, "list"),
              ("project", "PRJ-001", "Milestone", "milestone_name", 1, "list"),
              ("project", "PRJ-001", "Project", "status", 0, "list"),
              ("project", "PRJ-001", "ProjectPeriod", "period_highlight", 0, "list"),
              ("project", "PRJ-001", "Assignment", "assign_start_date", 0, "calendar"),
              ("project", "PRJ-001", "Milestone", "milestone_date", 1, "calendar"),
              ("project", "PRJ-001", "Project", "start_date", 0, "calendar"),
              ("person", "PSN-001", "Assignment", "role_name", 0, "list"),
              ("person", "PSN-001", "Person", "department", 0, "list"),
              ("person", "PSN-001", "Assignment", "assign_end_date", 1, "calendar")]
    stayed, wrote, where = [], [], []
    for kind, rid, sheet, col, nth, how in trials:
        open_card(pg, kind, rid)
        td = cell(pg, sheet, col, nth)
        td.scroll_into_view_if_needed()
        row = int(td.get_attribute("data-row"))
        was = model_value(pg, sheet, row, col)
        td.click()
        pg.wait_for_timeout(350)
        if how == "list":
            opts = pg.locator("#sugg:not([hidden]) .s")
            pick = next(o for o in (opts.nth(i) for i in range(min(opts.count(), 8)))
                        if o.get_attribute("data-v") != (was or ""))
            v = pick.get_attribute("data-v")
        else:
            days = pg.locator("#cal:not([hidden]) .calgrid .d:not(.out)")
            pick = next(d for d in (days.nth(i) for i in (14, 15, 16)) if d.get_attribute("data-d") != was)
            v = pick.get_attribute("data-d")
        press_on(pg, pick)
        pg.wait_for_timeout(700)
        now = pg.evaluate("() => [el('carddlg').open, CARD && CARD.kind, CARD && CARD.id]")
        stayed.append(now == [True, kind, rid])
        got = model_value(pg, sheet, row, col)
        wrote.append(str(got) == v)
        where.append(f"{kind} {sheet}.{col}: {'stayed' if now == [True, kind, rid] else 'LEFT'}, {was} → {got}")
    check(all(stayed), "EVERY PICK — FOUR VALUE LISTS AND THREE CALENDARS IN A PROJECT'S CARD, TWO LISTS "
          "AND A CALENDAR IN A PERSON'S — LEAVES THE CARD OPEN ON THE SAME RECORD",
          f"{sum(stayed)} of {len(stayed)}")
    check(all(wrote), "and the value picked is the value written", "; ".join(w for w, ok in zip(where, wrote) if not ok))

    # Where the click goes. Chosen on the click, at the option; chosen on the press - the
    # old way, put back for one pick - at the dialog itself, which the old check took for
    # its backdrop. So the click-target check below can fail.
    def click_target(old):
        open_card(pg, "project", "PRJ-001")
        td = cell(pg, "Project", "status")
        td.click()
        pg.wait_for_timeout(300)
        pg.evaluate("""old => { window.__tgt = null;
            el('carddlg').addEventListener('click', e => { window.__tgt = e.target === el('carddlg') ? 'the dialog'
              : e.target.closest('.s') ? 'the option' : e.target.className || e.target.tagName; }, {once: true});
            if (old) el('sugg').addEventListener('mousedown', e => { const s = e.target.closest('.s');
              if (!s) return; e.preventDefault(); e.stopImmediatePropagation();
              const td = document.activeElement; SUGG.close(); td.textContent = s.dataset.v; td.blur(); },
              {capture: true, once: true}); }""", old)
        opts = pg.locator("#sugg:not([hidden]) .s")
        press_on(pg, opts.nth(2))
        pg.wait_for_timeout(600)
        return pg.evaluate("() => [window.__tgt, el('carddlg').open]")
    new_t, old_t = click_target(False), click_target(True)
    check(new_t == ["the option", True] and old_t[0] == "the dialog",
          "THE CLICK OF A PICK GOES TO THE OPTION — chosen on the press, as before, it went to the dialog "
          "itself, so the check can fail", f"now {new_t[0]}; the old way {old_t[0]}")
    check(old_t[1], "and even then the card stays: it closes only for a press and a release beside it")

    # ------------------------------------------------------------------ 2
    print("\n2. what still closes the card, and what does not")
    open_card(pg, "project", "PRJ-001")
    r = pg.evaluate("() => { const r = el('carddlg').getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }")
    pg.mouse.move(r[0] + 40, r[1] + 120)
    pg.mouse.down()
    pg.mouse.move(6, 540, steps=4)
    pg.mouse.up()
    pg.wait_for_timeout(300)
    dragged = pg.evaluate("() => el('carddlg').open")
    pg.mouse.click(6, 540)
    pg.wait_for_timeout(300)
    check(dragged and not pg.evaluate("() => el('carddlg').open"),
          "A PRESS IN THE CARD RELEASED BESIDE IT LEAVES IT OPEN; A CLICK BESIDE IT CLOSES IT")
    open_card(pg, "project", "PRJ-001")
    cell(pg, "Project", "status").click()
    pg.wait_for_timeout(300)
    lst = pg.evaluate("() => !el('sugg').hidden")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    a = pg.evaluate("() => [el('sugg').hidden, el('carddlg').open]")
    cell(pg, "Project", "start_date").click()
    pg.wait_for_timeout(300)
    cal = pg.evaluate("() => !el('cal').hidden")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    c = pg.evaluate("() => [el('cal').hidden, el('carddlg').open]")
    check(lst and cal and a == [True, True] and c == [True, True],
          "Escape in a value list or a calendar closes the list or the calendar, not the card")

    # ------------------------------------------------------------------ 3
    print("\n3. the calendar keeps its size and its place")
    open_card(pg, "project", "PRJ-001")
    td = cell(pg, "Project", "start_date")
    td.scroll_into_view_if_needed()
    td.click()
    pg.wait_for_timeout(300)
    pg.keyboard.press("Control+A")
    pg.keyboard.type("2026-07-15")              # from July 2026: Feb 2027 (four weeks) and
    pg.wait_for_timeout(300)                     # August 2026 (six) are both on the way
    seen = []
    for _ in range(24):
        seen.append(pg.evaluate(CAL_STATE))
        press_on(pg, pg.locator("#cal .cnav[data-step='1']"))
        pg.wait_for_timeout(50)
    months = [s["month"] for s in seen]
    check(len(set(months)) == 24 and "February 2027" in months and "August 2026" in months,
          "two years of months, stepped with the arrow", f"{months[0]} … {months[-1]}")
    check(len({tuple(s["box"]) for s in seen}) == 1 and len({tuple(s["next"]) for s in seen}) == 1,
          "THE PANEL IS ONE SIZE AND IN ONE PLACE EVERY MONTH — the arrow stays under the pointer",
          f"{seen[0]['box']}")
    check(all(s["days"] == 42 for s in seen) and all(s["caret"] == "start_date" for s in seen),
          "six weeks every month, and the caret stays in the cell")
    heights = pg.evaluate("""() => { const c = el('cal'), out = {};
        for (const m of ['2027-02-10', '2026-08-10']){ const td = document.activeElement;
          td.textContent = m; td.dispatchEvent(new InputEvent('input', {bubbles: true}));
          c.querySelectorAll('.d.out').forEach(b => b.remove()); out[m] = c.getBoundingClientRect().height; }
        return out; }""")
    check(heights["2027-02-10"] != heights["2026-08-10"],
          "   (with the days outside the month taken out, a four-week and a six-week month are different "
          "heights, so the check above can fail)", str(heights))
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)

    # Low in the window, it opens above the cell - and stays there.
    open_card(pg, "project", "PRJ-001")
    pg.evaluate("""() => { const t = [...document.querySelectorAll("#cardBody td[contenteditable='true'][data-col='milestone_date']")][5];
        const b = el('cardBody'); b.scrollTop -= (innerHeight - 120 - t.getBoundingClientRect().bottom); }""")
    pg.wait_for_timeout(200)
    low = cell(pg, "Milestone", "milestone_date", 5)
    low.click()
    pg.wait_for_timeout(300)
    lr = low.bounding_box()
    above = []
    for _ in range(14):
        above.append(pg.evaluate(CAL_STATE))
        press_on(pg, pg.locator("#cal .cnav[data-step='-1']"))
        pg.wait_for_timeout(50)
    check(above[0]["box"][1] + above[0]["box"][3] <= lr["y"] and len({tuple(s["box"]) for s in above}) == 1,
          "LOW IN THE WINDOW IT OPENS ABOVE THE CELL AND STAYS THERE, month after month",
          f"cell top {lr['y']:.0f}, panel {above[0]['box']}")
    check(pg.evaluate("() => el('carddlg').open && CARD && CARD.id") == "PRJ-001",
          "and stepping the months leaves the card open")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)

    # The days either side of the month: faint, and they can be picked.
    open_card(pg, "project", "PRJ-001")
    td = cell(pg, "Milestone", "milestone_date", 1)
    row = int(td.get_attribute("data-row"))
    td.click()
    pg.wait_for_timeout(300)
    out = pg.locator("#cal .calgrid .d.out").last
    v = out.get_attribute("data-d")
    look = pg.evaluate("""() => { const o = el('cal').querySelector('.d.out'), i = el('cal').querySelector('.d:not(.out):not(.on):not(.today)');
        return [getComputedStyle(o).color, getComputedStyle(i).color]; }""")
    press_on(pg, out)
    pg.wait_for_timeout(700)
    check(look[0] != look[1] and model_value(pg, "Milestone", row, "milestone_date") == v
          and pg.evaluate("() => el('carddlg').open"),
          "THE DAYS EITHER SIDE OF THE MONTH ARE FAINT, AND PICKING ONE WRITES IT", f"{v}")

    # ------------------------------------------------------------------ 4
    print("\n4. yyyymmdd")
    got = pg.evaluate("""() => [['20261130'], [' 20261130 '], [20261130], ['2026-11-30'], [45658],
        ['20260230'], ['20261301'], ['20261100'], ['2026113'], ['202611300'], ['01012026'], [20260230]]
        .map(([v]) => { const d = parseDate(v); return d instanceof Date ? ymd(d) : String(d); })""")
    check(got == ["2026-11-30", "2026-11-30", "2026-11-30", "2026-11-30", "2025-01-01",
                  "undefined", "undefined", "undefined", "undefined", "undefined", "undefined", "undefined"],
          "YYYYMMDD IS A DATE — as text or as a number; a day that does not exist is not; serials and "
          "yyyy-mm-dd read as before", str(got))
    open_card(pg, "project", "PRJ-001")
    td = cell(pg, "Project", "start_date")
    row = int(td.get_attribute("data-row"))
    was = model_value(pg, "Project", row, "start_date")
    y, m = int(was[:4]), int(was[5:7])
    y2, m2 = (y, m - 2) if m > 2 else (y - 1, m + 10)
    typed = f"{y2}{m2:02d}14"
    td.click()
    pg.wait_for_timeout(300)
    pg.keyboard.press("Control+A")
    pg.keyboard.type(typed)
    pg.wait_for_timeout(300)
    st = pg.evaluate("() => [el('cal').querySelector('.cmon').textContent, (el('cal').querySelector('.d.on') || {}).dataset]")
    want = f"{y2}-{m2:02d}-14"
    check(st[1] and st[1].get("d") == want,
          "TYPED AS YYYYMMDD, THE CALENDAR FOLLOWS IT — that month, that day marked", f"{typed} → {st[0]}")
    pending = pg.evaluate("() => S.pending.length")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(700)
    shown = cell(pg, "Project", "start_date").inner_text()
    check(model_value(pg, "Project", row, "start_date") == want and shown == want
          and pg.evaluate("() => S.pending.length") == pending + 1 and pg.evaluate("() => el('carddlg').open"),
          "AND ENTER WRITES IT — the date, shown as yyyy-mm-dd, one change, the card still open",
          f"{typed} → {shown}")
    cell(pg, "Project", "start_date").click()
    pg.wait_for_timeout(250)
    pg.keyboard.press("Control+A")
    pg.keyboard.type(typed)
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(600)
    check(pg.evaluate("() => S.pending.length") == pending + 1 and cell(pg, "Project", "start_date").inner_text() == want,
          "the same day typed the other way is not a change — nothing recorded, the cell as it was")
    cell(pg, "Project", "start_date").click()
    pg.wait_for_timeout(250)
    pg.keyboard.press("Control+A")
    pg.keyboard.type(f"{y2}0230")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(600)
    said = pg.evaluate("() => el('banner').textContent + ' ' + (el('cardMsg') ? el('cardMsg').textContent : '')")
    check(model_value(pg, "Project", row, "start_date") == want and "is not a date" in said
          and "yyyymmdd" in said,
          "A DAY THAT DOES NOT EXIST IS REFUSED, and says how a date is written", said.strip()[:90])
    cell(pg, "Project", "start_date").click()
    pg.wait_for_timeout(250)
    hint = pg.inner_text("#cal .calfoot .hint")
    check("YYYY-MM-DD" in hint and "YYYYMMDD" in hint, "the calendar says both ways", hint.replace("\n", " "))
    pg.keyboard.press("Escape")
    ppw = pg.evaluate("() => [ppwDate('20270101', false), ppwDate('20270630', true), ppwDate('20270631', true)]"
                      ".map(d => d instanceof Date ? ymd(d) : String(d))")
    check(ppw == ["2027-01-01", "2027-06-30", "undefined"],
          "and the weight-override dialog takes it too", str(ppw))

    # From a workbook: the dates written as yyyymmdd - as text on one sheet, as numbers on
    # another - read as the very same plan.
    def ymd8(v):
        return int(v.strftime("%Y%m%d")) if hasattr(v, "strftime") else v
    alt = rewrite(DUMMY, TMP / "basic.xlsx", {"Project": ("start_date", lambda v: str(ymd8(v))),
                                               "Milestone": ("milestone_date", ymd8)})
    PLAN = """() => JSON.stringify({p: S.model.raw.Project.map(r => ymd(r.start_date)),
        m: S.model.raw.Milestone.map(r => ymd(r.milestone_date)),
        f: S.model.findings.map(f => f.rule + ' ' + f.msg).sort()})"""
    load(pg, DUMMY)
    base = pg.evaluate(PLAN)
    load(pg, alt)
    again = pg.evaluate(PLAN)
    check(base == again and len(base) > 200,
          "A WORKBOOK WITH ITS DATES WRITTEN YYYYMMDD — as text, and as numbers — READS AS THE SAME PLAN",
          "every start date, every milestone date and every finding the same")
    bad = rewrite(DUMMY, TMP / "bad.xlsx", {"Project": ("start_date", lambda v: "20260230")})
    load(pg, bad)
    f = pg.evaluate("() => S.model.findings.filter(f => f.rule === 'V-00' && /20260230/.test(f.msg)).map(f => f.msg)")
    check(len(f) > 0 and "yyyymmdd" in f[0], "and one that names a day that does not exist is reported",
          (f[0] if f else "")[:80])

    # ------------------------------------------------------------------ 5
    print("\n5. the team dialog's dates — the same calendar, the same typing")
    load(pg, DUMMY)
    open_card(pg, "project", "PRJ-001")
    pg.click("#cardBody [data-team='PRJ-001']")
    pg.wait_for_timeout(700)
    first = pg.locator("#teamBody input[data-tm='assign_start_date']").first
    row = int(first.get_attribute("data-row"))
    first.click()
    pg.wait_for_timeout(350)
    st = pg.evaluate(CAL_STATE)
    kind = pg.evaluate("() => [document.querySelector(\"#teamBody input[data-tm='assign_start_date']\").type, "
                       "el('cal').parentNode.id]")
    check(not st["hidden"] and st["box"][2:] == seen[0]["box"][2:] and st["days"] == 42 and kind == ["text", "teamdlg"],
          "FROM AND TO IN THE TEAM DIALOG OPEN THE SAME CALENDAR, THE SAME SIZE — no longer the browser's own",
          f"{st['box'][2:]} in #{kind[1]}")
    was = model_value(pg, "Assignment", row, "assign_start_date")
    pg.evaluate("""() => { const d = el('cal').querySelector('.d.on'); window.__on = d ? d.dataset.d : null; }""")
    nxt = pg.evaluate("w => { const d = new Date(w + 'T00:00:00Z'); d.setUTCDate(d.getUTCDate() + 1); return ymd(d); }", was)
    pg.keyboard.press("Control+A")
    pg.keyboard.type(nxt.replace("-", ""))
    pg.keyboard.press("Tab")
    pg.wait_for_timeout(800)
    shown = pg.locator(f"#teamBody input[data-tm='assign_start_date'][data-row='{row}']").input_value()
    check(model_value(pg, "Assignment", row, "assign_start_date") == nxt and shown == nxt,
          "TYPED AS YYYYMMDD THERE, IT IS WRITTEN — and shown as yyyy-mm-dd", f"{nxt.replace('-', '')} → {shown}")
    # Closed, or - since R-77 gives the caret to the field it was going to - open on THAT
    # field's new copy; never left serving the field the redraw removed.
    check(pg.evaluate("() => el('cal').hidden || (CAL.owns(document.activeElement) "
                      "&& document.activeElement.isConnected)"),
          "and the calendar does not stay behind over the rows the change redrew — closed, or "
          "open on the field the caret went on to")
    first = pg.locator(f"#teamBody input[data-tm='assign_start_date'][data-row='{row}']")
    first.click()
    pg.wait_for_timeout(350)
    day = pg.locator("#cal .calgrid .d:not(.out)").nth(9)
    v = day.get_attribute("data-d")
    press_on(pg, day)
    pg.wait_for_timeout(800)
    check(model_value(pg, "Assignment", row, "assign_start_date") == v
          and pg.evaluate("() => el('teamdlg').open && el('carddlg').open"),
          "A DAY PICKED THERE IS WRITTEN, and the team dialog and the card under it stay open", v)
    pg.select_option("#tmP", index=1)
    pg.fill("#tmR", pg.eval_on_selector_all("#tmRoles option", "es => es.map(e => e.value)")[0])   # pick or type (R-86)
    span = pg.evaluate("() => [ymd(S.model.projects['PRJ-001'].start_date), ymd(S.model.projects['PRJ-001'].end_date)]")
    a_from = pg.evaluate("s => { const d = new Date(s + 'T00:00:00Z'); d.setUTCDate(d.getUTCDate() + 20); return ymd(d); }", span[0])
    a_to = pg.evaluate("s => { const d = new Date(s + 'T00:00:00Z'); d.setUTCDate(d.getUTCDate() - 20); return ymd(d); }", span[1])
    pg.fill("#tmF", a_from.replace("-", ""))
    pg.fill("#tmT", a_to.replace("-", ""))
    n0 = pg.evaluate("() => S.model.raw.Assignment.length")
    pg.click("#teamBody [data-tmadd]")
    pg.wait_for_timeout(900)
    new = pg.evaluate("() => { const a = S.model.raw.Assignment[S.model.raw.Assignment.length - 1]; "
                      "return [S.model.raw.Assignment.length, ymd(a.assign_start_date), ymd(a.assign_end_date)]; }")
    check(new == [n0 + 1, a_from, a_to],
          "AND 'ADD SOMEBODY' TAKES ITS FROM AND TO AS YYYYMMDD", f"{a_from} – {a_to}")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)

    # The Python reference reads them the same way.
    py = []
    for v in ["20261130", 20261130, 20261130.0, "2026-11-30", 45658]:
        py.append(str(prap_io._as_date(v, "x")))
    for v in ["20260230", 20260230, "01012026"]:
        try:
            py.append(str(prap_io._as_date(v, "x")))
        except prap_io.Problem:
            py.append("refused")
    check(py == ["2026-11-30"] * 4 + ["2025-01-01", "refused", "refused", "refused"],
          "THE PYTHON REFERENCE READS YYYYMMDD THE SAME WAY", str(py))

    check(not errors, "no uncaught errors in the page", "; ".join(errors[:2]))
    b.close()

print()
print("FAILURES: " + (", ".join(fails) if fails else "none"))
sys.exit(1 if fails else 0)
