// "Cannot move for N turns" (CORE module, 2026-11-29; docs/superpowers/plans/2026-11-29-bodyguard-allegiance.md).
// Shared by bodyguard training (allegiance.nut), the scars Rush and lair clearing (scars.nut, lairs.nut).
//
// A hold is keyed by what it freezes:
//   "char:<label>"     that general's own army (in a settlement only his own pool, never the whole garrison)
//   "sett:<province>"  the garrison army of that province's settlement (its units and leader; agents are left alone)
// A hold ends early when its town changes hands or its general changes faction (owner recorded at hold time).
// hold(key, turns) freezes at once and again at every Commonwealth turn start while it lasts: hold(key, 2) on turn T
// covers the rest of turn T and turn T + 1.
//
// State (saved): ::persistent.freeze = { hold = { key -> last frozen turn } }

let U = require("ss63.util")

const FACTION = "commonwealth"

function say(msg) {
    error($"ss63.freeze: {msg}\n")
}

function P() {
    return U.saved("freeze", { hold = {}, owner = {} })
}

function turnNow() {
    return ::game.campaign()?.turnNumber ?? 0
}

function zeroArmy(army, withCharacters = true) {
    if (army == null || !army.valid)
        return
    for (local k = 0; k < (army.unitCount ?? 0); ++k) {
        let u = army.unit(k)
        if (u != null && (u.movePoints ?? 0) > 0)
            u.movePoints = 0
    }
    U.setMovement(army.leader, 0.0)
    if (!withCharacters)
        return
    for (local j = 0; j < (army.characterCount ?? 0); ++j)
        U.setMovement(army.character(j), 0.0)
}

// the faction that owns what a key freezes now (settlement owner / the general's faction), or null
function ownerOf(key) {
    if (key.indexof("char:") == 0)
        return ::game.campaign()?.findCharacterByLabel(key.slice(5))?.character?.faction?.id
    if (key.indexof("sett:") == 0)
        return ::stratMap.findRegion(key.slice(5))?.settlement?.owner?.id
    return null
}

// the army (and character) a key stands for, or null when it no longer exists
function resolve(key) {
    if (key.indexof("char:") == 0) {
        let rec = ::game.campaign()?.findCharacterByLabel(key.slice(5))
        let ch = rec?.character
        if (ch == null || !(rec?.isAlive ?? false))
            return null
        return { ch, army = ch.bodyguard?.army }
    }
    if (key.indexof("sett:") == 0) {
        let s = ::stratMap.findRegion(key.slice(5))?.settlement
        if (s == null || !s.valid)
            return null
        return { ch = null, army = s.army }
    }
    return null
}

function apply(key) {
    let r = resolve(key)
    if (r == null)
        return false
    let own = P().owner?[key]
    if (own != null && ownerOf(key) != own)
        return false                      // the town changed hands / the general changed sides: the hold is over
    if (r.ch != null) {
        if (r.army != null && r.army.valid && r.army.inSettlement() == null && r.army.inFort() == null)
            zeroArmy(r.army)
        else
            U.setMovement(r.ch, 0.0)      // in a town or a fort: only his own pool, never the whole garrison
    }
    else
        zeroArmy(r.army, false)
    return true
}

function hold(key, turns) {
    if (key == "char:" || key == "sett:")
        return                            // an empty label/name would be a key shared by everyone
    P().hold[key] <- turnNow() + turns - 1
    P().owner[key] <- ownerOf(key)
    try { apply(key) } catch (e) { say($"apply {key} failed: {e}") }
}

function left(key) {
    let u = P().hold?[key]
    if (u == null)
        return 0
    let n = u - turnNow() + 1
    return n > 0 ? n : 0
}

function release(key) {
    if (key in P().hold)
        P().hold.$rawdelete(key)
    if (key in P().owner)
        P().owner.$rawdelete(key)
}

function tick() {
    let now = turnNow()
    let st = P().hold
    let drop = []
    foreach (key, u in st) {
        if (u < now) {
            drop.append(key)
            continue
        }
        local ok = false
        try { ok = apply(key) } catch (e) { say($"apply {key} failed: {e}") }
        if (!ok)
            drop.append(key)
    }
    foreach (k in drop)
        release(k)
}

::events.on("FactionTurnStart", function(e) {
    if (e?.faction?.name != FACTION)
        return
    try { tick() } catch (err) { say($"tick failed: {err}") }
})

return { hold, left, release, apply, tick, zeroArmy }
