// Schools of the Realm, chosen per region (2026-11-12). CORE module.
//
// When the Commonwealth holds ANY province of a realm region (realm_data.nut `regions`, clusters of 1-5 provinces)
// that has no school yet, the region is queued (early lock-in, 2026-11-20; it used to wait for every province) and the player chooses who takes it (school_choice.nut draws the
// prompt over the Schools map):
//   polonus / britonus / romanus / burgher - established ONE PROVINCE PER TURN (capital first), so a region of N
//                                            provinces takes N turns; a province not held waits, and joins the
//                                            region's school without a new prompt once it is taken
//   native                                 - instant; only offered where a native people lives (a lore_* tag) or the
//                                            region belongs to a historical nation (renaissance_data.nut realms).
//                                            Since 2026-11-18 it also holds the old Renaissance school: native
//                                            provinces offer the national units of every historical nation whose realm
//                                            regions the Commonwealth holds (renaissance.nut sets the counters)
// The choice is stored per province and never changes, even when the province is lost and retaken.
// Price: 10000 x (1 - that school's share of the provinces the Commonwealth holds now), at least 1000.
//
// An established province gets the hidden resource school_<id>, which the EDB recruit lines require. Hidden resources
// set by script are NOT saved (the engine rebuilds them from descr_regions on load), so they are re-applied on every
// map load and Commonwealth turn start. Recruit pools only re-read requirements at the turn-start pool update, which is
// why progress runs in PreFactionTurnStart.
// Elite units (2026-11-20, docs/features/2026-11-20-school-early-lockin.md): the EDB lines of every nation-school unit
// outside its early set also require hidden_resource region_full (_session_tools/school_elite_lock.py), which is set on
// every province of a region that the Commonwealth holds whole with every province established (regionFull).
// Power pass (2026-11-22): tiers come from _session_tools/cw_tiers.py; school_<id> is also set on PENDING provinces,
// and cw_noschool / cw_mil / region_cap / region_noncap gate volunteers, militia, elites and professionals
// (school_elite_lock.py is retired).
//
// Also gives the *_Schooling general traits once the school buildings are gone (the EDCT triggers needed them).
//
// State (saved): ::persistent.schools = {
//   prov     = { "<Province>": { s = "<school id>", done = bool } }
//   assigned = { "<region id>": { s, turn } }
//   queue    = [region id]                 waiting for the player's choice
//   later    = { "<region id>": turn }     "decide later": not asked again before that turn has passed
//   detected = { "<region id>": turn }     first seen with a held province; queued from the next turn on
//   lastProgressTurn
// }

let R = require("ss63.realm_data")
let U = require("ss63.util")

const FACTION = "commonwealth"
const BASE_COST = 10000
const MIN_COST = 1000
const FULL_RES = "region_full"
let TIER_RES = ["cw_noschool", "cw_mil", "region_cap", "region_noncap"]   // power pass 2026-11-22

// id -> trait (the school's people key: name pool, bodyguard and title words in cw_generals, school_pools; NOT a
// character trait any more - lineage traits were dropped 2026-11-16), Schooling trait, hidden resource, label
let SCHOOLS = {
    polonus  = { trait = "Polonus",   schooling = "Polonus_Schooling", res = "school_polonus",  label = "Polonus" }
    romanus  = { trait = "Romanus",   schooling = "Roman_Schooling",   res = "school_romanus",  label = "Romanus" }
    britonus = { trait = "Britonus",  schooling = "British_Schooling", res = "school_britonus", label = "Britonus" }
    burgher  = { trait = "Burgensis", schooling = "Burger_Schooling",  res = "school_burgher",  label = "Burgher" }
}
// renaissance was merged into native (user, 2026-11-18)
// native removed (secondary castles, 2026-11-26): regional troops come from castles (castles.nut); migrateNative re-asks
let ORDER = ["polonus", "britonus", "romanus", "burgher"]

local PROT = null
try { PROT = require("ss63.protectorate_data") } catch (_e) { PROT = { nations = {}, regionNation = {} } }
let LORES = [["lore_dunedain", "Eneidain"], ["lore_elven", "Elven"], ["lore_dwarven", "Dwarven"], ["lore_northmen", "Northmen"]]

function say(msg) {
    println($"ss63.schools: {msg}")
}

function P() {
    return U.saved("schools", { prov = {}, assigned = {}, queue = [], later = {}, detected = {}, lastProgressTurn = -1, pupils = {}, free = {} })
}

let regionById = U.realms().byId

// provinces in establishing order: the capital first, then the list order
function orderOf(r) {
    let out = [r.capital]
    foreach (p in r.provinces) {
        if (p != r.capital)
            out.append(p)
    }
    return out
}

function cw() {
    return U.factionNamed(FACTION)
}

function held(prov) {
    return ::stratMap.findRegion(prov)?.faction?.name == FACTION
}

function turnNow() {
    return ::game.campaign()?.turnNumber ?? 0
}

// --- queries ------------------------------------------------------------------------------------------------------
function schoolOf(prov) {
    let e = P().prov?[prov]
    return (e != null && e.done) ? e.s : null
}

function pendingOf(prov) {
    let e = P().prov?[prov]
    return (e != null && !e.done) ? e.s : null
}

function regionSchool(regionId) {
    return P().assigned?[regionId]?.s
}

function regionIdOf(prov) {
    return U.realms().byProvince?[prov]?.id
}

// true when every province of the region is established
function regionEstablished(regionId) {
    let r = regionById?[regionId]
    if (r == null || regionSchool(regionId) == null)
        return false
    foreach (p in r.provinces) {
        if (schoolOf(p) == null)
            return false
    }
    return true
}

// true when the Commonwealth holds every province of the region and every one is established: elites recruit there
function regionFull(regionId) {
    if (!regionEstablished(regionId))
        return false
    foreach (p in regionById[regionId].provinces) {
        if (!held(p))
            return false
    }
    // secondary castles (2026-11-26): every castle that has risen in the region must be the Commonwealth's too
    try {
        foreach (c in require("ss63.castles").castlesIn(regionId))
            if (c.s.owner?.name != FACTION)
                return false
    }
    catch (_e) {}
    return true
}

// Over the provinces the Commonwealth holds now: { total, done = {id: n}, pend = {id: n}, none }
function stats() {
    let out = { total = 0, done = {}, pend = {}, none = 0 }
    foreach (id in ORDER) {
        out.done[id] <- 0
        out.pend[id] <- 0
    }
    let f = cw()
    if (f == null)
        return out
    let n = ::stratMap.regionCount()
    for (local i = 0; i < n; i++) {
        let reg = ::stratMap.region(i)
        if (reg == null || reg.isSea || reg.faction?.name != FACTION)
            continue
        out.total++
        let e = P().prov?[reg.name]
        if (e == null || !(e.s in out.done))   // an old native entry before migrateNative ran
            out.none++
        else if (e.done)
            out.done[e.s]++
        else
            out.pend[e.s]++
    }
    return out
}

function costOf(school) {
    let st = stats()
    if (st.total == 0)
        return BASE_COST
    let share = (st.done[school] + st.pend[school]).tofloat() / st.total
    let c = (BASE_COST * (1.0 - share) + 0.5).tointeger()
    return c < MIN_COST ? MIN_COST : c
}

// the native peoples living in the region: ["Dunedain", ..., "Bohemia", ...] - lore peoples, then the historical
// nations whose realms include it (empty = native cannot be chosen)
// Native Protectorates (2026-11-23, docs/features/2026-11-23-europa-protectorates-design.md B): the native school is
// offered ONLY in the protectorate regions (protectorate_data.nut, generated by _session_tools/protectorate_build.py);
// the old lore-people / Renaissance-nation offers are gone (user-confirmed).
// Home regions are gone too (2026-12-14): a region's nation is the one that signed a Foreign Legion Agreement for it
// (legion_agreements.nut); hidden resource prot_<nation> on its provinces gates that nation's units (EDB).
function protectorateOf(regionId) {
    return require("ss63.legion_agreements").nationOf(regionId)
}

// the native school is gone (2026-11-26): nobody can choose it any more
function nativeFamilies(_regionId) {
    return []
}

// a region whose native school was dissolved chooses again for free (migrateNative)
function isFree(regionId) {
    return P().free?[regionId] == true
}

function queueHead() {
    let q = P().queue
    return q.len() > 0 ? q[0] : null
}

// --- hidden resources -----------------------------------------------------------------------------------------------
local resourcesOk = null

function checkResources() {
    if (resourcesOk != null)
        return resourcesOk
    let declared = {}
    try {
        let n = ::buildings.hiddenResourceCount()
        for (local i = 0; i < n; i++)
            declared[::buildings.hiddenResourceName(i)] <- true
    }
    catch (e) {
        error($"ss63.schools: cannot list hidden resources: {e}\n")
    }
    local ok = true
    foreach (_id, sch in SCHOOLS) {
        if (!(sch.res in declared)) {
            error($"ss63.schools: hidden resource {sch.res} is not declared in export_descr_buildings.txt\n")
            ok = false
        }
    }
    let needed = [FULL_RES]
    needed.extend(TIER_RES)
    foreach (_nid, nat in PROT.nations)          // protectorates: 28 more (98 in all, past the 84 tested on M2EX)
        needed.append(nat.res)
    error($"ss63.schools: engine registered {declared.len()} hidden resources\n")
    foreach (r in needed) {
        if (!(r in declared)) {
            error($"ss63.schools: hidden resource {r} is not declared in export_descr_buildings.txt\n")
            ok = false
        }
    }
    resourcesOk = ok
    return ok
}

// set school_<id> on every established province, clear every other school resource; region_full on full regions
function applyHidden() {
    if (!checkResources())
        return
    let n = ::stratMap.regionCount()
    local on = 0
    local full = 0
    let fullCache = {}
    for (local i = 0; i < n; i++) {
        let reg = ::stratMap.region(i)
        if (reg == null || reg.isSea)
            continue
        // power pass (2026-11-22): a PENDING school counts too - militia is recruitable while the school is established
        let s = schoolOf(reg.name) ?? pendingOf(reg.name)
        foreach (id, sch in SCHOOLS) {
            let want = id == s
            if (reg.hasHiddenResource(sch.res) != want)
                reg.setHiddenResource(sch.res, want)
        }
        if (s != null)
            on++
        let rid = regionIdOf(reg.name)
        if (rid != null && !(rid in fullCache))
            fullCache[rid] <- regionFull(rid)
        let wantFull = rid != null && fullCache[rid]
        if (reg.hasHiddenResource(FULL_RES) != wantFull)
            reg.setHiddenResource(FULL_RES, wantFull)
        if (wantFull)
            full++
        // tier gates (docs/features/2026-11-21-cw-power-pass.md, Revision 2; EDB lines by _session_tools/cw_recruit_rules.py)
        let isCap = rid != null && regionById?[rid]?.capital == reg.name
        let gates = {
            cw_noschool = schoolOf(reg.name) == null       // volunteers: until the province is established (user 2026-11-25; pending still offers them)
            cw_mil = s != null                             // militia: any schooled province, the capital too (user 2026-11-22, option C)
            region_cap = isCap                             // elites (with region_full): only the region capital
            region_noncap = rid != null && !isCap          // professionals (with region_full): every other province
        }
        foreach (res, w in gates) {
            if (reg.hasHiddenResource(res) != w)
                reg.setHiddenResource(res, w)
        }
        // foreign legions (2026-12-14): prot_<nation> on every province of its headquarters region, whatever the school;
        // the Keep lines in castles also need region_full (castle_keep.py)
        let pn = rid != null ? protectorateOf(rid) : null
        foreach (nid, nat in PROT.nations) {
            let w = pn == nid
            if (reg.hasHiddenResource(nat.res) != w)
                reg.setHiddenResource(nat.res, w)
        }
    }
    say($"hidden resources applied to {on} province(s), {full} in full regions (elites)")
}

// other modules that read the school state re-run here
function notifyChanged() {
    foreach (m in ["ss63.school_pools", "ss63.school_boons"]) {
        try {
            require(m).apply()
        }
        catch (e) {
            say($"{m} refresh failed: {e}")
        }
    }
}

// --- choosing -------------------------------------------------------------------------------------------------------
function dequeue(regionId) {
    let q = P().queue
    let idx = q.indexof(regionId)
    if (idx != null)
        q.remove(idx)
}

// Returns null on success, else the reason it was refused. free = no charge (AI, dev scripts).
function choose(regionId, school, free = false) {
    let r = regionById?[regionId]
    if (r == null)
        return "unknown region"
    if (!(school in SCHOOLS))
        return "unknown school"
    if (regionSchool(regionId) != null)
        return "this region already has a school"
    let f = cw()
    if (f == null)
        return "the Commonwealth is gone"
    if (isFree(regionId)) {
        free = true
        P().free.$rawdelete(regionId)
    }
    if (!free) {
        let price = costOf(school)
        if (f.money < price)
            return $"not enough gold ({price} needed)"
        f.money = f.money - price
    }
    let st = P()
    let instant = false
    foreach (p in r.provinces) {
        if (!(p in st.prov))     // a province can never change its school
            st.prov[p] <- { s = school, done = instant && held(p) }
    }
    st.assigned[regionId] <- { s = school, turn = turnNow() }
    dequeue(regionId)
    if (regionId in st.later)
        st.later.$rawdelete(regionId)
    say($"{r.name} -> {school}" + (instant ? " (instant)" : $" ({r.provinces.len()} turns)"))
    if (instant) {
        applyHidden()
        notifyChanged()
        foreach (p in r.provinces)
            if (st.prov[p].done && st.prov[p].s == school)
                try { require("ss63.scars").onEstablished(p, school) } catch (_e) {}
    }
    return null
}

function later(regionId) {
    dequeue(regionId)
    P().later[regionId] <- turnNow()
}

// --- the native school dissolved (secondary castles, 2026-11-26) ------------------------------------------------------
// Every region that chose native loses that choice and is asked again (free) from the next sweep; its native province
// entries go too. Protectorate units already raised are kept. Runs once (flag nativeMigrated).
function migrateNative() {
    let st = P()
    if (st?.nativeMigrated == true)
        return 0
    local n = 0
    foreach (rid, a in clone st.assigned) {
        if (a.s != "native")
            continue
        st.assigned.$rawdelete(rid)
        if (rid in st.later)
            st.later.$rawdelete(rid)
        st.free[rid] <- true
        st.detected[rid] <- turnNow() - 1     // queued at the next sweep
        n++
    }
    foreach (p, e in clone st.prov)
        if (e.s == "native")
            st.prov.$rawdelete(p)
    st.nativeMigrated <- true
    error($"ss63.schools: native school dissolved in {n} region(s); they will be asked again (free)\n")
    return n
}

// --- conquest sweep ---------------------------------------------------------------------------------------------------
// the local (human) faction; isPlayerControlled reads false while the map is loading
function isPlayer(f) {
    return ::game.localFaction()?.name == f.name
}

function sweep() {
    let f = cw()
    if (f == null)
        return
    let st = P()
    let now = turnNow()
    local aiChose = false
    // a queued region whose last held province was lost before the player chose leaves the queue
    foreach (rid in clone st.queue) {
        let rq = regionById?[rid]
        if (rq == null || rq.provinces.filter(@(p) held(p)).len() == 0)
            dequeue(rid)
    }
    foreach (r in R.regions) {
        if (r.id in st.assigned || st.queue.indexof(r.id) != null)
            continue
        if ((st.later?[r.id] ?? -1) >= now)
            continue
        local any = false
        foreach (p in r.provinces) {
            if (held(p)) {
                any = true
                break
            }
        }
        if (!any) {
            if (r.id in st.detected)
                st.detected.$rawdelete(r.id)
            continue
        }
        // the choice waits one turn after the first province is seen (user 2026-11-21: no prompt on turn 0)
        if (!(r.id in st.detected)) {
            st.detected[r.id] <- now
            continue
        }
        if (st.detected[r.id] >= now)
            continue
        if (!isPlayer(f)) {
            choose(r.id, "polonus", true)    // the AI Commonwealth: Polonus at once, so it can still recruit
            foreach (p in r.provinces)
                st.prov[p].done = true
            aiChose = true
            continue
        }
        st.queue.append(r.id)
        say($"{r.name}: first province taken, waiting for the player's choice")
    }
    if (aiChose)
        applyHidden()
}

// --- establishing: one province per region per Commonwealth turn ----------------------------------------------------
function progress() {
    let st = P()
    let now = turnNow()
    if (st.lastProgressTurn == now)
        return
    st.lastProgressTurn = now
    local changed = 0
    foreach (regionId, a in st.assigned) {
        let r = regionById?[regionId]
        if (r == null || a.turn >= now)      // chosen this very turn: the first province is done next turn
            continue
        foreach (p in orderOf(r)) {
            let e = st.prov?[p]
            if (e == null || e.done || e.s != a.s || !held(p))
                continue
            e.done = true
            changed++
            say($"{p} established as {e.s}")
            try { require("ss63.scars").onEstablished(p, e.s) } catch (_e) {}
            if (e.s != "native")     // native is instant: every held province at once
                break
        }
    }
    if (changed > 0)
        notifyChanged()
}


// --- which school a general learnt (user 2026-11-16: one school per general, never swapped) ----------------------
// pupils = { label -> school id }: set at his first schooling point, so points below level 1 already bind him.
function labelOf(rec) {
    return require("ss63.labels").ensureLabel(rec)
}

// the school id this general is bound to, or null when he has not started any
function pupilOf(rec) {
    let pupils = P().pupils
    let label = labelOf(rec)
    if (label in pupils)
        return pupils[label]
    foreach (id in ORDER) { // schooled by descr_strat (starting generals) or before this lock existed
        if ((rec.traitLevel(SCHOOLS[id].schooling) ?? 0) > 0) {
            pupils[label] <- id
            return id
        }
    }
    return null
}

// bind him to `id` (any allegiance key, e.g. "apostate"), or clear the binding with null (allegiance.swear, 2026-11-29)
function bindPupil(rec, id) {
    let pupils = P().pupils
    let label = labelOf(rec)
    if (id == null) {
        if (label in pupils)
            pupils.$rawdelete(label)
    }
    else
        pupils[label] <- id
}

// teach him school `id`: pts schooling points, or null = straight to level 1. False if he is bound to another school.
function learn(rec, id, pts) {
    let cur = pupilOf(rec)
    if (cur != null && cur != id)
        return false
    P().pupils[labelOf(rec)] <- id
    if (pts == null)
        rec.addTrait(SCHOOLS[id].schooling, 1)
    else
        rec.addTraitPoints(SCHOOLS[id].schooling, pts)
    return true
}

// grantSchooling (25% a turn in a schooled town) was REMOVED 2026-11-29: a general is sworn only by the bodyguard window.

// --- wiring ---------------------------------------------------------------------------------------------------------
function safe(name, fn) {
    try {
        fn()
    }
    catch (e) {
        error($"ss63.schools: {name} failed: {e}\n")
    }
}

// once per campaign load: the hidden resources set here survive a battle, so the map opening again after one does
// not need them re-applied (util.onMapReady)
U.onMapReady("schools", function() {
    safe("migrateNative", migrateNative)
    safe("applyHidden", applyHidden)
    safe("sweep", sweep)
})

::events.on("PreFactionTurnStart", function(e) {
    if (e?.faction?.name != FACTION)
        return
    safe("progress", progress)
    safe("applyHidden", applyHidden)
})

::events.on("FactionTurnStart", function(e) {
    if (e?.faction?.name == FACTION)
        safe("sweep", sweep)
})

// a capture shows up at once instead of at the next turn start
foreach (ev in ["OccupySettlement", "SackSettlement", "GiveSettlement"]) {
    ::events.on(ev, @(_e) safe("sweep", sweep))
}

return {
    SCHOOLS, ORDER, schoolOf, pendingOf, regionSchool, regionIdOf, regionEstablished, regionFull, stats, costOf, nativeFamilies, protectorateOf,
    queueHead, choose, later, sweep, progress, applyHidden, orderOf, regionById, pupilOf, learn, bindPupil, isFree, migrateNative
}
