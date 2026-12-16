/* ============================================================ 11. tab rendering */

function renderOverall(){
  const M = S.model, G = grid();
  const pids = activeProjects(), sids = activePeople();
  /* EVERY FIGURE IS THE WORK THE FILTERS KEEP (R-82), as on the person tab: a project's
     month is its kept work, a person's month the kept work they do - so narrow to one
     department and both tables are that department's work, and they still add up to the
     same total. With no filter set this is the calculation's own maps and nothing moves. */
  const V = workView();
  let total = 0, over = 0;
  for (const p of pids) for (const k of G) total += V.projMonth.get(p+"|"+k) || 0;
  for (const s of sids) for (const k of G){
    const v = V.persMonth.get(s+"|"+k) || 0;
    if (v > M.OVER) over++;
  }
  let runs = 0;
  for (const s of sids){
    let run = 0;
    for (const k of G){
      const v = V.persMonth.get(s+"|"+k) || 0;
      if (v > 0 && v < M.UNDER) run++;
      else { if (run >= M.MINM) runs++; run = 0; }
    }
    if (run >= M.MINM) runs++;
  }
  /* The gap counted the same way the panel below lists it, from one function, so the
     tile cannot claim a number the panel does not show. Counted as PROJECT-MONTHS in
     each direction and never netted: three short in March and three over in April is
     not a plan in balance, and one figure would say it was. */
  const allGaps = gapRows(pids);
  // R-62: the tile is the alarm, so it counts what is still OPEN; closed ones are named.
  const gaps = allGaps.filter(r => !(r.rev && r.rev.closed));
  const greviewed = allGaps.length - gaps.length;
  const gshort = gaps.filter(r => r.dir === "short").length;
  const gover = gaps.filter(r => r.dir === "over").length;
  const gunst = gaps.filter(r => r.dir === "unstaffed").length;
  const cut = V.narrowed ? " Only the work the filters keep is counted." : "";
  const tiles = [
    ["Projects in view", pids.length, `of ${Object.keys(M.projects).length} in the file`, "",
     "Projects matching the current filters. Change the filters and this moves."],
    ["People in view", sids.length, `of ${Object.keys(M.people).length} in the file`, "",
     "People the filters keep holding at least one assignment the filters keep."],
    ["Total demand", fmt(total), `${unitLabel()}-months over ${G.length} months`, "",
     `The sum of every monthly figure in view. One ${unitLabel()}-month is one person working a full `
     + `month. Table A and table B are the same numbers aggregated differently, so their totals agree.`
     + cut],
    ["Over-allocated", over, `person-months above ${M.OVER.toFixed(2)} FTE`, "over",
     `How many person-months exceed the ceiling of ${M.OVER.toFixed(2)} FTE. The threshold is ABSOLUTE — `
     + "it is not scaled by anyone's capacity." + (V.narrowed ? " Counted on the work the filters "
       + "keep (R-82) — a month over the ceiling only with the work they leave out is not counted "
       + "here; Reset filters to count every person's whole load." : "")],
    ["Under-allocation runs", runs, `${M.MINM}+ months below ${M.UNDER.toFixed(2)} FTE`, "under",
     `Stretches of ${M.MINM} or more consecutive months below ${M.UNDER.toFixed(2)} FTE. Counted as RUNS, `
     + "not months — three separate amber cells would look like three problems. A month at zero breaks a "
     + "run rather than continuing it: somebody with no assignments is unassigned, not under-allocated."
     + cut],
    ["Off their standard", gaps.length, `${gshort} short &#183; ${gover} over`
     + (gunst ? ` &#183; ${gunst} not staffed` : "")
     + (greviewed ? ` &#183; &#10003; ${greviewed} reviewed` : ""),
     gaps.length ? "gap" : "",
     "Project-months where what the project NEEDS — standard FTE × period weight × the part of the "
     + "month it runs — is not what it is being GIVEN. An automatic month always has the two equal, "
     + "because the people on it divide the month rather than each adding to it. A figure stated by "
     + "hand replaces the standard rather than adjusting it, which is what puts them out of step; "
     + "a month the periods ask for with nobody assigned is counted as NOT STAFFED. The "
     + "two directions are counted apart and never netted. V-34 reports it, and <b>Standard vs staffed</b> "
     + "— in <b>Resource by project</b>'s own head, and from this tile — lists every one and lets you change the figures behind it."],
  ].map(([l,v,s,c,h]) => `<div class="tile ${c}" data-tip="${att(`<b>${l}</b><br>${h}`)}"`
    + `${c === "gap" ? ' data-gapjump="1" tabindex="0" role="button"' : ""}>`
    + `<div class="tl">${l}</div>`
    + `<div class="tv">${c==="over"?"&#9650; ":c==="under"?"&#9660; ":""}${v}</div>`
    + `<div class="ts">${s}</div></div>`).join("");

  const scope = `${G.length} months &#183; ${pids.length} project(s) &#183; ${sids.length} people`;
  // The timeline is drawn over the horizon (R-82), so a project that runs wholly outside it
  // has nothing to draw - it is left off, and said to be.
  const tl = pids.filter(projReaches).sort(byRank);
  el("t-overall").innerHTML =
    `<div class="tiles">${tiles}</div>
    <div class="panel" data-panel="trend">
      <div class="phead"><h2>Monthly resource trend</h2>
        <span class="scope k">${scope}</span></div>
      <p class="cap">One line per project, sharing one baseline. The stacked charts below say what
        each month's total is made of; only lines say whether a given project is rising or falling,
        because in a stack every band's baseline moves with the bands beneath it.
        ${V.narrowed ? "<strong>Each line is the project's work the filters keep</strong> — "
          + "the people, roles and departments chosen above. " : ""}<strong>Hover any line</strong>
        for its total, mean and peak month.</p>
      <div class="scrollx fit">${projectLines(pids, V)}</div></div>
    <div class="panel" data-panel="timeline">
      <div class="phead"><h2>Project timeline</h2>
        <span class="scope k">${tl.length} project(s)</span>
        <button class="btn tiny" data-act="printtl" data-tip="${att("<b>Print / PDF</b><br>The "
          + "projects the filters leave, landscape, with the heading and the years repeated at "
          + "the top of every page. Choose <b>Save as PDF</b> in the print dialog for a file.")}"
          >Print / PDF</button></div>
      <p class="cap">One row per project, with its start, end and length under the name. Bands are
        coloured by <strong>Period colours</strong> on the General assumptions tab, or by the
        project's own choice in its Periods table (Highlight), which wins; gray where neither
        sets one. Shaded darker as the period weight rises. The two DB locks are red —
        they are what the period derivation hangs on. <strong>Hover any band or marker</strong> for detail.
        <strong>Print / PDF</strong> prints the same projects on landscape pages, the heading and
        the years repeated at the top of each. <strong>Drawn over the horizon</strong>,
        ${isoOf(S.from)} to ${isoOf(S.to)}; the dates under each name are the project's own.</p>
      <div class="scrollx xl">${chartGantt(tl, {window: horizonDates(),
        note: `${tl.length} project(s) in view, drawn over the horizon ${isoOf(S.from)} to `
          + `${isoOf(S.to)}, scrolling in both directions inside this panel.`})}</div>
      ${notDrawnNote(pids.length - tl.length)}</div>
    <div class="panel" data-panel="stack-proj">
      <div class="phead"><h2>Monthly demand by project</h2>
        <span class="scope k">${scope}</span></div>
      <p class="cap">One band per project, ordered by total resource with the largest on the baseline.
        <strong>Hover any band</strong> for the project, its ${unitLabel()} that month and who is on it.</p>
      <div class="scrollx xl">${chartStacked(pids, V)}</div></div>
    <div class="panel" data-panel="table-proj">
      ${/* STANDARD VS STAFFED OPENS FROM HERE (R-52). It was a panel of its own under the
            tiles; it belongs on this table, because every month it lists is a cell in this
            table and the two were a scroll apart. What that move costs - a list nobody
            meets unless they go looking - is paid back by the control, which states the
            count and the direction rather than naming the screen behind it. */""}
      <div class="phead"><h2>Resource by project</h2>
        <span class="scope k">${pids.length} project(s)</span>${projIssueControl()}${gapButton(pids)}</div>
      <p class="cap">Sorted NewDrug CT, then Biosimilar CT, then Others; earlier projects first.
        <strong>Click a project's name</strong> to open its page and change it there;
        click anywhere else on the row (&#9656;) to expand it to the people and roles on it.
        Each project says how its figures are made — <span class="estb auto">Auto</span>
        from the standard, <span class="estb manual">Manual</span> stated by hand — and a
        month carrying a stated figure is marked &#9998;. <strong>Show</strong> narrows the
        table to the projects with a problem in these months.
        ${V.narrowed ? `<strong>Each row is the project's work the filters keep.</strong> A month
        marked off its standard, or not staffed, is the project's as a whole — those are counted
        whatever the person, role and department filters say.` : ""}</p>
      <div class="scrollx xl">${tableProjects(pids, V)}</div></div>
    <div class="panel" data-panel="stack-pers">
      <div class="phead"><h2>Monthly demand by person</h2>
        <span class="scope k">${scope}</span></div>
      <p class="cap">The same months as <strong>Monthly demand by project</strong> above, cut the
        other way: one stacked band per person. The two charts total the same figure every month,
        because they are the same person-months summed along different axes. A segment is outlined
        where that person's own month crosses the ${M.OVER.toFixed(2)} ceiling or the
        ${M.UNDER.toFixed(2)} floor. <strong>Hover any band</strong> for the projects behind it.</p>
      <div class="scrollx xl">${chartPeople(sids, V)}</div></div>
    <div class="panel" data-panel="table-pers">
      <div class="phead"><h2>Resource by person</h2>
        <span class="scope k">${sids.length} people</span></div>
      <p class="cap">${V.narrowed ? "Summed across the work the filters keep (R-82) — set no "
          + "filter to read each person's whole load." : "Summed across every project."}
        &#9650; above the ceiling, &#9660; below the floor.
        <strong>Click a person's name</strong> to open their page; click anywhere else on
        the row (&#9656;) to expand it to their projects and roles.</p>
      <div class="scrollx xl">${tablePeople(sids, V)}</div>
      <p class="note">Under-allocation is counted as a run of ${M.MINM} or more consecutive months, not
        per month — the run is what matters, a single quiet month is not.</p></div>`;
}

/** Whether the selection is a project or person added in this session that still
 *  exists - and so stays selected whatever the filters list (R-56). */
function stickySel(sheet, id){
  return !!id && S.newKeys.has(id)
    && S.model.raw[sheet].some(r => r[KEY_COL[sheet]] === id);
}

function renderProjTab(){
  const M = S.model;
  const pids = activeProjects().sort(byRank);
  const cols = entryCols("Project");
  if (!pids.length){
    // Nothing in the plan is a different situation from nothing matching the filters,
    // and only one of them is fixed by adding a row. Offer the row where it would help.
    // Drafts are counted separately because a row still being typed has not been parsed
    // into M.projects yet - it exists only in raw, and it is exactly the row the user is
    // looking at, so it has to be on screen even though nothing "matches".
    // `|| !hasKey` so a row saved without a project_id is still here: it is not a record,
    // so nothing above matched it, but it is exactly the row that needs repairing.
    const drafts = M.raw.Project.filter(r => r.__new || !hasKey("Project", r));
    // The draft becomes the selection, so a milestone added below inherits its
    // project_id - PARENT_OF seeds from S.selProj, and without this the child row would
    // be created with no parent at all.
    const draft = drafts.find(r => r.project_id) || drafts[0] || null;
    S.selProj = draft && draft.project_id ? draft.project_id : null;
    el("t-proj").innerHTML = Object.keys(M.projects).length
      ? `<div class="panel"><p class="note">No projects match the current filters. `
        + `<strong>Reset filters</strong> above to see them all.</p></div>`
      : `<div class="panel" data-panel="projects">
          <div class="phead"><h2>Projects</h2>
            <span class="scope k">${drafts.length ? `${drafts.length} being entered`
                                                  : "nothing yet"}</span></div>
          <p class="cap">${drafts.length
            ? `Fill the row in, then press <strong>Save</strong> — the timeline and the
               utilisation chart appear once the project is saved. The two tables below can
               be filled in as soon as it has an identifier.`
            : `There are no projects in this plan. <strong>+ row</strong> adds the first one.`}
            A clinical trial needs at least the identifier, name, type, phase and the two
            dates: the phase is what selects the standard period weights.</p>
          ${dataTable("Project", drafts, cols, "project_id", null)}</div>
        ${scratchProject(draft)}`;
    return;
  }
  if (!stickySel("Project", S.selProj) && (!S.selProj || !pids.includes(S.selProj)))
    S.selProj = pids[0];
  const pid = S.selProj;
  const keep = new Set(pids);
  const rows = M.raw.Project.filter(r => keep.has(r.project_id) || r.__new
                                      || !hasKey("Project", r) || r.project_id === pid);

  const V = workView();
  el("t-proj").innerHTML =
    `<div class="panel" data-panel="trend">
      <div class="phead"><h2>Monthly resource trend</h2>
        <span class="scope k">${grid().length} months &#183; ${pids.length} project(s)</span></div>
      <p class="cap">One line per project, so the project selected below can be read against the
        others rather than on its own. ${V.narrowed ? "<strong>Each line is the project's work "
        + "the filters keep</strong> — the people, roles and departments chosen above. " : ""}
        <strong>Hover any line</strong> for its total, mean and peak month.</p>
      <div class="scrollx fit">${projectLines(pids, V)}</div></div>
    <div class="panel" data-panel="projects">
      <div class="phead"><h2>Projects</h2>
        <span class="scope k">${rows.length} in the current filter</span></div>
      <p class="cap">Every field is editable — click a cell and type. Clicking a row also selects it,
        which drives the panels below. <strong>+ row</strong> inserts directly below that row.
        A project whose people commit less than its standard asks, or that has nobody, is
        named in <strong>Resource issues</strong> above the table — click it for the months
        and the roles.</p>
      ${resStrip(pids)}
      ${filterTable("Project", rows, cols, "project_id", pid)}</div>
    <div id="projDetail">${projDetail(pid)}</div>`;
}

/** The generator this project can actually use.
 *
 *  Offering 'Auto derivation' on an 'Others' project was offering something that could
 *  only ever answer no: the rule hangs on CTA submission and the DB locks, and an
 *  internal project has neither - it never will, because that is what makes it an
 *  'Others' project rather than a trial. A control that refuses every time it is pressed
 *  teaches the reader that the feature is broken, which is the opposite of what the
 *  refusal was trying to say.
 *
 *  So each type is offered the generator that fits it, and a trial whose milestones are
 *  not in yet is offered the derivation with the reason it cannot run yet in its place -
 *  because there the answer really will change, as soon as two dates are typed. */
function periodGenButton(pr, pid){
  const rules = rulesFor(S.model, pr.project_type);
  if (!CLINICAL_TYPES.has(pr.project_type) && !rules)
    return `<button class="btn tiny" data-act="blankper" data-pid="${att(pid)}"
      data-tip="${att(HELP.blankper)}">Standard periods</button>`;
  /* By the plan's own rules for the type where there are some (R-70), the built-in rule
     otherwise - the same question Auto derivation itself asks, so the button cannot be
     live for a project the derivation would then refuse. */
  const plan = derivationPlan(pr, rawMilestones(pid), S.model);
  const can = !!(plan && plan.segs.length);
  const tip = rules ? (can ? HELP.autoperrule : HELP.autoperrulenot)
                    : (can ? HELP.autoper : HELP.autopernot);
  return `<button class="btn tiny" data-act="autoper" data-pid="${att(pid)}"
    ${can ? "" : "disabled"} data-tip="${att(tip)}"
    >Auto derivation</button>`
    + (can ? "" : `<span class="scope k">${rules ? "needs a milestone its rules count from"
                                                 : "needs a CTA submission date and a DB lock"}</span>`);
}

/** The Periods table's columns, with the STANDARD the period selects shown beside the
 *  project's own adjustment to it.
 *
 *  weight has always been half an answer. A row reading 'Start-up · 1.20' says this study
 *  is a fifth heavier than usual through start-up and does not say heavier than WHAT -
 *  and the what is a lookup into PeriodFTEStandard on four columns (type, phase, work
 *  scope, period name), which meant leaving the tab and reading a 48-row matrix to find
 *  the one figure that decided the size of this project's month. The two belong side by
 *  side: standard_fte x weight IS the month's demand (REQ-CAL-19).
 *
 *  LOOKED UP, NOT STORED. It is not a ProjectPeriod column and must not become one -
 *  copying the standard onto every period row would let a project keep a stale figure
 *  after the standards were edited, which is exactly the failure the lookup exists to
 *  prevent. dataTable draws a derived column read-only and marks it 'lookup'.
 *
 *  The SAME function the calculation uses, so the figure named here cannot be a different
 *  one from the figure behind the bar. Missing, it says so and names V-19 rather than
 *  showing the 1.00 the calculation falls back to - that fallback is a degradation, and
 *  printing it as though it were a standard would hide the very thing V-19 reports. */
const PERIOD_COLS = ["project_id","period_name","period_seq","period_start","period_end",
                     "period_highlight","weight","standard_fte","note_1"];

function periodStandardCol(proj){
  return {standard_fte: r => {
    if (!proj || !r.period_name) return "";
    const v = num(stdWeight(S.model, proj, r.period_name));
    if (v === null || v === undefined) return "none — V-19";
    const w = num(r.weight);
    return `${v.toFixed(2)}`
      + (w === null || w === undefined ? "" : ` → ${(v * w).toFixed(2)} a month`);
  }};
}

function projDetail(pid){
  const M = S.model, pr = M.projects[pid];
  /* Clicking a row that has not been saved yet makes its identifier the selection, and
     the model does not know that identifier: the timeline and the utilisation chart need
     a RECORD - dates, a name, a calculation - and a draft has none of that. It used to
     throw here, which took the whole re-render with it and left the tab as it was, so
     the click appeared to do nothing at all. Fall back to the panels a plan being typed
     from scratch uses, which are built for exactly this state. */
  if (!pr) return scratchProject(M.raw.Project.find(r => r.project_id === pid) || null);
  /* IN VIEW, LIKE THE PERSON TAB (R-82): the utilisation chart is the project's work the
     filters keep, the timeline is drawn over the horizon, and the milestones, periods and
     stated months listed are the ones in the horizon - each list saying how many it leaves
     out. A row being entered, or changed in this session, always stays. */
  const V = workView(), T = touchedRows();
  const util = chartProjectUtil(pid, V);
  // `|| m.__new` so a row the user just created is visible even before its parent key
  // is filled in. Seeding usually covers it; this covers the case where it cannot.
  const msAll = childrenOf(M.raw.Milestone, "project_id", pid)
    .sort((a,b) => (a.milestone_date||0) - (b.milestone_date||0));
  const ms = msAll.filter(m => stickyRow("Milestone", m, T)
    || !(m.milestone_date instanceof Date) || spanInHorizon(m.milestone_date, m.milestone_date));
  const perAll = childrenOf(M.raw.ProjectPeriod, "project_id", pid);
  const perRows = perAll.filter(x => stickyRow("ProjectPeriod", x, T)
    || spanInHorizon(x.period_start, x.period_end));
  const per = (M.periods[pid] || []);
  const derived = per.some(p => p.__derived);
  return `<div class="panel" data-panel="proj-timeline">
      <div class="phead"><h2>Project timeline — ${esc(pr.project_name)}</h2>
        ${resBadge(pid)}
        <span class="scope k">${per.length} period(s) &#183; ${msAll.length} milestone(s)</span></div>
      <p class="cap">The same run-chart as the Overall tab, for this project alone: one band per
        period, in the default colour from <strong>Period colours</strong> (General
        assumptions) unless you choose another in <strong>Highlight</strong> in the Periods
        table below, gray where neither sets one, and shaded darker as the period weight
        rises, with every
        milestone marked. The two DB locks are red — they are what the period derivation hangs on.
        <strong>Hover any band or marker</strong> for its dates, weight and average load.
        <strong>Drawn over the horizon</strong>, ${isoOf(S.from)} to ${isoOf(S.to)}.</p>
      ${projReaches(pid) ? `<div class="scrollx fit">${chartGantt([pid], {single:true,
        window: horizonDates(),
        note:`${ymd(pr.start_date)} &#8594; ${ymd(pr.end_date)}`
           + (pr.total_period_months ? ` &middot; ${pr.total_period_months} months` : "")
           + ` &middot; ${(M.periods[pid] || []).length} period(s), drawn over the horizon `
           + `${isoOf(S.from)} to ${isoOf(S.to)}. Edit the two tables below and this redraws.`})}</div>`
        : notDrawnNote(1, "This project runs")}</div>
    <div class="panel" data-panel="proj-util">
      <div class="phead"><h2>Utilisation — ${esc(pr.project_name)}</h2>
        <span class="scope k">${grid().length} months &#183; stacked by person</span>
        <button class="btn tiny primary" data-team="${att(pid)}"
          data-tip="${att("<b>Change the team</b><br>Swap, add or take people off this project in "
            + "one place, with each person's load beside them. Kept when you press Save.")}"
          >Change team</button></div>
      <p class="cap">Monthly resource for the selected project, <strong>each bar split into the
        people who make it up</strong>. A project has no absolute ceiling or floor, so the reference
        lines are <strong>relative</strong>: twice and half the average an active project draws across
        the portfolio (${util.portAvg.toFixed(2)} FTE), plus this project's own average over its full
        life (${util.ownAvg.toFixed(2)} FTE). They are context, not pass or fail.
        ${V.narrowed ? `<strong>Only the work the filters keep is stacked</strong> — the people,
        roles and departments chosen above; where that leaves part of a month out, its pop-up
        says what the whole month comes to. ` : ""}<strong>Hover any segment</strong> for that
        person's role and share of the month.</p>
      <div class="scrollx fit">${util.svg}</div></div>
    ${manualPanel("project", pid, {horizon: true})}
    <div class="two">
      <div class="panel" data-panel="proj-ms">
        <div class="phead"><h2>Milestones — ${esc(pr.project_name)}</h2>
          <button class="btn tiny" data-act="blankms" data-pid="${att(pid)}"
            data-tip="${att(HELP.blankms)}">Blank list</button>
          <span class="scope k">${ms.length} row(s)${msAll.length > ms.length
            ? ` &#183; ${msAll.length - ms.length} outside the view` : ""}</span></div>
        <p class="cap">CTA submission and the DB locks set the period boundaries.
          <strong>Blank list</strong> lays out the standard milestone names with their dates
          empty, so only the dates have to be typed. The milestones dated inside the horizon are
          listed; the derivation reads every one of them.</p>
        ${dataTable("Milestone", ms, ["milestone_name","milestone_date","milestone_highlight","note_1"])}
        ${outOfViewNote(msAll.length - ms.length, "milestone", "milestones")}</div>
      <div class="panel" data-panel="proj-per">
        <div class="phead"><h2>Periods — ${esc(pr.project_name)}</h2>
          ${periodGenButton(pr, pid)}
          <span class="scope k">${derived ? `${per.length} row(s) &#183; derived`
            : `${perRows.length} row(s)${perAll.length > perRows.length
              ? ` &#183; ${perAll.length - perRows.length} outside the view` : ""}`}</span></div>
        <p class="cap">${derived ? (rulesFor(M, pr.project_type)
            ? `Derived from the milestones above by the <strong>Period derivation rules</strong> for
               ${esc(pr.project_type)}${ruleSource(M, pr.project_type)
                 ? ` — the same as ${esc(ruleSource(M, pr.project_type))}` : ""} (General assumptions).`
            : "Derived from the milestones above by the built-in rule.") : "As entered in the workbook."}
          Names are unique within a project, so <code>project_id + period_name</code> identifies a row.
          <code>standard_fte</code> beside the weight is the <strong>standard monthly FTE</strong>
          this period selects for a project of this type, phase and work scope — looked up, not
          stored here — and the two multiplied are the month's demand.</p>
        ${derived
          ? `<p class="note">These periods were DERIVED from the milestones above because the workbook
             carries none for this project. Adding a row here starts a hand-entered set, which the
             application will then use as given.</p>`
          : ""}
        ${dataTable("ProjectPeriod", perRows, PERIOD_COLS, null, null, periodStandardCol(pr))}
        ${outOfViewNote(perAll.length - perRows.length, "period", "periods")}
        </div>
    </div>`;
}

/* The child sections while their parent is still being typed.
 *
 *  The full detail panel needs a parent RECORD: dates for the timeline, a name for every
 *  heading, a calculation to draw. A row still being entered has none of that - it is not
 *  even parsed into the model yet. But the SECTIONS have to be on screen from the start.
 *  A plan is entered top down, and a Milestones table that only appears once the project
 *  is saved reads as a Milestones table that does not exist; someone building their first
 *  plan has no way to know it is coming.
 *
 *  So the tables are drawn from the beginning, scoped to the draft's own identifier the
 *  moment it has one, and locked with the reason until it does.
 */
function scratchProject(draft){
  const M = S.model;
  const pid = draft ? draft.project_id : null;
  const who = draft && draft.project_name ? ` — ${esc(draft.project_name)}`
            : pid ? ` — ${esc(pid)}` : "";
  const lock = pid ? null
    : (draft ? "Give the project above a project_id first — a milestone attaches to it by "
             + "that identifier, and a row with nothing to attach to is dropped when the "
             + "file is read back."
             : "Add a project above first. Milestones and periods belong to one.");
  const ms = pid ? childrenOf(M.raw.Milestone, "project_id", pid)
                 : [];
  const per = pid ? childrenOf(M.raw.ProjectPeriod, "project_id", pid) : [];
  return `<div class="two">
      <div class="panel" data-panel="proj-ms">
        <div class="phead"><h2>Milestones${who}</h2>
          ${pid ? `<button class="btn tiny" data-act="blankms" data-pid="${att(pid)}"
            data-tip="${att(HELP.blankms)}">Blank list</button>` : ""}
          <span class="scope k">${ms.length} row(s)</span></div>
        <p class="cap">CTA submission and a DB lock are the two the period derivation hangs
          on — enter those and the seven clinical periods are computed for you. The other
          eight names are markers.</p>
        ${dataTable("Milestone", ms, ["milestone_name","milestone_date","milestone_highlight","note_1"],
                    null, null, null, lock)}</div>
      <div class="panel" data-panel="proj-per">
        <div class="phead"><h2>Periods${who}</h2>
          ${pid ? `<button class="btn tiny" data-act="autoper" data-pid="${att(pid)}"
            data-tip="${att(HELP.autoper)}">Auto derivation</button>` : ""}
          <span class="scope k">${per.length} row(s)</span></div>
        <p class="cap">Leave this empty for a clinical trial and let the milestones derive it —
          by the <strong>Period derivation rules</strong> for its type on General assumptions,
          or the built-in rule where the type has none. An <code>Others</code> project with no
          rules is not derived — enter Planning / Develop / Close here yourself, with no gap and
          no overlap.</p>
        ${dataTable("ProjectPeriod", per, PERIOD_COLS, null, null,
          periodStandardCol(draft), lock)}</div>
    </div>`;
}

function scratchPerson(draft){
  const M = S.model;
  const sid = draft ? draft.person_id : null;
  const who = draft && draft.person_name ? ` — ${esc(draft.person_name)}`
            : sid ? ` — ${esc(sid)}` : "";
  const lock = sid ? null
    : (draft ? "Give the person above a person_id first — an assignment attaches to it by "
             + "that identifier."
             : "Add a person above first. An assignment is one person on one project.");
  const asg = sid ? childrenOf(M.raw.Assignment, "person_id", sid) : [];
  const aid = selectedAssignment(asg);
  const ppw = aid ? M.raw.PersonPeriodWeight.filter(w =>
    w.assignment_id === aid || (w.__new && !w.assignment_id)) : [];
  return `<div class="stack1">
      <div class="panel" data-panel="pers-asg">
        <div class="phead"><h2>Assignments${who}</h2>
          <span class="scope k">${asg.length} row(s)</span></div>
        <p class="cap">One row per person + project + role. Type the project NAME and
          <code>project_id</code> follows. <strong>+ row</strong> allocates the next
          <code>assignment_id</code>, and clicking a row selects it for the overrides below.</p>
        ${dataTable("Assignment", asg,
          ["assignment_id","project_name","project_id","role_name","assign_start_date",
           "assign_end_date","person_weight","note_1","note_2","note_3"],
          "assignment_id", aid, null, lock)}</div>
      <div class="panel" data-panel="pers-ppw">
        <div class="phead"><h2>Weight overrides${who}</h2>
          <span class="scope k">${ppw.length} window(s)</span></div>
        <p class="cap">Only needed where someone's share of a project CHANGES for a stretch of
          months. The window <strong>replaces</strong> <code>person_weight</code> for the months
          it covers — it does not multiply it — and belongs to the assignment selected above.</p>
        ${dataTable("PersonPeriodWeight", ppw,
          ["assignment_id","project_name","role_name","period_start","period_end",
           "weight_override","reason"], null, null,
          {project_name: r => {
             const a = assignmentById(r.assignment_id);
             return a ? projectNameOf(a.project_id) : "";
           },
           role_name: r => {
             const a = assignmentById(r.assignment_id);
             return a ? (a.role_name ?? "") : "";
           }},
          aid ? null : "Add an assignment above first — an override belongs to one.")}</div>
    </div>`;
}

function renderPersTab(){
  const M = S.model;
  // tabPeople, not activePeople: somebody entered but not yet assigned to anything still
  // belongs on the tab where you assign them - until a project or role filter is set, when
  // the tab lists the people with work it keeps (R-81).
  const sids = tabPeople().sort();
  const cols = entryCols("Person");
  if (!sids.length){
    const drafts = M.raw.Person.filter(r => r.__new || !hasKey("Person", r));
    // As on the project tab: the draft becomes the selection, so an assignment added
    // below inherits its person_id instead of being created with no parent.
    const draft = drafts.find(r => r.person_id) || drafts[0] || null;
    S.selPers = draft && draft.person_id ? draft.person_id : null;
    el("t-pers").innerHTML = Object.keys(M.people).length
      ? `<div class="panel"><p class="note">Nobody matches the current filters. `
        + `<strong>Reset filters</strong> above to see everyone.</p></div>`
      : `<div class="panel" data-panel="people">
          <div class="phead"><h2>People</h2>
            <span class="scope k">${drafts.length ? `${drafts.length} being entered`
                                                  : "nothing yet"}</span></div>
          <p class="cap">${drafts.length
            ? `Fill the row in, then press <strong>Save</strong> — the utilisation chart
               appears once the person is saved. The two tables below can be filled in as
               soon as they have an identifier.`
            : `There is nobody in this plan yet. <strong>+ row</strong> adds the first
               person.`} Their assignments — which project, which role, how much of them —
            are entered below.</p>
          ${dataTable("Person", drafts, cols, "person_id", null)}</div>
        ${scratchPerson(draft)}`;
    return;
  }
  if (!stickySel("Person", S.selPers) && (!S.selPers || !sids.includes(S.selPers)))
    S.selPers = sids[0];
  const sid = S.selPers, pe = M.people[sid];
  const keepP = new Set(sids);

  const prows = M.raw.Person.filter(r => keepP.has(r.person_id) || r.__new
                                      || !hasKey("Person", r) || r.person_id === sid);
  const V = personView();
  el("t-pers").innerHTML =
    `<div class="panel" data-panel="trend">
      <div class="phead"><h2>Monthly load trend</h2>
        <span class="scope k">${grid().length} months &#183; ${sids.length} people</span></div>
      <p class="cap">One line per person, sharing one baseline, with the over-allocation ceiling
        marked. The stacked chart below the selection says what one person's month is made of;
        these lines say who is rising and who is falling.
        ${V.narrowed ? `<strong>Each line is the person's work on the projects and roles the
        filters keep</strong>, not their whole load. ` : ""}<strong>Hover any line</strong> for
        its total, mean and peak month.</p>
      <div class="scrollx fit">${personLines(sids, V)}</div></div>
    <div class="panel" data-panel="people">
      <div class="phead"><h2>People</h2>
        <span class="scope k">${prows.length} in the current filter</span></div>
      <p class="cap">Editable, same rules as the project table — clicking a row selects it, and
        <strong>+ row</strong> inserts directly below.</p>
      ${filterTable("Person", prows, cols, "person_id", sid)}</div>
    <div id="persDetail">${persDetail(sid)}</div>`;
}

/** The person's assignments as the Assignments table lists them (R-81): the ones in view -
 *  on a project and in a role the filters keep, reaching into the horizon - and any still
 *  being entered or added in this session, which stay where they can be finished. From raw,
 *  not from M.assignments: the model's array is rebuilt by validate() and excludes anything
 *  it rejected, so a row being repaired would vanish while edited. `hidden` is how many of
 *  the person's rows the view leaves out, for the line that says so. */
const asgListed = (r, T) => stickyRow("Assignment", r, T || touchedRows()) || asgInView(r);
function personAssignments(sid){
  const all = childrenOf(S.model.raw.Assignment, "person_id", sid), T = touchedRows();
  const shown = all.filter(r => asgListed(r, T));
  return {shown, hidden: all.length - shown.length};
}

function persDetail(sid){
  const M = S.model, pe = M.people[sid];
  if (!pe) return scratchPerson(M.raw.Person.find(r => r.person_id === sid) || null);
  const {shown: asg, hidden} = personAssignments(sid);
  // PersonPeriodWeight is a child of ASSIGNMENT, not of person, so it follows the
  // assignment selected above it - the same relationship Milestones and Periods have to
  // the project selected above them. Scoping it to the person instead showed every
  // window this person carries across every project at once, which is a list of things
  // that have nothing to do with each other.
  const aid = selectedAssignment(asg);
  const V = personView();
  return `<div class="panel" data-panel="pers-util">
      <div class="phead"><h2>Utilisation — ${esc(pe.person_name)} (${esc(sid)})</h2>
        <span class="scope k">${grid().length} months &#183; stacked by project</span></div>
      <p class="cap">Monthly load across the horizon, <strong>each bar split into the projects that
        make it up</strong> — the total says whether this person is over the ceiling, the split says
        because of what. Every project keeps the same colour here as on the Overall tab.
        ${V.narrowed ? `<strong>Only the projects and roles the filters keep are drawn</strong>; where
        they leave part of a month out, its pop-up says what the whole month comes to. ` : ""}
        <strong>Hover any segment</strong> for that project's milestones and share of the month, and
        for the person's total. Dashed lines are the ceiling and floor — the same two figures for
        everyone, since both thresholds are absolute.</p>
      <div class="scrollx fit">${chartPersonStrip(sid, V)}</div></div>
    ${persTimeline(sid)}
    ${/* ONE COLUMN, NOT TWO. These three tables were a two-column grid with Assignments
         on the left and the overrides and estimation stacked on the right, which gave
         each of them half a screen. Every one of the three is WIDE - Assignments carries
         eleven columns, Monthly estimation carries eight and one of those is a sentence
         of arithmetic - so half a screen meant all three scrolled sideways all the time.
         Full width and stacked reads them in the order they are worked in: pick the
         assignment, then its overrides, then its months. */""}
    <div class="stack1">
      <div class="panel" data-panel="pers-asg">
        <div class="phead"><h2>Assignments — ${esc(pe.person_name)} (${esc(sid)})</h2>
          <span class="scope k">${asg.length} row(s)${hidden ? ` &#183; ${hidden} outside the view`
            : ""}</span></div>
        <p class="cap">Fill in <code>project_name</code> — <code>project_id</code> is derived from it.
          Editing the identifier directly still works and the name follows instead.
          <strong>Clicking a row selects it</strong>, which drives the two panels below it.
          <strong>+ row</strong> allocates the next <code>assignment_id</code>.</p>
        ${dataTable("Assignment", asg,
          ["assignment_id","project_name","project_id","role_name","assign_start_date",
           "assign_end_date","person_weight","estimation_type","note_1","note_2","note_3"],
          "assignment_id", aid)}
        ${outOfViewNote(hidden, "assignment", "assignments")}</div>
      <div id="asgDetail">${overridesPanel(sid)}</div>
    </div>`;
}

/** When one person is on each of their projects: the bars the timeline draws under the
 *  rows, and the projects in timeline order. Shared with the person's card (R-67). Only the
 *  assignments in view (R-81): the timeline beside the other sections shows what they do. */
function personSpans(sid){
  const M = S.model, assign = {};
  for (const a of M.assignments){
    if (a.person_id !== sid || !M.projects[a.project_id] || !asgInView(a)) continue;
    (assign[a.project_id] ||= []).push({from: a.assign_start_date || null,
      to: a.assign_end_date || null, role: a.role_name, weight: a.person_weight});
  }
  return {assign, pids: Object.keys(assign).sort(byRank)};
}

/** THE PROJECTS THIS PERSON IS ON, AS A TIMELINE (R-65). The Overall tab's Project
 *  timeline, cut to the projects the selected person has an assignment on - the same
 *  bands, milestones and colours - with a bar under each row for when they are on it.
 *  "What is coming up on the work I am part of" is asked of a person, and until now it
 *  could only be answered by filtering the Overall tab by hand.
 *
 *  AND IN VIEW (R-81). It used to draw every project the person is on, whatever the
 *  filters said; asked for from the field, the horizon and the filters apply here as to
 *  every other section of the tab - the projects and roles they keep, drawn over the
 *  horizon's months, so it lines up with the utilisation chart above it. */
function persTimeline(sid){
  const M = S.model, pe = M.people[sid] || {};
  const {assign, pids} = personSpans(sid);
  const who = pe.person_name || sid;
  const any = M.assignments.some(a => a.person_id === sid);
  return `<div class="panel" data-panel="pers-timeline">
      <div class="phead"><h2>Project timeline — ${esc(who)}</h2>
        <span class="scope k">${pids.length} project(s)</span></div>
      <p class="cap">The projects ${esc(who)} is assigned to, drawn as on the Overall tab:
        one row per project, its periods as bands and its milestones as markers.
        <strong>The bar under each row is when ${esc(who)} is on it</strong>, one per
        assignment. The vertical line is today. Hover any band, marker or bar for detail.
        <strong>Drawn over the horizon</strong>, ${isoOf(S.from)} to ${isoOf(S.to)}, for the
        projects and roles the filters keep; the dates under each name are the project's own.</p>
      ${pids.length ? `<div class="scrollx xl">${chartGantt(pids, {assign, who,
          window: horizonDates(),
          note: `${pids.length} project(s) ${esc(who)} has an assignment on in view — the `
            + `horizon ${isoOf(S.from)} to ${isoOf(S.to)} and the filters above.`})}</div>`
        : any
        ? `<p class="note">None of ${esc(who)}'s assignments is in view. Widen the horizon or
            <strong>Reset filters</strong> above to see their projects.</p>`
        : `<p class="note">${esc(who)} has no assignment yet. Add one under Assignments and
            the project appears here.</p>`}</div>`;
}

/** WHICH ASSIGNMENT THE PANEL BELOW IS ABOUT, in one line.
 *
 *  Two panels hang off the selected assignment - the weight overrides and the monthly
 *  estimation - and both of them are headed by a person's name and a person's id, which
 *  is the one thing that does NOT tell you which of that person's five assignments you
 *  are looking at. The assignment_id alone would not either: ASG-203 is not a fact
 *  anybody carries around. So the line names the project, the role, the window and the
 *  weight, which together are what makes one assignment recognisable.
 *
 *  ONE FUNCTION FOR BOTH PANELS. They sit one under the other now, so two versions of
 *  this line that had drifted would be visible side by side on the same screen.
 *
 *  THE WINDOW SHOWN IS THE ONE ACTUALLY USED. A blank assignment date means the
 *  PROJECT's date (REQ-CAL-15), so the dates are filled in from the project where the
 *  row leaves them empty - and marked, because "2027-01-01 ~ 2029-06-30" typed onto the
 *  row and the same pair inherited from the project are different facts, and somebody
 *  deciding whether to edit the row needs to know which they are looking at. */
function assignmentLine(aid){
  const M = S.model;
  const a = aid ? (M.raw.Assignment || []).find(x => x.assignment_id === aid) : null;
  if (!a)
    return `<p class="asgline muted">No assignment selected — click a row in Assignments.</p>`;
  const pr = M.projects[a.project_id] || {};
  const s = a.assign_start_date || pr.start_date;
  const e = a.assign_end_date || pr.end_date;
  const whole = !a.assign_start_date && !a.assign_end_date;
  const w = a.person_weight;
  return `<p class="asgline"><strong>Assignment (${esc(a.assignment_id ?? "—")})</strong>: `
    + `${esc(pr.project_name ?? a.project_id ?? "—")} / ${esc(a.role_name ?? "—")} / `
    + `${ymd(s) || "—"} ~ ${ymd(e) || "—"}`
    + (whole ? `<span class="tr"> · the whole project</span>` : "")
    + ` / weight ${w === null || w === undefined ? "—" : Number(w).toFixed(2)}</p>`;
}

/** The overrides UNDER the Assignments table, in their own element.
 *
 *  Separate so that selecting an assignment can redraw THIS and nothing else. Redrawing
 *  the whole person panel would rebuild the Assignments table too - and clicking a cell
 *  both selects the row and puts the caret in it, so the cell would be replaced under the
 *  caret and the edit could never be typed. The project and person tables avoid this by
 *  living outside the panel they drive; this table drives the panels below it, so the
 *  boundary has to be drawn here instead. */
function overridesPanel(sid){
  const M = S.model, pe = M.people[sid];
  const aid = selectedAssignment(personAssignments(sid).shown);
  /* R-81: a window wholly outside the horizon is left out like everything else on the tab,
     and said to be. One still being entered - no dates yet - always stays. */
  const T = touchedRows();
  const ppwMine = M.raw.PersonPeriodWeight.filter(w =>
    (aid && w.assignment_id === aid) || (w.__new && !w.assignment_id));
  const ppw = ppwMine.filter(w => stickyRow("PersonPeriodWeight", w, T)
    || spanInHorizon(w.period_start, w.period_end));
  const nAll = (M.raw.PersonPeriodWeightAll || []).filter(w => w.person_id === sid
    && (stickyRow("PersonPeriodWeightAll", w, T) || spanInHorizon(w.period_start, w.period_end))).length;
  /* R-79: the override for ALL of the person's assignments is kept as the one row it is,
     in a table of its own at the top of the section - so it can be seen, changed (in its
     cells, or with Edit, which reopens the dialog on it) and taken back (the cross) as one
     thing, long after it was made. See 13g_override.js. */
  return `<div class="panel" data-panel="pers-ppw">
      <div class="phead"><h2>Weight overrides — ${esc(pe.person_name)} (${esc(sid)})</h2>
        <span class="scope k">${nAll} for all assignments &#183; ${ppw.length} window(s)</span></div>
      <div class="pwsubh" data-sub="all"><h3>For all of ${esc(pe.person_name || sid)}'s assignments</h3>
        <button class="btn tiny primary" data-act="ppwall" data-sid="${att(sid)}"
          data-tip="${att(`<b>All of ${pe.person_name || sid}'s assignments at once</b><br>One `
            + "override for a stretch of months — part-time, leave, a secondment — for every "
            + "assignment. Shown assignment by assignment before anything is written, and kept "
            + "here as one row you can change or take back later.")}"
          >All assignments&#8230;</button></div>
      <p class="cap"><strong>For all assignments:</strong> one row per stretch of months, applied
        <strong>on top of</strong> each assignment's own weight in those months —
        <strong>multiplied</strong> (0.5 is half time) or <strong>set</strong> to one figure —
        including assignments added later. Change a row in place or with <strong>Edit</strong>;
        the <strong>&#10005;</strong> takes it back, and every assignment returns to its own
        weight.</p>
      ${overrideAllTable(sid)}
      <div class="pwsubh pwsep" data-sub="one"><h3>For one assignment</h3></div>
      ${assignmentLine(aid)}
      <p class="cap"><strong>For one assignment:</strong> replaces <code>person_weight</code> for
        the window it covers, for <strong>this assignment only</strong>. One assignment may carry
        several non-overlapping windows. For a change that applies to the person rather than one
        project — part-time for six months, a leave — use <strong>All assignments</strong>
        above instead.</p>
      ${dataTable("PersonPeriodWeight", ppw,
        ["assignment_id","project_name","role_name","period_start","period_end",
         "weight_override","reason"], null, null,
        {project_name: r => {
           const a = assignmentById(r.assignment_id);
           return a ? projectNameOf(a.project_id) : "";
         },
         role_name: r => {
           const a = assignmentById(r.assignment_id);
           return a ? (a.role_name ?? "") : "";
         }})}
      ${outOfViewNote(ppwMine.length - ppw.length, "window", "windows")}</div>
    ${aid ? manualPanel("assignment", aid, {horizon: true}) : ""}`;
}

/* The assignment a window points at, and the project it names — read from RAW rather
   than from the validated model.
   M.assignments excludes anything still being entered, and M.projects excludes a project
   that has not been saved, so the two lookup columns beside a window went blank until the
   user pressed Save on the table above. Those columns exist precisely so that, while
   typing, you can see the window is attached to the right piece of work; blank at exactly
   that moment is when they are least useful. */
const assignmentById = aid =>
  (S.model.raw.Assignment || []).find(a => a.assignment_id === aid) || null;
const projectNameOf = pid =>
  (S.model.projects[pid] || {}).project_name
  || ((S.model.raw.Project || []).find(p => p.project_id === pid) || {}).project_name || "";

/** The assignment the overrides table hangs off: the one clicked, while it is still one
 *  of the rows on screen, otherwise the first. Held in S rather than derived each time,
 *  so it survives an edit that re-renders the panel. */
function selectedAssignment(asg){
  const ids = asg.map(a => a.assignment_id).filter(Boolean);
  if (!ids.includes(S.selAsg)) S.selAsg = ids[0] ?? null;
  return S.selAsg;
}

/* What an empty work_scope_type says on screen. Blank would read as "not filled in
   yet", which is the opposite of what it means: the row applies to every scope, on
   purpose, and it is usually the only row there is. */
const scopeLabel = r => r.work_scope_type ? String(r.work_scope_type) : "any scope";

/** A sheet of figures keyed on several columns, read as a matrix: one line per key, one
 *  column per `colKey`, the figure `valKey` in each place.
 *
 *  `edit` - {sheet, keyCols} - makes it the place the figures are CHANGED, too (R-69).
 *  Every figure is the same editable cell the tables use, over the row it comes from, so
 *  it goes through the same checks, change log and Save; and an empty place is a cell
 *  that CREATES its row, carrying the key it stands for - the line's own key columns, as
 *  the file spells them, and the column's name. The matrix is where a standard is read,
 *  and it was the one place it could not be corrected: the rows it is made of are the
 *  second view, and finding one figure among 289 rows to change what the matrix showed
 *  at a glance was the wrong way round. */
function wmatrix(rows, keyOf, labelOf, colKey, valKey, edit){
  const cols = [], keys = [], grid = {}, at = {}, keyRaw = {};
  let vmax = 0;
  for (const r of rows){
    if (!cols.includes(r[colKey])) cols.push(r[colKey]);
    const k = keyOf(r).join(" · ");
    if (!keys.includes(k)){
      keys.push(k);
      if (edit) keyRaw[k] = Object.fromEntries(edit.keyCols.map(c => [c, r[c] ?? null]));
    }
    grid[k + "||" + r[colKey]] = num(r[valKey]);
    at[k + "||" + r[colKey]] = r;
    vmax = Math.max(vmax, num(r[valKey]) || 0);
  }
  /* ROWS AND COLUMNS ADDED HERE (R-82), with + Row and + Column: a key or a period no figure
     names yet, drawn empty after the others with every place in it ready to take one. Held
     as a view until a figure is typed - then the row it makes is in the data and the line
     is drawn from that like any other. */
  const extra = edit && edit.id ? (S.genView.mx[edit.id] || {}) : {};
  const newKeys = new Set(), newCols = new Set();
  for (const kr of (extra.rows || [])){
    const k = keyOf(kr).join(" · ");
    if (keys.includes(k)) continue;
    keys.push(k); newKeys.add(k);
    keyRaw[k] = Object.fromEntries(edit.keyCols.map(c => [c, kr[c] ?? null]));
  }
  for (const c of (extra.cols || [])) if (!cols.includes(c)){ cols.push(c); newCols.add(c); }
  const head = cols.map(c => `<th${newCols.has(c) ? ` class="mxnew" data-tip="${att(
    "<b>Added here</b><br>Kept once a figure is typed under it.")}"` : ""}>${esc(c)}</th>`).join("");
  const body = keys.map(k => {
    const [nm, sub] = labelOf(k);
    const tds = cols.map(c => {
      const v = grid[k + "||" + c], r = at[k + "||" + c];
      const where = `<b>${esc(nm)}</b> &#183; ${esc(c)}<br><span class="tr">${esc(sub)}</span>`;
      /* EVERY EMPTY PLACE TAKES A FIGURE (R-82). Until then only a period the type has by
         the built-in list could be filled, so a column added for a period of the plan's own
         took a figure only on the line it was added from. A figure for a period this type's
         projects do not have is kept, and said to be unused until one of them has it. */
      if (edit && !r){
        const listed = colKey !== "period_name" || !keyRaw[k]
          || periodOrder(S.model, keyRaw[k].project_type).includes(String(c));
        return `<td class="c z mk" contenteditable="true" data-mknew="${att(edit.sheet)}" `
          + `data-col="${att(valKey)}" data-keys="${att(JSON.stringify({...keyRaw[k], [colKey]: c}))}" `
          + `data-tip="${att(`${where}<br>No figure yet — type one to add it.` + (listed ? ""
            : `<br><span class="tr">${esc(c)} is not one of the periods ${CLINICAL_TYPES.has(
                keyRaw[k].project_type) ? "a clinical trial" : "an 'Others' project"} has on `
              + `General assumptions — a figure here is kept, and used once a project has a `
              + `period of this name.</span>`))}"></td>`;
      }
      const cell = edit
        ? ` contenteditable="true" data-sheet="${att(edit.sheet)}" data-row="${r.__row}" `
          + `data-col="${att(valKey)}" data-tip="${att(`${where}<br>Click to change it.`)}"`
        : "";
      const marked = edit && S.editedCells.has(`${edit.sheet}|${r.__row}|${valKey}`) ? " edited" : "";
      if (v === undefined || v === null)
        return edit ? `<td class="c z mx${marked}"${cell}></td>` : '<td class="c z">&middot;</td>';
      const i = seqStep(v, vmax);
      return `<td class="c${edit ? " mx" : ""}${marked}"${cell} `
        + `style="background:${SEQ[i]};color:${i>6?"#fff":"var(--ink)"}">${v.toFixed(2)}</td>`;
    }).join("");
    return `<tr${newKeys.has(k) ? ` class="mxnew"` : ""}><th class="rh"><span class="nm">${esc(nm)}</span>`
      + `<span class="sub">${esc(sub)}</span>`
      + (newKeys.has(k) ? `<span class="sub mxnewtag">added here — kept once a figure is typed</span>` : "")
      + `</th>${tds}</tr>`;
  }).join("");
  return `<table class="grid-t"${edit && edit.id ? ` data-mx="${att(edit.id)}"` : ""}>`
    + `<thead><tr><th class="rh">&nbsp;</th>${head}</tr></thead>`
    + `<tbody>${body}</tbody></table>`;
}

/* ============================================ + Row and + Column on a matrix (R-82)

   ASKED FOR FROM THE FIELD: new rows and columns can be added in the Matrix view, and every
   empty place where a row and a column cross can be filled. A row was only ever a key some
   figure already had, and a column a period some row already named - so a new standard
   meant leaving for Rows & editing to type one row, and coming back to a matrix that still
   offered nothing else in its column. Now each matrix has + Row and + Column: the key or
   the period, picked from the plan's own lists or typed, and the line appears empty with
   every place ready to take a figure. A new period can be put on the plan's period list in
   the same step - without that, a project naming it is told the name is not one the plan
   knows (V-15). */
const MX_DEF = {
  pws: {sheet:"PeriodFTEStandard", title:"Standard period FTE", kind:"clinical",
        keyCols:["project_type","clinical_phase","work_scope_type"]},
  rfc: {sheet:"RoleFactor", title:"Role factors", kind:"clinical",
        keyCols:["project_type","clinical_phase","work_scope_type","role_name"]},
  rfo: {sheet:"RoleFactor", title:"Role factors — Others", kind:"others",
        keyCols:["project_type","clinical_phase","work_scope_type","role_name"]},
};
function mxTools(id){
  return `<div class="mxtools" data-mx="${att(id)}">`
    + `<button class="btn tiny" data-mxadd="${att(id)}|row" data-tip="${att("<b>+ Row</b><br>A new "
      + "line in this matrix: pick its key from the plan's lists, or type a new one. Every place "
      + "in it then takes a figure.")}">+ Row</button>`
    + `<button class="btn tiny" data-mxadd="${att(id)}|col" data-tip="${att("<b>+ Column</b><br>A "
      + "period this matrix has no figures for yet. Every place under it then takes a figure; a "
      + "new name can go on the plan's period list in the same step.")}">+ Column</button>`
    + `<span class="mxhint">Type into any <strong>&middot;</strong> to add a figure. A row or column
      added here is kept once a figure is typed into it.</span></div>`;
}

/* The two weight sheets and the value lists are shown as MATRICES because that is how
   they read - 289 role-factor rows flat is a list nobody scans, and a role's shape
   across the periods is the point of keying it that way. But a matrix cannot carry row
   actions: one matrix row is six or seven workbook rows. So each has both views, and
   the toggle decides which. Reading and editing want different shapes; this stops one
   compromising the other. */
function viewToggle(id, label){
  const rows = S.genView[id] === "rows";
  return `<span class="vtog" data-view="${id}">`
    + `<button class="btn tiny${rows ? "" : " on"}" data-setview="${id}|matrix">Matrix</button>`
    + `<button class="btn tiny${rows ? " on" : ""}" data-setview="${id}|rows">Rows &amp; editing</button>`
    + `</span>`;
}

/** REQ-VC-01 / REQ-VC-02: what this build was written against, and whether the loaded
 *  workbook agrees with it. The first section of General assumptions since R-69: it was a
 *  strip at the head of every page, read by almost nobody and pushing the plan down for
 *  everybody - and it is a fact about the application's assumptions, so it sits with them.
 *  The header keeps the one figure people look for, the application's own version. */
function provenancePanel(){
  const M = S.model;
  const short = BUILT_AGAINST.map(d =>
    `<span><span class="plabel">${esc(d.what.replace("Programming ","").replace("Source data ",""))}</span> `
    + `<span class="pv">v${esc(d.ver)}</span></span>`).join("");
  const loaded = M ? num(M.config.schema_version) : null;
  const rows = BUILT_AGAINST.map(d =>
    `<tr><td>${esc(d.what)}</td><td><span class="pv">v${esc(d.ver)}</span></td>`
    + `<td><code>${esc(d.file)}</code></td><td>${esc(d.status)}</td></tr>`).join("");
  const loadedRow = M
    ? `<tr><td>Loaded workbook</td><td><span class="pv">schema v${loaded ?? "?"}</span></td>`
      + `<td><code>${esc(S.fileName)}</code></td>`
      + (String(loaded) === String(SCHEMA_EXPECTED)
          ? `<td class="ok">✓ matches the schema this application expects</td>`
          : `<td class="warn">▲ this application expects schema v${SCHEMA_EXPECTED} — see Data issues (V-09)</td>`)
      + `</tr>`
    : `<tr><td>Loaded workbook</td><td class="plabel">—</td><td colspan="2" class="plabel">nothing loaded yet</td></tr>`;
  return `<div class="panel" data-panel="gen-ver">
      <div class="phead"><h2>Version information</h2>
        <span class="scope">this build and the file it has open</span></div>
      <details id="prov"><summary id="provSum"><span><span class="plabel">Application</span> `
    + `<span class="pv">v${APP_VERSION}</span></span><span class="plabel">built against</span>${short}`
    + `</summary><div id="provBody">`
    + `<div class="scrollx tall"><table><thead><tr><th>Controlled document</th><th>Version</th><th>File</th>`
    + `<th>Status</th></tr></thead><tbody>${rows}${loadedRow}</tbody></table></div>`
    + `<p class="note">These are the documents this build implements. The application does not read them —
       they are recorded here so a file on someone's disk can be traced back to the issue it was built
       from. tools/check_consistency.py verifies the list against the repository on every run.</p>`
    + `</div></details></div>`;
}

/** PERIOD DERIVATION RULES (schema 17, R-70): how Auto derivation works out a project's
 *  periods from its milestones, one project type at a time. Every period of the type is
 *  a line - the ones with a rule are cells to type into, the ones without say so and
 *  offer one - so the table reads as the type's whole lifecycle, and a period that is
 *  not derived is visible as such rather than simply absent.
 *
 *  A TYPE MAY FOLLOW ANOTHER'S RULES (schema 18, R-71) - the 'Rules' choice above the
 *  table. Its lines are then the other type's rules, shown as they are and not typed into
 *  here: they are changed where they belong, on that type's table, and change for both.
 *  'Override' gives one period a rule of this type's own, which is then an ordinary line
 *  marked as the exception; deleting it puts the other type's rule back. */
function periodRulePanel(){
  const M = S.model, raw = M.raw.PeriodRule || [];
  const types = [...new Set([...(M.lists.project_type || []).map(String),
                             ...raw.map(r => r.project_type).filter(Boolean)])];
  let t = S.genView.prule;
  if (!types.includes(t)) t = types.find(x => CLINICAL_TYPES.has(x)) || types[0] || "";
  S.genView.prule = t;
  const mine = raw.filter(r => r.project_type === t && r.period_name);
  const order = periodOrder(M, t), used = new Set();
  const linkRow = ruleLinkRow(t), same = linkRow ? linkRow.same_as_type : "";
  const follows = ruleSource(M, t);
  /* What this type takes from the one it follows, period by period - resolved as the
     derivation resolves it, so the line shown is the rule that will be used. */
  const inherited = new Map(follows ? (rulesFor(M, follows) || [])
    .filter(r => order.includes(r.period_name)).map(r => [r.period_name, r]) : []);
  const offCell = (r, col) => {
    const v = num(r[col]);
    const marked = S.editedCells.has(`PeriodRule|${r.__row}|${col}`) ? " edited" : "";
    return `<td class="cell ccell num off${marked}" contenteditable="true" data-sheet="PeriodRule" `
      + `data-row="${r.__row}" data-col="${col}" data-ph="0">`
      + `${v === null || v === undefined ? "" : v > 0 ? "+" + v : String(v)}</td>`;
  };
  const offTxt = (r, mc, col) => {
    const v = num(r[col]);
    return !r[mc] || v === null || v === undefined ? "" : v > 0 ? "+" + v : String(v);
  };
  const line = (r, extra) => `<tr${extra ? ' class="odd"' : ""}>`
    + (extra ? cardCell("PeriodRule", r, "period_name", "period", "pn")
             : `<th class="pn">${esc(r.period_name)}${follows && inherited.has(r.period_name)
                 ? ` <span class="exc" data-tip="${att(`<b>${t}'s own rule</b><br>Used for this period `
                   + `in place of ${follows}'s. Delete it to use theirs again.`)}">own rule</span>` : ""}</th>`)
    + cardCell("PeriodRule", r, "start_milestone", "after the previous period")
    + offCell(r, "start_offset_days")
    + cardCell("PeriodRule", r, "end_milestone", "until the next period")
    + offCell(r, "end_offset_days")
    + cardCell("PeriodRule", r, "note_1", "")
    + cardDel("PeriodRule", r, follows && inherited.has(r.period_name)
        ? `own rule (${follows}'s is used again)` : "rule") + `</tr>`;
  /* Another type's rule, as it stands. Not cells: typing here would change the other
     type's rule from a table that is not its own, which is the one thing this must not
     look like it does. */
  const theirs = r => `<tr class="inh" data-from="${att(r.project_type)}"><th class="pn">${esc(r.period_name)}</th>`
    + `<td>${r.start_milestone ? esc(r.start_milestone) : `<span class="muted">after the previous period</span>`}</td>`
    + `<td class="num">${offTxt(r, "start_milestone", "start_offset_days")}</td>`
    + `<td>${r.end_milestone ? esc(r.end_milestone) : `<span class="muted">until the next period</span>`}</td>`
    + `<td class="num">${offTxt(r, "end_milestone", "end_offset_days")}</td>`
    + `<td class="inote">${r.note_1 ? esc(r.note_1) : ""}</td>`
    + `<td class="rowx"><button class="btn tiny" data-act="pruleover" data-type="${att(t)}" `
    + `data-period="${att(r.period_name)}" data-tip="${att(`<b>Override</b><br>Gives ${t} a rule of its own `
      + `for ${r.period_name}, starting from ${r.project_type}'s - change it from there. The other `
      + `periods go on following ${follows}.`)}">Override</button></td></tr>`;
  const body = order.map(p => {
    const r = mine.find(x => x.period_name === p && !used.has(x));
    if (r){ used.add(r); return line(r); }
    if (inherited.has(p)) return theirs(inherited.get(p));
    return `<tr class="norule"><th class="pn">${esc(p)}</th><td colspan="5" class="muted">No rule — `
      + `not derived for a ${esc(t)} project. <button class="btn tiny" data-act="pruleadd" `
      + `data-type="${att(t)}" data-period="${att(p)}">+ Add a rule</button></td><td></td></tr>`;
  }).join("") + mine.filter(r => !used.has(r)).map(r => line(r, true)).join("");
  const others = types.filter(x => x !== t);
  const n = x => (rulesFor(M, x) || []).length;
  const ct = CLINICAL_TYPES.has(t), has = n(t) > 0;
  /* Who could be followed: a type of the same kind - a clinical trial cannot take an
     'Others' project's periods - and not one that already follows this type, which would
     be a circle with no rules at the end of it. What is written is always offered, so
     the choice shows the file as it stands even where V-41 says the link does not hold. */
  const leadsTo = (x, to) => { for (let u = x, seen = new Set(); u && !seen.has(u); u = ruleLinkTarget(u)){
    if (u === to) return true; seen.add(u); } return false; };
  const choices = others.filter(x => CLINICAL_TYPES.has(x) === ct || x === same);
  if (same && !choices.includes(same)) choices.push(same);
  const sameSel = `<label class="prsame"><span>Rules for ${esc(t)}:</span> <select id="pruleSame" `
    + `data-type="${att(t)}" aria-label="Whose rules ${att(t)} uses"><option value="">its own</option>`
    + choices.map(x => {
        const circ = x !== same && leadsTo(x, t);
        return `<option value="${att(x)}"${x === same ? " selected" : ""}${circ ? " disabled" : ""}>`
          + `the same as ${esc(x)}${circ ? " — it follows this type" : n(x) ? ` (${n(x)} rules)` : " (no rules)"}</option>`;
      }).join("") + `</select></label>`;
  const how = follows && !inherited.size
    ? `<p class="note warn">${esc(t)} is set to use the rules of ${esc(follows)}, which has none
        for ${esc(t)}'s periods yet, so the link adds nothing — see Data issues (V-41).</p>`
    : follows
    ? `<p class="note prlink"><strong>${esc(t)}</strong> uses the rules of <strong>${esc(follows)}</strong>:
        the gray lines are theirs — change them on ${esc(follows)}'s table and they change for both.
        <strong>Override</strong> gives one period a rule of ${esc(t)}'s own; delete that and
        ${esc(follows)}'s is used again.</p>`
    : same ? `<p class="note warn">${esc(t)} is set to follow ${esc(same)}, but that link cannot be
        followed — see Data issues (V-41) for why. Until it is mended, ${esc(t)} uses only its own
        rules.</p>` : "";
  return `<div class="panel" data-panel="gen-prule">
      <div class="phead"><h2>Period derivation rules</h2>
        <span class="scope">PeriodRule</span>
        <span class="scope k">${raw.filter(r => r.period_name).length} rule(s)</span></div>
      <p class="cap">How <strong>Auto derivation</strong> on a project's Periods table works out
        each period's dates, by project type: a <strong>milestone</strong> the project has recorded,
        plus or minus a number of <strong>days</strong> — <strong>−1</strong> the day before it,
        <strong>1</strong> the day after (a plus sign is optional), <strong>0</strong> the day itself.
        Where a milestone is not recorded, or a rule names none, the date follows its neighbours:
        a start is the day after the previous period ends, an end the day before the next one
        starts (the first period starts with the project, the last ends with it). A period with
        <strong>neither</strong> of its milestones recorded is left out — no interim DB lock, no
        interim periods. Every derived date is shown, with how it was found, before anything is
        written. A type that runs like another can use <strong>the same</strong> rules as it.</p>
      <div class="prtypes" role="group" aria-label="Project type">${types.map(x => {
        const lk = ruleLinkTarget(x);
        return `<button type="button" class="btn tiny${x === t ? " on" : ""}" data-prtype="${att(x)}" `
          + `aria-pressed="${x === t}">${esc(x)} <span class="n">${n(x)}</span>`
          + (lk ? `<span class="lk" aria-label="${att(`the same as ${lk}`)}" data-tip="${att(
              `<b>The same as ${lk}</b><br>${x} uses ${lk}'s rules.`)}">=</span>` : "")
          + `</button>`; }).join("")}</div>
      <div class="prhead">${sameSel}</div>${how}
      <div class="ctwrap"><table class="ct cedit prt"><thead><tr><th>Period</th>
        <th>Starts from milestone</th><th class="num">± days</th><th>Ends on milestone</th>
        <th class="num">± days</th><th>Note</th><th></th></tr></thead><tbody>${body}</tbody></table></div>
      <div class="prfoot">${has
        ? (others.length ? `<label class="prcopy">Copy these rules to <select id="pruleCopy" `
            + `data-from="${att(t)}"><option value="">choose a type…</option>${others.map(x =>
              `<option value="${att(x)}">${esc(x)}${n(x) ? ` (has ${n(x)})` : ""}</option>`).join("")}`
            + `</select></label><span class="note">— a copy, which then changes on its own; `
            + `'the same as' keeps two types the same.</span>` : "")
        : ct ? `<span class="note">No rules for ${esc(t)} yet, so its projects are derived by the
              built-in rule.</span> <button class="btn tiny primary" data-act="prulestd"
              data-type="${att(t)}">Lay out the standard rules</button>`
             : `<span class="note">No rules for ${esc(t)}, so its projects' periods are entered by
              hand (Standard periods). Add a rule to a period above to derive them.</span>`}</div>
    </div>`;
}

function renderGenTab(){
  const M = S.model;
  const pwsRows = M.raw.PeriodFTEStandard, rfRows = M.raw.RoleFactor;
  const pws = S.genView.pws === "rows"
    ? filterTable("PeriodFTEStandard", pwsRows,
        ["project_type","clinical_phase","work_scope_type","period_name","standard_fte","note_1"])
    : `${mxTools("pws")}<div class="scrollx tall">${wmatrix(pwsRows,
        r => [r.project_type, r.clinical_phase, scopeLabel(r)],
        k => { const p = k.split(" · "); return [p[1] + " · " + p[2], p[0]]; },
        "period_name", "standard_fte",
        {sheet:"PeriodFTEStandard", id:"pws", keyCols:MX_DEF.pws.keyCols})}</div>`;

  const ct = rfRows.filter(r => CLINICAL_TYPES.has(r.project_type));
  const ot = rfRows.filter(r => !CLINICAL_TYPES.has(r.project_type));
  const rf = S.genView.rf === "rows"
    ? filterTable("RoleFactor", rfRows,
        ["project_type","clinical_phase","work_scope_type","period_name","role_name",
         "role_factor","role_note"])
    : `${mxTools("rfc")}<div class="scrollx tall">${wmatrix(ct,
        r => [r.project_type, r.clinical_phase, scopeLabel(r), r.role_name],
        k => { const p = k.split(" · "); return [p[3], p[0] + " · " + p[1] + " · " + p[2]]; },
        "period_name", "role_factor",
        {sheet:"RoleFactor", id:"rfc", keyCols:MX_DEF.rfc.keyCols})}</div>
       <h2 class="subhead">Role factors — Others</h2>
       ${mxTools("rfo")}<div class="scrollx">${wmatrix(ot, r => [r.project_type, r.role_name],
        k => { const p = k.split(" · "); return [p[1], p[0]]; }, "period_name", "role_factor",
        {sheet:"RoleFactor", id:"rfo", keyCols:MX_DEF.rfo.keyCols})}</div>`;

  const grouped = {};
  for (const r of M.raw.Lists) (grouped[r.list_name] ||= []).push(String(r.value));
  const lists = S.genView.lists === "rows"
    ? dataTable("Lists", M.raw.Lists, ["list_name","value","note_1"])
    : `<div class="scrollx tall"><table class="data-t lists-t"><thead><tr><th>list_name</th><th>values</th>
        <th>n</th><th>offered in</th></tr></thead><tbody>${Object.entries(grouped).map(([k, v]) => {
        // Which fields read the list (R-86) - a list read by none is said to be.
        const users = listUsers(k);
        return `<tr><td>${esc(k)}</td><td class="vals">${esc(v.join(", "))}</td>`
          + `<td class="num">${v.length}</td><td class="lusers">${users.length
            ? users.map(u => `<code>${esc(u)}</code>`).join(" ")
            : `<span class="muted">no field — name it after a column to offer it there</span>`}</td></tr>`;
      }).join("")}</tbody></table></div>`;
  const listable = listableColumns();

  el("t-gen").innerHTML = provenancePanel() +
    `<div class="panel" data-panel="gen-pws">
      <div class="phead"><h2>Standard period FTE for project types</h2>
        <span class="scope">PeriodFTEStandard</span>${viewToggle("pws")}</div>
      <p class="cap">The monthly FTE a project of this type, clinical phase and work scope takes in
        each period — a magnitude, not a multiplier: <strong>4.02</strong> means the project draws
        about four full-time people that month. This is where every figure gets its size; each
        project's own <strong>period weight</strong> then adjusts it up or down for that particular
        study. The matrix is how a standard reads — across, not down, and it is where one is
        changed: <strong>click any figure and type</strong>, or type into any empty
        <strong>&middot;</strong> to add one. <strong>+ Row</strong> adds a type, phase and work
        scope the matrix has no line for, <strong>+ Column</strong> a period it has no figures
        for. <strong>Rows &amp; editing</strong> lists the same figures as rows, with their notes
        and a delete for each.
        <strong>Others</strong> projects are hand-entered per project instead.</p>
      ${pws}</div>
    <div class="panel" data-panel="gen-rf">
      <div class="phead"><h2>Role factors</h2>
        <span class="scope">RoleFactor</span>
        <span class="scope k">${rfRows.length} row(s)</span>${viewToggle("rf")}</div>
      <p class="cap">What one person in this role costs the project per month, before their own weight
        and the period weight. Keyed on type, phase, period and role — read a row across to see how a
        role's burden moves over the life of a project. ${rfRows.length} rows in all.
        <strong>Click any figure to change it</strong>, or type into any empty <strong>&middot;</strong>
        to add one. <strong>+ Row</strong> adds a role (or a type, phase and scope) the matrix has
        no line for, <strong>+ Column</strong> a period it has no figures for.</p>
      ${rf}</div>
    <div class="two prg">
    <div class="panel" data-panel="gen-phl">
      <div class="phead"><h2>Period colours</h2>
        <span class="scope">PeriodHighlight</span>
        <span class="scope k">${M.raw.PeriodHighlight.length} period(s)</span></div>
      <p class="cap">The colour every project's period of this name is drawn in on the
        <strong>Project timeline</strong>. Leave it empty and that period is drawn
        <strong>gray</strong>. A project can still choose a different colour for one of its
        own periods in the <strong>Highlight</strong> column of its Periods table
        (Source data (project)), and that choice wins over this one. A colour changes no
        figure.</p>
      ${dataTable("PeriodHighlight", M.raw.PeriodHighlight,
                  ["period_name","period_highlight","note_1"])}</div>
    ${periodRulePanel()}
    </div>
    <div class="two">
      <div class="panel" data-panel="gen-cfg">
        <div class="phead"><h2>Configuration</h2>
          <span class="scope">Config</span>
          <span class="scope k">${M.raw.Config.length} setting(s)</span></div>
        <p class="cap">The thresholds and settings the whole page reads. Both allocation thresholds are
          absolute — they are not scaled by anyone's capacity.</p>
        ${dataTable("Config", M.raw.Config, ["parameter","value","note"])}
        <div class="controls" style="margin-top:10px">
          <div class="ctl"><label>Display unit</label><select id="unitSel">
            <option${M.UNIT!=="hours"?" selected":""}>FTE</option>
            <option${M.UNIT==="hours"?" selected":""}>hours</option></select></div></div></div>
      <div class="panel" data-panel="gen-lists">
        <div class="phead"><h2>Value lists</h2>
          <span class="scope">Lists</span>
          <span class="scope k">${Object.keys(grouped).length} list(s)</span>${viewToggle("lists")}</div>
        <p class="cap">What each field offers while you type into it, wherever it is typed — a
          table, a card, the Users tab, a dialog. Pick a value, or type one: what is typed is kept,
          and a value outside its list is reported (V-11) rather than dropped. Typing a value that
          is not on the list offers <strong>+ Add to the list</strong>, so the next person can pick
          it. Only the app role, the activation, all projects and an issue's decision are fixed
          sets, and the team must be on its list (V-43) — a team typed is added to the list
          first.</p>
        <p class="cap"><strong>To give a field a list,</strong> add rows here (<strong>Rows &amp;
          editing</strong>, <strong>+ row</strong>) with <code>list_name</code> = the field's
          column name; it is offered in that field at once.${listable.length
          ? ` Fields with no list yet: ${listable.map(c => `<code>${esc(c)}</code>`).join(", ")}.` : ""}</p>
        ${lists}</div>
    </div>`;
}

const TAB_RENDER = {"t-overall":renderOverall, "t-proj":renderProjTab,
                    "t-pers":renderPersTab, "t-gen":renderGenTab,
                    "t-issues":renderIssuesTab, "t-users":renderUsersTab};
const ALL_TABS = Object.keys(TAB_RENDER);

/** Draw one pane, and remember that it now matches the model. */
/* ====================================== a section's explanation, at its foot (R-72)

   Every section opened with a paragraph saying how to read it - right for the first
   visit, and in the way of every visit after: on a tab of six sections it is six
   paragraphs between the reader and the figures they came for. So the explanation goes
   to the FOOT of its section, folded under 'About this section', and opens on a click.

   Done once, here, to the DOM a pane has just been given, rather than in each of the
   thirty templates - so a section added later is folded without anybody remembering to,
   and the templates still say what they explain where they explain it. Only a section's
   own explanation moves (p.cap directly inside the .panel); a note about the state of
   the data (p.note) stays where it is, because that is something to see, not to look up.
   Which ones are open is kept by section, so a redraw - every edit is one - does not
   fold it again under the reader. Synchronous, inside the render, so keepScroll()
   restores the page against the layout the reader will actually see. */
function foldAbout(root){
  if (!root || !root.querySelectorAll) return;
  const panels = [...(root.matches && root.matches(".panel") ? [root] : []),
                  ...root.querySelectorAll(".panel")];
  for (const panel of panels){
    const caps = [...panel.children].filter(c => c.matches("p.cap"));
    if (!caps.length) continue;
    const h = panel.querySelector("h2");
    const key = panel.dataset.panel || panel.id || (h ? h.textContent.trim() : "");
    let d = [...panel.children].find(c => c.matches("details.about"));
    if (!d){
      d = document.createElement("details");
      d.className = "about";
      d.dataset.key = key;
      d.innerHTML = `<summary><span class="ai" aria-hidden="true">i</span>About this section</summary>`
        + `<div class="aboutbody"></div>`;
      d.open = S.aboutOpen.has(key);
    }
    const body = d.querySelector(".aboutbody");
    for (const c of caps) body.appendChild(c);
    panel.appendChild(d);
  }
}

function renderTab(id){
  const fn = TAB_RENDER[id];
  if (!fn) return;
  // R-84: a plan that is not open to this user draws nothing of itself.
  if (S.acc && S.acc.locked){ el(id).innerHTML = ""; S.stale.delete(id); return; }
  measureRoom();                    // the width the charts will have (R-67)
  fn();
  foldAbout(el(id));                // the explanations to the foot, folded (R-72)
  accessDom(el(id));                // and what this user may not change, turned off (R-84)
  /* A section that had the whole screen has just been replaced along with everything
     else in its pane, so the state is put back on the panel that now carries its name -
     and every full-screen button is labelled for the state it is in. Here rather than at
     each of the dozen call sites: this is the one place a pane's DOM is built. */
  applyZoom();
  S.stale.delete(id);
}

/* Everything the model feeds, redrawn - but only the pane that is on screen. The other
 * three are marked STALE and drawn by showTab() when they are asked for. Every
 * renderAll() in the application is already followed by a showTab(), which is what makes
 * this safe rather than clever.
 *
 * Measured on the 62-project set, one cell edit, at 1440px:
 *
 *     visible pane, building its DOM         83 ms
 *     three hidden panes, building theirs    58 ms   <- what this saves
 *     laying out the visible pane           104 ms
 *
 * So a hidden pane is NOT as expensive as a visible one - `display:none` skips layout,
 * which is the costly half - and skipping the three is worth about 58ms of a ~500ms
 * commit, not the bulk of it. A real gain, and a modest one; the rest of that commit is
 * the parse and the visible pane's own layout, and neither is avoided by being lazy.
 *
 * The second reason is not about speed at all, and may matter more: a pane drawn on
 * demand is laid out while VISIBLE, so its charts and scroll cues measure themselves
 * against a real width instead of against zero. */
function renderAll(){
  for (const id of ALL_TABS) S.stale.add(id);
  renderTab(S.tab);
  renderDirty();
  issueCount();                     // the number on the Data issues tab (R-69)
  tabCounts();                      // and on the two source-data tabs (R-72)
}

