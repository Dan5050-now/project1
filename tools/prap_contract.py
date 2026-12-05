"""Assemble the PRAP contract - one machine-readable description of everything an
outside program (or an AI agent) needs in order to read, write and reason about a
PRAP source workbook without opening the application.

Nothing here is retyped. Every fact is read from the artifact that already owns it:

    the sheets, columns, value lists, Config defaults, date columns
        -> tools/build_source_workbook.py, which BUILDS the template
    the validation rules V-01..V-24
        -> docs/PRAP_Development_Plan_v2.x.xlsx sheet 04_Data_Model, the baselined table
    the application version, expected schema version, derived columns,
        column help text, period sets, milestone list
        -> app/PRAP.html, the running code

So the contract cannot drift from the thing it describes: if a column is added to the
template, or a rule reworded in the plan, the contract changes on the next build, and
tools/check_consistency.py fails if the three disagree.

    python tools/build_ai_reference.py      # writes docs/prap_contract.json
"""

import ast
import json
import re
from pathlib import Path

from openpyxl import load_workbook

import build_source_workbook as B

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app" / "PRAP.html"

CONTRACT_VERSION = "1.0"

# The current issue of each controlled document. check_consistency.py verifies the
# files exist and that the versions agree with the application's provenance strip.
PLAN = "PRAP_Development_Plan_v2.93.xlsx"
SPEC = "PRAP_Programming_Specification_v1.62.xlsx"
UIL = "PRAP_UI_Component_List_v2.27.xlsx"   # v1.0 until R-47: never moved when v2.0 was issued
TEMPLATE = f"PRAP_SourceData_Template_v{B.TEMPLATE_VERSION}.xlsx"
DUMMY = f"PRAP_SourceData_Dummy_v{B.DUMMY_VERSION}.xlsx"
DUMMY_SMALL = f"PRAP_SourceData_Dummy_10x10_v{B.DUMMY_SMALL_VERSION}.xlsx"


# ---------------------------------------------------------------- from the app
def app_text():
    return APP.read_text(encoding="utf-8")


def app_const(name, src=None):
    """Read `const NAME = <literal>;` out of the application source.

    The application is the running truth for these, and a copy typed here would be a
    second truth. Only literals are read - anything computed stays in the app.
    """
    src = src or app_text()
    m = re.search(rf'^const {re.escape(name)} = (.+?);\s*$', src, re.M)
    if not m:
        raise SystemExit(f"prap_contract: {name} not found in app/PRAP.html")
    raw = m.group(1).strip()
    if raw.startswith('"') or raw.startswith("'"):
        return raw[1:-1]
    if re.fullmatch(r'-?\d+', raw):
        return int(raw)
    raise SystemExit(f"prap_contract: {name} is not a simple literal: {raw!r}")


def app_js_object(name, src=None):
    """Read a one-level `const NAME = { ... };` or `[ ... ];` block as Python.

    JavaScript object literals with bare keys are not JSON, so the keys are quoted
    before parsing. Only used for the flat, string-valued tables (DERIVED_COLS,
    CLINICAL_PERIODS, OTHER_PERIODS, KEY_COL).
    """
    src = src or app_text()
    i = src.index(f"const {name} = ")
    j = i + len(f"const {name} = ")
    open_c = src[j]
    close_c = {"{": "}", "[": "]"}[open_c]
    depth, k, instr, quote = 0, j, False, ""
    while k < len(src):
        c = src[k]
        if instr:
            if c == "\\":
                k += 2
                continue
            if c == quote:
                instr = False
        elif c in "\"'":
            instr, quote = True, c
        elif c == open_c:
            depth += 1
        elif c == close_c:
            depth -= 1
            if depth == 0:
                break
        k += 1
    body = src[j:k + 1]
    body = re.sub(r'//[^\n]*', '', body)
    body = re.sub(r'([{,]\s*)([A-Za-z_][\w]*)\s*:', r'\1"\2":', body)
    return ast.literal_eval(body)


# --------------------------------------------------------------- from the plan
def rules_from_plan(plan_path):
    """The V-rule table, read from sheet 04_Data_Model of the baselined plan."""
    ws = load_workbook(plan_path)["04_Data_Model"]
    out = {}
    for row in ws.iter_rows(values_only=True):
        a = row[0]
        if isinstance(a, str) and re.fullmatch(r'V-\d\d', a.strip()):
            out[a.strip()] = {"statement": (row[1] or "").strip(),
                              "effect": (row[2] or "").strip()}
    if not out:
        raise SystemExit(f"prap_contract: no V-rules found in {plan_path.name}")
    return dict(sorted(out.items()))


def rules_reported_by_app(src=None):
    """Which rules the application actually raises, and at what severity.

    Read from the calls themselves rather than from a list, so a rule that is
    documented but never reported shows up as the gap it is.
    """
    src = src or app_text()
    found = {}
    for sev, rule in re.findall(r'add\("(\w+)","(V-\d\d)"', src):
        found.setdefault(rule, set()).add(sev)
    for sev, rule in re.findall(r'sev:"(\w+)", rule:"(V-\d\d)"', src):
        found.setdefault(rule, set()).add(sev)
    order = {"fatal": 0, "error": 1, "warning": 2, "information": 3}
    return {k: sorted(v, key=lambda s: order.get(s, 9)) for k, v in sorted(found.items())}


# ------------------------------------------------------------------- assembly
KIND_TYPE = {"key": "identifier", "calc": "derived", "fill": "decimal", "": "text"}

SHEET_ROLE = {
    "Project": {"role": "master", "key": ["project_id"], "parent": None},
    "Milestone": {"role": "child", "key": ["project_id", "milestone_name", "milestone_date"],
                  "parent": "Project"},
    "ProjectPeriod": {"role": "child", "key": ["project_id", "period_name"], "parent": "Project"},
    # Schema 6 put the work scope in both keys. A row whose work_scope_type is EMPTY
    # applies to every scope, and a project falls back to it when there is no row for
    # its own - so an outside program reading these tables must do the same, or it will
    # report a missing weight where the application finds one.
    "PeriodFTEStandard": {"role": "reference",
                             "key": ["project_type", "clinical_phase", "work_scope_type",
                                     "period_name"],
                             "fallback": "work_scope_type empty means every scope",
                             "parent": None},
    "RoleFactor": {"role": "reference",
                   "key": ["project_type", "clinical_phase", "work_scope_type",
                           "period_name", "role_name"],
                   "fallback": "work_scope_type empty means every scope",
                   "parent": None},
    "PeriodHighlight": {"role": "reference", "key": ["period_name"],
                        "fallback": "no row, or an empty colour, means the period is drawn gray "
                                    "unless the project chose a colour on ProjectPeriod",
                        "parent": None},
    # Schema 17 (R-70). How Auto derivation works out each period, by type: a milestone
    # plus or minus whole days for the start and the end. A program deriving periods
    # itself must apply the same fallbacks - see derive_by_rule() in tools/prap_io.py.
    # Schema 18 (R-71): a row with a type, NO period and same_as_type makes the type follow
    # another's rules - resolve it as rules_for() does.
    "PeriodRule": {"role": "reference", "key": ["project_type", "period_name"],
                   "fallback": "no rows for a type means the built-in derivation (clinical "
                               "trials) or none ('Others'); an empty or unrecorded milestone "
                               "means the date follows the neighbouring period; a row with no "
                               "period and a type in same_as_type means the type uses that "
                               "type's rules, its own row for a period taking precedence",
                   "parent": None},
    # Schema 16 (R-62). A review changes no figure; it says whether a month that is off
    # its standard has been looked at. It closes the month only while gap_fte is still
    # the month's gap, to the cent (V-40).
    "IssueReview": {"role": "child", "key": ["project_id", "month", "issue"],
                    "fallback": "no row means the issue has not been reviewed",
                    "parent": "Project"},
    "Person": {"role": "master", "key": ["person_id"], "parent": None},
    "Assignment": {"role": "child", "key": ["assignment_id"], "parent": "Person"},
    "PersonPeriodWeight": {"role": "child", "key": ["assignment_id", "period_start"],
                           "parent": "Assignment"},
    # Schema 19 (R-79). ONE override for ALL of a person's assignments over a stretch of
    # months, applied on top of each assignment's own weight - see person_weight() in
    # tools/prap_io.py. Rows of one person must not overlap (V-06).
    "PersonPeriodWeightAll": {"role": "child", "key": ["person_id", "period_start"],
                              "fallback": "no row means each assignment keeps its own weight",
                              "parent": "Person"},
    # Schema 20 (R-84). A project granted to a person who uses the application: the
    # projects a Manager manages, and any a Member may read. Changes no figure - see
    # ACCESS_CONTROL below and accessOf() in src/ui/13i_access.js.
    "ProjectAccess": {"role": "child", "key": ["project_id", "person_id"],
                      "fallback": "no row means the person reaches a project only through "
                                  "an assignment - or every project, as an App admin or a "
                                  "Manager with all_projects = Yes",
                      "parent": "Project"},
    # Schema 9. The one sheet whose parent depends on a value IN the row: `scope` says
    # whether ref_id names a project or an assignment, so it is keyed on all three of
    # scope, ref_id and month and has no single parent sheet. A reading program must
    # branch on scope rather than assume either table.
    "MonthlyEstimate": {"role": "child", "key": ["scope", "ref_id", "month"],
                        "parent": "Project|Assignment"},
    "Lists": {"role": "vocabulary", "key": ["list_name", "value"], "parent": None},
    "Config": {"role": "settings", "key": ["parameter"], "parent": None},
}

FOREIGN_KEYS = [
    {"from": "Milestone.project_id", "to": "Project.project_id", "rule": "V-01"},
    {"from": "ProjectPeriod.project_id", "to": "Project.project_id", "rule": "V-01"},
    {"from": "Assignment.project_id", "to": "Project.project_id", "rule": "V-01"},
    {"from": "Assignment.person_id", "to": "Person.person_id", "rule": "V-02"},
    {"from": "PersonPeriodWeight.assignment_id", "to": "Assignment.assignment_id",
     "rule": "V-24"},
    {"from": "PersonPeriodWeightAll.person_id", "to": "Person.person_id", "rule": "V-42"},
    {"from": "ProjectAccess.project_id", "to": "Project.project_id", "rule": "V-45"},
    {"from": "ProjectAccess.person_id", "to": "Person.person_id", "rule": "V-45"},
]


def build(plan_path):
    src = app_text()
    derived = app_js_object("DERIVED_COLS", src)
    key_col = app_js_object("KEY_COL", src)
    plan_rules = rules_from_plan(plan_path)
    reported = rules_reported_by_app(src)

    sheets = {}
    for name, cols in B.SHEETS.items():
        dates = set(B.DATE_COLS.get(name, []))
        drops = B.DROPDOWNS.get(name, {})
        entries = []
        for col, note, kind in cols:
            t = "date" if col in dates else KIND_TYPE[kind]
            if kind == "calc":
                t = "derived"
            e = {"name": col, "type": t, "editable": kind != "calc", "note": note}
            if col in drops:
                e["value_list"] = drops[col]
            entries.append(e)
        meta = SHEET_ROLE[name]
        sheets[name] = {
            "role": meta["role"],
            "parent_sheet": meta["parent"],
            "key": meta["key"],
            "identifier_column": key_col.get(name),
            "derived_columns": derived.get(name, []),
            "date_columns": sorted(dates),
            "columns": entries,
        }

    rules = {}
    for rid, r in plan_rules.items():
        rules[rid] = {
            "statement": r["statement"],
            "effect": r["effect"],
            "severity_reported_by_app": reported.get(rid, []),
            "enforced_by_application": rid in reported or rid == "V-17",
        }
    # V-00 is the application's own gate: it is not a data rule from the plan but an
    # agent that reads findings will meet it, so it belongs in the catalogue.
    rules["V-00"] = {
        "statement": "The workbook contains all ten required sheets, and every sheet has "
                     "a header row whose names match this contract.",
        "effect": "Fatal - nothing is loaded, and the findings report names the missing sheet.",
        "severity_reported_by_app": ["fatal", "error"],
        "enforced_by_application": True,
    }

    return {
        "$comment": "Machine-readable contract for the Project Resource Assignment Program "
                    "(PRAP). Generated by tools/build_ai_reference.py - do not edit by hand.",
        "contract_version": CONTRACT_VERSION,
        "generated_by": "tools/build_ai_reference.py",
        "application": {
            "file": "app/PRAP.html",
            "version": app_const("APP_VERSION", src),
            "kind": "single-file offline HTML application, no network access, no install",
            "reads": ["Excel .xlsx source workbook", "PRAP JSON interchange file (.prap.json)"],
            "writes": ["Excel .xlsx source workbook", "PRAP JSON interchange file (.prap.json)"],
            "ways_in": BLANK_START,
        },
        "schema_version": app_const("SCHEMA_EXPECTED", src),
        "documents": {
            "development_plan": f"docs/{PLAN}",
            "programming_specification": f"docs/{SPEC}",
            "ui_component_list": f"docs/{UIL}",
            "source_data_template": f"templates/{TEMPLATE}",
            "worked_example_large": f"templates/{DUMMY}",
            "worked_example_small": f"templates/{DUMMY_SMALL}",
            "agent_guide": "docs/PRAP_AI_Agent_Guide.md",
        },
        "sheets": sheets,
        "sheet_order": list(B.SHEETS.keys()),
        "foreign_keys": FOREIGN_KEYS,
        "value_lists": {name: list(vals) for name, vals in B.LISTS},
        "config": {
            p: {"default": v, "meaning": note} for p, v, note in B.CONFIG
        },
        "period_sets": {
            "clinical": app_js_object("CLINICAL_PERIODS", src),
            "others": app_js_object("OTHER_PERIODS", src),
        },
        "project_types": {
            "clinical": ["NewDrug CT", "Biosimilar CT"],
            "non_clinical": ["Others"],
        },
        "calculation": CALCULATION,
        "period_derivation": PERIOD_DERIVATION,
        "validation_rules": dict(sorted(rules.items())),
        "date_handling": DATE_HANDLING,
        "editing_contract": EDITING_CONTRACT,
        "access_control": ACCESS_CONTROL,
        "interchange_format": INTERCHANGE,
        "agent_recipes": RECIPES,
        "verification": VERIFICATION,
    }


# ------------------------------------------------------ narrative, in one place
# R-84 (schema 20). What a program writing a plan needs to know about who may use it.
ACCESS_CONTROL = {
    "who": "The desktop application reads the Windows sign-in of the PC it runs on. A "
           "Person row whose user_id equals it (without regard to case) is that user. "
           "Nobody types who they are, and the name changes are recorded under is the "
           "plan's person_name for the sign-in, with the sign-in beside it.",
    "roles": {
        "App admin": "Everything: every project and person, the user columns, "
                     "ProjectAccess, and the General assumptions sheets (Lists, Config, "
                     "PeriodFTEStandard, RoleFactor, PeriodHighlight, PeriodRule).",
        "Manager": "The projects granted on ProjectAccess, or every project with "
                   "all_projects = Yes (and then may create projects, each granted to them "
                   "as it is saved); the people whose team_name is their own. Cannot change "
                   "the user columns or team_name.",
        "Member (read-only)": "Reads the projects they are assigned to or granted, and "
                              "their own person; changes nothing.",
    },
    "no_control": "While no Person has a user_id, app_role 'App admin' and user_status "
                  "Active (or blank), there is NO access control: anyone may do anything. "
                  "A program that writes such a row into a plan turns control on.",
    "locked": "While control is on, a sign-in with no Person row, an Inactivated user, a "
              "user with no app_role, and any web browser (which cannot read the Windows "
              "sign-in) see nothing of the plan.",
    "values": {"app_role": ["App admin", "Manager", "Member (read-only)"],
               "user_status": ["Active", "Inactivated"], "all_projects": ["Yes", "No"],
               "team_name": "must be on the team_name value list (V-43)",
               "team_role": "offered from the team_role value list; any text is accepted"},
    "enforced": "By the application, at the screen and again at Save. The file itself is "
                "protected by the permissions of the folder it is kept in.",
}

BLANK_START = {
    "load_a_file": "Drop a .xlsx workbook or a .prap.json file on the page. This is the "
                   "path for anything you produce.",
    "start_blank": "'Start blank' begins a plan with nothing in it but the standard value "
                   "lists and settings, and opens every tab for typing. It is how someone "
                   "plans from scratch without a workbook.",
    "what_blank_contains": "The Lists and Config sheets of the delivered template, plus a "
                           "complete PeriodFTEStandard and RoleFactor grid built from "
                           "those lists - every (type, phase, period) and (type, phase, "
                           "period, role) combination, so nothing silently falls back to "
                           "1.00 and V-23 never fires.",
    "placeholders": "Every seeded weight and role factor is 1.00 and says so in its note. "
                    "They are NOT a company standard. If a user hands you a plan started "
                    "this way, check whether those figures are still 1.00 before reading "
                    "the FTE totals as real - until they are set, a project's month "
                    "reduces to its own period_weight x month_run, and the people on it "
                    "still divide that between them. The figures then have a relative "
                    "shape with no resourced magnitude behind them.",
    "both_end_the_same": "A plan started blank exports to the same .xlsx and the same "
                         ".prap.json as any other, so nothing downstream needs to know "
                         "which way it began.",
}

CALCULATION = {
    # WHAT THIS USED TO SAY, AND WHY IT HAD TO CHANGE. It said
    #     monthly_load_fte = period_weight x role_factor x person_weight x month_coverage
    # which is the engine as it was BEFORE REQ-CAL-19 was amended by R-32. The four
    # factors no longer give a load; they decide a SHARE of a month whose size is set by
    # the standard. Anyone computing that product and calling it FTE gets a different
    # number from the application - on the shipped 10x10 dummy, PRJ-008 in 2029-03 comes
    # out at 0.005 that way where the application says 0.06. The specification (sheet 05,
    # "Stated figures, and the decimal rule") has carried the correct three lines since
    # R-32; this contract had not been brought into step, and this file is the one a
    # program or an agent reads.
    "statement": "A project's month is its OWN demand, and the people on it divide that "
                 "month between them (REQ-CAL-19 as amended by R-32). The four "
                 "per-assignment factors decide a SHARE, never a total.",
    "formula": [
        "demand(project, month)   = standard_fte( project, month ) x period_weight x month_run",
        "claim(assignment, month) = ( role_factor / sharers ) x person_weight x coverage",
        "fte(assignment, month)   = demand x claim / SUM( claims on that project-month )",
    ],
    "do_not": "Do NOT multiply period_weight x role_factor x person_weight x coverage and "
              "call the result FTE. That product is the CLAIM - a share weight, not a "
              "workload - and using it as a load is the single most common way to arrive "
              "at figures the application does not agree with. If you need a number, run "
              "tools/prap_io.py calculate rather than re-deriving it.",
    "conserved": "Because the shares are normalised, a project-month equals the sum of "
                 "its own people to the hundredth, however many people are on it - and "
                 "changing one person's assignment changes everyone else's share of that "
                 "project-month. The shares are handed out in whole cents by largest "
                 "remainder, so the parts cannot come to anything but the whole.",
    "unit": "FTE. 1.00 FTE is fte_hours_per_month hours (Config, default 160 = 8 h/day x "
            "5 days/week x 4 weeks). The dashboard can show hours instead; the stored "
            "numbers are always FTE.",
    "evaluated_for": "every (assignment, calendar month) pair the assignment covers",
    "terms": {
        "standard_fte": "PeriodFTEStandard.standard_fte for (project_type, "
                        "clinical_phase, scope, period_name). THIS IS WHAT SETS THE SIZE "
                        "of the project's month - a monthly FTE for a project of this "
                        "type, phase and scope in this period. Missing, it falls back to "
                        "1.00 and V-19 reports it, which degrades the month to its own "
                        "period weight. Omitting this term is what makes a re-derived "
                        "figure disagree with the application.",
        "period_weight": "ProjectPeriod.weight of the period containing the FIRST DAY of "
                         "the month, for the assignment's project. It ADJUSTS the "
                         "standard up or down for this particular study; it is not the "
                         "size on its own. A month in no period uses 1.00 and is reported "
                         "under V-12.",
        "month_run": "the part of the calendar month the PROJECT runs - the largest "
                     "coverage among that project-month's assignments. It scales the "
                     "demand, so a month the project only half occupies asks for half.",
        "role_factor": "RoleFactor.role_factor for (project_type, clinical_phase, "
                       "period_name, role_name). clinical_phase is null for 'Others' "
                       "projects. It DIVIDES the month's demand between the roles "
                       "actually staffed rather than adding to it. A missing factor is an "
                       "error under V-23 - the calculation would otherwise silently use "
                       "1.00.",
        "sharers": "how many people hold that role on that project in that month. The "
                   "role's factor is divided among them, so two people in one role each "
                   "claim half of it and the total is conserved; when one of them leaves, "
                   "the other returns to a full share by themselves, with nobody editing "
                   "anything.",
        "person_weight": "Assignment.person_weight, UNLESS a PersonPeriodWeight window "
                         "contains the first day of the month, in which case "
                         "weight_override REPLACES it. It does not multiply it. THEN, if a "
                         "PersonPeriodWeightAll row of the person contains the first day of "
                         "the month, it applies on top of that weight: set_to replaces it, "
                         "multiply_by multiplies it (0.5 = half time).",
        "coverage": "the fraction of that calendar month's days the ASSIGNMENT "
                          "actually spans, inclusive of both end dates: "
                          "(min(month_end, assign_end) - max(month_start, assign_start) "
                          "+ 1 days) / days_in_month.",
    },
    "assignment_window": "assign_start_date .. assign_end_date. An empty "
                         "assign_end_date means the project's end_date.",
    "aggregation": [
        "per project per month  - sum over that project's assignments",
        "per person per month   - sum over that person's assignments (this is what the "
        "over/under-allocation thresholds are compared against)",
        "per project per person per role per month - the finest cell the dashboard shows",
    ],
    "thresholds": "over_allocation_fte and under_allocation_fte are ABSOLUTE FTE figures. "
                  "They are NOT scaled by a person's capacity_fte (decision S2-01). "
                  "under_allocation_min_months consecutive months below the floor make a "
                  "run; a single low month is not flagged.",
    "rows_excluded": "an assignment whose project or person does not exist, or which has "
                     "no start date, contributes nothing and is reported instead.",
}

PERIOD_DERIVATION = {
    "when": "Only for a clinical-trial project (NewDrug CT / Biosimilar CT) that has NO "
            "rows on ProjectPeriod at all. Any period the file supplies is used as it "
            "stands - derivation never overrides typed data (REQ-CAL-13).",
    "requires": ["CTA submission", "final DB lock (or interim DB lock in its place)"],
    "if_missing": "V-16 error - the project has no periods and none can be computed.",
    "steps": [
        "Start-up starts the day after 'Protocol (v1)', or one month before "
        "'CTA submission' when there is no protocol date; never before the project start.",
        "Start-up ends at 'First SIV' (or 'FPI'), or four months after it began.",
        "'After Close-out (final)' opens only on an Inspection date AFTER the final DB "
        "lock. Earlier inspections are markers inside the existing periods (V-21).",
        "'Close-out (final)' starts three months before the final DB lock and runs to the "
        "day before period 7, or to the later of the DB lock and the project end.",
        "With an interim DB lock earlier than the final one, the conduct stretch splits: "
        "'Conduct (interim)' up to three months before the interim lock, "
        "'Close-out (interim)' to the interim lock, then 'Conduct (final)'.",
        "Without an interim lock there is one 'Conduct (final)' stretch.",
        "A period squeezed to nothing is omitted, and the remainder is renumbered from 1 "
        "(REQ-CAL-12, decision C-11).",
    ],
    "note": "'Others' projects are never derived. Enter their three periods "
            "(Planning / Develop / Close) and their weights directly.",
}

DATE_HANDLING = {
    "accepted": ["a real Excel date cell", "the text yyyy-mm-dd",
                 "yyyymmdd (20261130), as text or as a number - ISO 8601's basic form; "
                 "a day that does not exist is rejected"],
    "rejected": "any ambiguous format such as 03/04/2026. It is reported, never guessed at.",
    "excel_serial": "Serial day numbers are read against 1899-12-30, which reproduces "
                    "Excel's 1900 leap-year bug. Write 45658 for 2025-01-01.",
    "inclusive": "Every start/end pair in PRAP is INCLUSIVE of both endpoints.",
    "timezone": "All dates are handled as UTC calendar dates. There are no times.",
    "json": "In the JSON interchange format always write dates as the string yyyy-mm-dd.",
}

EDITING_CONTRACT = {
    "provisional_edits": "Every change made in the application is provisional. The file on "
                         "disk is never touched. 'Save' commits changes into the in-memory "
                         "model; 'Leave without change' reverts to the state at load.",
    "export_is_the_only_write": "The application writes nothing until Export. Export "
                                "produces a NEW file named <source>_<yyyy-mm-dd>, so the "
                                "source workbook is never overwritten.",
    "export_blocked_when": [
        "there are unsaved pending changes - press Save or Leave without change first",
        "a newly inserted row has no identifier, or has only its parent key filled in - "
        "such a row would be silently dropped on re-import",
    ],
    "identifier_edits_cascade": "Editing project_id, person_id or assignment_id rewrites "
                                "every row that references it (REQ-IMP-10).",
    "deletes_never_cascade": "Deleting a row is refused while anything still references it, "
                             "and the refusal names what does (V-17).",
    "derived_columns_are_not_edited": "total_period_months, Milestone.project_name and "
                                      "Assignment.person_name are recomputed on every load. "
                                      "A value in the file that disagrees is reported (V-13) "
                                      "and then overwritten. In the template these cells are "
                                      "locked and carry a comment.",
    "drafts": "A row inserted in the application is a draft until Save. Drafts are exempt "
              "from validation, because a half-typed row is incomplete rather than wrong.",
}

INTERCHANGE = {
    "purpose": "A plain-text form of the source workbook, so a program or an AI agent that "
               "cannot write .xlsx can still produce a file the application loads, and can "
               "read one without a spreadsheet library.",
    "media_type": "application/json",
    "extension": ".prap.json",
    "shape": {
        "prap_format": "prap-source-data  (constant - identifies the file)",
        "format_version": 1,
        "schema_version": "must equal the contract's schema_version",
        "sheets": "an object: sheet name -> array of row objects, keyed by column name. "
                  "Column order does not matter; unknown columns are rejected so a typo "
                  "cannot be mistaken for data.",
    },
    "example": {
        "prap_format": "prap-source-data",
        "format_version": 1,
        "schema_version": 5,
        "sheets": {
            "Project": [{"project_id": "PRJ-001", "project_name": "ONV-101 Phase 1",
                         "project_type": "NewDrug CT", "clinical_phase": "Phase 1",
                         "start_date": "2026-01-01", "end_date": "2028-06-30",
                         "status": "Active"}],
            "Assignment": [{"assignment_id": "ASG-001", "person_id": "PSN-001",
                            "project_id": "PRJ-001", "role_name": "Project oversight",
                            "assign_start_date": "2026-01-01", "person_weight": 0.2}],
        },
    },
    "round_trip": "xlsx -> json -> xlsx reproduces every cell. Proved on both worked "
                  "examples by tools/test_interop.py.",
    "converter": "python tools/prap_io.py to-json <file.xlsx> -o <file.prap.json> and "
                 "python tools/prap_io.py to-xlsx <file.prap.json> -o <file.xlsx>",
}

RECIPES = [
    {
        "task": "Draft a resource assignment for a project from its milestones",
        "when": "The user gives you a project - type, phase, dates, milestones - and asks "
                "who should work on it and how much.",
        "steps": [
            "Read the current workbook: python tools/prap_io.py to-json <file.xlsx> -o draft.prap.json",
            "Add the Project row. For a clinical trial, project_type, clinical_phase, "
            "project_category, start_date and end_date are all needed, or the project "
            "cannot be weighted (V-19, V-04).",
            "Add the Milestone rows. 'CTA submission' and a DB lock are what the period "
            "derivation hangs on (V-16); the other eight names are optional markers.",
            "Leave ProjectPeriod EMPTY for a clinical trial and let the application derive "
            "the seven periods. For an 'Others' project you must write Planning / Develop / "
            "Close yourself, with no gap and no overlap (V-06, V-12).",
            "Choose people from the Person sheet. For each, add ONE Assignment row per "
            "(person, project, role). role_name must exist in RoleFactor for that "
            "project_type (V-03); use nextKey-style ids - the smallest unused ASG-nnn.",
            "Set person_weight to the fraction of that person that goes to this project. "
            "Where the fraction changes for a stretch of months, add a PersonPeriodWeight "
            "window instead of a second assignment - the override REPLACES the weight for "
            "those months, and windows on one assignment must not overlap (V-06, V-24). "
            "Where the change is about the PERSON - part-time, a leave - add ONE "
            "PersonPeriodWeightAll row (multiply_by or set_to) instead of a window on every "
            "assignment (V-42).",
            "Check the draft: python tools/prap_io.py validate draft.prap.json",
            "Look at the load it produces: python tools/prap_io.py calculate draft.prap.json "
            "--by person. Keep every person-month between under_allocation_fte and "
            "over_allocation_fte; those are absolute FTE, not shares of capacity.",
            "Convert back and hand the workbook over: python tools/prap_io.py to-xlsx "
            "draft.prap.json -o <file>_draft.xlsx. Say which rows you added and why.",
        ],
        "do_not": [
            "do not invent role names, period names, systems or statuses - every one of "
            "them comes from the Lists sheet, and a value outside its list is reported (V-11)",
            "do not write the derived columns; they are recomputed and your value is discarded",
            "do not overwrite the user's source workbook - always deliver a new file",
        ],
    },
    {
        "task": "Level an over-allocated person",
        "when": "The dashboard flags a person above over_allocation_fte for some months.",
        "steps": [
            "python tools/prap_io.py calculate <file> --by person --flags shows every month "
            "over the ceiling and which projects make it up.",
            "Reduce person_weight on the least critical assignment, or add a "
            "PersonPeriodWeight window covering only the offending months.",
            "Re-run calculate. Moving load off one person usually pushes it onto another, "
            "so check the whole person list, not only the one you changed.",
        ],
        "do_not": ["do not shorten an assignment to hide load - that changes the plan, not "
                   "the demand. Say what you changed."],
    },
    {
        "task": "Answer a question about the data without changing it",
        "when": "The user asks who is on what, when a project peaks, where the gaps are.",
        "steps": [
            "python tools/prap_io.py to-json <file.xlsx> -o /tmp/read.prap.json, then read "
            "the JSON directly. It is the whole workbook as plain text.",
            "python tools/prap_io.py calculate <file> --by project|person [--from YYYY-MM "
            "--to YYYY-MM] gives the same monthly figures the dashboard draws.",
            "Quote figures as FTE to two decimals, and say which months you looked at.",
        ],
        "do_not": ["do not re-derive the formula yourself; use calculate, so your answer and "
                   "the dashboard cannot disagree"],
    },
    {
        "task": "Continue a plan somebody started inside the application",
        "when": "The user hands you a workbook they built by typing into PRAP rather than "
                "one exported from a system of record.",
        "steps": [
            "Check the reference tables FIRST: python tools/prap_io.py to-json <file.xlsx> "
            "-o plan.prap.json, then look at PeriodFTEStandard and RoleFactor. A plan "
            "started blank seeds every one of them at 1.00 with a note saying so.",
            "If they are still 1.00, say so before quoting any figure. Each project's "
            "month then reduces to its own period_weight x month_run, which is a real "
            "number but not a resourced estimate - the shape is the user's, the "
            "magnitude is a placeholder.",
            "Offer to fill them in from whatever the user can tell you about their own "
            "standards, one (type, phase, period) at a time. Do not invent them.",
            "Everything else is an ordinary workbook - the same schema, the same rules.",
        ],
        "do_not": ["do not treat a seeded 1.00 as a measured value, and do not quietly "
                   "replace it with a number of your own"],
    },
    {
        "task": "Prepare a workbook for someone to open in the application",
        "when": "You have produced or edited data and the user wants to look at it.",
        "steps": [
            "Validate first. A file with errors still loads, but the user meets a findings "
            "report before they see any numbers.",
            "Deliver the .xlsx. Tell the user to open app/PRAP.html in a browser and drop "
            "the file on it - nothing is uploaded, and the application needs no network.",
            "Say what you changed, in rows: 'added 4 Assignment rows, 1 PersonPeriodWeight "
            "window' beats 'updated the plan'.",
        ],
        "do_not": ["do not send a .prap.json to a person expecting a spreadsheet - convert "
                   "it to .xlsx first, unless they asked for the JSON"],
    },
    {
        "task": "Diagnose a plan, recommend changes, or answer a what-if question",
        "when": "You are handed the calculated-FTE export (or the source plan) and asked how "
                "healthy the assignments are, what to change, or what happens if something "
                "changes. docs/PRAP_AI_Analysis_Guide.md is the full method.",
        "steps": [
            "Score it in code: python tools/prap_analyze.py score <file> --out <dir>. It "
            "reads the export or a source plan and writes scorecard.json and scorecard.md - "
            "the 0-100 score, its five components with their inputs, the projects short, "
            "over or unallocated, the people over the ceiling, the next six months, and "
            "candidate moves with spare capacity.",
            "Explain the scorecard; do not recompute it. Every figure you quote must be in "
            "it or in the export, with the project, person and months it belongs to.",
            "For any change - a recommendation you want to stand behind, a new project, a "
            "person leaving - edit the SOURCE plan (prap_io.py to-json), validate it, and "
            "run python tools/prap_analyze.py compare <before> <after>. Report the change "
            "in score and in the rows it moved.",
        ],
        "do_not": ["do not add up Detail.demand_fte - it repeats the project's demand on "
                   "every person's row; use ProjectMonth.demand_fte",
                   "do not compute FTE yourself for a scenario - absorption, sharers, "
                   "rounding and manual scaling make that wrong; run the engine",
                   "do not present a candidate move as a result until compare has run on it"],
    },
]

VERIFICATION = {
    "validate a workbook (no browser)": "python tools/verify_source_workbook.py <file.xlsx>",
    "validate a draft in either format": "python tools/prap_io.py validate <file>",
    "documents against artifacts": "python tools/check_consistency.py",
    "calculation matches the reference implementation":
        "python tools/test_app.py  (drives the real application in a browser)",
    "JSON round-trip and cross-tool agreement": "python tools/test_interop.py",
    "scorecard identical from the export and from the source": "python tools/test_analyze.py",
    "row insert/delete/identity": "python tools/test_rows.py",
    "type-ahead value lists": "python tools/test_valuelist.py",
    "charts": "python tools/test_charts.py",
    "text contrast": "python tools/test_contrast.py",
}
