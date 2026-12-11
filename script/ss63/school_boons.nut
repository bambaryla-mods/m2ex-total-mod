// School realm boons (phase 3 of the school rework, 2026-11-12). CORE module.
//
// A realm region QUALIFIES when the Commonwealth holds all of it and its chosen school is established in every province
// (schools.nut). Qualifying regions of the same school that touch each other (land frontiers of any of their provinces)
// form a cluster. The largest cluster of each school gives a faction-wide boon:
//
//   school     3+ regions (tier 1)                                      5+ regions (tier 2)
//   Britonus   guns + artillery: 15% cheaper, replenish 1 turn faster   + those units are trained at experience 1
//   Polonus    cavalry: the same                                        + the same
//   Romanus    sword & shield infantry: the same                        + the same
//   Burgher    basic units: pool max +1, replenish 1 turn faster         + the same
//   Native     SS63_NATIVE_MIL = 1: a trickle of militia mixed units    SS63_NATIVE_PRO = 1: the professional tier too
//              (0.25 a turn, max 1) in every province without a native school  (EDB lines by gen_school_migration.py)
//
// Unit categories and the recruit lines to edit come from school_boon_data.nut (gen_school_migration.py): the lines it
// appended sit at the END of each level's recruitment list, so they are the last n entries; each is verified by unit
// name and its file numbers before it is touched. Cost, replenish and max edits are live database edits that are NOT
// saved, so everything is recomputed from the file values on load and at every Commonwealth turn start (idempotent).
// A discount on a unit other factions also own is paid back as a refund on UnitTrained instead of editing the type, at
// the factor in force when the unit was queued (noted at each Commonwealth turn end, see noteQueues).
//
// PENALTY (user, 2026-11-12): a nation school held by less than a third of the qualifying non-native regions is
// UNDER-REPRESENTED: its category costs 15% more and refreshes 1 turn slower (Burgher: pool max -1, slower refresh),
// and its cluster boon (veterans included) is switched off. It applies from the first qualifying region. Native
// regions are left out of the count and native has no penalty. A surcharge on a shared unit is charged on UnitTrained.

let D = require("ss63.school_boon_data")
let R = require("ss63.realm_data")
let U = require("ss63.util")

const FACTION = "commonwealth"
const DISCOUNT = 0.15
const TIER1 = 3
const TIER2 = 5
const VETERAN_XP = 1
const UNDER_SHARE = 0.3334   // less than a third of the regions = under-represented

// school -> the unit category it boosts
let CAT = { britonus = "gun", polonus = "cavalry", romanus = "sword", burgher = "basic" }
let LABEL = { britonus = "Britonus", polonus = "Polonus", romanus = "Romanus", burgher = "Burgher", native = "Native" }
let EFFECT = {
    britonus = "guns & artillery 15% cheaper, refresh 1 turn faster"
    polonus = "cavalry 15% cheaper, refresh 1 turn faster"
    romanus = "sword & shield infantry 15% cheaper, refresh 1 turn faster"
    burgher = "basic units: +1 pool, refresh 1 turn faster"
    native = "native militia trickle across the realm"
}
let PENALTY = {
    britonus = "guns & artillery 15% dearer, refresh 1 turn slower"
    polonus = "cavalry 15% dearer, refresh 1 turn slower"
    romanus = "sword & shield infantry 15% dearer, refresh 1 turn slower"
    burgher = "basic units: -1 pool, refresh 1 turn slower"
}
let EFFECT2 = {
    britonus = "guns & artillery trained as veterans"
    polonus = "cavalry trained as veterans"
    romanus = "sword & shield infantry trained as veterans"
    burgher = "basic units trained as veterans"
    native = "native professionals trickle too"
}

function say(msg) {
    println($"ss63.school_boons: {msg}")
}

// --- clusters -----------------------------------------------------------------------------------------------------
local graph = null    // region id -> { region id: true } of touching realm regions

function buildGraph(S) {
    let g = {}
    foreach (r in R.regions) {
        let near = {}
        foreach (p in r.provinces) {
            let reg = ::stratMap.findRegion(p)
            if (reg == null)
                continue
            for (local i = 0; i < reg.neighbourCount; i++) {
                let other = reg.neighbour(i)?.region?.name
                let rid = other == null ? null : S.regionIdOf(other)
                if (rid != null && rid != r.id)
                    near[rid] <- true
            }
        }
        g[r.id] <- near
    }
    return g
}

function qualifies(S, rid) {
    if (!S.regionEstablished(rid))
        return false
    foreach (p in S.regionById[rid].provinces) {
        if (::stratMap.findRegion(p)?.faction?.name != FACTION)
            return false
    }
    return true
}

// [{ school, regions = [ids] }] for every cluster of 2+ regions, biggest first
function clusters() {
    let S = require("ss63.schools")
    if (graph == null)
        graph = buildGraph(S)
    let ok = {}
    let transit = {}     // native protectorates (2026-11-23): neither join nor break a cluster - walked through, not counted
    foreach (r in R.regions) {
        let sch = S.regionSchool(r.id)
        if (sch == "native")
            transit[r.id] <- true
        else if (qualifies(S, r.id) && sch != "renaissance")   // no cluster boon (design 2026-11-14)
            ok[r.id] <- sch
    }
    let seen = {}
    let out = []
    foreach (rid, school in ok) {
        if (rid in seen)
            continue
        let members = []
        let stack = [rid]
        let passed = {}                  // native regions walked through for THIS cluster
        seen[rid] <- true
        while (stack.len() > 0) {
            let cur = stack.pop()
            if (!(cur in transit))
                members.append(cur)
            foreach (nb, _t in graph[cur]) {
                if (nb in transit) {
                    if (!(nb in passed)) {
                        passed[nb] <- true
                        stack.append(nb)
                    }
                }
                else if (!(nb in seen) && ok?[nb] == school) {
                    seen[nb] <- true
                    stack.append(nb)
                }
            }
        }
        if (members.len() >= 2)
            out.append({ school, regions = members })
    }
    out.sort(@(a, b) b.regions.len() <=> a.regions.len())
    return out
}

// school -> 0 / 1 / 2
function tiers(cl) {
    let t = { britonus = 0, polonus = 0, romanus = 0, burgher = 0, native = 0 }
    foreach (c in cl) {
        let n = c.regions.len()
        let lvl = n >= TIER2 ? 2 : n >= TIER1 ? 1 : 0
        if (lvl > t[c.school])
            t[c.school] = lvl
    }
    return t
}

// school -> its share of the qualifying non-native regions; {} while there are none
function shares() {
    let S = require("ss63.schools")
    let n = { britonus = 0, polonus = 0, romanus = 0, burgher = 0 }
    local total = 0
    foreach (r in R.regions) {
        let school = S.regionSchool(r.id)
        if (school == null || !(school in n) || !qualifies(S, r.id))
            continue
        n[school]++
        total++
    }
    let out = {}
    if (total == 0)
        return out
    foreach (school, k in n)
        out[school] <- k.tofloat() / total
    return out
}

// --- applying -----------------------------------------------------------------------------------------------------
local active = { britonus = 0, polonus = 0, romanus = 0, burgher = 0, native = 0 }
local penalised = {}     // school -> true while under-represented
local lastShares = {}
local lastCluster = []
local warned = {}

function slower(r) {
    if (r <= 0.0)
        return r
    return 1.0 / (1.0 / r + 1.0)
}

function faster(r) {
    if (r <= 0.0 || r >= 1.0)
        return r
    let turns = 1.0 / r
    return turns <= 2.0 ? 1.0 : 1.0 / (turns - 1.0)
}

// what touches a unit: [{ school, dir }] - dir 1 = boon (tier >= 1), -1 = under-represented
function effectsOf(unit) {
    let out = []
    let cats = D.units?[unit]?.cats ?? []
    foreach (school, cat in CAT) {
        if (cats.indexof(cat) == null)
            continue
        if (school in penalised)
            out.append({ school, dir = -1 })
        else if (active[school] >= 1)
            out.append({ school, dir = 1 })
    }
    return out
}

// recruit cost multiplier from the non-burgher effects
function costFactor(unit) {
    local f = 1.0
    foreach (e in effectsOf(unit)) {
        if (e.school != "burgher")
            f *= e.dir > 0 ? (1.0 - DISCOUNT) : (1.0 + DISCOUNT)
    }
    return f
}

function applyLines() {
    local edited = 0
    foreach (entry in D.lines) {
        let chain = ::buildings.byName(entry.chain)
        let level = chain == null ? null : ::buildings.level(chain, entry.level)
        if (level == null)
            continue
        let n = ::buildings.capabilityCount(level, 1)
        let first = n - entry.units.len()
        // verify the whole block first
        local ok = first >= 0
        for (local k = 0; ok && k < entry.units.len(); k++) {
            let node = ::buildings.capability(level, 1, first + k)
            if (node == null || ::units.at(::buildings.capabilityPayload(node))?.name != entry.units[k][0])
                ok = false
        }
        if (!ok) {
            if (!(entry.name in warned)) {
                warned[entry.name] <- true
                error($"ss63.school_boons: {entry.chain}/{entry.name}: the last {entry.units.len()} recruit lines are not ours, left alone\n")
            }
            continue
        }
        for (local k = 0; k < entry.units.len(); k++) {
            let u = entry.units[k]
            let node = ::buildings.capability(level, 1, first + k)
            local r = u[1].tofloat()
            local m = u[2].tofloat()
            foreach (e in effectsOf(u[0])) {
                r = e.dir > 0 ? faster(r) : slower(r)
                if (e.school == "burgher")
                    m = e.dir > 0 ? m + 1.0 : (m > 1.0 ? m - 1.0 : m)
            }
            if (::buildings.capabilityReplenishment(node) != r) {
                ::buildings.setCapabilityReplenishment(node, r)
                edited++
            }
            if (::buildings.capabilityMaxUnits(node) != m) {
                ::buildings.setCapabilityMaxUnits(node, m)
                edited++
            }
        }
    }
    return edited
}

// 15% off (boon) or on (under-represented) the recruit cost of the Commonwealth-only units of a category; everything
// else at its file cost
function applyCosts() {
    foreach (unit, info in D.units) {
        let t = ::units.get(unit)
        if (t == null || !info.excl)
            continue
        let want = (info.cost * costFactor(unit) + 0.5).tointeger()
        if (t.recruitCost != want)
            t.recruitCost = want
    }
}

function applyCounters() {
    let c = ::game.campaign()
    c.setEventCounter("SS63_NATIVE_MIL", active.native >= 1 ? 1 : 0)
    c.setEventCounter("SS63_NATIVE_PRO", active.native >= 2 ? 1 : 0)
}

function apply() {
    let c = ::game.campaign()
    if (c == null || !c.isOpen)
        return
    let changed = []
    lastCluster = clusters()
    let t = tiers(lastCluster)
    lastShares = shares()
    let pen = {}
    foreach (school, share in lastShares) {
        if (share < UNDER_SHARE) {
            pen[school] <- true
            t[school] = 0          // an under-represented school loses its boon
        }
    }
    // the crown boon (reigns.nut, the elected king's school): one tier up, and never under-represented while he reigns
    local king = null
    try { king = require("ss63.reigns").kingSchool() } catch (_e) {}
    if (king != null && (king in t)) {
        if (king in pen)
            pen.$rawdelete(king)
        let own = tiers(lastCluster)?[king] ?? 0
        t[king] = own >= 2 ? 2 : own + 1
    }
    foreach (school, _v in pen) {
        if (!(school in penalised))
            changed.append($"{school} under-represented")
    }
    penalised = pen
    foreach (school, lvl in t) {
        if (active[school] != lvl)
            changed.append($"{school} {active[school]}->{lvl}")
    }
    active = t
    applyCounters()
    applyCosts()
    let edited = applyLines()
    if (changed.len() > 0 || edited > 0)
        say($"tiers [{", ".join(changed)}], {edited} recruit line value(s) set")
}

function safeApply() {
    try {
        apply()
    }
    catch (e) {
        error($"ss63.school_boons: apply failed: {e}\n")
    }
}

// --- training: veterans and refunds -------------------------------------------------------------------------------
// A shared unit type keeps its file cost, so its discount (or surcharge) is settled on UnitTrained. The engine charged
// the cost when the unit was QUEUED, and the boons can change at a Commonwealth turn start in between, so the factor
// used is the one noted for the queued item: at every Commonwealth turn end each settlement's queued shared units are
// noted in queue order, a newly queued one with today's factor, one noted before keeping its own.
// State (saved): ::persistent.schoolBoons = { queued = { settlement -> [[unit type, factor]] } }
function queuedNotes() {
    return U.saved("schoolBoons", { queued = {} })
}

// the first note of this unit type in the list (taken out of it), or null
function takeNote(notes, name) {
    if (notes == null)
        return null
    foreach (j, o in notes) {
        if (o[0] == name) {
            notes.remove(j)
            return o[1]
        }
    }
    return null
}

function noteQueues() {
    let f = U.factionNamed(FACTION)
    if (f == null)
        return
    let st = queuedNotes()
    let next = {}
    for (local i = 0; i < f.settlementCount; ++i) {
        let s = f.settlement(i)
        if (s == null)
            continue
        let old = clone (st.queued?[s.name] ?? [])
        let notes = []
        for (local k = 0; k < (s.recruitmentQueueCount ?? 0); ++k) {
            let name = s.queuedRecruitment(k)?.unitType?.name
            let info = name == null ? null : D.units?[name]
            if (info == null || info.excl)
                continue
            notes.append([name, takeNote(old, name) ?? costFactor(name)])
        }
        if (notes.len() > 0)
            next[s.name] <- notes
    }
    st.queued = next
}

function onTrained(e) {
    let unit = e?.unit
    let f = e?.faction ?? unit?.army?.faction
    if (unit == null || f?.name != FACTION)
        return
    let name = unit.type?.name
    let info = name == null ? null : D.units?[name]
    if (info == null)
        return
    local veteran = false
    foreach (eff in effectsOf(name)) {
        if (eff.dir > 0 && active[eff.school] >= 2)
            veteran = true
    }
    if (veteran && (unit.experience ?? 0) < VETERAN_XP)
        unit.experience = VETERAN_XP
    // a shared unit type keeps its file cost: pay the discount back, or charge the surcharge, at the queue-time factor
    if (!info.excl) {
        let factor = takeNote(queuedNotes().queued?[e?.settlement?.name ?? ""], name) ?? costFactor(name)
        let diff = (info.cost * (1.0 - factor)).tointeger()
        if (diff != 0)
            f.money = f.money + diff
    }
}

// --- for the map -----------------------------------------------------------------------------------------------------
// [{ school, label, size, tier, text, regions, bad }]: every cluster that gives a boon, then every under-represented
// school (bad = true, size = its share in percent)
function status() {
    let out = []
    let best = {}
    foreach (c in lastCluster) {
        let n = c.regions.len()
        if (n < TIER1 || c.school in best || c.school in penalised)
            continue
        best[c.school] <- true
        let tier = n >= TIER2 ? 2 : 1
        let text = tier == 2 ? $"{EFFECT[c.school]}; {EFFECT2[c.school]}" : EFFECT[c.school]
        out.append({ school = c.school, label = LABEL[c.school], size = n, tier, text, regions = c.regions, bad = false })
    }
    foreach (school in ["polonus", "britonus", "romanus", "burgher"]) {
        if (school in penalised)
            out.append({ school, label = LABEL[school], size = ((lastShares?[school] ?? 0.0) * 100 + 0.5).tointeger(),
                tier = 0, text = PENALTY[school], regions = [], bad = true })
    }
    return out
}

// region id -> tier of the boon cluster it belongs to (1 or 2)
function regionTiers() {
    let out = {}
    foreach (s in status()) {
        if (s.bad)
            continue
        foreach (rid in s.regions)
            out[rid] <- s.tier
    }
    return out
}

// --- wiring ---------------------------------------------------------------------------------------------------------
// once per campaign load (the live edits survive a battle); registered after schools.nut, so its load pass runs first
U.onMapReady("school_boons", safeApply)

::events.on("FactionTurnEnd", function(e) {
    if (e?.faction?.name != FACTION)
        return
    try {
        noteQueues()
    }
    catch (err) {
        error($"ss63.school_boons: noting the queues failed: {err}\n")
    }
})

// registered after schools.nut (CORE_MODULES order), so progress has run when this recomputes
::events.on("PreFactionTurnStart", function(e) {
    if (e?.faction?.name == FACTION)
        safeApply()
})

::events.on("UnitTrained", function(e) {
    try {
        onTrained(e)
    }
    catch (err) {
        error($"ss63.school_boons: UnitTrained failed: {err}\n")
    }
})

return { apply = safeApply, clusters, status, regionTiers, active = @() active }
