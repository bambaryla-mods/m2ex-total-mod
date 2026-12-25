// Faction revival (user, 2026-11-16). CORE module.
//
// When a faction dies we record who killed it (the faction that took its towns), then it rises again in its ORIGINAL
// capital (the capital it held when first seen, i.e. at campaign start for everyone already on the map):
//   killer of the same faith     -> 50 years later, 2 strong armies, 100 000
//   killer of another faith      -> 25 years later, 4 strong armies, 250 000
//   rebels (slave)               -> 10 years later, otherwise as "another faith" (the rebels' faith is heretic)
// "Culture group" = faith, per the user. One turn = one year (timescale 1.00 in descr_strat).
// Every faction gets MAX_REVIVALS (3) revivals: the 4th defeat is final.
// Slaughtered: if at the moment of death every province of the realm holding its original capital (realm_data) is
// held by undead, beastmen (forest) or the hell host, it never returns and those provinces become 100% evil.
// Never revived: the rebels and the commonwealth.
//
// How a revival runs (tested in game 2026-11-16, see memory ss63-faction-revival):
//   rise   (due turn)   status alive + horde flag, the armies spawn around the capital, leader set, treasury set,
//                       war with whoever holds the capital
//   settle (next turn)  the capital is handed over, horde flag cleared, capital set
// Handing the town over on the rise turn itself does not work: the engine destroys the faction again at end turn.
// Both steps run on the local player's turn, from campaignTick, once per turn.
//
// State (saved): ::persistent.revival = {
//   home = {faction -> {capital, province}}, faith = {faction -> religion id}, names = {faction -> [first names]},
//   owners = {province -> faction} (snapshot, refreshed every faction turn start), lastLoss = {faction -> taker},
//   deaths = {faction -> n}, dead = {faction -> true} (dedupes the engine's repeated FactionDestroyed),
//   gone = {faction -> "final" | "slaughtered"}, pending = {faction -> {due, armies, money, killer, stage, at}}, lastRun }

let U = require("ss63.util")
let Spawn = require("ss63.spawn")
let VO = require("ss63.letters_voice")
let C = require("ss63.court")   // court voice (2026-11-25): seeds per occurrence, no letter when Mordor is in it (silent)
let { max } = require("math")

const MAX_REVIVALS = 3
const STACK = 20
const EXP = 3
const TOP_TYPES = 8
const REVOLT_END = 5      // the revolt name holds until the faction has this many settlements (the first realm rung)
let NEVER = { slave = true, commonwealth = true }
let EVIL = require("ss63.evil_kin").darkSet()   // horde split 2026-12-11: all twelve and Hell
let SAME = { years = 50, armies = 2, money = 100000 }
let OTHER = { years = 25, armies = 4, money = 250000 }
const REBEL_YEARS = 10

function say(msg) {
    error($"ss63.revival: {msg}\n") // error level: the mod's cfg hides println
}

function S() {
    return U.saved("revival", { home = {}, faith = {}, names = {}, owners = {}, lastLoss = {}, deaths = {}, dead = {},
        gone = {}, pending = {}, interrupted = {}, revolt = {}, news = {}, lastRun = -1 })
}

function put(t, k, v) {
    if (k in t)
        t[k] = v
    else
        t[k] <- v
}

function drop(t, k) {
    if (k in t)
        t.$rawdelete(k)
}

function turnNow() {
    return ::game.campaign()?.turnNumber ?? 0
}

function regionIndex() {
    let out = {}
    let n = ::stratMap.regionCount()
    for (local i = 0; i < n; ++i) {
        let r = ::stratMap.region(i)
        if (r != null)
            out[r.name] <- r
    }
    return out
}

// ---- what we know about a living faction ---------------------------------------------------------------------------

function remember(f) {
    if (f == null || f.status != 0 || (f.name in NEVER) || U.waiting(f.name))
        return // an arriver's home is recorded once it has settled (ME plan 3)
    let st = S()
    let name = f.name
    if (!(name in st.home)) {
        let cap = f.capital ?? (f.settlementCount > 0 ? f.settlement(0) : null)
        if (cap != null) {
            let r = ::stratMap.region(cap.regionId)
            put(st.home, name, { capital = cap.name, province = r?.name ?? "" })
        }
    }
    let faith = f.religionId ?? -1
    if (faith >= 0)
        put(st.faith, name, faith)
    let names = []
    for (local i = 0; i < f.characterCount && names.len() < 8; ++i) {
        let rec = f.character(i)?.record
        let first = rec?.shortName ?? ""
        if ((rec?.isFamilyMember ?? false) && first != "" && names.indexof(first) == null)
            names.append(first)
    }
    if (names.len() > 0)
        put(st.names, name, names)
}

// province owners; a change records who took a province from whom
function snapshot() {
    let st = S()
    let n = ::stratMap.regionCount()
    for (local i = 0; i < n; ++i) {
        let r = ::stratMap.region(i)
        let now = r?.faction?.name
        if (now == null)
            continue
        let was = st.owners?[r.name]
        if (was != null && was != now)
            put(st.lastLoss, was, now)
        put(st.owners, r.name, now)
    }
}

// ---- death -----------------------------------------------------------------------------------------------------------

// the faction that took most of its provinces since the last snapshot, else the last one that took any, else rebels
function killerOf(name) {
    let st = S()
    let counts = {}
    let n = ::stratMap.regionCount()
    for (local i = 0; i < n; ++i) {
        let r = ::stratMap.region(i)
        if (r == null || st.owners?[r.name] != name)
            continue
        let now = r.faction?.name
        if (now != null && now != name)
            put(counts, now, (counts?[now] ?? 0) + 1)
    }
    local best = null
    local bestN = 0
    foreach (k, v in counts)
        if (v > bestN) {
            best = k
            bestN = v
        }
    return best ?? st.lastLoss?[name] ?? "slave"
}

// the home realm's provinces when every one of them is in evil hands, else null
function slaughterLands(name) {
    let home = S().home?[name]
    if (home == null || home.province == "")
        return null
    let realm = U.realms().byProvince?[home.province]
    let provs = realm?.provinces ?? [home.province]
    let idx = regionIndex()
    foreach (p in provs)
        if (!((idx?[p]?.faction?.name ?? "") in EVIL))
            return null
    return provs
}

function purgeFaith(provs) {
    let evil = ::game.religionId("evil")
    let idx = regionIndex()
    foreach (p in provs) {
        let s = idx?[p]?.settlement
        if (s == null)
            continue
        try {
            s.setReligion(evil, 1.0)
        }
        catch (e) {
            say($"setReligion {p} failed: {e}")
        }
    }
}

function letter(key, pic, title, body, sett) {
    try {
        let o = { once = true, urgent = true, annal = "fall" }
        if (sett != null) {
            o.x <- sett.tileX
            o.y <- sett.tileY
        }
        require("ss63.letters").send(key, pic, title, body, o)
    }
    catch (_e) {}
}

// death letters wait for the player's turn and go out only if the faction is still dead then: the engine also destroys
// and at once re-raises factions (see reconcile), and that must not be announced
function queueNews(name, key, pic, m, sett) {
    put(S().news, name, { key, pic, title = m.title, body = m.body, x = sett?.tileX ?? -1, y = sett?.tileY ?? -1 })
}

function sendNews() {
    let st = S()
    foreach (name, n in clone st.news) {
        drop(st.news, name)
        let f = U.factionNamed(name)
        if (f != null && f.status == 0 && !(name in st.gone))
            continue // it came back on its own: there was no defeat to announce
        try {
            require("ss63.letters").send(n.key, n.pic, n.title, n.body, { once = true, urgent = true, x = n.x, y = n.y, annal = "fall" })
        }
        catch (_e) {}
    }
}

function onDestroyed(f) {
    if (f == null || (f.name in NEVER) || U.waiting(f.name))
        return // a dormant arriver is not dead: the engine fires FactionDestroyed for it too (ME plan 3)
    let st = S()
    let name = f.name
    if ((name in st.gone) || (name in st.dead))
        return // the engine repeats FactionDestroyed for dead factions
    put(st.dead, name, true)
    let deaths = (st.deaths?[name] ?? 0) + 1
    put(st.deaths, name, deaths)
    let was = st.pending?[name]
    if (was != null && was.stage == 1)
        put(st.interrupted, name, was) // a risen horde that had not settled yet: see reconcile()
    drop(st.pending, name)
    let killer = killerOf(name)
    let home = st.home?[name]
    let capital = home != null ? ::game.campaign()?.settlementByName(home.capital) : null

    let lands = slaughterLands(name)
    if (lands != null) {
        purgeFaith(lands)
        put(st.gone, name, "slaughtered")
        drop(st.revolt, name)
        say($"{name} died (defeat {deaths}, killer {killer}): home realm all evil - slaughtered, {lands.len()} provinces turned evil")
        let holder = regionIndex()?[home?.province ?? ""]?.faction?.name ?? killer
        let key = $"revival:gone:{name}"
        if (!C.silent(name, killer, holder))
            queueNews(name, key, "horde_destruction", VO.slaughtered(name, killer, holder, C.seedOf(key, turnNow())), capital)
        return
    }
    if (deaths > MAX_REVIVALS) {
        put(st.gone, name, "final")
        drop(st.revolt, name)
        say($"{name} died for the {deaths}th time (killer {killer}): no more revivals")
        let key = $"revival:gone:{name}"
        if (!C.silent(name, killer))
            queueNews(name, key, "faction_troubled", VO.finalDefeat(name, killer, C.seedOf(key, turnNow())), capital)
        return
    }
    local terms = OTHER
    local years = OTHER.years
    if (killer == "slave")
        years = REBEL_YEARS
    else {
        let mine = st.faith?[name] ?? f.record?.religionId ?? -1
        let theirs = U.factionNamed(killer)?.religionId ?? -2
        if (mine >= 0 && mine == theirs) {
            terms = SAME
            years = SAME.years
        }
    }
    let due = turnNow() + years
    put(st.pending, name, { due, armies = terms.armies, money = terms.money, killer, stage = 0, at = -1 })
    say($"{name} died (defeat {deaths} of {MAX_REVIVALS + 1}), killer {killer}: rises on turn {due} with {terms.armies} armies and {terms.money}")
    let key = $"revival:defeat:{name}:{deaths}"
    if (!C.silent(name, killer))
        queueNews(name, key, "faction_troubled", VO.defeated(name, killer, C.seedOf(key, turnNow())), capital)
}

// ---- revival ---------------------------------------------------------------------------------------------------------

let unitCache = {}
function strongUnits(f) {
    if (f.name in unitCache)
        return unitCache[f.name]
    let cats = [::Enum.UnitCategory.infantry, ::Enum.UnitCategory.cavalry, ::Enum.UnitCategory.monster]
    let list = []
    let n = ::units.count()
    for (local i = 0; i < n; ++i) {
        let t = ::units.at(i)
        if (t == null || t.generalUnit || cats.indexof(t.category) == null)
            continue
        if (!t.hasOwnership(f.id))
            continue
        list.append(t)
    }
    list.sort(@(a, b) b.recruitCost <=> a.recruitCost)
    let out = []
    foreach (t in list) {
        if (out.len() >= TOP_TYPES)
            break
        out.append(t.name)
    }
    unitCache[f.name] <- out
    return out
}

// "Kiev, Ukraine" -> "Kiev"
function cityName(s) {
    let n = s?.displayName ?? s?.name ?? "the city"
    let at = n.indexof(",")
    return at == null ? n : n.slice(0, at)
}

// the revolt name and ruler title ("Revolutionary Republic of Gondor", "First Citizen %S"); realm_titles skips the
// faction while it revolts, and the names are not saved, so this runs on rise, every player turn and every map open
function showRevolt(f) {
    let rv = S().revolt?[f.name]
    if (rv == null)
        return
    try {
        require("ss63.realm_titles").applyNames(f, rv.name, rv.title)
    }
    catch (e) {
        f.displayName = rv.name
    }
}

// a revolt with REVOLT_END settlements has won a realm back: the normal realm name returns
function endRevolt(f) {
    let st = S()
    let rv = st.revolt?[f.name]
    if (rv == null)
        return
    drop(st.revolt, f.name)
    local newName = null
    try {
        newName = require("ss63.realm_titles").endRevolt(f)
        require("ss63.letters_world").rebaseRank(f.name)
    }
    catch (e) {
        say($"{f.name}: realm title after the revolt failed: {e}")
    }
    if (newName == null && rv.old != "")
        f.displayName = rv.old
    say($"{f.name}: revolt over ({f.settlementCount} settlements), now {f.displayName}")
    let key = $"revival:restored:{f.name}:{st.deaths?[f.name] ?? 0}"
    if (C.silent(f.name))
        return
    let m = VO.restored(f.name, rv.name, newName ?? "", C.seedOf(key, turnNow()))
    letter(key, "hungarian_king_coronation", m.title, m.body, f.capital)
}

function revolts() {
    foreach (name, _ in clone S().revolt) {
        let f = U.factionNamed(name)
        if (f == null || f.status != 0)
            continue
        if (U.towns(f) >= REVOLT_END)
            endRevolt(f)
        else
            showRevolt(f)
    }
}

function rise(f, job, turn) {
    let st = S()
    let name = f.name
    let home = st.home?[name]
    let s = home != null ? ::game.campaign()?.settlementByName(home.capital) : null
    if (s == null) {
        say($"{name}: no original capital on record, revival dropped")
        drop(st.pending, name)
        return
    }
    if (f.status == 0) {
        say($"{name}: already alive, revival dropped")
        drop(st.pending, name)
        return
    }
    let best = strongUnits(f)
    let gen = ::units.generalUnit(f.id, false)?.name ?? (best.len() > 0 ? best[0] : null)
    if (gen == null) {
        say($"{name}: no units it may field, revival dropped")
        drop(st.pending, name)
        return
    }
    let names = st.names?[name] ?? [""]
    require("ss63.kings_oath").notOurs(f.name)     // no war of the king's, an old one that wakes with them included (2026-12-25)
    f.status = 0
    f.isHorde = true // a faction with no settlement dies at once unless it is a horde
    local made = 0
    local leader = null
    for (local i = 0; i < job.armies; ++i) {
        let army = Spawn.spawnNear(f, s.tileX, s.tileY, gen,
            { name = names[i % names.len()], exp = EXP, age = 35, radius = 6, family = (i == 0) })
        if (army == null)
            continue
        made++
        let fillUp = []
        for (local k = 0; k < STACK - 1 && best.len() > 0; ++k)
            fillUp.append(best[k % best.len()])
        Spawn.fill(army, fillUp, EXP)
        if (leader == null)
            leader = army.leader?.record
    }
    if (made == 0) {
        f.isHorde = false
        f.status = 2
        job.due = turn + 1
        say($"{name}: no room to spawn around {s.name}, retrying next turn")
        return
    }
    if (leader != null) {
        try {
            f.setLeader(leader, true)
        }
        catch (e) {
            say($"{name}: setLeader failed: {e}")
        }
    }
    f.money = job.money
    let holder = s.owner
    if (holder != null && holder.name != "slave" && holder.id != f.id) {
        try {
            ::game.campaign().setStance(::Enum.DiplomaticRelation.war, f, holder)
        }
        catch (e) {
            say($"{name}: war on {holder.name} failed: {e}")
        }
    }
    drop(st.dead, name) // alive again: its next defeat counts
    drop(st.interrupted, name)
    job.stage = 1
    job.at = turn
    let rv = VO.revoltOf(name)
    if (rv != null) {
        // a revolt record survives a death (the engine's destroy + re-raise keeps the revolt going); keep its pre-revolt name
        let old = st.revolt?[name]?.old ?? f.displayName ?? ""
        put(st.revolt, name, { name = rv[0], title = rv[1], old })
        showRevolt(f)
    }
    say($"{name} RISES at {s.name}: {made}/{job.armies} armies, {job.money}, capital held by {holder?.name}, as {rv?[0]}")
    let key = $"revival:rise:{name}:{st.deaths?[name] ?? 0}"
    if (C.silent(name, holder?.name ?? ""))
        return
    let m = VO.rise(name, holder?.name ?? "", cityName(s), rv?[0] ?? VO.short(name), made, C.seedOf(key, turn, s.tileX, s.tileY))
    letter(key, "horde_nearby", m.title, m.body, s)
}

function settle(f, job) {
    let st = S()
    let name = f.name
    drop(st.pending, name)
    drop(st.interrupted, name)
    if (f.status != 0) {
        say($"{name}: fell again before settling")
        return
    }
    let home = st.home?[name]
    let s = home != null ? ::game.campaign()?.settlementByName(home.capital) : null
    if (s != null && s.owner?.id != f.id) {
        local ok = false
        try {
            ok = s.changeOwner(f, false)
        }
        catch (e) {
            say($"{name}: changeOwner {s.name} failed: {e}")
        }
        say($"{name} retakes {s.name}: {ok}")
        if (ok)
            try { require("ss63.scars").resettle(s, f, true) } catch (_e) {}   // a revived faction rebuilds its ruined capital
    }
    f.isHorde = false
    if (s != null && s.owner?.id == f.id) {
        try {
            f.capital = s
        }
        catch (_e) {}
    }
}

function step(name, job, turn) {
    let f = U.factionNamed(name)
    if (f == null) {
        drop(S().pending, name)
        return
    }
    if (job.stage == 0) {
        if (turn >= job.due)
            rise(f, job, turn)
    }
    else if (turn > job.at)
        settle(f, job)
}

// The engine sometimes destroys a faction and re-raises it at once (seen 2026-11-16: a revived horde's leader fell in
// battle with no heir; FactionDestroyed fired with the status dead, and a turn later it was alive under the other
// army's general). A faction marked dead that is alive again without our rise() was never really defeated: undo it.
// Only checked on the player's turn: during the round the engine also flashes DEAD factions alive for a moment
// (status 0, a stray general) and destroys them again at once - that must not count as a comeback.
function reconcile() {
    let st = S()
    foreach (name, _ in clone st.dead) {
        let f = U.factionNamed(name)
        if (f == null || f.status != 0 || f.characterCount == 0)
            continue
        drop(st.dead, name)
        drop(st.gone, name)
        put(st.deaths, name, max(0, (st.deaths?[name] ?? 1) - 1))
        drop(st.pending, name)
        let job = st.interrupted?[name]
        if (job != null)
            put(st.pending, name, job) // resume: the capital is still handed over
        drop(st.interrupted, name)
        say($"{name} is alive again on its own: defeat not counted ({st.deaths[name]}), {job != null ? "revival resumed" : "nothing pending"}")
    }
}

function tick(...) {
    let c = ::game.campaign()
    if (c == null || !U.mapUp())
        return
    if (c.currentFaction?.id != ::game.localFaction()?.id)
        return
    try {
        if (!::ui.canEndTurn())
            return
    }
    catch (_e) {
        return
    }
    let st = S()
    let turn = c.turnNumber
    if (st.lastRun == turn)
        return
    st.lastRun = turn
    reconcile()
    sendNews()
    foreach (name, job in clone st.pending) {
        try {
            step(name, job, turn)
        }
        catch (e) {
            say($"{name}: step failed: {e}")
        }
    }
    try {
        revolts()
    }
    catch (e) {
        say($"revolts failed: {e}")
    }
}

// ---- wiring ----------------------------------------------------------------------------------------------------------

// FactionDestroyed also fires for factions that are alive (seen for a revived norgebor horde whose leader fell in
// battle, test 2026-11-16), so a death only counts when the status says dead. An alive one is rechecked once, at the
// next faction turn start, in case the status flips after the event.
let suspects = {}
function checkSuspects() {
    foreach (name, _ in clone suspects) {
        let f = U.factionNamed(name)
        if (f != null && f.status != 0)
            onDestroyed(f)
        else
            say($"{name}: FactionDestroyed while alive, ignored")
    }
    suspects.clear()
}

U.onMapReady("revival", function() {
    for (local i = 0; i < ::game.factionCount(); ++i)
        remember(::game.faction(i))
    snapshot()
    say($"tracking {S().home.len()} factions")
})

::events.on("FactionTurnStart", function(e) {
    try {
        checkSuspects()
        remember(e?.faction)
        snapshot()
    }
    catch (err) {
        say($"turn start failed: {err}")
    }
})

::events.on("FactionDestroyed", function(e) {
    try {
        let f = e?.faction
        if (f == null || (f.name in NEVER))
            return
        if (f.status == 0)
            suspects[f.name] <- true
        else
            onDestroyed(f)
    }
    catch (err) {
        say($"FactionDestroyed failed: {err}")
    }
})

::events.on("campaignTick", tick)

// the revolt names are not saved: show them again on every map open (after realm_titles' own pass)
U.onMapOpen("revival_names", function() {
    foreach (name, _ in S().revolt) {
        let f = U.factionNamed(name)
        if (f != null && f.status == 0)
            showRevolt(f)
    }
})

return { state = S, strongUnits }
