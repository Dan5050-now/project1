"""Which issues of each versioned document and workbook the repository keeps (R-80).

ASKED FOR FROM THE FIELD: "for version tracking it is okay that only the previous three
versions can be rolled back, not all versions - instead, include a version history file
for what was changed, limited and considered". Until then the working tree kept EVERY
issue ever made of every document - 93 development plans, 55 specifications, 32 component
lists, 49 source workbooks - which is a history nobody reads by opening files, and a
directory in which the issue in force is one file among a hundred.

THE RULE, per family:

    the CURRENT issue                 - the one in force
    the THREE issues before it        - how far back anything is rolled back from the
                                        working tree, without going to git
    the latest issue a gate APPROVED  - where that is older still: the baseline every later
                                        change is measured against, and the issue the
                                        documents themselves name as approved

Everything older leaves the working tree. Nothing is LOST: git keeps every issue that was
ever committed, the current issue of each document still carries the version-history row
of every issue before it, and docs/PRAP_Version_History.xlsx (tools/build_version_history.py)
names, for every issue that has gone, what it changed and the one command that brings the
file back.

tools/check_consistency.py holds the working tree to this rule on every build, so the
directories cannot quietly grow back to a hundred issues.

    python tools/version_retention.py            what is kept, and what would go
    python tools/version_retention.py --apply    take what goes out of the working tree
                                                 (git rm - it stays in the history)
"""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KEEP_PREVIOUS = 3

# (family, directory, file stem, extension, latest gate-approved issue or None).
# The approved issue is taken from each document's own version history and cover: plan
# v2.0 (Baseline v2.0 APPROVED, 2026-08-02), specification v1.0 and component list v1.0
# (both APPROVED 2026-08-02); the desktop plan's last approved issue is v1.4, its
# specification's v1.6 (the requester confirmed v1.3 to v1.6 on 2026-09-14), its
# component list's v1.0 (Gate N3). Workbooks and prototypes pass no gate of their own.
FAMILIES = [
    ("Development plan", "docs", "PRAP_Development_Plan", ".xlsx", "2.0"),
    ("Programming specification", "docs", "PRAP_Programming_Specification", ".xlsx", "1.0"),
    ("UI component list", "docs", "PRAP_UI_Component_List", ".xlsx", "1.0"),
    ("Desktop development plan", "docs", "PRAP_NewApp_Development_Plan", ".xlsx", "1.4"),
    ("Desktop specification", "docs", "PRAP_NewApp_Specification", ".xlsx", "1.6"),
    ("Desktop component list", "docs", "PRAP_NewApp_Component_List", ".xlsx", "1.0"),
    ("Server development plan", "docs", "PRAP_Server_Development_Plan", ".xlsx", None),
    ("AI agent guide", "docs", "PRAP_AI_Agent_Guide", ".xlsx", None),
    ("Source data template", "templates", "PRAP_SourceData_Template", ".xlsx", None),
    ("Example data", "templates", "PRAP_SourceData_Dummy", ".xlsx", None),
    ("Example data, 10 x 10", "templates", "PRAP_SourceData_Dummy_10x10", ".xlsx", None),
    ("Web prototype", "app", "PRAP_Prototype", ".html", None),
    ("Desktop prototype", "app", "PM_APP_Prototype", ".html", None),
]


def vkey(v):
    return [int(x) for x in v.split(".")]


def issues_on_disk(directory, stem, ext):
    """{version: path} for every issue of one family in the working tree."""
    pat = re.compile(rf"^{re.escape(stem)}_v(\d+(?:\.\d+)*){re.escape(ext)}$")
    out = {}
    for p in (ROOT / directory).iterdir():
        m = pat.match(p.name)
        if m:
            out[m.group(1)] = p
    return out


def plan(issues=None):
    """For each family: the issues kept (and why) and the issues that go.

    `issues` maps a family to {version: path}; by default the working tree is read."""
    out = []
    for family, directory, stem, ext, approved in FAMILIES:
        have = issues[family] if issues is not None else issues_on_disk(directory, stem, ext)
        order = sorted(have, key=vkey, reverse=True)
        keep = {}
        for i, v in enumerate(order):
            if i == 0:
                keep[v] = "current"
            elif i <= KEEP_PREVIOUS:
                keep[v] = f"previous {i} of {KEEP_PREVIOUS} - for rollback"
            elif approved and v == approved:
                keep[v] = "approved baseline"
        go = [v for v in order if v not in keep]
        out.append({"family": family, "directory": directory, "stem": stem, "ext": ext,
                    "approved": approved, "keep": keep, "go": go,
                    "path": {v: have[v] for v in order}})
    return out


def name(f, v):
    return f"{f['stem']}_v{v}{f['ext']}"


def recall(rel):
    """The path of an issue to READ - from the working tree, or, once it has left, a copy
    taken from the last commit that held it.

    For the few tools and tests that need one particular old issue - a workbook from before
    a sheet existed is how 'an older file still opens' is proved - and that need it whether
    or not it is still at hand. The copy is written under output/recalled/, which is not
    tracked; the working tree's rule is not bent for them."""
    p = ROOT / rel
    if p.exists():
        return p
    rel = Path(rel).as_posix()
    gone = subprocess.run(["git", "log", "-1", "--diff-filter=D", "--format=%H", "--", rel],
                          cwd=ROOT, capture_output=True, text=True).stdout.strip()
    rev = f"{gone}^" if gone else "HEAD"
    blob = subprocess.run(["git", "show", f"{rev}:{rel}"], cwd=ROOT, capture_output=True)
    if blob.returncode != 0:
        raise FileNotFoundError(f"{rel} is neither in the working tree nor in git")
    out = ROOT / "output" / "recalled" / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(blob.stdout)
    return out


def main(argv):
    apply = "--apply" in argv
    rows = plan()
    gone = []
    for f in rows:
        kept = ", ".join(f"v{v} ({why})" for v, why in
                         sorted(f["keep"].items(), key=lambda kv: vkey(kv[0]), reverse=True))
        print(f"{f['family']:27s} keep {kept}")
        if f["go"]:
            print(f"{'':27s} goes {len(f['go'])}: v{f['go'][-1]} .. v{f['go'][0]}")
        gone += [str(f["path"][v].relative_to(ROOT)) for v in f["go"]]
    print(f"\n{len(gone)} issue(s) {'left' if apply else 'would leave'} the working tree")
    if apply and gone:
        # git rm, so the removal is a recorded change and every issue stays in the history.
        for i in range(0, len(gone), 100):
            subprocess.run(["git", "rm", "-q", "--", *gone[i:i + 100]], cwd=ROOT, check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
