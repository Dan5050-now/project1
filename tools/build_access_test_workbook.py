"""Build a source workbook for trying who may do what (R-84) - and the resource buttons.

The delivered dummies have no users: they open with no access control, as a plan does
before its first App admin is registered, so nothing in them shows a Manager's or a
Member's view, the lock, or a project nobody is on. This file is the 10 x 10 dummy with
exactly that added, and nothing else changed:

  * USERS, ready to be tried on ONE PC. Whoever is using the application is the Windows
    sign-in, so a role can only be tried as yourself. Each role therefore has a SEAT - a
    placeholder sign-in, seat.manager, seat.allprojects, seat.member - and trying a role is
    putting your own Windows sign-in in its place on the Users tab. The plan's App admin,
    Kim S. (test.admin), is INACTIVATED, so the file opens for anybody with no control at
    all; reactivating her in the same save turns control on with you in the seat.
        Kim S.  (PSN-001)  test.admin        App admin, Inactivated - the plan's admin
        Lee H.  (PSN-003)  seat.manager      Manager of PRJ-002, PRJ-004 and PRJ-011,
                                             Data Management team
        Oh K.   (PSN-007)  seat.allprojects  Manager, All projects, Programming team
        Jung Y. (PSN-005)  seat.member       Member (read-only), on 5 projects
        Choi M. (PSN-004)  test.inactive     Member, Inactivated - the lock
        Han B.  (PSN-006)  test.norole       a sign-in with no app role (V-44 warning)
    Seo W. has a team role typed rather than chosen from the list, and Nam R. left the
    team on 2026-06-30.
  * PRJ-011, SEP-111 Phase 2 - a trial with milestones and periods and NOBODY on it, so it
    carries 'No assignment'; the other projects carry 'Insufficient assignment' where
    their people commit less than the standard, as the dummy does already.

The steps to follow are written at the top of the 00_README sheet and on each seat's
note_1. Everything is a plain row of the plan: it validates like any other, and the
standards and settings are the dummy's own.

    python tools/build_access_test_workbook.py

Output: templates/PRAP_SourceData_AccessTest_v<VERSION>.xlsx
"""

import importlib.util
import pathlib
from copy import copy
from datetime import date

from openpyxl import load_workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "1.0"

_spec = importlib.util.spec_from_file_location("bsw", ROOT / "tools" / "build_source_workbook.py")
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)

SOURCE = ROOT / "templates" / f"PRAP_SourceData_Dummy_10x10_v{B.DUMMY_SMALL_VERSION}.xlsx"
OUT = ROOT / "templates" / f"PRAP_SourceData_AccessTest_v{VERSION}.xlsx"

USERS = {
    "PSN-001": {"user_id": "test.admin", "app_role": "App admin", "user_status": "Inactivated",
                "note_1": "TEST: the plan's App admin, INACTIVATED - so the plan opens with no "
                          "access control. Reactivate her (Users > Access) in the same save "
                          "that puts you in a seat, and control is on."},
    "PSN-003": {"user_id": "seat.manager", "app_role": "Manager",
                "note_1": "TEST SEAT - Manager of PRJ-002, PRJ-004 and PRJ-011, Data Management "
                          "team. Put YOUR Windows sign-in in place of seat.manager."},
    "PSN-007": {"user_id": "seat.allprojects", "app_role": "Manager", "all_projects": "Yes",
                "note_1": "TEST SEAT - Manager with All projects, Programming team. Put YOUR "
                          "Windows sign-in in place of seat.allprojects."},
    "PSN-005": {"user_id": "seat.member", "app_role": "Member (read-only)",
                "note_1": "TEST SEAT - Member (read-only), on 5 projects. Put YOUR Windows "
                          "sign-in in place of seat.member."},
    "PSN-004": {"user_id": "test.inactive", "app_role": "Member (read-only)",
                "user_status": "Inactivated",
                "note_1": "TEST: an inactivated user - put your sign-in here to see the lock."},
    "PSN-006": {"user_id": "test.norole",
                "note_1": "TEST: a sign-in with no app role (a V-44 warning) - put your sign-in "
                          "here to see the lock."},
    "PSN-008": {"team_role": "Database programmer (contract)",
                "note_1": "TEST: a team role typed in, not chosen from the team_role list."},
    "PSN-010": {"team_left": date(2026, 6, 30),
                "note_1": "TEST: left the team on 2026-06-30."},
}
GRANTS = [("PRJ-002", "PSN-003"), ("PRJ-004", "PSN-003"), ("PRJ-011", "PSN-003")]

NEW_PID = "PRJ-011"
NEW_PROJECT = {
    "project_id": NEW_PID, "project_name": "SEP-111 Phase 2", "project_type": "NewDrug CT",
    "project_category": "Sepravin", "clinical_phase": "Phase 2",
    "work_scope_type": "fully outsourced",
    "outsourcing_scope_det": "Everything with the CRO: EDC build, data review and reporting.",
    "EDC_setup": "by CRO", "DataReviewSystem_setup": "by CRO", "RBQM_setup": "by CRO",
    "DM_conduct": "by CRO", "EDC_system": "Rave", "DataReviewSystem": "Medidata CDS",
    "RBQM_system": "Medidata CDS", "planned_member_count": 4,
    "start_date": date(2026, 12, 1), "end_date": date(2028, 10, 31),
    "status": "Planned", "estimation_type": "automatic",
    "note_1": "TEST: nobody is on this project yet - it carries 'No assignment'. Lee H. "
              "manages it: Change team puts somebody on.",
}
NEW_MILESTONES = [("CTA submission", date(2027, 1, 15)), ("First SIV", date(2027, 4, 1)),
                  ("final DB lock", date(2028, 10, 31))]

README = [
    "ACCESS TEST (R-84) - READ THIS FIRST",
    "",
    "This is the 10 x 10 dummy with users and a project nobody is on, for trying who may do",
    "what. Open it in the desktop application (PM_APP): File > Import source data. It opens",
    "with NO access control - the plan's App admin, Kim S. (test.admin), is inactivated.",
    "",
    "Who you are is your Windows sign-in, so a role is tried as yourself: put YOUR sign-in",
    "in a seat on the Users tab. Your sign-in is shown in the top strip of PM_APP.",
    "",
    "   App admin   Users tab > 'Make me the App admin' > choose a person > Save changes.",
    "   Manager     Users tab: User ID of Lee H. - seat.manager -> your sign-in; Access >",
    "               Reactivate Kim S.; Save changes (it asks; confirm). You then manage",
    "               PRJ-002, PRJ-004, PRJ-011 and the Data Management team only.",
    "   Manager, all projects   the same with Oh K. (seat.allprojects): every project, + row",
    "               creates one, and the new project is granted to you as it is saved.",
    "   Member      the same with Jung Y. (seat.member): read only, her 5 projects.",
    "   The lock    reactivate Kim S. only, or use Choi M. (test.inactive) or Han B.",
    "               (test.norole): the plan is not shown.",
    "",
    "To try another role, import this file again - a Manager or Member cannot change roles.",
    "",
    "Resource buttons: PRJ-011 (SEP-111 Phase 2) has nobody on it - 'No assignment'. Most of",
    "the others commit less than their standard - 'Insufficient assignment'. Click one for",
    "the roles and months; a manager of the project records Accepted with a reason, Save,",
    "and the button goes until the shortfall moves.",
    "",
]


def headers(ws):
    return {ws.cell(1, c).value: c for c in range(1, ws.max_column + 1)}


def row_of(ws, col, value):
    for r in range(2, ws.max_row + 1):
        if ws.cell(r, col).value == value:
            return r
    raise SystemExit(f"{ws.title}: no row with {value}")


def last_row(ws):
    r = ws.max_row
    while r > 1 and all(ws.cell(r, c).value in (None, "") for c in range(1, ws.max_column + 1)):
        r -= 1
    return r


def append(ws, values, like_row):
    """A row after the last one, styled as `like_row` - fonts, borders, date formats."""
    h = headers(ws)
    r = last_row(ws) + 1
    for name, c in h.items():
        cell = ws.cell(r, c)
        src = ws.cell(like_row, c) if like_row and like_row > 1 else None
        if src is not None and src.has_style:
            cell._style = copy(src._style)
        if name in values:
            cell.value = values[name]
        if name in B.DATE_COLS.get(ws.title, []):
            cell.number_format = B.DATE_FMT
    return r


def build():
    wb = load_workbook(SOURCE)

    # ---- users ------------------------------------------------------------------
    ws = wb["Person"]
    h = headers(ws)
    for sid, fields in USERS.items():
        r = row_of(ws, h["person_id"], sid)
        for col, v in fields.items():
            ws.cell(r, h[col]).value = v
            if col in B.DATE_COLS["Person"]:
                ws.cell(r, h[col]).number_format = B.DATE_FMT

    # ---- a project nobody is on -------------------------------------------------
    ws = wb["Project"]
    h = headers(ws)
    like = last_row(ws)
    r = append(ws, NEW_PROJECT, like)
    s_col = get_column_letter(h["start_date"])
    e_col = get_column_letter(h["end_date"])
    ws.cell(r, h["total_period_months"]).value = (
        f'=IF(OR(${s_col}{r}="",${e_col}{r}=""),"",'
        f"(YEAR(${e_col}{r})-YEAR(${s_col}{r}))*12+MONTH(${e_col}{r})-MONTH(${s_col}{r})+1)")

    ws = wb["Milestone"]
    like = last_row(ws)
    for seq, (name, day) in enumerate(NEW_MILESTONES, start=1):
        r = append(ws, {"project_id": NEW_PID, "milestone_name": name, "milestone_date": day,
                        "milestone_seq": seq}, like)
        ws.cell(r, headers(ws)["project_name"]).value = (
            f'=IFERROR(INDEX(Project!$B:$B,MATCH($A{r},Project!$A:$A,0)),"")')

    ws = wb["ProjectPeriod"]
    like = last_row(ws)
    periods = B.derive_periods(NEW_PROJECT["start_date"], NEW_PROJECT["end_date"],
                               dict(NEW_MILESTONES), [])
    for name, seq, start, end in periods:
        append(ws, {"project_id": NEW_PID, "period_name": name, "period_seq": seq,
                    "period_start": start, "period_end": end, "weight": 1.0,
                    "note_1": "Derived from milestones"}, like)

    # ---- the grants -------------------------------------------------------------
    ws = wb["ProjectAccess"]
    for pid, sid in GRANTS:
        r = last_row(ws) + 1
        for c, v in enumerate((pid, sid, "TEST: granted to the Manager seat"), start=1):
            cell = ws.cell(r, c, v)
            cell.font = B.BODY_F
            cell.border = B.BOX
            if c < 3:                                   # the two keys, tinted as keys are
                cell.fill = B.KEY_FILL

    # ---- the steps, first thing in the README -----------------------------------
    ws = wb["00_README"]
    ws.insert_rows(2, amount=len(README))
    for i, line in enumerate(README, start=2):
        ws.cell(i, 1).value = line
        ws.cell(i, 1).font = Font(name=B.FONT, size=10, bold=(i == 2))
    ws["A1"].value = "PRAP source data - access test (R-84), from the 10 x 10 dummy"

    OUT.parent.mkdir(exist_ok=True)
    wb.save(OUT)
    return OUT


if __name__ == "__main__":
    print("Written:", build())
