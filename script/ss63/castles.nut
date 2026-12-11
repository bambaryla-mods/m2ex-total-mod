// Secondary castles (CORE module, 2026-11-26; docs/features/2026-11-26-secondary-castles-design.md).
//
// Every NATION province the Commonwealth conquers grows a castle - a SECONDARY settlement (Faction.foundSettlement) that
// has to be taken on its own. Since 2026-11-27 (docs/features/2026-11-27-castle-placement-rework-design.md) only
// provinces of realm regions with a regional nation (castle_data `nation`, 262 of 746) grow one; elsewhere the player
// builds castles (castle_build.nut). The castle stands at the pass/valley site castle_sites.py found from the map
// (castle_data `site`), else the nearest legal tile around it, else the old ring search around the town. 1-6 turns after the main town falls (1-12 for the provinces already held when this module
// first runs) it rises for:
//   - the Hell Host, once Hell has risen (arrivals), everywhere - with a forced Cut the Root mission (hunters.nut)
//   - else the undead in desert provinces / the forest hordes in forest provinces (castle_data zone = the rehome rule)
//     - with a forced Cut the Root mission
//   - else the faction the province was taken FROM (the Commonwealth itself, a dead faction or Hell before it rose ->
//     the rebels), with a "Last bastion of {faction} in {province}" letter (one letter a turn lists them all)
// Level 3 (Castle) in a realm-region capital province, 1 (Motte and Bailey) elsewhere; garrison 8 / 16 units (2026-11-30). It then
// grows with its main town (village/town 1, large town 2, city 3, large city 4, huge city 5), never down, and only while
// its owner also holds the main town. Its only building is the Keep (castle_keep, _session_tools/castle_keep.py), whose
// level follows the castle's; the Keep carries every castle recruit line, and the EDB keeps every other building but
// temples out of castles. A castle's net income is taken back from its owner each turn (no income, goal 5).
// A castle never goes away (the engine cannot destroy a settlement). One per province, ever.
// Evil garrisons (2026-11-30, docs/superpowers/specs/2026-11-30-evil-castle-garrisons-design.md): a castle held by the
// forest / undead / Hell keeps 8 / 16 non-general units inside (movement 0 at the holder's turn start; generals, their
// own units and extra units stay free; no pin under siege). No refill: castles standing when this shipped were topped up to 8 / 16 once (garrisonV2).
//
// State (saved): ::persistent.castles = {
//   prov   = { "<Province>": { name, holder, risen } }     every castle that rose
//   due    = { "<Province>": { turn, from, tries } }        countdowns (from = the faction the province was taken from)
//   owners = { "<Province>": faction }                      region owners at the last player turn start (to see captures)
//   migrated                                                the first run armed every province held then
//   building = { "<Province>": {...} }                       player castle builds in progress (castle_build.nut)
//   garrisonV2                                              evil castles were topped up to 8 / 16 once
// }

let U = require("ss63.util")
let D = require("ss63.castle_data")

const CW = "commonwealth"
const KEEP = "castle_keep"
let KEEP_LEVELS = ["keep_motte", "keep_wooden", "keep_castle", "keep_fortress", "keep_citadel"]
const LIVE_MIN = 1
const LIVE_MAX = 6
const MIGRATE_MIN = 1
const MIGRATE_MAX = 12
const TRIES = 3
const SMALL_GARRISON = 8
const BIG_GARRISON = 16
const SITE_MIN = 3
const SITE_MAX = 7

function say(msg) {
    error($"ss63.castles: {msg}\n")
}

function S() {
    return U.saved("castles", { prov = {}, due = {}, owners = {}, migrated = false, building = {}, garrisonV2 = false })
}

function turnNow() {
    return ::game.campaign()?.turnNumber ?? 0
}

let abs = @(v) v < 0 ? -v : v

local TEXT = null
function provinceText(prov) {
    if (TEXT == null)
        try { TEXT = require("ss63.settlement_text_data") } catch (_e) { TEXT = {} }
    return TEXT?[prov] ?? prov
}

function alive(f) {
    return f != null && f.valid && f.status == 0
}

// --- queries ----------------------------------------------------------------------------------------------------------
function isCastle(s) {
    if (s == null || !(s?.isMinorSettlement ?? false))
        return false
    let n = s.name ?? ""
    return n.len() > 7 && n.slice(n.len() - 7) == "_Castle"
}

function castleOf(prov) {
    let e = S().prov?[prov]
    let reg = ::stratMap.findRegion(prov)
    if (reg == null)
        return null
    for (local i = 1; i < reg.settlementCount; ++i) {
        let s = reg.settlementAt(i)
        if (s != null && (e != null ? s.name == e.name : isCastle(s)))
            return s
    }
    return null
}

// risen castles of a realm region: [{ prov, s }]
function castlesIn(regionId) {
    let out = []
    let r = U.realms().byId?[regionId]
    if (r == null)
        return out
    foreach (p in r.provinces) {
        if (!(p in S().prov))
            continue
        let s = castleOf(p)
        if (s != null)
            out.append({ prov = p, s })
    }
    return out
}

function keepIndex(level) {
    let i = (level ?? 1) - 1
    return i < 0 ? 0 : i > 4 ? 4 : i
}

// --- who holds a new castle -------------------------------------------------------------------------------------------
// { faction = name, mission = bool }
function holderFor(prov, from) {
    let hell = U.factionNamed("hell")
    if (alive(hell) && U.arrived(hell))
        return { faction = "hell", mission = true }
    let z = D.prov?[prov]?.zone
    if (z != null && alive(U.factionNamed(z)))
        return { faction = z, mission = true }
    local f = from ?? ""
    if (f == "")
        f = D.prov?[prov]?.start ?? "slave"
    if (f == CW || f == "" || !alive(U.factionNamed(f)) || (["tanarukk", "europa", "imperium", "rhudaur", "hell"].indexof(f) != null && !U.arrived(U.factionNamed(f))))
        f = "slave"
    return { faction = f, mission = false }
}

// --- rising -----------------------------------------------------------------------------------------------------------
local bastions = []    // this turn's "Last bastion" lines: { faction, prov, s }

function isNationProv(prov) {
    return D.prov?[prov]?.nation ?? false
}

function freeTile(reg, x, y) {
    let t = ::stratMap.tile(x, y)
    // never on a road or a river/ford (spec anti-goal; castle_sites.py cannot see the engine's roads)
    if (t == null || t.regionId != reg.index || !t.isLand || t.isImpassable || t.hasSettlement || t.hasArmy
        || t.hasWatchtower || t.hasFort || t.characterCount > 0 || t.hasRoad || t.hasRiver)
        return null
    return t
}

// square rings rMin..rMax around (cx, cy): [{ t, kind }]
function ringTiles(reg, cx, cy, rMin, rMax, kind, out) {
    for (local rad = rMin; rad <= rMax; ++rad)
        for (local dx = -rad; dx <= rad; ++dx)
            for (local dy = -rad; dy <= rad; ++dy) {
                if (abs(dx) != rad && abs(dy) != rad)
                    continue
                let t = freeTile(reg, cx + dx, cy + dy)
                if (t != null)
                    out.append({ t, kind })
            }
    return out
}

// where to try, in order: the map site ("site"), the tiles up to 3 around it ("near"), the old ring search around the
// town ("ring")
function siteTiles(reg, prov, main) {
    let out = []
    let site = D.prov?[prov]?.site
    if (site != null) {
        let t = freeTile(reg, site[0], site[1])
        if (t != null)
            out.append({ t, kind = "site" })
        ringTiles(reg, site[0], site[1], 1, 3, "near", out)
    }
    return ringTiles(reg, main.tileX, main.tileY, SITE_MIN, SITE_MAX, "ring", out)
}

// "Castle of Kassa" (city_names adds ", Hungary"): the main town's English name, never the Polish one (user 2026-11-26)
function castleTitle(prov, main = null) {
    return $"Castle of {D.prov?[prov]?.name ?? main?.name ?? prov}"
}

function garrisonUnits(prov, holder) {
    let d = D.prov?[prov]
    let BT = require("ss63.beast_terrain")          // Bestigors -> trolls / daedroths by terrain (2026-12-03)
    if (d != null && d.start == holder && d.home.len() > 0)
        return BT.remapAll(d.home, prov)
    return BT.remapAll(D.garrison?[holder] ?? D.garrison.slave, prov)
}

function garrisonSize(s) {
    return s.level >= 3 ? BIG_GARRISON : SMALL_GARRISON
}

// the stack's units that are not a general's own (a governor leads the garrison stack, his bodyguard lives in it)
function garrisonUnitCount(a) {
    local n = 0
    for (local k = 0; k < (a?.unitCount ?? 0); ++k)
        if ((a.unit(k)?.isGeneralUnit ?? 0) != 1)
            n++
    return n
}

// tops the castle's garrison up to garrisonSize from the holder's list (creating the stack when it is gone); -> units added
function fillGarrison(prov, s, holder) {
    let units = garrisonUnits(prov, holder)
    if (units.len() == 0)
        return 0
    local g = s.army
    if (g == null || !g.valid)
        g = s.createGarrisonArmy()
    if (g == null)
        return 0
    local made = 0
    for (local i = garrisonUnitCount(g); i < garrisonSize(s); ++i)
        if (g.createUnit(units[i % units.len()], 0, 0, 0, -1) != null)
            made++
    return made
}

// Raise the castle of `prov` for faction `holder` now. opts: { mission = bool, level = int } (level: default by
// capital). Returns the castle, the existing one if the province already has one, or null (no site, refused).
function rise(prov, holder, opts = null) {
    let st = S()
    if (prov in st.prov)
        return castleOf(prov)
    if (!isNationProv(prov)) {
        say($"{prov}: not a nation province, no castle")
        return null
    }
    let reg = ::stratMap.findRegion(prov)
    let main = reg?.settlement
    let f = U.factionNamed(holder)
    if (main == null || f == null) {
        say($"{prov}: no main town or no faction {holder}")
        return null
    }
    let level = opts?.level ?? ((D.prov?[prov]?.capital ?? false) ? 3 : 1)
    let name = $"{main.name}_Castle"
    local s = null
    local tried = 0
    local kind = ""
    foreach (c in siteTiles(reg, prov, main)) {
        s = f.foundSettlement(c.t.x, c.t.y, name, level, true, true)
        kind = c.kind
        if (s != null || ++tried >= 24)
            break
    }
    if (s == null) {
        say($"{prov}: no site for {name} ({tried} tiles refused)")
        return null
    }
    let keep = s.createBuilding(KEEP_LEVELS[keepIndex(s.level)])
    let n = garrisonSize(s)
    let made = fillGarrison(prov, s, holder)
    s.displayName = castleTitle(prov, main)
    st.prov[prov] <- { name, holder, risen = turnNow() }
    say($"{prov}: {name} rose for {holder} lvl {s.level} at ({s.tileX},{s.tileY}) [{kind}], keep {keep?.levelName}, garrison {made}/{n}")
    if (opts?.mission ?? false) {
        try { require("ss63.hunters").startCastleRoot(s, prov) } catch (e) { say($"{prov}: mission failed: {e}") }
    }
    else if (opts?.bastion ?? false)
        bastions.append({ faction = holder, prov, s })
    return s
}

function factionShown(name) {
    if (name == "slave")
        return "the Rebels"
    let f = U.factionNamed(name)
    local s = f?.displayName ?? name
    try {
        let sh = require("ss63.letters_voice").short(name)
        if (sh != name)
            s = sh
    }
    catch (_e) {}
    return s
}

function flushBastions() {
    if (bastions.len() == 0)
        return
    let list = clone bastions
    bastions.clear()
    let first = list[0]
    local title = ""
    local body = ""
    if (list.len() == 1) {
        title = $"Last bastion of {factionShown(first.faction)} in {provinceText(first.prov)}"
        body = $"The town is ours, but {factionShown(first.faction)} hold out in the {castleTitle(first.prov)}, in the hills of {provinceText(first.prov)}. Until it falls the province is not wholly ours."
    }
    else {
        title = "Last Bastions"
        let parts = list.map(@(b) $"{factionShown(b.faction)} in the {castleTitle(b.prov)} ({provinceText(b.prov)})")
        body = "Our towns are taken, but the old holders hold out in their castles: " + ", ".join(parts) + ". Until they fall those provinces are not wholly ours."
    }
    try {
        require("ss63.letters").send($"castle_bastion_{turnNow()}", "horde_nearby", title, body,
            { urgent = true, annal = "realm", x = first.s.tileX, y = first.s.tileY })
    }
    catch (e) { say($"letter failed: {e}") }
}

// --- countdowns -----------------------------------------------------------------------------------------------------
function arm(prov, minT, maxT, from) {
    let st = S()
    if (prov in st.prov || prov in st.due || !isNationProv(prov))
        return false
    let span = maxT - minT + 1
    let t = turnNow() + minT + (U.hash($"{prov}|{turnNow()}") % span)
    st.due[prov] <- { turn = t, from = from ?? "", tries = 0 }
    say($"{prov}: countdown armed, rises turn {t} (taken from {from ?? "?"})")
    return true
}

function cwHolds(prov) {
    return ::stratMap.findRegion(prov)?.faction?.name == CW
}

// the first run: every province held now (the save does not know who it was taken from: descr_strat's owner)
function migrate() {
    let st = S()
    if (st.migrated)
        return 0
    st.migrated = true
    local n = 0
    foreach (p, _ in U.ownedProvinces(U.factionNamed(CW)))
        if (arm(p, MIGRATE_MIN, MIGRATE_MAX, D.prov?[p]?.start ?? ""))
            n++
    say($"migration: {n} countdown(s) armed")
    return n
}

function snapshotOwners() {
    let st = S()
    let first = st.owners.len() == 0
    let n = ::stratMap.regionCount()
    for (local i = 0; i < n; ++i) {
        let r = ::stratMap.region(i)
        if (r == null || r.isSea || r.settlement == null)
            continue
        let now = r.faction?.name ?? ""
        let was = st.owners?[r.name]
        if (!first && now == CW && was != null && was != CW)
            arm(r.name, LIVE_MIN, LIVE_MAX, was)
        st.owners[r.name] <- now
    }
}

function risePass() {
    let st = S()
    let now = turnNow()
    foreach (p, d in clone st.due) {
        if (d.turn > now)
            continue
        if (!cwHolds(p)) {
            say($"{p}: main town lost before its castle rose; countdown dropped")
            st.due.$rawdelete(p)
            continue
        }
        let h = holderFor(p, d.from)
        let s = rise(p, h.faction, { mission = h.mission, bastion = !h.mission })
        if (s != null) {
            st.due.$rawdelete(p)
            continue
        }
        d.tries++
        d.turn = now + 1
        if (d.tries >= TRIES) {
            say($"{p}: gave up after {d.tries} tries")
            st.due.$rawdelete(p)
        }
    }
}

// --- growth -----------------------------------------------------------------------------------------------------------
function growPass() {
    foreach (p, e in S().prov) {
        let s = castleOf(p)
        let main = ::stratMap.findRegion(p)?.settlement
        if (s == null || main == null)
            continue
        if (s.owner?.name == main.owner?.name) {
            local want = main.level ?? 0
            want = want < 1 ? 1 : want > 5 ? 5 : want
            if (s.level < want) {
                try { s.level = want } catch (ex) { say($"{p}: level {want} refused: {ex}") }
            }
        }
        let k = s.buildingOfChain(KEEP)
        let ki = keepIndex(s.level)
        if (k == null)
            s.createBuilding(KEEP_LEVELS[ki])
        else if (k.level < ki)
            k.level = ki
    }
}

// --- a burden, not a holding (user 2026-11-26) -------------------------------------------------------------------------
// Farm, trade and mining income of every secondary settlement scaled to 0 (engine multipliers, NOT saved: re-applied on
// every map open). Taxes are not scaled by the engine: the Keep's taxable_income_bonus -100 removes them, and its
// income_bonus -200..-800 is the Commonwealth's upkeep per castle (castle_keep.py).
function zeroIncome() {
    let ss = ::stratMap.secondarySettlements
    ss.setIncomeBase(0.0)
    ss.setIncomeOwnFaction(0.0)
    ss.setIncomeAlliedOffset(0.0)
    ss.setIncomeNeutralOffset(0.0)
    ss.setIncomeTradeRightsOffset(0.0)
}

// --- Commonwealth culture on its castles (user 2026-11-26) --------------------------------------------------------------
// planFactionId is writable to the settlement's own owner: the engine's culture conversion (town plan, fortification
// models, card art) to the Commonwealth's.
function convertCulture() {
    let cw = U.factionNamed(CW)
    if (cw == null)
        return
    foreach (p, _e in S().prov) {
        let s = castleOf(p)
        if (s != null && s.owner?.name == CW && s.planFactionId != cw.id) {
            try { s.planFactionId = cw.id } catch (ex) { say($"{p}: culture refused: {ex}") }
        }
    }
}

// --- wiring -------------------------------------------------------------------------------------------------------------
function tick() {
    if (::game.localFaction() == null)
        return
    migrate()
    snapshotOwners()
    risePass()
    try { require("ss63.city_names").refresh() } catch (_e) {}
    growPass()
    convertCulture()
    flushBastions()
}

// --- evil garrisons (2026-11-30) ---------------------------------------------------------------------------------------
function isEvil(f) {
    return require("ss63.lairs").isEvil(f)
}

// once per save: every evil-held castle short of its garrison is filled up to 8 / 16; -> units added
function topUpEvil() {
    let st = S()
    if (st.garrisonV2)
        return 0
    local n = 0
    foreach (prov, _ in st.prov) {
        try {
            let s = castleOf(prov)
            if (s != null && s.valid && isEvil(s.owner))
                n += fillGarrison(prov, s, s.owner.name)
        }
        catch (ex) { say($"{prov}: top-up failed: {ex}") }
    }
    st.garrisonV2 = true
    say($"evil garrisons topped up: {n} unit(s)")
    return n
}

// the castles `f` holds keep their garrison inside: garrisonSize non-general units lose their movement. A general who
// walks in takes the stack (review 2026-11-30), so the leader, every general's own unit and any units above the
// garrison (his field troops, AI recruits) stay free. Skipped under siege, so the garrison can still sally.
function pinEvil(f) {
    if (!isEvil(f))
        return 0
    local n = 0
    for (local i = 0; i < (f.settlementCount ?? 0); ++i) {
        let s = f.settlement(i)
        if (!isCastle(s) || !s.valid || (s.siegeCount ?? 0) > 0)
            continue
        let a = s.army
        if (a == null || !a.valid)
            continue
        local left = garrisonSize(s)
        for (local k = 0; k < (a.unitCount ?? 0) && left > 0; ++k) {
            let u = a.unit(k)
            if (u == null || (u.isGeneralUnit ?? 0) == 1)
                continue
            if ((u.movePoints ?? 0) > 0)
                u.movePoints = 0
            left--
        }
        n++
    }
    return n
}

// the engine refreshes movement at turn start: pin before and after it (the evil_marches.pinAmbushes pattern)
foreach (ev in ["PreFactionTurnStart", "FactionTurnStart"])
    ::events.on(ev, function(e) {
        try { pinEvil(e?.faction) } catch (ex) { say($"pin: {ex}") }
    })

// a load mid-turn has no turn start: arm the migration and take the first owner snapshot as soon as the map is up
U.onMapReady("castles", function() {
    try {
        migrate()
        snapshotOwners()
    }
    catch (ex) { say($"map ready: {ex}") }
    try { topUpEvil() } catch (ex) { say($"evil top-up: {ex}") }
})

U.onMapOpen("castles", function() {
    try { zeroIncome() } catch (ex) { say($"income multipliers: {ex}") }
})

::events.on("FactionTurnStart", function(e) {
    let f = e?.faction
    if (f == null)
        return
    if (f.name == ::game.localFaction()?.name)
        U.whenSafe("castles", tick)
})

::events.on("GeneralCaptureSettlement", function(e) {
    try {
        let s = e?.settlement
        if (s != null && isCastle(s) && e?.faction?.name == CW)
            U.whenSafe("castles.culture", function() { convertCulture() })
        if (s == null || s.isMinorSettlement || e?.faction?.name != CW)
            return
        let prov = ::stratMap.region(s.regionId)?.name
        let from = e?.targetFaction?.name ?? ""
        if (prov != null && from != CW) {
            arm(prov, LIVE_MIN, LIVE_MAX, from)
            S().owners[prov] <- CW
        }
    }
    catch (ex) { say($"capture: {ex}") }
})

return { garrisonSize, garrisonUnitCount, fillGarrison, topUpEvil, pinEvil, freeTile, isNationProv, isCastle, castleOf, castlesIn, castleTitle, holderFor, rise, arm, migrate, tick, growPass, zeroIncome, convertCulture, keepIndex, KEEP_LEVELS, S }
