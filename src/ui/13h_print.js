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

const PTL = {W:1000, AXH:32,
  // A row's band, and one line of names above or under it (R-85).
  BAND:19, LANE:11,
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

/* The print's type, named once: its styles use it, and the names on a row are measured in
   it, so they can be laid out not to run into one another (R-85). */
const PTL_FONT = `-apple-system,BlinkMacSystemFont,"Segoe UI","Malgun Gothic","Apple SD Gothic Neo",`
  + `"Noto Sans KR",Roboto,Helvetica,Arial,sans-serif`;
let ptlCtx = null;
/** How wide a name is drawn on a row, in the drawing's own units - measured where the
 *  browser can, and otherwise reckoned generously from its letters. */
function ptlTextW(s, px, weight){
  s = String(s ?? "");
  try {
    if (ptlCtx === null) ptlCtx = document.createElement("canvas").getContext("2d") || false;
    if (ptlCtx){
      ptlCtx.font = `${weight} ${px}px ${PTL_FONT}`;
      return ptlCtx.measureText(s).width * 1.05 + 1;
    }
  } catch (e) { ptlCtx = false; }
  let n = 0;
  for (const c of s) n += (c.codePointAt(0) >= 0x2e80 ? 1.05 : 0.62) * px;
  return n + 1;
}

/** Lines for names that must not overlap: each name, taken from the left, goes on the
 *  first line where it clears the one before it by `gap`; a new line where it clears none.
 *  Sets each item's `lane`; returns how many lines there are. */
function ptlLanes(items, gap){
  const ends = [];
  for (const it of items){
    let k = ends.findIndex(e => e + gap <= it.l);
    if (k < 0){ k = ends.length; ends.push(0); }
    ends[k] = it.r;
    it.lane = k;
  }
  return ends.length;
}

/** A project's status beside its name on paper (R-85), as on screen (R-79): outlined, with
 *  a dot, in the light theme's colour for it. Nothing where there is no status. */
function ptlStatus(pid){
  const st = String(((S.model.projects[pid] || {}).status) ?? "").trim();
  return st ? `<span class="pst ${statusKind(st)}">${esc(st)}</span>` : "";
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
  const perUsed = new Set(), hlUsed = new Set();
  const LH = PTL.LANE, BH = PTL.BAND, wIn = s => ptlTextW(s, 10.5, 620), wOut = s => ptlTextW(s, 9, 560);
  const body = rows.map(p => {
    const pr = M.projects[p];
    const months = (pr.start_date && pr.end_date)
      ? (pr.end_date.getUTCFullYear() - pr.start_date.getUTCFullYear()) * 12
        + (pr.end_date.getUTCMonth() - pr.start_date.getUTCMonth()) + 1 : 0;

    /* WHAT THE ROW HOLDS, before any of it is drawn (R-85): the bands, the milestones, and
       every name - a band's inside it where it fits, under it where it does not; a
       milestone's above its triangle. A name that would run into another goes up (or, for
       a band, down) a line, so no two names on the paper overlap and none is left out. */
    const bands = [], ms = [], under = [];
    for (const s of (M.periods[p] || [])){
      if (!s.period_start || !s.period_end) continue;
      const b0 = Math.max(t0, s.period_start.getTime()), b1 = Math.min(t1, s.period_end.getTime() + DAY);
      if (b1 <= b0) continue;                              // outside the horizon (R-82)
      const x0 = x(b0), w = Math.max(1.2, x(b1) - x0 - 0.8), look = periodBandStyle(s, wmax);
      if (look.hl) perUsed.add(look.hl);
      const b = {s, x0, w, look, inside: !!s.period_name && wIn(s.period_name) + 6 <= w};
      bands.push(b);
      if (s.period_name && !b.inside){
        const tw = wOut(s.period_name), cx = x0 + w / 2;
        const l = Math.min(Math.max(0, cx - tw / 2), W - tw);
        under.push({b, cx, tw, l, r: l + tw});
      }
    }
    for (const [nm, dates] of Object.entries(M.milestones[p] || {}))
      for (const d of dates){
        if (!d || d.getTime() < t0 || d.getTime() >= t1) continue;
        const xx = x(d.getTime()), key = KEY_MILESTONES.has(nm);
        const hl = (M.msHighlight[p] || {})[`${nm}|${ymd(d)}`] || "";
        if (hl) hlUsed.add(hl);
        /* Its date with its name, short - 'final DB lock (1/31)' (R-86): the month and day
           without leading zeros, the year being the scale's. Measured as one text, in the
           name's weight, so the layout keeps every name clear of the next. */
        const md = `(${d.getUTCMonth() + 1}/${d.getUTCDate()})`;
        const tw = ptlTextW(`${nm} ${md}`, 9, key || hl ? 650 : 560);
        // From its triangle to the right; ending at it where the page would cut it off.
        const end = xx + tw > W - 1, l = end ? xx - tw : xx;
        ms.push({nm, md, xx, key, hl, tw, end, l, r: l + tw});
      }
    const nM = ptlLanes(ms.sort((u, v) => u.l - v.l || u.xx - v.xx), 4);
    const nP = ptlLanes(under.sort((u, v) => u.l - v.l), 5);
    const yT = nM ? 2 + nM * LH + 1 : 1.5, yB = yT + 10.5, yU = yB + BH + 2;
    const H = nP ? yU + nP * LH + 1 : yB + BH + 3;
    const top = k => 2 + (nM - 1 - k) * LH;                // milestone line k, 0 nearest the row

    const g = [`<svg viewBox="0 0 ${W} ${f(H)}" preserveAspectRatio="xMidYMid meet" role="img" `
      + `aria-label="${att(`${pr.project_name || p}: its periods and milestones`)}">`];
    for (const xx of yearLines) g.push(`<line class="pb-year" x1="${f(xx)}" y1="0" x2="${f(xx)}" y2="${f(H)}"/>`);
    for (const {s, x0, w, look, inside} of bands){
      g.push(`<rect class="pb-band" x="${f(x0)}" y="${f(yB)}" width="${f(w)}" height="${BH}" rx="1.5" `
        + `style="${look.style}"/>`);
      const dk = !look.hl || HIGHLIGHT_PALE.has(look.hl) ? " dk" : "";
      if (inside)
        g.push(`<text class="pb-lab${dk}" x="${f(x0 + w / 2)}" y="${f(yB + BH / 2 + 3.6)}" `
          + `text-anchor="middle">${esc(s.period_name)}</text>`);
    }
    if (nowOn) g.push(`<line class="pb-now" x1="${f(x(tNow))}" y1="0" x2="${f(x(tNow))}" y2="${f(H)}"/>`);
    // The lines from a name to what it names - under the names, which are drawn on a patch
    // of the row's own colour, so a line passing behind another name stops at it.
    for (const m of ms) g.push(`<line class="pb-lead" x1="${f(m.xx)}" y1="${f(top(m.lane) + LH - 1)}" `
      + `x2="${f(m.xx)}" y2="${f(yT + 1)}"/>`);
    for (const u of under) g.push(`<line class="pb-lead" x1="${f(u.cx)}" y1="${f(yB + BH)}" `
      + `x2="${f(u.cx)}" y2="${f(yU + u.lane * LH + 1)}"/>`);
    for (const m of ms){
      const w_ = (m.key || m.hl) ? 5.5 : 4.2, h_ = (m.key || m.hl) ? 9 : 7.5;
      g.push(`<polygon class="pb-ms${m.key ? " key" : ""}${m.hl ? " hl-" + m.hl : ""}" points="${f(m.xx - w_)},${f(yT)} `
        + `${f(m.xx + w_)},${f(yT)} ${f(m.xx)},${f(yT + h_)}"/>`);
    }
    for (const m of ms){
      const y0 = top(m.lane);
      g.push(`<rect class="pb-lbg" x="${f(m.l - 1.5)}" y="${f(y0 + 0.5)}" width="${f(m.tw + 3)}" height="${LH - 1}"/>`
        + `<text class="pb-mn${m.key ? " key" : ""}${m.hl ? " hl" : ""}" x="${f(m.xx)}" y="${f(y0 + 8.4)}"`
        + `${m.end ? ` text-anchor="end"` : ""}>${esc(m.nm)} <tspan class="pb-md">${m.md}</tspan></text>`);
    }
    for (const u of under){
      const y0 = yU + u.lane * LH;
      g.push(`<rect class="pb-lbg" x="${f(u.l - 1.5)}" y="${f(y0 + 0.5)}" width="${f(u.tw + 3)}" height="${LH - 1}"/>`
        + `<text class="pb-lab out" x="${f(u.l + u.tw / 2)}" y="${f(y0 + 8.4)}" text-anchor="middle">`
        + `${esc(u.b.s.period_name)}</text>`);
    }
    g.push(`</svg>`);
    const sub = [p, pr.project_type, pr.clinical_phase].filter(Boolean).join(" · ");
    return `<tr><td class="ptl-name"><div class="pn">${esc(pr.project_name || p)}${ptlStatus(p)}</div>`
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
    + `higher period weight; its name under it where it is too short to hold it</span>`]
    .concat(HIGHLIGHT_WORDS.filter(t => perUsed.has(t)).map(t =>
      `<span>${sw(`fill:${HIGHLIGHT_FILL[t]}`)}${esc(M.perHlLabels[t] || t)} period</span>`))
    .concat([`<span>${tri("")}milestone — its name and date (month/day) above it</span>`,
      `<span>${tri("key")}DB lock — sets a period boundary</span>`])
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
body{color:#1d1d1f;font:9pt/1.3 ${PTL_FONT};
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
/* The names laid out round a row (R-85): a milestone's above its triangle, a band's under
   it where it is too narrow to hold it - each on a patch of the row's own colour, so the
   line to another name stops behind it rather than running through it. */
.pb-lab.out{font-size:9px;font-weight:560;fill:#3c3c43}
.pb-mn{font-size:9px;font-weight:560;fill:#3c3c43}
.pb-mn.hl{font-weight:650;fill:#1d1d1f}
.pb-mn.key{font-weight:650;fill:var(--crit)}
/* The milestone's date beside its name (R-86): the same type, so it measures as one text,
   in a quieter ink. */
.pb-md{fill:#6b6b70}
.pb-lbg{fill:#fff}
.ptl-t tbody tr:nth-child(even) .pb-lbg{fill:#f5f5f8}
.pb-lead{stroke:#9a9aa0;stroke-width:.6}
/* The status beside a name, as on screen (R-79): outlined, with a dot. */
.pst{display:inline-block;font-size:6.4pt;font-weight:650;line-height:1.3;white-space:nowrap;
 border:.2mm solid currentColor;border-radius:4mm;padding:0 1.3mm 0 1.1mm;margin-left:1.6mm;
 vertical-align:.25mm}
.pst::before{content:"";display:inline-block;width:1.2mm;height:1.2mm;border-radius:50%;
 background:currentColor;margin-right:.8mm;vertical-align:.25mm}
.pst.pl{color:#0066cc}.pst.ac{color:#248a3d}.pst.oh{color:#8a4f00}.pst.co,.pst.ot{color:#56565c}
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
