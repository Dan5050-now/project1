"""R-79, request 3 - the desktop edition keeps what was CONFIRMED when a team plan's hold
may lapse.

A team plan is held while a window works on it, and the hold lapses after half an hour
unheard from - a laptop asleep, a screen locked. Changes confirmed with Save changes were
still only on screen until somebody chose File -> Save plan, so a hold that lapsed took
them out of reach. Now, while this window holds a team plan and has confirmed changes the
plan does not have yet, they are saved into it after five minutes without input, and when
the window is hidden - what was CONFIRMED only: anything still pending stays on screen,
as unsaved as it was.

What is checked, on the real desktop server with a real browser:

  * Confirmed and pending changes; not yet idle: nothing is written. Idle five minutes:
    the confirmed change is in the team's file and the pending one is not, and is still
    pending on screen - and before, the file did not have it, so the check can fail.
  * Nothing new confirmed: nothing to save.
  * The window hidden: what was confirmed since is saved.
  * The time-out pop-up says what was saved before the hold lapsed.
  * A plan in My plans takes no hold and is never written to behind the user's back.

    python tools/build_python_app.py && python tools/test_r79_desktop.py
"""

import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
PKG = ROOT / "dist" / "PM_APP_py"
DUMMY = ROOT / "templates" / "PRAP_SourceData_Dummy_10x10_v1.19.xlsx"
KNOWN_CHROME = "/opt/pw-browsers/chromium-1194/chrome-linux/chrome"

fails = []


def check(ok, label, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'} {label}{'   ' + detail if detail else ''}")
    if not ok:
        fails.append(label)


def has(path, text):
    return text in pathlib.Path(path).read_text(encoding="utf-8")


home = pathlib.Path(tempfile.mkdtemp(prefix="pm-r79-"))
app_dir = home / "PM_APP"
shutil.copytree(PKG, app_dir, ignore=shutil.ignore_patterns("data"))
proc = subprocess.Popen([sys.executable, str(app_dir / "PM_APP.py"), "--no-browser"],
                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                        env={**os.environ, "DISPLAY": ""})
url = key = None
for _ in range(200):
    line = proc.stdout.readline()
    if "http://127.0.0.1" in line and "?k=" in line:
        full = line.strip()
        url, key = full.split("/?k=")[0], full.split("/?k=")[1]
        break

try:
    check(bool(url), "the desktop server starts", url or "")
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=KNOWN_CHROME if os.path.isfile(KNOWN_CHROME) else None)
        pg = b.new_page(viewport={"width": 1500, "height": 1000})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("dialog", lambda d: d.accept())
        pg.goto(f"{url}/?k={key}")
        pg.wait_for_timeout(1500)
        if pg.locator("[data-name]").count():
            pg.fill("[data-name]", "Test Person")
            pg.fill("[data-dept]", "Verification")
            pg.click("[data-ok]")
            pg.wait_for_timeout(600)
        pg.evaluate("""async (p) => { const r = await window.__pm.call('file/openSource', {path: p});
            const bytes = Uint8Array.from(atob(r.bytes), c => c.charCodeAt(0));
            await window.__pm.adoptBytes(r.name, bytes); }""", str(DUMMY))
        pg.wait_for_timeout(2500)
        where = pg.evaluate("() => window.__pm.state().where")
        plan = os.path.join(where["shared"], "team-r79.prap")
        pg.evaluate("""async (p) => { const sheets = {}; for (const s of REQUIRED_SHEETS) sheets[s] = rawToRows(s);
            await window.__pm.call('ws/saveAs', {sheets, ref: p}); await window.__pm.openPlan(p); }""", plan)
        pg.wait_for_timeout(1500)
        st = pg.evaluate("() => window.__pm.state()")
        check(os.path.abspath(st["ref"] or "") == os.path.abspath(plan) and not st["privatePlan"],
              "a team plan, open in this window", os.path.basename(plan))

        row = pg.evaluate("() => S.model.raw.Project[0].__row")
        edit = "(a) => applyEdit('Project', a[0], a[1], a[2], document.createElement('td'))"
        pg.evaluate("() => window.__pm.takeClaimOnEdit()")       # as the first edit does
        pg.evaluate(edit, [row, "note_1", "R79 confirmed"])
        pg.wait_for_timeout(600)
        check(pg.evaluate("() => window.__pm.state().holds"), "and held by it once editing starts")
        pg.evaluate("() => saveEdits()")
        pg.wait_for_timeout(800)
        pg.evaluate(edit, [row, "note_2", "R79 pending"])
        pg.wait_for_timeout(600)
        st = pg.evaluate("() => window.__pm.state()")
        check(st["confirmedUnsaved"] and pg.evaluate("() => S.pending.length") == 1
              and not has(plan, "R79 confirmed"),
              "one change confirmed with Save changes, one still pending — and the team's file "
              "has neither yet (so the check below can fail)")

        pg.evaluate("() => window.__pm.idleFor(60 * 1000)")
        r = pg.evaluate("() => window.__pm.idleCheck()")
        pg.wait_for_timeout(500)
        check(r is False and not has(plan, "R79 confirmed"),
              "a minute without input: nothing is written")

        pg.evaluate("() => window.__pm.idleFor(6 * 60 * 1000)")
        r = pg.evaluate("() => window.__pm.idleCheck()")
        pg.wait_for_timeout(800)
        st = pg.evaluate("() => window.__pm.state()")
        banner = pg.evaluate("() => el('banner').textContent")
        check(r is True and has(plan, "R79 confirmed") and not has(plan, "R79 pending"),
              "IDLE FIVE MINUTES: WHAT WAS CONFIRMED IS SAVED TO THE TEAM'S PLAN — and what was "
              "still pending is not")
        check(pg.evaluate("() => S.pending.length") == 1 and not st["confirmedUnsaved"]
              and st["autoSavedAt"] and "confirmed changes were saved" in banner,
              "the pending change is still pending on screen, and the banner says what was saved",
              banner[:90])

        r = pg.evaluate("() => window.__pm.idleCheck()")
        check(r is False, "nothing new confirmed: nothing to save")

        pg.evaluate("() => discardEdits()")
        pg.wait_for_timeout(600)
        pg.evaluate(edit, [row, "note_3", "R79 hidden"])
        pg.wait_for_timeout(600)
        pg.evaluate("() => saveEdits()")
        pg.wait_for_timeout(800)
        pg.evaluate("() => window.__pm.idleFor(0)")
        pg.evaluate("""() => { Object.defineProperty(document, 'hidden', {configurable: true, get: () => true});
            document.dispatchEvent(new Event('visibilitychange')); }""")
        pg.wait_for_timeout(1200)
        pg.evaluate("() => { delete document.hidden; }")
        check(has(plan, "R79 hidden"),
              "THE WINDOW HIDDEN — what was confirmed since is saved at once")

        pg.evaluate("() => window.__pm.timedOut()")
        pg.wait_for_timeout(800)
        pop = pg.evaluate("() => (document.querySelector('.pm-alert') || {}).textContent || ''")
        check("What you had confirmed was saved to the team's" in pop,
              "THE TIME-OUT POP-UP SAYS WHAT WAS SAVED before the hold lapsed")
        pg.evaluate("() => { const b = document.querySelector('.pm-back'); if (b) b.remove(); }")

        before = pathlib.Path(plan).read_text(encoding="utf-8")
        pg.evaluate("() => window.__pm.saveMine()")
        pg.wait_for_timeout(1500)
        mine = pg.evaluate("() => window.__pm.state()")
        pg.evaluate(edit, [row, "note_4", "R79 mine"])
        pg.wait_for_timeout(600)
        pg.evaluate("() => saveEdits()")
        pg.wait_for_timeout(800)
        pg.evaluate("() => window.__pm.idleFor(6 * 60 * 1000)")
        r = pg.evaluate("() => window.__pm.idleCheck()")
        pg.wait_for_timeout(600)
        check(mine["privatePlan"] and r is False
              and pathlib.Path(plan).read_text(encoding="utf-8") == before
              and not has(mine["ref"], "R79 mine"),
              "A PLAN IN MY PLANS takes no hold, and nothing is written behind the user's back — "
              "neither to it nor to the team's")
        check(not errs, "no uncaught errors in the page", "; ".join(errs[:2]))
        b.close()
finally:
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
    proc.stdout.close()
    shutil.rmtree(home, ignore_errors=True)

print()
print("FAILURES: " + (", ".join(fails) if fails else "none"))
sys.exit(1 if fails else 0)
