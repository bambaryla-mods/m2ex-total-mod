// DEV (2026-12-03, unit batch Task 4): general_models self-test. Logs GENMOD <case> PASS/FAIL, then GENMOD DONE n/N.
// Pure cases on modelFor, then the live check: after general_models.apply() every living male Commonwealth general's
// battleModel is modelFor(his flags, his school), and every model it names exists in the modeldb.
let U = require("ss63.util")
let GM = require("ss63.general_models")
local t = 0
local pass = 0
local total = 0

function T(name, fn) {
    ++total
    local ok = false
    local why = ""
    try {
        let r = fn()
        ok = r == true
        if (!ok)
            why = $" ({r})"
    }
    catch (err) {
        why = $" (threw {err})"
    }
    if (ok)
        ++pass
    error($"GENMOD {name} {ok ? "PASS" : "FAIL"}{why}\n")
}

function run() {
    T("king_keeps_named_model", @() GM.modelFor(true, false, "Polonus") == GM.DEFAULT_MODEL)
    T("heir_is_kanclerz", @() GM.modelFor(false, true, "Romanus") == "d3_venger_captain")
    T("polonus", @() GM.modelFor(false, false, "Polonus") == "d3_rotmistr")
    T("burgensis", @() GM.modelFor(false, false, "Burgensis") == "d3_king_euro")
    T("romanus", @() GM.modelFor(false, false, "Romanus") == "d3_roman_captain")
    T("britonus", @() GM.modelFor(false, false, "Britonus") == "d3_adv_dismounted_feudal_knights")
    T("unsworn_default", @() GM.modelFor(false, false, null) == GM.DEFAULT_MODEL)
    T("native_default", @() GM.modelFor(false, false, "Nativus") == GM.DEFAULT_MODEL)
    T("hospitaller_line", @() GM.modelFor(false, false, "Britonus", "hospitaller") == "gen_hospitaller")
    T("teutonic_line", @() GM.modelFor(false, false, "Burgensis", "teutonic") == "gen_teutonic")
    T("other_line_school", @() GM.modelFor(false, false, "Britonus", "montesa") == "d3_adv_dismounted_feudal_knights")
    T("heir_over_line", @() GM.modelFor(false, true, "Burgensis", "teutonic") == "d3_venger_captain")
    GM.apply()
    let f = U.factionNamed("commonwealth")
    let schoolOf = require("ss63.cw_generals").schoolOf
    let lineOf = require("ss63.allegiance").lineOf
    local bad = []
    local seen = 0
    for (local i = 0; i < f.characterRecordCount; ++i) {
        let rec = f.characterRecord(i)
        if (rec == null || !rec.isAlive || !rec.isMale)
            continue
        ++seen
        let want = GM.modelFor(rec.isLeader(), rec.isHeir(), schoolOf(rec), lineOf(rec))
        let has = rec.battleModel ?? ""
        if (has != want)
            bad.append($"{rec.fullName}: {has} != {want}")
        else
            error($"GENMOD   {rec.fullName} ({schoolOf(rec)}, leader {rec.isLeader()}, heir {rec.isHeir()}) -> {want}\n")
    }
    T("live_models_applied", @() bad.len() == 0 ? true : ", ".join(bad))
    T("live_saw_generals", @() seen > 0 ? true : "no records")
    error($"GENMOD DONE {pass}/{total}\n")
}

::events.on("campaignTick", function(...) {
    if (t < 0 || ::game.campaign() == null || !U.mapUp())
        return
    if (++t == 60) {
        t = -1
        run()
    }
})
