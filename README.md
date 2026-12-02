# Project Resource Assignment Program (PRAP)

A local, single-file HTML application for simulating monthly resource demand across
simultaneously running projects, per project and per person. Source data lives in
Excel files kept outside the application; the Excel files are the archive of record.

## Status

| Step | Description | State |
|---|---|---|
| 1 | Development plan | **v2.0 APPROVED BASELINE** 2026-08-02 · v2.40 records Step 4 progress, schema 10, the standard monthly FTE as the month itself, manual monthly estimation, the calculated-FTE export, the settings check on import, the fixed Config row set, the must/conditional/incomplete rule classes, the periods-are-the-project window and the absorption of an unstaffed role's factor |
| 2 | Programming specification | **v1.0 APPROVED** 2026-08-02 |
| 3 | Prototype UI design | **v1.0 component list APPROVED** 2026-08-02 |
| 4 | Code generation | **`app/PRAP.html` built and verified** · awaiting your Gate 4 review |
| 5 | Finalisation | Not started |

Each step ends at a review gate. Work on a step begins only once the previous gate
is approved.

### A second product line — the desktop application

Requested 2026-08-13: the same simulation as a conventional installed program, which
keeps imported data across sessions. It is planned **separately**, under its own
document line and its own gates N1–N5, because the web application above is finished
and stays in service — the two are parallel products, not successor and predecessor.

| Step | Description | State |
|---|---|---|
| N1 | Development plan | **v1.0 APPROVED BASELINE** 2026-08-13 · Gate N1 closed |
| N2 | Programming specification | **v1.0 APPROVED** 2026-08-13 · Gate N2 closed |
| N3 | Desktop UI design | **v1.0 component list APPROVED** 2026-08-13 · Gate N3 closed |
| N4 | Build (Electron shell) | **In progress** — storage layer and shell built; the application launches |
| N4.5 | Import difference report | **Complete** 2026-08-25 — ask first, then per-sheet accept; never deletes |
| N4a | Build (Python shell) | **GATE N4a CLOSED** 2026-08-22 — it arrived, ran, imported and exported on the company PC |
| N5 | Release | Not started |

Both applications share one calculation engine, one data schema (version 8) and one
JSON interchange format, so they cannot disagree about a number. Nothing in that plan
amends the web application's plan, specification, component list or code.

**`app/PRAP.html` is now a build output, not a hand-written file.** Edit the part under
`src/` and run `python tools/build_app.py`; `check_consistency` fails if the committed
file and the sources disagree.

```
src/core/           1,210 lines   decides numbers — parse, validate, derive, calculate
src/ui/                           draws them — tables, charts, filters, the edit model
src/storage/web/       63 lines   the seam: one function reads a file, one writes one
src/storage/desktop/  487 lines   workspaces, atomic saves, versions, journal, the claim
src/shell/web/                    page markup and event wiring — the web build target
src/shell/desktop/                the Electron window, menu, IPC and data-folder rules
src/storage/python/   618 lines   the same storage, ported — for the Python shell
src/shell/python/   1,003 lines   a local server, file dialogs, and the page-side bridge
```

The desktop application runs: `npm install && npm start`. Two suites prove the parts
that can lose work — `tools/test_storage.mjs` (33 checks in plain Node, including
twelve kills mid-save and an eight-process race for one claim) and
`tools/desktop_smoke.js` (23 checks inside a running Electron window).

**There is a second shell under the same page.** Two company controls made it
necessary, and neither is worked around: an executable may *run* on the target laptop
but may not *arrive* (`R-N20` — e-mail refuses it), and data may not enter a browser
page through the file picker (`R-N21` — the dialog opens, a security message appears,
nothing imports). The Python shell answers both by removing what each control acts on.
What travels is `.py` text; the page carries **no file input, no drop handler and no
File API call at all** — Python reads the workbook and hands the bytes to the page over
`127.0.0.1`. `core/` and `ui/` are untouched, so there is still one engine.

```
python tools/build_python_app.py --zip   # dist/PM_APP_python_v1.7.zip, 168 KB
python tools/test_storage_py.py          # 80 checks — kills mid-save, an 8-process race
python tools/test_python_app.py          # 42 checks — a live server, a real browser
```

`test_python_app.py` starts the packaged application, points Chromium at it, has Python
read the 62-project dummy workbook off the disk, and compares **all 1,225 person-months
against the independent Python reference — worst difference 0.00e+00**. Eleven of its
checks are the socket's: loopback only, a per-launch key, `Host` and cross-site refused,
nothing served from disk.

The split was made along the fourteen section boundaries the single file already had, in
order, so the rebuilt file is **byte-identical** to the one that passed all thirteen
suites — sha256 `a428a225…`, unchanged. Identity is a stronger claim than equivalence,
and needs no argument.

## Repository layout

```
docs/         Plan and specification workbooks (.xlsx deliverables), and the
              AI-agent reference: PRAP_AI_Agent_Guide.md, prap_contract.json,
              PRAP_Manifest.json
docs/review/  Reviewer mark-ups, archived as received
tools/        Generator scripts - the reviewable source for the .xlsx documents
app/          The application HTML file            (from Step 4)
templates/    Blank source-data workbook           (from Step 4)
output/       Exported results and test evidence   (from Step 5)
```

### Carrying it to another PC

Two packagers, because two different readers ask. Neither writes anything until it has
proved the archive can re-derive what it carries.

```
python tools/package_source.py    # dist/PRAP_source_src_tools.zip    — what is written
python tools/package_release.py   # dist/PRAP_release_package.zip     — what was produced
```

`package_source.py` carries `src/` and `tools/` and nothing generated from them.
`package_release.py` carries the other side: the application, the desktop program, the
current documents, the workbooks, and `src/` + `tools/` beside them under `5_source/`.

**`PRAP_source_src_tools.zip` is committed at the repository root**, because `dist/` is
gitignored and a gitignored file cannot be downloaded from the repository page.
`package_source.py` writes that copy as well, rather than leaving it to somebody
remembering — left to memory it went six files behind, with `build_deck.py`,
`build_fte_doc.py`, `check_deck.py`, `fte_examples.py`, `package_release.py` and
`test_highlight.py` all written after it and none of them in it, while its name went on
saying it was the source. `check_consistency.py` check 13 now hashes it against a fresh
build and names the drift — which files are missing, which are left over, or that content
changed. It reports rather than fails on purpose: every commit touching `src/` or `tools/`
puts the copy one file behind, and making that a problem would oblige each such commit to
carry a freshly built megabyte of binary that git cannot delta. The fault was never that
drift existed, it was that nothing said so.

Both extract themselves to a temporary folder and rebuild before writing. The release
packager runs four checks — the application must come out **byte-identical** from the
source inside the archive, every file of the program must too, every path
`docs/PRAP_Manifest.json` calls current must be present, and every Python file in the
program must compile. Each was demonstrated against the breach it is for before being
trusted; the fourth is not redundant with the second, because a syntax error present in
both the source and the build rebuilds byte-identically and passes it.

**Only the current issue of each document goes in.** The repository keeps every
superseded version alongside — sixty-odd development plans, thirty-odd specifications —
and `PRAP_Manifest.json` exists to say which is in force. Carrying all of them would
quadruple the archive and leave the reader to work out which plan is the plan. The list
is read from the manifest and from this file's own "current" labels rather than typed into
the packager, so it cannot drift from them, and `tools/check_consistency.py` check 11
already holds those two to each other.

`dist/` is gitignored, so after a fresh clone the program and the deck are not there yet;
the packager says which command builds each rather than failing part-way through.

## If you are an AI agent, start here

**[`docs/PRAP_AI_Agent_Guide.md`](docs/PRAP_AI_Agent_Guide.md)** — instructions and
guidelines for using the application and the source-data template, written for a
language model rather than a person. Its machine-readable half is
[`docs/prap_contract.json`](docs/prap_contract.json): the schema, every column with its
type and meaning, the value lists, the `Config` parameters, the formula term by term,
the period derivation, all 25 validation rules, the interchange format and worked task
recipes. Both are generated from the template builder, the plan and the application
source, so neither can drift from what it describes.

You do not drive the application — it has no API. You produce and check the file it
reads:

```bash
python tools/prap_io.py to-json  data.xlsx -o data.prap.json   # read it as plain text
python tools/prap_io.py validate  data.prap.json               # the app's own rules
python tools/prap_io.py calculate data.prap.json --by person --flags
python tools/prap_io.py to-xlsx   data.prap.json -o data_draft.xlsx
```

`prap_io.py` runs the same rules and the same formula as the page, and
`tools/test_interop.py` proves the two agree — same findings at the same severities,
every person-month equal to 1e-6, on both worked examples. The application also loads a
`.prap.json` directly and has an **Export JSON** button, so text and workbook are
interchangeable in both directions.

### Analysing a plan — diagnosis, recommendations, what-if

**[`docs/PRAP_AI_Analysis_Guide.md`](docs/PRAP_AI_Analysis_Guide.md)** is the method for
handing a plan to an AI for analysis: a 0–100 score, what is short or overloaded, what
is coming, what to change, and a manager's "what if". A Korean edition is
[`docs/PRAP_AI_Analysis_Guide_ko.md`](docs/PRAP_AI_Analysis_Guide_ko.md). The arithmetic
is done in code and the AI explains it:

```bash
python tools/prap_analyze.py score   MyPlan_CalculatedFTE.xlsx --out analysis --pseudonymise
python tools/prap_analyze.py compare before.prap.json after.prap.json --out scenario
```

Either command reads the calculated export or a source plan. `tools/test_analyze.py`
proves that the application's export and the Python reference give the same scorecard.
Read the guide's data-handling section before anything leaves your PC: the export
names people.

[`docs/PRAP_Manifest.json`](docs/PRAP_Manifest.json) says which file is current, with a
sha256 for each — the repository keeps every superseded version alongside, so resolve a
document through the manifest rather than by sorting filenames.

## Documents

### Desktop application (second product line)

- `docs/PRAP_NewApp_Development_Plan_v1.19.xlsx` — **current.** Web plan R-79: **what you
  confirmed is saved before a hold can lapse** — while a window holds a team plan, changes
  confirmed with *Save changes* are saved into it after five minutes without input and when
  the window is hidden, so a session that times out has not taken confirmed work out of
  reach; changes still pending are never written this way, and a plan in My plans is not
  touched (`NR-STO-22`).
- `docs/PRAP_NewApp_Development_Plan_v1.18.xlsx` — superseded. Web plan R-63: a plan in
  **My plans** takes no editing hold, so it **never times out** (`NR-STO-20`); when a team
  plan's hold lapses and a colleague takes over, a **pop-up** says so and offers to keep
  your version (`NR-STO-21`); and the **file window** is redrawn — places down the side, a
  clickable path with back/forward/up, a type badge per file, "how long ago" and date
  groups, a filter, list or tiles, a details pane, the keyboard, and for a plan who saved
  it and who is editing it now (`NR-IMP-10`).
- `docs/PRAP_NewApp_Development_Plan_v1.17.xlsx` — superseded. A session that can no
  longer write the shared plan is offered to keep its version in its own folder (R-61).
- `docs/PRAP_NewApp_Development_Plan_v1.16.xlsx` — superseded. Amends `NR-DEP-17`:
  a page that has gone quiet no longer stops the application — only the close message
  does (web plan R-58).
- `docs/PRAP_NewApp_Specification_v1.11.xlsx` — **current specification.** Issued against
  desktop plan v1.19: when `bridge.js` saves what was confirmed (`saveConfirmed`,
  `idleCheck`, the hidden window) and what it saves — the state before the edits still
  pending.
- `docs/PRAP_NewApp_Specification_v1.10.xlsx` — superseded specification. Issued against
  desktop plan v1.18: which plans take no claim, the time-out pop-up, and the file window
  (`shell/python/filebrowser.js`) with what `fs/list` now returns.
- `docs/PRAP_NewApp_Specification_v1.9.xlsx` — superseded specification. Issued against
  desktop plan v1.17: how "Save my version to My plans" names, checks and opens the copy.
- `docs/PRAP_NewApp_Specification_v1.8.xlsx` — superseded specification. Issued against
  desktop plan v1.16: the shutdown rule, and what a window says and offers once the
  application behind it has stopped.
- `docs/PRAP_NewApp_Development_Plan_v1.14.xlsx` — superseded. Amends assumption
  `A-N01` to cite the web plan's `REQ-NFR-03` **by reference instead of restating it**:
  the row used to read "up to about 100 projects and 1,000 people", which became a false
  claim about another document the moment that requirement was amended at `R-47`. The
  desktop line sets no volume of its own — it renders the same tables from the same
  `core/`. Also **back-fills v1.13**, which was issued with no version-history row at all
  (`REQ-VC-04`), from the change that made it. `tools/check_consistency.py` now requires
  every controlled document to carry a history row for the version on its own cover.
- `docs/PRAP_NewApp_Specification_v1.6.xlsx` — superseded specification. Re-pinned to
  desktop plan v1.14 (sheet 11's traceability matrix is *read* from the plan, so it must
  name the current baseline), and **back-fills v1.5**, which had the same missing
  history row. No `NR-id` changes and no behaviour changes.
- `docs/PRAP_NewApp_Development_Plan_v1.13.xlsx` — superseded. **NR-DEP-17:** closing
  the browser now closes the console window too. The console window *is* the
  application; it used to outlive the page that is its window and then sit holding the
  port, the write claim and the data folder. The specification's value is in the four
  cases where it must *not* shut down — before any page has connected, on a reload, while
  another tab is open, and while somebody is still typing their name at sign-in.
- `docs/PRAP_NewApp_Development_Plan_v1.12.xlsx` — superseded. Records task **N4.5, the
  import difference report** — the last unbuilt piece of the approved specification.
  Also: **Gate N4a is closed:** the
  Python package arrived by e-mail, ran on the company PC, and imported and exported a
  workbook — reported from the machine that carries the controls. `R-N21`'s impact falls
  to Low (the control is still there; the tool no longer goes near it), and `R-N01` /
  `R-N09` fall away for this route because there is no executable to judge. Also records
  that **delivery is solved**: the Python package went through company e-mail without complaint, and the
  refusal that started this line was caused by the **executable inside** the earlier zip,
  not by the zip. `R-N20` narrows from HIGH/HIGH to Low/HIGH — it still bars an Electron
  package, and no longer bars anything anybody is building. Also adds **change C-N02, the
  Python shell**: `NR-SEC-01` amended (a loopback listener is permitted; an outbound
  connection is still forbidden) with `NR-SEC-04..06` around it, `NR-IMP-09` (the page
  carries no browser file interface), `NR-DEP-16` (Python 3.9+, standard library only),
  risk `R-N22`, and Step N4a on the WBS. Sheet `10a_Delivery` carries the four measured
  results and rules route C out. 75 requirements.
- `docs/PRAP_NewApp_Specification_v1.3.xlsx` — superseded. New sheet
  `05a_Python_Shell`: why there are two shells, the import path step by step, the six
  controls around the socket, and every difference from the Electron shell with whether
  a user can see it. Awaiting approval; nothing already approved is withdrawn.
- `docs/PRAP_NewApp_Development_Plan_v1.6.xlsx` — superseded. Records Step N4 progress,
  and the launch probe: an unsigned executable **ran on the requester's own machine**
  on 2026-08-15, so `A-N09` is evidence rather than assumption and `R-N01` falls from
  Medium/HIGH to Low/HIGH. Evidence at `docs/review/PM_APP_probe_result_2026-08-15.txt`.
- `docs/PRAP_NewApp_Development_Plan_v1.4.xlsx` — Baseline v1.0 plus
  **change C-N01, approved** 2026-08-13: `NR-IMP-08` (export is a supported way to edit a
  plan outside the application, and the round trip loses nothing) and assumption `A-N13`
  (one manager imports). 70 requirements. Gates N1–N3 all closed; Step N4 is open.
- `app/PM_APP_Prototype_v0.3.html` — **the Step N3 prototype.** Open it in a browser.
  It is *the real application* pre-loaded with the 62-project dummy dataset: every tab,
  table, chart and figure is computed by the engine that will ship, with the desktop
  chrome around it and the eight new screens over the top. `tools/test_demo.py` compares
  all **1,225 person-months against the Python reference on every run — worst difference
  0.00e+00**, so if a number looks wrong there it is wrong in the product.
- `app/PM_APP_Prototype_v0.1.html` — the same eight screens on their own, for reading the
  wording without the application behind it.
- `docs/PRAP_NewApp_Component_List_v1.0.xlsx` — **APPROVED** 2026-08-13, closing Gate N3
  and authorising Step N4. 21 components, the 9-entry divergence register `NR-PAR-04` requires, all 18
  user-visible strings in one place, and 6 points settled.
- `docs/PRAP_NewApp_Development_Plan_v1.0.xlsx` — **THE APPROVED BASELINE** (2026-08-13),
  closing Gate N1 and authorising Step N2. The application is **Project Management APP**
  (`PM_APP`). 14 sheets: 69 requirements
  (NR-ids), the one-engine/two-shells architecture, the workspace persistence model and
  its write protocol, the sharing model on its own sheet, 32 engineering decisions
  (N-01…N-32, all confirmed by the approval), 19 risks, a five-gate work breakdown, and
  all 18 questions answered across six review rounds. Generated by
  `tools/build_newapp_plan.py`. It does not supersede or amend anything below.
  The constraints it fixes:
  - **Windows 10/11 only.**
  - **Non-installed** — a folder copied and run in place, writing nothing outside itself
    and no registry entry of any kind.
  - **Shareable** — one copy on a network folder may serve several people, so the data
    location is resolved by a fixed, visible rule.
  - **Single writer, many readers** — while one session is editing, no other may update.
    The claim is taken at the *first edit*, not at open, so reading is never blocked;
    it is kept alive by a 30-second heartbeat and expires after 30 minutes of silence,
    so a crashed session frees the plan by itself; and a reader whose figures have been
    superseded is told, rather than quoting stale ones.
  - **Named users** — the application asks who you are at launch (name and department,
    nothing else), so a colleague who cannot edit is shown who is holding the plan,
    which department to ask, and when it frees. The department comes from the same
    vocabulary as `Person.department` in the source schema rather than being typed
    afresh. Declared, not authenticated: it answers "who is editing this", and no more.

  Two items were resolved by the approval rather than by a seventh round: the reading
  taken of the Q-N04 answer is adopted, and the documents keep the `PRAP_NewApp_` prefix.
  Both remain correctable — say so and they change under a v1.1.
- `docs/PRAP_NewApp_Specification_v1.2.xlsx` — **APPROVED** 2026-08-13. v1.0 closed Gate
  N2; change C-N01 added five clarifications from the Gate N3 review. This issue governs
  Steps N4 and N5.
  13 sheets: the storage interface and its capability flags, the workspace file format,
  the desktop shell and its launch sequence, the save protocol and recovery, the write
  claim with its state table and every message a user will read, user identity, the
  import difference report, packaging and the folder. All **69 requirements traced**,
  none unspecified — and the NR-ids are read out of the approved plan when the workbook
  is generated, so a requirement cannot be dropped between the two documents.

  It deliberately does **not** restate the data schema, the validation rules or the
  calculation. Those are specified once in `PRAP_Programming_Specification_v1.0.xlsx`
  and both applications are built from the same `src/core/`.
- `docs/review/` — your mark-ups, archived as received: the plan at v0.6 and the
  specification at v0.1.
- `docs/PRAP_NewApp_Development_Plan_v0.7.xlsx` … `_v0.1.xlsx` — superseded drafts.

### Web application (first product line)

- `docs/PRAP_Development_Plan_v2.88.xlsx` — **current.** 117 requirements, 43 live
  validation rules, source schema version **19**. The latest change is **R-79**: **the
  override for all of a person's assignments is kept, so it can be changed or taken back**
  — one row on a new sheet, `PersonPeriodWeightAll` (person, months, `multiply_by` or
  `set_to`, reason), applied on top of each assignment's own weight and shown in Weight
  overrides with *Edit* and a cross (`REQ-PSN-08`, `V-42`); **each project's status beside
  its name** on the Project timelines and in Resource by project / by person
  (`REQ-DSH-41`); **a Must fix can be accepted and stays Must fix** (`REQ-DSH-29`); and, in
  the desktop edition, what was confirmed is saved before a hold can lapse (`NR-STO-22`).
  Before it, **R-78**: **a click
  straight after a change in the team dialog is no longer lost** — the change waits until
  the press is over, and every button applies it first (`REQ-DSH-23`); and **a Save that
  grows a project into a month a manual figure lacks now asks** — `V-31` is conditional,
  named at Save, May keep on Data issues, with *Fill missing month(s)* beside it. Before
  it, **R-77**: **the team
  dialog keeps the caret where it was going** — every change redraws it, and since its
  dates became typed boxes (R-75) a Tab, a click into the next field or a choice from a
  list had left the caret nowhere; the field it was going to is now given it back
  (`REQ-DSH-23`). Before it, **R-76**: **a period
  named as General assumptions does not name it is May keep, not Must fix** — `V-15` is
  conditional now: reported, asked about at Save and kept if you say so; it reads the
  period list on General assumptions, says the name's months take a standard of 1.00, and
  `V-19` is no longer raised beside it (`REQ-PRJ-12`). Before it, **R-75**: **a pick in a
  card leaves the card where it was** — choosing a value from a value list, or a day from
  the calendar, had closed a project's or person's card, because the pick was made on the
  press and the card was redrawn before the release; it is now made by the click, and the
  card closes only for a press and release on its backdrop (`REQ-DSH-30`). **The calendar
  is one size and stays in one place** — six weeks every month, the days either side faint
  and pickable, on the side of the cell chosen when it opens (`REQ-IMP-12`). **A date can be
  typed as yyyymmdd** — `20261130` — and is read so from a workbook, as text or as a number
  (`REQ-NFR-05`); the team dialog's *From* and *To* take it too, with the same calendar
  (`REQ-DSH-23`). Before it, **R-74**: **the print
  holds the timeline and nothing else** — *Print / PDF* had printed the whole Overall tab,
  because the browser's preview was redrawn after the page had been put back; the print is
  now a document of its own, printed from a frame out of sight, and the page is never
  touched (`REQ-DSH-40`). Before it, **R-73**: **the Project
  timeline can be printed** — *Print / PDF* at the top right of the Overall tab's Project
  timeline prints the projects the filters leave on landscape pages through the browser's
  print dialog (*Save as PDF* makes the file), one row per project kept whole, with the
  section's head — title, filters, dates covered, years and months — repeated on every
  page and the pages numbered (`REQ-DSH-40`). Before it, **R-72**, five requests:
  **the band at the top is folded** to one row while a plan is open — how many open issues
  must be fixed, may be kept or are warnings, each opening its level on Data issues, and
  the save controls; **Details** opens the rest, and a message given while it is folded
  appears in the window's lower right corner for a few seconds (`REQ-DSH-37`); **Data
  issues comes before General assumptions**, and **the source-data tabs carry their number
  of projects and people** (`REQ-DSH-38`); **every section's explanation is at its foot**,
  folded under *About this section* (`REQ-DSH-39`); and **one weight override for all of
  a person's assignments** — the months, the weight (each multiplied, or each set) and why,
  shown assignment by assignment before ordinary override windows are written, with any
  window already there taken over inside the months and kept outside them
  (`REQ-PSN-08`). Before it, **R-71**: **a type can
  use another type's period derivation rules** — `PeriodRule.same_as_type` (schema 18), on
  a row with a type and no period, makes the type follow another's rules, live, with a
  period it states a rule of its own for kept as the exception (`REQ-CAL-22`); **Rules for
  <type>: its own / the same as <type>** above each type's table on General assumptions, the
  other type's lines shown with **Override**, and Auto derivation's preview naming whose
  rules are used (`REQ-DSH-36`). The shipped files have Biosimilar CT (Healthy) follow
  Biosimilar CT (Patient). Before it, **R-70**: **the period
  derivation rules are the plan's** — a new sheet, `PeriodRule` (schema 17), holds them by
  project type: each period's start and end a milestone plus or minus days, a date whose
  milestone is missing following the neighbouring period, a period with neither milestone
  left out (`REQ-CAL-21`); they are kept in **Period derivation rules** beside Period
  colours on General assumptions, and Auto derivation shows every date and how it was found
  before writing anything (`REQ-DSH-35`). Before it, **R-69**: **the cards
  are where a record is changed** — every field, the team or assignments, the milestones
  and the periods typed into in place, through the tables' own cells (`REQ-DSH-30`);
  **the assumption matrices are typed into**, an empty place creating its row
  (`REQ-DSH-31`); **the Overall names open their cards** (`REQ-DSH-32`); **a Data issues
  tab** — every finding and allocation problem by level, category and record, sortable and
  groupable, each with its fix beneath it and Accept for what is deliberate
  (`REQ-DSH-29`); **Version information** first on General assumptions (`REQ-DSH-33`); and
  **the findings banner and the save bar as one band** (`REQ-DSH-34`). Before it,
  **R-68**: **the timeline's years stay on screen** — a bar held at the top of the Project timeline's
  scroll region, Today marked in it (`REQ-DSH-27`); and **a Project status filter**,
  Planned / Active / On hold / Completed in that order, narrowing every tab
  (`REQ-DSH-28`). Before it, **R-67**: **the page
  is the window** — no 1400px column, and every chart drawn to the width it gets, so the
  extra width goes to the plot and the text stays its designed size (`REQ-DSH-24`);
  **one project or one person on one card** — a saved name in the Projects and People
  tables opens a single scrolling pop-up with everything about it, cross-linked between
  projects and people, renaming moved to a pencil beside the name (`REQ-DSH-25`); and a
  **visual refresh** in both themes (`REQ-DSH-26`). Before it, **R-66**: **a
  project's team is changed where the project is looked at** — a *Team* button on every
  row of Resource by project and *Change team* on the project's Utilisation open one
  dialog to swap, re-role, add or remove people, each shown with their load; every change
  is an ordinary edit of the Assignment sheet, so it shows on the person tab at once and
  is kept by Save (`REQ-DSH-23`). Also `app/PRAP_Demo.html`, the application with the
  dummy plan already loaded. Before it, **R-65**: **today is
  marked wherever months are drawn** — a dashed *Today* line on every monthly chart and
  through the Project timeline, the current month's column outlined in Resource by
  project and Resource by person, and its row marked in Monthly estimation
  (`REQ-DSH-21`) — and **Source data (person) gains a Project timeline** of the selected
  person's projects, with a bar for when they are on each (`REQ-DSH-22`). Before it,
  **R-64**: the
  highlight palette for milestones and periods grows from five colours to **thirteen** —
  red, orange, yellow, lime, green, teal, cyan, blue, navy, purple, magenta, pink, brown —
  distinct in both themes, offered even in workbooks made before them, each shown as a
  swatch in the chooser (`REQ-PRJ-17`). Before it, **R-63** (Python edition: the new file
  window, and no time-out on a plan of your own) and **R-62**: **an issue a
  manager has reviewed is shown as reviewed**. Click any short, over or not-staffed month
  in Resource by project and the month opens with a **Manager review** box — Confirmed -
  no issue, Accepted or To be fixed, who confirmed it and why, optionally over the whole
  run of months — kept on a new `IssueReview` sheet. The first two close the issue: it
  stays marked but is drawn **muted**, the counts leave it out and count it apart, and
  clicking it shows the decision and its reason at any time, to change or remove. If the
  month's gap moves after the review, the month opens again marked *re-check* (`V-40`).
  The Standard vs staffed list runs by project ID, then month, and lists every month.
  A workbook from before schema 16 still opens. Before it, **R-60** and
  **R-61**. **Period colours are an assumption**: a new `PeriodHighlight` sheet, edited
  under **Period colours** on the General assumptions tab, gives each period name a
  default colour for every project; a project's own Highlight on its Periods table wins,
  and a period with neither is gray. The shipped defaults restore start-up red, conduct
  green and close-out orange as data you can change, and periods derived from milestones
  take them too. A workbook from before schema 15 still opens. And in the Python
  edition, **a session that can no longer save into the shared plan** — its hold lapsed
  and was taken over, or a colleague saved since — is offered **Save my version to My
  plans**: a new file in the person's own folder, the team's plan untouched. Before them,
  **R-59**: the
  **Periods table has a Highlight column** like the Milestones one. A project's period
  can be given one of five colours (thirteen since R-64) and the Project timeline draws it in that colour on
  both tabs; **a period with no colour is drawn gray**, still shaded by its weight. This
  replaces the old one-hue-per-period-name colouring. `ProjectPeriod.period_highlight`
  steps the source schema to 14 (template v1.18, examples v1.20 and v1.12); a value naming
  no colour is `V-38`. No figure moves. Before it, **R-58**: "the change
  log could not be written to the audit folder … Failed to fetch" was **the Python
  application having stopped behind its window** — its watchdog gave up after fifteen
  minutes without a heartbeat, which a sleeping browser tab or laptop reaches. The audit
  archive itself works. Only the page closing stops the application now, and a window
  whose application has stopped says so and offers downloads of the plan and the
  unarchived change log. Before it, **R-57**, a defect in
  the Python edition's file browser: **double-clicking a folder skipped it** — the first
  click opened it and the second landed on a row of the redrawn list and opened that too,
  so a level-1 folder's own sub-folders never appeared. Before it, **R-56**, five things
  about finding your way: the **Project and Person filters list names** (with a search
  box); a **project or person added with + row stays selected** through typing and Save,
  so the details typed next go to it; **Resource by project** says whether each project's
  figures are **Auto or Manual**, marks every month with a stated figure, can be
  **narrowed to problem projects**, and counts **not-staffed** months on its control,
  the tile and the Standard vs staffed list; and files are found by date — the Python
  edition's file browser shows **modified date, newest first**, and exported names carry
  the date and time. Before it, **R-55**: the
  **calculated-FTE export now says which projects are short**, so it can be analysed
  outside the application — by a person or by an AI. `ProjectMonth` gains `demand_fte`,
  `staffed_fte`, `gap_fte` and `gap_dir`, and a row for every month a project's periods
  ask for and **nobody is on** (`V-36`), which used to be dropped — the largest shortfall
  was the one the file could not show. `Flags` gains project runs (short of standard, over
  standard, unallocated demand) and `Summary` the matching totals. The gap is always the
  *whole project's*, whatever filter is on, and the ReadMe warns against summing
  `Detail.demand_fte`, which repeats on every person's row. `PersonMonth` gains the months
  a person is employed and on nothing (`flag = unassigned`), so the file shows who is
  free. Alongside it, `tools/prap_analyze.py` and `docs/PRAP_AI_Analysis_Guide.md` turn
  the export into a scorecard an AI can explain. Before it, **R-54**, both halves
  of it raised by a reader looking at the screen. **Three cell marks were printing their
  own CSS escape**: the arrow `REQ-DSH-15` puts on a month off its standard, in both
  directions, and the warning sign `V-33` puts on a clashing cell, were written
  `content:"\\25B2"` where `content:"\25B2"` was meant — so every marked month carried
  the text `\25B2` in its corner instead of **▲**, for weeks. The suite covered those
  marks and passed throughout, because it asked only whether the content was non-empty.
  And the **Order column is no longer drawn on Milestones**: `milestone_seq` orders
  nothing — both engines place a milestone on the timeline by its *date* — so its pop-up,
  which claimed otherwise, was a false statement about the screen it was on. `period_seq`
  is deliberately kept. Before it, **R-53**, two things
  about finding your way around a screen. The **Standard vs staffed list can be narrowed**
  — by direction, by project, and by a smallest gap worth looking at — and the narrowing
  reaches the *list* only: the tile and the control in the panel head go on counting every
  month off its standard, because they are the alarm and an alarm that followed somebody's
  own view would be lying about the plan. And **`REQ-DSH-19`**: a row's identity now stays
  on screen while its table scrolls sideways. The `Project` sheet is 25 columns in a panel
  that shows less than half of them, so the far columns were being edited on an unlabelled
  row; the handle, `project_id` and `project_name` are frozen at the left edge and the rest
  slides under them. Before it, **R-52 —
  `REQ-DSH-15` amended, Standard vs staffed moves onto Resource by project**: every month
  that list names is a cell in that table, and the two sat a scroll apart. It opens from a
  control in that panel's head — and the control **states the finding** rather than naming
  the screen behind it (how many project-months are off their standard, and in which
  direction), because the reason the list was a panel at all was that a silent fault must
  not sit behind a click. The move also exposed a defect of its own: the tile that was
  meant to jump to the list had never once worked — the pop-up handler runs in the
  **capture** phase and swallowed the click on a `div` declaring `role="button"`. Before
  it, **R-51 — `REQ-DSH-18`, any section can take the whole screen**: the page is 1400px wide at most
  and an entry table is capped at 340px, so a sheet twenty-two columns wide was filled in
  through a window about a fifth of its size. Every panel holding a bounded scroll region
  now carries a control that draws it against the viewport instead of the column — the
  same panel, not a copy, so editing, validation, the type-ahead and the column filters
  work inside it untouched. The sticky band carrying **Save** is lifted above it rather
  than covered. Before it, **R-50 — `REQ-PRJ-14`, a milestone can be marked in a
  colour**: the Project timeline drew every
  milestone the same black triangle, so the two or three a reader is actually scanning
  for were indistinguishable from the twenty merely on the plan. `Milestone` gains
  `milestone_highlight`; the colours live in the `Lists` sheet and what the application
  reads is the colour WORD inside the value, so a team may record what their colour means
  and keep both. `V-37` reports a value naming no colour. Before it, **R-49 —
  `REQ-DSH-17`, the dashboard shows what an unstaffed month asks for**: a dot in
  *Resource by project* was a statement, and the wrong one — it says the month costs
  nothing, when what it costs is exactly what its standard says. The figure is now drawn
  in the cell, as **demand and never as resource**: no filled scale, an outline and a
  hatch, italic, and a `◦` glyph so the difference is not carried by colour alone. It is
  **never added to any total** — those stay the applied figure, so the project and person
  tables still reconcile (measured: 713.78 against 713.78 with an unstaffed project
  present, and 38.05 unallocated beside them) — and is totalled on a line of its own.
  Filled only where the calculation produced no figure at all, so nothing existing moves.
  Before it, **R-48 — `V-36`, a project with nobody on it says what it needs**: until its first assignment the
  project is *listed* — a row in Resource by project, a band on the timeline, counted in
  the projects tile — with every one of its months **empty** and nothing on the demand
  charts. A row of blanks reads as a project that costs nothing rather than one nobody
  has been put on yet, which is the same failure `V-34` exists for. Nothing
  reported it either — `V-34` compares demand against applied, but it is built from the
  assignment lines, so the one project short by the *whole* of its standard was the only
  shortfall the shortfall rule could not see. `V-36` is information, classed
  `incomplete`, and carries the figure: *needs 38.05 FTE-months across 24 months,
  peaking at 1.86 in 2026-10*. Before it, **R-47 — `REQ-NFR-03` amended to 100 projects and 150
  people, measured rather than asserted**, which also withdraws the row-virtualisation
  clause of `REQ-DSH-09`: it was recorded as built for five weeks without existing, and
  measurement put the rendering budget's crossing point at about 400 people, so the
  requirement moved and the code did not. The revisions between v2.40 and here are each
  summarised on the plan's own sheet `01_Version_History`, which is the authority —
  this list summarises the landmarks, and `docs/PRAP_Manifest.json` (with a sha256 per
  file) is what says which file is current.
- `docs/PRAP_Programming_Specification_v1.57.xlsx` — **current specification.** Schema 19.
  Records `PersonPeriodWeightAll` and how `weightOf()` applies it, `V-42`, the rewritten
  override dialog and table (`ui/13g_override.js`), the status mark, accepting a must-fix,
  and the desktop edition's save of what was confirmed (R-79).
- `docs/PRAP_Programming_Specification_v1.56.xlsx` — superseded specification. Schema 18.
  Records the team dialog's change queue (`TEAM_Q`, `teamFlush`), and `V-31` as
  conditional with its fill offered on Data issues (R-78).
- `docs/PRAP_Programming_Specification_v1.55.xlsx` — superseded specification.
  Records how the team dialog notes where the focus was going and gives it back after the
  redraw, and `V-36` in the Python reference's class register (R-77).
- `docs/PRAP_Programming_Specification_v1.54.xlsx` — superseded specification.
  Records `V-15` as conditional, read against `periodOrder()`, with `V-19` for listed
  names only, and its Data issues fix the period list (R-76).
- `docs/PRAP_Programming_Specification_v1.53.xlsx` — superseded specification.
  Records picks made on the click (`SUGG`, `CAL`), the card's backdrop rule, the calendar's
  six weeks and kept side, the team dialog's date boxes (`data-caldate`), a panel closing
  when its field is redrawn away, and `basicDate` — yyyymmdd as text or as an integer (R-75).
- `docs/PRAP_Programming_Specification_v1.52.xlsx` — superseded specification.
  Records the print as a document of its own (`timelinePrintDocument`, `PTL_CSS`,
  `iframe#ptlframe`), with nothing on the page to put back (R-74).
  Records the printed timeline (`ui/13h_print.js`: `printTimeline`, `preparePrintTimeline`,
  `timelinePrintHTML`, `ptlCleanup`; `#printroot`, the `@page` set for the print only)
  (R-73).
  Records the folded band (`bandState`, `flashBanner`, `#bandmini`), the tab counts
  (`tabCounts`), the explanations at each section's foot (`foldAbout`, `details.about`)
  and the override for every assignment (`ui/13g_override.js`: `overrideAllPlan`,
  `applyOverrideAll`, dialog `#ppwdlg`) (R-72).
  Records `PeriodRule.same_as_type` and how a type's rules are resolved through it
  (`rulesFor`, `ruleSource`, `M.periodRuleLink`), the Rules choice and Override
  (`setRuleSource`, `overridePeriodRule`), V-41's link cases, and the column a file that
  predates it is given on Save and Export (R-71).
  Records the PeriodRule sheet and the derivation by rule (`deriveByRule`, `derivationPlan`,
  the preview `#derivedlg`) and V-41 (R-70).
  Records the card's cells (`cardCell`, `cardFields`, `cardAdd`), the matrices' cells and
  `matrixCreate`, and the Data issues tab (`ui/13f_issues.js`: `issues()`, `loadIssues()`,
  `S.issueView`, `S.issueAck`) (R-69).
  Records the timeline's year bar (`div.gaxis`) and the status filter (`statusOf`,
  `NO_STATUS`) (R-68).
  Records how a chart is drawn to the room it has (`CHART_ROOM`, `fitW`, `withRoom`), the
  card (`ui/13e_card.js`), the name cell and its rename path, and why the pop-up moves
  into an open dialog (R-67).
  Records the Team dialog (`ui/13d_team.js`) and how its changes go through the ordinary
  edit path (R-66).
  Records where today is drawn and how (`monthAxis`, `markNow`), and the person's own
  Project timeline (R-65).
  Records the thirteen-colour palette, how a colour word is read, and what the chooser
  offers a workbook whose Lists predate it (R-64).
  Sheet 03 carries the `IssueReview` sheet and sheet 07 gains `V-40` (R-62): when a review
  closes a month, how the click reaches it, and the run a review covers.
  Sheet 06 records the name-labelled filters, the sticky selection of a new row and the
  Resource by project controls (R-56).
  Sheet 08's results workbook carries each project-month's demand, staffed figure and gap,
  and the project flags beside the person ones (R-55).
  Sheet 06 records what the Standard vs staffed controls may narrow and what they may not
  (R-53), which columns a source-data table may freeze (R-53), where that list opens from
  and what its control must say (R-52). Its `Global` section carries the full-screen rule (R-51), where it belongs
  because it applies to every panel on every tab rather than to one of them.
  Sheet 03 carries `Milestone.milestone_highlight` and sheet 07 gains `V-37` (R-50);
  before them, sheet 07 gained `V-36` (R-48) and sheet 06's Table A the unallocated
  figure (R-49).
  Its `Rendering at the target volume` section is now measurements rather than estimates,
  and states the quantity it had been missing: the Overall tab's cost follows
  `projects + people` rows × horizon months, so 50 × 200 and 100 × 150 are the same
  rendering problem.
- `docs/PRAP_UI_Component_List_v2.23.xlsx` — **current component list.** `S-11` (the
  overrides for all assignments, kept) and `O-19` (the status beside a project's name) are
  new; `S-10` and `G-14` amended (R-79).
- `docs/PRAP_UI_Component_List_v2.22.xlsx` — superseded component list. `O-15` and
  `G-14` amended: no lost click in the team dialog; `V-31` May keep with its fill (R-78).
- `docs/PRAP_UI_Component_List_v2.21.xlsx` — superseded component list. `O-15` amended:
  the team dialog keeps the caret where it was going (R-77).
- `docs/PRAP_UI_Component_List_v2.20.xlsx` — superseded component list. `G-14` amended:
  a period name not on the list is May keep, and its fix is the period list (R-76).
- `docs/PRAP_UI_Component_List_v2.19.xlsx` — superseded component list. `E-07` amended:
  a pick leaves the card open; `E-04` amended: the calendar is one size in one place, and
  takes YYYYMMDD; `O-15` amended: the team dialog's dates use it (R-75).
- `docs/PRAP_UI_Component_List_v2.18.xlsx` — superseded component list. `O-18` amended:
  the print is a document of its own (R-74).
- `docs/PRAP_UI_Component_List_v2.17.xlsx` — superseded component list. Adds `O-18`,
  Print / PDF of the Project timeline (R-73).
- `docs/PRAP_UI_Component_List_v2.16.xlsx` — superseded component list. Adds `G-17`,
  the band folded; `G-18`, the tabs in order and counted; `G-19`, About this section; and
  `S-10`, the weight override for every assignment; `G-14` and `G-16` amended (R-72).
- `docs/PRAP_UI_Component_List_v2.15.xlsx` — superseded component list. Adds `A-08`, a
  type's Rules choice and the other type's lines with Override; `A-07` and `P-11` amended
  (R-71).
- `docs/PRAP_UI_Component_List_v2.14.xlsx` — superseded component list. Adds `A-07`, Period
  derivation rules, and `P-11`, the Auto derivation dialog (R-70).
- `docs/PRAP_UI_Component_List_v2.13.xlsx` — superseded component list. Adds `G-14`, the
  Data issues tab; `G-15`, Version information; `G-16`, one band for the findings and the
  save bar; `E-07`, the card is where the record is changed; `A-06`, the matrices are typed
  into; and `O-17`, names open their cards (R-69).
- `docs/PRAP_UI_Component_List_v2.12.xlsx` — superseded component list. Adds `O-16`, the
  Project status filter, and `X-19`, the timeline's years stay on screen (R-68).
- `docs/PRAP_UI_Component_List_v2.11.xlsx` — superseded component list. Adds `P-09`, the
  name link; `P-10` and `S-09`, the project and person cards; `X-17`, the page is the
  window; and `X-18`, one visual system (R-67).
- `docs/PRAP_UI_Component_List_v2.10.xlsx` — superseded component list. Adds `O-15`, the
  Team dialog (R-66).
- `docs/PRAP_UI_Component_List_v2.9.xlsx` — superseded component list. Adds `X-16`, Today
  on every chart and month table, and `S-08`, the person's own Project timeline (R-65).
- `docs/PRAP_UI_Component_List_v2.8.xlsx` — superseded component list. Adds `O-14`, the
  Manager review in the month dialog (R-62).
- `docs/PRAP_UI_Component_List_v2.7.xlsx` — superseded component list. Adds `A-05`, Period
  colours on the General assumptions tab (R-60).
- `docs/PRAP_UI_Component_List_v2.6.xlsx` — superseded component list. O-10's colour rule
  is superseded at R-59: a period is drawn in the colour chosen for it, gray otherwise.
- `docs/PRAP_UI_Component_List_v2.5.xlsx` — superseded component list. 70 components;
  `X-15` is new — a row's identity stays put while its table scrolls sideways (R-53) —
  `X-14` takes a section full screen (R-51), and `O-12` moved onto Resource by project
  (R-52) and gained its filter (R-53). Closes `X-04`, the one item v2.0 left open: row virtualisation is not built and, at the
  volume `REQ-NFR-03` now names, not required — recorded as a decision with its figures
  rather than as a defect.
- `docs/PRAP_Development_Plan_v2.40.xlsx` — superseded. 81 requirements, 31 live
  validation rules (V-25 and V-28 retired), source schema version 10. Carries changes
  **R-32 — a project-month IS its standard, and the people on it divide it**,
  **R-31 — the standard monthly FTE is where a figure gets its size** (`REQ-CAL-19`,
  schema 10),
  **R-30 — a figure can be stated instead of calculated** (`REQ-CAL-18`, schema 9),
  **R-29 — the application exports its answers as well as its questions**,
  **R-28 — an import says which settings it brought**, **R-26 / R-27 — the
  `capacity_unit` note and the fixed Config row set** (all below),
  **R-21 to R-25 — the five review points** (the calendar, the period generator, the
  drawn scrollbars, the sticky band and the rule classes), **R-20 — the periods are the
  project** (`REQ-CAL-17`), **R-19 — the role/factor check reports without refusing**,
  **R-18 — V-28 retired** (all below) and **R-17 — an
  empty post still costs the project** (`REQ-CAL-16`: a role that carries a factor and
  that nobody holds in a month has that factor added to whoever covers for it, named by
  `RoleFactor.absorbed_by`) and the cross-checks between the assumptions and the data
  (`V-27` error; `V-29` information). It also carries **R-13 — a shared role is a shared
  cost** (`REQ-CAL-14`: where several people hold the same role on one project in one
  month, the role factor is divided between them) and **R-14 — the delivered default
  assumptions** (`PeriodWeightStandard` and `RoleFactor` arrive filled in, and the
  application's blank start seeds the identical figures). It also records change
  **R-12 — the work scope, and the biosimilar split** (2026-08-20):
  `work_scope_type` joins `PeriodWeightStandard`, `RoleFactor` and `Project`, so both
  standards keys become `project_type + clinical_phase + work_scope_type + period_name`
  (plus `role_name` on `RoleFactor`); `Biosimilar CT` becomes `Biosimilar CT (Healthy)`
  and `Biosimilar CT (Patient)`; `V-25` and `V-26` are added.
- `docs/PRAP_Programming_Specification_v1.14.xlsx` — superseded. Schema 10
  (the load formula, `standard_fte`; the `MonthlyEstimate` sheet, `estimation_type`,
  `V-31` and `V-32`; the two-step
  lookup, the new keys, `absorbed_by`), the absorption arithmetic worked
  through, the cross-data rules, the shared-role division with its worked
  reasoning, and where the delivered defaults come from.
- `docs/PRAP_Development_Plan_v2.0.xlsx` — **THE APPROVED BASELINE** (Dan, 2026-08-02),
  superseding v1.3. It carries the nine changes made across the review rounds:
  R-05 (`project_type` splits into `NewDrug CT` and `Biosimilar CT`, schema version 3),
  R-06 (target volume 100 projects / 1,000 people, `Should` → `Must`), R-07 (both
  allocation thresholds absolute, under-allocation floor 0.80 → 0.60), R-08
  (a repeated period name must be distinguishable on screen), R-09 (the
  component-list review: a tab for the standing assumptions, and row insertion) and
  R-10 (the role factor is keyed on project type, clinical phase, period and role) and
  R-11 (the two conduct stretches are named apart, so `ProjectPeriod` is keyed on
  `project_id + period_name`; schema 4 → 5), R-12 (two `PersonPeriodWeight` rules
  that were specified but never implemented, now closed; V-24 added) and R-13 (the DB
  lock milestones emphasised, and a project utilisation graph added as REQ-DSH-12).
- `docs/PRAP_Development_Plan_v1.3.xlsx` — **the approved baseline** (Dan, 2026-08-01);
  65 requirements, 21 validation rules, 11 engineering decisions.
- `docs/PRAP_Development_Plan_v2.25.xlsx`, `_v2.24.xlsx`, `_v2.23.xlsx`, `_v2.22.xlsx`, `_v2.21.xlsx`, `_v2.20.xlsx`, `_v2.19.xlsx`, `_v2.18.xlsx`, `_v2.17.xlsx`, `_v2.16.xlsx`, `_v2.15.xlsx`, `_v2.14.xlsx`, `_v2.13.xlsx`, `_v2.12.xlsx`, `_v2.11.xlsx`, `_v2.10.xlsx`, `_v2.9.xlsx`, `_v2.8.xlsx`, `_v2.7.xlsx`, `_v2.6.xlsx`, `_v1.9.xlsx`, `_v1.8.xlsx`, `_v1.7.xlsx`, `_v1.6.xlsx`, `_v1.5.xlsx`, `_v1.4.xlsx`, `_v1.2.xlsx`, `_v1.1.xlsx`, `_v1.0.xlsx` — superseded.
- `docs/PRAP_Development_Plan_v0.4.xlsx` … `_v0.1.xlsx` — superseded drafts.
- `docs/review/` — reviewer mark-ups, kept unedited so the review trail is auditable.
- `docs/STEP2_OPEN_POINTS.md` — points raised while building the template, for the
  specification to settle.

### Step 4 deliverable — the application

- `app/PRAP.html` — **the application.** One file, offline, no network and no install.
  Open it in a browser and take either way in: **load a source workbook**
  (`.xlsx` or `.prap.json`), or **start blank** and type the plan in. Both open the same
  four tabs, run the same rules and export to the same `.xlsx`.

  It carries its own `.xlsx` reader and writer. An `.xlsx` is a ZIP of XML; the browser
  supplies `DecompressionStream` for the deflate entries and `DOMParser` for the XML,
  and a ZIP written with STORED entries needs only a CRC32. Vendoring a spreadsheet
  library would have been quicker and would have cost the single-file property that
  decision D-01 turns on.

  **How it was verified**, since a screenshot proves very little:

  | Check | Result |
  |---|---|
  | Calculation vs `verify_source_workbook.py` | **exact match on all 1,227 person-months** (and all 441 of the 10×10 set) |
  | Findings vs the Python verifier | both report zero on the dummy |
  | Export → re-import | identical figures, zero findings |
  | Export read by `openpyxl` (an independent implementation) | passes the full verifier |
  | Identifier edit | cascades to all 19 referencing rows, no errors introduced |
  | Bad date (`03/04/2026`) | rejected at entry, cell restored |
  | Row insert | lands directly below the row acted on |
  | Row insert / delete on the four child tables | `tools/test_rows.py`, and it fails against the build before the fix |
  | Project by name, allocated `assignment_id`, two-way scrolling | same file, and it also fails against the build before it |
  | Re-pointing an override row moves that row only | same file; the previous build dragged both windows of the old assignment |
  | The value list survives scrolling, matches on tokens | `tools/test_valuelist.py`; 6 of its 14 checks fail against the previous build |
  | The stacked utilisation segments sum to the person-month the model holds | `tools/test_charts.py`; 6 of its 8 checks fail against the previous build |
  | The two Overall charts total the same figure every month | same file; and 5 more of its 14 checks fail against the build before round 12 |
  | Each assignment shows its own override windows, and only those | same file; checked for every assignment of the selected person |
  | Every trend line's total and peak month agree with the model | same file, on all three tabs; and every panel uses one header shape |
  | Derived columns locked, input columns not | `check_consistency.py`, against the plan's data model; caught in all three ways it can break |
  | Every text colour clears WCAG AA, in both themes | `tools/test_contrast.py`; the previous design had five that did not |
  | A whole plan can be built by hand, with no workbook at all | `tools/test_blank.py`; it clicks **Start blank** and enters a project, its milestones, a person, an assignment and a weight override |
  | All four child sections are on screen before anything exists | same file; and a child row entered under an *unsaved* parent still inherits its foreign key |
  | An override replaces the person weight for its months and no others | same file; three months move to 0.70, the other 24 do not move |
  | A commit never moves a scroll position | `tools/test_scroll.py`; 5 of its 11 checks fail against the previous build |
  | A row with no identifier never becomes a record called `"null"` | `tools/test_nokey.py`; 4 of its 11 checks fail against the previous build, reproducing the reported symptoms exactly |
  | A new row arrives with the next id and a neutral 1.00 weight | `tools/test_newrow.py`; ids one past the highest, `milestone_seq` within its own project |
  | A row of nothing but supplied values is still empty | same file; Save will not promote it and Export will not write it |
  | Every scroll region shades the edges that have more | same file; and the shade goes the moment that edge is reached |
  | Save derives the project window and team size from the rows beneath | `tools/test_derive.py`; 7 of its 10 checks fail against the previous build |
  | An override window names its project and role before the assignment is saved | same file |
  | The horizon re-fits to whatever the filters leave, and stays put when they leave nothing | `tools/test_filters.py` |
  | Every pending change is listed with its time, place and before/after | same file |
  | A filter takes several values, and they are an OR within one filter | `tools/test_filters.py` |
  | Auto derivation matches the plan's rule term by term | `tools/test_generate.py`, on a project built to exercise every branch |
  | What the two generators produce stays editable, and is undone by Leave without change | same file |
  | Every figure in a hand-built plan matches the formula worked by hand | same file, on all 27 person-months |
  | The blank start's reference grid has no gaps | same file; 56 standard weights and 289 role factors, so nothing falls back to 1.00 unnoticed |
  | The command line and the browser agree, rule for rule and figure for figure | `tools/test_interop.py`; same findings at the same severities, every person-month equal to 1e-6, on both fixtures |
  | `xlsx → json → xlsx → json` reproduces every cell | same file; 1,459 and 588 rows |
  | A mistyped column name is refused, not ignored | same file; both implementations name the column |
  | The generated contract is the real schema | `check_consistency.py`; columns, value lists and rules held against the template and the plan |

  Gate 4 round 1 (app v1.1): the three named Overall sections are up to twice their
  previous size; the project timeline scrolls in both directions, so every project in
  the filter is drawn rather than the first 20; and chart text is larger with every
  threshold label moved out of the plot area into a right-hand margin.

  Gate 4 round 2 (app v1.2): the page carries its own provenance at the top — which
  plan, specification, component list and source template the build implements, plus
  whether the loaded workbook's schema matches. `check_consistency.py` verifies that
  claim against the repository, so it cannot go stale unnoticed.

  Gate 4 round 3 (app v1.3): column headings stay visible in every scroll region; the
  utilisation charts label the year on the x axis; and **editing is now provisional** —
  a change is applied on screen but held as pending until you press **Save** or
  **Leave without change**, and export is held while anything is pending.

  Gate 4 round 4 (app v1.4): information pop-ups on every column heading, summary tile,
  month heading and type pill — hover to see, click to pin; and a **Delete** control on
  every editable row, refused when anything still references the row (V-17).

  Gate 4 round 5 (app v1.5): lookup columns on the person tab so an identifier is never
  alone; every cell shows its value and its column's meaning on hover; row actions on
  the Periods and General-assumptions tables, with a matrix/rows toggle where a matrix
  row is several workbook rows; and **type-ahead** on every column with a vocabulary.

  Gate 4 round 25 (app v1.24): **multi-value filters, and two generators on the project
  tab.**

  - **Every filter now takes several values at once** — a drop-down of tick boxes built on
    `<details>`, which gives open, close, keyboard operation and focus for nothing. Nothing
    ticked means **All**; one reads as that value; more reads as a count with the full list
    on hover. Values *within* one filter are an **OR** (ticking a second project type
    widens the view) while the filters remain an **AND** with each other. Each has its own
    **Clear**, and **Reset** still empties them all.
  - **Auto derivation** in the Periods section builds a project's periods from its
    milestones by the rule on sheet 05 of the plan.
  - **Blank list** in the Milestones section lays out the ten standard milestone names
    with their dates empty, so only the dates have to be typed.

  Both generators produce **ordinary rows** — provisional until Save, editable and
  deletable afterwards, subject to every rule — because the point is to save the typing,
  not to take the decision away. Auto derivation reads the milestones from the raw sheet,
  so a set just typed and not yet saved still counts; it asks before replacing an existing
  set; and it refuses what it cannot do, naming the reason (an `Others` project, or a
  trial missing CTA submission or a DB lock — V-16). Blank list does not repeat a name
  already listed, since a second `CTA submission` is the duplicate V-20 exists to catch.

  **A latent crash was found while testing them and fixed.** Clicking a row that had not
  been saved yet made its identifier the selection, and the detail panels below need a
  *record* — dates, a name, a calculation — which a draft has none of. `projDetail` threw,
  taking the whole re-render with it, so the click appeared to do nothing at all. Both
  detail panels now fall back to the scratch panels built for exactly that state.

  Gate 4 round 24 (app v1.23): **the filter bar, and what the unsaved-change counter can
  tell you.**

  - **Outsourcing type joins the filter conditions**, driving the same machinery as the
    other six — the charts, both Overall tables and the source-data tabs — and **Reset**
    puts it back with the rest.
  - **The horizon now follows the filters.** Narrowing to one project type left the window
    the whole portfolio needed, so a two-year span went mostly empty and the reader was
    looking at a chart of nothing with no way to tell whether that was the answer or the
    view. Changing a filter pulls **From** and **To** in to the months the surviving rows
    actually reach. Two things are deliberately left alone: a combination matching
    *nothing* keeps the window where it was (jumping to an arbitrary span would hide the
    reason the screen is empty), and typing in From or To is the user moving the window
    themselves — the re-fit runs only when a filter *dropdown* moves.
  - **A Show details button** beside the counter opens every change waiting to be saved:
    the time it happened, which tab, which section, which row, which item, what it was
    and what it is now. Newest first, because the question it answers is almost always
    *"what did I just do"*. The dialog closes, goes full screen, and scrolls with the same
    visible bar and edge shading as every other scroll region.

  The section column shows the name the panel goes by on screen rather than the sheet
  name, because the point of the log is being able to walk back to the thing you changed.

  Gate 4 round 23 (app v1.22): **four values that were typed by hand while the rows
  underneath already said what they should be.**

  - **A project's window is recalculated on Save**: `start_date` becomes the earliest of
    its milestone dates, `end_date` the latest, and `total_period_months` follows.
  - **`planned_member_count` becomes the number of distinct people assigned** — people,
    not assignment rows, since one person may hold several.
  - **A new row in Periods takes the next `period_seq`** for that project. (The request
    named a `period_id`; the sheet has none — it is keyed on `project_id + period_name`
    per change R-11, and `period_seq` is the field that carries the order.)
  - **A weight-override window shows the project and role of its assignment even before
    that assignment is saved.** It read them from the validated model, which excludes
    anything still being entered, so both columns went blank until Save — and they exist
    precisely so that, while typing, you can confirm the window is attached to the right
    piece of work.

  The first two happen at **Save**, not at load: doing them at load would rewrite a
  workbook produced elsewhere the moment somebody opened it, and the delivered examples
  set a project start before its first milestone quite legitimately. Two guards keep the
  change from destroying information — a project with no milestone dates keeps the window
  that was typed, and a project with no assignments keeps the team size that was typed,
  because *"nobody is assigned yet"* is not the statement *"this needs nobody"*.

  **One consequence is worth stating.** A project now ends at its last milestone, so work
  that legitimately continues past the final DB lock — close-out, archiving, an inspection
  — has to be carried by a milestone if it is to sit inside the window, and an assignment
  running past it is reported as V-07. The period derivation already allowed for that
  headroom by running `Close-out (final)` to the later of the DB lock and the project end;
  deriving the end from the milestones removes it.

  Gate 4 round 22 (app v1.21): **what a new row arrives with, and whether you can tell
  there is more to see.**

  - **Identifiers are allocated on insert** for `project_id`, `person_id` and
    `milestone_seq` as well as `assignment_id` — **one past the highest** already in the
    sheet, so a row added today reads as the newest. `milestone_seq` counts within its own
    *project*, not across the file, because that is the list it orders. (The old rule took
    the smallest *unused* number, which was about tidiness; a gap left by a deleted row
    now stays a gap, as an identifier sequence does everywhere else.)
  - **Weights start at 1.00** — `ProjectPeriod.weight`, `Person.capacity_fte`,
    `Assignment.person_weight`, `PersonPeriodWeight.weight_override`. 1.00 is the neutral
    multiplier, and the alternative is not "no value" but **zero**: an empty weight reads
    as 0.00 in the calculation, so a row left alone contributed nothing at all and nothing
    on screen said so. A row that contributes too much gets noticed; one that contributes
    nothing does not.
  - **Scroll regions now say which way there is more.** Every section was already bounded
    on both axes, but `scrollbar-width:thin` bought a browser *overlay* bar that occupies
    no layout space and fades when idle — measured, `offsetWidth === clientWidth` — so a
    table with eleven columns off to the right looked exactly like one with none. The bar
    is now a real 12px with a visible thumb; and because overlay scrollbars are the default
    on some platforms whatever the CSS asks for, each region **also** carries a soft shade
    on any edge that has content beyond it, drawn over the box so table rows cannot paint
    on top of it, and removed the moment that edge is reached.

  The first two needed a second concept alongside "blank": a row carrying only the values
  the *application* put there is still an empty row, so **Save does not promote it and
  Export will not write it** — otherwise every insert would immediately become a
  half-record complaining about what it is missing.

  Gate 4 round 21 (app v1.20): **a row with no identifier is no longer treated as a
  record** — one cause behind three reported faults.

  A project saved with every field filled in *except* `project_id` was indexed as
  `M.projects[null]`, and JavaScript turns a null key into the **string** `"null"`. The
  application then believed in a project called `"null"`: it became the selection, and the
  row filter — which keeps a row when the set of visible `project_id`s contains it —
  compared the set `{"null"}` against the row's actual `null` and missed. So the Projects
  table the user had just typed into reported *"No rows. Use + row to add one."* The
  Milestones and Periods sections beneath went looking for a parent named `"null"`, found
  none, and said the same. A person saved without a `person_id` did exactly the same,
  which is why the Assignments and Weight overrides sections beneath them offered nothing
  to fill in.

  The rule is now explicit: **a row becomes a record when it carries its sheet's
  identifier, and not before.** Until then it is not indexed, it is reported as an error
  naming the column to fill in, and **Save is refused** rather than silently creating the
  phantom — which matches the export guard, that has always refused to write such a row.
  Crucially the row *stays on screen*, because it is the row being repaired: both master
  tables keep any keyless row alongside the real ones, and a child table now shows a row
  carrying no parent key wherever the user is — a row that cannot be seen cannot be
  repaired or deleted, only silently dropped. Supplying the identifier recovers
  completely. The same rule went into `tools/prap_io.py`, so the command line and the page
  still report the same findings.

  Gate 4 round 20 (app v1.19): **scroll position survives a re-render.** Committing a cell
  re-renders the panel it lives in, and a freshly built element starts at the top left — so
  filling one cell in a table twenty-two columns wide sent every scroll box back to the
  first row and the first column, and the next cell you meant to fill was off screen again.
  On a dashboard that is invisible; during data entry it costs a re-scroll for *every*
  cell. It surfaced as soon as a plan could be typed in from scratch, because that is the
  first time anyone fills cells one after another.

  Every scroll offset is now captured and put back around each re-render, along with the
  page's own position — which a re-render can also move, because the edit banner changes
  height between "no changes" and "*n* changes not yet saved". The key has to survive the
  DOM being rebuilt: a data table names itself by its sheet, and everything else (the
  charts) is keyed by where it sits among the other keyless boxes in its own pane. The
  same wrapper covers the three other partial redraws — selecting a parent row, selecting
  an assignment, and the matrix/rows toggle. **Changing tab still goes to the top**, because
  that is the user moving somewhere else rather than the page moving underneath them.

  Gate 4 round 19 (app v1.18): **the four child sections are enterable from the start.**
  Round 18 made a plan enterable but only in one order — the project tab showed the
  Projects table alone until a project had been saved, and the person tab the People table
  alone. Both were literally true (the detail panels need a parent *record*, and a row
  still being typed is not even parsed into the model), but the consequence was that
  Milestones, Periods, Assignments and Weight overrides were invisible to anyone building
  their first plan. **A section that appears only after you have done something else reads
  as a section that does not exist.**

  So the tables are drawn from the start, in the same two-column arrangement they have
  when a workbook is loaded, in three states:

  - **No parent at all** — locked, with the reason where the **+ row** button would be. A
    child row whose parent does not exist has nothing to attach to and would be dropped
    when the file is read back; saying so beats offering a button that creates a row
    nobody can rescue.
  - **The parent row carries an identifier** (*before* it is saved) — unlocked and scoped
    to it, so a plan can be entered the way a person thinks about one: the project and its
    milestones together, the person and their assignments together, each committed in a
    single **Save**.
  - **The parent is saved** — the full detail panel as before, timeline and charts included.

  Two fixes were needed for that to work. The draft row now becomes the tab's *selection*,
  since child rows inherit their parent key from the selection and without it they were
  created parentless. And the fallback that finds the assignment for a new override row
  now reads the raw sheet rather than the validated array — the validated array excludes
  anything still being entered, so on a plan being typed from scratch the only assignment
  on screen was not found.

  Gate 4 round 18 (app v1.17): **a plan can now be started in the application itself.**
  The landing screen offers two ways in, given equal weight — load a source workbook, or
  start blank and type. **Start blank** opens every tab and section an upload opens (it is
  the same code path, so it is not a lesser mode with its own rules), and the plan it
  produces exports to the same `.xlsx` as any other.

  A blank start is *not* an empty workbook. With no `Lists` sheet there is no vocabulary,
  so every typed value is reported as unrecognised (V-11) and no field can offer a choice;
  with no `Config` there are no thresholds. So it begins from the reference content of the
  delivered template — embedded by `tools/build_app_seed.py`, held to the template by
  `check_consistency.py`. The `PeriodWeightStandard` and `RoleFactor` grids are *not*
  embedded: the application builds them from the value lists it was just seeded with (56
  standard weights, 289 role factors, every combination a project can reach), so a company
  that adds a role to `Lists` gets it without anybody regenerating anything. Every seeded
  figure is a placeholder **1.00** that says so on its own row — an invented weight that
  looks like a company standard is worse than an obvious placeholder, because only one of
  the two gets questioned.

  Four things had to be fixed before the path worked at all, each found by walking it
  rather than by reading it:

  - **A deadlock at the first save.** A clinical trial saved before its milestones exist
    raises V-16 by definition — and its milestones cannot be entered until it is saved,
    because the milestone table hangs off a *selected* project. The save guard now treats
    V-12 and V-16 as **incompleteness** rather than error (the same line the specification
    already draws for drafts), names what is still missing in the banner, and refuses
    everything else exactly as before.
  - **A row still being typed is not yet parsed into the model**, so on a plan with no
    saved projects the Projects table said "nothing matches the filters" and hid the very
    row the user was filling in.
  - **The first assignment was the one row the application refused to name**, having named
    every one after it: `nextKey` had no house style to copy, so the sheets that allocate
    their own keys now carry a pattern to start from.
  - **Five `Project` columns had no home anywhere in the application.** The project and
    people tables showed a curated subset — survivable while every plan arrived as a
    workbook filled in elsewhere, not survivable now that a plan can be built here, because
    `DataReviewSystem_setup` could never be entered and V-10 would warn about it forever.
    Both tables now carry every column the schema lets a user type into.

  Also: a person with no assignment yet is listed on the person tab — the state everybody
  is in for the minute after they are created — and the default horizon no longer anchors
  to year 0 when nothing has been calculated.

  Gate 4 round 17 (app v1.16): **reference material for another AI system**, and an
  interoperability audit of everything delivered so far. The audit found one structural
  problem: of the files in this repository, 72 were `.xlsx` and 2 were Markdown. The
  schema, the value lists, the formula and the twenty-four validation rules existed only
  inside a ZIP of XML or inside the application's own JavaScript — readable by a person
  with Excel, and by nothing else. Four things close that.

  - `docs/PRAP_AI_Agent_Guide.md` — the guide an agent reads: what it may change, what
    it must not, how to check its own work, and what to say when it hands it over. Also
    issued as `docs/PRAP_AI_Agent_Guide_v1.0.xlsx` for human review.
  - `docs/prap_contract.json` — the same facts as data: every column with its type and
    meaning, the value lists, the Config parameters, the formula term by term, the period
    derivation, all 25 rules with the severity the application actually reports, the
    interchange format and the task recipes. **Generated** from the template builder, the
    plan's own rule table and the application source, so it cannot drift.
  - **A JSON interchange format.** The whole workbook as row objects keyed by column
    name, dates as `yyyy-mm-dd`. The application loads it and exports it, and
    `tools/prap_io.py` converts either way — so an agent that cannot write a ZIP of XML
    can still produce a file PRAP opens.
  - `tools/prap_io.py` also **validates and calculates** from the command line, running
    the same rules and the same formula as the page, so an agent can check its own draft
    without a browser. `tools/test_interop.py` holds the two implementations to each
    other.

  The audit also found a rule the documents promised and the code did not keep: **V-14**
  has been in the data model since v1.0 and the application never reported it. It does
  now — a milestone outside its project's window, or a boundary milestone out of order —
  with the one exception that is legitimate rather than merely noisy: an `Inspection`
  after the final DB lock, reported as *information*, because the derivation deliberately
  extends the timeline to reach it.

  Gate 4 round 16 (app v1.15): a **visual design pass** over the whole interface, taking
  Apple's HIG as the reference. The stylesheet is rebuilt around tokens — one palette,
  one type scale, one radius scale, one motion curve — so nothing is chosen by eye at the
  point of use. White cards on a grey field, separated by shadow rather than outline;
  translucent, blurred sticky bars; a segmented tab control; filled/tinted/plain buttons;
  and colour that means something (blue interactive, red over the ceiling, amber under
  the floor). Chart series colours are unchanged — there the colour *is* the data.
  Contrast is now measured rather than judged: `tools/test_contrast.py` composites every
  text colour onto the surface it actually sits on and applies WCAG AA at the rendered
  size. The previous design had five colours below AA; this one has none.

  Gate 4 round 15 (app v1.14, template v1.7, dummies v1.9 / v1.1): **derived columns in
  the source workbook are locked**, with a note on each heading. A green fill is a
  convention the reader has to have been told about, and the telling is on a README sheet
  they may never open; a lock is the file itself refusing the edit at the moment it is
  attempted. The export writes the same locks. `check_consistency.py` verifies all of it
  against the plan's data model — which surfaced a gap the change had to close:
  `Milestone.project_name` and `Assignment.person_name` were typed `Text` although the
  application recomputes both on import and reports disagreement as V-13. They are typed
  `Derived` now, which is what they have always been.

  Gate 4 round 14 (app v1.13): a **line chart** of monthly resource stands as the first
  panel of every data tab — one coloured line per project on Overall and the project tab,
  one per person on the person tab, each keeping the colour it carries elsewhere. The
  stacked charts say what a month's total is *made of*; they cannot say whether one series
  is rising or falling, because in a stack every band's baseline moves with the bands
  beneath it. Each line reports its total, mean and peak month, capped at the twelve
  largest. Plus a **design pass**: the summary tiles move to the top of Overall, and every
  panel now carries one header shape — title left, what it covers right — where scope had
  been stated three different ways or not at all.

  Gate 4 round 13 (app v1.12): `PersonPeriodWeight` is treated as what the schema says it
  is — a **child of Assignment**. On the person tab the overrides table now follows the
  assignment *selected* above it, exactly as Milestones and Periods follow the project
  selected above them. Clicking an assignment redraws the overrides to that assignment's
  windows and no others, and a new override row is seeded with it. Scoping to the person
  instead listed every window that person carries across every project at once. Both
  headings name the person, and the overrides panel restates the assignment it belongs
  to: identifier, project, role, dates and weight.

  Gate 4 round 12 (app v1.11): the Overall tab's *Mean load per person* becomes
  **Monthly demand by person** — the same months as *Monthly demand by project* directly
  above, cut the other way, one stacked band per person. The two total the same figure
  every month, and that is now a check rather than a claim. A segment is outlined where
  that person's own month crosses the ceiling or floor, so the flag never rests on fill
  colour (which here already means *which person*). **Utilisation** on the project tab is
  stacked by person on the same terms. And a **defect**: a row drafted on one person's tab
  appeared on every other person's tab — on *Weight overrides*, whose project and role
  columns are looked up *from* the assignment, such a row then described someone else's
  work. A draft is now admitted only while its parent key is empty.

  Gate 4 round 11 (app v1.10): a **project timeline** run-chart now stands before the
  Utilisation panel on the project tab — the Overall tab's chart for one project, each
  band labelled with its average FTE per month. And the person tab's **Utilisation bars
  are stacked by project**: the total says whether someone is over the ceiling, the split
  says because of what. Each segment's pop-up answers both halves at once — the project
  (name, type, the milestones it passes that month, this person's FTE on it and its share
  of the month) and the person (name, total FTE, how many projects, capacity, threshold
  crossed). Over- and under-allocation is drawn as an outline *behind* the stack, since
  it is a property of the month's total, not of any one project in it. Project colours
  are now fixed for the session, so one project carries one colour everywhere.

  Gate 4 round 10 (app v1.9): a reported defect — dragging the scroll bar of a value
  list closed the list, so a list taller than its box could not be read to the bottom.
  Two causes: a capturing scroll listener closed it on *any* scroll including its own,
  and pressing its scroll bar took focus off the cell. It now re-anchors instead of
  closing, and holds the press. The list closes on exactly three things: choosing a
  value, Escape, or a click outside; a click back in the field re-opens it. Matching now
  works on **tokens in any order** (`phase 1 onv` finds `ONV-101 Phase 1`), marks every
  matched fragment, ranks a typed prefix first, and shows the whole vocabulary with an
  explanation when nothing matches rather than vanishing.

  Gate 4 round 9 (app v1.8): a reported defect — choosing an `assignment_id` on a new
  Weight-overrides row warned that it would change every other override of the
  assignment being moved away from, so a second window could not be added. The edit path
  cascaded an identifier change whenever the edited column was the sheet's key, but on a
  **child** sheet that column is a *foreign* key: `PersonPeriodWeight.assignment_id`
  points at an assignment, it does not define one. The cascade is now confined to the
  sheet that owns the identifier — the same distinction `deleteRow` has made since round
  4. In place of the warning, picking an assignment that already carries windows says how
  many the row joins and names V-06 and V-24.

  Gate 4 round 8 (app v1.7): **every** scroll region scrolls in both directions and is
  bounded on both axes — a panel bounded on one axis only can still hide content on the
  other, with no scrollbar to say so. On the Assignments table the project is identified
  by **name**: type `project_name` and `project_id` follows, with type-ahead over the
  project names and a refusal (naming near matches) if the name matches nothing. Editing
  the identifier still drives the name the other way; the name is never stored on the
  assignment row. **+ row** allocates the next free `assignment_id`.

  Gate 4 round 7 (app unchanged): a second dummy dataset at 10 projects and 10 people,
  issued alongside the 62-project set rather than replacing it. One generator, two size
  profiles. `tools/test_app.py` now runs over both.

  Gate 4 round 6 (app v1.6): a reported defect — insert and delete did nothing useful on
  Milestones, Periods, Assignments and Weight overrides. Three faults, all in the shared
  insert/rebuild path: a new child row was created with no parent, so the filter that
  decides what a child table shows hid it; the re-parse that follows every edit discards
  blank rows, which silently destroyed a row not yet filled in; and rows are numbered by
  position, so a delete renumbered everything below it while pending edits still named
  the old numbers. New rows are now seeded with their parent, held out of the re-parse
  until they have content, and keep their identity across a rebuild. A row still being
  written is exempt from validation and is validated when **Save** is pressed.

### Step 3 deliverables (approved)

- `app/PRAP_Prototype_v0.8.html` — the UI prototype. **Design only**: nothing loads,
  calculates or exports. The only scripts are tab switching, row expansion and the
  hover pop-up. Self-contained, offline, light and dark. Four tabs.
- `docs/PRAP_UI_Component_List_v1.0.xlsx` — **approved.** The review disposition: all 46 components
  with your decision and comment quoted verbatim against what was done, 19 design
  decisions, a change log of what the reviews moved in the plan and specification, and
  sheets 05 to 08 covering review rounds 3 to 6.

### Step 2 deliverables (for review)

- `docs/PRAP_Programming_Specification_v1.0.xlsx` — **approved.** 11 sheets: parse contract,
  all 24 validation rules with their exact messages, calculation pseudocode,
  UI behaviour for four tabs, editing and IO, versioning, and a traceability matrix
  covering all 70 requirements. Sheet 10 records the six open points from the v0.3
  review, the answers given, and what each one changed. None open.

- `templates/PRAP_SourceData_Template_v1.13.xlsx` — blank workbook: 11 sheets, headers,
  value lists, dropdowns, one example row per sheet, colour-coded README. Every sheet
  carries at least one free-text note column (schema version 10). `PeriodWeightStandard`
  and `RoleFactor` arrive **filled in** with the same delivered defaults the application
  starts from, so a blank plan and a fresh template agree from the first figure.

  **Derived columns are locked.** Three columns are computed rather than entered —
  `Project.total_period_months`, `Milestone.project_name`, `Assignment.person_name`. Their
  cells are locked and every other cell is explicitly unlocked, so typing into one is
  refused where it happens instead of going wrong later; each carries a note on its
  heading saying why. There is no password — it is a guard rail, not security — and
  inserting, deleting and sorting rows all still work. Only adding or removing *columns*
  is blocked, because the column set is the schema. The application's export writes the
  same locks, so the guard rail survives a round trip.
- `templates/PRAP_SourceData_Dummy_v1.15.xlsx` — the same structure populated with
  **16 NewDrug CT + 17 Biosimilar CT (Healthy) + 17 Biosimilar CT (Patient) + 12
  `Others` projects and 20 people** (277 assignments, 372 milestones, 308 periods
  across 73 months). It carries **252 `PeriodWeightStandard` rows and
  849 `RoleFactor` rows** — a baseline set with `work_scope_type` empty, plus
  scope-specific rows for two of the three scopes, so the fallback is exercised by the
  fixture and not only by a unit test.
- `templates/PRAP_SourceData_Dummy_10x10_v1.7.xlsx` — the same again at **10 projects
  and 10 people** (8 clinical trials + 2 `Others`, 48 assignments, 60 milestones,
  50 periods across 50 months): small enough to read every row on screen and check the
  arithmetic by hand. It is not a lighter test — it carries both clinical types, all
  four phases, trials with and without an interim DB lock, inspections that open the
  seventh period, hand-entered `Others` periods, two part-timers, multi-window weight
  overrides, and both allocation thresholds crossed. Its load distribution tracks the
  large set's (median 0.80 against 0.87 FTE).

Both come from one generator driven by size profiles, so neither can drift from the
schema the other follows. The data is seeded: every sheet rebuilds byte-for-byte. The
`.xlsx` container does not, because openpyxl stamps the build time into
`docProps/core.xml`.

Validate any of them with:

```bash
python tools/verify_source_workbook.py templates/PRAP_SourceData_Dummy_10x10_v1.7.xlsx
```

And check the application against the reference implementation:

```bash
python tools/test_app.py
```

That drives `app/PRAP.html` in a real browser over **both** dummy datasets, compares
its calculation with `verify_source_workbook.py` cell by cell, exports, re-imports, and
puts the export through `openpyxl` — a reader that is not ours. Pass a path to run it
against one fixture only.

And check that rows can be added and removed on every table:

```bash
python tools/test_rows.py
```

That inserts and deletes on each of the four child tables, then fills a new row in on
each, saves, exports and reads the export back — the four operations that were broken
before app v1.6.

And check that the type-ahead value list behaves like a chooser:

```bash
python tools/test_valuelist.py
```

That opens the list, scrolls it by wheel and by dragging its own scroll bar, scrolls the
page under it, searches it, and closes it every way it can be closed.

And check that no text colour is harder to read than it looks:

```bash
python tools/test_contrast.py
```

That composites each colour onto the surface it actually sits on — alpha and all — and
applies WCAG AA at the size the text is really rendered at, in light and dark.

And check the two source-data charts against the model behind them:

```bash
python tools/test_charts.py
```

That counts the bands and markers on the project timeline against the periods and
milestones in the data, and adds up the stacked utilisation segments month by month to
confirm they equal the person-month the calculation holds — a chart that disagrees with
the table is worse than no chart.

And check the two generators on the project tab:

```bash
python tools/test_generate.py
```

That builds a project whose milestones exercise every branch of the rule — a protocol
date, a First SIV, an interim lock earlier than the final one, and an inspection after it
— and checks each of the seven periods it derives against the rule, term by term.

And check the filter bar, the horizon that follows it, and the change log:

```bash
python tools/test_filters.py
```

And check what Save recalculates from the rows beneath a project:

```bash
python tools/test_derive.py
```

That builds a project whose typed window is deliberately wrong, adds four milestones, and
checks the window is pulled to their span and `total_period_months` follows; that
`planned_member_count` becomes the number of distinct people assigned; that both are left
alone when there is nothing to derive them from; and that an override window names its
project and role while the assignment above it is still a draft. Seven of its ten checks
fail against the previous build.

And check what a new row arrives with, and that every panel says where the rest of it is:

```bash
python tools/test_newrow.py
```

And check that a half-filled row cannot turn into a phantom record:

```bash
python tools/test_nokey.py
```

That covers a project, a person, and a workbook that already carries such a row. Four of
its eleven checks fail against the previous build, reproducing the reported symptoms
exactly — *0 rows on screen*, `projects=['null']`, and *"No rows. Use + row to add one."*

And check that nothing but the user moves a scroll position:

```bash
python tools/test_scroll.py
```

That checks all four commit paths (Enter, blur, insert, Save), the page's own scroll, a
row 900px down a 289-row table, and that the cell just filled is still on screen
afterwards. Five of its eleven checks fail against the previous build. The test itself
needed care: Playwright's own click scrolls its target into view first, and Chromium's
`scrollIntoView` scrolls *every* scrollable ancestor — so a naive click on an off-screen
cell moves the box before the application has run a line, and the first draft was
measuring the driver rather than the page.

And check that a plan can be built from nothing at all, which is the path with no file
behind it to fall back on:

```bash
python tools/test_blank.py
```

That never touches a fixture. It clicks **Start blank** and does what a person would do,
in the order they would do it — a project, its milestones *before* the project is saved, a
person, an assignment *before* the person is saved, and a weight override window. It
checks each child inherited the right foreign key, that the periods derived, that every
one of the 27 monthly figures equals the formula worked by hand, that the override
replaces the weight for its three months and no others, and that the exported workbook
reproduces the plan on re-import.

And check that a figure somebody *stated* is used, marked, and reversible:

```bash
python tools/test_manual.py
```

That switches a project to manual and back through the real dialog, and holds the four
properties the feature stands on: the switch **asks first in both directions**; switching
to manual **moves nothing** (every month is copied across as it stood, to the precision it
is stated in); a typed figure is then the one the project month, the people on it and the
charts all show; and switching back **restores the calculation exactly** and leaves no
stated month behind. It also checks that the whole switch is undone by *Leave without
change* like any other edit, that typing `manual` into the cell opens the same dialog
instead of setting the flag, that the project panel **names which assignments** are manual
(and the assignment panel names the project), that deleting a manual assignment is refused
because its stated months still point at it, and that the figures and both flags survive
the export round trip.

And check that a trial with milestones but no dates of its own still opens:

```bash
python tools/test_nodates.py
```

Reported from the field: a hand-built workbook failed with *Could not read that file:
Cannot read properties of null (reading 'getTime')* and nothing loaded at all. The period
derivation read `Project.start_date` and `Project.end_date` as though a project always
carried them — but it runs on a trial that has **no periods**, which is most often a plan
part way through being entered or built from the milestones outward, so a blank date there
is ordinary. A blank `end_date` **threw**, and the exception escaped `buildModel`, so one
project cost the user the whole file. A blank `start_date` was quieter and worse: `suS0 >
null` compares against zero and is always true, so no floor was applied *and* a
`Before-Start-up` period was emitted running from `null`, which travelled on into the
calculation looking like any other row.

Both dates are **floors and nothing more**. Absent, there is no floor and the milestones
alone describe the run — which is what such a file is actually saying, and what
`REQ-CAL-17` means by *the periods are the project*. The test covers all four combinations
of the two dates, checks directly that no derived period carries a null date, pins where
the derivation anchors with and without them, confirms the figures are **unchanged** where
both dates are present, and holds the browser against `prap_io.py` on every person-month —
the two derivations were fixed separately and must not drift. It also checks that a project
whose periods cannot be derived is *named* by `V-16` while the rest of the workbook loads.

And check that the command-line tools and the browser still agree, which is the whole
basis for telling another AI system it can validate a draft without opening the app:

```bash
python tools/test_interop.py
```

That round-trips both worked examples `xlsx → json → xlsx → json` and compares every
cell; loads each form into the real browser and compares the model it builds; holds
`prap_io.py`'s findings against the page's, rule for rule and severity for severity;
compares every person-month to 1e-6; re-loads the application's own **Export JSON**;
and confirms a mistyped column name is *refused and named* by both implementations
rather than silently dropped.

And check the documents still describe the artifacts they claim to:

```bash
python tools/check_consistency.py
```

That cross-checks 77 documented columns against the template's real headers, the
schema version across all four files, the `project_type` values, every `Config`
default the specification quotes against the value the template actually holds, all 80
requirements plan-to-specification in both directions, that no build markers were
left in a shipped workbook, and that `docs/prap_contract.json` still describes the real
schema — its columns against the template's headers, its value lists against the
template's `Lists` sheet, its rules against the plan's data model, and every file the
manifest points at against its recorded sha256.

## Why the documents are generated from scripts

The deliverables must be Excel workbooks, but a binary `.xlsx` cannot be reviewed as
a diff. Each workbook is therefore produced by a script in `tools/`, and both the
script and the workbook are committed. Changes to a document are visible as an
ordinary text diff, and any version can be rebuilt exactly:

```bash
python tools/build_dev_plan.py
```

Requires `openpyxl`.

## Confirmed decisions

- **D-01 — Excel access:** the user selects the source workbook through a browser file
  picker or drag-and-drop, and an embedded SheetJS-style parser reads it in memory.
  A page opened from local disk cannot read a fixed path unaided, and this option is
  the only one that keeps true `.xlsx` as the archive of record with no install and
  no server.
- **Five development steps** as listed above.
- **One source workbook**, not two (Q-09).
- **Load = project period weight × role factor × person weight × month coverage**,
  in FTE where 1.00 FTE = 160 h/month (Q-01, Q-08). The **role factor is keyed on
  project type, clinical phase, period and role** (R-10), so a role's burden varies
  across the life of a project — the database programmer peaks at start-up, the
  analyst at lock. `RoleFactor` is 249 rows as a result, and it now varies over the
  same three dimensions as `PeriodWeightStandard`; the two multiply, so they must not
  both be edited for the same reason (D-19, specification sheet 05).
- **Over-allocation** above 1.50 FTE in a month; **under-allocation** below 0.60 FTE
  sustained three or more consecutive months (Q-08, S2-05). Both figures are
  **absolute** — not scaled by `capacity_fte` (S2-01). At 0.60 every capacity in the
  data can clear the floor; V-22 warns on import about a capacity below it.
- **Target volume: 100 projects and 150 people** over a 60-month horizon (S2-06,
  amended at R-47 from 100 × 1,000). **Measured, not asserted**: at that volume the
  Overall tab — both its tables, so `projects + people` rows × horizon months — renders
  in 810 ms against a 1,000 ms budget set before any number was seen, with import at
  1,182 ms of 5,000. It is the largest volume whose *worst* case is still inside budget;
  100 × 200 medians 98% and peaks at 1,225 ms. The budget is first crossed at about 400
  people, so **row virtualisation is not built and not required** — the clause requiring
  it was removed rather than carried as a Must nobody intended to build. The per-person
  chart still aggregates at every volume, because 150 bars in one panel is a legibility
  problem no measurement retires (REQ-DSH-09). Re-measure with
  `python tools/build_stress_workbook.py --projects N --people M --keep` then
  `python tools/measure_scale.py`.
- **A repeated period name is numbered on screen** — `Conduct (1)`, `Conduct (2)` —
  wherever it is shown (S2-04, REQ-DSH-10).
- **Four tabs, not three.** The standing assumptions — standard period weights, role
  factors, config and value lists — get their own tab, so a reader can see what a
  figure was derived from without opening the workbook (G-07, REQ-DSH-11).
- **The timeline is coloured by period name**, with weight as a lightness step inside
  each hue (O-10). This supersedes design decision D-06, on the reviewer's own
  instruction.
- **A row can be inserted anywhere**, landing directly below the row acted on rather
  than at the bottom of the table (P-01/S-01, REQ-IMP-11).
- **Four project types**: `NewDrug CT`, `Biosimilar CT (Healthy)`,
  `Biosimilar CT (Patient)`, `Others`. The three trial types share one period set and
  one derivation, and differ in their weights. A type is recognised as a trial by the
  **start** of its name, so subdividing one again is a value-list change, not a code
  change (R-12, schema 6).
- **Only `work_scope_type` decides anything** (R-16, schema 7). The old `outsourcing_type`
  is renamed **`outsourcing_scope_det`** and is now **free text** — what is outsourced and
  to whom, in your own words, read by people and never by the calculation. Two controlled
  vocabularies on the same axis meant two fields to keep in step, one of which decided
  nothing. `V-25`, which existed only to police them against each other, is **retired**;
  the dashboard's scope filter moves to `work_scope_type`. A workbook still carrying
  `outsourcing_type` is **read, not refused** — the column is renamed on the way in and
  the application says so once.
- **Assignment dates are optional** (R-15, `REQ-CAL-15`). A blank `assign_start_date`
  means the project's own start; a blank `assign_end_date` its end. So an assignment
  with neither runs for the **whole project** — which is what most assignments are —
  and the two never fall out of step when the project's dates move. Fill them in only
  for a partial involvement. The end date always behaved this way; the start did not,
  and a blank one made the assignment contribute **nothing at all**, silently.
- **The standard monthly FTE is where a figure gets its size** (R-31, `REQ-CAL-19`,
  schema 10). Reported by the reviewer, and correct: `PeriodWeightStandard` **never
  reached the calculation**. It seeded a derived period's weight and it fed `V-19`, and
  that was all — so every figure the application produced came from `ProjectPeriod.weight`
  times the role factors, which is a relative *shape* with no magnitude behind it.

  **The naming was most of the cause.** The column was called `weight`, which reads like
  something to multiply by; so the calculation multiplied by the *project's* weight and
  never asked the standards sheet anything. Worse, the delivered data seeded the project
  weight **from** the standard, so the two columns held the same number twice and reading
  both would have squared it. The column is now **`standard_fte`** and holds the month's
  **demand in FTE**: 4.02 against `NewDrug CT` / Phase 3 / Start-up means that period
  takes about four full-time people a month.

  ```
  demand = standard_fte × period weight × month_run          the project's whole month
  claim  = (role factor ÷ holders) × person weight × coverage    one person's pull on it
  FTE    = demand × claim ÷ sum of the claims
  ```

  **A project-month IS its demand** (R-32). The people on it *divide* that month rather
  than each adding to it, so every term that used to reduce a figure now decides a share
  instead. Three consequences, each taken deliberately:

  - **The shares add to one by construction**, so the month is its demand however many
    people are on it and whatever their weights. Checked on all 1,557 and 203 automatic
    project-months of the two fixtures — exact, not to rounding.
  - **An unstaffed role's work lands on the others** rather than making the project
    cheaper — `REQ-CAL-16` arriving by construction. `absorbed_by` still matters, but what
    it decides now is *who* picks the work up, not *whether* anybody does.
  - **A part-time person pushes load onto their colleagues** rather than lowering the
    project. Under-staffing shows on the **people**, as months over the ceiling, never as
    a project that costs less than the work it contains.

  `month_run` is the largest coverage any of the project's people have, so a project whose
  period ends on the 10th draws a third of a month rather than a whole one — without it
  every project would spike to a full standard month in the month it opened and closed.

  One casualty worth naming: `split_shared_role_fte` can no longer inflate a project
  total, because nothing can. On a single-role project it is now inert; it still decides
  the split where roles have different numbers of holders, which is the case it was always
  really about.

  A missing standard falls back to 1.00 and `V-19` reports it — deliberately the *old*
  behaviour, so an incomplete standards sheet degrades to figures its author will
  recognise rather than to zero. `stdWeight` now nulls the phase for a non-clinical type
  exactly as `stdFactor` does; that cost nothing while the figure only seeded a period,
  and is the difference between a real answer and 1.00 now. A schema 9 file still opens —
  the column is renamed on the way in. `tools/test_standard.py` holds all of it against
  hand-computed fixtures, including the reviewer's own worked example to the digit.

  **One consequence worth knowing before you look at the dummy.** The 62-project /
  20-person example now totals **4,334 FTE-months** rather than 731 — that is the demand it
  always described and never showed. Twenty people cannot supply it, so the fixture is
  full of over-allocated person-months. That is arithmetic, not a defect: 62 concurrent
  trials at these standards need about 59 people. The fixture keeps the size that was
  requested; what the staffing assumptions should be is a data decision.
- **A figure can be stated instead of calculated** (R-30, `REQ-CAL-18`, schema 9). The
  assumptions are a good default and a poor last word: a trial two years in has a manager
  who knows what the rest of it takes, and a standard period weight times a standard role
  factor is the worse of the two available answers. So `estimation_type` on **Project** and
  on **Assignment** selects `automatic` (the default) or `manual`, and the new
  **`MonthlyEstimate`** sheet carries the stated figures, keyed on
  `(scope, ref_id, month)` so one sheet serves both levels.

  **Two levels, applied in that order.** An **assignment** figure *is* that person's
  contribution to that project and replaces the multiplication outright. A **project**
  figure is the whole month, and the people on it are **scaled** so they still add up to
  it — chosen over the alternatives because a project total that did not equal the sum of
  its people would put the two utilisation charts in disagreement and cost the results
  export its one real guarantee. The scaling factor is recorded on every line, so a person
  whose figure moved with nothing of their own changing can find out why.

  **Manual is all or nothing** for the thing it is set on. Switching copies **every** month
  across from the figures currently on screen, so nothing jumps, and switching back
  discards the lot. The copy is written to **two decimal places**: a stated figure lands in
  a cell somebody reads and edits, and two places is the finest edit that means anything in
  the unit people think in — at 160 hours to the FTE, `0.01` is 1.6 hours. So a month can
  move by up to `0.005` FTE, about 48 minutes, at the moment of switching. That is the
  trade, taken deliberately; a figure typed afterwards may carry more places. Per-month marking was considered and rejected: once a figure has been
  edited, the months still calculated would keep moving under a signed-off plan whenever an
  assumption changed, and *which months are mine* has no useful answer. What the user takes
  on in exchange is responsibility for all of them, and the confirmation says so in those
  words.

  **Every change of calculation way is confirmed**, in both directions — one deletes work,
  the other hands over a run of figures permanently. Typing `manual` into the cell opens
  the same dialog rather than setting the flag, because the flag without the copy would
  count every month as 0.00: the one change in the application that could silently zero a
  figure. `V-31` reports a manual thing with a month carrying no figure; `V-32` a project
  figure in a month nobody is assigned to, which cannot be shared out and is therefore
  **not applied**. Both are raised from the calculation, like `V-23`, because they are
  things that happened to a number.

  The stated figures **round-trip** through the source export, and the calculated-FTE
  export gains `estimation`, `automatic_fte`, `project_manual_total` and `project_scale`,
  so a reader can see which rows were stated, at which level, and what the assumptions
  would have said instead. `tools/test_manual.py` holds the screen behaviour;
  `tools/test_app.py` holds the arithmetic, with a manual project and a manual assignment
  in both dummy sets so all four implementations are compared on them.
- **An empty post still costs the project** (R-17, `REQ-CAL-16`, schema 8). `role_factor`
  answers *what does this role cost the project this period* — so if nobody at all is
  holding it, that cost has not gone away. It is being carried by whoever is left, who
  is under more pressure than the factor for their own role alone describes. Costed the
  old way, a trial run without a Clinical Data Associator looked **cheaper** than one
  run with it, purely because a post was never filled. `RoleFactor.absorbed_by` names
  who picks the work up; the delivered rows say a Clinical Data Associator is covered by
  the **Lead data manager**, and `Other staff` by the **Project lead**. Those are
  **rows, not code** (REQ-CAL-06): empty the column and nothing is absorbed. Counted
  **per month**, so somebody arriving in July ends the cover in July with nobody editing
  anything; **one hop only**, so an absent role whose absorber is also absent is not
  passed further along — `V-29` says so instead of the figure silently absorbing twice;
  and the absorbed factor is then divided among the absorbing role's holders like any
  other. `absorb_unstaffed_role_factor = 0` restores the previous arithmetic exactly.
- **The assumptions are read against the plan** (v2.31, `V-27`/`V-29`). The two standards
  sheets and the project rows are separate documents that must meet, and until now the
  application only checked them period by period — so a project whose type/phase/scope
  combination had **no** standards rows at all had no period to fail on, and was
  calculated silently at 1.00. `V-27` now asks the blunt question on the project: this
  project's combination has no `PeriodWeightStandard` rows at all, not for any period.
  `V-29` is information rather than an error: a role that carries a factor, that nobody
  holds, and that nothing covers for — work the figures are counting nowhere.
- **The application exports its answers as well as its questions** (R-29,
  `REQ-OUT-06`). Export used to mean one thing — the plan, so it could come back. It is
  now a **menu**: the plan as `.xlsx` or as the interchange file, both of which
  round-trip, or the **calculated monthly FTE**, which deliberately does not. Each item
  says which it is, so the choice can be made without trying it.

  The results workbook carries seven sheets — a ReadMe stating it cannot be imported and
  giving the formula, a Summary of the Overall tab's figures, `ProjectMonth` and
  `PersonMonth`, a **`Detail`** sheet of one row per assignment per month with every term
  that produced it (period weight, the role factor before and after absorption, the
  sharers, the person weight and which row it came from, the coverage), the allocation
  flags, and the settings in force marked for whether each changed a figure or only its
  display.

  Two properties make it checkable, and are held by `tools/test_results.py` rather than
  claimed: **every project-month and person-month is exactly the sum of its `Detail`
  rows, and all four totals in the file are the same number** — the monthly sheets are
  summed *from* the detail rather than from the engine, so a reader who adds the column
  gets the total printed above it — and **every `Detail` row reconciles to its own four
  numbers**. The file covers what was on screen, horizon and filters included, and the
  ReadMe names them. `calculate()` now records each term as it works it out, because an
  explanation assembled afterwards could drift from the figure it claims to explain.
- **An import says which settings it brought with it** (R-28, `REQ-IMP-14`). Importing a
  workbook takes its `Config` as well as its rows — deliberately, and it is what lets a
  plan be rebuilt from the file alone. But a `Config` row is not like any other row:
  every other sheet describes the **plan**, while `Config` describes how the plan is
  **read**. Two settings switch calculation rules on and off and three set the thresholds
  every allocation flag is measured against — so opening a colleague's workbook to look
  at their projects silently took their thresholds too, and every figure and flag shifted
  for a reason nowhere on the screen. The settings in force are now captured before the
  model is replaced and compared by name afterwards; anything that differs is named on
  the banner, with a screen of its own giving what it was, what it is now, and what it
  affects — a calculation rule, an allocation threshold, or display only. **Nothing is
  refused: it is a check, not a gate.** Done in `adopt()`, which every import path
  funnels through — the web picker, the Python shell's open, a version restore and the
  difference report's apply — so it is asked once and asked of all of them. A first load
  has nothing to compare against and says nothing.
- **A configuration setting cannot be deleted, only changed** (R-27). Nothing references
  a `Config` row, so `V-17` had no hold on a deletion and nothing refused it — and
  nothing reported one either, because every setting is read through a fallback to a
  built-in default. Measured on the 10×10 dummy with a house floor of 0.80 and the
  shared-role division turned off, deleting those two rows moved the total from **356.64
  to 346.59 FTE-months** and said nothing at all. The table now offers neither **Delete**
  nor **+ row**: the nine settings are read *by name*, so a new row is read by nothing
  and a missing one hands its figure to the program rather than the plan. What a user
  changes there is a **value**, and every value cell stays as editable as any other.
  `V-30` covers what the control is no longer responsible for — a workbook that arrives
  without a setting, hand-edited or from a version predating it, is told which default is
  in force. Information severity: the file is not malformed.
- **`capacity_unit` says what the unit is** (R-26). The note read *"'FTE' or 'percent'"*
  and `percent` has never been implemented — anything that is not `hours` displays as
  FTE, so a user following the note would type a value, see nothing change, and have no
  way of telling whether they or the setting was at fault. It now says FTE is a
  **weight** — 1.00 is one person working a full month, so ordinary values run about
  **0.1 to 1.0** — that `hours` is that weight times `fte_hours_per_month`, and that the
  setting is display only. Corrected in the one place it is written and carried into the
  template, both dummies, the blank start's seed, the plan, the specification and the
  contract.
- **Severity says how wrong; the class says what the application may do** (R-25,
  `REQ-IMP-13`). Three values, because there are three genuinely different situations:
  **must** — something is wrong with the row in front of you, and it is refused, on the
  cell edit and at Save. **conditional** — the row is sound but something it depends on
  is missing, so the figures that need it are short an assumption; never refused, and at
  Save the application **names every one this batch leaves unresolved and asks you to
  confirm**. **incomplete** — the row is still being built and the finding will answer
  itself; reported, never questioned, because a dialog every time you save a project you
  are half way through typing would train you to click through it without reading. The
  register is in the core, so the browser, the desktop shell and `prap_io` cannot
  disagree, and every error carries its class wherever findings are listed.
- **A date column offers a calendar, and stays typeable** (R-21, `REQ-IMP-12`). Picking
  is what you want when the question is *is the 14th a Tuesday*; typing is what you want
  on the twentieth row of a set you already know. So the panel is laid **beside** the
  cell, never in front of it: the caret does not move, every key still reaches the cell,
  and what you type steers the grid. Picking a day commits through the ordinary edit
  path, so it is validated exactly like a typed one. Deliberately **not**
  `<input type="date">`, which would mean one editing model for text cells and another
  for dates — a different keyboard contract, a browser-dependent display format, and no
  way to leave a date deliberately blank the way every other cell does.
- **The application draws its own scrollbars** (R-23, `REQ-DSH-13`). A region capped on
  both axes is only honest if the reader can see there is more and reach it, and the
  browser's bar does not do that where overlay scrollbars are in use: it takes no layout
  space and fades when idle, so a table with eleven columns off to the right looks
  exactly like one with none. Measured — a plain div with an explicit 14px
  `::-webkit-scrollbar` still reports `offsetHeight === clientHeight`. The drawn bar is
  there whenever there is anywhere to go, can be dragged, and pages when its track is
  clicked; wheel, shift-wheel, trackpad and keyboard are untouched.
- **One sticky band, and opaque** (R-24). The edit bar and the tabs were independently
  sticky, so the second had to know the height of the first — pinned at `top:60px`
  against a bar measuring 58.75px that wraps to two rows on a narrow window — leaving a
  hairline the page showed through and an outright overlap when it wrapped. They are one
  container now, and solid: at 92% opacity the rows underneath ghosted through the text.
- **A generator is only offered where it can run** (R-22). Auto derivation on an
  `Others` project could only ever answer no — the rule hangs on CTA submission and the
  DB locks, which an internal project does not have and never will — and a control that
  refuses every time it is pressed teaches the reader the feature is broken. `Others`
  now gets **Standard periods**, which lays out Planning / Develop / Close with the dates
  blank; a trial that is not ready keeps the derivation, disabled, naming the two
  milestones it needs, because that answer changes. The derivation itself was checked
  across all 62 dummy projects: correct for all 50 trials.
- **The periods are the project** (R-20, `REQ-CAL-17`). A project's window — what a
  blank assignment date means, and what the utilisation chart is drawn over — is the
  span of its `ProjectPeriod` rows: earliest `period_start` to latest `period_end`.
  Milestones are **reference dates**: the derivation reads them to lay the periods out,
  and several of them mark moments *inside* the run rather than its edges. Taking the
  window from them stretched a project across months that belonged to no period at all
  — and a month in no period is weighted **1.00** — so the project drew resource its own
  plan did not cover and the chart grew a flat shoulder at each end. A project with no
  periods keeps its own typed dates; `V-12` already says why. Save writes the same window
  back, reading the periods the user **typed** and falling back to the milestone span
  where there are none: a *derived* period opens at the project's own `start_date`, so
  reading the saved window back off it would mean a wrong window could never correct
  itself.
- **A missing assumption is not a bad row** (R-19, `V-03`/`V-23`). `RoleFactor` is a
  standing document, maintained separately from any one plan and often by somebody else.
  If a role has no factor yet the figures for that role are wrong, and saying so is
  right — but refusing to record *who is on the project* until that document catches up
  is not. Both rules keep their severity and **neither can refuse an edit**; only things
  wrong with the row in front of you still do. `V-23` is also now raised **by the
  calculation**: keyed on the whole composition the lookup used — project type ·
  clinical phase · work scope · period · role — and counted in the person-months that
  were actually calculated at 1.00. Asked the old way, off the sheets, it walked every
  period of every project an assignment belonged to and demanded rows for periods nobody
  was ever booked into.
- **`V-28` is retired one version after it was added** (R-18, v2.32). It asked the same
  blunt question of the roles on the assignments — and it was right about the data and
  wrong about the moment. **An error refuses the edit that raised it** (REQ-IMP-09), and
  unlike `V-23` this rule did not need the project to have any periods, so it fired on a
  project still being built — which is exactly when its assignments are typed in. A user
  could not record who was on a project until `RoleFactor` already carried a factor for
  their role. That is backwards: the plan is the document being written, the assumptions
  are a standing document maintained separately, and entering one must not wait on the
  other. The gap is not denied — `V-03` still refuses a role that is not valid for the
  project type, and `V-23` still reports a role with no factor for a period the project
  spans, which is the same finding at the point where it can be acted on. The id is not
  reused, and `V-27`, `REQ-CAL-16` and every figure are unchanged.
- **A shared role is a shared cost** (R-13, `REQ-CAL-14`). The role factor says what the
  *role* costs the project in a period, not what each person holding it costs — so where
  several people hold the same role on the same project in the same month, they divide
  it. Counted **per month** (a sharer leaving restores the others with no edit), by
  **distinct people** (one person on two rows is one person), and each person's own
  `person_weight` then applies to their share. The property this preserves is that the
  *project's* total does not move when the same work is staffed differently.
  `split_shared_role_fte = 0` restores the arithmetic of every earlier version.
- **The two standards sheets arrive filled in** (R-14). They used to be empty in the
  template and a placeholder `1.00` in a blank start — and 1.00 everywhere is not a
  cautious starting point, it is the absence of one: the period weight and the role
  factor cancel out of the multiplication, so the application produced figures that
  looked like an answer and were not. 84 default period weights and 429 default role
  factors are now defined once and read by the template, the blank start and the dummy
  data alike; `check_consistency.py` fails if they drift apart, or if either grid ever
  reverts to one flat value.
- **Work scope is part of the weights** (R-12, schema 6). `PeriodWeightStandard` and
  `RoleFactor` are keyed on `work_scope_type` as well, and **a row whose
  `work_scope_type` is empty applies to every scope** — a project looks for its own
  scope first and falls back to that row. Without the fallback `RoleFactor` would be
  1,269 hand-entered rows instead of 429, two thirds of them repeating their neighbour,
  and every schema 5 file would stop calculating the day it was opened.
- **Period sets differ by project type**: both trial types use Before-Start-up /
  Start-up / Conduct (interim) / Close-out (interim) / Conduct (final) / Close-out
  (final) / After Close-out (final) — seven names, derived from milestone dates;
  Others uses Planning / Develop / Close, entered directly.
- **The conduct phase is split by NAME, not by sequence** (R-11): `Conduct (interim)`
  where the project has an interim DB lock and the stretch runs before it,
  `Conduct (final)` after it or where there is no interim lock. Period names are
  therefore unique within a project, and `ProjectPeriod` is keyed on
  `project_id + period_name`; `period_seq` carries order only.
- **`Inspection` may be recorded several times** per project, and opens a seventh
  period where it follows the final DB lock. An inspection dated on or before the
  final DB lock stays a marker (R-01, R-02, R-03 — confirmed).
- **Period weights are selected by clinical phase** for clinical trials (Q-26);
  `Others` projects are hand-entered throughout — dates and weights alike (Q-28).
- **Every field is editable**, with identifier edits cascading to referencing rows
  rather than being blocked (Q-20).
- **Imported data is editable in the application**, with edits carried into the
  export (REQ-IMP-07).
- **`PersonPeriodWeight` is keyed on `assignment_id + period_start`** — one assignment
  may carry several non-overlapping override windows, so `assignment_id` alone would
  cap it at one (R-12).

## Next action

Open `app/PRAP_Prototype_v0.4.html` in a browser, then work down
`docs/PRAP_UI_Component_List_v0.4.xlsx`:

1. **Sheet 01** — all nine components you marked Change are applied. Mark the yellow
   column **OK** or **Rework** for each.
2. **Sheet 02** — one item needs your eye: you accepted **D-06** (the timeline shades
   bands by weight) and separately asked in **O-10** for the timeline to be coloured by
   period name. Those cannot both hold. O-10 wins as the more specific instruction, so
   D-06 is superseded and weight now rides as a lightness step inside each period's hue.
   Overturn that if it reads backwards.
3. **Sheet 04** — what round 2 moved outside the component list: two new requirements,
   two reworded.
4. **Sheet 05** — round 3: the role-factor key, the scroll regions, and the insert-button
   fault you reported. **D-19** on sheet 02 is the one to read: keying the role factor on
   phase and period makes it overlap `PeriodWeightStandard`, and the two multiply.
5. **Sheet 06** — round 4: naming the conduct stretches apart. This supersedes **D-15**
   and retires the display numbering that REQ-DSH-10 introduced.
6. **Sheet 07** — round 5: why `PersonPeriodWeight` keeps a two-column key, and the two
   validation rules that question exposed.
7. **Sheet 08** — round 6: the DB lock emphasis and the project utilisation graph. Each
   carries a **judgement call** I made rather than guessed at silently — whether the
   `...cut-off` milestones should also be red, and whether the portfolio average should
   cover active project-months only. Both are one line to change.

Per the plan, code generation starts only after the component list is approved.

Gate 4 is the remaining review: run the application against real data and say what needs to change.
