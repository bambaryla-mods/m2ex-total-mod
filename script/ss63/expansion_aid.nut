// Expansion aid (user, 2026-11-16): AI factions get money every turn from the campaign start so they can expand
// instead of dying early. CORE module.
//
//   aid per turn = 100 000 - 20 000 x main towns (no castles or outposts) gained since the start (the count when the faction was first seen)
//   reaching 0 ends it for that faction for good: it never gets the cash again.
// "Gained" is the highest count above the start the faction has ever reached, so losing a town does not raise the aid.
// Not for the player's faction, the rebels (slave) or the hordes (undead, forest, hell): see EXCLUDED.
//
// State (saved): ::persistent.expansionAid = { start = {faction -> settlements at first sight},
//   best = {faction -> most settlements gained}, done = {faction -> true}, bailouts = {faction -> times bailed out} }
//
// Bailout (user, 2026-11-30): an AI faction whose treasury falls below BAILOUT_BELOW at its turn start gets
// BAILOUT_AMOUNT, at most BAILOUT_MAX times per campaign. Every AI faction but the rebels; never the player.

let U = require("ss63.util")

const BASE_AID = 100000
const STEP = 20000
const BAILOUT_BELOW = -500000
const BAILOUT_AMOUNT = 2000000
const BAILOUT_MAX = 3
// never aided: rebels and the horde factions (user, 2026-11-16: undead, forest beastmen, hell)
let EXCLUDED = require("ss63.evil_kin").darkSet()   // horde split 2026-12-11: all twelve and Hell, and the rebels
EXCLUDED.slave <- true

function say(msg) {
    error($"ss63.expansion_aid: {msg}\n") // error level: the mod's cfg hides println
}

function P() {
    return U.saved("expansionAid", { start = {}, best = {}, done = {}, bailouts = {} })
}

function isPlayer(f) {
    if (f.isPlayerControlled == 1)
        return true
    return f.id == ::game.localFaction()?.id
}

function aid(f) {
    let name = f.name
    if ((name in EXCLUDED) || isPlayer(f) || !U.arrived(f))
        return // an arriver takes its baseline once it has settled (ME plan 3)
    let st = P()
    if (name in st.done)
        return
    let n = U.towns(f)
    if (!(name in st.start))
        st.start[name] <- n
    local gained = n - st.start[name]
    if (gained < 0)
        gained = 0
    if (gained > (st.best?[name] ?? 0))
        st.best[name] <- gained
    let amount = BASE_AID - STEP * (st.best?[name] ?? 0)
    if (amount <= 0) {
        st.done[name] <- true
        say($"{name}: {st.best[name]} settlements gained, aid ends")
        return
    }
    f.money = f.money + amount
}

function bailout(f) {
    let name = f.name
    if (name == "slave" || isPlayer(f) || !U.arrived(f) || f.money >= BAILOUT_BELOW)
        return
    let st = P()
    let used = st.bailouts?[name] ?? 0
    if (used >= BAILOUT_MAX)
        return
    st.bailouts[name] <- used + 1
    f.money = f.money + BAILOUT_AMOUNT
    say($"{name}: bailout {used + 1}/{BAILOUT_MAX}, treasury now {f.money}")
}

::events.on("FactionTurnStart", function(e) {
    let f = e?.faction
    if (f == null)
        return
    try {
        aid(f)
        bailout(f)
    }
    catch (err) {
        error($"ss63.expansion_aid: {f?.name} failed: {err}\n")
    }
})
