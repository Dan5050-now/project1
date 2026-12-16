/* ============================================================ 7. state + filters */

const S = {
  model:null, calc:null, fileName:"", loadedAt:null, blank:false,
  from:null, to:null,                       // month keys
  // Each filter holds a SET of chosen values. Empty means "All" - which is both the
  // natural reading of "nothing narrowed" and what keeps every predicate below short.
  f:{type:new Set(), phase:new Set(), out:new Set(), status:new Set(), proj:new Set(),
     pers:new Set(), role:new Set(), dept:new Set()},
  tab:"t-overall", expanded:new Set(), selProj:null, selPers:null, selAsg:null,
  /* Projects and people ADDED in this session with + row (R-56). The selection stays on
     one of them while it is being filled in and after it is saved, whether or not the
     filters would list it - a row that has only an identifier matches nothing, and the
     tab used to answer that by jumping to the first project in the list, so the
     milestones and periods typed next went to somebody else's project. */
  newKeys:new Set(),
  /* Which section, if any, has the whole screen: {tab, name} against the panel's own
     data-panel. A NAME rather than an element or a position, because a render replaces
     every panel and the detail sections differ in number and in heading from one
     selected row to the next - see 11b_zoom.js. */
  zoom:null,
  /* What the Standard vs staffed list is narrowed to: direction, one project, and a
     smallest gap worth looking at. It narrows THE LIST ONLY. The tile and the control in
     Resource by project's head go on counting every month off its standard, because they
     are the alarm and an alarm that quietly reported a subset would be worse than none
     (R-53). Cleared on load, like S.colf and for the same reason. */
  gapf:{dir:"", proj:"", min:0, rev:""},
  projIssue:"",             // Resource by project narrowed to its problems (R-56)
  /* Which tabs no longer match the model. Three of the four panes are hidden at any
     moment, so renderAll() marks them all stale and draws only the one on screen;
     showTab() draws a pane the moment it is asked for. See renderAll() in 11_tabs.js
     for what this is and is not worth. */
  stale:new Set(),
  pending:[], saved:0, snapshot:null, editedCells:new Set(), headers:{},
  // The findings as of the last point the user said 'keep this' - a load, or a
  // save. What a batch of edits LEAVES unresolved is measured against this, not
  // against the live model, which already carries the consequences of every
  // keystroke since.
  baseFindings:[],
  // What the last import changed about the SETTINGS, as opposed to the plan.
  cfgChanges:[],
  genView:{pws:"matrix", rf:"matrix", lists:"matrix", prule:"",    // prule: the type shown (R-70)
           /* Rows and columns added in a matrix that have no figure yet (R-82), by matrix:
              {pws|rfc|rfo: {rows:[key columns...], cols:[period names]}}. A view, not data -
              a row with no figure is nothing to keep - so it goes with the plan on a load. */
           mx:{}},
  /* PER-COLUMN filters on the editable tables: sheet -> column -> Set of kept values.
     Separate from S.f above, which is the horizon-wide filter bar and narrows the whole
     page. These narrow ONE TABLE, the way a spreadsheet's column filter does, and they
     do not touch the charts or the figures - a project filtered out of the table below
     is still in the totals above it, because it is still in the plan. */
  colf:{},
  /* The accumulated record of what was changed, and of what the application reported
     while it was being changed. Unlike S.pending, which is emptied at every save because
     its job is "what is not saved yet", this is only ever appended to for the life of
     the session, and a save is what writes it out rather than what clears it. */
  /* `archived` / `eventsArchived` are how far each list has been written out, so a
     shell that archives incrementally appends only what is new - and, if a write fails,
     retries the same entries at the next save instead of losing or duplicating them. */
  audit:[], events:[], who:null, archived:0, eventsArchived:0,
  /* The Data issues tab (R-69): how its list is grouped, sorted and narrowed, and which
     issue is open under its row - by id, with the open issue's first sentence and its
     signature kept so a fix that only CHANGED it keeps it open and one that cleared it
     can say so. Accepted issues are keyed by their text, so an issue whose figures move
     is a new issue; they are the plan's, and go when another plan is opened. */
  issueView:{group:"level", sort:"level", dir:1, lv:new Set(), cat:new Set(), q:"",
             open:null, openHead:"", openSig:"", done:""},
  issueAck:new Map(), issueAckV:0,
  /* The band at the top (R-72): folded to one row unless the reader opened it - and kept
     the way they left it, on this machine, since it is a preference about the screen and
     not about the plan. bannerTimer is the folded band's message going away again. */
  bandOpen:(() => { try { return localStorage.getItem("prap.bandOpen") === "1"; }
                    catch (e){ return false; } })(),
  bannerTimer:null,
  /* Which sections have their explanation open (R-72), by data-panel - so a redraw, which
     replaces the section, does not fold it again under the reader. */
  aboutOpen:new Set(),
};

/** A filter with nothing ticked narrows nothing. */
const anyOf = (set, v) => !set.size || set.has(v);

/* A PROJECT'S STATUS, AS THE FILTER READS IT (R-68). Planned, Active, On hold or
   Completed - and a project with none still has to be reachable, or narrowing to the
   ones nobody has classified would be impossible, so the empty status is a value of its
   own. */
const NO_STATUS = "(no status)";
const statusOf = p => String((p && p.status) ?? "").trim() || NO_STATUS;

/** A project the PROJECT filters keep - its type, phase, work scope and status, and the
 *  project itself. activeProjects() asks this and then whether anybody the person, role
 *  and department filters keep is on it; one person's own work needs only this half (R-81). */
function projectKept(pid){
  const p = S.model.projects[pid];
  if (!p) return false;
  return anyOf(S.f.type, p.project_type) && anyOf(S.f.phase, p.clinical_phase)
    // Schema 7: the scope filter follows work_scope_type, the field the calculation
    // reads. outsourcing_scope_det replaced outsourcing_type and is free text - a
    // drop-down built from whatever sentences people have typed is not a filter.
    && anyOf(S.f.out, p.work_scope_type)
    // R-68: a project not started yet, or already finished, is filtered out by its status.
    && anyOf(S.f.status, statusOf(p))
    && anyOf(S.f.proj, pid);
}

function activeProjects(){
  const M = S.model, out = [];
  for (const pid of Object.keys(M.projects)){
    if (!projectKept(pid)) continue;
    if (!seeProject(pid)) continue;                 // R-84: not one this user may see
    if (S.f.pers.size && !M.assignments.some(a => a.project_id === pid && S.f.pers.has(a.person_id)))
      continue;
    if (S.f.role.size && !M.assignments.some(a => a.project_id === pid && S.f.role.has(a.role_name)))
      continue;
    if (S.f.dept.size && !M.assignments.some(a => a.project_id === pid &&
        S.f.dept.has((M.people[a.person_id] || {}).department))) continue;
    out.push(pid);
  }
  return out;
}
/* Who is on a project in view: the person and department filters pass them, and at least
   ONE of their assignments is kept - its project, its role and its person all passing
   (R-82; it used to be any assignment on an active project and any assignment in a kept
   role, which two different assignments could answer between them). */
function activePeople(){
  const M = S.model, out = [], has = new Set();
  for (const a of M.assignments) if (asgKept(a)) has.add(a.person_id);
  for (const [sid, p] of Object.entries(M.people)){
    if (!anyOf(S.f.pers, sid)) continue;
    if (!anyOf(S.f.dept, p.department)) continue;
    if (!has.has(sid)) continue;
    if (!seePerson(sid)) continue;                  // R-84
    out.push(sid);
  }
  return out;
}
/* Everyone the PERSON TAB should list, which is not the same as everyone drawing load.
   activePeople() answers "who is on a project in view" and is what the dashboard needs.
   On a data-entry tab that rule hides the person you have just created, because they
   have no assignment yet - and a row you cannot see is a row you cannot fill in. */
function listedPeople(){
  const M = S.model, out = [];
  for (const [sid, p] of Object.entries(M.people)){
    if (!anyOf(S.f.pers, sid)) continue;
    if (!anyOf(S.f.dept, p.department)) continue;
    if (S.f.role.size && !M.assignments.some(a => a.person_id === sid && S.f.role.has(a.role_name)))
      continue;
    if (!seePerson(sid)) continue;                  // R-84: a Manager's own team, a Member themselves
    out.push(sid);
  }
  return out;
}

/* ONE PERSON'S WORK, AS THE FILTERS SEE IT (R-81).

   ASKED FOR FROM THE FIELD: the horizon and the filters apply to every section of the
   person tab - Monthly load trend down to Monthly estimation - and to everything on a
   person's card. Until then they decided WHO was listed there and nothing about what was
   drawn for them: narrow the page to the active projects, or to one role, and each person
   still showed their whole load, every project's bar, every assignment, every window.

   So a person's work is cut the way the filters cut it. An assignment is KEPT when its
   project passes the project filters (type, phase, work scope, status, project) and its
   role passes the role filter; it is IN VIEW when it is kept and its months reach into the
   horizon. The figures are the calculation's own - the same lines, the same cells - added
   up over the assignments kept: nothing is recalculated, so nothing can drift from the
   arithmetic behind it, and with no project or role filter set they ARE the calculation's
   maps. The person and department filters still decide who is listed.

   What a filter can never do is hide a row somebody is still entering: an assignment whose
   project cannot be found yet, or with no role yet, is kept - otherwise the row being typed
   would vanish at the moment it was half-finished, with nothing saying why.

   AND THE SAME RULE EVERYWHERE (R-82). Asked for from the field: the Overall tab and the
   project side - Source data (project) and the project's card - follow it too. So the
   rule is stated once, about a piece of WORK - one person on one project in one role -
   and every figure is read through it: the work is kept when its project passes the
   project filters, its role the role filter and its person the person and department
   filters. A project's month is then the kept work on it (narrow to one department and a
   project shows that department's share of it), a person's month the kept work they do,
   and the two tables add up to the same total again under any filter. The ALARMS are not
   narrowed: what is off its standard, or not staffed, is a fact about the whole project
   and is counted as before (R-53). And A ROW CHANGED OR ADDED IN THIS SESSION is never
   hidden by the view - typing a date outside the horizon into a row must not make the row
   vanish under the caret. */

/** Whether the filters narrow anybody's WORK - the figures - not only who is listed. */
const workNarrowed = () => !!(S.f.type.size || S.f.phase.size || S.f.out.size
  || S.f.status.size || S.f.proj.size || S.f.role.size || S.f.pers.size || S.f.dept.size);
/** Whether a project or role filter is set - what narrows the person tab's list of people
 *  to those with work kept (the person and department filters narrow it themselves). */
const projRoleNarrowed = () => !!(S.f.type.size || S.f.phase.size || S.f.out.size
  || S.f.status.size || S.f.proj.size || S.f.role.size);
/** A person the person and department filters keep. */
const personKept = sid => anyOf(S.f.pers, sid)
  && anyOf(S.f.dept, (S.model.people[sid] || {}).department);
/** One person's work on one project in one role, kept by every filter (R-82). */
const cellKept = (pid, sid, role) => projectKept(pid) && personKept(sid)
  && (String(role ?? "").trim() === "" || anyOf(S.f.role, role));

/** The horizon as two dates: the first day of From and the last day of To, in UTC like every
 *  date the model holds. */
function horizonDates(){
  return [new Date(Date.UTC(Math.floor(S.from / 12), S.from % 12, 1)),
          new Date(Date.UTC(Math.floor(S.to / 12), S.to % 12 + 1, 0))];
}
/** Whether a month key - or a 'YYYY-MM' month - is inside the horizon. */
function inHorizon(k){
  if (typeof k !== "number"){
    const m = String(k ?? "").match(/^(\d{4})-(\d{2})/);
    if (!m) return true;                    // not a month yet: a row being typed stays in view
    k = (+m[1]) * 12 + (+m[2]) - 1;
  }
  return k >= S.from && k <= S.to;
}
/** Whether a stretch of dates reaches into the horizon. Either end not yet a date: in. */
function spanInHorizon(s, e){
  if (!(s instanceof Date) || !(e instanceof Date)) return true;
  const [h0, h1] = horizonDates();
  return s <= h1 && e >= h0;
}

/** An assignment the filters keep: its project, its role and its person (R-82 added the
 *  person, which on the person tab is always one the filters list). */
function asgKept(a){
  if (!S.model.projects[a.project_id]) return true;           // still being entered
  if (!projectKept(a.project_id)) return false;
  if (S.model.people[a.person_id] && !personKept(a.person_id)) return false;
  return String(a.role_name ?? "").trim() === "" || anyOf(S.f.role, a.role_name);
}
/** Whether a project's own months - its periods, else its dates - reach into the horizon. */
function projReaches(pid){
  const M = S.model, pr = M.projects[pid];
  if (!pr) return true;
  const [s, e] = projectWindow(M, pr);
  return spanInHorizon(s, e);
}
/** The rows changed or added in this session - since the plan was opened or last exported
 *  - as 'sheet|row'. The view never hides one of them (R-82). */
function touchedRows(){
  const out = new Set();
  for (const k of S.editedCells){
    const [sheet, row] = k.split("|");
    out.add(sheet + "|" + row);
  }
  return out;
}
/** A row the view must leave on screen whatever it says of it: one still being entered,
 *  one with no key yet, one changed or added in this session, or an assignment added on the
 *  tab (R-81). `T` is touchedRows(), worked out once by the caller. */
function stickyRow(sheet, r, T){
  return !!(r.__new || T.has(sheet + "|" + r.__row)
    || (KEY_COL[sheet] && !hasKey(sheet, r))
    || (sheet === "Assignment" && S.newKeys.has(r.assignment_id)));
}
/** Kept, and its months - its own dates, or its project's where it leaves one open
 *  (REQ-CAL-15) - reach into the horizon. */
function asgInView(a){
  if (!asgKept(a)) return false;
  const M = S.model, pr = M.projects[a.project_id];
  if (!pr) return true;
  const [s, e] = assignmentWindow(M, pr, a);
  return spanInHorizon(s, e);
}

/** The months as the filters see them - the maps every chart and table reads (R-81, R-82):
 *  `projMonth` (project|month), `persMonth` (person|month), `persProj` (person|month ->
 *  project -> FTE), `projPers` (project|month -> person -> FTE) and `who` (project|month ->
 *  [person, role]), over the work kept, for the months of the horizon. Built once per filter
 *  setting and calculation; with nothing narrowing the work, the calculation's own maps. */
let PVIEW = null;
function workView(){
  const C = S.calc, M = S.model;
  if (!workNarrowed())
    return {projMonth: C.projMonth, persMonth: C.persMonth, persProj: C.persProj,
            projPers: C.projPers, who: C.who, narrowed: false};
  const sig = `${S.from}|${S.to}|` + Object.entries(S.f).map(([k, s]) => k + ":" + [...s].sort().join(","))
    .join(";");
  if (PVIEW && PVIEW.calc === C && PVIEW.sig === sig) return PVIEW.v;
  const G = grid(), projMonth = new Map(), persMonth = new Map(), persProj = new Map(),
        projPers = new Map(), who = new Map(), done = new Set();
  const add = (map, k, v) => map.set(k, (map.get(k) || 0) + v);
  const addIn = (map, k, sub, v) => {
    if (!map.has(k)) map.set(k, new Map());
    add(map.get(k), sub, v);
  };
  for (const a of M.assignments){
    if (!asgKept(a)) continue;
    // A cell holds every row of one person on one project in one role, so each such
    // triple is added once however many assignments it has.
    const t = [a.project_id, a.person_id, a.role_name].join("|");
    if (done.has(t)) continue;
    done.add(t);
    for (const k of G){
      const v = C.cell.get(t + "|" + k);
      if (v === undefined) continue;
      const pk = a.person_id + "|" + k, qk = a.project_id + "|" + k;
      if (!who.has(qk)) who.set(qk, []);
      who.get(qk).push([a.person_id, a.role_name]);
      if (!v) continue;
      add(projMonth, qk, v);
      add(persMonth, pk, v);
      addIn(persProj, pk, a.project_id, v);
      addIn(projPers, qk, a.person_id, v);
    }
  }
  PVIEW = {calc: C, sig, v: {projMonth, persMonth, persProj, projPers, who, narrowed: true}};
  return PVIEW.v;
}
/** The name it had while only the person side read it (R-81). */
const personView = workView;

/** Everyone the person tab lists: listedPeople(), and - once a project or role filter
 *  narrows the work - only those with an assignment it keeps. Somebody with no assignment
 *  at all is listed while no project or role filter is set, so a person just entered can be
 *  given their first one. */
function tabPeople(){
  const base = listedPeople();
  if (!projRoleNarrowed()) return base;
  const has = new Set();
  for (const a of S.model.assignments) if (asgKept(a)) has.add(a.person_id);
  return base.filter(s => has.has(s));
}

/** What the filters leave out of one of the person's lists, as one quiet line - so a row
 *  that is not drawn is never a row that seems to have gone. Empty when nothing is. */
function outOfViewNote(n, one, many){
  if (!n) return "";
  return `<p class="note oov">${n} ${n === 1 ? `${one} is` : `${many} are`} outside the horizon `
    + `or the filters above, and not shown. <strong>Expand to all projects</strong> widens the `
    + `horizon to every month the plan draws; <strong>Reset filters</strong> clears the filters.</p>`;
}
/** The same line for a timeline, which leaves off a project in view that runs wholly
 *  outside the horizon (R-82): it has nothing to draw there. */
function notDrawnNote(n, lead){
  if (!n) return "";
  return `<p class="note oov">${lead || `${n} project${n === 1 ? " in view runs" : "s in view run"}`} `
    + `wholly outside the horizon and ${n === 1 ? "is" : "are"} not drawn. <strong>Expand to all `
    + `projects</strong> widens the horizon to every month the plan draws.</p>`;
}
/* WHAT AN EXPORTED FILE IS CALLED (R-56). The date AND the local time, so two exports
   made the same day do not share a name and a folder listed by name lists them in the
   order they were made - the browser edition has only the operating system's own file
   window, and a name that sorts by time is the one thing the application can put in it.
   And the stamp an earlier export added is taken off first: re-exporting
   Plan_2026-10-04.xlsx used to give Plan_2026-10-04_2026-10-07.xlsx, and again
   Plan_2026-10-04_2026-10-07_2026-10-09.xlsx. */
function fileStamp(d){
  d = d || new Date();
  const p = n => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}_`
    + `${p(d.getHours())}${p(d.getMinutes())}`;
}
function fileBase(name, fallback){
  let b = String(name || fallback).replace(/\.prap\.json$|\.json$|\.xlsx$|\.prap$/i, "");
  for (;;){
    const next = b.replace(/_CalculatedFTE$/i, "")
                  .replace(/_\d{4}-\d{2}-\d{2}(_\d{4})?$/, "");
    if (next === b || !next) return b;
    b = next;
  }
}
const grid = () => { const g = []; for (let k = S.from; k <= S.to; k++) g.push(k); return g; };

/* TODAY, on every chart and month table (R-65). A plan is read against the date it is
   read on: "is this project short NOW, or in a year" was answered by counting columns
   from the left. So the current month is marked wherever months are drawn - a line on
   the charts, placed at today's day within the month, and the month's column or row
   outlined in the tables. The machine's own clock, in its own time zone, because "today"
   is the reader's today. */
const today = () => new Date();
const nowKey = () => { const d = today(); return monthKey(d.getFullYear(), d.getMonth()); };
/** How far through the current month today is, 0 at the first morning, near 1 at the last. */
const nowFrac = () => {
  const d = today(), days = new Date(d.getFullYear(), d.getMonth() + 1, 0).getDate();
  return (d.getDate() - 1 + d.getHours() / 24) / days;
};
const todayLabel = () => {
  const d = today(), p = n => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
};
/** The current month's cell in a row of month cells, marked (R-65). `cells` is the
 *  array of <td> strings a table builds over `G`; only the one for today's month is
 *  touched, by adding the class `now` to it. */
function markNow(cells, G){
  const i = G.indexOf(nowKey());
  if (i < 0) return cells;
  cells[i] = cells[i].replace(/^<td(?: class="([^"]*)")?/,
    (m, c) => `<td class="${c ? c + " " : ""}now"`);
  return cells;
}

/* Sort order for the project lists: new-drug trials, then biosimilars, then everything
   else. Schema 6 split the biosimilar type in two, so the rank is taken from the START
   of the name rather than from an exact match - otherwise both new types would fall to
   the catch-all and sort after 'Others'. */
const TYPE_RANK = [[/^NewDrug CT/, 0], [/^Biosimilar CT/, 1], [/^Others$/, 2]];
const typeRank = t => (TYPE_RANK.find(([re]) => re.test(String(t ?? ""))) || [null, 9])[1];
function prank(pid){
  const p = S.model.projects[pid];
  return [typeRank(p.project_type), p.start_date ? p.start_date.getTime() : 0, pid];
}
const byRank = (a, b) => { const x = prank(a), y = prank(b);
  return x[0]-y[0] || x[1]-y[1] || (x[2] < y[2] ? -1 : 1); };

