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

   PRINTED FROM A DOCUMENT OF ITS OWN (R-74). The first version laid the print out inside
   the page, hid everything else for print, and put the page back on 'afterprint'. In
   Chrome and Edge that event fires as soon as the preview has first been drawn - while
   the dialog is still open - so the page was put back under the dialog, and the next time
   the preview was drawn (a setting changed, or Save pressed) it was drawn from the whole
   Overall tab. So the timeline is now written into a frame of its own, out of sight,
   holding nothing else - its own styles, its own landscape page, its own title - and the
   frame is printed. Nothing about the page on screen is touched, so there is nothing to
   put back and nothing for a redrawn preview to find. The frame stays until the next print
   replaces what is in it. */

const PTL = {W:1000, ROWH:34, AXH:32,
  // The one call that opens the dialog, kept apart so a test can look at the document
  // instead of printing it.
  print: w => { w.focus(); w.print(); }};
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
  if (!rows.length) return "";
  /* OVER THE HORIZON, as the timeline on screen is drawn (R-82): the scale is the horizon's
     months, a band or a marker outside them is not printed and one across an edge stops at
     it. The dates under each name stay the project's own. */
  const [a, z] = horizonDates();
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
      const b0 = Math.max(t0, s.period_start.getTime()), b1 = Math.min(t1, s.period_end.getTime() + DAY);
      if (b1 <= b0) continue;                              // outside the horizon (R-82)
      const x0 = x(b0), x1 = x(b1);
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
        if (!d || d.getTime() < t0 || d.getTime() >= t1) continue;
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

/* The print's own page: landscape on whatever paper the dialog is set to, the page number
   at the foot. In the print's document, so it applies to nothing else. */
const PTL_PAGE = "@page{size:landscape;margin:9mm 9mm 11mm;"
  + "@bottom-left{content:'PRAP — Project timeline';font:7pt sans-serif;color:#6b6b70}"
  + "@bottom-right{content:'Page ' counter(page) ' of ' counter(pages);font:7pt sans-serif;color:#6b6b70}}";

/* The print's own styles - in its document and nowhere else. The light theme's colours
   whatever the screen is in, printed as they are rather than left out to save ink: a
   period's colour is information here. */
const PTL_CSS = `
:root{color-scheme:light;--crit:#d70015;
 --hl-red:#d70015;--hl-orange:#e06c00;--hl-yellow:#e8c100;--hl-lime:#7cb518;
 --hl-green:#1d7a35;--hl-teal:#00897b;--hl-cyan:#14b8d4;--hl-blue:#0066cc;
 --hl-navy:#1f2f86;--hl-purple:#7b3fbf;--hl-magenta:#c2188f;--hl-pink:#f37fb2;--hl-brown:#8d5524}
*{box-sizing:border-box}
html,body{margin:0;padding:0;background:#fff}
body{color:#1d1d1f;font:9pt/1.3 -apple-system,BlinkMacSystemFont,"Segoe UI","Malgun Gothic",
 "Apple SD Gothic Neo","Noto Sans KR",Roboto,Helvetica,Arial,sans-serif;
 -webkit-print-color-adjust:exact;print-color-adjust:exact}
.ptl-t{width:100%;border-collapse:collapse;table-layout:fixed}
.ptl-t col.c1{width:58mm}
.ptl-t thead{display:table-header-group}
.ptl-t tr{break-inside:avoid;page-break-inside:avoid}
.ptl-head{text-align:left;font-weight:400;padding:0 0 1.6mm;border-bottom:.35mm solid #1d1d1f}
.ptl-title{display:flex;align-items:baseline;gap:4mm}
.ptl-title > span:first-child{font-size:13pt;font-weight:700}
.ptl-file{margin-left:auto;font-size:7pt;color:#6b6b70}
.ptl-meta{font-size:7.5pt;color:#3c3c43;margin-top:.8mm}
.ptl-axisrow th{padding:0;border-bottom:.3mm solid #8e8e93;vertical-align:bottom}
.ptl-axisrow th.ptl-name{font-size:7.5pt;font-weight:650;color:#3c3c43;text-align:left;padding:0 2mm 1mm 0}
.ptl-t td{padding:0;border-bottom:.2mm solid #e3e3e8;vertical-align:middle}
.ptl-t tbody tr:nth-child(even) td{background:#f5f5f8}
.ptl-name{text-align:left;padding:1mm 2.5mm 1mm 0 !important;border-right:.2mm solid #d1d1d6}
.ptl-name .pn{font-size:8.3pt;font-weight:650;line-height:1.2;overflow-wrap:anywhere}
.ptl-name .ps{font-size:6.6pt;color:#56565c;line-height:1.25;font-variant-numeric:tabular-nums}
.ptl-bars svg,.ptl-axis svg{display:block;width:100%;height:auto}
.ptl-axis svg{margin-bottom:.2mm}
.pa-yr{font-size:12px;font-weight:700;fill:#1d1d1f}
.pa-mo{font-size:9.5px;fill:#6b6b70}
.pa-ystrong{stroke:#8e8e93;stroke-width:1}
.pa-tick{stroke:#aeaeb2;stroke-width:.8}
.pa-now{fill:#d70015}
.pb-year{stroke:#d1d1d6;stroke-width:1}
.pb-band{stroke:#fff;stroke-width:.6}
/* No halo: on paper the band's colour is flat and a label reads on it without one - and a
   halo is the text drawn twice, which is what a search or a copy of the PDF then finds. */
.pb-lab{font-size:10.5px;font-weight:620;fill:#fff}
.pb-lab.dk{fill:#1d1d1f}
.pb-ms{fill:#1d1d1f;stroke:#fff;stroke-width:.8}
.pb-ms.key{fill:var(--crit)}
.pb-ms.hl-red{fill:var(--hl-red)}.pb-ms.hl-orange{fill:var(--hl-orange)}.pb-ms.hl-yellow{fill:var(--hl-yellow)}
.pb-ms.hl-lime{fill:var(--hl-lime)}.pb-ms.hl-green{fill:var(--hl-green)}.pb-ms.hl-teal{fill:var(--hl-teal)}
.pb-ms.hl-cyan{fill:var(--hl-cyan)}.pb-ms.hl-blue{fill:var(--hl-blue)}.pb-ms.hl-navy{fill:var(--hl-navy)}
.pb-ms.hl-purple{fill:var(--hl-purple)}.pb-ms.hl-magenta{fill:var(--hl-magenta)}.pb-ms.hl-pink{fill:var(--hl-pink)}
.pb-ms.hl-brown{fill:var(--hl-brown)}
.pb-now{stroke:#d70015;stroke-width:1.2;stroke-dasharray:3 2.5}
.ptl-key{display:flex;flex-wrap:wrap;align-items:center;gap:1.2mm 4mm;margin-top:3mm;font-size:7pt;
 color:#3c3c43;break-inside:avoid}
.ptl-key > span{display:inline-flex;align-items:center;gap:1.2mm}
.ptl-key .pk-sw{width:6mm;height:3.8mm;flex:none}
.ptl-periods{flex-basis:100%;color:#6b6b70}
`;

/** The whole document that is printed: the timeline, its styles, its landscape page, and a
 *  title - which 'Save as PDF' offers as the file's name. Empty where there is nothing to
 *  print. */
function timelinePrintDocument(pids){
  const body = pids && pids.length ? timelinePrintHTML(pids) : "";
  if (!body) return "";
  const d = new Date(Date.now() - new Date().getTimezoneOffset() * 60000);
  const title = `Project timeline ${ymd(d)} - ${fileBase(S.fileName, "PRAP")}`;
  /* Closing tags written with an escaped slash - the same string to the browser, but never
     the page's own closing html tag as text in its script, where a tool that looks for the
     page's end (tools/build_demo.py puts the demo's data there) would find it first. */
  return `<!doctype html><html lang="en"><head><meta charset="utf-8">`
    + `<meta name="color-scheme" content="light"><title>${esc(title)}<\/title>`
    + `<style>${PTL_CSS}${PTL_PAGE}<\/style><\/head><body>${body}<\/body><\/html>`;
}

/** The frame the print is made from: out of sight and out of the way - no size, not
 *  focusable, not read out - but laid out, which a frame that is display:none is not. */
function ptlFrame(){
  let fr = el("ptlframe");
  if (!fr){
    fr = document.createElement("iframe");
    fr.id = "ptlframe";
    fr.title = "Project timeline, laid out for printing";
    fr.setAttribute("aria-hidden", "true");
    fr.tabIndex = -1;
    fr.style.cssText = "position:fixed;left:0;bottom:0;width:0;height:0;border:0;"
      + "visibility:hidden;pointer-events:none";
    document.body.appendChild(fr);
  }
  return fr;
}

function printTimeline(){
  if (!S.model) return;
  // The projects the timeline on screen draws: in view, and reaching into the horizon (R-82).
  const html = timelinePrintDocument(activeProjects().filter(projReaches).sort(byRank));
  if (!html){
    showBanner("bad", "Nothing to print — no project matches the current filters inside the "
      + "horizon. Reset the filters, or press Expand to all projects.");
    return;
  }
  const fr = ptlFrame(), doc = fr.contentDocument;
  doc.open();
  doc.write(html);
  doc.close();
  PTL.print(fr.contentWindow);
}
