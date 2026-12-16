"""R-84 - who is using the plan and what they may do; a project's resource issues on its
name; and the horizon a plan opens on.

Three requests from the field.

  1. Nobody may change the name their work is recorded under - not at sign-in, not at any
     step of a change or a confirmation. The identity is the Windows account; a Users tab
     assigns, revokes and details the rights. A user is a person of the plan (schema 20:
     user_id, team_name from its list ONLY, team_role from its list or typed, joined / left
     the team, Active or Inactivated, app role, all projects), and ProjectAccess grants
     projects. App admin: everything. Manager: their projects (all, and the right to create
     them, with All projects) and their own team's people. Member (read-only): the projects
     they are on, nothing changed. No active App admin: no control at all.
  2. A highlighted 'No assignment' / 'Insufficient assignment' button wherever a project is
     worked on, opening a table of the months and roles that are short; a month confirmed
     or accepted is not shown again.
  3. The horizon opens a year before the current month and runs two years after it.

Checked in a real browser against the built page. The desktop application's own half -
the sign-in read from Windows, no sign-in card, a typed name refused - is in
tools/test_r84_desktop.py.

    python tools/test_r84.py
"""

import json
import pathlib
import sys
import tempfile

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import prap_io  # noqa: E402

APP = (ROOT / "app" / "PRAP.html").as_uri()
FIX = ROOT / "templates" / "PRAP_SourceData_Dummy_10x10_v1.19.xlsx"
TEMPLATE = ROOT / "templates" / "PRAP_SourceData_Template_v1.25.xlsx"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="r84-"))
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else None

fails = []


def check(ok, label, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'} {label}{'   ' + detail if detail else ''}")
    if not ok:
        fails.append(label)


BASE = TMP / "base.prap.json"
prap_io.write_json(prap_io.read_xlsx(FIX), BASE)

ADMIN = {"user": "kim.s", "account": "kim.s"}          # PSN-001, Clinical Operations
MGR = {"user": "LEE.H", "account": "lee.h"}            # PSN-003, Data Management - case differs
ALLMGR = {"user": "oh.k", "account": "oh.k"}           # PSN-007, Programming, all projects
MEMBER = {"user": "jung.y", "account": "jung.y"}       # PSN-005, Data Management
OFF = {"user": "choi.m", "account": "choi.m"}          # PSN-004, inactivated
NOROLE = {"user": "han.b", "account": "han.b"}         # PSN-006, a sign-in and no role
STRANGER = {"user": "nobody", "account": "nobody"}


def users_plan(path, change=None):
    """The fixture with users: an App admin, two Managers, a Member, an inactivated user and
    one with no role, and PRJ-002 granted to the first Manager."""
    doc = json.loads(BASE.read_text())
    sh = doc["sheets"]
    who = {"PSN-001": ("kim.s", "App admin", None, None),
           "PSN-003": ("lee.h", "Manager", None, None),
           "PSN-007": ("oh.k", "Manager", "Yes", None),
           "PSN-005": ("jung.y", "Member (read-only)", None, None),
           "PSN-004": ("choi.m", "Member (read-only)", None, "Inactivated"),
           "PSN-006": ("han.b", None, None, None)}
    for r in sh["Person"]:
        if r["person_id"] in who:
            u, role, allp, st = who[r["person_id"]]
            r.update({"user_id": u, "app_role": role, "all_projects": allp, "user_status": st})
    sh["ProjectAccess"] = [{"project_id": "PRJ-002", "person_id": "PSN-003", "note_1": None}]
    if change:
        change(sh)
    path.write_text(json.dumps(doc))
    return path


USERS = users_plan(TMP / "users.prap.json")


def load(pg, path, ident=None):
    pg.evaluate("(i) => { S.identity = i; S.fileName = ''; }", ident)
    pg.set_input_files("#picker", str(path))
    pg.wait_for_timeout(400)
    if pg.evaluate("!!el('replace') && el('replace').open"):      # work in the plan on screen
        pg.click("#rpYes")
    pg.wait_for_function("() => S.model && S.calc && S.fileName", timeout=60000)
    pg.wait_for_timeout(700)


def as_user(pg, ident, tab=None):
    """The same plan, opened by somebody else - the rights are worked out at load."""
    pg.evaluate("""([i, t]) => { S.identity = i; refreshAccess(); fillFilters();
        el('tabs').hidden = el('filterbar').hidden = !!S.acc.locked;
        renderAll(); showTab(t || S.tab); showAccessState(); }""", [ident, tab])
    pg.wait_for_timeout(350)


def ed(pg, scope):
    return pg.locator(f"{scope} td[contenteditable=true]").count()


with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1500, "height": 950})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    asked = []

    def on_dialog(d):
        asked.append(d.message)
        d.accept()
    pg.on("dialog", on_dialog)
    pg.goto(APP)
    pg.wait_for_timeout(300)

    # ================================================================= 3. the horizon
    print("3. the horizon a plan opens on")
    load(pg, FIX)
    h = pg.evaluate("[S.from - nowKey(), S.to - nowKey(), isoOf(S.from), isoOf(S.to)]")
    check(h[0] == -12 and h[1] == 24,
          "it opens a year before the current month and runs two years after it", f"{h[2]} to {h[3]}")
    pg.evaluate("S.from = nowKey() + 3; S.to = nowKey() + 5; writeHorizon && writeHorizon();")
    pg.click("#resetFilters") if pg.locator("#resetFilters").count() else pg.evaluate("defaultHorizon()")
    pg.wait_for_timeout(300)
    h2 = pg.evaluate("[S.from - nowKey(), S.to - nowKey()]")
    check(h2 == [-12, 24], "Reset filters goes back to it", str(h2))
    check(pg.evaluate("el('filterbar').textContent.replace(/\\s+/g, ' ').includes('a year before this "
                      "month and two years after it')"),
          "and the filter bar's explanation says so")

    # ================================================================= 1. schema 20
    print("\n1a. schema 20 - the person as a user, and project access")
    hdr = pg.evaluate("S.headers.Person")
    want = ["user_id", "team_name", "team_role", "team_joined", "team_left", "user_status",
            "app_role", "all_projects"]
    check(all(c in hdr for c in want) and hdr.index("user_id") == hdr.index("employment_end") + 1,
          "Person carries the eight user columns, after the employment dates", ", ".join(want))
    check(pg.evaluate("S.headers.ProjectAccess") == ["project_id", "person_id", "note_1"],
          "ProjectAccess is a sheet of its own")
    labels = pg.evaluate("['user_id','team_name','team_role','team_joined','team_left','user_status','app_role','all_projects'].map(c => COLUMN_LABEL[c])")
    check(all(labels), "every new column has a plain name", " · ".join(labels))
    lists = pg.evaluate("[S.model.lists.team_name, S.model.lists.team_role, S.model.lists.issue_kind]")
    check(lists[0] and lists[1] and "insufficient" in lists[2],
          "the value lists team_name and team_role are on General assumptions, and issue_kind "
          "has 'insufficient'", f"{len(lists[0])} teams, {len(lists[1])} roles")
    check(not pg.evaluate("S.model.findings.filter(f => /V-4[345]/.test(f.rule)).length"),
          "the fixture raises none of the new rules")
    st = pg.evaluate("[S.acc.on, S.acc.admin, S.acc.locked]")
    check(st == [False, True, ""], "a plan with no App admin has no access control - anyone may "
          "do anything", str(st))
    check(not pg.evaluate("document.querySelector('nav [data-tab=t-users]').hidden"),
          "and it has a Users tab")
    pg.click("nav [data-tab=t-users]")
    pg.wait_for_timeout(400)
    check("Access control is OFF" in pg.inner_text("#t-users"), "which says control is off")
    check(pg.locator("#t-users .accrights tbody tr").count() >= 9,
          "and what each role may do, function by function",
          f"{pg.locator('#t-users .accrights tbody tr').count()} rows")
    pg.evaluate("S.identity = null")

    # ---- the rules ------------------------------------------------------------------
    print("\n1b. V-43, V-44, V-45, V-05 - and the reference agrees")
    def bad(sh):
        P = {r["person_id"]: r for r in sh["Person"]}
        P["PSN-002"]["team_name"] = "Data Mangement"                      # V-43
        P["PSN-008"].update({"user_id": "KIM.S"})                         # V-44 duplicate
        P["PSN-009"].update({"user_id": "yoon.t", "app_role": "Owner"})   # V-44 role
        P["PSN-010"].update({"user_id": "nam.r", "app_role": "Manager", "user_status": "Gone"})
        P["PSN-002"].update({"team_joined": "2026-05-01", "team_left": "2026-01-31"})  # V-05
        sh["ProjectAccess"] += [{"project_id": "PRJ-999", "person_id": "PSN-003", "note_1": None},
                                {"project_id": "PRJ-001", "person_id": "PSN-999", "note_1": None},
                                {"project_id": "PRJ-002", "person_id": "PSN-003", "note_1": None},
                                {"project_id": "PRJ-004", "person_id": "PSN-002", "note_1": None}]
    BAD = users_plan(TMP / "bad.prap.json", bad)
    load(pg, BAD, ADMIN)
    js = sorted(f for f in pg.evaluate("S.model.findings.map(f => f.sev + '|' + f.rule)")
                if f.split("|")[1] in ("V-43", "V-44", "V-45", "V-05"))
    M2 = prap_io.Model(prap_io.read_json(BAD))
    py = sorted(f"{f['sev']}|{f['rule']}" for f in M2.findings
                if f["rule"] in ("V-43", "V-44", "V-45", "V-05"))
    check("error|V-43" in js and js.count("error|V-44") >= 3 and "error|V-05" in js
          and js.count("error|V-45") == 2 and "warning|V-45" in js,
          "an unlisted team, a sign-in twice, a role and a status that are none of the ones there "
          "are, left before joining, and grants to nothing are all reported", ", ".join(js))
    check(js == py, "the Python reference reports exactly the same", ", ".join(py))
    msg = pg.evaluate("S.model.findings.find(f => f.rule === 'V-44' && /also/.test(f.msg)).msg")
    check("PSN-001" in msg and "case" in msg, "a sign-in is one person whatever its case", msg[:110])
    # A team off the list is not taken as typed - it is Must fix. Since R-86 the App admin
    # is asked whether to add it to the list (tools/test_r86.py); declined, nothing changes.
    load(pg, USERS, ADMIN)
    pg.click("nav [data-tab=t-users]")
    pg.wait_for_timeout(400)
    r2 = pg.evaluate("S.model.raw.Person.find(r => r.person_id === 'PSN-002').__row")
    out = pg.evaluate("""(row) => { const td = document.querySelector(`#t-users td[data-row="${row}"][data-col="team_name"]`);
        const real = window.confirm; window.confirm = () => false;
        td.textContent = 'Data Mangement'; applyEdit('Person', row, 'team_name', 'Data Mangement', td);
        window.confirm = real;
        return [S.model.raw.Person.find(r => r.__row === row).team_name, S.pending.length]; }""", r2)
    check(out == ["Clinical Operations", 0], "a team that is not on the list is not taken as typed - "
          "declined, nothing changes", str(out))
    out = pg.evaluate("""(row) => { const td = document.querySelector(`#t-users td[data-row="${row}"][data-col="team_role"]`);
        applyEdit('Person', row, 'team_role', 'Data steward', td);
        return S.model.raw.Person.find(r => r.__row === row).team_role; }""", r2)
    check(out == "Data steward", "a team role that is not on the list is accepted - it is a "
          "description", out)
    pg.evaluate("discardEdits()")

    # ---- the first App admin ----------------------------------------------------------
    print("\n1c. nobody to control it, so anyone - and the first App admin")
    load(pg, FIX, ADMIN)
    pg.click("nav [data-tab=t-users]")
    pg.wait_for_timeout(400)
    check(pg.locator("#usrMe").count() == 1 and pg.locator("[data-usr=me]").count() == 1,
          "with no App admin, whoever is signed in is offered 'Make me the App admin'")
    pg.select_option("#usrMe", "PSN-001")
    pg.click("[data-usr=me]")
    pg.wait_for_timeout(300)
    pend = pg.evaluate("S.pending.map(c => c.col + '=' + c.to)")
    check(pend == ["user_id=kim.s", "app_role=App admin", "user_status=Active"],
          "it puts the Windows sign-in on that person as an active App admin", ", ".join(pend))
    check(pg.evaluate("S.acc.on") is False, "and nothing changes until it is saved")
    pg.evaluate("saveEdits()")
    pg.wait_for_timeout(500)
    st = pg.evaluate("[S.acc.on, S.acc.role, S.acc.sid, whoLabel(), el('accWho').textContent]")
    check(st[:3] == [True, "App admin", "PSN-001"], "saved, access control is on and they are its "
          "App admin", str(st[:3]))
    check(st[3] == "Kim S. (kim.s)" and "App admin" in st[4],
          "and the name everything is recorded under is the plan's name for the sign-in", st[4])

    # ---- a Manager -------------------------------------------------------------------
    print("\n1d. a Manager - their projects, and their own team's people")
    load(pg, USERS, MGR)
    acc = pg.evaluate("[S.acc.role, S.acc.sid, S.acc.team, S.acc.locked]")
    check(acc == ["Manager", "PSN-003", "Data Management", ""],
          "the sign-in is matched whatever its case", str(acc))
    seen = pg.evaluate("activeProjects()")
    managed = pg.evaluate("activeProjects().filter(p => manageProject(p))")
    on = pg.evaluate("[...new Set(S.model.raw.Assignment.filter(a => a.person_id === 'PSN-003').map(a => a.project_id))].sort()")
    check(managed == ["PRJ-002"], "they manage the project granted to them", str(managed))
    check(sorted(seen) == sorted(set(on) | {"PRJ-002"}),
          "and see it and the projects they are on - nothing else", f"{len(seen)} projects")
    people = pg.evaluate("listedPeople().sort()")
    check(people == ["PSN-003", "PSN-004", "PSN-005", "PSN-006"],
          "they see the people of their own team only", str(people))
    check(pg.evaluate("fillFilters(); [...document.querySelectorAll('#fPers input[type=checkbox]')].length") in (0, 4)
          and pg.evaluate("Object.keys(S.model.people).filter(s => seePerson(s)).length") == 4,
          "and the filters offer no one else")
    pg.click("nav [data-tab=t-proj]")
    pg.wait_for_timeout(500)
    rows = pg.locator("#t-proj .data-t[data-sheet=Project] tbody tr[data-id]").count()
    check(rows == len(seen), "the Projects table lists what they see", f"{rows} rows")
    mine = pg.evaluate("""() => [...document.querySelectorAll('#t-proj .data-t[data-sheet=Project] tbody tr[data-id]')]
        .map(tr => [tr.dataset.id, tr.querySelectorAll('td[contenteditable=true]').length])""")
    check(all((n > 0) == (pid == "PRJ-002") for pid, n in mine),
          "only the project they manage can be changed", str([m for m in mine if m[1]]))
    check(pg.locator("#t-proj .data-t[data-sheet=Project] [data-ins]").count() == 0,
          "a Manager without All projects cannot create a project")
    other = next(p for p in seen if p != "PRJ-002")
    pg.evaluate(f"S.selProj = '{other}'; renderAll(); showTab('t-proj')")
    pg.wait_for_timeout(400)
    check(ed(pg, "#projDetail") == 0 and pg.locator("#t-proj [data-team]").count() == 0,
          "a project they are only on is read: no cell, no Change team", other)
    # behind the page: a cell of somebody else's project
    out = pg.evaluate("""() => { const pr = S.model.raw.Project.find(x => x.project_id === 'PRJ-001');
        const td = document.createElement('td'); document.body.appendChild(td);
        applyEdit('Project', pr.__row, 'project_name', 'CHANGED', td);
        return [pr.project_name, S.pending.length, td.classList.contains('bad') || !!document.querySelector('.flashbad, .badflash')]; }""")
    check(out[0] != "CHANGED" and out[1] == 0, "a cell of a project they do not manage is not "
          "changed, however it was reached", str(out[:2]))
    # a change slipped in behind the page is refused at Save
    pg.evaluate("""() => { const pr = S.model.raw.Project.find(x => x.project_id === 'PRJ-001');
        beginEditSession(); S.pending.push({at:new Date(), sheet:'Project', row:pr.__row, col:'note_1', from:null, to:'x'});
        pr.note_1 = 'x'; rebuild(true); }""")
    pg.evaluate("saveEdits()")
    pg.wait_for_timeout(300)
    check(pg.evaluate("S.pending.length") == 1 and "not yours to make" in pg.inner_text("#banner"),
          "and a change made behind the page is refused at Save, naming it",
          pg.inner_text("#banner")[:110])
    pg.evaluate("discardEdits()")
    # their own project: a real edit saves
    pg.evaluate("S.selProj = 'PRJ-002'; renderAll(); showTab('t-proj')")
    pg.wait_for_timeout(400)
    out = pg.evaluate("""() => { const pr = S.model.raw.Project.find(x => x.project_id === 'PRJ-002');
        const td = document.querySelector(`#t-proj td[data-row="${pr.__row}"][data-col="note_1"]`);
        td.textContent = 'managed'; applyEdit('Project', pr.__row, 'note_1', 'managed', td);
        saveEdits(); return [pr.note_1, S.pending.length]; }""")
    check(out == ["managed", 0], "a change to their own project is made and saved", str(out))
    # an assignment re-pointed at a project they do not manage
    out = pg.evaluate("""() => { const a = S.model.raw.Assignment.find(x => x.project_id === 'PRJ-002');
        const td = document.createElement('td'); document.body.appendChild(td);
        applyEdit('Assignment', a.__row, 'project_id', 'PRJ-004', td); return [a.project_id, S.pending.length]; }""")
    check(out == ["PRJ-002", 0], "and nobody can be moved from it to a project that is not theirs", str(out))
    # the person tab: their team; the user columns are an App admin's
    pg.click("nav [data-tab=t-pers]")
    pg.wait_for_timeout(500)
    cells = pg.evaluate("""() => Object.fromEntries([...document.querySelectorAll('#t-pers .data-t[data-sheet=Person] tbody tr:first-child td[data-col]')]
        .map(td => [td.dataset.col, td.isContentEditable]))""")
    check(cells.get("capacity_fte") and cells.get("team_role") and cells.get("team_left")
          and not any(cells.get(c) for c in ("user_id", "app_role", "user_status", "all_projects", "team_name")),
          "on their people they change the record and the team role and dates - not the sign-in, "
          "the role, the activation, All projects or the team",
          ", ".join(c for c, v in cells.items() if not v))
    pg.locator("#t-pers .data-t[data-sheet=Person] [data-ins]").first.click()
    pg.wait_for_timeout(300)
    newp = pg.evaluate("S.model.raw.Person.filter(r => r.__new).map(r => r.team_name)")
    check(newp == ["Data Management"], "a person they add joins their team", str(newp))
    pg.evaluate("discardEdits()")
    check(pg.evaluate("S.model.raw.Person.filter(r => r.__new).length") == 0,
          "and Leave without change takes the added row away again (it used to stay when the row "
          "was the session's first change)")
    # the team dialog lists their own people only
    pg.evaluate("openTeam('PRJ-002')")
    pg.wait_for_timeout(400)
    opts = pg.evaluate("[...document.querySelectorAll('#tmP option')].map(o => o.value).filter(Boolean).sort()")
    check(opts and set(opts) <= {"PSN-003", "PSN-004", "PSN-005", "PSN-006"},
          "Change team offers the people of their team", str(opts))
    pg.evaluate("el('teamdlg').close()")
    # a person of another team: no card
    pg.evaluate("openCard('person', 'PSN-001')")
    pg.wait_for_timeout(300)
    check(not pg.evaluate("el('carddlg') && el('carddlg').open")
          and "outside what you can open" in pg.inner_text("#banner"),
          "a person of another team has no card for them")
    check(pg.evaluate("exportWorkbook(false), /Only an App admin exports/.test(el('banner').textContent)"),
          "and the whole plan does not leave with them")
    iss = pg.evaluate("issues().filter(i => i.rec.project.length && !i.rec.project.some(p => seeProject(p))).length")
    check(iss == 0, "Data issues lists nothing about projects they cannot see")

    # ---- a Manager with All projects --------------------------------------------------
    print("\n1e. a Manager with All projects - and the projects they create stay theirs")
    as_user(pg, ALLMGR, "t-proj")
    check(pg.evaluate("[S.acc.allProjects, activeProjects().length]") == [True, 10],
          "they see and manage every project")
    check(pg.evaluate("[S.acc.team, listedPeople().sort().join()]")[1] == "PSN-007,PSN-008",
          "and the people of their own team only")
    pg.locator("#t-proj .data-t[data-sheet=Project] [data-ins]").first.click()
    pg.wait_for_timeout(300)
    nk = pg.evaluate("S.selProj")
    pg.evaluate("""(nk) => { const r = S.model.raw.Project.find(x => x.project_id === nk);
        const td = document.createElement('td'); document.body.appendChild(td);
        applyEdit('Project', r.__row, 'project_name', 'New study by Oh', td); saveEdits(); }""", nk)
    pg.wait_for_timeout(400)
    g = pg.evaluate("(nk) => S.model.raw.ProjectAccess.filter(x => x.project_id === nk).map(x => x.person_id)", nk)
    check(g == ["PSN-007"], "a project they create is granted to them as it is saved", f"{nk}: {g}")
    pg.evaluate("(nk) => { const r = S.model.raw.Project.find(x => x.project_id === nk); deleteRow('Project', r.__row); saveEdits(); }", nk)
    pg.wait_for_timeout(300)
    check(pg.evaluate("(nk) => [S.model.raw.ProjectAccess.filter(x => x.project_id === nk).length, S.pending.length]", nk) == [0, 0],
          "and deleting it takes the grant with it")

    # ---- a Member ---------------------------------------------------------------------
    print("\n1f. a Member (read-only)")
    as_user(pg, MEMBER, "t-overall")
    on = pg.evaluate("[...new Set(S.model.raw.Assignment.filter(a => a.person_id === 'PSN-005').map(a => a.project_id))].sort()")
    check(sorted(pg.evaluate("activeProjects()")) == on,
          "they see the projects they are assigned to - without being granted them", str(on))
    check(pg.evaluate("listedPeople()") == ["PSN-005"], "and themselves only")
    bad_tabs = []
    for t in ["t-overall", "t-proj", "t-pers", "t-issues", "t-gen", "t-users"]:
        pg.evaluate(f"showTab('{t}')")
        pg.wait_for_timeout(250)
        n = (ed(pg, f"#{t}") + pg.locator(f"#{t} [data-ins], #{t} [data-del], #{t} [data-team], "
             f"#{t} [data-act=blankms], #{t} [data-act=autoper], #{t} [data-mxadd], #{t} [data-usr], "
             f"#{t} [data-iss-acc], #{t} [data-cardadd]").count())
        if n:
            bad_tabs.append(f"{t}:{n}")
    check(not bad_tabs, "no tab offers a cell or a control that changes anything", ", ".join(bad_tabs))
    pg.evaluate(f"openCard('project', '{on[0]}')")
    pg.wait_for_timeout(300)
    check(pg.evaluate("el('carddlg').open") and ed(pg, "#carddlg") == 0
          and pg.locator("#carddlg [data-team], #carddlg [data-cardadd]").count() == 0,
          "a project's card reads, and offers nothing to change")
    pg.evaluate("closeCard()")
    check(pg.evaluate("document.body.classList.contains('acc-ro')"), "the page is marked read-only")

    # ---- nobody it lets in ------------------------------------------------------------
    print("\n1g. the lock")
    for ident, why in ((STRANGER, "unregistered"), (OFF, "inactive"), (NOROLE, "norole"), (None, "browser")):
        load(pg, USERS, ident)
        st = pg.evaluate("[S.acc.locked, el('acclock').hidden, el('tabs').hidden, el('filterbar').hidden, "
                         "[...document.querySelectorAll('section.tab')].every(s => s.hidden || !s.innerHTML.trim())]")
        check(st == [why, False, True, True, True],
              f"{why}: the plan is not shown, and the lock says why", str(st))
    check("PM_APP" in pg.inner_text("#acclock") and "Kim S." in pg.inner_text("#acclock"),
          "in a browser it points to the desktop application and names the App admins")
    check("Loaded" not in pg.inner_text("#banner") and "not open to you" in pg.inner_text("#banner"),
          "and not even the findings are listed", pg.inner_text("#banner")[:80])

    # ---- the name on everything -------------------------------------------------------
    print("\n1h. the name a change is recorded under cannot be typed")
    load(pg, USERS, ADMIN)
    pg.evaluate("openGap('PRJ-002', nowKey(), '')")
    pg.wait_for_timeout(300)
    gap_open = pg.evaluate("!!el('gapdlg') && el('gapdlg').open")
    if gap_open and pg.locator("#revBy").count():
        check(pg.evaluate("el('revBy').tagName") == "OUTPUT"
              and pg.inner_text("#revBy") == "Kim S. (kim.s)",
              "the review form shows who is signed in, and has nothing to type it into",
              pg.inner_text("#revBy"))
    pg.evaluate("el('gapdlg') && el('gapdlg').open && el('gapdlg').close()")
    pid = pg.evaluate("Object.keys(S.model.projects).find(p => resIssues(p))")
    pg.evaluate(f"openResIssue('{pid}')")
    pg.wait_for_timeout(300)
    check(pg.evaluate("el('resBy').tagName") == "OUTPUT" and pg.inner_text("#resBy") == "Kim S. (kim.s)",
          "and so does the resource issue's", pg.inner_text("#resBy"))
    pg.select_option("#resStatus", "Accepted")
    pg.fill("#resWhy", "A second data manager joins in March.")
    pg.click("[data-ressave]")
    pg.wait_for_timeout(400)
    by = pg.evaluate(f"[...new Set(S.model.raw.IssueReview.filter(r => r.project_id === '{pid}' && r.issue === 'insufficient').map(r => r.reviewed_by))]")
    check(by == ["Kim S. (kim.s)"], "the decision is recorded under it", str(by))
    pg.evaluate("saveEdits()")
    pg.wait_for_timeout(400)
    who = pg.evaluate("[...new Set(S.audit.map(a => a.who || a.by || a[2]))]")
    check(any("Kim S. (kim.s)" in str(w) for w in who), "and so is every change in the change log", str(who)[:80])

    # ---- the admin's own controls -----------------------------------------------------
    print("\n1i. the Users tab, for an App admin")
    pg.click("nav [data-tab=t-users]")
    pg.wait_for_timeout(400)
    check(pg.locator("#t-users .data-t[data-sheet=Person] tbody tr[data-id]").count() == 10,
          "every person is listed as a (possible) user")
    check(ed(pg, "#t-users") > 0, "and every user field can be changed")
    pg.locator("[data-usr=grant][data-sid='PSN-005']").click()
    pg.wait_for_timeout(300)
    pg.check("#grantdlg input[value='PRJ-010']")
    pg.click("#grantdlg [data-grant=ok]")
    pg.wait_for_timeout(300)
    pg.locator("[data-usr=revoke][data-sid='PSN-003']").click()
    pg.wait_for_timeout(300)
    pend = pg.evaluate("S.pending.map(c => c.sheet + ':' + c.col + ':' + c.to)")
    check("ProjectAccess:(new row):PRJ-010" in pend and "Person:user_status:Inactivated" in pend,
          "Projects… grants a project, and Revoke inactivates a user - as changes to save",
          ", ".join(pend))
    pg.evaluate("saveEdits()")
    pg.wait_for_timeout(400)
    as_user(pg, MEMBER)
    check("PRJ-010" in pg.evaluate("activeProjects()"), "saved, the Member reads the project granted")
    as_user(pg, MGR)
    check(pg.evaluate("S.acc.locked") == "inactive", "and the revoked Manager is locked out")
    # control turned off - asked first
    as_user(pg, ADMIN, "t-users")
    asked.clear()
    pg.locator("[data-usr=revoke][data-sid='PSN-001']").click()
    pg.wait_for_timeout(200)
    pg.evaluate("saveEdits()")
    pg.wait_for_timeout(400)
    check(asked and "NO ACTIVE APP ADMIN" in asked[-1] and pg.evaluate("S.acc.on") is False,
          "revoking the last App admin is asked about - and then there is no control",
          (asked[-1][:70] if asked else "not asked"))

    # ================================================================= 2. resource issues
    print("\n2. 'No assignment' and 'Insufficient assignment'")
    load(pg, FIX)
    res = pg.evaluate("""() => Object.keys(S.model.projects).map(p => { const it = resIssues(p);
        return [p, S.model.projects[p].status, it ? it.kind : null]; })""")
    short = [r for r in res if r[2] == "insufficient"]
    check(len(short) >= 3, "projects whose people commit less than their standard are found",
          ", ".join(r[0] for r in short))
    check(all(r[2] is None for r in res if r[1] == "Completed"), "a Completed project never is")
    pg.click("nav [data-tab=t-proj]")
    pg.wait_for_timeout(500)
    check(pg.locator("#t-proj .resstrip .resbtn").count() == len(short),
          "each has a highlighted button on Source data (project), above the Projects table",
          f"{len(short)} projects")
    pg.click("nav [data-tab=t-overall]")
    pg.wait_for_timeout(500)
    on_rows = pg.evaluate("[...new Set([...document.querySelectorAll('#t-overall .resbtn')].map(b => b.dataset.resissue))]")
    check(on_rows and set(on_rows) <= {r[0] for r in short},
          "and beside the projects on Overall", f"{len(on_rows)} in view")
    pg.click("nav [data-tab=t-proj]")
    pg.wait_for_timeout(400)
    pid = short[0][0]
    pg.evaluate(f"S.selProj = '{pid}'; renderAll(); showTab('t-proj')")
    pg.wait_for_timeout(400)
    check(pg.locator("#t-proj [data-panel] .phead .resbtn").count() >= 1,
          "and beside the project's own timeline")
    pg.evaluate(f"openCard('project', '{pid}')")
    pg.wait_for_timeout(300)
    check(pg.locator("#cardHead .resbtn").count() == 1, "and on its card")
    pg.evaluate("closeCard()")
    pg.locator(f"#t-proj .resstrip [data-resissue='{pid}']").click()
    pg.wait_for_timeout(400)
    heads = pg.evaluate("[...document.querySelectorAll('#resdlg .restab thead th')].map(t => t.textContent.trim())")
    check(all(any(h.startswith(w) for h in heads) for w in ("Role", "From", "To", "Months", "Needs", "Assigned", "Short", "People")),
          "the pop-up is a table of roles, months, what is needed and what is assigned", " | ".join(heads))
    it = pg.evaluate(f"(() => {{ const it = resIssues('{pid}'); return {{n: it.rows.length, short: it.short, sum: it.rows.reduce((t, r) => t + r.short, 0)}}; }})()")
    check(pg.locator("#resdlg .restab tbody tr").count() == it["n"] and abs(it["short"] - it["sum"]) < 0.02,
          "one row per role and run of months, adding up to the project's shortfall",
          f"{it['n']} rows, {it['short']:.2f} FTE-months")
    pg.select_option("#resStatus", "Accepted")
    pg.fill("#resWhy", "Covered by the CRO until the new hire starts.")
    pg.click("[data-ressave]")
    pg.wait_for_timeout(400)
    check(pg.evaluate(f"resIssues('{pid}')") is None and pg.locator(f"#t-proj [data-resissue='{pid}']").count() == 0,
          "accepted, it is not shown again")
    kinds = pg.evaluate(f"[...new Set(S.model.raw.IssueReview.filter(r => r.project_id === '{pid}').map(r => r.issue))]")
    check("insufficient" in kinds, "the decision is an IssueReview of kind 'insufficient'", str(kinds))
    pg.evaluate("saveEdits()")
    pg.wait_for_timeout(300)
    # the shortfall moves: the review needs a fresh look (V-40), and the reference agrees
    pg.evaluate(f"""() => {{ const a = S.model.raw.Assignment.find(x => x.project_id === '{pid}');
        const td = document.createElement('td'); document.body.appendChild(td);
        applyEdit('Assignment', a.__row, 'person_weight', String((+a.person_weight || 1) / 2), td); saveEdits(); }}""")
    pg.wait_for_timeout(400)
    v40 = pg.evaluate(f"S.model.findings.filter(f => f.rule === 'V-40' && f.msg.includes('{pid}')).length")
    check(v40 > 0 and pg.evaluate(f"resIssues('{pid}') !== null"),
          "when the shortfall moves the review no longer closes it (V-40) and the button is back",
          f"{v40} month(s)")
    pg.evaluate("S.identity = null")
    with pg.expect_download() as dl:
        pg.evaluate("exportWorkbook(true)")
    path = TMP / "after.prap.json"
    dl.value.save_as(path)
    M3 = prap_io.Model(prap_io.read_json(path))
    prap_io.calculate(M3)
    py40 = sum(1 for f in M3.findings if f["rule"] == "V-40" and pid in f["msg"])
    check(py40 == v40, "the Python reference finds the same months to look at again", f"{py40}")
    # nobody on a project at all
    nob = pg.evaluate("""() => { const pid = 'PRJ-004'; for (const a of S.model.raw.Assignment.filter(x => x.project_id === pid))
        { beginEditSession(); }
        S.model.raw.Assignment = S.model.raw.Assignment.filter(x => x.project_id !== pid);
        S.pending.push({at:new Date(), sheet:'Assignment', row:0, col:'(deleted row)', from:'all', to:null});
        rebuild(true); renderKeepingTab(); const it = resIssues(pid); return it && [it.kind, it.months[0].kind]; }""")
    check(nob == ["noassign", "unstaffed"], "a project nobody is on is 'No assignment', its months "
          "reviewed as 'unstaffed'", str(nob))
    if OUT:
        pg.click("nav [data-tab=t-proj]")
        pg.wait_for_timeout(400)

    check(not errs, "no script errors", "; ".join(errs[:2]))
    b.close()

print("\nFAILURES: " + ", ".join(fails) if fails else "\nALL PASSED")
sys.exit(1 if fails else 0)
