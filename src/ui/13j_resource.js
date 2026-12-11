/* ======================================= 13j. a project's resource issues, on its name (R-84)

   ASKED FOR FROM THE FIELD: a highlighted button on a project - 'No assignment' or
   'Insufficient assignment' - wherever the project is worked on, opening a table of what
   is wrong: which months, which roles, by how much. And once somebody has confirmed or
   accepted it, it is not shown again.

   What is measured is the calculation's own (projShort, core/06_calculate.js): the
   standard's demand for a month divided between the roles by their role factors, against
   what the people in each role commit - their weight x their capacity x the part of the
   month they are on it. 'No assignment' is a project with nobody on it at all;
   'Insufficient assignment' a project whose people commit less than a role's share in some
   month. From the current month on - a month gone by is history, not something to staff -
   and never for a Completed project.

   A month a manager has REVIEWED as Confirmed or Accepted is left out: kind 'unstaffed'
   for a month nobody is on (the review Standard vs staffed already makes), kind
   'insufficient' for the rest. A review covers the gap it was made on, as every review
   does (V-40): if the month's shortfall moves, it is shown again. */

const RES_LABEL = {noassign: "No assignment", insufficient: "Insufficient assignment"};

/** The open resource issue of one project, or null: its kind, the months still open, and
 *  the rows of the table - one per role and run of consecutive months it is short in. */
function resIssues(pid){
  const M = S.model, C = S.calc, pr = M && M.projects[pid];
  if (!pr || !C || !C.projShort) return null;
  if (String(pr.status || "").trim() === "Completed") return null;
  const now = nowKey();
  const months = [];
  for (const [qk, s] of C.projShort){
    const i = qk.lastIndexOf("|");
    if (qk.slice(0, i) !== pid) continue;
    const k = +qk.slice(i + 1);
    if (k < now) continue;
    const kind = s.nobody ? "unstaffed" : "insufficient";
    const gap = s.nobody ? -(((C.projUnallocated && C.projUnallocated.get(qk)) || s.short)) : -s.short;
    const rv = reviewOf(pid, k, kind, gap);
    if (rv && rv.closed) continue;
    months.push({k, s, kind, gap, rv});
  }
  if (!months.length) return null;
  months.sort((a, b) => a.k - b.k);
  const anybody = (M.assignments || []).some(a => a.project_id === pid && !a.__new);
  // Rows: per role, runs of consecutive open months in which that role is short.
  const runs = new Map();
  for (const m of months) for (const r of m.s.roles){
    if (!(r.short > 0.004)) continue;
    const key = r.role;
    const list = runs.get(key) || [];
    const last = list[list.length - 1];
    if (last && last.to === m.k - 1){
      last.to = m.k; last.n++; last.need += r.need; last.have += r.have; last.short += r.short;
      r.people.forEach(p => last.people.add(p)); last.carried = last.carried && r.carried;
    } else list.push({role: r.role, from: m.k, to: m.k, n: 1, need: r.need, have: r.have,
                      short: r.short, people: new Set(r.people), carried: r.carried,
                      period: m.s.period});
    runs.set(key, list);
  }
  const rows = [...runs.values()].flat().sort((a, b) => a.from - b.from
    || String(a.role).localeCompare(String(b.role)));
  const short = months.reduce((t, m) => t + m.s.short, 0);
  return {pid, kind: anybody ? "insufficient" : "noassign", months, rows, short};
}

/** The highlighted button, or nothing. `where` only tunes its size. */
function resBadge(pid, where){
  const it = resIssues(pid);
  if (!it) return "";
  return `<button type="button" class="resbtn ${it.kind}${where ? " " + where : ""}" `
    + `data-resissue="${att(pid)}" data-tip="${att(`<b>${RES_LABEL[it.kind]}</b><br>`
      + `${it.months.length} month(s) from this one on, ${fmt(it.short)} FTE-months short of `
      + `what the standard asks. Click for the months and the roles.`)}">`
    + `${RES_LABEL[it.kind]}</button>`;
}

/** The projects in view with an open issue, as one strip of buttons - for the head of the
 *  Projects table on Source data (project). */
function resStrip(pids){
  const hits = pids.map(p => [p, resIssues(p)]).filter(([, it]) => it);
  if (!hits.length) return "";
  return `<div class="resstrip"><span class="lbl">Resource issues</span>`
    + hits.map(([p, it]) => `<button type="button" class="resbtn ${it.kind}" data-resissue="${att(p)}">`
      + `<b>${esc(S.model.projects[p].project_name ?? p)}</b> ${RES_LABEL[it.kind]}</button>`).join("")
    + `</div>`;
}

function resDialog(){
  let d = el("resdlg");
  if (d) return d;
  d = document.createElement("dialog");
  d.id = "resdlg";
  d.className = "big";
  d.setAttribute("aria-labelledby", "resTitle");
  d.innerHTML = `<div class="dlg-h"><strong id="resTitle"></strong>
      <span id="resPills"></span>
      <button class="btn primary" style="margin-left:auto" id="resClose">Close</button></div>
    <div class="dlg-b" id="resBody"></div>`;
  document.body.appendChild(d);
  d.querySelector("#resClose").onclick = () => d.close();
  d.addEventListener("click", e => {
    const all = e.target.closest("[data-resall]");
    if (all) for (const c of d.querySelectorAll("input[data-resrow]")) c.checked = all.checked;
    if (e.target.closest("[data-ressave]")) resSaveReview();
  });
  return d;
}

let RES_AT = null;           // the project the dialog is open on

/** Open the table of one project's resource issue. */
function openResIssue(pid){
  const it = resIssues(pid);
  const M = S.model, pr = M && M.projects[pid];
  if (!pr) return;
  RES_AT = pid;
  const d = resDialog();
  el("resTitle").textContent = `${pr.project_name ?? pid} (${pid}) — `
    + (it ? RES_LABEL[it.kind] : "resource");
  el("resPills").innerHTML = statusPill(pid) || "";
  const name = sid => (M.people[sid] || {}).person_name || sid;
  const may = resMayReview(pid);
  if (!it){
    el("resBody").innerHTML = `<p class="cap">Nothing is open: from this month on, the people on
      this project commit at least what its standard asks of every role, or the months that
      do not have been confirmed or accepted.</p>`;
    if (!d.open) d.showModal();
    return;
  }
  const body = it.rows.map((r, i) => `<tr>
      ${may ? `<td><input type="checkbox" data-resrow="${i}" checked aria-label="Review these months"></td>` : ""}
      <td>${r.role ? esc(r.role) : "<i>the project as a whole</i>"}${r.carried
        ? `<span class="sub">covered by another role this month</span>` : ""}</td>
      <td>${esc(keyToLabel(r.from))}</td><td>${esc(keyToLabel(r.to))}</td>
      <td class="num">${r.n}</td>
      <td class="num">${fmt(r.need / r.n)}</td><td class="num">${fmt(r.have / r.n)}</td>
      <td class="num short">${fmt(r.short)}</td>
      <td>${[...r.people].map(p => esc(name(p))).join(", ") || `<span class="muted">nobody</span>`}</td>
    </tr>`).join("");
  const reviewed = it.months.filter(m => m.rv).length;
  el("resBody").innerHTML = `
    <p class="cap">${it.kind === "noassign"
      ? `<b>Nobody is assigned to this project.</b> Its standard asks for ${fmt(it.short)}
         FTE-months over ${it.months.length} month(s) from this one on, divided between the
         roles below.`
      : `<b>The people on this project commit less than its standard asks</b> — in
         ${it.months.length} month(s) from this one on, ${fmt(it.short)} FTE-months in all.
         The figures on the other tabs still add up to the standard: whoever is on it carries
         the rest, which is what pushes them over the ceiling.`}
      Each role's share is the month's standard divided by the role factors (a role nobody
      holds has its share moved to the role that covers it); what a role's people commit is
      their weight × capacity × the part of the month they are on it.</p>
    <div class="scrollx"><table class="data-t restab"><thead><tr>
      ${may ? `<th><input type="checkbox" data-resall checked aria-label="All rows"></th>` : ""}
      <th>Role</th><th>From</th><th>To</th><th class="num">Months</th>
      <th class="num">Needs<span class="sub">FTE a month</span></th>
      <th class="num">Assigned<span class="sub">FTE a month</span></th>
      <th class="num">Short<span class="sub">FTE-months</span></th><th>People in the role</th>
    </tr></thead><tbody>${body}</tbody></table></div>
    ${reviewed ? `<p class="note">${reviewed} of these months carry a review that does not
      close them (To be fixed, or a gap that has moved since).</p>` : ""}
    ${may ? `<div class="resrev">
      <h3>Confirm or accept</h3>
      <p class="note">Recorded against every month of the rows ticked above. Confirmed or
        Accepted closes them, and they are not shown here again unless their shortfall
        moves; To be fixed keeps them open with a note of what is planned.</p>
      <div class="revform">
        <label class="ctl"><span>Decision</span><select id="resStatus">${REVIEW_STATUSES.map(s =>
          `<option>${esc(s)}</option>`).join("")}</select></label>
        <label class="ctl"><span>By</span><output id="resBy">${esc(reviewerName())}</output></label>
        <label class="ctl wide"><span>Reason</span><textarea id="resWhy" rows="2"></textarea></label>
      </div>
      <p class="revmsg" id="resMsg" role="alert" hidden></p>
      <div class="revbtns"><button class="btn primary" data-ressave="1">Record the decision</button>
        <button class="btn" data-team="${att(pid)}">Change team</button></div>
    </div>` : `<p class="note">You can read this; recording a decision takes a manager of the
      project.</p>`}`;
  accessDom(d);
  if (!d.open) d.showModal();
}

/** Who a decision is recorded as: the person signed in, never typed (R-84) - the plan's
 *  name for the Windows sign-in in the desktop application, the name given once in a
 *  browser. */
function reviewerName(){
  return whoLabel() || askWho() || "(not stated)";
}

/** A decision on a project's issues is its manager's (R-84). */
function resMayReview(pid){
  return manageProject(pid);
}

function resSaveReview(){
  const pid = RES_AT, it = pid && resIssues(pid);
  if (!it || !resMayReview(pid)) return;
  const status = el("resStatus").value, why = el("resWhy").value.trim();
  const msg = el("resMsg");
  if (REVIEW_CLOSED.has(status.toLowerCase()) && !why){
    msg.textContent = "Say why — a closed issue is only checkable later by its reason.";
    msg.hidden = false;
    el("resWhy").focus();
    return;
  }
  const picked = new Set();
  for (const c of document.querySelectorAll("#resdlg input[data-resrow]")){
    if (!c.checked) continue;
    const r = it.rows[+c.dataset.resrow];
    for (let k = r.from; k <= r.to; k++) picked.add(k);
  }
  if (!picked.size){
    msg.textContent = "Tick the rows the decision is about.";
    msg.hidden = false;
    return;
  }
  beginEditSession();
  const p2 = n => String(n).padStart(2, "0"), d = new Date();
  const at = `${d.getFullYear()}-${p2(d.getMonth() + 1)}-${p2(d.getDate())} `
    + `${p2(d.getHours())}:${p2(d.getMinutes())}`;
  let n = 0;
  for (const m of it.months){
    if (!picked.has(m.k)) continue;
    const mm = isoMonth(m.k), dir = m.kind;
    const want = {status, rationale: why || null, gap_fte: Math.round(m.gap * 100) / 100,
                  reviewed_by: reviewerName(), reviewed_at: at};
    let r = S.model.raw.IssueReview.find(x => x.project_id === pid
      && String(x.month).slice(0, 7) === mm && String(x.issue).trim().toLowerCase() === dir);
    if (!r){
      r = newRow("IssueReview", {project_id: pid, month: mm, issue: dir});
      delete r.__new;
      S.pending.push({at: new Date(), sheet: "IssueReview", row: r.__row, col: "(new row)",
                      from: null, to: `${pid} ${mm} ${dir}`});
    }
    for (const [c, v] of Object.entries(want)){
      if (r[c] === v) continue;
      S.pending.push({at: new Date(), sheet: "IssueReview", row: r.__row, col: c,
                      from: r[c] ?? null, to: v});
      r[c] = v;
    }
    n++;
  }
  rebuild(true);
  renderKeepingTab();
  if (resIssues(pid)) openResIssue(pid); else el("resdlg").close();
  showBanner("", `${status} recorded on ${n} month(s) of ${pid}. Press Save to keep it.`);
}
