"""The Project timeline's print holds the timeline and nothing else (R-74).

Reported from the field: 'Print / PDF' printed the whole Overall tab - the tiles, the
charts, the tables - instead of the timeline laid out as the sample PDF.

Why: the first version (R-73) laid the print out inside the page, hid the rest of the
page for print, and put the page back on 'afterprint'. Chrome and Edge fire that event as
soon as the preview has first been drawn, while the dialog is still open; the next time
the preview is drawn - a setting changed, or Save pressed - it is drawn from the page as
it then is, which by then is the whole Overall tab again. A PDF made straight from the
page, as R-73's test made it, never sees that.

What is checked, with the fault put back where a guard could pass without working:

  * The document the button prints is a frame of its own holding the timeline and nothing
    else - none of the Overall tab's other sections - and its PDF is the sample's: the
    heading on every page, numbered, landscape.
  * Chrome's early 'afterprint' - on the page and on the frame - changes nothing: printed
    again from what is there afterwards, it is still the timeline, page for page.
  * The page on screen is never touched, so its own print (Ctrl+P) is the page, as it
    always was - which is also the proof that the content check above can fail: the page
    printed carries exactly the sections the timeline's print must not.
  * One frame, reused: a second print replaces the first.
  * The demo build runs - its data is put at the page's end, which a closing tag inside
    the script's own strings would have moved - and the real print call returns cleanly.

    python tools/test_r74.py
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
DEMO = (ROOT / "app" / "PRAP_Demo.html").as_uri()
CHROME = "/opt/pw-browsers/chromium-1194/chrome-linux/chrome"
DUMMY = ROOT / "templates" / "PRAP_SourceData_Dummy_v1.27.xlsx"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="prap_r74_"))
# Text that is on the Overall tab and must not be on the timeline's print.
OTHERS = ["Monthly resource trend", "Monthly demand by project", "Resource by project",
          "Resource by person", "Horizon and filters", "PROJECTS IN VIEW", "Load workbook"]

fails = []


def check(ok, label, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'} {label}{'   ' + detail if detail else ''}")
    if not ok:
        fails.append(label)


def text_of(path):
    r = PdfReader(str(path))
    out = []
    for i in range(len(r.pages)):
        if shutil.which("pdftotext"):
            t = subprocess.run(["pdftotext", "-f", str(i + 1), "-l", str(i + 1), "-layout", str(path), "-"],
                               capture_output=True, text=True).stdout
        else:
            t = r.pages[i].extract_text() or ""
        out.append(re.sub(r"\s+", " ", t))
    return r, out


def pdf_of(b, html, name):
    """What 'Save as PDF' makes of a document, page by page."""
    q = b.new_page()
    q.set_content(html)
    q.wait_for_timeout(200)
    out = TMP / name
    q.pdf(path=str(out), format="A4", prefer_css_page_size=True, print_background=True)
    q.close()
    return text_of(out)


FRAME_HTML = "() => document.getElementById('ptlframe').contentDocument.documentElement.outerHTML"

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
    pg.evaluate("""() => { window.__real = PTL.print; window.__prints = 0;
        PTL.print = w => { window.__prints++; }; }""")

    # ------------------------------------------------------------------ 1
    print("\n1. what is printed")
    title0, cls0 = pg.evaluate("[document.title, document.body.className]")
    pg.click("#t-overall [data-panel='timeline'] [data-act='printtl']")
    pg.wait_for_timeout(500)
    html = pg.evaluate(FRAME_HTML)
    st = pg.evaluate("""() => { const d = document.getElementById('ptlframe').contentDocument;
        return {kids: [...d.body.children].map(e => e.className), rows: d.querySelectorAll('tbody tr').length}; }""")
    check(st["kids"] == ["ptl"] and st["rows"] == 62 and not any(o in html for o in OTHERS),
          "THE DOCUMENT PRINTED HOLDS THE TIMELINE AND NOTHING ELSE — none of the Overall tab's "
          "other sections", f"{st['rows']} rows")
    r, pages = pdf_of(b, html, "print.pdf")
    w, h = (float(v) for v in r.pages[0].mediabox[2:])
    # Five pages before the rows carried their names (R-85), six since.
    check(w > h and len(pages) == 6 and not any(o in t for o in OTHERS for t in pages)
          and all("62 of 62 projects" in t and f"Page {i + 1} of 6" in t for i, t in enumerate(pages)),
          "ITS PDF IS THE SAMPLE'S — six landscape pages of the timeline, the heading on each, numbered",
          f"{len(pages)} pages, {w:.0f}x{h:.0f}")

    # ------------------------------------------------------------------ 2
    print("\n2. Chrome's early 'afterprint'")
    pg.evaluate("""() => { window.dispatchEvent(new Event('afterprint'));
        document.getElementById('ptlframe').contentWindow.dispatchEvent(new Event('afterprint')); }""")
    pg.wait_for_timeout(300)
    again = pg.evaluate(FRAME_HTML)
    _, pages2 = pdf_of(b, again, "redrawn.pdf")
    check(again == html and pages2 == pages,
          "THE PREVIEW REDRAWN AFTER IT IS STILL THE TIMELINE — page for page, nothing put back "
          "under the dialog")

    # ------------------------------------------------------------------ 3
    print("\n3. the page on screen")
    st = pg.evaluate("""() => ({title: document.title, cls: document.body.className,
        styles: [...document.querySelectorAll('style')].some(s => /@page/.test(s.textContent)),
        tiles: getComputedStyle(document.querySelector('#t-overall .panel')).display})""")
    check(st["title"] == title0 and st["cls"] == cls0 and not st["styles"] and st["tiles"] != "none",
          "THE PAGE IS NEVER TOUCHED — its title, its classes, no page setting of its own")
    pg.pdf(path=str(TMP / "page.pdf"), format="A4", print_background=True)
    _, own = text_of(TMP / "page.pdf")
    flat = " ".join(own)
    check(sum(o in flat for o in OTHERS) >= 3,
          "so its own print (Ctrl+P) is the page, as it always was — the very sections the "
          "timeline's print leaves out, so the check above can fail",
          f"{sum(o in flat for o in OTHERS)} of them")

    # ------------------------------------------------------------------ 4
    print("\n4. one frame, reused")
    pg.evaluate("() => { S.f.type = new Set(['NewDrug CT']); renderAll(); showTab('t-overall'); }")
    pg.wait_for_timeout(800)
    pg.click("#t-overall [data-panel='timeline'] [data-act='printtl']")
    pg.wait_for_timeout(400)
    st = pg.evaluate("""() => ({frames: document.querySelectorAll('iframe#ptlframe').length,
        rows: document.getElementById('ptlframe').contentDocument.querySelectorAll('tbody tr').length,
        want: activeProjects().length, prints: window.__prints})""")
    check(st["frames"] == 1 and st["rows"] == st["want"] and st["rows"] < 62 and st["prints"] == 2,
          "A SECOND PRINT REPLACES THE FIRST — one frame, holding the projects the filters now leave",
          f"{st['rows']} rows")
    pg.evaluate("() => { PTL.print = window.__real; }")
    pg.click("#t-overall [data-panel='timeline'] [data-act='printtl']")
    pg.wait_for_timeout(800)
    check(not errors, "the real print call returns cleanly", "; ".join(errors[:2]))

    # ------------------------------------------------------------------ 5
    print("\n5. the demo")
    built = (ROOT / "app" / "PRAP.html").read_text(encoding="utf-8")
    check(built.count("</html>") == 1,
          "THE PAGE'S CLOSING TAG IS IN THE PAGE ONCE — not in a string of its own script, where "
          "the demo builder would put its data")
    d = b.new_page(viewport={"width": 1500, "height": 950})
    derr = []
    d.on("pageerror", lambda e: derr.append(str(e)))
    d.goto(DEMO)
    d.wait_for_function("() => typeof S !== 'undefined' && !!S.model", timeout=60000)
    d.evaluate("() => { PTL.print = w => { window.__ok = w.document.querySelectorAll('tbody tr').length; }; }")
    d.click("#t-overall [data-panel='timeline'] [data-act='printtl']")
    d.wait_for_timeout(400)
    check(d.evaluate("window.__ok") == 62 and not derr,
          "AND THE DEMO RUNS, AND PRINTS ITS 62 PROJECTS", "; ".join(derr[:1]))

    b.close()

print()
print("FAILURES: " + (", ".join(fails) if fails else "none"))
sys.exit(1 if fails else 0)
