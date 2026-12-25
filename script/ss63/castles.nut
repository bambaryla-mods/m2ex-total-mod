// Secondary castles (CORE module, 2026-11-26; docs/features/2026-11-26-secondary-castles-design.md).
//
// Since 2026-12-14 (docs/superpowers/specs/2026-12-14-foreign-legion-agreements-design.md) a castle rises only for the
// HEADQUARTERS of a foreign legion: no conquest and no start of a campaign raises one any more. It is a SECONDARY
// settlement (Faction.foundSettlement) that has to be taken before the region is whole again and the legion recruits.
// Signing (legion_agreements.sign -> armHeadquarters) starts a countdown of 1-6 turns in the region's capital province, or
// in the next province without a castle; with a castle in every province none rises and those serve. The countdown
// waits while the province's main town is not ours. The castle stands at the pass/valley site castle_sites.py found from
// the map (castle_data `site`), else the nearest legal tile around it, else the old ring search around the town; a
// province that refuses TRIES times passes the countdown to the next one, and when all refuse the agreement is open
// again (legion_agreements.release). Elsewhere the player builds castles (castle_build.nut). It rises for:
//   - the Hell Host, once Hell has risen (arrivals), everywhere - with a forced Cut the Root mission (hunters.nut)
//   - else the undead in desert provinces / the forest hordes in forest provinces (castle_data zone = the rehome rule)
//     - with a forced Cut the Root mission
//   - else the faction the province was last taken FROM (the Commonwealth itself, a dead faction or Hell before it rose ->
//     the rebels)
// always with the letter "A Seat for the {nation} Legion".
// Level 3 (Castle), 16 units. (castle_build.nut's are level 1 or 3; a garrison is 8 below level 3, 2026-11-30.) It then
// grows with its main town (village/town 1, large town 2, city 3, large city 4, huge city 5), never down, and only while
// its owner also holds the main town. Since 2026-12-18 ours do not: the player builds the next Keep and the walls follow it. Its only building is the Keep (castle_keep, _session_tools/castle_keep.py), whose
// level follows the castle's; the Keep carries every castle recruit line, and the EDB keeps every other building but
// temples out of castles. A castle's net income is taken back from its owner each turn (no income, goal 5).
// A castle never goes away (the engine cannot destroy a settlement). A legion's headquarters rises only in a province with
// no castle; the player may build any number beside it (user 2026-12-18). Keys: "<Province>" for the first castle of a
// province (settlement <Town>_Castle), "<Province>#2", "#3"... for the rest (<Town>_2_Castle...); provOf(key), noOf(key).
// Evil garrisons (2026-11-30, docs/superpowers/specs/2026-11-30-evil-castle-garrisons-design.md): a castle held by the
// forest / undead / Hell keeps 8 / 16 non-general units inside (movement 0 at the holder's turn start; generals, their
// own units and extra units stay free; no pin under siege). No refill: castles standing when this shipped were topped up to 8 / 16 once (garrisonV2).
//
// State (saved): ::persistent.castles = {
//   prov   = { "<key>": { name, holder, risen, hq } }       every castle that rose (hq = the region id it is the seat of)
//   due    = { "<Province>": { turn, tries, region, tried } }  countdowns (tried = provinces of the region that refused)
//   taken  = { "<Province>": faction }                      whom the Commonwealth last took the province from
//   owners = { "<Province>": faction }                      region owners at the last player turn start (to see captures)
//   building = { "<key>": {...} }                            player castle builds in progress (castle_build.nut)
//   garrisonV2                                              evil castles were topped up to 8 / 16 once
// }

let U = require("ss63.util")
let D = require("ss63.castle_data")
let K = require("ss63.evil_kin")
let KD = require("ss63.evil_kin_data")

const CW = "commonwealth"
const KEEP = "castle_keep"
let KEEP_LEVELS = ["keep_motte", "keep_wooden", "keep_castle", "keep_fortress", "keep_citadel"]
const RISE_MIN = 1
const RISE_MAX = 6
const HQ_LEVEL = 3
const TRIES = 3
const SMALL_GARRISON = 8
const BIG_GARRISON = 16
const SITE_MIN = 3
const SITE_MAX = 7

function say(msg) {
    error($"ss63.castles: {msg}\n")
}

function S() {
    return U.saved("castles", { prov = {}, due = {}, owners = {}, taken = {}, building = {}, garrisonV2 = false })
}

function turnNow() {
    return ::game.campaign()?.turnNumber ?? 0
}

let abs = @(v) v < 0 ? -v : v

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

// "#" numbers the castles of a province, "@" marks an open outpost's works (outposts.nut, 2026-12-18)
function provOf(key) {
    let i = key.indexof("#") ?? key.indexof("@")
    return i == null ? key : key.slice(0, i)
}

// castle works only: a village being raised is no castle
function castleWorks() {
    return (S()?.building ?? {}).filter(@(b) (b?.kind ?? "fortress") == "fortress")
}

function noOf(key) {
    let i = key.indexof("#")
    return i == null ? 1 : key.slice(i + 1).tointeger()
}

// the key of the next castle of a province: the lowest number no castle, castle works or countdown has
function nextKey(prov) {
    let st = S()
    let taken = @(k) k in st.prov || k in st.due || k in (st?.building ?? {})
    if (!taken(prov))
        return prov
    local n = 2
    while (taken($"{prov}#{n}"))
        ++n
    return $"{prov}#{n}"
}

function nameFor(key, main) {
    let n = noOf(key)
    return n == 1 ? $"{main}_Castle" : $"{main}_{n}_Castle"
}

// the castle behind a key (a bare province name with no entry: any castle standing there)
function castleOf(key) {
    let e = S().prov?[key]
    let reg = ::stratMap.findRegion(provOf(key))
    if (reg == null)
        return null
    for (local i = 1; i < reg.settlementCount; ++i) {
        let s = reg.settlementAt(i)
        if (s != null && (e != null ? s.name == e.name : isCastle(s)))
            return s
    }
    return null
}

// every castle standing in a province
function castlesOf(prov) {
    let out = []
    let reg = ::stratMap.findRegion(prov)
    for (local i = 1; i < (reg?.settlementCount ?? 0); ++i) {
        let s = reg.settlementAt(i)
        if (isCastle(s))
            out.append(s)
    }
    return out
}

// risen castles of a realm region: [{ prov, s }]
function castlesIn(regionId) {
    let out = []
    let r = U.realms().byId?[regionId]
    if (r == null)
        return out
    foreach (key, _ in S().prov) {
        if (r.provinces.indexof(provOf(key)) == null)
            continue
        let s = castleOf(key)
        if (s != null)
            out.append({ prov = provOf(key), s })
    }
    return out
}

function keepIndex(level) {
    let i = (level ?? 1) - 1
    return i < 0 ? 0 : i > 4 ? 4 : i
}

// --- who holds a new castle -------------------------------------------------------------------------------------------
// An old holder the Commonwealth has made peace with gets no castle in our lands: the rebels do (2026-12-14).
function atWar(name) {
    let a = U.factionNamed(CW)
    let b = U.factionNamed(name)
    if (name == "slave" || a == null || b == null)
        return name == "slave"
    try { return ::game.campaign().checkStance(::Enum.DiplomaticRelation.war, a, b) } catch (_e) { return false }
}

// { faction = name, mission = bool }
function holderFor(prov, from) {
    let hell = U.factionNamed("hell")
    if (alive(hell) && U.arrived(hell))
        return { faction = "hell", mission = true }
    local z = D.prov?[prov]?.zone
    if (z == "forest" || z == "undead") {
        // horde split 2026-12-11: the zone names a kind now; the herd / dead domain nearest to the province holds it
        let s = ::stratMap.findRegion(prov)?.settlement
        z = s == null ? null : K.holderAt(s.tileX, s.tileY, z == "forest" ? "beast" : "dead")?.name
    }
    if (z != null && alive(U.factionNamed(z)))
        return { faction = z, mission = true }
    local f = from ?? ""
    if (f == "")
        f = require("ss63.start_shuffle").holderOf(D.prov?[prov]?.start ?? "slave")    // a shuffled start: the home's holder
    if (f == CW || f == "" || !atWar(f) || !alive(U.factionNamed(f)) || (["tanarukk", "europa", "imperium", "rhudaur", "hell"].indexof(f) != null && !U.arrived(U.factionNamed(f))))
        f = "slave"
    return { faction = f, mission = false }
}

// --- rising -----------------------------------------------------------------------------------------------------------
let test = { noSites = false }    // dev hooks: true = no tile takes a castle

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
    if (test.noSites)
        return out
    let site = D.prov?[prov]?.site
    if (site != null) {
        let t = freeTile(reg, site[0], site[1])
        if (t != null)
            out.append({ t, kind = "site" })
        ringTiles(reg, site[0], site[1], 1, 3, "near", out)
    }
    return ringTiles(reg, main.tileX, main.tileY, SITE_MIN, SITE_MAX, "ring", out)
}

let ORDINALS = ["", "", "Second ", "Third ", "Fourth ", "Fifth ", "Sixth ", "Seventh ", "Eighth ", "Ninth ", "Tenth "]

// "" for a province's first castle, "Second " for the next ...
function ordinal(n) {
    return n < 2 ? "" : ORDINALS?[n] ?? $"{n}th "
}

// the number in a castle's internal name: <Town>_Castle 1, <Town>_3_Castle 3
function noOfName(name) {
    let parts = name.split("_")
    let n = parts.len() > 2 ? parts[parts.len() - 2] : ""
    if (n == "")
        return 1
    foreach (c in n)
        if (c < '0' || c > '9')
            return 1
    return n.tointeger()
}

// "Castle of Kassa", "Second Castle of Kassa" (city_names adds ", Hungary"): the main town's English name, never the
// Polish one (user 2026-11-26)
function castleTitle(key, main = null) {
    let prov = provOf(key)
    return $"{ordinal(noOf(key))}Castle of {D.prov?[prov]?.name ?? main?.name ?? prov}"
}

function garrisonUnits(prov, holder) {
    let d = D.prov?[prov]
    let BT = require("ss63.beast_terrain")          // Bestigors -> trolls / daedroths by terrain (2026-12-03)
    // horde split 2026-12-11: castle_data names the old forest / undead; a herd or dead domain uses its kind's lists,
    // re-cast into its own units (K.translate)
    let dark = K.isDark(holder)
    let key = dark ? K.template(holder) : holder
    if (d != null && d.start == key && d.home.len() > 0) {
        let home = BT.remapAll(d.home, prov)
        return dark ? K.translate(holder, home) : home
    }
    let list = BT.remapAll(D.garrison?[holder] ?? D.garrison?[key] ?? D.garrison.slave, prov)
    return dark ? K.translate(holder, list) : list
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
    let units = require("ss63.monster_gate").swapAll(garrisonUnits(prov, holder))   // no trolls before turn 85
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

// Raise the castle of `prov` for faction `holder` now. opts: { mission = bool, level = int, hq = region id } (level:
// default by capital). Returns the castle, the existing one if the province already has one, or null (no site, refused).
function rise(prov, holder, opts = null) {
    let st = S()
    if (prov in st.prov)
        return castleOf(prov)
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
    if (opts?.hq != null)
        st.prov[prov].hq <- opts.hq
    say($"{prov}: {name} rose for {holder} lvl {s.level} at ({s.tileX},{s.tileY}) [{kind}], keep {keep?.levelName}, garrison {made}/{n}")
    if (opts?.mission ?? false) {
        try { require("ss63.hunters").startCastleRoot(s, prov) } catch (e) { say($"{prov}: mission failed: {e}") }
    }
    return s
}

function factionShown(name) {
    if (name == "slave")
        return "the Rebels"
    let dark = name == "hell" ? "Hell Host" : KD.NAMES?[name]
    if (dark != null)
        return $"the {dark}"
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

// the castle of a foreign legion stands: where it is and who sits in it
function seatLetter(regionId, prov, s, holder) {
    let L = require("ss63.legion_agreements")
    let label = L.labelOf(L.nationOf(regionId))
    try {
        require("ss63.letters").send($"legion_castle_{regionId}", "horde_nearby", $"A Seat for the {label} Legion",
            $"Sire, we have found a castle where the {label} legion can take root: the {castleTitle(prov)}, in {L.regionName(regionId)}. But it is held by {factionShown(holder)}. Until it falls, not one of them will muster there.",
            { urgent = true, annal = "realm", x = s.tileX, y = s.tileY })
    }
    catch (e) { say($"letter failed: {e}") }
}

// no province of the region took a castle: the agreement is open again
function noGroundLetter(regionId, nationId) {
    let L = require("ss63.legion_agreements")
    let label = L.labelOf(nationId)
    try {
        require("ss63.letters").send($"legion_noground_{regionId}_{turnNow()}", "great_council", $"No Ground for the {label} Legion",
            $"Sire, our masons have searched all of {L.regionName(regionId)} and found no ground that will take a castle. The agreement is open again: choose another region for its headquarters.",
            { annal = "realm" })
    }
    catch (e) { say($"letter failed: {e}") }
}

// --- headquarters countdowns ------------------------------------------------------------------------------------------
// the provinces of the region that can still take a castle, the capital first
function seatsLeft(regionId, tried) {
    let st = S()
    let r = U.realms().byId?[regionId]
    if (r == null)
        return []
    let works = {}
    foreach (key, _ in castleWorks())
        works[provOf(key)] <- true
    return require("ss63.schools").orderOf(r).filter(@(p) !(p in st.prov) && !(p in st.due) && !(p in works)
        && tried.indexof(p) == null && castleOf(p) == null)
}

// a foreign legion signed for the region: the countdown of its castle. Returns the province, or null when every
// province has a castle already (or one being built): those serve.
function armHeadquarters(regionId) {
    let left = seatsLeft(regionId, [])
    if (left.len() == 0) {
        say($"{regionId}: every province has a castle, none rises for the legion")
        return null
    }
    let prov = left[0]
    let t = turnNow() + RISE_MIN + (U.hash($"{prov}|{turnNow()}") % (RISE_MAX - RISE_MIN + 1))
    S().due[prov] <- { turn = t, tries = 0, region = regionId, tried = [] }
    say($"{prov}: the castle of {regionId}'s legion rises turn {t}")
    return prov
}

// { state = "awaited" | "risen" | "none", prov, s }
function headquartersOf(regionId) {
    let st = S()
    foreach (p, d in st.due)
        if (d?.region == regionId)
            return { state = "awaited", prov = p, s = null }
    foreach (p, e in st.prov)
        if (e?.hq == regionId)
            return { state = "risen", prov = p, s = castleOf(p) }
    return { state = "none", prov = null, s = null }
}

// is the player building a castle of his own in the region?
function buildingIn(regionId) {
    let b = castleWorks()
    let provinces = U.realms().byId?[regionId]?.provinces ?? []
    foreach (key, _ in b)
        if (provinces.indexof(provOf(key)) != null)
            return true
    return false
}

// a legion signed while the player's own castle was being built there: once it stands it serves, and if the work was
// abandoned the legion's castle rises after all
function seatPass() {
    foreach (rid, e in require("ss63.legion_agreements").P().signed)
        if (!e.rooted && headquartersOf(rid).state == "none" && !buildingIn(rid) && armHeadquarters(rid) == null)
            e.rooted = true
}

function cwHolds(prov) {
    return ::stratMap.findRegion(prov)?.faction?.name == CW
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
            st.taken[r.name] <- was
        st.owners[r.name] <- now
    }
}

function risePass() {
    let st = S()
    let L = require("ss63.legion_agreements")
    let now = turnNow()
    foreach (p, d in clone st.due) {
        let rid = d?.region
        if (rid == null || L.nationOf(rid) == null) {    // a conquest countdown of an older save, or no agreement any more
            say($"{p}: countdown without a legion dropped")
            st.due.$rawdelete(p)
            continue
        }
        if (d.turn > now || !cwHolds(p))    // the main town lost: the castle waits until it is ours again
            continue
        let h = holderFor(p, st.taken?[p])
        let s = rise(p, h.faction, { mission = h.mission, level = HQ_LEVEL, hq = rid })
        if (s != null) {
            st.due.$rawdelete(p)
            seatLetter(rid, p, s, h.faction)
            continue
        }
        d.tries++
        d.turn = now + 1
        if (d.tries < TRIES)
            continue
        st.due.$rawdelete(p)
        let tried = (clone d.tried).append(p)
        let left = seatsLeft(rid, tried)
        if (left.len() > 0) {
            say($"{p}: no site after {d.tries} tries, on to {left[0]}")
            st.due[left[0]] <- { turn = now + 1, tries = 0, region = rid, tried }
        }
        else if (buildingIn(rid))
            say($"{p}: no site left in {rid}, waiting for the castle being built there")
        else if (castlesIn(rid).len() > 0) {
            say($"{p}: no site left in {rid}, the castles there serve")
            L.P().signed[rid].rooted = true
        }
        else {
            say($"{p}: no province of {rid} takes a castle")
            let nat = L.nationOf(rid)
            L.release(rid)
            noGroundLetter(rid, nat)
        }
    }
}

// --- growth -----------------------------------------------------------------------------------------------------------
function growPass() {
    foreach (p, e in S().prov) {
        let s = castleOf(p)
        let main = ::stratMap.findRegion(provOf(p))?.settlement
        if (s == null || main == null)
            continue
        // The Commonwealth raises its walls by hand, through the Keep (outposts, 2026-12-18); others grow with their town
        if (s.owner?.name == CW) {
            let want = (s.buildingOfChain(KEEP)?.level ?? 0) + 1
            if (s.level < want) {
                try { s.level = want } catch (ex) { say($"{p}: level {want} refused: {ex}") }
            }
        }
        else if (s.owner?.name == main.owner?.name) {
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
// income_bonus -70..-270 is the Commonwealth's upkeep per castle (outposts/rules.py KEEP_UPKEEP).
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
    snapshotOwners()
    seatPass()
    risePass()
    try { require("ss63.city_names").refresh() } catch (_e) {}
    growPass()
    convertCulture()
    require("ss63.legion_agreements").rootPass()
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
                n += fillGarrison(provOf(prov), s, s.owner.name)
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

// a load mid-turn has no turn start: take the first owner snapshot as soon as the map is up
U.onMapReady("castles", function() {
    try { snapshotOwners() } catch (ex) { say($"map ready: {ex}") }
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
            U.whenSafe("castles.taken", function() {
                convertCulture()
                require("ss63.legion_agreements").rootPass()
            })
        if (s == null || s.isMinorSettlement || e?.faction?.name != CW)
            return
        let prov = ::stratMap.region(s.regionId)?.name
        let from = e?.targetFaction?.name ?? ""
        if (prov != null && from != "" && from != CW) {
            S().taken[prov] <- from
            S().owners[prov] <- CW
        }
    }
    catch (ex) { say($"capture: {ex}") }
})

return { atWar, garrisonSize, garrisonUnitCount, fillGarrison, topUpEvil, pinEvil, freeTile, isCastle, castleOf, castlesOf, castlesIn, castleTitle, ordinal, noOfName, provOf, noOf, nextKey, nameFor, holderFor, factionShown, rise, armHeadquarters, buildingIn, headquartersOf, test, tick, growPass, zeroIncome, convertCulture, keepIndex, KEEP_LEVELS, S }
