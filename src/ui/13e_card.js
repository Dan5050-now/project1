/* ============================================ one project or one person, on one card (R-67)

   The two source-data tabs are built for ENTERING a plan: a wide table of every field,
   and under it the panels of whichever row is selected. Reading one project there means
   scrolling a twenty-five column row sideways and then down through half a dozen panels,
   and reading one person the same. The request from the field was the other way round -
   click a name and see everything about that one, top to bottom, on one page.

   So a name in the Projects and People tables is a link, and it opens this card: one
   scrolling column holding what the tab spreads out - the figures that matter first, the
   two charts, the team or the assignments, the milestones and periods, the open issues,
   and every field of the record. The way across - a person on a project's card opens
   that person's card, a project on a person's opens the project's, and Back returns -
   and the way back to the tab, with the row selected.

   AND SINCE R-69 IT IS WHERE THE RECORD IS CHANGED, too. It was read-only, on the
   reasoning that a second editing surface is a second set of rules to keep in step; the
   answer from the field was that a page you can read but not correct sends you away to
   do the one thing you came for. So every value on it is the SAME editable cell the
   tables use - the same attributes, so the same value list, calendar, validation, change
   log and Save - and there is no second set of rules because there is no second editor.

   THE NAME IS STILL EDITABLE. A link cannot also be the place a caret goes, so renaming
   moved to the pencil beside it (or F2 on the link). The pencil turns the cell back into
   the ordinary editable cell, with the value list and the same commit as any other, and
   the link comes back when the cell is left. */

let CARD = null;                  // {kind, id, back:[[kind, id], ...]} while it is open

const CARD_OF = {
  project: {sheet:"Project", tab:"t-proj", key:"project_id", name:"project_name"},
  person:  {sheet:"Person",  tab:"t-pers", key:"person_id",  name:"person_name"},
};
/** The column of each sheet whose cell opens a card. */
const CARD_NAME_COL = {Project:"project_name", Person:"person_name"};
const cardKind = sheet => sheet === "Project" ? "project" : sheet === "Person" ? "person" : null;

function cardRecord(kind, id){
  const M = S.model;
  if (!M || !CARD_OF[kind]) return null;
  // R-84: a project or person this user may not see has no card for them.
  if (kind === "project" ? !seeProject(id) : !seePerson(id)) return null;
  return (kind === "project" ? M.projects : M.people)[id] || null;
}

/** Two letters for the round badge: the initials of the first two words that start with
 *  a letter - "DER-139 Phase 3" is DP, not D1 - or the first two letters of a one-word
 *  name, which is also what a Korean name written without a space gives. */
function monogram(s){
  const w = String(s || "").trim().split(/[\s\-_/.]+/).filter(x => /^\p{L}/u.test(x));
  if (!w.length) return "#";
  return (w.length > 1 ? w[0][0] + w[1][0] : w[0].slice(0, 2)).toUpperCase();
}

/* ------------------------------------------------------------------ the name cell */

/** The name cell of a saved project or person: the name as a link to its card, and a
 *  pencil to rename it. The cell keeps every attribute an editable cell carries, so the
 *  pencil only has to switch it on. */
function nameCellHTML(sheet, r, cls, tip){
  const kind = cardKind(sheet), col = CARD_NAME_COL[sheet], id = r[CARD_OF[kind].key];
  const v = r[col] === null || r[col] === undefined ? "" : String(r[col]);
  const what = kind === "project" ? "project" : "person";
  return `<td class="${cls} namecell" data-sheet="${att(sheet)}" data-row="${r.__row}" `
    + `data-col="${att(col)}" data-tip="${att(tip)}">`
    + `<button type="button" class="namelink" data-card="${kind}" data-cid="${att(id)}" `
    + `data-tip="${att(`<b>${esc(v || id)}</b><br>Click to open this ${what}'s card — `
      + `everything about it on one page.<br><span class="tr">&#9998; beside the name, or F2, `
      + `renames it</span>`)}">${v === "" ? `<i class="noname">no name</i>` : esc(v)}</button>`
    + `<button type="button" class="renbtn" data-rename tabindex="-1" aria-label="Rename" `
    + `data-tip="${att(`<b>Rename</b><br>Edit the ${what}'s name here, as any other cell.`)}">`
    + `</button></td>`;
}

/** A name anywhere else - the Overall tables, the Data issues tab - as a link to its card
 *  (R-69). A button, so a click on it is a control and not the row's own click: the row
 *  of Resource by project still folds open from anywhere else on it. */
function cardLink(kind, id, name, cls){
  return `<button type="button" class="namelink${cls ? " " + cls : ""}" data-card="${kind}" `
    + `data-cid="${att(id)}" data-tip="${att(`<b>${esc(name)}</b><br>Click to open this `
      + `${kind === "project" ? "project" : "person"}'s page — read it, and change it there.`)}">`
    + `${esc(name)}</button>`;
}

/** The pencil: the cell becomes the ordinary editable cell, holding the plain value. */
function startRename(td){
  if (!td || td.isContentEditable || !td.dataset.sheet) return;
  const r = (S.model.raw[td.dataset.sheet] || []).find(x => x.__row === +td.dataset.row);
  if (!r || !mayEditCell(td.dataset.sheet, r, td.dataset.col)) return;        // R-84
  td.dataset.link = td.innerHTML;
  td.textContent = r && r[td.dataset.col] !== null && r[td.dataset.col] !== undefined
    ? String(r[td.dataset.col]) : "";
  td.setAttribute("contenteditable", "true");
  td.classList.add("renaming");
  td.focus();
  const rg = document.createRange();
  rg.selectNodeContents(td);
  const sel = getSelection();
  sel.removeAllRanges();
  sel.addRange(rg);
}

/** And back to the link once the cell is left with nothing changed. A changed name has
 *  already been committed, which redraws the table and the link with it. */
function endRename(td){
  if (!td || !td.isConnected || !td.classList.contains("renaming")) return;
  if (document.activeElement === td) return;
  td.removeAttribute("contenteditable");
  td.classList.remove("renaming");
  td.innerHTML = td.dataset.link || esc(td.textContent);
  delete td.dataset.link;
}

/* ------------------------------------------------------------------ the dialog */

function cardDialog(){
  let d = el("carddlg");
  if (d) return d;
  d = document.createElement("dialog");
  d.id = "carddlg";
  d.className = "card";
  d.setAttribute("aria-labelledby", "cardTitle");
  d.innerHTML = `<div class="card-h">
      <button class="btn tiny" id="cardBack" data-cardback hidden>&#8249; Back</button>
      <div class="card-who" id="cardHead"></div>
      <div class="card-nav">
        <button class="btn tiny" id="cardPrev" data-cardstep="-1" aria-label="Previous">&#8249;</button>
        <span id="cardPos"></span>
        <button class="btn tiny" id="cardNext" data-cardstep="1" aria-label="Next">&#8250;</button>
      </div>
      <button class="btn" id="cardGo" data-cardgo></button>
      <button class="btn" id="cardSave" data-cardsave disabled>Save</button>
      <button class="btn primary" id="cardClose">Close</button></div>
    <div class="card-msg" id="cardMsg" role="status" hidden></div>
    <div class="card-b" id="cardBody" tabindex="-1"></div>`;
  document.body.appendChild(d);
  d.querySelector("#cardClose").onclick = () => d.close();
  // The close event comes a moment after close() - by when the card may be open again on a
  // record of its own, which it must not lose (R-75).
  d.addEventListener("close", () => { if (!d.open) CARD = null; });
  /* THE BACKDROP CLOSES THE CARD - A PRESS AND ITS RELEASE, BOTH ON IT (R-75). A click on
     the backdrop is a click on the dialog itself, but so is any click whose press and
     release land on two different things in the card: the browser sends it to what they
     have in common, and in a card that is the dialog. A value list or a calendar that
     redrew the card between the two closed it that way on every pick, and a drag from a
     cell that ends outside the card would too. So the card closes only when the press
     was outside its box as well as the click. */
  let pressedOut = false;
  const outside = e => {
    if (e.target !== d) return false;
    const r = d.getBoundingClientRect();
    return e.clientX < r.left || e.clientX >= r.right || e.clientY < r.top || e.clientY >= r.bottom;
  };
  d.addEventListener("mousedown", e => { pressedOut = outside(e); });
  d.addEventListener("click", e => {
    if (e.target === d){
      const shut = pressedOut && outside(e);
      pressedOut = false;
      if (shut) d.close();
      return;
    }
    if (e.target.closest("[data-cardback]")){
      const [kind, id] = CARD.back.pop() || [];
      if (kind) showCard(kind, id);
      return;
    }
    const st = e.target.closest("[data-cardstep]");
    if (st){
      const ids = cardOrder(CARD.kind), i = ids.indexOf(CARD.id);
      const j = i + +st.dataset.cardstep;
      if (i >= 0 && j >= 0 && j < ids.length){ CARD.back = []; showCard(CARD.kind, ids[j]); }
      return;
    }
    if (e.target.closest("[data-cardgo]")) cardGo();
    /* The page's own Save, the one that asks about findings and writes the change log -
       pressed from here because the band it lives in is behind the card. */
    if (e.target.closest("[data-cardsave]")) el("saveBtn").click();
    const add = e.target.closest("[data-cardadd]");
    if (add) cardAdd(add.dataset.cardadd);
  });
  /* Left and right step through the list. On the document rather than the dialog: a
     button that hides itself as it is pressed - Back, on the last step back - drops the
     focus to the body, and a listener on the dialog would never hear the next key. Not
     while another dialog has the keys, such as the team opened from the card. */
  document.addEventListener("keydown", e => {
    if (!d.open || (e.key !== "ArrowLeft" && e.key !== "ArrowRight")) return;
    const a = document.activeElement;
    if (a && a !== document.body && !d.contains(a)) return;
    if (e.target.closest && e.target.closest("input, select, textarea, [contenteditable='true']"))
      return;
    const b = el(e.key === "ArrowLeft" ? "cardPrev" : "cardNext");
    if (b && !b.disabled){ e.preventDefault(); b.click(); }
  });
  return d;
}

/** Open the card of one project or one person. `across` is set when it is opened from
 *  inside the card, which is what gives Back somewhere to go. */
function openCard(kind, id, across){
  if (!cardRecord(kind, id)){
    // R-84: there, but not this user's to open - said, rather than a click that does nothing.
    if (S.model && (kind === "project" ? S.model.projects : S.model.people)[id])
      showBanner("warn", `${kind === "project" ? "That project" : "That person"} is outside `
        + `what you can open. ${accWhy()}`);
    return;
  }
  const back = across && CARD && !(CARD.kind === kind && CARD.id === id)
    ? [...CARD.back, [CARD.kind, CARD.id]] : across && CARD ? CARD.back : [];
  const d = cardDialog();
  CARD = {kind, id, back};
  if (!d.open) d.showModal();
  showCard(kind, id);
}

function showCard(kind, id){
  CARD.kind = kind; CARD.id = id;
  cardEcho(null);
  drawCard();
  const body = el("cardBody");
  body.scrollTop = 0;
  /* The focus goes to the page being read unless it is on a control that is still there
     to press again - Next, held down the list. A link in the old page, or Back once it
     has hidden itself, would otherwise leave it on nothing, and the arrow keys and Page
     Down would have nowhere to go. */
  const a = document.activeElement, d = el("carddlg");
  if (!a || !d.contains(a) || !a.offsetParent) body.focus({preventScroll:true});
}

function closeCard(){ const d = el("carddlg"); if (d && d.open) d.close(); }

/** Redraw an open card after an edit made anywhere - the team dialog opened from it is
 *  the usual one - at the same scroll position. */
function cardRefresh(){
  const d = el("carddlg");
  if (!CARD || !d || !d.open) return;
  const b = el("cardBody"), keep = b.scrollTop;
  drawCard();
  b.scrollTop = keep;
}

/** The order Previous and Next walk: the rows of the table the card was opened from, as
 *  they stand - filtered, in the order shown - or every record when that table is not
 *  drawn, as when the card was reached from the other tab's card. */
function cardOrder(kind){
  const K = CARD_OF[kind], ids = [];
  const t = document.querySelector(`#${K.tab} .data-t[data-sheet="${K.sheet}"]`);
  if (t) for (const tr of t.querySelectorAll("tbody tr[data-id]"))
    if (cardRecord(kind, tr.dataset.id) && !ids.includes(tr.dataset.id)) ids.push(tr.dataset.id);
  if (CARD && ids.includes(CARD.id)) return ids;
  return Object.keys(kind === "project" ? S.model.projects : S.model.people);
}

/** To the tab, with the row selected and its own panels underneath it in view. */
function cardGo(){
  if (!CARD) return;
  const {kind, id} = CARD, K = CARD_OF[kind];
  closeCard();
  if (kind === "project") S.selProj = id;
  else { S.selPers = id; S.selAsg = null; }
  showTab(K.tab); renderAll(); showTab(K.tab);
  const row = [...document.querySelectorAll(`#${K.tab} .data-t[data-sheet="${K.sheet}"] tbody tr`)]
    .find(tr => tr.dataset.id === id);
  if (row) row.scrollIntoView({block:"nearest"});
  const det = el(kind === "project" ? "projDetail" : "persDetail");
  if (det) det.scrollIntoView({block:"start"});
}

function drawCard(){
  const d = el("carddlg");
  if (!d || !d.open || !CARD) return;
  const isP = CARD.kind === "project", K = CARD_OF[CARD.kind];
  let rec = cardRecord(CARD.kind, CARD.id);
  /* Its identifier was just changed - from this card, as likely as not. The card follows
     the record to its new name rather than closing on the old one. */
  if (!rec){
    const moved = [...S.pending].reverse().find(c =>
      c.sheet === K.sheet && c.col === K.key && c.from === CARD.id);
    if (moved && cardRecord(CARD.kind, moved.to)){ CARD.id = moved.to; rec = cardRecord(CARD.kind, CARD.id); }
  }
  if (!rec){ d.close(); return; }
  const body = el("cardBody");
  // The charts are drawn to the card's own width, as the page's are to the page's.
  const pad = parseFloat(getComputedStyle(body).paddingLeft) || 24;
  const room = body.clientWidth - 2 * pad - 18;
  body.innerHTML = withRoom(room, () => isP ? cardProject(CARD.id) : cardPerson(CARD.id));

  const name = rec[K.name] || CARD.id;
  const tint = isP ? projColourOf(CARD.id) : persColourOf(CARD.id);
  d.style.setProperty("--card-tint", tint);
  el("cardHead").innerHTML = `<span class="mono${isP ? " sq" : ""}" aria-hidden="true">`
    + `${esc(monogram(name))}</span><div class="card-tt"><span class="card-kind">`
    + `${isP ? "Project" : "Person"}</span><strong id="cardTitle">${esc(name)}</strong>`
    + `<span class="card-sub">${isP ? cardProjectSub(CARD.id) : cardPersonSub(CARD.id)}</span></div>`
    + (isP ? resBadge(CARD.id, "card") : "");                 // R-84
  const ids = cardOrder(CARD.kind), i = ids.indexOf(CARD.id);
  el("cardPrev").disabled = i <= 0;
  el("cardNext").disabled = i < 0 || i >= ids.length - 1;
  el("cardPos").textContent = i >= 0 ? `${i + 1} of ${ids.length}` : "";
  el("cardBack").hidden = !CARD.back.length;
  const go = el("cardGo");
  go.textContent = `Show on ${isP ? "Source data (project)" : "Source data (person)"}`;
  go.title = "Close the card and select this row on its tab, with its own panels in view";
  cardSaveState();
  accessDom(d);                     // what this user may not change, turned off (R-84)
  cueScrollers();
}

/** The card's Save says how much is waiting, as the band's does. */
function cardSaveState(){
  const b = el("cardSave");
  if (!b) return;
  const n = S.pending.length;
  b.disabled = !n;
  b.textContent = n ? `Save ${n} change${n === 1 ? "" : "s"}` : "Save";
  b.classList.toggle("primary", n > 0);
}

/** What the page's banner says, said again inside the card while it is open - the band
 *  the banner lives in is behind the dialog, and "Edit rejected" said where nobody can
 *  see it is an edit that silently did not happen. `null` clears it. */
function cardEcho(kind, text){
  const m = el("cardMsg");
  if (!m) return;
  const d = el("carddlg");
  if (kind === null || !d || !d.open){ m.hidden = true; m.textContent = ""; return; }
  if (kind === "busy") return;
  m.className = "card-msg" + (kind ? " " + kind : "");
  m.textContent = text;
  m.hidden = !text;
}

/** A row added from the card - a milestone or a period of this project - seeded with the
 *  project and the next order number, the caret put in its first cell. */
function cardAdd(sheet){
  if (!CARD || CARD.kind !== "project") return;
  const pid = CARD.id;
  beginEditSession();
  const seed = sheet === "Milestone"
    ? {project_id: pid, milestone_seq: nextSeq("Milestone", "milestone_seq", "project_id", pid)}
    : {project_id: pid, period_seq: nextSeq("ProjectPeriod", "period_seq", "project_id", pid), weight: 1.00};
  const r = newRow(sheet, seed);
  S.pending.push({at: new Date(), sheet, row: r.__row, col: "(new row)", from: null, to: ""});
  renderKeepingTab();
  const td = el("cardBody").querySelector(`td[data-sheet="${sheet}"][data-row="${r.__row}"]`);
  if (td){ td.scrollIntoView({block: "nearest"}); td.focus(); }
}

/* ------------------------------------------------------------------ shared pieces */

/** A small figure with its label, the card's equivalent of the Overall tiles. */
const cardKpi = (label, value, sub, cls, tip) =>
  `<div class="kpi${cls ? " " + cls : ""}"${tip ? ` data-tip="${att(tip)}"` : ""}>`
  + `<span class="kl">${label}</span><span class="kv">${value}</span>`
  + `<span class="ks">${sub || "&nbsp;"}</span></div>`;

const cardSec = (title, aside, inner, cls) =>
  `<section class="csec${cls ? " " + cls : ""}"><div class="csec-h"><h3>${title}</h3>`
  + `${aside ? `<span class="csec-a">${aside}</span>` : ""}</div>${inner}</section>`;

/** How far through its life something dated is: a track from start to end with today
 *  marked on it, and the words for where today falls. Without both dates there is no
 *  track, and `missing` is what is said instead - nothing, if it is empty. */
function cardLife(start, end, missing){
  if (!(start instanceof Date) || !(end instanceof Date) || end < start)
    return missing ? `<p class="note life-none">${missing}</p>` : "";
  const t = today().getTime(), a = start.getTime(), b = end.getTime();
  const f = Math.max(0, Math.min(1, (t - a) / Math.max(1, b - a)));
  const months = monthsBetween(start, end).length;
  const nowK = nowKey(), ka = monthKey(start.getUTCFullYear(), start.getUTCMonth());
  const kb = monthKey(end.getUTCFullYear(), end.getUTCMonth());
  const where = t < a ? `starts in ${ka - nowK} month(s)`
    : t > b ? `ended ${nowK - kb} month(s) ago`
    : `${Math.round(f * 100)}% through — month ${nowK - ka + 1} of ${months}`;
  return `<div class="life"><div class="life-ends"><span><b>${ymd(start)}</b> start</span>`
    + `<span class="life-mid">${months} months &#183; ${where}</span>`
    + `<span>end <b>${ymd(end)}</b></span></div>`
    + `<div class="life-track"><span class="life-fill" style="width:${(f * 100).toFixed(1)}%"></span>`
    + (t >= a && t <= b ? `<span class="life-now" style="left:${(f * 100).toFixed(1)}%" `
      + `data-tip="${att(`<b>Today</b><br>${todayLabel()}`)}"></span>` : "")
    + `</div></div>`;
}

/** A load against the two thresholds, as a bar: the floor and the ceiling marked on it. */
function cardMeter(v, vmax){
  const M = S.model, top = Math.max(vmax, M.OVER * 1.2, 0.01);
  const pct = x => `${Math.min(100, (x / top) * 100).toFixed(1)}%`;
  const cls = v > M.OVER ? "over" : v > 0 && v < M.UNDER ? "under" : "";
  return `<span class="meter ${cls}"><span class="mfill" style="width:${pct(v)}"></span>`
    + `<span class="mtick" style="left:${pct(M.UNDER)}"></span>`
    + `<span class="mtick hi" style="left:${pct(M.OVER)}"></span></span>`;
}

/** ONE EDITABLE CELL over a raw row (R-69): every attribute a table cell carries, so
 *  typing in it goes through the same value list, calendar, validation, change log and
 *  Save as the tables do - the card has no editing code of its own. `ph` is what an empty
 *  cell shows it will mean, such as the project's own start for an open window. */
function cardCell(sheet, r, col, ph, cls){
  const v = r[col];
  const s = v instanceof Date ? ymd(v) : v === null || v === undefined ? "" : String(v);
  const marked = S.editedCells.has(`${sheet}|${r.__row}|${col}`) ? " edited" : "";
  const hl = col === "milestone_highlight" || col === "period_highlight" ? hlToken(v) : "";
  return `<td class="cell ccell${marked}${cls ? " " + cls : ""}" contenteditable="true" `
    + `data-sheet="${att(sheet)}" data-row="${r.__row}" data-col="${att(col)}"`
    + `${hl ? ` data-hl="${att(hl)}"` : ""}${ph ? ` data-ph="${att(ph)}"` : ""}>${esc(s)}</td>`;
}

/** How the figures are made has ONE way in (REQ-CAL-18) - the switch that copies the
 *  months across - so it is shown with its button rather than as a cell to type into. */
function cardEstCell(sheet, r){
  const scope = sheet === "Project" ? "project" : "assignment", id = r[KEY_COL[sheet]];
  return `<td class="ffix">${esc(r.estimation_type || "automatic")} `
    + `<button class="btn tiny" data-act="estswitch" data-scope="${scope}" data-id="${att(id)}" `
    + `data-tip="${att("<b>Switch how the figures are made</b><br>Asks first, and copies the "
      + "calculated months across so nothing jumps.")}">Switch&#8230;</button></td>`;
}

/** Every field of the record, in labelled groups, each one editable where it stands -
 *  nothing the tables hold is missing from the card. Groups are named for what the fields
 *  are for; anything a later schema adds that no group names goes under the last heading
 *  rather than being dropped. */
function cardFields(sheet, r, groups){
  const cols = entryCols(sheet), named = new Set(groups.flatMap(g => g[1]));
  const rest = cols.filter(c => !named.has(c));
  const all = groups.map(([t, cs]) => [t, cs.filter(c => cols.includes(c))]);
  if (rest.length) all[all.length - 1][1].push(...rest);
  return `<div class="fgroups">` + all.filter(g => g[1].length).map(([t, cs]) =>
    `<div class="fgroup"><h4>${esc(t)}</h4><table class="ftab"><tbody>` + cs.map(c =>
      `<tr><th data-tip="${att(`${colHead(c)}<br>${COLUMN_HELP[c] || ""}`)}">`
      + `${esc(COLUMN_LABEL[c] || c)}</th>`
      + (c === "estimation_type" ? cardEstCell(sheet, r) : cardCell(sheet, r, c, "\u2014")) + `</tr>`).join("")
    + `</tbody></table></div>`).join("") + `</div>`;
}

const cardDel = (sheet, r, what) =>
  `<td class="rowx"><button class="btn tiny danger" data-del="${att(sheet)}" data-row="${r.__row}" `
  + `aria-label="Delete this ${what}" data-tip="${att(`<b>Delete this ${what}</b><br>Kept as a `
    + `pending change until you Save, like any other.`)}">&#10005;</button></td>`;

/** A project's months off its standard, one row each in month order, every one the way
 *  into its own dialog - the figures behind it and the manager's review. Shared by the
 *  card and the Data issues tab (R-69), which show the same months for the same reason.
 *  `wrap` is the box it scrolls in: the card's own sideways one, or a bounded one with the
 *  headings held at the top where the list can run to two dozen months. */
function gapMonthsTable(pid, rows, wrap){
  return `<div class="${wrap || "ctwrap"}"><table class="ct gapt"><thead><tr><th>Month</th><th>Issue</th>
    <th class="num">Needs</th><th class="num">Staffed</th><th class="num">Gap</th><th>Review</th></tr></thead>
    <tbody>${rows.slice().sort((a, b) => a.k - b.k).map(r => {
      const g = r.dir === "short" ? ["gshort", "&#9660; short"] : r.dir === "over" ? ["gover", "&#9650; over"]
        : ["gunst", "&#9702; not staffed"];
      return `<tr class="gaprow ${r.dir}" data-gap="${att(pid)}" data-gk="${r.k}" data-gapis="${r.dir}" `
        + `tabindex="0" role="button"><td>${keyToLabel(r.k)}</td><td class="${g[0]}">${g[1]}</td>`
        + `<td class="num">${r.demand.toFixed(2)}</td><td class="num">${r.applied.toFixed(2)}</td>`
        + `<td class="num ${g[0]}">${Math.abs(r.gap).toFixed(2)}</td>`
        + `<td>${r.rev ? `<span class="revtag ${r.rev.fix ? "fix" : r.rev.changed ? "stale" : r.rev.closed ? "done" : ""}">`
          + `${esc(r.rev.status || "reviewed")}${r.rev.changed ? " &#183; re-check" : ""}</span>`
          : `<span class="muted">not reviewed</span>`}</td></tr>`;
    }).join("")}</tbody></table></div>`;
}

const cardDate = d => d instanceof Date ? ymd(d) : "";
/** An assignment's window in words, with the project's own dates where it leaves one open. */
function cardWindow(a){
  const pr = S.model.projects[a.project_id] || {};
  const f = cardDate(a.assign_start_date), t = cardDate(a.assign_end_date);
  return `${f || `<span class="muted">${cardDate(pr.start_date) || "start"}</span>`} &#8594; `
    + `${t || `<span class="muted">${cardDate(pr.end_date) || "end"}</span>`}`;
}

/* ------------------------------------------------------------------ a project */

function cardProjectSub(pid){
  const pr = S.model.projects[pid];
  return `<span class="idchip">${esc(pid)}</span>${typePill(pid)}${phasePill(pid)}`
    + (pr.work_scope_type ? `<span class="scope">${esc(pr.work_scope_type)}</span>` : "")
    + (pr.status ? `<span class="scope k">${esc(pr.status)}</span>` : "")
    + estimationPill(pid);
}

function cardProject(pid){
  const M = S.model, C = S.calc, pr = M.projects[pid], G = grid(), U = unitLabel();
  /* EVERYTHING ON THE CARD IS IN VIEW (R-82), as on the person's card: the figures and the
     chart are the project's work the filters keep, the team the assignments in view, the
     milestones and periods the ones in the horizon, the timeline drawn over it. The issues
     are the project's as a whole - an alarm is not narrowed (R-53). */
  const V = workView(), T = touchedRows();
  let tot = 0, peak = 0, peakK = null, active = 0;
  for (const k of G){
    const v = V.projMonth.get(pid + "|" + k) || 0;
    tot += v;
    if (v > 0.004) active++;
    if (v > peak){ peak = v; peakK = k; }
  }
  const nk = nowKey(), nowIn = inHorizon(nk);
  const nowV = nowIn ? (V.projMonth.get(pid + "|" + nk) || 0) : 0;
  const per = periodOf(pid, nk);
  const team = M.assignments.filter(a => a.project_id === pid && asgInView(a));
  const people = [...new Set(team.map(a => a.person_id))];
  const issues = gapRows([pid]), open = issues.filter(r => !(r.rev && r.rev.closed));
  const n = d => open.filter(r => r.dir === d).length;
  const planned = num(pr.planned_member_count);

  const kpis = `<div class="kpis">`
    + cardKpi("Team in view", people.length, `${team.length} assignment(s)`
        + (planned !== null && planned !== undefined ? ` &#183; planned ${planned}` : ""), "",
        "<b>Team in view</b><br>The distinct people with an assignment on this project that the "
        + "filters keep and that reaches into the horizon, and how many assignments they hold "
        + "between them.")
    + cardKpi("This month", nowIn && nowV > 0.004 ? fmt(nowV) : "—",
        `${keyToLabel(nk)}${nowIn ? (per ? ` &#183; ${esc(per.name)}` : "") : " &#183; outside the horizon"}`,
        nowIn ? "now" : "",
        `<b>${keyToLabel(nk)}</b><br>What the project draws in the current month, and the period `
        + `it is in.`)
    + cardKpi("Average a month", active ? fmt(tot / active) : "—",
        `${U} over ${active} active month(s) in view`)
    + cardKpi("Peak month", peak > 0.004 ? fmt(peak) : "—", peakK !== null && peak > 0.004
        ? keyToLabel(peakK) : "nothing in view")
    + cardKpi("Total in view", fmt(tot), `${U}-months over ${G.length} months`)
    + cardKpi("Off the standard", open.length,
        open.length ? `${n("short")} short &#183; ${n("over")} over`
          + (n("unstaffed") ? ` &#183; ${n("unstaffed")} not staffed` : "")
          + (issues.length - open.length ? ` &#183; &#10003; ${issues.length - open.length} reviewed` : "")
        : issues.length ? `all ${issues.length} reviewed` : "every month on its standard",
        open.length ? "gap" : "ok",
        "<b>Off the standard</b><br>Months where what this project needs is not what it is "
        + "given (V-34), still open. Each one is listed under Issues below.")
    + `</div>`;

  const util = chartProjectUtil(pid, V);
  const raw = (M.raw.Project || []).find(x => x.project_id === pid);
  const nowT = today().getTime(), span = d => d instanceof Date ? d.getTime() : Infinity;

  /* Milestones as rows to change, in date order, undated ones last; the next one marked.
     Those dated inside the horizon (R-82), and any being entered or changed this session. */
  const msAll = (M.raw.Milestone || []).filter(m => m.project_id === pid);
  const msRows = msAll.filter(m => stickyRow("Milestone", m, T)
      || !(m.milestone_date instanceof Date) || spanInHorizon(m.milestone_date, m.milestone_date))
    .sort((a, b) => span(a.milestone_date) - span(b.milestone_date) || a.__row - b.__row);
  const nextMs = msRows.find(m => m.milestone_date instanceof Date && m.milestone_date.getTime() >= nowT);
  const msTable = msRows.length ? `<div class="ctwrap"><table class="ct cedit"><thead><tr><th></th>
      <th>Milestone</th><th>Date</th><th>Highlight</th><th></th></tr></thead><tbody>` + msRows.map(m => {
      const d = m.milestone_date instanceof Date ? m.milestone_date : null;
      const hl = hlToken(m.milestone_highlight), key = KEY_MILESTONES.has(m.milestone_name);
      return `<tr class="${d && d.getTime() < nowT ? "past" : ""}${m === nextMs ? " upcoming" : ""}">`
        + `<td class="msdot"><span class="dot${key ? " key" : ""}"`
        + `${hl ? ` style="background:${HIGHLIGHT_FILL[hl]}"` : ""} data-tip="${att(key
            ? "<b>Sets a period boundary</b><br>The DB locks are what the period derivation hangs on."
            : m === nextMs ? "<b>The next milestone</b>" : "<b>Milestone</b>")}"></span></td>`
        + cardCell("Milestone", m, "milestone_name") + cardCell("Milestone", m, "milestone_date")
        + cardCell("Milestone", m, "milestone_highlight") + cardDel("Milestone", m, "milestone")
        + `</tr>`;
    }).join("") + `</tbody></table></div>` : msAll.length ? "" : `<p class="note">No milestones yet.</p>`;

  /* Periods: the project's own rows, to change - or, where none are entered and the
     milestones derive them, the derived ones read-only, with the way to change them. */
  const perAllRaw = (M.raw.ProjectPeriod || []).filter(r => r.project_id === pid);
  const perRaw = perAllRaw.filter(r => stickyRow("ProjectPeriod", r, T)
      || spanInHorizon(r.period_start, r.period_end))
    .sort((a, b) => span(a.period_start) - span(b.period_start) || a.__row - b.__row);
  const per2all = (M.periods[pid] || []).slice().sort((a, b) => span(a.period_start) - span(b.period_start));
  const derived = !perAllRaw.length && per2all.some(x => x.__derived);
  // The derived ones, read-only, cut to the horizon like the rows typed (R-82).
  const per2 = per2all.filter(x => spanInHorizon(x.period_start, x.period_end));
  const perOut = (derived ? per2all.length - per2.length : perAllRaw.length - perRaw.length);
  const stdCell = (name, w) => {
    const std = num(stdWeight(M, pr, name)), ww = num(w);
    return `<td class="num">${std === null || std === undefined ? `<span class="muted">none</span>`
      : std.toFixed(2) + (ww === null || ww === undefined ? "" : ` <span class="muted">&#8594; ${(std * ww).toFixed(2)}</span>`)}</td>`;
  };
  const perTable = perRaw.length
    ? `<div class="ctwrap"><table class="ct cedit"><thead><tr><th>Period</th><th>From</th><th>To</th>
        <th class="num">Weight</th><th>Highlight</th><th class="num">Standard<span class="sub">a month</span></th>
        <th></th></tr></thead><tbody>` + perRaw.map(x =>
        `<tr${per && per.name === x.period_name ? ' class="on"' : ""}>`
        + cardCell("ProjectPeriod", x, "period_name") + cardCell("ProjectPeriod", x, "period_start")
        + cardCell("ProjectPeriod", x, "period_end") + cardCell("ProjectPeriod", x, "weight", "", "num")
        + cardCell("ProjectPeriod", x, "period_highlight") + stdCell(x.period_name, x.weight)
        + cardDel("ProjectPeriod", x, "period") + `</tr>`).join("") + `</tbody></table></div>`
    : derived && per2.length
    ? `<div class="ctwrap"><table class="ct"><thead><tr><th>Period</th><th>Dates</th>
        <th class="num">Weight</th><th class="num">Standard<span class="sub">a month</span></th></tr></thead>
        <tbody>${per2.map(x => `<tr${per && per.name === x.period_name ? ' class="on"' : ""}>`
          + `<td>${esc(x.period_name)}${per && per.name === x.period_name ? ` <span class="nowpill">now</span>` : ""}</td>`
          + `<td>${cardDate(x.period_start)} &#8594; ${cardDate(x.period_end)}</td>`
          + `<td class="num">${(num(x.weight) ?? 1).toFixed(2)}</td>${stdCell(x.period_name, x.weight)}</tr>`).join("")}
        </tbody></table></div>
        <p class="note">Derived from the milestones — change a milestone date and these follow. Adding a
          period starts a hand-entered set, which is then used as given.</p>`
    : perOut ? "" : `<p class="note">No periods yet.</p>`;

  /* The team, with what can be changed in place - role, window, weight - as cells, and
     the person as the way to their own card. Swapping a person, adding and removing are
     the Team dialog's. */
  const ks = teamMonths(pid);
  // The assignments in view (R-82) - the people, roles and departments kept, reaching into
  // the horizon - and any being entered or changed this session; the rest are counted.
  const teamAll = (M.raw.Assignment || []).filter(a => a.project_id === pid);
  const team2 = teamAll.filter(a => stickyRow("Assignment", a, T) || asgInView(a)).sort((a, b) =>
      String(a.role_name || "").localeCompare(String(b.role_name || ""))
      || String((M.people[a.person_id] || {}).person_name || "").localeCompare(
         String((M.people[b.person_id] || {}).person_name || "")));
  const teamOut = teamAll.length - team2.length;
  const teamRows = team2.map(a => {
      const pe = M.people[a.person_id] || {}, L = teamLoad(a.person_id, ks);
      const here = ks.reduce((t, k) => t + (C.cell.get([pid, a.person_id, a.role_name, k].join("|")) || 0), 0)
        / Math.max(1, ks.length);
      const manual = M.isManual && M.isManual("assignment", a.assignment_id);
      return `<tr><td>${a.person_id && M.people[a.person_id]
          ? `<button type="button" class="plink" data-card="person" data-cid="${att(a.person_id)}">`
            + `<span class="mono xs" style="--card-tint:${persColourOf(a.person_id)}">`
            + `${esc(monogram(pe.person_name || a.person_id))}</span>${esc(pe.person_name || a.person_id)}</button>`
          : `<span class="muted">${esc(a.person_id || "nobody yet")}</span>`}`
        + `<span class="sub">${esc(a.assignment_id || "")}${pe.department ? " &#183; " + esc(pe.department) : ""}`
        + `${manual ? ` &#183; <span class="estb manual sm">manual</span>` : ""}</span></td>`
        + cardCell("Assignment", a, "role_name")
        + cardCell("Assignment", a, "assign_start_date", `from ${cardDate(pr.start_date) || "the start"}`)
        + cardCell("Assignment", a, "assign_end_date", `to ${cardDate(pr.end_date) || "the end"}`)
        + cardCell("Assignment", a, "person_weight", "", "num")
        + `<td class="num">${fmt(here)}</td>`
        + `<td class="load">${cardMeter(L.avg, L.peak)}<span class="sub">avg ${fmt(L.avg)} &#183; peak ${fmt(L.peak)}`
        + `${L.over ? ` &#183; <b class="gover">&#9650; over in ${L.over} mo</b>` : ""}</span></td></tr>`;
    }).join("");

  const ms = msRows.filter(m => m.milestone_date instanceof Date).length;
  return `${cardLife(pr.start_date, pr.end_date,
      "The start or end date is not entered yet, so there is no span to draw.")}
    ${kpis}
    ${cardSec("Details", "click any value to change it", raw ? cardFields("Project", raw, [
      ["Identity", ["project_id", "project_name", "project_type", "project_category",
                    "clinical_phase", "work_scope_type", "status"]],
      ["Plan", ["start_date", "end_date", "total_period_months", "planned_member_count",
                "estimation_type"]],
      ["Set-up", ["outsourcing_scope_det", "EDC_setup", "EDC_system", "DataReviewSystem_setup",
                  "DataReviewSystem", "RBQM_setup", "RBQM_system", "DM_conduct"]],
      ["Notes", ["note_1", "note_2", "note_3", "note_4", "note_5"]],
    ]) : `<p class="note">This project's row could not be found.</p>`, "editable")}
    ${cardSec("Team", `<button class="btn tiny primary" data-team="${att(pid)}">Change team</button>`,
      teamRows ? `<div class="ctwrap"><table class="ct cedit"><thead><tr><th>Person</th><th>Role</th>
        <th>From</th><th>To</th><th class="num">Weight</th><th class="num">${U} here<span class="sub">avg in view</span></th>
        <th>Their whole load<span class="sub">over this project's months</span></th></tr></thead>
        <tbody>${teamRows}</tbody></table></div>
        <p class="note">Role, dates and weight change here; <strong>Change team</strong> swaps, adds or
          takes people off.</p>${outOfViewNote(teamOut, "assignment", "assignments")}`
      : teamOut ? outOfViewNote(teamOut, "assignment", "assignments")
      : `<p class="note">Nobody is on this project yet. <strong>Change team</strong> adds somebody.</p>`, "editable")}
    <div class="csplit">
      ${cardSec("Milestones", `${ms} dated &#183; <button class="btn tiny" data-act="blankms" `
          + `data-pid="${att(pid)}" data-tip="${att(HELP.blankms)}">Blank list</button>`
          + `<button class="btn tiny" data-cardadd="Milestone">+ Add</button>`,
          msTable + outOfViewNote(msAll.length - msRows.length, "milestone", "milestones"), "editable")}
      ${cardSec("Periods", `${derived ? per2.length : perRaw.length}${derived ? " &#183; derived" : ""} &#183; `
          + periodGenButton(pr, pid) + `<button class="btn tiny" data-cardadd="ProjectPeriod">+ Add</button>`,
          perTable + outOfViewNote(perOut, "period", "periods"), "editable")}
    </div>
    ${cardSec("Monthly resource", `${G.length} months &#183; stacked by person`
        + (V.narrowed ? " &#183; the people and roles in view" : ""),
      `<div class="scrollx fit">${util.svg}</div>`)}
    ${cardSec("Timeline", `${per2.length} period(s) &#183; ${ms} milestone(s) &#183; ${isoOf(S.from)} to ${isoOf(S.to)}`,
      projReaches(pid) ? `<div class="scrollx fit">${chartGantt([pid], {single:true, window: horizonDates(),
        note:`${ymd(pr.start_date)} &#8594; ${ymd(pr.end_date)}, drawn over the horizon`})}</div>`
      : notDrawnNote(1, "This project runs"))}
    ${cardSec("Issues — standard vs staffed", open.length ? `${open.length} open` : "none open",
      open.length ? gapMonthsTable(pid, open)
        + `<p class="note">Click a month to see the figures behind it and to record a review.</p>`
      : `<p class="note">${issues.length ? `Every issue on this project has been reviewed and closed.`
                                         : `Every month in the plan is staffed at its standard.`}</p>`)}`;
}

/* ------------------------------------------------------------------ a person */

function cardPersonSub(sid){
  const pe = S.model.people[sid], cap = num(pe.capacity_fte);
  return `<span class="idchip">${esc(sid)}</span>`
    + (pe.department ? `<span class="scope">${esc(pe.department)}</span>` : "")
    + (pe.primary_role ? `<span class="scope k">${esc(pe.primary_role)}</span>` : "")
    + (cap !== null && cap !== undefined ? `<span class="scope">capacity ${cap.toFixed(2)} FTE</span>` : "");
}

function cardPerson(sid){
  const M = S.model, C = S.calc, pe = M.people[sid], G = grid(), U = unitLabel();
  /* EVERYTHING ON THE CARD IS IN VIEW (R-81), as on the person tab it opens from: the
     projects and roles the filters keep, over the horizon's months. The figures, the
     assignments, the chart and the timeline all make the same cut. */
  const V = personView();
  let tot = 0, peak = 0, peakK = null, over = 0, under = 0;
  for (const k of G){
    const v = V.persMonth.get(sid + "|" + k) || 0;
    tot += v;
    if (v > peak){ peak = v; peakK = k; }
    if (v > M.OVER) over++;
    else if (v > 0.004 && v < M.UNDER) under++;
  }
  // The current month is a month like any other: outside the horizon, it is not drawn.
  const nk = nowKey(), nowIn = inHorizon(nk);
  const nowV = nowIn ? (V.persMonth.get(sid + "|" + nk) || 0) : 0;
  const mine = M.assignments.filter(a => a.person_id === sid && asgInView(a));
  const pids = [...new Set(mine.map(a => a.project_id))].filter(p => M.projects[p]);
  const nowOn = nowIn
    ? [...(V.persProj.get(sid + "|" + nk) || new Map())].filter(([, v]) => v > 0.004).length : 0;
  const whole = V.narrowed && nowIn ? (C.persMonth.get(sid + "|" + nk) || 0) : nowV;

  const kpis = `<div class="kpis">`
    + cardKpi("Projects in view", pids.length, `${mine.length} assignment(s)`
        + (nowIn ? ` &#183; ${nowOn} active now` : ""), "",
        "<b>Projects in view</b><br>The projects this person has an assignment on that the "
        + "filters above keep, in the roles they keep, reaching into the horizon.")
    + cardKpi("This month", nowIn ? fmt(nowV) : "—", `${keyToLabel(nk)}`
        + (nowIn ? `<span class="kmeter">${cardMeter(nowV, peak)}</span>`
                 : ` &#183; outside the horizon`),
        !nowIn ? "" : nowV > M.OVER ? "over now" : nowV > 0.004 && nowV < M.UNDER ? "under now" : "now",
        `<b>${keyToLabel(nk)}</b><br>This person's load in the current month, against the `
        + `${M.UNDER.toFixed(2)} floor and the ${M.OVER.toFixed(2)} ceiling marked on the bar.`
        + (whole - nowV > 0.004 ? `<br>${fmt(whole)} ${U} across all of their work — the filters `
          + `leave ${fmt(whole - nowV)} of it out.` : ""))
    + cardKpi("Average a month", fmt(G.length ? tot / G.length : 0), `${U} over ${G.length} months in view`)
    + cardKpi("Peak month", fmt(peak), peakK !== null && peak > 0.004 ? keyToLabel(peakK) : "nothing in view",
        peak > M.OVER ? "over" : "")
    + cardKpi("Over the ceiling", over ? `&#9650; ${over}` : "0",
        `month(s) above ${M.OVER.toFixed(2)} FTE`, over ? "over" : "ok")
    + cardKpi("Under the floor", under ? `&#9660; ${under}` : "0",
        `month(s) below ${M.UNDER.toFixed(2)} FTE`, under ? "under" : "ok")
    + `</div>`;

  const {assign, pids: tpids} = personSpans(sid);
  const raw = (M.raw.Person || []).find(x => x.person_id === sid);
  /* Their assignments as rows to change in place - role, window, weight - with the
     project as the way to its own card, and its status beside it (R-81). Those in view,
     as on the tab; the line under the table counts the rest. */
  const asgAll = (M.raw.Assignment || []).filter(a => a.person_id === sid), T = touchedRows();
  const asg2 = asgAll.filter(a => asgListed(a, T))
    .sort((a, b) => (M.projects[a.project_id] && M.projects[b.project_id]
      ? byRank(a.project_id, b.project_id) : String(a.project_id).localeCompare(String(b.project_id))));
  const asgOut = asgAll.length - asg2.length;
  const asgRows = asg2.map(a => {
    const pr = M.projects[a.project_id] || {};
    let t = 0;
    for (const k of G) t += C.cell.get([a.project_id, sid, a.role_name, k].join("|")) || 0;
    const manual = M.isManual && M.isManual("assignment", a.assignment_id);
    return `<tr><td>${M.projects[a.project_id]
        ? `<button type="button" class="plink" data-card="project" data-cid="${att(a.project_id)}">`
          + `<span class="mono xs sq" style="--card-tint:${projColourOf(a.project_id)}">`
          + `${esc(monogram(pr.project_name || a.project_id))}</span>${esc(pr.project_name || a.project_id)}</button>`
          + statusPill(a.project_id)
        : `<span class="muted">${esc(a.project_id || "no project yet")}</span>`}`
      + `<span class="sub">${esc(a.assignment_id || "")} &#183; ${esc(a.project_id || "")}`
      + `${manual ? ` &#183; <span class="estb manual sm">manual</span>` : ""}</span></td>`
      + cardCell("Assignment", a, "role_name")
      + cardCell("Assignment", a, "assign_start_date", `from ${cardDate(pr.start_date) || "the start"}`)
      + cardCell("Assignment", a, "assign_end_date", `to ${cardDate(pr.end_date) || "the end"}`)
      + cardCell("Assignment", a, "person_weight", "", "num")
      + `<td class="num">${fmt(G.length ? t / G.length : 0)}</td>`
      + `<td class="num">${fmt(t)}</td></tr>`;
  }).join("");

  return `${cardLife(pe.employment_start, pe.employment_end, "")}
    ${kpis}
    ${cardSec("Details", "click any value to change it", raw ? cardFields("Person", raw, [
      ["Identity", ["person_id", "person_name", "department", "primary_role"]],
      ["Capacity", ["capacity_fte", "employment_start", "employment_end"]],
      // R-84: the person as a user - changed by an App admin, on this card or on Users.
      ["Team and access", ["team_name", "team_role", "team_joined", "team_left", "user_id",
                           "user_status", "app_role", "all_projects"]],
      ["Notes", ["note_1", "note_2", "note_3", "note_4", "note_5"]],
    ]) : `<p class="note">This person's row could not be found.</p>`, "editable")}
    ${cardSec("Assignments", `${asg2.length}${asgOut ? ` &#183; ${asgOut} outside the view` : ""}`,
      asgRows ? `<div class="ctwrap"><table class="ct cedit"><thead><tr><th>Project</th><th>Role</th>
        <th>From</th><th>To</th><th class="num">Weight</th><th class="num">${U} a month<span class="sub">avg in view</span></th>
        <th class="num">${U}-months<span class="sub">in view</span></th></tr></thead>
        <tbody>${asgRows}</tbody></table></div>
        <p class="note">Role, dates and weight change here. To put this person on another project,
          open that project and use <strong>Change team</strong>.</p>
        ${outOfViewNote(asgOut, "assignment", "assignments")}`
      : asgOut ? outOfViewNote(asgOut, "assignment", "assignments")
      : `<p class="note">No assignment yet. Open a project and use <strong>Change team</strong> to add one.</p>`,
      "editable")}
    ${cardSec("Monthly load", `${G.length} months &#183; stacked by project`
        + (V.narrowed ? " &#183; the projects and roles in view" : ""),
      `<div class="scrollx fit">${chartPersonStrip(sid, V)}</div>`)}
    ${cardSec("Project timeline", `${tpids.length} project(s) &#183; ${isoOf(S.from)} to ${isoOf(S.to)}`,
      tpids.length ? `<div class="scrollx fit">${chartGantt(tpids, {assign, window: horizonDates(),
          who: pe.person_name || sid, note: `The bar under each row is when ${esc(pe.person_name || sid)} `
            + `is on it. Drawn over the horizon, for the projects and roles the filters keep.`})}</div>`
      : `<p class="note">${M.assignments.some(a => a.person_id === sid)
          ? "None of this person's assignments is in view." : "No assignment yet."}</p>`)}`;
}
