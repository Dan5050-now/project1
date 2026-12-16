/* ============================================================ 5. model + validation
   Every rule from spec sheet 04. The load never stops at the first problem: findings
   are collected and shown as one report (REQ-IMP-02).                            */

/* ---------------------------------------------------- the work scope, schema 6 --
   A project's workload depends on how much of the work it keeps: a trial run entirely
   in-house costs this team more than the same trial handed to a CRO. So the two
   standards tables are keyed on the work scope as well as on the type, the phase and
   the period.

   The three functions below are the whole of that rule, and they are together in one
   place on purpose. The scope is consulted from four directions - seeding a derived
   period, calculating a month, checking V-19, checking V-23 - and four copies of a
   fallback are four chances for the number on screen to differ from the number the
   validation was looking at.

       exact row for this project's scope   ->   use it
       no such row, but an EMPTY-scope row  ->   use that; it means "any scope"
       neither                              ->   undefined, and V-19 or V-23 says so

   An empty scope is not a missing value. It is a row that deliberately declines to
   distinguish, which is how a table of 84 useful rows stays 84 rather than becoming
   252 of which two thirds repeat their neighbour. */
const ANY_SCOPE = "";
const scopeOf = row => (row && row.work_scope_type) ? String(row.work_scope_type) : ANY_SCOPE;

/** The standard MONTHLY FTE for this project's own scope, or the any-scope row.
 *
 *  The phase is nulled for a non-clinical type, exactly as stdFactor does it. An
 *  'Others' project carries no phase and the table stores its rows under a null one, so
 *  a stray phase typed onto such a project used to miss the lookup silently. That cost
 *  nothing while this figure only seeded a derived period; since REQ-CAL-19 it is the
 *  magnitude of every figure the project produces, so a missed lookup is the difference
 *  between a real answer and 1.00. */
function stdWeight(M, proj, periodName){
  const ph = CLINICAL_TYPES.has(proj.project_type) ? proj.clinical_phase : null;
  const k = [proj.project_type, ph];
  return M.pws[[...k, scopeOf(proj), periodName]]
      ?? M.pws[[...k, ANY_SCOPE, periodName]];
}

/** The role factor, the same way. 'Others' projects carry no phase, and the table
 *  stores them under a null phase, so the key is built from what the project has. */
function stdFactor(M, proj, periodName, roleName){
  const ph = CLINICAL_TYPES.has(proj.project_type) ? proj.clinical_phase : null;
  const k = [proj.project_type, ph];
  return M.rf[[...k, scopeOf(proj), periodName, roleName]]
      ?? M.rf[[...k, ANY_SCOPE, periodName, roleName]];
}

/** Which absent roles land on this one, if nobody holds them (REQ-CAL-16).
 *  The same two-step as stdFactor: the project's own scope first, then the any-scope
 *  row - so a mapping written once on the baseline covers every scope, exactly as a
 *  factor written once does. */
function absorbedInto(M, proj, periodName, roleName){
  const ph = CLINICAL_TYPES.has(proj.project_type) ? proj.clinical_phase : null;
  const k = [proj.project_type, ph];
  return M.rfAbsorb[[...k, scopeOf(proj), periodName, roleName]]
      ?? M.rfAbsorb[[...k, ANY_SCOPE, periodName, roleName]]
      ?? [];
}

/* ------------------------------------------------ what an error is allowed to do
   Severity says how wrong something is. This says what the application may do about
   it, and they are not the same question. Three answers, because there are three
   genuinely different situations and collapsing any two of them costs something.

   MUST         something is wrong with the ROW IN FRONT OF YOU, and it cannot be kept
                as it stands: an assignment pointing at a project that does not exist,
                a window that ends before it starts, an identifier used twice. Saving it
                would put a record in the file that the file's own rules say cannot be
                there. These REFUSE.

   CONDITIONAL  the row is complete and correct; something it DEPENDS ON is not there.
                A role with no factor in RoleFactor - a standing document, maintained
                separately from the plan and often by somebody else. The figures that
                need it are wrong, which is why these are still errors at full severity,
                but the row is a true statement about the plan and refusing it puts the
                two documents in the wrong order. These ASK: Save names them and the
                user decides, and going ahead is a choice taken knowingly.

   INCOMPLETE   the row is still being BUILT. A clinical trial has no periods until its
                milestones are entered, and its milestones cannot be entered until it is
                saved, because the milestone table hangs off a selected project. These
                report, and say nothing else: asking would put a dialog in front of
                somebody every time they save a project they are half way through
                typing, and the answer would be yes every time. The banner already
                carries them as "still to come", which is what they are.

   Here in the core rather than in the screen that acts on it, because the desktop shell
   and the reference implementations must classify a finding the same way the browser
   does - and because the register in the plan is where a reader looks to find out which
   of their errors will stop them. */
/* V-15 is CONDITIONAL from R-76: a period named as the plan's lists do not name it is a
   period somebody chose to add, and the row is sound - what it lacks is an assumption
   (its standard, its role factors), which is exactly what conditional means.
   V-31 is CONDITIONAL from R-78, which is what the plan always said of it - "not a
   refusal": a month a manual figure lacks is found by the CALCULATION, after the edit or
   the Save that led to it, so it can never refuse one; left at the default it was filed
   under Must fix, which promises a refusal it could not give, and a Save that grew a
   project into such a month went through without a word. As conditional, Save names it
   and asks - and the month it lacks may exist only once that Save has made it, so asking
   is the only honest thing Save can do; Data issues offers to fill it.
   V-32 is INCOMPLETE from R-83, beside V-36. A manual project's stated month with nobody
   on it is the state the project is in once its last person is taken off - which a
   planner does on purpose, to put somebody else on later - and it answers itself the
   moment anybody is assigned to those months. Left at the default it was filed under
   Must fix, whose promise is that "Save is held while one stands": taking the last
   person off a manual project read as refused, when the rule, raised by the calculation
   after the edit, never could refuse anything. As incomplete it is listed under Still
   to come, named once at Save, and never asks. */
/* R-84: the three roles a user can have, and the two states a user can be in. Fixed by
   the application rather than offered as value lists, because each one is a set of rights
   the code grants - a fourth role typed into a list would be a word nothing understood.
   Matched without regard to case or surrounding spaces; anything else is V-44. */
const APP_ROLES = ["App admin", "Manager", "Member (read-only)"];
const USER_STATUSES = ["Active", "Inactivated"];
const canonOf = (list, v) => {
  if (v === null || v === undefined || String(v).trim() === "") return "";
  const t = String(v).trim().toLowerCase();
  return list.find(x => x.toLowerCase() === t) ?? null;
};
/** "App admin" | "Manager" | "Member (read-only)" | "" (none) | null (not a role). */
const appRoleOf = p => canonOf(APP_ROLES, p && p.app_role);
/** "Active" (also for blank) | "Inactivated" | null (neither). */
const userStatusOf = p => { const c = canonOf(USER_STATUSES, p && p.user_status);
                            return c === "" ? "Active" : c; };
/** true | false | null (neither Yes nor No). */
const allProjectsOf = p => { const c = canonOf(["Yes", "No"], p && p.all_projects);
                             return c === "" ? false : c === null ? null : c === "Yes"; };
/** A Windows sign-in as it is compared: trimmed, and without regard to case (Windows
 *  itself does not tell KIM from kim). */
const userKey = v => (v === null || v === undefined) ? "" : String(v).trim().toLowerCase();

const RULE_CLASS = {"V-03":"conditional", "V-23":"conditional", "V-15":"conditional",
                    "V-31":"conditional",
                    "V-12":"incomplete",  "V-16":"incomplete",
                    "V-32":"incomplete",  "V-36":"incomplete"};
function ruleClass(rule){ return RULE_CLASS[rule] || "must"; }
const isErr = f => f.sev === "error" || f.sev === "fatal";
/** True when this finding refuses. Fatal is always must: the workbook could not be
 *  read, so there is nothing to weigh up. */
function refuses(f){ return isErr(f) && ruleClass(f.rule) === "must"; }
/** An error the user may keep, having been asked. */
function conditional(f){ return isErr(f) && ruleClass(f.rule) === "conditional"; }
/** An error about a row that is not finished yet. Reported, never questioned. */
function incomplete(f){ return isErr(f) && ruleClass(f.rule) === "incomplete"; }

/** A project's periods in the order they RUN: by start date, then end date, then
 *  period_seq (R-83). period_seq orders the rows of a table - a period added after the
 *  others is given the next number, whenever it runs - so the order of the dates is not
 *  the order of the numbers, and a check that walked the numbers compared periods that
 *  were never neighbours. With `datedOnly`, the rows carrying both dates, which are the
 *  only ones that can be placed; otherwise every row, an undated one after the dated. */
function periodsByDate(segs, datedOnly = true){
  const t = d => d instanceof Date ? d.getTime() : Infinity;
  return (segs || []).filter(s => !datedOnly
      || (s.period_start instanceof Date && s.period_end instanceof Date))
    .slice().sort((a, b) => (t(a.period_start) - t(b.period_start) || 0)
      || (t(a.period_end) - t(b.period_end) || 0)
      || (num(a.period_seq) ?? 0) - (num(b.period_seq) ?? 0));
}

function buildModel(sheets){
  const F = [];
  // Old sheet names translated to current ones FIRST, before the required-sheet check
  // below - otherwise a workbook one schema old is refused as incomplete for a sheet it
  // does have, under the name it had at the time.
  sheets = renameSheets(sheets, F);
  for (const s of REQUIRED_SHEETS){
    if (sheets[s]) continue;
    /* A sheet added by a later schema is not a reason to refuse a workbook that predates
       it. MonthlyEstimate arrived at schema 9 and holds figures somebody stated by hand;
       a file without it simply has none, which is the ordinary case. Refusing it would
       make every plan written before schema 9 unopenable to gain nothing.
       Every other sheet is still required: they are the plan itself, and a file missing
       one of them is a file the application cannot describe. */
    if (LATER_SHEETS[s]){
      sheets[s] = [SHEET_HEADERS[s].slice()];
      F.push({sev:"information", rule:"V-09", sheet:s, row:"",
        msg:`This workbook has no ${s} sheet, so it carries `
          + (s === "MonthlyEstimate" ? `no manual monthly figures`
             : s === "PeriodRule" ? `no period derivation rules (Auto derivation uses the `
                                    + `built-in rule for clinical trials)`
             : s === "IssueReview" ? `no reviews of months off their standard`
             : s === "PersonPeriodWeightAll" ? `no weight overrides for all of a person's `
                                               + `assignments (each keeps its own weight)`
             : s === "ProjectAccess" ? `no project access granted to anybody (a Manager who `
                                       + `does not manage all projects has none of their own yet)`
                                     : `no default period colours (every period is gray `
                                       + `unless a project chose one)`)
          + ` — which is what a plan written before schema ${LATER_SHEETS[s]} looks like. `
          + `Exporting it again adds the sheet.`});
      continue;
    }
    F.push({sev:"fatal", rule:"V-00", sheet:s, row:"",
      msg:`Sheet '${s}' not found. The workbook must contain all ${REQUIRED_SHEETS.length} sheets — `
        + `compare it against the delivered template.`});
  }
  if (F.some(f => f.sev === "fatal")) return {fatal:true, findings:F};

  const raw = {};
  for (const s of REQUIRED_SHEETS) raw[s] = toObjects(s, sheets[s], F);

  const M = {
    projects:{}, milestones:{}, msHighlight:{}, hlLabels:{}, perHlLabels:{}, periodHl:{}, reviews:{}, periods:{}, people:{}, assignments:[],
    periodRules:{}, periodRuleLink:{},
    ppw:{}, ppwAll:{}, pws:{}, rf:{}, rfRoles:{}, rfAbsorb:{}, lists:{}, config:{}, raw, findings:F,
  };
  for (const r of raw.Lists) if (r.list_name) (M.lists[r.list_name] ||= []).push(r.value);
  for (const r of raw.Config) if (r.parameter) M.config[r.parameter] = r.value;

  const cfg = (k, d) => { const v = num(M.config[k]); return (v === null || v === undefined) ? d : v; };
  M.OVER = cfg("over_allocation_fte", 1.50);
  M.UNDER = cfg("under_allocation_fte", 0.60);
  M.MINM = cfg("under_allocation_min_months", 3);
  M.HOURS = cfg("fte_hours_per_month", 160);
  // The page opens on a year before this month and this many after it (R-84).
  M.HORIZON = cfg("default_horizon_months", 24);
  M.HORIZON_BEFORE = 12;
  M.UNIT = M.config.capacity_unit || "FTE";

  /* V-30: a setting that is not in the file at all.
     Every one of these is read through cfg(), which falls back to the figure below, so
     a missing row breaks nothing - and that is precisely the danger. The delivered
     values happen to EQUAL these defaults, so on a stock file nothing moves and the
     absence is invisible; but a plan whose under-allocation floor had been set to 0.80,
     or whose shared-role division had been turned off to compare with last year, would
     quietly revert the moment its row went missing, with every figure that depends on
     it moving and nothing on screen saying why. The row can go missing by being deleted,
     by being trimmed out of a hand-edited workbook, or by arriving from an older file
     that predates the setting.
     Information rather than a warning: a file without the row is not malformed, and the
     application is doing the only sensible thing with it. What was missing was any
     record of WHICH figure is in force and where it came from. */
  const DEFAULTS = [
    ["over_allocation_fte", 1.50, "the over-allocation threshold"],
    ["under_allocation_fte", 0.60, "the under-allocation floor"],
    ["under_allocation_min_months", 3, "months below the floor before a run is reported"],
    ["fte_hours_per_month", 160, "hours equal to 1.00 FTE"],
    ["default_horizon_months", 24, "months shown after the current month when the dashboard opens"],
    ["capacity_unit", "FTE", "the display unit"],
    ["split_shared_role_fte", 1, "whether a shared role's factor is divided (REQ-CAL-14)"],
    ["absorb_unstaffed_role_factor", 1, "whether an unstaffed role's factor is absorbed (REQ-CAL-16)"],
  ];
  const absent = DEFAULTS.filter(([k]) =>
    M.config[k] === undefined || M.config[k] === null || M.config[k] === "");
  if (absent.length)
    F.push({sev:"information", rule:"V-30", sheet:"Config", row:"",
      msg:`Config has no row for ${absent.map(([k]) => k).join(", ")}. `
        + `The application is using its built-in default${absent.length === 1 ? "" : "s"}: `
        + absent.map(([k, d, what]) => `${k} = ${d} (${what})`).join("; ")
        + `. Nothing is wrong with the file — but the value in force is the program's, `
        + `not the plan's, and the plan no longer records what it was. Add the row back `
        + `to state it explicitly.`});
  /* Whether the role factor is divided between the people sharing a role. On by
     default, and a setting rather than a constant for one reason: it changes every
     figure a shared role ever produced, and somebody comparing this month's report
     with last year's needs to be able to turn it off, see the old number, and know
     that is where the difference came from. */
  M.SPLIT = cfg("split_shared_role_fte", 1) !== 0;
  /* Whether an unstaffed role's factor is absorbed by the role named to cover for it.
     A setting for the same reason SPLIT is one: it moves every figure on a project
     that is not fully staffed, and somebody comparing against last year's report has
     to be able to turn it off and see where the difference came from. */
  M.ABSORB = cfg("absorb_unstaffed_role_factor", 1) !== 0;

  /* ------------------------------------------- manual monthly figures (REQ-CAL-18)
     A project or an assignment whose estimation_type is 'manual' does not have its
     months worked out from the assumptions - somebody has stated them. Indexed here
     by what they are for and which month, so the calculation can ask one question per
     month rather than searching a sheet.

     MANUAL IS ALL-OR-NOTHING for the thing it is set on. Switching to manual copies
     every calculated month across first, so there is never a half-manual run and no
     month has to be marked one way or the other; and the user then edits the months
     they have better knowledge of. A month with no row after that is a figure somebody
     removed, and V-31 says so rather than the application quietly filling it back in. */
  M.manual = {};                               // "project|PRJ-001|2027-03" -> fte
  for (const r of raw.MonthlyEstimate){
    if (!r.scope || !r.ref_id || !r.month) continue;
    const k = `${r.scope}|${r.ref_id}|${r.month}`;
    if (k in M.manual)
      F.push({sev:"error", rule:"V-08", sheet:"MonthlyEstimate", row:r.__row,
        msg:`MonthlyEstimate has more than one figure for ${r.scope} ${r.ref_id} in `
          + `${r.month}. One month can only have one figure.`});
    M.manual[k] = num(r.fte);
  }
  M.isManual = (scope, id) => {
    const row = scope === "project" ? M.projects[id]
              : M.assignments.find(a => a.assignment_id === id)
                || raw.Assignment.find(a => a.assignment_id === id);
    return String((row || {}).estimation_type || "").trim().toLowerCase() === "manual";
  };

  const sv = num(M.config.schema_version);
  if (sv === null) F.push({sev:"warning", rule:"V-09", sheet:"Config", row:"",
    msg:`No schema_version in Config. Treating this file as version 1; columns added since may be missing.`});
  else if (sv !== SCHEMA_EXPECTED) F.push({sev:"warning", rule:"V-09", sheet:"Config", row:"",
    msg:`This file is schema version ${sv}; this application expects version ${SCHEMA_EXPECTED}. `
      + (sv < SCHEMA_EXPECTED ? `Columns added since version ${sv} may be missing.`
                              : `Columns added after version ${SCHEMA_EXPECTED} will be ignored — consider updating the application.`)});

  for (const p of raw.Project){
    if (!hasKey("Project", p)){ noKey(F, "Project", p, "project_id", "milestones and periods"); continue; }
    if (M.projects[p.project_id]) F.push({sev:"error", rule:"V-08", sheet:"Project", row:p.__row,
      msg:`project_id ${p.project_id} appears more than once.`});
    M.projects[p.project_id] = p;
  }
  for (const p of raw.Person){
    if (!hasKey("Person", p)){ noKey(F, "Person", p, "person_id", "assignments"); continue; }
    if (M.people[p.person_id]) F.push({sev:"error", rule:"V-08", sheet:"Person", row:p.__row,
      msg:`person_id ${p.person_id} appears more than once.`});
    M.people[p.person_id] = p;
  }
  for (const m of raw.Milestone){
    if (!m.project_id || !m.milestone_name || !m.milestone_date) continue;   // incomplete
    ((M.milestones[m.project_id] ||= {})[m.milestone_name] ||= []).push(m.milestone_date);
    /* The highlight is kept BESIDE the dates rather than inside them (schema 13).
       M.milestones is name -> dates, and the period derivation, V-14, V-20 and V-21 all
       read it in that shape; widening it to carry a colour would put a presentation
       choice inside the structure the arithmetic depends on, and every one of those
       readers would need changing for a mark that changes no figure. Keyed by name and
       date because that pair is what the timeline draws - the same milestone name can
       appear twice ('Inspection') and the two occurrences may be marked differently. */
    const tok = hlToken(m.milestone_highlight);
    if (tok){
      (M.msHighlight[m.project_id] ||= {})[`${m.milestone_name}|${ymd(m.milestone_date)}`] = tok;
      // What the file CALLS this colour, kept so the legend can say it back. A team that
      // writes 'Highlight (Red) - slipped' has told the reader what red means here, and
      // repeating their own words beats a legend that only says "red".
      M.hlLabels[tok] ||= String(m.milestone_highlight).trim();
    }
  }
  for (const k of Object.keys(M.milestones))
    for (const n of Object.keys(M.milestones[k])) M.milestones[k][n].sort((a,b)=>a-b);

  /* Schema 6: both standards tables are keyed on the WORK SCOPE as well.
     A row whose work_scope_type is EMPTY applies to EVERY scope. That is what keeps the
     tables a size a person can actually fill: PeriodFTEStandard would otherwise need
     one row per scope for every type, phase and period - 252 rows, of which two thirds
     would repeat their neighbour. So a project asks for its own scope first and falls
     back to the empty row, and only the scopes that really change a number need a row.
     The rule lives in stdWeight/stdFactor, once, so the calculation and the two
     validations cannot come to different conclusions about the same project. */
  for (const r of raw.PeriodFTEStandard)
    M.pws[[r.project_type, r.clinical_phase, scopeOf(r), r.period_name]] = num(r.standard_fte);
  for (const r of raw.RoleFactor){
    M.rf[[r.project_type, r.clinical_phase, scopeOf(r), r.period_name, r.role_name]]
      = num(r.role_factor);
    (M.rfRoles[r.project_type] ||= new Set()).add(r.role_name);
    /* Who covers for this role when nobody holds it (REQ-CAL-16). Indexed the other
       way round - by the ABSORBING role - because that is the question the calculation
       asks: standing on the lead data manager, which absent roles land on me? */
    if (r.absorbed_by)
      (M.rfAbsorb[[r.project_type, r.clinical_phase, scopeOf(r), r.period_name,
                   r.absorbed_by]] ||= []).push(r.role_name);
  }

  /* ---- the default colour of each period, for every project (schema 15, R-60) ---
     First row for a name wins; a second is V-39 rather than a silent overwrite. The
     labels go into the same perHlLabels the project-level colours use, so the legend
     names a colour in the file's own words whichever level chose it. */
  for (const r of (raw.PeriodHighlight || [])){
    if (!r.period_name || r.period_name in M.periodHl) continue;
    const tok = hlToken(r.period_highlight);
    M.periodHl[r.period_name] = tok;
    if (tok) M.perHlLabels[tok] ||= String(r.period_highlight).trim();
  }

  /* ---- a manager's reviews of months off their standard (schema 16, R-62) ----
     Keyed project|month|issue; the first row wins. Kept as the RAW row, because the
     dialog edits that row in place and the screen reads its rationale and author. */
  for (const r of (raw.IssueReview || [])){
    if (!r.project_id || !r.month || !r.issue) continue;
    const key = `${r.project_id}|${String(r.month).slice(0, 7)}|${String(r.issue).trim().toLowerCase()}`;
    if (!(key in M.reviews)) M.reviews[key] = r;
  }

  /* ---- how periods are derived, by project type (schema 17, R-70) ----------------
     One rule per type and period; the first row wins and a second is V-41 rather than a
     silent overwrite. A type with rules is derived by them; see derivePeriods().
     A row with a type and NO period names, in same_as_type, the type whose rules this one
     follows (schema 18, R-71) - the first such row for a type is the one followed. */
  for (const r of (raw.PeriodRule || [])){
    if (!r.project_type) continue;
    if (!r.period_name){
      if (r.same_as_type && !(r.project_type in M.periodRuleLink))
        M.periodRuleLink[r.project_type] = r.same_as_type;
      continue;
    }
    const list = (M.periodRules[r.project_type] ||= []);
    if (!list.some(x => x.period_name === r.period_name)) list.push(r);
  }
  /* A link that comes back round - A follows B and B follows A, or A follows itself - has
     no rules at the end of it to follow. Every type ON such a circle is taken off it and
     keeps only its own rules, which is what each of them can still be derived by; V-41
     says so. A type that merely leads INTO a circle keeps its link and follows the type it
     names, whose own rules are then what it gets. */
  M.periodRuleCircle = new Set();
  for (const t of Object.keys(M.periodRuleLink)){
    const seen = new Set([t]);
    for (let u = M.periodRuleLink[t]; u; u = M.periodRuleLink[u]){
      if (u === t){ M.periodRuleCircle.add(t); break; }
      if (seen.has(u)) break;
      seen.add(u);
    }
  }
  for (const t of M.periodRuleCircle) delete M.periodRuleLink[t];

  // ---- periods: use what is in the file; derive where a trial has none -------
  for (const r of raw.ProjectPeriod){
    if (r.__new && !r.period_name) continue;
    (M.periods[r.project_id] ||= []).push(r);
    /* Schema 14: what the file CALLS each period colour, for the legend - the same
       courtesy the milestone legend pays (hlLabels). Kept apart from it, because a team
       may mean one thing by blue on a milestone and another on a period. The colour
       itself is read off the row when the band is drawn; nothing else needs it. */
    const tok = hlToken(r.period_highlight);
    if (tok) M.perHlLabels[tok] ||= String(r.period_highlight).trim();
  }
  for (const [pid, proj] of Object.entries(M.projects)){
    // A type the plan states rules for is derived by them, 'Others' included (R-70).
    const ruled = rulesFor(M, proj.project_type);
    if (!M.periods[pid] && (CLINICAL_TYPES.has(proj.project_type) || ruled)){
      /* One project must not be able to cost the user the whole file.
         The derivation reads dates that a hand-built plan may not carry yet, and until
         now anything it threw escaped buildModel: the load failed outright, with a raw
         JavaScript message that named no project and left nothing on screen to repair.
         The specific cause of that is fixed in 04_derive.js - blank project dates are
         now ordinary - but the shape of the failure is worth closing too, because the
         next unhandled case would present the same way. A project whose periods cannot
         be worked out is a project with no periods, which V-16 already describes; this
         says so loudly, names it, and lets the other 61 projects load. */
      let derived = null;
      try {
        derived = derivePeriods(proj, M.milestones[pid] || {}, M);
      } catch (e){
        F.push({sev:"error", rule:"V-16", sheet:"Project", row:proj.__row,
          msg:`Project ${pid}: its periods could not be derived from its milestones `
            + `(${e && e.message ? e.message : e}). The project is loaded and its rows are `
            + `kept, but it has no periods, so its months are calculated at weight 1.00. `
            + `Enter its periods by hand, or check its milestone dates.`});
      }
      if (derived){
        M.periods[pid] = derived.map(d => ({...d, project_id:pid, __derived:true,
          weight: stdWeight(M, proj, d.period_name) ?? 1.00}));
      } else if (ruled){
        const named = [...new Set(ruled.flatMap(r => [r.start_milestone, r.end_milestone])
          .filter(Boolean))];
        const from = ruleSource(M, proj.project_type);
        F.push({sev:"error", rule:"V-16", sheet:"Project", row:proj.__row,
          msg:`Project ${pid} has no periods and cannot derive them by the rules for `
            + `'${proj.project_type}'${from ? ` (the same as '${from}')` : ""} on General `
            + `assumptions — none of the milestones they `
            + `count from is recorded for it (${named.join(", ") || "they name none"}). `
            + `Add one of those milestones, or enter its periods by hand.`});
      } else {
        F.push({sev:"error", rule:"V-16", sheet:"Project", row:proj.__row,
          msg:`Project ${pid} has no periods and cannot derive them — it is missing CTA submission `
            + `or a DB lock. Enter its periods by hand or add the milestone.`});
      }
    }
  }
  // In the order they run (R-83): anything that reads "the periods in order" means when.
  for (const k of Object.keys(M.periods)) M.periods[k] = periodsByDate(M.periods[k], false);

  validate(M, F);
  recomputeDerived(M, F);
  return M;
}

/** Spec sheet 03, "derived columns — read, do not trust".
 *  The template holds a formula, but an exported or hand-edited file may not, and the
 *  cached result of a formula that was never calculated is empty. So: compare what the
 *  file says (V-13 reports a mismatch), then let the master value win. */
function recomputeDerived(M, F){
  for (const m of M.raw.Milestone){
    const master = (M.projects[m.project_id] || {}).project_name ?? null;
    if (m.project_name && master && m.project_name !== master)
      F.push({sev:"warning", rule:"V-13", sheet:"Milestone", row:m.__row,
        msg:`Milestone row ${m.__row} records project_name '${m.project_name}' but `
          + `${m.project_id} is '${master}'. The master value is used.`});
    m.project_name = master;
  }
  for (const a of M.raw.Assignment) a.person_name = (M.people[a.person_id] || {}).person_name ?? null;
  for (const p of M.raw.Project){
    if (p.start_date && p.end_date)
      p.total_period_months = (p.end_date.getUTCFullYear() - p.start_date.getUTCFullYear()) * 12
        + (p.end_date.getUTCMonth() - p.start_date.getUTCMonth()) + 1;
  }
}

/* The list-typed columns of a project that V-11 checks (R-87: all of them). */
const V11_PROJECT_COLS = [["project_type","project_type"], ["work_scope_type","work_scope_type"],
  ["status","project_status"], ["clinical_phase","clinical_phase"],
  ["EDC_setup","setup_party"], ["DataReviewSystem_setup","setup_party"],
  ["RBQM_setup","setup_party"], ["DM_conduct","setup_party"],
  ["EDC_system","EDC_system"], ["DataReviewSystem","DataReviewSystem"], ["RBQM_system","RBQM_system"]];

/** A project's periods are its ENTERED rows where it has any (R-87): the rules about when
 *  periods run - overlaps, gaps, the milestones the derivation reads - judge what was
 *  entered, and speak about the worked-out periods only where nothing was. */
const periodsEntered = (M, pid) => (M.periods[pid] || []).some(s => !s.__derived);

function validate(M, F){
  const add = (sev, rule, sheet, row, msg) => F.push({sev, rule, sheet, row, msg});

  // V-04, V-05, V-10, V-11, V-19 on projects
  for (const [pid, p] of Object.entries(M.projects)){
    const isCT = CLINICAL_TYPES.has(p.project_type);
    if (p.start_date && p.end_date && p.end_date < p.start_date)
      add("error","V-05","Project",p.__row,
        `Project ${pid}: end_date ${ymd(p.end_date)} is before start_date ${ymd(p.start_date)}.`);
    if (isCT && !p.project_category)
      add("warning","V-04","Project",p.__row,`Project ${pid} is a clinical trial with no product category.`);
    if (isCT && !p.clinical_phase)
      add("error","V-19","Project",p.__row,
        `Project ${pid} is a clinical trial with no clinical_phase, so its periods cannot be weighted.`);
    /* R-87: the FOUR set-up values the rule names - DM_conduct was left out of the check. */
    if (isCT) for (const c of ["EDC_setup","DataReviewSystem_setup","RBQM_setup","DM_conduct"])
      if (p[c] === null) add("warning","V-10","Project",p.__row,`Project ${pid} has no ${c} recorded.`);
    /* R-87: every list-typed column of a project, as the rule says - the set-up columns and
       the three systems were never checked against their lists. */
    for (const [col,list] of V11_PROJECT_COLS){
      const v = p[col];
      if (v && M.lists[list] && !M.lists[list].includes(v))
        add("warning","V-11","Project",p.__row,
          `Project ${pid}: ${col} '${v}' is not a known value. Valid: ${M.lists[list].join(", ")}.`);
    }
    /* V-26: the value schema 6 retired. Reported as itself rather than as a generic
       unknown value, because the remedy is a choice the file cannot make on the user's
       behalf - only they know whether the trial ran in healthy volunteers or in
       patients, and guessing would put a wrong weight on real work. */
    if (RETIRED_TYPES[p.project_type])
      add("error","V-26","Project",p.__row,
        `Project ${pid}: project_type '${p.project_type}' was split in schema 6. Change it to `
        + `${RETIRED_TYPES[p.project_type]} — and change the matching rows on `
        + `PeriodFTEStandard and RoleFactor too.`);
    /* V-25 was here, and is RETIRED at schema 7. It reported a project whose
       outsourcing_type contradicted its work_scope_type - a check that existed only
       because two columns sat on the same axis and just one of them drove the weights.
       outsourcing_scope_det is free text now: there is nothing left to contradict, and
       a rule that can no longer fire is a rule to remove rather than to leave standing
       and unexplained. */
  }

  /* V-37: a highlight nobody can draw. The column takes a value from the Lists sheet and
     the COLOUR WORD in it is what marks the timeline; a value with no colour word in it
     leaves the milestone drawn as it always was, which looks exactly like forgetting to
     mark it. Said out loud, with what the file itself offers, because the remedy is to
     pick one of those - not to learn a fixed vocabulary from a manual. */
  for (const m of (M.raw.Milestone || [])){
    const v = m.milestone_highlight;
    if (v === null || v === undefined || String(v).trim() === "") continue;
    if (hlToken(v)) continue;
    const offered = (M.lists.milestone_highlight || []).join(", ");
    add("warning","V-37","Milestone",m.__row,
      `Project ${m.project_id}: milestone_highlight '${v}' names no colour this application `
      + `can draw, so '${m.milestone_name}' is left unmarked. `
      + (offered ? `Valid: ${offered}.` : `Expected one of: ${HIGHLIGHT_WORDS.join(", ")}.`));
  }

  /* V-38: the same for a period (schema 14). An unreadable value leaves the period drawn
     gray, which is what an unmarked period is - so it would look like nobody had chosen,
     when somebody had. */
  for (const r of (M.raw.ProjectPeriod || [])){
    const v = r.period_highlight;
    if (v === null || v === undefined || String(v).trim() === "") continue;
    if (hlToken(v)) continue;
    const offered = (M.lists.period_highlight || []).join(", ");
    add("warning","V-38","ProjectPeriod",r.__row,
      `Project ${r.project_id}: period_highlight '${v}' names no colour this application `
      + `can draw, so '${r.period_name}' is drawn gray. `
      + (offered ? `Valid: ${offered}.` : `Expected one of: ${HIGHLIGHT_WORDS.join(", ")}.`));
  }

  /* V-39: a default period colour that cannot be applied (schema 15) - a value naming no
     colour, a period name given twice, or a name neither period set knows. Each leaves
     that period gray or on its first row's colour, which looks exactly like a choice
     nobody made, so it is said. Warning, never a refusal: a colour moves no figure. */
  {
    const known = new Set([...(M.lists.period_name_clinical || []),
                           ...(M.lists.period_name_others || [])]);
    const seen = new Set();
    for (const r of (M.raw.PeriodHighlight || [])){
      if (!r.period_name) continue;
      const v = r.period_highlight;
      if (seen.has(r.period_name))
        add("warning","V-39","PeriodHighlight",r.__row,
          `'${r.period_name}' has more than one default colour; the first row is used and `
          + `this one is ignored.`);
      seen.add(r.period_name);
      /* R-87: a period the lists do not name is still a period a project may have (R-76),
         and it is drawn in this colour - only a name no project has is drawn nowhere. */
      if (known.size && !known.has(r.period_name)
          && !Object.values(M.periods).some(ss => ss.some(x => x.period_name === r.period_name)))
        add("warning","V-39","PeriodHighlight",r.__row,
          `'${r.period_name}' is not a period name in either period list, and no project has a `
          + `period of that name, so its colour is never drawn.`);
      if (v !== null && v !== undefined && String(v).trim() !== "" && !hlToken(v)){
        const offered = (M.lists.period_highlight || []).join(", ");
        add("warning","V-39","PeriodHighlight",r.__row,
          `period_highlight '${v}' for '${r.period_name}' names no colour this application `
          + `can draw, so that period is drawn gray. `
          + (offered ? `Valid: ${offered}.` : `Expected one of: ${HIGHLIGHT_WORDS.join(", ")}.`));
      }
    }
  }

  /* V-41: a period derivation rule that cannot do what it says (schema 17, R-70) - given
     twice, for a period its type does not have, for a type the plan does not list,
     counting from a milestone nobody records under that name, or a number of days with no
     milestone to count from; and (schema 18, R-71) a type following another's rules where
     there are none to follow. Each one quietly derives a period differently from what the
     rule-writer meant, or not at all, so it is said. A warning: the rows are kept, and a
     rule moves no figure until Auto derivation is run, or a project has no periods. */
  {
    const seen = new Set(), linked = new Map();
    const types = M.lists.project_type || [], ms = M.lists.milestone_name || [];
    for (const r of (M.raw.PeriodRule || [])){
      if (!r.project_type && !r.period_name && !r.same_as_type) continue;
      /* A LINK (schema 18, R-71): a type, no period, and the type it follows. What can go
         wrong is that there is nothing at the end of it - a type with no rules, a circle,
         a type of the other kind - and the type is then derived by something other than
         what its row says, so each case is named, with what happens instead. */
      if (r.project_type && !r.period_name && r.same_as_type){
        const a = r.project_type, b = r.same_as_type;
        const who = `'${a}' follows the derivation rules of '${b}'`;
        const own = (M.periodRules[a] || []).length;
        const instead = own ? `only its own rules for ${own} period(s) are used`
          : CLINICAL_TYPES.has(a) ? `its trials are derived by the built-in rule`
          : `its projects' periods are not derived`;
        if (linked.has(a)){
          add("warning","V-41","PeriodRule",r.__row, `${who} — but a row above already says `
            + `which type '${a}' follows ('${linked.get(a)}'); that one is used and this row `
            + `is ignored.`);
          continue;
        }
        linked.set(a, b);
        if (types.length && !types.includes(a))
          add("warning","V-41","PeriodRule",r.__row, `${who}: '${a}' is not a project type in `
            + `the list, so no project is derived by it.`);
        if (a === b)
          add("warning","V-41","PeriodRule",r.__row, `${who} — itself, so there is nothing to `
            + `follow and the row is ignored.`);
        else if (M.periodRuleCircle.has(a)){
          const path = [a];
          for (let u = b; u && !path.includes(u); ){
            path.push(u);
            const next = (M.raw.PeriodRule || []).find(x => x.project_type === u
              && !x.period_name && x.same_as_type);
            u = next && next.same_as_type;
          }
          add("warning","V-41","PeriodRule",r.__row, `${who}, which comes back round to `
            + `'${a}' (${path.map(t => `'${t}'`).join(" → ")} → '${a}') — a circle has no rules `
            + `at the end of it, so this link is not followed: ${instead}.`);
        } else {
          if (types.length && !types.includes(b))
            add("warning","V-41","PeriodRule",r.__row, `${who}: '${b}' is not a project type `
              + `in the list.`);
          const theirs = rulesFor(M, b);
          const order = periodOrder(M, a);
          if (!theirs)
            add("warning","V-41","PeriodRule",r.__row, `${who}, which has no rules — so the `
              + `link adds nothing: ${instead}.`);
          else if (!theirs.some(x => order.includes(x.period_name)))
            add("warning","V-41","PeriodRule",r.__row, `${who}, but none of the periods it has `
              + `rules for is a period of '${a}' (${order.join(", ")}) — ${CLINICAL_TYPES.has(a)
                ? "a clinical trial" : "an 'Others' project"} cannot take the other kind's `
              + `periods, so the link adds nothing: ${instead}.`);
        }
        if (r.start_milestone || r.end_milestone || [r.start_offset_days, r.end_offset_days]
              .some(v => v !== null && v !== undefined && v !== ""))
          add("warning","V-41","PeriodRule",r.__row, `${who}; the milestones and days on the `
            + `same row are ignored — a row that names a type to follow holds nothing else. To `
            + `change one period for '${a}', give that period a row of its own.`);
        continue;
      }
      const who = `The derivation rule for ${r.project_type || "(no type)"} / ${r.period_name || "(no period)"}`;
      if (!r.project_type || !r.period_name){
        add("warning","V-41","PeriodRule",r.__row, `${who} needs both a project type and a `
          + `period${r.project_type ? ` — or, to follow another type's rules, that type in `
            + `same_as_type` : ""}; until it has them it derives nothing.`);
        continue;
      }
      if (r.same_as_type)
        add("warning","V-41","PeriodRule",r.__row, `${who}: same_as_type ('${r.same_as_type}') `
          + `is for a whole type, so on a period's row it is ignored and this row's own `
          + `milestones are used. To follow '${r.same_as_type}', give '${r.project_type}' a row `
          + `with no period and '${r.same_as_type}' in same_as_type.`);
      const k = r.project_type + "\u0000" + r.period_name;
      if (seen.has(k))
        add("warning","V-41","PeriodRule",r.__row, `${who} is given more than once; the first `
          + `row is used and this one is ignored.`);
      seen.add(k);
      if (types.length && !types.includes(r.project_type))
        add("warning","V-41","PeriodRule",r.__row, `${who}: '${r.project_type}' is not a project `
          + `type in the list, so no project is derived by it.`);
      else if (!periodOrder(M, r.project_type).includes(r.period_name))
        add("warning","V-41","PeriodRule",r.__row, `${who}: '${r.period_name}' is not one of the `
          + `periods of a ${CLINICAL_TYPES.has(r.project_type) ? "clinical trial" : "'Others' project"} `
          + `(${periodOrder(M, r.project_type).join(", ")}), so a derived period of that name would `
          + `be one the lists do not have (V-15).`);
      for (const [side, mc, oc] of [["start", "start_milestone", "start_offset_days"],
                                    ["end", "end_milestone", "end_offset_days"]]){
        const m = r[mc], o = num(r[oc]);
        if (m && ms.length && !ms.includes(m))
          add("warning","V-41","PeriodRule",r.__row, `${who}: its ${side} counts from '${m}', `
            + `which is not in the milestone list, so it is found only where a project records `
            + `a milestone with exactly that name.`);
        if (!m && o !== null && o !== undefined && o !== 0)
          add("warning","V-41","PeriodRule",r.__row, `${who}: its ${side} is ${o} days from no `
            + `milestone, so the days are ignored — the ${side} follows the `
            + `${side === "start" ? "previous" : "next"} period.`);
        if (o !== null && o !== undefined && Math.round(o) !== o)
          add("warning","V-41","PeriodRule",r.__row, `${who}: ${o} days is not a whole number; `
            + `it is counted as ${Math.round(o)}.`);
      }
    }
  }

  // V-11 / V-20 / V-21 on milestones
  for (const [pid, mm] of Object.entries(M.milestones)){
    for (const [nm, dates] of Object.entries(mm)){
      if (M.lists.milestone_name && !M.lists.milestone_name.includes(nm))
        add("warning","V-11","Milestone","",`Project ${pid}: milestone '${nm}' is not in the standard list.`);
      if (nm !== "Inspection" && dates.length > 1)
        add("warning","V-20","Milestone","",
          `Project ${pid} records '${nm}' ${dates.length} times. Only 'Inspection' is expected to repeat.`);
    }
    const lock = (mm["final DB lock"] || mm["interim DB lock"] || [])[0];
    /* R-87: what the derivation would make of the milestones is said only where it is what
       the project's periods ARE - none entered. Where they are entered, the periods are
       the dates typed, and the milestones are markers on them. */
    const entered = periodsEntered(M, pid);
    if (lock && !entered){
      const early = (mm["Inspection"] || []).filter(d => d <= lock);
      if (early.length) add("information","V-21","Milestone","",
        `Project ${pid}: ${early.length} Inspection date(s) on or before the final DB lock are treated `
        + `as markers inside the existing periods and do not open the final period.`);
    }
    // V-14, documented in the plan from v1.0 and reported from here on: a milestone
    // outside its project's own window, and the boundary milestones out of order. The
    // derivation reads them in sequence, so a swapped pair silently produces periods
    // nobody meant - which is a wrong answer rather than a visible gap.
    const proj = M.projects[pid];
    if (proj && proj.start_date && proj.end_date){
      for (const [nm, dates] of Object.entries(mm)) for (const dt of dates){
        if (dt >= proj.start_date && dt <= proj.end_date) continue;
        // An Inspection after the final DB lock is the one milestone MEANT to sit past
        // the project end: it opens 'After Close-out (final)' and the derivation extends
        // the timeline to reach it (V-21). Calling that 'outside the window' would be wrong.
        if (nm === "Inspection" && lock && dt > lock){
          if (!entered){
            add("information","V-14","Milestone","",
              `Project ${pid}: Inspection on ${ymd(dt)} falls after the project end `
              + `${ymd(proj.end_date)}; the timeline is extended to cover it and `
              + `'After Close-out (final)' runs to that date.`);
            continue;
          }
          const cov = (M.periods[pid] || []).find(x => !x.__derived && x.period_start instanceof Date
            && x.period_end instanceof Date && x.period_start <= dt && dt <= x.period_end);
          add("information","V-14","Milestone","",
            `Project ${pid}: Inspection on ${ymd(dt)} falls after the project end `
            + `${ymd(proj.end_date)} — expected for an inspection after the final DB lock; `
            + (cov ? `it falls in the entered period '${cov.period_name}'.`
                   : `no entered period reaches it, so it is marked past the project's periods.`));
          continue;
        }
        add("warning","V-14","Milestone","",
          `Project ${pid}: '${nm}' on ${ymd(dt)} falls outside the project window `
          + `${ymd(proj.start_date)}..${ymd(proj.end_date)}.`);
      }
    }
    for (const [n1, n2] of MILESTONE_ORDER){
      if (!(mm[n1] && mm[n1].length && mm[n2] && mm[n2].length)) continue;
      const d1 = mm[n1][0], d2 = mm[n2][0];
      if (d2 >= d1) continue;
      // Out of order between milestones the derivation hangs on is an error where the
      // derivation makes the periods; between two markers, or where the periods are
      // entered (R-87), it is a data-entry slip worth listing - the figures do not read it.
      if (!entered && (DERIVATION_MILESTONES.has(n1) || DERIVATION_MILESTONES.has(n2)))
        add("error","V-14","Milestone","",
          `Project ${pid}: '${n2}' (${ymd(d2)}) is before '${n1}' (${ymd(d1)}); its periods are `
          + `worked out from its milestones, in this order, so they would be wrong.`);
      else
        add("warning","V-14","Milestone","",
          `Project ${pid}: '${n2}' (${ymd(d2)}) is before '${n1}' (${ymd(d1)})`
          + (entered ? ` — the project's periods are entered, so no figure reads this order; `
                       + `Auto derivation would.` : `.`));
    }
  }

  // V-06, V-12, V-15, V-18 on periods
  for (const [pid, proj] of Object.entries(M.projects)){
    const segs = M.periods[pid];
    if (!segs || !segs.length){
      if (!F.some(f => f.rule === "V-16" && String(f.msg).includes(pid)))
        add("error","V-12","ProjectPeriod","",`Project ${pid} has no periods.`);
      continue;
    }
    /* The periods General assumptions lists for this kind of project (R-76) - the built-in
       set where the plan lists none - so a name added to that list is a known period. */
    const allowed = periodOrder(M, proj.project_type);
    const names = segs.map(s => s.period_name);
    for (const n of new Set(names)) if (names.filter(x => x === n).length > 1)
      add("error","V-18","ProjectPeriod","",
        `Project ${pid}: period_name '${n}' appears ${names.filter(x=>x===n).length} times; `
        + `(project_id, period_name) must be unique.`);
    /* R-87: since R-83 period_seq orders the rows of a table and nothing else - the periods
       run by their dates - so a number given twice is a warning, not a key to refuse. */
    const seqs = segs.filter(s => !s.__derived).map(s => s.period_seq)
      .filter(v => v !== null && v !== undefined && v !== "");
    const twice = [...new Set(seqs.filter((v, i) => seqs.indexOf(v) !== i))];
    if (twice.length)
      add("warning","V-18","ProjectPeriod","",
        `Project ${pid}: period_seq ${twice.join(", ")} is given to more than one period; it only `
        + `orders the rows in a table - the periods run by their dates - so their order there is `
        + `arbitrary. Renumber them.`);
    for (const s of segs){
      /* A NAME THE LISTS DO NOT HAVE IS KEPT, AND SAID (R-76): a team may add a period of
         its own to a project, and the row is sound. What the name has not got is an
         assumption - no standard, no role factors, both kept under the listed names - so
         its months are worked out at the 1.00 fallback, and that is what is said, once,
         here; V-19 below is for a LISTED period whose standard is missing. Save asks
         before keeping it, and the Data issues tab has it under May keep. */
      const listed = allowed.includes(s.period_name);
      if (!listed){
        const noStd = CLINICAL_TYPES.has(proj.project_type) && proj.clinical_phase
          && stdWeight(M, proj, s.period_name) === undefined;
        add("error","V-15","ProjectPeriod","",
          `Project ${pid} has a period named '${s.period_name}', which is not one of the periods `
          + `of ${CLINICAL_TYPES.has(proj.project_type) ? "a clinical trial" : "an 'Others' project"} `
          + `on General assumptions (${allowed.join(", ")}). It is kept as entered`
          + (noStd ? `; with no standard stated for it, its months are calculated at a standard `
                     + `of 1.00` : "")
          + `. Add the name to the period list - and its standard - if it is a period the plan `
          + `should know.`);
      }
      // Both dates, or there is no order to be wrong (R-87: an empty end read as 0 here,
      // and a period with no end was reported as ending before it started).
      if (s.period_start instanceof Date && s.period_end instanceof Date && s.period_end < s.period_start)
        add("error","V-05","ProjectPeriod","",
          `Project ${pid}: period '${s.period_name}' ends (${ymd(s.period_end)}) before it starts `
          + `(${ymd(s.period_start)}).`);
      /* R-87: a period entered without both dates covers no month - nothing said it. */
      if (!s.__derived && !(s.period_start instanceof Date && s.period_end instanceof Date))
        add("error","V-12","ProjectPeriod","",
          `Project ${pid}: period '${s.period_name}' has no ${s.period_start instanceof Date
            ? "end" : s.period_end instanceof Date ? "start" : "start or end"} date yet, so it `
          + `covers no month — those months are calculated at weight 1.00 until it has both.`);
      if (listed && CLINICAL_TYPES.has(proj.project_type) && proj.clinical_phase &&
          stdWeight(M, proj, s.period_name) === undefined)
        add("error","V-19","PeriodFTEStandard","",
          `Project ${pid}: no standard weight for ${proj.project_type} / ${proj.clinical_phase} / `
          + `${proj.work_scope_type || "any scope"} / ${s.period_name}. Add a row for that scope, `
          + `or one with work_scope_type empty to cover every scope.`);
    }
    /* GAPS AND OVERLAPS ARE READ OFF THE DATES (R-83). They were read in period_seq order,
       so a period added after the others - which is given the next number - was compared
       with the wrong neighbour: Conduct (final) typed last, after the close-outs, was
       "overlapping" the period numbered before it although every date was end to end, the
       Save was refused, and a gap of hundreds of days was reported that did not exist.
       period_seq orders the rows in a table; WHEN a period runs is its dates, and that is
       all the calculation ever reads (periodAt). So the periods are walked by start date,
       each against the one reaching furthest so far - a period inside another overlaps it
       too - and the message names both, with their dates. A row without both dates cannot
       be placed and is left to the rules that ask for them. */
    /* R-87: OVERLAPS AND GAPS ARE JUDGED ON THE DATES ENTERED. Where a project has period
       rows, those are its periods and only they are walked; a row ending before it starts
       is V-05's and is left out of the walk, where it would read as an overlap or a gap
       that is not there. Where it has none, its periods are worked out from its milestones
       - an assumption, not an entry - and where those do not meet it is a WARNING about the
       milestones and the derivation rules, never an overlap to fix in rows nobody typed. */
    const own = segs.some(s => !s.__derived);
    let reach = null;
    for (const s of periodsByDate(segs.filter(x => (own ? !x.__derived : true)
                                                && !(x.period_end < x.period_start)))){
      if (reach){
        const gap = Math.round((s.period_start - reach.period_end) / DAY);
        const both = `'${reach.period_name}' (${ymd(reach.period_start)} to ${ymd(reach.period_end)}) `
          + `and '${s.period_name}' (${ymd(s.period_start)} to ${ymd(s.period_end)})`;
        const shared = Math.min(1 - gap, Math.round((s.period_end - s.period_start) / DAY) + 1);
        if (!own){
          if (gap !== 1) add("warning","V-12","ProjectPeriod","",
            `Project ${pid} has no period rows, and the periods worked out from its milestones `
            + (gap > 1 ? `leave ${gap-1} day(s) between ${both}, calculated at weight 1.00.`
                       : `overlap - ${both} share ${shared} day(s).`)
            + ` Check its milestone dates and the Period derivation rules, or enter its periods `
            + `(Auto derive, then edit them).`);
        }
        else if (gap > 1) add("warning","V-12","ProjectPeriod","",
          `Project ${pid}: ${gap-1} day(s) between ${both} belong to no period. `
          + `Those months are calculated at weight 1.00.`);
        else if (gap < 1) add("error","V-06","ProjectPeriod","",
          `Project ${pid}: periods overlap at ${s.period_name} - ${both} share ${shared} day(s).`);
      }
      if (!reach || s.period_end > reach.period_end) reach = s;
    }
  }

  // V-01, V-02, V-03, V-07, V-08, V-13 on assignments
  const seen = new Set();
  for (const a of M.raw.Assignment){
    // A row the user is still creating is INCOMPLETE, not invalid (spec sheet 07). It
    // starts being checked once it carries an identifier.
    if (a.__new && !a.assignment_id) continue;
    // Saved without one, it is the same broken record as a project without a project_id:
    // no override can attach to it, and it cannot survive a round trip.
    if (!hasKey("Assignment", a)){ noKey(F, "Assignment", a, "assignment_id", "weight overrides"); continue; }
    if (seen.has(a.assignment_id))
      add("error","V-08","Assignment",a.__row,`assignment_id ${a.assignment_id} appears more than once.`);
    seen.add(a.assignment_id);
    const proj = M.projects[a.project_id];
    if (!proj){
      add("error","V-01","Assignment",a.__row,
        `Assignment ${a.assignment_id} refers to project ${a.project_id}, which does not exist.`);
      continue;
    }
    if (!M.people[a.person_id])
      add("error","V-02","Assignment",a.__row,
        `Assignment ${a.assignment_id} refers to person ${a.person_id}, which does not exist.`);
    /* V-03 is the coarse half of the same question V-23 asks precisely: does RoleFactor
       carry this role for this project's TYPE, at all. Worth keeping as well as V-23,
       because it catches a mistyped role name at once, where V-23 only speaks if the
       assignment actually reaches a period and draws FTE.
       It reports; it does not refuse (R-19) - see CONDITIONAL_RULES above. */
    const roles = M.rfRoles[proj.project_type];
    if (!roles || !roles.has(a.role_name))
      add("error","V-03","Assignment",a.__row,
        `Assignment ${a.assignment_id}: role '${a.role_name}' has no RoleFactor row for a project `
        + `of type '${proj.project_type}', so it would be calculated at factor 1.00. Roles defined `
        + `for this type: ${roles ? [...roles].join(", ") : "none"}. The row is kept either way — `
        + `add the assumption when you have it.`);
    if (a.assign_end_date && a.assign_start_date && a.assign_end_date < a.assign_start_date)
      add("error","V-05","Assignment",a.__row,`Assignment ${a.assignment_id}: end before start.`);
    if (proj.end_date && a.assign_end_date && a.assign_end_date > proj.end_date)
      add("warning","V-07","Assignment",a.__row,
        `Assignment ${a.assignment_id} runs to ${ymd(a.assign_end_date)}, after project ${a.project_id} `
        + `ends on ${ymd(proj.end_date)}.`);
    // R-87: and from before it starts - the rule is about both ends; only one was checked.
    if (proj.start_date && a.assign_start_date && a.assign_start_date < proj.start_date)
      add("warning","V-07","Assignment",a.__row,
        `Assignment ${a.assignment_id} starts on ${ymd(a.assign_start_date)}, before project `
        + `${a.project_id} starts on ${ymd(proj.start_date)}; the months before it carry nothing.`);
    const per = M.people[a.person_id];
    /* R-87: the person's own window as well as the project's. Nothing reads the employment
       dates into the figures, so an assignment running past somebody's leaving date goes
       on counting their load after they have gone - said, so it can be ended or handed on. */
    if (per){
      const aEnd = a.assign_end_date || proj.end_date, aStart = a.assign_start_date || proj.start_date;
      if (per.employment_end instanceof Date && aEnd instanceof Date && aEnd > per.employment_end)
        add("warning","V-07","Assignment",a.__row,
          `Assignment ${a.assignment_id} runs to ${ymd(aEnd)}, after ${per.person_name || a.person_id} `
          + `leaves on ${ymd(per.employment_end)}; their load after that is counted all the same. `
          + `End it there, or hand it on.`);
      if (per.employment_start instanceof Date && aStart instanceof Date && aStart < per.employment_start)
        add("warning","V-07","Assignment",a.__row,
          `Assignment ${a.assignment_id} starts on ${ymd(aStart)}, before ${per.person_name || a.person_id} `
          + `joins on ${ymd(per.employment_start)}; their load before that is counted all the same.`);
    }
    if (per && a.person_name && a.person_name !== per.person_name)
      add("warning","V-13","Assignment",a.__row,
        `Assignment ${a.assignment_id} records person_name '${a.person_name}' but ${a.person_id} is `
        + `'${per.person_name}'. The master value is used.`);
    // (recomputeDerived then overwrites it with the master — see spec sheet 03.)
    M.assignments.push(a);
  }

  // V-06 + V-24 on override windows: this is a child table of windows, and one
  // assignment may carry several. Both halves of that need a rule.
  for (const w of M.raw.PersonPeriodWeight){
    if (w.__new && !w.period_start) continue;
    (M.ppw[w.assignment_id] ||= []).push(w);
  }
  for (const [aid, wins] of Object.entries(M.ppw)){
    if (!seen.has(aid)){
      add("error","V-24","PersonPeriodWeight","",
        `${aid}: PersonPeriodWeight refers to an assignment that does not exist; its override is `
        + `silently ignored.`);
      continue;
    }
    wins.sort((a,b) => a.period_start - b.period_start);
    const starts = wins.map(w => +w.period_start);
    if (new Set(starts).size !== starts.length)
      add("error","V-24","PersonPeriodWeight","",
        `${aid}: two override windows share a period_start; (assignment_id, period_start) must be unique.`);
    /* R-87: each window against the one reaching furthest so far, as the periods are
       (R-83) - against only the one before it, a window inside a long earlier one was
       missed when a short one came between them. */
    for (let i = 1, far = wins[0]; i < wins.length; i++){
      if (wins[i].period_start <= far.period_end)
        add("error","V-06","PersonPeriodWeight","",
          `${aid}: override windows overlap — ${ymd(far.period_start)}..${ymd(far.period_end)} `
          + `and ${ymd(wins[i].period_start)}..${ymd(wins[i].period_end)}. Which weight applies in the `
          + `shared months would depend on row order.`);
      if (wins[i].period_end > far.period_end) far = wins[i];
    }
    for (const w of wins)                       // R-87: both dates, as for a period
      if (w.period_start instanceof Date && w.period_end instanceof Date && w.period_end < w.period_start)
        add("error","V-05","PersonPeriodWeight","",`${aid}: override window ends before it starts.`);
  }

  /* ---- V-42 + V-05 + V-06 on overrides for ALL of a person's assignments (R-79) ----
     One row says one thing about one person for a stretch of months - part-time, a leave
     - and the calculation applies it to every assignment the person has in those months,
     ON TOP of whatever weight each would otherwise have: multiply_by scales it, set_to
     replaces it. The row has to say which, of whom, and when, or it cannot be applied at
     all; and two rows of one person covering the same month would make that month's
     weight depend on row order, exactly as two windows of one assignment would (V-06).
     A row the calculation could not apply is not used for anything - which is why each
     of these refuses rather than reports: the assumption would sit in the plan looking
     like it was in force. */
  const ppwAllWho = w => `${w.person_id || "(no person)"}: the override for all assignments`
    + (w.period_start || w.period_end
        ? ` ${w.period_start ? ymd(w.period_start) : "?"}..${w.period_end ? ymd(w.period_end) : "?"}` : "");
  for (const w of (M.raw.PersonPeriodWeightAll || [])){
    if (w.__new && !w.period_start) continue;      // still being typed: checked at Save
    const who = ppwAllWho(w);
    const by = num(w.multiply_by), to = num(w.set_to);
    let ok = true;
    if (!w.person_id || !M.people[w.person_id]){
      add("error","V-42","PersonPeriodWeightAll",w.__row, w.person_id
        ? `${who} names ${w.person_id}, who is not a person in this plan — it applies to nobody.`
        : `${who} names no person — it applies to nobody. Fill in person_id or delete the row.`);
      ok = false;
    }
    if (!w.period_start || !w.period_end){
      add("error","V-42","PersonPeriodWeightAll",w.__row,
        `${who} needs both a first and a last date — without them it covers no month.`);
      ok = false;
    } else if (w.period_end < w.period_start){
      add("error","V-05","PersonPeriodWeightAll",w.__row, `${who} ends before it starts.`);
      ok = false;
    }
    if ((by === null || by === undefined) && (to === null || to === undefined)){
      add("error","V-42","PersonPeriodWeightAll",w.__row,
        `${who} says neither what to multiply each weight by (multiply_by) nor what to set it `
        + `to (set_to), so it changes nothing. Fill in one of the two.`);
      ok = false;
    } else if (by !== null && by !== undefined && to !== null && to !== undefined){
      /* A warning, not a refusal: the row still applies (set_to), and typing the other
         figure first and then clearing the first is the way a row is switched in its
         cells - refusing the half-way step would leave no way through but the dialog. */
      add("warning","V-42","PersonPeriodWeightAll",w.__row,
        `${who} gives both multiply_by (${by}) and set_to (${to}) — only one can apply, `
        + `and set_to is used. Clear the one you did not mean.`);
    }
    if ((by !== null && by !== undefined && by < 0) || (to !== null && to !== undefined && to < 0)){
      add("error","V-42","PersonPeriodWeightAll",w.__row,
        `${who}: a weight cannot be below 0 — ${by !== null && by !== undefined && by < 0
          ? `multiply_by is ${by}` : `set_to is ${to}`} — so it is not applied.`);
      ok = false;
    }
    if (ok) (M.ppwAll[w.person_id] ||= []).push(w);
  }
  for (const [sid, wins] of Object.entries(M.ppwAll)){
    wins.sort((a, b) => a.period_start - b.period_start);
    for (let i = 1, far = wins[0]; i < wins.length; i++){       // R-87: as above
      if (wins[i].period_start <= far.period_end)
        add("error","V-06","PersonPeriodWeightAll",wins[i].__row,
          `${sid}: two overrides for all assignments overlap — `
          + `${ymd(far.period_start)}..${ymd(far.period_end)} and `
          + `${ymd(wins[i].period_start)}..${ymd(wins[i].period_end)}. Which applies in the shared `
          + `months would depend on row order; shorten one, or make them one row.`);
      if (wins[i].period_end > far.period_end) far = wins[i];
    }
  }

  /* ---- V-35: a person cannot be more than one person -------------------
     capacity_fte is how much of ONE PERSON there is, so the only figures it can take
     are between 0.00 and 1.00. 1.00 is somebody full-time; 0.50 is somebody who works
     half a week; 0.00 is somebody who is on the books and not available at all, which
     is a true thing to say about a person on leave and is therefore allowed.

     AN ERROR RATHER THAN A WARNING, and so it refuses. Every other figure in this
     application is a judgement somebody is entitled to make - a period weight, a role
     factor, a stated month - and those report rather than refuse. This one is not a
     judgement: 1.5 people is not a heavier person, it is a number in the wrong unit,
     and the usual cause is hours typed into an FTE column. Refusing it at the cell is
     the only moment at which the person who knows what they meant is still there.

     A FILE THAT ALREADY CONTAINS ONE STILL OPENS. Both the save and the edit check
     compare the count of blocking findings BEFORE and AFTER, so a rule that was
     already broken when the workbook arrived does not lock anybody out of their own
     plan - it is reported, and it blocks only the edits that would make things worse. */
  for (const [sid, p] of Object.entries(M.people)){
    const cap = num(p.capacity_fte);
    if (cap === null || cap === undefined) continue;
    if (cap < 0 || cap > 1)
      add("error","V-35","Person",p.__row,
        `${sid}: capacity ${cap.toFixed(2)} FTE is outside 0.00 to 1.00. capacity_fte is `
        + `how much of ONE PERSON there is, so 1.00 is full-time and 0.50 is half a `
        + `week — there is no such thing as ${cap.toFixed(2)} of a person. `
        + (cap > 1 ? `A figure above 1.00 is usually hours typed into an FTE column: `
                   + `${cap.toFixed(2)} hours a month is ${(cap / (M.HOURS || 160))
                       .toFixed(2)} FTE. `
                   : `A negative capacity has no meaning; 0.00 is somebody who is on the `
                   + `books and not available. `)
        + `Somebody who does the work of two people is TWO ASSIGNMENTS, or a person `
        + `weight above 1.00 on one of them — not a capacity above 1.00.`);
  }

  // V-22: an absolute floor only means something if everyone can reach it
  for (const [sid, p] of Object.entries(M.people)){
    const cap = num(p.capacity_fte);
    if (cap !== null && cap !== undefined && cap >= 0 && cap <= 1 && cap < M.UNDER)
      add("warning","V-22","Person",p.__row,
        `${sid}: capacity ${cap.toFixed(2)} FTE is below the under-allocation floor of `
        + `${M.UNDER.toFixed(2)}, so this person can never clear it however fully they are booked.`);
  }

  /* ---- R-84: the people who use the plan (schema 20) ----------------------------------
     A Person row is also the record of a user: the Windows sign-in the desktop app reads
     (user_id), the team and the role in it, when they joined and left it, whether the user
     is active, the app role, and for a Manager whether they manage every project.
     Who may do what follows from these rows - ui/13i_access.js - so a row that cannot be
     read one way only is refused rather than guessed at:
       V-43  a team that is not on the team_name list. The team decides whose people a
             Manager sees and changes, so a misspelt one would put somebody beyond reach.
       V-44  one sign-in given to two people (an account can only be one person), and an
             app role, activation or all-projects value that is none of the ones there are.
             A role or flag with no sign-in to use it, a sign-in with no role, and the
             all-projects flag on somebody who is not a Manager change nothing - warnings.
       V-05  left the team before joining it.
     ProjectAccess (V-45): a grant must name a project and a person of this plan; a grant
     to somebody who is not a user yet is kept, and said to do nothing until they are. */
  const teams = M.lists.team_name || [];
  const teamSet = new Set(teams.map(v => String(v).trim()));
  const signIns = {};
  for (const [sid, p] of Object.entries(M.people)){
    const tn = p.team_name === null || p.team_name === undefined ? "" : String(p.team_name).trim();
    if (tn && !teamSet.has(tn))
      add("error","V-43","Person",p.__row,
        `${sid}: team '${tn}' is not on the team_name list` + (teams.length
          ? ` — the teams are ${teams.join(", ")}. Choose one of them, or add the team to the `
            + `list on General assumptions first.`
          : `, and there is no team_name list yet. Add the team to Value lists on General `
            + `assumptions first.`));
    if (p.team_joined instanceof Date && p.team_left instanceof Date && p.team_left < p.team_joined)
      add("error","V-05","Person",p.__row,
        `${sid}: left the team (${ymd(p.team_left)}) before joining it (${ymd(p.team_joined)}).`);
    // R-87: the employment dates too - the one pair of a person's dates nothing checked.
    if (p.employment_start instanceof Date && p.employment_end instanceof Date
        && p.employment_end < p.employment_start)
      add("error","V-05","Person",p.__row,
        `${sid}: employment ends (${ymd(p.employment_end)}) before it starts `
        + `(${ymd(p.employment_start)}).`);
    const uk = userKey(p.user_id);
    if (uk) (signIns[uk] ||= []).push(sid);
    const role = appRoleOf(p), st = canonOf(USER_STATUSES, p.user_status), all = allProjectsOf(p);
    if (role === null)
      add("error","V-44","Person",p.__row,
        `${sid}: app role '${p.app_role}' is not one there is — ${APP_ROLES.join(", ")}, or blank `
        + `for no access.`);
    if (st === null)
      add("error","V-44","Person",p.__row,
        `${sid}: activation '${p.user_status}' is neither Active nor Inactivated.`);
    if (all === null)
      add("error","V-44","Person",p.__row,
        `${sid}: all_projects '${p.all_projects}' is neither Yes nor No.`);
    if (!uk && (role || st || all))
      add("warning","V-44","Person",p.__row,
        `${sid}: ${role ? `app role ${role}` : st ? `activation ${st}` : `all projects`} but no `
        + `user ID — nobody signs in as this person, so it gives nobody anything. Fill in their `
        + `Windows sign-in, or clear it.`);
    else if (uk && role === "")
      add("warning","V-44","Person",p.__row,
        `${sid}: user ID ${String(p.user_id).trim()} has no app role, so while access is `
        + `controlled they cannot open the plan.`);
    if (all === true && role && role !== "Manager")
      add("warning","V-44","Person",p.__row,
        `${sid}: all projects is set, but only a Manager uses it — an App admin has every `
        + `project anyway, and a Member reads only theirs.`);
  }
  for (const [uk, sids] of Object.entries(signIns))
    if (sids.length > 1)
      for (const sid of sids.slice(1))
        add("error","V-44","Person",M.people[sid].__row,
          `${sid}: user ID '${String(M.people[sid].user_id).trim()}' is also ${sids[0]}'s — one `
          + `Windows sign-in can only be one person (case does not count: ${uk}).`);
  const grantSeen = new Set();
  for (const g of (M.raw.ProjectAccess || [])){
    if (!g.project_id && !g.person_id) continue;          // an empty row: nothing to grant
    const what = `Access to ${g.project_id || "(no project)"} for ${g.person_id || "(nobody)"}`;
    if (!g.project_id || !M.projects[g.project_id]){
      add("error","V-45","ProjectAccess",g.__row, g.project_id
        ? `${what}: ${g.project_id} is not a project in this plan, so it grants nothing.`
        : `${what}: no project — it grants nothing. Name the project, or delete the row.`);
      continue;
    }
    if (!g.person_id || !M.people[g.person_id]){
      add("error","V-45","ProjectAccess",g.__row, g.person_id
        ? `${what}: ${g.person_id} is not a person in this plan, so it grants nothing.`
        : `${what}: nobody — name the person, or delete the row.`);
      continue;
    }
    const k = `${g.project_id}|${g.person_id}`;
    if (grantSeen.has(k)){
      add("warning","V-45","ProjectAccess",g.__row, `${what} is given twice; once is enough.`);
      continue;
    }
    grantSeen.add(k);
    const pe = M.people[g.person_id];
    if (!userKey(pe.user_id) || !appRoleOf(pe))
      add("warning","V-45","ProjectAccess",g.__row,
        `${what}: ${g.person_id} is not a user yet (${!userKey(pe.user_id) ? "no user ID" : "no app role"}), `
        + `so it does nothing until they are.`);
  }

  /* ---- V-27: the assumption block for this project simply is not there ----
     V-19 is precise: it names the period, and it only looks at periods a project
     actually has. That leaves a gap at both ends. A project whose milestones are
     missing has NO periods, so V-19 does not look at it at all - and a project whose
     (type, phase, scope) combination was never entered in the assumptions is reported
     once per period rather than once, as the one thing that is wrong.

     This asks the blunter question first, on the PROJECT rather than on its periods:
     is there any standard for this project at all. It fires where V-19 cannot, and
     where both can, it says the useful sentence.

     V-28 stood here and asked the same question of the roles on the assignments. It is
     RETIRED at v2.32 - see the note below. */
  for (const [pid, proj] of Object.entries(M.projects)){
    if (!CLINICAL_TYPES.has(proj.project_type)) continue;      // 'Others' take manual weights
    if (!proj.clinical_phase) continue;                        // V-19 has already said so
    const any = (M.lists.period_name_clinical || CLINICAL_PERIODS)
      .some(pn => stdWeight(M, proj, pn) !== undefined);
    if (!any)
      add("error","V-27","PeriodFTEStandard",proj.__row,
        `Project ${pid} is ${proj.project_type} / ${proj.clinical_phase} / `
        + `${proj.work_scope_type || "any scope"}, and PeriodFTEStandard has NO rows for `
        + `that combination at all — not for any period. Every period of this project would `
        + `be weighted 1.00. Add the rows, or add ones with work_scope_type empty to cover `
        + `every scope.`);
  }

  /* V-28 is RETIRED at v2.32, and deliberately not reimplemented at any severity.
     It reported an assignment whose role had no RoleFactor row for the project's
     (project_type, clinical_phase, work_scope_type) at all. Everything it said was
     true. What it did not account for is WHEN it said it: an error refuses the edit
     that raised it (REQ-IMP-09), and unlike V-23 this one did not need the project to
     have any periods, so it fired on a project still being built - one whose milestones
     had not been entered yet, which is exactly when somebody is typing assignments in.
     The user then could not record who is on the project until the assumptions carried
     a factor for their role, which is backwards: the plan is the thing being written,
     and the assumptions are a standing document maintained separately.

     The gap it filled is real and is not being denied - a role with no factor is
     calculated at 1.00. V-03 still refuses a role that is not valid for the project
     type, and V-23 still reports a role with no factor for a period the project spans,
     which is the same finding at the point where it can be acted on. The id is not
     reused. */

  /* V-29: a role that has a factor, that nobody holds, and that nothing covers for.
     The direct consequence of REQ-CAL-16, and the reason it is worth reporting: the
     absorption rule exists because an unstaffed role makes a project look cheaper than
     it is. Where the role names somebody to cover, the figure is corrected. Where it
     names nobody, the same under-estimate is still there and nothing else would say
     so. Information rather than a warning: a project legitimately without a role is
     ordinary, and this is a note about what the figures do not include. */
  if (M.ABSORB) for (const [pid, proj] of Object.entries(M.projects)){
    const ph = CLINICAL_TYPES.has(proj.project_type) ? proj.clinical_phase : null;
    const held = new Set(M.assignments.filter(a => a.project_id === pid)
                                      .map(a => a.role_name));
    if (!held.size) continue;                       // nobody at all: V-36 covers that
    const periods = CLINICAL_TYPES.has(proj.project_type)
      ? (M.lists.period_name_clinical || CLINICAL_PERIODS)
      : (M.lists.period_name_others || OTHER_PERIODS);
    const roles = M.rfRoles[proj.project_type] || new Set();
    for (const role of roles){
      if (held.has(role)) continue;
      const pn = periods.find(x => stdFactor(M, proj, x, role) !== undefined);
      if (pn === undefined) continue;               // no factor: nothing is being lost
      const absorber = M.raw.RoleFactor.find(r =>
        r.role_name === role && r.project_type === proj.project_type && r.absorbed_by);
      if (absorber && held.has(absorber.absorbed_by)) continue;   // covered for
      add("information","V-29","RoleFactor","",
        `Project ${pid} has nobody in the role '${role}', which carries a factor for `
        + `${proj.project_type} / ${ph || "-"} / ${proj.work_scope_type || "any scope"}. `
        + (absorber
            ? `RoleFactor says ${absorber.absorbed_by} would cover it, but nobody holds that `
              + `role here either, so the work is not counted anywhere.`
            : `Nothing on RoleFactor names a role to cover for it, so its share of the work `
              + `is not counted. Set absorbed_by if somebody really picks it up.`));
    }
  }

  /* V-23 is not here any more. It is raised by calculate() - see reportGaps() in
     06_calculate.js - and that is a deliberate move rather than a tidy-up.

     Where it sat, it walked every period of every project an assignment belonged to
     and asked whether a factor existed. Two things were wrong with that. It counted
     combinations no figure ever needed, because an assignment does not necessarily
     reach every period of its project - so a row could be demanded for a period
     nobody was ever booked into. And it ran BEFORE the arithmetic, which made it a
     statement about the DATA: an error about the data refuses the edit that raised it
     (REQ-IMP-09), so a role whose factor had not been entered yet could not be given
     to anybody.

     Raised from the calculation it is the same finding at the same severity, keyed on
     the same composition - project type, clinical phase, work scope, period name,
     role - but only for the lookups a person-month actually made, and it can no
     longer stand between a user and their own rows. */
}

