/* ============================================================ 14. wiring */

/* Re-rendering a panel replaces its DOM, and a fresh element starts at the top left.
   On a dashboard that is invisible. During data entry it is the difference between a
   usable table and an unusable one: commit one cell in a table twenty-two columns wide
   and every scroll box snaps back to the first row and the first column, so the next
   cell you meant to fill is off screen again. Every cell costs a re-scroll.

   Nothing but the user should move a scroll position, so it is captured and put back
   around every re-render. Changing tab still goes to the top, because that is the user
   moving somewhere else rather than the page moving underneath them.

   The key has to survive the DOM being rebuilt. A data table names itself by its sheet;
   everything else - the charts - is keyed by where it sits among the other keyless boxes
   in its own pane, which is stable for as long as the panels are. */
function scrollBoxes(){
  const out = new Map(), seen = {};
  for (const box of document.querySelectorAll(".scrollx")){
    const t = box.querySelector("table.data-t[data-sheet]");
    let key;
    if (t) key = "t:" + t.dataset.sheet;
    else {
      const id = (box.closest("section.tab") || {}).id || "doc";
      seen[id] = (seen[id] || 0) + 1;
      key = id + ":" + seen[id];
    }
    out.set(key, box);
  }
  return out;
}
function keepScroll(fn){
  const was = new Map();
  for (const [k, box] of scrollBoxes())
    if (box.scrollLeft || box.scrollTop) was.set(k, [box.scrollLeft, box.scrollTop]);
  const y = window.scrollY;
  fn();
  cueScrollers();
  for (const [k, box] of scrollBoxes()){
    const p = was.get(k);
    if (p){ box.scrollLeft = p[0]; box.scrollTop = p[1]; }
  }
  // The page itself moves too, because a re-render can change the height of the banner
  // above everything else. Clamped by the browser if the page got shorter.
  if (y && window.scrollY !== y) window.scrollTo({top:y});
}

/** Wrap every scroll region in its edge-cue element, and keep the cue current.
 *
 *  Done here rather than in each of the fifteen places that emit a `.scrollx`, because a
 *  render replaces the DOM wholesale and the wrapper would have to be re-emitted every
 *  time anyway. The listener is attached once per box and the box is re-created on each
 *  render, so there is nothing to remove. */
function cueScrollers(){
  for (const box of document.querySelectorAll(".scrollx")){
    let wrap = box.parentElement;
    if (!wrap || !wrap.classList.contains("cue")){
      wrap = document.createElement("div");
      wrap.className = "cue";
      box.parentNode.insertBefore(wrap, box);
      wrap.appendChild(box);
      wrap.appendChild(makeBar(box, "h"));
      wrap.appendChild(makeBar(box, "v"));
      box.addEventListener("scroll", () => paintCue(box), {passive:true});
    }
    paintCue(box);
  }
}

/* ---------------------------------------------------------------- scroll bars
   Drawn by the application, not by the browser.

   Every one of these regions is deliberately bounded on both axes, and a bounded
   region is only honest if the reader can SEE that there is more and reach it. The
   browser was asked to do that twice and did not: `scrollbar-width:thin` produced an
   overlay bar that occupies no layout space and fades out when idle, and dropping it
   so that ::-webkit-scrollbar would apply did not help either - on a build that uses
   overlay scrollbars the rule is ignored outright, and the bar measures zero however
   it is styled. Measured here: a plain div with overflow:scroll and an explicit
   ::-webkit-scrollbar height of 14px still reports offsetHeight - clientHeight === 0.

   So the region keeps its native scrolling - wheel, trackpad, keyboard, shift-wheel -
   the native bar is hidden, and this draws one that is always there while there is
   anywhere to go. One appearance on every machine, and nothing to detect.

   The bar is a child of the .cue wrapper rather than of the scrolling box, so it does
   not scroll away with the content it describes. */
function makeBar(box, axis){
  const bar = document.createElement("div");
  bar.className = "sbar " + axis;
  const thumb = document.createElement("div");
  thumb.className = "thumb";
  bar.appendChild(thumb);
  const horiz = axis === "h";
  const pos = e => horiz ? e.clientX : e.clientY;
  const span = () => horiz ? [box.scrollWidth, box.clientWidth] : [box.scrollHeight, box.clientHeight];
  const at = () => horiz ? box.scrollLeft : box.scrollTop;
  const to = v => { if (horiz) box.scrollLeft = v; else box.scrollTop = v; };

  let from = null, was = 0;
  const move = e => {
    if (from === null) return;
    const [sw, cw] = span();
    const track = (horiz ? bar.clientWidth : bar.clientHeight) - 4;
    const room = Math.max(1, track - thumbSize(sw, cw, track));
    to(was + (pos(e) - from) * (sw - cw) / room);
    e.preventDefault();
  };
  const up = () => {
    from = null;
    bar.classList.remove("dragging");
    window.removeEventListener("pointermove", move);
    window.removeEventListener("pointerup", up);
  };
  thumb.addEventListener("pointerdown", e => {
    from = pos(e); was = at();
    bar.classList.add("dragging");
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", up);
    e.preventDefault(); e.stopPropagation();
  });
  // Clicking the track pages, the way a scrollbar has always done - and it is the
  // half of a scrollbar people reach for when the thumb is small.
  bar.addEventListener("pointerdown", e => {
    if (e.target === thumb) return;
    const r = bar.getBoundingClientRect();
    const [, cw] = span();
    const ahead = (horiz ? e.clientX - r.left : e.clientY - r.top)
                > (horiz ? thumb.offsetLeft + thumb.offsetWidth / 2
                         : thumb.offsetTop + thumb.offsetHeight / 2);
    to(at() + (ahead ? cw : -cw));
    e.preventDefault();
  });
  return bar;
}
function thumbSize(full, view, track){
  return Math.max(28, Math.round(track * view / Math.max(1, full)));
}

function paintCue(box){
  const w = box.parentElement;
  if (!w || !w.classList.contains("cue")) return;

  /* THE TWO BARS DECIDE EACH OTHER, so the flags are settled before anything is drawn.
     A visible bar costs the region 15px of its own space - .cue.hbar and .cue.vbar pad
     the scroller to make room - so turning the VERTICAL bar on can be the very thing
     that pushes the content past the right edge. Measured once, before either was on,
     that region reads as fitting, and you get the failure REQ-DSH-13 exists to prevent:
     a table that scrolls sideways with nothing on screen to say so.

     Found by testing rather than by reading, on an eleven-column table that fitted its
     panel by TWO PIXELS until its own vertical bar appeared - a gap narrow enough that
     no layout before this one had landed in it.

     It settles in at most two changes and cannot oscillate: the padding is fixed, and
     adding it can only create overflow, never remove it, so a bar that has come on
     never goes off again. The loop stops as soon as a pass changes nothing. */
  let hOn = false, vOn = false;
  for (let pass = 0; pass < 3; pass++){
    // A region that is hidden, or not laid out yet, measures zero on both axes - which
    // is not the same statement as "everything fits", so no bar is drawn either way.
    const live = box.clientWidth > 0 && box.clientHeight > 0;
    hOn = live && box.scrollWidth - box.clientWidth > 1;
    vOn = live && box.scrollHeight - box.clientHeight > 1;
    const settled = w.classList.contains("hbar") === hOn
                 && w.classList.contains("vbar") === vOn;
    w.classList.toggle("hbar", hOn);
    w.classList.toggle("vbar", vOn);
    if (settled) break;           // reading clientWidth above flushes the last toggle
  }

  const x = box.scrollWidth - box.clientWidth, y = box.scrollHeight - box.clientHeight;
  w.classList.toggle("l", box.scrollLeft > 1);
  w.classList.toggle("r", x - box.scrollLeft > 1);
  w.classList.toggle("u", box.scrollTop > 1);
  w.classList.toggle("d", y - box.scrollTop > 1);

  for (const bar of w.children){
    if (!bar.classList || !bar.classList.contains("sbar")) continue;
    const horiz = bar.classList.contains("h");
    bar.classList.toggle("on", horiz ? hOn : vOn);
    if (!(horiz ? hOn : vOn)) continue;
    const full = horiz ? box.scrollWidth : box.scrollHeight;
    const view = horiz ? box.clientWidth : box.clientHeight;
    const track = (horiz ? bar.clientWidth : bar.clientHeight) - 4;
    const size = thumbSize(full, view, track);
    const room = Math.max(1, track - size);
    const off = 2 + room * (horiz ? box.scrollLeft : box.scrollTop) / Math.max(1, full - view);
    const t = bar.firstChild;
    if (horiz){ t.style.width = size + "px"; t.style.left = off + "px"; }
    else      { t.style.height = size + "px"; t.style.top  = off + "px"; }
  }
}

function renderKeepingTab(){
  keepScroll(() => { renderAll(); showTab(S.tab); });
  /* An open gap dialog is redrawn with everything else. Its whole purpose is to let a
     figure be changed from inside it, and a dialog still showing the gap you had just
     closed would read as an edit that did nothing. Safe after the edit rather than
     during it: applyEdit runs on focusout, so the cell being typed into has already
     been left by the time this fires. */
  gapRefresh();
  teamRefresh();                    // and the project team (R-66), for the same reason
  cardRefresh();                    // and a project's or person's card (R-67)
}
function showTab(id){
  S.tab = id;
  // Draw it if it is behind the model. renderAll() only draws the pane that was on
  // screen, so this is where the other three catch up - and they catch up as they are
  // revealed, which is also when their charts can measure themselves properly.
  if (S.stale.has(id)) renderTab(id);
  for (const b of document.querySelectorAll("nav button"))
    b.setAttribute("aria-selected", String(b.dataset.tab === id));
  for (const s of document.querySelectorAll("section.tab")) s.hidden = (s.id !== id);
  /* A section that had the whole screen belongs to the tab it was on, and a hidden pane
     draws nothing - so a full screen left open across a tab change would be a panel
     nobody can see with the page still parked behind it. applyZoom() drops a state whose
     panel is no longer on screen, which is this case and every other one. Before the
     scroll cues below, so they measure the geometry they end up with. */
  applyZoom();
  /* cueScrollers, not paintCue: a hidden pane measures zero, so its bars were sized
     against nothing and have to be redone now it is on screen - and a render that did
     not go through keepScroll leaves fresh .scrollx elements with no wrapper at all, so
     there would be no bar to redo. Wrapping is idempotent and skips what is already
     wrapped, which makes this the cheap way to be certain rather than a second path
     that has to be kept in step with the first. */
  cueScrollers();
}

const FILTER_KEY = {fType:"type", fPhase:"phase", fOut:"out", fStatus:"status", fProj:"proj",
                    fPers:"pers", fRole:"role", fDept:"dept"};

/* PROJECTS AND PEOPLE ARE LISTED BY NAME (R-56). The value behind each tick is still
   the identifier - that is what the filter matches on and what the export's ReadMe
   names - but nobody looks for "PRJ-037"; they look for the study. So the label is the
   name, sorted by name, with the identifier only where the name alone would not say
   which row it is: blank, or shared with another row. A list long enough to scroll gets
   a search box, which matches the identifier as well as the name. */
const MS_SEARCH_FROM = 9;

function fillFilters(){
  const M = S.model;
  const set = (id, vals, labelOf) => {
    const d = el(id), keep = S.f[FILTER_KEY[id]];
    // A value that has gone from the file cannot stay selected, or the page would be
    // filtered by something the reader can no longer see or clear.
    for (const v of [...keep]) if (!vals.includes(v)) keep.delete(v);
    let items = vals.map(v => ({v, name: labelOf ? String(labelOf(v) ?? "").trim() : v}));
    if (labelOf){
      const seen = {};
      for (const it of items) seen[it.name] = (seen[it.name] || 0) + 1;
      for (const it of items)
        it.label = !it.name ? it.v : seen[it.name] > 1 ? `${it.name} (${it.v})` : it.name;
      items.sort((a, b) => a.label.localeCompare(b.label, undefined, {numeric:true,
                                                                      sensitivity:"base"}));
    } else for (const it of items) it.label = it.v;
    d.querySelector(".msp").innerHTML =
      `<button class="btn tiny msclear" data-msclear="${att(id)}">Clear</button>`
      + (items.length >= MS_SEARCH_FROM
          ? `<input type="search" class="msq" placeholder="Search ${items.length}…"
              aria-label="Search the list">` : "")
      + items.map(it => `<label data-find="${att((it.label + " " + it.v).toLowerCase())}"`
          + `${labelOf ? ` title="${att(it.v)}"` : ""}><input type="checkbox" value="${att(it.v)}"`
          + ` data-label="${att(it.label)}"`
          + `${keep.has(it.v) ? " checked" : ""}>${esc(it.label)}</label>`).join("");
    msSummary(d);
  };
  set("fType", [...new Set(Object.values(M.projects).map(p => p.project_type))].filter(Boolean));
  set("fPhase", [...new Set(Object.values(M.projects).map(p => p.clinical_phase))].filter(Boolean));
  set("fOut", [...new Set(Object.values(M.projects).map(p => p.work_scope_type))].filter(Boolean));
  /* Status in the order a project lives through it - the file's own list (Planned,
     Active, On hold, Completed) - rather than alphabetically, then any other value the
     file carries, then the projects with none (R-68). */
  const have = new Set(Object.values(M.projects).map(statusOf));
  const life = (M.lists.project_status || []).map(v => String(v).trim()).filter(v => have.has(v));
  set("fStatus", [...new Set([...life, ...[...have].filter(v => v !== NO_STATUS).sort(),
                              ...(have.has(NO_STATUS) ? [NO_STATUS] : [])])]);
  // R-84: only the projects and people this user may see are offered.
  set("fProj", Object.keys(M.projects).filter(pid => seeProject(pid)).sort(),
      pid => M.projects[pid].project_name);
  set("fPers", Object.keys(M.people).filter(sid => seePerson(sid)).sort(),
      sid => M.people[sid].person_name);
  set("fRole", [...new Set(M.assignments.map(a => a.role_name))].filter(Boolean).sort());
  set("fDept", [...new Set(Object.values(M.people).map(p => p.department))].filter(Boolean).sort());
}

/** What the closed control says: All, the single value, or how many were chosen. */
function msSummary(d){
  const on = [...d.querySelectorAll("input:checked")].map(i => i.dataset.label || i.value);
  const sum = d.querySelector("summary");
  sum.textContent = on.length === 0 ? "All"
                  : on.length === 1 ? on[0]
                  : `${on.length} selected`;
  sum.title = on.length > 1 ? on.join(", ") : "";
  sum.classList.toggle("on", on.length > 0);
}
function readFilters(){
  for (const [id, key] of Object.entries(FILTER_KEY))
    S.f[key] = new Set([...el(id).querySelectorAll("input:checked")].map(i => i.value));
  const pk = s => { const m = String(s).match(/^(\d{4})-(\d{2})$/); return m ? (+m[1])*12 + (+m[2]-1) : null; };
  const a = pk(el("fFrom").value), b = pk(el("fTo").value);
  if (a !== null) S.from = a;
  if (b !== null) S.to = b;
  if (S.to < S.from) S.to = S.from;
  if (S.to - S.from > 120) S.to = S.from + 120;         // a table 10 years wide helps nobody
  writeHorizon();
}
function writeHorizon(){
  const s = k => `${Math.floor(k/12)}-${String(k%12+1).padStart(2,"0")}`;
  el("fFrom").value = s(S.from); el("fTo").value = s(S.to);
}
/** Pull the horizon in to the months the CURRENT filters actually reach.
 *
 *  Narrow to one project type and the window is still the one the whole portfolio needed,
 *  so a two-year span goes mostly empty and the reader is looking at a chart of nothing
 *  with no way to tell whether that is the answer or the view. The From and To boxes stay
 *  editable and are left alone when the user is the one changing them - this runs only
 *  when a filter DROPDOWN moves.
 *
 *  A filter that matches nothing leaves the window where it was: jumping to an arbitrary
 *  span would hide the fact that the filter is the reason nothing is on screen.
 */
function fitHorizon(){
  const C = S.calc;
  if (!C) return false;
  let lo = Infinity, hi = -Infinity;
  /* The months the work the filters keep reaches (R-82) - the same test every figure on the
     page makes, so the window fits what will be drawn in it. It used to add each person's
     whole load, which reached into months where nothing the filters keep is drawn. */
  for (const L of (C.lines || [])){
    if (!(L.fte > 1e-9) || !cellKept(L.project_id, L.person_id, L.role_name)) continue;
    if (L.month < lo) lo = L.month;
    if (L.month > hi) hi = L.month;
  }
  if (!isFinite(lo) || !isFinite(hi)) return false;
  if (hi - lo > 120) hi = lo + 120;            // a table ten years wide helps nobody
  S.from = lo; S.to = hi;
  writeHorizon();
  return true;
}

/* THE WINDOW THE PAGE OPENS ON (R-84): a year back and two years on, around the current
   month - Dec 2025 to Dec 2028 when it is December 2026 - whatever the plan holds, so
   what has just happened is on screen beside what is coming: twelve months before, and
   default_horizon_months (Configuration, 24) after this one. Until R-84 it began at this
   month and ran 24 months, cut to the last month the plan draws, or began at the plan's
   first month where the plan missed today. */
function defaultHorizon(){
  const M = S.model;
  const now = new Date();
  const today = monthKey(now.getUTCFullYear(), now.getUTCMonth());
  const before = Math.max(0, M.HORIZON_BEFORE ?? 12), after = Math.max(0, M.HORIZON ?? 24);
  S.from = today - before;
  S.to = today + after;
  if (S.to - S.from > 120) S.to = S.from + 120;         // a table ten years wide helps nobody
  writeHorizon();
}

/** Take a parsed set of sheets as the workbook now on screen.
 *
 *  Shared by every way in - an .xlsx, a .prap.json, and a plan started blank - so a
 *  blank start is not a lesser mode with its own rules. It opens exactly the tabs an
 *  upload opens, validates by the same rules and exports through the same path; the
 *  only difference is what is in the sheets when it begins.
 */
function adopt(sheets, name, opts){
  opts = opts || {};
  // The headers are read under CURRENT sheet names, so S.headers is keyed the way the
  // model is. Only a local view is renamed, though: buildModel() is handed the sheets as
  // the file actually named them, because it is the one that reports the rename to the
  // reader, and it cannot report what it is never shown.
  const named = renameSheets(sheets, null);
  S.headers = {};
  for (const s of REQUIRED_SHEETS){
    /* Taken from the FILE, so the application writes back a workbook shaped like the one
       it read - except for a column the schema has RETIRED, which has to be filtered out
       here or it comes back from the dead. The row objects no longer carry it (the parser
       drops it), so leaving it in the header would write the column out again with
       nothing in it, in a file stamped with the current schema version: a workbook
       claiming to be v12 and carrying a v11 column, emptied. Found by testing the save
       path of an old file rather than the load path, which is where it looked fine. */
    const retired = RETIRED_COLS[s] || {};
    S.headers[s] = ((named[s] || [])[0] || []).map(h => txt(h))
      .filter(h => h && !retired[h]);
    /* A sheet the file does not have at all - one a later schema added (LATER_SHEETS) -
       takes the schema's own columns. Left empty, a row added to it had nowhere to go and
       the export wrote the sheet with no heading row, so the next import read nothing. */
    if (!S.headers[s].length) S.headers[s] = SHEET_HEADERS[s].slice();
    /* A COLUMN a later schema added to a sheet the file DOES have is supplied too, in its
       schema place (R-71: PeriodRule.same_as_type, schema 18). The rows of an older file
       simply have nothing in it, which is what such a file means - but a value put there
       on screen has to have a column to be written to, or Save and Export drop it without
       a word: the edit is made, the screen shows it, and the file comes back without it. */
    const hdr = S.headers[s];
    SHEET_HEADERS[s].forEach((h, i) => {
      if (hdr.includes(h)) return;
      let at = 0;
      for (let j = i - 1; j >= 0; j--){
        const k = hdr.indexOf(SHEET_HEADERS[s][j]);
        if (k >= 0){ at = k + 1; break; }
      }
      hdr.splice(at, 0, h);
    });
  }
  // What is in force NOW, captured before the model is replaced. Every import path -
  // the web file picker, the Python shell's open, a version restore, the difference
  // report's apply - funnels through here, so this is the one place the question can
  // be asked once and be asked of all of them.
  // Any previous model counts, including one started blank: a blank start seeds the
  // delivered settings, which is a legitimate baseline to be told you are leaving. What
  // it must NOT do is skip the case where somebody started blank, entered a whole plan,
  // and then imported over it - which is exactly when this matters most.
  const wasCfg = S.model ? {...S.model.config} : null;
  const M = buildModel(sheets);
  if (M.fatal){
    showBanner("bad", "The workbook could not be loaded.", M.findings);
    renderReport(M.findings); el("report").showModal();
    return false;
  }
  S.cfgChanges = wasCfg ? configChanges(wasCfg, M.config) : [];
  S.model = M; S.calc = calculate(M);
  S.fileName = name; S.loadedAt = new Date(); S.blank = !!opts.blank;
  S.pending = []; S.saved = 0; S.snapshot = null; S.baseFindings = M.findings.slice();
  S.editedCells.clear(); S.expanded.clear();
  /* Column filters belong to the plan that was on screen, not to the application. Left
     standing across a load they would hide rows of the NEW file for a reason chosen
     against the old one - the worst kind of missing data, because nothing on screen
     connects the two. */
  S.colf = {};
  S.genView.mx = {};                // rows and columns added to a matrix, still empty (R-82)
  /* The Data issues tab's narrowing and its accepted issues go with the plan they were
     chosen against, for the same reason (R-69). How it is grouped and sorted is the
     reader's, and stays. */
  Object.assign(S.issueView, {lv:new Set(), cat:new Set(), q:"", open:null, done:""});
  S.issueAck.clear(); S.issueAckV++;
  S.selProj = null; S.selPers = null; S.selAsg = null; S.newKeys = new Set();
  /* And a section left full screen is put back, for the reason the banner exists: a load
     reports what it found, and the one thing that must not happen is for that report to
     appear behind a panel covering the window. A new plan is read whole before it is read
     one section at a time. */
  S.zoom = null;
  /* WHO MAY SEE AND DO WHAT (R-84), from the plan as it was saved - before anything is
     drawn or offered, because the filters themselves list only what this user may see. */
  refreshAccess();
  const locked = !!S.acc.locked;
  defaultHorizon();
  fillFilters();
  el("empty").hidden = true; el("tabs").hidden = locked; el("filterbar").hidden = locked;
  el("editbar").hidden = locked;
  // <summary> has no disabled state, so the menu is enabled by taking the marker off.
  // The whole plan leaves only with an App admin, while access is controlled (R-84).
  el("expMenu").classList.toggle("off", !accFull());
  el("exportBtn").setAttribute("aria-disabled", String(!accFull()));
  const tz = -new Date().getTimezoneOffset() / 60;
  const tzName = (Intl.DateTimeFormat().resolvedOptions().timeZone || "").split("/").pop() || "local";
  const stamp = S.loadedAt.toISOString().slice(0,16).replace("T"," ");
  el("fileline").innerHTML = `${esc(name)} · ${opts.blank ? "started" : "loaded"} ${stamp} `
    + `<span class="tz">(GMT${tz>=0?"+":""}${tz}, ${esc(tzName)})</span>`;
  const errs = M.findings.filter(f => f.sev === "error").length;
  const n = S.cfgChanges.length;
  if (locked){                                // nothing of the plan, not even its findings
    showBanner("bad", "This plan's access is controlled, and it is not open to you — see below.");
    renderAll(); showAccessState();
    return true;
  }
  showBanner(errs ? "bad" : (n ? "warn" : ""),
             (opts.banner || (errs ? "Loaded with problems." : "Loaded cleanly."))
             + (n ? ` This file's settings are not the ones that were in force: `
                    + `${n} changed.` : ""),
             M.findings);
  renderAll(); showTab(opts.tab || S.tab);
  cueScrollers();
  return true;
}

