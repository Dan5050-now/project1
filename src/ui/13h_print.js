/* ============================================ the Project timeline, printed (R-73)

   ASKED FOR FROM THE FIELD: the Overall tab's Project timeline on paper - the projects
   the filters leave, as a PDF in landscape - with the section's heading repeated on every
   page, so that a page from the middle of the print still says what it is and which year
   is which.

   THE SCREEN'S DRAWING CANNOT SIMPLY BE PRINTED. It is one picture of every row, and a
   picture does not break between rows: printed, the browser cuts it wherever the page
   ends - through the middle of a project - and the years at its head are on the first
   page only. So the print is a layout of its own, drawn from the same model by the same
   rules (the same projects in the same order, the same colours, the same milestones): one
   small drawing per project, in the rows of a table whose head holds the title, what the
   filters leave and the years. A browser repeats a table's head at the top of every page
   it runs onto, and does not split a row it is told to keep whole - which is the whole of
   what was asked, done by the thing that does it best.

   AND THE BROWSER WRITES THE PDF - 'Save as PDF', or 'Microsoft Print to PDF', in its
   print dialog - rather than this page drawing one by hand. That way every project name
   prints in whatever script it is written in; a PDF made here would have to carry a font
   for Korean to do the same, and nothing about the file leaves the machine either way.
   The page is set to landscape for this print only, and everything is put back when the
   dialog closes, printed or not. */

const PTL = {W:1000, ROWH:34, AXH:32, title:null};
const PTL_MONTH = ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"];

/** The filters in force, in words: names for projects and people rather than their
 *  identifiers, because this is read on paper by somebody who cannot hover over it. */
function ptlFilters(){
  const M = S.model, out = [];
  for (const [k, set] of Object.entries(S.f)){
    if (!set.size) continue;
    const name = v => k === "proj" ? ((M.projects[v] || {}).project_name || v)
                    : k === "pers" ? ((M.people[v] || {}).person_name || v) : v;
    out.push(`${FILTER_LABEL[k] || k}: ${[...set].map(name).join(", ")}`);
  }
  return out;
}

/** The print, as HTML: the table whose head repeats, and the key after it. */
function timelinePrintHTML(pids){
  const M = S.model, C = S.calc;
  const rows = pids.filter(p => M.projects[p]);
  let lo = Infinity, hi = -Infinity;
  for (const p of rows){
    const pr = M.projects[p];
    if (pr.start_date) lo = Math.min(lo, pr.start_date.getTime());
    if (pr.end_date) hi = Math.max(hi, pr.end_date.getTime());
  }
  if (!rows.length || !isFinite(lo) || !isFinite(hi)) return "";
  // Whole months either side, so the scale starts and ends on a month's edge.
  const a = new Date(lo), z = new Date(hi);
  const t0 = Date.UTC(a.getUTCFullYear(), a.getUTCMonth(), 1);
  const t1 = Date.UTC(z.getUTCFullYear(), z.getUTCMonth() + 1, 1);
  const W = PTL.W, x = t => ((t - t0) / (t1 - t0)) * W;
  const nM = (z.getUTCFullYear() - a.getUTCFullYear()) * 12 + z.getUTCMonth() - a.getUTCMonth() + 1;
  const perM = W / nM;
  const f = v => v.toFixed(1);
  const tNow = today().getTime(), nowOn = tNow >= t0 && tNow < t1;
  const yearLines = [];
  for (let y = a.getUTCFullYear() + 1; Date.UTC(y, 0, 1) < t1; y++) yearLines.push(x(Date.UTC(y, 0, 1)));

  /* THE SCALE, in the head: the years, and the months under them where a month is wide
     enough to name - quarters where it is not, the years alone where neither is. */
  const ax = [`<svg viewBox="0 0 ${W} ${PTL.AXH}" preserveAspectRatio="xMidYMid meet" role="img" `
    + `aria-label="Years and months">`];
  for (let y = a.getUTCFullYear(); Date.UTC(y, 0, 1) < t1; y++){
    const s = Math.max(t0, Date.UTC(y, 0, 1)), e = Math.min(t1, Date.UTC(y + 1, 0, 1));
    const xs = x(s), xe = x(e);
    // Named only where its stretch has room for the name - a year with two months on the
    // scale would print '2031' half off the page.
    if (xe - xs >= 34) ax.push(`<text class="pa-yr" x="${f((xs + xe) / 2)}" y="12" text-anchor="middle">${y}</text>`);
  }
  for (const xx of yearLines) ax.push(`<line class="pa-ystrong" x1="${f(xx)}" y1="0" x2="${f(xx)}" y2="${PTL.AXH}"/>`);
  for (let i = 0; i < nM; i++){
    const mi = (a.getUTCMonth() + i) % 12, xs = i * perM;
    if (mi !== 0) ax.push(`<line class="pa-tick" x1="${f(xs)}" y1="${PTL.AXH - (mi % 3 ? 4 : 7)}" `
      + `x2="${f(xs)}" y2="${PTL.AXH}"/>`);
    if (perM >= 13)
      ax.push(`<text class="pa-mo" x="${f(xs + perM / 2)}" y="${PTL.AXH - 6}" text-anchor="middle">${PTL_MONTH[mi]}</text>`);
    else if (perM * 3 >= 16 && mi % 3 === 0)
      ax.push(`<text class="pa-mo" x="${f(xs + perM * 1.5)}" y="${PTL.AXH - 6}" text-anchor="middle">Q${mi / 3 + 1}</text>`);
  }
  if (nowOn) ax.push(`<path class="pa-now" d="M${f(x(tNow) - 4)} ${PTL.AXH - 9} h8 l-4 6 z"/>`);
  ax.push(`</svg>`);

  /* ONE DRAWING PER PROJECT, on the same scale as the head - so each row can be kept
     whole, and the years above line up with the bands below on every page. */
  let wmax = 0;
  for (const p of rows) for (const s of (M.periods[p] || [])) wmax = Math.max(wmax, num(s.weight) || 0);
  wmax = wmax || 1;
  const perUsed = new Set(), hlUsed = new Set(), H = PTL.ROWH;
  const body = rows.map(p => {
    const pr = M.projects[p];
    const months = (pr.start_date && pr.end_date)
      ? (pr.end_date.getUTCFullYear() - pr.start_date.getUTCFullYear()) * 12
        + (pr.end_date.getUTCMonth() - pr.start_date.getUTCMonth()) + 1 : 0;
    const g = [`<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="xMidYMid meet" role="img" `
      + `aria-label="${att(`${pr.project_name || p}: its periods and milestones`)}">`];
    for (const xx of yearLines) g.push(`<line class="pb-year" x1="${f(xx)}" y1="0" x2="${f(xx)}" y2="${H}"/>`);
    for (const s of (M.periods[p] || [])){
      if (!s.period_start || !s.period_end) continue;
      const x0 = x(s.period_start.getTime()), x1 = x(s.period_end.getTime() + DAY);
      const w = Math.max(1.2, x1 - x0 - 0.8);
      const look = periodBandStyle(s, wmax);
      if (look.hl) perUsed.add(look.hl);
      g.push(`<rect class="pb-band" x="${f(x0)}" y="12" width="${f(w)}" height="${H - 15}" rx="1.5" `
        + `style="${look.style}"/>`);
      const dk = !look.hl || HIGHLIGHT_PALE.has(look.hl) ? " dk" : "";
      if (w > s.period_name.length * 5.4 + 8)
        g.push(`<text class="pb-lab${dk}" x="${f(x0 + w / 2)}" y="${f(12 + (H - 15) / 2 + 3.6)}" `
          + `text-anchor="middle">${esc(s.period_name)}</text>`);
    }
    for (const [nm, dates] of Object.entries(M.milestones[p] || {}))
      for (const d of dates){
        if (!d) continue;
        const xx = x(d.getTime()), key = KEY_MILESTONES.has(nm);
        const hl = (M.msHighlight[p] || {})[`${nm}|${ymd(d)}`] || "";
        if (hl) hlUsed.add(hl);
        const w_ = (key || hl) ? 5.5 : 4.2, h_ = (key || hl) ? 9 : 7.5;
        g.push(`<polygon class="pb-ms${key ? " key" : ""}${hl ? " hl-" + hl : ""}" points="${f(xx - w_)},1.5 `
          + `${f(xx + w_)},1.5 ${f(xx)},${f(1.5 + h_)}"/>`);
      }
    if (nowOn) g.push(`<line class="pb-now" x1="${f(x(tNow))}" y1="0" x2="${f(x(tNow))}" y2="${H}"/>`);
    g.push(`</svg>`);
    const sub = [p, pr.project_type, pr.clinical_phase].filter(Boolean).join(" · ");
    return `<tr><td class="ptl-name"><div class="pn">${esc(pr.project_name || p)}</div>`
      + `<div class="ps">${esc(sub)}</div><div class="ps">${ymd(pr.start_date)} → ${ymd(pr.end_date)}`
      + `${months ? ` · ${months} mo` : ""}</div></td><td class="ptl-bars">${g.join("")}</td></tr>`;
  }).join("");

  const filters = ptlFilters();
  const total = Object.keys(M.projects).length;
  const stamp = new Date(), tz = -stamp.getTimezoneOffset() / 60;
  const when = `${ymd(new Date(stamp.getTime() - stamp.getTimezoneOffset() * 60000))} `
    + `${String(stamp.getHours()).padStart(2, "0")}:${String(stamp.getMinutes()).padStart(2, "0")} `
    + `(GMT${tz >= 0 ? "+" : ""}${tz})`;
  const meta = `<b>${rows.length}</b> of ${total} project${total === 1 ? "" : "s"} · `
    + (filters.length ? `Filters — ${esc(filters.join("; "))}` : "No filters — every project in the plan")
    + ` · ${ymd(new Date(t0))} to ${ymd(new Date(t1 - DAY))}`
    + (nowOn ? ` · ▼ today, ${todayLabel()}` : "");
  const head = `<tr><th colspan="2" class="ptl-head"><div class="ptl-title"><span>Project timeline</span>`
    + `<span class="ptl-file">${esc(S.fileName || "")} · printed ${esc(when)}</span></div>`
    + `<div class="ptl-meta">${meta}</div></th></tr>`
    + `<tr class="ptl-axisrow"><th class="ptl-name">Project</th><th class="ptl-axis">${ax.join("")}</th></tr>`;

  // The key, once, after the last row: what a colour, a triangle and the dashed line are.
  const seen = new Set();
  for (const p of rows) for (const s of (M.periods[p] || [])) seen.add(s.period_name);
  const sw = (style, cls) => `<svg class="pk-sw${cls ? " " + cls : ""}" viewBox="0 0 16 10"><rect x="0" y="1" `
    + `width="16" height="8" rx="1.5" style="${style}"/></svg>`;
  const tri = cls => `<svg class="pk-sw" viewBox="0 0 16 10"><polygon class="pb-ms${cls ? " " + cls : ""}" `
    + `points="3,0.5 13,0.5 8,9.5"/></svg>`;
  const key = [`<span>${sw(`fill:${PERIOD_GRAY}`)}period — gray where no colour is set, darker for a `
    + `higher period weight</span>`]
    .concat(HIGHLIGHT_WORDS.filter(t => perUsed.has(t)).map(t =>
      `<span>${sw(`fill:${HIGHLIGHT_FILL[t]}`)}${esc(M.perHlLabels[t] || t)} period</span>`))
    .concat([`<span>${tri("")}milestone</span>`, `<span>${tri("key")}DB lock — sets a period boundary</span>`])
    .concat(HIGHLIGHT_WORDS.filter(t => hlUsed.has(t)).map(t =>
      `<span>${tri("hl-" + t)}${esc(M.hlLabels[t] || t)}</span>`))
    .concat(nowOn ? [`<span><svg class="pk-sw" viewBox="0 0 16 10"><line class="pb-now" x1="8" y1="0" `
      + `x2="8" y2="10"/></svg>today</span>`] : []);
  return `<div class="ptl"><table class="ptl-t"><colgroup><col class="c1"><col class="c2"></colgroup>`
    + `<thead>${head}</thead><tbody>${body}</tbody></table>`
    + `<div class="ptl-key"><b>Key</b> ${key.join("")}`
    + `<span class="ptl-periods">Periods on this print: ${esc([...CLINICAL_PERIODS, ...OTHER_PERIODS]
        .filter(n => seen.has(n)).join(", ") || "none")}</span></div></div>`;
}

/* The page for this print only: landscape, on whatever paper the dialog is set to, with
   the page number at the foot - put in the head while printing and taken out after. */
const PTL_PAGE = "@page{size:landscape;margin:9mm 9mm 11mm;"
  + "@bottom-left{content:'PRAP — Project timeline';font:7pt sans-serif;color:#6b6b70}"
  + "@bottom-right{content:'Page ' counter(page) ' of ' counter(pages);font:7pt sans-serif;color:#6b6b70}}";

/** Get the print ready - the layout in the page, landscape set, the file's name offered -
 *  without opening the dialog. Separate so the dialog is the only thing printTimeline()
 *  adds, and so what it prints can be looked at without a printer. */
function preparePrintTimeline(){
  ptlCleanup();
  const pids = activeProjects().slice().sort(byRank);
  const html = pids.length ? timelinePrintHTML(pids) : "";
  if (!html) return false;
  let root = el("printroot");
  if (!root){
    root = document.createElement("div");
    root.id = "printroot";
    document.body.appendChild(root);
  }
  root.innerHTML = html;
  const st = document.createElement("style");
  st.id = "ptlpage";
  st.textContent = PTL_PAGE;
  document.head.appendChild(st);
  document.body.classList.add("ptl-printing");
  // 'Save as PDF' offers the page's title as the file's name.
  PTL.title = document.title;
  const d = new Date(Date.now() - new Date().getTimezoneOffset() * 60000);
  document.title = `Project timeline ${ymd(d)} - ${fileBase(S.fileName, "PRAP")}`;
  return true;
}

/** Everything put back: the screen never shows the print layout, and a later Ctrl+P of
 *  the page itself is not landscape because this one was. */
function ptlCleanup(){
  document.body.classList.remove("ptl-printing");
  const st = el("ptlpage");
  if (st) st.remove();
  const root = el("printroot");
  if (root) root.innerHTML = "";
  if (PTL.title !== null){ document.title = PTL.title; PTL.title = null; }
}

function printTimeline(){
  if (!S.model) return;
  if (!preparePrintTimeline()){
    showBanner("bad", "Nothing to print — no project matches the current filters, or the "
      + "projects that do carry no dates. Reset the filters, or give the projects their dates.");
    return;
  }
  window.addEventListener("afterprint", ptlCleanup, {once:true});
  window.print();
}
