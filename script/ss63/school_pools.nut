// Commonwealth "fully schooled" regions get a mercenary pool of their school's units (2026-11-11).
//
// A realm region is one of the 85 clusters of 2-4 provinces in realm_data.nut (`regions`). It is FULLY SCHOOLED when the
// Commonwealth holds every province of it and the region's chosen school (schools.nut, 2026-11-12) is established in
// every province. Native does not count. Then every province of that region lists that school's four units
// (merc_pool_data.nut `schools`) as hireable mercenaries: an army standing in the region can hire them without being in
// a settlement. The units are Commonwealth-owned, so only the Commonwealth can hire them.
//
// descr_mercenaries.txt (gen_merc_pools.py) ends every province pool with the switched-off school entries (4 schools, 15 units since 2026-12-03), in
// the order of merc_pool_data.nut. This module switches the right four on (replenish > 0, stock given) and every other
// school's off again when a region stops qualifying. It is idempotent and checks each entry's unit name first, so a save
// from before the pool rebuild (no such entries) is left completely alone. schools.nut calls apply() when a school
// progresses.

let R = require("ss63.realm_data")
let DATA = require("ss63.merc_pool_data").schools

const FACTION = "commonwealth"
// the school tail's length, from the table (was a fixed 16 = 4 x 4; Burgher has 3 since Army Crossbows was dropped
// 2026-12-03, and a fixed 16 read one entry too early in every pool, switching every school pool off)
local SCHOOL_ENTRIES = 0
foreach (sch in DATA)
    SCHOOL_ENTRIES += sch.units.len()

function say(msg) {
    println($"ss63.school_pools: {msg}")
}

// the nationality trait that fully schools these provinces, or null
function regionNation(provinces) {
    let S = require("ss63.schools")
    local nation = null
    foreach (name in provinces) {
        let reg = ::stratMap.findRegion(name)
        if (reg == null || reg.faction?.name != FACTION)
            return null
        let id = S.schoolOf(name)
        let t = id == null ? null : S.SCHOOLS[id].trait
        if (t == null)
            return null
        if (nation == null)
            nation = t
        else if (nation != t)
            return null
    }
    return nation
}

// switch one province's four-by-four school entries to `nation` (null = all off). Returns how many entries changed,
// or -1 when the pool does not have the expected layout.
function setProvince(provinceName, nation) {
    let reg = ::stratMap.findRegion(provinceName)
    let pool = reg?.mercenaryPool
    if (pool == null)
        return -1
    let first = pool.unitCount - SCHOOL_ENTRIES
    if (first < 0)
        return -1
    local k = 0
    foreach (sch in DATA) {      // verify the whole layout first: change nothing in a pool that is not ours
        foreach (u in sch.units) {
            let e = pool.unit(first + k)
            if (e == null || e.unitType?.name != u.unit)
                return -1
            k++
        }
    }
    local changed = 0
    k = 0
    foreach (sch in DATA) {
        let want = nation != null && sch.trait == nation
        foreach (u in sch.units) {
            let e = pool.unit(first + k)
            k++
            let isOn = (e.replenishMax ?? 0) > 0
            if (want && !isOn) {
                e.maxUnits = u.max
                e.replenishMin = u.r1
                e.replenishMax = u.r2
                e.available = u.init.tofloat()
                changed++
            }
            else if (!want && isOn) {
                e.replenishMin = 0.0
                e.replenishMax = 0.0
                e.maxUnits = 1
                e.available = 0.0
                changed++
            }
        }
    }
    return changed
}

// fully schooled regions right now: [{ name, nation }]
function schooled() {
    let out = []
    foreach (r in R.regions) {
        let n = regionNation(r.provinces)
        if (n != null)
            out.append({ name = r.name, nation = n })
    }
    return out
}

local lastSignature = ""

function apply() {
    let c = ::game.campaign()
    if (c == null || !c.isOpen)
        return
    local changed = 0
    local bad = 0
    local on = []
    foreach (r in R.regions) {
        let nation = regionNation(r.provinces)
        if (nation != null)
            on.append($"{r.name}:{nation}")
        foreach (p in r.provinces) {
            let n = setProvince(p, nation)
            if (n < 0)
                bad++
            else
                changed += n
        }
    }
    let sig = ",".join(on)
    if (changed > 0 || sig != lastSignature) {
        lastSignature = sig
        say($"{on.len()} fully schooled region(s) [{sig}], {changed} mercenary entries switched" + (bad > 0 ? $", {bad} provinces without the school layout" : ""))
    }
}

function safeApply() {
    try {
        apply()
    }
    catch (e) {
        say($"apply failed: {e}")
    }
}

::events.on("FactionTurnStart", function(e) {
    if (e?.faction?.name == FACTION)
        safeApply()
})

require("ss63.util").onMapReady("school_pools", safeApply)

return { apply = safeApply, schooled }
