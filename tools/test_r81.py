"""Every section of the person tab, and the person's card, in view (R-81).

ASKED FOR FROM THE FIELD:

  1. "In the 'Source data (person)' tab, add the project status in the 'Assignments'
     section of the person's pop-up box."
  2. "The filter conditions under 'Horizon and filters' section should be applied to all
     the sections to display (for 'Source data (person)': 'Monthly load trend' to 'Monthly
     estimation' sections, including contents of the pop-up box)."

Until then the filters decided WHO the person tab listed and nothing about what was drawn
for them: each person kept their whole load, every project's bar, every assignment, every
window and every stated month, whatever the filters and the horizon said.

What is checked, with each guard shown to fail where it could pass without working:

  * 1. Each assignment on the person's card carries its project's status, in the colour
    of its kind; a project with no status carries none - with the status taken off, the
    mark goes, so the check reads the data.
  * 2. NOTHING NARROWED, NOTHING MOVES: no filter set and the horizon over every month,
    every section shows what it always did - the whole load, every assignment, every
    project.
  * A PROJECT FILTER (status Active) cuts every section. The figures are the Active
    projects' own lines added up - checked against the calculation's lines, person by
    person and month by month - and they differ from the whole load wherever a project of
    another status runs, so the check can fail. The trend, the utilisation chart (whose
    pop-up still says what the whole month comes to), the timeline, the Assignments table
    with a line counting what it leaves out; and on the card the figures, the assignments,
    the chart and the timeline.
  * A ROLE FILTER cuts the person's work to that role, and the tab and its count to the
    people who hold it.
  * THE HORIZON cuts the lists as well as the charts: an assignment outside it leaves the
    table and is counted, the timeline is drawn over its months only, an override and a
    stated month outside it are left out and counted - and Expand to all projects brings
    every one of them back.
  * An assignment added on the tab stays on it after Save, whatever the filters say of it.
  * The Overall tab, left alone by R-81, makes the same cut since R-82: its person table
    is the Active work too, not each person's whole load.

    python tools/test_r81.py
"""

import pathlib
import re
import sys

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
APP = (ROOT / "app" / "PRAP.html").as_uri()
CHROME = "/opt/pw-browsers/chromium-1194/chrome-linux/chrome"
FIX = ROOT / "templates" / "PRAP_SourceData_Dummy_10x10_v1.18.xlsx"
SID = "PSN-001"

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
    """Expand to all projects: the horizon over every month the plan draws."""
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


def person(pg, sid=SID):
    pg.evaluate("s => { S.selPers = s; S.selAsg = null; renderAll(); showTab('t-pers'); }", sid)
    pg.wait_for_timeout(700)


# What the person tab shows of SID, section by section.
TAB = """sid => { const p = document.querySelector('#t-pers'), q = s => [...p.querySelectorAll(s)];
  const panel = n => p.querySelector('.panel[data-panel="' + n + '"]');
  const tl = panel('pers-timeline');
  return {
    people: q(".data-t[data-sheet='Person'] tbody tr[data-id]").map(tr => tr.dataset.id),
    lines: q('.panel[data-panel="trend"] polyline.lnhit').map(l => l.dataset.s),
    lineTip: ((q('.panel[data-panel="trend"] polyline.lnhit').find(l => l.dataset.s === sid) || {})
              .dataset || {}).tip || '',
    strip: q('.panel[data-panel="pers-util"] ul.legend li[data-s]').map(l => l.dataset.s),
    stripTips: q('.panel[data-panel="pers-util"] rect.band').map(r => r.dataset.tip),
    tl: tl ? [...new Set([...tl.querySelectorAll('rect.band')].map(r => r.dataset.s2))] : [],
    bars: tl ? tl.querySelectorAll('rect.asgbar').length : 0,
    asg: q(".data-t[data-sheet='Assignment'] tbody tr[data-id]").map(tr => tr.dataset.id),
    asgNote: ((panel('pers-asg') || {}).querySelector ? (panel('pers-asg').querySelector('.oov') || {}).textContent : '') || '',
    count: el('persCount').textContent,
  }; }"""

# What the calculation's own lines say SID's work is, with the given statuses and roles
# kept (empty: all) over the horizon - worked out here, independently of the code checked.
WANT = """([sid, st, roles]) => { const M = S.model, C = S.calc;
  const keep = pid => !st.length || st.includes(statusOf(M.projects[pid]));
  const role = r => !roles.length || roles.includes(r);
  const [h0, h1] = [Date.UTC(Math.floor(S.from / 12), S.from % 12, 1),
                    Date.UTC(Math.floor(S.to / 12), S.to % 12 + 1, 0)];
  const asg = M.assignments.filter(a => a.person_id === sid && keep(a.project_id) && role(a.role_name)
    && (([s, e]) => s.getTime() <= h1 && e.getTime() >= h0)(assignmentWindow(M, M.projects[a.project_id], a)));
  let tot = 0;
  for (const L of C.lines) if (L.person_id === sid && keep(L.project_id) && role(L.role_name)
      && L.month >= S.from && L.month <= S.to) tot += L.fte;
  let whole = 0;
  for (let k = S.from; k <= S.to; k++) whole += C.persMonth.get(sid + '|' + k) || 0;
  const per = new Map();
  for (const L of C.lines) if (L.person_id === sid && keep(L.project_id) && role(L.role_name)
      && L.month >= S.from && L.month <= S.to) per.set(L.project_id, (per.get(L.project_id) || 0) + L.fte);
  return {asg: asg.map(a => a.assignment_id).sort(), pids: [...new Set(asg.map(a => a.project_id))].sort(),
          strip: [...per].filter(([, v]) => v > 0.004).map(([p]) => p).sort(),
          tot, whole, months: S.to - S.from + 1,
          all: M.assignments.filter(a => a.person_id === sid).length}; }"""

# Every person-month of the view against the lines, and how many differ from the whole load.
FIGS = """([st, roles]) => { const M = S.model, C = S.calc, want = new Map();
  for (const L of C.lines){
    if (st.length && !st.includes(statusOf(M.projects[L.project_id]))) continue;
    if (roles.length && !roles.includes(L.role_name)) continue;
    if (L.month < S.from || L.month > S.to) continue;
    const k = L.person_id + '|' + L.month; want.set(k, (want.get(k) || 0) + L.fte); }
  const V = personView(); let bad = 0, n = 0, differs = 0;
  for (const sid of tabPeople()) for (let k = S.from; k <= S.to; k++){
    n++; const g = V.persMonth.get(sid + '|' + k) || 0;
    if (Math.abs((want.get(sid + '|' + k) || 0) - g) > 1e-9) bad++;
    if (Math.abs(g - (C.persMonth.get(sid + '|' + k) || 0)) > 0.004) differs++; }
  return {bad, n, differs, narrowed: V.narrowed}; }"""

CARD = """() => { const b = document.querySelector('#cardBody');
  const sec = t => [...b.querySelectorAll('section.csec')].find(s => s.querySelector('h3').textContent === t);
  const asg = sec('Assignments');
  return {
    kpi: Object.fromEntries([...b.querySelectorAll('.kpi')].map(k => [k.querySelector('.kl').textContent,
            k.querySelector('.kv').textContent])),
    rows: [...asg.querySelectorAll('tbody tr')].map(tr => {
      const l = tr.querySelector('.plink'), s = tr.querySelector('.pst');
      return [l ? l.dataset.cid : null, s ? s.textContent : null, s ? s.className : null]; }),
    note: (asg.querySelector('.oov') || {}).textContent || '',
    aside: (asg.querySelector('.csec-a') || {}).textContent || '',
    strip: [...sec('Monthly load').querySelectorAll('ul.legend li[data-s]')].map(l => l.dataset.s),
    tl: [...new Set([...sec('Project timeline').querySelectorAll('rect.band')].map(r => r.dataset.s2))].sort(),
  }; }"""


def card(pg, sid=SID):
    pg.click(f"#t-pers .data-t[data-sheet='Person'] tbody tr[data-id='{sid}'] .namelink")
    pg.wait_for_timeout(900)
    got = pg.evaluate(CARD)
    return got


def close_card(pg):
    pg.click("#cardClose")
    pg.wait_for_timeout(300)


def total_of(tip):
    m = re.search(r"([\d,]+\.\d+) [^<]*?-months over", tip or "")
    return float(m.group(1).replace(",", "")) if m else None


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, headless=True)
    ctx = b.new_context(viewport={"width": 1600, "height": 1000})
    pg = ctx.new_page()
    pg.set_default_timeout(25000)
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    load(pg)
    expand(pg)
    pg.click('nav button[data-tab="t-pers"]')
    pg.wait_for_timeout(800)
    person(pg)

    # ================================================================== 1
    print("\n1. the project's status on the person's card")
    got = card(pg)
    status = pg.evaluate("Object.fromEntries(Object.entries(S.model.projects).map(([k, p]) => [k, p.status || '']))")
    kinds = pg.evaluate("Object.fromEntries(Object.entries(S.model.projects).map(([k, p]) => [k, statusKind(p.status)]))")
    rows = [r for r in got["rows"] if r[0]]
    check(rows and all(r[1] == status[r[0]] and r[2] == f"pst {kinds[r[0]]}" for r in rows),
          "EVERY ASSIGNMENT ON THE CARD CARRIES ITS PROJECT'S STATUS, in the colour of its kind",
          "; ".join(f"{r[0]} {r[1]}" for r in rows))
    check(len({r[1] for r in rows}) > 1, "   (the card's assignments are of more than one status)",
          ", ".join(sorted({r[1] for r in rows})))
    one = rows[0][0]
    pg.evaluate("p => { S.model.projects[p].__st = S.model.projects[p].status; "
                "S.model.projects[p].status = ''; cardRefresh(); }", one)
    pg.wait_for_timeout(400)
    bare = [r for r in pg.evaluate(CARD)["rows"] if r[0] == one]
    check(bare and bare[0][1] is None,
          "   (a project with no status carries none - so the mark reads the data)", one)
    pg.evaluate("p => { S.model.projects[p].status = S.model.projects[p].__st; "
                "delete S.model.projects[p].__st; cardRefresh(); }", one)
    close_card(pg)

    # ================================================================== 2
    print("\n2. nothing narrowed, nothing moves")
    want = pg.evaluate(WANT, [SID, [], []])
    tab = pg.evaluate(TAB, SID)
    figs = pg.evaluate(FIGS, [[], []])
    check(not figs["narrowed"] and figs["bad"] == 0 and figs["differs"] == 0,
          "WITH NO FILTER SET, EACH PERSON'S FIGURES ARE THE CALCULATION'S OWN - the whole load",
          f"{figs['n']} person-months")
    check(sorted(tab["asg"]) == want["asg"] and len(want["asg"]) == want["all"] and not tab["asgNote"],
          "every assignment is listed, and nothing says one is left out",
          f"{len(tab['asg'])} of {want['all']}")
    check(sorted(tab["tl"]) == want["pids"] and tab["bars"] == want["all"]
          and sorted(tab["strip"]) == want["strip"],
          "the timeline has every project they are on, a bar for each assignment, and the chart "
          "every project they work on", f"{len(tab['tl'])} projects, {tab['bars']} bars")
    whole_strip = tab["strip"]

    # ================================================================== 3
    print("\n3. a project filter - status Active - cuts every section")
    pick(pg, "fStatus", "Active")
    expand(pg)
    person(pg)
    want = pg.evaluate(WANT, [SID, ["Active"], []])
    tab = pg.evaluate(TAB, SID)
    figs = pg.evaluate(FIGS, [["Active"], []])
    check(figs["narrowed"] and figs["bad"] == 0,
          "THE FIGURES ARE THE ACTIVE PROJECTS' OWN LINES, ADDED UP - every person, every month",
          f"{figs['n']} person-months, {figs['bad']} off")
    check(figs["differs"] > 0,
          "   (and they are not the whole load wherever another status runs - so the check can fail)",
          f"{figs['differs']} person-months differ")
    t = total_of(tab["lineTip"])
    check(t is not None and abs(t - want["tot"]) < 0.006 and abs(want["tot"] - want["whole"]) > 0.01,
          "MONTHLY LOAD TREND: the person's line is their Active work, not their whole load",
          f"line {t}, Active {want['tot']:.2f}, whole {want['whole']:.2f}")
    gone = sorted(set(whole_strip) - set(tab["strip"]))
    check(sorted(tab["strip"]) == want["strip"] and gone,
          "UTILISATION: only the Active projects are stacked", f"left out: {', '.join(gone)}")
    check(any("across all of" in (x or "") and "the filters leave" in (x or "") for x in tab["stripTips"]),
          "and a month the filters cut says what the whole month comes to - a ceiling crossed "
          "by hidden work is not hidden")
    check(sorted(tab["tl"]) == want["pids"] and tab["bars"] == len(want["asg"]),
          "PROJECT TIMELINE: the Active projects only, a bar for each assignment in view",
          f"{', '.join(sorted(tab['tl']))}")
    out = want["all"] - len(want["asg"])
    check(sorted(tab["asg"]) == want["asg"] and out > 0 and tab["asgNote"].startswith(f"{out} assignment"),
          "ASSIGNMENTS: the ones on Active projects, and a line saying how many are left out",
          f"{len(tab['asg'])} shown; '{tab['asgNote'][:60]}'")
    got = card(pg)
    check(got["kpi"].get("Projects in view") == str(len(want["pids"])),
          "THE CARD: its projects are the Active ones", f"{got['kpi'].get('Projects in view')} of {len(want['pids'])}")
    avg = float(got["kpi"]["Average a month"].replace(",", ""))
    check(abs(avg - want["tot"] / want["months"]) < 0.006,
          "its figures are the Active work", f"average {avg} = {want['tot']:.2f} / {want['months']}")
    check(sorted(r[0] for r in got["rows"] if r[0]) == sorted(
              pg.evaluate("ids => ids.map(i => S.model.assignments.find(a => a.assignment_id === i).project_id)",
                          want["asg"]))
          and all(r[1] == "Active" for r in got["rows"]) and got["note"].startswith(f"{out} assignment"),
          "its assignments are the Active ones, each marked Active, with the rest counted",
          got["aside"])
    check(sorted(got["strip"]) == want["strip"] and got["tl"] == want["pids"],
          "its chart and its timeline make the same cut", f"{len(got['strip'])} / {len(got['tl'])}")
    close_card(pg)
    pg.click('nav button[data-tab="t-overall"]')
    pg.wait_for_timeout(900)
    ov = pg.evaluate("""s => { const tr = document.querySelector(
        '#t-overall .panel[data-panel="table-pers"] tr.parent[data-k="s-' + s + '"]');
      return tr ? tr.lastElementChild.textContent : null; }""", SID)
    # R-81 left the Overall tab alone; R-82 gives it the same rule.
    check(ov is not None and abs(float(ov.replace(",", "")) - want["tot"]) < 0.006
          and abs(want["whole"] - want["tot"]) > 0.006,
          "THE OVERALL TAB MAKES THE SAME CUT SINCE R-82: its person table is the Active work, "
          "not the whole load", f"{ov} = {want['tot']:.2f}; the whole load is {want['whole']:.2f}")
    pg.click('nav button[data-tab="t-pers"]')
    pg.wait_for_timeout(800)

    # ================================================================== 4
    print("\n4. a role filter")
    reset(pg)
    role = pg.evaluate("s => S.model.assignments.find(a => a.person_id === s && a.role_name === 'Project lead') ? 'Project lead' : null", SID)
    pick(pg, "fRole", role)
    expand(pg)
    person(pg)
    want = pg.evaluate(WANT, [SID, [], [role]])
    tab = pg.evaluate(TAB, SID)
    figs = pg.evaluate(FIGS, [[], [role]])
    holders = pg.evaluate("r => [...new Set(S.model.assignments.filter(a => a.role_name === r).map(a => a.person_id))].sort()", role)
    total = pg.evaluate("Object.keys(S.model.people).length")
    check(figs["bad"] == 0 and sorted(tab["strip"]) == want["strip"] and sorted(tab["asg"]) == want["asg"]
          and len(want["asg"]) < want["all"],
          f"THE PERSON'S WORK IS CUT TO THE ROLE - {role}: the figures, the chart, the assignments",
          f"{', '.join(tab['asg'])}")
    check(sorted(tab["people"]) == holders and len(holders) < total
          and tab["count"] == f"{len(holders)}/{total}",
          "and the tab lists the people who hold it, its count saying so",
          f"{len(tab['people'])} listed, count {tab['count']}")

    # ================================================================== 5
    print("\n5. the horizon cuts the lists as well as the charts")
    reset(pg)
    horizon(pg, "2027-06", "2027-12")
    person(pg)
    want = pg.evaluate(WANT, [SID, [], []])
    tab = pg.evaluate(TAB, SID)
    out = want["all"] - len(want["asg"])
    check(sorted(tab["asg"]) == want["asg"] and out > 0 and tab["asgNote"].startswith(f"{out} assignment"),
          "AN ASSIGNMENT OUTSIDE THE HORIZON LEAVES THE TABLE, and is counted",
          f"{len(tab['asg'])} in 2027-06..2027-12, {out} out")
    geo = pg.evaluate("""() => { const p = document.querySelector('#t-pers .panel[data-panel="pers-timeline"] svg.chart');
        const W = +p.getAttribute('viewBox').split(' ')[2], L = CHART.gantt.padL, R = W - CHART.gantt.padR;
        const xs = [...p.querySelectorAll('rect.band, rect.asgbar')].map(r => [+r.getAttribute('x'), +r.getAttribute('x') + +r.getAttribute('width')]);
        const ms = [...p.querySelectorAll('polygon.ms')].map(g => +g.getAttribute('points').split(' ')[2].split(',')[0]);
        return {n: xs.length, out: xs.filter(([a, b]) => a < L - 0.6 || b > R + 0.6).length,
                atEdge: xs.filter(([a]) => Math.abs(a - L) < 0.6).length,
                msOut: ms.filter(x => x < L - 0.6 || x > R + 0.6).length}; }""")
    check(geo["n"] and geo["out"] == 0 and geo["msOut"] == 0,
          "THE TIMELINE IS DRAWN OVER THE HORIZON - no band, bar or marker outside it",
          f"{geo['n']} bands and bars")
    check(geo["atEdge"] > 0, "   (and something running across its start is cut at the edge - so it was cut)",
          f"{geo['atEdge']} at the left edge")
    check(sorted(tab["tl"]) == want["pids"], "and it holds the projects of the assignments in view")

    # An override for all assignments, and a window on one, both before the horizon.
    pg.evaluate("""s => { const at = (y, m, d) => new Date(Date.UTC(y, m, d));
      let r = newRow('PersonPeriodWeightAll', {person_id: s, period_start: at(2027, 2, 1),
        period_end: at(2027, 4, 31), multiply_by: 0.5, reason: 'r81 test'}); delete r.__new;
      r = newRow('PersonPeriodWeight', {assignment_id: 'ASG-011', period_start: at(2027, 2, 1),
        period_end: at(2027, 4, 31), weight_override: 0.1, reason: 'r81 test'}); delete r.__new;
      rebuild(true); S.selAsg = 'ASG-011'; renderAll(); showTab('t-pers'); }""", SID)
    pg.wait_for_timeout(900)
    ppw = pg.evaluate("""() => { const p = document.querySelector('#t-pers .panel[data-panel="pers-ppw"]');
        return {all: p.querySelectorAll('table.pwall tbody tr').length,
                one: p.querySelectorAll(".data-t[data-sheet='PersonPeriodWeight'] tbody tr[data-id]").length,
                notes: [...p.querySelectorAll('.oov')].map(n => n.textContent),
                chip: p.querySelector('.scope.k').textContent}; }""")
    check(ppw["all"] == 0 and ppw["one"] == 0 and len(ppw["notes"]) == 2
          and ppw["notes"][0].startswith("1 override for all assignments is outside")
          and ppw["notes"][1].startswith("1 window is outside") and ppw["chip"].startswith("0 for all"),
          "WEIGHT OVERRIDES: an override and a window outside the horizon are left out, and said to be",
          " | ".join(n[:40] for n in ppw["notes"]))
    horizon(pg, "2026-06", "2026-12")
    pg.evaluate("() => { S.selAsg = 'ASG-001'; renderAll(); showTab('t-pers'); }")
    pg.wait_for_timeout(800)
    est = pg.evaluate("""() => { const p = document.querySelector('#t-pers .panel[data-panel="est"]');
        if (!p) return null;
        const months = [...p.querySelectorAll(".data-t[data-sheet='MonthlyEstimate'] tbody tr[data-id]")]
          .map(tr => (tr.querySelector("td[data-col='month']") || {}).textContent);
        return {months, chip: p.querySelector('.scope.k').textContent,
                note: (p.querySelector('.oov') || {}).textContent || '',
                stated: S.model.raw.MonthlyEstimate.filter(r => r.scope === 'assignment' && r.ref_id === 'ASG-001').length}; }""")
    inside = [m for m in (est or {}).get("months", []) if "2026-06" <= m <= "2026-12"]
    check(est and est["months"] and inside == est["months"] and len(est["months"]) < est["stated"]
          and est["chip"] == f"{len(est['months'])} stated month(s) in view, of {est['stated']}"
          and est["note"].startswith(f"{est['stated'] - len(est['months'])} stated months are outside"),
          "MONTHLY ESTIMATION: only the horizon's months are listed, the rest counted",
          f"{est and est['chip']}")
    expand(pg)
    pg.evaluate("() => { S.selAsg = 'ASG-001'; renderAll(); showTab('t-pers'); }")
    pg.wait_for_timeout(800)
    back = pg.evaluate("""() => { const e = document.querySelector('#t-pers .panel[data-panel="est"]');
        return {est: e.querySelectorAll(".data-t[data-sheet='MonthlyEstimate'] tbody tr[data-id]").length,
                notes: document.querySelectorAll('#t-pers .oov').length}; }""")
    check(back["est"] == est["stated"] and back["notes"] == 0,
          "EXPAND TO ALL PROJECTS BRINGS EVERY ONE OF THEM BACK", f"{back['est']} stated months, no note")
    pg.evaluate("() => { S.selAsg = 'ASG-011'; renderAll(); showTab('t-pers'); }")
    pg.wait_for_timeout(700)
    ppw = pg.evaluate("""() => { const p = document.querySelector('#t-pers .panel[data-panel="pers-ppw"]');
        return [p.querySelectorAll('table.pwall tbody tr').length,
                p.querySelectorAll(".data-t[data-sheet='PersonPeriodWeight'] tbody tr[data-id]").length]; }""")
    check(ppw == [1, 1], "the override and the window too", str(ppw))

    # ================================================================== 6
    print("\n6. an assignment added here stays, whatever the filters say of it")
    pick(pg, "fStatus", "Active")
    expand(pg)
    person(pg)
    pg.locator("#t-pers .panel[data-panel='pers-asg'] [data-ins='Assignment']").first.click()
    pg.wait_for_timeout(700)
    nid = pg.evaluate("""() => { const r = S.model.raw.Assignment.find(a => a.__new); return r ? r.assignment_id : null; }""")
    check(nid and pg.evaluate("i => S.newKeys.has(i)", nid), "+ ROW MARKS THE NEW ASSIGNMENT AS ADDED HERE", nid or "")
    # Filled in on a Completed project and saved: out of view by the filters, kept by being new.
    pg.evaluate("""([i, s]) => { const r = S.model.raw.Assignment.find(a => a.assignment_id === i);
        Object.assign(r, {person_id: s, project_id: 'PRJ-005', role_name: 'Project oversight', person_weight: 0.1});
        delete r.__new; rebuild(true); renderAll(); showTab('t-pers'); }""", [nid, SID])
    pg.wait_for_timeout(800)
    listed = pg.evaluate(TAB, SID)["asg"]
    check(nid in listed and pg.evaluate("i => !asgInView(S.model.raw.Assignment.find(a => a.assignment_id === i))", nid),
          "ONCE SAVED, ON A PROJECT THE FILTERS LEAVE OUT, IT IS STILL ON THE LIST", nid)
    pg.evaluate("i => { S.newKeys.delete(i); renderAll(); showTab('t-pers'); }", nid)
    pg.wait_for_timeout(700)
    check(nid not in pg.evaluate(TAB, SID)["asg"],
          "   (without that mark the filters would have taken it - so the check can fail)")

    check(not errors, "no script error anywhere in the run", "; ".join(errors[:3]))
    b.close()

print()
print("FAILURES: " + (", ".join(fails) if fails else "none"))
sys.exit(1 if fails else 0)
