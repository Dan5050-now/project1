/* ================================================= the project team, in one place (R-66)

   Changing who is on a project used to mean visiting each person: open Source data
   (person), find them, find the assignment, change it - and again for the next one. That
   is the wrong way round for the question actually being asked, which is asked of the
   PROJECT, while looking at the whole picture: "PRJ-007 is over; take Lee off it and put
   Park on instead". So the team is edited where the project is looked at - from Resource
   by project on Overall and from the project's Utilisation on Source data (project) - in
   one dialog: swap a person, change a role, a window or a weight, take somebody off, or
   add somebody, with each person's load shown beside their name so the choice is made
   knowing who has room.

   IT IS THE ASSIGNMENT SHEET, EDITED THE ORDINARY WAY. Every change is a pending edit
   like a typed cell - the same edit session, the same re-validation that refuses an edit
   introducing an error, the same change log - so it shows at once on every tab, the
   person tab's Assignments table included, and is kept by Save or undone by Leave without
   change exactly as anything else is. Nothing here writes around that path. */

let TEAM = null;                  // the project the dialog is open on
let TEAM_DRAWN = null;            // the project its form was last drawn for
let TEAM_DEL = null;              // the row Remove was pressed once on, rows of its own named (R-83)

/* A CHANGE IS APPLIED ONCE WHAT CAUSED IT IS OVER (R-78), AND THE CARET GOES WHERE IT WAS
   GOING (R-77).

   Every change redraws the dialog - the loads beside the names move with it. Applied the
   moment a field let go of the focus, the redraw came in the middle of whatever took the
   focus away: a press on Remove, Add to team or a name under 'Most room' replaced the
   button under the pointer before the release, and the click went nowhere (R-78); a Tab
   or a press on the next field lost the field it was going to (R-77). So a change waits
   in TEAM_Q until that is over - the release of the press, or the end of the task the Tab
   ran in - and teamFlush() applies it then, giving the caret to the new copy of wherever
   it had got to. Every button that acts flushes first, so Remove, Add to team, Save
   changes and Close all see a change made just before them. */
const TEAM_Q = [];
const teamIdOf = x => !x || !x.dataset ? null : x.id ? "#" + CSS.escape(x.id)
  : x.dataset.tm ? `[data-tm="${CSS.escape(x.dataset.tm)}"][data-row="${CSS.escape(x.dataset.row)}"]`
  : x.dataset.tmdel ? `[data-tmdel="${CSS.escape(x.dataset.tmdel)}"]`
  : x.dataset.tmpick ? `[data-tmpick="${CSS.escape(x.dataset.tmpick)}"]`
  : x.matches("[data-tmadd]") ? "[data-tmadd]" : null;
function teamFlush(){
  if (!TEAM_Q.length) return;
  const d = el("teamdlg"), a = document.activeElement;
  const at = d && a && a !== d && d.contains(a) ? teamIdOf(a) : null;
  while (TEAM_Q.length) teamField(TEAM_Q.shift());
  if (!d || !d.open || !at) return;
  const now = document.activeElement;
  if (now && now !== document.body && now.isConnected) return;      // it is somewhere still
  const t = d.querySelector(at);
  if (t) t.focus();
}

/** Where in the horizon a project runs - the months its people's loads are judged over. */
function teamMonths(pid){
  const pr = S.model.projects[pid] || {}, G = grid();
  const k = d => d ? monthKey(d.getUTCFullYear(), d.getUTCMonth()) : null;
  const a = k(pr.start_date), b = k(pr.end_date);
  const ks = G.filter(m => (a === null || m >= a) && (b === null || m <= b));
  return ks.length ? ks : G;
}

/** A person's load over some months: mean, peak, and how many are over the ceiling. */
function teamLoad(sid, ks){
  const C = S.calc, M = S.model;
  let t = 0, peak = 0, over = 0;
  for (const k of ks){
    const v = C.persMonth.get(sid + "|" + k) || 0;
    t += v; peak = Math.max(peak, v); if (v > M.OVER) over++;
  }
  return {avg: ks.length ? t / ks.length : 0, peak, over};
}
const loadText = L => `avg ${fmt(L.avg)} · peak ${fmt(L.peak)}`
  + (L.over ? ` · over in ${L.over} mo` : "");

function teamDialog(){
  let d = el("teamdlg");
  if (d) return d;
  d = document.createElement("dialog");
  d.id = "teamdlg";
  d.className = "big";
  d.setAttribute("aria-labelledby", "teamTitle");
  d.innerHTML = `<div class="dlg-h"><strong id="teamTitle"></strong>
      <span class="tmpend" id="teamPend"></span>
      <button class="btn" id="teamSave" style="margin-left:auto">Save changes</button>
      <button class="btn primary" id="teamClose">Close</button></div>
    <div class="dlg-b" id="teamBody"></div>`;
  document.body.appendChild(d);
  d.querySelector("#teamClose").onclick = () => { teamFlush(); d.close(); };
  /* Save is the page's own Save - the one that asks about findings and writes the
     change log - so the dialog steps aside for it rather than saving by another route. */
  d.querySelector("#teamSave").onclick = () => {
    teamFlush(); d.close(); el("saveBtn") && el("saveBtn").click();
  };
  d.addEventListener("close", () => { TEAM = null; TEAM_DRAWN = null; TEAM_DEL = null; });
  /* See TEAM_Q: a change waits for the press, or the Tab, that caused it to be over. A
     press that never ends - released outside the window - is given two seconds. */
  let pressing = false;
  d.addEventListener("mousedown", () => { pressing = true; }, true);
  addEventListener("mouseup", () => {
    if (!pressing) return;
    pressing = false;
    if (TEAM_Q.length) setTimeout(teamFlush, 0);         // after the click this release makes
  }, true);
  d.addEventListener("change", e => {
    const f = e.target.closest("[data-tm]");
    if (!f) return;
    TEAM_Q.push(f);
    setTimeout(teamFlush, pressing ? 2000 : 0);
  });
  d.addEventListener("click", e => {
    const del = e.target.closest("[data-tmdel]"), add = e.target.closest("[data-tmadd]");
    const pick = e.target.closest("[data-tmpick]");
    if (!del && !add && !pick) return;
    teamFlush();                                       // a change made just before counts
    if (del) return teamRemove(+del.dataset.tmdel);
    if (add) return teamAdd();
    el("tmP").value = pick.dataset.tmpick; el("tmP").focus();
  });
  return d;
}

/** Open the team of one project. */
function openTeam(pid){
  if (!S.model || !S.model.projects[pid]) return;
  TEAM = pid;
  TEAM_DEL = null;
  const d = teamDialog();
  drawTeam();
  if (!d.open) d.showModal();
}

/** Redraw an open team dialog after any edit - its own or one made elsewhere. */
function teamRefresh(){ if (TEAM && el("teamdlg") && el("teamdlg").open) drawTeam(); }

function teamSay(kind, msg){
  const m = el("teamMsg");
  if (!m) return false;
  m.className = "tmmsg" + (kind ? " " + kind : "");
  m.textContent = msg;
  m.hidden = !msg;
  return false;
}

function drawTeam(){
  const M = S.model, C = S.calc, pid = TEAM, pr = M.projects[pid];
  if (!pr) { el("teamdlg").close(); return; }
  const ks = teamMonths(pid), G = grid();
  const rows = (M.raw.Assignment || []).filter(a => a.project_id === pid && !a.__new)
    .sort((a, b) => String(a.role_name || "").localeCompare(String(b.role_name || ""))
      || String((M.people[a.person_id] || {}).person_name || a.person_id || "")
           .localeCompare(String((M.people[b.person_id] || {}).person_name || b.person_id || "")));
  // R-84: the people this user may put on a project - a Manager's own team.
  const people = Object.keys(M.people).filter(s => seePerson(s)).sort((a, b) =>
    String(M.people[a].person_name || a).localeCompare(String(M.people[b].person_name || b)));
  const load = Object.fromEntries(people.map(s => [s, teamLoad(s, ks)]));
  const roles = suggestionsFor("Assignment", "role_name", {project_id: pid});
  const ymdv = d => d instanceof Date ? ymd(d) : "";
  /* A date here is typed or picked as it is in every cell (R-75): a text box that takes
     YYYY-MM-DD or YYYYMMDD, with the application's own calendar beside it (data-caldate).
     The browser's date control it replaces read its digits in the order of the machine's
     regional settings, would not take 20261130, and brought a picker of its own size. */
  const DATEBOX = `type="text" data-caldate inputmode="numeric" autocomplete="off" size="11" placeholder="YYYY-MM-DD"`;
  const peopleOpts = sel => people.map(s => `<option value="${att(s)}"${s === sel ? " selected" : ""}>`
    + `${esc(M.people[s].person_name || s)} — ${esc(loadText(load[s]))}</option>`).join("");
  /* A role is picked from the plan's role list for the project's type, or typed (R-86) -
     the same terms as the Role cell on Source data (person): one list for every place the
     role is entered, and free text where the list does not have it. */
  const roleList = `<datalist id="tmRoles">${roles.map(r => `<option value="${att(r)}">`).join("")}</datalist>`;
  const roleBox = (attrs, v) => `<input ${attrs} list="tmRoles" autocomplete="off" size="22" `
    + `placeholder="pick or type a role" value="${att(v ?? "")}">`;
  const span = `${ymd(pr.start_date) || "?"} to ${ymd(pr.end_date) || "?"}`;
  const inView = ks === G ? "the months in view" : `${keyToLabel(ks[0])} – ${keyToLabel(ks[ks.length - 1])}`;

  /* What is typed in Add somebody stays put when a change elsewhere redraws the dialog
     (R-78) - it is cleared by adding, and by opening the dialog afresh. */
  const form = TEAM_DRAWN === pid
    ? ["tmP", "tmR", "tmF", "tmT", "tmW"].map(id => [id, el(id) ? el(id).value : null]) : [];
  el("teamTitle").textContent = `Team — ${pr.project_name} (${pid})`;
  const n = S.pending.length;
  el("teamPend").textContent = n ? `${n} unsaved change(s)` : "";
  el("teamSave").disabled = !n;

  const body = rows.map(a => {
    const share = ks.reduce((t, k) => t + (C.cell.get([pid, a.person_id, a.role_name, k].join("|")) || 0), 0)
      / Math.max(1, ks.length);
    const L = load[a.person_id] || {avg: 0, peak: 0, over: 0};
    const manual = M.isManual && M.isManual("assignment", a.assignment_id);
    return `<tr data-row="${a.__row}">
      <td><select data-tm="person_id" data-row="${a.__row}" aria-label="Person"${L.over
          ? ` class="tmover" title="${att(`Over the ${M.OVER.toFixed(2)} ceiling in ${L.over} of these months`)}"` : ""}
          >${peopleOpts(a.person_id)}</select>
        <span class="sub">${esc(a.assignment_id || "")}${manual ? ` · <span class="estb manual sm">manual</span>` : ""}</span></td>
      <td>${roleBox(`data-tm="role_name" data-row="${a.__row}" aria-label="Role"`, a.role_name)}</td>
      <td><input ${DATEBOX} data-tm="assign_start_date" data-row="${a.__row}" value="${ymdv(a.assign_start_date)}"
        aria-label="From" title="Empty = from the project's start"></td>
      <td><input ${DATEBOX} data-tm="assign_end_date" data-row="${a.__row}" value="${ymdv(a.assign_end_date)}"
        aria-label="To" title="Empty = to the project's end"></td>
      <td><input type="number" step="0.05" min="0" data-tm="person_weight" data-row="${a.__row}"
        value="${a.person_weight ?? ""}" aria-label="Person weight"></td>
      <td class="num">${fmt(share)}</td>
      <td><button class="btn tiny danger${TEAM_DEL === a.__row ? " sure" : ""}" data-tmdel="${a.__row}"
        >${TEAM_DEL === a.__row ? "Remove with them" : "Remove"}</button></td></tr>`;
  }).join("");

  const members = new Set(rows.map(a => a.person_id));
  const room = people.filter(s => !members.has(s)).sort((a, b) => load[a].avg - load[b].avg).slice(0, 6);
  el("teamBody").innerHTML = `
    <p class="cap">Who is on <strong>${esc(pr.project_name)}</strong> (${esc(pr.project_type || "")}
      · ${span}). Change a person, a role, a window or a weight here and it is the same edit as
      typing it on <strong>Source data (person)</strong> — it shows on every tab at once and is kept
      when you press <strong>Save changes</strong>, or undone by <strong>Leave without change</strong>.
      Each person's load is over ${esc(inView)}, the part of this project inside the horizon, so you
      can see who has room — it is written beside every name, and a name in red is over the
      ceiling in some of them. Empty dates mean the whole project.</p>
    <p class="tmmsg" id="teamMsg" role="status" hidden></p>
    <table class="data-t tmt"><thead><tr><th>Person</th><th>Role</th><th>From</th><th>To</th>
      <th>Weight</th><th>On this project<br><span class="sub">avg FTE in view</span></th>
      <th></th></tr></thead>
      <tbody>${body || `<tr><td colspan="7" class="muted">Nobody is on this project yet — add somebody below.</td></tr>`}</tbody></table>
    <div class="tmadd">
      <h3>Add somebody</h3>
      <div class="tmform">
        <label class="ctl"><span>Person</span><select id="tmP"><option value="">— choose —</option>${peopleOpts("")}</select></label>
        <label class="ctl"><span>Role</span>${roleBox(`id="tmR"`, roles[0] || "")}</label>${roleList}
        <label class="ctl"><span>From</span><input ${DATEBOX} id="tmF" title="Empty = the project's start"></label>
        <label class="ctl"><span>To</span><input ${DATEBOX} id="tmT" title="Empty = the project's end"></label>
        <label class="ctl"><span>Weight</span><input type="number" id="tmW" step="0.05" min="0" value="1"></label>
        <button class="btn primary" data-tmadd="1">Add to team</button>
      </div>
      ${room.length ? `<p class="tmroom"><span>Most room in these months:</span>${room.map(s =>
        `<button class="chip" data-tmpick="${att(s)}" title="${att(loadText(load[s]))}">`
        + `${esc(M.people[s].person_name || s)} <i>${fmt(load[s].avg)}</i></button>`).join("")}</p>` : ""}
    </div>`;
  for (const [id, v] of form) if (v !== null && el(id)) el(id).value = v;
  TEAM_DRAWN = pid;
  /* R-84: a project this user does not manage is read here, not changed. */
  if (!manageProject(pid)){
    for (const f of el("teamBody").querySelectorAll("input, select, textarea")) f.disabled = true;
    el("teamBody").querySelector(".tmadd")?.remove();
  }
  accessDom(el("teamdlg"));
}

/** A role as typed, in the list's own spelling where the list has it whatever the case
 *  (R-86) - as a typed cell stores it. Empty for nothing typed. */
function teamRole(v, row){
  if (!v) return "";
  const same = valueChoices("Assignment", "role_name", row).items
    .find(x => x.trim().toLowerCase() === v.toLowerCase());
  return same !== undefined ? same.trim() : v;
}

/** One field of one assignment, changed - the edit path of applyEdit(), without a cell. */
function teamField(f){
  const r = (S.model.raw.Assignment || []).find(x => x.__row === +f.dataset.row);
  if (!r) return;
  const col = f.dataset.tm;
  let v = f.value.trim() === "" ? null : f.value.trim();
  if (v !== null && col === "role_name") v = teamRole(v, r);
  if (v !== null && (col === "assign_start_date" || col === "assign_end_date")){
    v = parseDate(v);
    if (v === undefined){ drawTeam(); return teamSay("bad", "That is not a date — type YYYY-MM-DD or YYYYMMDD."); }
    f.value = ymd(v);                // 20261130 is shown as 2026-11-30, changed or not
  }
  if (v !== null && col === "person_weight"){
    v = num(v);
    if (v === undefined || v < 0){ drawTeam(); return teamSay("bad", "The weight is a number, 0 or more."); }
  }
  teamSet(r, col, v);
}

function teamSet(r, col, v){
  TEAM_DEL = null;                  // another change: a Remove half-asked is asked afresh
  if (!mayEditRow("Assignment", r)){ teamSay("bad", `Not yours to change. ${accWhy()}`); return false; }
  const before = r[col];
  const same = (before instanceof Date && v instanceof Date) ? +before === +v : before === v;
  if (same) return true;
  beginEditSession();
  r[col] = v;
  // The same guard as a typed cell: an edit that introduces an ERROR is refused outright.
  const probe = rebuild();
  const newErr = probe.findings.filter(blocking), oldErr = (S.model.findings || []).filter(blocking);
  if (newErr.length > oldErr.length){
    r[col] = before;
    rebuild(true);
    drawTeam();
    return teamSay("bad", "Not changed: " + newErr[newErr.length - 1].msg);
  }
  S.pending.push({at: new Date(), sheet: "Assignment", row: r.__row, col, from: before, to: v});
  S.editedCells.add(`Assignment|${r.__row}|${col}`);
  rebuild(true);
  renderKeepingTab();               // redraws this dialog too, through teamRefresh()
  const who = id => (S.model.people[id] || {}).person_name || id;
  teamSay("ok", col === "person_id"
    ? `${who(before)} is replaced by ${who(v)} on ${r.assignment_id}. Press Save changes to keep it.`
    : `${r.assignment_id}: ${col.replace(/_/g, " ")} changed. Press Save changes to keep it.`);
  return true;
}

function teamAdd(){
  TEAM_DEL = null;
  const M = S.model, pid = TEAM;
  if (!manageProject(pid)) return teamSay("bad", `Not yours to change. ${accWhy()}`);
  const person = el("tmP").value, role = teamRole(el("tmR").value.trim(), {project_id: pid});
  if (!person) return teamSay("bad", "Choose who to add.");
  if (!role) return teamSay("bad", "Pick or type their role.");
  const from = el("tmF").value ? parseDate(el("tmF").value) : null;
  const to = el("tmT").value ? parseDate(el("tmT").value) : null;
  if (from === undefined || to === undefined)
    return teamSay("bad", "A date is not a date — type YYYY-MM-DD or YYYYMMDD.");
  const w = el("tmW").value === "" ? 1 : num(el("tmW").value);
  if (w === undefined || w < 0) return teamSay("bad", "The weight is a number, 0 or more.");
  beginEditSession();
  const id = nextKey("Assignment", "assignment_id");
  const want = {assignment_id: id, person_id: person, project_id: pid, role_name: role,
                assign_start_date: from, assign_end_date: to, person_weight: w};
  const r = newRow("Assignment", {});
  delete r.__new;                   // complete, not a draft waiting for the rest of it
  Object.assign(r, want);
  const probe = rebuild();
  const newErr = probe.findings.filter(blocking), oldErr = (M.findings || []).filter(blocking);
  if (newErr.length > oldErr.length){
    M.raw.Assignment.splice(M.raw.Assignment.indexOf(r), 1);
    rebuild(true);
    return teamSay("bad", "Not added: " + newErr[newErr.length - 1].msg);
  }
  S.pending.push({at: new Date(), sheet: "Assignment", row: r.__row, col: "(new row)",
                  from: null, to: `${id} ${person} ${role}`});
  for (const [c, v] of Object.entries(want)){
    if (v === null) continue;
    S.pending.push({at: new Date(), sheet: "Assignment", row: r.__row, col: c, from: null, to: v});
    S.editedCells.add(`Assignment|${r.__row}|${c}`);
  }
  rebuild(true);
  renderKeepingTab();
  for (const id of ["tmP", "tmF", "tmT"]) if (el(id)) el(id).value = "";
  if (el("tmW")) el("tmW").value = "1";
  // Back to the first role of the list, as the form opens - typed over or picked from.
  if (el("tmR")){ const first = document.querySelector("#tmRoles option"); el("tmR").value = first ? first.value : ""; }
  teamSay("ok", `${(M.people[person] || {}).person_name || person} is on the team as ${role} `
    + `(${id}). Press Save changes to keep it.`);
}

/* TAKING SOMEBODY OFF A PROJECT IS ALWAYS POSSIBLE (R-83) - the last of its people too,
   and somebody who has rows of their own on it. Asked for from the field: a planner takes
   the last person off to put somebody else on later, and the project's open demand is
   then a data issue to follow up (V-36, or V-32 for a manual project's stated months),
   never a reason to refuse.
   Until R-83 an assignment with weight windows or stated months of its own was refused
   here, with a pointer to another tab: a delete is never cascaded (V-17), because one
   keystroke must not take fourteen rows nobody looked at. That holds - so Remove names
   those rows in the dialog first, and only a second press, on the button now reading
   'Remove with them', takes them off WITH the assignment. They are the assignment's own
   (its windows, its stated months) and mean nothing without it; nothing the project or
   another assignment owns is touched. Every row goes as a pending change of its own, so
   the change log lists each one and Leave without change puts them all back. */
function teamRemove(rowNum){
  const M = S.model;
  const r = (M.raw.Assignment || []).find(x => x.__row === rowNum);
  if (!r) return;
  if (!mayEditRow("Assignment", r)) return teamSay("bad", `Not yours to change. ${accWhy()}`);
  const aid = r.assignment_id;
  const own = (s, x) => s !== "MonthlyEstimate" || String(x.scope || "").toLowerCase() === "assignment";
  const held = aid ? REFS.assignment_id.map(([s, c]) =>
      [s, (M.raw[s] || []).filter(x => x[c] === aid && own(s, x))]).filter(([, xs]) => xs.length) : [];
  const who = (M.people[r.person_id] || {}).person_name || r.person_id;
  const last = !(M.raw.Assignment || []).some(a => a !== r && a.project_id === r.project_id && !a.__new);
  if (held.length && TEAM_DEL !== rowNum){
    TEAM_DEL = rowNum;
    drawTeam();
    return teamSay("warn", `${who} (${aid}) has rows of their own on this project: `
      + held.map(([s, xs]) => `${xs.length} in ${SECTION[s] || s}`).join(" and ")
      + `. Press Remove with them to take them off together — or set the To date to end the `
      + `assignment instead. Nothing is kept until Save changes, and Leave without change puts `
      + `it all back.`);
  }
  TEAM_DEL = null;
  if (held.length){
    beginEditSession();
    for (const [s, xs] of held) for (const x of xs){
      const i = M.raw[s].indexOf(x);
      if (i < 0) continue;
      M.raw[s].splice(i, 1);
      for (const k of [...S.editedCells]) if (k.startsWith(`${s}|${x.__row}|`)) S.editedCells.delete(k);
      S.pending.push({at: new Date(), sheet: s, row: x.__row, col: "(deleted row)",
        from: s === "MonthlyEstimate" ? `${aid} ${x.month ?? ""}`.trim()
          : `${aid} ${ymd(x.period_start) || "?"}..${ymd(x.period_end) || "?"}`, to: null});
    }
  }
  deleteRow("Assignment", rowNum);                 // rebuilds once, and redraws this dialog
  const n = held.reduce((t, [, xs]) => t + xs.length, 0);
  teamSay("ok", `${who} is off the team (${aid})`
    + (n ? `, with ${n} row(s) of their own` : "") + `. `
    + (last ? `Nobody is on this project now — it stays in the plan, and what it needs is `
      + `followed up on Data issues until somebody is put on. ` : "")
    + `Press Save changes to keep it.`);
}
