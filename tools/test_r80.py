"""Only the previous three issues are kept; a version history file says what each was (R-80).

ASKED FOR FROM THE FIELD: "for version tracking, it's okay that only previous 3 versions
can be rolled back, not all versions. Instead, include a version history information file
for what are changed, limited, considered."

What is checked, with each guard shown to fail where it could pass without working:

  * THE RULE: each family keeps its current issue, the three before it, and the latest
    gate-approved issue where that is older - on made-up families, so the edges are
    certain (an approved issue inside the last four is not kept twice; a family of three
    keeps all three) - and the working tree obeys it. An extra old issue is caught.
  * THE HISTORY FILE: one row per application version - every version git has ever had
    and the one in the working tree - each saying what changed, what it is limited to
    and what was considered; the facts beside them (date, Python edition, schema, plan)
    are the ones git holds. A release with no entry refuses to build.
  * EVERY ISSUE is listed - kept or not - and every issue that has left the working tree
    names a commit that really holds it, so the command beside it brings it back.
  * THE COVER states the rule and how to roll back; check_consistency holds both halves.

    python tools/test_r80.py
"""

import re
import subprocess
import sys
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import version_retention as VR                                        # noqa: E402
import build_version_history as BVH                                   # noqa: E402

fails = []


def check(ok, label, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'} {label}{'   ' + detail if detail else ''}")
    if not ok:
        fails.append(label)


def fam_issues(versions):
    return {v: Path(f"x_v{v}.xlsx") for v in versions}


print("\n1. the rule")
base = {f[0]: {} for f in VR.FAMILIES}
made = dict(base)
made["Development plan"] = fam_issues(["0.1", "1.0", "1.3", "2.0", "2.1", "2.2", "2.3", "2.4",
                                       "2.5", "2.10"])
made["Desktop prototype"] = fam_issues(["0.1", "0.2", "0.3"])
made["Desktop specification"] = fam_issues(["1.0", "1.4", "1.5", "1.6", "1.7"])
P = {f["family"]: f for f in VR.plan(made)}
dp = P["Development plan"]
check(sorted(dp["keep"], key=VR.vkey) == ["2.0", "2.3", "2.4", "2.5", "2.10"]
      and dp["keep"]["2.10"] == "current" and dp["keep"]["2.0"] == "approved baseline",
      "THE CURRENT ISSUE, THE THREE BEFORE IT, AND THE APPROVED BASELINE - and 2.10 is newer "
      "than 2.9, read as numbers", ", ".join(sorted(dp["keep"], key=VR.vkey)))
check(sorted(dp["go"], key=VR.vkey) == ["0.1", "1.0", "1.3", "2.1", "2.2"],
      "everything older goes")
check(len(P["Desktop prototype"]["keep"]) == 3 and not P["Desktop prototype"]["go"],
      "a family of three keeps all three")
ds = P["Desktop specification"]
check(sorted(ds["keep"], key=VR.vkey) == ["1.4", "1.5", "1.6", "1.7"] and ds["go"] == ["1.0"],
      "an approved issue already among the last four is not kept a second time")
real = VR.plan()
check(all(not f["go"] for f in real),
      "THE WORKING TREE OBEYS IT", f"{sum(len(f['keep']) for f in real)} issues kept")
extra = {f["family"]: dict(f["path"]) for f in real}
extra["Source data template"]["1.3"] = ROOT / "templates" / "PRAP_SourceData_Template_v1.3.xlsx"
caught = [f for f in VR.plan(extra) if f["go"]]
check(len(caught) == 1 and caught[0]["go"] == ["1.3"],
      "   (an old issue back in the working tree is caught - so the check above can fail)")

print("\n2. the history file")
out = BVH.OUT
check(out.exists(), "docs/PRAP_Version_History.xlsx exists")
wb = load_workbook(out, read_only=True)
check(wb.sheetnames == ["00_Cover", "01_Releases", "02_Document_Issues", "03_Retention"],
      "four sheets", ", ".join(wb.sheetnames))
cover = " ".join(str(c) for r in wb["00_Cover"].iter_rows(values_only=True) for c in r if c)
check("CURRENT issue and the 3 issues before it" in cover and "git checkout" in cover
      and "APPROVED" in cover,
      "THE COVER STATES THE RULE AND HOW TO ROLL BACK")
rows = [r for r in wb["01_Releases"].iter_rows(values_only=True)
        if r and re.fullmatch(r"\d+(\.\d+)*", str(r[0] or ""))]
hdr = next(r for r in wb["01_Releases"].iter_rows(values_only=True) if r and r[0] == "Application")
col = {h: i for i, h in enumerate(hdr)}
rels = BVH.releases()
check([r[0] for r in rows] == [x["app"] for x in reversed(rels)] and len(rows) >= 79,
      "ONE ROW PER APPLICATION VERSION, newest first - every version git has had, and this one",
      f"{len(rows)} releases, {rows[-1][0]} .. {rows[0][0]}")
empty = [r[0] for r in rows if not all(str(r[col[k]] or "").strip() and len(str(r[col[k]])) > 25
                                       for k in ("Changed", "Limitations", "Considerations"))]
check(not empty, "EACH SAYS WHAT CHANGED, WHAT IT IS LIMITED TO AND WHAT WAS CONSIDERED",
      ", ".join(empty[:5]))
facts = {x["app"]: x for x in rels}
wrong = [r[0] for r in rows if str(r[col["Schema"]]) != facts[r[0]]["schema"]
         or str(r[col["Plan"]]) != facts[r[0]]["plan"] or str(r[col["Date"]]) != facts[r[0]]["date"]]
check(not wrong, "the date, schema and plan beside each are git's", ", ".join(wrong[:5]))
r177 = next(r for r in rows if r[0] == "1.77")
check(r177[col["Change"]].startswith("R-79") and r177[col["Schema"]] == "19"
      and r177[col["Python edition"]] == "1.51", "1.77 is R-79, schema 19, Python edition 1.51")
notes = dict(BVH.RELEASES)
gone = notes.pop(rels[-1]["app"])
BVH.RELEASES.pop(rels[-1]["app"])
try:
    BVH.build()
    refused = False
except SystemExit as e:
    refused = rels[-1]["app"] in str(e)
finally:
    BVH.RELEASES[rels[-1]["app"]] = gone
check(refused, "   (a release with no entry is refused rather than built without one)")

print("\n3. every issue, and how to bring it back")
iss = [r for r in wb["02_Document_Issues"].iter_rows(values_only=True)
       if r and len(r) > 4 and re.fullmatch(r"\d+(\.\d+)*", str(r[1] or ""))]
named = {(r[0], str(r[1])) for r in iss}
kept = [(f["family"], v) for f in real for v in f["keep"]]
check(all(k in named for k in kept), "EVERY ISSUE IN THE WORKING TREE IS LISTED",
      f"{len(kept)} kept, {len(iss)} in all")
gone_rows = [r for r in iss if r[4]]
bad = []
for r in gone_rows:
    m = re.fullmatch(r"git checkout ([0-9a-f]+) -- (\S+)", r[4])
    if not m or subprocess.run(["git", "cat-file", "-e", f"{m.group(1)}:{m.group(2)}"],
                               cwd=ROOT, stderr=subprocess.DEVNULL).returncode != 0:
        bad.append(f"{r[0]} v{r[1]}")
check(gone_rows and not bad,
      "EVERY ISSUE THAT HAS LEFT THE WORKING TREE NAMES A COMMIT THAT HOLDS IT",
      f"{len(gone_rows)} restore commands checked against git" + (f"; bad: {bad[:3]}" if bad else ""))
fake = subprocess.run(["git", "cat-file", "-e", "HEAD:docs/PRAP_Development_Plan_v9.99.xlsx"],
                      cwd=ROOT, stderr=subprocess.DEVNULL).returncode
check(fake != 0, "   (a path the commit does not hold is refused by the same test)")
summ = [r for r in iss if not str(r[5] or "").strip()]
check(len(summ) <= 2, "each says what it changed", f"{len(iss) - len(summ)} of {len(iss)} with a summary")

print("\n4. held by check_consistency")
cc = subprocess.run([sys.executable, str(ROOT / "tools" / "check_consistency.py")], cwd=ROOT,
                    capture_output=True, text=True).stdout
check("version history:" in cc and "R-80" not in cc.split("NOTES")[0],
      "check_consistency reports the history and finds nothing against the rule")

print()
print("FAILURES: " + (", ".join(fails) if fails else "none"))
sys.exit(1 if fails else 0)
