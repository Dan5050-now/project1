/* ============================================================ 9. charts */

/* Every measurement the charts are drawn to, in one place.
 *
 * These used to be five separate lines of bare numbers spread through the file, and two
 * of them - the project stack and the person stack - carried IDENTICAL geometry that had
 * to be kept in step by hand. Changing the height of one stacked chart and forgetting
 * the other is the kind of mistake that looks like a rendering bug.
 *
 * They are SVG user units, not pixels. Each chart declares a viewBox of exactly these
 * dimensions and the browser scales it to whatever width the panel has, so a number here
 * changes the SHAPE of a chart, never its size on screen. `Wmin`/`Wbase`/`Wper` are for
 * the charts whose width grows with the horizon: W = max(Wmin, Wbase + months * Wper).
 * The four `pad` values are the margins around the plotting area - L for the value axis
 * (and, on the Gantt, the project names), B for the month axis, T for the unit label,
 * R for the threshold labels that sit outside the plot. */
const CHART = {
  // One row per project. The label gutter is what a single-project view does not need,
  // so it has its own pair: the whole gutter goes to the bands instead. 250 rather than
  // the 220 it was: the line under each name - "2025-09-01 -> 2027-02-28 · 18 months" -
  // is about 215 units long, and at 220 it lost its first digit off the left edge (R-67).
  // padTAxis is the top margin when the years are not in the drawing but in the bar
  // that stays above it (R-68): only the milestone markers need room up there then.
  gantt:  {W:1180, padT:34, padTAxis:14, padR:14, foot:30,
           rowh:42, rowhSingle:74, padL:290, padLSingle:26},   // padL 250 -> 290: room for the status (R-79)
  // One line per project or person across the horizon.
  lines:  {Wmin:720, Wbase:96, Wper:46, H:300, padL:62, padR:16, padT:24, padB:46},
  // Stacked months - drawn TWICE, by project and by person, to the same geometry.
  // `headroom` lifts the top of the scale clear of the tallest stack.
  stack:  {Wmin:700, Wbase:90, Wper:74, H:600, padL:62, padR:14, padT:30, padB:52,
           headroom:1.08},
  /* The two UTILISATION charts - one project against the portfolio average, and one
     person against both thresholds. Both label their reference lines down the right,
     which is what the wide padR is for and why they are not `stack`.

     THEY GROW WITH THE HORIZON, like every other chart here. They used to be a fixed
     1080 wide, which is fine at the default two years and unreadable past it: five
     years is sixty columns in 790px of plot, thirteen pixels each, and a three-letter
     month does not fit in thirteen pixels - so the axis ran its labels into one another
     and the chart stopped being readable exactly where a long plan most needs reading.
     Wper is the plot width each month is guaranteed; past the point where the panel can
     show them all, the panel scrolls, which is what every other chart on the page
     already does. Wper is 32 rather than a rounder number for one reason: at the default
     24-month horizon it comes to less than Wmin on both charts, so the two-year view -
     the one almost every reader opens on - is EXACTLY the width it has always been, and
     this change is visible only on the long plans that needed it. */
  single: {Wmin:1080, Wper:32, H:300, padL:62, padR:230, padT:26, padB:44},
  strip:  {Wmin:1080, Wper:32, H:300, padL:62, padR:175, padT:26, padB:44},
};

/** How wide a chart has to be to give every month `K.Wper` of plot area. */
const chartW = (K, n) => Math.max(K.Wmin, K.padL + K.padR + Math.max(1, n) * K.Wper);

/* THE ROOM A CHART IS DRAWN INTO (R-67).
 *
 * A viewBox scales its whole drawing to the box, text included. While the page stopped
 * at 1400px that was a gentle 1.1x; across a full 1920px window it is 1.6x, and an axis
 * label designed at 11.5px came out at 18px on a chart half as tall again as the screen
 * wanted. So a chart is drawn to the width it will actually have, whenever that is MORE
 * than it needs: the extra width goes to the plot - wider months, longer bands - and the
 * text stays the size it was designed at. min-width stays the chart's own natural width,
 * so a narrower window still scrolls rather than squeezes, exactly as before.
 *
 * Measured once per pane render from the page column, less the panel's padding and the
 * gutter a vertical scrollbar takes; withRoom() lends a different figure to something
 * drawn somewhere narrower, such as the card dialog. */
let CHART_ROOM = 0;
const fitW = W => Math.max(W, Math.floor(CHART_ROOM) || 0);
function measureRoom(){
  const w = document.querySelector(".wrap");
  if (!w || !w.clientWidth) return;
  const cs = getComputedStyle(w), root = getComputedStyle(document.documentElement);
  const pad = parseFloat(root.getPropertyValue("--panel-px")) || 20;
  CHART_ROOM = w.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight)
    - 2 * pad - 18;
}
function withRoom(px, fn){
  const was = CHART_ROOM;
  CHART_ROOM = px;
  try { return fn(); } finally { CHART_ROOM = was; }
}

/* WHICH SERIES A MARK BELONGS TO.
 *
 * A stack of twenty bands in twenty shades of the same palette is readable as a total and
 * unreadable as a series: picking one project out of it by colour alone means holding a
 * swatch in your head while your eye runs down sixty months. So every mark carries the id
 * of the series that drew it, and so does its legend entry, and clicking the entry dims
 * everything that is not that series.
 *
 * The key is an id, not a label - project ids, person ids, or a period name on the Gantt -
 * because ids are what the rest of the app already keys on and two projects may share a
 * name. Ids from different namespaces (PRJ-, PSN-, period names) never collide, which is
 * what lets ONE click carry across the several charts on a tab: the trend lines, the
 * stack and the timeline all mean the same project by the same key, so picking a project
 * in the legend of one highlights it in all of them. That is the whole point - the
 * question "where is this project" is asked of the tab, not of one chart.
 *
 * A mark may belong to TWO series at once, which is why there is a second key. A band on
 * the timeline is a period OF a project: picking "Conduct" should light the conduct band
 * of every project, and picking one project should light that project's whole row. One
 * key cannot say both, so the band carries the period as `data-s` - the key its own
 * legend offers - and the project as `data-s2`, which only a pick made elsewhere on the
 * tab ever asks for.
 *
 * `sKey` goes on the marks, `sLeg` on the legend entry that picks them. The legend entry
 * is a real button: focusable and operable from the keyboard, because a control that only
 * answers to a mouse is not a control (D-04). */
const sKey = (k, k2) => ` data-s="${att(String(k))}"`
  + (k2 === undefined || k2 === null ? "" : ` data-s2="${att(String(k2))}"`);
const sLeg = k => ` data-s="${att(String(k))}" tabindex="0" role="button" aria-pressed="false"`
  + ` title="Click to highlight this one; click again to bring the rest back"`;

/* WHICH PERIOD OF THE PROJECT A MONTH FALLS IN, for the pop-ups.
 *
 * Every figure on this page is standard FTE x PERIOD WEIGHT x the month the project ran,
 * so the period is the row of the plan that decided the size of what is being hovered
 * over - and it was the one thing the pop-ups did not say. A reader who thought a month
 * looked heavy had to leave the chart, find the project, and read its periods to learn
 * that the month was mid-Conduct.
 *
 * Read from S.calc, which built it from the same lines the figures came from, so the
 * period named here cannot be a different one from the period the number used. A month
 * belonging to no period says so: that is V-12, a real state of a half-entered plan, and
 * "weight 1.00 by default" is worth knowing rather than hiding. */
function periodOf(pid, k){
  return (S.calc.projPeriod && S.calc.projPeriod.get(pid + "|" + k)) || null;
}

/** The period as a short trailing phrase, for a line that already names a figure. */
function periodTag(pid, k){
  const p = periodOf(pid, k);
  return p
    ? `<span class="tr"> &#183; ${esc(p.name)} &#215;${(num(p.weight) ?? 1).toFixed(2)}</span>`
    : `<span class="tr"> &#183; no period &#215;1.00</span>`;
}

/** The period as its own labelled line, for a pop-up with room for one. */
function periodLine(pid, k){
  const p = periodOf(pid, k);
  return p
    ? `Project period: <b>${esc(p.name)}</b>`
      + `<span class="tr"> &#183; weight &#215;${(num(p.weight) ?? 1).toFixed(2)}</span><br>`
    : `Project period: <span class="tr">none covers this month — weighted &#215;1.00 `
      + `by default (V-12)</span><br>`;
}

/** One row per project: period bands, milestone markers, a year grid.
 *  `opts.single` lays it out for ONE project - the heading already names it, so the row
 *  label gutter shrinks and the row itself gets the space instead. */
function chartGantt(pids, opts){
  opts = opts || {};
  const M = S.model, C = S.calc;
  if (!pids.length) return `<p class="note">No projects match the current filters.</p>`;
  // The panel now scrolls vertically as well as horizontally, so every project in the
  // filter is drawn rather than the first 20. The scroll region is what makes that
  // readable - without it the panel would simply grow down the page.
  const rows = pids.slice();
  let lo = Infinity, hi = -Infinity;
  for (const p of rows){
    const pr = M.projects[p];
    if (pr.start_date) lo = Math.min(lo, pr.start_date.getTime());
    if (pr.end_date) hi = Math.max(hi, pr.end_date.getTime());
  }
  if (!isFinite(lo) || !isFinite(hi)) return `<p class="note">These projects carry no dates.</p>`;
  /* DRAWN OVER THE HORIZON WHERE THE CALLER ASKS (R-81). The person tab's timeline and the
     person card's are cut to the months everything else beside them reports on: a band, a
     marker or a bar wholly outside `opts.window` is not drawn, and one that runs across an
     edge stops at it. The dates under each name stay the project's own, so how long it
     really runs is still said. The Overall timeline, and its print, pass no window. */
  const win = opts.window || null;
  if (win){ lo = win[0].getTime(); hi = win[1].getTime(); }
  const clip = (t0, t1) => !win ? [t0, t1]
    : t1 < lo || t0 > hi ? null : [Math.max(t0, lo), Math.min(t1, hi)];
  const span = Math.max(1, (hi - lo) / DAY);
  // One project needs no row label - the panel heading already names it, and the dates go
  // in the note - so the whole gutter goes to the bands instead.
  /* THE YEARS STAY ON SCREEN (R-68). A timeline of sixty projects scrolls inside its
     panel, and the years were drawn at the top of the drawing - so after the first
     screenful every year line was an unlabelled rule, and which one was 2028 had to be
     remembered or scrolled back up for. They are drawn instead in a bar of their own,
     above the drawing and sticky to the top of the scroll region, positioned as a share
     of the same width so it moves sideways with the chart and every label stays over its
     own line. One project's timeline is a single row with nothing to scroll past, and
     keeps its years in the drawing. */
  const axis = !opts.single;
  const K = CHART.gantt, W0 = K.W, W = fitW(W0), padT = axis ? K.padTAxis : K.padT;
  const rowh = opts.single ? K.rowhSingle : K.rowh;
  const padL = opts.single ? K.padLSingle : K.padL;
  const H = padT + rowh * rows.length + K.foot, inner = W - padL - K.padR;
  const x = t => padL + ((t - lo) / DAY / span) * inner;
  let wmax = 0;
  for (const p of rows) for (const s of (M.periods[p] || [])) wmax = Math.max(wmax, num(s.weight) || 0);
  wmax = wmax || 1;

  const hlUsed = new Set(), perUsed = new Set();
  const o = [`<svg viewBox="0 0 ${W} ${H}" class="chart" style="min-width:${W0}px" role="img" `
    + `aria-label="Project timeline: one row per project, one band per period">`];
  const years = [];
  for (let y = new Date(lo).getUTCFullYear(); y <= new Date(hi).getUTCFullYear(); y++){
    const xx = x(Date.UTC(y, 0, 1));
    if (xx >= padL){
      o.push(`<line class="grid" x1="${xx.toFixed(1)}" y1="${padT-8}" x2="${xx.toFixed(1)}" y2="${H-22}"/>`);
      if (axis) years.push([y, xx]);
      else o.push(`<text class="ax" x="${xx.toFixed(1)}" y="${padT-12}" text-anchor="middle">${y}</text>`);
    }
  }
  rows.forEach((p, i) => {
    const pr = M.projects[p], y = padT + i * rowh;
    const months = (pr.start_date && pr.end_date)
      ? (pr.end_date.getUTCFullYear()-pr.start_date.getUTCFullYear())*12
        + (pr.end_date.getUTCMonth()-pr.start_date.getUTCMonth()) + 1 : 0;
    if (!opts.single){
      const st = String(pr.status ?? "").trim();               // its status beside it (R-79)
      o.push(`<text class="rowlab" x="${padL-12}" y="${y+14}" text-anchor="end">`
        + `${esc(String(pr.project_name).slice(0,26))}`
        + (st ? `<tspan class="pstx ${statusKind(st)}" dx="7" data-tip="${att(`<b>Status: ${esc(st)}</b>`
               + `<br>The project's status, from its row on Source data (project).`)}">${esc(st)}</tspan>` : "")
        + `</text>`);
      o.push(`<text class="rowsub" x="${padL-12}" y="${y+27}" text-anchor="end">`
        + `${ymd(pr.start_date)} &#8594; ${ymd(pr.end_date)} &middot; ${months} months</text>`);
    }
    for (const s of (M.periods[p] || [])){
      if (!s.period_start || !s.period_end) continue;      // a row still being filled in
      const cut = clip(s.period_start.getTime(), s.period_end.getTime());
      if (!cut) continue;                                   // outside the window (R-81)
      const x0 = x(cut[0]), x1 = x(cut[1]);
      const w = Math.max(1.5, x1 - x0 - 2);
      const ms = monthsBetween(s.period_start, s.period_end);
      let tot = 0, n = 0;
      for (const [yy, mm] of ms){ tot += C.projMonth.get(p + "|" + monthKey(yy, mm)) || 0; n++; }
      const fte = n ? tot / n : 0;
      const look = periodBandStyle(s, wmax);
      if (look.hl) perUsed.add(look.hl);
      const tip = `<b>${esc(pr.project_name)}</b><br>${esc(s.period_name)}<br>`
        + `${ymd(s.period_start)} to ${ymd(s.period_end)}<br>period weight ${(num(s.weight)||0).toFixed(2)}`
        + `<br><b>${fte.toFixed(2)} FTE per month</b> on average across this period`
        + (look.hl ? `<br><span class="tr">${esc(M.perHlLabels[look.hl] || look.hl)} — `
                     + (look.from === "project" ? "chosen for this project"
                                                : "the default for every " + esc(s.period_name)
                                                  + " (General assumptions)") + `</span>`
                   : `<br><span class="tr">no colour chosen — drawn gray</span>`);
      // The label is dark on gray and on the pale colours, white on the strong ones: the
      // band's own colour decides which reads, so it is decided here and not in CSS.
      const dk = !look.hl || HIGHLIGHT_PALE.has(look.hl) ? " dk" : "";
      o.push(`<rect class="band${look.hl ? " hl hl-" + look.hl : ""}" x="${x0.toFixed(1)}" `
        + `y="${y+13}" width="${w.toFixed(1)}" height="${rowh-20}" style="${look.style}" rx="2" `
        + `data-tip="${att(tip)}"${sKey(s.period_name, p)}></rect>`);
      if (opts.single && w > 64)
        o.push(`<text class="bandsub${dk}" x="${(x0+w/2).toFixed(1)}" y="${(y+rowh-14).toFixed(1)}" `
          + `text-anchor="middle">${fte.toFixed(2)} FTE/mo</text>`);
      if (w > s.period_name.length * 5.7 + 12)
        o.push(`<text class="bandlab${dk}" x="${(x0+w/2).toFixed(1)}" y="${(y+rowh/2+5).toFixed(1)}" `
          + `text-anchor="middle">${esc(s.period_name)}</text>`);
    }
    /* WHEN THE SELECTED PERSON IS ON THIS PROJECT (R-65, the person tab's timeline). A
       thin bar under the period bands for each of their assignments, so the row says
       both what the project is doing and which part of it this person is part of. */
    for (const a of ((opts.assign || {})[p] || [])){
      const s0 = a.from || pr.start_date, s1 = a.to || pr.end_date;
      if (!s0 || !s1) continue;
      const cut = clip(s0.getTime(), s1.getTime());
      if (!cut) continue;
      const ax0 = x(cut[0]), ax1 = x(cut[1]);
      const tip = `<b>${esc(opts.who || "")}</b> on ${esc(pr.project_name)}<br>`
        + `${esc(a.role || "")}<br>${ymd(s0)} to ${ymd(s1)}`
        + (a.from || a.to ? "" : `<br><span class="tr">the whole project</span>`)
        + (a.weight !== null && a.weight !== undefined
            ? `<br><span class="tr">person weight ${Number(a.weight).toFixed(2)}</span>` : "");
      o.push(`<rect class="asgbar" x="${ax0.toFixed(1)}" y="${y + rowh - 6}" `
        + `width="${Math.max(2, ax1 - ax0).toFixed(1)}" height="5" rx="2" data-tip="${att(tip)}"/>`);
    }
    for (const [nm, dates] of Object.entries(M.milestones[p] || {}))
      for (const d of dates){
        if (!d || !clip(d.getTime(), d.getTime())) continue;
        const xx = x(d.getTime()), key = KEY_MILESTONES.has(nm);
        /* A highlight the user asked for BEATS the DB-lock red this chart applies by
           itself: one is a standing rule about what the milestone does to the periods,
           the other is somebody saying "look at this one". The second is the newer
           statement and the one made on purpose, so it wins - and the tooltip goes on
           saying the milestone sets a boundary, so nothing is lost by letting it. */
        const hl = (M.msHighlight[p] || {})[`${nm}|${ymd(d)}`] || "";
        if (hl) hlUsed.add(hl);
        const tip = `<b>${esc(pr.project_name)}</b><br>${esc(nm)}`
          + (key ? ` <span class="tr">&#183; sets a period boundary</span>` : "") + `<br>${ymd(d)}`
          + (hl ? `<br><span class="tr">marked ${esc(M.hlLabels[hl] || hl)}</span>` : "");
        const w_ = (key || hl) ? 6.5 : 5, h_ = (key || hl) ? 11 : 9;
        o.push(`<polygon class="ms${key ? " key" : ""}${hl ? " hl-" + hl : ""}" `
          + `points="${(xx-w_).toFixed(1)},${y+1} `
          + `${(xx+w_).toFixed(1)},${y+1} ${xx.toFixed(1)},${y+1+h_}" data-tip="${att(tip)}"></polygon>`);
      }
  });
  /* TODAY (R-65), across every row - drawn last so no band covers it. */
  const tNow = today().getTime();
  const nowOn = tNow >= lo && tNow <= hi + DAY;
  if (nowOn){
    const xx = x(tNow).toFixed(1);
    o.push(`<g class="nowmark" data-tip="${att(`<b>Today</b> &#183; ${todayLabel()}`)}">`
      + `<line class="nowln" x1="${xx}" y1="${padT - 6}" x2="${xx}" y2="${H - 22}"/>`
      + `<text class="nowlab" x="${xx}" y="${H - 8}" text-anchor="middle">Today</text></g>`);
  }
  o.push("</svg>");
  const seen = new Set();
  const leg = ['<ul class="legend">'];
  for (const p of rows) for (const s of (M.periods[p] || [])) seen.add(s.period_name);
  /* The periods are still listed by name - each entry picks that period out across the
     chart - but they share one swatch now, because they share one colour until somebody
     chooses another (R-59). The chosen colours follow, each in the words the file uses. */
  leg.push(`<li><span class="sw" style="background:${PERIOD_GRAY}"></span>period &#8212; gray `
    + `where no colour is set:</li>`);
  for (const n of [...CLINICAL_PERIODS, ...OTHER_PERIODS]) if (seen.has(n))
    leg.push(`<li class="pername"${sLeg(n)}>${esc(n)}</li>`);
  for (const t of HIGHLIGHT_WORDS) if (perUsed.has(t))
    leg.push(`<li><span class="sw" style="background:${HIGHLIGHT_FILL[t]}"></span>`
      + `${esc(M.perHlLabels[t] || t)} <span class="tr">period</span></li>`);
  leg.push('<li><span class="sw tri"></span>milestone</li>');
  leg.push('<li><span class="sw tri key"></span>DB lock &#8212; sets a period boundary</li>');
  /* Only the colours actually on this chart, each labelled with what the FILE calls it.
     Listing all thirteen when one is in use would teach a palette nobody asked about; this
     answers "what is that red triangle" and stops. */
  for (const t of HIGHLIGHT_WORDS) if (hlUsed.has(t))
    leg.push(`<li><span class="sw tri hl-${t}"></span>${esc(M.hlLabels[t] || t)}</li>`);
  if (opts.assign)
    leg.push(`<li><span class="sw asg"></span>when ${esc(opts.who || "this person")} is on it</li>`);
  if (nowOn) leg.push('<li><span class="sw now"></span>today</li>');
  leg.push('<li class="hint">darker band = higher period weight</li></ul>');
  leg.push(`<p class="note">${opts.note || `All ${rows.length} project(s) in the current filter, `
    + `scrolling in both directions inside this panel.`}</p>`);
  if (!axis) return o.join("") + leg.join("");
  const pct = v => `${(v / W * 100).toFixed(3)}%`;
  /* Today's tag reaches AWAY from the nearest year line, whose label is centred on it -
     in late autumn the tag would otherwise sit on top of the coming year's number. */
  const xNow = nowOn ? x(tNow) : 0;
  const near = years.reduce((b, [, xx]) => b === null || Math.abs(xx - xNow) < Math.abs(b - xNow)
    ? xx : b, null);
  const side = near !== null && near >= xNow ? "l" : "r";
  /* ...and CLEAR OF THAT YEAR'S NUMBER. In the weeks either side of New Year today's line
     is closer to the year's line than half the year's label is wide, so a tag starting at
     the line lands on the number whichever way it faces. Then it starts that far from the
     year's line instead: still 'Today', a few pixels out from its line. */
  const CLEAR = 19;          // half a year's label and a little air, in the drawing's units
  const at = near === null || Math.abs(near - xNow) >= CLEAR ? xNow
    : side === "l" ? near - CLEAR : near + CLEAR;
  const bar = `<div class="gaxis" style="min-width:${W0}px" aria-hidden="true">`
    + `<span class="gcol">Project</span>`
    + years.map(([y, xx]) => `<span class="gy" style="left:${pct(xx)}">${y}</span>`).join("")
    + (nowOn ? `<span class="gnow ${side}" style="left:${pct(at)}">Today</span>` : "")
    + `</div>`;
  return bar + o.join("") + leg.join("");
}

/** Monthly resource as LINES, one per series.
 *
 *  The stacked charts answer "what is the total made of"; a stack cannot answer "is this
 *  one rising or falling", because every band's baseline moves with the bands beneath it.
 *  Lines share one baseline, so shape is comparable across series - which is the whole
 *  reason to draw the same numbers a second way.
 *
 *  `items` is [id, label, colour]; `valueAt(id, monthKey)` supplies the figure. Capped at
 *  LIMIT lines by total, because a chart of sixty lines is a texture, not a reading.
 */
const LINE_LIMIT = 12;
function chartLines(items, valueAt, opts){
  opts = opts || {};
  const G = grid();
  if (!G.length) return `<p class="note">The horizon is empty.</p>`;
  const totals = items.map(it => [it, G.reduce((t, k) => t + (valueAt(it[0], k) || 0), 0)])
    .filter(x => x[1] > 0.004).sort((a, b) => b[1] - a[1]);
  if (!totals.length) return `<p class="note">${esc(opts.empty || "Nothing draws resource inside this horizon.")}</p>`;
  const shown = totals.slice(0, LINE_LIMIT);
  const K = CHART.lines, H = K.H, padL = K.padL, padR = K.padR, padT = K.padT, padB = K.padB;
  const W0 = Math.max(K.Wmin, K.Wbase + G.length * K.Wper), W = fitW(W0);
  const step = (W - padL - padR) / Math.max(1, G.length - 1 || 1);
  const xOf = i => G.length === 1 ? padL + (W - padL - padR) / 2 : padL + i * step;
  let vmax = 0;
  for (const [it] of shown) for (const k of G) vmax = Math.max(vmax, valueAt(it[0], k) || 0);
  vmax = (vmax || 1) * 1.12;
  const yOf = v => H - padB - (v / vmax) * (H - padB - padT);

  const o = [`<svg viewBox="0 0 ${W} ${H}" class="chart" style="min-width:${W0}px" role="img" `
    + `aria-label="${att(opts.aria || "Monthly resource, one line per series")}">`];
  o.push(`<text class="ax" x="${padL-8}" y="${padT-8}" text-anchor="end">${unitLabel()}</text>`);
  for (let i = 0; i <= 4; i++){
    const v = vmax * i / 4, yy = yOf(v);
    o.push(`<line class="grid" x1="${padL}" y1="${yy.toFixed(1)}" x2="${W-padR}" y2="${yy.toFixed(1)}"/>`);
    o.push(`<text class="ax" x="${padL-8}" y="${(yy+3).toFixed(1)}" text-anchor="end">${fmt(v)}</text>`);
  }
  // A reference line only where one applies to a SINGLE series' own value.
  if (opts.rule){
    const yy = yOf(opts.rule[0]);
    if (yy > padT && yy < H - padB){
      o.push(`<line class="halo" x1="${padL}" y1="${yy.toFixed(1)}" x2="${W-padR}" y2="${yy.toFixed(1)}"/>`);
      o.push(`<line class="th-over" x1="${padL}" y1="${yy.toFixed(1)}" x2="${W-padR}" y2="${yy.toFixed(1)}"/>`);
      // right-aligned at the plot edge: at the left it sits on top of the first months,
      // which is where the lines are densest
      o.push(`<text class="thlab th-over" x="${W-padR-2}" y="${(yy-7).toFixed(1)}" `
        + `text-anchor="end">${esc(opts.rule[1])}</text>`);
    }
  }
  for (const [[id, label, colour], total] of shown){
    const pts = G.map((k, i) => `${xOf(i).toFixed(1)},${yOf(valueAt(id, k) || 0).toFixed(1)}`).join(" ");
    let peak = -1, peakK = null;
    for (const k of G){ const v = valueAt(id, k) || 0; if (v > peak){ peak = v; peakK = k; } }
    const tip = `<b>${esc(label)}</b><br>`
      + `${fmt(total)} ${unitLabel()}-months over ${G.length} months`
      + `<br><span class="tr">mean ${fmt(total / G.length)} &#183; `
      + `peak ${fmt(peak)} in ${keyToLabel(peakK)}</span>`;
    // A hit strip under the stroke: a 2px line is almost impossible to hover deliberately.
    o.push(`<polyline class="lnhit" points="${pts}" data-tip="${att(tip)}"${sKey(id)}></polyline>`);
    o.push(`<polyline class="ln" points="${pts}" stroke="${colour}"${sKey(id)}></polyline>`);
    for (const [i, k] of G.entries()){
      const v = valueAt(id, k) || 0;
      if (v <= 0.004) continue;
      o.push(`<circle class="lndot" cx="${xOf(i).toFixed(1)}" cy="${yOf(v).toFixed(1)}" r="2.4" `
        + `fill="${colour}"${sKey(id)}></circle>`);
    }
  }
  monthAxis(o, G, i => xOf(i) - step / 2, step, H - padB + 17, H - padB + 32, padT, H - padB,
    [padL, W - padR]);
  o.push(`<line class="base" x1="${padL}" y1="${H-padB}" x2="${W-padR}" y2="${H-padB}"/></svg>`);
  const leg = ['<ul class="legend">'];
  for (const [[id, label, colour]] of shown)
    leg.push(`<li${sLeg(id)}><span class="sw ln" style="background:${colour}"></span>${esc(label)}</li>`);
  leg.push('</ul>');
  if (totals.length > shown.length)
    leg.push(`<p class="note">The ${LINE_LIMIT} largest by total are drawn; ${totals.length - shown.length} `
      + `more fall below them. Sixty lines on one axis is a texture, not a reading — use the filters `
      + `above to narrow it, or read the stacked chart for the total.</p>`);
  return o.join("") + leg.join("");
}

/** `V` is workView() (R-82): each project's work the filters keep. Without it, the whole. */
function projectLines(pids, V){
  const M = S.model, pm = (V || S.calc).projMonth;
  return chartLines(pids.map(p => [p, M.projects[p].project_name, projColourOf(p)]),
    (p, k) => pm.get(p+"|"+k) || 0,
    {aria:"Monthly resource, one line per project",
     empty: V && V.narrowed
       ? "No project draws resource the filters keep inside this horizon."
       : "No project draws resource inside this horizon."});
}
/** `V` is the view the person tab draws (R-81) - personView(): each person's work on the
 *  projects and roles the filters keep. Without it, each person's whole load. */
function personLines(sids, V){
  const M = S.model, pm = (V || S.calc).persMonth;
  return chartLines(sids.map(s => [s, (M.people[s]||{}).person_name || s, persColourOf(s)]),
    (s, k) => pm.get(s+"|"+k) || 0,
    {aria:"Monthly load, one line per person", rule:[M.OVER, `ceiling ${M.OVER.toFixed(2)}`],
     empty: V && V.narrowed
       ? "Nobody draws resource on the projects and roles the filters keep, inside this horizon."
       : "Nobody draws resource inside this horizon."});
}

function chartStacked(pids, V){
  const M = S.model, G = grid(), C = V || S.calc;     // the view's maps (R-82), named as the calc's
  const tot = {};
  for (const p of pids){ tot[p] = 0; for (const k of G) tot[p] += C.projMonth.get(p+"|"+k) || 0; }
  const order = pids.filter(p => tot[p] > 0.004).sort((a,b) => tot[b]-tot[a] || (a<b?-1:1));
  if (!order.length) return `<p class="note">No resource falls inside this horizon.</p>`;
  const colour = {};
  for (const p of order) colour[p] = projColourOf(p);
  const K = CHART.stack, H = K.H, padL = K.padL, padB = K.padB, padT = K.padT;
  const W0 = Math.max(K.Wmin, K.Wbase + G.length * K.Wper), W = fitW(W0);
  const bw = (W - padL - K.padR) / G.length;
  let vmax = 0;
  for (const k of G){ let s = 0; for (const p of order) s += C.projMonth.get(p+"|"+k) || 0; vmax = Math.max(vmax, s); }
  vmax = vmax || 1;
  const scale = (H - padB - padT) / (vmax * K.headroom);
  const o = [`<svg viewBox="0 0 ${W} ${H}" class="chart" style="min-width:${W0}px" role="img" `
    + `aria-label="Monthly resource demand, one stacked band per project">`];
  o.push(`<text class="ax" x="${padL-8}" y="${padT-12}" text-anchor="end">${unitLabel()}</text>`);
  for (let i = 0; i <= 4; i++){
    const v = vmax * K.headroom * i / 4, yy = H - padB - v * scale;
    o.push(`<line class="grid" x1="${padL}" y1="${yy.toFixed(1)}" x2="${W-8}" y2="${yy.toFixed(1)}"/>`);
    o.push(`<text class="ax" x="${padL-8}" y="${(yy+3).toFixed(1)}" text-anchor="end">${fmt(v)}</text>`);
  }
  G.forEach((k, i) => {
    const x0 = padL + i * bw + 3;
    // The whole stack for this month, which is the question the chart is drawn to answer
    // and the one a band on its own cannot: 4.02 FTE means nothing until you know whether
    // the month came to five or to fifty. Summed over pids rather than over `order` for
    // the same reason the person chart sums over every person in view - so the two
    // tooltips report the SAME figure for the same month, which is the claim the panel
    // caption makes about these two charts.
    let month = 0;
    for (const q of pids) month += C.projMonth.get(q+"|"+k) || 0;
    let base = H - padB;
    for (const p of order){
      const v = C.projMonth.get(p+"|"+k) || 0;
      if (v <= 0.004) continue;
      const h = v * scale;
      const crew = (C.who.get(p+"|"+k) || []).slice().sort();
      const list = crew.slice(0,8).map(([ps,role]) =>
        `&#183; ${esc((M.people[ps]||{}).person_name || ps)} <span class="tr">${esc(role)}</span>`).join("<br>");
      const tip = `<b>${esc(M.projects[p].project_name)}</b> `
        + `<span class="tr">${esc(M.projects[p].project_type)}</span><br>`
        + `${keyToLabel(k)} &#183; <b>${fmt(v)} ${unitLabel()}</b>`
        + `<span class="tr"> &#183; ${month > 0 ? (100*v/month).toFixed(0) : 0}% of the month</span><br>`
        + periodLine(p, k)
        + gapLine(p, k)
        + `<span class="tr">${crew.length} ${crew.length===1?"person":"people"} this month</span><br>`
        + (list || "&#183; nobody assigned")
        + (crew.length > 8 ? `<br>&#183; and ${crew.length-8} more` : "")
        + `<hr>${keyToLabel(k)} across every project in view: <b>${fmt(month)} ${unitLabel()}</b>`;
      o.push(`<rect class="band" x="${x0.toFixed(1)}" y="${(base-h).toFixed(1)}" `
        + `width="${(bw-8).toFixed(1)}" height="${Math.max(0.6,h).toFixed(1)}" fill="${colour[p]}" `
        + `data-tip="${att(tip)}"${sKey(p)}></rect>`);
      base -= h;
    }
  });
  monthAxis(o, G, i => padL + i * bw + 3, bw - 8, H - padB + 17, H - padB + 32, padT, H - padB,
    [padL, W - 8]);
  o.push(`<line class="base" x1="${padL}" y1="${H-padB}" x2="${W-8}" y2="${H-padB}"/></svg>`);
  return o.join("");
}

/** The people to draw individually, biggest first, with the tail folded into one band.
 *  REQ-NFR-03 allows 150 people, and 150 legend entries is not readable - nor is 150 bands
 *  of one palette - so the same cap D-14 set for the old bar chart applies to the stack
 *  (REQ-DSH-09). This is a LEGIBILITY cap, not a performance one: R-47 measured the
 *  rendering and retired the virtualisation half of REQ-DSH-09, and deliberately left this
 *  half alone. No volume is small enough to make 150 bars readable. */
const REST = "__rest";
function peopleOrder(sids, totalOf, limit){
  const t = sids.map(s => [s, totalOf(s)]).filter(x => x[1] > 0.004)
    .sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1));
  const head = t.slice(0, limit).map(x => x[0]);
  return {order: head.concat(t.length > limit ? [REST] : []),
          rest: t.slice(limit).map(x => x[0]), any: t.length > 0};
}
const persName = sid => sid === REST ? "" : (S.model.people[sid] || {}).person_name || sid;

/** Monthly demand, one stacked band per PERSON - the same figures the project chart above
 *  draws, cut the other way. The two totals agree month for month, because they are the
 *  same person-months summed along different axes. */
function chartPeople(sids, V){
  const M = S.model, G = grid(), C = V || S.calc;     // the view's maps (R-82), named as the calc's
  const LIMIT = 20;
  const {order, rest, any} = peopleOrder(sids, s => {
    let t = 0; for (const k of G) t += C.persMonth.get(s+"|"+k) || 0; return t;
  }, LIMIT);
  if (!any) return `<p class="note">Nobody draws resource inside this horizon.</p>`;
  const restSet = new Set(rest);

  const K = CHART.stack, H = K.H, padL = K.padL, padB = K.padB, padT = K.padT;
  const W0 = Math.max(K.Wmin, K.Wbase + G.length * K.Wper), W = fitW(W0);
  const bw = (W - padL - K.padR) / G.length;
  let vmax = 0;
  for (const k of G){
    let sum = 0;
    for (const s of sids) sum += C.persMonth.get(s+"|"+k) || 0;
    vmax = Math.max(vmax, sum);
  }
  vmax = vmax || 1;
  const scale = (H - padB - padT) / (vmax * K.headroom);
  const o = [`<svg viewBox="0 0 ${W} ${H}" class="chart" style="min-width:${W0}px" role="img" `
    + `aria-label="Monthly resource demand, one stacked band per person">`];
  o.push(`<text class="ax" x="${padL-8}" y="${padT-12}" text-anchor="end">${unitLabel()}</text>`);
  for (let i = 0; i <= 4; i++){
    const v = vmax * K.headroom * i / 4, yy = H - padB - v * scale;
    o.push(`<line class="grid" x1="${padL}" y1="${yy.toFixed(1)}" x2="${W-8}" y2="${yy.toFixed(1)}"/>`);
    o.push(`<text class="ax" x="${padL-8}" y="${(yy+3).toFixed(1)}" text-anchor="end">${fmt(v)}</text>`);
  }
  G.forEach((k, i) => {
    const x0 = padL + i * bw + 3;
    let month = 0;
    for (const s of sids) month += C.persMonth.get(s+"|"+k) || 0;
    let base = H - padB;
    for (const s of order){
      const v = s === REST
        ? rest.reduce((t, r) => t + (C.persMonth.get(r+"|"+k) || 0), 0)
        : (C.persMonth.get(s+"|"+k) || 0);
      if (v <= 0.004) continue;
      const h = v * scale;
      const projs = [...(C.persProj.get(s+"|"+k) || new Map())]
        .sort((a, b) => b[1] - a[1]);
      const cap = s === REST ? null : num((M.people[s] || {}).capacity_fte);
      const tip = s === REST
        ? `<b>the other ${rest.length} people</b><br>${keyToLabel(k)} &#183; `
          + `<b>${fmt(v)} ${unitLabel()}</b> between them`
          + `<br><span class="tr">shown as one band — see the table below for each of them</span>`
        : `<b>${esc(persName(s))}</b> <span class="tr">${esc(s)}</span><br>`
          + `${keyToLabel(k)} &#183; <b>${fmt(v)} ${unitLabel()}</b>`
          + `<span class="tr"> &#183; ${month > 0 ? (100*v/month).toFixed(0) : 0}% of the month</span>`
          + (cap ? `<span class="tr"> &#183; capacity ${cap.toFixed(2)}</span>` : "")
          + (v > M.OVER ? `<br><span class="tr">above the ${M.OVER.toFixed(2)} ceiling</span>`
             : v < M.UNDER ? `<br><span class="tr">below the ${M.UNDER.toFixed(2)} floor</span>` : "")
          + `<br>${projs.slice(0,6).map(([q, qv]) =>
                `&#183; ${esc(M.projects[q].project_name)} <span class="tr">${fmt(qv)}</span>`
                + periodTag(q, k) + gapTag(q, k)).join("<br>")}`
          + (projs.length > 6 ? `<br>&#183; and ${projs.length-6} more` : "")
          + `<hr>${keyToLabel(k)} across everyone in view: <b>${fmt(month)} ${unitLabel()}</b>`;
      // A person over the ceiling is outlined, so the flag never rests on colour alone (D-04).
      const breach = s !== REST && (v > M.OVER || v < M.UNDER);
      o.push(`<rect class="band${breach ? (v > M.OVER ? " brOver" : " brUnder") : ""}" `
        + `x="${x0.toFixed(1)}" y="${(base-h).toFixed(1)}" `
        + `width="${(bw-8).toFixed(1)}" height="${Math.max(0.6,h).toFixed(1)}" `
        + `fill="${s === REST ? "var(--other)" : persColourOf(s)}" data-tip="${att(tip)}"`
        + `${sKey(s)}></rect>`);
      base -= h;
    }
  });
  monthAxis(o, G, i => padL + i * bw + 3, bw - 8, H - padB + 17, H - padB + 32, padT, H - padB,
    [padL, W - 8]);
  o.push(`<line class="base" x1="${padL}" y1="${H-padB}" x2="${W-8}" y2="${H-padB}"/></svg>`);
  const leg = ['<ul class="legend">'];
  for (const s of order)
    leg.push(`<li${sLeg(s)}>`
      + `<span class="sw" style="background:${s === REST ? "var(--other)" : persColourOf(s)}"></span>`
      + `${esc(s === REST ? `the other ${rest.length} people` : persName(s))}</li>`);
  leg.push(`<li class="hint">outlined segment = that person is over ${M.OVER.toFixed(2)} or `
    + `under ${M.UNDER.toFixed(2)} FTE that month</li></ul>`);
  if (rest.length)
    leg.push(`<p class="note">${LIMIT} most loaded people shown individually; the remaining `
      + `${rest.length} are one band. ${rest.length + LIMIT} legend entries at this width would `
      + `be unreadable (REQ-DSH-09).</p>`);
  return o.join("") + leg.join("");
}

function chartProjectUtil(pid, V){
  const M = S.model, G = grid();
  /* The REFERENCE LINES are the whole portfolio's and the whole project's, as before - they
     are a scale to read against, not part of the view. The BARS are the view (R-82): the
     project's work the filters keep, split into the people kept; where that leaves part of
     a month out, the pop-up says what the whole month is. */
  const WH = S.calc, C = V || WH, narrowed = !!(V && V.narrowed);
  const act = [...WH.projMonth.values()].filter(v => v > 0.004);
  const portAvg = act.length ? act.reduce((a,b)=>a+b,0) / act.length : 1;
  const upper = 2 * portAvg, lower = 0.5 * portAvg;
  const own = [];
  for (const [k, v] of WH.projMonth) if (k.startsWith(pid + "|") && v > 0.004) own.push(v);
  const ownAvg = own.length ? own.reduce((a,b)=>a+b,0) / own.length : 0;
  const vals = G.map(k => C.projMonth.get(pid+"|"+k) || 0);
  const K = CHART.single, H = K.H, padL = K.padL, padR = K.padR;
  const W0 = chartW(K, G.length), W = fitW(W0);
  const vmax = Math.max(Math.max(...vals, upper), 0.01) * 1.18;
  const bw = (W - padL - padR) / Math.max(1, G.length);
  const base = H - K.padB, top = K.padT;
  const o = [`<svg viewBox="0 0 ${W} ${H}" class="chart" style="min-width:${W0}px" role="img" `
    + `aria-label="Monthly resource for this project against the portfolio average">`];
  o.push(`<text class="ax" x="${padL-8}" y="${top-11}" text-anchor="end">${unitLabel()}</text>`);
  for (let i = 0; i <= 3; i++){
    const gv = vmax * i / 3, gy = base - (gv/vmax) * (base-top);
    o.push(`<line class="grid" x1="${padL}" y1="${gy.toFixed(1)}" x2="${W-padR+4}" y2="${gy.toFixed(1)}"/>`);
    o.push(`<text class="ax" x="${padL-8}" y="${(gy+3).toFixed(1)}" text-anchor="end">${fmt(gv)}</text>`);
  }
  // Stacked by PERSON. The bar height is the project's month either way; the split says
  // who it is made of, which is the question the bare bar could not answer. Order is by
  // total over the horizon so the stack does not reshuffle month to month.
  const {order, rest} = peopleOrder(Object.keys(M.people), sid => {
    let t = 0;
    for (const k of G) t += (C.projPers.get(pid+"|"+k) || new Map()).get(sid) || 0;
    return t;
  }, 20);
  G.forEach((k, i) => {
    const total = vals[i];
    const bys = C.projPers.get(pid+"|"+k) || new Map();
    const x0 = padL + i * bw + 2, w = bw - 4;
    // The month's standing against the reference lines belongs to the TOTAL, so it is
    // drawn once behind the stack rather than coloured into any one person's segment.
    if (total > upper || (total > 0 && total < lower)){
      const h = (total/vmax) * (base-top);
      o.push(`<rect class="mmark ${total > upper ? "over" : "under"}" x="${(x0-2).toFixed(1)}" `
        + `y="${(base-h-3).toFixed(1)}" width="${(w+4).toFixed(1)}" height="${(h+3).toFixed(1)}" rx="3"/>`);
    }
    const roles = new Map();
    for (const [ps, rn] of (C.who.get(pid+"|"+k) || [])) roles.set(ps, rn);
    let acc = 0;
    for (const sid of order){
      const v = sid === REST
        ? rest.reduce((t, r) => t + (bys.get(r) || 0), 0)
        : (bys.get(sid) || 0);
      if (v <= 0.004) continue;
      const y1 = base - (acc/vmax) * (base-top);
      acc += v;
      const y0 = base - (acc/vmax) * (base-top);
      const tip = sid === REST
        ? `<b>the other ${rest.length} people</b><br>${keyToLabel(k)} &#183; `
          + `<b>${fmt(v)} ${unitLabel()}</b> between them`
        : `<b>${esc(persName(sid))}</b> <span class="tr">${esc(sid)}</span>`
          + (roles.get(sid) ? `<br><span class="tr">${esc(roles.get(sid))}</span>` : "")
          + `<br>${keyToLabel(k)} &#183; <b>${fmt(v)} ${unitLabel()}</b> on this project`
          + `<span class="tr"> &#183; ${total > 0 ? (100*v/total).toFixed(0) : 0}% of the month</span>`
          + `<hr><b>${esc(M.projects[pid].project_name)}</b><br>`
          + periodLine(pid, k)
          + gapLine(pid, k)
          + `Total this month: <b>${fmt(total)} ${unitLabel()}</b>`
          + `<span class="tr"> across ${bys.size} ${bys.size === 1 ? "person" : "people"}`
          + `${narrowed ? " in view" : ""} `
          + `&#183; this project averages ${ownAvg.toFixed(2)}, an active project ${portAvg.toFixed(2)}</span>`
          + (narrowed && (WH.projMonth.get(pid+"|"+k) || 0) - total > 0.004
            ? `<br><span class="tr">${fmt(WH.projMonth.get(pid+"|"+k))} ${unitLabel()} for the whole `
              + `project — the filters leave ${fmt((WH.projMonth.get(pid+"|"+k) || 0) - total)} of it out</span>`
            : "");
      o.push(`<rect class="band" x="${x0.toFixed(1)}" y="${y0.toFixed(1)}" `
        + `width="${w.toFixed(1)}" height="${Math.max(0.8, y1-y0).toFixed(1)}" `
        + `fill="${sid === REST ? "var(--other)" : persColourOf(sid)}" data-tip="${att(tip)}"`
        + `${sKey(sid)}></rect>`);
    }
  });
  /* A MONTH OFF ITS OWN STANDARD IS MARKED ON THE CHART (V-34), not only in its pop-up.
     Drawn after the stack so the outline sits over every segment of the month rather
     than over one person's band, because the gap is a fact about the MONTH. The two
     directions get different classes: short of the standard and over it are different
     facts, and one mark for both would say they were the same one. */
  G.forEach((k, i) => {
    const g = gapOf(pid, k);
    if (!g) return;
    const v = C.projMonth.get(pid + "|" + k) || 0;
    const y0 = base - (v / vmax) * (base - top);
    o.push(`<rect class="gapmark ${g.dir}" x="${(padL + i * bw).toFixed(1)}" `
      + `y="${Math.min(y0, base - 4).toFixed(1)}" width="${(bw - 1).toFixed(1)}" `
      + `height="${Math.max(4, base - y0).toFixed(1)}" rx="3"></rect>`);
  });
  monthAxis(o, G, i => padL + i * bw, bw, H - 21, H - 6, top, base, [padL, W - padR]);
  for (const [v, cls, lab] of [[upper,"th-over",`2 × portfolio avg — ${upper.toFixed(2)}`],
                               [lower,"th-under",`0.5 × portfolio avg — ${lower.toFixed(2)}`],
                               [ownAvg,"th-own",`this project avg — ${ownAvg.toFixed(2)}`]]){
    if (v <= 0) continue;
    const yy = base - (v/vmax) * (base-top);
    o.push(`<line class="halo" x1="${padL}" y1="${yy.toFixed(1)}" x2="${W-padR+4}" y2="${yy.toFixed(1)}"/>`);
    o.push(`<line class="${cls}" x1="${padL}" y1="${yy.toFixed(1)}" x2="${W-padR+4}" y2="${yy.toFixed(1)}"/>`);
    o.push(`<text class="thlab ${cls}" x="${W-padR+8}" y="${(yy+3).toFixed(1)}">${lab}</text>`);
  }
  o.push(`<line class="base" x1="${padL}" y1="${base}" x2="${W-padR+4}" y2="${base}"/></svg>`);
  const leg = ['<ul class="legend">'];
  for (const sid of order)
    leg.push(`<li${sLeg(sid)}>`
      + `<span class="sw" style="background:${sid === REST ? "var(--other)" : persColourOf(sid)}"></span>`
      + `${esc(sid === REST ? `the other ${rest.length} people` : persName(sid))}</li>`);
  leg.push(`<li class="hint">tinted outline = the month's TOTAL crosses a reference line`
    + ` &#183; dashed outline = the month is off this project's own standard (V-34)</li></ul>`);
  return {svg:o.join("") + (order.length ? leg.join("") : ""), portAvg, ownAvg};
}

/** The milestones a project passes in one month, as "name (date)" strings. */
function milestonesIn(pid, k){
  const y = Math.floor(k / 12), m = k % 12, out = [];
  for (const [nm, dates] of Object.entries((S.model.milestones[pid] || {})))
    for (const d of dates)
      if (d && d.getUTCFullYear() === y && d.getUTCMonth() === m) out.push([nm, d]);
  return out.sort((a, b) => a[1] - b[1]);
}

/** Monthly load for one person, each bar split into the projects that make it up.
 *
 *  The total on its own answers "is this person over the ceiling"; it cannot answer
 *  "because of what", which is the question anyone actually has next. Each segment is
 *  the project's own colour - the same colour it carries on the Overall tab - and its
 *  pop-up carries both halves: the project side of that month, and the person's total.
 *
 *  `V` is the view to draw (R-81): personView() on the person tab and the person's card, so
 *  the bars are the projects and roles the filters keep. Where they leave part of the
 *  person's month out, the pop-up says what the WHOLE month comes to as well - a ceiling
 *  crossed by work the filters hide is still crossed, and must not look otherwise. */
function chartPersonStrip(sid, V){
  const M = S.model, C = S.calc, G = grid();
  const pm = (V || C).persMonth, pp = (V || C).persProj, narrowed = !!(V && V.narrowed);
  const vals = G.map(k => pm.get(sid+"|"+k) || 0);
  const person = (M.people[sid] || {}).person_name || sid;
  const cap = num((M.people[sid] || {}).capacity_fte);

  // Stacking order: biggest contributor over the horizon at the bottom, so the bars read
  // consistently month to month instead of reshuffling wherever a project ends.
  const totals = new Map();
  for (const k of G)
    for (const [p, v] of (pp.get(sid+"|"+k) || new Map()))
      totals.set(p, (totals.get(p) || 0) + v);
  const order = [...totals.entries()].filter(([, v]) => v > 0.004)
    .sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1)).map(x => x[0]);

  const K = CHART.strip, H = K.H, padL = K.padL, padR = K.padR;
  const W0 = chartW(K, G.length), W = fitW(W0);
  const vmax = Math.max(Math.max(...vals, M.OVER), 0.01) * 1.15;
  const bw = (W - padL - padR) / Math.max(1, G.length);
  const base = H - K.padB, top = K.padT;
  const o = [`<svg viewBox="0 0 ${W} ${H}" class="chart" style="min-width:${W0}px" role="img" `
    + `aria-label="Monthly load for the selected person, split by project, against both thresholds">`];
  o.push(`<text class="ax" x="${padL-8}" y="${top-11}" text-anchor="end">${unitLabel()}</text>`);
  for (let i = 0; i <= 3; i++){
    const gv = vmax * i / 3, gy = base - (gv/vmax) * (base-top);
    o.push(`<line class="grid" x1="${padL}" y1="${gy.toFixed(1)}" x2="${W-padR+4}" y2="${gy.toFixed(1)}"/>`);
    o.push(`<text class="ax" x="${padL-8}" y="${(gy+3).toFixed(1)}" text-anchor="end">${fmt(gv)}</text>`);
  }
  G.forEach((k, i) => {
    const total = vals[i];
    const byp = pp.get(sid+"|"+k) || new Map();
    const whole = narrowed ? (C.persMonth.get(sid+"|"+k) || 0) : total;
    const wholeLine = whole - total > 0.004
      ? `<br><span class="tr">${fmt(whole)} ${unitLabel()} across all of ${esc(person)}'s work — `
        + `the filters leave ${fmt(whole - total)} of it out</span>` : "";
    const x0 = padL + i * bw + 2, w = bw - 4;
    // The month's standing, drawn once behind the stack: a segment cannot carry it,
    // because over-allocation is a property of the TOTAL, not of any one project.
    if (total > M.OVER || (total > 0 && total < M.UNDER)){
      const h = (total/vmax) * (base-top);
      o.push(`<rect class="mmark ${total > M.OVER ? "over" : "under"}" x="${(x0-2).toFixed(1)}" `
        + `y="${(base-h-3).toFixed(1)}" width="${(w+4).toFixed(1)}" height="${(h+3).toFixed(1)}" rx="3"/>`);
    }
    let acc = 0;
    for (const p of order){
      const v = byp.get(p) || 0;
      if (v <= 0.004) continue;
      const y1 = base - (acc/vmax) * (base-top);
      acc += v;
      const y0 = base - (acc/vmax) * (base-top);
      const ms = milestonesIn(p, k);
      const share = total > 0 ? (100 * v / total) : 0;
      const tip = `<b>${esc(M.projects[p].project_name)}</b> `
        + `<span class="tr">${esc(M.projects[p].project_type)}</span><br>`
        + `${keyToLabel(k)}<br>`
        + periodLine(p, k)
        + gapLine(p, k)
        + `Project milestone: ${ms.length
            ? ms.map(([nm, d]) => `${esc(nm)} <span class="tr">${ymd(d)}</span>`).join("<br>"
              + "&nbsp;".repeat(10))
            : `<span class="tr">none this month</span>`}<br>`
        + `<b>${fmt(v)} ${unitLabel()}</b> on this project `
        + `<span class="tr">&#183; ${share.toFixed(0)}% of the month</span>`
        + `<hr><b>${esc(person)}</b> <span class="tr">${esc(sid)}</span><br>`
        + `Total this month: <b>${fmt(total)} ${unitLabel()}</b>`
        + `<span class="tr"> across ${byp.size} project${byp.size === 1 ? "" : "s"}`
        + (narrowed ? " in view" : "")
        + (cap ? ` &#183; capacity ${cap.toFixed(2)}` : "") + `</span>`
        + (total > M.OVER ? `<br><span class="tr">above the ${M.OVER.toFixed(2)} ceiling</span>`
           : total < M.UNDER ? `<br><span class="tr">below the ${M.UNDER.toFixed(2)} floor</span>` : "")
        + wholeLine;
      o.push(`<rect class="band" x="${x0.toFixed(1)}" y="${y0.toFixed(1)}" `
        + `width="${w.toFixed(1)}" height="${Math.max(0.8, y1-y0).toFixed(1)}" `
        + `fill="${projColourOf(p)}" data-tip="${att(tip)}"${sKey(p)}></rect>`);
    }
  });
  monthAxis(o, G, i => padL + i * bw, bw, H - 21, H - 6, top, base, [padL, W - padR]);
  for (const [v, cls, lab] of [[M.OVER,"th-over",`ceiling ${M.OVER.toFixed(2)}`],
                               [M.UNDER,"th-under",`floor ${M.UNDER.toFixed(2)}`]]){
    const yy = base - (v/vmax) * (base-top);
    o.push(`<line class="halo" x1="${padL}" y1="${yy.toFixed(1)}" x2="${W-padR+4}" y2="${yy.toFixed(1)}"/>`);
    o.push(`<line class="${cls}" x1="${padL}" y1="${yy.toFixed(1)}" x2="${W-padR+4}" y2="${yy.toFixed(1)}"/>`);
    o.push(`<text class="thlab ${cls}" x="${W-padR+8}" y="${(yy+3).toFixed(1)}">${lab}</text>`);
  }
  o.push(`<line class="base" x1="${padL}" y1="${base}" x2="${W-padR+4}" y2="${base}"/></svg>`);
  if (!order.length)
    return o.join("") + `<p class="note">This person draws no resource inside the horizon`
      + `${narrowed ? " on the projects and roles the filters keep" : ""}.</p>`;
  const leg = ['<ul class="legend">'];
  for (const p of order)
    leg.push(`<li${sLeg(p)}><span class="sw" style="background:${projColourOf(p)}"></span>`
      + `${esc(M.projects[p].project_name)}</li>`);
  leg.push(`<li class="hint">tinted outline = the month's TOTAL is over the ceiling or `
    + `under the floor</li></ul>`);
  return o.join("") + leg.join("");
}

