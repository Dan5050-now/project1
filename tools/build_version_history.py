"""Generate docs/PRAP_Version_History.xlsx - every release and every issue, in one file (R-80).

ASKED FOR FROM THE FIELD: keep only the previous three versions for rollback, "instead,
include a version history information file for what are changed, limited, considered".
tools/version_retention.py takes the older issues out of the working tree; this is the
file that says what each of them was, so nothing a reader could have learnt by opening
an old file is lost by its going.

FOUR SHEETS:

  00_Cover            what this is, the retention rule, and how to roll anything back
  01_Releases         ONE ROW PER APPLICATION RELEASE, newest first: when, which change,
                      the Python edition, schema and plan it came with, and the three
                      things asked for - what CHANGED, what it is LIMITED to (what it does
                      not do, constraints accepted), and what was CONSIDERED (what was
                      weighed, and why it is this way). The words are kept in
                      tools/version_history_notes.py; the facts - dates, versions, commits
                      - are read from git, so they cannot be mistyped.
  02_Document_Issues  EVERY ISSUE of every document and workbook family that has ever been
                      in the repository - or named in a document's own version history -
                      with what it changed, whether it is still in the working tree, and if
                      not, the one command that brings it back.
  03_Retention        per family, what is kept and why, and what has gone.

A RELEASE IS AN APPLICATION VERSION. Each is read from git: the commit at which
APP_VERSION took that value, and what the Python edition, the schema and the pinned plan
were at that commit. The release being built - in the working tree, not yet committed - is
added from the working tree and marked as such.

    python tools/build_version_history.py

Output: docs/PRAP_Version_History.xlsx
"""

import re
import subprocess
import sys
from datetime import date
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import version_retention as VR                                        # noqa: E402
from version_history_notes import RELEASES, ISSUE_NOTES               # noqa: E402

OUT = ROOT / "docs" / "PRAP_Version_History.xlsx"

FONT = "Arial"
NAVY = "1F3864"
TITLE_F = Font(name=FONT, size=16, bold=True, color=NAVY)
H1_F = Font(name=FONT, size=12, bold=True, color=NAVY)
HDR_F = Font(name=FONT, size=10, bold=True, color="FFFFFF")
BODY_F = Font(name=FONT, size=10)
BOLD_F = Font(name=FONT, size=10, bold=True)
NOTE_F = Font(name=FONT, size=9, italic=True, color="606060")
HDR_FILL = PatternFill("solid", fgColor="2F5597")
KEEP_FILL = PatternFill("solid", fgColor="E2F0D9")
GONE_FILL = PatternFill("solid", fgColor="F2F2F2")
CUR_FILL = PatternFill("solid", fgColor="FFF2CC")
THIN = Side(style="thin", color="BFBFBF")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical="top")


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout


def show(rev, path):
    return subprocess.run(["git", "show", f"{rev}:{path}"], cwd=ROOT, capture_output=True,
                          text=True).stdout


def vkey(v):
    return [int(x) for x in v.split(".")]


# ------------------------------------------------------------------ the releases
def pins(meta, pyb):
    """What one state of the sources says about itself."""
    m = re.search(r'const APP_VERSION = "([\d.]+)"', meta)
    if not m:
        return None
    sc = re.search(r"SCHEMA_EXPECTED = (\d+)", meta)
    pl = re.search(r"PRAP_Development_Plan_v([\d.]+)\.xlsx", meta)
    py = re.search(r'^VERSION = "([\d.]+)"', pyb or "", re.M)
    return {"app": m.group(1), "schema": sc.group(1) if sc else "",
            "plan": pl.group(1) if pl else "", "python": py.group(1) if py else ""}


def releases():
    """Every application version, oldest first, with what came with it."""
    out, prev = [], None
    log = git("log", "--reverse", "--format=%H|%h|%ad", "--date=short").strip().split("\n")
    for line in log:
        full, short, day = line.split("|")
        meta = show(full, "src/core/00_meta.js") or show(full, "app/PRAP.html")
        p = pins(meta, show(full, "tools/build_python_app.py"))
        if not p or p["app"] == prev:
            continue
        prev = p["app"]
        out.append({**p, "date": day, "commit": short})
    # The release being made: in the working tree, not yet committed.
    p = pins((ROOT / "src/core/00_meta.js").read_text(),
             (ROOT / "tools/build_python_app.py").read_text())
    if p and p["app"] != prev:
        out.append({**p, "date": date.today().isoformat(), "commit": "(this release)"})
    return out


# ------------------------------------------------------------------ the issues
def history_rows(path):
    """{version: (date, summary)} from a document's own 01_Version_History sheet."""
    out = {}
    if not path.exists() or path.suffix != ".xlsx":
        return out
    wb = load_workbook(path, read_only=True, data_only=True)
    if "01_Version_History" not in wb.sheetnames:
        return out
    started = False
    for r in wb["01_Version_History"].iter_rows(values_only=True):
        if not r or r[0] is None:
            continue
        v = str(r[0]).strip()
        if v == "Version":
            started = True
            continue
        if started and re.fullmatch(r"\d+(\.\d+)*", v):
            summary = str(r[4] or "").strip() if len(r) > 4 else ""
            out.setdefault(v, (str(r[1] or "")[:10], summary))
    return out


def file_events():
    """{path: [(kind 'A'|'D', short hash, full hash, date), ...]} oldest first, for every
    versioned file ever added or removed under docs/, templates/ and app/."""
    ev = {}
    cur = None
    for line in git("log", "--reverse", "--format=@@%H|%h|%ad", "--date=short",
                    "--name-status", "--no-renames", "--", "docs", "templates", "app").split("\n"):
        if line.startswith("@@"):
            cur = line[2:].split("|")
            continue
        m = re.match(r"^([AD])\t(.+)$", line)
        if m and cur:
            ev.setdefault(m.group(2), []).append((m.group(1), cur[1], cur[0], cur[2]))
    return ev


def issues():
    """One row per issue of every family, newest family-first, newest issue first."""
    ev = file_events()
    head = git("rev-parse", "--short", "HEAD").strip()
    in_head = set(git("ls-tree", "-r", "--name-only", "HEAD", "--", "docs", "templates",
                      "app").split("\n"))
    rows = []
    for f in VR.plan():
        pat = re.compile(rf"^{re.escape(f['directory'])}/{re.escape(f['stem'])}_v(\d+(?:\.\d+)*)"
                         rf"{re.escape(f['ext'])}$")
        known = {}
        for path, events in ev.items():
            m = pat.match(path)
            if m:
                known[m.group(1)] = (path, events)
        current = max(f["keep"], key=vkey) if f["keep"] else None
        hist = history_rows(ROOT / f["directory"] / f"{f['stem']}_v{current}{f['ext']}") \
            if current else {}
        for v in sorted(set(known) | set(hist) | set(f["keep"]), key=vkey, reverse=True):
            fname = f"{f['stem']}_v{v}{f['ext']}"
            path = f"{f['directory']}/{fname}"
            events = known.get(v, (path, []))[1]
            added = next((e for e in events if e[0] == "A"), None)
            day = (hist.get(v) or (None, None))[0] or (added[3] if added else "")
            summary = (hist.get(v) or (None, ""))[1] or ISSUE_NOTES.get(fname, "")
            if not summary and added:
                summary = "Added in commit " + added[1] + ": " + \
                    git("log", "-1", "--format=%s", added[2]).strip()
            if v in f["keep"]:
                state, restore = f"In the working tree - {f['keep'][v]}", ""
            elif not events:
                state, restore = ("Never kept in the repository - superseded before it was "
                                  "committed; this row is its only record"), ""
            elif path in in_head:
                state, restore = "Left the working tree at R-80", f"git checkout {head} -- {path}"
            else:
                gone = [e for e in events if e[0] == "D"]
                if gone:
                    parent = git("rev-parse", "--short", gone[-1][2] + "^").strip()
                    state = f"Left the working tree in commit {gone[-1][1]} ({gone[-1][3]})"
                    restore = f"git checkout {parent} -- {path}"
                else:
                    state, restore = "Not in the working tree", ""
            rows.append({"family": f["family"], "version": v, "file": fname, "date": day,
                         "state": state, "restore": restore, "summary": summary,
                         "kept": v in f["keep"], "current": v == current})
    return rows


# ------------------------------------------------------------------ the workbook
def sheet(wb, name, title, intro=None):
    ws = wb.create_sheet(name)
    ws["A1"] = title
    ws["A1"].font = TITLE_F
    r = 2
    if intro:
        ws.cell(r, 1, intro).font = NOTE_F
        r += 1
    return ws, r + 1


def table(ws, r, headers, rows, widths, fills=None):
    for c, h in enumerate(headers, 1):
        cell = ws.cell(r, c, h)
        cell.font, cell.fill, cell.border = HDR_F, HDR_FILL, BOX
        cell.alignment = Alignment(wrap_text=True, vertical="center")
    top = r
    for i, row in enumerate(rows):
        r += 1
        for c, v in enumerate(row, 1):
            cell = ws.cell(r, c, v)
            cell.font, cell.alignment, cell.border = BODY_F, WRAP, BOX
            if fills and fills[i]:
                cell.fill = fills[i]
    for c, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(c)].width = w
    ws.freeze_panes = ws.cell(top + 1, 1)
    ws.auto_filter.ref = f"A{top}:{get_column_letter(len(headers))}{r}"
    return r + 2


def build():
    rels = releases()
    iss = issues()
    missing = [x["app"] for x in rels if x["app"] not in RELEASES]
    if missing:
        raise SystemExit(f"tools/version_history_notes.py has no entry for release(s) "
                         f"{', '.join(missing)} - say what each changed, what it is "
                         f"limited to and what was considered before building.")
    now = rels[-1]
    wb = Workbook()
    wb.remove(wb.active)

    # ---- 00 cover -------------------------------------------------------------------
    ws, r = sheet(wb, "00_Cover", "PRAP - Version history")
    kept = sum(1 for x in iss if x["kept"])
    gone = sum(1 for x in iss if not x["kept"])
    facts = [
        ("As of", f"Application v{now['app']} - Python edition v{now['python']} - source "
                  f"schema {now['schema']} - development plan v{now['plan']}"),
        ("What this is", "One file for the history of the whole project: every application "
                         "release, and every issue of every document and source workbook. For "
                         "each release it says what CHANGED, what it is LIMITED to - what it "
                         "does not do, and constraints accepted - and what was CONSIDERED: "
                         "what was weighed, and why it is the way it is (sheet 01). For each "
                         "issue of a document, what that issue changed (sheet 02)."),
        ("What is kept", f"In the working tree, each family keeps its CURRENT issue and the "
                         f"{VR.KEEP_PREVIOUS} issues before it - how far back anything is "
                         f"rolled back without going to git - and the latest issue a gate "
                         f"APPROVED where that is older: the baseline the documents name as "
                         f"approved. Everything older has left the working tree (R-80). "
                         f"{kept} issues are kept; {gone} are recorded here instead."),
        ("Nothing is lost", "git keeps every issue ever committed. Sheet 02 gives, for each "
                            "issue that has left the working tree, the one command that "
                            "brings the file back. The current issue of each document also "
                            "still carries the version-history row of every issue before it."),
        ("Roll back a file", "git checkout <commit> -- <path>    - the commit and path are "
                             "on sheet 02. It restores that one file; nothing else moves."),
        ("Roll back a release", "git checkout <commit>    - the commit is on sheet 01. It "
                                "shows the whole repository as it was at that release; "
                                "'git checkout -' comes back."),
        ("Kept up to date", "Regenerated by tools/build_version_history.py at every release. "
                            "tools/check_consistency.py refuses a build whose application "
                            "version has no entry here, and a working tree holding more "
                            "issues than the rule allows."),
    ]
    for k, v in facts:
        ws.cell(r, 1, k).font = BOLD_F
        cell = ws.cell(r, 2, v)
        cell.font, cell.alignment = BODY_F, WRAP
        r += 1
    ws.column_dimensions["A"].width = 22
    ws.column_dimensions["B"].width = 120

    # ---- 01 releases ------------------------------------------------------------------
    ws, r = sheet(wb, "01_Releases", "Releases - what changed, what it is limited to, what "
                  "was considered",
                  "One row per application version, newest first. Dates, versions and "
                  "commits are read from git.")
    rows, fills = [], []
    for x in reversed(rels):
        n = RELEASES[x["app"]]
        rows.append([x["app"], x["date"], n["change"], x["python"] or "-", x["schema"],
                     x["plan"], n["changed"], n["limited"], n["considered"], x["commit"]])
        fills.append(CUR_FILL if x is now else None)
    table(ws, r, ["Application", "Date", "Change", "Python edition", "Schema", "Plan",
                  "Changed", "Limitations", "Considerations", "Commit"],
          rows, [11, 11, 16, 9, 8, 8, 60, 46, 60, 11], fills)

    # ---- 02 document issues -----------------------------------------------------------
    ws, r = sheet(wb, "02_Document_Issues", "Every issue of every document and workbook",
                  "The summary is the issue's own row in the current document's version "
                  "history where it has one; otherwise what the README said of it when it "
                  "was current, or the commit that added it.")
    rows, fills = [], []
    for x in iss:
        rows.append([x["family"], x["version"], x["date"], x["state"], x["restore"],
                     x["summary"]])
        fills.append(CUR_FILL if x["current"] else KEEP_FILL if x["kept"] else GONE_FILL)
    table(ws, r, ["Family", "Issue", "Date", "In the repository", "Bring it back with",
                  "What it changed"], rows, [24, 8, 11, 34, 58, 110], fills)

    # ---- 03 retention -------------------------------------------------------------------
    ws, r = sheet(wb, "03_Retention", "What each family keeps",
                  f"The current issue, the {VR.KEEP_PREVIOUS} before it, and the latest "
                  f"approved issue where that is older - tools/version_retention.py.")
    rows = []
    for f in VR.plan():
        mine = [x for x in iss if x["family"] == f["family"]]
        out_ = [x for x in mine if not x["kept"]]
        never = [x for x in out_ if x["state"].startswith("Never")]
        kept = "; ".join(f"v{v} - {why}" for v, why in
                         sorted(f["keep"].items(), key=lambda kv: vkey(kv[0]), reverse=True))
        # An approved issue that had left the working tree before this rule existed (in the
        # days when an issue replaced the one before it) is not brought back - say where it is.
        if f["approved"] and f["approved"] not in f["keep"]:
            was = next((x for x in mine if x["version"] == f["approved"]), None)
            if was:
                kept += (f"; approved baseline v{f['approved']} is in git only - "
                         f"{was['state'][0].lower()}{was['state'][1:]}, before this rule")
        rows.append([f["family"], kept, len(out_) - len(never), len(never), len(mine)])
    table(ws, r, ["Family", "Kept in the working tree", "Recorded here, file in git",
                  "Recorded here, never committed", "Issues in all"],
          rows, [26, 90, 14, 14, 10])

    wb.save(OUT)
    return rels, iss


if __name__ == "__main__":
    rels, iss = build()
    print(f"Written: {OUT}  ({len(rels)} releases, {len(iss)} issues, "
          f"{sum(1 for x in iss if x['kept'])} kept in the working tree)")
