// Where the officers of the Sejm's Officers' Commissions report (CORE module, 2026-12-24, user: "a menu where i can select for
// each general which manor they spawn at"). The window is officers_window.nut.
//
// sejm.grant calls begin(): with a manor to choose, the officers wait here until the player sends them; without
// one they are raised at once near a town of their school, as before. Each is spawned beside his manor and walks in with his
// bodyguard. Not sent by the next Commonwealth turn start = sent to the places then chosen (choices are made for him first).
//
// State (saved): ::persistent.officers.wait = null or { turn, price, men = [{ school, at }] }; at = a manor's internal name, or null =
// a town of his school.

let U = require("ss63.util")
let O = require("ss63.outposts")

const CW = "commonwealth"
const STACK_MAX = 20
const ENTER_TICKS = 300      // campaign ticks a man gets to walk in
const RETRY_TICKS = 60       // between two move orders: one given while a message is open is swallowed

local moves = 0              // goes up with every change (the window redraws)

function say(msg) {
    error($"ss63.officers: {msg}\n")
}

function S() {
    return U.saved("officers", { wait = null })
}

function turnNow() {
    return ::game.campaign()?.turnNumber ?? 0
}

function pending() {
    return S().wait
}

function chosenAt(name) {
    return (pending()?.men ?? []).filter(@(m) m.at == name).len()
}

// places left in a manor's stack, the officers already chosen for it counted; none under siege
function roomOf(s) {
    return (s.siegeCount ?? 0) > 0 ? 0 : STACK_MAX - (s.army?.unitCount ?? 0) - chosenAt(s.name)
}

// [{ s, name, shown, prov, school, units, room }] by shown name
function manors() {
    let schoolOf = require("ss63.schools").schoolOf
    let out = O.held("manor").map(function(s) {
        let prov = ::stratMap.region(s.regionId)?.name
        return { s, name = s.name, shown = s.displayName, prov, school = schoolOf(prov), units = s.army?.unitCount ?? 0, room = roomOf(s) }
    })
    out.sort(@(a, b) a.shown <=> b.shown || a.name <=> b.name)
    return out
}

// a first choice for every man: a manor of his school before others, then the one with the fewest officers chosen
function propose() {
    foreach (m in pending().men) {
        local best = null
        foreach (x in manors()) {
            if (x.room <= 0)
                continue
            let score = (x.school == m.school ? 0 : 100) + chosenAt(x.name)
            if (best == null || score < best.score)
                best = { score, name = x.name }
        }
        m.at = best?.name
    }
}

// officer i to the manor (null = a town of his school); null or why not
function choose(i, name) {
    let m = pending()?.men?[i]
    if (m == null)
        return "No officer is waiting"
    if (name != null && m.at != name) {
        let x = manors().findvalue(@(v) v.name == name)
        if (x == null)
            return "That manor is not ours any more"
        if (x.room <= 0)
            return $"There is no room at {x.shown}"
    }
    m.at = name
    moves++
    return null
}

// the men walk in one after another: two orders in one tick are not needed and founding tests crashed on many
function enterJob(list) {
    local i = 0
    local ticks = 0
    return function() {
        if (i >= list.len() || ::game.campaign()?.currentFaction?.name != CW)
            return true
        if (::ui.events.anyOpen())
            return false
        let g = list[i]
        let ch = g.ch
        let inside = ch.valid && g.s.valid && ch.settlement?.index == g.s.index
        if (inside || !ch.valid || !g.s.valid || g.s.owner?.name != CW || ticks >= ENTER_TICKS) {
            say($"{ch?.record?.displayName}: {inside ? "is at" : "stays outside"} {g.s?.displayName}")
            i++
            ticks = 0
            return false
        }
        if (ticks++ % RETRY_TICKS == 0)
            try { ch.moveTo(g.s.tileX, g.s.tileY) } catch (e) { say($"move failed: {e}") }
        return false
    }
}

// raise them where they are due; null or why not
function send() {
    let p = pending()
    if (p == null)
        return "No officer is waiting"
    let f = U.factionNamed(CW)
    if (f == null)
        return "The Commonwealth is gone"
    S().wait = null       // first: a second click finds nothing
    moves++
    U.whenSafe("officers", function() {
        let held = {}
        foreach (s in O.held("manor"))
            held[s.name] <- s
        let places = p.men.map(@(m) m.at == null ? null : held?[m.at])      // lost since: a town of his school
        let sejm = require("ss63.sejm")
        let made = sejm.raiseOfficers(f, p.men.map(@(m) m.school), places)
        sejm.reportOfficers(made, p.price)
        let walk = made.filter(@(o) o.at != null).map(@(o) { ch = o.ch, s = o.at })
        if (walk.len() > 0)
            U.whenSafe("officers.enter", enterJob(walk))
    })
    return null
}

function begin(schools, priceLine) {
    S().wait = { turn = turnNow(), price = priceLine, men = schools.map(@(s) { school = s, at = null }) }
    propose()
    moves++
    say($"{schools.len()} officers wait for a place, {O.held("manor").len()} manors")
    if (pending().men.findindex(@(m) m.at != null) == null)
        send()
}

::events.on("FactionTurnStart", function(e) {
    if (e?.faction?.name != CW || ::game.localFaction()?.name != CW)
        return
    let p = pending()
    if (p != null && p.turn < turnNow()) {
        say("not sent last turn: they go where they were chosen for")
        send()
    }
})

return { begin, pending, manors, choose, send, seq = @() moves }
