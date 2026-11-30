/* ================================ one override for all of a person's assignments (R-72)

   ASKED FOR FROM THE FIELD: somebody going part-time for six months is one fact about
   one person, and the plan had to be told it once per assignment - a window typed on
   each project in turn, the same two dates every time. So the Weight overrides section
   offers it in one step: the months, the weight, and why, for every assignment of the
   person at once.

   WHAT IS WRITTEN is the rows the table would have held had each been typed by hand -
   ordinary PersonPeriodWeight windows, one per assignment, provisional until Save - so
   nothing downstream learns a new kind of row. Two choices of weight:
     - MULTIPLY each assignment's weight - 0.5 for half time - which is what part-time
       means: every project keeps its share of the person, at half the size. Where an
       assignment ALREADY has a window in those months, its weight there is the one
       multiplied, so a reduction somebody had already made is kept, and halved.
     - SET each assignment's weight to one figure.
   A window already there is never left overlapping the new one (V-06 refuses that at
   Save): the months inside the new window are taken over, and any part of the old one
   outside it is kept - shortened, or split in two around it.

   EVERYTHING IS SHOWN FIRST, assignment by assignment: the windows written, the weight
   each comes from, the windows shortened, and the assignments left alone because the
   person is not on them in those months. Apply writes exactly that; Cancel, nothing. */

const PPW_ALL = {sid:null, plan:null};
const DAY_MS = 86400000;

/** 'YYYY-MM' or 'YYYY-MM-DD' - or 'YYYYMMDD', as every date cell takes it (R-75). A month
 *  means its first day as a start and its last as an end - the calculation reads a window
 *  by the first of each month, so a month is the unit a reader means. Null for empty,
 *  undefined for something that is not a date. */
function ppwDate(s, end){
  s = String(s || "").trim();
  if (!s) return null;
  if (/^\d{8}$/.test(s)) return parseDate(s);
  let m = s.match(/^(\d{4})-(\d{1,2})$/);
  if (m && +m[2] >= 1 && +m[2] <= 12)
    return new Date(Date.UTC(+m[1], +m[2] - (end ? 0 : 1), end ? 0 : 1));
  m = s.match(/^(\d{4})-(\d{1,2})-(\d{1,2})$/);
  if (m){
    const d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3]));
    if (d.getUTCMonth() === +m[2] - 1 && d.getUTCDate() === +m[3]) return d;
  }
  return undefined;
}
const ppwRound = x => Math.round(x * 1e4) / 1e4;
const ppwW = v => { const n = num(v); return n === null || n === undefined ? null : n; };

/** What 'Apply' would write, worked out in full - and only that: nothing is changed. */
function overrideAllPlan(sid, F, T, mode, val){
  const M = S.model;
  const asg = (M.raw.Assignment || []).filter(a => a.person_id === sid && a.assignment_id);
  const rows = [];
  for (const a of asg){
    const proj = M.projects[a.project_id];
    const [as, ae] = proj ? assignmentWindow(M, proj, a) : [a.assign_start_date, a.assign_end_date];
    const r = {a, name: projectNameOf(a.project_id) || a.project_id || "", role: a.role_name || "",
               run: [as instanceof Date ? as : null, ae instanceof Date ? ae : null],
               base: ppwW(a.person_weight), segs: [], trims: [], status: "write"};
    if ((r.run[1] && r.run[1] < F) || (r.run[0] && r.run[0] > T)){
      r.status = "out";
      rows.push(r);
      continue;
    }
    const wins = (M.raw.PersonPeriodWeight || [])
      .filter(w => w.assignment_id === a.assignment_id && w.period_start instanceof Date
                   && w.period_end instanceof Date)
      .sort((x, y) => x.period_start - y.period_start);
    // The months of [F, T], cut where a window already there begins and ends.
    const pieces = [];
    let cur = F;
    for (const w of wins){
      if (w.period_end < F || w.period_start > T) continue;
      const s = w.period_start > F ? w.period_start : F;
      const e = w.period_end < T ? w.period_end : T;
      if (s > cur) pieces.push({start: cur, end: new Date(s.getTime() - DAY_MS), base: r.base, by: null});
      pieces.push({start: s, end: e, base: ppwW(w.weight_override), by: w});
      cur = new Date(e.getTime() + DAY_MS);
      const keep = [];
      if (w.period_start < F) keep.push([w.period_start, new Date(F.getTime() - DAY_MS)]);
      if (w.period_end > T) keep.push([new Date(T.getTime() + DAY_MS), w.period_end]);
      r.trims.push({w, keep});
    }
    if (cur <= T) pieces.push({start: cur, end: T, base: r.base, by: null});
    for (const pc of pieces){
      const w = mode === "set" ? val : (pc.base === null ? null : ppwRound(pc.base * val));
      const prev = r.segs[r.segs.length - 1];
      if (prev && prev.w === w && prev.end.getTime() + DAY_MS === pc.start.getTime()){
        prev.end = pc.end; prev.from.push(pc);
      } else r.segs.push({start: pc.start, end: pc.end, w, from: [pc]});
    }
    if (r.segs.some(g => g.w === null)) r.status = "noweight";
    rows.push(r);
  }
  return {sid, F, T, mode, val, rows, n: rows.filter(r => r.status === "write").length};
}

function openOverrideAll(sid){
  const M = S.model, pe = M && M.people[sid];
  if (!pe){
    showBanner("bad", `${sid || "This person"} has not been saved yet — Save the person first, `
      + `then set the override for their assignments.`);
    return;
  }
  PPW_ALL.sid = sid;
  PPW_ALL.plan = null;
  el("pwTitle").innerHTML = `Weight override for every assignment — ${esc(pe.person_name || sid)} `
    + `<span class="tr">${esc(sid)}</span>`;
  el("pwFrom").value = el("pwTo").value = el("pwWhy").value = "";
  el("pwScale").value = "0.5";
  el("pwSet").value = "";
  document.querySelector("input[name='pwMode'][value='scale']").checked = true;
  overrideAllPreview();
  const dlg = el("ppwdlg");
  let done = false;
  const finish = ok => {
    if (done) return;
    if (ok && !(PPW_ALL.plan && PPW_ALL.plan.n)) return;
    done = true;
    if (dlg.open) dlg.close();
    if (ok) applyOverrideAll(PPW_ALL.plan, el("pwWhy").value.trim());
  };
  el("pwYes").onclick = () => finish(true);
  el("pwNo").onclick = () => finish(false);
  dlg.onclose = () => finish(false);
  dlg.showModal();
  el("pwFrom").focus();
}

/** Redrawn on every keystroke in the dialog, so what Apply will do is always on screen. */
function overrideAllPreview(){
  const sid = PPW_ALL.sid, M = S.model;
  if (!sid || !M) return;
  const F = ppwDate(el("pwFrom").value, false), T = ppwDate(el("pwTo").value, true);
  const mode = (document.querySelector("input[name='pwMode']:checked") || {}).value || "scale";
  const raw = (mode === "set" ? el("pwSet") : el("pwScale")).value.trim();
  const val = num(raw);
  const ask = [];
  if (!F || !T) ask.push(F === undefined || T === undefined
    ? "a date is not one this reads — use YYYY-MM, or YYYY-MM-DD (or YYYYMMDD) for a particular day"
    : "the first and the last month");
  else if (T < F) ask.push(`the last month (${ymd(T)}) comes before the first (${ymd(F)})`);
  if (raw === "" || val === null || val === undefined || val < 0)
    ask.push(mode === "set" ? "the weight to set — a number, 0 or more"
                            : "what to multiply by — a number, 0 or more (0.5 is half)");
  const n = (M.raw.Assignment || []).filter(a => a.person_id === sid && a.assignment_id).length;
  if (ask.length){
    PPW_ALL.plan = null;
    el("pwYes").disabled = true;
    el("pwYes").textContent = "Apply";
    el("pwBody").innerHTML = `<p class="note">${n} assignment${n === 1 ? "" : "s"}. Still needed: `
      + `${ask.map(esc).join("; ")}.</p>`;
    return;
  }
  const plan = overrideAllPlan(sid, F, T, mode, val);
  PPW_ALL.plan = plan;
  el("pwYes").disabled = !plan.n;
  el("pwYes").textContent = plan.n ? `Apply to ${plan.n} assignment${plan.n === 1 ? "" : "s"}` : "Apply";
  // The figure that will be written, to the last digit it has - 0.15 halved is 0.075,
  // and a preview that showed 0.07 would be showing a number Apply does not write.
  const w = v => {
    if (v === null || v === undefined) return "—";
    let t = String(ppwRound(num(v)));
    if (!t.includes(".")) t += ".00"; else if (t.split(".")[1].length === 1) t += "0";
    return t;
  };
  const run = r => `${r.run[0] ? ymd(r.run[0]) : "the project's start"} → `
    + `${r.run[1] ? ymd(r.run[1]) : "the project's end"}`;
  const shortened = plan.rows.reduce((k, r) => k + (r.status === "write" ? r.trims.length : 0), 0);
  el("pwBody").innerHTML =
    `<p class="cap"><strong>${ymd(F)} to ${ymd(T)}</strong>: ${mode === "set"
        ? `each assignment's weight <strong>set to ${w(val)}</strong>`
        : `each assignment's weight <strong>multiplied by ${val}</strong>`} — on ${plan.n} of
      ${plan.rows.length} assignment${plan.rows.length === 1 ? "" : "s"}.${shortened
        ? ` ${shortened} window${shortened === 1 ? "" : "s"} already there ${shortened === 1 ? "is" : "are"}
           taken over in those months, and kept outside them.` : ""}
      Nothing is written until <strong>Apply</strong>, and then only as unsaved changes.</p>`
    + `<div class="scrollx"><table class="data-t pwt"><thead><tr><th>Project</th><th>Role</th>
        <th>On the project</th><th class="num">Weight</th><th>Written</th><th>Already there</th>
      </tr></thead><tbody>${plan.rows.map(r => {
        const head = `<td><strong>${esc(r.name)}</strong> <span class="tr">${esc(r.a.assignment_id)}</span></td>`
          + `<td>${esc(r.role)}</td><td>${run(r)}</td><td class="num">${w(r.base)}</td>`;
        if (r.status === "out")
          return `<tr class="pwout">${head}<td colspan="2" class="muted">Not on this project in those
            months — left as it is.</td></tr>`;
        if (r.status === "noweight")
          return `<tr class="pwout">${head}<td colspan="2" class="warn">No weight to multiply — this
            assignment has no person_weight. Set one, or use 'Set each assignment's weight to'.</td></tr>`;
        const segs = r.segs.map(g => `<div class="pwseg"><span>${ymd(g.start)} → ${ymd(g.end)}</span>`
          + ` <b>${w(g.w)}</b>${mode === "scale" ? ` <span class="muted">= ${g.from.map(pc =>
              `${w(pc.base)}${pc.by ? " (its window)" : ""}`).filter((x, i, a) => a.indexOf(x) === i)
              .join(" / ")} × ${val}</span>` : ""}</div>`).join("");
        const trims = r.trims.length ? r.trims.map(t => `<div class="pwseg">${ymd(t.w.period_start)} → `
          + `${ymd(t.w.period_end)} <b>${w(t.w.weight_override)}</b> <span class="muted">${t.keep.length
            ? `kept for ${t.keep.map(k => `${ymd(k[0])} → ${ymd(k[1])}`).join(" and ")}`
            : "taken over"}</span></div>`).join("") : `<span class="muted">none</span>`;
        return `<tr>${head}<td>${segs}</td><td>${trims}</td></tr>`;
      }).join("")}</tbody></table></div>`;
  cueScrollers();
}

/** Write what the preview showed, as ordinary unsaved changes. */
function applyOverrideAll(plan, why){
  if (!plan || !plan.n) return;
  const M = S.model, rows = M.raw.PersonPeriodWeight;
  beginEditSession();
  const add = o => {
    const r = newRow("PersonPeriodWeight", o);
    delete r.__new;
    S.pending.push({at:new Date(), sheet:"PersonPeriodWeight", row:r.__row, col:"(new row)",
      from:null, to:`${o.assignment_id} ${ymd(o.period_start)}..${ymd(o.period_end)} = ${o.weight_override}`});
  };
  const set = (w, col, v) => {
    S.pending.push({at:new Date(), sheet:"PersonPeriodWeight", row:w.__row, col, from:w[col], to:v});
    w[col] = v;
  };
  for (const r of plan.rows){
    if (r.status !== "write") continue;
    for (const t of r.trims){
      if (!t.keep.length){
        rows.splice(rows.indexOf(t.w), 1);
        S.pending.push({at:new Date(), sheet:"PersonPeriodWeight", row:t.w.__row, col:"(deleted row)",
          from:`${t.w.assignment_id} ${ymd(t.w.period_start)}..${ymd(t.w.period_end)}`, to:null});
        continue;
      }
      const [first, second] = t.keep;
      const old = {s: t.w.period_start, e: t.w.period_end};
      if (+first[0] !== +old.s) set(t.w, "period_start", first[0]);
      if (+first[1] !== +old.e) set(t.w, "period_end", first[1]);
      if (second) add({assignment_id: t.w.assignment_id, period_start: second[0], period_end: second[1],
                       weight_override: t.w.weight_override, reason: t.w.reason ?? null});
    }
    for (const g of r.segs)
      add({assignment_id: r.a.assignment_id, period_start: g.start, period_end: g.end,
           weight_override: g.w, reason: why || null});
  }
  rebuild(true);
  renderKeepingTab();
  const pe = M.people[plan.sid] || {};
  showBanner("", `Weight override written to ${plan.n} of ${pe.person_name || plan.sid}'s `
    + `assignments for ${ymd(plan.F)} to ${ymd(plan.T)} — `
    + (plan.mode === "set" ? `each set to ${plan.val}` : `each multiplied by ${plan.val}`)
    + `. They are ordinary override windows: change any of them in the table, then Save.`);
}
