"""A period named as General assumptions does not name it is May keep, not Must fix (R-76).

Asked for from the field: a team may enter a new period on a project with a name that is
not one of the periods on General assumptions. The Data issues tab called that 'Must fix'
- Save was refused until the name was changed. It should be 'May keep': reported, asked
about at Save, and kept if the user says so.

What it was: V-15 - a period_name not in the period set of its project's type - was an
error of class must, so it refused. And on a clinical trial the same row also raised
V-19, no standard weight for that period, again a must. Both had to go: V-15 is now
conditional and says what the name lacks (its months take the 1.00 standard), and V-19
is kept for a LISTED period whose standard is missing, which is still a must. V-15 reads
the period lists on General assumptions, so a name added there is a known period.

What is checked, with the fault put back where a guard could pass without working:

  * A period added in a card with a new name is saved after Save asks - and the issue is
    on the Data issues tab under May keep. With V-15 put back to must, the same Save is
    refused, so that check can fail.
  * The name typed over an existing period's is taken, not refused.
  * No V-19 for the new name; a listed period with its standard taken away still has
    V-19, Must fix. A name added to the period list on General assumptions is no longer
    V-15.
  * A workbook carrying such a name opens with it under May keep - on a clinical trial
    and on an 'Others' project - and no more Must fix than before.
  * The Data issues tab offers the period list for it, not 'derive the periods', which
    would throw the new period away.
  * The Python reference classes and reports it the same way.

    python tools/test_r76.py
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
DUMMY = ROOT / "templates" / "PRAP_SourceData_Dummy_v1.25.xlsx"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="prap_r76_"))
NEW = "Pre-submission"

fails = []


def check(ok, label, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'} {label}{'   ' + detail if detail else ''}")
    if not ok:
        fails.append(label)


def load(pg, path):
    pg.goto(APP)
    pg.wait_for_timeout(300)
    pg.set_input_files("#picker", str(path))
    pg.wait_for_function("() => typeof S !== 'undefined' && S.model && S.model.raw", timeout=30000)
    pg.wait_for_timeout(1500)


ISSUES = """n => S.model.findings.filter(f => String(f.msg).includes(n))
    .map(f => ({rule: f.rule, level: issueLevel(f), refuses: refuses(f), msg: f.msg}))"""
MUST = "() => S.model.findings.filter(f => issueLevel(f) === 'must').length"


def add_period(pg, pid, name, start, end):
    """+ Add on the card's periods, the name typed, then its dates and weight."""
    pg.evaluate("p => openCard('project', p)", pid)
    pg.wait_for_timeout(700)
    pg.click("#cardBody [data-cardadd='ProjectPeriod']")
    pg.wait_for_timeout(600)
    row = int(pg.evaluate("() => document.activeElement.dataset.row"))
    pg.keyboard.type(name)
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(500)
    for col, val in (("period_start", start), ("period_end", end), ("weight", "1")):
        c = pg.locator(f"#cardBody td[contenteditable='true'][data-sheet='ProjectPeriod']"
                       f"[data-row='{row}'][data-col='{col}']")
        c.click()
        pg.wait_for_timeout(150)
        pg.keyboard.press("Control+A")
        pg.keyboard.type(val)
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(500)
    return row


def rewrite(out, sheet, col, match, value):
    wb = load_workbook(DUMMY)
    ws = wb[sheet]
    head = [c.value for c in ws[1]]
    j = head.index(col) + 1
    done = 0
    for r in range(2, ws.max_row + 1):
        if match(dict(zip(head, [c.value for c in ws[r]]))):
            ws.cell(r, j).value = value
            done += 1
            break
    wb.save(out)
    return out, done


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, headless=True)
    pg = b.new_page(viewport={"width": 1500, "height": 950})
    pg.set_default_timeout(25000)
    errors, asked = [], []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("dialog", lambda d: d.accept())
    load(pg, DUMMY)
    must0 = pg.evaluate(MUST)

    # ------------------------------------------------------------------ 1
    print("\n1. a new period, added in a card and saved")
    check(pg.evaluate("() => [ruleClass('V-15'), ruleClass('V-19'), ruleClass('V-03')]")
          == ["conditional", "must", "conditional"],
          "V-15 IS CONDITIONAL — beside V-03; V-19 is still a must")
    # A clinical trial with no figure stated by hand: the new period runs on past the
    # project's last, so Save carries the project's end out to it - which, on a project
    # with manual months, would raise V-31 for the month it gains and muddy the count.
    pid = pg.evaluate("""() => Object.keys(S.model.projects).find(p => CLINICAL_TYPES.has(S.model.projects[p].project_type)
        && (S.model.periods[p] || []).length && !S.model.isManual('project', p)
        && !S.model.assignments.some(a => a.project_id === p && S.model.isManual('assignment', a.assignment_id)))""")
    last = pg.evaluate("p => ymd(S.model.periods[p][S.model.periods[p].length - 1].period_end)", pid)
    span = pg.evaluate("""w => { const a = new Date(w + 'T00:00:00Z'), b = new Date(w + 'T00:00:00Z');
        a.setUTCDate(a.getUTCDate() + 1); b.setUTCDate(b.getUTCDate() + 30); return [ymd(a), ymd(b)]; }""", last)
    row = add_period(pg, pid, NEW, *span)
    pg.click("#cardSave")
    pg.wait_for_timeout(800)
    conf = pg.evaluate("() => ({open: el('confirm').open, body: el('cfBody').textContent})")
    check(conf["open"] and NEW in conf["body"] and "V-15" in conf["body"],
          "SAVE ASKS — the new period named among what will be kept unresolved, not refused",
          conf["body"][:0])
    pg.click("#cfYes")
    pg.wait_for_timeout(900)
    kept = pg.evaluate("r => { const x = S.model.raw.ProjectPeriod.find(o => o.__row === r); "
                       "return x ? [x.period_name, !!x.__new, S.pending.length] : null; }", row)
    names = pg.evaluate("p => S.model.periods[p].map(s => s.period_name)", pid)
    check(kept and kept[0] == NEW and not kept[1] and NEW in names,
          "AND IT IS SAVED — the period is the project's, under its own name", f"{pid}, {span[0]} – {span[1]}")
    its = pg.evaluate(ISSUES, NEW)
    v15 = [i for i in its if i["rule"] == "V-15"]
    check(len(v15) == 1 and v15[0]["level"] == "keep" and not v15[0]["refuses"],
          "THE DATA ISSUES TAB HAS IT UNDER MAY KEEP", v15[0]["level"] if v15 else "-")
    check("1.00" in v15[0]["msg"] and "General assumptions" in v15[0]["msg"] if v15 else False,
          "and says what it lacks: a standard, so its months are calculated at 1.00", (v15[0]["msg"] if v15 else "")[:120])
    check(not [i for i in its if i["rule"] == "V-19"] and pg.evaluate(MUST) == must0,
          "NO V-19 FOR IT, AND NO MORE MUST FIX THAN BEFORE", f"must {pg.evaluate(MUST)} (was {must0})")
    pg.click("#cardClose")
    pg.wait_for_timeout(300)
    pg.click("nav >> text=Data issues")
    pg.wait_for_timeout(900)
    shown = pg.evaluate("""n => { const rows = [...document.querySelectorAll('#t-issues tr, #t-issues .iss')]
        .filter(r => r.textContent.includes(n)); return rows.map(r => r.textContent.replace(/\\s+/g, ' ').slice(0, 160)); }""", NEW)
    check(any("May keep" in s for s in shown) and not any("Must fix" in s for s in shown),
          "and the tab itself shows it as May keep", shown[0][:110] if shown else "not listed")

    # The fault put back: V-15 a must again - the same entry, the same Save, refused.
    load(pg, DUMMY)
    pg.evaluate("() => { RULE_CLASS['V-15'] = 'must'; }")
    add_period(pg, pid, NEW, *span)
    pg.click("#cardSave")
    pg.wait_for_timeout(800)
    said = pg.evaluate("() => el('banner').textContent + ' ' + (el('cardMsg') ? el('cardMsg').textContent : '')")
    check("Save refused" in said and not pg.evaluate("() => el('confirm').open"),
          "   (with V-15 a must again, the same Save is refused — so the checks above can fail)", said.strip()[:80])

    # ------------------------------------------------------------------ 2
    print("\n2. typed over an existing period's name")
    load(pg, DUMMY)
    pg.evaluate("() => openCard('project', 'PRJ-001')")
    pg.wait_for_timeout(700)
    c = pg.locator("#cardBody td[contenteditable='true'][data-sheet='ProjectPeriod'][data-col='period_name']").first
    r0 = int(c.get_attribute("data-row"))
    c.click()
    pg.wait_for_timeout(200)
    pg.keyboard.press("Control+A")
    pg.keyboard.type(NEW)
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(800)
    now = pg.evaluate("r => S.model.raw.ProjectPeriod.find(o => o.__row === r).period_name", r0)
    lv = [i["level"] for i in pg.evaluate(ISSUES, NEW) if i["rule"] == "V-15"]
    check(now == NEW and lv == ["keep"], "THE NAME IS TAKEN, NOT REFUSED — and the issue is May keep", f"{now}, {lv}")

    # ------------------------------------------------------------------ 3
    print("\n3. what V-19 still says, and the period list")
    load(pg, DUMMY)
    st = pg.evaluate("""() => { const p = S.model.projects['PRJ-001'];
        const keep = S.model.raw.PeriodFTEStandard.slice();
        S.model.raw.PeriodFTEStandard = keep.filter(r => !(r.project_type === p.project_type
          && r.clinical_phase === p.clinical_phase && r.period_name === 'Start-up'));
        rebuild(true);
        const out = S.model.findings.filter(f => f.rule === 'V-19' && f.msg.includes('PRJ-001') && f.msg.includes('Start-up'))
          .map(f => issueLevel(f));
        S.model.raw.PeriodFTEStandard = keep; rebuild(true); return out; }""")
    check(st and all(x == "must" for x in st),
          "A LISTED PERIOD WITH ITS STANDARD TAKEN AWAY STILL HAS V-19, MUST FIX", str(st))
    st = pg.evaluate("""n => { const P = S.model.raw.ProjectPeriod.find(r => r.project_id === 'PRJ-001');
        const was = P.period_name; P.period_name = n; rebuild(true);
        const before = S.model.findings.filter(f => f.rule === 'V-15' && f.msg.includes(n)).length;
        S.model.raw.Lists.push({list_name: 'period_name_clinical', value: n, __row: 9999});
        rebuild(true);
        const after = S.model.findings.filter(f => f.rule === 'V-15' && f.msg.includes(n)).length;
        S.model.raw.Lists.pop(); P.period_name = was; rebuild(true); return [before, after]; }""", NEW)
    check(st == [1, 0], "A NAME ADDED TO THE PERIOD LIST ON GENERAL ASSUMPTIONS IS NO LONGER V-15", str(st))

    # ------------------------------------------------------------------ 4
    print("\n4. from a workbook")
    wb1, n1 = rewrite(TMP / "clinical.xlsx", "ProjectPeriod", "period_name",
                      lambda r: r.get("project_id") == "PRJ-001" and r.get("period_name") == "Start-up", NEW)
    load(pg, wb1)
    its = pg.evaluate(ISSUES, NEW)
    check(n1 == 1 and [i["level"] for i in its if i["rule"] == "V-15"] == ["keep"]
          and not [i for i in its if i["rule"] == "V-19"] and pg.evaluate(MUST) == must0,
          "A WORKBOOK WITH SUCH A NAME OPENS WITH IT UNDER MAY KEEP — and no more Must fix", f"must {pg.evaluate(MUST)}")
    quick = pg.evaluate("""n => { const it = issues().find(i => i.rule === 'V-15' && i.msg.includes(n));
        return it ? issueQuick(it) : ''; }""", NEW)
    check("gen-lists" in quick and "Value lists" in quick and "autoper" not in quick,
          "THE DATA ISSUES TAB OFFERS THE PERIOD LIST FOR IT — not 'derive the periods', which would "
          "throw the new period away", quick[:90])
    others = pg.evaluate("() => Object.keys(S.model.projects).find(p => !CLINICAL_TYPES.has(S.model.projects[p].project_type) "
                         "&& (S.model.periods[p] || []).length)")
    wb2, n2 = rewrite(TMP / "others.xlsx", "ProjectPeriod", "period_name",
                      lambda r: r.get("project_id") == others, "Hand-over")
    load(pg, wb2)
    its = pg.evaluate(ISSUES, "Hand-over")
    check(n2 == 1 and [i["level"] for i in its if i["rule"] == "V-15"] == ["keep"]
          and "'Others' project" in its[0]["msg"],
          "and on an 'Others' project the same", others)

    check(not errors, "no uncaught errors in the page", "; ".join(errors[:2]))
    b.close()

# ------------------------------------------------------------------ 5
print("\n5. the Python reference")
M = prap_io.Model(prap_io.read_xlsx(wb1))          # validated as it is built
f15 = [f for f in M.findings if f["rule"] == "V-15" and NEW in f["msg"]]
f19 = [f for f in M.findings if f["rule"] == "V-19" and NEW in f["msg"]]
check(prap_io.rule_class("V-15") == "conditional" and len(f15) == 1 and not prap_io.refuses(f15[0]) and not f19,
      "THE PYTHON REFERENCE CLASSES AND REPORTS IT THE SAME WAY — conditional, no V-19 beside it",
      f"{len(f15)} V-15, {len(f19)} V-19")

print()
print("FAILURES: " + (", ".join(fails) if fails else "none"))
sys.exit(1 if fails else 0)
