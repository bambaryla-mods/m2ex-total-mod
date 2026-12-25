// The monster factions are beyond diplomacy: the forest hordes (beastmen), the Hell Host and the undead. Every faction is
// locked at war with each of them for good (and they with each other, as descr_strat already starts them), so no one can
// make peace, ally, trade with or become a protectorate of them (Norgebor did with the forest, 2026-11-18).
// CORE module: event handlers only.
//
// Uses M2EX's Campaign.setForeverWar(first, second, true): a permanent war lock for a faction pair that declares war at once
// and refuses any peace. Re-applied on every map open and at the start of each monster faction's turn (cheap: isForeverWar first), so
// revived or late-spawned factions get locked too and it does not depend on the lock surviving a save. If the lock call is
// missing or refused, it falls back to setStance(war) every turn.

let U = require("ss63.util")
let K = require("ss63.evil_kin")

// horde split 2026-12-11: the six beast hordes, the six dead domains and Hell. The dead are indifferent to each
// other (user): a dead-dead pair is never locked, everything else is.
let HORDES = K.members("beast").extend(K.members("dead")).extend(["hell"])
let IS_HORDE = {}
foreach (h in HORDES)
    IS_HORDE[h] <- true
let SKIP = { slave = true }

function exempt(a, b) {
    return K.isDead(a) && K.isDead(b)
}

function say(msg) {
    println($"ss63.forest_war: {msg}")
    error($"ss63.forest_war: {msg}\n")
}

local lockWorks = true   // set false after the first failure, then only the setStance fallback runs
local reported = false

function isLocked(c, a, b) {
    try {
        return c.isForeverWar(a, b) == true
    }
    catch (e) {
        return false
    }
}

function lockPair(c, a, b) {
    if (lockWorks) {
        if (isLocked(c, a, b))
            return true
        try {
            if (c.setForeverWar(a, b, true) == true)
                return true
        }
        catch (e) {
            lockWorks = false
            say($"setForeverWar unavailable ({e}); falling back to declaring war every turn")
        }
    }
    try {
        c.setStance(::Enum.DiplomaticRelation.war, a, b)   // asking for the current stance is a no-op success
    }
    catch (e) {
        say($"war {a.name} vs {b.name} failed: {e}")
        return false
    }
    return true
}

// two dead domains found at war (a script or the AI) are put back at peace: the dead never fight each other
function calm(c, a, b) {
    local war = false
    try { war = c.checkStance(::Enum.DiplomaticRelation.war, a, b) } catch (_e) {}
    if (!war)
        return false
    try { if (isLocked(c, a, b)) c.setForeverWar(a, b, false) } catch (_e) {}
    try { return c.setStance(::Enum.DiplomaticRelation.peace, a, b) == true } catch (e) { say($"peace {a.name} / {b.name} failed: {e}") }
    return false
}

function apply(why) {
    let c = ::game.campaign()
    local n = 0
    local declared = 0
    local calmed = 0
    foreach (hname in HORDES) {
        let horde = U.factionNamed(hname)
        if (horde == null || horde.status != 0)
            continue   // hell is spawned_on_event: locked from its first turn once it appears
        for (local i = 0; i < ::game.factionCount(); ++i) {
            let f = ::game.faction(i)
            if (f == null || f.id == horde.id || f.name in SKIP || f.status != 0)
                continue   // dead factions are locked on the first monster turn after they come back
            if (exempt(horde, f)) {
                if (calm(c, horde, f))
                    ++calmed
                continue
            }
            local wasWar = true
            try { wasWar = c.checkStance(::Enum.DiplomaticRelation.war, horde, f) } catch (_e) {}
            if (!wasWar)
                ++declared   // not at war yet: descr_strat should start it (apply_attitudes.py), or a new faction appeared
            if (lockPair(c, horde, f))
                ++n
        }
    }
    if (calmed > 0)
        say($"{why}: {calmed} dead-dead wars put back to peace")
    if (!reported) {
        reported = true
        say($"{why}: {n} pairs locked at war with the beast hordes, the dead and hell, {declared} newly declared (lock {lockWorks ? "on" : "unavailable, using setStance"})")
    }
}

function safeApply(why) {
    try {
        apply(why)
    }
    catch (e) {
        say($"{why} failed: {e}")
    }
}

function hordeFlags() {
    try { K.assertHordes() } catch (e) { say($"horde flags failed: {e}") }
}

U.onMapOpen("forest_war", function() {
    hordeFlags()
    safeApply("map open")
})

// the horde flags are checked at EVERY faction's turn start and after every capture: a horde on two towns that
// loses both between two of its own turns must already be a horde then, or it dies instead of roaming (review I6)
::events.on("FactionTurnStart", function(e) {
    hordeFlags()
    let f = e?.faction
    if (f != null && f.name in IS_HORDE)
        safeApply($"{f.name} turn")
})

::events.on("GeneralCaptureSettlement", function(...) {
    hordeFlags()
})

return { apply }
