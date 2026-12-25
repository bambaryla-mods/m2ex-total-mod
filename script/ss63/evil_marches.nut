// evil_marches.nut (CORE) - the user's 2026-11-14 request, parts 1-3:
//   1. Beastmen incursions: every INCURSION_EVERY turns (1 turn = 1 year) one beastmen host of 10-15 Gors and Minotaurs
//      comes out of each of the 4 paths through the northern forest belt and marches on the nearest city.
//   2. Hunters: the incursion hosts and the battlefield dead (battlefield_dead.nut registers them) get a fresh order at
//      the start of each of their faction's turns: the nearest enemy army or city (incursions: the nearest city).
//      Undead hosts are NOT scripted (user, 2026-12-06): they are dropped from the list and their own AI (a turtle
//      label, descr_campaign_ai_db_ex.xml) leads them.
//   3. Ambushes: on a NEW campaign one of the 10 sets in evil_sets_data.nut is placed - static rebel stacks of beastmen
//      and undead - and their movement points are zeroed every turn so they stay where they are.
// State (saved): ::persistent.evilMarches = { set, ambush = [labels], hunters = [ {label, mode} ], lastIncursion }
// Not a UI module: registers event handlers only, touches no game state at the top level.

let SETS = require("ss63.evil_sets_data").sets
let U = require("ss63.util")
let Spawn = require("ss63.spawn")
let Court = require("ss63.court")   // not C: C() is the campaign here
let { abs, max, min } = require("math")

let K = require("ss63.evil_kin")
const REBELS = "slave"
const INCURSION_EVERY = 50
const INC_MIN = 10
const INC_MAX = 15
// path mouths (game tiles, y from the south) of the 4 corridors through the northern forest belt (map 2355x1610)
const PATHS = [[1611, 1591], [1711, 1564], [1921, 1554], [2086, 1602]]
const INC_GENERAL = "Chieftain Bodyguard"
const INC_POOL = [["Gor Herd", 4], ["Gor Shieldbearers", 4], ["Minotaurs", 3]]

function say(msg) {
    println($"ss63 marches: {msg}")
    error($"ss63 marches: {msg}\n") // rare (spawns and new campaigns), so it is kept at the error-only log level
}

function S() {
    return U.saved("evilMarches", { set = null, ambush = [], hunters = [], lastIncursion = 0 })
}

function C() {
    return ::game.campaign()
}

// ---- randomness: rand() when the VM has it, else a clock/state-seeded LCG ----------------------------------------------
local seed = 0
function rnd(n) {
    if (seed == 0) {
        local s = 12345
        try { s = s ^ ::clock().tointeger() } catch (e) {}
        try { s = s ^ (C().turnNumber * 7919) } catch (e) {}
        try {
            for (local i = 0; i < min(40, C().settlementCount); ++i)
                s = (s * 31 + (C().settlement(i)?.population ?? 0)) & 0x7fffffff
        } catch (e) {}
        seed = s == 0 ? 1 : s
    }
    seed = (seed * 1103515245 + 12345) & 0x7fffffff
    return (seed >> 8) % n
}
function weighted(pool) {
    local total = 0
    foreach (p in pool) total += p[1]
    local r = rnd(total)
    foreach (p in pool) {
        if (r < p[1]) return p[0]
        r -= p[1]
    }
    return pool[0][0]
}

// ---- spawning -------------------------------------------------------------------------------------------------------
// a general (with units[0]) on the nearest land tile within 4 of (x, y), then the rest of the units (ss63/spawn.nut)
function spawnStack(f, x, y, units, label, name, exp) {
    let army = Spawn.spawnNear(f, x, y, units[0], { label, name, exp, radius = 4 })
    if (army != null)
        Spawn.fill(army, units.slice(1), exp)
    return army
}

// ---- part 3: the ambush set of a new campaign ------------------------------------------------------------------------
function placeAmbushes() {
    let st = S()
    if (st.set != null)
        return
    if (C().turnNumber > 2) {   // an older save: no ambush set, and never try again
        st.set = -1
        say("save older than the ambush sets: none placed")
        return
    }
    // Each stack is raised by its own people's faction (undead / beastmen) and STAYS theirs. Faction.spawnArmy crashes
    // for the rebels (no family tree, 2026-11-14), and so does moving the general over (Character.switchFaction ->
    // FACTION::army_swap_faction, 2026-11-25); handing over the army alone left an undead/beastmen general leading a
    // rebel army, and his ambush asserted 'attacking character faction differs from attacking army faction'. The two
    // factions are at war with everyone (forest_war), and pinAmbushes holds the stacks at their own turn start.
    // horde split 2026-12-11: the land decides - the stack belongs to the living faction of its kind nearest to it
    let idx = rnd(SETS.len())
    st.set = idx
    local placed = 0
    foreach (i, a in SETS[idx]) {
        let f = K.holderAt(a.x, a.y, a.kind == "undead" ? "dead" : "beast")
        if (f == null) {
            say($"ambush {i}: no {a.kind} faction in this campaign")
            continue
        }
        let label = $"ss63_ambush_{idx}_{i}"
        // on the steppe Pit Lords stand in for the Minotaurs (2026-12-13); the Bestigors stay, they lead the stack
        let prov = ::stratMap.region(::stratMap.tile(a.x, a.y)?.regionId ?? -1)?.name
        let BT = require("ss63.beast_terrain")
        let units = a.units.map(@(u) u == "Minotaurs" ? BT.remap(u, prov) : u)
        let army = spawnStack(f, a.x, a.y, K.translate(f.name, units), label, K.leaderName(f.name, false), 1)
        if (army == null) {
            say($"ambush {i} ({a.kind}) found no tile near {a.x},{a.y}")
            continue
        }
        placed++
        st.ambush.append(label)
    }
    say($"ambush set {idx} placed: {placed}/{SETS[idx].len()} stacks (kept by their own factions)")
}

function characterOf(label) {
    let rec = C().findCharacterByLabel(label)
    if (rec == null || !rec.valid || !rec.isAlive)
        return null
    return rec.character
}

function pinAmbushes() {
    let st = S()
    let keep = []
    foreach (label in st.ambush) {
        let ch = characterOf(label)
        if (ch == null)
            continue   // destroyed: forget it
        keep.append(label)
        try { U.setMovement(ch, 0.0) } catch (e) {}
    }
    st.ambush = keep
}

// ---- part 1: beastmen incursions -------------------------------------------------------------------------------------
// strong herd-marks (herd_marks.nut) bring the great incursions sooner: 5 turns per Heart of the Herds, at least 30
function incursionEvery() {
    local strong = 0
    try { strong = require("ss63.herd_marks").strongMarks() } catch (_e) {}
    return max(30, INCURSION_EVERY - 5 * strong)
}

// ---- the incursion letter (court voice, 2026-11-25) ----------------------------------------------------------------
let INC_T = [
    "The Forest Spills Over"
    "The Herds Come South"
    "Out of the Northern Forest"
    "The Great Incursion"
    "Horns in the North"
    "The Beasts March"
]
let INC_POUR = [
    "Out of the dark paths of the northern forest the herds pour south, gors by the hundred and minotaurs among them."
    "The northern forest has spilled over: goatmen, gors and minotaurs are streaming south along the old paths."
    "The great herds have come out of the northern forest again, gors in their hundreds and minotaurs towering over them."
    "Every path through the northern forest is full of beasts tonight, gors and minotaurs marching south together."
    "The forest belt in the north has emptied itself onto the plains, and the gors and minotaurs come with it."
]
let INC_COUNT = [
    @(n) $"Our scouts count {n} hosts of them."
    @(n) $"There are {n} hosts of them, moving as if one mind drove them all."
    @(n) $"The watchtowers count {n} hosts, and they are not stopping to forage."
    @(n) $"{n} hosts have come out of the trees, and more horns are sounding behind them."
]
let INC_COURT = [
    "The court is appalled: they live to murder and murder to live, and now they are coming to do it here."
    "God keep the border villages, because the herd will not."
    "The court has no message for them that a herald could deliver, only steel."
    "There is no bargaining with the herd, and the Crown has no intention of trying."
    "The beastfolk were here before any of us, and the court would like them to be here a good deal less."
]
let INC_AIM = [
    "They are making for the nearest walls."
    "Each host is making for the nearest walls it can find."
    "They march on whatever walls lie closest, and they will not stop on the way."
    "The nearest towns will see them first, and soon."
]

// the letter of one incursion: hosts = how many came out (0 when none found room)
function incursionLetter(hosts, seed) {
    let parts = [Court.draw(INC_POUR, [seed, "pour"])]
    if (hosts > 0)
        parts.append(Court.draw(INC_COUNT, [seed, "count"])(hosts))
    parts.append(Court.draw(INC_COURT, [seed, "court"]))
    parts.append(Court.draw(INC_AIM, [seed, "aim"]))
    return { title = Court.draw(INC_T, [seed, "title"]), body = " ".join(parts) }
}

function incursion(force = false) {
    let st = S()
    let turn = C().turnNumber
    let every = incursionEvery()
    if (!force && (turn < every || turn - st.lastIncursion < every))
        return
    if (K.alive("beast").len() == 0)
        return
    st.lastIncursion = turn
    local hosts = 0
    foreach (i, p in PATHS) {
        let f = K.holderAt(p[0], p[1], "beast")   // horde split: the herd nearest to this path mouth
        if (f == null)
            continue
        let n = INC_MIN + rnd(INC_MAX - INC_MIN + 1)
        let units = [INC_GENERAL]
        for (local k = 1; k < n; ++k)
            units.append(weighted(INC_POOL))
        let label = $"ss63_incursion_{turn}_{i}"
        let army = spawnStack(f, p[0], p[1], K.translate(f.name, units), label, K.leaderName(f.name, true), 2)
        if (army != null) {
            st.hunters.append({ label, mode = "city" })
            hosts++
        }
    }
    say($"beastmen incursion on turn {turn}: {hosts} hosts out of the northern forest")
    try {
        let lt = incursionLetter(hosts, Court.seedOf($"incursion:{turn}", turn))
        require("ss63.letters").send($"incursion:{turn}", "horde_nearby", lt.title, lt.body, { cooldown = 10, annal = "dark" })
    } catch (e) {}
}

// ---- part 2: hunters go for the nearest enemy army or city -----------------------------------------------------------
function atWar(a, b) {
    try {
        return C().checkStance(::Enum.DiplomaticRelation.war, a, b)
    } catch (e) {
        return false
    }
}

// factions whose hosts are never given orders: the AI leads them (undead turtle, user 2026-12-06)
let UNSCRIPTED = {}   // + every dead faction (horde split 2026-12-11), filled below
foreach (d in K.members("dead"))
    UNSCRIPTED[d] <- true

// mode "city": the nearest enemy city; "any": the nearest enemy city or field army; "player" (border invasions,
// invasions.nut 2026-12-06): the nearest city or field army of the local player only.
// The candidate cities and armies of a faction + mode are listed once per hunt() pass in `cache` (final review #8: a
// big invasion has many hunters); distances are still taken per hunter, and validity is re-checked then.
function targetsOf(own, mode, cache) {
    let key = $"{own.name}|{mode}"
    if (cache != null && key in cache)
        return cache[key]
    let me = ::game.localFaction()?.name
    let only = mode == "player" ? me : null
    let cities = [], armies = []
    for (local i = 0; i < C().settlementCount; ++i) {
        let s = C().settlement(i)
        if (s == null || !s.valid) continue
        let o = s.owner
        if (o == null || o.name == own.name) continue
        if (only != null && o.name != only) continue
        if (o.name != REBELS && !atWar(own, o)) continue
        cities.append([s, o.name])
    }
    if (mode == "any" || mode == "player") {
        for (local fi = 0; fi < C().factionCount; ++fi) {
            let f = C().factionByOrder(fi)
            if (f == null || f.name == own.name || !atWar(own, f)) continue
            if (only != null && f.name != only) continue
            for (local ai = 0; ai < f.armyCount; ++ai) {
                let a = f.army(ai)
                if (a != null && !a.isNavy && a.transportingNavy == null)   // nobody marches at a ship
                    armies.append([a, f.name])
            }
        }
    }
    let out = { cities, armies }
    if (cache != null)
        cache[key] <- out
    return out
}

function nearestTarget(own, army, mode, cache = null) {
    let x = army.tileX, y = army.tileY
    if (x == null || y == null)
        return null
    let near = @(dx, dy) max(dx, dy)
    local best = null, bestD = 1 << 30
    let T = targetsOf(own, mode, cache)
    foreach (c in T.cities) {
        let s = c[0]
        if (!s.valid) continue
        let d = near(abs(s.tileX - x), abs(s.tileY - y))
        if (d < bestD) { bestD = d; best = { kind = "city", settlement = s } }
    }
    foreach (c in T.armies) {
        let a = c[0]
        if (a == null || !a.valid || a.tileX == null || a.inSettlement() != null || a.inFort() != null) continue
        let d = near(abs(a.tileX - x), abs(a.tileY - y))
        if (d < bestD) { bestD = d; best = { kind = "army", army = a } }
    }
    return best
}

// Send an army at a nearestTarget() result. Two engine traps, both seen 2026-12-25 (assert "fought over a distance of
// more than one tile"): an army that cannot get all the way opens its battle from where it stands, tiles apart. So
//   - attack and siege orders only when it gets there this turn, else it just walks. A tenth of its points is kept in
//     hand: the promised cost is a little low (132 and 134 of 140 ended one tile short);
//   - one battle at a time, assaults included. The first battle's scroll stops the others before they set off, so they
//     wait in `queue` and are ordered when that battle is over, if it is still their turn. again() then finds the
//     target anew: the old one may be dead or gone.
local attacking = false
let queue = []   // [{ faction, ch, army, again }]

function orderTo(ch, army, t, again) {
    let goal = t.kind == "army" ? t.army : t.settlement
    let d = ch.movementDigest(::Enum.PathSearchType.avoidZoc, 1)
    let way = t.kind == "army" ? d?.armies.findvalue(@(r) r.army?.index == goal.index)
        : d?.settlements.findvalue(@(r) r.settlement?.index == goal.index)
    if (way == null || way.moveCost > d.movePoints * 0.9) {
        ch.moveTo(goal.tileX, goal.tileY)
        return
    }
    local battle = t.kind == "army"
    if (!battle)
        try { battle = army.canAssault(t.settlement) } catch (e) {}
    if (battle && attacking) {
        queue.append({ faction = army.faction.name, ch, army, again })
        return
    }
    if (t.kind == "army" ? army.attackArmy(t.army) == 0 : !army.besiegeSettlement(t.settlement, battle))
        ch.moveTo(goal.tileX, goal.tileY)
    else if (battle)
        attacking = true
}

// false = the last battle is still being resolved, ask again next tick (util.whenSafe)
function nextAttack() {
    attacking = false
    while (queue.len() > 0 && !attacking) {
        let q = queue[0]
        let ours = q.army.valid && q.ch.valid && C().currentFaction?.name == q.faction
        let t = ours ? q.again() : null
        if (t != null && (U.battlePending(q.army) || (t.kind == "army" && U.battlePending(t.army))))
            return false
        queue.remove(0)
        if (t != null)
            orderTo(q.ch, q.army, t, q.again)
    }
    return true
}
U.onBattleEnd("marches", @(_b) U.whenSafe("marches", nextAttack))
::events.on("PreBattleWithdrawal", @(...) U.whenSafe("marches", nextAttack))
::events.on("unloadCampaign", function(...) {
    attacking = false
    queue.clear()
})

// a registered hunter or a pinned ambush: other modules leave it alone
function isScripted(label) {
    return (label ?? "") != "" && (S().ambush.indexof(label) != null || S().hunters.findvalue(@(h) h.label == label) != null)
}

function hunt(factionName) {
    let st = S()
    let own = C().factionByName(factionName)
    if (own == null)
        return
    let keep = []
    local orders = 0
    let cache = {}
    foreach (h in st.hunters) {
        let ch = characterOf(h.label)
        if (ch == null || ((ch.faction?.name ?? "") in UNSCRIPTED))
            continue
        keep.append(h)
        if (ch.faction?.name != factionName)
            continue
        let army = ch.army ?? ch.bodyguard?.army
        if (army == null || !army.valid)
            continue
        // a hunter that took a town (or sits in a fort) is its garrison: the AI leads it until it is back in the field.
        // (2026-12-16; not what froze the Gnawing Swarm's turn that day, see garrison_guard.nut)
        let home = army.inSettlement() ?? army.inFort()
        if (home != null) {
            error($"ss63 marches: {factionName} {h.label} left alone, garrison at {army.tileX},{army.tileY}\n")
            continue
        }
        let t = nearestTarget(own, army, h.mode, cache)
        if (t == null)
            continue
        try {
            // logged before the order goes out, so a turn that sticks shows the last one given
            let goal = t.kind == "army" ? t.army : t.settlement
            error($"ss63 marches: {factionName} {h.label} at {army.tileX},{army.tileY} -> {t.kind} {goal.tileX},{goal.tileY}\n")
            let mode = h.mode
            orderTo(ch, army, t, @() nearestTarget(own, army, mode))
            orders++
        } catch (e) {
            error($"ss63 marches: order failed for {h.label}: {e}\n")
        }
    }
    // the list is shared by both factions: keep the other faction's hunters too
    st.hunters = keep
    if (orders > 0)
        error($"ss63 marches: {factionName} hunters given {orders} order(s)\n")
}

function addHunter(label, mode = "any") {
    if (label == null || label == "")
        return
    foreach (h in S().hunters)
        if (h.label == label)
            return
    S().hunters.append({ label, mode })
}

// the labels of every registered hunter (a copy)
function hunterLabels() {
    return S().hunters.map(@(h) h.label)
}

// pin a stack where it stands (movement zeroed at its faction's turn start), like the ambush sets
function addAmbush(label) {
    if (label != null && label != "" && S().ambush.indexof(label) == null)
        S().ambush.append(label)
}

// unpin a stack and send it hunting
function release(label, mode = "city") {
    S().ambush = S().ambush.filter(@(l) l != label)
    addHunter(label, mode)
}

// ---- wiring --------------------------------------------------------------------------------------------------------
function safe(name, fn) {
    try { fn() } catch (e) { error($"ss63 marches: {name} failed: {e}\n") }
}

// once per campaign (util resets this on unloadCampaign, so a new campaign started later in the session gets its set)
U.onMapReady("marches", function() {
    safe("placeAmbushes", placeAmbushes)
    // not while the map is still opening: a movement write replans the move (M2EX 04/12), see util.setMovement
    U.whenSafe("marches.pin", @() safe("pinAmbushes", pinAmbushes))
})

::events.on("FactionTurnStart", function(e) {
    let n = e?.faction?.name
    if (n == REBELS)
        safe("pinAmbushes", pinAmbushes)
    else if (K.isBeast(n)) {
        safe("pinAmbushes", pinAmbushes)   // a stack the hand-over missed still stays put
        if (n == K.firstAlive("beast"))   // once a round: on the turn of the first living herd
            safe("incursion", incursion)
        safe("hunt", @() hunt(n))
    }
    else if (K.isDead(n)) {
        safe("pinAmbushes", pinAmbushes)
        safe("hunt", @() hunt(n))
    }
    else if (n == "hell")
        safe("hunt", @() hunt("hell"))   // the bands out of Hell Portals (lairs.nut)
})
::events.on("PreFactionTurnStart", function(e) {
    attacking = false
    queue.clear()
    if (e?.faction?.name == REBELS)
        safe("pinAmbushes", pinAmbushes)
})

// the letter test harness (script/dev/letter_matrix.nut): the incursion letter with hand-made counts, no save needed
function letterSamples() {
    let out = []
    foreach (i, n in [4, 3, 0, 2, 4])
        out.append(incursionLetter(n, Court.seedOf($"incursion:{50 + i * 50}", 50 + i * 50)).__merge({ family = "incursion" }))
    return out
}

return { addHunter, hunterLabels, addAmbush, release, incursion, incursionEvery, placeAmbushes, hunt, nearestTarget, orderTo, isScripted, incursionLetter, letterSamples }
