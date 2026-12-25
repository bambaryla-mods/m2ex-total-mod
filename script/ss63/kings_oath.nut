// The King's Oath (CORE module, 2026-12-25; docs/superpowers/specs/2026-12-25-kings-oath-free-world-design.md).
// Every candidate of the Election Sejm brings an oath (reigns.nut keeps them per seat, this module deals them); the
// elected king swears his. A kept oath brings 20 Oathkeeper units with a general of their own and +15 on his verdict,
// a broken one costs 15. An heir crowned without a Sejm swears nothing. Choices and words: kings_oath_rules.nut.
//
//   liberate  kept when every province of the region is ours; broken when he dies first
//   dark      kept when DARK_GOAL provinces were taken from the undead, the Forest Herds or Hell; broken when he dies first
//   peace     broken when a war starts in OUR turn (a provoked neighbour, an invader or a traitor declares in his own); wars on
//             the dark and wars a script declares on us (notOurs) never count. Kept at his death after MIN_TURNS
//   yield     broken when a province of ours falls. Kept at his death after MIN_TURNS
//
// State (saved): ::persistent.kingsOath = { cur, past = [...], owed = [{ school, king }], seq }
//   cur / past = { kind, region, name, king = label, kingName, school, t0, year, taken = { province }, mine = { province },
//                  wars = { faction }, warsAt = the turn they were counted on, result = "" | "kept" | "broken" | "void", ended = year }

let U = require("ss63.util")
let L = require("ss63.kings_oath_rules")
let FW = require("ss63.free_world")
let D = require("ss63.chronicle_data")
let CO = require("ss63.court")
let DARK = require("ss63.evil_kin").darkSet()
let { max, min, abs } = require("math")

const CW = "commonwealth"
const POLL = 20            // ticks (two seconds) between two looks at our wars while a king is sworn to peace
const TOWNS = 10           // towns tried for the army, the capital first
const PAST_KEEP = 60

function say(msg) {
    error($"ss63.kings_oath: {msg}\n")
}

function S() {
    return U.saved("kingsOath", { cur = null, past = [], owed = [], seq = 0 })
}

function C() {
    return ::game.campaign()
}

function turnNow() {
    return C()?.turnNumber ?? 0
}

function yearNow() {
    return (C()?.year ?? 0).tointeger()
}

function cw() {
    return U.factionNamed(CW)
}

function active() {
    return ::game.localFaction()?.name == CW
}

function ourTurn() {
    return C()?.currentFaction?.name == CW
}

// --- the world as the rules see it -----------------------------------------------------------------------------------
function world() {
    let mine = U.ownedProvinces(cw())
    let held = FW.holdings(mine)
    let next = {}          // provinces beside ours, not ours
    local dark = false
    foreach (p, _ in mine) {
        let reg = ::stratMap.findRegion(p)
        for (local i = 0; i < (reg?.neighbourCount ?? 0); ++i) {
            let n = reg.neighbour(i)?.region
            if (n == null || n.isSea || n.name in mine)
                continue
            next[n.name] <- true
            if (n.faction?.name in DARK)
                dark = true
        }
    }
    let cap = cw()?.capital
    let regions = []
    let far = []
    let free = {}
    foreach (r in require("ss63.realm_data").regions) {
        let lacks = r.provinces.len() - (held?[r.id] ?? 0)
        if (lacks == 0)
            free[r.id] <- true
        if (lacks == 0 || (!(r.id in held) && r.provinces.findindex(@(p) p in next) == null))
            continue
        local d = 99999
        foreach (p in r.provinces) {
            let s = p in mine ? null : ::stratMap.findRegion(p)?.settlement
            if (s != null && cap != null)
                d = min(d, max(abs(s.tileX - cap.tileX), abs(s.tileY - cap.tileY)))
        }
        (lacks > L.LACKS_MAX ? far : regions).append({ id = r.id, name = FW.shown(r), d, lacks })
    }
    regions.sort(@(a, b) (a.d <=> b.d) || (a.id <=> b.id))
    far.sort(@(a, b) (a.lacks <=> b.lacks) || (a.d <=> b.d) || (a.id <=> b.id))
    return { regions, far, free, dark }
}

// reigns.nut: the oaths of the men who stand; a seat keeps the one it has while it can still be sworn
function deal(seats, old, seed) {
    return L.deal(world(), seats, old ?? {}, seed)
}

// sleeping and dead factions too: some are at war with us before they arrive (the Tanarukk), and waking is no new war
function warsNow() {
    let out = {}
    let me = cw()
    let c = C()
    for (local i = 0; i < ::game.factionCount(); ++i) {
        let f = ::game.faction(i)
        if (f == null || f.name == CW || f.name == "slave" || f.name in DARK)
            continue
        try {
            if (c.checkStance(::Enum.DiplomaticRelation.war, me, f))
                out[f.name] <- true
        }
        catch (_e) {}
    }
    return out
}

// --- the reward ----------------------------------------------------------------------------------------------------------
// a family general of the king's school at the head of Oathkeeper Knights, sworn at once (as legions.spawnLegatus does)
function raise(e) {
    let f = cw()
    let cap = f?.capital
    if (cap == null)
        return null
    let SCH = require("ss63.schools").SCHOOLS
    let pool = require("ss63.cw_name_pools")?[D.POOL?[SCH?[e.school]?.trait] ?? "polish"]
    let units = D.WISH_UNITS.filter(@(t) ::units.get(t) != null)
    if (pool == null || units.len() == 0) {
        say("no names or no Oathkeeper units: no army")
        return null
    }
    let st = S()
    let lbl = $"ss63_oath_{st.seq + 1}"
    let h = U.hash($"{turnNow()}:{lbl}")
    let head = units.indexof("ord_oathkeepers_knights") != null ? "ord_oathkeepers_knights" : units[0]
    let towns = require("ss63.reward_units").townsByDistance(f, cap.tileX, cap.tileY).filter(@(s) (s.siegeCount ?? 0) == 0)
    foreach (s in towns.slice(0, min(TOWNS, towns.len()))) {
        let army = require("ss63.spawn").spawnNear(f, s.tileX, s.tileY, head, { name = pool.first[h % pool.first.len()],
            lastName = pool.last[(h / 7) % pool.last.len()], label = lbl, age = 35 + h % 16, radius = 5, family = true,
            type = ::Enum.CharacterType.namedCharacter })
        if (army == null)
            continue
        st.seq++
        st.owed.remove(st.owed.indexof(e))      // paid: before anything below can fail, or a second army would come
        let rec = army.leader.record
        rec.isFamilyMember = true
        let A = require("ss63.allegiance")
        let err = A.swear(rec, A.randomLineFor(e.school, lbl))
        if (err != null)
            say($"{lbl} could not be sworn: {err}")
        try { U.saved("cwGenerals", { seen = {} }).seen[require("ss63.labels").ensureLabel(rec)] <- true } catch (_e) {}   // his name is final
        let list = []
        for (local i = 0; i < 19; ++i)
            list.append(units[i % units.len()])
        let made = require("ss63.spawn").fill(army, list, 0)
        say($"{1 + made} Oathkeeper units for {e.king} near {s.name}")
        return army
    }
    say($"no room for the Oathkeepers of {e.king}: trying again next turn")
    return null
}

function pay() {
    if (!active() || S().owed.len() == 0)
        return
    U.whenSafe("kings_oath", function() {
        if (!ourTurn())
            return              // our turn start asks again
        foreach (e in clone S().owed)
            raise(e)
    })
}

// --- judging ---------------------------------------------------------------------------------------------------------------
function settle(o, result, dead) {
    let st = S()
    o.result = result
    o.ended = yearNow()
    say($"{o.kingName}, {L.clause(o)}: {result}")
    if (result == "void")
        return
    let key = $"oath:{o.king}"
    let txt = L.resultText(result, o.kingName, o, dead, CO.seedOf(key, turnNow()))
    if (result == "kept")
        st.owed.append({ school = o.school, king = o.kingName })
    require("ss63.annals").add("oath", txt.title, txt.body, -1, -1, { k = result == "kept" ? 1 : -1 })
    require("ss63.reigns").letter(key, result == "kept" ? "militarypromotion" : "faction_troubled", txt.title, txt.body)
    pay()
}

// null as well while the count is from another turn: whoever is new since then may have declared in his own
function newWar(o) {
    if (o.warsAt != turnNow())
        return null
    foreach (n, _ in warsNow())
        if (!(n in o.wars))
            return n
    return null
}

// dead = called for the king's end: what he did not finish is then settled by close()
function look(dead = false) {
    let o = S().cur
    if (o == null || o.result != "")
        return
    if (o.kind == "liberate") {
        if (FW.holdings()?[o.region] == U.realms().byId?[o.region]?.provinces.len())
            settle(o, "kept", dead)
    }
    else if (o.kind == "dark") {
        if (o.taken.len() >= L.DARK_GOAL)
            settle(o, "kept", dead)
    }
    else if (o.kind == "yield") {
        let mine = U.ownedProvinces(cw())
        if (o.mine.findindex(@(_v, p) !(p in mine)) != null)
            settle(o, "broken", dead)
        else
            o.mine = mine
    }
    else if (ourTurn()) {
        let n = newWar(o)
        if (n != null) {
            say($"war on {n} in our own turn")
            settle(o, "broken", dead)
        }
    }
}

// a script declared war between us and that faction in our own turn (arrivals, revival, invasions): not the king's doing
function notOurs(name) {
    let o = S().cur
    if (o != null)
        o.wars[name] <- true
}

// --- the reign (reigns.nut) --------------------------------------------------------------------------------------------------
function swear(label, name, school, oath) {
    let st = S()
    st.cur = null
    if (oath == null || !active())
        return
    st.cur = { kind = oath.kind, region = oath.region, name = oath.name, king = label, kingName = name, school, t0 = turnNow(), year = yearNow(),
        taken = {}, mine = U.ownedProvinces(cw()), wars = warsNow(), warsAt = turnNow(), result = "", ended = 0 }
    say($"{name} swears {L.clause(oath)}")
}

// his reign is over: the last word on his oath, before the verdict is scored. -> { kind, region, name, result } or null
function close() {
    let st = S()
    let o = st.cur
    if (o == null)
        return null
    look(true)
    if (o.result == "")
        settle(o, L.atDeath(o.kind, turnNow() - o.t0), true)
    foreach (k in ["taken", "mine", "wars", "warsAt"])
        o.$rawdelete(k)
    st.past.append(o)
    while (st.past.len() > PAST_KEEP)
        st.past.remove(0)
    st.cur = null
    return { kind = o.kind, region = o.region, name = o.name, result = o.result }
}

// --- wiring ------------------------------------------------------------------------------------------------------------------
function safely(what, fn) {
    try { fn() } catch (e) { say($"{what} failed: {e}") }
}

::events.on("FactionTurnStart", function(e) {
    if (e?.faction?.name != CW || !U.mapUp() || !active())
        return
    safely("turn start", function() {
        let o = S().cur
        if (o != null) {
            o.wars = warsNow()       // whatever others declared since our last turn is none of his doing
            o.warsAt = turnNow()
        }
        look()
        pay()
    })
})

U.onMapReady("kings_oath", pay)      // a save made between the letter and the army

::events.on("FactionTurnEnd", function(e) {
    if (e?.faction?.name == CW && U.mapUp() && active())
        safely("turn end", look)
})

local ticks = 0
::events.on("campaignTick", function(...) {
    if (++ticks % POLL != 0 || !U.mapUp() || ::persistent?.kingsOath?.cur?.kind != "peace")
        return
    if (active() && ourTurn())
        safely("wars", look)
})

::events.on("GeneralCaptureSettlement", function(e) {
    if (!U.mapUp() || !active() || S().cur == null)
        return
    safely("capture", function() {
        let s = e?.settlement
        if (e?.faction?.name == CW && s != null && !s.isMinorSettlement && e?.targetFaction?.name in DARK) {
            let p = ::stratMap.region(s.regionId)?.name
            if (p != null)
                S().cur.taken[p] <- true
        }
        if (ourTurn())
            U.whenSafe("kings_oath", @() look())
    })
})

// --- the Chronicle's pages -------------------------------------------------------------------------------------------------
function progress(o) {
    if (o.result != "")
        return ""
    let years = turnNow() - o.t0
    if (o.kind == "liberate") {
        let all = U.realms().byId?[o.region]?.provinces.len() ?? 0
        return $"{FW.holdings()?[o.region] ?? 0} of {all} provinces are ours"
    }
    if (o.kind == "dark")
        return $"{o.taken.len()} of {L.DARK_GOAL} taken"
    if (years < 1)
        return $"sworn this year, {L.MIN_TURNS} years needed"
    let span = $"{years} {years == 1 ? "year" : "years"}"
    return years >= L.MIN_TURNS ? $"kept for {span}" : $"kept for {span}, {L.MIN_TURNS} needed"
}

function view() {
    let st = S()
    return { cur = st.cur, past = st.past, owed = st.owed.len() }
}

return { deal, swear, close, look, notOurs, world, progress, view, pay, warsNow }
