"""Five requests from the field (R-72).

  1. The band at the top - the issues found and the save controls - took room from the
     page under it. Folded by default: one row with how many issues MUST BE FIXED, MAY
     BE KEPT or are WARNINGS, and the save controls; Details opens the rest.
  2. Data issues comes before General assumptions.
  3. The source-data tabs carry their number of projects and people, as Data issues does.
  4. Every section's explanation is at its foot, folded until it is asked for.
  5. One weight override for all of a person's assignments over a stretch of months -
     part-time for six months is one edit, not one per project.

What is checked, with the fault put back where a guard could pass without working:

  * Folded: one row, the three counts are the Data issues tab's own, the save controls
    are in it and the long sentences are not; each count opens its level on Data issues;
    Details opens the band and it stays open, across a reload, until folded again. A
    message still reaches a reader of the folded band - floating under it, over the
    page rather than pushing it down, held while pointed at, and closed by its x.
  * The tab order, and the counts - the whole plan's, and 'shown/all' under a filter.
  * Every section on every tab has its explanation at its foot, folded; nothing is lost
    on the way; one opened stays open through a redraw.
  * The override for every assignment: shown before it is written; Cancel writes
    nothing; Apply - since R-79 - keeps ONE row for the person, and the calculation gives
    every assignment the person is on in those months the weight R-72 used to write as a
    window (a multiplied weight multiplies the weight that applied, including another
    window's), leaving the rest and every window already there untouched; two rows of one
    person over the same months are refused (V-06); 'Set' sets.

    python tools/test_r72.py
"""

import pathlib
import sys

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
APP = (ROOT / "app" / "PRAP.html").as_uri()
CHROME = "/opt/pw-browsers/chromium-1194/chrome-linux/chrome"
FIX = ROOT / "templates" / "PRAP_SourceData_Dummy_10x10_v1.19.xlsx"
TABS = ["t-overall", "t-proj", "t-pers", "t-issues", "t-gen", "t-users"]  # R-84: Users after General assumptions

fails = []


def check(ok, label, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'} {label}{'   ' + detail if detail else ''}")
    if not ok:
        fails.append(label)


def load(pg):
    pg.set_input_files("#picker", str(FIX))
    pg.wait_for_timeout(3000)


WINS = """sid => S.model.raw.PersonPeriodWeight.filter(w => S.model.raw.Assignment.some(a =>
    a.assignment_id === w.assignment_id && a.person_id === sid))
  .map(w => [w.assignment_id, ymd(w.period_start), ymd(w.period_end), w.weight_override, w.reason ?? null])
  .sort((a, b) => (a[0] + a[1]).localeCompare(b[0] + b[1]))"""

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, headless=True)
    ctx = b.new_context(viewport={"width": 1500, "height": 950})
    pg = ctx.new_page()
    pg.set_default_timeout(25000)
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("dialog", lambda d: d.accept())
    pg.goto(APP)
    pg.wait_for_timeout(400)
    pg.evaluate("() => { try { localStorage.removeItem('prap.bandOpen'); } catch (e){} }")

    # ------------------------------------------------------------------ 1
    print("\n1. the band, folded")
    load(pg)
    st = pg.evaluate("""() => { const band = el('databand').getBoundingClientRect();
        const vis = id => { const e = el(id); return !!e && e.offsetParent !== null
          && getComputedStyle(e).display !== 'none'; };
        const open = issues().filter(it => !it.acc), n = lv => open.filter(it => it.lv === lv).length;
        return {cls: el('databand').className, h: band.height,
          counts: [el('bmMust').textContent, el('bmKeep').textContent, el('bmWarn').textContent].map(Number),
          want: [n('must'), n('keep'), n('warn')],
          labels: [...document.querySelectorAll('#bandmini .bmc')].map(b => b.textContent.replace(/\\d+/g, '').trim()),
          save: vis('saveBtn') && vis('discardBtn') && vis('editstate') && vis('chgBtn'),
          guide: vis('guide'), flash: el('banner').classList.contains('flash'),
          // fixed in the corner, so it has no offsetParent - shown is drawn, with a size
          bannerShown: getComputedStyle(el('banner')).display !== 'none'
            && el('banner').getBoundingClientRect().height > 0,
          toggle: el('bandToggle').getAttribute('aria-expanded')}; }""")
    check("mini" in st["cls"] and st["h"] <= 56,
          "A PLAN OPEN, THE BAND IS ONE ROW", f"{st['h']:.0f}px")
    check(st["labels"] == ["Must fix", "May keep", "Warning"] and st["counts"] == st["want"],
          "with how many issues must be fixed, may be kept, or are warnings — the Data issues "
          "tab's own counts", str(dict(zip(st["labels"], st["counts"]))))
    check(st["save"] and not st["guide"] and st["toggle"] == "false",
          "and the save controls; the long sentences are not in it")
    check(st["flash"] and st["bannerShown"],
          "THE LOAD'S MESSAGE STILL ARRIVES — in the window's lower right corner")
    corner = pg.evaluate("""() => { const r = el('banner').getBoundingClientRect();
        const tabs = el('tabs').getBoundingClientRect();
        const pe = getComputedStyle(el('banner')).pointerEvents;
        return {bottom: innerHeight - r.bottom, right: innerWidth - r.right, top: r.top,
                clear: r.top > tabs.bottom, pe}; }""")
    check(corner["bottom"] < 40 and corner["right"] < 40 and corner["clear"] and corner["pe"] == "none",
          "clear of the tabs, and a click on it goes through to the page", str(corner))
    nav0 = pg.evaluate("() => el('tabs').getBoundingClientRect().top")
    pg.wait_for_timeout(6500)
    st2 = pg.evaluate("() => ({flash: el('banner').classList.contains('flash'), "
                      "shown: getComputedStyle(el('banner')).display !== 'none', "
                      "nav: el('tabs').getBoundingClientRect().top})")
    check(not st2["flash"] and not st2["shown"] and abs(st2["nav"] - nav0) < 1,
          "for a few seconds, over the page rather than pushing it down", f"tabs at {st2['nav']:.0f}px both times")
    tall = pg.evaluate("() => { const b = el('databand'); b.classList.remove('mini'); "
                       "const h = b.getBoundingClientRect().height; bandState(); return h; }")
    check(tall > st["h"] + 20, "   (unfolded the same band is taller, so the check above can fail)",
          f"{tall:.0f}px")

    # A rejected edit while folded: the reason has to reach the reader.
    pg.click("nav button[data-tab='t-pers']")
    pg.wait_for_timeout(900)
    pg.evaluate("() => showBanner('bad', 'Edit rejected — a test message.')")
    pg.wait_for_timeout(300)
    st = pg.evaluate("() => ({flash: el('banner').classList.contains('flash'), "
                     "text: el('banner').textContent, x: !!document.querySelector('#bannerX')})")
    check(st["flash"] and "Edit rejected" in st["text"] and st["x"],
          "A REJECTED EDIT IS SAID WHILE THE BAND IS FOLDED", st["text"][:40])
    pg.evaluate("() => showBanner('', 'Saved.')")
    pg.wait_for_timeout(200)
    pg.hover("#bannerX")
    pg.wait_for_timeout(7000)            # past the six seconds a plain message is shown
    held = pg.evaluate("el('banner').classList.contains('flash')")
    pg.click("#bannerX")
    pg.wait_for_timeout(300)
    check(held and not pg.evaluate("el('banner').classList.contains('flash')"),
          "held while the pointer is on its close button, and closed by it")

    pg.click("#bmWarn")
    pg.wait_for_timeout(900)
    st = pg.evaluate("""() => ({tab: S.tab, lv: [...S.issueView.lv],
        rows: [...document.querySelectorAll('#t-issues .isst > tbody > tr[class*="lv-"]')]
          .map(tr => [...tr.classList].find(c => c.startsWith('lv-')))})""")
    check(st["tab"] == "t-issues" and st["lv"] == ["warn"] and st["rows"]
          and all(r == "lv-warn" for r in st["rows"]),
          "EACH COUNT OPENS ITS LEVEL ON DATA ISSUES — Warning shows the warnings only",
          f"{len(st['rows'])} rows")

    pg.click("#bandToggle")
    pg.wait_for_timeout(400)
    st = pg.evaluate("""() => ({cls: el('databand').className, exp: el('bandToggle').getAttribute('aria-expanded'),
        banner: getComputedStyle(el('banner')).display !== 'none', guide: !el('guide').hidden
          && getComputedStyle(el('guide')).display !== 'none', text: el('banner').textContent})""")
    check("open" in st["cls"] and st["exp"] == "true" and st["banner"] and st["guide"],
          "DETAILS OPENS IT — the last message and the save guide, under the same row")
    pg.goto(APP)
    pg.wait_for_timeout(400)
    load(pg)
    check("open" in pg.evaluate("el('databand').className"),
          "and it stays open — across a reload — until it is folded again")
    pg.click("#bandToggle")
    pg.wait_for_timeout(300)
    check("mini" in pg.evaluate("el('databand').className"), "Less folds it")

    # ------------------------------------------------------------------ 2, 3
    print("\n2. the tabs")
    st = pg.evaluate("""() => ({order: [...document.querySelectorAll('nav button')].map(b => b.dataset.tab),
        proj: el('projCount').textContent, pers: el('persCount').textContent,
        np: Object.keys(S.model.projects).length, ns: Object.keys(S.model.people).length})""")
    check(st["order"] == TABS, "DATA ISSUES COMES BEFORE GENERAL ASSUMPTIONS", " · ".join(st["order"]))
    check(st["proj"] == str(st["np"]) and st["pers"] == str(st["ns"]),
          "THE SOURCE-DATA TABS SAY HOW MANY PROJECTS AND PEOPLE", f"{st['proj']} · {st['pers']}")
    st = pg.evaluate("""() => { S.f.type = new Set(['NewDrug CT']); renderAll(); showTab(S.tab);
        const r = {proj: el('projCount').textContent, tip: el('projCount').parentNode.dataset.tip,
                   shown: activeProjects().length};
        S.f.type = new Set(); renderAll(); showTab(S.tab); return r; }""")
    check(st["proj"] == f"{st['shown']}/10" and "shown here" in st["tip"],
          "and, filtered, how many of them the tab shows", st["proj"])

    # ------------------------------------------------------------------ 4
    print("\n3. each section's explanation, at its foot")
    caps_total, folded_total, last_ok, closed_ok = 0, 0, True, True
    for t in TABS:
        pg.click(f"nav button[data-tab='{t}']")
        pg.wait_for_timeout(800)
        st = pg.evaluate("""t => { const ps = [...document.querySelectorAll('#' + t + ' .panel')];
            return {left: ps.reduce((n, p) => n + [...p.children].filter(c => c.matches('p.cap')).length, 0),
              folded: ps.filter(p => [...p.children].some(c => c.matches('details.about'))).length,
              last: ps.every(p => { const d = [...p.children].find(c => c.matches('details.about'));
                                    return !d || p.lastElementChild === d; }),
              closed: ps.every(p => { const d = [...p.children].find(c => c.matches('details.about'));
                                      return !d || !d.open; }),
              inside: document.querySelectorAll('#' + t + ' details.about .aboutbody > p.cap').length}; }""", t)
        caps_total += st["left"]
        folded_total += st["folded"]
        last_ok &= st["last"]
        closed_ok &= st["closed"]
        if st["inside"] < st["folded"]:
            last_ok = False
    check(caps_total == 0 and folded_total >= 25 and last_ok and closed_ok,
          "EVERY SECTION ON EVERY TAB HAS ITS EXPLANATION AT ITS FOOT, FOLDED",
          f"{folded_total} sections, {caps_total} explanation(s) left at the top")
    st = pg.evaluate("""() => { const f = el('filterbar');
        return {left: [...f.children].filter(c => c.matches('p.cap')).length,
                last: f.lastElementChild.matches('details.about')}; }""")
    check(st["left"] == 0 and st["last"], "the filter section's too")
    pg.click("nav button[data-tab='t-proj']")
    pg.wait_for_timeout(800)
    txt = pg.evaluate("""() => { const d = document.querySelector("#t-proj [data-panel='projects'] > details.about");
        d.querySelector('summary').click(); return d.querySelector('.aboutbody').textContent; }""")
    pg.wait_for_timeout(200)
    pg.evaluate("() => { renderAll(); showTab(S.tab); }")
    pg.wait_for_timeout(600)
    still = pg.evaluate("""() => { const d = document.querySelector("#t-proj [data-panel='projects'] > details.about");
        return d && d.open && getComputedStyle(d.querySelector('.aboutbody')).display !== 'none'; }""")
    check("editable" in txt and still,
          "opened, it reads as it always did — and stays open through a redraw", txt.strip()[:50])
    lost = pg.evaluate("""() => { renderTab('t-proj');
        return document.querySelectorAll("#t-proj [data-panel='projects'] p.cap").length; }""")
    check(lost == 1, "   (the explanation is moved, not dropped: one in the section, at its foot)")

    # ------------------------------------------------------------------ 5
    print("\n4. one override for all of a person's assignments")
    # Since R-79 the override is KEPT as one row (PersonPeriodWeightAll) and applied by the
    # calculation, rather than written out as a window on every assignment. The weights it
    # gives are the same ones R-72's windows held - checked below month by month, in the
    # same case as before - and the windows already there are now left exactly as they were.
    load(pg)
    sid = "PSN-009"
    # Windows already there: straddling the start, inside, straddling the end, and
    # spanning the whole new window.
    pg.evaluate("""() => { const add = o => { const r = newRow('PersonPeriodWeight', o); delete r.__new; };
        const D = s => new Date(s + 'T00:00:00Z');
        add({assignment_id: 'ASG-015', period_start: D('2027-01-01'), period_end: D('2027-04-30'), weight_override: 0.4, reason: 'before'});
        add({assignment_id: 'ASG-024', period_start: D('2027-05-01'), period_end: D('2027-06-30'), weight_override: 0.3, reason: 'inside'});
        add({assignment_id: 'ASG-039', period_start: D('2027-08-01'), period_end: D('2027-12-31'), weight_override: 0.25, reason: 'after'});
        add({assignment_id: 'ASG-020', period_start: D('2027-01-01'), period_end: D('2027-12-31'), weight_override: 0.5, reason: 'around'});
        rebuild(true); S.selPers = 'PSN-009'; renderAll(); showTab('t-pers'); }""")
    pg.wait_for_timeout(900)
    base_err = pg.evaluate("() => S.model.findings.filter(f => f.sev === 'error').length")
    before = pg.evaluate(WINS, sid)
    pg.click("#t-pers [data-act='ppwall']")
    pg.wait_for_timeout(500)
    pg.fill("#pwFrom", "2027-03")
    pg.fill("#pwTo", "2027-08")
    pg.fill("#pwWhy", "Part-time")
    pg.wait_for_timeout(400)
    pv = pg.evaluate("""() => ({yes: el('pwYes').textContent, dis: el('pwYes').disabled,
        out: [...document.querySelectorAll('#pwBody tr.pwout')].map(tr => tr.querySelector('.tr').textContent),
        rows: document.querySelectorAll('#pwBody tbody tr').length})""")
    check(pv["yes"] == "Apply — 6 assignments" and not pv["dis"] and pv["rows"] == 8
          and sorted(pv["out"]) == ["ASG-005", "ASG-029"],
          "EVERY ASSIGNMENT IS SHOWN FIRST — six covered, and the two the person is not on in "
          "those months left alone", f"{pv['yes']}; left: {', '.join(pv['out'])}")
    pg.click("#pwNo")
    pg.wait_for_timeout(400)
    ALLROWS = """() => S.model.raw.PersonPeriodWeightAll.map(w => [w.person_id, ymd(w.period_start),
        ymd(w.period_end), w.multiply_by ?? null, w.set_to ?? null, w.reason ?? null])"""
    check(pg.evaluate(WINS, sid) == before and pg.evaluate(ALLROWS) == []
          and pg.evaluate("S.pending.length") == 0, "Cancel writes nothing")
    pg.click("#t-pers [data-act='ppwall']")
    pg.wait_for_timeout(400)
    pg.fill("#pwFrom", "2027-03")
    pg.fill("#pwTo", "2027-08")
    pg.fill("#pwWhy", "Part-time")
    pg.wait_for_timeout(300)
    pg.click("#pwYes")
    pg.wait_for_timeout(1200)
    check(pg.evaluate(ALLROWS) == [["PSN-009", "2027-03-01", "2027-08-31", 0.5, None, "Part-time"]]
          and pg.evaluate(WINS, sid) == before,
          "APPLY KEEPS ONE ROW (R-79) — and every window already there is left as it was",
          str(pg.evaluate(ALLROWS)))
    # The weight each assignment has in each month: what R-72 wrote as windows, to the digit.
    W = pg.evaluate("""() => { const o = {};
        for (const l of S.calc.lines) if (l.person_id === 'PSN-009')
          o[l.assignment_id + '|' + ymd(new Date(Date.UTC(Math.floor(l.month / 12), l.month % 12, 1))).slice(0, 7)]
            = l.person_weight;
        return o; }""")
    want = {"ASG-010": {"2027-03": 0.085, "2027-08": 0.085},
            "ASG-034": {"2027-03": 0.07, "2027-08": 0.07},
            "ASG-015": {"2027-02": 0.4, "2027-03": 0.2, "2027-04": 0.2, "2027-05": 0.075,
                        "2027-08": 0.075},
            "ASG-024": {"2027-03": 0.09, "2027-04": 0.09, "2027-05": 0.15, "2027-06": 0.15,
                        "2027-07": 0.09, "2027-08": 0.09},
            "ASG-039": {"2027-03": 0.065, "2027-07": 0.065, "2027-08": 0.125, "2027-09": 0.25},
            "ASG-020": {"2027-02": 0.5, "2027-03": 0.25, "2027-08": 0.25, "2027-09": 0.5}}
    off = [f"{a} {m}: {W.get(a + '|' + m)} not {v}" for a, ms in want.items() for m, v in ms.items()
           if W.get(a + "|" + m) is None or abs(W[a + "|" + m] - v) > 1e-12]
    check(not off, "THE CALCULATION GIVES EACH ASSIGNMENT THE WEIGHT R-72'S WINDOWS HELD — the "
          "weight multiplied by 0.5, and where an assignment has a window of its own in those "
          "months, ITS weight halved; outside the months, untouched", "; ".join(off[:3]))
    check("ASG-005|2027-03" not in W and "ASG-029|2027-03" not in W,
          "the two the person is not on in those months have no figure there to change")
    st = pg.evaluate("""() => ({err: S.model.findings.filter(f => f.sev === 'error').map(f => f.rule),
        line: (S.calc.lines.find(l => l.assignment_id === 'ASG-015' && l.month === 2027 * 12 + 3) || {})})""")
    check(len(st["err"]) == base_err, "no new error")
    check(st["line"].get("person_weight") == 0.2
          and st["line"].get("person_weight_source") == "PersonPeriodWeight override"
          and (st["line"].get("person_weight_all") or {}).get("base") == 0.4,
          "and the line says where the weight came from — ASG-015 in April 2027: its own "
          "window 0.4, halved to 0.2", str(st["line"].get("person_weight_all")))
    v06 = pg.evaluate("""() => { const r = newRow('PersonPeriodWeightAll', {person_id: 'PSN-009',
          period_start: new Date('2027-08-01T00:00:00Z'), period_end: new Date('2027-10-31T00:00:00Z'),
          multiply_by: 0.8}); delete r.__new;
        const n = rebuild().findings.filter(f => f.rule === 'V-06' && f.sheet === 'PersonPeriodWeightAll').length;
        S.model.raw.PersonPeriodWeightAll.splice(S.model.raw.PersonPeriodWeightAll.indexOf(r), 1); rebuild(true);
        return n; }""")
    check(v06 > 0, "   (two overrides of one person over the same months are refused by V-06)")
    pg.evaluate("discardEdits()")
    pg.wait_for_timeout(800)
    check(pg.evaluate(WINS, sid) == before and pg.evaluate(ALLROWS) == [],
          "Leave without change takes the override back out")

    pg.click("#t-pers [data-act='ppwall']")
    pg.wait_for_timeout(400)
    pg.fill("#pwFrom", "2028-01")
    pg.fill("#pwTo", "2028-03")
    pg.fill("#pwSet", "0.1")
    pg.wait_for_timeout(300)
    mode = pg.evaluate("document.querySelector(\"input[name='pwMode']:checked\").value")
    pg.click("#pwYes")
    pg.wait_for_timeout(1000)
    got = pg.evaluate("""() => S.calc.lines.filter(l => l.person_id === 'PSN-009'
        && l.month === 2028 * 12).map(l => l.person_weight)""")
    check(mode == "set" and pg.evaluate(ALLROWS) == [["PSN-009", "2028-01-01", "2028-03-31", None, 0.1, None]]
          and got and all(w == 0.1 for w in got),
          "'SET' SETS — typing in its box chooses it, and every assignment then has 0.10",
          f"{len(got)} lines")
    pg.evaluate("discardEdits()")
    pg.wait_for_timeout(600)

    pg.click("#t-pers [data-act='ppwall']")
    pg.wait_for_timeout(400)
    pg.fill("#pwFrom", "2027-09")
    pg.fill("#pwTo", "2027-03")
    pg.wait_for_timeout(300)
    st = pg.evaluate("() => ({dis: el('pwYes').disabled, say: el('pwBody').textContent})")
    check(st["dis"] and "comes before" in st["say"],
          "a window that ends before it starts is not offered, and the reason is given",
          st["say"].strip()[:60])
    pg.click("#pwNo")

    check(not errors, "no uncaught errors in the page", "; ".join(errors[:2]))
    b.close()

print()
print("FAILURES: " + (", ".join(fails) if fails else "none"))
sys.exit(1 if fails else 0)
