/* ============================================ 13i. who is using the plan, and what they may do (R-84)

   ASKED FOR FROM THE FIELD: nobody may change the name their work is recorded under - not
   when they sign in, not at any step of a change or a confirmation - so that nobody can
   hide what they did; the identity is the Windows account of the PC; and a User
   management tab assigns, revokes and details who may do what.

   WHO. The desktop application reads the Windows sign-in from the machine it runs on
   (shell/python/server.py) and hands it to the page as S.identity before the plan opens.
   Nothing asks for it and nothing can change it. The PLAN then says who that sign-in is:
   the Person row whose user_id is it (schema 20; case does not count, as it does not on
   Windows). A browser cannot ask Windows anything, so S.identity is null there - see the
   lock below.

   WHAT. Three roles, each a set of rights the code grants (APP_ROLES in core/05_model.js):
     App admin           everything - every project and person, the users and their rights,
                         and General assumptions.
     Manager             the projects an App admin granted them (ProjectAccess) - or every
                         project, and the right to create new ones, with all_projects = Yes -
                         and the people of THEIR OWN TEAM: they add them, change them and
                         remove them, and do not see anybody else's. On their projects they
                         change everything: milestones, periods, the team, the figures, and
                         they confirm or accept the project's issues.
     Member (read-only)  the projects they are assigned to - automatically, the moment a
                         manager puts them on one - and any granted to them; and nothing
                         they can change.
   Everyone also SEES the projects they are on, whatever their role.

   NOBODY TO CONTROL IT, NO CONTROL (asked for as such). While the plan has no ACTIVE App
   admin with a sign-in, there is no access control at all: anyone may do anything,
   including making themselves the App admin. That is the plan before its first admin is
   registered, and it is the way back in when the last one is removed.

   THE RIGHTS IN FORCE ARE THE SAVED ONES. S.acc is worked out when a plan is opened and
   after every Save - never from a change still pending - so an App admin who edits their
   own row does not lose the right to save it half-way through, and nobody gains a right
   by typing one in. A change to users takes effect when it is saved, which is when it is
   also checked: Save refuses a change outside the rights in force, and asks before a save
   that would turn access control on or off, or take the App admin away from whoever is
   saving it.

   WHAT THIS IS NOT. It is enforced by the application, in the application. The plan is a
   file on a shared folder, and whoever can read that folder can open the file with Excel;
   what protects the FILE is the folder's own permissions, which are the company's to set.
   This decides what each person can see and do in the application - and records, under
   the name Windows gives, everything they did. */

S.identity = S.identity ?? null;      // {user, account} from the desktop shell; null in a browser
S.acc = null;                         // the rights in force - accessOf(), at load and at Save

/* Sheets only an App admin changes: General assumptions and the access grants. */
const ADMIN_SHEETS = new Set(["Lists", "Config", "PeriodFTEStandard", "RoleFactor",
                              "PeriodHighlight", "PeriodRule", "ProjectAccess"]);
/* Columns only an App admin changes. The team is fixed for a Manager's people - it is what
   makes them theirs - and the user columns are the access itself. */
const ADMIN_COLS = {Person: new Set(["user_id", "user_status", "app_role", "all_projects",
                                     "team_name"])};
/* The Users table: the person, and the person as a user. */
const USER_COLS = ["person_id", "person_name", "user_id", "team_name", "team_role",
                   "team_joined", "team_left", "user_status", "app_role", "all_projects"];

/** The rights in force for `id` (S.identity) in plan `M`, worked out from its saved rows.
 *  Rows are identified by __row, which survives renames: a project whose identifier is
 *  changed in this session is still the project the rights were granted on. */
function accessOf(M, id){
  const raw = (M && M.raw) || {};
  const people = (raw.Person || []).filter(p => p.person_id && !p.__new);
  const admins = people.filter(p => userKey(p.user_id) && appRoleOf(p) === "App admin"
                                    && userStatusOf(p) === "Active");
  const keys = id ? [userKey(id.user), userKey(id.account)].filter(Boolean) : [];
  const me = keys.length ? people.find(p => keys.includes(userKey(p.user_id))) || null : null;
  const A = {on: admins.length > 0, admins: admins.map(p => p.person_id), identity: id || null,
             me, sid: me ? me.person_id : null,
             role: me ? (appRoleOf(me) || "") : "", status: me ? userStatusOf(me) : "",
             team: me ? String(me.team_name ?? "").trim() : "",
             locked: "", admin: false, manager: false, member: false, allProjects: false,
             projSee: new Set(), projManage: new Set(), persSee: new Set(), persEdit: new Set(),
             baseProj: new Set((raw.Project || []).map(r => r.__row)),
             basePers: new Set((raw.Person || []).map(r => r.__row))};
  if (!A.on){ A.admin = true; return A; }             // nobody to control it: no control
  if (!id){ A.locked = "browser"; return A; }
  if (!me){ A.locked = "unregistered"; return A; }
  if (A.status !== "Active"){ A.locked = "inactive"; return A; }
  if (!A.role){ A.locked = "norole"; return A; }
  if (A.role === "App admin"){ A.admin = true; return A; }
  const assigned = new Set((raw.Assignment || []).filter(a => a.person_id === A.sid)
                                                 .map(a => a.project_id));
  const granted = new Set((raw.ProjectAccess || []).filter(g => g.person_id === A.sid)
                                                    .map(g => g.project_id));
  if (A.role === "Manager"){
    A.manager = true;
    A.allProjects = allProjectsOf(me) === true;
    for (const pr of (raw.Project || [])){
      const manage = A.allProjects || granted.has(pr.project_id);
      if (manage) A.projManage.add(pr.__row);
      if (manage || assigned.has(pr.project_id)) A.projSee.add(pr.__row);
    }
    for (const p of (raw.Person || [])){
      if (p.person_id === A.sid || (A.team && String(p.team_name ?? "").trim() === A.team)){
        A.persSee.add(p.__row); A.persEdit.add(p.__row);
      }
    }
  } else {
    A.member = true;
    for (const pr of (raw.Project || []))
      if (assigned.has(pr.project_id) || granted.has(pr.project_id)) A.projSee.add(pr.__row);
    A.persSee.add(me.__row);
  }
  return A;
}

/** Work the rights out again - at a load and after a Save - and draw what follows. */
function refreshAccess(){
  S.acc = S.model ? accessOf(S.model, S.identity) : null;
  // The name a change is recorded under follows the plan's own record of the sign-in.
  if (S.identity) S.who = whoLabel();
  showAccessState();
}

/** Everything is allowed: an App admin, or a plan with no access control. */
const accFull = () => !S.acc || S.acc.admin;
/** Anything at all may be changed. */
const accMayChange = () => accFull() || (!!S.acc && S.acc.manager);

/* ------------------------------------------------------------- the scope, live

   The sets hold the rows as they were when the rights were worked out; a row added since
   is one this session created, which only somebody allowed to create it can have done. */
function rowByKey(raw, sheet, key, v){
  return (raw[sheet] || []).find(r => r[key] === v) || null;
}
/** May see this project - list it, open its card, read its tab. */
function seeProject(pid, raw){
  if (accFull()) return true;
  const r = rowByKey(raw || S.model.raw, "Project", "project_id", pid);
  if (!r) return true;                                // still being typed
  return S.acc.projSee.has(r.__row) || (!S.acc.baseProj.has(r.__row) && S.acc.allProjects);
}
/** May change this project and everything on it. */
function manageProject(pid, raw){
  if (accFull()) return true;
  if (!S.acc.manager) return false;
  if (S.acc.allProjects) return true;
  const r = rowByKey(raw || S.model.raw, "Project", "project_id", pid);
  return !!r && S.acc.projManage.has(r.__row);
}
/** May see this person - list them, open their card. */
function seePerson(sid, raw){
  if (accFull()) return true;
  const r = rowByKey(raw || S.model.raw, "Person", "person_id", sid);
  if (!r) return false;
  return S.acc.persSee.has(r.__row) || (S.acc.manager && !S.acc.basePers.has(r.__row));
}
/** May change this person's row (a Manager: their own team, and people they added). */
function editPersonRow(r){
  if (accFull()) return true;
  if (!S.acc.manager || !r) return false;
  return S.acc.persEdit.has(r.__row) || !S.acc.basePers.has(r.__row);
}
/** The project a row of `sheet` belongs to: null where it has none yet, undefined where
 *  the sheet is not a project's. */
function rowProject(sheet, r, raw){
  raw = raw || S.model.raw;
  const asg = aid => { const a = rowByKey(raw, "Assignment", "assignment_id", aid);
                       return a ? a.project_id || null : null; };
  switch (sheet){
    case "Project": case "Milestone": case "ProjectPeriod": case "Assignment":
    case "IssueReview": case "ProjectAccess":
      return r.project_id || null;
    case "PersonPeriodWeight": return r.assignment_id ? asg(r.assignment_id) : null;
    case "MonthlyEstimate":
      return !r.ref_id ? null : r.scope === "project" ? r.ref_id : asg(r.ref_id);
  }
  return undefined;
}
/** May change (or delete) this row of `sheet`. */
function mayEditRow(sheet, r, raw){
  if (accFull()) return true;
  if (!S.acc.manager || !r || ADMIN_SHEETS.has(sheet)) return false;
  raw = raw || S.model.raw;
  if (sheet === "Person") return editPersonRow(rowByKey(raw, "Person", "person_id", r.person_id) || r);
  if (sheet === "PersonPeriodWeightAll")
    return !r.person_id || editPersonRow(rowByKey(raw, "Person", "person_id", r.person_id));
  if (sheet === "Project" && !S.acc.baseProj.has(r.__row)) return S.acc.allProjects;   // a new one
  const pid = rowProject(sheet, r, raw);
  if (pid === undefined) return false;
  return pid === null ? true : manageProject(pid, raw);   // no project yet: checked as it gets one
}
/** May change this cell. */
function mayEditCell(sheet, r, col){
  if (accFull()) return true;
  if (!mayEditRow(sheet, r)) return false;
  return !(ADMIN_COLS[sheet] && ADMIN_COLS[sheet].has(col));
}
/** May add a row like `seed` to `sheet` - its parent already on it. */
function mayInsertRow(sheet, seed){
  if (accFull()) return true;
  if (!S.acc.manager || ADMIN_SHEETS.has(sheet)) return false;
  if (sheet === "Project") return S.acc.allProjects;
  if (sheet === "Person") return true;               // into their own team
  if (sheet === "PersonPeriodWeightAll")
    return !seed.person_id || editPersonRow(rowByKey(S.model.raw, "Person", "person_id", seed.person_id));
  if (sheet === "Assignment" && !seed.project_id && seed.person_id)
    return editPersonRow(rowByKey(S.model.raw, "Person", "person_id", seed.person_id));
  const pid = rowProject(sheet, seed);
  return pid === undefined ? false : pid === null ? true : manageProject(pid);
}
/** What a refusal says. */
function accWhy(){
  if (!S.acc) return "";
  if (S.acc.member) return "You are a Member (read-only) of this plan: you can read your projects, "
    + "and change nothing.";
  if (S.acc.manager) return "As a Manager you change your own projects and the people of your "
    + `team${S.acc.team ? ` (${S.acc.team})` : ""}; this belongs to somebody else, or to an App admin.`;
  return "";
}

/* ------------------------------------------------------------- the name on everything */

/** Who is at the keyboard, as everything they do is recorded: the plan's name for the
 *  Windows sign-in and the sign-in itself, or the sign-in alone where the plan has no
 *  record of it. In a browser, the name it was given once (askWho). */
function whoLabel(){
  const id = S.identity;
  if (!id) return S.who && S.who !== "(not stated)" ? S.who : "";
  const sign = id.user || id.account || "";
  const me = S.acc && S.acc.me ? S.acc.me
    : S.model ? (S.model.raw.Person || []).find(p => userKey(p.user_id)
        && [userKey(id.user), userKey(id.account)].includes(userKey(p.user_id))) : null;
  return me && me.person_name ? `${me.person_name} (${sign})` : sign;
}

/* ------------------------------------------------------------- the page, as the rights say

   Every editable cell and every row button carries data-sheet and data-row, so one pass
   over what was just drawn turns off what this user may not change. The guards in
   applyEdit, the row buttons and Save stand behind it: this is what the user SEES, they
   are what holds. */
function accessDom(root){
  if (!root || accFull()) return;
  const raw = S.model.raw;
  const row = (sheet, n) => (raw[sheet] || []).find(x => x.__row === n);
  for (const td of root.querySelectorAll("[data-sheet][data-row][data-col]")){
    const r = row(td.dataset.sheet, +td.dataset.row);
    if (r && mayEditCell(td.dataset.sheet, r, td.dataset.col)) continue;
    td.removeAttribute("contenteditable");
    td.classList.add("acc-ro");
    td.querySelector("[data-rename]")?.remove();
  }
  for (const b of root.querySelectorAll("[data-del]")){
    const r = row(b.dataset.del, +b.dataset.row);
    if (!r || !mayEditRow(b.dataset.del, r)) b.remove();
  }
  for (const b of root.querySelectorAll("[data-ins]"))
    if (!mayInsertRow(b.dataset.ins, accSeed(b.dataset.ins))) b.remove();
  /* Everything else that changes the plan, for a user who may change nothing; and for a
     Manager, what belongs to an App admin or to a project they do not manage. A cell that
     creates a row when typed into stops being one; a control goes. */
  for (const b of root.querySelectorAll(ACC_ACTIONS)){
    if (accMayChange() && accActionOK(b)) continue;
    if (b.isContentEditable || b.hasAttribute("contenteditable")){
      b.removeAttribute("contenteditable"); b.classList.add("acc-ro");
    } else if (b.matches("button, a, input, select, textarea, [role=button]")) b.remove();
    else b.setAttribute("hidden", "");
  }
}
/* The controls that change the plan without being a cell of a row. */
const ACC_ACTIONS = "[data-act=blankms],[data-act=blankper],[data-act=autoper],[data-act=estswitch],"
  + "[data-act=estfill],[data-act=pruleadd],[data-act=prulestd],[data-act=pruleover],"
  + "[data-act=ppwall],[data-act=ppwalledit],[data-team],[data-tmadd],[data-tmdel],[data-tmpick],"
  + "[data-mxadd],[data-revsave],[data-revclear],[data-ressave],[data-cardadd],[data-gapnew],"
  + "[data-mknew],[data-iss-acc],[data-iss-unacc],[data-usr],#revStatus,#revWhy,#resStatus,#resWhy";
/** The parent a new row of `sheet` would be given - PARENT_OF, as the + row button does. */
function accSeed(sheet){
  const seed = {};
  if (PARENT_OF[sheet]){ const [c, v] = PARENT_OF[sheet](); if (v) seed[c] = v; }
  if (sheet === "MonthlyEstimate") seed.scope = S.tab === "t-proj" ? "project" : "assignment";
  return seed;
}
/** For a Manager: whether an action button acts on something of theirs. Read from the
 *  attributes the button already carries; anything not recognisably theirs is not. */
function accActionOK(b){
  if (accFull()) return true;
  if (!S.acc.manager) return false;
  const d = b.dataset, has = a => b.hasAttribute(a);
  if (has("data-usr") || has("data-mxadd") || has("data-mknew") || /^prule/.test(d.act || ""))
    return false;                                              // an App admin's
  if (d.act === "ppwall" || d.act === "ppwalledit")
    return editPersonRow(rowByKey(S.model.raw, "Person", "person_id", d.sid || S.selPers));
  if (has("data-iss-acc") || has("data-iss-unacc")){
    const it = issues().find(x => x.id === (d.issAcc || d.issUnacc));
    if (!it) return false;
    if (it.rec.project.length) return it.rec.project.every(p => manageProject(p));
    return it.rec.person.length > 0 && it.rec.person.every(sid =>
      editPersonRow(rowByKey(S.model.raw, "Person", "person_id", sid)));
  }
  // Inside a dialog: the project it is open on.
  if (b.closest("#teamdlg") && TEAM) return manageProject(TEAM);
  if (b.closest("#resdlg") && RES_AT) return manageProject(RES_AT);
  if (b.closest("#gapdlg") && GAP_AT) return manageProject(GAP_AT.pid);
  const pid = d.pid || d.team || (d.gk ? String(d.gk).split("|")[0] : "")
    || (b.closest("#carddlg") && CARD && CARD.kind === "project" ? CARD.id : "")
    || (S.tab === "t-proj" ? S.selProj : "");
  if (pid && S.model.projects[pid]) return manageProject(pid);
  if (has("data-cardadd") && CARD && CARD.kind === "person")
    return editPersonRow(rowByKey(S.model.raw, "Person", "person_id", CARD.id));
  return false;
}
/** Says no, once, where a change is not this user's to make. True when it said no. */
function accDeny(ok){
  if (ok) return false;
  showBanner("bad", `That is not yours to change. ${accWhy()}`);
  return true;
}

/* ------------------------------------------------------------- Save, and what it checks */

const accSame = (a, b) => {
  const blank = v => v === null || v === undefined || (typeof v === "string" && v.trim() === "");
  if (blank(a) && blank(b)) return true;
  if (a instanceof Date || b instanceof Date)
    return a instanceof Date && b instanceof Date && a.getTime() === b.getTime();
  return a === b || String(a) === String(b);
};

/** Every change waiting to be saved that the rights in force do not allow, said in a line
 *  each. A rename's cascade is the rename's: a row whose only change is the new identifier
 *  of a project, person or assignment that was renamed is not held against anybody. */
function accessViolations(){
  if (accFull() || !S.snapshot || !S.model) return [];
  const B = S.snapshot, A = S.model.raw, out = [];
  if (!accMayChange()) return S.pending.length ? ["You are a Member (read-only) of this plan."] : [];
  const renames = {};
  for (const [sheet, key] of [["Project", "project_id"], ["Person", "person_id"],
                              ["Assignment", "assignment_id"]]){
    const before = new Map((B[sheet] || []).map(r => [r.__row, r[key]]));
    for (const r of (A[sheet] || [])){
      const was = before.get(r.__row);
      if (was !== undefined && was !== r[key] && was !== null) (renames[key] ||= new Map()).set(was, r[key]);
    }
  }
  const cascade = (col, from, to) => {
    const ks = col === "ref_id" ? ["project_id", "assignment_id"] : [col];
    return ks.some(k => renames[k] && renames[k].get(from) === to);
  };
  const label = (sheet, r) => `${sheet} ${r[KEY_COL[sheet]] ?? ""}`.trim();
  const me = S.acc.sid;
  for (const sheet of REQUIRED_SHEETS){
    const hdr = S.headers[sheet] || SHEET_HEADERS[sheet];
    const before = new Map((B[sheet] || []).map(r => [r.__row, r]));
    const after = new Map((A[sheet] || []).map(r => [r.__row, r]));
    for (const [k, r] of after){
      /* A row inserted by the edit that opened this session is in the snapshot already,
         as the blank it was then - it is new all the same. */
      const b0 = before.get(k), b = b0 && !b0.__new ? b0 : null;
      if (!b){
        if (isBlankRow(sheet, r)) continue;
        // A Manager who may create projects is given each one they create (asked for).
        if (sheet === "ProjectAccess" && r.person_id === me && S.acc.allProjects) continue;
        if (!mayEditRow(sheet, r, A) || (sheet === "Project" && !S.acc.allProjects)
            || (sheet === "Person" && String(r.team_name ?? "").trim() !== S.acc.team))
          out.push(`a new row on ${label(sheet, r)}`);
        continue;
      }
      const changed = hdr.filter(c => !accSame(b[c], r[c]) && !cascade(c, b[c], r[c]));
      if (!changed.length) continue;
      if (!mayEditRow(sheet, b, B) || !mayEditRow(sheet, r, A)){
        out.push(`${label(sheet, r)}: ${changed.join(", ")}`);
        continue;
      }
      const locked = changed.filter(c => ADMIN_COLS[sheet] && ADMIN_COLS[sheet].has(c));
      if (locked.length) out.push(`${label(sheet, r)}: ${locked.join(", ")} (an App admin's)`);
    }
    for (const [k, b] of before){
      if (after.has(k)) continue;
      // Access to a project that is deleted goes with it.
      if (sheet === "ProjectAccess" && !rowByKey(A, "Project", "project_id", b.project_id)
          && manageProject(b.project_id, B)) continue;
      if (!mayEditRow(sheet, b, B)) out.push(`deleting ${label(sheet, b)}`);
    }
  }
  return out;
}

/** What the save about to happen does to access control, as questions to ask first. */
function accessSaveQuestions(){
  if (!S.model) return [];
  const now = accessOf(S.model, S.identity), was = S.acc || {on:false};
  const qs = [];
  if (was.on && !now.on)
    qs.push("After this save NO ACTIVE APP ADMIN is left, so access control turns OFF: anyone "
      + "who opens the plan may change anything, until an App admin is registered again.");
  if (now.on && !now.admin && (accFull() || !was.on))
    qs.push(now.locked === "browser"
      ? "After this save access control is ON, and a browser cannot tell who you are: the plan "
        + "will open only in the desktop application, for the users it names."
      : `After this save you will not be an App admin${S.identity ? ` (your Windows sign-in `
        + `is ${S.identity.user || S.identity.account}; no active App admin has it)` : ""}`
        + (now.locked ? ", and you will not be able to open the plan at all." : "."));
  return qs;
}

/** Saved: a Manager who created a project is given it, then the rights are worked out
 *  again from what is now in force. Called by commitSave() before the snapshot goes. */
function accessGrantNew(){
  if (accFull() || !S.acc.manager || !S.acc.allProjects || !S.snapshot) return 0;
  let n = 0;
  for (const r of (S.model.raw.Project || [])){
    if (!r.project_id || r.__new || S.acc.baseProj.has(r.__row)) continue;   // not new, or not yet done
    if ((S.model.raw.ProjectAccess || []).some(g => g.project_id === r.project_id && g.person_id === S.acc.sid))
      continue;
    const g = newRow("ProjectAccess", {project_id: r.project_id, person_id: S.acc.sid,
                                       note_1: `Created by ${whoLabel()}`});
    delete g.__new;
    S.pending.push({at:new Date(), sheet:"ProjectAccess", row:g.__row, col:"(new row)",
                    from:null, to:r.project_id});
    n++;
  }
  return n;
}

/* ------------------------------------------------------------- the lock */

/** Shown instead of the plan to somebody it does not let in. */
function accessLockHTML(){
  const A = S.acc, M = S.model;
  const names = A.admins.map(sid => (M.people[sid] || {}).person_name || sid);
  const sign = A.identity ? (A.identity.user || A.identity.account) : "";
  const why = {
    browser: `<p>This plan's access is controlled, and a web browser cannot tell who is using
      it. Open it with the desktop application (<strong>PM_APP</strong>), which knows who you
      are from your Windows sign-in.</p>`,
    unregistered: `<p>You are signed in to Windows as <strong>${esc(sign)}</strong>, and this
      plan has no user with that sign-in.</p>`,
    inactive: `<p>Your user (<strong>${esc(sign)}</strong>, ${esc(A.me && A.me.person_name || "")})
      is <strong>Inactivated</strong> on this plan.</p>`,
    norole: `<p>Your user (<strong>${esc(sign)}</strong>, ${esc(A.me && A.me.person_name || "")})
      has no app role on this plan.</p>`,
  }[A.locked] || "";
  return `<div class="panel acclock" data-panel="acclock">
    <div class="phead"><h2>This plan is not open to you</h2></div>
    ${why}
    <p>${names.length ? `Ask an App admin of the plan — ${esc(names.join(", "))} — to give you
      access on its <strong>Users</strong> tab.` : ""} Nothing of the plan is shown, and
      nothing in it can be changed from here. Another plan can still be opened.</p></div>`;
}

/** The plan, or the lock, and the Users tab's place in the bar. */
function showAccessState(){
  const nav = document.querySelector('nav button[data-tab="t-users"]');
  const locked = !!(S.acc && S.acc.locked);
  document.body.classList.toggle("acc-locked", locked);
  document.body.classList.toggle("acc-ro", !!(S.acc && !accFull() && !S.acc.manager));
  if (nav) nav.hidden = !S.model;
  const lock = el("acclock");
  if (lock){
    lock.hidden = !locked;
    lock.innerHTML = locked ? accessLockHTML() : "";
  }
  if (el("tabs")) el("tabs").classList.toggle("acc-hide", locked);
  for (const s of document.querySelectorAll("section.tab")) if (locked) s.hidden = true;
  // The desktop shell's own strip says who is signed in, as the plan names them.
  const pw = el("pm-who");
  if (pw && S.identity) pw.textContent = whoLabel() || S.identity.user;
  const badge = el("accWho");
  if (badge){
    const A = S.acc;
    badge.hidden = !S.model || !A || !A.on;
    if (A && A.on){
      badge.textContent = A.locked ? "No access" : `${whoLabel()} · ${A.role}`;
      badge.className = "accwho " + (A.locked ? "lock" : A.admin ? "admin" : A.manager ? "mgr" : "mem");
    }
  }
}

/* ------------------------------------------------------------- the Users tab */

/* The rights, as they are granted - drawn on the tab from this, and read by nothing else:
   the predicates above are what grant them. Kept beside them so the two are changed
   together. */
const RIGHTS = [
  ["See projects", "All", "The ones they manage, are on, or are granted", "The ones they are on, or are granted"],
  ["Create projects", "Yes", "With All projects - and each one they create stays theirs", "—"],
  ["Change and remove projects — milestones, periods, figures", "All", "Their projects", "—"],
  ["Assign people to projects", "All", "On their projects", "—"],
  ["Confirm or accept a project's issues", "All", "On their projects", "—"],
  ["See people", "Everyone", "Their own team, and themselves", "Themselves"],
  ["Add, change and remove people", "Everyone", "Their own team — the team stays theirs", "—"],
  ["Users: sign-in, role, activation, all projects, team, project access", "Yes", "—", "—"],
  ["Change General assumptions", "Yes", "— (read)", "— (read)"],
  ["Export the whole plan (workbook, JSON, results)", "Yes", "—", "—"],
];

let USERS_SEL = null;

function renderUsersTab(){
  const M = S.model, A = S.acc || accessOf(M, S.identity);
  const full = accFull();
  const sign = S.identity ? (S.identity.user || S.identity.account) : "";
  const rows = (M.raw.Person || []).filter(r => full || seePerson(r.person_id) || r.__new);
  const adminNames = A.admins.map(sid => (M.people[sid] || {}).person_name || sid);
  const meRow = A.me;
  const state = A.on
    ? `<span class="accon">Access control is ON</span> — ${adminNames.length === 1
       ? "the active App admin is" : `the ${adminNames.length} active App admins are`}
       ${esc(adminNames.join(", "))}`
    : `<span class="accoff">Access control is OFF</span> — this plan has no active App admin,
       so anyone who opens it may change anything. Register an App admin to turn it on.`;
  const you = S.identity
    ? `You are signed in to Windows as <strong>${esc(sign)}</strong>${meRow
        ? ` — ${esc(meRow.person_name || meRow.person_id)}${A.role ? `, <strong>${esc(A.role)}</strong>` : ", no app role"}${A.status === "Inactivated" ? " (inactivated)" : ""}`
        : `, which no user of this plan has`}. The name is Windows', and every change you
       save is recorded under it.`
    : `This browser cannot tell who you are — Windows sign-ins are read by the desktop
       application. Here, the name you gave once is the one changes are recorded under.`;
  const mine = S.identity && !meRow && full
    ? `<div class="accboot"><label>Which person are you?
         <select id="usrMe"><option value="">— choose —</option>${Object.values(M.people)
           .filter(p => !userKey(p.user_id))
           .map(p => `<option value="${att(p.person_id)}">${esc(p.person_name || p.person_id)} (${esc(p.person_id)})</option>`).join("")}</select></label>
       <button class="btn primary" data-usr="me">Make me the App admin</button>
       <span class="cap">Puts your Windows sign-in on that person, as an active App admin.
         Saved, access control is on.</span></div>`
    : S.identity && meRow && !A.on && full
    ? `<div class="accboot"><button class="btn primary" data-usr="me">Make me the App admin</button>
       <span class="cap">${esc(meRow.person_name || meRow.person_id)} becomes an active App
         admin. Saved, access control is on.</span></div>` : "";

  const grants = new Map();
  for (const g of (M.raw.ProjectAccess || []))
    if (g.person_id && g.project_id) (grants.get(g.person_id) || grants.set(g.person_id, []).get(g.person_id)).push(g.project_id);
  const users = rows.filter(r => userKey(r.user_id) || appRoleOf(r));
  const pname = pid => (M.projects[pid] || {}).project_name || pid;
  const accRows = users.map(r => {
    const role = appRoleOf(r) || "", st = userStatusOf(r), all = allProjectsOf(r) === true;
    const assigned = [...new Set((M.raw.Assignment || []).filter(a => a.person_id === r.person_id)
      .map(a => a.project_id).filter(Boolean))];
    const g = grants.get(r.person_id) || [];
    const reach = role === "App admin" ? "Every project"
      : role === "Manager" && all ? "Every project (All projects)"
      : role ? `${g.length} granted${role === "Member (read-only)" || g.length ? "" : ""}`
        + ` · ${assigned.length} on through assignment` : "—";
    return `<tr data-id="${att(r.person_id)}"><td>${esc(r.person_name || r.person_id)}</td>
      <td class="uid">${esc(r.user_id ?? "")}</td><td>${esc(role || "—")}</td>
      <td><span class="accst ${st === "Active" ? "on" : "off"}">${esc(st || "—")}</span></td>
      <td>${esc(reach)}${g.length ? `<div class="accgr">${g.map(p => `<span class="accchip">${esc(pname(p))}</span>`).join("")}</div>` : ""}</td>
      <td class="acts">${full && role && role !== "App admin" && !(role === "Manager" && all)
          ? `<button class="btn tiny" data-usr="grant" data-sid="${att(r.person_id)}">Projects…</button>` : ""}
        ${full ? (st === "Active"
          ? `<button class="btn tiny danger" data-usr="revoke" data-sid="${att(r.person_id)}">Revoke</button>`
          : `<button class="btn tiny" data-usr="reactivate" data-sid="${att(r.person_id)}">Reactivate</button>`) : ""}</td></tr>`;
  }).join("");

  const rights = `<table class="ct accrights"><thead><tr><th>What</th><th>App admin</th><th>Manager</th>
      <th>Member (read-only)</th></tr></thead><tbody>${RIGHTS.map(([w, a, m, r]) =>
      `<tr><th>${esc(w)}</th><td>${esc(a)}</td><td>${esc(m)}</td><td>${esc(r)}</td></tr>`).join("")}</tbody></table>`;

  el("t-users").innerHTML = `
    <div class="panel" data-panel="users-state">
      <div class="phead"><h2>Users and access</h2>
        <span class="scope k">${users.length} user${users.length === 1 ? "" : "s"}</span></div>
      <p class="accstate">${state}</p>
      <p class="accyou">${you}</p>
      ${mine}
    </div>
    <div class="panel" data-panel="users">
      <div class="phead"><h2>Users</h2>
        <span class="scope k">${rows.length} ${rows.length === 1 ? "person" : "people"}</span></div>
      <p class="cap">Each user is a person of the plan — the same row as on Source data (person).
        <strong>User ID</strong> is their Windows sign-in; <strong>Team</strong> is chosen from the
        team_name list and <strong>Team role</strong> from the team_role list or typed in — both
        lists are on <strong>General assumptions</strong>.${full ? "" : " Only an App admin changes users."}</p>
      ${dataTable("Person", rows, USER_COLS, "person_id", USERS_SEL)}</div>
    <div class="panel" data-panel="users-access">
      <div class="phead"><h2>Access</h2>
        <span class="scope k">who reaches which projects</span></div>
      ${accRows ? `<div class="ctwrap"><table class="ct accusers"><thead><tr><th>Name</th><th>User ID</th>
        <th>App role</th><th>Activation</th><th>Projects</th><th></th></tr></thead>
        <tbody>${accRows}</tbody></table></div>`
        : `<p class="note">Nobody is a user yet. Fill in a person's <strong>User ID</strong> and
           <strong>App role</strong> above.</p>`}
      <p class="note"><strong>Revoke</strong> inactivates a user — their record and their name on
        everything they did stay. A Member sees the projects they are assigned to without being
        granted them.</p></div>
    <div class="panel" data-panel="users-rights">
      <div class="phead"><h2>What each role may do</h2></div>
      <div class="ctwrap">${rights}</div>
      <div class="about"><p>The rights in force are the ones last SAVED: a change to a user
        takes effect when it is saved. While the plan has no active App admin there is no
        access control at all — anyone may do anything, including registering the first App
        admin. This is enforced by the application; the file itself is protected by the
        permissions of the folder it is in.</p></div></div>`;
}

/** The Users tab's buttons. */
function usersAction(b){
  const M = S.model, what = b.dataset.usr, sid = b.dataset.sid;
  if (!accFull()){ showBanner("bad", "Only an App admin changes users."); return; }
  const set = (r, col, v, label) => {
    if (accSame(r[col], v)) return;
    beginEditSession();
    S.pending.push({at:new Date(), sheet:"Person", row:r.__row, col, from:r[col] ?? null, to:v});
    S.editedCells.add(`Person|${r.__row}|${col}`);
    r[col] = v;
  };
  const row = id => (M.raw.Person || []).find(r => r.person_id === id);
  if (what === "me"){
    const pick = el("usrMe") ? el("usrMe").value : (S.acc.me && S.acc.me.person_id);
    const r = row(pick || (S.acc.me && S.acc.me.person_id));
    if (!r || !S.identity){ showBanner("bad", "Choose which person you are first."); return; }
    set(r, "user_id", S.identity.user || S.identity.account);
    set(r, "app_role", "App admin");
    set(r, "user_status", "Active");
    rebuild(true); renderKeepingTab();
    showBanner("", `${r.person_name || r.person_id} is an App admin once you press Save — and access `
      + `control is on from then.`);
    return;
  }
  const r = row(sid);
  if (!r) return;
  if (what === "revoke" || what === "reactivate"){
    set(r, "user_status", what === "revoke" ? "Inactivated" : "Active");
    rebuild(true); renderKeepingTab();
    showBanner("", `${r.person_name || sid} is ${what === "revoke" ? "inactivated" : "active again"} `
      + `once you press Save.`);
    return;
  }
  if (what === "grant") openGrants(sid);
}

/* The projects granted to one user - a list to tick, written as ProjectAccess rows. */
function openGrants(sid){
  let d = el("grantdlg");
  if (!d){
    d = document.createElement("dialog");
    d.id = "grantdlg"; d.className = "dlg";
    document.body.appendChild(d);
  }
  const M = S.model, pe = M.people[sid] || {};
  const have = new Set((M.raw.ProjectAccess || []).filter(g => g.person_id === sid).map(g => g.project_id));
  const list = Object.values(M.projects).sort((a, b) =>
    String(a.project_name || a.project_id).localeCompare(String(b.project_name || b.project_id)));
  d.innerHTML = `<h3>Projects for ${esc(pe.person_name || sid)}</h3>
    <p class="cap">${esc(appRoleOf(pe) || "")}: ${appRoleOf(pe) === "Manager"
      ? "manages the projects ticked." : "reads the projects ticked, and the ones they are assigned to."}</p>
    <div class="grantlist">${list.map(p => `<label><input type="checkbox" value="${att(p.project_id)}"
      ${have.has(p.project_id) ? "checked" : ""}> ${esc(p.project_name || p.project_id)}
      <span class="mono">${esc(p.project_id)}</span></label>`).join("")}</div>
    <div class="foot"><button class="btn" data-grant="cancel">Cancel</button>
      <button class="btn primary" data-grant="ok">Apply</button></div>`;
  d.onclick = e => {
    const b = e.target.closest("[data-grant]");
    if (!b) return;
    if (b.dataset.grant === "ok"){
      const want = new Set([...d.querySelectorAll("input:checked")].map(i => i.value));
      let n = 0;
      const rows = M.raw.ProjectAccess || (M.raw.ProjectAccess = []);
      for (let i = rows.length - 1; i >= 0; i--){
        const g = rows[i];
        if (g.person_id !== sid || want.has(g.project_id)) continue;
        beginEditSession();
        rows.splice(i, 1);
        S.pending.push({at:new Date(), sheet:"ProjectAccess", row:g.__row, col:"(deleted row)",
                        from:g.project_id, to:null});
        n++;
      }
      for (const pid of want){
        if (have.has(pid)) continue;
        beginEditSession();
        const g = newRow("ProjectAccess", {project_id: pid, person_id: sid});
        delete g.__new;
        S.pending.push({at:new Date(), sheet:"ProjectAccess", row:g.__row, col:"(new row)",
                        from:null, to:pid});
        n++;
      }
      if (n){ rebuild(true); renderKeepingTab(); }
      showBanner("", n ? `${n} change${n === 1 ? "" : "s"} to ${pe.person_name || sid}'s projects — `
        + `in force once you press Save.` : "Nothing changed.");
    }
    d.close();
  };
  d.showModal();
}
