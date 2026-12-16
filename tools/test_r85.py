"""The printed Project timeline names what it draws (R-85).

Asked for from the field: on the printed timeline, the project's status beside its name,
each milestone's name at its date - laid out so the names do not run into one another -
and the name of every period.

Before: a row printed the project's name, identifier, type, phase and dates; its
milestones as triangles with no names; and a period's name only where its band was wide
enough to hold it - a short period printed as a colour and nothing else.

What is checked, with the layout's one rule - names that would overlap go onto another
line - taken out where a check could pass without it:

  * Every row carries the project's status beside its name, in the status's colour, as
    the screen does (R-79) - and none where the project has no status.
  * Every milestone inside the horizon has its name, starting or ending at its triangle;
    every period band inside the horizon has its name, in the band where it fits and
    under it where it does not. Nothing is named twice, so a search of the PDF finds a
    name once per place it is drawn.
  * No two names on a row overlap, and no name sits on a triangle or a band it does not
    belong to - on the 62 projects, and on a row made crowded on purpose: five milestones
    on one day, names in Korean, one at the horizon's last month. With the rule taken out
    the same check finds the overlaps, so it can fail.
  * The row grows to hold its lines of names and is still kept whole on its page; the
    names are in the PDF's text.

    python tools/test_r85.py
"""

import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

from playwright.sync_api import sync_playwright
from pypdf import PdfReader

ROOT = pathlib.Path(__file__).resolve().parents[1]
APP = (ROOT / "app" / "PRAP.html").as_uri()
CHROME = "/opt/pw-browsers/chromium-1194/chrome-linux/chrome"
DUMMY = ROOT / "templates" / "PRAP_SourceData_Dummy_v1.27.xlsx"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="prap_r85_"))

fails = []


def check(ok, label, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'} {label}{'   ' + detail if detail else ''}")
    if not ok:
        fails.append(label)


def pdf_text(b, html, name):
    out = TMP / name
    q = b.new_page()
    q.set_content(html)
    q.wait_for_timeout(200)
    q.pdf(path=str(out), format="A4", prefer_css_page_size=True, print_background=True)
    q.close()
    r = PdfReader(str(out))
    text = []
    for i in range(len(r.pages)):
        if shutil.which("pdftotext"):
            t = subprocess.run(["pdftotext", "-f", str(i + 1), "-l", str(i + 1), "-layout", str(out), "-"],
                               capture_output=True, text=True).stdout
        else:
            t = r.pages[i].extract_text() or ""
        text.append(re.sub(r"\s+", " ", t))
    return text


# What the printed document draws, row by row, measured where a browser lays it out at the
# width of a landscape page (the frame it is printed from has no size on screen).
LAYOUT = """() => { const f = window, d = document;
  const box = e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; };
  return [...d.querySelectorAll('tbody tr')].map(tr => {
    const svg = tr.querySelector('.ptl-bars svg'), k = svg.getBoundingClientRect().width / 1000;
    const pill = tr.querySelector('.pn .pst');
    return {name: tr.querySelector('.pn').firstChild.textContent,
      ident: tr.querySelector('.ps').textContent.split(' · ')[0],
      status: pill ? pill.textContent : '', statusCls: pill ? pill.className : '',
      statusInk: pill ? f.getComputedStyle(pill).color : '',
      ms: [...svg.querySelectorAll('.pb-mn')].map(t => ({t: t.textContent, b: box(t),
        x: +t.getAttribute('x'), end: t.getAttribute('text-anchor') === 'end'})),
      tri: [...svg.querySelectorAll('.pb-ms')].map(e => ({b: box(e),
        x: +e.getAttribute('points').split(' ')[2].split(',')[0]})),
      bands: [...svg.querySelectorAll('.pb-band')].map(box),
      lab: [...svg.querySelectorAll('.pb-lab')].map(t => ({t: t.textContent, b: box(t),
        out: t.classList.contains('out')})),
      rowH: tr.getBoundingClientRect().height, scale: k,
      inside: (() => { const r = svg.getBoundingClientRect();
        return [...svg.querySelectorAll('.pb-mn, .pb-lab')].every(t => { const q = t.getBoundingClientRect();
          return q.left >= r.left - 0.5 && q.right <= r.right + 0.5; }); })()};
  }); }"""

# What the model says each printed row should name: its status, its milestones and its
# periods inside the horizon - counted the way the screen's timeline counts them.
WANT = """(pids) => { const M = S.model, [a, z] = horizonDates();
  const t0 = Date.UTC(a.getUTCFullYear(), a.getUTCMonth(), 1), t1 = Date.UTC(z.getUTCFullYear(), z.getUTCMonth() + 1, 1);
  return pids.map(p => ({status: String(M.projects[p].status ?? '').trim(),
    ms: Object.entries(M.milestones[p] || {}).flatMap(([n, ds]) => ds.filter(d => d && d.getTime() >= t0
      && d.getTime() < t1).map(d => `${n} (${d.getUTCMonth() + 1}/${d.getUTCDate()})`)).sort(),
    per: (M.periods[p] || []).filter(s => s.period_start && s.period_end && s.period_name
      && Math.min(t1, s.period_end.getTime() + DAY) > Math.max(t0, s.period_start.getTime()))
      .map(s => s.period_name).sort()})); }"""

PRINTED = "() => activeProjects().filter(projReaches).sort(byRank)"


def overlap(a, c, tol=0.4):
    return a[0] < c[2] - tol and c[0] < a[2] - tol and a[1] < c[3] - tol and c[1] < a[3] - tol


def problems(rows):
    """Names that run into one another, or onto a triangle or a band not their own."""
    bad = []
    for r in rows:
        names = [m["b"] for m in r["ms"]] + [l_["b"] for l_ in r["lab"]]
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                if overlap(names[i], names[j]):
                    bad.append((r["ident"], "name/name"))
        for m in r["ms"] + [l_ for l_ in r["lab"] if l_["out"]]:
            if any(overlap(m["b"], t["b"]) for t in r["tri"]) or any(overlap(m["b"], bb) for bb in r["bands"]):
                bad.append((r["ident"], "name/mark"))
    return bad


def press(pg):
    pg.click("#t-overall [data-panel='timeline'] [data-act='printtl']")
    pg.wait_for_timeout(500)


def layout(b, pg):
    """Print, and lay what is printed out on an A4 landscape page's width."""
    press(pg)
    q = b.new_page(viewport={"width": 1047, "height": 720})
    q.set_content(pg.evaluate("window.__printed"))
    q.wait_for_timeout(200)
    out = q.evaluate(LAYOUT)
    q.close()
    return out


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, headless=True)
    pg = b.new_page(viewport={"width": 1500, "height": 950})
    pg.set_default_timeout(25000)
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("dialog", lambda d: d.accept())
    pg.goto(APP)
    pg.wait_for_timeout(400)
    pg.set_input_files("#picker", str(DUMMY))
    pg.wait_for_timeout(5000)
    pg.evaluate("""() => { PTL.print = w => { window.__printed = w.document.documentElement.outerHTML; }; }""")
    rows = layout(b, pg)
    pids = pg.evaluate(PRINTED)
    want = pg.evaluate(WANT, pids)

    # ------------------------------------------------------------------ 1
    print("\n1. the status beside the name")
    kinds = {"Planned": "pl", "Active": "ac", "On hold": "oh", "Completed": "co"}
    inks = {"pl": "rgb(0, 102, 204)", "ac": "rgb(36, 138, 61)", "oh": "rgb(138, 79, 0)", "co": "rgb(86, 86, 92)"}
    ok = len(rows) == len(want) == 62 and all(
        r["status"] == w_["status"] and (not w_["status"] or (
            r["statusCls"] == f"pst {kinds.get(w_['status'], 'ot')}"
            and r["statusInk"] == inks.get(kinds.get(w_["status"], "ot"), "rgb(86, 86, 92)")))
        for r, w_ in zip(rows, want))
    seen = sorted({r["status"] for r in rows})
    check(ok and len(seen) >= 2, "EVERY ROW CARRIES THE PROJECT'S STATUS BESIDE ITS NAME — in the status's "
          "own colour, as on screen", ", ".join(seen))
    html = pg.evaluate("window.__printed")
    pages = pdf_text(b, html, "all.pdf")
    flat = " ".join(pages)
    check(all(re.search(rf"{re.escape(r['name'])} {re.escape(r['status'])}\b", flat) for r in rows),
          "and the PDF reads it right after the name — 'name  status'")
    pg.evaluate("""(p) => { window.__st = S.model.projects[p].status; S.model.projects[p].status = ''; }""", pids[0])
    r0 = layout(b, pg)[0]
    pg.evaluate("(p) => { S.model.projects[p].status = window.__st; }", pids[0])
    check(r0["status"] == "" and r0["statusCls"] == "", "A PROJECT WITH NO STATUS PRINTS NONE — no empty pill")

    # ------------------------------------------------------------------ 2
    print("\n2. every milestone and every period named")
    ms_ok = all(sorted(m["t"] for m in r["ms"]) == w_["ms"] for r, w_ in zip(rows, want))
    n_ms = sum(len(r["ms"]) for r in rows)
    check(ms_ok and n_ms > 100, "EVERY MILESTONE INSIDE THE HORIZON HAS ITS NAME AND ITS DATE — "
          "'name (m/d)' (R-86), no more, no fewer",
          f"{n_ms} names")
    at = all(any(abs(t["x"] - m["x"]) < 0.05 for t in r["tri"]) for r in rows for m in r["ms"])
    ends = sum(m["end"] for r in rows for m in r["ms"])
    check(at, "each starting at its own triangle — or ending at it near the page's right edge",
          f"{ends} ending at it")
    per_ok = all(sorted(l_["t"] for l_ in r["lab"]) == w_["per"] for r, w_ in zip(rows, want))
    n_in = sum(not l_["out"] for r in rows for l_ in r["lab"])
    n_out = sum(l_["out"] for r in rows for l_ in r["lab"])
    check(per_ok and n_out > 0 and n_in > 0,
          "EVERY PERIOD INSIDE THE HORIZON HAS ITS NAME — in its band where it fits, under it where not",
          f"{n_in} inside, {n_out} under")
    check(all(r["inside"] for r in rows), "and no name runs off the drawing's edges")
    name = "Close-out (interim)"
    drawn = sum(l_["t"] == name for r in rows for l_ in r["lab"])
    found = sum(t.count(name) for t in pages) - int("Periods on this print" in pages[-1])
    check(drawn > 0 and found == drawn, "A NAME IS IN THE PDF'S TEXT ONCE PER PLACE IT IS DRAWN — a search "
          "finds each band once", f"'{name}': {found} for {drawn}")
    ms_name = "CTA submission"
    drawn = sum(m["t"].startswith(ms_name + " (") for r in rows for m in r["ms"])
    check(drawn > 0 and flat.count(ms_name) == drawn, "and so is a milestone's", f"'{ms_name}': {drawn}")

    # ------------------------------------------------------------------ 3
    print("\n3. no names on top of one another")
    bad = problems(rows)
    check(not bad, "NO TWO NAMES ON A ROW OVERLAP, AND NONE SITS ON A TRIANGLE OR A BAND — 62 projects",
          f"{len(bad)} found" + (f": {bad[:3]}" if bad else ""))
    tall, short = max(r["rowH"] for r in rows), min(r["rowH"] for r in rows)
    check(tall > short + 10, "the rows that need more lines of names are taller", f"{short:.0f}–{tall:.0f} px")
    # A crowded row on purpose: five milestones on one day, two named in Korean, and one in
    # the horizon's last month, where a name from its triangle would run off the page.
    pg.evaluate("""(p) => { const M = S.model, [a, z] = horizonDates();
        window.__ms = JSON.parse(JSON.stringify(Object.keys(M.milestones[p] || {})));
        window.__keep = M.milestones[p]; const ms = Object.assign({}, M.milestones[p]);
        const mid = new Date(Date.UTC(a.getUTCFullYear() + 1, 5, 15)), late = new Date(Date.UTC(z.getUTCFullYear(), z.getUTCMonth(), 10));
        for (const n of ['Crowd one', 'Crowd two', '임상시험 승인', '중간 분석 보고서', 'Crowd five'])
          ms[n] = [mid];
        ms['Last-month milestone with a long name'] = [late];
        M.milestones[p] = ms; }""", pids[0])
    crowd = layout(b, pg)[0]
    pg.evaluate("(p) => { S.model.milestones[p] = window.__keep; }", pids[0])
    names = [re.sub(r" \(\d+/\d+\)$", "", m["t"]) for m in crowd["ms"]]
    last = [m for m in crowd["ms"] if m["t"].startswith("Last-month")]
    check(not problems([crowd]) and all(n in names for n in ["Crowd one", "임상시험 승인", "중간 분석 보고서"])
          and crowd["inside"] and last and last[0]["end"] and crowd["rowH"] > rows[0]["rowH"],
          "A CROWDED ROW TOO — five names on one day, in Korean as well, stacked; the last month's "
          "ending at its triangle; the row taller", f"{crowd['rowH']:.0f} px, was {rows[0]['rowH']:.0f}")
    # The rule taken out: every name on the first line.
    pg.evaluate("""() => { window.__lanes = ptlLanes;
        ptlLanes = items => { items.forEach(i => { i.lane = 0; }); return items.length ? 1 : 0; }; }""")
    flat_rows = layout(b, pg)
    pg.evaluate("() => { ptlLanes = window.__lanes; }")
    check(len(problems(flat_rows)) > 10, "   (with every name put on one line the same check finds overlaps, "
          "so it can fail)", f"{len(problems(flat_rows))} found")

    # ------------------------------------------------------------------ 4
    print("\n4. on paper")
    whole = True
    for r in rows:
        hits = [i for i, t in enumerate(pages) if re.search(rf"{re.escape(r['name'])} ", t)]
        if len(hits) != 1 or not re.search(rf"{re.escape(r['ident'])}\b", pages[hits[0]]):
            whole = False
    check(whole and all("62 of 62 projects" in t and f"Page {i + 1} of {len(pages)}" in t
                        for i, t in enumerate(pages)),
          "EACH ROW STILL WHOLE ON ITS PAGE, THE HEADING ON EVERY PAGE", f"{len(pages)} pages")
    st = re.sub(r"<[^>]+>", "", html.split('class="ptl-key"')[1])
    check("its name and date (month/day) above it" in st and "its name under it" in st,
          "the key says where the names are")

    check(not errors, "no uncaught errors in the page", "; ".join(errors[:2]))
    b.close()

print()
print("FAILURES: " + (", ".join(fails) if fails else "none"))
sys.exit(1 if fails else 0)
