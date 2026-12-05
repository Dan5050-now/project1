/* ============================================================ 3. dates + parse
   Spec sheet 03: accept an Excel serial or an ISO yyyy-mm-dd string - or its basic
   form yyyymmdd, as text or as a number (R-75) - normalise to a date with no time part,
   and never guess at any other format (REQ-NFR-05).                               */

const EPOCH = Date.UTC(1899, 11, 30);      // Excel's 1900 leap-year bug included
function serialToDate(n){ return new Date(EPOCH + Math.round(n) * 86400000); }
function dateToSerial(d){ return Math.round((d.getTime() - EPOCH) / 86400000); }
function ymd(d){ return d ? d.toISOString().slice(0, 10) : ""; }
function parseDate(v){
  if (v === null || v === undefined || v === "") return null;
  if (v instanceof Date) return v;
  if (typeof v === "number")
    return Number.isInteger(v) && v >= 1e7 && v < 1e8 ? basicDate(String(v)) : serialToDate(v);
  const s = String(v).trim();
  if (/^[1-9]\d{7}$/.test(s)) return basicDate(s);
  const m = s.match(/^(\d{4})-(\d{2})-(\d{2})/);
  return m ? new Date(Date.UTC(+m[1], +m[2] - 1, +m[3])) : undefined;   // undefined = bad
}
/** yyyymmdd - ISO 8601's basic form of the same date (R-75): 20261130 is 30 November
 *  2026 and nothing else, so reading it guesses at nothing. Typed as a number in Excel it
 *  is the same eight digits, and no Excel serial is that large (9999-12-31 is 2958465),
 *  so the two cannot be confused. A day that does not exist - 20260230 - is not a date. */
function basicDate(s){
  const y = +s.slice(0, 4), mo = +s.slice(4, 6), dd = +s.slice(6, 8);
  const d = new Date(Date.UTC(y, mo - 1, dd));
  return d.getUTCFullYear() === y && d.getUTCMonth() === mo - 1 && d.getUTCDate() === dd
    ? d : undefined;
}
function num(v){
  if (v === null || v === undefined || v === "") return null;
  if (typeof v === "number") return v;
  const n = Number(String(v).trim());
  return isFinite(n) ? n : undefined;
}
function txt(v){
  if (v === null || v === undefined) return null;
  const s = String(v).trim();
  return s === "" ? null : s;
}

const SHEET_COLS = {
  Project: {date:["start_date","end_date"], num:["planned_member_count","total_period_months"]},
  Milestone: {date:["milestone_date"], num:["milestone_seq"]},
  ProjectPeriod: {date:["period_start","period_end"], num:["period_seq","weight"]},
  PeriodFTEStandard: {date:[], num:["standard_fte"]},
  RoleFactor: {date:[], num:["role_factor"]},
  PeriodHighlight: {date:[], num:[]},
  PeriodRule: {date:[], num:["start_offset_days","end_offset_days"]},
  Person: {date:["employment_start","employment_end","team_joined","team_left"], num:["capacity_fte"]},
  Assignment: {date:["assign_start_date","assign_end_date"], num:["person_weight"]},
  PersonPeriodWeight: {date:["period_start","period_end"], num:["weight_override"]},
  PersonPeriodWeightAll: {date:["period_start","period_end"], num:["multiply_by","set_to"]},
  ProjectAccess: {date:[], num:[]},
  MonthlyEstimate: {date:[], num:["fte"]},
  IssueReview: {date:[], num:["gap_fte"]},
  Lists: {date:[], num:[]},
  Config: {date:[], num:[]},
};
const REQUIRED_SHEETS = Object.keys(SHEET_COLS);
/* Sheets a LATER schema added, and the schema that added them. A workbook written
   before one simply has none of what it holds - no manual figures, no default period
   colours - which is a complete plan, not a broken one; so its absence is reported as
   information and the sheet is supplied empty. Every other sheet has always been there,
   and one missing is a file that has lost something. */
const LATER_SHEETS = {MonthlyEstimate:9, PeriodHighlight:15, IssueReview:16, PeriodRule:17,
                      PersonPeriodWeightAll:19, ProjectAccess:20};
/* The schema's own column order, independent of any one file. A workbook carries its
   headers, so the application takes them from what it loaded; the JSON interchange file
   carries row OBJECTS and has no column order at all, so it needs this. It is also the
   list a JSON file is checked against, which is how a mistyped column name is caught
   instead of silently ignored. tools/check_consistency.py holds it to the template. */
/* PeriodRule (schema 17, R-70) is how a project's periods are derived from its milestones,
   by type: each period's start and end a milestone plus or minus days - see deriveByRule().
   same_as_type (schema 18, R-71) lets a whole type follow another type's rules: a row with
   the type, NO period, and the type it follows - see rulesFor().
   PersonPeriodWeightAll (schema 19, R-79) is one weight override for ALL of a person's
   assignments over a stretch of months - part-time, a leave, a secondment - kept as the
   one row it is, so it can be changed or taken back later as one thing. It multiplies
   (multiply_by) or replaces (set_to) whatever weight each assignment would otherwise
   have in those months - see weightOf() in 06_calculate.js.
   Schema 20 (R-84) makes the people who USE the plan people OF the plan. A Person row
   carries the Windows sign-in (user_id) the desktop app reads instead of asking anybody
   who they are, the team (team_name, held to its list) and the team role, when the person
   joined and left the team, whether the user is Active, their app role (App admin,
   Manager, Member (read-only)) and, for a Manager, whether they manage all projects.
   ProjectAccess grants a project to a person: the projects a Manager manages, and any
   project a Member may read beyond the ones they are assigned to. Nobody registered as
   an active App admin means no access control at all - see ui/13i_access.js.
   No comments INSIDE the object below: tools/test_interop.py reads it out of the built page
   as data. */
const SHEET_HEADERS = {
  Project:["project_id","project_name","project_type","project_category","clinical_phase",
    "work_scope_type","outsourcing_scope_det","EDC_setup","DataReviewSystem_setup","RBQM_setup","DM_conduct",
    "EDC_system","DataReviewSystem","RBQM_system","planned_member_count","start_date",
    "end_date","total_period_months","status","estimation_type","note_1","note_2","note_3","note_4","note_5"],
  Milestone:["project_id","project_name","milestone_name","milestone_date","milestone_highlight",
    "milestone_seq","note_1"],
  ProjectPeriod:["project_id","period_name","period_seq","period_start","period_end",
    "period_highlight","weight","note_1"],
  PeriodFTEStandard:["project_type","clinical_phase","work_scope_type","period_name",
    "standard_fte","note_1"],
  RoleFactor:["project_type","clinical_phase","work_scope_type","period_name","role_name",
    "role_factor","absorbed_by","role_note"],
  PeriodHighlight:["period_name","period_highlight","note_1"],
  PeriodRule:["project_type","same_as_type","period_name","start_milestone","start_offset_days",
    "end_milestone","end_offset_days","note_1"],
  Person:["person_id","person_name","department","primary_role","capacity_fte",
    "employment_start","employment_end","user_id","team_name","team_role","team_joined",
    "team_left","user_status","app_role","all_projects","note_1","note_2","note_3","note_4","note_5"],
  Assignment:["assignment_id","person_id","person_name","project_id","role_name",
    "assign_start_date","assign_end_date","person_weight","estimation_type",
    "note_1","note_2","note_3"],
  PersonPeriodWeight:["assignment_id","period_start","period_end","weight_override","reason"],
  PersonPeriodWeightAll:["person_id","period_start","period_end","multiply_by","set_to","reason"],
  ProjectAccess:["project_id","person_id","note_1"],
  MonthlyEstimate:["scope","ref_id","month","fte","note_1"],
  IssueReview:["project_id","month","issue","status","gap_fte","rationale","reviewed_by",
    "reviewed_at"],
  Lists:["list_name","value","note_1"],
  Config:["parameter","value","note"],
};
/* Which project types are clinical trials.
   Schema 6 split 'Biosimilar CT' into '(Healthy)' and '(Patient)', and a fixed set of
   names would have to be edited again the next time a type is subdivided - in the code,
   by a programmer, for what is a change to a value list. So the question is asked of the
   NAME instead: anything that begins 'NewDrug CT' or 'Biosimilar CT' is a clinical trial
   and takes the seven clinical periods; everything else takes the three 'Others' ones.
   `has` rather than a bare function so every existing call site reads unchanged. */
const CLINICAL_TYPES = {
  has: t => /^(NewDrug CT|Biosimilar CT)/.test(String(t ?? "")),
};
/* The value schema 6 retired. Named here so a file carrying it gets a sentence that says
   what to do, rather than the generic "not in the value list" - which is true, unhelpful,
   and identical to the message for a typo. */
const RETIRED_TYPES = {
  "Biosimilar CT": "Biosimilar CT (Healthy) or Biosimilar CT (Patient)",
};

/* Columns that were RENAMED, and what they are now.
   A rename is the one schema change that can lose data in silence: the old column is
   read, assigned to a key nothing looks at, and the new column comes back empty. The
   file still opens, every rule still passes, and the value is simply gone.

   So the header is translated on the way in and the reader is told once. This is not
   leniency about the schema - the workbook is still expected to be the current one -
   it is refusing to be the reason somebody loses a column they filled in last week. */
const RENAMED_COLS = {
  Project: {outsourcing_type: "outsourcing_scope_det"},   // schema 6 -> 7
  /* schema 9 -> 10. The column always held a monthly FTE, and calling it a "weight"
     is most of why it went unused for so long: a weight reads like something to
     multiply by, so the calculation multiplied by the PROJECT's weight and never
     asked this sheet anything. Renaming it is the smaller half of REQ-CAL-19; the
     values move across on read, so a schema 9 file keeps its figures. */
  PeriodFTEStandard: {weight: "standard_fte"},
};

/* Columns that were RETIRED, and why.
   A column is removed from the schema when it cannot do the job it was added for. That
   is a smaller event than a rename - nothing has to be moved anywhere - but it has the
   same hazard at the edges: a workbook written to the old schema still has the column in
   it, and a file that will not open, or will not SAVE, because of a column the
   application no longer wants is the application's fault and not the file's.

   So a retired column is DROPPED ON THE WAY IN, before anything downstream sees it, and
   the reader is told once. The values in it are not migrated anywhere because there is
   nowhere they belong: the column is gone, not moved.

   schema 11 -> 12. MonthlyEstimate.edited_at was "when this figure was last set, so a
   reader can tell a figure somebody typed from one the application copied across on
   switching". It never did that, and could not: it was stamped by the switch, by 'fill
   the missing months' and by the gap dialog, but NOT by the ordinary path of typing a
   figure into the cell - which is the one action it existed to mark. Measured: editing a
   stated figure from 0.35 to 0.77 left edited_at null. It was also written as a locale
   string rather than a date, because this sheet never declared it a date column, so it
   saved as text and its format depended on the machine that wrote it. And nothing read
   it: the engine carried it to every manual line as manual_at and no export, report or
   screen ever asked for it.
   The question it was meant to answer - when was this figure last set, by whom, and what
   was it before - is answered properly by the archived change log, which records every
   edit with a timestamp and an identity (REQ-IMP-12). Two answers to one question is the
   arrangement that drifts, and this was the worse of the two. */
const RETIRED_COLS = {
  MonthlyEstimate: {
    edited_at: "it never marked a figure you typed, only ones the application wrote, and "
      + "nothing read it. The change log archived on Save records every edit with its "
      + "time and who made it, which is the same question answered properly.",
  },
};

/* Sheets that were RENAMED, and what they are now.
   Same hazard as a renamed column, one level up and worse: an unrecognised SHEET is not
   a lost value, it is a lost table. Every standard would read as absent, V-27 would
   report every project as having no rows to cost it by, and a file that is perfectly
   good would look broken.

   schema 10 -> 11. The sheet holds a monthly FTE and has since schema 10 renamed its
   column to say so; the sheet name went on saying "weight", which is the reading that
   made the figures look like multipliers rather than magnitudes. The old name is
   accepted on the way in - a schema 10 workbook opens with its standards intact - and
   the current name is what gets written back out. */
const RENAMED_SHEETS = {
  PeriodWeightStandard: "PeriodFTEStandard",
};

/** Sheets keyed by their CURRENT names, whatever the file called them.
 *
 *  Applied to the whole object once, before anything reads a sheet by name, so no
 *  caller has to know the old names existed. Idempotent, so calling it on an already
 *  normalised object - which happens, because both adopt() and buildModel() do it - is
 *  free rather than wrong. A file carrying BOTH names keeps the current one: it is the
 *  one the application wrote, and silently preferring the older table would be the
 *  surprise here. */
function renameSheets(sheets, F){
  if (!sheets) return sheets;
  const out = {...sheets};
  for (const [was, now] of Object.entries(RENAMED_SHEETS)){
    if (!(was in out)) continue;
    if (!(now in out)){
      out[now] = out[was];
      if (F) F.push({sev:"information", rule:"V-09", sheet:now, row:1,
        msg:`The sheet ${was} was renamed to ${now}. Its rows have been read into the `
          + `new sheet; save or export to write the workbook out in the current layout.`});
    }
    delete out[was];
  }
  return out;
}
const CLINICAL_PERIODS = ["Before-Start-up","Start-up","Conduct (interim)","Close-out (interim)",
                          "Conduct (final)","Close-out (final)","After Close-out (final)"];
const OTHER_PERIODS = ["Planning","Develop","Close"];
const KEY_MILESTONES = new Set(["interim DB lock","final DB lock"]);
/* V-14's ordering half. Stated as PAIRS, not as one chain, because the ten milestone
   names are not totally ordered in a real trial: an INTERIM database lock is precisely
   the one taken while recruitment is still running, so it may fall either side of LPI,
   and a chain would report every such trial as an error. Only these pairs are ordered
   by definition. */
const MILESTONE_ORDER = [
  ["Protocol (v1)","CTA submission"], ["CTA submission","First SIV"],
  ["First SIV","FPI"], ["FPI","LPI"],
  ["interim DB lock cut-off","interim DB lock"], ["interim DB lock","final DB lock"],
  ["final DB lock cut-off","final DB lock"], ["CTA submission","final DB lock"],
];
// The derivation hangs on these three; out of order between them is an error, because
// the periods it computes would be wrong rather than merely surprising.
const DERIVATION_MILESTONES = new Set(["CTA submission","interim DB lock","final DB lock"]);
// The identifier of each sheet, and everywhere that identifier is referenced.
// Editing one has to rewrite the others (REQ-IMP-10); a new row without one blocks export.
const KEY_COL = {Project:"project_id", Person:"person_id", Assignment:"assignment_id",
                 Milestone:"project_id", ProjectPeriod:"project_id",
                 PersonPeriodWeight:"assignment_id", Config:"parameter", Lists:"list_name",
                 PeriodFTEStandard:"project_type", RoleFactor:"project_type",
                 // A manual figure hangs off whatever it is FOR, and that is named by
                 // ref_id - a project_id on a project row, an assignment_id on an
                 // assignment row. Which of the two is said by `scope`.
                 MonthlyEstimate:"ref_id",
                 // A review is OF a month of a project, so it hangs off the project (R-62).
                 IssueReview:"project_id",
                 // A derivation rule is a standard for a TYPE, as the two grids are (R-70).
                 PeriodRule:"project_type",
                 // An override for ALL the assignments of a person hangs off the PERSON (R-79).
                 PersonPeriodWeightAll:"person_id",
                 // Access to a project hangs off the PROJECT, as a milestone does (R-84).
                 ProjectAccess:"project_id"};
// Which sheet OWNS each identifier. KEY_COL names the key column of every sheet, but
// on a child sheet that column is a FOREIGN key - Milestone.project_id points at a
// project, it does not define one. Deleting a milestone must not go looking for rows
// that reference "its" project_id and refuse on their account.
/* What each column means, shown on its heading. These definitions come from the plan's
   data model - the point is that someone filling in the workbook should not have to
   open a specification to find out what a column is for. */
/* MILESTONE HIGHLIGHTING (schema 13). A milestone may be marked with a colour, and the
   colour then finds the marker on every Project timeline - the one on Overall and the
   one on the project's own tab.

   THE COLUMN HOLDS A WORD, NOT A COLOUR CODE, and the word is read out of whatever the
   Lists sheet offers. 'Highlight (Red)' is what the template ships, but a team that
   decides red means something in particular may say so - 'Highlight (Red) - slipped' -
   and the marker stays red, because what is looked for is the COLOUR WORD inside the
   value rather than the value itself. That is the whole reason this is a lookup and not
   an equality test: the list belongs to the people using it, and a rule that broke the
   moment somebody explained their own convention in it would be a rule they had to work
   around.

   An unrecognised value is not silently dropped: V-37 reports it and the milestone draws
   in the ordinary colour, which is what it did before there was a column at all. */
/* THIRTEEN COLOURS since R-64, asked for from the field as "at least 12 distinctive
   colours" - five ran out as soon as a team gave each kind of milestone its own. In
   rainbow order, which is also the order the Lists sheet offers them. Chosen to stay
   apart from one another in both themes: no two are a lighter and darker shade of one
   hue except navy beside blue, which differ in lightness by half the scale.

   THE COLOUR WORD IS READ AS A WORD. It used to be any occurrence of the letters, so
   'Highlight (Green) - redo' was red. Now a colour word must stand on its own - not
   inside a longer English word - and where a value names two, the FIRST one wins, which
   is the one in the brackets of every value the template ships. Korean or other text
   right beside it does not stop it being read: only Latin letters count as "inside". */
const HIGHLIGHT_WORDS = ["red", "orange", "yellow", "lime", "green", "teal", "cyan",
                         "blue", "navy", "purple", "magenta", "pink", "brown"];
const HL_RE = new RegExp(`(?<![a-z])(${HIGHLIGHT_WORDS.join("|")})(?![a-z])`, "i");

function hlToken(v){
  if (v === null || v === undefined) return "";
  const m = String(v).match(HL_RE);
  return m ? m[1].toLowerCase() : "";
}

const COLUMN_HELP = {
  estimation_type:"'automatic' (the default) or 'manual'. AUTOMATIC means the figures come from the assumptions, as everything always has. MANUAL means somebody has stated the monthly FTE themselves, on the MonthlyEstimate sheet, and those figures are used instead. Switching to manual COPIES the calculated figures across as a starting point so nothing jumps; switching back to automatic DISCARDS them. The application asks before doing either.",
  standard_fte:"The STANDARD MONTHLY FTE for this project type, phase, scope and period — a MAGNITUDE, not a multiplier. 4.02 means a project of this kind takes about four full-time people a month through this period. It is where a figure gets its SIZE (REQ-CAL-19): the project's own ProjectPeriod.weight then adjusts it for that particular study, and the role factors divide it between the roles actually staffed. Called 'weight' until schema 10, which is most of why it went unused — a weight reads like something to multiply by.",
  scope:"'project' or 'assignment' — which of the two a manual figure is for. A project figure sets the project's whole month and the people on it are scaled to match; an assignment figure sets one person's contribution to one project.",
  ref_id:"The project_id or the assignment_id this manual figure belongs to, according to `scope`.",
  month:"The month this figure is for, as YYYY-MM.",
  fte:"The monthly FTE, stated rather than calculated. 1.00 is one person working a full month.",
  automatic_fte:"What the assumptions ALONE would have produced for this month — the project's standard FTE × its period weight, shared out among the people on it by (role factor ÷ sharers) × person weight × month coverage. Shown for comparison only; it is not stored anywhere and changing an assumption moves it, not the stated figure beside it.",
  difference:"The stated figure minus the automatic one. This is the size of the departure the manual estimate is making, month by month.",
  period:"THE WHOLE DERIVATION OF THIS MONTH, TERM BY TERM: which period of the project's own plan it falls in, the standard monthly FTE that period selects, this project's own weight, and how much of the month the project ran — which multiplied are the project's month. On a person's table a second line follows with their CLAIM on that month: role factor ÷ sharers × person weight × month coverage, ending in the percentage of the month it won. Those terms make a claim and not a figure — every claim on a project-month is measured against the others, so the shares add to one (REQ-CAL-19), which is why the two halves are closed off separately instead of written as one product. A fallback says it is one and names its rule: no standard row is V-19, no role factor row is V-23, no period at all is V-12. Read off the same calculation the figure came from, so no term shown here can be a different one from the term the arithmetic used.",
  sharers:"How many people hold THIS ROLE on this project in this month. The role factor is what the ROLE costs the project, not what each holder costs, so it is divided by this: put a second data manager on a trial and each of them claims half of what one claimed, and the project's month does not move (REQ-CAL-14). A share that halves from one month to the next with nothing else changed is usually this.",
  gap_fte:"The gap (staffed minus needed) WHEN IT WAS REVIEWED. If the month's gap is different now, the review is shown as needing a fresh look - a decision about one set of figures does not cover another.",
  rationale:"Why the issue was confirmed, accepted or left to fix - what anybody opening it later will read.",
  reviewed_by:"Who made the decision.", reviewed_at:"When, as YYYY-MM-DD HH:MM.",
  issue:"Which way the month is off its standard: short, over, or unstaffed (nobody on it).",
  start_milestone:"PERIOD DERIVATION RULE (General assumptions). The milestone this period STARTS from, for every project of this type — the date Auto derivation counts from. Pick from the standard milestone list. EMPTY means the period starts the day after the one before it ends (the first period: with the project); so does a milestone the project has not recorded. A milestone recorded more than once (Inspection) gives a start its first date.",
  start_offset_days:"Days added to the start milestone: −1 starts the day before it, 1 the day after, 0 on the day itself. A plus sign may be typed and is ignored; a fraction is rounded to whole days.",
  end_milestone:"PERIOD DERIVATION RULE. The milestone this period ENDS on — as start_milestone, for the end. EMPTY means it ends the day before the next period starts (the last period: with the project); so does a milestone not recorded. A milestone recorded more than once gives an end its last date. A period NEITHER of whose milestones the project has recorded is left out — no interim DB lock, no interim periods.",
  end_offset_days:"Days added to the end milestone: −92 ends about three months before it, 0 on the day. A plus sign may be typed and is ignored.",
  same_as_type:"PERIOD DERIVATION RULE — A WHOLE TYPE FOLLOWING ANOTHER (schema 18). On a row with a project_type and NO period, the type whose rules this one uses: 'Biosimilar CT (Healthy)' with 'Biosimilar CT (Patient)' here derives every Healthy trial by the Patient rules, and a change to those rules changes both. A period this type ALSO has a row of its own for uses that row instead — the exception, stated where it applies. Leave it empty on a period's row. On General assumptions it is the 'Rules' choice above a type's table.",
  period_highlight:"OPTIONAL. The colour a period is drawn in on the Project timeline — on the Overall tab and on the project's own tab. On the GENERAL ASSUMPTIONS tab (Period colours) it is the DEFAULT for every project's period of that name. On a project's PERIODS table it is that project's own choice, and it wins over the default. Neither set: the period is drawn GRAY, shaded darker as its weight rises. Pick one of the values the Lists sheet offers; the colour word inside the value is what is read, so 'Highlight (Blue) - sponsor review' keeps the colour and says why.",
  milestone_highlight:"OPTIONAL. Marks this milestone on the Project timeline in a colour — on the Overall tab and on this project's own tab, wherever the timeline is drawn. Pick one of the values the Lists sheet offers; leave it empty and the milestone draws as it always did. The colour word inside the value is what is read, so a team that writes what their colours MEAN — 'Highlight (Red) - slipped' — keeps the colour and gains the reason.",
  project_id:"Unique identifier for the project. Editing it cascades to every row that references it.",
  project_name:"Display name. Shown wherever the project appears.",
  project_type:"'NewDrug CT', 'Biosimilar CT (Healthy)', 'Biosimilar CT (Patient)' or 'Others'. Everything but 'Others' is a clinical trial: they share one period set and differ in their weights.",
  project_category:"Product name. Required for either clinical trial type (V-04).",
  clinical_phase:"Phase 1 to 4. With the project type and the work scope it selects the standard period weights and role factors.",
  work_scope_type:"How much of the work is done in-house. Part of the key into PeriodFTEStandard and RoleFactor: a standards row with this column EMPTY applies to every scope, so only the scopes that really differ need their own row.",
  outsourcing_scope_det:"FREE TEXT. What is outsourced and to whom, in your own words — the detail work_scope_type cannot carry. Read by people, never by the calculation.",
  EDC_setup:"Who sets up EDC — by CRO or by SB.",
  DataReviewSystem_setup:"Who sets up the data review system.",
  RBQM_setup:"Who sets up RBQM.",
  DM_conduct:"Who reviews the data.",
  EDC_system:"EDC system in use.",
  planned_member_count:"Planned team size. Compared against the assignments actually recorded.",
  start_date:"Project start. Accepts yyyy-mm-dd, yyyymmdd (20261130) or a real Excel date — an ambiguous format like 03/04/2026 is rejected, never guessed at.",
  end_date:"Planned project end. Used as the assignment end when an assignment has none.",
  total_period_months:"DERIVED. Recomputed from the dates on import; the value in the file is not trusted.",
  status:"Planned, Active, On hold or Completed.",
  milestone_name:"From the standard list of ten. 'Inspection' may appear on several rows; nothing else should (V-20).",
  milestone_date:"Planned date. CTA submission and the DB locks are what the period derivation hangs on.",
  /* NOT shown in the application (R-54): the timeline orders milestones by DATE,
     here and in the reference implementation, so this never ordered anything. It is
     still allocated on insert and still written to the file, because a column the
     workbook carries must survive a round trip whether or not a screen draws it. */
  milestone_seq:"Carried in the file and kept on export. It orders nothing: the timeline places a milestone by its DATE.",
  period_name:"One of the seven clinical periods, or the three 'Others' periods. UNIQUE within a project — with project_id it identifies the row.",
  period_seq:"Orders the periods along the timeline. Carries order, not identity.",
  period_start:"Inclusive. Periods must not overlap or leave a gap (V-06, V-12).",
  period_end:"Inclusive.",
  weight:"This project's own adjustment to the standard. The month's demand is the standard FTE for this type, phase, work scope and period MULTIPLIED by this — 1.00 leaves the standard as it is, 1.20 says this particular study is a fifth heavier in this period.",
  weight_override:"REPLACES person_weight for the months this window covers — it does not multiply it. An override for ALL of the person's assignments (PersonPeriodWeightAll) still applies on top of it.",
  multiply_by:"AN OVERRIDE FOR ALL OF THE PERSON'S ASSIGNMENTS (schema 19). Every assignment's weight is MULTIPLIED by this in the months the row covers — 0.5 is half time, and every project keeps its share of the person at half the size. The weight multiplied is the one the assignment would otherwise have that month: its own override window if one covers it, else its person_weight. Fill this OR set_to, not both (V-42).",
  set_to:"AN OVERRIDE FOR ALL OF THE PERSON'S ASSIGNMENTS (schema 19). Every assignment's weight is SET to this figure in the months the row covers, whatever it would otherwise have been. Fill this OR multiply_by, not both (V-42).",
  role_name:"Must exist in RoleFactor for this project's type (V-03).",
  role_factor:"What one person in this role costs the project per month, before their own weight and the period weight. Keyed on type, phase, work scope, period and role.",
  absorbed_by:"If NOBODY holds this role on a project, which role picks the work up — its factor is added to that role's (REQ-CAL-16). Blank means the work is simply not counted. A trial with no Clinical Data Associator still has the data to handle, and it lands on the lead data manager.",
  role_note:"Free text. The basis for the factor.",
  person_id:"Unique identifier for the person. Editing it cascades to every assignment that references it.",
  person_name:"Display name. On Assignment this is DERIVED and recomputed from the master row.",
  department:"Grouping used by the dashboard filters.",
  primary_role:"Usual role. An assignment can override it.",
  user_id:"THE PERSON'S WINDOWS SIGN-IN - the account name they log on to their PC with (R-84). The desktop application reads it from Windows, so nobody is ever asked who they are and nobody can say they are somebody else. Blank: a person the plan staffs who does not use the application. No two people may share one, whatever the case (V-44).",
  team_name:"The team the person belongs to. ONLY a name from the team_name list on General assumptions is accepted (V-43) - a Manager sees and manages the people of their own team, so a misspelt team would quietly put somebody beyond their manager's reach.",
  team_role:"The person's role in the team. Pick one from the team_role list on General assumptions, or type a new one - a role is a description, not a key.",
  team_joined:"The day the person joined the team.",
  team_left:"The day the person left the team. Blank: still in it. Cannot be before they joined (V-05).",
  user_status:"Active or Inactivated. Blank counts as Active. While access is controlled an inactivated user cannot open the plan; their name stays on everything they did.",
  app_role:"What the user may do. App admin: everything, including users and General assumptions. Manager: their projects, and the people of their own team. Member (read-only): their projects, without changing anything. Blank: no access while access is controlled (V-44). Nobody registered as an active App admin means no control at all - anyone may do anything.",
  all_projects:"Managers only. Yes: manages every project, and may create new ones - each one they create stays theirs. No or blank: the projects an App admin grants them on Users (ProjectAccess).",
  capacity_fte:"How much this person is available for, in FTE. BETWEEN 0.00 AND 1.00 — it is how much of ONE PERSON there is, so 1.00 is full-time, 0.50 is half a week, and 0.00 is somebody on the books who is not available at all. Anything outside that range is refused (V-35); a figure above 1.00 is almost always hours typed into an FTE column. Somebody doing the work of two people is two assignments, or a person weight above 1.00 on one of them. Shown for context — the allocation thresholds are absolute and are NOT scaled by it.",
  assignment_id:"Unique identifier. One row per person + project + role.",
  assign_start_date:"When this person starts on this project. EMPTY means the project's own start date — leave both dates blank for somebody on the project throughout, and fill them in only for a partial involvement (REQ-CAL-15).",
  assign_end_date:"When they finish. EMPTY means the project's own end date.",
  person_weight:"How much of this person goes to this project, as a fraction. A PersonPeriodWeight window replaces it for the months it covers, and an override for all of the person's assignments (PersonPeriodWeightAll) multiplies or replaces whichever of the two applies.",
  parameter:"The setting's name. The application reads these on load.",
  value:"The setting's value. A value that fails coercion is an error — a threshold read as text would silently disable a flag.",
  note:"Free text.",
  reason:"Why the weight differs for this window, e.g. part-time or covering a peak.",
  note_1:"Free text. Carried through export unchanged and never read by the calculation.",
};

/* WHAT EACH COLUMN IS CALLED IN PLAIN WORDS.
 *
 * The tables have always shown the workbook's own column names, and there is a real
 * reason for that: the screen and the file are the same thing, so a name on screen is a
 * name you can find in the spreadsheet, quote in a mail, or search the specification for.
 * That is worth keeping. It is also, on its own, a poor label. `outsourcing_scope_det`,
 * `work_scope_type`, `absorbed_by` and `ref_id` are legible to somebody who wrote the
 * schema and opaque to the person actually filling the plan in, and the meaning was only
 * ever a hover away - which is to say, invisible to anyone who did not know to hover.
 *
 * So each heading now carries BOTH: the plain name first, in the page's own type, and
 * the column name under it in the smaller monospace the rest of the application uses for
 * identifiers. Nothing is hidden and nothing is renamed - the file keeps its columns and
 * every validation message still names them - but a reader who has never seen the schema
 * can now read the table.
 *
 * Kept beside COLUMN_HELP deliberately: a column gets a sentence and a name in the same
 * place, so adding one and forgetting the other takes effort. `test_labels.py` holds the
 * map to being COMPLETE for every column any table puts on screen; a missing entry is a
 * heading that would fall back to the bare identifier, which is the thing this fixes. */
const COLUMN_LABEL = {
  // Project
  project_id:"Project ID", project_name:"Project name", project_type:"Project type",
  project_category:"Product", clinical_phase:"Phase", work_scope_type:"Work scope",
  outsourcing_scope_det:"What is outsourced", EDC_setup:"EDC set up by",
  DataReviewSystem_setup:"Data review system set up by", RBQM_setup:"RBQM set up by",
  DM_conduct:"Data reviewed by", EDC_system:"EDC system",
  DataReviewSystem:"Data review system", RBQM_system:"RBQM system",
  planned_member_count:"Planned team size", start_date:"Starts", end_date:"Ends",
  total_period_months:"Length in months", status:"Status",
  estimation_type:"Figures come from",
  // Milestone
  milestone_name:"Milestone", milestone_date:"Date", milestone_highlight:"Highlight",
  milestone_seq:"Order",
  // ProjectPeriod, and the standards it reads
  period_name:"Period", period_seq:"Order", period_start:"From", period_end:"To",
  period_highlight:"Highlight",
  // PeriodRule (R-70)
  start_milestone:"Starts from milestone", start_offset_days:"± days",
  end_milestone:"Ends on milestone", end_offset_days:"± days",
  same_as_type:"Same rules as type",
  weight:"Period weight", standard_fte:"Standard monthly FTE",
  role_name:"Role", role_factor:"Role factor", absorbed_by:"Picked up by",
  role_note:"Basis for the factor",
  // Person
  person_id:"Person ID", person_name:"Name", department:"Department",
  primary_role:"Usual role", capacity_fte:"Capacity in FTE",
  employment_start:"Joined", employment_end:"Left",
  // Person, as a user of the application (R-84)
  user_id:"User ID (Windows sign-in)", team_name:"Team", team_role:"Team role",
  team_joined:"Joined the team", team_left:"Left the team", user_status:"Activation",
  app_role:"App role", all_projects:"All projects",
  // Assignment, and the override windows under it
  assignment_id:"Assignment ID", assign_start_date:"On the project from",
  assign_end_date:"On the project to", person_weight:"Share of this person",
  weight_override:"Share instead, for these months", reason:"Why",
  multiply_by:"Multiply each weight by", set_to:"Set each weight to",
  // MonthlyEstimate, and the lookups the app shows beside it
  scope:"Figure is for", ref_id:"Belongs to", month:"Month", fte:"Stated FTE",
  automatic_fte:"Calculated FTE", difference:"Difference",
  period:"How this month is worked out", sharers:"Sharing this role",
  // IssueReview (R-62); project_id, month and status are labelled above
  issue:"Issue", gap_fte:"Gap when reviewed", rationale:"Reason",
  reviewed_by:"Confirmed by", reviewed_at:"Reviewed at",
  // Config and Lists
  parameter:"Setting", value:"Value", list_name:"List", note:"Note",
  note_1:"Note 1", note_2:"Note 2", note_3:"Note 3", note_4:"Note 4", note_5:"Note 5",
};
const HELP = {
  rowactions:"<b>Row actions</b><br>Insert a new row directly below this one, or delete this row. "
    + "Both are provisional — 'Leave without change' undoes them.",
  insert:"<b>Insert a row</b><br>Adds a blank row directly below this one, so it lands where you are "
    + "looking rather than at the bottom of the table. A row with no identifier will block the export "
    + "until you fill one in.",
  blankms:"<b>Blank list</b><br>Lays out the standard milestone names for this project with "
    + "their dates left empty, so only the dates have to be typed. Names already listed are "
    + "not repeated, and any you do not need can be deleted. The rows are ordinary rows - "
    + "provisional until Save, like anything else.",
  autoperrule:"<b>Auto derivation</b><br>Works out this project's periods from its milestones "
    + "by the <b>Period derivation rules</b> for its type on General assumptions: each period "
    + "starts and ends at a milestone, plus or minus days. A date whose milestone is not "
    + "recorded follows the neighbouring period; a period with neither of its milestones "
    + "recorded is left out. Every date, and how it was found, is shown before anything is "
    + "written. Each period takes the standard weight for this project's type and phase; they "
    + "are ORDINARY ROWS afterwards - edit any of them, and Save when you are happy.",
  autoperrulenot:"<b>Auto derivation</b> — not yet.<br>None of the milestones the Period "
    + "derivation rules for this project's type count from is recorded for it. Enter one of "
    + "them in the Milestones table beside this one - or change the rules on General "
    + "assumptions.",
  autoper:"<b>Auto derivation</b><br>Builds this project's periods from its milestones, by "
    + "the BUILT-IN rule - its type has no Period derivation rules on General assumptions: Start-up opens the day after Protocol (v1) or a "
    + "month before CTA submission, closes at First SIV or four months later; an interim DB "
    + "lock splits the conduct stretch in two; Close-out (final) starts three months before "
    + "the final DB lock; and an Inspection after that lock opens After Close-out (final). "
    + "Each period takes the standard weight for this project's type and phase. They are "
    + "ORDINARY ROWS afterwards - edit any of them, and Save when you are happy. Needs CTA "
    + "submission and a DB lock (V-16). Every date is shown before anything is written.",
  autopernot:"<b>Auto derivation</b> — not yet.<br>The rule builds a trial's periods from "
    + "its milestones, so it needs two of them before it can say anything: a "
    + "<b>CTA submission</b> date and at least one <b>DB lock</b> (V-16). Enter those in "
    + "the Milestones table beside this one and the button comes to life. 'Blank list' "
    + "there lays out the standard names so only the dates have to be typed.",
  blankper:"<b>Standard periods</b><br>Lays out this project's period names — Planning, "
    + "Develop, Close — with their dates blank and weight 1.00, so only the dates have to "
    + "be typed. There is no derivation for an 'Others' project: the rule for a trial "
    + "hangs on CTA submission and the DB locks, which an internal project does not have. "
    + "Give them dates that run one after another with no gap: a month in no period is "
    + "calculated at weight 1.00 (V-12), and the project's own window is the span its "
    + "periods cover (REQ-CAL-17).",
  fixedrows:"<b>A fixed set of rows</b><br>Configuration settings are read BY NAME, so this "
    + "table's rows cannot be added to or removed - a new row would be read by nothing, and a "
    + "missing one hands that figure to the program's own built-in default without saying so "
    + "(V-30 reports it if a file arrives without one). What you change here is a VALUE: click "
    + "the value cell and type, like any other cell.",
  del:"<b>Delete this row</b><br>Refused if anything still references it, naming what does (V-17). "
    + "A delete is never cascaded. Provisional like any other change — 'Leave without change' puts it back.",
  estman:"<b>Switch to manual estimation</b><br>Stops calculating these months and lets you "
    + "STATE them instead — for when you know better than the assumptions do, which on a "
    + "project part way through you usually do. Switching copies every calculated month "
    + "across first, exactly as it stands, so nothing jumps; you then edit the months you "
    + "know better and leave the rest. It is ALL OF THEM from then on: changing a period "
    + "weight, a role factor or a person's weight will no longer move any of these months. "
    + "The application asks before it does it.",
  estauto:"<b>Switch back to automatic calculation</b><br>DELETES every stated month for this "
    + "one and goes back to the calculation: standard FTE × period weight for the project's "
    + "month, shared out among the people on it by (role factor ÷ sharers) × person weight "
    + "× month coverage. There is nothing to come back to afterwards — the figures are removed, not "
    + "set aside. Provisional until you press Save, like any other change. The application "
    + "asks before it does it.",
  estfill:"<b>Fill the missing months</b><br>Months this covers that carry no stated figure are "
    + "counted as 0.00 and reported by V-31. It happens legitimately — extend the dates and "
    + "the new months have never been stated. This copies the calculated figure into each of "
    + "them, which is what you would otherwise type by hand. Months that already have a "
    + "figure are left alone.",
};

/* A row becomes a RECORD when it carries its sheet's identifier, and not before.
 *
 * This had teeth. A project saved with every field filled in EXCEPT project_id used to be
 * indexed as M.projects[null] - which JavaScript turns into the string key "null". The
 * application then believed in a project called "null": it appeared in the filter, it
 * became the selection, and the row filter `keep.has(r.project_id)` compared the set
 * {"null"} against the row's actual null and missed - so the table the user had just
 * typed into reported "No rows. Use + row to add one." Its milestones and periods went
 * looking for a parent named "null" and found none, and a row added there was stamped
 * with "null" too. The same happened to a person with no person_id, which is why the
 * Assignments table beneath them offered nothing to fill in.
 *
 * So: a row with no identifier is not indexed, is reported, and STAYS ON SCREEN, because
 * it is the row the user is in the middle of repairing. */
const hasKey = (sheet, r) => {
  const k = KEY_COL[sheet];
  if (!k) return true;
  const v = r[k];
  return !(v === null || v === undefined || String(v).trim() === "");
};
function noKey(F, sheet, r, col, owns){
  F.push({sev:"error", rule:"V-08", sheet, row:r.__row,
    msg:`A row on ${sheet} has no ${col}. Nothing can reference it, its ${owns} have `
      + `nothing to attach to, and it would be lost when the file is read back. Fill in `
      + `${col} or delete the row.`});
}

const OWNER = {project_id:"Project", person_id:"Person", assignment_id:"Assignment"};
/* A child table is shown filtered to the parent selected above it. A new row therefore
   has to INHERIT that parent, or it fails the very filter that decides whether it is
   visible - the row exists but can never be seen or filled in. The specification says
   this ("pre-fill the parent key where the table is a child of a selection"); it was
   specified and not implemented. */
const PARENT_OF = {
  Milestone:          () => ["project_id", S.selProj],
  ProjectPeriod:      () => ["project_id", S.selProj],
  Assignment:         () => ["person_id", S.selPers],
  // The override table hangs off the SELECTED assignment, so a row created in it belongs
  // to that assignment - seeding the person's first one would file it under a different
  // project from the one on screen.
  PersonPeriodWeight: () => {
    if (S.selAsg) return ["assignment_id", S.selAsg];
    // From raw, not from M.assignments: the validated array excludes anything still
    // being entered, so on a plan being typed from scratch the only assignment on
    // screen would not be found, and the override would be created parentless.
    const first = S.model.raw.Assignment.find(a => a.person_id === S.selPers && a.assignment_id);
    return ["assignment_id", first ? first.assignment_id : null];
  },
  // An override for every assignment belongs to the person on screen (R-79).
  PersonPeriodWeightAll: () => ["person_id", S.selPers],
  /* A manual figure is shown in a panel that belongs to ONE thing, and which thing
     depends on the tab it was added from. Seeding ref_id alone is not enough here -
     'PRJ-004' and 'ASG-011' mean different things in the same column - so `scope` is
     seeded with it, by NEW_ROW below. */
  MonthlyEstimate: () =>
    S.tab === "t-proj" ? ["ref_id", S.selProj] : ["ref_id", S.selAsg],
};
const REFS = {
  project_id: [["Milestone","project_id"],["ProjectPeriod","project_id"],
               ["Assignment","project_id"],["MonthlyEstimate","ref_id"],
               ["ProjectAccess","project_id"]],
  person_id:  [["Assignment","person_id"],["PersonPeriodWeightAll","person_id"],
               ["ProjectAccess","person_id"]],
  assignment_id: [["PersonPeriodWeight","assignment_id"],["MonthlyEstimate","ref_id"]],
};
/* R-84: rows that GRANT something rather than record it. A rename still carries them
   along (they are in REFS), but they do not hold a delete up: access to a project that
   no longer exists is nothing, and a Manager who may delete the project they created
   could otherwise never get past the grant that creating it made - one only an App admin
   may touch. deleteRow takes them out with the row, in the same provisional change. */
const GRANT_SHEETS = new Set(["ProjectAccess"]);

/** Rows -> objects keyed by header, with per-column coercion. Findings collected. */
function toObjects(sheet, rows, F){
  if (!rows || !rows.length){ return []; }
  const renamed = RENAMED_COLS[sheet] || {}, retired = RETIRED_COLS[sheet] || {};
  const hdr = (rows[0] || []).map(h => {
    const name = txt(h);
    /* A retired column becomes a blank header, which is how this loop already says
       "ignore this column" - so it is dropped before the row objects are built and
       nothing downstream, the export guard included, ever sees it. */
    if (retired[name]){
      F.push({sev:"information", rule:"V-09", sheet, row:1,
        msg:`${sheet}.${name} is no longer part of the schema and has been left out: `
          + `${retired[name]} Saving or exporting writes the workbook in the current layout.`});
      return "";
    }
    if (!renamed[name]) return name;
    F.push({sev:"information", rule:"V-09", sheet, row:1,
      msg:`${sheet}.${name} was renamed to ${renamed[name]}. Its values have been read `
        + `into the new column; save or export to write the workbook out in the current `
        + `layout.`});
    return renamed[name];
  });
  const spec = SHEET_COLS[sheet];
  const out = [];
  for (let r = 1; r < rows.length; r++){
    const raw = rows[r] || [];
    if (raw.every(v => v === null || v === undefined || v === "")) continue;  // blank row: skip
    const o = {__row: r + 1};
    let bad = false;
    hdr.forEach((h, i) => {
      if (!h) return;
      let v = raw[i];
      if (spec.date.includes(h)){
        const d = parseDate(v);
        if (d === undefined){
          F.push({sev:"error", rule:"V-00", sheet, row:r+1,
            msg:`${sheet} row ${r+1}: '${v}' is not a date. Use yyyy-mm-dd, yyyymmdd or a real Excel date — `
              + `a format like 03/04/2026 is ambiguous and is never guessed at.`});
          bad = true; v = null;
        } else v = d;
      } else if (spec.num.includes(h)){
        const n = num(v);
        if (n === undefined){
          F.push({sev:"error", rule:"V-00", sheet, row:r+1,
            msg:`${sheet} row ${r+1}: '${v}' is not a number in column ${h}.`});
          bad = true; v = null;
        } else v = n;
      } else {
        v = (typeof v === "number") ? String(v) : txt(v);
      }
      o[h] = v;
    });
    o.__bad = bad;
    out.push(o);
  }
  return out;
}

