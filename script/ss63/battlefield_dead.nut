// The dead rise from big battlefields.
//   Every famous battle (the crossed swords on the campaign map, Tile.battleSite) is noticed at the start of the
//   local player's turn. Whether anything rises depends on who fought and who won (see outcome() below, 2026-11-25).
//   If it does, one turn later ONE undead stack of 8-12 units rises on that spot (2026-11-14: it used to be
//   up to three full stacks). Its size follows the casualties of the battle that made the marker, read when the battle
//   ended (PostBattle), or the marker's own `size` when no recorded battle is next to it.
//
// Finding the markers (2026-11-15): only the tiles around the battles recorded since the last scan are read. PostBattle
// fires for AI-vs-AI battles too (13 autoresolved AI battles logged in one test turn), so nothing is missed. The old
// whole-map walk read every tile, ~0.57 s per player turn on the 1674x887 map (measured 2026-11-15).
//
// State (saved): ::persistent.fieldDead = { seen = {key -> true}, pending = [ {x, y, dead, due, orcs, elves} ],
//   battles = { "x,y" -> {x, y, dead, orcs, elves} } }  orcs / elves = how many sides were that (risen_kin.nut; absent
//   in older saves)
//    (init / lastBattle are left over from the whole-map version and unused)
// Not a UI module: registers event handlers only, touches no game state at the top level.

let U = require("ss63.util")
let Spawn = require("ss63.spawn")
let K = require("ss63.evil_kin")
let R = require("ss63.risen_kin")
let { abs, max, min, sqrt } = require("math")

const DELAY_TURNS = 1       // turns between the marker appearing and the dead rising
const MIN_UNITS = 6         // the smallest host
const MAX_UNITS = 12        // the largest host (one stack)
// units = MIN_UNITS + sqrt(casualties) * this (truncated), capped at MAX_UNITS. Tuned 2026-12-05 for Massive unit size,
// where battles kill 4000-6000 (every rising was 12 units at 0.1/8): 1000 dead -> 7, 4000 -> 9, 6400 -> 10, 14400 -> 12
const DEAD_PER_SQRT = 0.05
const SITE_RADIUS = 2       // tiles around a recorded battle searched for its marker
const MATCH_RADIUS = 1      // a marker takes the casualties of a recorded battle this close (it may sit a tile off)

// Unit pools by strength. Names are export_descr_unit types owned by the undead.
const POOL_FODDER = ["Undead Zombies", "Undead Skeleton Warriors", "Undead Skeleton Spearmen", "Tomb Skeleton Archers"]
const POOL_MID = ["Undead Crypt Ghouls", "Tomb Skeleton Horsemen", "Undead Black Knights", "Undead Grave Guard Greatswords",
    "Undead Grave Guard Halberdiers"]
const POOL_ELITE = ["Undead Wight Guard", "Undead Barded Black Knights", "Tomb Guard"]

function say(msg) {
    println($"ss63 fielddead: {msg}")
    error($"ss63 fielddead: {msg}\n") // visible at the error-only log level; rare enough (once per battlefield) to keep
}

function S() {
    return U.saved("fieldDead", { seen = {}, pending = [], battles = {} })
}

// tiny deterministic generator, so a given battlefield always raises the same host (and no dependency on rand())
local seed = 12345
function rnd(n) {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff
    return (seed >> 8) % n
}

// ---- what happened: the casualties of every battle, kept until the next scan ------------------------------------

U.onBattleEnd("fielddead", function(b) {
    local dead = 0
    for (local i = 0; i < b.sideCount; ++i) {
        let s = ::battle.sideStrength(i)
        // each side reports its own men and the men against it; count a side's own losses only
        dead += max(0, s.deployed - s.remaining)
    }
    let x = b.strategyX
    let y = b.strategyY
    let battles = S().battles
    let key = $"{x},{y}"
    if (dead > (battles?[key]?.dead ?? -1))
        battles[key] <- { x, y, dead }.__update(R.sidesOf(b))
    say($"battle at {x},{y}: {dead} casualties")
})

// ---- who fought, and does anything rise (user, 2026-11-25) ----------------------------------------------------
//   normal beat normal            -> RISE_PLAIN % the dead rise
//   normal beat a dark power      -> nothing rises (the victors made sure)
//   a dark power beat normal      -> RISE_DARK_WON % the dead rise (else the dark ones ate / trampled / erased them)
//   dark beat dark                -> nothing rises (the fallen were of the dark already)
// The roll is a hash of the battlefield key, so a given battlefield always gets the same answer.

const RISE_PLAIN = 80
const RISE_DARK_WON = 50

// a battle-site side (victorFaction / loserFaction) -> internal faction name, or null. The engine gives the display
// name ("Duchy of Gondor", "Rebels"); a faction object, a faction index and an internal name are accepted too.
function sideName(v) {
    if (v == null)
        return null
    let t = typeof v
    if (t == "integer")
        return ::game.faction(v)?.name
    if (t == "string") {
        let low = v.tolower()
        if (low == "rebels" || low == "slave")
            return "slave"
        for (local i = 0; i < ::game.factionCount(); ++i) {
            let f = ::game.faction(i)
            if (f == null)
                continue
            if (f.name == low || (f.displayName ?? "").tolower() == low)
                return f.name
        }
        return null
    }
    return v?.name
}

function safeSide(v) {
    try {
        return sideName(v)
    }
    catch (e) {
        return null
    }
}

// { kind = "plain" | "guarded" | "dark_won" | "dark_only", rises, win, lose (engine names or null), dark (engine name or null) }
function outcome(site, key) {
    let win = safeSide(site?.victorFaction)
    let lose = safeSide(site?.loserFaction)
    let winDark = win != null && K.isDark(win)   // any herd, any dead domain, Hell (horde split 2026-12-11)
    let loseDark = lose != null && K.isDark(lose)
    let roll = U.hash(key) % 100
    if (winDark && loseDark)
        return { kind = "dark_only", rises = false, win, lose, dark = win }
    if (loseDark)
        return { kind = "guarded", rises = false, win, lose, dark = lose }
    if (winDark)
        return { kind = "dark_won", rises = roll < RISE_DARK_WON, win, lose, dark = win }
    return { kind = "plain", rises = roll < RISE_PLAIN, win, lose, dark = null }
}

// ---- finding the crossed swords -----------------------------------------------------------------------------

// casualties of the biggest recorded battle within MATCH_RADIUS of the tile, else the marker's size
function deadAt(battles, x, y, site) {
    local dead = -1
    foreach (_k, b in battles) {
        if (abs(b.x - x) <= MATCH_RADIUS && abs(b.y - y) <= MATCH_RADIUS && b.dead > dead)
            dead = b.dead
    }
    return dead > 0 ? dead : site.size
}

// orc and elven sides of the recorded battles that close, else of the two sides the marker names
function kinAt(battles, x, y, o) {
    local n = R.sidesNamed(o.win, o.lose)
    foreach (_k, b in battles) {
        if (abs(b.x - x) <= MATCH_RADIUS && abs(b.y - y) <= MATCH_RADIUS)
            n = R.most(n, b)
    }
    return n
}

function scanSites() {
    let st = S()
    let battles = st.battles
    let looked = {}
    local found = 0
    foreach (_k, b in battles) {
        for (local y = b.y - SITE_RADIUS; y <= b.y + SITE_RADIUS; ++y)
            for (local x = b.x - SITE_RADIUS; x <= b.x + SITE_RADIUS; ++x) {
                let tk = $"{x},{y}"
                if ((tk in looked) || !::stratMap.isInBounds(x, y))
                    continue
                looked[tk] <- true
                let site = ::stratMap.tile(x, y)?.battleSite
                if (site == null || !site.valid)
                    continue
                let key = $"{x},{y},{site.year},{site.size}"
                if (key in st.seen)
                    continue
                st.seen[key] <- true
                let dead = deadAt(battles, x, y, site)
                let o = outcome(site, key)
                if (o.rises) {
                    st.pending.append({ x, y, dead, due = ::game.campaign().turnNumber + DELAY_TURNS }.__update(kinAt(battles, x, y, o)))
                    found++
                }
                try {
                    require("ss63.letters_world").battlefield(x, y, site, o)
                }
                catch (e) {
                    error($"ss63 fielddead: letter failed: {e}\n")
                }
                say($"new battlefield {x},{y} ({site.victorFaction} beat {site.loserFaction}, size {site.size}, ~{dead} dead) - {o.kind}, {o.rises ? "the dead rise" : "nothing rises"}")
            }
    }
    st.battles = {}
    return found
}

// ---- raising the host ---------------------------------------------------------------------------------------

function pick(pool) {
    return pool[rnd(pool.len())]
}

// The unit list for `n` units: mostly rabble, with ghouls/knights/guards creeping in as the host grows.
// Elite units only appear in hosts of 11 or more.
function composition(n) {
    let midChance = min(60, 10 + n * 2)               // % of slots that are a mid unit
    let eliteChance = n < 11 ? 0 : 10                 // % of slots that are an elite unit (only the biggest hosts)
    let out = []
    for (local i = 0; i < n; ++i) {
        let r = rnd(100)
        if (r < eliteChance)
            out.append(pick(POOL_ELITE))
        else if (r < eliteChance + midChance)
            out.append(pick(POOL_MID))
        else
            out.append(pick(POOL_FODDER))
    }
    return out
}

function raise(job) {
    let f = K.holderAt(job.x, job.y, "dead")   // the land decides: the nearest dead domain raises them
    if (f == null) {
        say("no living dead faction in this campaign")
        return
    }
    let n = min(MIN_UNITS + (sqrt(job.dead.tofloat()) * DEAD_PER_SQRT).tointeger(), MAX_UNITS)
    seed = (job.x * 7919 + job.y * 104729 + job.dead) & 0x7fffffff
    let list = R.mix(K.translate(f.name, composition(n)), job)   // the orcs and elves who fell here rise as well
    let exp = job.dead >= 1500 ? 3 : (job.dead >= 400 ? 2 : 1)
    // the general comes with the first unit; labelled, so evil_marches.nut can find the host and send it at the
    // nearest army or city (2026-11-14)
    let label = $"ss63_fielddead_{::game.campaign().turnNumber}_{job.x}_{job.y}"
    let army = Spawn.spawnNear(f, job.x, job.y, list[0], { label, name = "Wight", lastName = "Lord", age = 60, radius = 3 })
    if (army == null) {
        say($"no room for a stack at {job.x},{job.y}")
        return
    }
    try {
        require("ss63.evil_marches").addHunter(label)
    }
    catch (e) {
        error($"ss63 fielddead: could not register the host as a hunter: {e}\n")
    }
    let raised = 1 + Spawn.fill(army, list.slice(1), exp)
    say($"the dead rise at {job.x},{job.y}: {raised} units for ~{job.dead} casualties, {R.text(job)}")
}

function update() {
    let st = S()
    scanSites()
    let turn = ::game.campaign().turnNumber
    let keep = []
    foreach (job in st.pending) {
        if (job.due > turn) {
            keep.append(job)
            continue
        }
        try {
            raise(job)
        }
        catch (e) {
            error($"ss63 fielddead: raise failed at {job.x},{job.y}: {e}\n")
        }
    }
    st.pending = keep
}

// once per turn, on the human player's turn
::events.on("FactionTurnStart", function(e) {
    let f = e?.faction
    if (!U.mapUp() || f == null || f.isPlayerControlled != 1)
        return
    try {
        update()
    }
    catch (err) {
        error($"ss63 fielddead: FactionTurnStart failed: {err}\n")
    }
})

return { update, scanSites, raise, outcome }
