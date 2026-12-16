"""R-84, request 1, in the desktop application - who is using it is what Windows says.

Asked for from the field: nobody may change the name their work is recorded under - not
when they sign in, not at any step of a change or a confirmation - and the identity is the
Windows account of the PC. The browser half of the request (the roles, the scope, the
Users tab, the lock) is tools/test_r84.py; this is the half only the desktop application
has, on the real server with a real browser:

  * There is no sign-in card and no 'Change who you are' - the server reads the Windows
    sign-in (USERNAME) and the page is told it. A request to set a name is refused.
  * The strip names the sign-in, and once a plan is open the plan's name for it.
  * In a plan with access control, the sign-in decides what the person sees: its App admin
    sees everything, and a sign-in the plan does not know sees nothing of it.
  * A Member (read-only) has nothing to save.

    python tools/build_python_app.py && python tools/test_r84_desktop.py
"""

import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import prap_io  # noqa: E402

PKG = ROOT / "dist" / "PM_APP_py"
DUMMY = ROOT / "templates" / "PRAP_SourceData_Dummy_10x10_v1.19.xlsx"
KNOWN_CHROME = "/opt/pw-browsers/chromium-1194/chrome-linux/chrome"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="pm-r84-"))

fails = []


def check(ok, label, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'} {label}{'   ' + detail if detail else ''}")
    if not ok:
        fails.append(label)


# A plan with access control: Kim S. (kim.s) its App admin, Jung Y. (jung.y) a Member.
sheets = prap_io.read_xlsx(DUMMY)
plan_json = TMP / "controlled.prap.json"
prap_io.write_json(sheets, plan_json)
d = json.loads(plan_json.read_text())
for r in d["sheets"]["Person"]:
    if r["person_id"] == "PSN-001":
        r.update({"user_id": "kim.s", "app_role": "App admin"})
    if r["person_id"] == "PSN-005":
        r.update({"user_id": "jung.y", "app_role": "Member (read-only)"})
plan_json.write_text(json.dumps(d))


def start(user):
    home = TMP / user
    app_dir = home / "PM_APP"
    shutil.copytree(PKG, app_dir, ignore=shutil.ignore_patterns("data"))
    env = {**os.environ, "DISPLAY": "", "USERNAME": user, "USER": user}
    proc = subprocess.Popen([sys.executable, str(app_dir / "PM_APP.py"), "--no-browser"],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
    for _ in range(200):
        line = proc.stdout.readline()
        if "http://127.0.0.1" in line and "?k=" in line:
            full = line.strip()
            return proc, full.split("/?k=")[0], full.split("/?k=")[1]
    return proc, None, None


def open_plan(pg):
    pg.evaluate("""async (p) => {
        const bytes = new TextEncoder().encode(p.text);
        await window.__pm.adoptBytes(p.name, bytes); }""",
                {"name": "controlled.prap.json", "text": plan_json.read_text()})
    pg.wait_for_timeout(2500)


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=KNOWN_CHROME if os.path.isfile(KNOWN_CHROME) else None)
    for user in ("kim.s", "nobody", "jung.y"):
        print(f"\nsigned in to Windows as {user}")
        proc, url, key = start(user)
        try:
            check(bool(url), "the desktop server starts", url or "")
            pg = b.new_page(viewport={"width": 1500, "height": 1000})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.on("dialog", lambda dlg: dlg.accept())
            pg.goto(f"{url}/?k={key}")
            pg.wait_for_timeout(1800)
            if user == "kim.s":
                check(pg.locator("[data-name]").count() == 0 and "Who is using this" not in pg.inner_text("body"),
                      "no sign-in card: nobody is asked who they are")
                check(pg.locator("[data-do=signin]").count() == 0
                      and "Change who you are" not in pg.content(),
                      "and there is no way to say you are somebody else")
                me = pg.evaluate("window.__pm.call('identity/get')")
                check(me.get("user") == user and me.get("name") == user,
                      "the server reads the sign-in from Windows", str(me))
                refused = pg.evaluate("""async () => { try { await window.__pm.call('identity/set',
                    {identity: {name: 'Somebody else', department: ''}}); return false; }
                    catch (e) { return String(e.message || e); } }""")
                after = pg.evaluate("window.__pm.call('identity/get')")
                check(bool(refused) and after.get("user") == user,
                      "a request to set a name is refused, and changes nothing", str(refused)[:80])
                check(pg.inner_text("#pm-who").strip() == user and pg.evaluate("S.identity.user") == user,
                      "the strip names the sign-in", pg.inner_text("#pm-who"))
            open_plan(pg)
            acc = pg.evaluate("S.acc && [S.acc.on, S.acc.role, S.acc.locked]")
            if user == "kim.s":
                check(acc == [True, "App admin", ""], "the plan's App admin is let in as one", str(acc))
                check(pg.inner_text("#pm-who").strip() == "Kim S. (kim.s)"
                      and pg.evaluate("S.who") == "Kim S. (kim.s)",
                      "and from then on is named as the plan names them, with the sign-in beside it",
                      pg.inner_text("#pm-who"))
                check(not pg.evaluate("el('tabs').hidden") and pg.evaluate("activeProjects().length") == 10,
                      "and sees the whole plan")
            elif user == "nobody":
                check(acc == [True, "", "unregistered"], "a sign-in the plan does not know is not let in",
                      str(acc))
                check(pg.evaluate("el('tabs').hidden") and not pg.evaluate("el('acclock').hidden")
                      and "nobody" in pg.inner_text("#acclock"),
                      "it sees the lock, naming the sign-in, and nothing of the plan")
            else:
                check(acc == [True, "Member (read-only)", ""], "a Member is let in, to read", str(acc))
                pg.evaluate("window.__pm.call && document.querySelector('[data-do=save]')?.click()")
                pg.wait_for_timeout(600)
                check("nothing of yours to save" in pg.inner_text("#banner"),
                      "and has nothing to save", pg.inner_text("#banner")[:80])
            check(not errs, "no script errors", "; ".join(errs[:2]))
            pg.close()
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
    b.close()

print("\nFAILURES: " + ", ".join(fails) if fails else "\nALL PASSED")
sys.exit(1 if fails else 0)
