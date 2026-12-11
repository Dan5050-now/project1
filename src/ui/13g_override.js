/* ================================ one override for all of a person's assignments (R-72, R-79)

   ASKED FOR FROM THE FIELD: somebody going part-time for six months is one fact about
   one person, and the plan had to be told it once per assignment - a window typed on
   each project in turn, the same two dates every time. So the Weight overrides section
   offers it in one step: the months, the weight, and why, for every assignment of the
   person at once.

   KEPT AS THE ONE ROW IT IS (R-79). R-72 wrote it out as a window on every assignment,
   which did the arithmetic and lost the assumption: once written, nothing said those
   windows were one decision, so it could not be changed or taken back except window by
   window - and the windows it had shortened to make room were gone. Now Apply writes ONE
   row on PersonPeriodWeightAll (schema 19) - who, which months, multiply or set, and
   why - and the calculation applies it to every assignment of the person in those months,
   on top of whatever weight each would otherwise have. The row stays in the section, where
   Edit reopens this dialog on it and the cross takes it back; and an assignment added later
   in those months is covered too, because the assumption is about the person.

   Two choices of weight:
     - MULTIPLY each assignment's weight - 0.5 for half time - which is what part-time
       means: every project keeps its share of the person, at half the size. Where an
       assignment has a window of its own in those months, its weight there is the one
       multiplied, so a reduction somebody had already made is kept, and halved.
     - SET each assignment's weight to one figure.
   Nothing already there is changed: the assignment's own windows stay as they are, and
   apply again the moment the override is taken back.

   EVERYTHING IS SHOWN FIRST, assignment by assignment: the weight each starts from and
   the weight it gets, and the assignments left alone because the person is not on them
   in those months. Apply writes exactly the one row; Cancel, nothing. */

const PPW_ALL = {sid:null, plan:null, row:null};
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
/** A date as the dialog shows it back: the month alone where it IS the whole month's
 *  edge - which is how it was most likely typed - otherwise the day. */
function ppwShow(d, end){
  if (!(d instanceof Date)) return "";
  const edge = end ? new Date(d.getTime() + DAY_MS).getUTCDate() === 1 : d.getUTCDate() === 1;
  return edge ? ymd(d).slice(0, 7) : ymd(d);
}
const ppwRound = x => Math.round(x * 1e4) / 1e4;
const ppwW = v => { const n = num(v); return n === null || n === undefined ? null : n; };

/** What the override would do, assignment by assignment - and only that: nothing is
 *  changed. The weight each starts from is its own window where one covers the months,
 *  else its person_weight; an override for all assignments is never the base of another,
 *  because two of one person may not cover the same month (V-06). */
function overrideAllPlan(sid, F, T, mode, val){
  const M = S.model;
  const asg = (M.raw.Assignment || []).filter(a => a.person_id === sid && a.assignment_id);
  const rows = [];
  for (const a of asg){
    const proj = M.projects[a.project_id];
    const [as, ae] = proj ? assignmentWindow(M, proj, a) : [a.assign_start_date, a.assign_end_date];
    const r = {a, name: projectNameOf(a.project_id) || a.project_id || "", role: a.role_name || "",
               run: [as instanceof Date ? as : null, ae instanceof Date ? ae : null],
               base: ppwW(a.person_weight), segs: [], status: "write"};
    if ((r.run[1] && r.run[1] < F) || (r.run[0] && r.run[0] > T)){
      r.status = "out";
      rows.push(r);
      continue;
    }
    const wins = (M.raw.PersonPeriodWeight || [])
      .filter(w => w.assignment_id === a.assignment_id && w.period_start instanceof Date
                   && w.period_end instanceof Date)
      .sort((x, y) => x.period_start - y.period_start);
    // The months of [F, T], cut where a window of the assignment's own begins and ends.
    const pieces = [];
    let cur = F;
    for (const w of wins){
      if (w.period_end < F || w.period_start > T) continue;
      const s = w.period_start > F ? w.period_start : F;
      const e = w.period_end < T ? w.period_end : T;
      if (s > cur) pieces.push({start: cur, end: new Date(s.getTime() - DAY_MS), base: r.base, by: null});
      pieces.push({start: s, end: e, base: ppwW(w.weight_override), by: w});
      cur = new Date(e.getTime() + DAY_MS);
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
  return {sid, F, T, mode, val, rows, n: rows.filter(r => r.status !== "out").length};
}

/** The rows of this person's that already cover any of [F, T] - other than the one being
 *  changed. Two would make those months' weight depend on row order (V-06). */
function overrideAllClash(sid, F, T, except){
  const skip = except ? except.__row : null;
  return (S.model.raw.PersonPeriodWeightAll || []).filter(w => w.__row !== skip
    && w.person_id === sid && w.period_start instanceof Date && w.period_end instanceof Date
    && w.period_start <= T && F <= w.period_end);
}

/** Open the dialog - on a new override, or on the row `rowNum` of PersonPeriodWeightAll to
 *  change it. */
function openOverrideAll(sid, rowNum){
  const M = S.model, pe = M && M.people[sid];
  if (!pe){
    showBanner("bad", `${sid || "This person"} has not been saved yet — Save the person first, `
      + `then set the override for their assignments.`);
    return;
  }
  const row = rowNum === undefined || rowNum === null || rowNum === "" ? null
    : (M.raw.PersonPeriodWeightAll || []).find(w => w.__row === +rowNum) || null;
  PPW_ALL.sid = sid;
  PPW_ALL.plan = null;
  PPW_ALL.row = row;
  el("pwTitle").innerHTML = `${row ? "Change the weight override" : "Weight override"} for every `
    + `assignment — ${esc(pe.person_name || sid)} <span class="tr">${esc(sid)}</span>`;
  const set = row && num(row.set_to) !== null && num(row.set_to) !== undefined;
  el("pwFrom").value = row ? ppwShow(row.period_start, false) : "";
  el("pwTo").value = row ? ppwShow(row.period_end, true) : "";
  el("pwWhy").value = row ? (row.reason ?? "") : "";
  el("pwScale").value = row ? (set ? "" : String(row.multiply_by ?? "")) : "0.5";
  el("pwSet").value = set ? String(row.set_to) : "";
  document.querySelector(`input[name='pwMode'][value='${set ? "set" : "scale"}']`).checked = true;
  overrideAllPreview();
  const dlg = el("ppwdlg");
  let done = false;
  const finish = ok => {
    if (done) return;
    if (ok && !PPW_ALL.plan) return;
    done = true;
    if (dlg.open) dlg.close();
    if (ok) applyOverrideAll(PPW_ALL.plan, el("pwWhy").value.trim(), PPW_ALL.row);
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
  const clash = F && T && T >= F ? overrideAllClash(sid, F, T, PPW_ALL.row) : [];
  for (const c of clash)
    ask.push(`months that no other override of this person covers — ${ymd(c.period_start)} to `
      + `${ymd(c.period_end)} already has one (${overrideAllWhat(c)}); change that one with its `
      + `Edit button, or pick months around it`);
  const n = (M.raw.Assignment || []).filter(a => a.person_id === sid && a.assignment_id).length;
  const verb = PPW_ALL.row ? "Change" : "Apply";
  if (ask.length){
    PPW_ALL.plan = null;
    el("pwYes").disabled = true;
    el("pwYes").textContent = verb;
    el("pwBody").innerHTML = `<p class="note">${n} assignment${n === 1 ? "" : "s"}. Still needed: `
      + `${ask.map(esc).join("; ")}.</p>`;
    return;
  }
  const plan = overrideAllPlan(sid, F, T, mode, val);
  PPW_ALL.plan = plan;
  el("pwYes").disabled = false;
  el("pwYes").textContent = plan.n
    ? `${verb} — ${plan.n} assignment${plan.n === 1 ? "" : "s"}` : verb;
  // The figure the calculation will use, to the last digit it has - 0.15 halved is 0.075,
  // and a preview that showed 0.07 would be showing a number the plan does not use.
  const w = v => v === null || v === undefined ? "—" : wfig(v);
  const run = r => `${r.run[0] ? ymd(r.run[0]) : "the project's start"} → `
    + `${r.run[1] ? ymd(r.run[1]) : "the project's end"}`;
  el("pwBody").innerHTML =
    `<p class="cap"><strong>${ymd(F)} to ${ymd(T)}</strong>: ${mode === "set"
        ? `each assignment's weight <strong>set to ${w(val)}</strong>`
        : `each assignment's weight <strong>multiplied by ${val}</strong>`} — on ${plan.n} of
      ${plan.rows.length} assignment${plan.rows.length === 1 ? "" : "s"} today, and on any added
      later in those months. It is kept as <strong>one row</strong> under Weight overrides, where
      it can be changed or taken back as one thing; each assignment's own windows stay as they
      are. Nothing is written until <strong>${verb}</strong>, and then only as an unsaved change.</p>`
    + `<div class="scrollx"><table class="data-t pwt"><thead><tr><th>Project</th><th>Role</th>
        <th>On the project</th><th class="num">Weight</th><th>Becomes</th>
      </tr></thead><tbody>${plan.rows.map(r => {
        const head = `<td><strong>${esc(r.name)}</strong> <span class="tr">${esc(r.a.assignment_id)}</span></td>`
          + `<td>${esc(r.role)}</td><td>${run(r)}</td><td class="num">${w(r.base)}</td>`;
        if (r.status === "out")
          return `<tr class="pwout">${head}<td class="muted">Not on this project in those
            months — left as it is.</td></tr>`;
        if (r.status === "noweight")
          return `<tr class="pwout">${head}<td class="warn">No weight to multiply — this
            assignment has no person_weight, so it stays at 0 in those months. Set one, or use
            'Set each assignment's weight to'.</td></tr>`;
        const segs = r.segs.map(g => `<div class="pwseg"><span>${ymd(g.start)} → ${ymd(g.end)}</span>`
          + ` <b>${w(g.w)}</b>${mode === "scale" ? ` <span class="muted">= ${g.from.map(pc =>
              `${w(pc.base)}${pc.by ? " (its own window)" : ""}`).filter((x, i, a) => a.indexOf(x) === i)
              .join(" / ")} × ${val}</span>` : ""}</div>`).join("");
        return `<tr>${head}<td>${segs}</td></tr>`;
      }).join("")}</tbody></table></div>`;
  cueScrollers();
}

/** What one override does, in words: '× 0.5' or '= 0.30'. */
function overrideAllWhat(w){
  const to = num(w.set_to), by = num(w.multiply_by);
  return to !== null && to !== undefined ? `set to ${wfig(to)}`
    : by !== null && by !== undefined ? `× ${by}` : "no weight given";
}

/** Write what the preview showed - ONE row, new or changed - as an ordinary unsaved
 *  change. */
function applyOverrideAll(plan, why, row){
  if (!plan) return;
  const M = S.model;
  beginEditSession();
  const want = {person_id: plan.sid, period_start: plan.F, period_end: plan.T,
                multiply_by: plan.mode === "set" ? null : plan.val,
                set_to: plan.mode === "set" ? plan.val : null, reason: why || null};
  const live = row && (M.raw.PersonPeriodWeightAll || []).find(w => w.__row === row.__row);
  if (live){
    for (const [col, v] of Object.entries(want)){
      const was = live[col];
      const same = was instanceof Date && v instanceof Date ? +was === +v
        : (was ?? null) === (v ?? null);
      if (same) continue;
      S.pending.push({at:new Date(), sheet:"PersonPeriodWeightAll", row:live.__row, col,
                      from: was instanceof Date ? ymd(was) : was ?? null,
                      to: v instanceof Date ? ymd(v) : v});
      S.editedCells.add(`PersonPeriodWeightAll|${live.__row}|${col}`);
      live[col] = v;
    }
  } else {
    const r = newRow("PersonPeriodWeightAll", want);
    delete r.__new;
    S.pending.push({at:new Date(), sheet:"PersonPeriodWeightAll", row:r.__row, col:"(new row)",
      from:null, to:`${plan.sid} ${ymd(plan.F)}..${ymd(plan.T)} ${overrideAllWhat(want)}`});
  }
  rebuild(true);
  renderKeepingTab();
  const pe = M.people[plan.sid] || {};
  showBanner("", `${live ? "Changed the" : "Added a"} weight override for all of `
    + `${pe.person_name || plan.sid}'s assignments: ${ymd(plan.F)} to ${ymd(plan.T)}, `
    + (plan.mode === "set" ? `each set to ${plan.val}` : `each multiplied by ${plan.val}`)
    + ` — ${plan.n} assignment${plan.n === 1 ? "" : "s"} in those months. It is kept as one row `
    + `under Weight overrides: Edit changes it, the cross takes it back. Save to keep it.`);
}

/** The override rows of one person, as the section shows them: one line each, its cells
 *  editable where they stand, with Edit to reopen the dialog on it and the cross to take
 *  it back. */
function overrideAllTable(sid){
  const M = S.model;
  const mine = (M.raw.PersonPeriodWeightAll || [])
    .filter(w => w.person_id === sid || (w.__new && !w.person_id));
  /* R-81: a stretch of months wholly outside the horizon is left out, like everything else
     on the tab - and said to be, so an override kept here never seems to have gone. */
  const T = touchedRows();
  const rows = mine.filter(w => stickyRow("PersonPeriodWeightAll", w, T)
      || spanInHorizon(w.period_start, w.period_end))
    .sort((a, b) => (a.period_start || 0) - (b.period_start || 0));
  const gone = outOfViewNote(mine.length - rows.length, "override for all assignments",
    "overrides for all assignments");
  if (!rows.length)
    return gone || `<p class="note pwnone">None. <strong>All assignments&#8230;</strong> above adds one —
      part-time for a stretch of months, a leave, a secondment.</p>`;
  const live = (M.ppwAll || {})[sid] || [];
  const covers = w => {
    if (!live.includes(w)) return `<span class="warn">not applied — see Data issues</span>`;
    const plan = overrideAllPlan(sid, w.period_start, w.period_end,
      num(w.set_to) !== null && num(w.set_to) !== undefined ? "set" : "scale",
      num(w.set_to) ?? num(w.multiply_by));
    const on = plan.rows.filter(r => r.status !== "out");
    const tip = on.length
      ? on.map(r => `<b>${esc(r.name)}</b> ${esc(r.role)}: ${r.segs.map(g =>
          `${wfig(g.from[0].base)}${g.from[0].by ? " (its own window)" : ""} → ${wfig(g.w)}`)
          .filter((x, i, a) => a.indexOf(x) === i).join(", ")}`).join("<br>")
      : "None of the person's assignments runs in these months yet.";
    return `<span class="pwcov" data-tip="${att(tip)}">${on.length} assignment${on.length === 1 ? "" : "s"}</span>`;
  };
  return `<div class="ctwrap"><table class="ct cedit pwall"><thead><tr><th>From</th><th>To</th>
      <th class="num" data-tip="${att(COLUMN_HELP.multiply_by)}">Multiply each weight by</th>
      <th class="num" data-tip="${att(COLUMN_HELP.set_to)}">Set each weight to</th>
      <th>Why</th><th>Covers</th><th></th><th></th></tr></thead>
    <tbody>${rows.map(w => `<tr data-pwall="${w.__row}">`
      + cardCell("PersonPeriodWeightAll", w, "period_start", "YYYY-MM-DD")
      + cardCell("PersonPeriodWeightAll", w, "period_end", "YYYY-MM-DD")
      + cardCell("PersonPeriodWeightAll", w, "multiply_by", "", "num")
      + cardCell("PersonPeriodWeightAll", w, "set_to", "", "num")
      + cardCell("PersonPeriodWeightAll", w, "reason", "")
      + `<td>${covers(w)}</td>`
      + `<td class="rowx"><button class="btn tiny" data-act="ppwalledit" data-sid="${att(sid)}" `
      + `data-row="${w.__row}" data-tip="${att("<b>Change this override</b><br>Reopens it in the "
        + "dialog, with what it does to each assignment shown before anything is written.")}">`
      + `Edit&#8230;</button></td>`
      + cardDel("PersonPeriodWeightAll", w, "override for all assignments — the assignments go "
        + "back to their own weights")
      + `</tr>`).join("")}</tbody></table></div>${gone}`;
}
