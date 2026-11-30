"""The Overall tab's Project timeline, printed (R-73).

Asked for from the field: a button at the top right of the Project timeline that prints
it - the projects the filters leave, as a PDF in landscape - and, where the timeline runs
past one page, the section's heading repeated on the pages after, so each page says where
its rows sit.

What is checked, with the fault put back where a guard could pass without working:

  * The button is in the section's head, at its right, and pressing it opens the print
    dialog once with the print laid out and the page set to landscape; closing the dialog
    puts everything back - the layout, the page setting and the window's title.
  * The PDF the browser makes of it: landscape; more than one page for the 62-project
    plan; on EVERY page the title, what the filters leave, the column head and the years,
    and 'Page n of N'; every project once, in the order the screen shows them, each row
    whole on its page. With the heading taken out of the table's head it is on the first
    page only - so the check above can fail.
  * Filtered, it prints those projects and says which filters.
  * Never on screen, and in the light colours whatever the screen's theme.
  * Nothing to print is said, and no dialog is opened.

    python tools/test_r73.py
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
DUMMY = ROOT / "templates" / "PRAP_SourceData_Dummy_v1.25.xlsx"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="prap_r73_"))

fails = []


def check(ok, label, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'} {label}{'   ' + detail if detail else ''}")
    if not ok:
        fails.append(label)


def pdf(pg, name):
    """The PDF a browser's 'Save as PDF' makes of the page as it stands, and its text page
    by page - read with poppler's pdftotext, which maps the font's figures back to digits
    where pypdf does not. Making it fires the page's afterprint, as closing the dialog does."""
    out = TMP / name
    pg.pdf(path=str(out), format="A4", prefer_css_page_size=True, print_background=True)
    r = PdfReader(str(out))
    text = []
    for i in range(len(r.pages)):
        if shutil.which("pdftotext"):
            t = subprocess.run(["pdftotext", "-f", str(i + 1), "-l", str(i + 1), "-layout", str(out), "-"],
                               capture_output=True, text=True).stdout
        else:
            t = r.pages[i].extract_text() or ""
        text.append(re.sub(r"\s+", " ", t))
    return r, text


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
    pg.evaluate("() => { window.__prints = 0; window.print = () => { window.__prints++; }; }")

    # ------------------------------------------------------------------ 1
    print("\n1. the button, and what pressing it does")
    st = pg.evaluate("""() => { const p = document.querySelector("#t-overall [data-panel='timeline']");
        const b = p.querySelector(":scope > .phead [data-act='printtl']"), h = p.querySelector(':scope > .phead');
        const r = b.getBoundingClientRect(), hr = h.getBoundingClientRect(), t = h.querySelector('h2').getBoundingClientRect();
        return {label: b.textContent.trim(), right: r.left > hr.left + hr.width / 2, top: Math.abs(r.top - t.top) < 20}; }""")
    check(st["label"] == "Print / PDF" and st["right"] and st["top"],
          "A 'PRINT / PDF' BUTTON AT THE TOP RIGHT OF THE PROJECT TIMELINE", str(st))
    title0 = pg.evaluate("document.title")
    pg.click("#t-overall [data-panel='timeline'] [data-act='printtl']")
    pg.wait_for_timeout(500)
    st = pg.evaluate("""() => ({prints: window.__prints, printing: document.body.classList.contains('ptl-printing'),
        rows: document.querySelectorAll('#printroot tbody tr').length,
        page: (document.getElementById('ptlpage') || {}).textContent || '', title: document.title,
        screen: getComputedStyle(document.getElementById('printroot')).display,
        overall: getComputedStyle(document.getElementById('t-overall')).display})""")
    check(st["prints"] == 1 and st["printing"] and st["rows"] == 62 and "size:landscape" in st["page"],
          "PRESSED, IT OPENS THE PRINT DIALOG ONCE — the 62 projects laid out, the page landscape",
          f"{st['rows']} rows")
    check(st["title"].startswith("Project timeline ") and st["title"] != title0,
          "and 'Save as PDF' is offered a name that says what the file is", st["title"])
    check(st["screen"] == "none" and st["overall"] != "none",
          "THE PRINT LAYOUT IS NEVER ON SCREEN — the page is as it was")

    # ------------------------------------------------------------------ 2
    print("\n2. the PDF")
    years = pg.evaluate("() => [...document.querySelectorAll('#printroot thead .pa-yr')].map(t => t.textContent)")
    labels = pg.evaluate("() => [...document.querySelectorAll('#printroot .pb-lab')]"
                         ".filter(t => t.textContent === 'Conduct (final)').length")
    r, pages = pdf(pg, "all.pdf")
    w, h = (float(v) for v in r.pages[0].mediabox[2:])
    check(w > h and len(pages) > 1, "LANDSCAPE, AND MORE THAN ONE PAGE FOR 62 PROJECTS",
          f"{len(pages)} pages, {w:.0f}x{h:.0f} pt")
    every = len(years) >= 3 and all(t.count("Project timeline") >= 1 and "62 of 62 projects" in t and "No filters" in t
                and "Project" in t and all(y in t for y in years) and f"Page {i + 1} of {len(pages)}" in t
                for i, t in enumerate(pages))
    check(every, "THE HEADING IS ON EVERY PAGE — title, what the filters leave, the column head, "
          "the years, and the page's number", f"years {', '.join(years)}")
    want = pg.evaluate("""() => activeProjects().slice().sort(byRank).map(p => [S.model.projects[p].project_name, p])""")
    found, order_ok, whole = [], True, True
    for n, (name, pid) in enumerate(want):
        hits = [i for i, t in enumerate(pages) if re.search(rf"{re.escape(name)}\b", t)]
        found.append(len(hits))
        if hits and not re.search(rf"{re.escape(pid)}\b", pages[hits[0]]):
            whole = False
    check(all(k == 1 for k in found), "EVERY PROJECT ONCE", f"{sum(found)} of {len(want)}")
    flat = " ".join(pages)
    pos = [flat.find(name + " ") for name, _ in want]
    check(all(a < b_ for a, b_ in zip(pos, pos[1:])) and pos[0] >= 0,
          "in the order the screen shows them")
    check(whole, "and each row whole on its page — the name and the identifier under it together")
    st = pg.evaluate("""() => ({printing: document.body.classList.contains('ptl-printing'),
        page: !!document.getElementById('ptlpage'), root: document.getElementById('printroot').innerHTML,
        title: document.title})""")
    check(not st["printing"] and not st["page"] and st["root"] == "" and st["title"] == title0,
          "WHEN THE PRINT IS DONE EVERYTHING IS PUT BACK — the layout, landscape, and the title")
    # ... and once more in the key's list of the periods on the print, on the last page.
    dup = sum(t.count("Conduct (final)") for t in pages) - int("Periods on this print" in pages[-1])
    check(labels > 0 and dup == labels,
          "a band's name is in the PDF's text once, so a search finds each band once",
          f"{dup} found for {labels} labelled band(s)")
    pg.evaluate("() => preparePrintTimeline()")
    pg.evaluate("""() => { const t = document.querySelector('#printroot table'), h = t.tHead;
        const tb = document.createElement('tbody'); [...h.rows].forEach(r => tb.appendChild(r));
        h.remove(); t.insertBefore(tb, t.tBodies[0]); }""")
    _, broken = pdf(pg, "broken.pdf")
    check(sum("62 of 62 projects" in t for t in broken) == 1,
          "   (with the heading moved out of the table's head it is on the first page only, so "
          "the check above can fail)")
    pg.evaluate("() => ptlCleanup()")

    # ------------------------------------------------------------------ 3
    print("\n3. filtered")
    pg.evaluate("() => { S.f.type = new Set(['NewDrug CT']); S.f.status = new Set(['Active']); "
                "renderAll(); showTab('t-overall'); }")
    pg.wait_for_timeout(900)
    shown = pg.evaluate("() => activeProjects().slice().sort(byRank).map(p => S.model.projects[p].project_name)")
    others = pg.evaluate("""() => Object.keys(S.model.projects).filter(p => !activeProjects().includes(p))
        .map(p => S.model.projects[p].project_name)""")
    pg.click("#t-overall [data-panel='timeline'] [data-act='printtl']")
    pg.wait_for_timeout(500)
    _, pages = pdf(pg, "filtered.pdf")
    flat = " ".join(pages)
    check(shown and all(re.search(rf"{re.escape(n)}\b", flat) for n in shown)
          and not any(re.search(rf"{re.escape(n)}\b", flat) for n in others),
          "FILTERED, IT PRINTS THE PROJECTS THE FILTERS LEAVE — and no others",
          f"{len(shown)} of {len(shown) + len(others)}")
    check(all(f"{len(shown)} of 62 projects" in t and "Project type: NewDrug CT" in t
              and "Project status: Active" in t for t in pages),
          "and every page says which filters", f"{len(pages)} page(s)")
    pg.evaluate("() => window.dispatchEvent(new Event('afterprint'))")

    # ------------------------------------------------------------------ 4
    print("\n4. the light colours, and nothing to print")
    pg.emulate_media(color_scheme="dark")
    pg.wait_for_timeout(300)
    pg.evaluate("() => preparePrintTimeline()")
    st = pg.evaluate("""() => ({key: getComputedStyle(document.querySelector('#printroot .pb-ms.key')).fill,
        screen: getComputedStyle(document.documentElement).getPropertyValue('--crit').trim(),
        ink: getComputedStyle(document.querySelector('#printroot .pn')).color})""")
    check(st["key"] == "rgb(215, 0, 21)" and st["ink"] == "rgb(29, 29, 31)" and st["screen"] != "#d70015",
          "A DARK SCREEN STILL PRINTS THE LIGHT COLOURS — dark ink, the light theme's red",
          f"screen --crit {st['screen']}, print {st['key']}")
    pg.evaluate("() => { ptlCleanup(); }")
    pg.emulate_media(color_scheme="light")
    pg.evaluate("() => { S.f.type = new Set(['NewDrug CT']); S.f.status = new Set(['(no such status)']); "
                "renderAll(); showTab('t-overall'); window.__prints = 0; }")
    pg.wait_for_timeout(700)
    pg.evaluate("() => printTimeline()")
    pg.wait_for_timeout(300)
    st = pg.evaluate("() => ({prints: window.__prints, root: (document.getElementById('printroot') || {}).innerHTML || '', "
                     "banner: document.getElementById('banner').textContent})")
    check(st["prints"] == 0 and st["root"] == "" and "Nothing to print" in st["banner"],
          "NOTHING TO PRINT IS SAID, AND NO DIALOG OPENS", st["banner"][:50])

    check(not errors, "no uncaught errors in the page", "; ".join(errors[:2]))
    b.close()

print()
print("FAILURES: " + (", ".join(fails) if fails else "none"))
sys.exit(1 if fails else 0)
