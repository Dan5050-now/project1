"""Generate the PRAP programming specification workbook (Step 2 deliverable).

Traceability is read from the approved plan rather than re-typed, so a requirement
cannot be dropped silently between the two documents.

    python tools/build_prog_spec.py

Output: docs/PRAP_Programming_Specification_v<DOC_VERSION>.xlsx
"""

from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

DOC_VERSION = "1.65"
DOC_STATUS = "APPROVED - Dan, 2026-08-02. Step 2 gate closed; this governs Step 4."
DOC_DATE = "2026-08-01"
# The APPROVED BASELINE is v2.0, and the traceability sheet used to read from it.
# It has to read from the CURRENT issue instead: a requirement added after the
# baseline - REQ-CAL-14 is the first - would otherwise be invisible here while
# check_consistency.py reported it as untraced, which is the drift both documents
# exist to prevent.
PLAN = "PRAP_Development_Plan_v2.96.xlsx"
PLAN_BASELINE = "PRAP_Development_Plan_v2.0.xlsx"    # approved, and unamended
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / f"PRAP_Programming_Specification_v{DOC_VERSION}.xlsx"

FONT = "Arial"
NAVY = "1F3864"
TITLE_F = Font(name=FONT, size=16, bold=True, color=NAVY)
H1_F = Font(name=FONT, size=12, bold=True, color=NAVY)
HDR_F = Font(name=FONT, size=10, bold=True, color="FFFFFF")
BODY_F = Font(name=FONT, size=10)
BOLD_F = Font(name=FONT, size=10, bold=True)
NOTE_F = Font(name=FONT, size=9, italic=True, color="808080")
MONO_F = Font(name="Consolas", size=9)

HDR_FILL = PatternFill("solid", fgColor="2F5597")
BAND_FILL = PatternFill("solid", fgColor="F2F5FB")
INPUT_FILL = PatternFill("solid", fgColor="FFFF00")
CODE_FILL = PatternFill("solid", fgColor="F7F7F7")

THIN = Side(style="thin", color="BFBFBF")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(vertical="top", wrap_text=True)
WRAP_C = Alignment(vertical="top", wrap_text=True, horizontal="center")


def sheet(wb, name, title, subtitle=None):
    ws = wb.create_sheet(name)
    ws.sheet_view.showGridLines = False
    ws["A1"] = title
    ws["A1"].font = TITLE_F
    row = 2
    if subtitle:
        ws["A2"] = subtitle
        ws["A2"].font = NOTE_F
        row = 3
    ws.freeze_panes = f"A{row + 2}"
    return ws, row + 1


def table(ws, start_row, headers, rows, widths, wrap_cols=()):
    for i, h in enumerate(headers, start=1):
        c = ws.cell(row=start_row, column=i, value=h)
        c.font, c.fill, c.border, c.alignment = HDR_F, HDR_FILL, BOX, WRAP_C
    ws.row_dimensions[start_row].height = 28
    for r, data in enumerate(rows, start=start_row + 1):
        for i, val in enumerate(data, start=1):
            c = ws.cell(row=r, column=i, value=val)
            c.font, c.border = BODY_F, BOX
            c.alignment = WRAP if i in wrap_cols else Alignment(vertical="top")
            if (r - start_row) % 2 == 0:
                c.fill = BAND_FILL
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    return start_row + len(rows) + 2


def section(ws, row, text):
    ws.cell(row=row, column=1, value=text).font = H1_F
    return row + 1


def note(ws, row, text):
    ws.cell(row=row, column=1, value=text).font = NOTE_F
    return row + 1


def lines(ws, row, texts):
    for t in texts:
        ws.cell(row=row, column=1, value=t).font = BODY_F
        row += 1
    return row


def code(ws, row, texts):
    for t in texts:
        c = ws.cell(row=row, column=1, value=t)
        c.font, c.fill = MONO_F, CODE_FILL
        row += 1
    return row + 1


wb = Workbook()
wb.remove(wb.active)

# ---- 00 Cover -------------------------------------------------------------
ws = wb.create_sheet("00_Cover")
ws.sheet_view.showGridLines = False
ws["A1"] = "Project Resource Assignment Program (PRAP)"
ws["A1"].font = Font(name=FONT, size=20, bold=True, color=NAVY)
ws["A2"] = "Programming Specification"
ws["A2"].font = Font(name=FONT, size=14, color=NAVY)

cover = [
    ("Document ID", "PRAP-SPEC-001"),
    ("Document type", "Programming specification (Step 2 deliverable)"),
    ("Version", f"v{DOC_VERSION}"),
    ("Status", DOC_STATUS),
    ("Issue date", DOC_DATE),
    ("Author", "Claude Code"),
    ("Governing document", f"{PLAN} - APPROVED BASELINE, Dan 2026-08-02"),
    ("Schema version specified", "20"),
    ("Repository", "Dan5050-now/project1"),
    ("Branch", "claude/project-resource-assignment-app-1vjdzh"),
]
r = 4
for k, v in cover:
    ws.cell(row=r, column=1, value=k).font = BOLD_F
    c = ws.cell(row=r, column=2, value=v)
    c.font, c.alignment = BODY_F, WRAP
    r += 1
ws.column_dimensions["A"].width = 26
ws.column_dimensions["B"].width = 84

r += 1
r = section(ws, r, "What this document is")
r = lines(ws, r, [
    "The plan says WHAT the application must do. This says HOW, in enough detail that the code can be written",
    "from it and checked against it. Every section cites the REQ-IDs it implements, and sheet 09 shows the",
    "reverse: each of the 70 requirements mapped to the section that satisfies it.",
    "",
    "Two things make this specification unusual, and both are deliberate:",
    "",
    "  - The data schema is not described in prose. It already exists as a working file,",
    "    templates/PRAP_SourceData_Template_v1.25.xlsx, and sheet 03 documents the parse contract against it.",
    "  - The calculation and validation logic already has a reference implementation in",
    "    tools/verify_source_workbook.py, which runs against the dummy data. Sheet 05 gives the pseudocode;",
    "    that script is the executable check that the pseudocode is right.",
    "",
    "So the specification describes behaviour that has been exercised, not behaviour that is only imagined.",
])

r += 1
r = section(ws, r, "Contents")
guide = [
    ("00_Cover", "Document control and reading guide."),
    ("01_Version_History", "Change log."),
    ("02_Scope", "What is specified here, what is deferred to Step 3, and the source documents."),
    ("03_Data_Schema", "The parse contract: every sheet, column, type and coercion rule."),
    ("04_Validation", "V-01..V-24 with trigger, severity and the exact message shown."),
    ("05_Calculation", "Period derivation, the load formula, aggregation and the two thresholds."),
    ("06_UI_Spec", "The four tabs, their components, filters and states."),
    ("07_Editing_IO", "Edit buffer, dirty state, cascading identifier edits, import and export."),
    ("08_Versioning", "Schema compatibility check and version display."),
    ("09_Traceability", "Every requirement in the plan, mapped to the section that implements it."),
    ("10_Open_Points", "The six points raised at the v0.3 review, with the answers given and what changed. None open."),
]
r = table(ws, r, ["Sheet", "Contents"], guide, [24, 86], wrap_cols=(2,))

# ---- 01 Version history ---------------------------------------------------
ws, r = sheet(wb, "01_Version_History", "Version history")
rows = [["1.0", "2026-08-02", "Claude Code", "Dan",
         "APPROVED. Content identical to v0.9; the version number changes because 1.0 marks an approved "
         "issue rather than a draft. Approved together with development plan v2.0 and UI component list "
         "v1.0. This document now governs Step 4: the code is written from it and checked against it.",
         "APPROVED 2026-08-02 by Dan"],
        ["0.9", DOC_DATE, "Claude Code", "Dan",
         "Plan change R-13, from the component-list v0.7 review. Sheet 06 gains two entries: the interim "
         "and final DB lock milestones are emphasised on the timeline in red and at a larger size, and "
         "the project source-data tab gains a utilisation graph with RELATIVE reference lines "
         "(REQ-DSH-12). The relative framing is the point - a project has no absolute ceiling or floor, "
         "so the person tab's threshold model does not transfer. Written against plan v1.10.", "Draft"],
        ["0.8", DOC_DATE, "Claude Code", "Dan",
         "Plan change R-12, from a reviewer question: why does the PersonPeriodWeight key include "
         "period_start when assignment_id is unique in Assignment? The key is unchanged and sheet 03 "
         "now says why - PersonPeriodWeight is a CHILD of Assignment and one assignment may carry "
         "several non-overlapping windows, so assignment_id alone would cap overrides at one per "
         "assignment. Answering it exposed two rules specified but never implemented: V-06's "
         "assignment-window overlap half, and referential integrity on PersonPeriodWeight.assignment_id. "
         "Both are now in the reference implementation, the second as new rule V-24. The dummy fixture "
         "gains an assignment with two windows. No schema change.", "Draft"],
        ["1.65", "2026-12-16", "Claude Code", "Dan",
         "R-87: V-05, V-06, V-07, V-10, V-11, V-12, V-14, V-18, V-21, V-39 amended. No schema change, "
         "no figure moves; the application is 1.85. core/05_model.js: periodsEntered(M, pid) - any "
         "period of the project not __derived. V-06/V-12 walk only the entered periods where there "
         "are any, leaving out a row whose end is before its start; a project with none has its "
         "derived periods walked and a gap or overlap there is a V-12 WARNING naming them as "
         "worked out. An entered period without both dates is V-12 (error, class incomplete). V-05 "
         "on a period needs both dates (an empty end compared as 0 and was reported) and names it; "
         "on PersonPeriodWeight likewise; on Person, employment_end before employment_start. V-18's "
         "duplicate period_seq is a warning listing the numbers, derived rows aside. V-14: "
         "out-of-order DERIVATION_MILESTONES are an error only where the periods are derived, a "
         "warning otherwise; the Inspection-after-the-end information describes the entered period "
         "it falls in where the periods are entered. V-21 only where derived. V-06 on override "
         "windows (PersonPeriodWeight, PersonPeriodWeightAll) compares each with the window reaching "
         "furthest so far. V-07: an assignment starting before its project; its effective window "
         "(own dates, else the project's) against the person's employment_start/employment_end. V-10 "
         "includes DM_conduct; V-11 walks V11_PROJECT_COLS (the set-up columns read setup_party, "
         "the systems their lists). V-39's unknown name only where no project has a period of that "
         "name. ui/13f_issues.js: issueQuick() offers periodGenButton only where !periodsEntered; "
         "loadIssues()' under-floor note adds the V-22 sentence for a capacity below the floor. "
         "tools/prap_io.py mirrors every change (periods_entered, V11_PROJECT_COLS); tools/"
         "test_r87.py is new.",
         "Draft"],
        ["1.64", "2026-12-11", "Claude Code", "Dan",
         "R-86: REQ-IMP-15 new; REQ-DSH-40 and V-43 amended. No schema change, no change to the "
         "calculation or to any rule's findings; the application is 1.84. ui/13h_print.js: a "
         "milestone's label is `${name} (${month}/${day})` - UTC month and day, no leading zeros - "
         "measured as one text by ptlTextW(); the date in tspan.pb-md. ui/10_tables.js: "
         "valueChoices(sheet, col, row) -> {items, list, closed, strict, source} replaces the body "
         "of suggestionsFor(), which returns its items: PROXY; CLOSED_FOR (Person.user_status "
         "USER_STATUSES, app_role APP_ROLES, all_projects Yes/No; MonthlyEstimate.scope; "
         "IssueReview.status REVIEW_STATUSES); the highlight palette (R-64); TYPED_LIST "
         "(period_name, role_name, primary_role, absorbed_by: <stem>_clinical | _others by "
         "rowProjectType(row) - the row's project_type, its project's, or its assignment's - both "
         "where none); listNameFor() - LIST_FOR_SHEET (IssueReview.issue: issue_kind), LIST_FOR "
         "(status, the four set-up columns, start/end_milestone, same_as_type), else the list "
         "named after the column, else STRICT_LISTS (team_name); a named list with no values falls "
         "back to the column's used values. None for Config, estimation_type, date and number "
         "columns (an identifier still offers the ones there are). planLists() is M.lists plus the unsaved Lists rows "
         "(__new with a list_name and a value), so a list being defined is offered before Save; "
         "listValues(name) reads it, with BUILTIN_LIST for the period lists. listableColumns() and "
         "listUsers(name) feed the Value lists panel ('offered in', the fields with none) and "
         "Lists.list_name's choices. ui/12_editing.js: addListValue(list, value) - one Lists row "
         "per value as a pending change (the period lists seeded from the built-in ones), only for "
         "accFull(); mxAddCol() now calls it. applyEdit(): a string value on a closed set or a list "
         "is stored in the list's spelling when it matches ignoring case; on a strict list a value "
         "off it asks (confirm) to add it, then re-reads the model before writing - refused for a "
         "user who may not change General assumptions. shell/web/14b_wiring.js SUGG: terms = "
         "valueChoices(); an '.s.add' option ('+ Add \u201cX\u201d to the <list> list') when a typed "
         "value is off a non-closed list and accFull(); choose(v, add) adds then commits; the hint "
         "says 'only these values are accepted' (closed) or 'asks to add' (strict). ui/13d_team.js: "
         "the role is input[list=tmRoles] on every row and in Add somebody, teamRole() storing a "
         "listed role in the list's spelling. openMxAdd(): phase and scope are input + datalist "
         "(mxPhaseL, mxScopeL), canonicalised in mxAddRow(). tools/test_r86.py is new; test_r84 "
         "declines the team question, test_r75, test_r78, test_team and test_r82 fill the inputs, "
         "test_r85 reads the dates.",
         "Draft"],
        ["1.63", "2026-12-09", "Claude Code", "Dan",
         "R-85: REQ-DSH-40 amended. No schema change, no change to the calculation; the "
         "application is 1.83. ui/13h_print.js: timelinePrintHTML() lays each row out before it "
         "draws it - the bands (a name inside where ptlTextW(name, 10.5, 620) + 6 fits the band, "
         "otherwise under it, centred on the band and held inside the drawing), and every milestone "
         "inside the horizon with its name, from its triangle to the right or, where that would "
         "pass the drawing's right edge, ending at it. ptlLanes(items, gap) puts each name, taken "
         "from the left, on the first line it clears by gap (4 units for milestones, 5 for "
         "periods), a new line where it clears none; the row's height is the lines above (PTL.LANE "
         "11 each), the triangles, the band (PTL.BAND 19) and the lines under - PTL.ROWH is gone. "
         "ptlTextW() measures in the print's own type (PTL_FONT, also the body's font in PTL_CSS) "
         "on a canvas, falling back to a reckoning from the letters. A name is drawn on a patch of "
         "the row's colour (.pb-lbg, #f5f5f8 on even rows) over the fine line back to its triangle "
         "or band (.pb-lead), so a line passing behind another name stops there; the today line is "
         "drawn under the names. Classes: .pb-mn (milestone name; .key red, .hl bold), .pb-lab.out "
         "(a period's name under its band - still .pb-lab, so a band is named once). ptlStatus(pid) "
         "puts the status beside the name as span.pst with statusKind()'s class, in the light "
         "theme's colours, nothing where there is no status. The key says where the names are. "
         "tools/test_r85.py is new; test_r74.py counts six pages for the 62-project example.",
         "Draft"],
        ["1.62", "2026-12-05", "Claude Code", "Dan",
         "R-84: REQ-ACC-01..05 and REQ-DSH-44 new, REQ-CAL-01 amended; V-43, V-44, V-45 new, V-05 "
         "amended. SCHEMA 20: Person gains user_id, team_name, team_role, team_joined, team_left "
         "(dates), user_status, app_role, all_projects, after employment_end; ProjectAccess "
         "(project_id, person_id, note_1) is new, LATER_SHEETS 20, KEY_COL project_id, in REFS for "
         "both keys (a rename carries it) and in GRANT_SHEETS (a delete takes it along and is never "
         "held up by it). Lists team_name, team_role; issue_kind gains 'insufficient'. "
         "core/05_model.js: APP_ROLES, USER_STATUSES, appRoleOf(), userStatusOf(), allProjectsOf(), "
         "userKey() (trimmed, lower case); validate() raises V-43, V-44, V-05 (team dates) and V-45. "
         "core/06_calculate.js: projShort - per project and demand month, each role's share of the "
         "demand by its factor (absorption moved to the covering role), what the role's people "
         "commit (weight x capacity x coverage), short by RES_TOL 0.05 or more; reviewState() "
         "reads it for issue 'insufficient'. ui/13i_access.js (a new part, after 13h_print.js): "
         "S.identity (from the desktop shell), accessOf(M, id) -> S.acc worked out from the SAVED "
         "rows by refreshAccess() at adopt() and commitSave(); no active App admin -> admin for "
         "everyone; locked 'browser' | 'unregistered' | 'inactive' | 'norole'; seeProject, "
         "manageProject, seePerson, editPersonRow, mayEditRow, mayEditCell (ADMIN_SHEETS, "
         "ADMIN_COLS), mayInsertRow; accessDom(root) turns off cells and controls after every "
         "render (renderTab, the card, the team, gap and resource dialogs, the issue list); "
         "accessViolations() diffs S.snapshot against the rows by __row (a rename's cascade "
         "exempt) and saveEdits() refuses on any; accessSaveQuestions() asks before control turns "
         "on or off or the saver loses App admin; accessGrantNew() grants an all-projects "
         "Manager's new project at commit; whoLabel(); the lock (#acclock) and the Users tab "
         "(t-users: renderUsersTab, usersAction, openGrants, RIGHTS). Scope: activeProjects, "
         "activePeople, listedPeople, fillFilters, cardRecord, the team dialog's people, issues(). "
         "Guards: applyEdit (before, and the row after), deleteRow (a user is an admin's to "
         "remove), the + row handler (snapshot now taken BEFORE the row is inserted - Leave without "
         "change kept a first-change row), matrixCreate, openMxAdd, teamSet/teamAdd/teamRemove, "
         "saveReview, issueAccept, the exports and the desktop save-as and My plans copy. "
         "ui/13j_resource.js (a new part): resIssues(), resBadge(), resStrip(), openResIssue(), "
         "resSaveReview() - IssueReview kind 'insufficient' or 'unstaffed', reviewed_by = "
         "reviewerName(). Review forms: #revBy and #resBy are <output>s. shell/python: identity() "
         "is the Windows account (paths.user_name(), account_name()); identity/set raises; the "
         "sign-in card and the 'signin' menu item are gone. shell/web/14a_wiring.js "
         "defaultHorizon(): the current month minus HORIZON_BEFORE (12) to plus "
         "default_horizon_months. tools/prap_io.py mirrors the rules and proj_short.", "Draft"],
        ["1.61", "2026-12-04", "Claude Code", "Dan",
         "R-83: V-06, V-12 and V-32 amended, REQ-DSH-23 amended. No schema change; the application "
         "is 1.81. core/05_model.js: periodsByDate(segs, datedOnly) - by period_start, then "
         "period_end, then period_seq (an undated row after the dated ones, or left out); "
         "M.periods[pid] is held in that order (it was period_seq order). validate(): V-06 and "
         "V-12 on ProjectPeriod walk periodsByDate(segs), each period against the one reaching "
         "furthest so far ('reach'); V-12 names the two periods the gap lies between, V-06 both "
         "periods, their dates and the days they share. tools/prap_io.py: periods_by_date() and "
         "the same walk and messages; Model holds the periods in that order. "
         "tools/verify_source_workbook.py: the periods sorted by (start, end, seq), the same walk. "
         "RULE_CLASS (and prap_io.RULE_CLASS): V-32 'incomplete'. core/06_calculate.js "
         "reportManual(): V-32 names the FTE-months stated and waiting and says it never refuses. "
         "ui/13d_team.js teamRemove(): rows of the assignment's own (PersonPeriodWeight, "
         "MonthlyEstimate with scope 'assignment') are named on a first press (TEAM_DEL, the "
         "button reads 'Remove with them'); a second press splices them, each with its own "
         "S.pending entry, then deleteRow('Assignment'); any other change in the dialog resets "
         "TEAM_DEL; the last person's removal says the project is followed up on Data issues. "
         "ui/12_editing.js deleteRow(): still never cascades; for an Assignment it names Change "
         "team. ui/13f_issues.js issueQuick(): Change team beside V-32.", "Draft"],
        ["1.60", "2026-12-03", "Claude Code", "Dan",
         "R-82: REQ-DSH-43 new; REQ-DSH-42, REQ-DSH-40 and REQ-DSH-31 amended. No schema change, no "
         "change to the calculation; the application is 1.80. ui/07_state.js: the rule is stated about "
         "WORK - personKept(sid) (person and department filters), cellKept(pid, sid, role) (project, "
         "person and role filters; a role not yet typed is kept), asgKept(a) adds the person; "
         "workNarrowed() is any filter at all, projRoleNarrowed() the project and role filters alone "
         "(tabPeople() narrows on it); activePeople() is the people the person and department filters "
         "pass with at least one kept assignment. workView() - personView() renamed, kept as an alias - "
         "adds projMonth, projPers and who to persMonth and persProj, all over the horizon's months from "
         "the calculation's (project, person, role, month) cells of the kept assignments, and is the "
         "calculation's own maps when workNarrowed() is false. projReaches(pid) - the project's window "
         "reaches into the horizon; touchedRows() and stickyRow(sheet, row, T) - a row __new, keyless, "
         "changed or added this session (S.editedCells), or an assignment in S.newKeys, is never hidden; "
         "notDrawnNote(n). ui/11_tabs.js renderOverall(): tiles, projectLines, chartStacked, tableProjects "
         "and chartPeople / tablePeople read workView(); gapRows() - the alarms - is unchanged; the "
         "timeline is chartGantt(pids in view that reach the horizon, {window: horizonDates()}). "
         "renderProjTab() and projDetail(): the same view; milestones dated in the horizon, periods "
         "reaching it, manualPanel(scope, id, {horizon:true}). ui/09_charts.js chartProjectUtil(pid, V): "
         "bars from V, reference lines from S.calc, the pop-up adds the whole month where V leaves part "
         "of it out. ui/10_tables.js: folded-open rows are asgKept(). ui/13e_card.js cardProject(): the "
         "same cut - 'Team in view', this month only inside the horizon, milestones, periods (typed or "
         "derived) and the team in view with outOfViewNote(), the timeline over the horizon; the issues "
         "unchanged. ui/13h_print.js: timelinePrintHTML() scales to horizonDates() and clips bands and "
         "milestones; printTimeline() prints activeProjects().filter(projReaches). core/06b_results.js "
         "buildResults(): scope.keep(L) drops a line the screen leaves out; export.js and the Python "
         "bridge pass cellKept. 14a_wiring.js fitHorizon() scans C.lines kept by cellKept(). MATRICES: "
         "wmatrix() makes every empty place a creating cell (td.mk) - a period not in periodOrder() for "
         "the row's type says so on its tip - and draws S.genView.mx[id] rows (tr.mxnew) and columns "
         "(th.mxnew); MX_DEF and mxTools(id) put + Row and + Column over pws, rfc and rfo; "
         "12_editing.js openMxAdd(id, what) / mxAddRow / mxAddCol - a duplicate is refused, a new "
         "period can be added to period_name_clinical or period_name_others (seeded from the built-in "
         "list where the plan has none) as a pending change; S.genView.mx is cleared on a load and on "
         "Discard. 14b_wiring.js: [data-mxadd].", "Draft"],
        ["1.59", "2026-12-03", "Claude Code", "Dan",
         "R-81: REQ-DSH-42 new, REQ-DSH-22 and REQ-DSH-41 amended. No schema change, no change to "
         "the calculation; the application is 1.79. ui/07_state.js: projectKept(pid) - the project "
         "filters alone, which activeProjects() now asks first; workNarrowed() - a project or role "
         "filter is set; horizonDates(), inHorizon(k or 'YYYY-MM'), spanInHorizon(s, e) - an end "
         "that is not a date counts as inside; asgKept(a) - project and role filters, an assignment "
         "whose project cannot be found or with no role yet kept; asgInView(a) - kept, and its "
         "assignmentWindow() reaching into the horizon; personView() - persMonth and persProj over "
         "the horizon's months, each (project, person, role) cell of a kept assignment added once, "
         "memoised on the calculation and the filter signature, and THE CALCULATION'S OWN MAPS when "
         "workNarrowed() is false; tabPeople() - listedPeople(), narrowed to people with a kept "
         "assignment while workNarrowed(); outOfViewNote(). ui/09_charts.js: personLines(sids, V) "
         "and chartPersonStrip(sid, V) draw V; the strip's pop-up adds the whole month from "
         "S.calc.persMonth where V leaves some of it out. chartGantt(pids, opts): opts.window "
         "[from, to] clips periods, assignment bars and milestones to it and spans the axis over "
         "it; the Overall timeline and its print pass none. ui/11_tabs.js: renderPersTab() lists "
         "tabPeople(); personAssignments(sid) / asgListed() - in view, or __new, keyless, or in "
         "S.newKeys (an assignment added with + row is added there, 14b_wiring.js); persTimeline() "
         "and personSpans() in view, over horizonDates(); overridesPanel() and overrideAllTable() "
         "leave out windows wholly outside the horizon. ui/12b_manual.js: manualPanel(scope, id, "
         "{horizon:true}) on the person tab lists the horizon's months and quotes its totals; V-31 "
         "and stray months are still reported for every month, and Switch and Fill act on every "
         "month. ui/13e_card.js cardPerson(): personView(), 'Projects in view', this month only "
         "inside the horizon, asgListed() assignments with statusPill() beside each project, the "
         "timeline over horizonDates(). ui/13f_issues.js tabCounts(): persCount is tabPeople().", "Draft"],
        ["1.58", "2026-12-03", "Claude Code", "Dan",
         "R-80: REQ-VC-05 new, traced to 08_Versioning. No schema change and no change to how "
         "the application behaves; its version is 1.78. tools/version_retention.py: FAMILIES "
         "(directory, stem, extension, latest approved issue) and plan() - the current issue, the "
         "KEEP_PREVIOUS = 3 before it and the approved issue where older; --apply removes the rest "
         "with git rm. tools/build_version_history.py writes docs/PRAP_Version_History.xlsx: "
         "releases() reads APP_VERSION, SCHEMA_EXPECTED, the pinned plan and the Python edition's "
         "VERSION at every commit where APP_VERSION changed, plus the working tree; issues() reads "
         "every add and delete under docs/, templates/ and app/ from git, each document's own "
         "01_Version_History, and ISSUE_NOTES, and names for a removed issue the last commit that "
         "held it. tools/version_history_notes.py holds RELEASES (change, changed, limited, "
         "considered) per version. check_consistency section 14 holds the working tree to the rule "
         "and the history to the application version and the kept issues. 08_Versioning: the "
         "expected schema is 19, not 10.", "Draft"],
        ["1.57", "2026-12-02", "Claude Code", "Dan",
         "R-79: REQ-PSN-08 and REQ-DSH-29 amended, REQ-DSH-41 and V-42 new; desktop NR-STO-22. "
         "SOURCE SCHEMA STEPS 18 TO 19: a new sheet PersonPeriodWeightAll (person_id, "
         "period_start, period_end, multiply_by, set_to, reason), keyed person_id + period_start, "
         "child of Person; LATER_SHEETS, so a schema-18 file opens with it empty (V-09 "
         "information). core/03_parse.js: SHEET_COLS / SHEET_HEADERS / KEY_COL / PARENT_OF / "
         "REFS.person_id (a person still named there cannot be deleted, V-17). core/05_model.js: "
         "M.ppwAll[person_id] holds the rows that can apply, sorted by period_start; V-42 (error: "
         "no or unknown person, a date missing, neither figure, a figure below 0 - left out of "
         "M.ppwAll; warning: both figures - set_to used), V-05, V-06 between rows of one person. "
         "core/06_calculate.js: weightOf(a, y, m) replaces personWeight() - the window covering "
         "the first of the month, else person_weight, then the PersonPeriodWeightAll row covering "
         "it: set_to, or that weight x multiply_by (no rounding); each line carries "
         "person_weight_all {set_to, multiply_by, base, from, to, reason}. core/06b_results.js "
         "Detail.person_weight_from names it. ui/12b_manual.js weightTerm() says it. "
         "ui/13g_override.js rewritten: applyOverrideAll() writes or changes ONE row - no windows "
         "written, trimmed or split; openOverrideAll(sid, rowNum) reopens a row; "
         "overrideAllClash() refuses months another row of the person covers; "
         "overrideAllTable(sid) is the section's table (cardCell cells, Edit, cardDel). "
         "ui/11_tabs.js overridesPanel(): 'For all of X's assignments' above 'For one assignment'. "
         "06a_diff.js DIFF_KEY, 13_findings.js SECTION / TAB_OF, 13f_issues.js "
         "ISSUE_SHEET_CAT / ISSUE_FOCUS, 10_tables.js NEW_ROW (multiply_by 1.00). "
         "ui/08_render.js statusPill(pid) / statusKind(); ui/09_charts.js chartGantt() rowlab "
         "tspan.pstx (padL 290); ui/10_tables.js tableProjects() and tablePeople() child rows. "
         "chartGantt(): the .gaxis Today tag starts CLEAR (19 drawing units) from the nearest "
         "year's line when today's line is closer to it than that, on the side it faces. "
         "ui/13f_issues.js: issueAcceptable() is true for every level; issueOpen(it) = !it.acc || "
         "it.lv === 'must', used by issueCount(), the band and the list. "
         "shell/python/bridge.js: commitSave wrapped to set confirmedUnsaved; saveConfirmed() "
         "writes ws/save from S.snapshot (or the model when nothing is pending), drafts left out, "
         "only while a team plan is held and not stale; idleCheck() every 30 s after 5 minutes "
         "without input, and on visibilitychange to hidden; timedOut() says what was saved. "
         "tools/prap_io.py mirrors the sheet, the checks and the weight.", "Draft"],
        ["1.56", "2026-11-30", "Claude Code", "Dan",
         "R-78, REQ-DSH-23 and V-31 amended. No schema change. ui/13d_team.js: a change "
         "event in the dialog pushes its field on TEAM_Q and is applied by teamFlush() - in a "
         "setTimeout(0), or, while a press that began in the dialog is down, after its "
         "mouseup (2 s at the latest); the click handler (Remove, Add to team, a 'Most room' "
         "name), Save changes and Close call teamFlush() before acting. teamFlush() notes the "
         "focused element by identity (teamIdOf: #id, [data-tm][data-row], [data-tmdel], "
         "[data-tmpick], [data-tmadd]), applies the queue, and gives the focus to its new copy "
         "if it was lost - replacing R-77's Tab/press tracking. drawTeam() keeps the values of "
         "tmP / tmR / tmF / tmT / tmW when it redraws the same project (TEAM_DRAWN); teamAdd() "
         "clears them. shell/web/14b_wiring.js CAL: choose() blurs a date box before it "
         "dispatches 'change'; Enter in one closes the calendar and blurs it. "
         "core/05_model.js RULE_CLASS gains 'V-31': 'conditional' - so saveEdits() lists a "
         "fresh V-31 in askConfirm() and issueLevel() files it under May keep; its message "
         "(06_calculate.js reportManual) adds 'or one the project / assignment has grown into "
         "- fill it from the calculation (Fill missing month(s))'. ui/13f_issues.js "
         "issueQuick(): V-31 offers data-act=estfill before Switch to automatic. "
         "tools/prap_io.py RULE_CLASS gains 'V-31'.", "Draft"],
        ["1.55", "2026-11-30", "Claude Code", "Dan",
         "R-77, REQ-DSH-23 amended. No schema change. ui/13d_team.js teamDialog(): a keydown "
         "listener (capture) notes a Tab - its direction and the field it left - and a "
         "mousedown listener (capture) notes the input, select or textarea pressed, each by "
         "identity (#id, or [data-tm][data-row]) with the time. The change listener runs "
         "teamField() as before and then, in a setTimeout after the browser has moved the "
         "focus, gives the focus - only if it is lost - to: the next or previous field after "
         "the changed field's new copy (a Tab from it within 1.5 s), the new copy of the field "
         "pressed (a press on another field), or the changed list's new copy (a select). A "
         "change dispatched by the calendar has neither, so the caret is not taken back. "
         "tools/prap_io.py RULE_CLASS gains 'V-36': 'incomplete'.", "Draft"],
        ["1.54", "2026-11-30", "Claude Code", "Dan",
         "R-76, REQ-PRJ-12 amended. No schema change. core/05_model.js: RULE_CLASS gains "
         "'V-15': 'conditional', so refuses() is false for it - never refused at a cell edit, "
         "named by askConfirm() at Save - and issueLevel() files it under May keep. V-15 tests "
         "the name against periodOrder(M, project_type) - the plan's period_name_clinical / "
         "period_name_others list, the built-in set where the plan has none - instead of the "
         "built-in set, and its message says the name is kept and, where stdWeight() has "
         "nothing for it, that its months are calculated at 1.00. V-19 is raised only for a "
         "listed name. V-41's text no longer says such a period would be refused. "
         "ui/13f_issues.js issueQuick(): V-15 offers Open Value lists (gen-lists), not the "
         "period generator. tools/prap_io.py: the same class, list and V-19 rule.", "Draft"],
        ["1.53", "2026-11-30", "Claude Code", "Dan",
         "R-75, REQ-DSH-30, REQ-IMP-12 and REQ-NFR-05 amended. No schema change. "
         "shell/web/14b_wiring.js: SUGG and CAL choose on 'click', not 'mousedown' - the press "
         "only sets `holding` and calls preventDefault (on an option or the hint in SUGG, "
         "anywhere in CAL), so the caret stays in the cell and nothing is redrawn between the "
         "press and the release; CAL's month arrows step on the click too. CAL.render() draws "
         "42 day buttons from the Monday on or before the 1st, days outside the month with "
         "class 'out' (faint, pickable); .cal has width 252px and .calgrid 7 x 1fr. CAL.place"
         "(again) keeps `side` ('below' | 'above') chosen when the panel opens (api.open "
         "clears it) and chooses again only on a scroll that moves the cell. ui/13e_card.js: "
         "the card closes on a click on the dialog itself only when the mousedown before it "
         "was ALSO on the dialog and outside its bounding box (pressedOut); its close event "
         "clears CARD only if the dialog is not open again by then. core/03_parse.js: "
         "parseDate() takes /^[1-9]\\d{7}$/ text, and an integer 10000000-99999999, as yyyymmdd "
         "via basicDate(), which refuses a day that does not exist; serials and yyyy-mm-dd as "
         "before. ui/12_editing.js applyEdit(): a date equal to the one held is not a change - "
         "the cell shows it as yyyy-mm-dd and nothing is recorded. ui/13g_override.js ppwDate() "
         "takes yyyymmdd. ui/13d_team.js: the four date fields are input[type=text][data-caldate] "
         "(placeholder YYYY-MM-DD) - CAL serves them as it serves a date cell (isBox(): value "
         "for textContent; choose() sets the value and dispatches 'change'; opened on focusin "
         "and click, closed on focusout, Escape / PageUp / PageDown) - and teamField() shows a "
         "parsed date as yyyy-mm-dd. A MutationObserver on document.body closes SUGG or CAL "
         "when the field it serves is no longer connected (api.orphaned()): a field removed "
         "while it has the focus is sent no focusout. tools/prap_io.py _as_date(): the same "
         "yyyymmdd rule.", "Draft"],
        ["1.52", "2026-11-30", "Claude Code", "Dan",
         "R-74, REQ-DSH-40 amended. ui/13h_print.js: preparePrintTimeline() and ptlCleanup() "
         "are gone, and with them body.ptl-printing, #printroot and the page's own @page. "
         "printTimeline() -> timelinePrintDocument(activeProjects().sort(byRank)) - a whole "
         "document: <title> 'Project timeline <date> - <file>', <style> PTL_CSS (the print's "
         "styles, moved out of style.css, with the light palette on :root and "
         "print-color-adjust:exact) + PTL_PAGE (@page landscape, the margin boxes), and "
         "timelinePrintHTML() as the body - written with document.open/write/close into "
         "iframe#ptlframe (ptlFrame(): fixed, 0 x 0, visibility hidden, aria-hidden, reused), "
         "then PTL.print(frame.contentWindow), which focuses it and calls print(). Nothing on "
         "the page is changed, so nothing is restored on afterprint. Closing tags inside the "
         "script's strings are written with an escaped slash; tools/build_demo.py and "
         "build_newapp_demo.py insert before the LAST closing html tag.", "Draft"],
        ["1.51", "2026-11-30", "Claude Code", "Dan",
         "R-73, REQ-DSH-40. No schema change. ui/11_tabs.js: the Overall Project timeline's "
         "head gains button[data-act=printtl] 'Print / PDF', before the Full screen control. "
         "ui/13h_print.js (a new part, after 13g_override.js): printTimeline() -> "
         "preparePrintTimeline() -> window.print(), with ptlCleanup() on afterprint (once). "
         "preparePrintTimeline(): activeProjects().sort(byRank) - the section's own list - into "
         "timelinePrintHTML(pids), put in body > #printroot; style#ptlpage in the head holds "
         "@page{size:landscape} with @bottom-left and @bottom-right margin boxes ('Page ' "
         "counter(page) ' of ' counter(pages)); body.ptl-printing; document.title set to "
         "'Project timeline <date> - <file>' (the name Save as PDF offers). timelinePrintHTML: "
         "the scale is whole months from the first start to the last end, x in a 1000-unit "
         "viewBox shared by every drawing; table.ptl-t, thead = the head row (title, file, "
         "printed at, n of N projects, ptlFilters() in words, dates covered) and the axis row "
         "(years where their stretch has room, month initials where a month has 13 units, "
         "quarters where a quarter has 16, today's mark); tbody = one tr per project, the name "
         "cell and an SVG of its period bands (periodBandStyle, a name where the band has room), "
         "milestones (key and highlight classes), year lines and today; tr break-inside avoid; "
         "a key after the table. style.css: #printroot is display:none on screen; @media print "
         "with body.ptl-printing hides every other child of body; #printroot carries the light "
         "palette as its own custom properties and print-color-adjust:exact.", "Draft"],
        ["1.50", "2026-11-29", "Claude Code", "Dan",
         "R-72, REQ-DSH-37 to REQ-DSH-39 and REQ-PSN-08. No schema change. THE BAND: "
         "page.body.html #databand gains #bandmini (three button.bmc[data-band-lv] with "
         "#bmMust, #bmKeep, #bmWarn), #bandToggle and #guide as rows of its own; "
         "ui/13_findings.js bandState() sets #databand.mini (folded) or .open from S.bandOpen "
         "(localStorage prap.bandOpen) while a plan is open and neither class before one; "
         "showBanner() calls it, and while folded flashBanner(kind) adds #banner.flash - fixed "
         "in the lower right corner, pointer-events none but on .lk and .bx, removed after 6 s "
         "(9 s warn, 12 s bad, 60 s busy), held by mouseenter, closed by #bannerX. issueCount() "
         "fills the three counts from issues() by level; a click sets S.issueView.lv and shows "
         "t-issues. askWho() no longer unhides #whobox - renderDirty() does, inside the redraw "
         "keepScroll() wraps. THE TABS: nav order t-overall, t-proj, t-pers, t-issues, t-gen; "
         "#projCount and #persCount (.tabcount.n) from tabCounts() in renderAll(): "
         "activeProjects() / listedPeople() of the plan's whole, 'n/all' when narrowed. THE "
         "EXPLANATIONS: ui/11_tabs.js foldAbout(root) moves every p.cap that is a direct child "
         "of a .panel into a details.about (summary 'About this section', div.aboutbody) "
         "appended last, opened where S.aboutOpen has the section's data-panel; called by "
         "renderTab() after the pane is built and by the three partial redraws in 14b_wiring.js, "
         "with a MutationObserver as the safety net; a capturing 'toggle' listener keeps "
         "S.aboutOpen. In full screen details.about is flex:none. THE OVERRIDE FOR EVERY "
         "ASSIGNMENT: ui/13g_override.js (a new part, after 13f_issues.js). openOverrideAll(sid) "
         "-> dialog #ppwdlg (#pwFrom, #pwTo as YYYY-MM or YYYY-MM-DD, radio pwMode scale|set, "
         "#pwScale, #pwSet, #pwWhy); overrideAllPreview() on every input; overrideAllPlan(sid, "
         "F, T, mode, val): for each of the person's assignments, 'out' where assignmentWindow() "
         "misses [F, T]; otherwise [F, T] cut at the existing windows' bounds into pieces whose "
         "base is the window's weight_override or person_weight, weight = base x val (rounded to "
         "4 dp) or val, adjacent equal pieces merged, and each overlapping window trimmed to "
         "its parts outside [F, T] (kept, shortened, split, or deleted); 'noweight' where a "
         "multiplied base is empty. applyOverrideAll(plan, why) writes it through newRow() and "
         "S.pending, rebuild(true), renderKeepingTab().", "Draft"],
        ["1.49", "2026-11-29", "Claude Code", "Dan",
         "R-71, REQ-CAL-22 and REQ-DSH-36. SOURCE SCHEMA STEPS 17 TO 18: PeriodRule gains "
         "same_as_type, after project_type (SHEET_HEADERS order: project_type, same_as_type, "
         "period_name, ...). A row with project_type, NO period_name and same_as_type is a LINK. "
         "core/05_model.js: M.periodRules[type] = the type's period rows as before; "
         "M.periodRuleLink[type] = the first link's same_as_type; a type whose links lead back to "
         "itself is put in M.periodRuleCircle and its link deleted. core/04_derive.js: "
         "rulesFor(M, type) walks type -> link -> link ... (a seen-set ends a circle), taking at each "
         "step the rows for periods not yet covered - the type's own first - and, from any other "
         "type, only periods in periodOrder(M, type); each row stays the row as written, so "
         "r.project_type names whose rule it is. ruleSource(M, type) = M.periodRuleLink[type]. "
         "derivationPlan() returns {..., from: ruleSource()} and each seg carries of: "
         "r.project_type. V-41 adds the link cases (a second link, itself, a circle with its path, "
         "a type not listed, a type with no rules, none of its periods this type's, milestones or "
         "days on a link row, same_as_type on a period's row, a row with a type only). "
         "shell/web/14a_wiring.js adopt(): every SHEET_HEADERS column the file lacks is inserted "
         "into S.headers at its schema place, so rawToRows() writes a value set on screen into a "
         "file that predates its column. ui/11_tabs.js periodRulePanel(): #pruleSame (its own / "
         "the same as a type of the same kind; a type whose chain leads here disabled); inherited "
         "lines tr.inh, read only, with data-act=pruleover; an own row under a link marked "
         "span.exc. ui/13_findings.js: ruleLinkRow(), ruleLinkTarget(), sameRule() (milestones "
         "and rounded days, not the note), setRuleSource(type, to) (to a type: write or retarget "
         "the link, delete extra links, delete own rows sameRule() to the followed rule and name "
         "the rest; to its own: copy the inherited rules as own rows, delete the link), "
         "overridePeriodRule(type, period) (own row from the inherited one), seedRules() follows "
         "the seed's own links, copyPeriodRules() copies rulesFor(from) and replaces the target's "
         "link too. The preview's caption names plan.from and, where segs come from more than one "
         "type, each row says whose rule it is. tools/prap_io.py: rules_for() and the V-41 link "
         "cases mirror the JavaScript.", "Draft"],
        ["1.48", "2026-11-28", "Claude Code", "Dan",
         "R-70, REQ-CAL-21 and REQ-DSH-35. SOURCE SCHEMA STEPS 16 TO 17: a fourteenth sheet, "
         "PeriodRule (project_type, period_name, start_milestone, start_offset_days, end_milestone, "
         "end_offset_days, note_1), in LATER_SHEETS at 17, keyed for the import comparison by "
         "project_type | period_name; SHEET_COLS num start_offset_days, end_offset_days. "
         "core/05_model.js: M.periodRules[type] = the type's rows, first row per period wins; a "
         "project with no ProjectPeriod rows is derived where its type is clinical OR has rules. "
         "core/04_derive.js: derivePeriods(proj, ms, M) -> derivationPlan() -> deriveByRule(proj, ms, "
         "rules, periodOrder(M, type)) where rulesFor(M, type), else derivePeriodsBuiltIn() for a "
         "clinical type. deriveByRule: rows in the type's period order; start = first date of "
         "start_milestone + round(start_offset_days), end = last date of end_milestone + "
         "round(end_offset_days); a row with neither date is left out; first start <- project "
         "start, last end <- project end; repeat {start <- previous end + 1; end <- next start - 1} "
         "until stable, then a boundary unknown on both sides <- halfway between a.start and b.end; "
         "drop a period still unplaced or ending before it starts; seams = consecutive gaps or "
         "overlaps. Each date carries how[side] and est[side] (an estimate is a NAMED milestone "
         "not recorded, or a halfway boundary). ui/13_findings.js: autoPeriods() -> openDerive() "
         "(dialog #derivedlg: the periods, how each date was found, what is left out, seams) -> "
         "applyDerived(); addPeriodRule(), layOutStandardRules() from SEED_PRULE (built from the "
         "template), copyPeriodRules(). ui/11_tabs.js: periodRulePanel() in a .two.prg beside Period "
         "colours, S.genView.prule the type shown. V-41 (warning). tools/prap_io.py mirrors "
         "deriveByRule as derive_by_rule().", "Draft"],
        ["1.47", "2026-11-28", "Claude Code", "Dan",
         "R-69, REQ-DSH-29 to REQ-DSH-34. ui/13e_card.js: cardCell(sheet, row, col, ph, cls) is "
         "td.cell.ccell[contenteditable][data-sheet][data-row][data-col] over the RAW row - the "
         "attributes every table cell carries, so the document-level focusin / focusout / keydown "
         "handlers commit it through applyEdit() with no card-specific path; cardFields() lays out "
         "every entryCols() column in labelled groups (estimation_type as its value and the "
         "estswitch button); Team, Assignments, Milestones and Periods rows are cells over their "
         "Assignment, Milestone and ProjectPeriod rows; cardAdd(sheet) seeds a Milestone or "
         "ProjectPeriod row with the project and nextSeq(); #cardSave clicks the page's Save; "
         "cardEcho() repeats showBanner()'s text in #cardMsg; drawCard() follows a renamed key "
         "through S.pending. shell/web/14b_wiring.js: the focusout commit re-focuses what the "
         "focus was going to - the same cell by sheet, row and column, else the same place among "
         "the focusable elements of its dialog or tab - after the redraw; lodgeIn(box, node) moves "
         "the tip, value list and calendar into an open dialog. ui/11_tabs.js wmatrix(rows, keyOf, "
         "labelOf, colKey, valKey, edit): with edit = {sheet, keyCols} each figure is td.mx over its "
         "row, and an empty place whose period belongs to the key's type (CLINICAL_PERIODS / "
         "OTHER_PERIODS) is td.mk[data-mknew][data-keys] - ui/12_editing.js matrixCreate() makes "
         "the row with those keys and the figure, complete (no __new), probes rebuild() and takes "
         "it back out if blocking findings rise. ui/10_tables.js: the names in Resource by "
         "project / by person are cardLink() buttons, handled before the row's fold. ui/13f_issues.js "
         "is new: issues() maps M.findings to {lv, cat, rec, home, head, key, id} - lv from sev and "
         "ruleClass(), cat from the rule or sheet, rec from the row named and from the plan's "
         "identifiers found in the message - plus loadIssues() over S.calc.persMonth from "
         "max(nowKey(), lo) to hi; cached per model, calc and acceptance; renderIssuesTab() and "
         "issueCount(); S.issueView and S.issueAck (keyed rule|sheet|row|msg; Accept pushes "
         "findingEntries(..., 'accepted on Data issues') onto S.events). The version panel is "
         "provenancePanel() at the head of renderGenTab(); #banner and #editbar are children of "
         "#databand in #stickybar.", "Draft"],
        ["1.46", "2026-11-27", "Claude Code", "Dan",
         "R-68, REQ-DSH-27 and REQ-DSH-28. ui/09_charts.js chartGantt(): for more than one row "
         "the year labels leave the SVG (its top margin drops to CHART.gantt.padTAxis, 14) and are "
         "drawn in div.gaxis before it - position:sticky, top 0, in the same .scrollx, min-width the "
         "chart's own - each span.gy at left = x / W as a percentage, so it scales and scrolls with "
         "the drawing; span.gnow at today, classed l or r to reach away from the nearest year line. "
         "opts.single keeps its years in the SVG. ui/07_state.js: S.f.status; NO_STATUS = "
         "'(no status)'; statusOf(p) is the trimmed Project.status or NO_STATUS; activeProjects() "
         "skips a project whose statusOf is not ticked. shell/web: #fStatus in the filter bar, "
         "FILTER_KEY fStatus -> status, fillFilters() offers M.lists.project_status in its order "
         "where present, then other values sorted, then NO_STATUS; storage/web/export.js "
         "FILTER_LABEL.status = 'Project status'.", "Draft"],
        ["1.45", "2026-11-27", "Claude Code", "Dan",
         "R-67, REQ-DSH-24 to REQ-DSH-26. style.css: .wrap loses its 1400px cap (max-width:none, "
         "padding var(--gutter)), and the zoomed band its matching one. ui/09_charts.js: "
         "CHART_ROOM is the width a chart will be shown at, set by measureRoom() at the top of "
         "renderTab() from the .wrap column less the panel padding (--panel-px) and an 18px "
         "scrollbar gutter; fitW(W) = max(W, CHART_ROOM) is the viewBox width of all six charts, "
         "while min-width stays their own natural width; withRoom(px, fn) lends another figure, "
         "for the card. A resize that moves the room by 24px or more re-renders, unless a cell "
         "is being typed into. CHART.gantt.padL 220 -> 250. ui/13e_card.js: in dataTable a saved "
         "Project.project_name or Person.person_name cell is nameCellHTML() - a button.namelink "
         "[data-card][data-cid] and a button.renbtn[data-rename]; startRename() makes it the "
         "contenteditable cell with the plain value, endRename() restores the link after a "
         "focusout that changed nothing. openCard(kind, id, across) shows dialog#carddlg (made on "
         "first use); drawCard() renders cardProject()/cardPerson() with withRoom(body width); "
         "CARD.back holds the way back; cardOrder() reads the table's rows in order; cardGo() "
         "selects the row on its tab. renderKeepingTab() calls cardRefresh(). shell/web/14b: the "
         "click handler reads [data-rename]/[data-card] before the row selection and acts after "
         "it; F2 on .namelink renames; the pop-up is re-parented into the open dialog that holds "
         "the hovered element (lodge), because a modal is drawn in the top layer above it. "
         "persTimeline()'s spans are personSpans(), shared with the card.", "Draft"],
        ["1.44", "2026-10-25", "Claude Code", "Dan",
         "R-66, REQ-DSH-23. ui/13d_team.js: openTeam(pid) shows dialog#teamdlg (made on first "
         "use) over the raw Assignment rows of that project. teamMonths() is the horizon cut to "
         "the project's run; teamLoad() a person's mean, peak and over-ceiling count over it. "
         "teamSet(row, col, v) is applyEdit() without a cell: beginEditSession, write, rebuild() "
         "probe, refuse when blocking findings grow, else S.pending + editedCells, rebuild(true), "
         "renderKeepingTab(). teamAdd() takes nextKey('Assignment', 'assignment_id') and newRow(), "
         "pushes '(new row)' and each set column; teamRemove() refuses an assignment that "
         "PersonPeriodWeight or MonthlyEstimate rows reference, else deleteRow(). The click on "
         "[data-team] is handled before tr.parent. renderKeepingTab() calls teamRefresh().", "Draft"],
        ["1.43", "2026-10-12", "Claude Code", "Dan",
         "R-65, REQ-DSH-21 and REQ-DSH-22. ui/07_state.js gains today(), nowKey(), nowFrac() "
         "(days into the month over its length) and todayLabel(), all from the machine's "
         "clock, and markNow(cells, G), which adds class `now` to the current month's <td>. "
         "monthAxis() takes an optional plot [left, right] and, where nowKey() is in G, draws "
         "g.nowmark: a dashed line.nowln at xOf(i) + bw x nowFrac(), clamped to the plot, and "
         "a 'Today' label beside it. chartGantt() draws the same through every row when today "
         "falls inside the projects' span, and with opts.assign {pid: [{from, to, role, "
         "weight}]} a rect.asgbar under each row per assignment. monthHead() marks th.now with "
         "a 'Today' pill; every row of month cells in tableProjects() and tablePeople() goes "
         "through markNow(); a MonthlyEstimate row of the current month carries data-now. "
         "persTimeline(sid) in ui/11_tabs.js draws the person's Project timeline below their "
         "Utilisation chart, from M.assignments regardless of S.f. No figure moves.", "Draft"],
        ["1.42", "2026-10-11", "Claude Code", "Dan",
         "R-64, REQ-PRJ-17. HIGHLIGHT_WORDS (core/03_parse.js and tools/prap_io.py alike) "
         "holds thirteen words in rainbow order; hlToken() matches HL_RE, "
         "(?<![a-z])(word|...)(?![a-z]) case-insensitively, so the earliest colour word standing "
         "on its own wins. HIGHLIGHT_FILL is built from the list (var(--hl-<word>)), each word "
         "defined in all four theme blocks; HIGHLIGHT_PALE (yellow, lime, cyan, pink) takes "
         "the dark band label. suggestionsFor() on milestone_highlight and period_highlight "
         "returns the file's own values plus 'Highlight (<Word>)' for every palette word they "
         "do not already name; the chooser prefixes a .swc swatch. No schema change.", "Draft"],
        ["1.41", "2026-10-09", "Claude Code", "Dan",
         "R-62, REQ-DSH-20. SOURCE SCHEMA STEPS 15 TO 16: a thirteenth sheet, IssueReview "
         "(project_id, month, issue, status, gap_fte, rationale, reviewed_by, reviewed_at), "
         "in LATER_SHEETS, keyed for the import comparison by project_id | month | issue. "
         "M.reviews maps 'pid|YYYY-MM|issue' to its row (first row wins). reviewOf(pid, k, "
         "dir, gap) returns the review and whether it CLOSES the month: status 'Confirmed - "
         "no issue' or 'Accepted' AND gap_fte equal to the current gap in cents. A closed "
         "month keeps its gapc / unal marking and gains class rev (muted); gapRows() carries "
         "r.rev, and the control, the tile and the list count open issues by direction plus "
         "the closed ones apart. S.gapf.rev filters the list (open / closed); #projIssue "
         "gains 'reviewed'. A click on [data-gap] is handled BEFORE tr.parent and is a "
         "control to the pop-up handler, so it opens openGap(pid, k, dir); drawGap() adds "
         "reviewPanel(): #revStatus, #revBy, #revWhy, #revRun over issueRun()'s consecutive "
         "months. saveReview() refuses a closing status without a reason and upserts rows "
         "through newRow/S.pending; clearReview() deletes over the same reach. "
         "reportReviews() (V-40, information) runs after reportUnstaffed in the browser and "
         "the Python reference, message for message. The Standard vs staffed list is ordered by project ID then month, ascending, and draws every month (GAP_SHOW 40 -> 500, a safety cap). No figure moves.", "Draft"],
        ["1.40", "2026-10-08", "Claude Code", "Dan",
         "R-60, REQ-PRJ-16. SOURCE SCHEMA STEPS 14 TO 15: a twelfth sheet, PeriodHighlight "
         "(period_name, period_highlight, note_1), listed in LATER_SHEETS beside "
         "MonthlyEstimate so a workbook or interchange file without it opens with V-09 "
         "information and no defaults. M.periodHl maps a period name to its default colour "
         "(first row wins). periodColour(): ProjectPeriod.period_highlight, else "
         "M.periodHl[period_name], else gray; the pop-up names which. blankSheets() seeds "
         "the template's rows (SEED_PHL). Sheet 07 gains V-39. R-61 (Python shell): saveMine() "
         "writes sheetsNow() through ws/saveAs to a new file in the person's workspaces "
         "folder, named base_<name>_<stamp>.prap and checked with ws/stat so it never lands "
         "on an existing file; offered by #pm-keep on claim_lost, superseded and the "
         "takeover detector, and on the File menu. No figure moves.", "Draft"],
        ["1.39", "2026-10-08", "Claude Code", "Dan",
         "R-59, REQ-PRJ-15. SOURCE SCHEMA STEPS 13 TO 14: ProjectPeriod gains "
         "period_highlight after period_end, OPTIONAL and part of no key, read through "
         "hlToken() as milestone_highlight is; its values come from Lists.period_highlight. "
         "Sheet 06's timeline colour rule changes: a band is drawn in its period's chosen "
         "colour (fill-opacity 0.78 to 1.00 by weight), or GRAY (#c4c4c9, lightness by "
         "weight) when none is chosen - superseding the hue per period name. Band labels "
         "are dark on gray and yellow, white on the other four. The legend keeps the period "
         "names, each still picking its period out, under one gray swatch, then each colour "
         "in use in the file's words (M.perHlLabels). Sheet 07 gains V-38, the period twin "
         "of V-37: warning, never a refusal. No figure moves. Template v1.18, examples v1.20 "
         "and v1.12.", "Draft"],
        ["1.38", "2026-10-07", "Claude Code", "Dan",
         "R-56. Sheet 06: the Project and Person filters are labelled by name (identifier "
         "only where a name is blank or shared) and searchable past eight entries, the "
         "values staying identifiers. A row added with + row on Project or Person is the "
         "selection (S.newKeys) and is not reset by the filters until a load. Resource by "
         "project carries estimationPill per project, td.man on a month whose lines carry "
         "a stated figure, and #projIssue, which narrows the rows only. gapRows() gains "
         "the projUnallocated months as direction 'unstaffed', so the control, the tile "
         "and the list count them. Exported names are base_YYYY-MM-DD_HHMM, with an "
         "earlier stamp removed from the base. Python shell: fs/list carries folders' "
         "mtime and the browser lists by modified time, newest first. No schema change "
         "and no figure moves.", "Draft"],
        ["1.37", "2026-10-04", "Claude Code", "Dan",
         "R-55, REQ-OUT-06 amended. Sheet 08's results workbook: ProjectMonth gains "
         "demand_fte, staffed_fte (the whole project's, whatever filter is on), gap_fte = "
         "staffed - demand and gap_dir (short / over / unallocated / empty), and a row for "
         "every month in projUnallocated, with fte 0 and people 0. All four come from the "
         "calculation's maps - projDemand, projMonth, projGap, projUnallocated - and none is "
         "recomputed. Flags gains project_id and project_name and three project kinds, one "
         "row per run of consecutive months the same way; Summary gains Standard demand and "
         "the three totals, summed from ProjectMonth. PersonMonth gains a row at fte 0, "
         "flag 'unassigned', for every month in view inside employment_start.."
         "employment_end that has no figure; it breaks an under-allocation run rather than "
         "extending it. Seven sheets still, and no figure moves.", "Draft"],
        ["1.36", "2026-10-01", "Claude Code", "Dan",
         "R-54. A DEFECT AND A COLUMN. The three cell marks drawn through CSS content: - "
         "the two gap arrows and the V-33 warning sign - escaped their own backslash, so "
         "each printed the text of its escape instead of the character it names. Fixed, "
         "and guarded three ways; the suite that covered them asked only whether the "
         "content was non-empty, which the wrong string satisfies. And milestone_seq is "
         "no longer drawn in the Milestones table: it orders nothing, since both engines "
         "place a milestone by its DATE, and it is still carried in the file and "
         "allocated on insert. period_seq is NOT hidden - sheet 05's period derivation "
         "sorts by it, V-18 reports a duplicate as an error, and V-05 names a period by "
         "it. No schema change and no figure moves.", "Draft"],
        ["1.35", "2026-10-01", "Claude Code", "Dan",
         "R-53, REQ-DSH-15 amended and REQ-DSH-19 added. (a) The Standard vs staffed list "
         "takes three controls - direction, project, smallest gap - and sheet 06 records "
         "the rule they are bound by: they narrow the LIST, never the count. The tile and "
         "the control in Resource by project's head read the unnarrowed rows, because "
         "they are the alarm. A narrowed list states 'n of m', and one emptied by its own "
         "filter says so rather than reporting that there is nothing to report. (b) A "
         "source-data table may FREEZE a leading run of columns - the row handle, the "
         "identifier and the name - at its left edge while the rest scrolls under them. "
         "Declared per sheet. The frozen cells stay editable, must be opaque in every row "
         "state, and overlap their neighbours by a pixel so no seam is left for the row "
         "behind. No schema change, no validation rule, and no figure moves.", "Draft"],
        ["1.34", "2026-10-01", "Claude Code", "Dan",
         "R-52, REQ-DSH-15 amended. STANDARD VS STAFFED IS NO LONGER A SECTION OF THE "
         "OVERALL TAB; it opens from a control in Resource by project's head, which is "
         "where its figures live - every month it lists is a cell in that table. Sheet 06 "
         "records what the control must do, and it is not 'name the screen behind it': it "
         "states how many project-months are off their standard and in which direction, "
         "because the requirement's reason for putting that list on the page at all was "
         "that a silent fault must not sit behind a click. The control is drawn even with "
         "nothing to report. A row opens the month dialog ON TOP of the list, so closing "
         "it returns to the list. Nothing else moves: the tile still counts it, every cell "
         "is still marked where it is drawn, and V-34 is unchanged in severity, wording "
         "and reach. No schema change and no figure moves.", "Draft"],
        ["1.33", "2026-10-01", "Claude Code", "Dan",
         "R-51, REQ-DSH-18. ANY SECTION CAN TAKE THE WHOLE WINDOW, AND IS STILL EDITABLE "
         "THERE. Sheet 06 gains the rule under Global, because it applies to every panel "
         "on every tab rather than to one of them: a panel holding a bounded scroll "
         "region carries a control in its head that draws that panel against the viewport "
         "instead of against the page column, and the region then takes the height of the "
         "screen rather than the cap REQ-DSH-13 gives it. NOTHING IS MOVED AND NOTHING IS "
         "COPIED - it is the same panel in the same place in the page, which is why every "
         "behaviour specified elsewhere in this document still holds inside it: the cell "
         "editor, the validation, the type-ahead, the column filters and the pop-ups are "
         "none of them told it is happening. The sticky band carrying the unsaved-edit "
         "counter, Save and the tab bar is lifted ABOVE the section rather than covered "
         "by it; the filter bar is covered, and Escape gives the page back. Panels now "
         "carry a stable name, which is what the state is held as - an element does not "
         "survive the re-render every committed edit causes, and a position does not "
         "survive a change of selected row. No schema change, no validation rule, and no "
         "figure moves.", "Draft"],
        ["1.32", "2026-09-23", "Claude Code", "Dan",
         "R-50, REQ-PRJ-14. SOURCE SCHEMA STEPS 12 TO 13: Milestone gains "
         "milestone_highlight, beside the date it marks. A milestone may be marked in a "
         "colour and the mark finds it wherever the Project timeline is drawn - the "
         "Overall tab's and the project's own. The value comes from the Lists sheet and "
         "what the application reads is the COLOUR WORD inside it, so a team may record "
         "what their colour means and keep both; the legend then prints their words "
         "rather than the word 'red'. Sheet 07 gains V-37 for a value naming no colour: "
         "warning, never a refusal, because the milestone simply draws as it did before "
         "the column existed and a mark changes no figure. The column is OPTIONAL and "
         "part of no key. Nothing in the calculation moves - the highlight is carried "
         "beside the milestone dates rather than inside them, so the structure the "
         "period derivation reads is unchanged. Template v1.17, examples v1.19 and "
         "v1.11.", "Draft"],
        ["1.31", "2026-09-13", "Claude Code", "Dan",
         "R-49, REQ-DSH-17. Sheet 06's Table A now specifies what a project-month "
         "inside the project's own run with NOBODY ON IT shows: the figure its standard "
         "asks for, rather than a dot. Drawn as demand and never as resource - no "
         "filled sequential scale, an outline and a hatch, italic, and a hollow ring "
         "glyph so the distinction is not carried by colour alone (D-04) - and never "
         "added to any total. The reconciliation note above the table is amended to say "
         "so outright: unallocated demand belongs to no person, so counting it into "
         "Table A would break the guarantee that its grand total equals Table B's, and "
         "would assert that somebody is doing the work. It is totalled on a line of its "
         "own. Filled ONLY where the calculation produced no figure at all - a month "
         "that already carries one keeps it, because the month_run on a line is the "
         "greatest coverage any assignment has in that month while this is the "
         "project's own run, and recomputing would move figures nobody asked to move. "
         "No schema change and no calculation change.", "Draft"],
        ["1.30", "2026-09-13", "Claude Code", "Dan",
         "R-48. Sheet 07 gains V-36: a project that has periods and nobody assigned to "
         "it at all. INFORMATION, classed INCOMPLETE, raised from the CALCULATION and "
         "carrying the figure - what the project needs in FTE-months, over how many "
         "months, and the peak with the month it falls in. Raised from the calculation "
         "and not from the validation for the reason V-34 is: it states a number, and a "
         "number has to come from the arithmetic that would produce it rather than from "
         "a second lookup that could drift from it. Every term is the one an assignment "
         "with blank dates would get (REQ-CAL-15), so what the rule predicts and what "
         "the project shows once staffed are the same figure to the hundredth. Skipped "
         "for a project with no periods - there is no demand to state and V-12 or V-16 "
         "already reports it - and for a Completed project, whose finding would never "
         "answer itself and so does not belong in the INCOMPLETE class. No schema "
         "change, no calculation change, and no existing figure moves.", "Draft"],
        ["1.29", "2026-09-13", "Claude Code", "Dan",
         "R-47. The 'Rendering at the target volume' section is rewritten from ESTIMATES "
         "into MEASUREMENTS, because REQ-NFR-03 has been amended to 100 projects and 150 "
         "people and the old section reasoned about 1,000. Every figure in it is now "
         "reproducible from two commands (tools/build_stress_workbook.py --projects N "
         "--people M, then tools/measure_scale.py) against budgets fixed before the "
         "numbers were seen. The section also states the quantity it had been missing: "
         "rows is PROJECTS PLUS PEOPLE, so 50 x 200 and 100 x 150 are the same rendering "
         "problem and measure within 10 ms of each other - reasoning about the people "
         "figure alone was wrong by the project count. Row virtualisation is recorded as "
         "NOT BUILT AND NOT REQUIRED at the named volume, with the one property that "
         "matters either way kept as a requirement: sorting, filtering and totals run "
         "over the whole model and never over the drawn slice, so adding virtualisation "
         "later would change what is drawn and nothing that is computed. The chart "
         "aggregation half of REQ-DSH-09 is unchanged and explicitly not retired by any "
         "measurement: 200 bars in a 1,200px panel is a legibility problem, not a speed "
         "one. No code change, no schema change, no figure moves.", "Draft"],
        ["1.28", "2026-09-12", "Claude Code", "Dan",
         "R-46. Sheet 03 loses MonthlyEstimate.edited_at and gains RETIRED_COLS, the "
         "mechanism for taking a column OUT of the schema - the first time this schema "
         "has done so. The column is dropped on the way in, before row objects are built, "
         "so nothing downstream sees it and a schema 11 workbook both opens and SAVES; "
         "the JSON interchange reader drops it too, since that path refuses unknown "
         "columns outright and would otherwise reject a file over a column this "
         "application asked for and then stopped wanting. Nothing is migrated - a retired "
         "column has nowhere to go, which is what distinguishes it from a rename. "
         "Sheet 05 records that the engine no longer carries manual_at on a line: it was "
         "read by no export, report or rule. Sheet 06 records that both Monthly "
         "estimation panels lose the column. WHY IT WENT, because a removal needs a "
         "better reason than a fix: it was stamped by the switch, by 'fill the missing "
         "months' and by the gap dialog, but never by somebody typing a figure into the "
         "cell - the one action it existed to mark - and it was stored as a locale string "
         "rather than a date, because the sheet never declared it a date column. The "
         "change log archived on Save answers the same question with a timestamp, an "
         "identity and the value before and after. Schema steps to 12; the version check "
         "is a warning, so a schema 11 file still opens. No calculation change and no "
         "figure moves. Written against plan v2.54.", "Issued"],
        ["1.27", "2026-09-12", "Claude Code", "Dan",
         "R-45, REQ-DSH-16. Five screen changes, no rule and no figure. Sheet 06 records "
         "the four that are drawing decisions. A CHART WHOSE X AXIS IS THE HORIZON takes "
         "its width from the month count - W = max(Wmin, padL + padR + months x Wper) - "
         "and its panel scrolls; the two utilisation charts were the last fixed-width "
         "ones, and a fixed width is legible only over the span it was chosen for and "
         "fails silently outside it. Wper is chosen so the DEFAULT horizon still falls "
         "under Wmin, which is what keeps the change invisible to the view almost "
         "everybody opens on. PANELS ARE TILED ONLY WHERE BOTH ARE NARROW: the person "
         "tab's three wide tables are one column, in work order. A PANEL THAT IS A CHILD "
         "OF A SELECTION names its parent from one shared helper, so two panels stating "
         "the same assignment cannot drift. LEGEND PICKING is recorded with the two "
         "decisions that are not obvious: the pick is scoped to the TAB, since series "
         "keys are ids and the same project is the same id on every chart that knows it; "
         "and a chart with NO mark for the key is left untouched rather than dimmed "
         "whole, because a chart with nothing lit reads as absent data. Marks carry a "
         "second key where they stand for two series at once, and marks belonging to the "
         "MONTH - thresholds, baselines, the V-34 outline - carry none and never fade. "
         "Sheet 03 records COLUMN_LABEL beside COLUMN_HELP: a plain name for every "
         "column, and it is now the WHOLE of what a heading prints. The column's own "
         "name went on a second line for one release and was taken off at review: the "
         "need for it is occasional - editing the workbook, chasing a finding - and a "
         "heading is read on every glance, so it belongs in the pop-up, which every "
         "heading now carries, and on the element as data-cid. Nothing is renamed, the "
         "schema stays at 11, validation messages still name the column, and the cell "
         "still writes back through the identifier. Sheet 07 records the one mechanical "
         "consequence: a test reading a column name off a heading reads data-cid, not "
         "the heading's text. Written against plan v2.53.", "Issued"],
        ["1.26", "2026-09-12", "Claude Code", "Dan",
         "R-44. Sheet 04 gains V-35: capacity_fte is bounded 0.00 to 1.00 and, alone "
         "among the rules added this year, it REFUSES. The distinction is recorded "
         "because it is the one that decides a rule's class: a period weight, a role "
         "factor and a stated month are judgements somebody is entitled to make, and "
         "their rules report; a capacity of 1.5 is a number in the wrong unit, and "
         "refusing it at the cell is the only moment the person who knows what they "
         "meant is still there. Sheet 03 records the bound on the column without a "
         "schema change - the schema stays at 11 and no column moves. Sheet 07 records "
         "that a workbook already breaking the rule still opens: both the save and the "
         "edit path compare the COUNT of blocking findings before and after, which is "
         "what stops a new rule locking somebody out of their own plan, and which is now "
         "written down rather than merely true. The template carries a matching decimal "
         "range so Excel refuses it at entry as well. No rule changes for the "
         "calculation and no figure moves. Written against plan v2.52.", "Issued"],
        ["1.25", "2026-09-11", "Claude Code", "Dan",
         "R-43. Sheet 06 records that EVERY Stated cell in the Standard vs staffed "
         "dialog is editable, and the three states it has to tell apart: a row that "
         "exists (an ordinary cell over MonthlyEstimate), a row that does not exist on a "
         "thing already manual (V-31 - created without a question, because the months "
         "are already the user's), and a row that does not exist on a thing still "
         "AUTOMATIC (asked, then switched, seeded and set together - REQ-CAL-18 makes "
         "estimation_type one-way-in precisely because the alternatives are a figure "
         "nothing reads or every other month counted as 0.00). Sheet 07 records the one "
         "mechanical consequence: the generic contenteditable handler now skips a cell "
         "with no data-sheet, which is what lets a creating cell carry its own handler "
         "rather than reaching applyEdit with an undefined sheet. No rule changes, no "
         "schema change and no figure moves. Written against plan v2.51.",
         "Issued"],
        ["1.24", "2026-09-11", "Claude Code", "Dan",
         "R-42, REQ-DSH-15. Sheet 04 gains V-34, a WARNING: a project-month whose demand "
         "and applied figure have come apart. Sheet 05 records why the obvious pair "
         "cannot - projMonth is built from the lines, so a project's month IS the sum of "
         "its people - and what calculate() therefore returns instead: projDemand, kept "
         "off the lines like every other map here, and projGap, the two compared in "
         "integer hundredths so a rounding difference cannot be reported as a decision. "
         "Sheet 06 records the four surfaces: the rule, the mark on the figure itself in "
         "Resource by project and on the project utilisation chart, the tile, and the "
         "Standard vs staffed section on Overall - deliberately a SECTION and not a tab, "
         "for the reason recorded there. Its rows open a dialog carrying the stated "
         "figures as ORDINARY contenteditable cells over MonthlyEstimate, so the editing "
         "path of sheet 07 handles them unchanged and there is no second way to change a "
         "figure. Both directions are counted apart and never netted. No rule changes, "
         "no schema change and no figure moves. Written against plan v2.50.",
         "Issued"],
        ["1.23", "2026-09-06", "Claude Code", "Dan",
         "R-41. Sheet 06 records that the derivation column carries the WHOLE expression "
         "term by term rather than the period alone, and sheet 05 writes down the shape "
         "it must take. Two halves on a person's, and the split is a correctness "
         "requirement rather than a layout choice: since R-32 the terms make a CLAIM "
         "normalised against the other claims on that project-month, so their product is "
         "not the figure and a single product would assert an arithmetic the application "
         "does not do. The demand closes with '=', the person's terms close with a "
         "PERCENTAGE of it. A PersonPeriodWeight override is ONE TERM WITH TWO SOURCES, "
         "never a second factor - it replaces person_weight rather than multiplying it "
         "(REQ-PSN-05) - and every fallback names its rule, V-19, V-23 or V-12, because a "
         "bare 1.00 cannot be told from a standard that really is 1.00. Absorbed cover "
         "names the roles it came from (REQ-CAL-16). The sharer count keeps its own short "
         "column: a sentence cannot be sorted or filtered. dataTable now tags a derived "
         "cell with data-drv (never data-col, which is what makes a cell editable) so one "
         "derivation can be given width without widening every lookup column, and "
         "derived text may carry a newline. No rule changes and no figure moves. Written "
         "against plan v2.49.", "Issued"],
        ["1.22", "2026-09-06", "Claude Code", "Dan",
         "R-40, REQ-DSH-14. Sheet 06 records three LOOKUP columns - read-only, marked as "
         "such, and belonging to no sheet. The Periods table on tab 2 names the standard "
         "monthly FTE its period selects and multiplies it by the project's own weight, "
         "so the row carries the month's demand rather than one term of the expression "
         "for it. Both Monthly estimation panels name the period the month falls in with "
         "its weight; the assignment panel also names the sharer count, the divisor in "
         "(role factor / sharers). The project panel does not carry that count, and sheet "
         "06 says why: a project month is divided between several roles, each with its "
         "own, so one number would average things that do not compare. Sheet 05 records "
         "that calculate() now returns periodAt alongside projPeriod - projPeriod answers "
         "the period for every month that produced a figure, periodAt for the one month "
         "that produces none, a manual project month with nobody assigned (V-32) - so "
         "both answers come from one function and cannot drift apart. NONE OF THE THREE "
         "IS A SHEET COLUMN: the schema on sheet 03 is unchanged, and a stale standard "
         "copied onto a period row is the failure the lookup exists to prevent. A missing "
         "standard reads 'none - V-19' rather than the 1.00 the calculation falls back "
         "to. No rule changes and no figure moves. Written against plan v2.48.",
         "Issued"],
        ["1.21", "2026-09-05", "Claude Code", "Dan",
         "R-39. Sheet 04 gains V-33, a WARNING: a manual assignment figure that the "
         "project's own manual figure overrode. No rule changes - REQ-CAL-18 already "
         "made the project month the mother figure and already scaled every person on "
         "it, including anyone whose own figure is manual, so that the people still add "
         "up to the month. What is new is that the two figures are now CONNECTED on "
         "screen: calculate() keeps stated_assignment_fte, overridden_by_project and "
         "manual_project_total on any line the project overrode. From those three, V-33 "
         "names the month, the stated figure and the applied one; the Monthly estimation "
         "panel tabulates them; and the editor soft-stops at the cell, offering to keep "
         "or undo. It is a warning and not an error because both figures were "
         "deliberately typed and which is wrong is not the application's judgement. "
         "Sheet 05 gains 'Stated figures, and the decimal rule', which writes down the "
         "two levels of REQ-CAL-18, those three fields, and the largest-remainder "
         "arithmetic of REQ-CAL-20 the v1.20 entry announced but did not actually set "
         "out. Sheet 06 records the Monthly estimation panel on both source-data tabs: "
         "automatic_fte and difference to two decimals like every other FTE on screen - "
         "they were the last four-place figures left, and read as a discrepancy the user "
         "had caused - plus the override table and the soft stop. No figure moves. "
         "Written against plan v2.47.", "Issued"],
        ["1.20", "2026-09-05", "Claude Code", "Dan",
         "R-38. Sheet 05 gains REQ-CAL-20, THE DECIMAL RULE: every FTE figure is a whole "
         "number of hundredths, rounded once where a person-month is decided rather than "
         "at each place it is shown, and a project-month's hundredths handed out by "
         "largest remainder with assignment_id breaking ties. That is what keeps "
         "REQ-OUT-06 (rows sum to the month) and REQ-CAL-19 (shares add to one) exact "
         "instead of approximate - rounding each share separately missed on 644 of 1,629 "
         "project-months. Sheet 08 records that a detail row can sit up to 0.01 from the "
         "exact product of its own terms, and that the rows of a project-month "
         "nonetheless add to it with nothing left over. Every figure moves slightly. "
         "Sheet 09: the in-app change-log export is removed - the archive at save is the "
         "only route out - and the archive is one folder for the installation rather "
         "than one per person. A central server with real logins is NOT built and is "
         "recorded as specified-but-unbuilt. Written against plan v2.46.", "Issued"],
        ["1.19", "2026-09-05", "Claude Code", "Dan",
         "R-37. Sheet 10: the chart pop-ups name the PROJECT PERIOD the month falls in, "
         "with its weight - the row of the plan that decided the size of the figure "
         "being hovered over. Graphs 1 and 2 on Overall and the Utilisation chart on "
         "each source-data tab. Sheet 08 records that calculate() returns projPeriod, "
         "built from the same lines as every other map so the period named cannot differ "
         "from the one the figure used. Where a band spans several projects the tag sits "
         "against each project, not the band. No calculation change and no figure moves. "
         "Written against plan v2.45.", "Issued"],
        ["1.18", "2026-09-04", "Claude Code", "Dan",
         "R-36. Sheet 10 gains the CHANGE LOG and the COLUMN FILTERS; no schema change "
         "and no figure moves. The log records each saved change with its UTC time, the "
         "author, the record\'s natural key, the column and both values, plus the errors "
         "and warnings standing at each save and which were knowingly kept. It lives in "
         "memory for the session; the desktop shell APPENDS it to a monthly CSV in an "
         "audit folder at every save, and the browser - which has no folder to append to "
         "- hands it over from Export narrowed by a date range. Author comes from the "
         "Windows account in the desktop shell and is asked for once in the edit bar in "
         "the browser. The column filters are on the six tables named in the request and "
         "narrow the table only, never the figures. Written against plan v2.44.",
         "Issued"],
        ["1.17", "2026-09-04", "Claude Code", "Dan",
         "R-35, the date picker. Sheet 10 records two corrections. The month arrows "
         "stepped once and no further, because step() re-read the cell and snapped the "
         "grid back before stepping; the panel now distinguishes the cell steering the "
         "grid (opening, typing) from the user steering it (the arrows), and the cell "
         "keeps its text while navigating. \'Today\' wrote the UTC date rather than the "
         "date on the user\'s clock - a day out either way for anyone not near "
         "Greenwich - and now reads the local calendar date. No calculation changes. "
         "Written against plan v2.43.", "Issued"],
        ["1.16", "2026-09-04", "Claude Code", "Dan",
         "The 'Monthly demand by project' pop-up now states THE MONTH'S TOTAL across "
         "every project in view, under a rule, and the band's share of it - the two "
         "things 'Monthly demand by person' already carried and this one did not. A band "
         "read on its own cannot say whether the month came to five FTE or to fifty. "
         "Sheet 10 Graph 1 updated. No change to any figure: the total is the sum the "
         "chart was already drawing, and it is the same figure Graph 2 states for that "
         "month summed along the other axis - test_charts.py now holds the two to "
         "agreeing in WORDS as well as in pixels, month for month. Written against plan "
         "v2.42.", "Issued"],
        ["1.15", "2026-09-04", "Claude Code", "Dan",
         "R-33, SCHEMA 11, and no change to any figure - the 62-project fixture totals "
         "4,333.46 FTE-months before and after. Sheet 03 renames the sheet "
         "PeriodWeightStandard to PeriodFTEStandard: schema 10 already renamed its column "
         "to standard_fte on the grounds that it holds a magnitude in FTE, and leaving the "
         "SHEET called a weight kept the misreading alive that R-32 had to correct. A "
         "schema 10 workbook still opens - the old sheet name is translated on read and "
         "reported once, as a renamed column is. Sheet 10 renames the panel to 'Standard "
         "period FTE for project types'. Sheet 05 corrects the monthly-estimation notes, "
         "which still described the pre-R-32 product of four factors; they now state the "
         "project month and the assignment month separately, because under R-32 the two "
         "are arrived at differently. Sheet 09 records that the Python shell's sticky "
         "chrome and the page's sticky band no longer overlap. Written against plan "
         "v2.41.", "Issued"],
        ["1.14", "2026-09-03", "Claude Code", "Dan",
         "R-32: REQ-CAL-19 amended. A project-month IS its standard x period weight x "
         "the month it ran, and the people on it DIVIDE that - person_weight, coverage "
         "and the role factor all make a CLAIM, and the share is the claim over the sum "
         "of the claims. Sheet 05 replaces the formula with demand x share and records "
         "that the shares add to one by construction. Sheet 08 records month_run and "
         "demand_fte on the results export, and that every row is now two numbers rather "
         "than five. Written against plan v2.40.", "Issued"],
        ["1.13", "2026-09-02", "Claude Code", "Dan",
         "R-31, REQ-CAL-19, SCHEMA 10: the standard monthly FTE reaches the calculation. "
         "Sheet 05 replaces the formula: standard_fte x period weight x role_share x "
         "person weight x month coverage, with role_share normalised over the roles "
         "ACTUALLY STAFFED so the shares add to one. Sheet 03 renames "
         "PeriodWeightStandard.weight to standard_fte and records that it is a magnitude "
         "rather than a multiplier, and that ProjectPeriod.weight is now an adjustment "
         "around 1.00. Sheet 08 records the four columns the results export gains so a "
         "reader can see where a figure got its size. Written against plan v2.39.",
         "Issued"],
        ["1.12", "2026-08-30", "Claude Code", "Dan",
         "R-30, REQ-CAL-18, SCHEMA 9: a monthly figure may be STATED instead of "
         "calculated. Sheet 03 gains the MonthlyEstimate sheet and its key - scope + "
         "ref_id + month, the only key in the workbook that carries the name of its own "
         "parent table, because `scope` decides whether ref_id points at a project or an "
         "assignment - and estimation_type on Project and Assignment. Sheet 04 gains "
         "V-31 and V-32, both raised from the CALCULATION rather than from a sheet, so "
         "neither can refuse an edit. Sheet 05 records the order the two levels are "
         "applied in and why a project figure SCALES its people rather than replacing "
         "them: the results export guarantees every total is exactly the sum of its "
         "detail rows, and a project month that did not equal the sum of its people "
         "would break it. Sheet 08 records the four columns the results export gains so "
         "a stated row can be told from a calculated one. Written against plan v2.38.",
         "Issued"],
        ["1.11", "2026-08-28", "Claude Code", "Dan",
         "R-29, REQ-OUT-06: the calculated-results export. Sheet 08 gains its seven "
         "sheets column by column, the two properties that make it checkable - monthly "
         "figures summed FROM the detail rather than from the engine, and every detail "
         "row reconciling to its own four numbers - and why it deliberately does not "
         "round-trip. Sheet 05 records that calculate() now returns `lines`, one per "
         "assignment-month, so the explanation and the figure come from the same pass. "
         "Written against plan v2.37.", "Issued"],
        ["1.10", "2026-08-28", "Claude Code", "Dan",
         "R-28, REQ-IMP-14. Sheet 07 gains the config check on import: what is compared, "
         "when, and why a Config row is not treated like any other row in the file - "
         "every other sheet describes the plan, Config describes how the plan is read. "
         "The comparison itself is in core/06a_diff.js beside the import difference "
         "engine, because both shells import. Written against plan v2.36.", "Issued"],
        ["1.9", "2026-08-27", "Claude Code", "Dan",
         "R-26: the parse contract's row for capacity_unit named 'percent', which the "
         "application has never implemented - anything that is not 'hours' displays as "
         "FTE. The row now names the two real values and says what the unit means: FTE "
         "is a WEIGHT, 1.00 being one person for a full month, so ordinary values run "
         "about 0.1 to 1.0. R-27: sheet 04 gains V-30, and sheet 06 records that the "
         "Configuration table offers neither 'Delete' nor '+ row' - its nine settings are "
         "read BY NAME, so a new row is read by nothing and a deleted one hands its figure "
         "to a built-in default without saying so. What a user changes there is a VALUE, "
         "and the value cell stays as editable as any other. Written against plan v2.35.",
         "Issued"],
        ["1.8", "2026-08-27", "Claude Code", "Dan",
         "R-21 to R-25, all in the application rather than the arithmetic - no figure "
         "moves. Sheet 04 gains the RULE CLASS: must / conditional / incomplete, what "
         "each one does at a cell edit and at Save, and the class of every rule that is "
         "not must. Sheet 06 gains the calendar on a date column (an offer beside the "
         "cell, never a gate in front of it), the drawn scrollbars and why the browser's "
         "own could not be used, the single opaque sticky band, and the rule that a "
         "generator is only offered where it can run. Written against plan v2.34.", "Issued"],
        ["1.7", "2026-08-27", "Claude Code", "Dan",
         "R-19 and R-20. Sheet 04: V-03 and V-23 are marked REPORTED, NEVER REFUSING - "
         "the retirement of V-28 at v1.6 fixed one third of the problem, because all "
         "three rules asked the same question and all three refused the row. V-23 also "
         "moves out of the validation pass and into the CALCULATION: keyed on the whole "
         "composition the lookup uses and counted in the person-months actually "
         "calculated at 1.00, which is both the right grouping and the reason it can no "
         "longer refuse anything. Sheet 05 gains REQ-CAL-17: a project's window is the "
         "span of its PERIODS, not of its milestones, so no month outside the plan draws "
         "resource at weight 1.00. Written against plan v2.33.", "Issued"],
        ["1.6", "2026-08-26", "Claude Code", "Dan",
         "R-18: V-28 IS RETIRED. Sheet 04 records the retirement rather than dropping "
         "the row. The rule was right about the data and wrong about the moment: an "
         "error refuses the edit that raised it, and V-28 was the first assumptions "
         "error that did not need the project to have periods, so it fired on a project "
         "still being built and stopped a user entering their own assignments until the "
         "standing assumptions caught up. V-03 and V-23 still cover the case at the "
         "point where it can be acted on. V-27, REQ-CAL-16 and the absorption arithmetic "
         "are unchanged; no figure moves. Written against plan v2.32.", "Issued"],
        ["1.5", "2026-08-26", "Claude Code", "Dan",
         "R-17, REQ-CAL-16 and three new rules. Sheet 05 gains the ABSORPTION rule - an "
         "unstaffed role's factor lands on the role named to cover for it, per month, "
         "one hop - and says why the mapping is a column on RoleFactor rather than two "
         "role names in the code. Sheet 04 gains V-27 and V-28, which ask on the PROJECT "
         "what V-19 and V-23 ask on its periods, and V-29, which reports the case "
         "absorption cannot fix. Schema 7 to 8. Written against plan v2.31.", "Issued"],
        ["1.4", "2026-08-25", "Claude Code", "Dan",
         "R-16, SCHEMA 7. outsourcing_type becomes outsourcing_scope_det and becomes FREE "
         "TEXT - a note for a person, never read by the calculation. V-25 is RETIRED: it "
         "existed only to police two controlled vocabularies on the same axis, and there "
         "is now only one. Sheet 04 records the retirement rather than dropping the row, "
         "because a rule id that vanishes leaves a reader wondering whether they have an "
         "old document. Sheet 03 gains the RENAMED-COLUMN rule: a workbook carrying the "
         "old name is read, its values moved across, and the reader told once - a rename "
         "is the one schema change that otherwise loses a filled-in column in silence. "
         "Written against plan v2.30.", "Issued"],
        ["1.3", "2026-08-25", "Claude Code", "Dan",
         "R-15, REQ-CAL-15: both assignment dates are optional and a blank one means the "
         "project's own, so an assignment with neither runs for the whole project. Sheet "
         "05 gains the window rule and says why it is one function rather than two - the "
         "months a person is counted IN must not differ from the months they are counted "
         "AMONG, or a shared role stops adding up to one. Written against plan v2.29.",
         "Issued"],
        ["1.2", "2026-08-22", "Claude Code", "Dan",
         "TWO CHANGES. (1) R-13: the role factor is DIVIDED between the people holding "
         "that role on that project in that month. Sheet 05 carries the formula, the "
         "counting rule and the worked example; the count is per month, by distinct "
         "people, and each person's own weight applies to their share afterwards. New "
         "setting split_shared_role_fte, default 1, restores the previous arithmetic when "
         "set to 0. (2) R-14: PeriodWeightStandard and RoleFactor are DELIVERED FILLED IN "
         "- 84 and 429 rows of default assumptions - and the application's blank start "
         "seeds the identical figures, read from the template rather than restated. Sheet "
         "03 records where they come from and what a company is expected to do with them. "
         "Written against plan v2.28.", "Issued"],
        ["1.1", "2026-08-20", "Claude Code", "Dan",
         "SCHEMA 6. Two changes to the data model, requested 2026-08-20. (1) work_scope_type joins "
         "PeriodWeightStandard and RoleFactor beside clinical_phase, so the keys become "
         "(project_type, clinical_phase, work_scope_type, period_name) and that plus role_name. "
         "Project gains the same column, because the key selects a row FOR A PROJECT and nothing "
         "could choose between the scope rows without it. A ROW WHOSE work_scope_type IS EMPTY "
         "APPLIES TO EVERY SCOPE, and a project falls back to it - which is what keeps RoleFactor "
         "at 429 rows instead of 1,269, and what lets a schema 5 file go on calculating. (2) "
         "'Biosimilar CT' becomes 'Biosimilar CT (Healthy)' and 'Biosimilar CT (Patient)'; a type "
         "is recognised as a clinical trial by the START of its name. New rules V-25 (the two "
         "scope columns must not contradict) and V-26 (the retired type, reported with the two it "
         "became). Sheets 03, 04, 05 and 06 updated. Written against plan v2.27.", "Issued"],
        ["0.7", DOC_DATE, "Claude Code", "Dan",
         "Plan change R-11 applied. The conduct phase is split by NAME: 'Conduct (interim)' where the "
         "project has an interim DB lock and the stretch runs before it, 'Conduct (final)' after it or "
         "where there is no interim lock. Period names are therefore unique within a project, and "
         "ProjectPeriod is keyed on (project_id, period_name) - sheets 03 and 05 updated, V-18 becomes a "
         "plain uniqueness check, and period_seq carries order only. The clinical period set grows to "
         "seven names, so PeriodWeightStandard is 56 rows and RoleFactor 289. Schema 4 to 5. Weights "
         "unchanged: the dummy dataset returns identical load figures, which is the evidence that this "
         "renamed without reweighting. Written against plan v1.8.", "Draft"],
        ["0.6", DOC_DATE, "Claude Code", "Dan",
         "Plan change R-10 applied: the role factor is keyed on project type, clinical phase, period "
         "and role rather than type and role alone. Sheet 03 documents the two new RoleFactor columns "
         "and the four-part key; sheet 05 selects the factor by the period the month falls in; V-03 "
         "reworded and V-23 added for a factor missing on a period an assignment actually spans. "
         "Schema version 3 to 4. Sheet 05 also records the double-counting risk this creates, since "
         "RoleFactor and PeriodWeightStandard now vary over the same three dimensions. Sheet 06 gains "
         "the scroll-containment rule for every table on the source-data and assumptions tabs. "
         "Written against plan v1.7.", "Draft"],
        ["0.5", DOC_DATE, "Claude Code", "Dan",
         "Component-list v0.3 review applied (plan change R-09). Sheet 06 gains a fourth tab, "
         "'General assumptions', carrying PeriodWeightStandard, RoleFactor, Config and Lists "
         "(REQ-DSH-11) - and the FTE/hours unit moves there, since it is a setting rather than a "
         "filter. The filter set gains clinical phase. Row insertion is specified: a new row lands "
         "immediately below the row acted on (REQ-IMP-11). The load stamp carries its time zone. The "
         "timeline is specified as coloured by period name with weight as a lightness step, which "
         "supersedes design decision D-06 on the reviewer's own instruction. Tooltip content specified "
         "for the demand chart and the timeline. Written against plan v1.6.", "Draft"],
        ["0.4", DOC_DATE, "Claude Code", "Dan",
         "Answers to the six open points applied. S2-01 and S2-05: both thresholds stay ABSOLUTE, with the "
         "under-allocation floor moved 0.80 -> 0.60; the relative-threshold proposal is withdrawn and V-22 added "
         "to catch a capacity below the floor. S2-04: repeated period names are numbered on screen, 'Conduct (1)' "
         "and 'Conduct (2)' (REQ-DSH-10). S2-06: target volume re-baselined to 100 projects and 1,000 people, "
         "which makes table virtualisation and chart aggregation requirements rather than optimisations "
         "(REQ-DSH-09). S2-02 and S2-03 confirmed as drafted. ProjectPeriod is keyed on project_id + "
         "period_name + period_start. Written against plan v1.5.", "Draft"],
        ["0.3", DOC_DATE, "Claude Code", "-",
         "Change R-05: project_type split into 'NewDrug CT' and 'Biosimilar CT'. Parse contract, keys and "
         "schema version updated; RoleFactor and PeriodWeightStandard are now keyed on the type. Sheet 06 "
         "gains the UI changes requested at the Step 3 review: a global filter bar with Reset, per-project "
         "stacking, horizontal scroll regions, and row expansion on both Overall tables.", "Draft"],
        ["0.2", "2026-08-01", "Claude Code", "-",
         "Parse contract updated for change R-04: a free-text note column on every sheet, and source schema "
         "version 2. Column counts on the sheet-index table adjusted. No change to validation, calculation, "
         "UI or IO behaviour.", "Draft"],
        ["0.1", "2026-08-01", "Claude Code", "-",
         "First draft. Written against development plan v1.2 (approved baseline). Data schema documented from "
         "the delivered template; calculation and validation cross-checked against the reference implementation "
         "in tools/verify_source_workbook.py and the dummy dataset.", "Draft"]]
r = table(ws, r, ["Version", "Date", "Author", "Reviewer", "Summary of change", "Status"],
          rows, [10, 12, 15, 14, 92, 14], wrap_cols=(5,))
r = note(ws, r, "Version alignment across plan, specification and application is recorded on sheet 09 of the plan.")

# ---- 02 Scope -------------------------------------------------------------
ws, r = sheet(wb, "02_Scope", "Scope and source documents")

r = section(ws, r, "Source documents")
src = [
    [PLAN, "Development plan, v1.3 baseline approved by Dan 2026-08-01 plus changes APPROVED BASELINE 2026-08-02. 70 requirements, 24 validation rules, 11 decisions, source schema version 5.", "Governs this document"],
    ["templates/PRAP_SourceData_Template_v1.25.xlsx", "The blank source workbook as delivered.", "The schema on sheet 03 documents this file"],
    ["templates/PRAP_SourceData_Dummy_v1.27.xlsx", "16 NewDrug CT + 17 Biosimilar CT (Healthy) + 17 Biosimilar CT (Patient) + 12 'Others', 20 people, 277 assignments over 74 months.", "The acceptance data for sheet 05"],
    ["tools/verify_source_workbook.py", "Reference implementation of parsing, validation and the monthly engine.", "Executable check on sheets 04 and 05"],
    ["docs/STEP2_OPEN_POINTS.md", "Points raised while building the template.", "Carried into sheet 10"],
]
r = table(ws, r, ["Document", "What it is", "Relationship to this specification"], src, [46, 62, 46], wrap_cols=(2, 3))

r = section(ws, r, "In scope for this specification")
ins = [
    ["The parse contract for the source workbook: sheets, columns, types, coercion and defaults."],
    ["All 21 validation rules with their exact severity and message."],
    ["Period derivation for both project types, including every degenerate timeline."],
    ["The monthly load calculation, aggregation, and the over- and under-allocation rules."],
    ["The behaviour of each dashboard tab: components, filters, interactions and empty states."],
    ["On-screen editing: the edit buffer, dirty state, cascading identifier changes, and export round-tripping."],
    ["Schema version checking and version display."],
]
r = table(ws, r, ["In scope"], ins, [132], wrap_cols=(1,))

r = section(ws, r, "Deferred to Step 3")
defer = [
    ["Exact visual layout, spacing, colour and typography.", "Step 3 fixes the UI design; sheet 06 fixes behaviour and content, not pixels."],
    ["Which chart library, if any, is embedded.", "Sheet 06 specifies what each graph must show. The rendering choice is made at Step 3 against the prototype."],
    ["Keyboard shortcuts and accessibility details.", "Reviewed with the prototype, where they can be tried rather than described."],
]
r = table(ws, r, ["Deferred", "Why"], defer, [56, 76], wrap_cols=(1, 2))

# ---- 03 Data schema -------------------------------------------------------
ws, r = sheet(wb, "03_Data_Schema", "Data schema - the parse contract",
              "Documents templates/PRAP_SourceData_Template_v1.25.xlsx. Sheet and column names are matched "
              "exactly and case-sensitively.")

r = section(ws, r, "Reading the workbook")
r = code(ws, r, [
    "  for each required sheet:",
    "      if absent                     -> fatal, abort the load and report (V-00)",
    "      read row 1 as the header",
    "      for each column in the contract below:",
    "          locate it by exact name; if absent -> fatal for a required column,",
    "                                                ignore for an optional one",
    "      read rows 2..n; a row whose every cell is empty is skipped, not an error",
    "      coerce each cell per its type; a failed coercion is an error on that row",
])

r = section(ws, r, "Type coercion")
types = [
    ["Text", "Trim leading and trailing whitespace. An empty string becomes null.", "Never coerce a number to text silently - a project_id of 001 read as 1 breaks every join."],
    ["Date", "Accept an Excel serial date, an ISO yyyy-mm-dd string, or its basic form yyyymmdd as text or as an integer (R-75: no Excel serial has eight digits - 9999-12-31 is 2958465). Normalise to a date with no time part.", "Any other format is an error, never a guess (REQ-NFR-05). A dd/mm vs mm/dd guess is silently wrong half the time. A yyyymmdd day that does not exist (20260230) is an error."],
    ["Decimal", "Accept a number, or a string parseable as one with '.' as the decimal separator.", "A percentage-formatted cell reads as its underlying fraction; 40% is 0.4, which is what person_weight expects."],
    ["Integer", "As Decimal, then require a whole number.", "A fractional period_seq is an error."],
    ["List", "Text, then checked against the Lists sheet by V-11.", "The check is a warning, not a coercion - an unrecognised value is kept and reported."],
]
r = table(ws, r, ["Type", "Coercion", "Why it matters"], types, [12, 62, 66], wrap_cols=(2, 3))

r = section(ws, r, "Sheets and keys")
sheets = [
    ["Project", "project_id", "-", "23", "Master."],
    ["Milestone", "project_id + milestone_name + milestone_date", "Project", "7", "milestone_name is NOT unique alone - 'Inspection' repeats (REQ-PRJ-13). Schema 13 adds milestone_highlight, which is OPTIONAL and part of no key: two rows differing only in their colour would be the same milestone twice."],
    ["ProjectPeriod", "project_id + period_name", "Project", "7", "Since R-11 no period name repeats in a project, so the name alone identifies the row. period_seq carries order, not identity (V-18)."],
    ["PeriodFTEStandard", "project_type + clinical_phase + work_scope_type + period_name", "-", "6", "84 baseline rows at schema 6: three trial types keyed separately (R-05, R-12), four phases, seven periods (R-11), with work_scope_type EMPTY. A row per scope as well would be 252. 'Others' take manual weights (Q-28)."],
    ["RoleFactor", "project_type + clinical_phase + work_scope_type + period_name + role_name", "-", "7", "429 baseline rows at schema 6 - the largest sheet in the workbook, and 1,269 if every scope were spelled out. Keyed on all five so a role's burden can vary across the life of a project (R-10) and with how much of the work is kept (R-12). clinical_phase is EMPTY on the nine 'Others' rows - the lookup must match null to null, not fall through."],
    ["Person", "person_id", "-", "20", "Master. Schema 20 (R-84) adds the person as a USER: user_id (the Windows sign-in, unique whatever its case - V-44), team_name (only a value on Lists.team_name - V-43), team_role, team_joined, team_left, user_status, app_role, all_projects."],
    ["Assignment", "assignment_id", "Person, Project, RoleFactor", "11", "One row per person + project + role."],
    ["PersonPeriodWeightAll", "person_id + period_start", "Person", "6", "Schema 19 (R-79). Optional. ONE override for ALL of a person's assignments over a stretch of months: multiply_by OR set_to, applied on top of each assignment's own weight (its window, else person_weight). Rows of one person must not overlap (V-06)."],
    ["ProjectAccess", "project_id + person_id", "Project, Person", "3", "Schema 20 (R-84). Optional. A project granted to a user: a Manager's projects, a Member's extra ones. V-45. A rename of either key carries it; deleting either takes it along."],
    ["PersonPeriodWeight", "assignment_id + period_start", "Assignment", "5", "Optional. Overrides person_weight for its window. period_start IS part of the key: one assignment may carry several non-overlapping windows, so assignment_id alone does not identify a row. See the note below."],
    ["MonthlyEstimate", "scope + ref_id + month", "Project or Assignment", "6", "Schema 9. Monthly FTE STATED rather than calculated (REQ-CAL-18). The only sheet whose parent depends on a value IN the row: scope says whether ref_id names a project or an assignment, which is why it is part of the key. Read only where the owning row carries estimation_type = 'manual'."],
    ["PeriodRule", "project_type + period_name", "-", "8", "Schema 17 (R-70). How Auto derivation works out each period: a milestone plus or minus days for the start and the end, by project type. Empty milestone = follows the neighbouring period. Schema 18 (R-71): same_as_type on a row with no period makes the type follow another type's rules."],
    ["Lists", "list_name + value", "-", "3", "Value lists, long format. Each list occupies a contiguous block."],
    ["Config", "parameter", "-", "3", "Thresholds and settings."],
]
r = table(ws, r, ["Sheet", "Key", "References", "Cols", "Note"], sheets, [22, 40, 26, 7, 45], wrap_cols=(2, 5))

r = section(ws, r, "Why PersonPeriodWeight is keyed on TWO columns   [R-12]")
r = lines(ws, r, [
    "assignment_id is unique in Assignment - it is that sheet's primary key. It is NOT unique in",
    "PersonPeriodWeight, and it is not meant to be: this is a child table of windows, and one assignment",
    "may carry several.",
])
r = code(ws, r, [
    "  ASG-902  2026-07-01 .. 2026-09-30   0.20   part-time, parental leave",
    "  ASG-902  2027-04-01 .. 2027-06-30   0.75   covering the start-up peak",
    "           everything outside those windows  ->  the assignment's own person_weight",
])
r = lines(ws, r, [
    "One person, one project, one role, one assignment - three different weights over its life. That is",
    "what the table is for, and REQ-PSN-05, V-06 and the data model all assume it.",
])
r += 1
r = table(ws, r, ["If the key were assignment_id alone", "Consequence"],
          [["An assignment could carry at most ONE override window.",
            "The case above becomes inexpressible. A second spell of changed capacity would need a second Assignment row."],
           ["Splitting into ASG-902a / ASG-902b / ASG-902c would be the workaround.",
            "It breaks Assignment's own meaning - one row per person + project + role - and fragments the person's history across rows that are not really different assignments."],
           ["V-06's assignment-window half becomes dead.",
            "Two windows could never coexist, so they could never overlap. A rule that can never fire is worse than no rule: it reads as protection."]],
          [46, 92], wrap_cols=(1, 2))
r = note(ws, r, "So the key stays (assignment_id, period_start). period_start is the right second column "
                "because windows are ordered in time and cannot overlap - which V-06 enforces - so the "
                "start date identifies one window unambiguously.")
r += 1
r = note(ws, r, "Two gaps surfaced while answering this, both now closed. V-06's assignment-window half was "
                "specified from plan v1.0 but never implemented, so an overlapping pair passed silently and "
                "the weight that applied in the shared months depended on the order rows happened to sit in "
                "the file. And nothing checked that a PersonPeriodWeight row pointed at a real assignment, "
                "so an orphan override was accepted and then ignored without a word - the user's typed "
                "weight simply never applied. V-24 covers the second. The dummy fixture only ever had one "
                "window per assignment, which is why neither surfaced: a fixture that does not exercise a "
                "path cannot test it.")
r += 1

r = section(ws, r, "Derived columns - read, do not trust")
der = [
    ["Project.total_period_months", "Recompute from start_date and end_date.", "The template holds a formula, but an exported or hand-edited file may not. Recomputing costs nothing and cannot disagree with the dates."],
    ["Milestone.project_name", "Recompute by lookup on project_id.", "Denormalised for display only. V-13 reports a mismatch; the master value always wins."],
    ["Assignment.person_name", "Recompute by lookup on person_id.", "As above."],
]
r = table(ws, r, ["Column", "On import", "Reason"], der, [30, 44, 66], wrap_cols=(2, 3))

r = section(ws, r, "Free-text note columns   [R-04]")
r = lines(ws, r, [
    "Every sheet carries at least one. They are parsed as Text, carried through export unchanged, and never",
    "read by the calculation - so a note can hold anything without affecting a single figure.",
])
r += 1
notes_tbl = [
    ["Project", "note_1 .. note_5"], ["Milestone", "note_1"],
    ["ProjectPeriod", "note_1"], ["PeriodFTEStandard", "note_1"],
    ["RoleFactor", "role_note"], ["Person", "note_1 .. note_5"],
    ["Assignment", "note_1 .. note_3"], ["PersonPeriodWeight", "reason"],
    ["PersonPeriodWeightAll", "reason"], ["ProjectAccess", "note_1"],
    ["MonthlyEstimate", "note_1"],
    ["Lists", "note_1"], ["Config", "note"],
]
r = table(ws, r, ["Sheet", "Note column(s)"], notes_tbl, [26, 34])
r = note(ws, r, "A note column that is absent is not an error - it is optional on every sheet. An import must not "
                "fail because someone deleted a column they were not using.")
r += 1

r = section(ws, r, "Renamed columns   [R-16]")
r = lines(ws, r, [
    "A rename is the one schema change that can lose data in SILENCE. The old column is",
    "read, assigned to a key nothing looks at, and the new column comes back empty: the file",
    "still opens, every rule still passes, and the value is simply gone.",
    "",
    "So both readers translate the header on the way in, and the reader is told once:",
    "",
    "    schema 6 -> 7    Project.outsourcing_type  ->  Project.outsourcing_scope_det",
    "",
    "This is not leniency about the schema - the workbook is still expected to be the current",
    "one, and V-09 still reports the version mismatch. It is refusing to be the reason",
    "somebody loses a column they filled in last week.",
])
r += 1

r = section(ws, r, "The delivered default assumptions   [R-14]")
r = lines(ws, r, [
    "PeriodFTEStandard and RoleFactor are DELIVERED FILLED IN - 84 and 429 rows. They used",
    "to arrive empty, and a plan started inside the application filled both grids with a",
    "placeholder 1.00.",
    "",
    "1.00 everywhere is not a cautious starting point; it is the absence of one. At 1.00 the",
    "period weight and the role factor cancel out of the multiplication, so every project",
    "reduced to person_weight x coverage and the application produced figures that looked",
    "like an answer and were not one. Nothing said so, because nothing was wrong.",
])
r += 1
dflt = [
    ["Defined once", "tools/build_source_workbook.py - DEFAULT_PHASE_PROFILE and the tables beside it.", "One definition"],
    ["Read by the template", "PeriodFTEStandard and RoleFactor are written from it at build time.", "R-14"],
    ["Read by the blank start", "tools/build_app_seed.py lifts the same rows OUT OF THE TEMPLATE into SEED_PWS and SEED_RF. Not restated - lifted, so 'the workbook and the application hold the same assumptions' is a fact rather than a promise.", "R-14"],
    ["Read by the dummy data", "The same baseline, plus illustrative scope-specific rows on top.", "R-12"],
    ["Checked", "check_consistency.py compares the embedded seed with the template row for row, and fails if either grid has reverted to one flat value.", "R-14"],
    ["Still built from the lists", "The blank start builds the GRID from the value lists, so a company that adds a role gets that combination immediately. It arrives at 1.00, marked as a placeholder, because nobody has supplied a figure for a role nobody had yesterday.", "-"],
    ["Baseline only", "Every default row has work_scope_type EMPTY, which covers every scope. Shipping scope-specific defaults would mean asserting how much cheaper an outsourced trial is - the judgment a company has to make for itself.", "R-12"],
    ["Marked as defaults", "Every row carries 'Default assumption - replace with your own figure' in its note column, so a figure nobody has reviewed can be told from one somebody chose.", "R-14"],
]
r = table(ws, r, ["Point", "Detail", "Basis"], dflt, [30, 100, 14], wrap_cols=(2,))
r += 1

r = section(ws, r, "Config parameters")
cfg = [
    ["schema_version", "Integer", "20", "Compared with the version this application expects (sheet 08)."],
    ["absorb_unstaffed_role_factor", "Integer", "1", "1 = where nobody holds a role on a project, its factor is added to the role named in RoleFactor.absorbed_by (sheet 05). 0 = an unstaffed role costs nothing, the arithmetic of every version before this one."],
    ["split_shared_role_fte", "Integer", "1", "1 = the role factor is divided between the people sharing a role in a month (sheet 05). 0 = each carries the whole factor, the arithmetic of every version before this one. A switch, not a threshold - so the Config reader must distinguish a value of 0 from an absent value, which is the defect this setting exposed."],
    ["fte_hours_per_month", "Decimal", "160", "Converts FTE to hours for display."],
    ["over_allocation_fte", "Decimal", "1.50", "Absolute, not scaled by capacity_fte (S2-01). See sheet 05."],
    ["under_allocation_fte", "Decimal", "0.60", "Absolute, not scaled by capacity_fte. Moved from 0.80 at S2-05. See sheet 05."],
    ["under_allocation_min_months", "Integer", "3", "Consecutive months before a run is flagged."],
    ["default_horizon_months", "Integer", "24", "Months shown on opening."],
    ["capacity_unit", "List", "FTE", "'FTE' or 'hours'. FTE is a WEIGHT - 1.00 is one person for a full month, so ordinary values run about 0.1 to 1.0; 'hours' multiplies it by fte_hours_per_month. Anything else displays as FTE. 'percent' was named in the contract until v1.9 and was never implemented."],
]
r = table(ws, r, ["parameter", "Type", "Default", "Use"], cfg, [30, 12, 12, 86], wrap_cols=(4,))
r = note(ws, r, "schema_version stepped from 3 to 4 at R-10 (RoleFactor gained two columns), from 4 to 5 at "
                "R-11, and from 5 to 6 at R-12. R-11 changed no columns at all - but it retired the period "
                "name 'Conduct', so every ProjectPeriod row of a v4 file would fail V-15. A value set is part "
                "of the contract, not decoration. R-12 does both: three new columns AND a retired "
                "project_type. V-09 reports the mismatch, and a schema 5 file still CALCULATES - its "
                "standards rows carry no scope, which is exactly the every-scope row - so what it needs is "
                "the type renamed, which V-26 names.")
r += 1
r = note(ws, r, "A missing Config row falls back to the default above and raises a warning. A Config value that fails "
                "coercion is an error - a threshold read as text would silently disable a flag.")
r += 1
r = section(ws, r, "What a column is called on screen   [COLUMN_LABEL, R-45]")
r = lines(ws, r, [
    "Every column carries TWO names in the parse module, in one place so that adding one and forgetting",
    "the other takes effort: COLUMN_HELP, a sentence saying what the column is for, and COLUMN_LABEL, a",
    "plain name for it. A table heading prints the PLAIN NAME AND NOTHING ELSE; the column's own name is",
    "in the heading's pop-up and on the element as data-cid. The same two-part head - plain name, then",
    "column name in the quieter type - opens the heading's pop-up, every cell's, and the filter buttons'.",
    "",
    "WHERE THE IDENTIFIER BELONGS WAS SETTLED TWICE, and the reasoning is recorded because the first",
    "answer was defensible and still wrong. It was printed on a second line under the label, on the",
    "argument that the screen and the file are the same thing, so a heading must be findable in the",
    "spreadsheet, quotable in a mail and lookup-able here. Right about the need, wrong about the place:",
    "looking a column name up is OCCASIONAL - editing the workbook, chasing a finding - and a heading is",
    "read on EVERY glance by everyone, so printing it charged the common case for the rare one while the",
    "pop-up already answered it in full.",
    "",
    "THIS IS NOT A RENAME. The workbook's column names stay in every validation message, stay reachable",
    "from every heading, and stay as the key the editing path writes back through (data-col on the cell is",
    "the identifier, never the label). The schema is unchanged at 11 and no file is affected. What changes",
    "is that a reader who has never seen this document can now read the table: work_scope_type,",
    "outsourcing_scope_det, absorbed_by and ref_id were legible to whoever wrote the schema and to nobody",
    "else, and their meaning lived in a pop-up - which is to say it was there only for a reader who",
    "already knew to hover.",
    "",
    "COLUMN_LABEL must cover every column in SHEET_HEADERS, plus the read-only lookup columns the",
    "application adds beside them (standard_fte, automatic_fte, difference, period, sharers). A missing",
    "entry is not an error - the heading falls back to the bare identifier - which is exactly why it is",
    "held by a test rather than left to notice: a silent fallback to the old behaviour is the failure",
    "mode this replaces. tools/test_labels.py checks the map against the schema, not against the screen.",
])

# ---- 04 Validation --------------------------------------------------------
ws, r = sheet(wb, "04_Validation", "Validation rules",
              "Every rule runs on import and again on any on-screen edit (REQ-IMP-09). The load never stops at "
              "the first problem: findings are collected and presented as one report (REQ-IMP-02).")

r = section(ws, r, "Severities")
sev = [
    ["Fatal", "The workbook cannot be used at all.", "Abort the load. Show what is missing and the template download link.", "Missing sheet; missing required column."],
    ["Error", "This row cannot be trusted.", "Reject the row, keep loading the rest, list it with its sheet and row number.", "Unknown project_id on an assignment; end before start."],
    ["Warning", "Usable, but someone should look.", "Keep the row, list the finding.", "A value not in its list; an assignment outside its project's dates."],
    ["Information", "Explains a decision the reader might otherwise question.", "List only.", "V-21: an early inspection did not open period 7."],
]
r = table(ws, r, ["Severity", "Meaning", "Behaviour", "Example"], sev, [14, 40, 56, 46], wrap_cols=(2, 3, 4))

r = section(ws, r, "The rules")
rules = [
    ["V-00", "Fatal", "A required sheet or column is absent.", "Sheet 'Assignment' not found. The workbook must contain all 10 sheets - download the template to compare."],
    ["V-01", "Error", "Assignment.project_id not found in Project.", "Assignment ASG-014 refers to project PRJ-099, which does not exist."],
    ["V-02", "Error", "Assignment.person_id not found in Person.", "Assignment ASG-014 refers to person PSN-099, which does not exist."],
    ["V-03", "Error", "Assignment.role_name appears nowhere in RoleFactor for that project's type.", "Assignment ASG-014: role 'Main staff' is not valid for a project of type 'NewDrug CT'. Valid roles for this type: ..."],
    ["V-04", "Warning", "project_category empty on either clinical trial type.", "Project PRJ-003 is a clinical trial with no product category."],
    ["V-05", "Error", "An end date precedes its start date - and, since R-84, a person leaves their team before joining it.", "Project PRJ-003: end_date 2026-01-01 is before start_date 2026-06-01. / PSN-002: left the team (2026-01-31) before joining it (2026-05-01)."],
    ["V-06", "Error", "Two periods of one project, or two override windows of one assignment, overlap. Periods are read off their DATES (R-83) - taken in the order they run, each against the one reaching furthest so far - never in period_seq order, which a period added later breaks.", "ASG-902: override windows overlap - 2026-07-01..2026-09-30 and 2026-08-15..2026-11-30. Which weight applies in the shared months would depend on row order. / Project PRJ-003: periods overlap at Conduct (final) - 'Close-out (interim)' (2027-09-01 to 2027-10-31) and 'Conduct (final)' (2027-10-15 to 2029-03-31) share 17 day(s)."],
    ["V-07", "Warning", "Assignment dates fall outside the project's own dates.", "Assignment ASG-014 runs to 2029-06-30, after project PRJ-005 ends on 2029-03-31."],
    ["V-08", "Error", "A duplicate identifier.", "person_id PSN-004 appears on rows 5 and 12."],
    ["V-09", "Warning", "Config.schema_version differs from the expected version.", "This file is schema version 2; this application expects version 1. Some columns may be ignored."],
    ["V-10", "Warning", "A clinical trial missing clinical_phase or any *_setup value.", "Project PRJ-004 has no RBQM_setup recorded."],
    ["V-11", "Warning", "A list-typed value not found in the Lists sheet.", "Project PRJ-002: outsourcing_type 'Partial in house' is not a known value. Did you mean 'Full In-house'?"],
    ["V-12", "Warning", "A project's periods leave a gap or do not cover its full span. Read off the dates since R-83, as V-06 is.", "Project PRJ-003: 14 day(s) between 'Close-out (interim)' (2027-09-01 to 2027-10-31) and 'Conduct (final)' (2027-11-15 to 2029-03-31) belong to no period. Those months are calculated at weight 1.00."],
    ["V-13", "Warning", "A denormalised name does not match its master row.", "Assignment ASG-014 records person_name 'Kim' but PSN-001 is 'Kim S.'. The master value is used."],
    ["V-14", "Error / Warning", "A boundary milestone is out of chronological order, or a milestone falls outside the project window.", "Project PRJ-003: 'First SIV' 2025-12-01 precedes 'CTA submission' 2026-01-15, so periods cannot be derived."],
    ["V-15", "Error (conditional, R-76)", "A period_name not in the period list for that project's kind on General assumptions - the plan's Lists, else the built-in set. Kept as entered; no V-19 beside it.", "Project PRJ-006 has a period named 'Hand-over', which is not one of the periods of an 'Others' project on General assumptions (Planning, Develop, Close). It is kept as entered. [Before R-76: 'Project PRJ-006 is type 'Others' but has a period named 'Conduct (final)'. Valid: Planning, Develop, Close.']"],
    ["V-16", "Error", "A clinical trial lacking CTA submission or any DB lock.", "Project PRJ-007 has no DB lock milestone, so its periods cannot be derived. Enter them manually or add the milestone."],
    ["V-17", "Error", "An edit would orphan a reference (see sheet 07).", "PSN-001 cannot be deleted: 3 assignments still refer to it."],
    ["V-18", "Error", "Within a project, period_name is not unique, or period_seq is duplicated.", "Project PRJ-003: period_name 'Conduct (final)' appears 2 times; (project_id, period_name) must be unique. period_seq must also be unique - it fixes their order."],
    ["V-19", "Error", "A clinical trial with no clinical_phase, or no PeriodFTEStandard row for its phase AND scope - counting the every-scope row.", "Project PRJ-005: no standard weight for NewDrug CT / Phase 3 / fully in-housed / Start-up. Add a row for that scope, or one with work_scope_type empty to cover every scope."],
    ["V-20", "Warning", "A milestone other than 'Inspection' recorded more than once.", "Project PRJ-002 records 'CTA submission' twice. Only 'Inspection' is expected to repeat."],
    ["V-21", "Information", "An 'Inspection' dated on or before the final DB lock.", "Project PRJ-002: 1 inspection on or before the final DB lock is treated as a marker and does not open the final period."],
    ["V-24", "Error", "PersonPeriodWeight.assignment_id not found in Assignment, or two windows of one assignment share a period_start.", "ASG-999: PersonPeriodWeight refers to an assignment that does not exist; its override is silently ignored."],
    ["V-23", "Error", "No RoleFactor row for a (project_type, clinical_phase, work_scope_type, period_name, role_name) that an assignment actually spans - counting the every-scope row.", "No role factor for NewDrug CT / Phase 3 / fully outsourced / Conduct (final) / Data Analyst - assignments covering that period would be calculated at factor 1.00."],
    ["V-25", "Warning", "A project's work_scope_type contradicts its outsourcing_type at one of the two unambiguous ends.", "Project PRJ-012: outsourcing_type says 'Full In-house' but work_scope_type says 'fully outsourced'. The weights follow work_scope_type; check which is right."],
    ["V-26", "Error", "A project carries a project_type that schema 6 retired.", "Project PRJ-003: project_type 'Biosimilar CT' was split in schema 6. Change it to Biosimilar CT (Healthy) or Biosimilar CT (Patient)."],
    ["V-22", "Warning", "Person.capacity_fte is below config.under_allocation_fte.", "PSN-018: capacity 0.50 FTE is below the under-allocation floor of 0.60, so this person can never clear it however fully they are booked. Lower the floor or raise the capacity."],
    ["V-31", "Error (conditional, R-78)", "A project or assignment set to estimation_type = 'manual' has months it covers with no MonthlyEstimate row. Raised by the calculation; named at Save and asked about.", "Project PRJ-019 is set to MANUAL but MonthlyEstimate has no figure for 3 of its month(s): 2028-01, 2028-02, 2028-03. Those months are counted as 0.00. ... - fill it from the calculation (Fill missing month(s)), type a figure in, or switch this back to automatic."],
    ["V-32", "Error", "A manual PROJECT has a figure for a month in which nobody is assigned to it, so there is nobody to share it out to. Classed INCOMPLETE since R-83 (Still to come, with Change team on Data issues) - it never refuses and never asks: taking a project's last person off is allowed.", "Project PRJ-019 has a manual figure for 2 month(s) in which nobody is assigned to it. It has NOT been applied - the project would otherwise show a total that none of its people account for."],
    ["V-37", "Warning", "Milestone.milestone_highlight names no colour the application can draw. The value comes from the Lists sheet and what is read is the COLOUR WORD inside it - one of the thirteen of REQ-PRJ-17, standing as a word - so a team may write what their colour means beside it and keep both. The rule fires only when no such word is there at all. The milestone is drawn unmarked, exactly as an empty column would draw it, and no figure changes.", "Project PRJ-004: milestone_highlight 'Hilight (Read)' names no colour this application can draw, so 'Inspection' is left unmarked. Valid: Highlight (Red), Highlight (Yellow), Highlight (Blue), Highlight (Green), Highlight (Orange)."],
    ["V-36", "Information", "A project that has periods and NO assignment rows at all. Raised from the CALCULATION, one finding per project. Classed INCOMPLETE, so it never refuses and never asks. Skipped where the project has no periods (V-12 or V-16 already says so, and there is no demand to state) or where its status is Completed (history, not a gap - a finding that will never answer itself does not belong in the INCOMPLETE class). Every term is the one an assignment with blank dates would get (REQ-CAL-15), so the figure it names is to the hundredth the figure the project shows once somebody is assigned.", "Project PRJ-099 has periods but NOBODY ASSIGNED TO IT. It is listed in Resource by project and drawn on the timeline, but EVERY ONE OF ITS MONTHS IS EMPTY, and it adds nothing to the demand charts - a row of blanks, which reads as a project that costs nothing rather than one nobody has been put on yet. Its own standard says it needs 38.05 FTE-months across 24 month(s), from 2025-03, peaking at 1.86 FTE in 2026-10. That demand is real and unallocated: a project-month IS its standard and the people on it divide it (REQ-CAL-19), so having nobody on it does not make the figure nought - it leaves it unstated. Assign somebody and the project fills in across every table and chart, at exactly these figures. This is a note, not a fault: it is the state every project is in until its first assignment, so it never refuses an edit and never questions a save."],
    ["V-35", "Error", "Person.capacity_fte outside 0.00 to 1.00, in either direction. REFUSES - the only rule added this year that does.", "PSN-001: capacity 1.50 FTE is outside 0.00 to 1.00. capacity_fte is how much of ONE PERSON there is, so 1.00 is full-time and 0.50 is half a week - there is no such thing as 1.50 of a person. A figure above 1.00 is usually hours typed into an FTE column: 1.50 hours a month is 0.01 FTE. Somebody who does the work of two people is TWO ASSIGNMENTS, or a person weight above 1.00 on one of them - not a capacity above 1.00."],
    ["V-34", "Warning", "A project-month where what the project NEEDS - standard FTE x period weight x the part of the month it runs - is not what it is being GIVEN, in either direction. Raised from the calculation; one finding per project.", "Project PRJ-019 is not being given what its own standard says it needs: 2 month(s) SHORT of it by up to 5.00 FTE, and 1 month(s) OVER it by up to 3.00 FTE. Worst is 2026-09, which needs 10.00 and is getting 5.00. It is reported because it is otherwise invisible: the charts simply draw a different project."],
    ["V-45", "Error / Warning (R-84)", "A ProjectAccess row that grants nothing: no project or one not in the plan, no person or one not in the plan (error); the same grant twice, or a grant to somebody who is not a user yet (warning).", "Access to PRJ-999 for PSN-003: PRJ-999 is not a project in this plan, so it grants nothing."],
    ["V-44", "Error / Warning (R-84)", "A Person's user fields that could be read two ways: one sign-in on two people (case ignored), an app_role, user_status or all_projects that is none of the values there are (errors); a role or status with no user_id, a user_id with no role, all_projects on a non-Manager (warnings).", "PSN-008: user ID 'KIM.S' is also PSN-001's - one Windows sign-in can only be one person (case does not count: kim.s)."],
    ["V-43", "Error (R-84)", "Person.team_name is not on Lists.team_name - refused at the cell.", "PSN-002: team 'Data Mangement' is not on the team_name list - the teams are Clinical Operations, Data Management, ... Choose one of them, or add the team to the list on General assumptions first."],
    ["V-42", "Error / Warning (R-79)", "A PersonPeriodWeightAll row that cannot apply: no person or one not in the plan, a date missing, neither multiply_by nor set_to, or a figure below 0 (error - left out of the calculation); both figures given (warning - set_to is used).", "PSN-009: the override for all assignments 2028-01-01..2028-02-29 says neither what to multiply each weight by (multiply_by) nor what to set it to (set_to), so it changes nothing. Fill in one of the two."],
    ["V-33", "Warning", "A manual ASSIGNMENT figure that the project's own manual figure overrode. REQ-CAL-18 makes the project month the mother figure, so the stated figure for the person is not what they are given.", "Assignment ASG-001 states a monthly figure that its PROJECT'S own manual figure overrode in 1 month(s) - 2025-03: stated 99.00, applied 9.97. Either change the project's figure to one that leaves room for this person's, or take this assignment off manual and let it take its share."],
]
r = table(ws, r, ["ID", "Severity", "Trigger", "Message shown to the user"],
          rules, [8, 15, 56, 76], wrap_cols=(3, 4))
r = note(ws, r, "Messages name the row and the offending value, and where there is an obvious fix they suggest it. "
                "A validation report that says only 'invalid data' forces the user to hunt, which is how findings "
                "get ignored.")

r = section(ws, r, "The findings report")
rep = [
    ["Grouped by severity, then by sheet.", "Fatals first - if any exist, nothing else matters yet."],
    ["Each finding shows sheet, row number, rule ID and message.", "The row number is the Excel row, so the user can go straight to it."],
    ["A one-line summary banner persists until dismissed.", "e.g. '3 errors, 11 warnings - 2 rows were not loaded'."],
    ["Exportable to .xlsx.", "So a data maintainer can work through it away from the application."],
]
r = table(ws, r, ["Behaviour", "Reason"], rep, [62, 70], wrap_cols=(1, 2))

# ---- 05 Calculation -------------------------------------------------------
ws, r = sheet(wb, "05_Calculation", "Calculation",
              "Pure functions: no DOM, no file access (plan sheet 07, layer 5). "
              "tools/verify_source_workbook.py is the reference implementation.")

r = section(ws, r, "Period derivation - clinical trial, either type   [REQ-CAL-09, REQ-CAL-12, REQ-CAL-13]")
r = code(ws, r, [
    "  protocol = milestone 'Protocol (v1)'          cta  = milestone 'CTA submission'",
    "  siv      = 'First SIV' else 'FPI'             idbl = 'interim DB lock'",
    "  fdbl     = 'final DB lock' else idbl          insp = all 'Inspection' dates",
    "",
    "  if cta is null or fdbl is null:  raise V-16 and derive nothing",
    "",
    "  su_start = max( protocol + 1 day  if protocol else  cta - 1 month , project.start )",
    "  su_end   = siv  if siv and siv >= su_start  else  su_start + 4 months - 1 day",
    "",
    "  later    = [ d in insp where d > fdbl ]            # V-21: earlier ones stay markers",
    "  p7_start = min(later) if later else null",
    "  p7_end   = max( max(later), project.end ) if later else null",
    "",
    "  cof_start = fdbl - 3 months",
    "  cof_end   = p7_start - 1 day  if p7_start  else  max( fdbl, project.end )",
    "",
    "  segments = []",
    "  if su_start > project.start:  segments += ('Before-Start-up', project.start, su_start - 1 day)",
    "  segments += ('Start-up', su_start, su_end)",
    "  if idbl and idbl < fdbl:                            # R-11: the split case",
    "      coi_start = idbl - 3 months",
    "      segments += ('Conduct (interim)',    su_end + 1 day,  coi_start - 1 day)",
    "      segments += ('Close-out (interim)',  coi_start,       idbl)",
    "      cof_start = max( cof_start, idbl + 1 day )",
    "      segments += ('Conduct (final)',      idbl + 1 day,    cof_start - 1 day)",
    "  else:                                               # no interim lock to be interim to",
    "      segments += ('Conduct (final)',      su_end + 1 day,  cof_start - 1 day)",
    "  segments += ('Close-out (final)', cof_start, cof_end)",
    "  if p7_start:  segments += ('After Close-out (final)', p7_start, p7_end)",
    "",
    "  drop every segment whose end < start          # REQ-CAL-12, decision C-11",
    "  number the survivors 1..n as period_seq",
])
r = note(ws, r, "'Conduct (interim)' is emitted ONLY in the split branch, so the name is never a lie: it exists "
                "only where there is an interim DB lock to be interim to. Every other conduct stretch - "
                "including the single one of a project that never has an interim lock - is 'Conduct (final)'. "
                "That is what makes period_name unique within a project and gives ProjectPeriod its natural "
                "key (R-11).")
r += 1
r = note(ws, r, "A project may legitimately end up with 'Conduct (interim)' and no 'Conduct (final)': where the "
                "two locks are less than three months apart, the final stretch is squeezed to nothing and "
                "dropped by the rule above. The names describe position, not a required pair.")
r = note(ws, r, "'month' arithmetic clamps to the end of a short month: 31 Mar minus 1 month is 28 Feb (29 in a leap "
                "year). Test that explicitly - it is the classic off-by-one in this kind of code.")
r += 1
r = note(ws, r, "For 'Others' the derivation does not run at all: periods are read from ProjectPeriod as entered (Q-25, Q-28).")
r += 1

r = section(ws, r, "Monthly load   [REQ-CAL-02, REQ-CAL-05, REQ-CAL-08, REQ-CAL-14]")
r = code(ws, r, [
    "  load(assignment, month) = project_period_weight( project, month )",
    "",
    "                            role_factor( project.type, project.phase, project.scope,",
    "                                         period_name( project, month ), assignment.role )",
    "                          x -------------------------------------------------------------",
    "                            sharers( project, assignment.role, month )",
    "",
    "                          x person_weight( assignment, month )",
    "                          x coverage( assignment, month )",
    "",
    "  project_period_weight : weight of the period containing the FIRST DAY of the month  (decision C-08)",
    "                          no period covers it -> 1.00, and raise V-12",
    "  role_factor           : selected by the SAME period as the weight above, so the two always",
    "                          agree about which period the month is in  (R-10)",
    "                          project.phase is NULL for 'Others'; the lookup matches null to null",
    "                          project.scope falls back to the empty-scope row  (R-12)",
    "                          no row matches -> 1.00, and raise V-23",
    "  sharers               : how many DISTINCT PEOPLE hold that role on that project in that",
    "                          month, counting anyone whose assignment touches it  (R-13)",
    "                          never 0; when nobody else holds the role it is 1",
    "                          config.split_shared_role_fte = 0 -> always 1, the old arithmetic",
    "  person_weight         : PersonPeriodWeight.weight_override if a window covers the",
    "                          first day of the month, else assignment.person_weight",
    "  coverage              : calendar days of the month inside the ASSIGNMENT WINDOW,",
    "                          divided by the days in that month",
    "",
    "  THE ASSIGNMENT WINDOW  [REQ-CAL-15]",
    "      start = assignment.assign_start_date  or  project.start_date",
    "      end   = assignment.assign_end_date    or  project.end_date",
    "",
    "  Both dates are OPTIONAL. Most people are on a project for the whole of it, and asking",
    "  for two dates that repeat the project's means copying the same pair onto every row and",
    "  keeping them in step when the project moves. Fill them in for a PARTIAL involvement.",
    "",
    "  The end date always behaved this way. The start did not, and a blank one made the",
    "  assignment contribute NOTHING - the row on screen, the person apparently unassigned,",
    "  and no finding to say why. That was a defect rather than a rule.",
    "",
    "  ONE FUNCTION, used by the calculation AND by the sharing pre-pass above. The months a",
    "  person is counted IN must not differ from the months they are counted AMONG; two",
    "  copies of this rule would eventually disagree, and the symptom would be a shared role",
    "  that does not add up to one.",
    "",
    "  result is FTE.  hours = FTE x config.fte_hours_per_month",
    "",
    "  WHEN NOBODY HOLDS A ROLE  [REQ-CAL-16]",
    "  role_factor answers 'what does this ROLE cost the project'. If nobody is holding it,",
    "  that cost does not disappear - the work is done by whoever is there. So the factor is",
    "  added to the role named in RoleFactor.absorbed_by, and the project stops looking",
    "  cheaper than it is simply because a post was never filled.",
    "",
    "      effective(role) = factor(role)",
    "                      + SUM factor(x) for every x with absorbed_by = role",
    "                                     that NOBODY holds in this month",
    "",
    "  PER MONTH, so cover ends by itself the month somebody arrives.",
    "  ONE HOP: if the absorbing role is unstaffed too, the work is not passed further along.",
    "  There is nobody to pass it to, and a chain would pile three absent roles onto whoever",
    "  happened to be left. V-29 reports that case rather than inventing an answer.",
    "  THE MAPPING IS DATA. Which role covers for which is a judgment about how a team works,",
    "  and REQ-CAL-06 has said since the first plan that factors live in the workbook.",
    "",
  "  WHY THE FACTOR IS DIVIDED  [REQ-CAL-14]",
    "  role_factor answers 'what does this ROLE cost the project in this period', not 'what",
    "  does each person holding it cost'. Charge every holder the whole factor and a trial run",
    "  by two data managers costs twice a trial run by one - the same work, priced by how many",
    "  people happen to be named against it. The property to preserve is that the PROJECT'S",
    "  total does not move when the same work is shared out differently, and dividing by the",
    "  headcount is what preserves it.",
    "",
    "  COUNTED PER MONTH, not once per assignment. When one of two sharers leaves in June, the",
    "  other must be back to a full share in July - by itself, with nobody editing anything.",
    "  A per-assignment divisor would halve them for the whole project.",
    "",
    "  COUNTED BY PEOPLE, not by rows. Two rows for one person on the same project and role are",
    "  one person doing one job, and must not halve their own load.",
    "",
    "  PERSON WEIGHT APPLIES AFTERWARDS, to the share. Two people at 1.00 and 0.50 on a factor",
    "  of 2.00 carry 1.00 and 0.50, not 1.33 and 0.67: the division is by headcount, which is",
    "  what was asked for, and a person's own weight then says how much of their share they",
    "  actually give it.",
])

r = section(ws, r, "The two weight tables now overlap   [R-10, R-12]")
r = lines(ws, r, [
    "PeriodFTEStandard is keyed on (project_type, clinical_phase, work_scope_type, period_name).",
    "RoleFactor adds role_name to the same key.",
    "The calculation multiplies them, so the pair is mathematically collapsible into one table.",
    "",
    "THE LOOKUP, IN BOTH TABLES, IS TWO STEPS AND NOT ONE:",
    "",
    "    1. the row for this project's own work_scope_type   ->   use it",
    "    2. otherwise the row whose work_scope_type is EMPTY  ->   use that; it means any scope",
    "    3. otherwise nothing                                ->   V-19 or V-23 says so",
    "",
    "An empty scope is not a missing value. It is a row that deliberately declines to distinguish,",
    "and it is what keeps the two tables a size a person can fill by hand. Any program reading these",
    "sheets must do the same, or it will report a missing weight where the application finds one.",
])
r = table(ws, r, ["Table", "Answers", "Change it when"],
          [["PeriodFTEStandard", "How busy is the PROJECT in this period?",
            "The shape of a project changes - e.g. Phase 3 close-out is heavier than assumed. One edit covers every role."],
           ["RoleFactor", "How much of that falls on THIS role?",
            "The split between roles changes - e.g. the analyst starts earlier than assumed. Five edits, one per role."]],
          [26, 52, 76], wrap_cols=(2, 3))
r = note(ws, r, "The separation is a maintenance convention, not something the arithmetic enforces. Raising a "
                "project's Conduct load by editing all five RoleFactor rows produces the right answer today "
                "and double-counts the next time PeriodFTEStandard moves. The application cannot detect "
                "this - both tables are legitimate inputs - so it belongs in the workbook README and in "
                "whatever process maintains the file.")
r += 1
r = note(ws, r, "If the distinction ever stops being maintained in practice, the honest fix is to collapse the "
                "two into one table keyed on all four columns, not to keep a separation that exists only on "
                "paper. That would be a schema change, so it is flagged here rather than done.")
r += 1

r = section(ws, r, "Stated figures, and the decimal rule   [REQ-CAL-18, REQ-CAL-19, REQ-CAL-20]")
r = lines(ws, r, [
    "A project's month is its own demand, and the people on it divide that month between them (R-32):",
])
r = code(ws, r, [
    "  demand(project, month) = standard_fte( project, month ) x period_weight x month_run",
    "  claim(assignment, month) = ( role_factor / sharers ) x person_weight x coverage",
    "  fte(assignment, month)   = demand x claim / SUM( claims on that project-month )",
])
r = lines(ws, r, [
    "TWO LEVELS OF STATED FIGURE, APPLIED IN THIS ORDER (REQ-CAL-18):",
    "",
    "    1. an ASSIGNMENT figure REPLACES that person's share for that month;",
    "    2. a PROJECT figure is the WHOLE month, and every line on that project-month - including",
    "       any line stated at level 1 - is SCALED so the people still add up to it.",
    "",
    "The project figure is therefore the mother figure and wins. That is not a tie-break invented",
    "for the edge case: a project total that did not equal the sum of its own people would put the",
    "two utilisation charts in disagreement and cost the results export its one guarantee.",
    "",
    "WHICH MEANS A PERSON CAN TYPE ONE NUMBER AND BE GIVEN ANOTHER. Sheet MonthlyEstimate holds",
    "99.00 against an assignment; the project's own month is 10.00; the person is given 9.97. Both",
    "figures were deliberately typed and which of them is wrong is not the application's judgement,",
    "so this is REPORTED and never refused. calculate() keeps three fields on any line it overrode:",
])
r = table(ws, r, ["Field on the line", "Meaning"],
          [["stated_assignment_fte", "what MonthlyEstimate says for this assignment-month, before the project scaled it"],
           ["overridden_by_project", "true where the applied figure differs from the stated one by 0.01 or more"],
           ["manual_project_total", "the project's own stated month - the figure that did the overriding"]],
          [26, 92], wrap_cols=(2,))
r = note(ws, r, "From those three, and nothing else: V-33 in the findings, the stated-against-applied table in "
                "the Monthly estimation panel, and the soft stop the editor raises at the cell. One source, so "
                "the sheet, the screen and the report cannot name different numbers.")
r += 1
r = section(ws, r, "Demand against applied, and the pair that cannot differ   [REQ-DSH-15, V-34]")
r = lines(ws, r, [
    "A PROJECT'S MONTH IS ALWAYS THE SUM OF ITS PEOPLE. projMonth is accumulated FROM the lines, so it",
    "is that sum by construction and REQ-OUT-06 rests on it. Checking it would be checking that addition",
    "works, and no rule does.",
    "",
    "THE PAIR THAT DOES COME APART is what the project NEEDS against what it is BEING GIVEN:",
])
r = code(ws, r, [
    "  demand  = standard_fte x period weight x month_run          # what its kind takes",
    "  applied = SUM( fte of every line on that project-month )     # what it is getting",
    "  gap     = applied - demand        # in integer hundredths, so rounding is never a finding",
    "",
    "  gap < 0  ->  SHORT of the standard: asked to run on less than its kind takes",
    "  gap > 0  ->  OVER it: deliberately staffed heavier",
])
r = lines(ws, r, [
    "AN AUTOMATIC MONTH HAS THEM EQUAL, always: shareOut hands out exactly the demand's hundredths and",
    "the shares add to one (REQ-CAL-19). So a file nobody has edited raises nothing, which is what keeps",
    "the rule worth reading. A figure stated by hand at either level REPLACES the standard rather than",
    "adjusting it, and the two part company - after which the application simply drew a different",
    "project. A study needing 10.00 and staffed at 5.00 looked exactly like a study that only ever",
    "needed 5.00, and that is what V-34 exists to say.",
    "",
    "COUNTED APART, NEVER NETTED. Five short in September and five over in October sum to zero and are",
    "not a plan in balance. The two directions are counted, coloured and worded separately everywhere,",
    "and no net figure is shown anywhere.",
    "",
    "calculate() returns projDemand (project|month -> demand) and projGap (project|month -> {demand,",
    "applied, gap, dir}), both built from the lines like every other map here.",
])
r += 1

r = lines(ws, r, [
    "WHAT calculate() HANDS BACK FOR THE SCREENS TO READ (REQ-DSH-14). A table that shows a figure has",
    "to be able to say what decided its size, and every such answer comes from the calculation's own",
    "workings rather than from a second lookup - otherwise a screen can name one period while the",
    "figure beside it came from another:",
])
r = table(ws, r, ["Returned by calculate()", "Answers"],
          [["lines[].standard_fte, .period_name, .period_weight, .sharers",
            "the terms behind one person-month, as the arithmetic used them"],
           ["projPeriod: project|month -> {name, weight}",
            "the period of every month that produced a figure"],
           ["periodAt(project_id, year, month0)",
            "the period of a month that produced NONE - a manual project month with nobody assigned "
            "to it (V-32) has a stated figure and no line to read a period off. The same function the "
            "calculation itself used, so the two answers cannot drift apart."]],
          [46, 72], wrap_cols=(2,))
r = lines(ws, r, [
    "THE SHAPE THE DERIVATION MUST TAKE, which is a correctness requirement and not a layout choice:",
    "",
    "  project month   Start-up (standard 4.00) x period weight (1.00) x month run (1.00) = 4.00",
    "",
    "  person month    ...the same line, then, separately:",
    "                  role factor (0.60) / sharers (1) x person weight (1.00, no override)",
    "                                                   x coverage (1.00) = 60.0% of it -> 2.40",
    "",
    "TWO HALVES, NOT ONE PRODUCT. Since R-32 a person's figure is the project's month TIMES a share,",
    "and the share is their claim over the sum of the claims. The terms above multiply to 0.60 and the",
    "figure is 2.40. Written as a single product the cell would assert an arithmetic this program does",
    "not perform, and would be wrong by whatever the other claims on that project-month came to. So",
    "the demand closes with '=', and the person's terms close with a PERCENTAGE of it.",
    "",
    "AN OVERRIDE IS ONE TERM WITH TWO SOURCES. PersonPeriodWeight REPLACES person_weight for the",
    "months it covers - it does not multiply it (REQ-PSN-05) - so the two are never shown as two",
    "factors, however naturally that reads. The cell names both and says which was used:",
    "'weight override (0.50, replacing person weight 1.00)'.",
    "",
    "A FALLBACK SAYS IT IS ONE, and names its rule: V-19 where no PeriodFTEStandard row matched,",
    "V-23 where no RoleFactor row did, V-12 where no period covers the month. A bare 1.00 cannot be",
    "told from a standard that really is 1.00, which is why those rules exist at all. Absorbed cover",
    "is named with the roles it came from (REQ-CAL-16).",
])
r += 1
r = note(ws, r, "These feed READ-ONLY lookup columns. None of them is a column of the sheet it is shown "
                "beside, and none is written on save: a standard copied onto a ProjectPeriod row would "
                "survive the standards being edited afterwards, which is the failure the lookup exists to "
                "prevent. A missing standard is shown as missing, naming V-19, rather than as the 1.00 the "
                "calculation degrades to - printing the fallback as a standard would hide what V-19 reports.")
r += 1
r = lines(ws, r, [
    "THE DECIMAL RULE (REQ-CAL-20). Every FTE figure the application produces IS a whole number of",
    "hundredths - not a longer figure displayed to two places. The rounding happens ONCE, where a",
    "person-month is decided (shareOut for a calculated month, applyManual for a stated one).",
    "",
    "Rounding each share on its own would not do: three shares of 4.27 rounded separately come to",
    "4.26 or 4.28, so the detail rows would stop summing to the month (REQ-OUT-06) and the shares",
    "would stop adding to one (REQ-CAL-19). Measured on the 62-project fixture, that missed on 644",
    "of 1,629 project-months. So THE MONTH IS ROUNDED FIRST AND ITS HUNDREDTHS ARE HANDED OUT:",
])
r = code(ws, r, [
    "  total_cents = round( demand x 100 )",
    "  exact[i]    = weight[i] / SUM(weights) x total_cents",
    "  out[i]      = floor( exact[i] )",
    "  left        = total_cents - SUM(out)",
    "  give the remaining hundredths, one each, to the lines with the largest exact[i] - out[i];",
    "  where two remainders are EQUAL, to the line whose assignment_id sorts first.",
])
r = lines(ws, r, [
    "THE TIE-BREAK IS PART OF THE RULE, not an implementation detail. It is a total order that does",
    "not depend on array order or on the order rows were read from a sheet; without it two of the",
    "four independent implementations could differ by 0.01 and both be right.",
    "",
    "A detail row therefore sits up to 0.01 - a full hundredth, since largest remainder gives a line",
    "either its floor or its floor plus one - from the exact product of its own terms; measured worst",
    "0.0070 on the fixture. The rows of a project-month nonetheless add to that month exactly, with",
    "nothing left over. The results export says both things in its own words.",
    "",
    "Hundredths are counted as INTEGERS throughout, so the arithmetic cannot introduce the error it",
    "exists to remove.",
])
r += 1

r = section(ws, r, "Aggregation   [REQ-CAL-03, REQ-CAL-04, REQ-CAL-07]")
agg = [
    ["project_month[p][m]", "sum of load over assignments on project p", "Overall tab, table A and the stacked graph"],
    ["person_month[s][m]", "sum of load over all assignments held by person s", "Overall tab, table B and the person graph"],
    ["cell[s][p][m]", "the individual load", "Drill-down under a person or project row"],
    ["headcount[p][m]", "count of assignments with load > 0", "Compared with planned_member_count"],
    ["over[s][m]", "true where person_month > config.over_allocation_fte - the same figure for everyone", "Red cell, counted in the summary tiles"],
    ["under_runs[s]", "maximal runs of >= min_months consecutive months where 0 < person_month < config.under_allocation_fte", "Amber across the run, counted once per run"],
]
r = table(ws, r, ["Output", "Definition", "Where it surfaces"], agg, [24, 76, 40], wrap_cols=(2, 3))

r = section(ws, r, "Thresholds   [settled at S2-01 and S2-05]")
r = lines(ws, r, [
    "Both thresholds are ABSOLUTE. They are not scaled by capacity_fte.",
])
r = code(ws, r, [
    "  over  when  person_month > config.over_allocation_fte    (1.50)",
    "  under when  person_month < config.under_allocation_fte   (0.60)",
])
r = lines(ws, r, [
    "The v0.3 draft proposed scaling both by capacity, because a part-timer at 0.60 could never reach an",
    "absolute 0.80 floor and so was flagged permanently. The review kept the thresholds absolute but moved",
    "the floor to 0.60, which resolves the same defect a different way - every capacity in the data can now",
    "clear it:",
])
r = table(ws, r, ["capacity_fte", "utilisation needed to clear the 0.60 floor"],
          [["1.00", "60%"], ["0.80", "75%"], ["0.60", "100%"]], [16, 46])
r = note(ws, r, "The risk returns only for a capacity BELOW the floor, which V-22 warns about on import. "
                "Nothing else in the calculation depends on capacity_fte, so it is now used for display "
                "and for that one check rather than in the arithmetic.")
r += 1

r = section(ws, r, "Under-allocation runs")
r = code(ws, r, [
    "  walk the person's months in order across the horizon",
    "  a month counts toward a run when  0 < person_month < under_threshold",
    "  a month at exactly 0 BREAKS the run          # no assignments at all is not under-allocation",
    "  a run of >= config.under_allocation_min_months is reported once, at its first month,",
    "      carrying its length",
])
r = note(ws, r, "Reporting the run once rather than flagging each month is what makes the signal readable: three "
                "separate amber cells look like three problems.")
r += 1

r = section(ws, r, "Acceptance test")
ex = [
    ["Assignment", "PSN-001 on PRJ-001 (Clinical Trial), role 'Lead data manager'", ""],
    ["person_weight", "0.40", ""],
    ["Window", "2026-03-10 to 2026-12-31", "Joins part-way through March"],
    ["Periods", "Start-up to 2026-06-30 at weight 1.50; Conduct (final) from 2026-07-01 at 1.00", "From the trial's clinical phase"],
    ["role_factor", "1.20", "Illustrative; the real value is data"],
    ["March 2026", "1.50 x 1.20 x 0.40 x (22/31) = 0.511 FTE", "81.8 hours"],
    ["April 2026", "1.50 x 1.20 x 0.40 x 1.0000 = 0.720 FTE", "115.2 hours"],
    ["July 2026", "1.00 x 1.20 x 0.40 x 1.0000 = 0.480 FTE", "76.8 hours"],
]
r = table(ws, r, ["Element", "Value", "Note"], ex, [22, 62, 44], wrap_cols=(2, 3))
r = note(ws, r, "Plus the whole dummy dataset: running tools/verify_source_workbook.py against "
                "PRAP_SourceData_Dummy_v1.27.xlsx must give no errors and no warnings, across 62 projects, "
                "20 people, 277 assignments and 308 periods spanning 74 months. Every period set must be "
                "contiguous, all 50 trials must carry 'Conduct (final)', 30 must also carry "
                "'Conduct (interim)', and 12 must carry the final inspection period. No project may carry "
                "a repeated period name. Those figures are the regression baseline for Step 4.")

# ---- 06 UI ----------------------------------------------------------------
ws, r = sheet(wb, "06_UI_Spec", "User interface",
              "Behaviour and content. Layout and typography are fixed at Step 3. Colour is fixed there too, "
              "with one exception now settled here: on the timeline, colour carries the period name, so it "
              "is meaning rather than styling.")

r = section(ws, r, "Global")
glob = [
    ["Header", "Application name, application version, expected schema version, loaded file name, and the load time WITH ITS TIME ZONE - offset and abbreviation both, e.g. '2026-08-01 09:14 (GMT+9, KST)'. A bare timestamp is ambiguous to a reader in another country.", "REQ-VC-02, REQ-IMP-05"],
    ["Tab bar", "Overall | Source data (project) | Source data (person) | General assumptions. Tab state survives a re-import.", "REQ-DSH-01..04, REQ-DSH-11"],
    ["Findings banner", "Appears when the last load or edit produced findings; opens the full report on click.", "REQ-IMP-02"],
    ["Unsaved-edit counter", "Always visible once any edit exists, and states the validation standing of those edits - 'n unsaved edits, all n pass validation'. Warns before unload or a new import. An edit that fails a rule is rejected at entry and never enters the buffer, so everything counted here is exportable.", "REQ-IMP-08, REQ-IMP-09"],
    ["Empty state", "With nothing loaded, every tab shows the same load panel plus a template download link.", "REQ-IMP-03"],
    ["Frozen columns", "A source-data table may freeze a LEADING run of columns at its left edge so that a row's identity stays on screen while the rest of the table scrolls sideways: on Project, the row handle, project_id and project_name. Which columns is declared per SHEET, not per place the table is drawn. The frozen cells are ordinary editable cells, are opaque in every row state - striped, hovered, selected, edited - and overlap their neighbours by one pixel, which is what leaves no seam for the row passing underneath to show through.", "REQ-DSH-19, REQ-DSH-13"],
    ["Full screen", "Every panel holding a bounded scroll region carries a control in its head that gives that panel the whole window: same table, every column, at the height of the screen rather than the cap REQ-DSH-13 applies. The panel is NOT moved - it is drawn against the viewport where it stands - so editing, validation, the type-ahead, the column filters and the pop-ups behave exactly as they do on the page. The sticky band (unsaved-edit counter, Save, tab bar) is lifted above it and stays reachable; the filter bar is covered. A shell with its own window bars - the desktop and Python editions - keeps those in front as well, with the section starting below them; the room they take is MEASURED from elements the shell marks as its own top chrome, so this layer names no shell. Escape closes it, as does changing tab or loading a plan. A panel with no bounded region offers no control.", "REQ-DSH-18, REQ-DSH-13"],
]
r = table(ws, r, ["Component", "Behaviour", "REQ-ID"], glob, [24, 90, 20], wrap_cols=(2,))

r = section(ws, r, "Tab 1 - Overall")
ov = [
    ["Horizon control", "From/to month. Defaults to 24 months from the current month. One control expands it to span every project's dates.", "REQ-CAL-01, REQ-DSH-07"],
    ["Filters", "project type (NewDrug CT / Biosimilar CT / Others), CLINICAL PHASE, project, person, role, department. Multi-select, combined with AND. GLOBAL: one setting drives every tab, not just the Overall tab. Clinical phase sits immediately right of project type, so the two type-ish controls read as a pair.", "REQ-DSH-05"],
    ["Unit toggle", "FTE or hours, seeded from config.capacity_unit. NOT in the filter bar: it changes how every figure is written, not which figures are shown, so it is a setting and lives on the assumptions tab.", "REQ-CAL-08, REQ-DSH-11"],
    ["Table A - by project", "Rows projects, columns months, cells FTE. Row and column totals. A project row expands to its people. A MONTH INSIDE THE PROJECT'S RUN WITH NOBODY ON IT carries what the standard asks for rather than a dot (REQ-DSH-17), drawn as demand and not as resource - no filled scale, an outline and a hatch, italic, and a hollow ring glyph (D-04) - and never added to any total. Filled ONLY where the calculation produced no figure at all, so no existing figure moves.", "REQ-DSH-01, REQ-DSH-17"],
    ["Table B - by person", "Rows people, columns months, cells FTE summed across projects. Over-allocated cells red, under-allocation runs amber. A person row expands to their projects.", "REQ-DSH-01, REQ-DSH-08"],
    ["In view (R-82)", "THE HORIZON AND THE FILTERS APPLY TO EVERY FIGURE ON THE TAB, by the rule of the person tab (R-81) stated about WORK - one person on one project in one role: KEPT when its project passes the project filters (type, phase, work scope, status, project), its role the role filter and its person the person and department filters. The tiles, the trend, Graph 1, Graph 2, Table A and Table B are the kept work over the horizon - the calculation's own cells added up, never recalculated - so Table A and Table B still reconcile under any filter (narrow to one department and each project's row is that department's work on it); with no filter set they are the calculation's maps. A row folded open lists the kept people and roles. Graph 3 and its print are drawn over the horizon's months, a project running wholly outside it left off and counted. NOT NARROWED: Standard vs staffed, Off their standard and the not-staffed demand of Table A (REQ-DSH-15, REQ-DSH-17) are the whole project's. The export writes the kept lines.", "REQ-DSH-43"],
    ["Graph 1", "Stacked bar: total monthly demand, ONE BAND PER PROJECT, ordered by total resource with the largest on the baseline. 'Others' projects are grey; trials take the extended colour set. NO LEGEND - a list of 62 entries cannot be matched against the chart. Identity comes from the hover pop-up, which carries project name and type, that month's FTE and its hour equivalent, its share of the month, the headcount, every person on the project that month with their role, and - under a rule - THE MONTH'S TOTAL ACROSS EVERY PROJECT IN VIEW. The total is what a band on its own cannot give: 4.02 FTE means nothing until you know whether the month came to five or to fifty. It is the same figure Graph 2 states for that month, summed along the other axis, so the two pop-ups are held to agreeing in words as well as in pixels.", "REQ-DSH-02"],
    ["Graph 2", "Monthly FTE per person, with reference lines at the two thresholds - one pair of lines, since both are absolute. Above the bar budget it shows a ranked subset with the rest rolled into one 'others' band, and says which it is showing.", "REQ-DSH-02, REQ-DSH-08, REQ-DSH-09"],
    ["Graph 3", "Timeline per project - the FIRST panel on the tab, above the summary tiles. Each row carries the project name with its start, end and length beneath. Bands are coloured BY PERIOD NAME (see the colour rule below), with the period weight as a lightness step inside each hue. Milestones are inverted triangles in a lane above the bands; 'Inspection' takes the same marker as every other milestone. A milestone carrying milestone_highlight is drawn in that colour and takes the larger marker (schema 13, REQ-PRJ-14) - a colour chosen by hand beats the DB-lock red the chart applies by itself, and the legend lists only the colours in use, labelled with the words the file gives them. The hover pop-up gives the period, its dates, its weight and the FTE per month the project draws across it.", "REQ-DSH-02, REQ-PRJ-05, REQ-DSH-10"],
    ["Summary tiles", "Active projects; people assigned; total FTE in the horizon; over-allocated person-months; under-allocation runs; and project-months OFF THEIR STANDARD, split short/over and never netted. The last one is clickable and scrolls to the section below; it is counted by the same function that draws that section, so the two cannot disagree.", "REQ-DSH-08, REQ-DSH-15"],
    ["Standard vs staffed", "OPENED FROM RESOURCE BY PROJECT's own head (R-52), not a section of its own: every month it lists is a cell in that table. THE CONTROL STATES THE FINDING - how many project-months are off their standard and in which direction, with the same arrows and ground the cells use - rather than naming the screen behind it, because the reason for putting this list on the page at all was that a silent fault must not sit behind a click; it is drawn even when there is nothing to report, since a control that comes and goes is one nobody learns the position of. THE LIST CAN BE NARROWED by direction, by project (offering only the projects that have a gap) and by a smallest gap worth looking at; the narrowing reaches the list and nothing else, the heading states n of m whenever anything is set, and a list emptied by its own filter says that rather than that there is nothing to report. Cleared on load. The list itself: every project-month where what the project needs is not what it is getting, IN ORDER OF PROJECT ID THEN MONTH, both ascending (numbers inside an ID compare as numbers, so PRJ-2 precedes PRJ-10), with the project, the month, needs, staffed, the gap, its direction and the manager review (R-62). Every month is drawn - GAP_SHOW, 500, is a safety cap a real plan does not reach - because a cap on a list in project order would cut whole projects off the end. Deliberately NOT a tab - a tab is the surface you visit only once you already suspect a problem, which is the wrong property for something whose whole danger is that it is silent, and the findings report is already the list of everything wrong. Clicking any row opens that month in a dialog: the demand term by term, everyone on it with their applied figures, and EVERY Stated figure editable in place. A month that already has a MonthlyEstimate row is an ordinary contenteditable cell over it, so the editing path of sheet 07 handles it unchanged. A month with NO row has nothing to write through, so its cell CREATES one - and where the assignment is still automatic it asks first, because a lone row against an automatic assignment is read by nothing and setting estimation_type without seeding the other months counts each of them as 0.00 (REQ-CAL-18); the switch, the seeding and the typed figure are then applied together or not at all. Already manual with no row for that month is the V-31 case and is not asked. A cell with no data-sheet is skipped by the generic handler, which is what lets a creating cell carry its own. A row whose Applied is not its Stated carries the V-33 mark. The dialog redraws after an edit; one still showing the gap just closed would read as an edit that did nothing. Empty when there is nothing to report, and it says why rather than disappearing.", "REQ-DSH-15"],
    ["Reset filters", "Clears every filter and restores the default 24-month horizon in one action.", "REQ-DSH-05"],
    ["Scroll regions", "Every chart and table sits in its own scroll region - horizontal for wide content, and a bounded height with vertical scroll for tall content. Wide or long content scrolls INSIDE its panel; the page body never scrolls sideways, and a long sub-table never pushes the panels below it down the page. A scrolled table keeps its header row visible.", "REQ-NFR-02"],
    ["Row expansion - project", "Clicking a project name reveals one row per person and role on it, each with its own monthly figures. Clicking again collapses.", "REQ-DSH-01"],
    ["Row expansion - person", "Clicking a person name reveals one row per project and role they hold, ordered NewDrug CT, Biosimilar CT, Others, then earliest project first.", "REQ-DSH-01"],
    ["Type and phase pills", "Project type and clinical phase shown as labelled pills. The text carries the meaning; the colour only speeds recognition.", "REQ-PRJ-01, REQ-PRJ-09"],
    ["Repeated period labels", "Retained as a guard only. Since R-11 no period name repeats in a project, so the numbering never fires and a name alone identifies a period on screen. V-18 rejects a repeat on import; this keeps the renderer honest if one ever reaches it another way.", "REQ-DSH-10"],
    ["Row virtualisation", "NOT BUILT, AND NOT REQUIRED at the volume REQ-NFR-03 names since R-47: both tables render EVERY row, and at 252 rows x 60 months that is 810 ms to draw against a 1,000 ms budget. The property that would have mattered either way holds and is required: sorting, filtering and totals run over the WHOLE MODEL, never over the rendered slice - so adding virtualisation later changes what is drawn and nothing that is computed. If a volume past about 400 people is ever asked for, the build is the visible window plus a small overscan with row height fixed so the scrollbar stays truthful.", "REQ-DSH-09, REQ-NFR-03"],
]
r = table(ws, r, ["Component", "Behaviour", "REQ-ID"], ov, [24, 90, 20], wrap_cols=(2,))
r = note(ws, r, "UNALLOCATED DEMAND IS NOT PART OF EITHER TOTAL (REQ-DSH-17). It belongs to no person, so counting it in Table A would break the reconciliation below and would also assert that somebody is doing the work. It is totalled on a line of its own.")
r = note(ws, r, "Both tables are the same numbers aggregated differently, so they must always reconcile: the grand "
                "total of table A equals that of table B. Worth asserting in code, not just hoping.")

r = section(ws, r, "Timeline colour rule   [O-10, supersedes design decision D-06]")
r = lines(ws, r, [
    "Hue carries the PERIOD NAME. Weight carries a lightness step inside that hue, over a deliberately",
    "narrow range so it never competes with the hue for the reader's attention.",
])
colour = [
    ["Before-Start-up", "grey, light", "Not started. The two greys bracket the active work."],
    ["Start-up", "red, shifted toward orange", "Requested as red. Shifted because red beside green is the pair red-green colour blindness collapses, and REQ-DSH-08's principle - never colour alone - applies here too."],
    ["Conduct (interim)", "green, light", "The stretch before an interim DB lock. Exists only where there is one."],
    ["Conduct (final)", "green, deep", "The stretch that runs to the final lock - one green family, two steps, because they are the same phase of work at different points."],
    ["Close-out (interim)", "orange, light", "Split from the final close-out: a trial with an interim DB lock shows both in one row, and a single shared orange read as one interrupted band."],
    ["Close-out (final)", "orange, deep", "As above."],
    ["After Close-out (final)", "grey, dark", "Both greys are chosen to stay legible on the dark surface as well as the light one."],
    ["Planning / Develop / Close", "grey / green / orange", "The 'Others' period set, mapped to the same semantics."],
]
r = table(ws, r, ["Period", "Hue", "Why"], colour, [26, 26, 82], wrap_cols=(3,))
r = lines(ws, r, [
    "Colour is never the only carrier. A band wide enough to hold its name shows it as text, the pop-up",
    "names the period outright, and a repeated name carries its number (REQ-DSH-10).",
])
r = note(ws, r, "This overturns D-06, which shaded bands by weight on the grounds that weight is what drives "
                "the simulation. The reviewer accepted D-06 and then asked for the opposite in O-10. O-10 is "
                "the more specific instruction, so it governs - and D-06's point is preserved by keeping "
                "weight as the lightness step and exact in the pop-up.")
r += 1

r = section(ws, r, "Rendering at the target volume   [S2-06, R-47, REQ-DSH-09, REQ-NFR-03]")
r = lines(ws, r, [
    "REQ-NFR-03 reads 100 projects and 150 people over a 60-month horizon, AMENDED AT R-47 from 100 projects",
    "and 1,000 people - a figure set at S2-06 and never measured. The figures below are measurements of the",
    "application at those volumes, not estimates of it: tools/build_stress_workbook.py builds a fixture at any",
    "--projects / --people, tools/measure_scale.py drives it and times four interactions against budgets fixed",
    "before any number was seen. Every number in this section is reproducible from those two commands.",
    "",
    "THE BINDING QUANTITY IS ROWS x MONTHS, AND ROWS IS PROJECTS PLUS PEOPLE. The Overall tab carries both",
    "tables, so 50 projects x 200 people and 100 x 150 are the SAME rendering problem - 252 rows - and measure",
    "within 10 ms of each other. A specification that reasoned about the people figure alone would be wrong by",
    "a factor of the project count.",
])
scale = [
    ["Overall pair", "At 100 x 150: 252 rows x 60 months = 15,372 cells across the two tables.",
     "Render every row. MEASURED 810 ms to switch to the tab, worst case 894, against a 1,000 ms budget - so row virtualisation would change no number a user feels and is NOT required (R-47)."],
    ["Overall pair, beyond", "At 400 people the same tab takes 1,044 ms; at 1,000 it is 3,058 ms, drawing 67,222 cells in 1,102 rows.",
     "The budget is first crossed at about 400 people. Virtualisation - visible window plus overscan, fixed row height so the scrollbar stays truthful - becomes a requirement only if a volume past that is asked for."],
    ["Person chart", "200 bars across a 1,200px panel is 6px each; 1,000 bars is 1.2px - narrower than the gap beside them.",
     "Aggregate, at EVERY volume. Show a ranked subset (default: the 20 most loaded) with the remainder as one named band. This is legibility, not speed, so no measurement retires it."],
    ["Project chart", "100 stacked bands per month, against 8 hues that can be told apart.",
     "Unchanged from decision D-11: identity comes from legend order, the hover pop-up and - since R-45 - clicking a legend entry to pick the series out. Band order is by total resource."],
    ["Calculation", "100 x 150 x 60 is bounded by assignments, order 1,000, so about 60,000 month-rows worst case; the fixture yields 13,512.",
     "Compute once per import or edit into arrays keyed by month index; never recompute inside a render. MEASURED: import 1,182 ms against a 5,000 ms budget at the named volume."],
    ["Editing and filtering", "One cell edit rebuilds the model and re-renders; a column filter panel is built over the whole column.",
     "MEASURED at the named volume: edit 60 ms against 1,000, filter 51 ms against 600. Both stay inside budget even at 1,000 people (98 ms and 49 ms), so neither is a scale question."],
]
r = table(ws, r, ["Component", "What the volume implies", "What the specification requires"],
          scale, [20, 54, 60], wrap_cols=(2, 3))
r = note(ws, r, "The figure in REQ-NFR-03 is an upper bound to design against, not the expected daily dataset - "
                "today's real use is about 50 projects and 100 people, which measures at 53% of the tightest "
                "budget. Nothing in the design may assume the small case: a table that is fast at 20 rows and "
                "unusable at 250 fails the requirement. What CHANGED at R-47 is the size of the bound, not that "
                "principle - and the bound moved because it was measured rather than asserted.")
r = note(ws, r, "Why the requirement was not simply set to the volume in use. 50 x 100 leaves no room to grow "
                "into, and 100 x 200 measures at 98% of the tab budget with a worst case of 1,225 ms - over. "
                "100 x 150 is the largest volume measured whose WORST case is still inside budget, which is a "
                "reason rather than a preference. Medians reproduce to a few per cent between runs; worst cases "
                "move much more, so choosing on the median alone would have been choosing on the kinder number.")

r = section(ws, r, "Tab 2 - Source data (project)")
t2 = [
    ["Project table", "All 23 Project columns, sortable and filterable, total_period_months recomputed. Editable.", "REQ-DSH-03, REQ-IMP-07"],
    ["Milestone sub-table", "Milestones of the selected project in date order. 'Inspection' may appear several times. milestone_highlight is offered from the Lists sheet and its cell carries a chip in the chosen colour, drawn as a pseudo-element so it is never part of what the cell contains.", "REQ-PRJ-05, REQ-PRJ-13, REQ-PRJ-14"],
    ["Period sub-table", "Derived periods with seq, dates and weight, in seq order. Names are unique within a project since R-11, so project_id + period_name identifies a row. Shows whether each date was derived or hand-set. A LOOKUP column beside the weight names the standard monthly FTE this period selects for a project of this type, phase and work scope, and multiplies the two - so the row carries the month's demand rather than one term of the expression for it. Missing, it reads 'none - V-19' rather than the 1.00 the calculation falls back to.", "REQ-PRJ-06, REQ-CAL-09, REQ-DSH-10, REQ-DSH-14"],
    ["Recompute periods", "Re-derives from current milestones, warning that hand-set dates will be replaced.", "decision C-10"],
    ["In view (R-82)", "THE SAME RULE AS THE OVERALL TAB, on the tab and on the project's card. The trend and the Utilisation graph are the project's kept work over the horizon - the reference lines stay the portfolio's and the project's whole, and a month the filters cut says in its pop-up what the whole month comes to. The project's timeline is drawn over the horizon (a project wholly outside it says so instead). Milestones dated inside the horizon (undated ones too), periods reaching into it and stated months inside it are listed, each table with a line counting the rest; the card's team is the assignments in view. A row being entered, changed or added in the session is never left out. The card's issues are the project's whole.", "REQ-DSH-43"],
    ["Utilisation graph", "The selected project's monthly resource across the horizon, as bars, with THREE reference lines: 2x and 0.5x the average an ACTIVE project-month draws across the portfolio, and the project's own average over its full life. Sits directly under the project table, mirroring the person tab's strip. Months where the project draws nothing are excluded from the portfolio average - averaging them in would drag the norm toward zero and make every running project look heavy.", "REQ-DSH-12"],
    ["Monthly estimation panel", "Opened by 'Switch to manual'. One row a month: the stated figure, automatic_fte and difference - all three to TWO decimals, like every other FTE on screen (REQ-CAL-20) - then a LOOKUP column carrying the whole derivation of that month, term by term: the period, the standard it selects, the project's weight, the part of the month it ran, and their product. Where the project's own stated month overrode a person's stated figure, the panel also tabulates month / stated here / actually given / the project's month, and the cell carries a mark. Editing such a figure SOFT-STOPS at the cell: the dialog names both numbers and offers 'Keep what I typed' or 'Put it back'. It never refuses - see V-33.", "REQ-CAL-18, REQ-CAL-20, REQ-DSH-14"],
    ["Export", "Visible table to .xlsx.", "REQ-DSH-06"],
]
r = table(ws, r, ["Component", "Behaviour", "REQ-ID"], t2, [24, 90, 20], wrap_cols=(2,))
r = note(ws, r, "The reference lines are RELATIVE, and that is the whole design. A person has a capacity, "
                "so an absolute ceiling and floor mean something. A project does not: 3 FTE a month is "
                "heavy for a Phase 1 and light for a Phase 3 close-out. Comparing a project to the "
                "portfolio and to its own history is the only framing that carries meaning across "
                "62 projects of different types and phases. The lines are context, not pass or fail, and "
                "the caption must say so - a dashed line above a bar reads as a limit unless it is "
                "labelled otherwise.")

r = section(ws, r, "Tab 3 - Source data (person)")
t3 = [
    ["Person table", "All 12 Person columns, sortable and filterable. Editable.", "REQ-DSH-04, REQ-IMP-07"],
    ["Assignment sub-table", "The selected person's assignments: project, role, dates, person_weight. Since R-81 the ones in view, with a line counting the rest.", "REQ-PSN-02, REQ-PSN-03, REQ-DSH-42"],
    ["In view (R-81)", "THE HORIZON AND THE FILTERS APPLY TO EVERY SECTION, Monthly load trend to Monthly estimation, and to the person's card. An assignment is KEPT when its project passes the project filters (type, phase, work scope, status, project) and its role the role filter; IN VIEW when it is kept and its window - its own dates, or its project's where it leaves one open - reaches into the horizon. The trend, the utilisation strip and the card's figures draw each person's kept work over the horizon: the calculation's own (project, person, role, month) cells added up over the kept assignments, never recalculated - with no project or role filter set they are the calculation's maps, and nothing moves. A month the filters cut says in its pop-up what the whole month comes to. The People table and the tab's count list the people with a kept assignment while a project or role filter is set; with none, everyone (a person entered with no assignment can be given one). The Project timeline, the Assignment and Override sub-tables, the overrides for all assignments and the Monthly estimation rows list what is in view - the timeline drawn over the horizon's months - and each says how many it leaves out. A row being entered (no key, no project, no role, no dates yet) and an assignment added with + row in the session are never left out. What Monthly estimation reports about the data (V-31, stray months) is still said of every month, and Switch and Fill act on every month. Since R-82 the person and department filters are part of the rule too (a listed person always passes them), a row changed in the session is never left out, and the Overall tab and the project side follow the same rule (REQ-DSH-43).", "REQ-DSH-42, REQ-DSH-22, REQ-DSH-43"],
    ["Override sub-table", "PersonPeriodWeight windows for the selected assignment.", "REQ-PSN-05"],
    ["Utilisation strip", "The person's monthly FTE across the horizon with both absolute thresholds marked, and capacity_fte shown alongside for context.", "REQ-DSH-08"],
    ["Monthly estimation panel", "The assignment-level half of the same panel as tab 2, for the selected assignment, with the same two decimals, the same override table and the same soft stop. Its derivation column adds a SECOND LINE - this person's claim on the month: role factor / sharers x person weight x month coverage, ending in the percentage of the month it won (see sheet 05 for why the two halves are closed off separately). It also carries ONE column tab 2's does not: the sharer count on its own, where it can be sorted and filtered - the divisor in (role factor / sharers), and the usual explanation for a share that halved with nothing of the person's own changing. Tab 2's panel deliberately omits it: a project month is divided between several roles, each with its own count, so one number there would average things that do not compare.", "REQ-CAL-18, REQ-CAL-20, REQ-DSH-14"],
    ["Export", "Visible table to .xlsx.", "REQ-DSH-06"],
]
r = table(ws, r, ["Component", "Behaviour", "REQ-ID"], t3, [24, 90, 20], wrap_cols=(2,))

r = section(ws, r, "Tab 4 - General assumptions   [REQ-DSH-11, added at the component-list review]")
r = lines(ws, r, [
    "Every figure on the Overall tab starts from the standard monthly FTE for the project's type, phase and",
    "work scope, adjusted by the project's own period weight, and is then shared out among the people on it",
    "by the role factors and their own weights. Those standards lived only in the workbook, so a reader who",
    "wanted to know why a number was what it is had to leave the application. This tab is the fix.",
])
t4 = [
    ["Role factors", "RoleFactor as TWO matrices - clinical trials (type + phase + role down the side, the six periods across) and 'Others' (role down the side, the three periods across). 249 rows flat is unreadable, and reading a role ACROSS the periods is the whole point of keying it that way. Both sit in a bounded scroll region.", "REQ-DSH-11"],
    ["Standard period FTE for project types", "PeriodFTEStandard as a MATRIX - project type and clinical phase down the side, period name across, cells shaded on the same ramp as the Overall tables. It is a standard, and a standard is read across; 48 flat rows read as a list. 'Others' projects are absent by design - their weights are hand-entered per project (Q-28).", "REQ-DSH-11"],
    ["+ Row and + Column (R-82)", "Over each figure matrix - Standard period FTE (pws), Role factors (rfc) and Role factors - Others (rfo). + Row asks for the key the matrix has no line for - type (of the matrix's kind), phase and work scope, and the role for a role factor - from the plan's lists or typed; + Column for a period it has no figures for, with a tick to put a new name on the plan's period list in the same step (a pending Lists change; where the plan has no such list it is seeded with the built-in periods first). A key or period the matrix already has is refused with a line saying so. The line is drawn empty after the others, marked 'added here', every place a creating cell, the caret in its first place; it is a view (S.genView.mx), kept as data once a figure is typed, and gone on Discard or when another plan is opened. EVERY EMPTY PLACE TAKES A FIGURE: one for a period the row's type does not have says on its tip that the figure is kept and used once a project of the type has that period (R-69 offered nothing there).", "REQ-DSH-31"],
    ["Configuration", "Config in full, with each parameter's note. The display-unit control sits here, with a line saying why it is not in the filter bar.", "REQ-DSH-11, REQ-CAL-08"],
    ["Value lists", "Lists, one row per list, showing every accepted value and the count. Answers 'what may I type here' without opening the workbook. A value outside its list is kept and reported by V-11, never dropped. READ-ONLY and with no insert control: a value added here with nothing referring to it is noise.", "REQ-DSH-11"],
    ["Editing", "The role-factor and config tables are editable and insertable like any other table, and an edit here recalculates everything - these are the multipliers.", "REQ-IMP-07, REQ-IMP-11"],
]
r = table(ws, r, ["Component", "Behaviour", "REQ-ID"], t4, [24, 90, 20], wrap_cols=(2,))
r = note(ws, r, "This tab is read-mostly but not read-only. A role factor is exactly the kind of figure a "
                "planner wants to try a different value for, and locking it would send them back to the "
                "workbook - which is what the tab exists to avoid.")

r = section(ws, r, "Reading the screen at the size the plan actually is   [REQ-DSH-16, R-45]")
r = lines(ws, r, [
    "Four drawing rules that apply across every tab, not to one panel. None of them changes a figure.",
])
t5 = [
    ["Charts grow with the horizon",
     "A chart whose x axis is the month grid takes its width from the month count: "
     "W = max(Wmin, padL + padR + months x Wper), and its panel scrolls sideways past the point where "
     "they all fit. A FIXED WIDTH IS LEGIBLE ONLY OVER THE SPAN IT WAS CHOSEN FOR, and it fails "
     "SILENTLY - the chart still draws, it simply stops being readable, and it does so on exactly the "
     "long plans that most need reading. Wper is chosen so the DEFAULT horizon still falls under Wmin: "
     "the two-year view almost everybody opens on is unchanged, and the rule is visible only to the "
     "reader who needed it. The two utilisation charts were the last fixed-width ones.",
     "REQ-DSH-16"],
    ["Panels are tiled only where both are narrow",
     "Two panels share a row only if each is readable in half a screen. The person tab's Assignments, "
     "Weight overrides and Monthly estimation are eleven, seven and eight columns wide - one of them a "
     "sentence of arithmetic - so they are ONE COLUMN, full width, in the order the work is done in: "
     "pick the assignment, then its override windows, then its months. Tiled, all three scrolled "
     "sideways permanently, which is a layout that costs every reader something to save space no "
     "reader asked for.",
     "REQ-DSH-16"],
    ["A child panel names its parent",
     "A panel that is a child of a selection states the selected row under its title - the id, and the "
     "fields a reader needs to recognise it. From ONE helper shared by every panel that names the same "
     "thing, so two statements of the same assignment cannot drift apart. Monthly estimation was the "
     "panel without one: eight columns of months and no statement of what they belonged to.",
     "REQ-DSH-16"],
    ["Legend picking",
     "Clicking a legend entry fades back every mark that is not that series; a second click, another "
     "entry, or Escape brings the chart home. Twenty bands in twenty shades of one palette read as a "
     "total and not as a series, and the answer is not more colours. THREE DECISIONS WORTH RECORDING. "
     "(1) The pick is scoped to the TAB, not the chart: series keys are ids, the same project is the "
     "same id wherever it is drawn, and the question being asked is 'where is this project on this "
     "page'. (2) A chart with NO mark for that key is left untouched. Dimming it whole would light "
     "nothing and fade everything, which reads as 'this has no data' rather than 'this chart cannot "
     "answer that' - charts on one tab are cut along different axes, and a person's id means nothing to "
     "a chart stacked by project. (3) A mark standing for two series at once carries a SECOND key and "
     "answers to either: a timeline band is a period OF a project, so picking a period lights it across "
     "every project and picking a project lights that project's whole row. Marks belonging to the MONTH "
     "rather than to any series - thresholds, baselines, the V-34 outline, milestone markers - carry no "
     "key and never fade. Every entry is a button: focusable, driven by Enter and Space, and it states "
     "whether it is pressed (D-04).",
     "REQ-DSH-16, D-04"],
    ["A heading is the plain name",
     "Every column heading shows a PLAIN NAME and nothing else. work_scope_type, outsourcing_scope_det, "
     "absorbed_by and ref_id are legible to whoever wrote the schema and opaque to whoever fills the "
     "plan in, and their meaning existed only in the heading's pop-up - which is to say only for a "
     "reader who knew to hover. THE COLUMN'S OWN NAME IS IN THE POP-UP AND ON THE ELEMENT, NOT ON THE "
     "PAGE, and the reasoning is worth recording because it was settled twice. The first attempt put it "
     "on a second line under the label, on the argument that the screen and the file are the same "
     "thing, so a heading must be findable in the spreadsheet. That argument is right about the need "
     "and wrong about the place: looking up a column name is OCCASIONAL - editing the workbook, chasing "
     "a finding - and a heading is read on EVERY glance, so printing it charged the common case for the "
     "rare one when the pop-up already answered it. Every heading therefore carries a pop-up naming "
     "both, and the identifier as data-cid for whatever must read it. A badge that names another column "
     "('sets ...') uses that column's plain name too, since a heading row that has stopped printing "
     "identifiers must not keep one in a badge. NOTHING IS RENAMED: the schema is unchanged, validation "
     "messages still name the column, and the cell still writes back through the identifier. The same "
     "two-part head is used on the heading's pop-up, on every cell's and on the filter buttons', so it "
     "is learned once. COLUMN_LABEL sits beside COLUMN_HELP in the parse module, so a column gets a "
     "sentence and a name in the same place.",
     "REQ-DSH-16, REQ-IMP-07"],
]
r = table(ws, r, ["Rule", "Behaviour", "REQ-ID"], t5, [26, 88, 20], wrap_cols=(2,))

# ---- 07 Editing and IO ----------------------------------------------------
ws, r = sheet(wb, "07_Editing_IO", "Editing, import and export")

r = section(ws, r, "Import   [REQ-IMP-01, REQ-IMP-02]")
r = code(ws, r, [
    "  user picks a file, or drops one on the page",
    "  parse -> validate -> build the model -> derive periods -> calculate -> render",
    "  a fatal finding stops after validate and shows the report",
    "  a successful load replaces the model entirely; unsaved edits are warned about first",
])

r = section(ws, r, "The edit buffer   [REQ-IMP-07, REQ-IMP-09]")
edit = [
    ["Every field is editable, identifiers included.", "Q-20. Consistency is protected by rule, not by locking fields."],
    ["An edit is validated with the same rules as an import, at the moment of entry.", "REQ-IMP-09. A rejected edit never reaches the model, so the model is always valid."],
    ["An edited cell is marked; the count of unsaved edits is always visible.", "REQ-IMP-08."],
    ["Editing a milestone date re-derives that project's periods, unless its period dates were hand-set.", "Decision C-10. This is the frequent-timeline-change case the tool exists for."],
    ["Editing a weight, date or assignment recalculates immediately.", "The dashboard must never show numbers that disagree with the data on screen."],
]
r = table(ws, r, ["Rule", "Basis"], edit, [76, 56], wrap_cols=(1, 2))

r = section(ws, r, "Inserting a row   [REQ-IMP-11, added at the component-list review]")
r = code(ws, r, [
    "  every editable table shows an insert control on EVERY row, not once per table",
    "  the control LEADS the row: at the end of a 23-column table it scrolls out of view",
    "  on press:",
    "      create a blank row of that sheet's shape",
    "      position it IMMEDIATELY BELOW the row the control was pressed on",
    "      pre-fill the parent key where the table is a child of a selection",
    "          (a period inserted under project PRJ-003 gets project_id = PRJ-003)",
    "      leave every other field empty and focus the first editable cell",
    "      mark the row unsaved; it joins the edit count like any other change",
    "  validation runs on entry, exactly as for an edit (REQ-IMP-09):",
    "      a blank row is INCOMPLETE, not invalid - it is not reported until a field is filled",
    "      a row still missing its identifier when export is pressed blocks the export, naming it",
])
r = lines(ws, r, [
    "Position matters and is worth stating. Appending to the bottom of a 62-row table means the user has to",
    "find the new row and then move it; inserting where they are looking means they can just type. The stored",
    "order follows the display order, so the export carries the row where the user put it.",
])
r = note(ws, r, "Deleting stays asymmetric with inserting, as it already is with editing: a row can be created "
                "freely because an empty row references nothing, while a row that is referenced cannot be "
                "deleted at all (V-17). Creation is cheap to undo; deletion is not.")
r += 1

r = section(ws, r, "Cascading identifier edits   [REQ-IMP-10, V-17]")
r = code(ws, r, [
    "  on changing an identifier:",
    "      count the rows referencing the old value",
    "      if 0 : apply",
    "      else : confirm ('PRJ-003 is referenced by 14 rows. Update them all?')",
    "             on confirm, rewrite every reference in one atomic step",
    "",
    "  on deleting a row:",
    "      if anything still references it -> refuse, naming what does (V-17)",
    "      never cascade a delete: losing 14 assignments to one keystroke is unrecoverable",
])
r = note(ws, r, "Cascading an edit and refusing a delete are deliberately asymmetric. A cascaded rename is visible and "
                "reversible; a cascaded delete is neither.")

r = section(ws, r, "Export   [REQ-IMP-04, REQ-IMP-07]")
exp = [
    ["Writes all 11 sheets in template order, with the template's headers and formats.", "So the export re-imports without edits."],
    ["Includes every edit made on screen.", "REQ-IMP-07 - this is the point of the feature."],
    ["Derived columns are written as values, not formulas.", "A formula referencing a row that moved would be wrong; the importer recomputes them anyway."],
    ["Filename defaults to the loaded name with a date suffix.", "Never silently overwrite the source of record."],
    ["Clears the unsaved-edit state on success.", "REQ-IMP-08."],
]
r = table(ws, r, ["Behaviour", "Reason"], exp, [76, 56], wrap_cols=(1, 2))

# ---- 08 Versioning --------------------------------------------------------
ws, r = sheet(wb, "08_Versioning", "Versioning and compatibility")
ver = [
    ["Application version", "Constant in the HTML, shown in the header and footer.", "REQ-VC-02"],
    ["Expected schema version", "SCHEMA_EXPECTED in core/00_meta.js. Currently 19.", "REQ-VC-02"],
    ["Check on load", "Compare Config.schema_version with the expected value.", "REQ-VC-03"],
    ["Equal", "Proceed silently.", "REQ-VC-03"],
    ["File older", "Proceed; warn that columns added since may be missing.", "REQ-VC-03"],
    ["File newer", "Proceed; warn that columns may be ignored, and suggest updating the application.", "REQ-VC-03"],
    ["Missing", "Treat as version 1 and warn.", "REQ-VC-03"],
    ["Issues kept at hand", "In the working tree, each document and workbook family keeps its current issue, the three before it and the latest approved issue where older (tools/version_retention.py); the rest leave with git rm and stay in the history.", "REQ-VC-05"],
    ["Version history", "docs/PRAP_Version_History.xlsx, regenerated at every release by tools/build_version_history.py: a row per application version (changed, limitations, considerations; Python edition, schema, plan and commit from git) and per issue (what it changed; the git command that restores one no longer in the working tree).", "REQ-VC-05"],
]
r = table(ws, r, ["Item", "Behaviour", "REQ-ID"], ver, [26, 88, 18], wrap_cols=(2,))
r = note(ws, r, "The check never blocks a load. A planner with a slightly stale file still needs an answer today; "
                "a warning gives them one with the caveat attached.")

# ---- 09 Traceability ------------------------------------------------------
ws, r = sheet(wb, "09_Traceability", "Requirement traceability",
              f"Read directly from {PLAN} sheet 03, so a requirement cannot be lost between the two documents.")

plan_wb = load_workbook(ROOT / "docs" / PLAN)
plan_ws = plan_wb["03_Requirements"]
SECTION_BY_PREFIX = {
    "REQ-OUT": "02_Scope, 07_Editing_IO",
    "REQ-PRJ": "03_Data_Schema",
    "REQ-PSN": "03_Data_Schema",
    "REQ-CAL": "05_Calculation",
    "REQ-DSH": "06_UI_Spec",
    "REQ-IMP": "07_Editing_IO",
    "REQ-VC": "08_Versioning",
    "REQ-NFR": "02_Scope, 07_Editing_IO",
}
trace, counts = [], {}
for rr in range(5, plan_ws.max_row + 1):
    rid = plan_ws.cell(rr, 1).value
    if not rid or not str(rid).startswith("REQ"):
        continue
    rid = str(rid).strip()
    prefix = "-".join(rid.split("-")[:2])
    sec = SECTION_BY_PREFIX.get(prefix, "-")
    counts[sec] = counts.get(sec, 0) + 1
    trace.append([rid, str(plan_ws.cell(rr, 3).value)[:150], plan_ws.cell(rr, 4).value, sec])
r = table(ws, r, ["REQ-ID", "Requirement (from the plan)", "Priority", "Specified in"],
          trace, [15, 96, 10, 30], wrap_cols=(2,))
r = note(ws, r, f"{len(trace)} requirements, all mapped. Regenerated from the plan on every build, so a requirement "
                f"added there appears here automatically rather than being remembered.")

# ---- 10 Open points -------------------------------------------------------
ws, r = sheet(wb, "10_Open_Points", "Open points - all answered at the v0.3 review",
              "The six points raised in v0.3, the answer given on 2026-08-01, and what changed in this "
              "document as a result. No point remains open.")
op = [
    ["S2-01", "Calculation",
     "The under-allocation threshold is an absolute 0.80 FTE while Person.capacity_fte allows a part-timer at 0.60, who can therefore never clear it and is flagged permanently. Should both thresholds be relative to capacity_fte?",
     "No, both thresholds (alerting over work-load, and under work-load) not to be relative to capacity_fte.",
     "Answered - draft overturned. The relative-threshold proposal is withdrawn; sheet 05 now specifies both thresholds as absolute, and capacity_fte no longer appears in the arithmetic. The part-timer defect this point raised is instead resolved by S2-05, and V-22 (new) warns on import about the one case that remains - a capacity below the floor. Plan change R-07.",
     "Closed"],
    ["S2-02", "Data model",
     "period_name and role_name cannot carry an Excel dropdown, because the valid list depends on the project's type.",
     "No need to carry out the dropdown list to period_name and role_name.",
     "Answered - draft confirmed. No dependent dropdowns are built. V-15 and V-03 remain the enforcement, at import and at edit. No change to this document.",
     "Closed"],
    ["S2-03", "Data model",
     "Adding a value to a list means inserting a row inside that list's block on the Lists sheet, since dropdowns bind to a contiguous range.",
     "Keep current setting.",
     "Answered - draft confirmed. The Lists sheet keeps its long format with contiguous blocks, documented in the template README. No change to this document.",
     "Closed"],
    ["S2-04", "UI",
     "Should the two 'Conduct' stretches of one project be distinguishable on screen, or shown as one Conduct total?",
     "The two 'Conduct' stretches needs to be distinguishable on screen.",
     "Answered - draft extended. They were already separate bands on the timeline but summed in the tables, which is not 'distinguishable'. Sheet 06 now numbers any repeated period name wherever it is named - 'Conduct (1)', 'Conduct (2)' - in bands, tooltips, the period sub-table and exports. New REQ-DSH-10; plan change R-08.",
     "Closed"],
    ["S2-05", "Calculation",
     "A month with zero load breaks an under-allocation run rather than continuing it - somebody with no assignments at all is not 'under-allocated', they are unassigned.",
     "The person who has under 0.6 FTE should be considered an under-allocated person.",
     "Answered - the zero-breaks-the-run rule stands as drafted, and the floor moves from 0.80 to 0.60 FTE in Config and in the template and dummy workbooks. At 0.60 every capacity in the data can clear the floor (1.00 needs 60% utilisation, 0.80 needs 75%, 0.60 needs 100%), which is what settles S2-01. Plan change R-07.",
     "Closed"],
    ["S2-06", "Non-functional",
     "The dummy dataset now holds 62 projects and 289 assignments, above REQ-NFR-03's headroom figure of 50 projects and 500 assignments. The requirement's working-volume figure (20 projects, 30 people) is well below what the dataset represents.",
     "Change the requirement: 100 projects, 1,000 people.",
     "Answered - requirement re-baselined, and raised from Should to Must. REQ-NFR-03 read 100 projects and 1,000 people over 60 months (order 8,000 assignments). At that volume the person table is 60,000 cells and the person chart 1,000 bars, so virtualisation and chart aggregation stop being optimisations - see the section on sheet 06 and REQ-DSH-09. Plan change R-06. AMENDED LATER AT R-47, once the figure was MEASURED rather than reasoned about: the rendering budget is crossed at about 400 people, so REQ-NFR-03 now reads 100 projects and 150 PEOPLE and the virtualisation half of REQ-DSH-09 is withdrawn. The chart-aggregation half stands - it was never a speed argument. This answer is kept as the record of what was asked and why; it is not the current requirement.",
     "Closed - volume superseded at R-47"],
]
r = table(ws, r, ["ID", "Topic", "Question as raised in v0.3", "Answer (Dan, 2026-08-01)", "What changed in v0.4", "State"],
          op, [8, 14, 56, 42, 62, 9], wrap_cols=(3, 4, 5))
r = note(ws, r, "Two of the six were confirmed as drafted, three changed a rule the application reads as data, and "
                "one (S2-06) changed what the design has to survive. Only the last has architectural weight, which "
                "is why it produced a requirement rather than a configuration value.")
r += 1
r = note(ws, r, "Nothing in this document is now waiting on an answer. What it is waiting on is signature of plan "
                "v1.5, which carries the three changes these answers produced.")

wb.save(OUT)
print(f"Written: {OUT}  ({len(trace)} requirements traced)")
