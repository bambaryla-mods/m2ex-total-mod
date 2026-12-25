// Shared helpers for the SS6.3 modules (2026-11-15). No game access at the top level, so any module may require it,
// the CORE modules at plugin load included. The UI-only helpers are in ss63/ui_kit.nut.
//
//   saved(key, defaults)     ::persistent[key], made on first use; every field of `defaults` it lacks is added (a copy)
//   factionNamed(name)       the live faction with that internal name, or null
//   ownedProvinces(f)        { province id -> true } for every province faction f holds
//   realms()                 { byId = {region id -> realm region}, byProvince = {province id -> realm region} } (realm_data)
//   CAREER_TRAITS            the four Military_Career_* traits, in tie-break order
//   careerOf(rec)            { trait, level } of the record's highest career trait (trait null at level 0)
//   mapUp()                  true from a campaign's first map open until that campaign is unloaded
//   onMapReady(name, fn)     fn() once per campaign, when its map first opens; fn returning false = retry next tick
//   onMapOpen(name, fn)      fn() on every map open (the return from each battle included) and after a script_reload
//   onBattleEnd(name, fn)    fn(battle) once per battle (PostBattle fires twice for some battles, test 2026-11-15)
//   waiting(name)            true for an arriver (arrivals_data) that has not arrived yet (ME plan 3, 2026-11-24)
//   arrived(f)               f is alive and not an arriver still waiting: systems keyed on living factions use this
//
// Lifecycle: the script VM outlives a campaign. unloadCampaign (exit to menu, start a new campaign, load a save) resets
// mapUp() and the onMapReady jobs, so a once-only job runs again for the next campaign of the same session (it used to
// be skipped: start garrisons and ambush sets). campaignMapLoaded fires on every map open, the return from a battle
// included; after a console script_reload it does not fire at all, so the first campaignTick stands in for it.
// A job that throws is logged and not retried.

function saved(key, defaults) {
    if (!(key in ::persistent))
        ::persistent[key] <- {}
    let t = ::persistent[key]
    foreach (k, v in defaults) {
        if (!(k in t))
            t[k] <- (typeof v == "table" || typeof v == "array") ? clone v : v
    }
    return t
}

function factionNamed(name) {
    return ::game.campaign()?.factionByName(name)
}

// the faction's main towns: castles and outposts are no measure of its power
function towns(f) {
    local n = 0
    for (local i = 0; i < (f?.settlementCount ?? 0); ++i)
        if (!(f.settlement(i)?.isMinorSettlement ?? true))
            n++
    return n
}

function ownedProvinces(f) {
    let out = {}
    let name = f?.name
    if (name == null)
        return out
    let n = ::stratMap.regionCount()
    for (local i = 0; i < n; ++i) {
        let r = ::stratMap.region(i)
        if (r != null && r.faction?.name == name)
            out[r.name] <- true
    }
    return out
}

local realmIndex = null
function realms() {
    if (realmIndex == null) {
        let byId = {}
        let byProvince = {}
        foreach (r in require("ss63.realm_data").regions) {
            byId[r.id] <- r
            foreach (p in r.provinces)
                byProvince[p] <- r
        }
        realmIndex = { byId, byProvince }
    }
    return realmIndex
}

let CAREER_TRAITS = ["Military_Career_Polonus", "Military_Career_Romanus", "Military_Career_Britonus", "Military_Career_Burger",
    "Military_Career_Renaissance", "Military_Career_Native"]

function careerOf(rec) {
    local level = 0
    local trait = null
    foreach (t in CAREER_TRAITS) {
        let l = rec.traitLevel(t) ?? 0
        if (l > level) {
            level = l
            trait = t
        }
    }
    return { trait, level }
}

// --- map lifecycle ------------------------------------------------------------------------------------------------
local up = false
let readyJobs = []   // { name, fn, done }
let openJobs = []    // { name, fn }
local readyLeft = 0

// true when the job is finished (it ran, or it threw); false when it asked to be tried again
function runJob(job) {
    try {
        let r = job.fn()
        return !(typeof r == "bool" && !r)
    }
    catch (e) {
        error($"ss63 {job.name}: map job failed: {e}\n")
        return true
    }
}

function runReady() {
    if (readyLeft == 0)
        return
    foreach (j in readyJobs) {
        if (!j.done && runJob(j)) {
            j.done = true
            readyLeft--
        }
    }
}

function opened() {
    up = true
    foreach (j in openJobs)
        runJob(j)
    runReady()
}

::events.on("campaignMapLoaded", @(...) opened())

::events.on("campaignTick", function(...) {
    if (!up)
        opened()
    else
        runReady()
})

::events.on("unloadCampaign", function(...) {
    up = false
    foreach (j in readyJobs)
        j.done = false
    readyLeft = readyJobs.len()
})

function mapUp() {
    return up
}

function onMapReady(name, fn) {
    readyJobs.append({ name, fn, done = false })
    readyLeft++
}

function onMapOpen(name, fn) {
    openJobs.append({ name, fn })
}

// --- battles ------------------------------------------------------------------------------------------------------
let battleJobs = []  // { name, fn }
let recentBattles = [] // keys of the last battles handed out

function battleKey(b) {
    local k = $"{::game.campaign()?.turnNumber}:{b.strategyX},{b.strategyY}"
    for (local i = 0; i < b.sideCount; ++i) {
        let s = ::battle.sideStrength(i)
        k += $":{s?.deployed}/{s?.remaining}"
    }
    return k
}

::events.on("PostBattle", function(...) {
    if (!up || battleJobs.len() == 0)
        return
    local b = null
    local key = null
    try {
        b = ::battle.recent()
        if (b == null)
            return
        key = battleKey(b)
    }
    catch (e) {
        error($"ss63 util: PostBattle read failed: {e}\n")
        return
    }
    if (recentBattles.indexof(key) != null)
        return // the second PostBattle of the same battle
    recentBattles.append(key)
    if (recentBattles.len() > 8)
        recentBattles.remove(0)
    foreach (j in battleJobs) {
        try {
            j.fn(b)
        }
        catch (e) {
            error($"ss63 {j.name}: battle job failed: {e}\n")
        }
    }
})

function onBattleEnd(name, fn) {
    battleJobs.append({ name, fn })
}

// --- battle-pending guard and safe writes (2026-11-19, army features) ----------------------------------------------
// Removing, splitting or shrinking a unit while a battle is being set up asserts fatally in the engine ("removing a unit
// before battle end", bodyguards.nut 2026-11-15). battlePending(army) is true from the prebattle scroll until the battle
// is over; whenSafe(name, fn) runs fn on the first campaign tick where no battle is pending (fn returning false = again).
local prebattleOpen = false
::events.on("PreBattlePanelOpen", function(...) { prebattleOpen = true })
::events.on("PostBattle", function(...) { prebattleOpen = false })
::events.on("PreBattleWithdrawal", function(...) { prebattleOpen = false })
::events.on("FactionTurnStart", function(...) { prebattleOpen = false })

function battlePending(army = null) {
    if (prebattleOpen || ::battle.current() != null)
        return true
    if (army == null || !army.valid)
        return false
    return army.inBattle || (army.battleOutcome ?? 0) != 0 || army.battleFinished
}

let safeJobs = [] // { name, fn, army }
function whenSafe(name, fn, army = null) {
    safeJobs.append({ name, fn, army })
}

::events.on("campaignTick", function(...) {
    if (safeJobs.len() == 0 || battlePending(null))
        return
    let jobs = clone safeJobs
    safeJobs.clear()
    foreach (j in jobs) {
        if (j.army != null && j.army.valid && battlePending(j.army)) {
            safeJobs.append(j)
            continue
        }
        try {
            if (j.fn() == false)
                safeJobs.append(j)
        }
        catch (e) {
            error($"ss63 {j.name}: safe job failed: {e}\n")
        }
    }
})

::events.on("unloadCampaign", function(...) {
    safeJobs.clear()
    prebattleOpen = false
})

// ---- arrivals (ME plan 3) -----------------------------------------------------------------------------------------
// An arriver is dormant (status 3, no land) until arrivals.nut brings it in and records it in ::persistent.arrivals.done.
// It counts as arrived only once it has settled, so the rise turn (a landless horde) is still 'waiting'.
local arrivalTable = null
function waiting(name) {
    if (arrivalTable == null)
        arrivalTable = require("ss63.arrivals_data")
    if (!(name in arrivalTable) || arrivalTable[name]?.present)   // present: holds its homes from turn 0 (Rhudaur)
        return false
    return !(name in saved("arrivals", { done = {}, pending = {}, surge = {} }).done)
}

function arrived(f) {
    return f != null && f.status == 0 && !waiting(f.name)
}

// a small deterministic hash (FNV-1a) of a string, for stable choices and seeded rolls
function hash(s) {
    local h = 216613626 // fits a 32-bit integer (the engine is 32-bit)
    foreach (c in s)
        h = ((h ^ c) * 16777619) & 0x7FFFFFFF
    return h
}

// ---- movement point writes (M2EX 04/12, 2026-12-06) -------------------------------------------------------------------
// Since the 04/12 build a script write to character.movementPoints also replans the character's queued multi-turn move,
// and that can crash the game natively (CHARACTER::set_mp_animation, a null read; first seen as evil_marches pinned its
// ambushes while a save's map was opening). A native crash can't be caught, so every SS6.3 write goes through here:
// invalid characters are skipped, and so are writes that would not change the value (a loaded save already has them).
function setMovement(ch, mp) {
    if (ch == null || !ch.valid)
        return false
    let d = (ch.movementPoints ?? -1000.0) - mp
    if (d < 0.01 && d > -0.01)
        return true
    ch.movementPoints = mp
    return true
}

return {
    saved, factionNamed, towns, ownedProvinces, realms, CAREER_TRAITS, careerOf, mapUp, onMapReady, onMapOpen, onBattleEnd,
    battlePending, whenSafe, hash, waiting, arrived, setMovement
}
