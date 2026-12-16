"""The bridge between a PRAP source workbook and plain text, for programs and AI agents.

The application reads .xlsx, which is a ZIP of XML. A language model cannot write one,
and most agent runtimes cannot read one without a spreadsheet library. That made every
artifact in this project opaque to anything except a human with Excel. This tool closes
that gap in four commands:

    python tools/prap_io.py to-json  <file.xlsx>       -o <file.prap.json>
    python tools/prap_io.py to-xlsx  <file.prap.json>  -o <file.xlsx>
    python tools/prap_io.py validate <file>            [--json]
    python tools/prap_io.py calculate <file> --by person|project|cell
                                             [--from YYYY-MM --to YYYY-MM] [--flags] [--json]

`validate` and `calculate` implement the same rules and the same formula as
app/PRAP.html, so an agent can check its own draft without a browser.
tools/test_interop.py proves the two agree - finding for finding and figure for figure -
on both worked examples. If they ever stop agreeing, that test fails.

The JSON form is described in docs/prap_contract.json under "interchange_format" and in
docs/PRAP_AI_Agent_Guide.md. It is the whole workbook as row objects keyed by column
name, with dates as yyyy-mm-dd strings.
"""

import argparse
import calendar
import json
import math
import re
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.utils import get_column_letter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_source_workbook as B                                      # noqa: E402

# Schema 13: milestone_highlight. The COLOUR WORD inside the value is what marks the
# timeline, so a team may write what their colour means - "Highlight (Red) - slipped" -
# and keep the colour. Mirrors hlToken() in src/core/03_parse.js; the two have to agree,
# because this file predicts what the application will report (V-37).
# Thirteen since R-64, read as a WORD (not inside a longer Latin-letter word), first one
# wins - exactly as HL_RE there.
HIGHLIGHT_WORDS = ["red", "orange", "yellow", "lime", "green", "teal", "cyan",
                   "blue", "navy", "purple", "magenta", "pink", "brown"]
HL_RE = re.compile(r"(?<![a-z])(%s)(?![a-z])" % "|".join(HIGHLIGHT_WORDS), re.I)


def hl_token(v):
    if v is None:
        return ""
    m = HL_RE.search(str(v))
    return m.group(1).lower() if m else ""


FORMAT_NAME = "prap-source-data"
FORMAT_VERSION = 1
SHEET_ORDER = list(B.SHEETS.keys())
HEADERS = {s: [c for c, _, _ in cols] for s, cols in B.SHEETS.items()}
DATE_COLS = {s: set(B.DATE_COLS.get(s, [])) for s in SHEET_ORDER}
NUM_COLS = {
    "Project": {"planned_member_count", "total_period_months"},
    "Milestone": {"milestone_seq"},
    "ProjectPeriod": {"period_seq", "weight"},
    "PeriodFTEStandard": {"standard_fte"},
    "RoleFactor": {"role_factor"},
    "Person": {"capacity_fte"},
    "Assignment": {"person_weight"},
    "PersonPeriodWeight": {"weight_override"},
    "PersonPeriodWeightAll": {"multiply_by", "set_to"},
    "ProjectAccess": set(),
    "MonthlyEstimate": {"fte"},
    "PeriodHighlight": set(),
    "PeriodRule": {"start_offset_days", "end_offset_days"},
    "IssueReview": {"gap_fte"},
    "Lists": set(), "Config": set(),
}
# Sheets a later schema added; a file written before one has none of what it holds,
# which is a complete plan. Mirrors LATER_SHEETS in src/core/03_parse.js.
LATER_SHEETS = {"MonthlyEstimate": 9, "PeriodHighlight": 15, "IssueReview": 16,
                "PeriodRule": 17, "PersonPeriodWeightAll": 19, "ProjectAccess": 20}

# R-84: the roles and states a user can have - fixed by the application, matched without
# regard to case or surrounding spaces. Mirrors APP_ROLES / USER_STATUSES in
# src/core/05_model.js.
APP_ROLES = ["App admin", "Manager", "Member (read-only)"]
USER_STATUSES = ["Active", "Inactivated"]


def canon_of(values, v):
    """'' for blank, the canonical spelling for a match, None for anything else."""
    if v is None or str(v).strip() == "":
        return ""
    t = str(v).strip().lower()
    return next((x for x in values if x.lower() == t), None)


def user_key(v):
    return "" if v is None else str(v).strip().lower()
class _ClinicalTypes:
    """Which project types are clinical trials.

    Schema 6 split 'Biosimilar CT' into '(Healthy)' and '(Patient)', and a fixed set of
    names would have to be edited by a programmer the next time a type is subdivided -
    for what is a change to a value list. So the question is asked of the NAME: anything
    beginning 'NewDrug CT' or 'Biosimilar CT' is a clinical trial and takes the seven
    clinical periods. `in` rather than a bare function so every call site reads as it
    did, and so this stays a mirror of the JavaScript rather than a variation on it.
    """

    PREFIXES = ("NewDrug CT", "Biosimilar CT")

    def __contains__(self, t):
        return str(t or "").startswith(self.PREFIXES)


CLINICAL_TYPES = _ClinicalTypes()

# Schema 6 retired this value. Named so a file carrying it gets a sentence saying what
# to do, rather than the generic "not a known value" - which is true, unhelpful, and
# identical to the message for a typo.
RETIRED_TYPES = {"Biosimilar CT": "Biosimilar CT (Healthy) or Biosimilar CT (Patient)"}

# Columns the schema RENAMED, and what they are now. A rename is the one schema change
# that loses data in silence - the old column is read into a key nothing looks at, the
# new one comes back empty, and every rule still passes.
RENAMED_COLS = {"Project": {"outsourcing_type": "outsourcing_scope_det"},   # schema 6 -> 7
                # schema 9 -> 10: it always held a monthly FTE, not a multiplier.
                "PeriodFTEStandard": {"weight": "standard_fte"}}

# Sheets the schema RENAMED. Same hazard one level up and worse: an unrecognised sheet is
# a lost TABLE, not a lost value, and the file is then refused for missing a sheet it
# actually has under its old name. schema 10 -> 11.
RENAMED_SHEETS = {"PeriodWeightStandard": "PeriodFTEStandard"}

ANY_SCOPE = ""


def scope_of(row):
    """A row's work scope, with an empty one meaning 'every scope' (schema 6)."""
    return str(row.get("work_scope_type") or "") if row else ANY_SCOPE


def std_weight(M, proj, period_name):
    """The standard MONTHLY FTE: this project's own scope first, then the any-scope row.
    One function, so the calculation and V-19 cannot disagree. The phase is nulled for a
    non-clinical type exactly as std_factor does it - see stdWeight() in 05_model.js."""
    ph = proj.get("clinical_phase") if proj.get("project_type") in CLINICAL_TYPES else None
    k = (proj.get("project_type"), ph)
    v = M.pws.get((*k, scope_of(proj), period_name))
    return M.pws.get((*k, ANY_SCOPE, period_name)) if v is None else v


def std_factor(M, proj, period_name, role_name):
    """The role factor, the same way."""
    ph = proj.get("clinical_phase") if proj.get("project_type") in CLINICAL_TYPES else None
    k = (proj.get("project_type"), ph)
    v = M.rf.get((*k, scope_of(proj), period_name, role_name))
    return M.rf.get((*k, ANY_SCOPE, period_name, role_name)) if v is None else v


def absorbed_into(M, proj, period_name, role_name):
    """Which absent roles land on this one, if nobody holds them (REQ-CAL-16).
    The same two-step as std_factor, so a mapping written once on the baseline row
    covers every scope exactly as a factor written once does."""
    ph = proj.get("clinical_phase") if proj.get("project_type") in CLINICAL_TYPES else None
    k = (proj.get("project_type"), ph)
    v = M.rf_absorb.get((*k, scope_of(proj), period_name, role_name))
    if v is None:
        v = M.rf_absorb.get((*k, ANY_SCOPE, period_name, role_name))
    return v or []
CLINICAL_PERIODS = ["Before-Start-up", "Start-up", "Conduct (interim)", "Close-out (interim)",
                    "Conduct (final)", "Close-out (final)", "After Close-out (final)"]
OTHER_PERIODS = ["Planning", "Develop", "Close"]

# V-14's ordering half. Stated as PAIRS, not as one chain, because the ten milestone
# names are not totally ordered in real trials: an INTERIM database lock is precisely the
# one taken while recruitment continues, so it may fall either side of LPI, and a chain
# would report every such trial. Only the pairs below are ordered by definition.
MILESTONE_ORDER = [
    ("Protocol (v1)", "CTA submission"),
    ("CTA submission", "First SIV"),
    ("First SIV", "FPI"),
    ("FPI", "LPI"),
    ("interim DB lock cut-off", "interim DB lock"),
    ("interim DB lock", "final DB lock"),
    ("final DB lock cut-off", "final DB lock"),
    ("CTA submission", "final DB lock"),
]
# The derivation hangs on these three; out of order between them is an error, because the
# periods it computes would be wrong rather than merely surprising.
DERIVATION_MILESTONES = {"CTA submission", "interim DB lock", "final DB lock"}


class Problem(Exception):
    """A file we refuse to read, as opposed to a finding about data we did read."""


def _key(row, col):
    """Whether a row carries its identifier. Blank means it is not a record yet."""
    v = row.get(col)
    return not (v is None or str(v).strip() == "")


def no_key(M, sheet, row, col, owns):
    M.add("error", "V-08", sheet, row["__row"],
          f"A row on {sheet} has no {col}. Nothing can reference it, its {owns} have "
          f"nothing to attach to, and it would be lost when the file is read back. "
          f"Fill in {col} or delete the row.")


# =============================================================== 1. reading
def _as_date(v, where):
    if v is None or v == "":
        return None
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    if isinstance(v, (int, float)):
        # yyyymmdd typed as a number (R-75): eight digits, which no Excel serial reaches -
        # 9999-12-31 is 2958465.
        if float(v).is_integer() and 10_000_000 <= v < 100_000_000:
            return _basic_date(str(int(v)), where)
        return date(1899, 12, 30) + timedelta(days=int(round(v)))   # Excel serial, 1900 bug
    s = str(v).strip()
    if re.fullmatch(r"[1-9]\d{7}", s):                  # yyyymmdd, ISO 8601's basic form
        return _basic_date(s, where)
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except ValueError:
        raise Problem(f"{where}: '{s}' is not a date. Write yyyy-mm-dd or yyyymmdd - an "
                      f"ambiguous format such as 03/04/2026 is never guessed at.")


def _basic_date(s, where):
    """yyyymmdd - 20261130 is 30 November 2026. A day that does not exist is not a date."""
    try:
        return date(int(s[:4]), int(s[4:6]), int(s[6:]))
    except ValueError:
        raise Problem(f"{where}: '{s}' is not a date - there is no such day.")


def _as_num(v):
    if v is None or v == "":
        return None
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).strip())
    except ValueError:
        return None


def _coerce(sheet, rows):
    out = []
    for i, r in enumerate(rows, start=2):
        rec = {}
        for col, v in r.items():
            if isinstance(v, str):
                v = v.strip() or None
            if col in DATE_COLS[sheet]:
                v = _as_date(v, f"{sheet} row {i}, {col}")
            elif col in NUM_COLS[sheet]:
                v = _as_num(v)
            rec[col] = v
        rec["__row"] = i
        out.append(rec)
    return out


def read_xlsx(path):
    """Workbook -> {sheet: [row dict]}. Blank rows are skipped, as the application does."""
    wb = load_workbook(path, data_only=True)
    # MonthlyEstimate arrived at schema 9; a file written before it simply carries no
    # manual figures, and refusing it would gain nothing. Every other sheet IS the plan.
    # Which worksheet answers to each current sheet name - itself, or the name it used
    # to have. Resolved once, so the missing-sheet check below and the read that follows
    # cannot disagree about whether a sheet is present.
    actual = {}
    for s in SHEET_ORDER:
        if s in wb.sheetnames:
            actual[s] = s
        else:
            was = next((w for w, now in RENAMED_SHEETS.items()
                        if now == s and w in wb.sheetnames), None)
            if was:
                actual[s] = was
    missing = [s for s in SHEET_ORDER
               if s not in actual and s not in LATER_SHEETS]
    if missing:
        raise Problem(f"{Path(path).name}: sheet(s) not found: {', '.join(missing)}. "
                      f"Compare the file against templates/PRAP_SourceData_Template_"
                      f"v{B.TEMPLATE_VERSION}.xlsx.")
    sheets = {}
    for s in SHEET_ORDER:
        if s not in actual:
            sheets[s] = []
            continue
        ws = wb[actual[s]]
        renamed = RENAMED_COLS.get(s, {})
        hdr = [renamed.get(c.value, c.value) for c in ws[1]]
        rows = []
        for raw in ws.iter_rows(min_row=2, values_only=True):
            if all(v is None or v == "" for v in raw):
                continue
            rows.append({h: v for h, v in zip(hdr, raw) if h})
        sheets[s] = _coerce(s, rows)
    return sheets


def read_json(path):
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    if doc.get("prap_format") != FORMAT_NAME:
        raise Problem(f"{Path(path).name}: not a PRAP interchange file — expected "
                      f'"prap_format": "{FORMAT_NAME}".')
    if doc.get("format_version") != FORMAT_VERSION:
        raise Problem(f"{Path(path).name}: format_version {doc.get('format_version')!r}; "
                      f"this build writes and reads {FORMAT_VERSION}.")
    src = doc.get("sheets") or {}
    for was, now in RENAMED_SHEETS.items():
        if was in src and now not in src:
            src[now] = src.pop(was)
    # MonthlyEstimate arrived at schema 9, and a file written before it carries no manual
    # figures - a complete plan, not a broken one. The same tolerance read_xlsx extends,
    # for the same reason. Every other sheet has always been there and is still required.
    missing = [s for s in SHEET_ORDER if s not in src and s not in LATER_SHEETS]
    if missing:
        raise Problem(f"{Path(path).name}: sheets missing: {', '.join(missing)}. All "
                      f"{len(SHEET_ORDER)} must be present, even if empty.")
    sheets = {}
    for s in SHEET_ORDER:
        rows = src.get(s) or []
        renamed = RENAMED_COLS.get(s, {})
        for r in rows:
            for was, now in renamed.items():
                if was in r:
                    r.setdefault(now, r[was])
                    del r[was]
        for i, r in enumerate(rows, start=1):
            # A column name that is not in the schema is refused rather than ignored: a
            # typo silently dropped is a value the user believes they supplied.
            bad = [k for k in r if k not in HEADERS[s]]
            if bad:
                raise Problem(f"{Path(path).name}: {s} row {i} has unknown column(s) "
                              f"{', '.join(sorted(bad))}. Valid: {', '.join(HEADERS[s])}.")
        sheets[s] = _coerce(s, [dict(r) for r in rows])
    return sheets


def read_any(path):
    p = Path(path)
    if p.suffix.lower() == ".json":
        return read_json(p)
    if p.suffix.lower() in (".xlsx", ".xlsm"):
        return read_xlsx(p)
    raise Problem(f"{p.name}: expected .xlsx or .prap.json.")


# =============================================================== 2. writing
def _plain(v):
    if isinstance(v, datetime):
        v = v.date()
    if isinstance(v, date):
        return v.isoformat()
    if isinstance(v, float) and v.is_integer():
        return int(v)
    return v


def to_json_doc(sheets):
    out = {}
    for s in SHEET_ORDER:
        rows = []
        for r in sheets[s]:
            rec = {}
            for col in HEADERS[s]:
                v = _plain(r.get(col))
                if v is not None and v != "":
                    rec[col] = v
            rows.append(rec)
        out[s] = rows
    return {
        "prap_format": FORMAT_NAME,
        "format_version": FORMAT_VERSION,
        "schema_version": B.SCHEMA_VERSION,
        "$comment": "PRAP source data as plain text. Load into app/PRAP.html directly, or "
                    "convert with tools/prap_io.py. Dates are yyyy-mm-dd. Column meanings "
                    "and rules: docs/prap_contract.json.",
        "sheets": out,
    }


def write_json(sheets, path):
    Path(path).write_text(json.dumps(to_json_doc(sheets), indent=1, ensure_ascii=False) + "\n",
                          encoding="utf-8")


def write_xlsx(sheets, path):
    """A minimal, unstyled workbook with the schema's sheets and column order.

    Deliberately not the styled template: this is a data carrier, and the application
    reads only the values. Dates are written as real dates so Excel shows them as dates.
    """
    wb = Workbook()
    wb.remove(wb.active)
    for s in SHEET_ORDER:
        ws = wb.create_sheet(s)
        ws.append(HEADERS[s])
        for r in sheets[s]:
            ws.append([r.get(c) for c in HEADERS[s]])
        for col in DATE_COLS[s]:
            i = HEADERS[s].index(col) + 1
            for cell in ws[get_column_letter(i)][1:]:
                cell.number_format = "yyyy-mm-dd"
        ws.freeze_panes = "A2"
    wb.save(path)


# =============================================================== 3. the model
def month_key(y, m):
    return y * 12 + m


def iso_month(k):
    """isoOf() in core/06_calculate.js. A finding that names a month must name it the
    way a reader writes it; the internal key is an integer and means nothing to them."""
    return f"{k // 12}-{k % 12 + 1:02d}"


def key_label(k):
    return f"{calendar.month_abbr[k % 12 + 1]} {k // 12}"


def key_ym(k):
    return k // 12, k % 12 + 1


def parse_ym(s):
    y, m = s.split("-")
    return month_key(int(y), int(m) - 1)


def months_between(a, b):
    y, m = a.year, a.month
    while (y, m) <= (b.year, b.month):
        yield y, m
        m += 1
        if m == 13:
            y, m = y + 1, 1


def coverage(y, m, s, e):
    days = calendar.monthrange(y, m)[1]
    lo, hi = max(date(y, m, 1), s), min(date(y, m, days), e)
    return 0.0 if hi < lo else ((hi - lo).days + 1) / days


def add_months(d, n):
    y, m = d.year, d.month + n
    y += (m - 1) // 12
    m = (m - 1) % 12 + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def derive_periods(proj, ms):
    """The clinical period derivation, identical to derivePeriods() in the application."""
    get = lambda n: (ms.get(n) or [None])[0]                            # noqa: E731
    protocol, cta = get("Protocol (v1)"), get("CTA submission")
    siv = get("First SIV") or get("FPI")
    idbl = get("interim DB lock")
    fdbl = get("final DB lock") or idbl
    if not cta or not fdbl:
        return None
    # The project's own dates are OPTIONAL here, and a blank one is not an error - see
    # the long note in derivePeriods() in src/core/04_derive.js. Both are floors and
    # nothing more; absent, the milestones alone describe the run.
    start, end = proj.get("start_date"), proj.get("end_date")
    su_s0 = (protocol + timedelta(days=1)) if protocol else add_months(cta, -1)
    su_s = max(su_s0, start) if start else su_s0
    su_e = siv if (siv and siv >= su_s) else add_months(su_s, 4) - timedelta(days=1)
    later = [d for d in (ms.get("Inspection") or []) if d > fdbl]
    p7_s = min(later) if later else None
    p7_e = (max(max(later), end) if end else max(later)) if later else None
    cof_s = add_months(fdbl, -3)
    cof_e = (p7_s - timedelta(days=1)) if p7_s else (max(fdbl, end) if end else fdbl)
    segs = []
    if start and su_s > start:
        segs.append(["Before-Start-up", start, su_s - timedelta(days=1)])
    segs.append(["Start-up", su_s, su_e])
    if idbl and idbl < fdbl:
        coi_s = add_months(idbl, -3)
        segs.append(["Conduct (interim)", su_e + timedelta(days=1), coi_s - timedelta(days=1)])
        segs.append(["Close-out (interim)", coi_s, idbl])
        cof_s = max(cof_s, idbl + timedelta(days=1))
        segs.append(["Conduct (final)", idbl + timedelta(days=1), cof_s - timedelta(days=1)])
    else:
        segs.append(["Conduct (final)", su_e + timedelta(days=1), cof_s - timedelta(days=1)])
    segs.append(["Close-out (final)", cof_s, cof_e])
    if p7_s:
        segs.append(["After Close-out (final)", p7_s, p7_e])
    kept = [s for s in segs if s[2] >= s[1]]
    return [{"period_name": n, "period_seq": i + 1, "period_start": s, "period_end": e,
             "__derived": True} for i, (n, s, e) in enumerate(kept)]


CLINICAL_PERIODS = ["Before-Start-up", "Start-up", "Conduct (interim)", "Close-out (interim)",
                    "Conduct (final)", "Close-out (final)", "After Close-out (final)"]
OTHER_PERIODS = ["Planning", "Develop", "Close"]


def periods_by_date(segs, dated_only=True):
    """A project's periods in the order they RUN - by start date, then end date, then
    period_seq (R-83). Mirrors periodsByDate() in src/core/05_model.js. period_seq orders
    a table's rows; a period added after the others gets the next number whenever it runs.
    With `dated_only`, the rows carrying both dates; otherwise every row, undated last."""
    far = date.max

    def key(s):
        st, en = s.get("period_start"), s.get("period_end")
        seq = s.get("period_seq")
        return (st if isinstance(st, date) else far, en if isinstance(en, date) else far,
                seq if isinstance(seq, (int, float)) else 0)
    rows = [s for s in (segs or []) if not dated_only
            or (isinstance(s.get("period_start"), date) and isinstance(s.get("period_end"), date))]
    return sorted(rows, key=key)


def period_order(lists, ptype):
    """The periods of a type in the order a project lives through them - the plan's own
    list where it has one. Mirrors periodOrder() in src/core/04_derive.js."""
    own = lists.get("period_name_clinical" if ptype in CLINICAL_TYPES else "period_name_others")
    if own:
        return [str(x) for x in own]
    return CLINICAL_PERIODS if ptype in CLINICAL_TYPES else OTHER_PERIODS


def rules_for(M, ptype):
    """The rules a project of this type is derived by, or None - mirrors rulesFor() in
    src/core/04_derive.js. A type that follows another (same_as_type, schema 18, R-71)
    has that type's rules, followed as far as the links go, with its own row for a period
    in place of the other type's; a rule inherited for a period this type does not have is
    not taken. Each row is returned as written, so its project_type says whose it is."""
    rows, have, order = [], set(), period_order(M.lists, ptype)
    t, seen = ptype, set()
    while t and t not in seen:
        seen.add(t)
        for r in M.period_rules.get(t, []):
            p = r.get("period_name")
            if p in have or (t != ptype and p not in order):
                continue
            have.add(p)
            rows.append(r)
        t = M.period_rule_link.get(t)
    return rows or None


def derive_by_rule(proj, ms, rules, order):
    """Periods by the plan's own rules (schema 17, R-70), identical to deriveByRule() in
    src/core/04_derive.js: each date a milestone plus or minus days; a period with neither
    milestone recorded is left out; a missing date follows its neighbours - the day after
    the previous period ends, the day before the next one starts, the project's own dates
    at either end - and a boundary unknown from both sides is put halfway. Returns the
    periods, or None where nothing could be placed."""
    one = timedelta(days=1)

    def days(v):
        n = _as_num(v)
        return 0 if n is None else int(round(n))

    def rank(n):
        return order.index(n) if n in order else len(order)

    segs = []
    for r in sorted(rules, key=lambda r: (rank(r.get("period_name")), r.get("__row") or 0)):
        sm, em = r.get("start_milestone") or None, r.get("end_milestone") or None
        sd = ms.get(sm)[0] if sm and ms.get(sm) else None
        ed = ms.get(em)[-1] if em and ms.get(em) else None
        if not sd and not ed:
            continue
        segs.append({"name": r.get("period_name"),
                     "start": sd + timedelta(days=days(r.get("start_offset_days"))) if sd else None,
                     "end": ed + timedelta(days=days(r.get("end_offset_days"))) if ed else None})
    if not segs:
        return None
    if not segs[0]["start"] and proj.get("start_date"):
        segs[0]["start"] = proj["start_date"]
    if not segs[-1]["end"] and proj.get("end_date"):
        segs[-1]["end"] = proj["end_date"]
    moved = True
    while moved:
        moved = False
        for i in range(1, len(segs)):
            if not segs[i]["start"] and segs[i - 1]["end"]:
                segs[i]["start"] = segs[i - 1]["end"] + one
                moved = True
        for i in range(len(segs) - 2, -1, -1):
            if not segs[i]["end"] and segs[i + 1]["start"]:
                segs[i]["end"] = segs[i + 1]["start"] - one
                moved = True
        if moved:
            continue
        for i in range(len(segs) - 1):
            a, b = segs[i], segs[i + 1]
            if not a["end"] and not b["start"] and a["start"] and b["end"] and b["end"] >= a["start"]:
                a["end"] = a["start"] + timedelta(days=((b["end"] - a["start"]).days) // 2)
                b["start"] = a["end"] + one
                moved = True
    kept = [g for g in segs if g["start"] and g["end"] and g["end"] >= g["start"]]
    if not kept:
        return None
    return [{"period_name": g["name"], "period_seq": i + 1, "period_start": g["start"],
             "period_end": g["end"], "__derived": True} for i, g in enumerate(kept)]


class Model:
    def __init__(self, sheets):
        self.raw = sheets
        self.findings = []
        self.lists = defaultdict(list)
        for r in sheets["Lists"]:
            if r.get("list_name"):
                self.lists[r["list_name"]].append(r.get("value"))
        self.config = {r["parameter"]: r.get("value")
                       for r in sheets["Config"] if r.get("parameter")}
        def cfg(k, d):
            """A Config value, or the default if it is absent or unreadable.

            Written out rather than left as a one-liner because the one-liner ended
            in `or d`, which treats a legitimate ZERO as a missing value - so a
            setting deliberately turned off silently came back on. It cost nothing
            while every setting was a positive threshold, and became a real defect
            the moment one of them was a switch.
            """
            v = _as_num(self.config.get(k))
            return d if v is None else v
        self.OVER = cfg("over_allocation_fte", 1.50)
        self.UNDER = cfg("under_allocation_fte", 0.60)
        self.MINM = int(cfg("under_allocation_min_months", 3))
        self.HOURS = cfg("fte_hours_per_month", 160)
        # Whether the role factor is divided between the people sharing a role. A
        # setting rather than a constant because it changes every figure a shared role
        # ever produced, and somebody comparing this month's report with last year's
        # needs to be able to turn it off and see where the difference came from.
        self.SPLIT = cfg("split_shared_role_fte", 1) != 0
        self.ABSORB = cfg("absorb_unstaffed_role_factor", 1) != 0

        # V-30: a setting the file does not carry at all. Every one of these is read
        # through cfg(), which falls back to the figure below - so a missing row breaks
        # nothing, and that is the danger: the value in force becomes the program's
        # rather than the plan's, and the plan no longer records what it was.
        defaults = [("over_allocation_fte", 1.50, "the over-allocation threshold"),
                    ("under_allocation_fte", 0.60, "the under-allocation floor"),
                    ("under_allocation_min_months", 3,
                     "months below the floor before a run is reported"),
                    ("fte_hours_per_month", 160, "hours equal to 1.00 FTE"),
                    ("default_horizon_months", 24, "months shown after the current month when the dashboard opens"),
                    ("capacity_unit", "FTE", "the display unit"),
                    ("split_shared_role_fte", 1,
                     "whether a shared role's factor is divided (REQ-CAL-14)"),
                    ("absorb_unstaffed_role_factor", 1,
                     "whether an unstaffed role's factor is absorbed (REQ-CAL-16)")]
        absent = [d for d in defaults
                  if self.config.get(d[0]) is None or self.config.get(d[0]) == ""]
        if absent:
            self.add("information", "V-30", "Config", "",
                     "Config has no row for "
                     + ", ".join(k for k, _, _ in absent)
                     + ". The application is using its built-in default"
                     + ("" if len(absent) == 1 else "s") + ": "
                     + "; ".join(f"{k} = {v} ({what})" for k, v, what in absent)
                     + ". Nothing is wrong with the file - but the value in force is the "
                       "program's, not the plan's, and the plan no longer records what it "
                       "was. Add the row back to state it explicitly.")

        sv = _as_num(self.config.get("schema_version"))
        if sv is None:
            self.add("warning", "V-09", "Config", "", "No schema_version in Config.")
        elif int(sv) != B.SCHEMA_VERSION:
            self.add("warning", "V-09", "Config", "",
                     f"This file is schema version {int(sv)}; this build expects "
                     f"{B.SCHEMA_VERSION}.")

        self.projects, self.people = {}, {}
        for p in sheets["Project"]:
            # A row with no identifier is not a record: nothing can reference it, its
            # children have nothing to attach to, and it cannot survive a round trip.
            # Indexing it anyway is what let the application believe in a project called
            # "null" and then hide every real row behind it.
            if not _key(p, "project_id"):
                no_key(self, "Project", p, "project_id", "milestones and periods")
                continue
            if p.get("project_id") in self.projects:
                self.add("error", "V-08", "Project", p["__row"],
                         f"project_id {p['project_id']} appears more than once.")
            self.projects[p.get("project_id")] = p
        for p in sheets["Person"]:
            if not _key(p, "person_id"):
                no_key(self, "Person", p, "person_id", "assignments")
                continue
            if p.get("person_id") in self.people:
                self.add("error", "V-08", "Person", p["__row"],
                         f"person_id {p['person_id']} appears more than once.")
            self.people[p.get("person_id")] = p

        self.milestones = defaultdict(lambda: defaultdict(list))
        for m in sheets["Milestone"]:
            if m.get("project_id") and m.get("milestone_name") and m.get("milestone_date"):
                self.milestones[m["project_id"]][m["milestone_name"]].append(m["milestone_date"])
        for pid in self.milestones:
            for n in self.milestones[pid]:
                self.milestones[pid][n].sort()

        # Schema 6: both standards tables are keyed on the work scope as well, and a
        # row with an EMPTY scope applies to every scope.
        self.pws = {(r.get("project_type"), r.get("clinical_phase"), scope_of(r),
                     r.get("period_name")): _as_num(r.get("standard_fte"))
                    for r in sheets["PeriodFTEStandard"]}
        self.rf, self.rf_roles = {}, defaultdict(set)
        # Indexed by the ABSORBING role, because that is the question the calculation
        # asks: standing on the lead data manager, which absent roles land on me?
        self.rf_absorb = defaultdict(list)
        for r in sheets["RoleFactor"]:
            self.rf[(r.get("project_type"), r.get("clinical_phase"), scope_of(r),
                     r.get("period_name"), r.get("role_name"))] = _as_num(r.get("role_factor"))
            self.rf_roles[r.get("project_type")].add(r.get("role_name"))
            if r.get("absorbed_by"):
                self.rf_absorb[(r.get("project_type"), r.get("clinical_phase"),
                                scope_of(r), r.get("period_name"),
                                r["absorbed_by"])].append(r.get("role_name"))

        # Schema 17 (R-70): how periods are derived, by project type; first row wins.
        # Schema 18 (R-71): a row with a type, no period and a type in same_as_type makes
        # the first type follow the second's rules; the first such row is the one used,
        # and a type on a circle of them is taken off it.
        self.period_rules = defaultdict(list)
        self.period_rule_link = {}
        for r in sheets.get("PeriodRule", []) or []:
            t, p = r.get("project_type"), r.get("period_name")
            if not t:
                continue
            if not p:
                if r.get("same_as_type") and t not in self.period_rule_link:
                    self.period_rule_link[t] = r["same_as_type"]
                continue
            if not any(x.get("period_name") == p for x in self.period_rules[t]):
                self.period_rules[t].append(r)
        self.period_rule_circle = set()
        for t in list(self.period_rule_link):
            u, seen = self.period_rule_link[t], {t}
            while u:
                if u == t:
                    self.period_rule_circle.add(t)
                    break
                if u in seen:
                    break
                seen.add(u)
                u = self.period_rule_link.get(u)
        for t in self.period_rule_circle:
            del self.period_rule_link[t]

        self.periods = defaultdict(list)
        for r in sheets["ProjectPeriod"]:
            self.periods[r.get("project_id")].append(r)
        for pid, proj in self.projects.items():
            ruled = rules_for(self, proj.get("project_type"))
            if pid not in self.periods and (proj.get("project_type") in CLINICAL_TYPES or ruled):
                got = (derive_by_rule(proj, self.milestones.get(pid, {}), ruled,
                                      period_order(self.lists, proj.get("project_type")))
                       if ruled else derive_periods(proj, self.milestones.get(pid, {})))
                if got:
                    for d in got:
                        d["project_id"] = pid
                        w = std_weight(self, proj, d["period_name"])
                        d["weight"] = 1.00 if w is None else w
                    self.periods[pid] = got
                elif ruled:
                    self.add("error", "V-16", "Project", proj.get("__row", ""),
                             f"Project {pid} has no periods and cannot derive them by the "
                             f"rules for '{proj.get('project_type')}' - none of the milestones "
                             f"they count from is recorded for it.")
                else:
                    self.add("error", "V-16", "Project", proj.get("__row", ""),
                             f"Project {pid} has no periods and cannot derive them - it is "
                             f"missing CTA submission or a DB lock.")
        # In the order they run (R-83), as the browser holds them: by start, end, period_seq.
        for pid in self.periods:
            self.periods[pid] = periods_by_date(self.periods[pid], dated_only=False)

        # Manual monthly figures (REQ-CAL-18). A workbook written before schema 9 has no
        # MonthlyEstimate sheet at all, which simply means it carries none.
        self.manual = {}
        for r in sheets.get("MonthlyEstimate", []) or []:
            if not r.get("scope") or not r.get("ref_id") or not r.get("month"):
                continue
            k = f"{r['scope']}|{r['ref_id']}|{r['month']}"
            self.manual[k] = _as_num(r.get("fte"))

        self.ppw = defaultdict(list)
        for w in sheets["PersonPeriodWeight"]:
            self.ppw[w.get("assignment_id")].append(w)
        self.ppw_all = defaultdict(list)      # filled by validate() with the rows that apply
        self.assignments = []
        validate(self)
        recompute_derived(self)
        # V-23 is a consequence of the arithmetic, so the model is not fully described
        # until the arithmetic has run. Cheap, and it keeps `prap_io validate` telling
        # an agent exactly what the application will show.
        calculate(self)

    def is_manual(self, scope, ref):
        if scope == "project":
            row = self.projects.get(ref)
        else:
            row = next((a for a in self.raw.get("Assignment", [])
                        if a.get("assignment_id") == ref), None)
        return str((row or {}).get("estimation_type") or "").strip().lower() == "manual"

    def add(self, sev, rule, sheet, row, msg):
        self.findings.append({"sev": sev, "rule": rule, "sheet": sheet,
                              "row": row, "msg": msg})


def recompute_derived(M):
    for m in M.raw["Milestone"]:
        master = (M.projects.get(m.get("project_id")) or {}).get("project_name")
        if m.get("project_name") and master and m["project_name"] != master:
            M.add("warning", "V-13", "Milestone", m["__row"],
                  f"Milestone row {m['__row']} records project_name "
                  f"'{m['project_name']}' but {m['project_id']} is '{master}'.")
        m["project_name"] = master
    for a in M.raw["Assignment"]:
        a["person_name"] = (M.people.get(a.get("person_id")) or {}).get("person_name")
    for p in M.raw["Project"]:
        if p.get("start_date") and p.get("end_date"):
            p["total_period_months"] = ((p["end_date"].year - p["start_date"].year) * 12
                                        + p["end_date"].month - p["start_date"].month + 1)


# --------------------------------------------- what an error is allowed to do
# Severity says how wrong something is; the CLASS says what an application may do about
# it. The register lives in the development plan and the same three answers are used by
# the browser (RULE_CLASS in core/05_model.js), so a program written against this file
# can tell a user which of their errors will stop them.
#
#   must         wrong with the row itself - refused
#   conditional  the row is sound, something it depends on is missing - the application
#                asks, and the user may keep it
#   incomplete   the row is still being built - reported, never questioned
RULE_CLASS = {"V-03": "conditional", "V-23": "conditional", "V-15": "conditional",
              "V-31": "conditional",
              "V-12": "incomplete", "V-16": "incomplete",
              "V-32": "incomplete", "V-36": "incomplete"}       # V-32 from R-83


def rule_class(rule):
    return RULE_CLASS.get(rule, "must")


def refuses(f):
    return f["sev"] in ("error", "fatal") and rule_class(f["rule"]) == "must"


# The list-typed columns of a project that V-11 checks (R-87: all of them).
V11_PROJECT_COLS = (("project_type", "project_type"), ("work_scope_type", "work_scope_type"),
                    ("status", "project_status"), ("clinical_phase", "clinical_phase"),
                    ("EDC_setup", "setup_party"), ("DataReviewSystem_setup", "setup_party"),
                    ("RBQM_setup", "setup_party"), ("DM_conduct", "setup_party"),
                    ("EDC_system", "EDC_system"), ("DataReviewSystem", "DataReviewSystem"),
                    ("RBQM_system", "RBQM_system"))


def periods_entered(M, pid):
    """A project's periods are its entered rows where it has any (R-87)."""
    return any(not s.get("__derived") for s in (M.periods.get(pid) or []))


def validate(M):
    for pid, p in M.projects.items():
        is_ct = p.get("project_type") in CLINICAL_TYPES
        if p.get("start_date") and p.get("end_date") and p["end_date"] < p["start_date"]:
            M.add("error", "V-05", "Project", p["__row"],
                  f"Project {pid}: end_date {p['end_date']} is before start_date "
                  f"{p['start_date']}.")
        if is_ct and not p.get("project_category"):
            M.add("warning", "V-04", "Project", p["__row"],
                  f"Project {pid} is a clinical trial with no product category.")
        if is_ct and not p.get("clinical_phase"):
            M.add("error", "V-19", "Project", p["__row"],
                  f"Project {pid} is a clinical trial with no clinical_phase.")
        if is_ct:
            # R-87: the four set-up values the rule names - DM_conduct was not checked.
            for c in ("EDC_setup", "DataReviewSystem_setup", "RBQM_setup", "DM_conduct"):
                if p.get(c) is None:
                    M.add("warning", "V-10", "Project", p["__row"],
                          f"Project {pid} has no {c} recorded.")
        # R-87: every list-typed column of a project, as the browser checks them.
        for col, lst in V11_PROJECT_COLS:
            v = p.get(col)
            if v and M.lists.get(lst) and v not in M.lists[lst]:
                M.add("warning", "V-11", "Project", p["__row"],
                      f"Project {pid}: {col} '{v}' is not a known value.")
        # V-26: the value schema 6 retired. Only the user knows whether a biosimilar
        # trial ran in healthy volunteers or in patients, so it is reported rather than
        # guessed at - a wrong guess puts a wrong weight on real work.
        if p.get("project_type") in RETIRED_TYPES:
            M.add("error", "V-26", "Project", p["__row"],
                  f"Project {pid}: project_type '{p['project_type']}' was split in schema 6. "
                  f"Change it to {RETIRED_TYPES[p['project_type']]}.")

    # V-37: a highlight nobody can draw - a value with no colour word in it leaves the
    # milestone unmarked, which looks exactly like forgetting to mark it.
    for m in M.raw.get("Milestone", []):
        v = m.get("milestone_highlight")
        if v is None or str(v).strip() == "" or hl_token(v):
            continue
        offered = ", ".join(M.lists.get("milestone_highlight", []))
        M.add("warning", "V-37", "Milestone", m.get("__row", ""),
              f"Project {m.get('project_id')}: milestone_highlight '{v}' names no colour this "
              f"application can draw, so '{m.get('milestone_name')}' is left unmarked. "
              + (f"Valid: {offered}." if offered
                 else f"Expected one of: {', '.join(HIGHLIGHT_WORDS)}."))

    # V-39: a default period colour that cannot be applied (schema 15) - no colour word,
    # a name given twice, or a name neither period list knows. Mirrors core/05_model.js.
    known = set(M.lists.get("period_name_clinical", [])) | set(M.lists.get("period_name_others", []))
    seen = set()
    for r in M.raw.get("PeriodHighlight", []) or []:
        pn = r.get("period_name")
        if not pn:
            continue
        if pn in seen:
            M.add("warning", "V-39", "PeriodHighlight", r.get("__row", ""),
                  f"'{pn}' has more than one default colour; the first row is used and "
                  f"this one is ignored.")
        seen.add(pn)
        # R-87: a period the lists do not name may still be a project's (R-76) - and is drawn.
        if known and pn not in known and not any(x.get("period_name") == pn
                                                 for ss in M.periods.values() for x in ss):
            M.add("warning", "V-39", "PeriodHighlight", r.get("__row", ""),
                  f"'{pn}' is not a period name in either period list, and no project has a "
                  f"period of that name, so its colour is never drawn.")
        v = r.get("period_highlight")
        if v is not None and str(v).strip() != "" and not hl_token(v):
            offered = ", ".join(M.lists.get("period_highlight", []))
            M.add("warning", "V-39", "PeriodHighlight", r.get("__row", ""),
                  f"period_highlight '{v}' for '{pn}' names no colour this application "
                  f"can draw, so that period is drawn gray. "
                  + (f"Valid: {offered}." if offered
                     else f"Expected one of: {', '.join(HIGHLIGHT_WORDS)}."))

    # V-41: a period derivation rule that cannot do what it says (schema 17, R-70) -
    # given twice, for a period its type does not have, for a type the plan does not list,
    # from a milestone not in the list, or days with no milestone. Mirrors core/05_model.js.
    seen, linked, types = set(), {}, M.lists.get("project_type", [])
    mlist = M.lists.get("milestone_name", [])
    for r in M.raw.get("PeriodRule", []) or []:
        t, p, to = r.get("project_type"), r.get("period_name"), r.get("same_as_type")
        if not t and not p and not to:
            continue
        # Schema 18 (R-71): a type following another's rules, where nothing is at the end.
        if t and not p and to:
            who = f"'{t}' follows the derivation rules of '{to}'"
            row = r.get("__row", "")
            if t in linked:
                M.add("warning", "V-41", "PeriodRule", row,
                      f"{who} - but a row above already says which type '{t}' follows "
                      f"('{linked[t]}'); that one is used and this row is ignored.")
                continue
            linked[t] = to
            if types and t not in types:
                M.add("warning", "V-41", "PeriodRule", row,
                      f"{who}: '{t}' is not a project type in the list.")
            if t == to:
                M.add("warning", "V-41", "PeriodRule", row,
                      f"{who} - itself, so there is nothing to follow and the row is ignored.")
            elif t in M.period_rule_circle:
                M.add("warning", "V-41", "PeriodRule", row,
                      f"{who}, which comes back round to '{t}' - a circle has no rules at "
                      f"the end of it, so this link is not followed.")
            else:
                if types and to not in types:
                    M.add("warning", "V-41", "PeriodRule", row,
                          f"{who}: '{to}' is not a project type in the list.")
                theirs = rules_for(M, to)
                order = period_order(M.lists, t)
                if not theirs:
                    M.add("warning", "V-41", "PeriodRule", row,
                          f"{who}, which has no rules - so the link adds nothing.")
                elif not any(x.get("period_name") in order for x in theirs):
                    M.add("warning", "V-41", "PeriodRule", row,
                          f"{who}, but none of the periods it has rules for is a period of "
                          f"'{t}' - so the link adds nothing.")
            if r.get("start_milestone") or r.get("end_milestone") or any(
                    r.get(c) not in (None, "") for c in ("start_offset_days", "end_offset_days")):
                M.add("warning", "V-41", "PeriodRule", row,
                      f"{who}; the milestones and days on the same row are ignored.")
            continue
        who = f"The derivation rule for {t or '(no type)'} / {p or '(no period)'}"
        if not t or not p:
            M.add("warning", "V-41", "PeriodRule", r.get("__row", ""),
                  f"{who} needs both a project type and a period; until it has them it "
                  f"derives nothing.")
            continue
        if to:
            M.add("warning", "V-41", "PeriodRule", r.get("__row", ""),
                  f"{who}: same_as_type ('{to}') is for a whole type, so on a period's row it "
                  f"is ignored.")
        if (t, p) in seen:
            M.add("warning", "V-41", "PeriodRule", r.get("__row", ""),
                  f"{who} is given more than once; the first row is used and this one is "
                  f"ignored.")
        seen.add((t, p))
        if types and t not in types:
            M.add("warning", "V-41", "PeriodRule", r.get("__row", ""),
                  f"{who}: '{t}' is not a project type in the list, so no project is "
                  f"derived by it.")
        elif p not in period_order(M.lists, t):
            M.add("warning", "V-41", "PeriodRule", r.get("__row", ""),
                  f"{who}: '{p}' is not one of the periods of this type, so a derived period "
                  f"of that name would be one the lists do not have (V-15).")
        for side, mc, oc in (("start", "start_milestone", "start_offset_days"),
                             ("end", "end_milestone", "end_offset_days")):
            m, o = r.get(mc), _as_num(r.get(oc))
            if m and mlist and m not in mlist:
                M.add("warning", "V-41", "PeriodRule", r.get("__row", ""),
                      f"{who}: its {side} counts from '{m}', which is not in the milestone "
                      f"list.")
            if not m and o not in (None, 0):
                M.add("warning", "V-41", "PeriodRule", r.get("__row", ""),
                      f"{who}: its {side} is {o} days from no milestone, so the days are "
                      f"ignored.")
            if o is not None and round(o) != o:
                M.add("warning", "V-41", "PeriodRule", r.get("__row", ""),
                      f"{who}: {o} days is not a whole number; it is counted as {round(o)}.")

    # V-38: the same for a period (schema 14) - an unreadable value leaves it drawn gray.
    for r in M.raw.get("ProjectPeriod", []):
        v = r.get("period_highlight")
        if v is None or str(v).strip() == "" or hl_token(v):
            continue
        offered = ", ".join(M.lists.get("period_highlight", []))
        M.add("warning", "V-38", "ProjectPeriod", r.get("__row", ""),
              f"Project {r.get('project_id')}: period_highlight '{v}' names no colour this "
              f"application can draw, so '{r.get('period_name')}' is drawn gray. "
              + (f"Valid: {offered}." if offered
                 else f"Expected one of: {', '.join(HIGHLIGHT_WORDS)}."))

    for pid, mm in M.milestones.items():
        for nm, dates in mm.items():
            if M.lists.get("milestone_name") and nm not in M.lists["milestone_name"]:
                M.add("warning", "V-11", "Milestone", "",
                      f"Project {pid}: milestone '{nm}' is not in the standard list.")
            if nm != "Inspection" and len(dates) > 1:
                M.add("warning", "V-20", "Milestone", "",
                      f"Project {pid} records '{nm}' {len(dates)} times.")
        lock = (mm.get("final DB lock") or mm.get("interim DB lock") or [None])[0]
        # R-87: what the derivation would make of the milestones only where it makes the periods.
        entered = periods_entered(M, pid)
        if lock and not entered:
            early = [d for d in mm.get("Inspection", []) if d <= lock]
            if early:
                M.add("information", "V-21", "Milestone", "",
                      f"Project {pid}: {len(early)} Inspection date(s) on or before the "
                      f"final DB lock are treated as markers.")
        # V-14: a milestone outside its project's own window, and boundary milestones
        # out of order. Documented in the plan from v1.0 and reported from app v1.16.
        proj = M.projects.get(pid)
        if proj and proj.get("start_date") and proj.get("end_date"):
            for nm, dates in mm.items():
                for dt in dates:
                    if proj["start_date"] <= dt <= proj["end_date"]:
                        continue
                    # An Inspection after the final DB lock is the one milestone that is
                    # MEANT to sit past the project end: it opens 'After Close-out (final)'
                    # and the derivation extends the timeline to reach it (V-21). Saying
                    # 'outside the window' about that would be wrong, not merely noisy.
                    if nm == "Inspection" and lock and dt > lock:
                        M.add("information", "V-14", "Milestone", "",
                              f"Project {pid}: Inspection on {dt} falls after the project "
                              f"end {proj['end_date']}" + (
                                  " - expected after the final DB lock; the periods are entered."
                                  if entered else "; the timeline is extended to cover it and "
                                  "'After Close-out (final)' runs to that date."))
                        continue
                    M.add("warning", "V-14", "Milestone", "",
                          f"Project {pid}: '{nm}' on {dt} falls outside the project window "
                          f"{proj['start_date']}..{proj['end_date']}.")
        for n1, n2 in MILESTONE_ORDER:
            if not (mm.get(n1) and mm.get(n2)):
                continue
            d1, d2 = mm[n1][0], mm[n2][0]
            if d2 >= d1:
                continue
            # R-87: an error only where the derivation makes the periods from these.
            sev = ("error" if not entered and {n1, n2} & DERIVATION_MILESTONES else "warning")
            M.add(sev, "V-14", "Milestone", "",
                  f"Project {pid}: '{n2}' ({d2}) is before '{n1}' ({d1})"
                  + ("; its periods are worked out from its milestones, in this order."
                     if sev == "error" else "."))

    for pid, proj in M.projects.items():
        segs = M.periods.get(pid)
        if not segs:
            if not any(f["rule"] == "V-16" and pid in f["msg"] for f in M.findings):
                M.add("error", "V-12", "ProjectPeriod", "", f"Project {pid} has no periods.")
            continue
        # The plan's own period list for this kind of project, as the browser reads it (R-76).
        allowed = period_order(M.lists, proj.get("project_type"))
        names = [s.get("period_name") for s in segs]
        for n in set(names):
            if names.count(n) > 1:
                M.add("error", "V-18", "ProjectPeriod", "",
                      f"Project {pid}: period_name '{n}' appears {names.count(n)} times.")
        # R-87: period_seq only orders a table since R-83 - a number given twice is a warning.
        seqs = [s.get("period_seq") for s in segs
                if not s.get("__derived") and s.get("period_seq") not in (None, "")]
        twice = sorted({v for v in seqs if seqs.count(v) > 1}, key=str)
        if twice:
            M.add("warning", "V-18", "ProjectPeriod", "",
                  f"Project {pid}: period_seq {', '.join(map(str, twice))} is given to more than "
                  f"one period.")
        for s in segs:
            listed = s.get("period_name") in allowed
            if not listed:
                # Kept, and said - conditional since R-76; its missing standard is said here
                # rather than as V-19, which is for a listed period.
                M.add("error", "V-15", "ProjectPeriod", "",
                      f"Project {pid} has a period named '{s.get('period_name')}', which is not "
                      f"one of the periods on General assumptions ({', '.join(allowed)}). It is "
                      f"kept as entered.")
            if s.get("period_end") and s.get("period_start") and s["period_end"] < s["period_start"]:
                M.add("error", "V-05", "ProjectPeriod", "",
                      f"Project {pid}: period '{s.get('period_name')}' ends before it starts.")
            # R-87: an entered period without both dates covers no month.
            if not s.get("__derived") and not (s.get("period_start") and s.get("period_end")):
                M.add("error", "V-12", "ProjectPeriod", "",
                      f"Project {pid}: period '{s.get('period_name')}' has no start or end date "
                      f"yet, so it covers no month.")
            if (listed and proj.get("project_type") in CLINICAL_TYPES and proj.get("clinical_phase")
                    and std_weight(M, proj, s.get("period_name")) is None):
                M.add("error", "V-19", "PeriodFTEStandard", "",
                      f"Project {pid}: no standard weight for {proj['project_type']} / "
                      f"{proj['clinical_phase']} / "
                      f"{proj.get('work_scope_type') or 'any scope'} / "
                      f"{s.get('period_name')}.")
        # Gaps and overlaps are read off the DATES (R-83), each period against the one
        # reaching furthest so far - not in period_seq order, which put a period added after
        # the others beside the wrong neighbour. Messages as the browser words them.
        # R-87: judged on the ENTERED periods where there are any, leaving out a row that
        # ends before it starts (V-05's); worked-out periods that do not meet are a warning.
        own = any(not s.get("__derived") for s in segs)
        walk = [s for s in segs if (not s.get("__derived") if own else True)
                and not (s.get("period_start") and s.get("period_end")
                         and s["period_end"] < s["period_start"])]
        reach = None
        for s in periods_by_date(walk):
            if reach is not None:
                gap = (s["period_start"] - reach["period_end"]).days
                both = (f"'{reach.get('period_name')}' ({reach['period_start']} to "
                        f"{reach['period_end']}) and '{s.get('period_name')}' "
                        f"({s['period_start']} to {s['period_end']})")
                if not own:
                    if gap != 1:
                        M.add("warning", "V-12", "ProjectPeriod", "",
                              f"Project {pid} has no period rows, and the periods worked out "
                              f"from its milestones do not meet: {both}.")
                elif gap > 1:
                    M.add("warning", "V-12", "ProjectPeriod", "",
                          f"Project {pid}: {gap - 1} day(s) between {both} belong to no period. "
                          f"Those months are calculated at weight 1.00.")
                elif gap < 1:
                    span = (s["period_end"] - s["period_start"]).days + 1
                    M.add("error", "V-06", "ProjectPeriod", "",
                          f"Project {pid}: periods overlap at {s.get('period_name')} - {both} "
                          f"share {min(1 - gap, span)} day(s).")
            if reach is None or s["period_end"] > reach["period_end"]:
                reach = s

    seen = set()
    for a in M.raw["Assignment"]:
        aid = a.get("assignment_id")
        if not _key(a, "assignment_id"):
            no_key(M, "Assignment", a, "assignment_id", "weight overrides")
            continue
        if aid in seen:
            M.add("error", "V-08", "Assignment", a["__row"],
                  f"assignment_id {aid} appears more than once.")
        seen.add(aid)
        proj = M.projects.get(a.get("project_id"))
        if not proj:
            M.add("error", "V-01", "Assignment", a["__row"],
                  f"Assignment {aid} refers to project {a.get('project_id')}, which does "
                  f"not exist.")
            continue
        if a.get("person_id") not in M.people:
            M.add("error", "V-02", "Assignment", a["__row"],
                  f"Assignment {aid} refers to person {a.get('person_id')}, which does "
                  f"not exist.")
        # The coarse half of the question V-23 asks precisely: does RoleFactor carry this
        # role for this project's TYPE at all. Reported, never a reason to refuse a row
        # in the application (R-19).
        roles = M.rf_roles.get(proj.get("project_type"))
        if not roles or a.get("role_name") not in roles:
            M.add("error", "V-03", "Assignment", a["__row"],
                  f"Assignment {aid}: role '{a.get('role_name')}' has no RoleFactor row "
                  f"for a project of type '{proj.get('project_type')}', so it would be "
                  f"calculated at factor 1.00.")
        if (a.get("assign_end_date") and a.get("assign_start_date")
                and a["assign_end_date"] < a["assign_start_date"]):
            M.add("error", "V-05", "Assignment", a["__row"], f"Assignment {aid}: end before start.")
        if proj.get("end_date") and a.get("assign_end_date") and a["assign_end_date"] > proj["end_date"]:
            M.add("warning", "V-07", "Assignment", a["__row"],
                  f"Assignment {aid} runs to {a['assign_end_date']}, after project "
                  f"{a.get('project_id')} ends on {proj['end_date']}.")
        # R-87: and from before it starts - the rule is about both ends.
        if proj.get("start_date") and a.get("assign_start_date") and a["assign_start_date"] < proj["start_date"]:
            M.add("warning", "V-07", "Assignment", a["__row"],
                  f"Assignment {aid} starts on {a['assign_start_date']}, before project "
                  f"{a.get('project_id')} starts on {proj['start_date']}.")
        per = M.people.get(a.get("person_id"))
        # R-87: the person's own window as well as the project's.
        if per:
            a_end = a.get("assign_end_date") or proj.get("end_date")
            a_start = a.get("assign_start_date") or proj.get("start_date")
            if isinstance(per.get("employment_end"), date) and a_end and a_end > per["employment_end"]:
                M.add("warning", "V-07", "Assignment", a["__row"],
                      f"Assignment {aid} runs to {a_end}, after {a.get('person_id')} leaves on "
                      f"{per['employment_end']}.")
            if isinstance(per.get("employment_start"), date) and a_start and a_start < per["employment_start"]:
                M.add("warning", "V-07", "Assignment", a["__row"],
                      f"Assignment {aid} starts on {a_start}, before {a.get('person_id')} joins on "
                      f"{per['employment_start']}.")
        if per and a.get("person_name") and a["person_name"] != per.get("person_name"):
            M.add("warning", "V-13", "Assignment", a["__row"],
                  f"Assignment {aid} records person_name '{a['person_name']}' but "
                  f"{a.get('person_id')} is '{per.get('person_name')}'.")
        M.assignments.append(a)

    for aid, wins in M.ppw.items():
        if aid not in seen:
            M.add("error", "V-24", "PersonPeriodWeight", "",
                  f"{aid}: PersonPeriodWeight refers to an assignment that does not exist.")
            continue
        wins.sort(key=lambda w: (w.get("period_start") or date.min))
        starts = [w.get("period_start") for w in wins]
        if len(set(starts)) != len(starts):
            M.add("error", "V-24", "PersonPeriodWeight", "",
                  f"{aid}: two override windows share a period_start.")
        # R-87: each window against the one reaching furthest so far, as the periods are.
        far = wins[0] if wins else None
        for a2 in wins[1:]:
            if (far.get("period_end") and a2.get("period_start")
                    and a2["period_start"] <= far["period_end"]):
                M.add("error", "V-06", "PersonPeriodWeight", "",
                      f"{aid}: override windows overlap - {far['period_start']}.."
                      f"{far['period_end']} and {a2['period_start']}..{a2['period_end']}.")
            if a2.get("period_end") and (not far.get("period_end") or a2["period_end"] > far["period_end"]):
                far = a2
        for w in wins:
            if w.get("period_end") and w.get("period_start") and w["period_end"] < w["period_start"]:
                M.add("error", "V-05", "PersonPeriodWeight", "",
                      f"{aid}: override window ends before it starts.")

    # V-42 + V-05 + V-06 on overrides for ALL of a person's assignments (schema 19, R-79).
    # A row the calculation could not apply is left out of M.ppw_all, and refuses - as in
    # core/05_model.js, whose wording these follow.
    M.ppw_all = defaultdict(list)
    for w in M.raw.get("PersonPeriodWeightAll", []) or []:
        row = w.get("__row", "")
        ps, pe = w.get("period_start"), w.get("period_end")
        who = f"{w.get('person_id') or '(no person)'}: the override for all assignments"
        if ps or pe:
            who += f" {ps.isoformat() if ps else '?'}..{pe.isoformat() if pe else '?'}"
        by, to = _as_num(w.get("multiply_by")), _as_num(w.get("set_to"))
        ok = True
        if not w.get("person_id") or w["person_id"] not in M.people:
            M.add("error", "V-42", "PersonPeriodWeightAll", row,
                  f"{who} names {w['person_id']}, who is not a person in this plan - it applies "
                  f"to nobody." if w.get("person_id") else
                  f"{who} names no person - it applies to nobody.")
            ok = False
        if not ps or not pe:
            M.add("error", "V-42", "PersonPeriodWeightAll", row,
                  f"{who} needs both a first and a last date - without them it covers no month.")
            ok = False
        elif pe < ps:
            M.add("error", "V-05", "PersonPeriodWeightAll", row, f"{who} ends before it starts.")
            ok = False
        if by is None and to is None:
            M.add("error", "V-42", "PersonPeriodWeightAll", row,
                  f"{who} says neither multiply_by nor set_to, so it changes nothing.")
            ok = False
        elif by is not None and to is not None:
            M.add("warning", "V-42", "PersonPeriodWeightAll", row,
                  f"{who} gives both multiply_by ({by}) and set_to ({to}) - only one can apply, "
                  f"and set_to is used.")
        if (by is not None and by < 0) or (to is not None and to < 0):
            M.add("error", "V-42", "PersonPeriodWeightAll", row,
                  f"{who}: a weight cannot be below 0, so it is not applied.")
            ok = False
        if ok:
            M.ppw_all[w["person_id"]].append(w)
    for sid, wins in M.ppw_all.items():
        wins.sort(key=lambda w: w["period_start"])
        far = wins[0] if wins else None                    # R-87: as above
        for a2 in wins[1:]:
            if a2["period_start"] <= far["period_end"]:
                M.add("error", "V-06", "PersonPeriodWeightAll", a2.get("__row", ""),
                      f"{sid}: two overrides for all assignments overlap - "
                      f"{far['period_start']}..{far['period_end']} and "
                      f"{a2['period_start']}..{a2['period_end']}.")
            if a2["period_end"] > far["period_end"]:
                far = a2

    # V-35: capacity_fte is how much of ONE PERSON there is, so 0.00 to 1.00 and no
    # further. An ERROR, and so it refuses - unlike every other figure in this
    # application, which is a judgement somebody is entitled to make. 1.5 people is not
    # a heavier person; it is hours typed into an FTE column.
    for sid, p in M.people.items():
        cap = _as_num(p.get("capacity_fte"))
        if cap is None:
            continue
        if cap < 0 or cap > 1:
            M.add("error", "V-35", "Person", p["__row"],
                  f"{sid}: capacity {cap:.2f} FTE is outside 0.00 to 1.00. capacity_fte is "
                  f"how much of ONE PERSON there is, so 1.00 is full-time and 0.50 is half "
                  f"a week.")
        elif cap < M.UNDER:
            M.add("warning", "V-22", "Person", p["__row"],
                  f"{sid}: capacity {cap:.2f} FTE is below the under-allocation floor of "
                  f"{M.UNDER:.2f}.")

    # R-84 (schema 20): the people who use the plan. V-43 a team off the team_name list
    # (must - the team decides whose people a Manager sees); V-44 one sign-in on two
    # people, or a role / activation / all-projects value that is none of the ones there
    # are (errors), and a role with no sign-in, a sign-in with no role, all projects on a
    # non-Manager (warnings); V-05 left the team before joining it. Mirrors
    # core/05_model.js, rule for rule.
    teams = [str(v).strip() for v in M.lists.get("team_name", []) if v is not None]
    team_set = set(teams)
    sign_ins = defaultdict(list)
    for sid, p in M.people.items():
        tn = "" if p.get("team_name") is None else str(p["team_name"]).strip()
        if tn and tn not in team_set:
            M.add("error", "V-43", "Person", p["__row"],
                  f"{sid}: team '{tn}' is not on the team_name list.")
        tj, tl = p.get("team_joined"), p.get("team_left")
        if isinstance(tj, date) and isinstance(tl, date) and tl < tj:
            M.add("error", "V-05", "Person", p["__row"],
                  f"{sid}: left the team ({tl}) before joining it ({tj}).")
        es, ee = p.get("employment_start"), p.get("employment_end")      # R-87
        if isinstance(es, date) and isinstance(ee, date) and ee < es:
            M.add("error", "V-05", "Person", p["__row"],
                  f"{sid}: employment ends ({ee}) before it starts ({es}).")
        uk = user_key(p.get("user_id"))
        if uk:
            sign_ins[uk].append(sid)
        role = canon_of(APP_ROLES, p.get("app_role"))
        st = canon_of(USER_STATUSES, p.get("user_status"))
        al = canon_of(["Yes", "No"], p.get("all_projects"))
        if role is None:
            M.add("error", "V-44", "Person", p["__row"],
                  f"{sid}: app role '{p.get('app_role')}' is not one there is.")
        if st is None:
            M.add("error", "V-44", "Person", p["__row"],
                  f"{sid}: activation '{p.get('user_status')}' is neither Active nor Inactivated.")
        if al is None:
            M.add("error", "V-44", "Person", p["__row"],
                  f"{sid}: all_projects '{p.get('all_projects')}' is neither Yes nor No.")
        if not uk and (role or st or al == "Yes"):
            M.add("warning", "V-44", "Person", p["__row"],
                  f"{sid}: a role or status but no user ID - it gives nobody anything.")
        elif uk and role == "":
            M.add("warning", "V-44", "Person", p["__row"],
                  f"{sid}: user ID {str(p['user_id']).strip()} has no app role.")
        if al == "Yes" and role and role != "Manager":
            M.add("warning", "V-44", "Person", p["__row"],
                  f"{sid}: all projects is set, but only a Manager uses it.")
    for uk, sids in sign_ins.items():
        for sid in sids[1:]:
            M.add("error", "V-44", "Person", M.people[sid]["__row"],
                  f"{sid}: user ID '{str(M.people[sid]['user_id']).strip()}' is also "
                  f"{sids[0]}'s - one Windows sign-in can only be one person.")
    # V-45: a grant must name a project and a person of this plan.
    seen = set()
    for g in M.raw.get("ProjectAccess", []) or []:
        pid, sid, row = g.get("project_id"), g.get("person_id"), g.get("__row", "")
        if not pid and not sid:
            continue
        if not pid or pid not in M.projects:
            M.add("error", "V-45", "ProjectAccess", row,
                  f"Access to {pid or '(no project)'} for {sid or '(nobody)'}: not a project "
                  f"in this plan, so it grants nothing.")
            continue
        if not sid or sid not in M.people:
            M.add("error", "V-45", "ProjectAccess", row,
                  f"Access to {pid} for {sid or '(nobody)'}: not a person in this plan.")
            continue
        if (pid, sid) in seen:
            M.add("warning", "V-45", "ProjectAccess", row,
                  f"Access to {pid} for {sid} is given twice; once is enough.")
            continue
        seen.add((pid, sid))
        pe = M.people[sid]
        if not user_key(pe.get("user_id")) or not canon_of(APP_ROLES, pe.get("app_role")):
            M.add("warning", "V-45", "ProjectAccess", row,
                  f"Access to {pid} for {sid}: not a user yet, so it does nothing until they are.")

    # V-23 is NOT raised here. It is raised by calculate() - see report_gaps - keyed on
    # the composition the lookup actually used and only for the person-months that
    # actually made it, so it reports what the arithmetic had to guess at rather than
    # what the sheets might one day need. It is also therefore a finding that cannot
    # refuse an edit in the application, which is the point (R-19).


# =============================================================== 4. calculation
def project_window(M, proj):
    """How long the project runs, for the purpose of working out a number.

    THE PERIODS ARE THE PROJECT (REQ-CAL-17). Milestones are reference dates: the
    derivation reads them to lay the periods out, and several of them are markers
    that sit INSIDE the run rather than bounding it. The periods are the run itself,
    and the only thing any weight in this calculation is attached to.

    A project with no periods keeps its own typed dates - there is nothing to take a
    window from, and V-12 already says so.
    """
    lo = hi = None
    for s in (M.periods.get(proj.get("project_id")) or []):
        ps, pe = s.get("period_start"), s.get("period_end")
        if ps is not None and (lo is None or ps < lo):
            lo = ps
        if pe is not None and (hi is None or pe > hi):
            hi = pe
    return (lo or proj.get("start_date"), hi or proj.get("end_date"))


def assignment_window(M, proj, a):
    """The months an assignment covers.

    Both dates are optional and a blank one means the project's own (REQ-CAL-15):
    most people are on a project for the whole of it, and only a partial involvement
    is worth writing down. One function for the sharing pre-pass and the calculation
    alike, so the months a person is counted IN cannot differ from the months they
    are counted AMONG.
    """
    ps, pe = project_window(M, proj)
    return (a.get("assign_start_date") or ps,
            a.get("assign_end_date") or pe)


def calculate(M):
    proj_month = defaultdict(float)
    pers_month = defaultdict(float)
    cell = defaultdict(float)
    pers_proj = defaultdict(lambda: defaultdict(float))
    lo, hi = None, None

    def period_at(pid, y, m):
        first = date(y, m, 1)
        for s in M.periods.get(pid, []):
            if s.get("period_start") and s.get("period_end") \
                    and s["period_start"] <= first <= s["period_end"]:
                return s
        return None

    def person_weight(a, y, m):
        # The assignment's own window REPLACES person_weight (REQ-PSN-05); an override for
        # ALL of the person's assignments (R-79) then applies on top of whichever it is -
        # set_to replaces it, multiply_by scales it. As weightOf() in core/06_calculate.js.
        first = date(y, m, 1)
        w = None
        for x in M.ppw.get(a.get("assignment_id"), []):
            if x.get("period_start") and x.get("period_end") \
                    and x["period_start"] <= first <= x["period_end"]:
                w = _as_num(x.get("weight_override")) or 0.0
                break
        if w is None:
            w = _as_num(a.get("person_weight")) or 0.0
        for x in M.ppw_all.get(a.get("person_id"), []):
            if x["period_start"] <= first <= x["period_end"]:
                to = _as_num(x.get("set_to"))
                return to if to is not None else w * _as_num(x.get("multiply_by"))
        return w

    # Who shares a role, and when. The role factor is what the ROLE costs the project
    # in a period, not what each person holding it costs - so two data managers on one
    # trial share it rather than being charged for two. Counted PER MONTH, because that
    # is the only count that conserves the total when one of them leaves mid-project,
    # and by distinct PEOPLE, so two rows for one person do not halve their own load.
    # Built ALWAYS and read two ways: how many people hold a role in a month is the
    # divisor, and WHETHER anybody holds it decides absorption (REQ-CAL-16).
    sharers = defaultdict(set)
    for a in M.assignments:
        proj = M.projects.get(a.get("project_id"))
        if not proj or a.get("person_id") not in M.people:
            continue
        s, e = assignment_window(M, proj, a)
        if not s or not e:
            continue
        for y, m in months_between(s, e):
            if coverage(y, m, s, e) > 0:
                sharers[(a["project_id"], a.get("role_name"),
                         month_key(y, m - 1))].add(a["person_id"])

    def effective_factor(proj, period_name, role_name, k):
        """This role's factor plus the factor of any role that names it as cover and
        that nobody is holding this month. One hop: if the absorbing role is itself
        unstaffed the work is not passed further along - V-29 reports that instead."""
        rf = std_factor(M, proj, period_name, role_name)
        rf = 1.0 if rf is None else rf
        if not M.ABSORB:
            return rf
        for absent in absorbed_into(M, proj, period_name, role_name):
            if sharers.get((proj["project_id"], absent, k)):
                continue
            rf += std_factor(M, proj, period_name, absent) or 0.0
        return rf

    # V-23, recorded as it happens: the composition the lookup used, and only where the
    # lookup fed a person-month. A month in no period at all is V-12's finding, not this
    # one - there is no period name for a factor to be missing FOR.
    _std_cache = {}

    def std_monthly(proj, period_name):
        """The month's demand in FTE, before this project's own adjustment.

        PeriodFTEStandard holds it - see stdMonthly() in core/06_calculate.js for why
        it went unused until schema 10. Missing, it falls back to 1.00 and V-19 reports
        it, which is deliberately the OLD behaviour: the project month becomes its own
        period weight, so an incomplete standards sheet degrades to figures its author
        will recognise rather than to zero.
        """
        if period_name is None:
            return 1.0
        key = (proj.get("project_id"), period_name)
        if key not in _std_cache:
            v = std_weight(M, proj, period_name)
            _std_cache[key] = 1.0 if v is None else float(v)
        return _std_cache[key]

    gaps = {}
    lines = []

    for a in M.assignments:
        proj = M.projects.get(a.get("project_id"))
        if not proj or a.get("person_id") not in M.people:
            continue
        s, e = assignment_window(M, proj, a)
        if not s or not e:
            continue
        for y, m in months_between(s, e):
            cov = coverage(y, m, s, e)
            if cov <= 0:
                continue
            seg = period_at(a["project_id"], y, m)
            pw = (_as_num(seg.get("weight")) if seg else None)
            pw = 1.0 if pw is None else pw
            k = month_key(y, m - 1)
            if seg and std_factor(M, proj, seg.get("period_name"), a.get("role_name")) is None:
                key = (proj.get("project_type"), proj.get("clinical_phase") or "",
                       scope_of(proj) or "", seg.get("period_name"), a.get("role_name"))
                g = gaps.setdefault(key, {"proj": proj, "period_name": seg.get("period_name"),
                                          "role": a.get("role_name"), "projects": set(),
                                          "months": 0})
                g["projects"].add(a["project_id"])
                g["months"] += 1
            pn = seg.get("period_name") if seg else None
            rf = effective_factor(proj, pn, a.get("role_name"), k)
            share = (len(sharers.get((a["project_id"], a.get("role_name"), k), ())) or 1) \
                if M.SPLIT else 1
            # REQ-CAL-19. The person's CLAIM on the month; the share it becomes is
            # worked out once the whole project-month is known - see share_out().
            std_f = std_monthly(proj, pn)
            claim = (rf / share) * person_weight(a, y, m) * cov
            lo = k if lo is None else min(lo, k)
            hi = k if hi is None else max(hi, k)
            lines.append({"month": k, "project_id": a["project_id"],
                          "person_id": a["person_id"],
                          "assignment_id": a.get("assignment_id"),
                          "role_name": a.get("role_name"), "fte": 0.0,
                          "claim": claim, "coverage": cov,
                          "standard_fte": std_f, "period_weight": pw})

    share_out(lines)
    apply_manual(M, lines)
    # Every map built from the lines, so a manual figure moves the totals and the two
    # can never disagree - the same reason the browser engine does it this way.
    for L in lines:
        proj_month[(L["project_id"], L["month"])] += L["fte"]
        pers_month[(L["person_id"], L["month"])] += L["fte"]
        pers_proj[(L["person_id"], L["month"])][L["project_id"]] += L["fte"]
        cell[(L["project_id"], L["person_id"], L["role_name"], L["month"])] += L["fte"]

    # V-34: what the project NEEDS against what it is being GIVEN. Exactly as
    # core/06_calculate.js computes it - in integer hundredths, so a rounding
    # difference can never be reported as somebody's decision. The pair people reach
    # for first, a project's month against the sum of its people, cannot differ:
    # proj_month is accumulated from the lines a few lines above, so it IS that sum.
    proj_demand = {}
    for L in lines:
        proj_demand.setdefault((L["project_id"], L["month"]), L.get("demand_fte", 0.0))
    proj_gap = {}
    for key, applied in proj_month.items():
        demand = proj_demand.get(key)
        if demand is None:
            continue
        cents = to_cents(applied) - to_cents(demand)
        if cents == 0:
            continue
        proj_gap[key] = {"demand": demand, "applied": applied,
                         "gap": cents / CENTS,
                         "dir": "short" if cents < 0 else "over"}

    # V-36: what a project with NOBODY on it needs. Worked out here, from the same
    # terms the calculation would use, so the figure this reports is to the hundredth
    # the figure the project shows the moment somebody is assigned - project_window is
    # what assignment_window falls back to when an assignment carries no dates of its
    # own, and the product is the one share_out computes. See reportUnstaffed() in
    # core/06_calculate.js for why the rule exists at all.
    # Assignment ROWS, not lines: a project whose only assignments are broken is
    # reported by whatever broke them, and V-36 means one thing only. One pass, not one
    # scan per project.
    has_assignment = {a.get("project_id") for a in M.assignments if not a.get("__new")}

    def project_demand(pid, proj):
        """Every month this project's own plan asks for, from the PERIODS alone.

        One function, used by the rule that reports the demand and by the map the
        screen draws from - projectDemand() in core/06_calculate.js is its twin. Two
        copies would eventually disagree, and the symptom would be a screen whose
        figure contradicts the finding beside it.
        """
        out = []
        ps, pe = project_window(M, proj)
        if not ps or not pe:
            return out
        for y, m in months_between(ps, pe):
            cov = coverage(y, m, ps, pe)
            if cov <= 0:
                continue
            seg = period_at(pid, y, m)
            # _as_num, not float(): a weight that will not parse falls back to 1.00 in
            # the browser (num(...) ?? 1) and must do the same here, or the reference
            # raises where the application degrades.
            w = _as_num(seg.get("weight")) if seg else None
            w = 1.0 if w is None else w
            d = to_cents(std_monthly(proj, seg["period_name"] if seg else None) * w * cov)
            if d > 0:
                out.append((month_key(y, m - 1), d))
        return out

    # R-49: what the plan asks for in a month nobody is on. Filled in ONLY where the
    # calculation produced no figure at all - a month that already carries one keeps it,
    # because the month_run on a line is the greatest COVERAGE any assignment has in
    # that month while this is the project's own run, and the two are not always equal.
    proj_unallocated = {}
    unstaffed = []
    for pid, proj in (M.projects or {}).items():
        if proj.get("__bad") or proj.get("__new"):
            continue
        if not (M.periods or {}).get(pid):
            continue                       # no periods, no demand - V-12/V-16 say so
        months = project_demand(pid, proj)

        for k, d in months:
            if to_cents(proj_month.get((pid, k), 0.0)) > 0:
                continue
            proj_unallocated[(pid, k)] = d / CENTS

        if pid in has_assignment:
            continue
        if str(proj.get("status") or "").strip() == "Completed":
            continue                       # history, not a gap to fill
        total_cents = peak_cents = 0
        peak_month = first_month = None
        for k, d in months:
            total_cents += d
            if first_month is None:
                first_month = iso_month(k)
            if d > peak_cents:
                peak_cents, peak_month = d, iso_month(k)
        if months:
            unstaffed.append({"pid": pid, "months": len(months),
                              "total": total_cents / CENTS, "peak": peak_cents / CENTS,
                              "peak_month": peak_month, "first_month": first_month})

    # R-84: what the people on a project are COMMITTED to against what its standard asks,
    # role by role - projShort in core/06_calculate.js, whose arithmetic this follows to
    # the hundredth. The month's demand is divided between the roles by their factors (an
    # unstaffed role's share moved to the role covering it, REQ-CAL-16); each role's
    # people commit weight x capacity x the part of the month they are on it; a role
    # short by RES_TOL or more is short by the difference. Read here by the reviews of
    # kind 'insufficient' (V-40); the application's Insufficient assignment button
    # shows it from this month on.
    proj_short = {}
    by_project = defaultdict(list)
    for a in M.assignments:
        if a.get("__new") or a.get("__bad") or a.get("person_id") not in M.people:
            continue
        by_project[a.get("project_id")].append(a)
    res_tol = to_cents(RES_TOL)
    for pid, proj in (M.projects or {}).items():
        if proj.get("__bad") or proj.get("__new"):
            continue
        if not (M.periods or {}).get(pid):
            continue
        type_roles = M.rf_roles.get(proj.get("project_type")) or set()
        mine = by_project.get(pid, [])
        for k, d_cents in project_demand(pid, proj):
            d = d_cents / CENTS
            y, mm = k // 12, k % 12 + 1
            seg = period_at(pid, y, mm)
            pn = seg.get("period_name") if seg else None
            rf = {}
            if pn:
                for r in type_roles:
                    f = _as_num(std_factor(M, proj, pn, r))
                    if f is not None and f > 0:
                        rf[r] = f
            total = sum(rf.values())
            have, who = {}, defaultdict(set)
            for a in mine:
                s_, e_ = assignment_window(M, proj, a)
                if not s_ or not e_:
                    continue
                cov = coverage(y, mm, s_, e_)
                if cov <= 0:
                    continue
                cap = _as_num((M.people.get(a.get("person_id")) or {}).get("capacity_fte"))
                v = (person_weight(a, y, mm) or 0.0) * (1.0 if cap is None else cap) * cov
                r = "" if a.get("role_name") is None else str(a.get("role_name"))
                have[r] = have.get(r, 0.0) + v
                who[r].add(a["person_id"])
            need = {}
            if total > 0:
                need.update(rf)
                if M.ABSORB:
                    for r in rf:
                        if not sharers.get((pid, r, k)):
                            continue
                        for ab in absorbed_into(M, proj, pn, r):
                            if ab not in rf or sharers.get((pid, ab, k)):
                                continue
                            need[r] += rf[ab]
                            need[ab] -= rf[ab]
            else:
                need[""] = 1.0
            den = total if total > 0 else 1.0
            committed = sum(have.values())
            short = 0
            for r in set(need) | set(have):
                req = to_cents(d * need.get(r, 0.0) / den)
                got = to_cents(committed if r == "" else have.get(r, 0.0))
                lack = max(0, req - got)
                short += lack if lack >= res_tol else 0
            if short > 0:
                proj_short[(pid, k)] = {"demand": d, "committed": to_cents(committed) / CENTS,
                                        "short": short / CENTS, "nobody": not have}

    report_gaps(M, gaps)
    report_demand_gap(M, proj_gap)
    report_unstaffed(M, unstaffed)
    report_reviews(M, proj_gap, proj_unallocated, proj_short)
    return {"proj_month": proj_month, "pers_month": pers_month, "pers_proj": pers_proj,
            "cell": cell, "gaps": gaps, "lines": lines, "proj_gap": proj_gap,
            "proj_unallocated": proj_unallocated, "proj_short": proj_short,
            "lo": lo or 0, "hi": hi or 0}


def report_reviews(M, proj_gap, proj_unallocated, proj_short=None):
    """V-40 (R-62): a manager's review that no longer describes its month - the issue has
    gone, or its gap is not the gap that was reviewed. Mirrors reportReviews() in
    core/06_calculate.js, message for message."""
    M.findings = [f for f in M.findings if f.get("rule") != "V-40"]
    seen = set()
    for r in M.raw.get("IssueReview", []) or []:
        pid, mm = r.get("project_id"), str(r.get("month") or "")[:7]
        issue = str(r.get("issue") or "").strip().lower()
        if not pid or not mm or not issue or (pid, mm, issue) in seen:
            continue
        seen.add((pid, mm, issue))
        k = int(mm[:4]) * 12 + int(mm[5:7]) - 1
        now = None
        if issue == "unstaffed":
            u = proj_unallocated.get((pid, k))
            if u and u > 0.004:
                now = -u
        elif issue == "insufficient":         # R-84: see proj_short in calculate()
            sh = (proj_short or {}).get((pid, k))
            if sh and sh["short"] > 0.004:
                now = -sh["short"]
        else:
            g = proj_gap.get((pid, k))
            if g and g["dir"] == issue:
                now = g["gap"]
        status = r.get("status")
        if now is None:
            M.findings.append({"sev": "information", "rule": "V-40", "sheet": "IssueReview",
                               "row": r.get("__row", ""),
                               "msg": f"Project {pid}, {mm}: reviewed as '{status}' when it "
                                      f"was {issue}, and it is no longer {issue}. The review "
                                      f"is kept as history."})
        elif r.get("gap_fte") not in (None, "") and \
                to_cents(now) != to_cents(_as_num(r.get("gap_fte")) or 0):
            M.findings.append({"sev": "information", "rule": "V-40", "sheet": "IssueReview",
                               "row": r.get("__row", ""),
                               "msg": f"Project {pid}, {mm}: reviewed as '{status}' at a gap "
                                      f"of {to_cents(_as_num(r.get('gap_fte')) or 0) / CENTS:.2f}; "
                                      f"it is now {to_cents(now) / CENTS:.2f}, so the review "
                                      f"needs a fresh look."})


def report_unstaffed(M, rows):
    """V-36, worded as core/06_calculate.js words it. INFORMATION, and classed
    INCOMPLETE: a project with nobody on it yet is the state every project is in for the
    minute after it is created, so it never refuses an edit and never questions a save.

    It carries the FIGURE, which is why it is raised from the calculation rather than
    from the validation. "PRJ-099 has no assignments" tells a planner what they can
    already see; naming what the project needs tells them what it will cost to fix.
    """
    M.findings[:] = [f for f in M.findings if f.get("rule") != "V-36"]
    for r in rows:
        M.findings.append({
            "sev": "information", "rule": "V-36", "sheet": "Project", "row": "",
            "msg": f"Project {r['pid']} has periods but NOBODY ASSIGNED TO IT. It is "
                   f"listed in Resource by project and drawn on the timeline, but EVERY "
                   f"ONE OF ITS MONTHS IS EMPTY, and it adds nothing to the demand "
                   f"charts - a row of blanks, which reads as a project that costs "
                   f"nothing rather than one nobody has been put on yet. Its own "
                   f"standard says it needs {r['total']:.2f} FTE-months across "
                   f"{r['months']} month(s), from {r['first_month']}, peaking at "
                   f"{r['peak']:.2f} FTE in {r['peak_month']}. A project-month IS its "
                   f"standard and the people on it divide it (REQ-CAL-19), so having "
                   f"nobody on it does not make the figure nought - it leaves it "
                   f"unstated."})


def report_demand_gap(M, proj_gap):
    """V-34, worded as core/06_calculate.js words it. A WARNING: it reports and never
    refuses, because departing from the standard is the point of a manual figure."""
    if not hasattr(M, "findings"):
        return
    M.findings[:] = [f for f in M.findings if f.get("rule") != "V-34"]
    by = defaultdict(list)
    for (pid, k), g in proj_gap.items():
        by[pid].append((f"{k // 12}-{k % 12 + 1:02d}", g))
    for pid in sorted(by):
        ms = sorted(by[pid])
        short = [g for _, g in ms if g["dir"] == "short"]
        over = [g for _, g in ms if g["dir"] == "over"]
        worst = max(ms, key=lambda t: abs(t[1]["gap"]))
        parts = []
        if short:
            parts.append(f"{len(short)} month(s) SHORT of it by up to "
                         f"{max(-g['gap'] for g in short):.2f}")
        if over:
            parts.append(f"{len(over)} month(s) OVER it by up to "
                         f"{max(g['gap'] for g in over):.2f}")
        M.findings.append({
            "sev": "warning", "rule": "V-34", "sheet": "MonthlyEstimate", "row": "",
            "msg": f"Project {pid} is not being given what its own standard says it "
                   f"needs: {', and '.join(parts)} FTE. Worst is {worst[0]}, which "
                   f"needs {worst[1]['demand']:.2f} and is getting "
                   f"{worst[1]['applied']:.2f}."})


# REQ-CAL-20, the decimal rule, exactly as core/06_calculate.js states it. Every FTE
# figure is a whole number of hundredths, and a project-month's hundredths are handed
# out by largest remainder so the parts sum to the month EXACTLY - not to a tolerance.
# The tie-break is part of the rule and not an implementation choice: two programs that
# broke ties differently would differ by 0.01 and both believe themselves right.
CENTS = 100
# How far short of its share a role must be in a month to count as short (R-84) - RES_TOL
# in core/06_calculate.js.
RES_TOL = 0.05


def to_cents(v):
    """Round half away from zero, which is what JavaScript's Math.round does for the
    positive values this application deals in - Python's round() is half-to-even and
    would put 0.125 and 0.135 on opposite sides of the same rule."""
    v = (v or 0.0) * CENTS
    return int(math.floor(v + 0.5)) if v >= 0 else -int(math.floor(-v + 0.5))


def largest_remainder(items, total_cents):
    """`items` is a list of (weight, key). Returns cents per item summing to
    total_cents."""
    n = len(items)
    if not n:
        return []
    if total_cents <= 0:
        return [0] * n
    tot = sum(w for w, _ in items if w > 0)
    if not tot > 0:
        return [0] * n
    exact = [(w if w > 0 else 0.0) / tot * total_cents for w, _ in items]
    out = [int(math.floor(v)) for v in exact]
    left = total_cents - sum(out)
    order = sorted(range(n), key=lambda i: (-(exact[i] - out[i]), items[i][1]))
    i = 0
    while left > 0:
        out[order[i % n]] += 1
        i += 1
        left -= 1
    return out


def share_out(lines):
    """REQ-CAL-19, exactly as shareOut() in core/06_calculate.js does it.

    A project-month IS its standard times its own period weight, scaled by how much of
    the month the project actually runs. The people on it DIVIDE that, in proportion to
    their claims - so a part-time person pushes load onto whoever else is there rather
    than making the project cheaper.
    """
    groups = defaultdict(list)
    for L in lines:
        groups[(L["project_id"], L["month"])].append(L)
    for group in groups.values():
        claims = sum(L["claim"] for L in group)
        ran = max(L["coverage"] for L in group)
        demand_cents = to_cents(group[0]["standard_fte"] * group[0]["period_weight"] * ran)
        demand = demand_cents / CENTS
        cents = largest_remainder(
            [((L["claim"] if claims > 0 else 0.0), L.get("assignment_id") or "")
             for L in group], demand_cents)
        for L, c in zip(group, cents):
            L["role_share"] = (L["claim"] / claims) if claims > 0 else 0.0
            L["month_run"] = ran
            L["demand_fte"] = demand
            L["fte"] = c / CENTS


def apply_manual(M, lines):
    """REQ-CAL-18, exactly as core/06_calculate.js does it.

    Assignment first - the figure REPLACES that person's contribution - then project,
    which sets the whole month and SCALES the people on it so they still add up to it.
    A project figure with nobody assigned is not applied; the browser reports V-32.
    """
    if not getattr(M, "manual", None):
        return

    def iso(k):
        return f"{k // 12}-{k % 12 + 1:02d}"

    for L in lines:
        if not M.is_manual("assignment", L["assignment_id"]):
            continue
        v = M.manual.get(f"assignment|{L['assignment_id']}|{iso(L['month'])}")
        # Flagged as well as replaced, exactly as the browser engine does it. Without
        # this a caller cannot tell a stated figure from a calculated one, and anything
        # checking "every project-month is its standard" counts the manual ones as
        # failures - which is how this gap was found.
        L["manual_assignment"] = True
        # Rounded like everything else (REQ-CAL-20): a hand-edited cell can hold 0.123456.
        L["fte"] = 0.0 if v is None else to_cents(v) / CENTS

    groups = defaultdict(list)
    for L in lines:
        if M.is_manual("project", L["project_id"]):
            groups[(L["project_id"], L["month"])].append(L)
    for (pid, k), group in groups.items():
        want = M.manual.get(f"project|{pid}|{iso(k)}")
        for L in group:
            L["manual_project"] = True
        if want is None:
            for L in group:
                L["fte"] = 0.0
            continue
        have = sum(L["fte"] for L in group)
        if abs(have) < 1e-9:
            continue                       # nobody to share it out to - V-32
        # The stated month shared out to the hundredth, by the same rule shareOut uses:
        # scaling each line and leaving it there would put the people a fraction off the
        # figure the user typed.
        want_cents = to_cents(want)
        cents = largest_remainder(
            [(L["fte"], L.get("assignment_id") or "") for L in group], want_cents)
        for L, c in zip(group, cents):
            L["fte"] = c / CENTS


def report_gaps(M, gaps):
    """V-23, written onto the model once the calculation knows what it needed.

    Rewritten rather than appended, so calculating the same model twice does not
    report it twice. Still an ERROR: a role calculated at 1.00 is a different answer,
    not an approximate one. What changed is only where it comes from, and therefore
    what it can do - a finding that exists only after the arithmetic cannot refuse the
    edit that led to it.
    """
    M.findings[:] = [f for f in M.findings if f["rule"] != "V-23"]
    for g in sorted(gaps.values(), key=lambda g: g["months"]):
        proj = g["proj"]
        ph = proj.get("clinical_phase") if proj.get("project_type") in CLINICAL_TYPES else None
        pl = sorted(g["projects"])
        M.add("error", "V-23", "RoleFactor", "",
              f"No role factor for {proj.get('project_type')} / {ph or '-'} / "
              f"{proj.get('work_scope_type') or 'any scope'} / {g['period_name']} / "
              f"{g['role']} - {g['months']} person-month(s) on {len(pl)} project(s) "
              f"({', '.join(pl[:3])}{', ...' if len(pl) > 3 else ''}) were calculated at "
              f"factor 1.00 instead.")


def flags(M, C):
    """Over-allocated months and under-allocated runs, exactly as the dashboard marks them."""
    out = []
    people = sorted({sid for sid, _ in C["pers_month"]})
    for sid in people:
        run = []
        for k in range(C["lo"], C["hi"] + 1):
            v = C["pers_month"].get((sid, k), 0.0)
            if v > M.OVER:
                out.append({"kind": "over", "person_id": sid, "month": key_label(k),
                            "fte": round(v, 4), "threshold": M.OVER})
            if v < M.UNDER:
                run.append(k)
            else:
                if len(run) >= M.MINM:
                    out.append({"kind": "under_run", "person_id": sid,
                                "from": key_label(run[0]), "to": key_label(run[-1]),
                                "months": len(run), "threshold": M.UNDER})
                run = []
        if len(run) >= M.MINM:
            out.append({"kind": "under_run", "person_id": sid, "from": key_label(run[0]),
                        "to": key_label(run[-1]), "months": len(run), "threshold": M.UNDER})
    return out


# =============================================================== 5. the CLI
def _load(path):
    sheets = read_any(path)
    return sheets, Model(sheets)


def cmd_to_json(args):
    sheets = read_any(args.file)
    out = args.out or str(Path(args.file).with_suffix("")) + ".prap.json"
    write_json(sheets, out)
    print(f"wrote {out}  ({sum(len(v) for v in sheets.values())} rows across "
          f"{len(sheets)} sheets)")


def cmd_to_xlsx(args):
    sheets = read_any(args.file)
    out = args.out or str(Path(args.file).name).replace(".prap.json", "") + ".xlsx"
    write_xlsx(sheets, out)
    print(f"wrote {out}  ({sum(len(v) for v in sheets.values())} rows across "
          f"{len(sheets)} sheets)")


SEV_ORDER = {"fatal": 0, "error": 1, "warning": 2, "information": 3}


def cmd_validate(args):
    _, M = _load(args.file)
    F = sorted(M.findings, key=lambda f: (SEV_ORDER.get(f["sev"], 9), f["rule"]))
    if args.json:
        print(json.dumps({"file": str(args.file), "findings": F,
                          "counts": {s: sum(1 for f in F if f["sev"] == s)
                                     for s in ("fatal", "error", "warning", "information")}},
                         indent=1, ensure_ascii=False))
    else:
        counts = defaultdict(int)
        for f in F:
            counts[f["sev"]] += 1
        for f in F:
            row = f"row {f['row']}" if f["row"] else ""
            # The class beside the severity, because "will this stop me" is the question
            # a reader brings to this list. Only errors carry one - a warning never
            # refused anything, so labelling it would suggest a choice that never existed.
            cls = f"[{rule_class(f['rule'])}]" if f["sev"] in ("error", "fatal") else ""
            print(f"  {f['sev']:<11} {cls:<14}{f['rule']}  {f['sheet']:<20} "
                  f"{row:<9} {f['msg']}")
        print()
        by_sev = ", ".join(f"{counts[s]} {s}"
                           for s in ("fatal", "error", "warning", "information") if counts[s])
        print(f"{len(F)} finding(s): {by_sev}" if F else "0 findings — the file is clean.")
        must = sum(1 for f in F if refuses(f))
        if must:
            print(f"{must} of them are [must]: the application refuses those rows until "
                  f"they are corrected. The rest it reports, and asks about at Save.")
    # A non-zero exit means "this file has something wrong with it", which is what a
    # script wants to branch on - so it still counts every error, not only the must ones.
    return 1 if any(f["sev"] in ("fatal", "error") for f in F) else 0


def cmd_calculate(args):
    _, M = _load(args.file)
    C = calculate(M)
    lo = parse_ym(args.frm) if args.frm else C["lo"]
    hi = parse_ym(args.to) if args.to else C["hi"]
    months = list(range(lo, hi + 1))
    hours = args.unit == "hours"
    conv = (lambda v: v * M.HOURS) if hours else (lambda v: v)

    if args.by == "cell":
        rowsrc = {}
        for (pid, sid, role, k), v in C["cell"].items():
            rowsrc.setdefault((pid, sid, role), {})[k] = v
        label = ("project_id", "person_id", "role_name")
    else:
        src = C["proj_month"] if args.by == "project" else C["pers_month"]
        rowsrc = {}
        for (i, k), v in src.items():
            rowsrc.setdefault((i,), {})[k] = v
        label = ("project_id",) if args.by == "project" else ("person_id",)

    table = []
    for keys in sorted(rowsrc):
        rec = dict(zip(label, keys))
        rec["months"] = {key_label(k): round(conv(rowsrc[keys].get(k, 0.0)), 4)
                         for k in months if rowsrc[keys].get(k)}
        rec["total"] = round(sum(conv(rowsrc[keys].get(k, 0.0)) for k in months), 4)
        if rec["months"]:
            table.append(rec)

    payload = {"file": str(args.file), "by": args.by, "unit": "hours" if hours else "FTE",
               "from": key_label(lo), "to": key_label(hi), "rows": table}
    if args.flags:
        payload["flags"] = flags(M, C)
        payload["thresholds"] = {"over_allocation_fte": M.OVER,
                                 "under_allocation_fte": M.UNDER,
                                 "under_allocation_min_months": M.MINM}
    if args.json:
        print(json.dumps(payload, indent=1, ensure_ascii=False))
        return 0

    head = "  ".join(label)
    print(f"{args.by} load, {payload['unit']}, {payload['from']} .. {payload['to']}")
    print()
    for rec in table:
        who = "  ".join(str(rec[c]) for c in label)
        print(f"  {who:<52} total {rec['total']:>9.2f}")
        for mk, v in rec["months"].items():
            print(f"      {mk:<10} {v:>8.2f}")
    if args.flags:
        print()
        for f in payload["flags"]:
            if f["kind"] == "over":
                print(f"  OVER   {f['person_id']}  {f['month']}  {f['fte']:.2f} FTE "
                      f"(ceiling {f['threshold']:.2f})")
            else:
                print(f"  UNDER  {f['person_id']}  {f['from']} .. {f['to']} "
                      f"({f['months']} months below {f['threshold']:.2f})")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="prap_io", description=__doc__.split("\n")[0],
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Column meanings, value lists and every validation rule: "
               "docs/prap_contract.json and docs/PRAP_AI_Agent_Guide.md")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("to-json", help="workbook -> PRAP JSON interchange file")
    p.add_argument("file")
    p.add_argument("-o", "--out")
    p.set_defaults(fn=cmd_to_json)

    p = sub.add_parser("to-xlsx", help="PRAP JSON interchange file -> workbook")
    p.add_argument("file")
    p.add_argument("-o", "--out")
    p.set_defaults(fn=cmd_to_xlsx)

    p = sub.add_parser("validate", help="report every validation finding, as the app does")
    p.add_argument("file")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_validate)

    p = sub.add_parser("calculate", help="monthly load, by person, project or cell")
    p.add_argument("file")
    p.add_argument("--by", choices=("person", "project", "cell"), default="person")
    p.add_argument("--from", dest="frm", metavar="YYYY-MM")
    p.add_argument("--to", metavar="YYYY-MM")
    p.add_argument("--unit", choices=("FTE", "hours"), default="FTE")
    p.add_argument("--flags", action="store_true",
                   help="also list over-allocated months and under-allocated runs")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_calculate)

    args = ap.parse_args(argv)
    try:
        return args.fn(args) or 0
    except Problem as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
