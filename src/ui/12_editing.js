/* ============================================================ 12. editing + IO */

/* An edit is provisional until confirmed. The change is applied to the model straight
   away - the numbers on screen must never disagree with the data on screen - but a
   snapshot taken before the FIRST pending edit lets 'Leave without change' put it all
   back. Nothing provisional can reach an export. */
function snapshotRaw(){
  const snap = {};
  for (const s of REQUIRED_SHEETS) snap[s] = S.model.raw[s].map(r => ({...r}));
  return snap;
}
function beginEditSession(){
  if (!S.snapshot) S.snapshot = snapshotRaw();
  // The first edit is the first moment there is anything to attribute, and the last
  // moment before there is. Whoever the shell asks, it asks here.
  askWho();
}
/** A row still being created is held out of validation - it is INCOMPLETE, not invalid,
 *  and reporting "project_id is empty" at every keystroke would be noise. Save is where
 *  that grace ends: a draft that now has content is promoted to an ordinary row and
 *  checked like one, and if that turns up an error the save is refused rather than
 *  quietly keeping a bad record. */
/* Which errors refuse, and which ask.

   The classification itself is in the core - CONDITIONAL_RULES, refuses() and
   conditional() in 05_model.js - so that the screen and the reference implementations
   cannot disagree about what a rule is. This is only what the editor DOES with it:

     MUST         refuses the edit, and refuses the save. Something is wrong with the
                  row in front of you and keeping it would put a record in the file
                  that the file's own rules say cannot be there.
     CONDITIONAL  never refuses an edit - a prompt on every keystroke would be
                  unusable - and at SAVE it asks, once, naming what will be left
                  unresolved. Going ahead is then the user's decision, taken knowingly.
     INCOMPLETE   never refuses and never asks. The row is still being built and the
                  finding will answer itself as the user carries on; the banner names
                  it as "still to come".

   A cell edit and a save are deliberately different moments. While you are typing, the
   row is half-written and telling you it is incomplete is noise. Save is when you say
   you meant it, and that is where the question belongs. */
const blocking = refuses;

/* What Save recalculates from the rows beneath a project.
 *
 *  A project's WINDOW is the span its milestones describe, and its PLANNED TEAM SIZE is
 *  the number of distinct people assigned to it. Both were typed by hand and could drift
 *  from the rows that actually say what they are.
 *
 *  Done at Save rather than at load, deliberately. Doing it on load would rewrite dates in
 *  a workbook somebody produced elsewhere, the moment they opened it, without their having
 *  asked for anything - and the delivered examples set a project start before its first
 *  milestone quite legitimately. At Save it is a consequence of an edit the user just
 *  made, and the banner names every value it changed.
 *
 *  THE WINDOW COMES FROM THE PERIODS wherever the project has any of its own
 *  (REQ-CAL-17). Milestones are reference dates: they are what the period derivation
 *  reads, and they carry markers - an inspection, a first-patient-in - that sit inside
 *  the run rather than bounding it. The periods ARE the run, one after another, and they
 *  are what every weight in the calculation is attached to. Deriving the window from the
 *  milestones put the two out of step in a way that showed: a milestone before the first
 *  period, or after the last, stretched the project over months that belonged to no
 *  period at all, and those months were then costed at weight 1.00 - so the utilisation
 *  chart grew a flat shoulder at each end that no period ever justified.
 *
 *  Where a project has no periods OF ITS OWN the milestones still stand in, because then
 *  they are the only independent statement of when it runs.
 *
 *  Two guards, both about not destroying information:
 *    - a project with neither periods nor milestone dates keeps the window that was
 *      typed, because there is nothing to derive it from;
 *    - a project with NO assignments keeps the team size that was typed, because "nobody
 *      is assigned yet" is not the same statement as "this needs nobody".
 */
function deriveFromChildren(){
  const M = S.model, changed = [], undo = [];
  const set = (row, col, v, label) => {
    undo.push([row, col, row[col]]);
    row[col] = v;
    changed.push(label);
  };
  for (const p of M.raw.Project){
    const pid = p.project_id;
    if (!pid) continue;
    /* The periods the user actually TYPED, and only if there are any. A trial with none
       has its periods derived - and the derivation opens Before-Start-up at the project's
       own start_date, so taking the window from those would be reading back the very
       dates being checked, and a wrong window could never correct itself. There the
       milestones are the only independent statement of when the project runs, so they
       still stand in. Typed periods beat them wherever both exist, which is the whole
       point of REQ-CAL-17. */
    const typed = M.raw.ProjectPeriod.filter(r => r.project_id === pid);
    const mdates = M.raw.Milestone
      .filter(m => m.project_id === pid && m.milestone_date instanceof Date)
      .map(m => +m.milestone_date);
    const starts = typed.length
      ? typed.filter(r => r.period_start instanceof Date).map(r => +r.period_start)
      : mdates;
    const ends = typed.length
      ? typed.filter(r => r.period_end instanceof Date).map(r => +r.period_end)
      : mdates;
    if (starts.length && ends.length){
      const lo = new Date(Math.min(...starts)), hi = new Date(Math.max(...ends));
      if (!(p.start_date instanceof Date) || +p.start_date !== +lo)
        set(p, "start_date", lo, `${pid} start ${ymd(lo)}`);
      if (!(p.end_date instanceof Date) || +p.end_date !== +hi)
        set(p, "end_date", hi, `${pid} end ${ymd(hi)}`);
    }
    const team = new Set(M.raw.Assignment
      .filter(a => a.project_id === pid && a.person_id).map(a => a.person_id));
    if (team.size && num(p.planned_member_count) !== team.size)
      set(p, "planned_member_count", team.size, `${pid} team ${team.size}`);
  }
  return {changed, undo};
}

const fkey = f => f.rule + "\u0000" + f.msg;

function saveEdits(){
  if (!S.pending.length) return;
  /* R-84: nothing outside the rights in force is saved, whatever put it there; and a save
     that changes who controls the plan is asked about first. */
  const denied = accessViolations();
  if (denied.length){
    showBanner("bad", `Save refused — ${denied.length} change${denied.length === 1 ? " is" : "s are"} `
      + `not yours to make: ${denied.slice(0, 4).join("; ")}${denied.length > 4 ? "; …" : ""}. `
      + `${accWhy()} Leave without change, or undo those.`);
    return;
  }
  const qs = accessSaveQuestions();
  if (qs.length && !confirm(qs.join("\n\n") + "\n\nSave anyway?")) return;
  // Before the check, so that what is validated is what will be kept; put back with the
  // drafts if the save is refused or the user goes back.
  const derived = deriveFromChildren();
  const drafts = [];
  for (const s of REQUIRED_SHEETS)
    // isSkeleton, not isBlankRow: an inserted row now arrives with an identifier and a
    // neutral weight already in it, so "blank" would never be true again and a row the
    // user has not touched would be promoted and then reported for what it is missing.
    for (const r of S.model.raw[s]) if (r.__new && !isSkeleton(s, r)) drafts.push(r);
  for (const r of drafts) delete r.__new;
  const probe = rebuild();
  const undo = () => {
    for (const r of drafts) r.__new = true;
    for (const [row, col, was] of derived.undo) row[col] = was;
  };

  const errs = probe.findings.filter(blocking);
  const was = (S.model.findings || []).filter(blocking);
  if (errs.length > was.length){
    undo();
    showBanner("bad", `Save refused — this would break a rule that must hold: `
      + `${errs[errs.length-1].msg} Correct it, or leave the change, then save.`);
    return;
  }

  /* What this batch of edits LEAVES unresolved, measured against the last save rather
     than against the model as it stands. A cell edit is applied to the model straight
     away - the numbers on screen must never disagree with the data on screen - so by
     the time Save is pressed a conditional error the user has just caused is already
     in S.model.findings, and comparing against that would find nothing new and ask
     nothing. The baseline has to be the last point the user said "yes, keep this". */
  const base = new Set((S.baseFindings || []).map(fkey));
  // V-23 is raised BY the calculation, so a probe that has only been validated does not
  // carry it - and a save that leaves a role uncosted would then be confirmed without
  // that being one of the things named. Run it here and nowhere else: this is the one
  // moment the full picture is worth the work, where the per-keystroke path would pay
  // for it on every character typed.
  calculate(probe);
  const fresh = probe.findings.filter(f => conditional(f) && !base.has(fkey(f)));
  const soon = probe.findings.filter(f => incomplete(f) && !base.has(fkey(f)));
  if (fresh.length){ askConfirm(fresh, () => commitSave(derived, fresh, soon), undo); return; }
  commitSave(derived, [], soon);
}

/** The save itself, once it is going ahead. Separated from the decision so that the
 *  confirmation can call it later without repeating any of the checks. */
function commitSave(derived, accepted, soon){
  accessGrantNew();                     // a Manager's new project is theirs (R-84)
  rebuild(true);
  renderKeepingTab();
  /* Into the accumulated record BEFORE the pending list is emptied, and after the
     rebuild, so every entry is stamped with the identifier the row finally has rather
     than the one it had mid-edit.
     `accepted` is the list the user was asked about and chose to save anyway - the most
     useful thing an audit trail of a plan can carry, because it is the only line that
     records a decision rather than a keystroke. */
  S.audit.push(...auditEntries(S.pending, S.model, S.who));
  S.events.push(...findingEntries(
    (S.model.findings || []).filter(f => f.sev === "error" || f.sev === "warning"
                                      || f.sev === "fatal"),
    accepted.map(f => f.rule), "save", S.who));
  S.saved += S.pending.length;
  S.pending = [];
  S.snapshot = null;
  S.baseFindings = (S.model.findings || []).slice();
  /* The rights saved are the rights in force from now (R-84) - and a change to them redraws
     the page as the new rights show it, the lock included. */
  const accWas = JSON.stringify(S.acc && [S.acc.on, S.acc.role, S.acc.locked, S.acc.team,
    [...S.acc.projSee], [...S.acc.persSee]]);
  refreshAccess();
  if (accWas !== JSON.stringify(S.acc && [S.acc.on, S.acc.role, S.acc.locked, S.acc.team,
      [...S.acc.projSee], [...S.acc.persSee]])){
    fillFilters();
    el("tabs").hidden = el("filterbar").hidden = !!S.acc.locked;
    el("expMenu").classList.toggle("off", !accFull());
    el("exportBtn").setAttribute("aria-disabled", String(!accFull()));
    renderKeepingTab();
  }
  archiveAudit("save");
  renderDirty();
  showBanner(accepted.length ? "warn" : "",
    `Saved ${S.saved} change${S.saved===1?"":"s"} to the working data. `
    + (derived.changed.length
        ? `Recalculated from the rows beneath: ${derived.changed.slice(0, 6).join(", ")}`
          + `${derived.changed.length > 6 ? ` and ${derived.changed.length - 6} more` : ""}. `
        : "")
    + (accepted.length
        ? `Kept with ${accepted.length} thing${accepted.length===1?"":"s"} unresolved, `
          + `at your confirmation — ${accepted[0].msg} `
        : "")
    + ((soon && soon.length)
        ? `Still to come: ${soon[0].msg} `
        : "")
    + `They will be written to the file when you press Export. The file on disk is `
    + `still untouched until then.`);
}

/** Ask before saving over a conditional error, naming every one of them.
 *
 *  A confirm() would fit on one line and would be the wrong shape: these messages are
 *  long, there can be several, and the whole point is that the user reads what they are
 *  accepting. Going back is the default action - it is what Escape and the backdrop do -
 *  because the safe answer should be the easy one. */
function askConfirm(items, go, back){
  const dlg = el("confirm");
  el("cfBody").innerHTML =
    `<p class="cap">These are <strong>conditional</strong>: the rows themselves are
      sound and will be kept exactly as you typed them, but something they depend on is
      not there yet, so the figures that need it are calculated as though the missing
      piece were neutral. Saving does not make them go away — they stay in the findings
      report until the missing piece arrives.</p>`
    + `<table class="data-t"><thead><tr><th>rule</th><th>sheet</th><th>what is missing</th>`
    + `</tr></thead><tbody>${items.map(f =>
        `<tr><td><span class="sev cond">${esc(f.rule)}</span></td><td>${esc(f.sheet)}</td>`
        + `<td style="white-space:normal">${esc(f.msg)}</td></tr>`).join("")}</tbody></table>`;
  let done = false;
  const finish = ok => {
    if (done) return;
    done = true;
    dlg.close();
    if (ok) go(); else { back(); rebuild(true); renderKeepingTab(); }
  };
  el("cfYes").onclick = () => finish(true);
  el("cfNo").onclick = () => finish(false);
  dlg.onclose = () => finish(false);            // Escape, and the backdrop
  dlg.showModal();
}
/** Ask before replacing the plan that is open (REQ-IMP-08).
 *
 *  `adopt()` resets S.pending unconditionally, and six paths call it - the file picker,
 *  a blank start, the Python shell's open, a version restore, the import-difference
 *  apply. Every one of them used to throw away unsaved work without a word.
 *
 *  The application already holds this exact opinion in one place: beforeunload refuses
 *  to let the TAB close on unsaved changes. Protecting the data from the browser and not
 *  from our own Load button is the inconsistency, not the prompt.
 *
 *  SAVED-BUT-NOT-EXPORTED COUNTS TOO, for the same reason it counts at beforeunload:
 *  a save keeps changes in memory, and nothing is on disk until Export. Losing those is
 *  the more expensive mistake of the two, because the user has already been told they
 *  were saved.
 *
 *  Its own dialog rather than confirm(), so it matches the two questions the
 *  application already asks (conditional save, changing the estimation way) instead of
 *  introducing a third visual language for the same kind of decision. */
function mayReplacePlan(what, go){
  const n = S.pending.length, saved = S.saved;
  if (!n && !saved){ go(); return; }
  const bits = [];
  if (n)     bits.push(`<strong>${n} unsaved change${n === 1 ? "" : "s"}</strong>`);
  if (saved) bits.push(`<strong>${saved} saved change${saved === 1 ? "" : "s"}</strong> that `
                       + `${saved === 1 ? "has" : "have"} not been exported`);
  const dlg = el("replace");
  el("rpTitle").textContent = `${what} — discard the work in this plan?`;
  el("rpBody").innerHTML =
    `<p class="cap">This plan carries ${bits.join(" and ")}. ${what} replaces it, and
      there is nothing to come back to afterwards.</p>
     <p class="note"><strong>Nothing is on disk until you Export.</strong> A save keeps
      your changes in this window; it does not write a file. If you want to keep this
      work, choose <strong>Keep it</strong>, press <strong>Export → Source data</strong>,
      and then come back.</p>`;
  let done = false;
  const finish = ok => { if (done) return; done = true; dlg.close(); if (ok) go(); };
  el("rpYes").onclick = () => finish(true);
  el("rpNo").onclick  = () => finish(false);
  dlg.onclose = () => finish(false);              // Escape, and the backdrop
  dlg.showModal();
}

function discardEdits(){
  if (!S.pending.length) return;
  const n = S.pending.length;
  for (const s of REQUIRED_SHEETS) S.model.raw[s] = S.snapshot[s].map(r => ({...r}));
  S.snapshot = null;
  S.pending = [];
  S.editedCells.clear();
  S.genView.mx = {};        // the rows and columns added to a matrix go with the changes (R-82)
  rebuild(true);
  renderKeepingTab();
  showBanner("", `${n} change${n===1?" was":"s were"} discarded. The data is back to how it was `
    + `${S.saved ? "after your last save" : "when the workbook was loaded"}.`);
}

function renderDirty(){
  const n = S.pending.length, bar = el("editbar");
  bar.hidden = !S.model || !!(S.acc && S.acc.locked);     // nothing to save behind the lock (R-84)
  bar.classList.toggle("dirty", n > 0);
  el("saveBtn").disabled = el("discardBtn").disabled = el("chgBtn").disabled = (n === 0);
  cardSaveState();                              // the card's own Save (R-69)
  if (!n && el("changes").open) el("changes").close();   // nothing left to show
  // The name request belongs to the same moment as the rest of this bar: something is
  // unsaved and about to be attributed to somebody. Hidden the instant it is answered,
  // and never shown in a shell that already knows.
  const wb = el("whobox");
  if (wb) wb.hidden = !!S.who || !n;
  el("editstate").textContent = n
    ? `${n} unsaved change${n===1?"":"s"}`
    : (S.saved ? `${S.saved} saved change${S.saved===1?"":"s"} · nothing pending`
               : "no changes");
  /* Short since R-69: the bar shares its band with the findings now, and the long form
     of each sentence is in the pop-up for anybody who wants it. */
  el("guide").innerHTML = n
    ? `<strong>${n} change${n===1?"":"s"} not yet saved</strong> — applied on screen, not final;
       every one passed validation. <strong>Export is held</strong> until you choose.`
    : `<strong>Changes are temporary</strong> until you press <strong>Save</strong> — only saved
       changes go into the exported file.`;
  el("guide").dataset.tip = n
    ? `<b>Not yet saved</b><br>They are applied on screen so you can see their effect, but they `
      + `are not final. Every one passed validation — an edit that fails a rule is rejected at `
      + `entry, so nothing invalid can be saved. Export is held until you Save or Leave without change.`
    : `<b>Changes are temporary</b><br>Edits are applied on screen so you can see their effect, but `
      + `they are not final until you choose. Save keeps them; only saved changes go into the `
      + `exported file.`;
}

/** Apply one cell edit: coerce, validate, write to the model, recalculate. */
/** Put `value` on the value list `listName` (General assumptions) as a change waiting to
 *  be saved - one Lists row, like any other row typed in (R-86; R-82 for a period). A list
 *  the plan does not carry yet that has a built-in vocabulary - the period lists - is
 *  started from it, or those periods would stop being ones the plan knows the moment it
 *  existed. False where the value is on the list already or the user may not change
 *  General assumptions. */
function addListValue(listName, value){
  const v = String(value ?? "").trim();
  if (!listName || !v || !accFull()) return false;
  const have = (planLists()[listName] || []).map(String);
  if (have.some(x => x.trim() === v)) return false;
  beginEditSession();
  const at = new Date();
  const seed = have.length || !BUILTIN_LIST[listName] ? [] : BUILTIN_LIST[listName]().filter(x => x !== v);
  for (const value of seed.concat([v])){
    const r = newRow("Lists", {list_name: listName, value});
    delete r.__new;
    S.pending.push({at, sheet: "Lists", row: r.__row, col: "(new row)", from: null,
                    to: `${listName}: ${value}`});
    S.editedCells.add(`Lists|${r.__row}|value`);
  }
  rebuild(true);
  return true;
}

function applyEdit(sheet, rowNum, col, raw, tdEl){
  let M = S.model;
  let target = M.raw[sheet].find(r => r.__row === rowNum);
  if (!target) return;
  /* R-84: a cell this user may not change is not changed - whatever made it typeable. The
     cell gets its value back and says why; the page normally never offers it (accessDom). */
  if (!mayEditCell(sheet, target, proxyFor(sheet, col) ? proxyFor(sheet, col).into : col)){
    const px0 = proxyFor(sheet, col);
    tdEl.textContent = px0 ? (px0.show(target) ?? "")
      : target[col] instanceof Date ? ymd(target[col]) : (target[col] ?? "");
    flashBad(tdEl, `Not yours to change. ${accWhy()}`);
    return;
  }

  /* estimation_type has ONE way in, and it is not this cell (REQ-CAL-18).
     Typing 'manual' here would set the flag without copying a single month across, so
     every month would read as missing and the thing would drop to 0.00 - the one change
     in the application that silently zeroes a figure. The button does the switch AND the
     copy, and asks first. Refusing here rather than accepting-and-then-seeding keeps one
     path instead of two that have to stay in step. */
  if (col === "estimation_type"){
    const scope = sheet === "Project" ? "project" : "assignment";
    flashBad(tdEl, `Use the Switch button in the Monthly estimation panel below. `
      + `Switching to manual has to COPY the calculated months across first, or every `
      + `month would be counted as 0.00 — typing here would do the flag without the `
      + `figures.`);
    tdEl.textContent = target[col] ?? "";
    if (target[KEY_COL[sheet]]) switchEstimation(scope, target[KEY_COL[sheet]]);
    return;
  }

  // A proxy column is resolved to the identifier it names, and the identifier is what
  // is written. Everything after this point sees an ordinary edit to an ordinary column.
  const px = proxyFor(sheet, col);
  if (px){
    if (raw.trim() === ""){ col = px.into; raw = ""; }
    else {
      const got = px.resolve(raw);
      if (got.error){ flashBad(tdEl, got.error); return; }
      if (got.value === target[px.into]){ tdEl.textContent = px.show(target) ?? ""; return; }
      col = px.into; raw = String(got.value);
    }
  }

  const spec = SHEET_COLS[sheet];
  let v = raw.trim() === "" ? null : raw.trim();
  if (v !== null && spec.date.includes(col)){
    const d = parseDate(v);
    if (d === undefined){ flashBad(tdEl, `'${raw}' is not a date. Use yyyy-mm-dd or yyyymmdd.`); return; }
    /* The same day typed another way - 20261130 over 2026-11-30 - is not a change (R-75):
       the cell is shown the way dates are shown, and nothing is recorded. */
    const was = target[col];
    if (was instanceof Date && d.getTime() === was.getTime()){
      tdEl.textContent = ymd(was);
      return;
    }
    v = d;
  } else if (v !== null && spec.num.includes(col)){
    const n = num(v);
    if (n === undefined){ flashBad(tdEl, `'${raw}' is not a number.`); return; }
    v = n;
  }
  /* A VALUE FROM ITS LIST, BY TYPING (R-86). Typed in another case or with stray spaces,
     a value on the field's list is stored as the list spells it - 'data management' is
     Data Management - so typing the value is as good as picking it. A value not on a list
     the field is HELD to (the team, V-43) is not refused out of hand: whoever may change
     General assumptions is asked whether to add it to the list, and it is used if so -
     typed free text, still kept to one vocabulary. */
  if (typeof v === "string"){
    const ch = valueChoices(sheet, col, target);
    if (ch.closed || ch.list){
      const same = ch.items.find(x => x.trim().toLowerCase() === v.toLowerCase());
      if (same !== undefined) v = same.trim();
      else if (ch.strict){
        const ask = `'${v}' is not on the ${ch.list} list (General assumptions)`
          + (ch.items.length ? ` — it has ${ch.items.join(", ")}` : "") + `.\n\n`
          + `Add '${v}' to the list and use it here?`;
        if (!accFull()){
          flashBad(tdEl, `'${v}' is not on the ${ch.list} list. Choose one of ${ch.items.join(", ") || "its values"}, `
            + `or ask an App admin to add it on General assumptions.`);
          return;
        }
        if (!confirm(ask)){ flashBad(tdEl, `Not changed — '${v}' is not on the ${ch.list} list.`); return; }
        addListValue(ch.list, v);
        // The list's row rebuilt the model: the row being edited is the new model's.
        M = S.model;
        target = M.raw[sheet].find(r => r.__row === rowNum);
        if (!target) return;
      }
    }
  }
  const before = target[col];
  beginEditSession();

  // REQ-IMP-10: changing an identifier that other sheets reference cascades to every
  // referencing row, after saying how many will change. Blocking the edit instead would
  // make the field read-only in all but name.
  //
  // Only on the sheet that OWNS the identifier. KEY_COL names the key column of every
  // sheet, but on a CHILD sheet that column is a FOREIGN key: PersonPeriodWeight
  // .assignment_id points at an assignment, it does not define one. Editing it re-points
  // this one row, and cascading would drag every other row that happens to share the old
  // value along with it - which on the overrides table means the sibling windows of the
  // assignment you just moved away from. OWNER is the same map deleteRow already uses
  // for the same reason.
  if (KEY_COL[sheet] === col && OWNER[col] === sheet && REFS[col]
      && before !== null && v !== null && v !== before){
    const hits = [];
    for (const [s2, c2] of REFS[col])
      for (const r of M.raw[s2]) if (r[c2] === before) hits.push([r, c2]);
    if (hits.length && !confirm(
        `${before} is referenced by ${hits.length} row(s) across `
        + `${[...new Set(REFS[col].map(x => x[0]))].join(", ")}.\n\n`
        + `Change it to ${v} and update them all?`)){
      tdEl.textContent = String(before);
      return;
    }
    for (const [r, c2] of hits) r[c2] = v;               // one atomic step
    if (hits.length) S.pending.push({at:new Date(), sheet:"(cascade)", row:"", col,
                                     from:before, to:v, n:hits.length});
  }
  target[col] = v;
  /* R-84: the row must still be this user's afterwards - an assignment re-pointed at a
     project its Manager does not manage would be a change made where they have no rights. */
  if (!mayEditRow(sheet, target)){
    target[col] = before;
    flashBad(tdEl, `${v} is not yours to put this under. ${accWhy()}`);
    tdEl.textContent = before instanceof Date ? ymd(before) : (before ?? "");
    return;
  }
  /* Renaming the identifier of the row that is selected moves the selection with it,
     or the next render would look for an identifier that no longer exists and fall
     back to the first row in the list (R-56). */
  const follow = (KEY_COL[sheet] === col && before !== v
                  && (sheet === "Project" || sheet === "Person"));
  const moveSel = (from, to) => {
    if (sheet === "Project" && S.selProj === from) S.selProj = to;
    if (sheet === "Person" && S.selPers === from) S.selPers = to;
    if (S.newKeys.has(from)){ S.newKeys.delete(from); if (to) S.newKeys.add(to); }
  };
  if (follow) moveSel(before, v);

  // Re-validate the whole model with the same rules as an import (REQ-IMP-09). An edit
  // that introduces an ERROR is rejected outright rather than left to surface later.
  const probe = rebuild();
  const newErrors = probe.findings.filter(blocking);
  const oldErrors = (S.model.findings || []).filter(blocking);
  if (newErrors.length > oldErrors.length){
    target[col] = before;
    if (follow) moveSel(v, before);
    rebuild(true);
    flashBad(tdEl, newErrors[newErrors.length - 1].msg);
    return;
  }
  S.pending.push({at:new Date(), sheet, row:rowNum, col, from:before, to:v});
  S.editedCells.add(`${sheet}|${rowNum}|${col}`);
  tdEl.classList.add("edited");
  rebuild(true);
  renderKeepingTab();

  /* A SOFT STOP where a person's stated figure will not be the figure they get.
     The project's own manual figure is the mother figure - it is the whole month, and
     the people on it are scaled to add up to it (REQ-CAL-18). So a figure typed here can
     be overridden the instant it is entered, and this is the moment to say so: at the
     cell, while the person still remembers what they meant, rather than at Save or in a
     report they may never open.
     A STOP, NOT A REFUSAL. Both numbers were typed deliberately and which of them is
     wrong is not the application's judgement; V-33 records it either way. The offer is
     to keep it or to put it back. */
  if (sheet === "MonthlyEstimate" && col === "fte") warnIfOverridden(rowNum, tdEl, before);

  // Pointing a child row at a parent that already has children is the normal way to add
  // a second override window, not a mistake - so this says what the row now sits beside
  // rather than asking anything. The rules that DO constrain it are V-06 and V-24, and
  // they are checked when the row is complete, so name them here while there is still
  // something to do about it.
  if (KEY_COL[sheet] === col && OWNER[col] && OWNER[col] !== sheet && v !== null && v !== before){
    const sibs = M.raw[sheet].filter(r => r[col] === v && r.__row !== rowNum).length;
    if (sibs) showBanner("", `${v} now carries ${sibs + 1} rows in ${sheet}`
      + (sheet === "PersonPeriodWeight"
          ? ` — that is allowed, and is how one assignment carries several windows. They must not
              overlap and no two may start on the same date (V-06, V-24); both are checked when you
              press Save.`
          : `. The other ${sibs} ${sibs === 1 ? "is" : "are"} untouched.`));
  }
}

/** A figure typed into an EMPTY place in one of the assumption matrices (R-69). There is
 *  no row under it to write to, so the row is made - with the key the place stands for
 *  and the figure typed - and then checked exactly as an edit is: refused, and taken back
 *  out, if it breaks a rule that must hold; otherwise an ordinary unsaved change that
 *  Save keeps and Leave without change removes. Complete from the start, unlike a row
 *  made with + row: nothing about it is left to fill in, so it counts at once. */
function matrixCreate(td){
  const text = td.textContent.trim();
  if (text === "") return;
  const sheet = td.dataset.mknew, col = td.dataset.col;
  if (accDeny(accFull())){ td.textContent = ""; return; }     // General assumptions: an App admin's
  let keys;
  try { keys = JSON.parse(td.dataset.keys); } catch (_){ return; }
  const n = num(text);
  if (n === undefined || n === null){
    td.textContent = "";
    showBanner("bad", `Edit rejected — '${text}' is not a number.`);
    return;
  }
  beginEditSession();
  const r = newRow(sheet, {...keys, [col]: n});
  delete r.__new;
  const probe = rebuild();
  const newErrors = probe.findings.filter(blocking);
  if (newErrors.length > (S.model.findings || []).filter(blocking).length){
    S.model.raw[sheet].splice(S.model.raw[sheet].indexOf(r), 1);
    td.textContent = "";
    showBanner("bad", `Edit rejected — ${newErrors[newErrors.length - 1].msg}`);
    return;
  }
  S.pending.push({at:new Date(), sheet, row:r.__row, col:"(new row)", from:null,
    to:`${Object.values(keys).filter(v => v !== null && v !== "").join(" · ")}: ${n.toFixed(2)}`});
  S.editedCells.add(`${sheet}|${r.__row}|${col}`);
  rebuild(true);
  renderKeepingTab();
}

/* -------------------------------------------- + Row and + Column on a matrix (R-82)

   The form each opens: the new line's key - from the plan's own lists, or typed - or the
   new column's period. Nothing is written by adding either: the line or column is drawn
   empty, every place in it ready, and the first figure typed makes the row that keeps it,
   through matrixCreate() like any other. The one exception is a new period put on the
   plan's period list, which is a change to the plan and is made as one - pending until
   Save, undone by Leave without change. */

/** The key a matrix line is drawn under - the same words wmatrix() joins. */
const mxKey = (id, r) => (id === "rfo" ? [r.project_type, r.role_name]
  : id === "rfc" ? [r.project_type, r.clinical_phase, scopeLabel(r), r.role_name]
  : [r.project_type, r.clinical_phase, scopeLabel(r)]).map(v => v ?? "").join(" · ");
const mxUniq = a => [...new Set(a.filter(v => v !== null && v !== undefined
  && String(v).trim() !== "").map(v => String(v).trim()))];
const mxList = name => ((S.model.lists || {})[name] || []).map(String);
/** The project types a matrix's lines are for: the trials, or the 'Others' kind. */
function mxTypes(kind){
  const M = S.model;
  return mxUniq([...mxList("project_type"), ...Object.values(M.projects).map(p => p.project_type),
                 ...M.raw.PeriodFTEStandard.map(r => r.project_type),
                 ...M.raw.RoleFactor.map(r => r.project_type)])
    .filter(t => (kind === "clinical") === CLINICAL_TYPES.has(t));
}
/** The periods a matrix's columns are drawn from, as the plan lists them for its kind. */
const mxPeriods = kind => periodOrder(S.model, kind === "clinical" ? "NewDrug CT" : "Others");
const mxColsShown = id => [...document.querySelectorAll(`#t-gen table[data-mx="${id}"] thead th`)]
  .slice(1).map(th => th.textContent.trim());
const mxSay = text => { const p = el("mxSay"); if (p){ p.textContent = text; p.classList.add("bad"); } };

function mxDialog(){
  let d = el("mxdlg");
  if (d) return d;
  d = document.createElement("dialog");
  d.id = "mxdlg";
  d.setAttribute("aria-labelledby", "mxTitle");
  d.innerHTML = `<div class="dlg-h"><strong id="mxTitle"></strong>
      <button class="btn" style="margin-left:auto" id="mxNo">Cancel</button>
      <button class="btn primary" id="mxYes">Add</button></div>
    <div class="dlg-b"><div class="mxform" id="mxForm"></div><p class="note" id="mxSay"></p></div>`;
  document.body.appendChild(d);
  d.querySelector("#mxNo").onclick = () => d.close();
  // Enter in a field is Add, as it is in the other forms.
  d.addEventListener("keydown", e => {
    if (e.key === "Enter" && e.target.matches("input, select")){ e.preventDefault(); el("mxYes").click(); }
  });
  return d;
}

function openMxAdd(id, what){
  const D = MX_DEF[id], M = S.model;
  if (!D || !M) return;
  if (accDeny(accFull())) return;                              // R-84
  const d = mxDialog(), clin = D.kind === "clinical";
  const opts = vals => vals.map(v => `<option value="${att(v)}">${esc(v)}</option>`).join("");
  let form;
  if (what === "row"){
    const phases = mxUniq([...mxList("clinical_phase"),
                           ...Object.values(M.projects).map(p => p.clinical_phase)]);
    const scopes = mxUniq([...mxList("work_scope_type"),
                           ...M.raw.PeriodFTEStandard.map(r => r.work_scope_type),
                           ...M.raw.RoleFactor.map(r => r.work_scope_type)]);
    const roles = mxUniq([...mxList(clin ? "role_clinical" : "role_others"),
                          ...M.raw.RoleFactor.filter(r => clin === CLINICAL_TYPES.has(r.project_type))
                            .map(r => r.role_name)]);
    /* The phase and the work scope are picked from their lists or typed (R-86), as the
       role is; the project type is chosen - a matrix holds the types of its kind, and which
       kind a type is, the application decides. */
    const pick = (id, vals, ph) => `<input id="${id}" list="${id}L" autocomplete="off" size="26" `
      + `placeholder="${ph}"><datalist id="${id}L">${vals.map(v => `<option value="${att(v)}">`).join("")}</datalist>`;
    form = `<label>Project type <select id="mxType">${opts(mxTypes(D.kind))}</select></label>`
      + (clin ? `<label>Clinical phase ${pick("mxPhase", phases, "pick or type a phase")}</label>`
              + `<label>Work scope ${pick("mxScope", scopes, "any scope — or pick or type one")}</label>` : "")
      + (id !== "pws" ? `<label>Role <input id="mxRole" list="mxRoles" autocomplete="off" size="26" `
              + `placeholder="pick or type a role"><datalist id="mxRoles">`
              + roles.map(r => `<option value="${att(r)}">`).join("") + `</datalist></label>` : "");
  } else {
    const shown = mxColsShown(id);
    const offer = mxUniq([...mxPeriods(D.kind), ...(clin ? CLINICAL_PERIODS : OTHER_PERIODS)])
      .filter(p => !shown.includes(p));
    form = `<label>Period <input id="mxCol" list="mxCols" autocomplete="off" size="30" `
      + `placeholder="pick or type a period"><datalist id="mxCols">`
      + offer.map(p => `<option value="${att(p)}">`).join("") + `</datalist></label>`
      + `<label class="mxlist" id="mxListL" hidden><input type="checkbox" id="mxList" checked> Also put it
          on the plan's period list for ${clin ? "clinical trials" : "'Others' projects"} (General
          assumptions), so a project can use the name without being told it is not one the plan
          knows (V-15).</label>`;
  }
  el("mxTitle").textContent = `${what === "row" ? "Add a row to" : "Add a column to"} ${D.title}`;
  el("mxForm").innerHTML = form;
  const say = el("mxSay");
  say.classList.remove("bad");
  say.textContent = what === "row"
    ? "The row is drawn empty; type a figure into any of its places to keep it."
    : "The column is drawn empty; type a figure into any of its places to keep it.";
  if (what === "col"){
    const inp = el("mxCol"), listL = el("mxListL");
    inp.addEventListener("input", () => {
      const v = inp.value.trim();
      listL.hidden = !v || mxPeriods(D.kind).includes(v);
    });
  }
  el("mxYes").onclick = () => (what === "row" ? mxAddRow : mxAddCol)(id);
  d.showModal();
  const first = el("mxForm").querySelector("select, input");
  if (first) first.focus();
}

/** Focus the first empty place a new row or column opened, so the figure can be typed. */
function mxFocus(id, test){
  const td = [...document.querySelectorAll(`#t-gen table[data-mx="${id}"] td[data-mknew]`)]
    .find(t => { try { return test(JSON.parse(t.dataset.keys)); } catch (_){ return false; } });
  if (td){ td.scrollIntoView({block:"nearest", inline:"nearest"}); td.focus(); }
}

function mxAddRow(id){
  const D = MX_DEF[id], M = S.model, clin = D.kind === "clinical";
  const v = x => { const e = el(x); return e ? String(e.value || "").trim() : ""; };
  const kr = {project_type: v("mxType") || null,
              clinical_phase: clin ? (v("mxPhase") || null) : null,
              work_scope_type: clin ? (v("mxScope") || null) : null};
  if (id !== "pws") kr.role_name = v("mxRole") || null;
  if (!kr.project_type) return mxSay("Choose a project type.");
  if (clin && !kr.clinical_phase) return mxSay("Pick or type a clinical phase.");
  // In the list's own spelling where the list has it, whatever the case (R-86).
  const canon = (v, name) => { if (!v) return v;
    const hit = mxList(name).find(x => x.trim().toLowerCase() === v.toLowerCase());
    return hit !== undefined ? hit.trim() : v; };
  kr.clinical_phase = canon(kr.clinical_phase, "clinical_phase");
  kr.work_scope_type = canon(kr.work_scope_type, "work_scope_type");
  if (kr.role_name) kr.role_name = canon(kr.role_name, clin ? "role_clinical" : "role_others");
  if (id !== "pws" && !kr.role_name) return mxSay("Pick or type a role.");
  const k = mxKey(id, kr);
  const rows = id === "pws" ? M.raw.PeriodFTEStandard
    : M.raw.RoleFactor.filter(r => clin === CLINICAL_TYPES.has(r.project_type));
  const mx = (S.genView.mx[id] ||= {rows: [], cols: []});
  if (rows.some(r => mxKey(id, r) === k) || mx.rows.some(r => mxKey(id, r) === k))
    return mxSay("That row is already in the matrix — type into its places there.");
  mx.rows.push(kr);
  el("mxdlg").close();
  keepScroll(() => renderTab("t-gen"));
  mxFocus(id, keys => mxKey(id, keys) === k);
  showBanner("", `A row for ${k} is in the matrix. Type a figure into any of its places to keep it — `
    + `a row with no figure is not part of the plan.`);
}

function mxAddCol(id){
  const D = MX_DEF[id], M = S.model, clin = D.kind === "clinical";
  const name = String((el("mxCol") || {}).value || "").trim();
  if (!name) return mxSay("Pick or type a period.");
  if (mxColsShown(id).includes(name)) return mxSay("That period is already a column of this matrix.");
  const listName = clin ? "period_name_clinical" : "period_name_others";
  const onList = mxPeriods(D.kind).includes(name);
  const addToList = !onList && el("mxList") && el("mxList").checked;
  (S.genView.mx[id] ||= {rows: [], cols: []}).cols.push(name);
  // A list the plan does not carry yet is started from the built-in periods (addListValue).
  if (addToList) addListValue(listName, name);
  el("mxdlg").close();
  if (addToList) renderKeepingTab(); else keepScroll(() => renderTab("t-gen"));
  mxFocus(id, keys => keys.period_name === name);
  showBanner("", `${name} is a column of ${D.title}`
    + (addToList ? `, and on the plan's period list — that is a change waiting to be saved` : "")
    + `. Type a figure into any of its places to keep the column.`);
}

function flashBad(tdEl, msg){
  const prev = tdEl.dataset.orig ?? "";
  tdEl.textContent = prev;
  showBanner("bad", `Edit rejected — ${msg}`);
}

/** True when the parser would discard this row: every mapped column empty. */
function isBlankRow(sheet, r){
  return (S.headers[sheet] || []).every(h => {
    const v = r[h];
    return v === null || v === undefined || String(v).trim() === "";
  });
}

/** Rebuild model+calc from the current raw rows. `commit` writes it back to state.
 *
 *  Two things make this more than a re-parse.
 *
 *  The parser SKIPS blank rows - right for an imported file, where a blank line is not a
 *  record, and wrong for a row the user just created and has not filled in yet. Such a
 *  row is held out of the parse and put back at its own position afterwards, so an edit
 *  or a delete elsewhere cannot destroy it.
 *
 *  The parser also NUMBERS rows by position (__row = spreadsheet line). Deleting a row
 *  shifts every row below it, so re-parsing would hand those rows new identities while
 *  S.pending, S.editedCells and the rendered cells still name the old ones. Identity is
 *  therefore restored from the rows that were fed in, position by position - which is
 *  exact, because exactly the non-held rows were emitted, in order. */
function rebuild(commit){
  const kept = {}, held = {}, sheets = {};
  for (const s of REQUIRED_SHEETS){
    const rows = S.model.raw[s] || [];
    kept[s] = []; held[s] = [];
    rows.forEach((r, i) => {
      if (r.__new || isBlankRow(s, r)) held[s].push([i, r]); else kept[s].push(r);
    });
    sheets[s] = rawToRows(s, kept[s]);
  }
  const m = buildModel(sheets);
  for (const s of REQUIRED_SHEETS){
    m.raw[s].forEach((r, i) => { if (kept[s][i]) r.__row = kept[s][i].__row; });
    for (const [i, r] of held[s]) m.raw[s].splice(i, 0, r);
  }
  if (commit){ S.model = m; S.calc = calculate(m); }
  return m;
}

/** Model rows -> the row-array shape readWorkbook produces, so rebuild and export share
 *  one path. Export passes nothing and gets every row; rebuild passes the rows it wants
 *  the parser to see. */
function rawToRows(sheet, rows){
  const hdr = S.headers[sheet] || [];
  const out = [hdr.slice()];
  for (const r of (rows || S.model.raw[sheet])) out.push(hdr.map(h => r[h] ?? null));
  return out;
}

/** V-17: a row that is still referenced cannot be deleted, and a delete NEVER cascades.
 *  Losing fourteen assignments to one keystroke is unrecoverable in a way that a
 *  cascaded rename is not - which is why editing an identifier cascades and this does
 *  the opposite. The deletion itself is provisional like any other change. */
function deleteRow(sheet, rowNum){
  const M = S.model;
  const rows = M.raw[sheet];
  const i = rows.findIndex(r => r.__row === rowNum);
  if (i < 0) return;
  const r = rows[i];
  const key = KEY_COL[sheet], val = r[key];
  if (accDeny(mayEditRow(sheet, r))) return;          // R-84
  /* R-84: removing a person who is a user is an App admin's - it removes a user. */
  if (sheet === "Person" && !accFull() && (userKey(r.user_id) || appRoleOf(r))){
    showBanner("bad", `${val} is a user of the application; only an App admin removes a user.`);
    return;
  }

  if (OWNER[key] === sheet && val && REFS[key]){
    const by = {};
    for (const [s2, c2] of REFS[key]){
      if (GRANT_SHEETS.has(s2)) continue;             // access goes with what it is to (R-84)
      const n = M.raw[s2].filter(x => x[c2] === val).length;
      if (n) by[s2] = n;
    }
    const total = Object.values(by).reduce((a, b) => a + b, 0);
    if (total){
      showBanner("bad", `${val} cannot be deleted — ${total} row(s) still refer to it: `
        + `${Object.entries(by).map(([s2, n]) => `${n} in ${s2}`).join(", ")}. `
        + `Delete or re-point those first. A delete is never cascaded, because losing them to `
        + `one keystroke could not be undone.`
        // R-83: taking somebody off a project is always possible - in one place, named first.
        + (sheet === "Assignment" && r.project_id
          ? ` To take this person off ${r.project_id} with those rows, use Change team on the `
            + `project: Remove names them and Remove with them takes them off together.` : ""));
      return;
    }
  }

  beginEditSession();
  rows.splice(i, 1);
  for (const k of [...S.editedCells]) if (k.startsWith(`${sheet}|${rowNum}|`)) S.editedCells.delete(k);
  S.pending.push({at:new Date(), sheet, row:rowNum, col:"(deleted row)",
                  from:val ?? "(blank row)", to:null});
  // The access granted to a deleted project or person goes with it, in the same change (R-84).
  if (OWNER[key] === sheet && val && REFS[key])
    for (const [s2, c2] of REFS[key]){
      if (!GRANT_SHEETS.has(s2)) continue;
      const g = M.raw[s2];
      for (let j = g.length - 1; j >= 0; j--){
        if (g[j][c2] !== val) continue;
        S.pending.push({at:new Date(), sheet:s2, row:g[j].__row, col:"(deleted row)",
                        from:g[j].project_id ?? val, to:null});
        g.splice(j, 1);
      }
    }
  rebuild(true);
  renderKeepingTab();
  showBanner("", `Deleted ${val ? `${val} from ${sheet}` : `a blank row from ${sheet}`}. `
    + `This is provisional — 'Leave without change' puts it back.`);
}


/* ---------------------------------------------- the project figure overriding a person

   Called after a MonthlyEstimate figure is committed. Reads the CALCULATION rather than
   re-deriving anything: shareOut/applyManual already worked out what this person is
   actually given and left `stated_assignment_fte` on the line where the two differ, so
   this cannot disagree with the figures on screen. */
function overriddenLine(row){
  if (!row || row.scope !== "assignment" || !row.ref_id || !row.month) return null;
  return ((S.calc && S.calc.lines) || []).find(L =>
    L.assignment_id === row.ref_id && isoMonth(L.month) === String(row.month)
    && L.overridden_by_project) || null;
}

/* `rowNum`, not the row object. rebuild() runs before this is called and buildModel()
   makes FRESH row objects, so a reference captured in applyEdit is orphaned the moment
   the model is rebuilt: writing to it changes nothing and the undo silently does nothing.
   Found by testing the undo rather than by reading the code. */
function warnIfOverridden(rowNum, tdEl, before){
  const row = (S.model.raw.MonthlyEstimate || []).find(r => r.__row === rowNum);
  const L = overriddenLine(row);
  if (!L) return;
  const stated = num(row.fte) ?? 0, applied = L.fte;
  const total = L.manual_project_total;
  const pid = L.project_id, pname = (S.model.projects[pid] || {}).project_name || pid;
  const over = stated > total + 0.005;
  // Marked as well as said. The dialog is dismissed and forgotten; the cell keeps the
  // mark until the numbers agree, and the panel's own note says the same thing.
  tdEl.classList.add("clash");
  askEstimation(
    over ? "That is more than the project's whole month"
         : "The project's figure will override this",
    `<p class="cap">${esc(assignmentLabel(row.ref_id))} — ${esc(monthLabel(row.month))}</p>
     <p><strong>You typed ${stated.toFixed(2)}. This person will be given
       ${applied.toFixed(2)}.</strong></p>
     <p>${esc(pname)} has a MANUAL figure of <strong>${total.toFixed(2)}</strong> for this
       month. A project's month is the whole month, and the people on it are scaled so
       they still add up to it${over
         ? ` — and ${stated.toFixed(2)} is more than the whole month on its own`
         : ""}. So the project's figure wins and this one is scaled to fit.</p>
     <p class="note">Nothing is wrong with either number on its own, which is why this
       asks rather than refuses. To make this figure the one that is used, change
       <strong>${esc(pname)}</strong>'s figure for ${esc(monthLabel(row.month))} to one
       that leaves room for it, or take this assignment off manual and let it take its
       share. Kept either way, <strong>V-33</strong> reports it in the findings and in
       the change log.</p>`,
    "Keep what I typed",
    () => { /* kept: V-33 and the mark carry it from here */ },
    () => {                                   // put it back
      tdEl.classList.remove("clash");
      const live = (S.model.raw.MonthlyEstimate || []).find(r => r.__row === rowNum);
      if (live) live.fte = before;
      const i = S.pending.findIndex(p2 => p2.sheet === "MonthlyEstimate"
        && p2.row === rowNum && p2.col === "fte");
      if (i >= 0) S.pending.splice(i, 1);
      S.editedCells.delete(`MonthlyEstimate|${rowNum}|fte`);
      rebuild(true);
      renderKeepingTab();
    },
    "Put it back");
}
