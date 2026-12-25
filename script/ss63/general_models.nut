// Per-school battle models of Commonwealth generals (user note docs/superpowers/plans/officer_changes.md, 2026-12-03;
// plan docs/superpowers/plans/2026-12-03-unit-batch.md Task 4, ruling 10).
//   King (faction leader)      -> DEFAULT_MODEL = the named-character model of descr_character (hetman_captain)
//   Kanclerz (the faction heir) -> d3_venger_captain
//   Polonus d3_rotmistr, Burgensis d3_king_euro, Romanus d3_roman_captain, Britonus d3_adv_dismounted_feudal_knights;
//   any other allegiance (Renaissance, Nativus, Apostate, Hunter) or unsworn -> DEFAULT_MODEL.
//   Never write "" to clear an override (2026-12-12): the engine stores it as a model with an empty name instead of
//   "none", cannot build the general ("No model for officer type  for unit type ...") and crashes in a night battle
//   (UNIT_TORCH_ALLOCATOR_INDIVIDUAL). The newly elected king had it. Always name the model.
//   Batch 2 (user 2026-12-03): a general sworn to the Hospitaller / Teutonic line wears that order's knight
//   (Tsardoms ug2, shield off: gen_hospitaller / gen_teutonic, _session_tools/tw_build/batch2_orders.py) over his
//   school's model.
// CharacterRecord.battleModel is a per-character override; it is not documented as saved, so it is re-applied at every
// Commonwealth turn start/end, on every map open and when a general swears. Not a UI module: event handlers only.

let U = require("ss63.util")

const FACTION = "commonwealth"
let SCHOOL_MODEL = { Polonus = "d3_rotmistr", Burgensis = "d3_king_euro", Romanus = "d3_roman_captain",
    Britonus = "d3_adv_dismounted_feudal_knights" }
const HEIR_MODEL = "d3_venger_captain"
const DEFAULT_MODEL = "hetman_captain"   // descr_character.txt: named character, commonwealth, battle_model
let LINE_MODEL = { hospitaller = "gen_hospitaller", teutonic = "gen_teutonic" }   // allegiance line key -> model

// pure rule: the model for a general with these flags, this school (cw_generals.schoolOf's name, or null) and this
// allegiance line (allegiance.lineOf's key, or null)
function modelFor(isLeader, isHeir, school, line = null) {
    if (isLeader)
        return DEFAULT_MODEL
    if (isHeir)
        return HEIR_MODEL
    return LINE_MODEL?[line] ?? SCHOOL_MODEL?[school] ?? DEFAULT_MODEL
}

function say(msg) {
    error($"ss63 general_models: {msg}")
}

// apply to every living male Commonwealth general; returns how many records changed
function apply() {
    let f = U.factionNamed(FACTION)
    if (f == null)
        return 0
    let schoolOf = require("ss63.cw_generals").schoolOf
    let lineOf = require("ss63.allegiance").lineOf
    local changed = 0
    for (local i = 0; i < f.characterRecordCount; ++i) {
        let rec = f.characterRecord(i)
        if (rec == null || !rec.isAlive || !rec.isMale)
            continue
        let want = modelFor(rec.isLeader(), rec.isHeir(), schoolOf(rec), lineOf(rec))
        if ((rec.battleModel ?? "") != want) {
            rec.battleModel = want
            ++changed
        }
    }
    return changed
}

function safeApply(why) {
    try {
        let n = apply()
        if (n > 0)
            say($"{why}: {n} general model(s) set")
    }
    catch (err) {
        say($"{why}: apply failed: {err}")
    }
}

foreach (ev in ["FactionTurnStart", "FactionTurnEnd"]) {
    ::events.on(ev, function(e) {
        if (e?.faction?.name == FACTION)
            safeApply(ev)
    })
}

// a crowning, a new heir or a new general: re-apply on the next tick. Every map open (a load, a new campaign, the
// return from a battle) sets it too: the VM outlives a campaign, so a one-off flag would cover the first load only
// (2026-12-03 review). allegiance.swear calls apply() itself.
local soon = true
U.onMapOpen("general_models", function() {
    soon = true
})
foreach (ev in ["BecomesFactionLeader", "BecomesFactionHeir", "CharacterComesOfAge", "BrotherAdopted", "AgentCreated"]) {
    ::events.on(ev, function(...) {
        soon = true
    })
}
::events.on("campaignTick", function(...) {
    if (!soon)
        return
    soon = false
    safeApply("tick")
})

return { modelFor, apply, SCHOOL_MODEL, HEIR_MODEL, LINE_MODEL, DEFAULT_MODEL }
