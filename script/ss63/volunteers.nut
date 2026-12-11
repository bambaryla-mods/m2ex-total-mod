// Volunteer terms (CORE module, 2026-11-19; FEATURES_army.md section 3).
//
// The Commonwealth's volunteer companies (the 7 volunteer_data types, named `1. Hufiec "Gdańsk"` by unit_names after
// the town that raised them) serve a term of TERM turns. When it runs out they ask to go home, and the player answers
// by the next Commonwealth turn:
//   pay    - PAY_SHARE of the unit's recruitment cost; another term
//   force  - FORCE_MIN..FORCE_MAX of the men desert (they are lost); the rest serve another term
//   let go - the unit leaves and its men join the population of their home town (the engine's add_population verb);
//            if the Commonwealth no longer holds that town, the nearest Commonwealth town takes them. No answer = let go.
// Nothing happens before the realm has at least one established school province (it would only be noise early on);
// on the first turn there is one, every company already serving starts its term.
// Disbanding gets no special logic: the engine disbands as always, and the record drops once the unit is missing.
// A company is never sent home early.
//
// State (saved): ::persistent.volunteers = { started, c = { key -> { type, home, raised, ends, state, deadline,
//   missing } }, gone = [[name, town, men]], asked = [names] }   state: "serving" | "asking"

let U = require("ss63.util")
let L = require("ss63.battle_ledger")
let CO = require("ss63.court")
let math = require("math")
let { min } = math

const CW = "commonwealth"
const TERM = 4
const PAY_SHARE = 0.5
const FORCE_MIN = 30   // percent of the men who desert when held by force
const FORCE_MAX = 60
const MISSING_SWEEPS = 2
const SWEEP_DELAY = 8  // ticks after UnitTrained (unit_names names it after 5)

function say(msg) {
    error($"ss63.volunteers: {msg}\n")
}

function P() {
    return U.saved("volunteers", { started = false, c = {}, gone = [], asked = [] })
}

function turnNow() {
    return ::game.campaign()?.turnNumber ?? 0
}

function cw() {
    return U.factionNamed(CW)
}

local seed = 0
function rnd(n) {
    if (seed == 0) {
        local s = 7351
        try { s = s ^ ::clock().tointeger() } catch (_e) {}
        try { s = s ^ (turnNow() * 7919) } catch (_e) {}
        seed = s == 0 ? 1 : s
    }
    seed = (seed * 1103515245 + 12345) & 0x7fffffff
    return (seed >> 8) % n
}

function isVolunteer(u) {
    if (u == null || !u.valid || u.general != null)
        return false
    if ((u.type?.name ?? "") in require("ss63.volunteer_data").types)
        return true
    let key = L.unitKey(u)                   // a company registered by other code (the Sejm Levy) with its own term
    return key != null && P().c?[key]?.term != null
}

function schoolCount() {
    local n = 0
    foreach (_id, k in require("ss63.schools").stats().done)
        n += k
    return n
}

// --- registration -----------------------------------------------------------------------------------------------------
function homeOf(army) {
    let r = army?.regionId != null ? ::stratMap.region(army.regionId) : null
    let s = r?.settlement
    if (s != null && s.owner?.name == CW)
        return s.name
    return cw()?.capital?.name ?? ""
}

function sweep() {
    let f = cw()
    if (f == null)
        return
    let v = P()
    let seen = {}
    for (local a = 0; a < f.armyCount; ++a) {
        let army = f.army(a)
        if (army == null)
            continue
        for (local i = 0; i < army.unitCount; ++i) {
            let u = army.unit(i)
            if (!isVolunteer(u))
                continue
            let key = L.unitKey(u)
            if (key == null)
                continue
            seen[key] <- true
            if (key in v.c)
                continue
            let now = turnNow()
            v.c[key] <- { type = u.type.name, home = homeOf(army), raised = now, ends = now + TERM, state = "serving",
                deadline = 0, missing = 0 }
            say($"registered {key} (home {v.c[key].home})")
        }
    }
    foreach (key, ct in clone v.c) {
        if (key in seen) {
            ct.missing = 0
            continue
        }
        // dead, merged, disbanded or retyped out of the set: no special logic, the record just goes
        if (++ct.missing >= MISSING_SWEEPS)
            v.c.$rawdelete(key)
    }
}

// TESTWUP phase 3 (2026-11-27): other code signs a company up with its own term (the Sejm Levy: 12 turns). It ages even
// before the first school, and pay / force renew it by its own term. Returns false when the unit has no key (no name).
function register(u, home, term) {
    if (u == null || !u.valid || u.general != null || (u?.isGeneralUnit ?? false))
        return false
    local key = L.unitKey(u)
    if (key == null) {
        try { require("ss63.unit_names").sweep() } catch (_e) {}
        key = L.unitKey(u)
    }
    if (key == null) {
        say($"register: {u?.type?.name} has no name yet")
        return false
    }
    let now = turnNow()
    P().c[key] <- { type = u.type.name, home, raised = now, ends = now + term, term, state = "serving", deadline = 0, missing = 0 }
    say($"registered {key} for {term} turns (home {home})")
    return true
}

function drop(key) {
    let v = P()
    if (key in v.c)
        v.c.$rawdelete(key)
}

// --- the answers --------------------------------------------------------------------------------------------------
function costOf(u) {
    return ((u?.type?.recruitCost ?? 0) * PAY_SHARE).tointeger()
}

function nearestCwTown(name) {
    let f = cw()
    if (f == null)
        return null
    let home = ::game.campaign()?.settlementByName(name)
    if (home != null && home.owner?.name == CW)
        return home
    if (home == null)
        return f.capital
    local best = null
    local bestD = 1 << 30
    for (local i = 0; i < f.settlementCount; ++i) {
        let s = f.settlement(i)
        if (s == null)
            continue
        let dx = s.tileX - home.tileX
        let dy = s.tileY - home.tileY
        let d = dx * dx + dy * dy
        if (d < bestD) {
            bestD = d
            best = s
        }
    }
    return best
}

// Returns an error text or null. All three check that the company is still there (it may have been disbanded).
function pay(key) {
    let ct = P().c?[key]
    let u = L.findUnit(key)
    if (ct == null || u == null) {
        drop(key)
        return "The company is no longer in service"
    }
    let f = cw()
    let cost = costOf(u)
    if (f.money < cost)
        return $"Not enough gold ({cost} needed)"
    f.money = f.money - cost
    ct.state = "serving"
    ct.ends = turnNow() + (ct?.term ?? TERM)
    say($"{key}: paid {cost}, serves to turn {ct.ends}")
    return null
}

function force(key) {
    let ct = P().c?[key]
    let u = L.findUnit(key)
    if (ct == null || u == null) {
        drop(key)
        return "The company is no longer in service"
    }
    if (U.battlePending(u.army))
        return "Not while a battle is pending"
    let pct = FORCE_MIN + rnd(FORCE_MAX - FORCE_MIN + 1)
    let men = u.soldiers
    let lose = min(men - 1, (men * pct / 100.0 + 0.5).tointeger())
    if (lose > 0)
        u.soldiers = men - lose
    ct.state = "serving"
    ct.ends = turnNow() + (ct?.term ?? TERM)
    say($"{key}: held by force, {lose} of {men} deserted ({pct}%)")
    return null
}

function letGo(key) {
    let ct = P().c?[key]
    let u = L.findUnit(key)
    if (ct == null || u == null) {
        drop(key)
        return "The company is no longer in service"
    }
    let army = u.army
    if (U.battlePending(army) || army?.transportingNavy != null)
        return "They cannot leave now (battle pending or at sea)"
    let men = u.soldiers
    let name = u.name ?? key
    let town = nearestCwTown(ct.home)
    drop(key)
    U.whenSafe("volunteers", function() {
        if (!u.valid)
            return
        u.kill()
        if (town != null && men > 0) {
            local reply = ""
            try {
                reply = ::game.runConsoleCommand("add_population", $"{town.name} {men}")
            }
            catch (e) {
                reply = $"failed: {e}"
            }
            say($"{name} went home: {men} men to {town.name} ({reply})")
        }
        P().gone.append([name, town != null ? (require("ss63.city_names").baseOf(town) ?? town.name) : "", men])
    }, army)
    return null
}

// --- the turn -----------------------------------------------------------------------------------------------------
function age(ownTermOnly = false) {
    let v = P()
    let now = turnNow()
    foreach (key, ct in clone v.c) {
        if (ownTermOnly && ct?.term == null)
            continue
        if (ct.state == "serving" && ct.ends <= now) {
            ct.state = "asking"
            ct.deadline = now + 1
            v.asked.append(L.findUnit(key)?.name ?? key)
        }
        else if (ct.state == "asking" && ct.deadline <= now) {
            if (L.findUnit(key) == null) {
                drop(key)
                continue
            }
            let err = letGo(key)            // no answer: they go home
            if (err != null)
                ct.deadline = now + 1        // at sea or a battle pending: next turn
        }
    }
}

// --- the letter's words (court voice, 2026-11-25) ----------------------------------------------------------------------
function capFirst(s) {
    if (s == "" || s[0] < 'a' || s[0] > 'z')
        return s
    return s.slice(0, 1).toupper() + s.slice(1)
}

let ASK_TITLES = [
    "The Volunteers Want to Go Home"
    "The Volunteers Ask Leave"
    "Their Term Is Served"
    "The Companies Ask to Go Home"
    "Volunteers at the End of Their Term"
    "A Petition From the Ranks"
]
let HOME_TITLES = [
    "The Volunteers Come Home"
    "Home From the Wars"
    "The Companies Return Home"
    "The Towns Welcome Their Sons"
    "Volunteers Back at the Hearth"
]
let ASK_LEAD = [
    @(l) $"These companies have served their years and ask leave to go home: {l}."
    @(l) $"Their term is up, and these companies have written, very politely, to say so: {l}."
    @(l) $"These companies have done all they swore to do and would like to see their mothers again: {l}."
    @(l) $"Free men of the Commonwealth, their term served, ask the Crown to let them go home: {l}."
    @(l) $"The chancery has a petition from the ranks, signed with more crosses than names: {l} ask leave to go home."
    @(l) $"These volunteers came when the Crown called and have stayed their full term: {l}."
]
let ASK_ACT = [
    "Pay them to stay, hold them by force, or let them go; the company's card and the Army window carry the answer."
    "The Crown may pay them for another term, hold them by force, or let them go (on the company's card or in the Army window)."
    "Gold will keep them, force will keep most of them, or they may go home: answer on the company's card or in the Army window."
    "Answer by next year on the company's card or in the Army window: pay them, hold them by force, or let them go. Silence sends them home."
    "A purse, a sergeant's stick or the open road: the choice is the Crown's, on the company's card or in the Army window."
]
let HOME_TOWN = [
    @(t, n) $"{capFirst(t)} sees {n} of its brave Volunteers come home from war."
    @(t, n) $"{capFirst(t)} rings its bells for {n} Volunteers come home."
    @(t, n) $"{n} Volunteers are back in {t}, with stories nobody there will believe."
    @(t, n) $"{capFirst(t)} has {n} of its sons home again, thinner and prouder."
    @(t, n) $"{n} men of the Volunteers walked into {t} to cheers and a good deal of beer."
    @(t, n) $"The taverns of {t} are full tonight: {n} Volunteers have come home."
]
let HOME_REST = [
    @(n) $"{n} more Volunteers went home."
    @(n) $"Another {n} went home to towns the chancery could not name."
    @(n) $"{n} more have gone home, wherever home is now."
    @(n) $"{n} others went home without troubling the clerks."
]
let HOME_CLOSE = [
    "The Commonwealth thanks them; the muster rolls are a little shorter and the fields a little fuller."
    "They served free and went home free, which is how the Commonwealth likes it."
    "The chancery has struck them from the rolls with the Crown's thanks."
    "Every one of them is a reason the next call to arms will be answered."
    "The ploughs will be glad of them, and so will the Crown, next time it calls."
]

// asked = company names asking leave; towns = [[town, men]] biggest first; rest = men with no town to name
function letterText(asked, towns, rest, sd) {
    let parts = []
    if (asked.len() > 0) {
        parts.append(CO.draw(ASK_LEAD, [sd, "lead"])(", ".join(asked)))
        parts.append(CO.draw(ASK_ACT, [sd, "act"]))
    }
    foreach (t in towns)
        parts.append(CO.draw(HOME_TOWN, [sd, "town", t[0]])(t[0], t[1]))
    if (rest > 0)
        parts.append(CO.draw(HOME_REST, [sd, "rest"])(rest))
    if (towns.len() > 0 || rest > 0)
        parts.append(CO.draw(HOME_CLOSE, [sd, "close"]))
    let title = CO.draw(asked.len() > 0 ? ASK_TITLES : HOME_TITLES, [sd, "title"])
    return { title, body = " ".join(parts) }
}

function letter() {
    let v = P()
    if (v.asked.len() == 0 && v.gone.len() == 0)
        return
    // one line per home town, not per company (user 2026-11-20)
    let byTown = {}
    foreach (g in v.gone)
        byTown[g[1]] <- (byTown?[g[1]] ?? 0) + g[2]
    let towns = byTown.keys().filter(@(t) t != "")
    towns.sort(@(a, b) byTown[b] <=> byTown[a])
    let key = $"volunteers:{turnNow()}"
    let txt = letterText(v.asked, towns.map(@(t) [t, byTown[t]]), byTown?[""] ?? 0, CO.seedOf(key, turnNow()))
    try {
        require("ss63.letters").send(key, "landsknechts", txt.title, txt.body)
    }
    catch (e) {
        say($"letter failed: {e}")
    }
    v.asked.clear()
    v.gone.clear()
}

function turnStart() {
    sweep()
    let v = P()
    if (!v.started) {
        if (schoolCount() == 0) {
            age(true)                        // registered companies (own term) serve their time regardless
            letter()
            return
        }
        v.started = true
        let now = turnNow()
        foreach (_k, ct in v.c)
            if (ct?.term == null)
                ct.ends = now + TERM
        say($"the first school: terms start for {v.c.len()} companies")
    }
    age()
    letter()
}

::events.on("FactionTurnStart", function(e) {
    if (e?.faction?.name != CW)
        return
    try {
        require("ss63.unit_names").sweep()   // new companies need their Hufiec name (their key) first
    }
    catch (_e) {}
    try {
        turnStart()
    }
    catch (err) {
        say($"turn start failed: {err}")
    }
})

local countdown = -1
::events.on("UnitTrained", function(e) {
    if (e?.faction?.name == CW && countdown < 0)
        countdown = SWEEP_DELAY
})
::events.on("campaignTick", function(...) {
    if (countdown < 0 || countdown-- > 0)
        return
    try { sweep() } catch (err) { say($"sweep failed: {err}") }
})
U.onMapReady("volunteers", function() {
    countdown = SWEEP_DELAY
})
::events.on("unloadCampaign", function(...) {
    countdown = -1
})

// --- for the UI -------------------------------------------------------------------------------------------------------
function status(key) {
    let v = P()
    let ct = v.c?[key]
    if (ct == null)
        return null
    // a company with its own term (the Sejm Levy) serves from the day it is raised, school or no school
    return ct.__merge({ started = v.started || ct?.term != null, turnsLeft = ct.ends - turnNow() })
}

// the type column: volunteer_data's label, else the unit's own name (Sejm Levy companies)
function typeLabel(ct) {
    if (ct == null)
        return null
    return require("ss63.volunteer_data").types?[ct.type] ?? ::units.get(ct.type)?.displayName ?? ct.type
}

// --- letter samples for the dev harness (script/dev/letter_matrix.nut); no save needed ----------------------------------
function letterSamples() {
    let out = []
    let cases = [
        ["ask", ["1. Hufiec \"Gdańsk\"", "3. Hufiec \"Toruń\""], [], 0],
        ["home", [], [["the Ruins of Constantinople", 120], ["Gdańsk", 64]], 0],
        ["both", ["2. Hufiec \"Elbląg\""], [["Kraków", 90]], 35],
        ["rest", [], [], 48]
    ]
    foreach (c in cases)
        foreach (turn in [12, 57, 230]) {
            let t = letterText(c[1], c[2], c[3], CO.seedOf($"volunteers:{turn}", turn))
            out.append({ family = c[0], title = t.title, body = t.body })
        }
    return out
}

return { pay, force, letGo, status, typeLabel, costOf, isVolunteer, register, records = @() P().c, started = @() P().started,
    sweep, turnStart, TERM, FORCE_MIN, FORCE_MAX, letterText, letterSamples }
