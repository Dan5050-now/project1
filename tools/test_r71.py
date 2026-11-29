"""One project type using another type's period derivation rules (R-71).

Asked for from the field: some types run through their periods exactly as another does -
'Biosimilar CT (Healthy)' as 'Biosimilar CT (Patient)' - and should use that type's
Period derivation rules rather than a second copy of them that has to be kept the same
by hand.

What is checked, with the fault put back where a guard could pass without working:

  * The column. Schema 18 adds PeriodRule.same_as_type, and the shipped files have
    Healthy FOLLOW Patient - one row, not seven - so a Healthy trial derives exactly as
    the Patient rules say. A schema 17 file still opens, each type with its own rules.
  * Live, not a copy: a change to Patient's rules is a change to Healthy's derivation.
  * The section. 'Rules for <type>: its own / the same as <type>'. The other type's
    lines are shown, not typed into; Override makes one period the type's own, starting
    from the rule it replaces; deleting that puts the other type's rule back. Choosing
    'the same as' removes own rules that say the same and keeps - and names - one that
    differs; choosing 'its own' copies the rules followed, so nothing moves. Only a type
    of the same kind is offered, and never one that follows this type (a circle).
  * Kept. A schema 17 file linked on screen keeps the link through Save, Export and back -
    the file had no such column, and the link would otherwise be dropped without a word.
  * The preview names the type whose rules are used, and the periods that are exceptions.
  * V-41 names a link that cannot be followed - a circle, itself, a type with no rules or
    not in the list, one of the other kind, a second link, milestones on a link row, a
    link on a period's row - and the derivation then does what the message says.
  * The Python reference resolves the same rules and derives the same dates.
  * A blank start has the same default as the template.

    python tools/test_r71.py
"""

import pathlib
import sys
import tempfile
from datetime import date

from openpyxl import load_workbook
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import prap_io                                                          # noqa: E402

APP = (ROOT / "app" / "PRAP.html").as_uri()
CHROME = "/opt/pw-browsers/chromium-1194/chrome-linux/chrome"
FIX = ROOT / "templates" / "PRAP_SourceData_Dummy_10x10_v1.17.xlsx"
OLD = ROOT / "templates" / "PRAP_SourceData_Dummy_10x10_v1.16.xlsx"      # schema 17
TMP = pathlib.Path(tempfile.mkdtemp(prefix="prap_r71_"))
H, P, N = "Biosimilar CT (Healthy)", "Biosimilar CT (Patient)", "NewDrug CT"
ORDER = ["Before-Start-up", "Start-up", "Conduct (interim)", "Close-out (interim)",
         "Conduct (final)", "Close-out (final)", "After Close-out (final)"]

fails = []


def check(ok, label, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'} {label}{'   ' + detail if detail else ''}")
    if not ok:
        fails.append(label)


# A rule as a comparable tuple: which period, whose rule, and what it says.
RULES = """t => (rulesFor(S.model, t) || []).map(r => [r.period_name, r.project_type,
    r.start_milestone || null, r.start_milestone ? (r.start_offset_days ?? 0) : null,
    r.end_milestone || null, r.end_milestone ? (r.end_offset_days ?? 0) : null])
  .sort((a, b) => a[0] < b[0] ? -1 : 1)"""
PLAN = """p => { const M = S.model, d = derivationPlan(M.projects[p], M.milestones[p] || {}, M);
  return d ? {source: d.source, from: d.from || null,
              segs: d.segs.map(g => [g.name, ymd(g.start), ymd(g.end), g.of || null])} : null; }"""


def py_rules(M, t):
    def o(r, mc, oc):
        if not r.get(mc):
            return None
        v = prap_io._as_num(r.get(oc))
        return 0 if v is None else v
    return sorted(([r.get("period_name"), r.get("project_type"), r.get("start_milestone") or None,
                    o(r, "start_milestone", "start_offset_days"), r.get("end_milestone") or None,
                    o(r, "end_milestone", "end_offset_days")]
                   for r in (prap_io.rules_for(M, t) or [])), key=lambda x: x[0])


def py_derive(M, pid):
    proj = M.projects[pid]
    t = proj.get("project_type")
    got = prap_io.derive_by_rule(proj, M.milestones.get(pid, {}), prap_io.rules_for(M, t),
                                 prap_io.period_order(M.lists, t))
    return [[g["period_name"], g["period_start"].isoformat(), g["period_end"].isoformat()]
            for g in (got or [])]


def to_gen(pg, t):
    pg.click("nav button[data-tab='t-gen']")
    pg.wait_for_timeout(700)
    pg.click(f"#t-gen [data-prtype='{t}']")
    pg.wait_for_timeout(600)


def lines(pg):
    return pg.evaluate("""() => [...document.querySelectorAll('#t-gen .prt tbody tr')].map(tr =>
        [tr.querySelector('.pn').childNodes[0].textContent.trim(),
         tr.classList.contains('inh') ? 'theirs' : tr.classList.contains('norule') ? 'none'
           : tr.querySelector('.exc') ? 'own rule' : 'own'])""")


def load(pg, path):
    pg.set_input_files("#picker", str(path))
    pg.wait_for_timeout(3000)


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, headless=True)
    ctx = b.new_context(viewport={"width": 1600, "height": 1000}, accept_downloads=True)
    pg = ctx.new_page()
    pg.set_default_timeout(25000)
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("dialog", lambda d: d.accept())
    pg.goto(APP)
    pg.wait_for_timeout(400)

    # ------------------------------------------------------------------ 1
    print("\n1. the column, and the shipped default")
    load(pg, FIX)
    st = pg.evaluate("""([H, P]) => { const M = S.model;
        return {cols: SHEET_HEADERS.PeriodRule, schema: SCHEMA_EXPECTED, link: M.periodRuleLink,
          rows: M.raw.PeriodRule.filter(r => r.project_type === H).length,
          own: (M.periodRules[H] || []).length,
          v41: M.findings.filter(f => f.rule === 'V-41').length,
          v09: M.findings.filter(f => f.rule === 'V-09').length}; }""", [H, P])
    check(st["cols"][:3] == ["project_type", "same_as_type", "period_name"] and st["schema"] == 18,
          "SCHEMA 18 ADDS PeriodRule.same_as_type, beside the type it qualifies",
          " · ".join(st["cols"][:3]))
    hr, pr = pg.evaluate(RULES, H), pg.evaluate(RULES, P)
    check(st["link"] == {H: P} and st["rows"] == 1 and st["own"] == 0 and len(hr) == 7
          and all(r[1] == P for r in hr) and [r[2:] for r in hr] == [r[2:] for r in pr]
          and st["v41"] == 0 and st["v09"] == 0,
          "THE SHIPPED FILE HAS HEALTHY FOLLOW PATIENT — one row, not seven, and it has "
          "Patient's seven rules", f"{st['rows']} row(s), {len(hr)} rule(s) from {hr[0][1] if hr else '-'}")
    hp = pg.evaluate("""H => Object.keys(S.model.projects).filter(p =>
        S.model.projects[p].project_type === H)""", H)
    d = pg.evaluate(PLAN, hp[0])
    direct = pg.evaluate("""([p, P]) => { const M = S.model, pr = M.projects[p];
        return deriveByRule(pr, M.milestones[p], M.periodRules[P], periodOrder(M, pr.project_type))
          .segs.map(g => [g.name, ymd(g.start), ymd(g.end)]); }""", [hp[0], P])
    check(d and d["source"] == "rules" and d["from"] == P and [s[:3] for s in d["segs"]] == direct
          and all(s[3] == P for s in d["segs"]),
          "and a Healthy trial derives exactly as Patient's rules say — named as theirs",
          f"{hp[0]}: {len(direct)} periods")

    # ------------------------------------------------------------------ 2
    print("\n2. live, not a copy")
    to_gen(pg, P)
    sel = "#t-gen .prt tr:has(th.pn:text-is('Start-up')) td[data-col='start_offset_days']"
    pg.locator(sel).click()
    pg.keyboard.press("Control+A")
    pg.keyboard.type("5")
    pg.keyboard.press("Tab")
    pg.wait_for_timeout(900)
    after = {r[0]: r for r in pg.evaluate(RULES, H)}
    d2 = pg.evaluate(PLAN, hp[0])
    pv1 = pg.evaluate("""p => S.model.milestones[p]['Protocol (v1)'].map(ymd)""", hp[0])
    want = date.fromisoformat(pv1[0]).toordinal() + 5
    su = {s[0]: s for s in d2["segs"]}["Start-up"]
    check(after["Start-up"][3] == 5 and date.fromisoformat(su[1]).toordinal() == want,
          "A CHANGE TO PATIENT'S RULES IS A CHANGE TO HEALTHY'S — Start-up five days after the "
          "protocol, for both", f"Healthy Start-up from {su[1]}")
    to_gen(pg, H)
    shown = pg.evaluate("""() => document.querySelector("#t-gen .prt tr.inh:nth-child(2) td:nth-child(3)").textContent""")
    check(shown == "+5" and all(l[1] == "theirs" for l in lines(pg)),
          "and Healthy's table shows it — every line Patient's, as they stand", shown)
    pg.evaluate("discardEdits()")
    pg.wait_for_timeout(900)

    # ------------------------------------------------------------------ 3
    print("\n3. the section")
    to_gen(pg, H)
    st = pg.evaluate("""() => ({v: el('pruleSame').value,
        opts: [...el('pruleSame').options].map(o => [o.value, o.disabled]),
        cells: document.querySelectorAll('#t-gen .prt tr.inh [contenteditable]').length,
        over: document.querySelectorAll("#t-gen .prt tr.inh [data-act='pruleover']").length})""")
    check(st["v"] == P and [o[0] for o in st["opts"]] == ["", N, P] and st["cells"] == 0
          and st["over"] == 7,
          "'RULES FOR HEALTHY: THE SAME AS PATIENT' — its lines are theirs, not typed into, each "
          "with Override; only clinical types are offered", str([o[0] for o in st["opts"]]))
    to_gen(pg, P)
    st = pg.evaluate("() => [...el('pruleSame').options].map(o => [o.value, o.disabled, o.textContent])")
    check(any(o[0] == H and o[1] and "follows this type" in o[2] for o in st),
          "Patient cannot be set to follow Healthy, which follows it — that would be a circle",
          next((o[2] for o in st if o[0] == H), ""))
    to_gen(pg, "Others")
    st = pg.evaluate("() => [...el('pruleSame').options].map(o => o.value)")
    check(st == ["", N, H, P][:1], "'Others' is offered no clinical type to follow", str(st))

    to_gen(pg, H)
    pg.click("#t-gen [data-act='pruleover'][data-period='Conduct (final)']")
    pg.wait_for_timeout(900)
    st = pg.evaluate("""H => ({focus: document.activeElement.dataset.col,
        own: S.model.raw.PeriodRule.filter(r => r.project_type === H && r.period_name)
          .map(r => [r.period_name, r.end_milestone, r.end_offset_days])})""", H)
    check(st["own"] == [["Conduct (final)", "final DB lock", -92]] and st["focus"] == "end_offset_days",
          "OVERRIDE GIVES ONE PERIOD A RULE OF HEALTHY'S OWN — starting from Patient's, the caret "
          "in its days", str(st))
    pg.keyboard.press("Control+A")
    pg.keyboard.type("-60")
    pg.keyboard.press("Tab")
    pg.wait_for_timeout(900)
    hr = {r[0]: r for r in pg.evaluate(RULES, H)}
    pr = {r[0]: r for r in pg.evaluate(RULES, P)}
    ln = lines(pg)
    check(hr["Conduct (final)"][1] == H and hr["Conduct (final)"][5] == -60
          and pr["Conduct (final)"][5] == -92
          and [l for l in ln if l[1] != "theirs"] == [["Conduct (final)", "own rule"]]
          and sum(1 for l in ln if l[1] == "theirs") == 6,
          "changed there, it is Healthy's alone — Patient's stays −92, and the other six lines "
          "stay Patient's", f"Healthy −60, Patient {pr['Conduct (final)'][5]}")

    pg.evaluate("p => { S.selProj = p; renderAll(); showTab('t-proj'); }", hp[0])
    pg.wait_for_timeout(700)
    pg.click("#t-proj [data-panel='proj-per'] [data-act='autoper']")
    pg.wait_for_timeout(800)
    dv = pg.evaluate("""() => ({cap: el('dvBody').querySelector('.cap').textContent,
        tags: [...document.querySelectorAll('#dvBody .dvt tbody tr')].map(tr =>
          [tr.querySelector('strong').textContent, (tr.querySelector('.dvof') || {}).textContent])})""")
    tags = dict(dv["tags"])
    check(f"the same as {P}" in " ".join(dv["cap"].split())
          and tags.get("Conduct (final)") == "its own rule"
          and tags.get("Start-up") == f"{P}'s rule",
          "THE PREVIEW NAMES WHOSE RULES ARE USED — the same as Patient, Conduct (final) its own",
          str(tags.get("Conduct (final)")))
    pg.click("#dvNo")
    pg.wait_for_timeout(500)
    to_gen(pg, H)
    row = pg.evaluate("""H => S.model.raw.PeriodRule.find(r => r.project_type === H
        && r.period_name === 'Conduct (final)').__row""", H)
    pg.click(f"#t-gen .prt [data-del='PeriodRule'][data-row='{row}']")
    pg.wait_for_timeout(900)
    hr = {r[0]: r for r in pg.evaluate(RULES, H)}
    check(hr["Conduct (final)"][1] == P and hr["Conduct (final)"][5] == -92
          and all(l[1] == "theirs" for l in lines(pg)),
          "deleting Healthy's own rule puts Patient's back", str(hr["Conduct (final)"][1:]))
    pg.evaluate("discardEdits()")
    pg.wait_for_timeout(900)

    # ------------------------------------------------------------------ 4
    print("\n4. switching")
    to_gen(pg, H)
    before = pg.evaluate(PLAN, hp[0])
    pg.select_option("#pruleSame", "")
    pg.wait_for_timeout(1000)
    st = pg.evaluate("""H => ({link: S.model.periodRuleLink[H] || null,
        rows: S.model.raw.PeriodRule.filter(r => r.project_type === H).map(r => r.period_name),
        banner: el('banner').textContent})""", H)
    hr = pg.evaluate(RULES, H)
    after = pg.evaluate(PLAN, hp[0])
    check(st["link"] is None and len(st["rows"]) == 7 and all(st["rows"]) and len(hr) == 7
          and all(r[1] == H for r in hr) and [s[:3] for s in after["segs"]] == [s[:3] for s in before["segs"]]
          and "a copy of the 7" in st["banner"],
          "'ITS OWN' COPIES THE RULES IT FOLLOWED — seven rows of Healthy's own, and not one date "
          "moves", f"{len(st['rows'])} rows")
    pg.evaluate("""H => { const r = S.model.raw.PeriodRule.find(r => r.project_type === H
        && r.period_name === 'Close-out (final)'); r.end_offset_days = 14; rebuild(true); renderKeepingTab(); }""", H)
    pg.wait_for_timeout(700)
    pg.select_option("#pruleSame", P)
    pg.wait_for_timeout(1000)
    st = pg.evaluate("""H => ({link: S.model.periodRuleLink[H] || null,
        own: S.model.raw.PeriodRule.filter(r => r.project_type === H && r.period_name).map(r => r.period_name),
        banner: el('banner').textContent})""", H)
    hr = {r[0]: r for r in pg.evaluate(RULES, H)}
    check(st["link"] == P and st["own"] == ["Close-out (final)"] and hr["Close-out (final)"][1] == H
          and sum(1 for r in hr.values() if r[1] == P) == 6
          and "6 own rule(s) said the same" in st["banner"] and "Close-out (final) differs" in st["banner"],
          "'THE SAME AS PATIENT' REMOVES THE SIX THAT SAID THE SAME — and keeps, and names, the one "
          "that differs", st["banner"][:90])
    pg.evaluate("discardEdits()")
    pg.wait_for_timeout(900)

    # ------------------------------------------------------------------ 5
    print("\n5. standard rules and copies")
    pg.evaluate("""H => { const r = S.model.raw.PeriodRule.find(r => r.project_type === H && !r.period_name);
        S.model.raw.PeriodRule.splice(S.model.raw.PeriodRule.indexOf(r), 1); rebuild(true); renderKeepingTab(); }""", H)
    to_gen(pg, H)
    check(all(l[1] == "none" for l in lines(pg))
          and pg.evaluate("!!document.querySelector(\"#t-gen [data-act='prulestd']\")"),
          "with the link gone Healthy has no rules, and is offered the standard ones")
    pg.click("#t-gen [data-act='prulestd']")
    pg.wait_for_timeout(1000)
    hr = pg.evaluate(RULES, H)
    seedp = pg.evaluate("""P => { const c = SHEET_HEADERS.PeriodRule, at = k => c.indexOf(k);
        return SEED_PRULE.filter(r => r[at('project_type')] === P).map(r => [r[at('period_name')],
          r[at('start_milestone')] || null, r[at('start_milestone')] ? (r[at('start_offset_days')] ?? 0) : null,
          r[at('end_milestone')] || null, r[at('end_milestone')] ? (r[at('end_offset_days')] ?? 0) : null])
          .sort((a, b) => a[0] < b[0] ? -1 : 1); }""", P)
    check(len(hr) == 7 and all(r[1] == H for r in hr) and [[r[0]] + r[2:] for r in hr] == seedp
          and not pg.evaluate("H => !!S.model.periodRuleLink[H]", H),
          "LAYING OUT THE STANDARD RULES WRITES THE ONES THE TEMPLATE HAS HEALTHY FOLLOW — as its "
          "own seven", f"{len(hr)} rules")
    pg.evaluate("discardEdits()")
    load(pg, FIX)               # the link was taken away by hand above: the file afresh
    to_gen(pg, H)
    pg.select_option("#pruleCopy", N)
    pg.wait_for_timeout(1000)
    nr, pr = pg.evaluate(RULES, N), pg.evaluate(RULES, P)
    check(len(nr) == 7 and all(r[1] == N for r in nr) and [r[2:] for r in nr] == [r[2:] for r in pr],
          "a linked type's rules copy as what it is derived by — Patient's, as NewDrug's own")
    pg.evaluate("discardEdits()")
    pg.wait_for_timeout(900)

    # ------------------------------------------------------------------ 6
    print("\n6. saved, from a schema 17 file")
    load(pg, OLD)
    st = pg.evaluate("""H => ({v09: S.model.findings.filter(f => f.rule === 'V-09').map(f => f.msg),
        link: S.model.periodRuleLink, own: (S.model.periodRules[H] || []).length,
        hdr: S.headers.PeriodRule})""", H)
    check(any("schema version 17" in m for m in st["v09"]) and st["link"] == {} and st["own"] == 7,
          "A SCHEMA 17 FILE STILL OPENS — each type with its own rules, the version said",
          (st["v09"] or [""])[0][:70])
    check(st["hdr"][:3] == ["project_type", "same_as_type", "period_name"],
          "and the new column is given a place in it, where the schema puts it", " · ".join(st["hdr"][:3]))
    to_gen(pg, H)
    pg.select_option("#pruleSame", P)
    pg.wait_for_timeout(1000)
    st = pg.evaluate("""H => ({rows: S.model.raw.PeriodRule.filter(r => r.project_type === H)
        .map(r => [r.period_name, r.same_as_type]), banner: el('banner').textContent})""", H)
    check(st["rows"] == [[None, P]] and "7 own rule(s) said the same" in st["banner"],
          "choosing 'the same as Patient' there leaves one row — its seven said the same", str(st["rows"]))
    pg.click("#saveBtn")
    pg.wait_for_timeout(1500)
    with pg.expect_download() as dl:
        pg.click("#exportBtn")
        pg.click("#exportBtn2")
    out = TMP / "linked.xlsx"
    dl.value.save_as(out)
    ws = load_workbook(out, data_only=True)["PeriodRule"]
    hdr = [c.value for c in ws[1]]
    rows = [dict(zip(hdr, r)) for r in ws.iter_rows(min_row=2, values_only=True) if any(r)]
    check("same_as_type" in hdr and [r for r in rows if r.get("project_type") == H]
          == [dict(zip(hdr, [H, P] + [None] * (len(hdr) - 2)))],
          "SAVED AND EXPORTED, THE LINK IS IN THE FILE — a column the file did not have",
          " · ".join(str(h) for h in hdr[:3]))
    load(pg, out)
    check(pg.evaluate("S.model.periodRuleLink") == {H: P} and len(pg.evaluate(RULES, H)) == 7,
          "and read back, Healthy follows Patient")
    lost = pg.evaluate("""H => { const keep = S.headers.PeriodRule;
        S.headers.PeriodRule = keep.filter(h => h !== 'same_as_type');
        const rows = rawToRows('PeriodRule'); S.headers.PeriodRule = keep;
        return rows.slice(1).some(r => r.includes(H) && r.some(v => v === 'Biosimilar CT (Patient)')); }""", H)
    check(not lost, "   (without the column the link would not be written, so the check above can fail)")

    # ------------------------------------------------------------------ 7
    print("\n7. V-41, and what the derivation then does")
    load(pg, FIX)
    st = pg.evaluate("""([H, P, N, h]) => {
        const add = o => { const r = newRow('PeriodRule', o); delete r.__new; };
        add({project_type: P, same_as_type: H});
        add({project_type: 'Others', same_as_type: 'Others'});
        add({project_type: 'Others', same_as_type: N});
        add({project_type: N, same_as_type: 'Biosimilar CT'});
        add({project_type: 'Others', period_name: 'Planning', same_as_type: N, end_milestone: 'CTA submission'});
        add({project_type: N});
        rebuild(true);
        const d = derivationPlan(S.model.projects[h], S.model.milestones[h], S.model);
        return {msgs: S.model.findings.filter(f => f.rule === 'V-41').map(f => f.msg),
                link: S.model.periodRuleLink, src: d && d.source, p: (rulesFor(S.model, P) || []).length}; }""",
                     [H, P, N, hp[0]])
    want = [("comes back round", 2), ("itself", 1), ("a row above already says", 1),
            ("'Biosimilar CT' is not a project type in the list", 1), ("which has no rules", 1),
            ("is for a whole type", 1), ("or, to follow another type's rules", 1)]
    got = {w: sum(1 for m in st["msgs"] if w in m) for w, _ in want}
    check(all(got[w] == n for w, n in want) and len(st["msgs"]) == 8,
          "V-41 NAMES A LINK THAT CANNOT BE FOLLOWED — a circle (both ends), itself, a second "
          "link, a type not listed and with no rules, a link on a period's row, a type with "
          "nothing", f"{len(st['msgs'])} finding(s): {got}")
    check(st["link"] == {N: "Biosimilar CT"} and st["src"] == "built-in" and st["p"] == 7,
          "and does what it says: neither end of the circle is followed — Healthy, with no rules "
          "of its own, falls back to the built-in rule; Patient keeps its own", str(st["link"]))
    load(pg, FIX)               # a rebuild makes new row objects: the file afresh instead
    st = pg.evaluate("""([P, N]) => {
        const add = o => { const r = newRow('PeriodRule', o); delete r.__new; };
        add({project_type: 'Others', same_as_type: P});
        add({project_type: N, same_as_type: P, start_milestone: 'First SIV', end_offset_days: 3});
        rebuild(true);
        return {msgs: S.model.findings.filter(f => f.rule === 'V-41').map(f => f.msg),
                others: rulesFor(S.model, 'Others'), n: (rulesFor(S.model, N) || []).map(r => r.project_type)}; }""",
                     [P, N])
    check(len(st["msgs"]) == 2 and any("none of the periods it has rules for is a period of 'Others'" in m
                                       for m in st["msgs"])
          and any("milestones and days on the same row are ignored" in m for m in st["msgs"])
          and st["others"] is None and set(st["n"]) == {N},
          "a type of the other kind adds nothing, and says so; milestones on a link row are "
          "ignored, and said so", f"{len(st['msgs'])} finding(s)")
    load(pg, FIX)
    check(pg.evaluate("S.model.findings.filter(f => f.rule === 'V-41').length") == 0,
          "   (and with those rows gone, the shipped rules are sound again)")

    # ------------------------------------------------------------------ 8
    print("\n8. the Python reference")
    sheets = prap_io.read_any(FIX)
    M = prap_io.Model(sheets)
    check(py_rules(M, H) == pg.evaluate(RULES, H) and len(py_rules(M, H)) == 7,
          "THE PYTHON REFERENCE RESOLVES THE SAME RULES FOR HEALTHY — Patient's")
    check(all(py_derive(M, pid) == [s[:3] for s in pg.evaluate(PLAN, pid)["segs"]] for pid in hp),
          "and derives the same dates for every Healthy trial", f"{len(hp)} projects")
    own = {"project_type": H, "same_as_type": None, "period_name": "Conduct (final)",
           "start_milestone": None, "start_offset_days": None, "end_milestone": "final DB lock",
           "end_offset_days": -60, "note_1": None}
    sheets = prap_io.read_any(FIX)
    sheets["PeriodRule"].append({**own, "__row": 999})
    M = prap_io.Model(sheets)
    pg.evaluate("o => { const r = newRow('PeriodRule', o); delete r.__new; rebuild(true); }", own)
    check(py_rules(M, H) == pg.evaluate(RULES, H)
          and all(py_derive(M, pid) == [s[:3] for s in pg.evaluate(PLAN, pid)["segs"]] for pid in hp),
          "with one period of Healthy's own, the two still agree, rule for rule and date for date")
    pg.evaluate("discardEdits()")
    pg.wait_for_timeout(600)

    # ------------------------------------------------------------------ 9
    print("\n9. a blank start")
    pg.goto(APP)
    pg.wait_for_timeout(400)
    pg.click("#startBtn")
    pg.wait_for_timeout(1500)
    hr = pg.evaluate(RULES, H)
    check(pg.evaluate("S.model.periodRuleLink") == {H: P} and len(hr) == 7
          and all(r[1] == P for r in hr)
          and pg.evaluate("S.headers.PeriodRule.includes('same_as_type')"),
          "A BLANK START HAS THE TEMPLATE'S DEFAULT — Healthy follows Patient")

    check(not errors, "no uncaught errors in the page", "; ".join(errors[:2]))
    b.close()

print()
print("FAILURES: " + (", ".join(fails) if fails else "none"))
sys.exit(1 if fails else 0)
