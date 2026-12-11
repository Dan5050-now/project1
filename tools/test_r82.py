"""The same rule on the Overall tab and the project side; rows and columns added in the
assumption matrices (R-82).

ASKED FOR FROM THE FIELD:

  1. "Apply the same rule to the Overall tab and the project side too" - the rule R-81 made
     for the person tab: the horizon and the filters apply to every section.
  2. "In General assumptions, let new rows and columns be added in the Matrix view too, and
     make every empty cell where a row and a column cross editable. Now, after adding a new
     column, only the cells of the rows entered for it can be edited."

What is checked, with each guard shown to fail where it could pass without working:

  * 1. NOTHING NARROWED, NOTHING MOVES: no filter set, the figures are the calculation's own.
  * A DEPARTMENT FILTER narrows the PROJECT side too: every project's month is the lines of
    that department's people on it - checked line by line against the calculation, and not
    the whole project wherever somebody else works on it, so the check can fail - and the
    two Overall tables add up to the same total as the Total demand tile. A project folded
    open lists only them. The alarm - Off their standard - is the projects' own, as before.
  * A STATUS FILTER narrows the PERSON side on Overall: each person's month is their work on
    the projects kept.
  * THE TIMELINE IS DRAWN OVER THE HORIZON on Overall, the projects running wholly outside
    it left off and counted - and the print follows it.
  * THE PROJECT TAB AND THE PROJECT'S CARD: the utilisation chart stacks the people kept
    and says what the whole month is; the milestones, periods, stated months and team are
    the ones in view, each list counting what it leaves out; the timeline is cut to the
    horizon; the card's issues are the project's as a whole.
  * A ROW CHANGED IN THIS SESSION STAYS: a milestone given a date outside the horizon is
    still listed - and without the session's mark it would not be.
  * THE EXPORT keeps the lines the screen keeps, the role filter too; the horizon fits the
    work the filters keep.
  * 2. EVERY EMPTY PLACE IN THE MATRICES TAKES A FIGURE - including those under a period the
    line's type does not have, which took none before. + Column adds a period with a place
    on every line - put on the plan's period list in the same step, or not - and a figure
    typed on any line keeps it. + Row adds a key with a place in every column; a key the
    matrix has already is refused. An empty row or column writes nothing; Leave without
    change takes the figures and the list change back; a load clears what was added.

    python tools/test_r82.py
"""

import pathlib
import re
import sys

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
APP = (ROOT / "app" / "PRAP.html").as_uri()
CHROME = "/opt/pw-browsers/chromium-1194/chrome-linux/chrome"
FIX = ROOT / "templates" / "PRAP_SourceData_Dummy_10x10_v1.19.xlsx"
DEPT = "Data Management"

fails = []


def check(ok, label, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'} {label}{'   ' + detail if detail else ''}")
    if not ok:
        fails.append(label)


def load(pg):
    pg.goto(APP)
    pg.wait_for_timeout(300)
    pg.set_input_files("#picker", str(FIX))
    pg.wait_for_function("() => typeof S !== 'undefined' && S.model && S.calc", timeout=30000)
    pg.wait_for_timeout(1200)


def expand(pg):
    pg.click("#fAll")
    pg.wait_for_timeout(900)


def horizon(pg, a, b):
    pg.fill("#fFrom", a)
    pg.fill("#fTo", b)
    pg.locator("#fTo").dispatch_event("change")
    pg.wait_for_timeout(900)


def pick(pg, ctl, *vals):
    pg.click(f"#{ctl} summary")
    pg.wait_for_timeout(200)
    for v in vals:
        pg.locator(f"#{ctl} .msp label").filter(
            has_text=re.compile(rf"^\s*{re.escape(v)}\s*$")).locator("input").check()
        pg.wait_for_timeout(700)
    pg.click(f"#{ctl} summary")
    pg.wait_for_timeout(300)


def reset(pg):
    pg.click("#fReset")
    pg.wait_for_timeout(900)
    expand(pg)


def tab(pg, t):
    pg.click(f'nav button[data-tab="{t}"]')
    pg.wait_for_timeout(900)


# Every project-month and person-month of the view against the calculation's own lines, kept
# here by the filters given - worked out independently of the code checked.
FIGS = """([st, roles, depts]) => { const M = S.model, C = S.calc;
  const keep = L => (!st.length || st.includes(statusOf(M.projects[L.project_id])))
    && (!roles.length || roles.includes(L.role_name))
    && (!depts.length || depts.includes((M.people[L.person_id] || {}).department));
  const pw = new Map(), sw = new Map();
  for (const L of C.lines){
    if (L.month < S.from || L.month > S.to || !keep(L)) continue;
    pw.set(L.project_id + '|' + L.month, (pw.get(L.project_id + '|' + L.month) || 0) + L.fte);
    sw.set(L.person_id + '|' + L.month, (sw.get(L.person_id + '|' + L.month) || 0) + L.fte); }
  const V = workView(); let bad = 0, n = 0, pdiff = 0, sdiff = 0;
  for (const p of activeProjects()) for (let k = S.from; k <= S.to; k++){
    n++; const g = V.projMonth.get(p + '|' + k) || 0;
    if (Math.abs((pw.get(p + '|' + k) || 0) - g) > 1e-9) bad++;
    if (Math.abs(g - (C.projMonth.get(p + '|' + k) || 0)) > 0.004) pdiff++; }
  for (const s of activePeople()) for (let k = S.from; k <= S.to; k++){
    n++; const g = V.persMonth.get(s + '|' + k) || 0;
    if (Math.abs((sw.get(s + '|' + k) || 0) - g) > 1e-9) bad++;
    if (Math.abs(g - (C.persMonth.get(s + '|' + k) || 0)) > 0.004) sdiff++; }
  return {bad, n, pdiff, sdiff, narrowed: V.narrowed}; }"""

OVER = """() => { const p = '#t-overall .panel[data-panel="';
  const grand = s => { const r = document.querySelector(p + s + '"] tr.grand');
    return r ? +r.lastElementChild.textContent.replace(/,/g, '') : null; };
  const tile = l => { const t = [...document.querySelectorAll('#t-overall .tile')]
    .find(x => x.querySelector('.tl').textContent === l);
    return t ? +t.querySelector('.tv').textContent.replace(/[^0-9.]/g, '') : null; };
  return {proj: grand('table-proj'), pers: grand('table-pers'), total: tile('Total demand'),
    off: tile('Off their standard'),
    tl: [...new Set([...document.querySelectorAll(p + 'timeline"] rect.band')].map(r => r.dataset.s2))].sort(),
    tlNote: (document.querySelector(p + 'timeline"] .oov') || {}).textContent || ''}; }"""

# Every band, bar and marker of a timeline inside its plot.
GEO = """sel => { const svg = document.querySelector(sel + ' svg.chart');
  if (!svg) return null;
  const W = +svg.getAttribute('viewBox').split(' ')[2];
  const single = !!svg.closest('[data-panel="proj-timeline"], .csec');
  const L = single ? CHART.gantt.padLSingle : CHART.gantt.padL, R = W - CHART.gantt.padR;
  const xs = [...svg.querySelectorAll('rect.band, rect.asgbar')].map(r => [+r.getAttribute('x'),
    +r.getAttribute('x') + +r.getAttribute('width')]);
  const ms = [...svg.querySelectorAll('polygon.ms')].map(g => +g.getAttribute('points').split(' ')[2].split(',')[0]);
  return {n: xs.length, out: xs.filter(([a, b]) => a < L - 0.6 || b > R + 0.6).length,
          msOut: ms.filter(x => x < L - 0.6 || x > R + 0.6).length,
          edge: xs.filter(([a, b]) => Math.abs(a - L) < 0.6 || Math.abs(b - R) < 0.6).length}; }"""


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, headless=True)
    ctx = b.new_context(viewport={"width": 1600, "height": 1000})
    pg = ctx.new_page()
    pg.set_default_timeout(25000)
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    load(pg)
    expand(pg)

    # ================================================================== 1
    print("\n1. the same rule on the Overall tab")
    f = pg.evaluate(FIGS, [[], [], []])
    o = pg.evaluate(OVER)
    check(not f["narrowed"] and f["bad"] == 0 and f["pdiff"] == 0 and f["sdiff"] == 0
          and abs(o["proj"] - o["pers"]) < 0.02,
          "NOTHING NARROWED, NOTHING MOVES - the figures are the calculation's own",
          f"{f['n']} project- and person-months; tables {o['proj']} = {o['pers']}")

    pick(pg, "fDept", DEPT)
    expand(pg)
    f = pg.evaluate(FIGS, [[], [], [DEPT]])
    o = pg.evaluate(OVER)
    check(f["narrowed"] and f["bad"] == 0,
          f"A DEPARTMENT FILTER NARROWS THE PROJECT SIDE - each project's month is {DEPT}'s lines on it",
          f"{f['n']} months checked against the lines")
    check(f["pdiff"] > 0, "   (not the whole project wherever somebody else works on it - so the check can fail)",
          f"{f['pdiff']} project-months differ")
    check(abs(o["proj"] - o["pers"]) < 0.02 and abs(o["proj"] - o["total"]) < 0.02,
          "AND THE TWO TABLES ADD UP TO THE SAME TOTAL AS THE TILE - they reconcile under the filter",
          f"by project {o['proj']}, by person {o['pers']}, tile {o['total']}")
    pid = pg.evaluate("""d => activeProjects().find(p => S.model.assignments.some(a => a.project_id === p
        && (S.model.people[a.person_id] || {}).department !== d))""", DEPT)
    pg.evaluate("p => { S.expanded.add('p-' + p); renderAll(); showTab('t-overall'); }", pid)
    pg.wait_for_timeout(800)
    kids = pg.evaluate("""p => { const rows = [...document.querySelectorAll('#t-overall .panel[data-panel="table-proj"] tbody tr')];
        const i = rows.findIndex(r => r.dataset.k === 'p-' + p), out = [];
        for (let j = i + 1; j < rows.length && rows[j].classList.contains('child'); j++){
          const b = rows[j].querySelector('[data-card="person"]'); if (b) out.push(b.dataset.cid); }
        return out.map(s => (S.model.people[s] || {}).department); }""", pid)
    check(kids and set(kids) == {DEPT}, f"a project folded open lists only {DEPT}'s people", f"{pid}: {len(kids)}")
    off = pg.evaluate("gapRows(activeProjects()).filter(r => !(r.rev && r.rev.closed)).length")
    check(o["off"] == off, "the alarm is the projects' own - Off their standard counts every month off "
          "the standard of the projects in view, as before", f"{o['off']}")

    reset(pg)
    pick(pg, "fStatus", "Active")
    expand(pg)
    f = pg.evaluate(FIGS, [["Active"], [], []])
    check(f["bad"] == 0 and f["sdiff"] > 0,
          "A STATUS FILTER NARROWS THE PERSON SIDE on Overall - each person's month is their Active work",
          f"{f['sdiff']} person-months differ from the whole load")

    reset(pg)
    horizon(pg, "2027-06", "2027-12")
    o = pg.evaluate(OVER)
    want = pg.evaluate("""() => activeProjects().filter(p => { const [s, e] = projectWindow(S.model, S.model.projects[p]);
        return s <= Date.UTC(2027, 11, 31) && e >= Date.UTC(2027, 5, 1); }).sort()""")
    allp = pg.evaluate("activeProjects().length")
    geo = pg.evaluate(GEO, '#t-overall .panel[data-panel="timeline"]')
    check(o["tl"] == want and len(want) < allp and o["tlNote"].startswith(f"{allp - len(want)} project"),
          "THE OVERALL TIMELINE HOLDS THE PROJECTS REACHING INTO THE HORIZON, the rest counted",
          f"{len(want)} of {allp}; '{o['tlNote'][:50]}'")
    check(geo and geo["n"] and geo["out"] == 0 and geo["msOut"] == 0 and geo["edge"] > 0,
          "and draws them over the horizon - nothing outside it, a band across an edge cut there",
          f"{geo and geo['n']} bands, {geo and geo['edge']} at an edge")
    prt = pg.evaluate("""() => { const h = timelinePrintHTML(activeProjects().filter(projReaches).sort(byRank));
        return {rows: (h.match(/<td class="ptl-name">/g) || []).length, covers: /2027-06-01 to 2027-12-31/.test(h)}; }""")
    check(prt["rows"] == len(want) and prt["covers"],
          "THE PRINT FOLLOWS IT - the same projects, the horizon's dates", str(prt))

    # ================================================================== 2
    print("\n2. the project tab and the project's card")
    reset(pg)
    pick(pg, "fDept", DEPT)
    horizon(pg, "2026-06", "2027-12")
    pg.evaluate("p => { S.selProj = p; renderAll(); showTab('t-proj'); }", pid)
    pg.wait_for_timeout(900)
    util = pg.evaluate("""() => { const p = document.querySelector('#t-proj .panel[data-panel="proj-util"]');
        return {legend: [...p.querySelectorAll('ul.legend li[data-s]')].map(l => (S.model.people[l.dataset.s] || {}).department),
                whole: [...p.querySelectorAll('rect.band')].some(r => (r.dataset.tip || '').includes('for the whole project'))}; }""")
    check(util["legend"] and set(util["legend"]) == {DEPT} and util["whole"],
          f"UTILISATION stacks {DEPT}'s people only, and a cut month says what the whole is",
          f"{len(util['legend'])} people")
    ms = pg.evaluate("""p => { const all = S.model.raw.Milestone.filter(m => m.project_id === p);
        const inH = all.filter(m => !(m.milestone_date instanceof Date) || (m.milestone_date >= Date.UTC(2026, 5, 1)
          && m.milestone_date <= Date.UTC(2027, 11, 31))).length;
        const panel = document.querySelector('#t-proj .panel[data-panel="proj-ms"]');
        return {all: all.length, inH, shown: panel.querySelectorAll("tbody tr[data-id]").length,
                note: (panel.querySelector('.oov') || {}).textContent || ''}; }""", pid)
    check(ms["shown"] == ms["inH"] < ms["all"] and ms["note"].startswith(f"{ms['all'] - ms['inH']} milestone"),
          "MILESTONES: those dated in the horizon, the rest counted", f"{ms['shown']} of {ms['all']}")
    geo = pg.evaluate(GEO, '#t-proj .panel[data-panel="proj-timeline"]')
    check(geo and geo["out"] == 0 and geo["msOut"] == 0, "the project's timeline is drawn over the horizon",
          f"{geo and geo['n']} bands")
    pg.evaluate("""p => { const r = estRow('project', p);
        applyEstimationSwitch('project', p, r, 'manual', monthlyOf('project', p).now);
        S.selProj = p; renderAll(); showTab('t-proj'); }""", pid)
    pg.wait_for_timeout(900)
    est = pg.evaluate("""p => { const panel = document.querySelector('#t-proj .panel[data-panel="est"]');
        const months = [...panel.querySelectorAll(".data-t[data-sheet='MonthlyEstimate'] tbody tr[data-id]")]
          .map(tr => (tr.querySelector("td[data-col='month']") || {}).textContent);
        const all = S.model.raw.MonthlyEstimate.filter(r => r.scope === 'project' && r.ref_id === p).length;
        return {months, all, note: (panel.querySelector('.oov') || {}).textContent || ''}; }""", pid)
    check(est["months"] and all("2026-06" <= m <= "2027-12" for m in est["months"]) and len(est["months"]) < est["all"]
          and est["note"].startswith(f"{est['all'] - len(est['months'])} stated month"),
          "MONTHLY ESTIMATION (the project's): the horizon's months, the rest counted",
          f"{len(est['months'])} of {est['all']}")
    pg.click("#discardBtn")
    pg.wait_for_timeout(800)

    pg.evaluate("p => { S.selProj = p; renderAll(); showTab('t-proj'); }", pid)
    pg.wait_for_timeout(700)
    pg.click(f"#t-proj .data-t[data-sheet='Project'] tbody tr[data-id='{pid}'] .namelink")
    pg.wait_for_timeout(900)
    card = pg.evaluate("""([p, d]) => { const b = document.querySelector('#cardBody');
        const sec = t => [...b.querySelectorAll('section.csec')].find(s => s.querySelector('h3').textContent.startsWith(t));
        const team = sec('Team');
        const inView = S.model.assignments.filter(a => a.project_id === p && asgInView(a));
        return {kpi: [...b.querySelectorAll('.kpi')].find(k => k.querySelector('.kl').textContent === 'Team in view')
                       .querySelector('.kv').textContent,
                want: new Set(inView.map(a => a.person_id)).size,
                rows: [...team.querySelectorAll('tbody tr')].map(tr => (tr.querySelector('[data-card]') || {}).dataset),
                depts: [...team.querySelectorAll('tbody tr [data-card="person"]')].map(x => (S.model.people[x.dataset.cid] || {}).department),
                note: (team.querySelector('.oov') || {}).textContent || '',
                all: S.model.raw.Assignment.filter(a => a.project_id === p).length,
                legend: [...sec('Monthly resource').querySelectorAll('ul.legend li[data-s]')].map(l => (S.model.people[l.dataset.s] || {}).department),
                issues: (sec('Issues').querySelector('.csec-a') || {}).textContent,
                open: gapRows([p]).filter(r => !(r.rev && r.rev.closed)).length}; }""", [pid, DEPT])
    check(card["kpi"] == str(card["want"]) and set(card["depts"]) == {DEPT}
          and card["note"].startswith(f"{card['all'] - len(card['depts'])} assignment"),
          f"THE CARD: its team is {DEPT}'s assignments in view, the rest counted", card["note"][:40])
    check(set(card["legend"]) == {DEPT}, "its chart stacks the same people")
    check(card["issues"] in (f"{card['open']} open", "none open"),
          "and its issues are the project's own, as before", card["issues"])
    pg.click("#cardClose")
    pg.wait_for_timeout(300)

    print("\n3. a row changed in this session stays")
    pg.evaluate("p => { S.selProj = p; renderAll(); showTab('t-proj'); }", pid)
    pg.wait_for_timeout(700)
    # One the derivation does not read, so an early date is no fault that refuses the edit.
    row = pg.evaluate("""() => { const trs = [...document.querySelectorAll("#t-proj .panel[data-panel='proj-ms'] tbody tr[data-id]")];
        for (const tr of trs){ const td = tr.querySelector("td[data-col='milestone_date']");
          const m = td && S.model.raw.Milestone.find(x => x.__row === +td.dataset.row);
          if (m && !DERIVATION_MILESTONES.has(m.milestone_name) && !KEY_MILESTONES.has(m.milestone_name)) return +td.dataset.row; }
        return null; }""")
    td = pg.locator(f"#t-proj td[data-sheet='Milestone'][data-row='{row}'][data-col='milestone_date']")
    td.click()
    pg.keyboard.press("Control+A")
    pg.keyboard.type("2025-01-15")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(900)
    stay = pg.evaluate("""r => ({there: !!document.querySelector("#t-proj .panel[data-panel='proj-ms'] td[data-row='" + r + "']"),
        date: ymd(S.model.raw.Milestone.find(m => m.__row === r).milestone_date)})""", row)
    check(stay["there"] and stay["date"] == "2025-01-15",
          "A MILESTONE GIVEN A DATE OUTSIDE THE HORIZON IS STILL LISTED - it was changed in this session",
          str(stay))
    pg.evaluate("() => { S.editedCells.clear(); renderAll(); showTab('t-proj'); }")
    pg.wait_for_timeout(700)
    gone = pg.evaluate("r => !document.querySelector(\"#t-proj .panel[data-panel='proj-ms'] td[data-row='\" + r + \"']\")", row)
    check(gone, "   (without the session's mark the horizon would have taken it - so the check can fail)")
    pg.click("#discardBtn")
    pg.wait_for_timeout(800)

    print("\n4. the export and the horizon fit the same work")
    reset(pg)
    role = "Project oversight"
    pick(pg, "fRole", role)
    expand(pg)
    ex = pg.evaluate("""r => { const sh = buildResults(S.model, S.calc, {months: grid(), projects: activeProjects(),
          people: activePeople(), keep: L => cellKept(L.project_id, L.person_id, L.role_name),
          filters: '', fileName: '', stamp: ''});
        const d = sh.Detail, ri = d[0].indexOf('role_name'), pm = sh.ProjectMonth, fi = pm[0].indexOf('fte');
        const V = workView(); let v = 0;
        for (const p of activeProjects()) for (let k = S.from; k <= S.to; k++) v += V.projMonth.get(p + '|' + k) || 0;
        return {roles: [...new Set(d.slice(1).map(x => x[ri]))], rows: d.length - 1,
                total: pm.slice(1).reduce((t, x) => t + (+x[fi] || 0), 0), view: v}; }""", role)
    check(ex["roles"] == [role] and abs(ex["total"] - ex["view"]) < 0.05,
          "THE EXPORT KEEPS THE LINES THE SCREEN KEEPS - the role filter too - and its project months add to the view",
          f"{ex['rows']} lines, {ex['total']:.2f} = {ex['view']:.2f}")
    fit = pg.evaluate("""r => { const fitted = fitHorizon(); let lo = Infinity, hi = -Infinity;
        for (const L of S.calc.lines) if (L.fte > 1e-9 && L.role_name === r){ lo = Math.min(lo, L.month); hi = Math.max(hi, L.month); }
        return {ok: S.from === lo && S.to === Math.min(hi, lo + 120), from: isoOf(S.from), to: isoOf(S.to)}; }""", role)
    check(fit["ok"], "the horizon fits the work the filters keep", f"{fit['from']} .. {fit['to']}")

    # ================================================================== 5
    print("\n5. the assumption matrices take new rows and columns, and a figure in every empty place")
    reset(pg)
    tab(pg, "t-gen")
    mx = pg.evaluate("""() => { const t = [...document.querySelectorAll('#t-gen table[data-mx]')];
        const dead = t.flatMap(x => [...x.querySelectorAll('td.c.z:not(.mk):not(.mx)')]).length;
        const foreign = t.flatMap(x => [...x.querySelectorAll('td[data-mknew]')]).filter(td => {
          const k = JSON.parse(td.dataset.keys); return !periodOrder(S.model, k.project_type).includes(k.period_name); }).length;
        return {tables: t.length, dead, foreign}; }""")
    check(mx["tables"] == 3 and mx["dead"] == 0,
          "EVERY EMPTY PLACE IN THE THREE MATRICES TAKES A FIGURE", f"{mx['dead']} that do not")
    check(mx["foreign"] > 0, "   (including the places under a period the line's type does not have, which took none before)",
          f"{mx['foreign']} such places")

    raw0 = pg.evaluate("S.model.raw.PeriodFTEStandard.length")
    pg.click("#t-gen [data-mxadd='pws|col']")
    pg.wait_for_timeout(400)
    pg.fill("#mxCol", "Extension")
    pg.wait_for_timeout(200)
    shown_box = pg.is_visible("#mxListL")
    pg.click("#mxYes")
    pg.wait_for_timeout(900)
    col = pg.evaluate("""() => { const t = document.querySelector('#t-gen table[data-mx="pws"]');
        const places = [...t.querySelectorAll('td[data-mknew]')].filter(td => JSON.parse(td.dataset.keys).period_name === 'Extension');
        return {head: [...t.querySelectorAll('thead th')].some(th => th.textContent === 'Extension'),
                places: places.length, lines: t.querySelectorAll('tbody tr').length,
                listed: (S.model.lists.period_name_clinical || []).includes('Extension'),
                pending: S.pending.filter(c => c.sheet === 'Lists').length,
                raw: S.model.raw.PeriodFTEStandard.length}; }""")
    check(shown_box and col["head"] and col["places"] == col["lines"] and col["raw"] == raw0,
          "+ COLUMN ADDS A PERIOD WITH A PLACE ON EVERY LINE, and writes no figure",
          f"{col['places']} places on {col['lines']} lines")
    check(col["listed"] and col["pending"] == 1,
          "a new name goes on the plan's period list in the same step - a change waiting to be saved")
    pick3 = pg.evaluate("""() => [...document.querySelectorAll('#t-gen table[data-mx="pws"] td[data-mknew]')]
        .filter(td => JSON.parse(td.dataset.keys).period_name === 'Extension')[2].dataset.keys""")
    target = pg.locator(f"#t-gen table[data-mx='pws'] td[data-mknew][data-keys='{pick3}']")
    target.click()
    pg.keyboard.type("1.25")
    pg.keyboard.press("Tab")
    pg.wait_for_timeout(900)
    made = pg.evaluate("""k => { const w = JSON.parse(k); return S.model.raw.PeriodFTEStandard.filter(r =>
        r.period_name === 'Extension' && r.project_type === w.project_type && r.clinical_phase === w.clinical_phase
        && (r.work_scope_type ?? null) === (w.work_scope_type ?? null)).map(r => r.standard_fte); }""", pick3)
    check(made == [1.25], "A FIGURE TYPED ON THE THIRD LINE KEEPS THE COLUMN - its row, with that line's key",
          str(made))

    pg.click("#t-gen [data-mxadd='rfc|col']")
    pg.wait_for_timeout(400)
    pg.fill("#mxCol", "Wrap-up")
    pg.wait_for_timeout(200)
    pg.uncheck("#mxList")
    pg.click("#mxYes")
    pg.wait_for_timeout(900)
    tip = pg.evaluate("""() => { const td = [...document.querySelectorAll('#t-gen table[data-mx="rfc"] td[data-mknew]')]
        .find(t => JSON.parse(t.dataset.keys).period_name === 'Wrap-up');
        return {tip: td ? td.dataset.tip : '', listed: (S.model.lists.period_name_clinical || []).includes('Wrap-up')}; }""")
    check(tip["tip"] and "is not one of the periods" in tip["tip"] and not tip["listed"],
          "left off the list, the column still takes figures, and each place says the period is not the plan's")

    rf0 = pg.evaluate("S.model.raw.RoleFactor.length")
    pg.click("#t-gen [data-mxadd='rfc|row']")
    pg.wait_for_timeout(400)
    pg.select_option("#mxType", "NewDrug CT")
    pg.fill("#mxPhase", "Phase 2")                   # picked or typed since R-86
    pg.fill("#mxScope", "")
    pg.fill("#mxRole", "Medical writer")
    pg.click("#mxYes")
    pg.wait_for_timeout(900)
    nr = pg.evaluate("""() => { const t = document.querySelector('#t-gen table[data-mx="rfc"]');
        const tr = t.querySelector('tr.mxnew');
        return {there: !!tr, name: tr ? tr.querySelector('.nm').textContent : '',
                places: tr ? tr.querySelectorAll('td[data-mknew]').length : 0,
                cols: t.querySelectorAll('thead th').length - 1, raw: S.model.raw.RoleFactor.length,
                focus: !!(document.activeElement && document.activeElement.closest('tr.mxnew'))}; }""")
    check(nr["there"] and nr["name"] == "Medical writer" and nr["places"] == nr["cols"] and nr["raw"] == rf0 and nr["focus"],
          "+ ROW ADDS A LINE WITH A PLACE IN EVERY COLUMN, the caret in its first, and writes nothing yet",
          f"{nr['places']} places, {nr['cols']} columns")
    pg.keyboard.press("Tab")
    pg.keyboard.type("0.40")
    pg.keyboard.press("Tab")
    pg.wait_for_timeout(900)
    rf = pg.evaluate("""() => ({rows: S.model.raw.RoleFactor.filter(r => r.role_name === 'Medical writer')
          .map(r => [r.project_type, r.clinical_phase, r.work_scope_type ?? null, r.period_name, r.role_factor]),
        still: !!document.querySelector('#t-gen table[data-mx="rfc"] tr.mxnew')})""")
    check(len(rf["rows"]) == 1 and rf["rows"][0][:3] == ["NewDrug CT", "Phase 2", None] and rf["rows"][0][4] == 0.4
          and not rf["still"],
          "A FIGURE IN IT MAKES THE ROW, keyed as the line was - and the line is then drawn from the data",
          str(rf["rows"]))

    pg.click("#t-gen [data-mxadd='pws|row']")
    pg.wait_for_timeout(400)
    key = pg.evaluate("() => { const r = S.model.raw.PeriodFTEStandard[0]; return [r.project_type, r.clinical_phase, r.work_scope_type || '']; }")
    pg.select_option("#mxType", key[0])
    pg.fill("#mxPhase", key[1])
    pg.fill("#mxScope", key[2])
    pg.click("#mxYes")
    pg.wait_for_timeout(500)
    dup = pg.evaluate("() => ({open: el('mxdlg').open, say: el('mxSay').textContent, "
                      "rows: document.querySelectorAll('#t-gen table[data-mx=\"pws\"] tr.mxnew').length})")
    check(dup["open"] and "already in the matrix" in dup["say"] and dup["rows"] == 0,
          "a key the matrix has already is refused, and said to be", dup["say"][:50])
    pg.click("#mxNo")
    pg.wait_for_timeout(300)

    pg.click("#t-gen [data-mxadd='rfo|row']")
    pg.wait_for_timeout(400)
    others = pg.evaluate("[...el('mxType').options].map(o => o.value)")
    pg.fill("#mxRole", "Coordinator")
    pg.click("#mxYes")
    pg.wait_for_timeout(900)
    ro = pg.evaluate("""() => { const t = document.querySelector('#t-gen table[data-mx="rfo"]'), tr = t.querySelector('tr.mxnew');
        return {there: !!tr, places: tr ? tr.querySelectorAll('td[data-mknew]').length : 0,
                cols: t.querySelectorAll('thead th').length - 1}; }""")
    check(others and all(not pg.evaluate("t => CLINICAL_TYPES.has(t)", t) for t in others)
          and ro["there"] and ro["places"] == ro["cols"],
          "Role factors — Others takes a row too, offering the 'Others' types", f"{', '.join(others)}")

    pg.click("#discardBtn")
    pg.wait_for_timeout(900)
    back = pg.evaluate("""() => ({pfs: S.model.raw.PeriodFTEStandard.filter(r => r.period_name === 'Extension').length,
        rf: S.model.raw.RoleFactor.filter(r => r.role_name === 'Medical writer').length,
        listed: (S.model.lists.period_name_clinical || []).includes('Extension')})""")
    check(back == {"pfs": 0, "rf": 0, "listed": False},
          "LEAVE WITHOUT CHANGE TAKES THE FIGURES AND THE LIST CHANGE BACK", str(back))
    gone = pg.evaluate("""() => ({mx: Object.keys(S.genView.mx).length,
        lines: document.querySelectorAll('#t-gen tr.mxnew, #t-gen th.mxnew').length})""")
    check(gone == {"mx": 0, "lines": 0},
          "and the rows and columns added with it - the matrices are as they were", str(gone))
    load(pg)
    check(pg.evaluate("Object.keys(S.genView.mx).length") == 0, "and a load clears the rows and columns added")

    check(not errors, "no script error anywhere in the run", "; ".join(errors[:3]))
    b.close()

print()
print("FAILURES: " + (", ".join(fails) if fails else "none"))
sys.exit(1 if fails else 0)
