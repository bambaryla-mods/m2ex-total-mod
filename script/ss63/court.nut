// The Commonwealth court's voice: who the court likes, who it despises, and how a letter draws its words (2026-11-25).
// Every letter in the mod is written as news reaching the Commonwealth court (spec: docs/superpowers/specs/
// 2026-11-25-court-voice-letters-design.md). This file is LOGIC ONLY: the attitude table, the live relation to the
// player, the stance-pair buckets and the seeded picker. The words are in court_pools.nut (pair reactions, relation
// leads) and court_voice_near/far/dark.nut (each people's own lines, merged by letters_voice.nut).
// CORE module: no event handlers, no game state touched at the top level.

let U = require("ss63.util")

// ---- the attitude table (user, 2026-11-25) ------------------------------------------------------------------------------
let STANCE = {
    commonwealth = "self"
    gondor = "admired", arnor = "admired", amroth = "admired"                          // the Eneidain adore us, and we them
    eriador = "friendly", rohan = "friendly", dale = "friendly"                        // Northmen
    thorns = "friendly"                                                               // and respected: they hold the Ural gates
    norgebor = "friendly", laconum = "friendly", alpenluin = "friendly"                // the good Dwarves
    anduin = "friendly"                                                               // fond: "cute guys"
    numeriil = "friendly", sudmerigo = "indifferent"                                  // Numeriil votes on things, as we do
    rhun = "respectful", dominion = "respectful", imperium = "respectful"              // Angmar = a respectful rivalry
    europa = "dismissive", harad = "dismissive", variags = "dismissive"                // failed revolutionaries, desert folk, nomads
    adunaim = "annoyed", svart = "annoyed", duergar = "annoyed", rhudaur = "annoyed"   // Rhudaur: at war with everyone at once
    galadhrim = "unfriendly", eldar = "unfriendly", silvan = "unfriendly", lindon = "unfriendly", noldor = "unfriendly" // Elves
    yrch = "appalled", uruks = "appalled", goblins = "appalled", ondonti = "appalled", tanarukk = "appalled", scros = "appalled"
    undead = "appalled", hell = "appalled", forest = "appalled"
    dunland = "indifferent", slave = "indifferent"
}

let BAND = {
    self = "self"
    admired = "liked", friendly = "liked", respectful = "liked"
    dismissive = "disliked", annoyed = "disliked", unfriendly = "disliked"
    appalled = "appalled"
    indifferent = "neutral", silent = "neutral"
}

function stance(name) {
    return STANCE?[name] ?? STANCE?[require("ss63.evil_kin").template(name)] ?? "indifferent"
}

// "self" | "liked" | "disliked" | "appalled" | "neutral"
function band(name) {
    return BAND?[stance(name)] ?? "neutral"
}

// true when a letter about any of these factions must not be sent. No faction is silent now: the only one was the
// "Mordor" placeholder, which left the campaign on 2026-12-04. Kept as the one place to add a silent faction again.
function silent(...) {
    return false
}

// ---- live diplomacy ---------------------------------------------------------------------------------------------------

// "self" | "ally" | "enemy" | "other" for faction `name` seen from the Faction object `me`. Never throws.
function relationOf(me, name) {
    try {
        if (me == null || name == null || name == "")
            return "other"
        if (me.name == name)
            return "self"
        let f = U.factionNamed(name)
        if (f == null)
            return "other"
        let c = ::game.campaign()
        if (c.checkStance(::Enum.DiplomaticRelation.alliance, me, f))
            return "ally"
        if (c.checkStance(::Enum.DiplomaticRelation.war, me, f))
            return "enemy"
    }
    catch (e) {
        return "other"
    }
    return "other"
}

function relation(name) {
    local me = null
    try {
        me = ::game.localFaction()
    }
    catch (e) {
        me = null
    }
    return relationOf(me, name)
}

// ---- drawing words ------------------------------------------------------------------------------------------------------

// the same djb2 hash as letters_voice.hash, over every part of the seed
function hashOf(seed) {
    local h = 5381
    let parts = typeof seed == "array" ? seed : [seed]
    foreach (p in parts) {
        let s = $"{p}"
        for (local i = 0; i < s.len(); ++i)
            h = ((h * 33) ^ s[i]) & 0x7fffffff
    }
    // the plain hash clusters when only the end of the seed differs, so scramble it (as field() did, 2026-11-25)
    h = ((h ^ (h >> 13)) * 1103515245 + 12345) & 0x7fffffff
    return h ^ (h >> 16)
}

// One entry of `pool`, picked by `seed`. A non-array is returned as it is; an empty array gives "".
// The same seed always gives the same entry; callers make the seed per occurrence (seedOf).
function draw(pool, seed) {
    if (typeof pool != "array")
        return pool
    if (pool.len() == 0)
        return ""
    return pool[hashOf(seed) % pool.len()]
}

// "key|turn|x|y": the occurrence seed. Pass the letter's send key plus the turn (and the tile when there is one).
function seedOf(...) {
    local s = ""
    foreach (i, p in vargv)
        s += (i == 0 ? "" : "|") + $"{p}"
    return s
}

// ---- reactions --------------------------------------------------------------------------------------------------------

// "<band of winner>><band of loser>", e.g. "liked>appalled"
function bucket(winner, loser) {
    return $"{band(winner)}>{band(loser)}"
}

// the court's reaction to `winner` beating `loser` (court_pools.REACT), "" when there is none
function reaction(winner, loser, seed) {
    let P = require("ss63.court_pools")
    let pool = P.REACT?[bucket(winner, loser)]
    return pool == null ? "" : draw(pool, [seed, "react"])
}

// how the court feels about its live relation with `name`: the people's own atWar / allied line, else the band's lead;
// "" when we are neither allied with them nor at war with them
function relLead(name, seed) {
    let rel = relation(name)
    if (rel != "ally" && rel != "enemy")
        return ""
    let slot = rel == "ally" ? "allied" : "atWar"
    local own = null
    try {
        own = require("ss63.letters_voice").V?[name]?[slot]
    }
    catch (e) {
        own = null
    }
    if (typeof own == "array" && own.len() > 0)
        return draw(own, [seed, name, slot])
    let P = require("ss63.court_pools")
    let pool = P.REL_LEAD?[band(name)]?[rel]
    return pool == null ? "" : draw(pool, [seed, name, slot])
}

return { STANCE, stance, band, silent, relationOf, relation, hashOf, draw, seedOf, bucket, reaction, relLead }
