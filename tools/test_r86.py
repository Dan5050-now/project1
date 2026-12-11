"""Value lists, one rule for every field - and the printed milestone's date (R-86).

Asked for from the field:
  1. On the printed project timeline, each milestone's name with its date, short -
     'final DB lock (1/31)'.
  2. 'Let users select the intended data through the value lists defined on General
     assumptions. Not all fields work by them, even when a new list is defined by the
     admin - on the Users tab the team name still has to be typed out in full. Check every
     field; once a field is given a value list, it is offered for selection; and where a
     list applies, free text stays allowed as the alternative.'

Why the team was typed out: which list a field offered was a fixed table of column names,
and team_name was not in it - the field offered the values other rows already held, so a
team on the list that nobody was in yet could not be picked, and the app role, the
activation and all projects, which nobody had filled in, offered nothing.

What is checked:

  * Every field of every sheet, by the one rule: a closed set where the application acts
    on the value (offered, nothing else accepted), the list for the project's type for a
    period or a role, THE LIST NAMED AFTER THE COLUMN wherever there is one, and nothing
    offered for a figure, a date, an identifier or a name.
  * The Users tab's Team offers the team_name list - including a team added to the list
    that nobody is in, the case that could not be picked before; Team role offers its list.
  * A list an admin defines for a field that had none (department) is offered there at
    once, in place of the values the column happened to hold; what is typed off the list is
    kept; and '+ Add ... to the list' puts it on the list in the same step.
  * Typed in another case, a listed value is stored as the list spells it. The team -
    held to its list (V-43) - asks to add a typed team to the list, and uses it.
  * The closed sets offer only themselves, say so, never offer to add, and refuse another
    value. Somebody who may not change General assumptions is not offered to add.
  * The team dialog's role and the matrix dialog's phase and scope: picked or typed.
  * The Value lists panel says which fields read each list, and which have none yet.

    python tools/test_r86.py
"""

import pathlib
import re
import sys

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
APP = (ROOT / "app" / "PRAP.html").as_uri()
DUMMY = ROOT / "templates" / "PRAP_SourceData_Dummy_v1.27.xlsx"

fails = []


def check(ok, label, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'} {label}{'   ' + detail if detail else ''}")
    if not ok:
        fails.append(label)


def load(pg):
    pg.goto(APP)
    pg.wait_for_timeout(300)
    pg.set_input_files("#picker", str(DUMMY))
    pg.wait_for_timeout(5000)


def panel(pg):
    """What the value list under the caret shows: the values, the add option, the hint."""
    return pg.evaluate("""() => { const b = document.getElementById('sugg');
        return {open: !b.hidden, vals: [...b.querySelectorAll('.s:not(.add)')].map(e => e.dataset.v),
                add: (b.querySelector('.s.add') || {}).textContent || '',
                hint: (b.querySelector('.hint') || {}).textContent || ''}; }""")


def users_cell(pg, sid, col):
    row = pg.evaluate(f"S.model.raw.Person.find(r => r.person_id === '{sid}').__row")
    return f'#t-users td[data-sheet="Person"][data-row="{row}"][data-col="{col}"]', row


def person(pg, sid, col):
    return pg.evaluate(f"S.model.raw.Person.find(r => r.person_id === '{sid}')['{col}']")


with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1500, "height": 950})
    pg.set_default_timeout(20000)
    errors, asked = [], []
    pg.on("pageerror", lambda e: errors.append(str(e)))

    def on_dialog(d):
        asked.append(d.message)
        d.accept()
    pg.on("dialog", on_dialog)
    load(pg)

    # ------------------------------------------------------------------ 1
    print("\n1. the printed milestone's date")
    got = pg.evaluate("""() => { let html = '';
        PTL.print = w => { html = w.document.documentElement.outerHTML; }; printTimeline();
        const d = new DOMParser().parseFromString(html, 'text/html');
        const lab = [...d.querySelectorAll('.pb-mn')].map(t => t.textContent);
        const pid = activeProjects().filter(projReaches).sort(byRank)[0], M = S.model;
        const [nm, ds] = Object.entries(M.milestones[pid]).find(([n, v]) => n === 'final DB lock') || [];
        return {lab, want: ds ? `final DB lock (${ds[0].getUTCMonth() + 1}/${ds[0].getUTCDate()})` : '',
                key: d.querySelector('.ptl-key').textContent}; }""")
    check(got["want"] in got["lab"] and all(re.search(r" \(\d{1,2}/\d{1,2}\)$", t) for t in got["lab"]),
          "EVERY PRINTED MILESTONE CARRIES ITS DATE — 'final DB lock (m/d)', no leading zeros",
          f"{got['want']}; {len(got['lab'])} labels")
    check("name and date (month/day)" in got["key"], "and the key says so")

    # ------------------------------------------------------------------ 2
    print("\n2. every field, by the one rule")
    audit = pg.evaluate("""() => { const out = {}, M = S.model;
        for (const sheet of Object.keys(SHEET_HEADERS)) for (const col of SHEET_HEADERS[sheet]){
          const row = (M.raw[sheet] || [])[0] || null, c = valueChoices(sheet, col, row);
          out[sheet + '.' + col] = {src: c.source, list: c.list, closed: c.closed, strict: c.strict, items: c.items}; }
        return {out, lists: M.lists, typeOf: rowProjectType((M.raw.ProjectPeriod || [])[0])}; }""")
    A, L = audit["out"], audit["lists"]
    named = [f for f in A if f.split(".")[1] in L and f.split(".")[0] not in ("Lists",)]
    check(named and all(A[f]["items"] == [str(v) for v in L[f.split(".")[1]]] for f in named
                        if f.split(".")[1] not in ("milestone_highlight", "period_highlight")),
          "EVERY COLUMN NAMED LIKE A LIST OFFERS THAT LIST — exactly, in its order",
          ", ".join(sorted({f.split('.')[1] for f in named})))
    check(A["Person.team_name"]["items"] == L["team_name"] and A["Person.team_name"]["strict"]
          and A["Person.team_role"]["items"] == L["team_role"],
          "the team and the team role among them — the team held to its list (V-43)")
    check(A["Person.app_role"]["items"] == ["App admin", "Manager", "Member (read-only)"]
          and A["Person.user_status"]["items"] == ["Active", "Inactivated"]
          and A["Person.all_projects"]["items"] == ["Yes", "No"]
          and all(A[f]["closed"] for f in ("Person.app_role", "Person.user_status", "Person.all_projects",
                                           "MonthlyEstimate.scope", "IssueReview.status")),
          "THE VALUES THE APPLICATION ACTS ON ARE CLOSED SETS — app role, activation, all projects, "
          "estimate scope, an issue's decision")
    renamed = {"Project.status": "project_status", "Project.EDC_setup": "setup_party",
               "Project.DM_conduct": "setup_party", "PeriodRule.start_milestone": "milestone_name",
               "PeriodRule.same_as_type": "project_type", "IssueReview.issue": "issue_kind"}
    check(all(A[f]["list"] == n and A[f]["items"] == L[n] for f, n in renamed.items()),
          "a column reading a list of another name reads it", ", ".join(f"{f}→{n}" for f, n in renamed.items()))
    ct = audit["typeOf"]
    typed = pg.evaluate("""() => { const M = S.model;
        const cp = Object.values(M.projects).find(p => CLINICAL_TYPES.has(p.project_type)).project_id;
        const op = Object.values(M.projects).find(p => !CLINICAL_TYPES.has(p.project_type)).project_id;
        return {pc: valueChoices('ProjectPeriod', 'period_name', {project_id: cp}).items,
                po: valueChoices('ProjectPeriod', 'period_name', {project_id: op}).items,
                rf: valueChoices('RoleFactor', 'absorbed_by', {project_type: 'Others'}).items,
                rule: valueChoices('PeriodRule', 'period_name', {project_type: 'NewDrug CT'}).items,
                prim: valueChoices('Person', 'primary_role', {}).items}; }""")
    check(typed["pc"] == L["period_name_clinical"] and typed["po"] == L["period_name_others"]
          and typed["rf"] == L["role_others"] and typed["rule"] == L["period_name_clinical"]
          and typed["prim"] == L["role_clinical"] + L["role_others"],
          "A PERIOD OR A ROLE OFFERS THE LIST FOR THE ROW'S PROJECT TYPE — on a project, a standard, a "
          "rule; both where no type applies (a person's primary role)")
    quiet = ["Project.start_date", "Project.planned_member_count", "Project.project_id",
             "Person.person_id", "Person.capacity_fte", "ProjectPeriod.weight",
             "Assignment.person_weight", "Assignment.assignment_id", "MonthlyEstimate.fte", "Config.value",
             "Project.estimation_type"]
    check(all(not A[f]["items"] for f in quiet), "NOTHING IS OFFERED FOR A FIGURE, A DATE, A RECORD'S OWN "
          "IDENTIFIER, A SETTING — or a switch that has its own button", ", ".join(f for f in quiet if A[f]["items"]))

    # ------------------------------------------------------------------ 3
    print("\n3. the Users tab's team")
    pg.evaluate("() => addListValue('team_name', 'Regulatory Affairs')")      # a team nobody is in
    pg.click("nav [data-tab=t-users]")
    pg.wait_for_timeout(500)
    sel, row = users_cell(pg, "PSN-002", "team_name")
    pg.click(sel)
    pg.wait_for_timeout(250)
    pn = panel(pg)
    check(pn["open"] and pn["vals"] == L["team_name"] + ["Regulatory Affairs"],
          "TEAM OFFERS THE TEAM_NAME LIST — with the team just added that nobody is in yet",
          " | ".join(pn["vals"]))
    pg.click(f'#sugg .s[data-v="Regulatory Affairs"]')
    pg.wait_for_timeout(400)
    check(person(pg, "PSN-002", "team_name") == "Regulatory Affairs", "and picking it is the edit")
    sel, row = users_cell(pg, "PSN-002", "team_role")
    pg.click(sel)
    pg.wait_for_timeout(250)
    pn = panel(pg)
    check(pn["vals"] == L["team_role"], "Team role offers its list — all four, used or not", " | ".join(pn["vals"]))
    pg.keyboard.press("Escape")
    pg.evaluate("discardEdits()")
    pg.wait_for_timeout(300)

    # ------------------------------------------------------------------ 4
    print("\n4. a list the admin defines for a field that had none")
    pg.click("nav [data-tab=t-users]")
    pg.wait_for_timeout(300)
    before = pg.evaluate("valueChoices('Person', 'department', S.model.raw.Person[0])")
    gen = pg.evaluate("""() => { showTab('t-gen'); renderTab('t-gen');
        return document.querySelector('#t-gen [data-panel=gen-lists]').textContent; }""")
    # Defined the way an admin defines it: rows on Value lists, typed into its table.
    pg.evaluate("""() => { S.genView.lists = 'rows'; renderTab('t-gen');
        for (const v of ['Clinical Science', 'Data Management', 'Data Science']){
          const r = newRow('Lists', {}); renderTab('t-gen');
          const td = document.createElement('td');
          applyEdit('Lists', r.__row, 'list_name', 'department', td);
          applyEdit('Lists', r.__row, 'value', v, td); }
        renderTab('t-gen'); }""")
    after = pg.evaluate("valueChoices('Person', 'department', S.model.raw.Person[0])")
    check(before["source"] == "used" and "department" in gen and after["source"] == "list"
          and after["items"] == ["Clinical Science", "Data Management", "Data Science"],
          "A NEW LIST NAMED AFTER THE COLUMN IS OFFERED THERE AT ONCE — in place of the values the "
          "column happened to hold", f"{before['source']} → {after['source']}: {', '.join(after['items'])}")
    offered = pg.evaluate("""() => [...document.querySelectorAll('#t-gen .lists-t tr')]
        .map(tr => [...tr.cells].map(c => c.textContent.trim()))""") if pg.evaluate(
        "S.genView.lists = 'grouped', renderTab('t-gen'), true") else []
    dep = [r for r in offered if r and r[0] == "department"]
    team = [r for r in offered if r and r[0] == "team_name"]
    check(dep and "Person.department" in dep[0][3] and team and "Person.team_name" in team[0][3],
          "THE VALUE LISTS PANEL SAYS WHICH FIELDS READ EACH LIST", dep[0][3] if dep else "")
    check("Fields with no list yet" in gen and "project_category" in gen,
          "and names the fields that have none yet, and how to give one a list")
    pg.click("nav [data-tab=t-pers]")
    pg.wait_for_timeout(400)
    sid = pg.evaluate("S.selPers")
    drow = pg.evaluate(f"S.model.raw.Person.find(r => r.person_id === '{sid}').__row")
    cell = f'#t-pers td[data-sheet="Person"][data-row="{drow}"][data-col="department"]'
    if pg.locator(cell).count() == 0:                  # the person's own record is on the card
        pg.evaluate(f"openCard('person', '{sid}')")
        pg.wait_for_timeout(400)
        cell = f'#carddlg td[data-sheet="Person"][data-row="{drow}"][data-col="department"]'
    pg.click(cell)
    pg.wait_for_timeout(200)
    check(panel(pg)["vals"] == ["Clinical Science", "Data Management", "Data Science"],
          "and where the person is edited, it is what the field offers")
    pg.keyboard.press("Control+A")
    pg.keyboard.type("Medical Affairs")
    pg.wait_for_timeout(200)
    pn = panel(pg)
    check("Add “Medical Affairs” to the department list" in pn["add"] and "keeps what you typed" in pn["hint"],
          "TYPED OFF THE LIST, IT OFFERS '+ ADD … TO THE LIST' — and says Enter keeps what was typed",
          pn["add"])
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(400)
    check(person(pg, sid, "department") == "Medical Affairs"
          and "Medical Affairs" not in pg.evaluate("planLists().department"),
          "FREE TEXT IS STILL THE ALTERNATIVE — Enter alone keeps it, off the list")
    pg.click(cell if pg.locator(cell).count() else cell.replace("#t-pers", "#carddlg"))
    pg.wait_for_timeout(200)
    pg.keyboard.press("Control+A")
    pg.keyboard.type("Pharmacovigilance")
    pg.wait_for_timeout(200)
    pg.click("#sugg .s.add")
    pg.wait_for_timeout(400)
    lst = pg.evaluate("planLists().department")
    pend = pg.evaluate("S.pending.filter(p => p.sheet === 'Lists').map(p => p.to)")
    check(person(pg, sid, "department") == "Pharmacovigilance" and "Pharmacovigilance" in lst
          and "department: Pharmacovigilance" in pend,
          "'+ ADD' PUTS IT ON THE LIST AND IN THE FIELD — a change waiting to be saved, like the edit",
          ", ".join(lst))
    pg.evaluate("() => { try { closeCard(); } catch (e) {} discardEdits(); }")
    pg.wait_for_timeout(300)

    # ------------------------------------------------------------------ 5
    print("\n5. typed in another case; the team held to its list")
    pg.click("nav [data-tab=t-users]")
    pg.wait_for_timeout(400)
    sel, row = users_cell(pg, "PSN-003", "team_name")
    pg.click(sel)
    pg.keyboard.press("Control+A")
    pg.keyboard.type("data management")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(400)
    check(person(pg, "PSN-003", "team_name") == "Data Management",
          "A LISTED VALUE TYPED IN ANOTHER CASE IS STORED AS THE LIST SPELLS IT", person(pg, "PSN-003", "team_name"))
    sel, row = users_cell(pg, "PSN-003", "app_role")
    pg.evaluate(f"""() => {{ const td = document.querySelector('{sel}'); td.textContent = 'manager';
        applyEdit('Person', {row}, 'app_role', 'manager', td); }}""")
    check(person(pg, "PSN-003", "app_role") == "Manager", "an app role too", person(pg, "PSN-003", "app_role"))
    pg.evaluate("discardEdits()")
    pg.wait_for_timeout(300)
    pg.click("nav [data-tab=t-users]")
    pg.wait_for_timeout(300)
    n0 = len(asked)
    sel, row = users_cell(pg, "PSN-004", "team_name")
    pg.click(sel)
    pg.keyboard.press("Control+A")
    pg.keyboard.type("Medical Writing")
    pg.wait_for_timeout(200)
    hint = panel(pg)["hint"]
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(500)
    q = asked[n0:] and asked[-1]
    f43 = pg.evaluate("S.model.findings.filter(f => f.rule === 'V-43').length")
    check("asks to add" in hint and q and "is not on the team_name list" in q
          and person(pg, "PSN-004", "team_name") == "Medical Writing"
          and "Medical Writing" in pg.evaluate("S.model.lists.team_name") and f43 == 0,
          "A TEAM TYPED OFF ITS LIST ASKS TO ADD IT — and, yes, is on the list and in the field, no V-43",
          f"{(q or '')[:60]} | hint={'asks to add' in hint} team={person(pg, 'PSN-004', 'team_name')!r} V-43={f43}")
    pg.evaluate("discardEdits()")
    pg.wait_for_timeout(300)

    # ------------------------------------------------------------------ 6
    print("\n6. the closed sets, and who may add")
    pg.click("nav [data-tab=t-users]")
    pg.wait_for_timeout(300)
    sel, row = users_cell(pg, "PSN-005", "app_role")
    pg.click(sel)
    pg.wait_for_timeout(200)
    pn0 = panel(pg)
    pg.keyboard.press("Control+A")
    pg.keyboard.type("Viewer")
    pg.wait_for_timeout(200)
    pn = panel(pg)
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(400)
    check(pn0["vals"] == ["App admin", "Manager", "Member (read-only)"] and "only these values" in pn0["hint"]
          and not pn["add"] and person(pg, "PSN-005", "app_role") in (None, ""),
          "A CLOSED SET OFFERS ONLY ITSELF, SAYS SO, NEVER OFFERS TO ADD — and refuses another value",
          f"after 'Viewer': {person(pg, 'PSN-005', 'app_role')!r}")
    pg.evaluate("discardEdits()")
    pg.wait_for_timeout(300)
    pg.click("nav [data-tab=t-users]")
    pg.wait_for_timeout(300)
    sel, row = users_cell(pg, "PSN-005", "team_role")
    got = pg.evaluate(f"""() => {{ const td = document.querySelector('{sel}'), keep = S.acc;
        S.acc = {{admin: false, manager: true}}; SUGG.close(); td.textContent = 'Data steward';
        td.dataset.orig = ''; SUGG.open(td);
        const b = document.getElementById('sugg'), out = [!b.hidden, !!b.querySelector('.s.add')];
        SUGG.close(); S.acc = keep; td.textContent = td.dataset.orig = ''; return out; }}""")
    check(got == [True, False], "SOMEBODY WHO MAY NOT CHANGE GENERAL ASSUMPTIONS IS NOT OFFERED TO ADD — "
          "the list is still offered", str(got))

    # ------------------------------------------------------------------ 7
    print("\n7. the dialogs: picked or typed")
    pid = pg.evaluate("Object.values(S.model.projects).find(p => p.project_type === 'NewDrug CT').project_id")
    pg.evaluate(f"openTeam('{pid}')")
    pg.wait_for_timeout(500)
    st = pg.evaluate("""() => ({tag: el('tmR').tagName, list: el('tmR').getAttribute('list'),
        opts: [...document.querySelectorAll('#tmRoles option')].map(o => o.value),
        rows: [...document.querySelectorAll('#teamBody input[data-tm=role_name]')].length})""")
    check(st["tag"] == "INPUT" and st["list"] == "tmRoles" and st["opts"] == L["role_clinical"] and st["rows"] > 0,
          "THE TEAM DIALOG'S ROLE IS PICKED FROM THE PROJECT TYPE'S LIST OR TYPED — on every row and in Add",
          f"{len(st['opts'])} roles")
    who = pg.evaluate("[...document.querySelectorAll('#tmP option')].map(o => o.value).filter(Boolean)[0]")
    pg.select_option("#tmP", who)
    pg.fill("#tmR", "lead DATA manager")
    pg.click("#teamBody [data-tmadd]")
    pg.wait_for_timeout(600)
    pg.fill("#tmP" if False else "#tmR", "Medical monitor")
    pg.select_option("#tmP", pg.evaluate("[...document.querySelectorAll('#tmP option')].map(o => o.value).filter(Boolean)[1]"))
    pg.click("#teamBody [data-tmadd]")
    pg.wait_for_timeout(600)
    roles = pg.evaluate(f"S.model.raw.Assignment.filter(a => a.project_id === '{pid}' && S.pending.some(p => p.row === a.__row)).map(a => a.role_name)")
    check("Lead data manager" in roles and "Medical monitor" in roles,
          "a listed role typed in another case is the list's; a role off the list is kept as typed",
          ", ".join(roles))
    pg.evaluate("() => { el('teamdlg').close(); discardEdits(); }")
    pg.wait_for_timeout(300)
    pg.click("nav [data-tab=t-gen]")
    pg.wait_for_timeout(400)
    pg.evaluate("() => { S.genView.rf = 'matrix'; renderTab('t-gen'); }")
    pg.click("#t-gen [data-mxadd='rfc|row']")
    pg.wait_for_timeout(300)
    st = pg.evaluate("""() => ({ph: el('mxPhase').tagName, phl: [...document.querySelectorAll('#mxPhaseL option')].map(o => o.value),
        sc: el('mxScope').tagName, ty: el('mxType').tagName})""")
    check(st["ph"] == "INPUT" and st["sc"] == "INPUT" and st["ty"] == "SELECT" and st["phl"][:4] == L["clinical_phase"],
          "THE MATRIX DIALOG'S PHASE AND SCOPE ARE PICKED OR TYPED — the project type, whose kind the "
          "application decides, is chosen", str(st["phl"][:4]))
    pg.click("#mxNo")

    check(not errors, "no uncaught errors in the page", "; ".join(errors[:2]))
    b.close()

print()
print("FAILURES: " + (", ".join(fails) if fails else "none"))
sys.exit(1 if fails else 0)
