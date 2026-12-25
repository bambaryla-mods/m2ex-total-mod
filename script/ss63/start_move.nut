// Start randomizer: the move (2026-12-04, plan docs/superpowers/plans/2026-12-03-start-randomizer.md, Task 3).
// The player picks where the Commonwealth begins on the front end (Lua ImGui panel, youneuoy_data/plugins/lua/
// luapluginscript.lua). Lua hands the choice over as four event counters it sets in its own onNewGameLoaded, which
// runs before this module's newGameLoaded (probe 2026-12-04):
//   ss63_start_mode   0 Poland, 1 Random: World, 2 Random: <part>, 3 Pick, 4 Four schools
//   ss63_start_index  1-based: the part (mode 2) or the region (mode 3), in start_pool_data.nut order
//   ss63_start_seed   the random draw's seed (differs per campaign)
//   ss63_start_region 1-based: the region a Random choice drew on the panel and showed there (tried first), 0 = none
//   ss63_start_p1..p4 mode 4: the land of each school's general, in SCHOOLS order: 1-based region, POLAND_POINT = Poland
// Four schools (2026-12-24): each school's general lands with his stack in a land of his own and takes its capital town,
// one town each; whoever has no school goes with the king. fourEntry() makes one entry with four homes of the four lands
// and the same move runs. Thorn may be one of the four (it then stays, only Gdansk goes). A land that refuses is replaced
// by another of its part of the world.
// On newGameLoaded of a NEW campaign (before the map exists, so every onMapReady snapshot sees the new home) the two
// towns of the chosen region become the Commonwealth's, Thorn and Gdansk go to the rebels, the family and the starting
// stacks move beside the new towns, the capital moves, faith shifts (Thorn/Gdansk beastmen 50%, new home Polish 50%).
// If the counters are missing at newGameLoaded the move runs as the first map-open job instead.
// Every live check runs before the first write: a refused move leaves the Commonwealth in Poland. (One write can come
// before the refusal: a lord cleared out of a new home town whose takeover then fails stays dead.)
// Saved state: ::persistent.startMove = { done, mode, region, capital, turn, refused, lettered, partial, asked, points }
//   points (mode 4 only) = [{ school, id (pool id, "" = Poland), name, town, instead (the land that refused, or null) }].
// After a move: a letter at the Commonwealth's first turn start; audit() lists anything still pointing at the old home.
// CORE module: event handlers only. It must be the FIRST entry of CORE_MODULES (its map-open job runs first).

let U = require("ss63.util")
let POOL = require("ss63.start_pool_data")
let GARRISON = require("ss63.start_garrison_data")

const CW = "commonwealth"
const REBELS = "slave"
const C_MODE = "ss63_start_mode"
const C_INDEX = "ss63_start_index"
const C_SEED = "ss63_start_seed"
const C_REGION = "ss63_start_region"
const C_POINT = "ss63_start_p"
const POLAND_POINT = 1000
let MODES = ["poland", "world", "part", "pick", "four"]
// the four schools in the panel's order; the king comes first, so his land gets the capital
let SCHOOLS = [
    { id = "polonus", trait = "Polonus_Schooling", who = "The king and his Polonus" }
    { id = "britonus", trait = "British_Schooling", who = "the heir and his Britonus" }
    { id = "romanus", trait = "Roman_Schooling", who = "the Romanus general" }
    { id = "burgher", trait = "Burger_Schooling", who = "the Burgher general" }
]
// the pool's land kinds = the factions that may hold a candidate province
let POOL_HOLDERS = require("ss63.evil_kin").darkSet()   // horde split 2026-12-11: all twelve (Hell holds no pool land)
POOL_HOLDERS.slave <- true
// the towns the Commonwealth leaves, and whose starting garrison unit the new towns get (capital first)
let OLD_HOME = ["Thorn", "Gdansk"]      // Thorn is shown as Olsztyn since 2026-12-18 (internal names never change)
const DRAWS = 5   // regions a Random choice tries before it gives up and stays in Poland

local choice = null      // set by setChoice (dev test) or read from the counters
local pending = false    // newGameLoaded found no counters: try again at the first map open

function say(msg) {
    println($"ss63.start_move: {msg}")
    error($"ss63.start_move: {msg}\n")
}

function state() {
    return U.saved("startMove", { done = false, mode = "poland", region = null, capital = null, turn = -1, refused = null,
        lettered = false, partial = null, asked = "poland", points = null })
}

// choice = { mode = "poland"|"world"|"part"|"pick", part, region (pool id), first (pool id Random tries first),
//   points (mode "four": 4 pool ids in SCHOOLS order, "" = Poland), seed, beforeMove (dev test only: fn(entry), null for "four") }
function setChoice(ch) {
    choice = ch
}

function regionById(id) {
    foreach (r in POOL.regions)
        if (r.id == id)
            return r
    return null
}

// a small LCG: the same seed draws the same region
function lcg(seed) {
    local s = (seed ?? 0) & 0x7FFFFFFF
    return function(n) {
        s = (s * 1103515245 + 12345) & 0x7FFFFFFF
        return (s >> 8) % n
    }
}

// the pool entry for a choice, or null for Poland, an unknown region or an empty part
function resolve(ch, rnd) {
    if (ch == null || ch.mode == "poland")
        return null
    if (ch.mode == "pick")
        return regionById(ch?.region)
    let pool = ch.mode == "part" ? POOL.regions.filter(@(r) r.part == ch?.part) : POOL.regions
    return pool.len() == 0 ? null : pool[rnd(pool.len())]
}

function counter(name) {
    try {
        return ::game.eventCounter(name)
    }
    catch (_e) {
        return null
    }
}

function choiceFromCounters() {
    let mode = counter(C_MODE)
    if (mode == null || mode < 0 || mode >= MODES.len())
        return null
    let idx = (counter(C_INDEX) ?? 0) - 1
    let shown = (counter(C_REGION) ?? 0) - 1
    return {
        mode = MODES[mode]
        part = mode == 2 && idx >= 0 && idx < POOL.parts.len() ? POOL.parts[idx] : null
        region = mode == 3 && idx >= 0 && idx < POOL.regions.len() ? POOL.regions[idx].id : null
        first = (mode == 1 || mode == 2) && shown >= 0 && shown < POOL.regions.len() ? POOL.regions[shown].id : null
        points = mode == 4 ? SCHOOLS.map(function(_s, i) {
            let p = counter($"{C_POINT}{i + 1}") ?? 0
            return p == POLAND_POINT ? "" : p >= 1 && p <= POOL.regions.len() ? POOL.regions[p - 1].id : null
        }) : null
        seed = counter(C_SEED) ?? 0
    }
}

// --- the move -------------------------------------------------------------------------------------------------------
function freeTile(x, y) {
    let t = ::stratMap.tile(x, y)
    return t != null && t.isLand && !t.isImpassable && !t.hasSettlement && !t.hasArmy && !t.hasFort && !t.hasWatchtower
        && t.characterCount == 0
}

// the first free tile of the list, else the first tile (relocate then searches up to 5 tiles outward)
function tileFor(tiles) {
    foreach (t in tiles)
        if (freeTile(t[0], t[1]))
            return t
    return tiles[0]
}

function garrison(s, units, failed) {
    let a = s.createGarrisonArmy()
    foreach (u in require("ss63.monster_gate").swapAll(units))
        if (a?.createUnit(u, 0, 0, 0, -1) == null)
            failed.append($"garrison {s.name}: {u}")
}

function unitsOf(entry) {
    return type(entry) == "array" ? entry : [entry]
}

// the units of a town's garrison stack, last first (safe to kill while walking)
function garrisonUnits(s) {
    let a = s?.army
    let out = []
    for (local i = (a?.unitCount ?? 0) - 1; i >= 0; --i) {
        let u = a.unit(i)
        if (u != null)
            out.append(u)
    }
    return out
}

// is ch his faction's leader or heir (never killed to clear a town)
function royal(ch) {
    let f = ch?.faction
    if (ch == null || f == null)
        return false
    return ch.index == f.leader?.character?.index || ch.index == f.heir?.character?.index
}

// the generals inside a town, who can lead its garrison out: the stack's own general, then every general in the town
// (at newGameLoaded a descr_strat lord is NOT the garrison's general: a captain stands inside beside a leaderless
// stack, a named governor's bodyguard is one of its units; probes 2026-12-04)
function townLords(s) {
    let out = []
    let add = function(ch) {
        if (ch != null && ch.isGeneral() && out.filter(@(c) c.index == ch.index).len() == 0)
            out.append(ch)
    }
    add(s?.army?.leader)
    add(s == null ? null : ::stratMap.tile(s.tileX, s.tileY)?.character)   // the only list that has the captain then
    for (local i = 0; i < (s?.characterCount ?? 0); ++i)
        add(s.character(i))
    foreach (u in garrisonUnits(s))
        add(u.general)
    return out
}

// a home the Commonwealth holds already (Four schools with Poland as one of the lands)
function kept(name) {
    return OLD_HOME.indexof(name) != null
}

// what speaks against landing there: [text], empty when the towns can be taken
function landFailures(home, provinces) {
    let failed = []
    let c = ::game.campaign()
    foreach (h in home) {
        if (kept(h.settlement))
            continue
        let s = c.settlementByName(h.settlement)
        if (s == null) {
            failed.append($"town {h.settlement} not found")
            continue
        }
        // a lord inside (descr_strat) is cleared with his garrison, unless he is his faction's leader or heir; a garrison
        // with no lord cannot be marched out (emptied inside the town it crashes changeOwner)
        let lords = townLords(s)
        foreach (ch in lords)
            if (royal(ch))
                failed.append($"town {s.name} holds the {ch.faction?.name} leader or heir")
        if (lords.len() == 0 && (s.army?.unitCount ?? 0) > 0)
            failed.append($"town {s.name} holds a garrison with no lord")
    }
    foreach (p in provinces) {
        let holder = ::stratMap.findRegion(p)?.faction?.name
        if (!(holder in POOL_HOLDERS))
            failed.append($"{p} held by {holder}")
    }
    return failed
}

// every check first: { ok, failed, ... live objects }; old = the towns the Commonwealth leaves
function check(entry) {
    let c = ::game.campaign()
    let cw = U.factionNamed(CW), rebels = U.factionNamed(REBELS)
    if (c == null || cw == null || rebels == null)
        return { ok = false, failed = ["no campaign or factions"] }
    let failed = landFailures(entry.home, entry.provinces)
    let homes = entry.home.map(@(h) c.settlementByName(h.settlement))
    foreach (n in OLD_HOME)
        if (c.settlementByName(n)?.owner?.name != CW)
            failed.append($"{n} is not the Commonwealth's")
    let old = OLD_HOME.filter(@(n) entry.home.findindex(@(h) h.settlement == n) == null).map(@(n) c.settlementByName(n))
    return { ok = failed.len() == 0, failed, c, cw, rebels, homes, old, oldOwners = homes.map(@(s) s?.owner) }
}

// Four schools: the home of a general is the one of the school he learnt, the king's for everyone without one
function schoolHome(ch) {
    foreach (i, s in SCHOOLS)
        if ((ch?.record?.traitLevel(s.trait) ?? 0) > 0)
            return i
    return 0
}

// Four schools: one entry with the four lands' capital towns as its homes; points = what st.points saves. A land that is
// missing or refuses gives way to another of its part (of the world when that part has none left), DRAWS tries.
function fourEntry(ids, rnd) {
    let c = ::game.campaign()
    let used = {}
    foreach (id in ids)
        if (id != null)
            used[id] <- true
    let points = [], home = [], provinces = [], failed = []
    foreach (i, school in SCHOOLS) {
        let id = ids?[i]
        if (id == "") {
            let s = c.settlementByName(OLD_HOME[0])
            let tiles = []
            foreach (d in [[-1, 0], [0, -1], [0, 1], [1, 0], [-1, -1], [-1, 1], [1, -1], [1, 1]])
                tiles.append([s.tileX + d[0], s.tileY + d[1]])
            home.append({ settlement = OLD_HOME[0], tiles })
            points.append({ school = school.id, id, name = "Poland", town = OLD_HOME[0], instead = null })
            continue
        }
        let asked = regionById(id)
        local land = asked
        for (local n = 0; n <= DRAWS; ++n) {
            let why = land == null ? ["no such land"] : landFailures([land.home[0]], land.provinces)
            if (why.len() == 0)
                break
            say($"four: {school.id} -> {land?.name ?? id} refused ({", ".join(why)})")
            local pool = POOL.regions.filter(@(r) !(r.id in used) && (asked == null || r.part == asked.part))
            if (pool.len() == 0)
                pool = POOL.regions.filter(@(r) !(r.id in used))
            land = n == DRAWS || pool.len() == 0 ? null : pool[rnd(pool.len())]
            if (land != null)
                used[land.id] <- true
        }
        if (land == null) {
            failed.append($"no land for {school.id}")
            continue
        }
        home.append(land.home[0])
        provinces.extend(land.provinces)
        points.append({ school = school.id, id = land.id, name = land.name, town = land.home[0].settlement,
            instead = asked != null && asked.id != land.id ? asked.name : null })
    }
    if (failed.len() > 0)
        return { failed }
    return { id = null, name = ", ".join(points.map(@(p) p.name)), land = "four schools", capital = home[0].settlement, provinces, home, points,
        homeOf = schoolHome, failed }
}

// the characters to move, leader first, then the heir, then everyone else on the map; homeOf (Four schools) says where to
function people(cw, homeOf = null) {
    let leader = cw.leader?.character, heir = cw.heir?.character
    let out = []
    if (leader != null)
        out.append({ ch = leader, home = 0 })
    if (heir != null)
        out.append({ ch = heir, home = 1 })
    for (local i = 0; i < cw.characterCount; ++i) {
        let ch = cw.character(i)
        if (ch == null || ch.x < 0 || (leader != null && ch.index == leader.index) || (heir != null && ch.index == heir.index))
            continue
        out.append({ ch, home = 0 })
    }
    if (homeOf != null)
        foreach (p in out)
            p.home = homeOf(p.ch)
    return out
}

const STACK_MAX = 20

// The units still in an old town once its people have gone (a garrison no general led out; Army.moveTo on a garrison
// crashes the engine): each one without a general is killed and made again, same type and upgrades, in the first of
// `armies` with room. Returns how many could not be carried.
function carryGarrison(s, armies, failed) {
    local lost = 0
    foreach (u in garrisonUnits(s)) {
        if (u.general != null) {
            failed.append($"{u.general.record?.shortName}'s bodyguard stayed in {s.name}")
            continue
        }
        let rec = { type = u.type?.name, exp = u.experience, armour = u.armourLevel, weapon = u.weaponLevel }
        local made = null
        foreach (a in armies)
            if (made == null && a != null && a.unitCount < STACK_MAX)
                made = a.createUnit(rec.type, rec.exp, rec.armour, rec.weapon, -1)
        if (made == null) {
            lost++
            continue   // stays in the town and goes to the rebels with it
        }
        made.setParams(rec.exp, rec.armour, rec.weapon)
        if (!u.kill())
            failed.append($"kill {rec.type} in {s.name}")
    }
    if (lost > 0)
        failed.append($"{lost} unit(s) of {s.name}'s garrison found no room")
    return lost
}

// A home town's descr_strat lord and his garrison: he marches the stack out (a named governor made its general first,
// as in apply; a captain already leads it), and it dies outside with him (Unit.kill of a bodyguard takes its general). Killing a garrison's units
// inside the town leaves an empty stack that changeOwner's evacuation crashes on (crash report 16576, 2026-12-04).
function clearTown(s, failed) {
    for (local n = 0; n < 4 && (s.army?.unitCount ?? 0) > 0; ++n) {
        let lord = townLords(s)?[0]
        if (lord == null)
            return
        if (lord.army == null && s.army.leader == null)
            lord.army = s.army
        let a = lord.army
        if (a == null || a.index != s.army.index || !lord.relocate(s.tileX, s.tileY + 1) || lord.settlement != null) {
            failed.append($"{lord.record?.shortName} would not leave {s.name}")
            return
        }
        for (local i = a.unitCount - 1; i >= 0; --i)
            a.unit(i)?.kill()
        if (lord.valid && !(lord.markedForDeath ?? false))
            lord.kill()   // a captain has no bodyguard to take him along
    }
}

// One pass at newGameLoaded. Step 1 is the gate: if the new home cannot be taken nothing else happens (a town that was
// taken is handed back). After it, a problem is recorded and the move goes on: the Commonwealth has its new home.
function apply(entry) {
    let k = check(entry)
    if (!k.ok)
        return { ok = false, failed = k.failed }
    let failed = []
    let s0 = k.homes[0]
    let newHomes = k.homes.filter(@(s) !kept(s.name))
    // 1. the new home: clear what the old holder had inside (a descr_strat lord dies with his garrison), then take it,
    //    the capital with it (before Thorn goes, so the capital never falls with it)
    foreach (s in newHomes)
        clearTown(s, failed)
    let taken = []
    foreach (i, s in k.homes) {
        if (kept(s.name))
            continue
        if ((s.army?.unitCount ?? 0) > 0 || !s.changeOwner(k.cw, false))
            failed.append($"could not take {s.name}")
        else
            taken.append(i)
    }
    if (taken.len() < newHomes.len()) {
        foreach (i in taken)
            if (k.oldOwners[i] != null)
                k.homes[i].changeOwner(k.oldOwners[i], false)
        return { ok = false, failed }
    }
    s0.isCapital = true
    try {
        // 2. the people: leader beside the capital, heir beside the second town, everyone else beside the capital, each
        //    with his stack; what is left in the old towns goes into the leader's (then the heir's) stack
        // (a general whose land is the town he already sits in stays its governor)
        foreach (p in people(k.cw, entry?.homeOf)) {
            if (p.ch.settlement?.name == entry.home[p.home].settlement)
                continue
            // a governor commands no army: his bodyguard is a unit of the town's unled garrison, and relocate would
            // take him out alone. Made that stack's general, he marches it out whole (probe 2026-12-04).
            let town = p.ch.settlement
            if (p.ch.army == null && town?.army != null && town.army.leader == null)
                p.ch.army = town.army
            let t = tileFor(entry.home[p.home].tiles)
            if (!p.ch.relocate(t[0], t[1]))
                failed.append($"relocate {p.ch.record?.shortName}")
        }
        let leader = k.cw.leader?.character, heir = k.cw.heir?.character
        let stackOf = @(ch) ch?.army ?? ch?.settlement?.army ?? ch?.createArmy()
        let armies = [stackOf(leader), stackOf(heir)]
        foreach (s in k.old)
            carryGarrison(s, armies, failed)
        // 3. the old home to the rebels
        foreach (s in k.old)
            if (!s.changeOwner(k.rebels, false))
                failed.append($"changeOwner {s.name}")
        // 4. garrisons: the capital gets Thorn's starting unit, every other new town Gdansk's, the old ones the rebels'
        //    beast garrison (a kept Thorn is start_garrisons' job, as in any Poland start)
        foreach (i, s in k.homes)
            if (!kept(s.name))
                garrison(s, unitsOf(GARRISON?[OLD_HOME[i == 0 ? 0 : 1]] ?? []), failed)
        let beast = require("ss63.beast_terrain")
        foreach (s in k.old)
            garrison(s, beast.remapAll(POOL.thorn.rebels, null, s.name), failed)
        // 5. faith: the forest creeps in behind the Commonwealth; half the new towns are Polish settlers
        let bm = ::game.religionId("beastmen") ?? -1, pl = ::game.religionId("polish") ?? -1
        foreach (s in k.old)
            if (bm < 0 || !s.setReligion(bm, 0.5))
                failed.append($"faith {s.name}")
        foreach (s in newHomes)
            if (pl < 0 || !s.setReligion(pl, 0.5))
                failed.append($"faith {s.name}")
        // 6. the camera
        ::game.camera.jumpTo(s0.tileX, s0.tileY)
    }
    catch (e) {
        failed.append($"error: {e}")
    }
    return { ok = failed.len() == 0, failed, moved = true }
}

function run(where) {
    let st = state()
    if (st.done)
        return
    let ch = choice ?? choiceFromCounters()
    if (ch == null) {
        if (where == "newGameLoaded") {
            pending = true
            return
        }
        say($"{where}: no choice handed over (Lua panel not loaded?): Poland")
    }
    let c = ::game.campaign()
    st.done = true
    st.turn = c?.turnNumber ?? 0
    st.asked = ch?.mode ?? "poland"
    if (ch == null || ch.mode == "poland") {
        say($"{where}: Poland")
        return
    }
    // a Random choice draws again when its region refuses (up to DRAWS regions); a Pick is tried once
    let rnd = lcg(ch?.seed)
    let tried = {}
    local entry = null
    local rep = null
    local why = []
    for (local n = 0; n < (ch.mode == "pick" || ch.mode == "four" ? 1 : DRAWS); ++n) {
        if (ch.mode == "four") {
            if (ch?.beforeMove != null)
                ch.beforeMove(null)
            entry = fourEntry(ch?.points ?? [], rnd)
            if (entry.failed.len() > 0) {
                why.extend(entry.failed)
                break
            }
        }
        else {
            entry = n == 0 && ch?.first != null ? regionById(ch.first) : resolve(ch, rnd)
            if (entry == null || entry.id in tried)
                continue
            tried[entry.id] <- true
        }
        if (ch.mode != "four" && ch?.beforeMove != null)
            ch.beforeMove(entry)
        rep = apply(entry)
        if (rep?.moved ?? false)
            break
        why.append($"{entry.name}: {", ".join(rep.failed)}")
        say($"{where}: {ch.mode} -> {entry.name} refused ({", ".join(rep.failed)})")
    }
    if (!(rep?.moved ?? false)) {
        st.refused = why.len() > 0 ? "; ".join(why) : $"no region for {ch.mode} {ch?.part ?? ""}{ch?.region ?? ""}"
        say($"{where}: {st.refused}: Poland")
        return
    }
    st.mode = ch.mode
    st.region = entry.id
    st.points <- entry?.points
    st.capital = entry.capital
    if (!rep.ok)
        st.partial = ", ".join(rep.failed)
    say($"{where}: {ch.mode}{ch?.part != null ? " " + ch.part : ""} -> {entry.name} ({entry.land}), capital {entry.capital}"
        + (rep.ok ? "" : $"; problems: {st.partial}"))
}

function safeRun(where) {
    try {
        run(where)
    }
    catch (e) {
        say($"{where}: move failed: {e}")
    }
}

// The starting garrison a town gets after a move: the new home keeps Thorn's / Gdansk's units, the old home gets the
// rebels' beasts; null for every other town and after a Poland start. start_garrisons asks this before its own table,
// so a town apply() could not garrison is never filled with its old holder's units.
function garrisonFor(name) {
    let st = state()
    let entry = st.region == null ? null : regionById(st.region)
    let towns = st?.points != null ? st.points.map(@(p) p.town) : entry?.home.map(@(h) h.settlement)
    if (towns == null)
        return null
    foreach (i, t in towns)
        if (t == name)
            return kept(name) ? null : unitsOf(GARRISON?[OLD_HOME[i == 0 ? 0 : 1]] ?? [])
    if (OLD_HOME.indexof(name) != null)
        return POOL.thorn.rebels
    return null
}

// --- the turn-1 letter ----------------------------------------------------------------------------------------------
const LETTER_PIC = "great_council"
let LAND_TEXT = { beastmen = "the beasts of the forest", undead = "the restless dead", rebel = "free towns and petty lords" }

function cityName(s) {
    let n = s?.displayName ?? s?.name ?? "the town"
    let at = n.indexof(",")
    return at == null ? n : n.slice(0, at)
}

// Four schools: who came down where
function fourLetter(st) {
    let L = require("ss63.letters")
    let c = ::game.campaign()
    let key = "start_four"
    let lines = [], moved = []
    local poland = false
    foreach (i, p in st.points) {
        let town = cityName(c?.settlementByName(p.town))
        lines.append($"{SCHOOLS[i].who} at {town} in {p.name}")
        poland = poland || p.id == ""
        if (p.instead != null)
            moved.append($"{p.instead} would not take a landing, so {p.name} was found in its place.")
    }
    let body = "The Commonwealth did not come down together. " + ", ".join(lines.slice(0, 3)) + $", and {lines[3]}. "
        + (moved.len() > 0 ? " ".join(moved) + " " : "")
        + (poland ? "Gdansk lies in other hands. " : "Olsztyn and Gdansk lie in other hands. ")
        + "Each stands alone among strangers, and the realm must be joined together from four sides."
    let s0 = c?.settlementByName(st.points[0].town)
    if (L.send(key, LETTER_PIC, "The Commonwealth comes down in four lands", body, { urgent = true, once = true, annal = "realm", x = s0?.tileX ?? -1, y = s0?.tileY ?? -1 })
        || L.fired(key))
        st.lettered = true
}

// once, on the Commonwealth's first turn start after a move (a letter the turn limit drops tries again next turn)
function letter() {
    let st = state()
    if (st.lettered)
        return
    if (st?.points != null) {
        fourLetter(st)
        return
    }
    let L = require("ss63.letters")
    if (st.region == null) {
        // the player chose Random or Pick and the move was refused: say so, once (the reason is in the log)
        if (st.asked == "poland" || st.refused == null)
            return
        let key = "start_refused"
        let body = "The court hoped to begin the Commonwealth's story far from the Baltic, but the land chosen would not "
            + "take us in. The Commonwealth comes down where the chronicles always placed it, at Olsztyn and Gdansk."
        if (L.send(key, LETTER_PIC, "The Commonwealth comes down at Olsztyn", body, { urgent = true, once = true })
            || L.fired(key))
            st.lettered = true
        return
    }
    let entry = regionById(st.region)
    let c = ::game.campaign()
    if (entry == null || c == null)
        return
    let s0 = c.settlementByName(entry.home[0].settlement), s1 = c.settlementByName(entry.home[1].settlement)
    let key = $"start_{entry.id}"
    let title = $"The Commonwealth comes down in {entry.name}"
    let body = $"The Commonwealth did not come down on the Baltic coast. It came down in {entry.name}, among "
        + $"{LAND_TEXT?[entry.land] ?? "strangers"}: the court sits at {cityName(s0)}, and {cityName(s1)} holds for the "
        + "crown as well. Olsztyn and Gdansk lie far away in other hands. Every neighbour here is a stranger, and the realm "
        + "must be won from this ground."
    if (L.send(key, LETTER_PIC, title, body, { urgent = true, once = true, annal = "realm", x = s0?.tileX ?? -1, y = s0?.tileY ?? -1 })
        || L.fired(key))
        st.lettered = true
}

// --- acceptance audit -----------------------------------------------------------------------------------------------
// After a move nothing may still point at the old home: castles' countdowns and castles, the Chronicle's held provinces,
// the schools' regions, the reign's starting realm. The neighbours record may only hold factions bordering the new home.
let OLD_MARKS = ["Thorn_Province", "Gdansk_Province", "Prussia", "Prusy"]
let OLD_IDS = { Gdansk = true }   // the realm region id (schools key their regions by it)

// the first old-home mark in v (strings, and the keys and values of nested tables and arrays), or null
function marked(v) {
    let todo = [v]
    while (todo.len() > 0) {
        let x = todo.pop()
        let t = typeof x
        if (t == "string") {
            if (x in OLD_IDS)
                return x
            foreach (m in OLD_MARKS)
                if (x.indexof(m) != null)
                    return m
        }
        else if (t == "table")
            foreach (k, y in x)
                todo.extend([k, y])
        else if (t == "array")
            todo.extend(x)
    }
    return null
}

// -> [failure], empty when clean (and when the Commonwealth stayed in Poland)
function audit() {
    let st = state()
    if (st.region == null && st?.points == null)
        return []
    let out = []
    let P = ::persistent
    let places = [
        ["castles.due", P?.castles?.due], ["castles.prov", P?.castles?.prov], ["annals.mine", P?.annals?.mine],
        ["schools.detected", P?.schools?.detected], ["schools.queue", P?.schools?.queue],
        ["schools.assigned", P?.schools?.assigned], ["reigns.cur.realm0", P?.reigns?.cur?.snap?.realm]
    ]
    foreach (p in (st?.points ?? []).findindex(@(q) q.id == "") != null ? [] : places) {   // Thorn is still home then
        let hit = marked(p[1])
        if (hit != null)
            out.append($"{p[0]} holds {hit}")
    }
    // every faction that ever bordered the player still does: none was recorded at the old home
    let N = require("ss63.neighbours")
    foreach (n, _ in N.ever())
        if (!N.isNeighbour(n))
            out.append($"neighbours.ever holds {n}, which does not border the new home")
    return out
}

// newGameLoaded fires for a brand new campaign only (a loaded save never comes through here)
::events.on("newGameLoaded", @(...) safeRun("newGameLoaded"))
// the first map-open job of all (start_move is the first CORE module): the late read of the choice, before any
// onMapReady snapshot
U.onMapOpen("start_move", function() {
    if (pending) {
        pending = false
        safeRun("map open")
    }
})
::events.on("unloadCampaign", function(...) {
    choice = null
    pending = false
})
::events.on("FactionTurnStart", function(e) {
    if (e?.faction?.name != CW)
        return
    try {
        letter()
    }
    catch (err) {
        say($"letter failed: {err}")
    }
})

return { setChoice, resolve, apply, state, lcg, audit, garrisonFor, SCHOOLS }
