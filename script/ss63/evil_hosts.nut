// Hell Host, Beastmen and Undead show no mercy (CORE module: event handlers only).
//
// The engine has NO script API to choose occupy/sack/exterminate for a faction, nor to choose what the AI does with
// prisoners (the AI weighs them from descr_campaign_db's global ransom block). So the exterminate half is EMULATED:
// when one of these factions occupies or sacks a settlement, the population is halved (never below the level's
// minimum), which is what the player sees of an extermination. Executing prisoners cannot be forced; the F5 penalty
// removal lives in the trait triggers (_session_tools/gen_evil_penalties.py).
//
// The factions are the engine names: hell, undead, forest (beastmen).

let { max } = require("math")

const POP_KEEP = 0.5
let EVIL = require("ss63.evil_kin").darkSet()   // horde split 2026-12-11: all twelve and Hell

function say(msg) {
    println($"ss63.evil_hosts: {msg}")
    error($"ss63.evil_hosts: {msg}\n")
}

function exterminate(s) {
    let before = s.population
    let floorPop = s.populationMin ?? 0
    let after = max(floorPop, (before * POP_KEEP).tointeger())
    if (after >= before)
        return false
    s.population = after
    return true
}

function onTaken(name, p) {
    try {
        let s = p?.settlement ?? p?.region?.settlement
        let f = p?.faction ?? s?.owner ?? p?.character?.faction
        if (s == null || f == null) {
            say($"{name}: payload had no settlement/faction")
            return
        }
        if (!(f.name in EVIL))
            return
        // the scarred land (scars.nut) razes the town instead: buildings burn, the people flee as refugees
        local razed = false
        try { razed = require("ss63.scars").onEvilTaken(s, f) } catch (e) { say($"raze failed: {e}") }
        if (razed)
            return
        let before = s.population
        if (exterminate(s))
            say($"{f.name} took {s.name} ({name}): population {before} -> {s.population}")
    }
    catch (e) {
        say($"{name} failed: {e}")
    }
}

foreach (ev in ["OccupySettlement", "SackSettlement"]) {
    let name = ev
    ::events.on(name, @(p, ...) onTaken(name, p))
}

return { exterminate }
