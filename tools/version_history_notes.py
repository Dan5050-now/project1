"""What tools/build_version_history.py cannot read from git or from a document (R-80).

RELEASES - for every application version: the change it carries, and the three things
the version history is asked to say - what CHANGED, what it is LIMITED to (what it does
not do; constraints accepted) and what was CONSIDERED (what was weighed, and why it is
this way). One entry per version, written when the version is released;
tools/check_consistency.py refuses a build whose version has none.

ISSUE_NOTES - what README.md said of a document or workbook issue while it was listed
there, kept when R-80 cut the README back to the issues still in the working tree. Used
only for an issue whose own document carries no version-history row for it.
"""

ISSUE_NOTES = {
    "PM_APP_Prototype_v0.1.html":
        "the same eight screens on their own, for reading the wording without the application behind it.",
    "PM_APP_Prototype_v0.3.html":
        "the Step N3 prototype. Open it in a browser. It is the real application pre-loaded with the 62-project dummy dataset: every tab, table, chart and figure is computed by the engine that will ship, with the desktop chrome around it and the eight new screens over the top. tools/test_demo.py compares all 1,225 person-months against the Python reference on every run — worst difference 0.00e+00, so if a number looks wrong there it is wrong in the product.",
    "PRAP_Development_Plan_v0.4.xlsx":
        "",
    "PRAP_Development_Plan_v1.3.xlsx":
        "the approved baseline (Dan, 2026-08-01); 65 requirements, 21 validation rules, 11 engineering decisions.",
    "PRAP_Development_Plan_v2.0.xlsx":
        "THE APPROVED BASELINE (Dan, 2026-08-02), superseding v1.3. It carries the nine changes made across the review rounds: R-05 (project_type splits into NewDrug CT and Biosimilar CT, schema version 3), R-06 (target volume 100 projects / 1,000 people, Should → Must), R-07 (both allocation thresholds absolute, under-allocation floor 0.80 → 0.60), R-08 (a repeated period name must be distinguishable on screen), R-09 (the component-list review: a tab for the standing assumptions, and row insertion) and R-10 (the role factor is keyed on project type, clinical phase, period and role) and R-11 (the two conduct stretches are named apart, so ProjectPeriod is keyed on project_id + period_name; schema 4 → 5), R-12 (two PersonPeriodWeight rules that were specified but never implemented, now closed; V-24 added) and R-13 (the DB lock milestones emphasised, and a project utilisation graph added as REQ-DSH-12).",
    "PRAP_Development_Plan_v2.40.xlsx":
        "81 requirements, 31 live validation rules (V-25 and V-28 retired), source schema version 10. Carries changes R-32 — a project-month IS its standard, and the people on it divide it, R-31 — the standard monthly FTE is where a figure gets its size (REQ-CAL-19, schema 10), R-30 — a figure can be stated instead of calculated (REQ-CAL-18, schema 9), R-29 — the application exports its answers as well as its questions, R-28 — an import says which settings it brought, R-26 / R-27 — the capacity_unit note and the fixed Config row set (all below), R-21 to R-25 — the five review points (the calendar, the period generator, the drawn scrollbars, the sticky band and the rule classes), R-20 — the periods are the project (REQ-CAL-17), R-19 — the role/factor check reports without refusing, R-18 — V-28 retired (all below) and R-17 — an empty post still costs the project (REQ-CAL-16: a role that carries a factor and that nobody holds in a month has that factor added to whoever covers for it, named by RoleFactor.absorbed_by) and the cross-checks between the assumptions and the data (V-27 error; V-29 information). It also carries R-13 — a shared role is a shared cost (REQ-CAL-14: where several people hold the same role on one project in one month, the role factor is divided between them) and R-14 — the delivered default assumptions (PeriodWeightStandard and RoleFactor arrive filled in, and the application's blank start seeds the identical figures). It also records change R-12 — the work scope, and the biosimilar split (2026-08-20): work_scope_type joins PeriodWeightStandard, RoleFactor and Project, so both standards keys become project_type + clinical_phase + work_scope_type + period_name (plus role_name on RoleFactor); Biosimilar CT becomes Biosimilar CT (Healthy) and Biosimilar CT (Patient); V-25 and V-26 are added.",
    "PRAP_Development_Plan_v2.88.xlsx":
        "117 requirements, 43 live validation rules, source schema version 19. The latest change is R-79: the override for all of a person's assignments is kept, so it can be changed or taken back — one row on a new sheet, PersonPeriodWeightAll (person, months, multiply_by or set_to, reason), applied on top of each assignment's own weight and shown in Weight overrides with Edit and a cross (REQ-PSN-08, V-42); each project's status beside its name on the Project timelines and in Resource by project / by person (REQ-DSH-41); a Must fix can be accepted and stays Must fix (REQ-DSH-29); and, in the desktop edition, what was confirmed is saved before a hold can lapse (NR-STO-22). Before it, R-78: a click straight after a change in the team dialog is no longer lost — the change waits until the press is over, and every button applies it first (REQ-DSH-23); and a Save that grows a project into a month a manual figure lacks now asks — V-31 is conditional, named at Save, May keep on Data issues, with Fill missing month(s) beside it. Before it, R-77: the team dialog keeps the caret where it was going — every change redraws it, and since its dates became typed boxes (R-75) a Tab, a click into the next field or a choice from a list had left the caret nowhere; the field it was going to is now given it back (REQ-DSH-23). Before it, R-76: a period named as General assumptions does not name it is May keep, not Must fix — V-15 is conditional now: reported, asked about at Save and kept if you say so; it reads the period list on General assumptions, says the name's months take a standard of 1.00, and V-19 is no longer raised beside it (REQ-PRJ-12). Before it, R-75: a pick in a card leaves the card where it was — choosing a value from a value list, or a day from the calendar, had closed a project's or person's card, because the pick was made on the press and the card was redrawn before the release; it is now made by the click, and the card closes only for a press and release on its backdrop (REQ-DSH-30). The calendar is one size and stays in one place — six weeks every month, the days either side faint and pickable, on the side of the cell chosen when it opens (REQ-IMP-12). A date can be typed as yyyymmdd — 20261130 — and is read so from a workbook, as text or as a number (REQ-NFR-05); the team dialog's From and To take it too, with the same calendar (REQ-DSH-23). Before it, R-74: the print holds the timeline and nothing else — Print / PDF had printed the whole Overall tab, because the browser's preview was redrawn after the page had been put back; the print is now a document of its own, printed from a frame out of sight, and the page is never touched (REQ-DSH-40). Before it, R-73: the Project timeline can be printed — Print / PDF at the top right of the Overall tab's Project timeline prints the projects the filters leave on landscape pages through the browser's print dialog (Save as PDF makes the file), one row per project kept whole, with the section's head — title, filters, dates covered, years and months — repeated on every page and the pages numbered (REQ-DSH-40). Before it, R-72, five requests: the band at the top is folded to one row while a plan is open — how many open issues must be fixed, may be kept or are warnings, each opening its level on Data issues, and the save controls; Details opens the rest, and a message given while it is folded appears in the window's lower right corner for a few seconds (REQ-DSH-37); Data issues comes before General assumptions, and the source-data tabs carry their number of projects and people (REQ-DSH-38); every section's explanation is at its foot, folded under About this section (REQ-DSH-39); and one weight override for all of a person's assignments — the months, the weight (each multiplied, or each set) and why, shown assignment by assignment before ordinary override windows are written, with any window already there taken over inside the months and kept outside them (REQ-PSN-08). Before it, R-71: a type can use another type's period derivation rules — PeriodRule.same_as_type (schema 18), on a row with a type and no period, makes the type follow another's rules, live, with a period it states a rule of its own for kept as the exception (REQ-CAL-22); Rules for <type>: its own / the same as <type> above each type's table on General assumptions, the other type's lines shown with Override, and Auto derivation's preview naming whose rules are used (REQ-DSH-36). The shipped files have Biosimilar CT (Healthy) follow Biosimilar CT (Patient). Before it, R-70: the period derivation rules are the plan's — a new sheet, PeriodRule (schema 17), holds them by project type: each period's start and end a milestone plus or minus days, a date whose milestone is missing following the neighbouring period, a period with neither milestone left out (REQ-CAL-21); they are kept in Period derivation rules beside Period colours on General assumptions, and Auto derivation shows every date and how it was found before writing anything (REQ-DSH-35). Before it, R-69: the cards are where a record is changed — every field, the team or assignments, the milestones and the periods typed into in place, through the tables' own cells (REQ-DSH-30); the assumption matrices are typed into, an empty place creating its row (REQ-DSH-31); the Overall names open their cards (REQ-DSH-32); a Data issues tab — every finding and allocation problem by level, category and record, sortable and groupable, each with its fix beneath it and Accept for what is deliberate (REQ-DSH-29); Version information first on General assumptions (REQ-DSH-33); and the findings banner and the save bar as one band (REQ-DSH-34). Before it, R-68: the timeline's years stay on screen — a bar held at the top of the Project timeline's scroll region, Today marked in it (REQ-DSH-27); and a Project status filter, Planned / Active / On hold / Completed in that order, narrowing every tab (REQ-DSH-28). Before it, R-67: the page is the window — no 1400px column, and every chart drawn to the width it gets, so the extra width goes to the plot and the text stays its designed size (REQ-DSH-24); one project or one person on one card — a saved name in the Projects and People tables opens a single scrolling pop-up with everything about it, cross-linked between projects and people, renaming moved to a pencil beside the name (REQ-DSH-25); and a visual refresh in both themes (REQ-DSH-26). Before it, R-66: a project's team is changed where the project is looked at — a Team button on every row of Resource by project and Change team on the project's Utilisation open one dialog to swap, re-role, add or remove people, each shown with their load; every change is an ordinary edit of the Assignment sheet, so it shows on the person tab at once and is kept by Save (REQ-DSH-23). Also app/PRAP_Demo.html, the application with the dummy plan already loaded. Before it, R-65: today is marked wherever months are drawn — a dashed Today line on every monthly chart and through the Project timeline, the current month's column outlined in Resource by project and Resource by person, and its row marked in Monthly estimation (REQ-DSH-21) — and Source data (person) gains a Project timeline of the selected person's projects, with a bar for when they are on each (REQ-DSH-22). Before it, R-64: the highlight palette for milestones and periods grows from five colours to thirteen — red, orange, yellow, lime, green, teal, cyan, blue, navy, purple, magenta, pink, brown — distinct in both themes, offered even in workbooks made before them, each shown as a swatch in the chooser (REQ-PRJ-17). Before it, R-63 (Python edition: the new file window, and no time-out on a plan of your own) and R-62: an issue a manager has reviewed is shown as reviewed. Click any short, over or not-staffed month in Resource by project and the month opens with a Manager review box — Confirmed - no issue, Accepted or To be fixed, who confirmed it and why, optionally over the whole run of months — kept on a new IssueReview sheet. The first two close the issue: it stays marked but is drawn muted, the counts leave it out and count it apart, and clicking it shows the decision and its reason at any time, to change or remove. If the month's gap moves after the review, the month opens again marked re-check (V-40). The Standard vs staffed list runs by project ID, then month, and lists every month. A workbook from before schema 16 still opens. Before it, R-60 and R-61. Period colours are an assumption: a new PeriodHighlight sheet, edited under Period colours on the General assumptions tab, gives each period name a default colour for every project; a project's own Highlight on its Periods table wins, and a period with neither is gray. The shipped defaults restore start-up red, conduct green and close-out orange as data you can change, and periods derived from milestones take them too. A workbook from before schema 15 still opens. And in the Python edition, a session that can no longer save into the shared plan — its hold lapsed and was taken over, or a colleague saved since — is offered Save my version to My plans: a new file in the person's own folder, the team's plan untouched. Before them, R-59: the Periods table has a Highlight column like the Milestones one. A project's period can be given one of five colours (thirteen since R-64) and the Project timeline draws it in that colour on both tabs; a period with no colour is drawn gray, still shaded by its weight. This replaces the old one-hue-per-period-name colouring. ProjectPeriod.period_highlight steps the source schema to 14 (template v1.18, examples v1.20 and v1.12); a value naming no colour is V-38. No figure moves. Before it, R-58: \"the change log could not be written to the audit folder … Failed to fetch\" was the Python application having stopped behind its window — its watchdog gave up after fifteen minutes without a heartbeat, which a sleeping browser tab or laptop reaches. The audit archive itself works. Only the page closing stops the application now, and a window whose application has stopped says so and offers downloads of the plan and the unarchived change log. Before it, R-57, a defect in the Python edition's file browser: double-clicking a folder skipped it — the first click opened it and the second landed on a row of the redrawn list and opened that too, so a level-1 folder's own sub-folders never appeared. Before it, R-56, five things about finding your way: the Project and Person filters list names (with a search box); a project or person added with + row stays selected through typing and Save, so the details typed next go to it; Resource by project says whether each project's figures are Auto or Manual, marks every month with a stated figure, can be narrowed to problem projects, and counts not-staffed months on its control, the tile and the Standard vs staffed list; and files are found by date — the Python edition's file browser shows modified date, newest first, and exported names carry the date and time. Before it, R-55: the calculated-FTE export now says which projects are short, so it can be analysed outside the application — by a person or by an AI. ProjectMonth gains demand_fte, staffed_fte, gap_fte and gap_dir, and a row for every month a project's periods ask for and nobody is on (V-36), which used to be dropped — the largest shortfall was the one the file could not show. Flags gains project runs (short of standard, over standard, unallocated demand) and Summary the matching totals. The gap is always the whole project's, whatever filter is on, and the ReadMe warns against summing Detail.demand_fte, which repeats on every person's row. PersonMonth gains the months a person is employed and on nothing (flag = unassigned), so the file shows who is free. Alongside it, tools/prap_analyze.py and docs/PRAP_AI_Analysis_Guide.md turn the export into a scorecard an AI can explain. Before it, R-54, both halves of it raised by a reader looking at the screen. Three cell marks were printing their own CSS escape: the arrow REQ-DSH-15 puts on a month off its standard, in both directions, and the warning sign V-33 puts on a clashing cell, were written content:\"\\\\25B2\" where content:\"\\25B2\" was meant — so every marked month carried the text \\25B2 in its corner instead of ▲, for weeks. The suite covered those marks and passed throughout, because it asked only whether the content was non-empty. And the Order column is no longer drawn on Milestones: milestone_seq orders nothing — both engines place a milestone on the timeline by its date — so its pop-up, which claimed otherwise, was a false statement about the screen it was on. period_seq is deliberately kept. Before it, R-53, two things about finding your way around a screen. The Standard vs staffed list can be narrowed — by direction, by project, and by a smallest gap worth looking at — and the narrowing reaches the list only: the tile and the control in the panel head go on counting every month off its standard, because they are the alarm and an alarm that followed somebody's own view would be lying about the plan. And REQ-DSH-19: a row's identity now stays on screen while its table scrolls sideways. The Project sheet is 25 columns in a panel that shows less than half of them, so the far columns were being edited on an unlabelled row; the handle, project_id and project_name are frozen at the left edge and the rest slides under them. Before it, R-52 — REQ-DSH-15 amended, Standard vs staffed moves onto Resource by project: every month that list names is a cell in that table, and the two sat a scroll apart. It opens from a control in that panel's head — and the control states the finding rather than naming the screen behind it (how many project-months are off their standard, and in which direction), because the reason the list was a panel at all was that a silent fault must not sit behind a click. The move also exposed a defect of its own: the tile that was meant to jump to the list had never once worked — the pop-up handler runs in the capture phase and swallowed the click on a div declaring role=\"button\". Before it, R-51 — REQ-DSH-18, any section can take the whole screen: the page is 1400px wide at most and an entry table is capped at 340px, so a sheet twenty-two columns wide was filled in through a window about a fifth of its size. Every panel holding a bounded scroll region now carries a control that draws it against the viewport instead of the column — the same panel, not a copy, so editing, validation, the type-ahead and the column filters work inside it untouched. The sticky band carrying Save is lifted above it rather than covered. Before it, R-50 — REQ-PRJ-14, a milestone can be marked in a colour: the Project timeline drew every milestone the same black triangle, so the two or three a reader is actually scanning for were indistinguishable from the twenty merely on the plan. Milestone gains milestone_highlight; the colours live in the Lists sheet and what the application reads is the colour WORD inside the value, so a team may record what their colour means and keep both. V-37 reports a value naming no colour. Before it, R-49 — REQ-DSH-17, the dashboard shows what an unstaffed month asks for: a dot in Resource by project was a statement, and the wrong one — it says the month costs nothing, when what it costs is exactly what its standard says. The figure is now drawn in the cell, as demand and never as resource: no filled scale, an outline and a hatch, italic, and a ◦ glyph so the difference is not carried by colour alone. It is never added to any total — those stay the applied figure, so the project and person tables still reconcile (measured: 713.78 against 713.78 with an unstaffed project present, and 38.05 unallocated beside them) — and is totalled on a line of its own. Filled only where the calculation produced no figure at all, so nothing existing moves. Before it, R-48 — V-36, a project with nobody on it says what it needs: until its first assignment the project is listed — a row in Resource by project, a band on the timeline, counted in the projects tile — with every one of its months empty and nothing on the demand charts. A row of blanks reads as a project that costs nothing rather than one nobody has been put on yet, which is the same failure V-34 exists for. Nothing reported it either — V-34 compares demand against applied, but it is built from the assignment lines, so the one project short by the whole of its standard was the only shortfall the shortfall rule could not see. V-36 is information, classed incomplete, and carries the figure: needs 38.05 FTE-months across 24 months, peaking at 1.86 in 2026-10. Before it, R-47 — REQ-NFR-03 amended to 100 projects and 150 people, measured rather than asserted, which also withdraws the row-virtualisation clause of REQ-DSH-09: it was recorded as built for five weeks without existing, and measurement put the rendering budget's crossing point at about 400 people, so the requirement moved and the code did not. The revisions between v2.40 and here are each summarised on the plan's own sheet 01_Version_History, which is the authority — this list summarises the landmarks, and docs/PRAP_Manifest.json (with a sha256 per file) is what says which file is current.",
    "PRAP_NewApp_Component_List_v1.0.xlsx":
        "21 components, the 9-entry divergence register NR-PAR-04 requires, all 18 user-visible strings in one place, and 6 points settled.",
    "PRAP_NewApp_Development_Plan_v0.7.xlsx":
        "",
    "PRAP_NewApp_Development_Plan_v1.0.xlsx":
        "THE APPROVED BASELINE (2026-08-13), closing Gate N1 and authorising Step N2. The application is Project Management APP (PM_APP). 14 sheets: 69 requirements (NR-ids), the one-engine/two-shells architecture, the workspace persistence model and its write protocol, the sharing model on its own sheet, 32 engineering decisions (N-01…N-32, all confirmed by the approval), 19 risks, a five-gate work breakdown, and all 18 questions answered across six review rounds. Generated by tools/build_newapp_plan.py. It does not supersede or amend anything below. The constraints it fixes: - Windows 10/11 only. - Non-installed — a folder copied and run in place, writing nothing outside itself and no registry entry of any kind. - Shareable — one copy on a network folder may serve several people, so the data location is resolved by a fixed, visible rule. - Single writer, many readers — while one session is editing, no other may update. The claim is taken at the first edit, not at open, so reading is never blocked; it is kept alive by a 30-second heartbeat and expires after 30 minutes of silence, so a crashed session frees the plan by itself; and a reader whose figures have been superseded is told, rather than quoting stale ones. - Named users — the application asks who you are at launch (name and department, nothing else), so a colleague who cannot edit is shown who is holding the plan, which department to ask, and when it frees. The department comes from the same vocabulary as Person.department in the source schema rather than being typed afresh. Declared, not authenticated: it answers \"who is editing this\", and no more.",
    "PRAP_NewApp_Development_Plan_v1.4.xlsx":
        "Baseline v1.0 plus change C-N01, approved 2026-08-13: NR-IMP-08 (export is a supported way to edit a plan outside the application, and the round trip loses nothing) and assumption A-N13 (one manager imports). 70 requirements. Gates N1–N3 all closed; Step N4 is open.",
    "PRAP_NewApp_Development_Plan_v1.6.xlsx":
        "Records Step N4 progress, and the launch probe: an unsigned executable ran on the requester's own machine on 2026-08-15, so A-N09 is evidence rather than assumption and R-N01 falls from Medium/HIGH to Low/HIGH. Evidence at docs/review/PM_APP_probe_result_2026-08-15.txt.",
    "PRAP_NewApp_Development_Plan_v1.12.xlsx":
        "Records task N4.5, the import difference report — the last unbuilt piece of the approved specification. Also: Gate N4a is closed: the Python package arrived by e-mail, ran on the company PC, and imported and exported a workbook — reported from the machine that carries the controls. R-N21's impact falls to Low (the control is still there; the tool no longer goes near it), and R-N01 / R-N09 fall away for this route because there is no executable to judge. Also records that delivery is solved: the Python package went through company e-mail without complaint, and the refusal that started this line was caused by the executable inside the earlier zip, not by the zip. R-N20 narrows from HIGH/HIGH to Low/HIGH — it still bars an Electron package, and no longer bars anything anybody is building. Also adds change C-N02, the Python shell: NR-SEC-01 amended (a loopback listener is permitted; an outbound connection is still forbidden) with NR-SEC-04..06 around it, NR-IMP-09 (the page carries no browser file interface), NR-DEP-16 (Python 3.9+, standard library only), risk R-N22, and Step N4a on the WBS. Sheet 10a_Delivery carries the four measured results and rules route C out. 75 requirements.",
    "PRAP_NewApp_Development_Plan_v1.13.xlsx":
        "NR-DEP-17: closing the browser now closes the console window too. The console window is the application; it used to outlive the page that is its window and then sit holding the port, the write claim and the data folder. The specification's value is in the four cases where it must not shut down — before any page has connected, on a reload, while another tab is open, and while somebody is still typing their name at sign-in.",
    "PRAP_NewApp_Development_Plan_v1.14.xlsx":
        "Amends assumption A-N01 to cite the web plan's REQ-NFR-03 by reference instead of restating it: the row used to read \"up to about 100 projects and 1,000 people\", which became a false claim about another document the moment that requirement was amended at R-47. The desktop line sets no volume of its own — it renders the same tables from the same core/. Also back-fills v1.13, which was issued with no version-history row at all (REQ-VC-04), from the change that made it. tools/check_consistency.py now requires every controlled document to carry a history row for the version on its own cover.",
    "PRAP_NewApp_Development_Plan_v1.16.xlsx":
        "Amends NR-DEP-17: a page that has gone quiet no longer stops the application — only the close message does (web plan R-58).",
    "PRAP_NewApp_Development_Plan_v1.17.xlsx":
        "A session that can no longer write the shared plan is offered to keep its version in its own folder (R-61).",
    "PRAP_NewApp_Development_Plan_v1.18.xlsx":
        "Web plan R-63: a plan in My plans takes no editing hold, so it never times out (NR-STO-20); when a team plan's hold lapses and a colleague takes over, a pop-up says so and offers to keep your version (NR-STO-21); and the file window is redrawn — places down the side, a clickable path with back/forward/up, a type badge per file, \"how long ago\" and date groups, a filter, list or tiles, a details pane, the keyboard, and for a plan who saved it and who is editing it now (NR-IMP-10).",
    "PRAP_NewApp_Development_Plan_v1.19.xlsx":
        "Web plan R-79: what you confirmed is saved before a hold can lapse — while a window holds a team plan, changes confirmed with Save changes are saved into it after five minutes without input and when the window is hidden, so a session that times out has not taken confirmed work out of reach; changes still pending are never written this way, and a plan in My plans is not touched (NR-STO-22).",
    "PRAP_NewApp_Specification_v1.2.xlsx":
        "v1.0 closed Gate N2; change C-N01 added five clarifications from the Gate N3 review. This issue governs Steps N4 and N5. 13 sheets: the storage interface and its capability flags, the workspace file format, the desktop shell and its launch sequence, the save protocol and recovery, the write claim with its state table and every message a user will read, user identity, the import difference report, packaging and the folder. All 69 requirements traced, none unspecified — and the NR-ids are read out of the approved plan when the workbook is generated, so a requirement cannot be dropped between the two documents.",
    "PRAP_NewApp_Specification_v1.3.xlsx":
        "New sheet 05a_Python_Shell: why there are two shells, the import path step by step, the six controls around the socket, and every difference from the Electron shell with whether a user can see it. Awaiting approval; nothing already approved is withdrawn.",
    "PRAP_NewApp_Specification_v1.6.xlsx":
        "Re-pinned to desktop plan v1.14 (sheet 11's traceability matrix is read from the plan, so it must name the current baseline), and back-fills v1.5, which had the same missing history row. No NR-id changes and no behaviour changes.",
    "PRAP_NewApp_Specification_v1.8.xlsx":
        "Issued against desktop plan v1.16: the shutdown rule, and what a window says and offers once the application behind it has stopped.",
    "PRAP_NewApp_Specification_v1.9.xlsx":
        "Issued against desktop plan v1.17: how \"Save my version to My plans\" names, checks and opens the copy.",
    "PRAP_NewApp_Specification_v1.10.xlsx":
        "Issued against desktop plan v1.18: which plans take no claim, the time-out pop-up, and the file window (shell/python/filebrowser.js) with what fs/list now returns.",
    "PRAP_NewApp_Specification_v1.11.xlsx":
        "Issued against desktop plan v1.19: when bridge.js saves what was confirmed (saveConfirmed, idleCheck, the hidden window) and what it saves — the state before the edits still pending.",
    "PRAP_Programming_Specification_v1.0.xlsx":
        "11 sheets: parse contract, all 24 validation rules with their exact messages, calculation pseudocode, UI behaviour for four tabs, editing and IO, versioning, and a traceability matrix covering all 70 requirements. Sheet 10 records the six open points from the v0.3 review, the answers given, and what each one changed. None open.",
    "PRAP_Programming_Specification_v1.14.xlsx":
        "Schema 10 (the load formula, standard_fte; the MonthlyEstimate sheet, estimation_type, V-31 and V-32; the two-step lookup, the new keys, absorbed_by), the absorption arithmetic worked through, the cross-data rules, the shared-role division with its worked reasoning, and where the delivered defaults come from.",
    "PRAP_Programming_Specification_v1.52.xlsx":
        "Records the print as a document of its own (timelinePrintDocument, PTL_CSS, iframe#ptlframe), with nothing on the page to put back (R-74). Records the printed timeline (ui/13h_print.js: printTimeline, preparePrintTimeline, timelinePrintHTML, ptlCleanup; #printroot, the @page set for the print only) (R-73). Records the folded band (bandState, flashBanner, #bandmini), the tab counts (tabCounts), the explanations at each section's foot (foldAbout, details.about) and the override for every assignment (ui/13g_override.js: overrideAllPlan, applyOverrideAll, dialog #ppwdlg) (R-72). Records PeriodRule.same_as_type and how a type's rules are resolved through it (rulesFor, ruleSource, M.periodRuleLink), the Rules choice and Override (setRuleSource, overridePeriodRule), V-41's link cases, and the column a file that predates it is given on Save and Export (R-71). Records the PeriodRule sheet and the derivation by rule (deriveByRule, derivationPlan, the preview #derivedlg) and V-41 (R-70). Records the card's cells (cardCell, cardFields, cardAdd), the matrices' cells and matrixCreate, and the Data issues tab (ui/13f_issues.js: issues(), loadIssues(), S.issueView, S.issueAck) (R-69). Records the timeline's year bar (div.gaxis) and the status filter (statusOf, NO_STATUS) (R-68). Records how a chart is drawn to the room it has (CHART_ROOM, fitW, withRoom), the card (ui/13e_card.js), the name cell and its rename path, and why the pop-up moves into an open dialog (R-67). Records the Team dialog (ui/13d_team.js) and how its changes go through the ordinary edit path (R-66). Records where today is drawn and how (monthAxis, markNow), and the person's own Project timeline (R-65). Records the thirteen-colour palette, how a colour word is read, and what the chooser offers a workbook whose Lists predate it (R-64). Sheet 03 carries the IssueReview sheet and sheet 07 gains V-40 (R-62): when a review closes a month, how the click reaches it, and the run a review covers. Sheet 06 records the name-labelled filters, the sticky selection of a new row and the Resource by project controls (R-56). Sheet 08's results workbook carries each project-month's demand, staffed figure and gap, and the project flags beside the person ones (R-55). Sheet 06 records what the Standard vs staffed controls may narrow and what they may not (R-53), which columns a source-data table may freeze (R-53), where that list opens from and what its control must say (R-52). Its Global section carries the full-screen rule (R-51), where it belongs because it applies to every panel on every tab rather than to one of them. Sheet 03 carries Milestone.milestone_highlight and sheet 07 gains V-37 (R-50); before them, sheet 07 gained V-36 (R-48) and sheet 06's Table A the unallocated figure (R-49). Its Rendering at the target volume section is now measurements rather than estimates, and states the quantity it had been missing: the Overall tab's cost follows projects + people rows × horizon months, so 50 × 200 and 100 × 150 are the same rendering problem.",
    "PRAP_Programming_Specification_v1.53.xlsx":
        "Records picks made on the click (SUGG, CAL), the card's backdrop rule, the calendar's six weeks and kept side, the team dialog's date boxes (data-caldate), a panel closing when its field is redrawn away, and basicDate — yyyymmdd as text or as an integer (R-75).",
    "PRAP_Programming_Specification_v1.54.xlsx":
        "Records V-15 as conditional, read against periodOrder(), with V-19 for listed names only, and its Data issues fix the period list (R-76).",
    "PRAP_Programming_Specification_v1.55.xlsx":
        "Records how the team dialog notes where the focus was going and gives it back after the redraw, and V-36 in the Python reference's class register (R-77).",
    "PRAP_Programming_Specification_v1.56.xlsx":
        "Schema 18. Records the team dialog's change queue (TEAM_Q, teamFlush), and V-31 as conditional with its fill offered on Data issues (R-78).",
    "PRAP_Programming_Specification_v1.57.xlsx":
        "Schema 19. Records PersonPeriodWeightAll and how weightOf() applies it, V-42, the rewritten override dialog and table (ui/13g_override.js), the status mark, accepting a must-fix, and the desktop edition's save of what was confirmed (R-79).",
    "PRAP_Prototype_v0.8.html":
        "the UI prototype. Design only: nothing loads, calculates or exports. The only scripts are tab switching, row expansion and the hover pop-up. Self-contained, offline, light and dark. Four tabs.",
    "PRAP_SourceData_Dummy_v1.15.xlsx":
        "the same structure populated with 16 NewDrug CT + 17 Biosimilar CT (Healthy) + 17 Biosimilar CT (Patient) + 12 Others projects and 20 people (277 assignments, 372 milestones, 308 periods across 73 months). It carries 252 PeriodWeightStandard rows and 849 RoleFactor rows — a baseline set with work_scope_type empty, plus scope-specific rows for two of the three scopes, so the fallback is exercised by the fixture and not only by a unit test.",
    "PRAP_SourceData_Dummy_10x10_v1.7.xlsx":
        "the same again at 10 projects and 10 people (8 clinical trials + 2 Others, 48 assignments, 60 milestones, 50 periods across 50 months): small enough to read every row on screen and check the arithmetic by hand. It is not a lighter test — it carries both clinical types, all four phases, trials with and without an interim DB lock, inspections that open the seventh period, hand-entered Others periods, two part-timers, multi-window weight overrides, and both allocation thresholds crossed. Its load distribution tracks the large set's (median 0.80 against 0.87 FTE).",
    "PRAP_SourceData_Template_v1.13.xlsx":
        "blank workbook: 11 sheets, headers, value lists, dropdowns, one example row per sheet, colour-coded README. Every sheet carries at least one free-text note column (schema version 10). PeriodWeightStandard and RoleFactor arrive filled in with the same delivered defaults the application starts from, so a blank plan and a fresh template agree from the first figure.",
    "PRAP_UI_Component_List_v1.0.xlsx":
        "The review disposition: all 46 components with your decision and comment quoted verbatim against what was done, 19 design decisions, a change log of what the reviews moved in the plan and specification, and sheets 05 to 08 covering review rounds 3 to 6.",
    "PRAP_UI_Component_List_v2.5.xlsx":
        "70 components; X-15 is new — a row's identity stays put while its table scrolls sideways (R-53) — X-14 takes a section full screen (R-51), and O-12 moved onto Resource by project (R-52) and gained its filter (R-53). Closes X-04, the one item v2.0 left open: row virtualisation is not built and, at the volume REQ-NFR-03 now names, not required — recorded as a decision with its figures rather than as a defect.",
    "PRAP_UI_Component_List_v2.6.xlsx":
        "O-10's colour rule is superseded at R-59: a period is drawn in the colour chosen for it, gray otherwise.",
    "PRAP_UI_Component_List_v2.7.xlsx":
        "Adds A-05, Period colours on the General assumptions tab (R-60).",
    "PRAP_UI_Component_List_v2.8.xlsx":
        "Adds O-14, the Manager review in the month dialog (R-62).",
    "PRAP_UI_Component_List_v2.9.xlsx":
        "Adds X-16, Today on every chart and month table, and S-08, the person's own Project timeline (R-65).",
    "PRAP_UI_Component_List_v2.10.xlsx":
        "Adds O-15, the Team dialog (R-66).",
    "PRAP_UI_Component_List_v2.11.xlsx":
        "Adds P-09, the name link; P-10 and S-09, the project and person cards; X-17, the page is the window; and X-18, one visual system (R-67).",
    "PRAP_UI_Component_List_v2.12.xlsx":
        "Adds O-16, the Project status filter, and X-19, the timeline's years stay on screen (R-68).",
    "PRAP_UI_Component_List_v2.13.xlsx":
        "Adds G-14, the Data issues tab; G-15, Version information; G-16, one band for the findings and the save bar; E-07, the card is where the record is changed; A-06, the matrices are typed into; and O-17, names open their cards (R-69).",
    "PRAP_UI_Component_List_v2.14.xlsx":
        "Adds A-07, Period derivation rules, and P-11, the Auto derivation dialog (R-70).",
    "PRAP_UI_Component_List_v2.15.xlsx":
        "Adds A-08, a type's Rules choice and the other type's lines with Override; A-07 and P-11 amended (R-71).",
    "PRAP_UI_Component_List_v2.16.xlsx":
        "Adds G-17, the band folded; G-18, the tabs in order and counted; G-19, About this section; and S-10, the weight override for every assignment; G-14 and G-16 amended (R-72).",
    "PRAP_UI_Component_List_v2.17.xlsx":
        "Adds O-18, Print / PDF of the Project timeline (R-73).",
    "PRAP_UI_Component_List_v2.18.xlsx":
        "O-18 amended: the print is a document of its own (R-74).",
    "PRAP_UI_Component_List_v2.19.xlsx":
        "E-07 amended: a pick leaves the card open; E-04 amended: the calendar is one size in one place, and takes YYYYMMDD; O-15 amended: the team dialog's dates use it (R-75).",
    "PRAP_UI_Component_List_v2.20.xlsx":
        "G-14 amended: a period name not on the list is May keep, and its fix is the period list (R-76).",
    "PRAP_UI_Component_List_v2.21.xlsx":
        "O-15 amended: the team dialog keeps the caret where it was going (R-77).",
    "PRAP_UI_Component_List_v2.22.xlsx":
        "O-15 and G-14 amended: no lost click in the team dialog; V-31 May keep with its fill (R-78).",
    "PRAP_UI_Component_List_v2.23.xlsx":
        "S-11 (the overrides for all assignments, kept) and O-19 (the status beside a project's name) are new; S-10 and G-14 amended (R-79).",
    "PRAP_UI_Component_List_v2.24.xlsx":
        "S-12 (every section of the person tab in view) is new; S-08, S-09 and O-19 amended - the person's timeline in view, the card in view with each assignment's project status (R-81).",
    "PRAP_UI_Component_List_v2.25.xlsx":
        "O-20 (every figure of the Overall tab and the project side in view) and A-09 (+ Row and + Column on the matrices) are new; O-10, O-18, P-10, S-12 and A-06 amended (R-82).",
    "PRAP_UI_Component_List_v2.26.xlsx":
        "O-15 and G-14 amended: Remove takes anybody off, rows of their own named first; V-32 under Still to come; period gaps and overlaps by date (R-83).",
    "PRAP_SourceData_Template_v1.25.xlsx":
        "Schema 20 (R-84): Person gains user_id, team_name, team_role, team_joined, team_left, user_status, app_role and all_projects; the new ProjectAccess sheet; value lists team_name and team_role, and issue_kind 'insufficient'. The team is held to its list in Excel too; app role, activation and all projects are in-cell lists.",
    "PRAP_SourceData_Dummy_v1.27.xlsx":
        "Schema 20 (R-84): every person in the team of their department (the first of each its Team leader), joined 2024-01-01, and nobody a user - so it opens with no access control. No figure moves.",
    "PRAP_SourceData_Dummy_10x10_v1.19.xlsx":
        "Schema 20 (R-84): every person in the team of their department (the first of each its Team leader), joined 2024-01-01, and nobody a user - so it opens with no access control. No figure moves.",
    "PRAP_UI_Component_List_v2.30.xlsx":
        "G-14 (Data issues) amended - the period rules judged on the periods entered, 'derive the periods' offered only where none are, and every rule checked for sense (R-87).",
    "PRAP_UI_Component_List_v2.29.xlsx":
        "G-20 (every field offers its value list, by one rule, free text kept, '+ Add to the list') is new; A-04 (which fields read each list), O-15 (the role picked or typed) and O-18 (each printed milestone's date) amended (R-86).",
    "PRAP_UI_Component_List_v2.28.xlsx":
        "O-18 amended - the printed Project timeline names what it draws: the status beside each project's name, every milestone's name at its date, every period's name, laid out so no two overlap (R-85).",
    "PRAP_UI_Component_List_v2.27.xlsx":
        "U-01 to U-06 (the Users tab, its users table, access and grants, the rights, the lock, who is signed in) and O-21 ('No assignment' / 'Insufficient assignment') are new; O-14 amended - the reviewer is who is signed in (R-84).",
}

RELEASES = {
    "1.85": {
        "change": "R-87",
        "changed": ("The Data issues rules judge a project's periods on the dates entered. "
                        "Milestones typed out of order on a project whose periods are entered are "
                        "a warning, not a must-fix refused at the cell - the figures read the "
                        "entered dates; a project with no period rows no longer has the periods "
                        "worked out from its milestones reported as an overlap to fix; and "
                        "'derive the periods' is offered only where none are entered. Every rule "
                        "was checked for sense, and the ones that did not say what is so now do: "
                        "a period or override window with no end is no longer 'ending before it "
                        "starts'; an override window inside a long one is caught; an assignment "
                        "starting before its project, or running past the person's leaving date, "
                        "is listed; employment dates are checked; DM_conduct and every "
                        "list-typed column of a project are checked; an entered period missing "
                        "a date is said; period_seq given twice is a warning; a period colour is "
                        "'never drawn' only when no project has that period."),
        "limited": ("The employment window is reported, not applied: an assignment running "
                        "past somebody's leaving date still counts their load until it is ended "
                        "or handed on. The allocation thresholds stay absolute; the under-floor "
                        "note only says when somebody's capacity is itself below the floor. Two "
                        "hand-placed assignments in the 62-project example lie wholly before "
                        "their projects and are now listed (V-07). No schema change, no figure "
                        "moves."),
        "considered": ("Dropping the milestone-order check where periods are entered was "
                           "weighed and left: a DB lock before the interim one is still a slip "
                           "worth seeing, and Auto derivation would read it - so it is a "
                           "warning. Cutting the figures at the employment dates was weighed "
                           "and left: it would change figures without anybody deciding it; the "
                           "warning puts the decision in front of the planner. Checking the lists "
                           "an admin adds for a field (R-86) was left as before: only the lists "
                           "the rules always named are checked."),
    },
    "1.84": {
        "change": "R-86",
        "changed": ("Every printed milestone carries its date beside its name - 'final DB lock "
                        "(1/31)'. And every field offers its value list by one rule, wherever it "
                        "is typed: the team and the team role on the Users tab offer their lists "
                        "(the team was typed out in full: the field read no list, only the teams "
                        "other people were in); the app role, the activation and all projects "
                        "offer their fixed values; a period or a role offers the list for the "
                        "project's type; any list an admin adds on Value lists under a column's "
                        "name is offered in that column at once. Free text stays the alternative: "
                        "what is typed is kept, a listed value typed in another case is stored as "
                        "listed, and '+ Add ... to the list' puts a typed value on the list in the "
                        "same step. A team typed off its list asks to add it. The team dialog's "
                        "role and the matrix dialog's phase and scope are picked or typed. The "
                        "Value lists panel says which fields read each list."),
        "limited": ("A list is given to a field by naming it after the field's column; a list "
                        "of any other name is offered nowhere (the panel says so). Only whoever "
                        "may change General assumptions - an App admin, or anyone while there is "
                        "no access control - is offered to add to a list. The app role, the "
                        "activation, all projects, an estimate's scope and an issue's decision "
                        "stay closed sets: the application acts on them. A value outside a list "
                        "added for a field that had none is not reported - only the lists the "
                        "rules already read are checked (V-11, V-15, V-43). No schema change, no "
                        "figure moves."),
        "considered": ("A drop-down that only picks was weighed and left: the request keeps free "
                           "text as the alternative, and the type-ahead already filters as one "
                           "types. Checking every new list's values as a rule was weighed and "
                           "left: it would report values the plan has always held the day a list "
                           "is added, and the Python reference would have to learn every list. "
                           "Taking a team typed off the list as it is was weighed and left: the "
                           "team decides whose people a Manager manages, so it is put on the list "
                           "first. A separate setting naming the list per field was weighed and "
                           "left: naming the list after the column needs nothing else to set up."),
    },
    "1.83": {
        "change": "R-85",
        "changed": ("The printed Project timeline names what it draws. Each row carries the "
                        "project's status beside its name, outlined in the status's colour as "
                        "on screen; every milestone inside the horizon has its name at its "
                        "triangle; and every period has its name - inside its band where it "
                        "fits, under it where it does not. A name that would run into another "
                        "goes onto another line, with a fine line back to what it names, and "
                        "the row grows to hold it, so no two names on the paper overlap and "
                        "none is left out."),
        "limited": ("Only the print changes - the timeline on screen keeps its tooltips and "
                        "draws as before. Rows with many names are taller, so a print runs to "
                        "more pages (the 62-project example: six instead of five). Names are "
                        "measured in the print's own type in the browser that prints; a printer "
                        "driver that substitutes a wider font could set them a little closer "
                        "than measured. No schema change, no figure moves."),
        "considered": ("Shortening or dropping a name that did not fit was weighed and left: "
                           "the request was for every name, and a cut name has to be looked up. "
                           "Putting the names at the side of the page as a numbered list was "
                           "weighed and left: the name belongs at its date. Lines back to the "
                           "mark are drawn under the names, on a patch of the row's colour, so a "
                           "line passing behind another name stops there instead of crossing "
                           "its letters."),
    },
    "1.82": {
        "change": "R-84",
        "changed": ("Who is using the plan is the Windows sign-in, and it cannot be changed: the "
                        "desktop application reads it from Windows - no sign-in card, no 'Change "
                        "who you are' - and every change, review and acceptance is recorded under "
                        "the plan's name for it with the sign-in beside it. A user is a person of "
                        "the plan (schema 20: user ID, team from its list, team role, joined and "
                        "left the team, Active or Inactivated, app role, all projects) and a new "
                        "Users tab assigns, grants, revokes and details the rights: App admin - "
                        "everything; Manager - their projects (or all of them, and the right to "
                        "create them) and their own team's people; Member - reads their projects. "
                        "With no active App admin there is no control at all. A project whose "
                        "people commit less than its standard asks, or that nobody is on, carries "
                        "a highlighted 'Insufficient assignment' or 'No assignment' button that "
                        "opens a table of the roles and months short; a decision recorded there "
                        "hides it until the shortfall moves. The horizon opens a year before "
                        "this month and runs two years after it."),
        "limited": ("Access is enforced by the application - on the page and again at Save - "
                        "not by the file: whoever can read the shared folder can open the workbook "
                        "with Excel, which is the folder permissions' to prevent. A web browser "
                        "cannot read the Windows sign-in, so a plan with access control opens only "
                        "in the desktop application; without control the browser still asks a name "
                        "once. A Manager sees another team's people only as names on their own "
                        "projects' teams, and a person of their team's work on other projects "
                        "read-only. The rights in force are the saved ones: a change to a user "
                        "takes effect at Save. Nothing in the calculation changes."),
        "considered": ("A separate User sheet was weighed and left: a Manager's people are their "
                           "TEAM's people, so the team has to be on the person, and the user is that "
                           "person - so the user columns are on Person, and ProjectAccess holds only "
                           "the grants. App roles are fixed in the code rather than a value list, "
                           "because each is a set of rights the code grants. Hiding a Manager's "
                           "other-team colleagues from their own projects' teams was weighed and "
                           "left: the project's team is project information. The shortfall is "
                           "measured as commitment (weight x capacity) against each role's share of "
                           "the standard, because the figures themselves always add up to the "
                           "standard and so cannot show it."),
    },
    "1.81": {
        "change": "R-83",
        "changed": ("A project's periods are checked by their dates. Save was refused with "
                        "'periods overlap at Conduct (final)' for periods that ran end to end: "
                        "the check walked them by their order number, and a period added after "
                        "the others gets the next number, so it was compared with the wrong "
                        "neighbour. Now gaps and overlaps are read off the dates, and the "
                        "message names both periods with their dates. A project's last person "
                        "can be taken off: a manual project's stated months with nobody on them "
                        "are listed under Still to come on Data issues, with Change team beside "
                        "them, instead of Must fix; and Remove in the team dialog takes "
                        "somebody with weight windows or stated months of their own off too, "
                        "after naming those rows."),
        "limited": ("The order number of a period (period_seq) is kept as typed - it orders "
                        "the rows of a table and nothing else; nothing renumbers it. A delete "
                        "outside the team dialog still never takes other rows with it (V-17) - it "
                        "says to use Change team. A project with nobody on it still shows its "
                        "not-staffed months from its standard, as before. No figure moves: the "
                        "calculation always read a month's period off the dates."),
        "considered": ("Renumbering the periods by date at Save was considered and left: the "
                           "number is the user's, and with the dates read everywhere it no longer "
                           "matters. A project with nobody on it is the state a planner puts it "
                           "in on purpose, so V-32 joins V-36 as incomplete - it answers itself "
                           "once somebody is assigned - rather than being a must-fix, whose promise "
                           "that Save is held it never kept. Taking an assignment's own rows with it "
                           "is asked for once, in the dialog, naming them, because a delete must "
                           "never take rows nobody looked at."),
    },
    "1.80": {
        "change": "R-82",
        "changed": ("The rule of 1.79 now runs the whole page. It is stated about work - one "
                        "person on one project in one role, kept when its project, its role and "
                        "its person pass the filters - and the Overall tab, Source data (project) "
                        "and the project's card follow it: every figure is the kept work over the "
                        "horizon, so narrowed to one department each project shows that "
                        "department's work and the two Resource tables still add up to one Total "
                        "demand; the timelines and the printed timeline are drawn over the "
                        "horizon; the project's milestones, periods, stated months and the card's "
                        "team list what is in it, each saying how many it leaves out. On General "
                        "assumptions, each figure matrix has + Row and + Column - a new period "
                        "can go on the plan's period list in the same step - and every empty "
                        "place in a matrix takes a figure."),
        "limited": ("The alarms are not narrowed: Off their standard, Standard vs staffed, the "
                        "not-staffed months and a project's open issues are the whole project's, "
                        "whatever the person, role and department filters say. The over- and "
                        "under-allocation tiles count the kept work, so a month over the ceiling "
                        "only with work the filters leave out is not counted there (Data issues "
                        "still lists every person's whole load). The team table's 'Their whole "
                        "load' column stays each person's whole load. A row or column added to a "
                        "matrix is a view until a figure is typed into it - it is not saved, and "
                        "goes on Leave without change or when another plan is opened. The value "
                        "lists matrix is unchanged. Nothing is recalculated and no file changes: "
                        "with no filter set every figure is what it was."),
        "considered": ("Applying the filters to a project's figures through its people was the "
                           "only way the two Overall tables could keep reconciling under a person "
                           "or department filter - narrowing only who is listed left a project "
                           "row carrying work the person table no longer showed. A row changed in "
                           "the session is never hidden by the view, so typing a date outside the "
                           "horizon cannot make the row vanish under the caret. A figure typed "
                           "under a period the row's type does not have is kept and said to be "
                           "unused until a project has that period, rather than refused - R-69's "
                           "refusal is what made a new column fillable on one line only."),
    },
    "1.79": {
        "change": "R-81",
        "changed": ("The horizon and the filters apply to every section of the person tab - "
                        "Monthly load trend to Monthly estimation - and to the person's card: "
                        "each person's figures and charts are their work on the projects and "
                        "roles the filters keep, over the horizon; the timeline, assignments, "
                        "weight overrides and stated months list what is in view, each saying "
                        "how many it leaves out. On the card, each assignment carries its "
                        "project's status."),
        "limited": ("The Overall tab is unchanged: its person figures are still each "
                        "person's whole load. The project tab and the project card are "
                        "unchanged too. Nothing is recalculated and no file changes: with no "
                        "project or role filter set the figures are exactly what they were. "
                        "The lists now follow the horizon, so a past assignment is out of "
                        "view under the default horizon until it is widened."),
        "considered": ("The person tab used to draw a person's whole load whatever the "
                           "filters said - R-65 drew their timeline that way on purpose. Asked "
                           "for from the field, the view now decides. Over-allocation is a "
                           "fact of the whole load, so a month the filters cut still says in "
                           "its pop-up what the whole month comes to. A row being entered, or "
                           "an assignment added on the tab in the session, is never hidden by "
                           "a filter; Monthly estimation still reports missing and stray months "
                           "for every month, and Switch and Fill still act on every month."),
    },
    "1.78": {
        "change": "R-80",
        "changed": ("The repository keeps, for each document and workbook family, the "
                        "current issue and the three before it - plus the latest "
                        "gate-approved issue where older - and this version history file "
                        "records every release and every issue instead: what changed, what"
                        " it is limited to, what was considered, and how to bring any "
                        "removed issue back. 232 superseded issues left the working tree."),
        "limited": ("No feature changes and no figure moves. A removed issue is no "
                        "longer a file in the folder - it is brought back from git with "
                        "the command on sheet 02. The desktop application's own previous "
                        "versions of a plan are untouched: it keeps one (Q-N07)."),
        "considered": ("git already keeps every committed issue, and each current "
                           "document still carries the history row of every issue before "
                           "it, so nothing is lost - the folder now shows the issue in "
                           "force among four, not one among a hundred. Approved baselines "
                           "are kept because the documents name them as approved. "
                           "tools/check_consistency.py refuses a working tree holding more"
                           " than the rule allows, and a release with no entry here."),
    },
    "1.77": {
        "change": "R-79 (schema 19)",
        "changed": ("The override for all of a person's assignments is kept as one row"
                        " (PersonPeriodWeightAll) - shown in Weight overrides, changed in "
                        "its cells or with Edit, taken back with the cross, applied on top"
                        " of each assignment's own weight; a project's status beside its "
                        "name on the timelines and both Resource tables; the desktop "
                        "edition saves what was confirmed to the team's plan after five "
                        "idle minutes and when the window is hidden; a Must fix can be "
                        "accepted and stays Must fix."),
        "limited": ("Windows written by R-72 before this stay ordinary windows. The "
                        "status is not on the printed timeline (R-74's layout is kept). "
                        "Only CONFIRMED changes are saved on idle - pending ones never - "
                        "and a plan in My plans is not touched. An accepted must-fix still"
                        " refuses the edits that would cause another."),
        "considered": ("R-72 kept the arithmetic and lost the assumption; one row, "
                           "applied on top, gives the same figures and can be changed or "
                           "taken back as one. Two overrides of one person over the same "
                           "months are refused (V-06); a row that cannot apply is V-42. "
                           "Also put right: in the weeks either side of New Year the Today"
                           " tag covered the year's number."),
    },
    "1.76": {
        "change": "R-78",
        "changed": ("A click straight after a change in the team dialog is never lost "
                        "- a change waits until the press or Tab is over, and every button"
                        " applies it first; a Save that grows a project into a month a "
                        "manual figure lacks now asks (V-31 conditional), and Data issues "
                        "offers 'Fill missing month(s)'."),
        "limited": ("V-31 cannot refuse: the missing month may exist only once the "
                        "Save has made it, so Save asks instead."),
        "considered": ("The change had been applied in the middle of the press that "
                           "took the focus away, so the button was redrawn before its "
                           "release. V-31 had been filed under Must fix by default - a "
                           "refusal it could never give."),
    },
    "1.75": {
        "change": "R-77",
        "changed": ("The team dialog keeps the caret where it was going after a change"
                        " - Tab, Shift+Tab, a click into a field, a choice from a list; "
                        "the Python reference classes V-36 as the application does."),
        "limited": ("After a day is picked from the calendar the caret is not put "
                        "back, so the calendar does not reopen."),
        "considered": ("Every change redraws the dialog; since its dates became typed "
                           "boxes (R-75) the field the caret was heading for was redrawn "
                           "with the rest and the next keystroke went nowhere."),
    },
    "1.74": {
        "change": "R-76",
        "changed": ("A period named as General assumptions' period list does not name "
                        "it is May keep, not Must fix: V-15 is conditional - named at Save"
                        " and kept if the user says so; its one-step fix is the period "
                        "list."),
        "limited": ("Such a period has no standard, so its months take a standard of "
                        "1.00, and the message says so; V-19 is not raised beside it."),
        "considered": ("Adding a period of one's own is a choice, and the row is sound"
                           " - what it lacks is an assumption, which is what conditional "
                           "means; refusing it put the plan behind its own vocabulary."),
    },
    "1.73": {
        "change": "R-75",
        "changed": ("Picking a value or a day on a project's or person's card keeps "
                        "the card open on its record; the calendar is one size and one "
                        "place - six weeks every month, on the side of the cell chosen "
                        "when it opens; a date can be typed as yyyymmdd (20261130) "
                        "wherever one is typed or read, the team dialog's dates included."),
        "limited": ("The card closes only for a press and release on its backdrop. "
                        "yyyymmdd is read exactly; any other compact form is still refused"
                        " rather than guessed."),
        "considered": ("A pick that ended on the backdrop closed the card and its "
                           "re-render moved to another record; six weeks every month stop "
                           "the panel changing size under the pointer. 20261130 is ISO "
                           "8601's basic form - unambiguous, unlike 03/04/2026."),
    },
    "1.72": {
        "change": "R-74",
        "changed": ("Print / PDF prints the timeline and nothing else, however the "
                        "print dialog is used - the print is a document of its own in a "
                        "hidden frame."),
        "limited": "The page's own print (Ctrl+P) still prints the whole screen.",
        "considered": ("Chrome and Edge fire 'afterprint' when the preview is first "
                           "drawn, so restoring the page there let a redrawn preview print"
                           " the whole Overall tab; a separate document has nothing to "
                           "restore."),
    },
    "1.71": {
        "change": "R-73",
        "changed": ("Print / PDF of the Overall Project timeline: landscape pages, a "
                        "project per row kept whole, the heading - title, file, filters, "
                        "years and months - repeated on every page, pages numbered, a key "
                        "at the end."),
        "limited": ("The PDF is made by the browser's print dialog ('Save as PDF'); "
                        "light colours whatever the screen's theme."),
        "considered": ("The browser makes the PDF so any project name - Korean "
                           "included - prints as it shows on screen; a print-only table, "
                           "because the screen drawing would cut rows at page ends and "
                           "show the years on page one only."),
    },
    "1.70": {
        "change": "R-72",
        "changed": ("The band at the top folds to one row (Must fix / May keep / "
                        "Warning counts and the save controls); Data issues comes before "
                        "General assumptions; the source-data tabs carry their counts; "
                        "every section's explanation sits at its foot, folded; one weight "
                        "override for all of a person's assignments."),
        "limited": ("The override for all assignments was written out as a window on "
                        "every assignment and could not be changed or taken back as one "
                        "(put right at R-79)."),
        "considered": ("The band took room from the page under it, and six paragraphs "
                           "of explanation stood between a reader and the figures on every"
                           " visit after the first."),
    },
    "1.69": {
        "change": "R-71 (schema 18)",
        "changed": ("A project type can follow another type's derivation rules "
                        "(PeriodRule.same_as_type); a period can be overridden with a rule"
                        " of the type's own."),
        "limited": ("Only between types of the same kind; a circle of links is "
                        "reported (V-41) and each type on it keeps its own rules."),
        "considered": ("A link, not a copy - change the original type's rules and both"
                           " follow; switching to 'its own' copies the rules followed, so "
                           "no date moves."),
    },
    "1.68": {
        "change": "R-70 (schema 17)",
        "changed": ("Period derivation rules on General assumptions (PeriodRule "
                        "sheet): by project type, each period starts and ends at a "
                        "milestone plus or minus days; Auto derivation shows every date it"
                        " would write, and how each was found, before applying."),
        "limited": ("A date whose milestone is not recorded follows the neighbouring "
                        "period and is marked an estimate; a period with neither milestone"
                        " recorded is left out. A type with no rules keeps the built-in "
                        "rule. A schema-16 file opens with no rules (V-09 information)."),
        "considered": ("The standard rules shipped reproduce the built-in rule as "
                           "nearly as whole days can (three months taken as 92 days), so "
                           "no figure moves until somebody changes a rule; V-41 reports a "
                           "rule that cannot do what it says."),
    },
    "1.67": {
        "change": "R-69",
        "changed": ("Every value on a card can be changed where it stands; the "
                        "Standard period FTE and Role factor matrices are typed into "
                        "directly; names on Overall open their cards; a Data issues tab "
                        "lists every finding and every allocation problem, sortable, "
                        "grouped and fixable in place; version information heads General "
                        "assumptions; findings and the save bar share one band."),
        "limited": ("A card cell is the same editable cell as a table's - no rules of "
                        "its own. Accepting an issue lasts for the session and is written "
                        "to the change log at the next Save; a must-fix could not be "
                        "accepted (changed at R-79)."),
        "considered": ("One editing path for cards, tables and matrices means one set "
                           "of checks, one change log and one Save; the findings answer "
                           "the same question as the save bar - is this plan ready to keep"
                           " - so they sit together."),
    },
    "1.66": {
        "change": "R-68",
        "changed": ("The timeline's years stay at the top while its rows scroll (with "
                        "Today in the same bar); a Project status filter, in the order a "
                        "project lives through its states, with '(no status)' last."),
        "limited": ("A one-project timeline keeps its years in the drawing - it has "
                        "nothing to scroll. The status filter narrows the view, never the "
                        "calculation."),
        "considered": ("Further down a long timeline every year line was an unlabelled"
                           " rule; the year bar is positioned in shares of the drawing so "
                           "it stays over its lines when scrolled sideways."),
    },
    "1.65": {
        "change": "R-67",
        "changed": ("The page uses the full window width and every chart is drawn to "
                        "the width it is shown at; a saved project's or person's name "
                        "opens a one-page card; a design pass across the application."),
        "limited": ("Text stays at its designed size - the extra width goes to the "
                        "months. A narrow window still scrolls sideways; a resize waits "
                        "while a cell is being typed in."),
        "considered": ("Scaling the old drawings up would have made the text 1.6 times"
                           " larger on a 1920 px screen; drawing them to the room keeps it"
                           " legible."),
    },
    "1.64": {
        "change": "R-66",
        "changed": ("A project's team is changed in one place - the Team dialog from "
                        "Resource by project and the project's Utilisation: swap a person,"
                        " change role, dates or weight, add or remove, with each "
                        "candidate's average and peak load beside them and the person with"
                        " most room offered first."),
        "limited": ("Every change is an ordinary Assignment edit - same checks, same "
                        "pending list, same Save. An assignment that carries weight "
                        "windows or stated months is not removed here (a delete never "
                        "cascades); end it with its To date instead."),
        "considered": ("One path for every change keeps a dialog edit "
                           "indistinguishable from a table edit - in the change log, on "
                           "every tab, and under 'Leave without change'."),
    },
    "1.63": {
        "change": "R-65",
        "changed": ("Today is marked on every monthly chart and month table, and the "
                        "person tab has the person's own Project timeline."),
        "limited": ("Drawn from the computer's clock; nothing is drawn when today is "
                        "outside the months shown."),
        "considered": ("Drawn in ink, because every other colour on these screens "
                           "already means something."),
    },
    "1.62": {
        "change": "R-64",
        "changed": ("Thirteen highlight colours, each distinct from the others in both"
                        " themes, with swatches in the chooser."),
        "limited": ("No schema change, no figure moves. A plan with the old "
                        "five-colour list is still offered all thirteen."),
        "considered": ("The colour word is read as a WORD - 'Highlight (Green) - redo'"
                           " had been read as red because of the letters r-e-d."),
    },
    "1.61": {
        "change": "R-62 (schema 16)",
        "changed": ("A manager's review of a short, over or unstaffed month "
                        "(IssueReview sheet): Confirmed or Accepted close it - with a "
                        "reason - and draw it muted; To be fixed keeps it open."),
        "limited": ("A review closes the month only while the gap is still the gap it "
                        "was made at (V-40); counts show open issues only."),
        "considered": ("A confirmed issue must stay readable - its decision and reason"
                           " shown whenever it is opened - rather than vanish."),
    },
    "1.60": {
        "change": "R-60, R-61 (schema 15)",
        "changed": ("Default colours per period name on General assumptions (new "
                        "PeriodHighlight sheet); a project's own choice wins over the "
                        "default. Desktop: a session whose hold lapsed can keep its "
                        "version in My plans."),
        "limited": ("A file older than schema 15 opens with no default colours (V-09 "
                        "information). The team's plan is never overwritten by a lapsed "
                        "session."),
        "considered": ("The more specific choice wins, as a project's weight adjusts "
                           "its standard; the shipped defaults put O-10's wish into data, "
                           "where it can be changed."),
    },
    "1.59": {
        "change": "R-59 (schema 14)",
        "changed": ("A project's period can be given a colour "
                        "(ProjectPeriod.period_highlight); a period with none is drawn "
                        "gray; V-38."),
        "limited": ("A derived period has no row to hold a colour until Auto "
                        "derivation writes one. Its own list, apart from the milestones'."),
        "considered": ("It replaces O-10's colour-per-period-name rule; the period's "
                           "weight still shows as depth of shade."),
    },
    "1.58": {
        "change": "R-56",
        "changed": ("Filters list names, not identifiers, with a search; a new project"
                        " or person stays selected while typing its rows; per-project "
                        "auto/manual marks and a problem filter on Resource by project; "
                        "unstaffed months counted everywhere; the desktop file window "
                        "sorts by date."),
        "limited": ("No figure moves. The Show filter narrows rows only - the counts "
                        "beside it still count everything."),
        "considered": ("Rows typed after a new project went to a different project, "
                           "because + row left the selection where it was."),
    },
    "1.57": {
        "change": "R-55",
        "changed": ("The calculated-FTE export says which projects are short, over or "
                        "unstaffed: demand, staffed and gap per project-month, rows for "
                        "unstaffed months, idle people's months, project runs in Flags; "
                        "tools/prap_analyze.py scores and compares plans outside the "
                        "application."),
        "limited": ("Read from the calculation's own maps, not worked out again; no "
                        "figure moves. Detail.demand_fte repeats on every person's row and"
                        " must not be summed - the ReadMe says so."),
        "considered": ("The first question anyone analysing the file asks - human or "
                           "AI - is who is short; the file could not answer it."),
    },
    "1.56": {
        "change": "R-54",
        "changed": ("The arrows and the warning mark in table cells draw as symbols "
                        "again, not as the text of their CSS escapes."),
        "limited": ("Appearance only - the three marks (short, over, clash) were "
                        "wrong; no figure, rule or schema changed."),
        "considered": ("The test asked only whether the mark was empty; a mark present"
                           " but saying the wrong thing was invisible to it - a guard now "
                           "looks for the doubled backslash itself."),
    },
    "1.55": {
        "change": "R-53",
        "changed": ("The Standard vs staffed list can be narrowed by direction, "
                        "project and size; the columns that say which row it is stay in "
                        "view while a wide table scrolls sideways (REQ-DSH-19)."),
        "limited": ("Narrowing changes the list only - the tile and the head button "
                        "always count every month off standard; filters are cleared on "
                        "load."),
        "considered": ("An alarm that moves with somebody's narrowed view is an alarm "
                           "that lies, which is worse than none."),
    },
    "1.54": {
        "change": "R-52 (R-42 moved)",
        "changed": ("Standard vs staffed moves inside Resource by project; the button "
                        "in its head states the counts (Off standard: 17 short, 49 over) "
                        "in the cells' own colours and arrows."),
        "limited": ("The list is one click away; the counts are always on screen. A "
                        "row opens its month over the list, and Escape returns to it."),
        "considered": ("REQ-DSH-15 put the list in a panel because an issue whose "
                           "danger is that it is silent must not hide behind a click - so "
                           "the button itself carries the alarm."),
    },
    "1.53": {
        "change": "R-51",
        "changed": ("Any section with a bounded scroll region can go full screen, and "
                        "is typed into there exactly as in place."),
        "limited": ("The section is drawn over the window where it is - nothing is "
                        "moved or copied; sections with nothing to scroll have no button."),
        "considered": ("An overlay copy would be orphaned by the first committed "
                           "keystroke - every edit re-renders the pane - and a modal "
                           "dialog would make the Save button inert."),
    },
    "1.52": {
        "change": "R-50 (schema 13)",
        "changed": ("A milestone can be marked in a colour "
                        "(Milestone.milestone_highlight), and the mark finds it on both "
                        "Project timelines."),
        "limited": ("Five colours at first, from the Lists sheet; the colour word "
                        "inside the value is what is read."),
        "considered": ("A team that says what its red MEANS - 'Highlight (Red) - "
                           "slipped' - keeps the colour and gains the reason; a word from "
                           "a list, not a colour code, so the list stays the team's."),
    },
    "1.51": {
        "change": "R-47 to R-49 (schema 12)",
        "changed": ("Resource by project shows what an unstaffed month asks for "
                        "instead of a dot; demand is a property of the project-month, "
                        "worked out by one function shared with V-36. "
                        "MonthlyEstimate.edited_at retired (schema 12); REQ-NFR-03 "
                        "measured at 100 projects and 150 people."),
        "limited": ("A dot is left only where the month is outside the project's run. "
                        "Row virtualisation is not built and, at the measured volume, not "
                        "required."),
        "considered": ("A dot said the month costs nothing - false inside the "
                           "project's run, the same falsehood V-34 exists for. Two copies "
                           "of the demand would eventually disagree on screen."),
    },
    "1.50": {
        "change": "R-44 to R-46",
        "changed": ("capacity_fte is bounded 0.00 to 1.00 (V-35) and refuses a figure "
                        "outside it."),
        "limited": ("The only rule added that year that refuses; 0.00 is allowed - "
                        "somebody on the books and on leave."),
        "considered": ("1.5 people is not a judgement but a number in the wrong unit, "
                           "usually hours typed into an FTE column - refused at the cell, "
                           "while the person who knows what they meant is still there."),
    },
    "1.49": {
        "change": "R-43",
        "changed": ("Every Stated cell in the gap dialog is editable, a person still "
                        "on automatic included - typing there offers to switch them to "
                        "manual first."),
        "limited": ("estimation_type still has one way in: the switch copies every "
                        "calculated month across, so no month is silently zero."),
        "considered": ("A gap is usually somebody else's figure, and that person is "
                           "often still on automatic - a dash read as 'read-only'."),
    },
    "1.48": {
        "change": "R-42",
        "changed": ("Standard vs staffed: what a project needs against what it is "
                        "being given, month by month, with V-34 for a month off its "
                        "standard."),
        "limited": ("A project's figure and the sum of its people cannot differ, so "
                        "that pair is not reported; demand against applied is."),
        "considered": ("A study needing ten people and staffed with five looked "
                           "exactly like one that needed five; a list in the findings and "
                           "on the dashboard, not a tab you only visit once you suspect a "
                           "problem."),
    },
    "1.47": {
        "change": "R-41",
        "changed": ("The derivation column carries the whole sum term by term: the "
                        "project's month, then the person's claim and the share it won."),
        "limited": ("The person half is stated as a share, never as a product equal to"
                        " the figure."),
        "considered": ("Since R-32 a person's terms make a claim that is normalised "
                           "against the others; writing them as one product would assert "
                           "arithmetic the application does not do."),
    },
    "1.46": {
        "change": "R-40",
        "changed": ("Three lookup columns: the Periods table names the standard its "
                        "period selects and the month's demand; both Monthly estimation "
                        "panels name the period and weight; the person's panel names how "
                        "many share the role."),
        "limited": "Looked up, never stored - none is a column of its sheet.",
        "considered": ("A row reading 'x1.29' said heavier than usual without saying "
                           "heavier than what - answerable only from a 48-row matrix on "
                           "another tab."),
    },
    "1.45": {
        "change": "R-39",
        "changed": ("A person's stated figure that the project's own stated figure "
                        "overrode is said on the sheet, on screen and as a finding (V-33)."),
        "limited": ("The project figure still wins - the behaviour is unchanged, only "
                        "reported."),
        "considered": ("The sheet held 99.00 and the chart showed 9.97 with nothing "
                           "connecting them; the override was right, the silence was not."),
    },
    "1.44": {
        "change": "R-37, R-38",
        "changed": ("Every FTE figure is a whole number of hundredths; the change log "
                        "is archive-only - its in-app export is removed - and kept in one "
                        "folder for the installation (data/audit)."),
        "limited": ("No in-app export of the change log; the archive files are the "
                        "record."),
        "considered": ("A button handing over the same record after the archive was "
                           "written was a second answer to one question and always the "
                           "staler one; one folder answers 'what happened to this plan', "
                           "not 'what did I do'."),
    },
    "1.43": {
        "change": "R-36",
        "changed": ("Every chart pop-up names the project period the month falls in, "
                        "and its weight."),
        "limited": "Read from the calculation's own workings, not looked up again.",
        "considered": ("The period is the row that decided the size of the figure; "
                           "naming it alone answers half the question, so the weight goes "
                           "with it."),
    },
    "1.42": {
        "change": "R-33 to R-35",
        "changed": ("A change log archived at every save - time, who, which record by "
                        "its natural key, column, before and after, and the findings "
                        "standing; column filters on six tables."),
        "limited": "No schema change; the log is appended to and never edited.",
        "considered": ("A record is named by its key (PRJ-004, PSN-012 | 2027-03), not"
                           " its row, because inserting a row renumbers everything below "
                           "it."),
    },
    "1.41": {
        "change": "R-32 follow-up",
        "changed": ("The date picker's month arrows step as far as pressed; 'Today' "
                        "means today's month, not the cell's."),
        "limited": ("No figure moves. The cell keeps the keys - typing still steers "
                        "the calendar; only the arrows were changed."),
        "considered": ("The grid knows who is steering - the cell while it is typed "
                           "into, the user while the arrows are used - so neither snaps "
                           "back to the other."),
    },
    "1.40": {
        "change": "R-32 follow-up",
        "changed": ("The project demand chart's pop-up states the month's total across"
                        " every project in view, and each band's share of it, as the "
                        "person chart does."),
        "limited": ("The total is over every project in view, not only the bands "
                        "drawn."),
        "considered": ("A band read alone cannot say whether the month came to five "
                           "FTE or fifty; both pop-ups now report the same figure for the "
                           "same month."),
    },
    "1.39": {
        "change": "R-32 follow-up (schema 11)",
        "changed": ("PeriodWeightStandard renamed PeriodFTEStandard; the calculation "
                        "notes describe the two levels as they now are; the desktop chrome"
                        " no longer stacks."),
        "limited": ("No figure moves - the 62-project example totals 4,333.46 "
                        "FTE-months before and after. A workbook with the old sheet name "
                        "is read and renamed."),
        "considered": ("The notes still described the four-factor product R-32 had "
                           "replaced - the name and the words have to say what the "
                           "arithmetic does."),
    },
    "1.38": {
        "change": "R-31, R-32",
        "changed": ("A project-month IS its standard (standard FTE x period weight x "
                        "the part of the month it ran), and the people on it divide it: "
                        "role factor, sharers, person weight and coverage make a claim, "
                        "and each person's share is that claim over all the claims "
                        "(REQ-CAL-19 amended)."),
        "limited": ("A person's figure is no longer the product of their own terms. "
                        "Figures move throughout - the 62-project example goes from 731 to"
                        " 4,334 FTE-months."),
        "considered": ("Reported as 'the standard is ignored'; it was not - person "
                           "weight, applied after the division (the R-31 reading), shrank "
                           "the median month to 30% of standard. Asked again with the "
                           "arithmetic in front of them, the reviewer chose the other "
                           "reading."),
    },
    "1.37": {
        "change": "REQ-CAL-19 (schema 10)",
        "changed": ("The standard monthly FTE reaches the calculation: "
                        "PeriodWeightStandard.weight becomes standard_fte, the month's "
                        "demand in FTE, which the project's period weight adjusts."),
        "limited": ("Figures move everywhere - a project now carries the size its "
                        "standard says, not a relative shape."),
        "considered": ("The standard had only seeded a period weight and fed V-19, so "
                           "no figure had magnitude; the old name 'weight' read like a "
                           "multiplier and was multiplied twice."),
    },
    "1.36": {
        "change": "Manual estimation (schema 9)",
        "changed": ("A monthly FTE can be stated instead of calculated (REQ-CAL-18): "
                        "estimation_type on Project and Assignment, figures on the new "
                        "MonthlyEstimate sheet."),
        "limited": ("Manual is all-or-nothing for what it is set on; a month without a"
                        " figure counts 0.00 and V-31 says so."),
        "considered": ("A project figure scales the people on it so they still add up "
                           "to it - otherwise the two utilisation charts would disagree "
                           "and the results export would lose its one guarantee."),
    },
    "1.35": {
        "change": "R-29",
        "changed": ("Export becomes a menu: the plan (.xlsx or the interchange file, "
                        "both round-trip) or the calculated monthly FTE as a seven-sheet "
                        "results workbook (REQ-OUT-06)."),
        "limited": ("The results workbook cannot be imported back - it says so on its "
                        "first sheet."),
        "considered": ("Figures were reachable only by reading the screen; the Detail "
                           "sheet carries every term of the multiplication, and every "
                           "total is the sum of its detail rows."),
    },
    "1.34": {
        "change": "R-28",
        "changed": ("An import names the settings it brought with it and how each "
                        "differs from the plan's (REQ-IMP-14)."),
        "limited": ("The workbook's Config still applies - it is reported, not "
                        "refused."),
        "considered": ("Config is how the plan is READ: opening a colleague's file "
                           "quietly took their thresholds, and every flag moved for a "
                           "reason that was nowhere on screen."),
    },
    "1.33": {
        "change": "R-26, R-27",
        "changed": ("capacity_unit's note says what the unit is - FTE, or hours (FTE x"
                        " fte_hours_per_month) - and that it is display only; a setting "
                        "can no longer be deleted."),
        "limited": "Two units only; anything else shows as FTE.",
        "considered": ("The note named 'percent', which the application never "
                           "understood - a reader following it would see nothing change "
                           "and could not tell whether they or the setting was wrong."),
    },
    "1.32": {
        "change": "R-21 to R-25",
        "changed": ("A calendar beside every date cell (REQ-IMP-12); the period "
                        "generator that fits the project; draggable bars; a solid header; "
                        "what an error is allowed to do, written down."),
        "limited": "No figure moves. The calendar never takes the keys from the cell.",
        "considered": ("Not the browser's date input: a second editing model with its "
                           "own keyboard, a browser-dependent display and no way to leave "
                           "a date blank on purpose."),
    },
    "1.31": {
        "change": "R-19, R-20",
        "changed": ("A missing role factor reports at full severity but no longer "
                        "refuses the edit; findings get a class - must, conditional, "
                        "incomplete; the periods are the project's own."),
        "limited": ("What still refuses is what is wrong with the row itself: a "
                        "reference to nothing, an end before a start."),
        "considered": ("'Not yet entered' is a fact about the assumptions, not the row"
                           " - refusing it put the two documents in the wrong order."),
    },
    "1.30": {
        "change": "R-18",
        "changed": "V-28 is retired, one version after it was added.",
        "limited": ("A role with no factor is still reported by V-03 and V-23, where "
                        "it can be acted on."),
        "considered": ("It fired on a project still being built, so a team could not "
                           "be recorded until the standing assumptions had a factor for "
                           "each role - the plan is the document being written; the "
                           "assumptions are maintained separately."),
    },
    "1.29": {
        "change": "R-17, R-18 (schema 8)",
        "changed": ("Where nobody holds a role, its factor is absorbed by the role "
                        "named to cover it (REQ-CAL-16, RoleFactor.absorbed_by); V-27 and "
                        "V-28 check the assumptions against the projects."),
        "limited": ("Absorption follows only the roles RoleFactor names; "
                        "absorb_unstaffed_role_factor = 0 turns it off. Figures move on "
                        "understaffed projects."),
        "considered": ("An empty post still costs the project; leaving its factor out "
                           "understated every understaffed project."),
    },
    "1.28": {
        "change": "R-16 (schema 7)",
        "changed": ("outsourcing_type becomes outsourcing_scope_det, free text read by"
                        " people only; the scope filter moves to work_scope_type; V-25 is "
                        "retired."),
        "limited": "The free text is never read by the calculation or by any check.",
        "considered": ("Two controlled vocabularies on one axis meant two fields to "
                           "keep in step, one of which decided nothing. A retired rule "
                           "stays in the register saying so, so a reader who once saw it "
                           "can learn what became of it."),
    },
    "1.27": {
        "change": "R-15",
        "changed": ("An assignment with no dates is on for the whole project: a blank "
                        "start or end takes the project's."),
        "limited": ("Dates that are given still bound the assignment; one blank date "
                        "is filled, the other kept."),
        "considered": ("A blank start made the assignment contribute nothing, silently"
                           " - a defect wearing the clothes of a rule. One function serves"
                           " the calculation and the role sharing, so the months a person "
                           "is counted in are the months they are counted among."),
    },
    "1.26": {
        "change": "R-13, R-14",
        "changed": ("A role's factor is divided between the people holding it that "
                        "month (REQ-CAL-14); the template and examples arrive with the "
                        "standards filled in."),
        "limited": ("Divided by headcount; each person's own weight then applies to "
                        "their share. split_shared_role_fte = 0 turns the division off."),
        "considered": ("Charged in full to everybody, a trial run by two data managers"
                           " cost twice one run by one. Counted per month - when one "
                           "sharer leaves the other returns to a full share by itself - "
                           "and by distinct people, so one person on two rows does not "
                           "halve their own load."),
    },
    "1.25": {
        "change": "Schema 6 (R-12 follow-on)",
        "changed": ("work_scope_type on both standards sheets and on Project, keying a"
                        " standard by type, phase, scope and period; 'Biosimilar CT' split"
                        " into '(Healthy)' and '(Patient)'. Source schema 5 to 6; the "
                        "Python edition appears (0.2)."),
        "limited": ("outsourcing_type stays on the project but decides nothing; V-25 "
                        "reports it contradicting the scope at the two unambiguous ends."),
        "considered": ("A row with an EMPTY scope applies to every scope - 429 "
                           "role-factor rows instead of 1,269, two thirds of which would "
                           "repeat their neighbour; a project looks for its own scope "
                           "first and falls back to that row."),
    },
    "1.24": {
        "change": "Gate 4 round 25",
        "changed": ("Every filter takes several values (tick boxes); the project tab "
                        "gains generators for the blank milestone list and the periods."),
        "limited": ("Values within one filter widen (OR); different filters narrow "
                        "each other (AND)."),
        "considered": ("A drop-down of tick boxes on details gives keyboard and focus "
                           "for nothing, where seven multi-selects would have asked the "
                           "reader to know ctrl-click."),
    },
    "1.23": {
        "change": "Gate 4 round 24",
        "changed": ("An outsourcing-type filter; the horizon follows the filters; a "
                        "change log of every edit."),
        "limited": ("A filter that matches nothing leaves the horizon where it was; "
                        "typing From or To yourself is never overridden."),
        "considered": ("Narrowed to one type, the old window was mostly empty and a "
                           "reader could not tell the answer from the view."),
    },
    "1.22": {
        "change": "Gate 4 round 23 (R-11 note)",
        "changed": ("On Save a project's start and end become its earliest and latest "
                        "milestone, total_period_months follows, and planned_member_count "
                        "becomes the number of distinct people assigned."),
        "limited": ("Done at Save, not on load; the banner names every value it "
                        "changed."),
        "considered": ("Doing it on load would rewrite a workbook somebody produced "
                           "elsewhere the moment it was opened; the delivered examples "
                           "start a project before its first milestone on purpose."),
    },
    "1.21": {
        "change": "Gate 4 round 22",
        "changed": ("project_id, person_id and milestone_seq are allocated on insert, "
                        "one past the highest; weights start at 1.00; scroll regions show "
                        "when there is more."),
        "limited": "A gap left by a deleted row stays a gap.",
        "considered": ("One past the highest shows at a glance which rows were added "
                           "today; the smallest unused number was only tidier."),
    },
    "1.20": {
        "change": "Gate 4 round 21",
        "changed": ("A row saved without its identifier is not a record: it is "
                        "reported (V-08), stays on screen to be repaired, and indexes "
                        "nothing."),
        "limited": ("Such a row cannot have children or be referenced until it has an "
                        "identifier."),
        "considered": ("A null key had become the string 'null' - a project called "
                           "null became the selection and hid the very rows being typed."),
    },
    "1.19": {
        "change": "Gate 4 round 20",
        "changed": ("Committing a cell keeps every scroll position on the page - and "
                        "the page's own."),
        "limited": ("Positions are kept by section; a section that is rebuilt as a "
                        "different one starts at the top."),
        "considered": ("Filling one cell sent a wide table back to its first row and "
                           "column; during data entry that is a re-scroll for every cell."),
    },
    "1.18": {
        "change": "Gate 4 round 19",
        "changed": ("Milestones, Periods, Assignments and Weight overrides are drawn "
                        "from the start; with no parent yet they say why instead of "
                        "offering a row."),
        "limited": "A child row cannot be added until its parent has an identifier.",
        "considered": ("A section that appears only after something else has been done"
                           " reads as a section that does not exist."),
    },
    "1.17": {
        "change": "Gate 4 round 18",
        "changed": ("A plan can be started in the application with no workbook: Start "
                        "blank opens every tab and exports the same .xlsx as any other "
                        "plan."),
        "limited": ("A blank start begins from the delivered template's value lists, "
                        "settings and default standards - not from nothing."),
        "considered": ("With no lists every typed value would be unrecognised (V-11) "
                           "and no field could offer a choice; the embedded copy is held "
                           "to the template by check_consistency so the two cannot drift."),
    },
    "1.16": {
        "change": "Gate 4 round 17",
        "changed": ("A reference for another AI system: docs/prap_contract.json (every"
                        " column, list, setting and the load formula), an agent guide, "
                        "tools/prap_io.py (read, validate, calculate, convert) and a JSON "
                        "interchange format."),
        "limited": ("The agent works on files; it never edits the user's workbook in "
                        "place - it delivers a new file."),
        "considered": ("Every fact the project had established lived inside .xlsx "
                           "files or the application's JavaScript - readable by a person "
                           "with Excel, by no program. A guide on top of that would have "
                           "described a system nothing could reach."),
    },
    "1.15": {
        "change": "Gate 4 round 16",
        "changed": ("A visual design pass built on tokens - one palette, type scale, "
                        "radius scale and motion curve; cards on a grey field; translucent"
                        " sticky bars; a dark mode."),
        "limited": "Appearance only: no figure, rule or schema changed.",
        "considered": ("No value chosen by eye where it is used; contrast measured "
                           "against WCAG rather than judged."),
    },
    "1.14": {
        "change": "Gate 4 round 15",
        "changed": ("In the source workbook the three columns the application computes"
                        " (total_period_months, Milestone.project_name, "
                        "Assignment.person_name) are locked, each with a note saying why."),
        "limited": ("The lock has no password, and every other cell is unlocked - it "
                        "guards against a mistake, not a person."),
        "considered": ("A green fill is a convention the reader has to have been told;"
                           " a value typed there is discarded on import and surfaces later"
                           " as V-13, far from the typing."),
    },
    "1.13": {
        "change": "Gate 4 round 14",
        "changed": ("A line chart of monthly resource opens every data tab - a line "
                        "per project or per person, in its own colour; every panel heading"
                        " takes one shape."),
        "limited": ("The twelve largest by total are drawn; the note points to the "
                        "filters for the rest."),
        "considered": ("A stack shows what a month is made of but not whether one "
                           "series rises, since every band's baseline moves with those "
                           "beneath; lines share one baseline. Sixty lines on one axis is "
                           "a texture, not a reading."),
    },
    "1.12": {
        "change": "Gate 4 round 13",
        "changed": ("Weight overrides follow the assignment selected above them, as "
                        "Milestones and Periods follow the project; a new override is "
                        "filed under that assignment."),
        "limited": "Only the selected assignment's windows are listed at a time.",
        "considered": ("Scoped to the person, the table listed every window across "
                           "every project with nothing to say which belonged where."),
    },
    "1.11": {
        "change": "Gate 4 round 12",
        "changed": ("Overall: Monthly demand by person replaces Mean load per person; "
                        "a project's utilisation is stacked by person; child tables are "
                        "scoped to the selected parent."),
        "limited": ("Up to twenty people drawn separately, the rest folded into one "
                        "band (D-14)."),
        "considered": ("The two demand charts total the same figure every month - now "
                           "an executed check; over and under are outlined rather than "
                           "coloured, because colour already means 'which person' (D-04)."),
    },
    "1.10": {
        "change": "Gate 4 round 11",
        "changed": ("Source data (project) gains a Project timeline of the selected "
                        "project; a person's utilisation is stacked by project, each "
                        "segment naming the project and the person's total."),
        "limited": ("The one-project timeline drops the row-label column; its dates "
                        "are in the note underneath."),
        "considered": ("The total answers 'is this person over the ceiling'; the stack"
                           " answers 'because of what', the question that comes next."),
    },
    "1.9": {
        "change": "Gate 4 round 10",
        "changed": ("A type-ahead list can be scrolled by its scroll bar, follows its "
                        "cell when the page scrolls, and matches on any word."),
        "limited": "It closes on a choice, Escape or a click outside - nothing else.",
        "considered": ("Two independent causes, either enough on its own: a page-wide "
                           "scroll listener and the focus-out handler both closed it."),
    },
    "1.8": {
        "change": "Gate 4 round 9",
        "changed": ("Re-pointing a child row's foreign key - a weight override's "
                        "assignment_id - no longer offers to drag its sibling rows along."),
        "limited": ("Only an identifier on the sheet that owns it (project, person, "
                        "assignment) cascades when renamed."),
        "considered": ("On a child sheet the key column is a foreign key; cascading it"
                           " moved a second override window onto the wrong assignment, and"
                           " declining left the row where it should not be."),
    },
    "1.7": {
        "change": "Gate 4 round 8",
        "changed": ("Every scroll region scrolls both ways; Assignments name the "
                        "project (typed with type-ahead, project_id follows); "
                        "assignment_id is allocated for you."),
        "limited": ("The project name is never stored on the assignment; a name that "
                        "matches no project, or more than one, is refused."),
        "considered": ("Name and identifier are one field seen from two ends - and "
                           "only the identifier is guaranteed unique."),
    },
    "1.6": {
        "change": "Gate 4 round 6",
        "changed": ("Adding and deleting rows works on the four child tables "
                        "(Milestones, Periods, Assignments, Weight overrides): a new row "
                        "is seeded with its parent, a blank draft survives a re-parse, row"
                        " numbers stay put after a delete."),
        "limited": ("A row still being typed is checked when it is complete, not "
                        "keystroke by keystroke."),
        "considered": ("All three faults were in the shared insert-and-rebuild path, "
                           "so they were fixed there once rather than table by table."),
    },
    "1.5": {
        "change": "Gate 4 round 5",
        "changed": ("Lookup columns on the person tab (the project beside project_id; "
                        "project and role beside assignment_id); every cell shows its "
                        "value and what its column is for; row actions on every table; "
                        "type-ahead."),
        "limited": ("Lookup columns cannot be typed into - the master row owns the "
                        "value."),
        "considered": ("A typable lookup would make a second place for a fact that "
                           "already has one - the reason V-13 reports a denormalised name "
                           "and then uses the master."),
    },
    "1.4": {
        "change": "Gate 4 round 4",
        "changed": ("An information pop-up on every column heading, tile and month "
                        "heading - on hover and focus, pinned by a click; rows can be "
                        "deleted."),
        "limited": ("A control with a job of its own - an editable cell, a button, a "
                        "tab - does not pin a pop-up."),
        "considered": ("A hover-only tooltip cannot be read on a touch screen or "
                           "reached from the keyboard, hence pin on click and show on "
                           "focus."),
    },
    "1.3": {
        "change": "Gate 4 round 3",
        "changed": ("Column headings stay visible in every scroll region; the year on "
                        "the utilisation axes; edits are provisional until Save; a design "
                        "pass."),
        "limited": ("The year is shown at the first column and where it changes, not "
                        "under every month."),
        "considered": ("Three stacking layers - column header, row header, corner - so"
                           " neither scroll direction overprints the other; the smallest "
                           "mark that answers 'which year is this'."),
    },
    "1.2": {
        "change": "Gate 4 round 2",
        "changed": ("A strip at the top names the controlled documents the build "
                        "implements - plan, specification, component list, template - and "
                        "the loaded workbook's schema against the one expected."),
        "limited": ("It names the issues; it does not open them. The schema row "
                        "repeats what V-09 reports, where someone checking provenance "
                        "looks."),
        "considered": ("REQ-VC-01 was true of the repository but invisible in the "
                           "product. The list is data in one place (BUILT_AGAINST) and "
                           "check_consistency holds it to the repository - a stale "
                           "provenance label is worse than none, because it is believed."),
    },
    "1.1": {
        "change": "Gate 4 round 1",
        "changed": ("The three named Overall sections up to twice the size; the "
                        "Project timeline scrolls both ways inside its panel and draws "
                        "every project in the filter (62 on the example data, not 20)."),
        "limited": ("No requirement, rule, calculation or schema changed. A scroll "
                        "region is capped at the smaller of 700 px and 72% of the window."),
        "considered": ("A fixed 700 px panel would leave nothing of the next section "
                           "on a laptop, so the cap yields to the window; bounding the "
                           "timeline is what made drawing every project affordable."),
    },
    "1.0": {
        "change": "Step 4 - first build",
        "changed": ("app/PRAP.html built against the approved plan v2.0, specification"
                        " v1.0 and component list v1.0: one offline file that reads a "
                        "source workbook, validates it, derives the periods, calculates "
                        "the monthly FTE, draws four tabs and exports back to .xlsx."),
        "limited": ("Source schema 5. Nothing is kept between sessions - the workbook "
                        "is the plan and the archive; one person works on a file at a "
                        "time; .xlsx in and out only."),
        "considered": ("Its own .xlsx reader and writer instead of a spreadsheet "
                           "library, so it stays one file with nothing to install (D-01). "
                           "Checked cell by cell against the independent Python reference "
                           "- exact on all 1,225 person-months."),
    },
}
