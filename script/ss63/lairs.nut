// Dark lairs in the ruins (CORE module, 2026-11-19; extends the scarred land, FEATURES_scarred_land.md 5.7).
//
// When the undead, the forest hordes or the Hell Host raze a town (scars.raze), or hold a ruin at all, the ruin gets
// their building: Beast Lair (forest), Ossuary (undead), Hell Portal (hell). It is one EDB chain, `dark_lair`, that
// nobody can build (gen_dark_lairs.py); this module plants it with Settlement.createBuilding. It recruits that faction's
// units, the base ones at once and the rest behind the same ESC_* escalation as its barracks, and ruins held by an evil
// faction are not frozen (scars.ruinsTick), so every conquest of theirs becomes a place to raise more.
//
// Held by anyone else it is a curse, until it is torn down (demolished from the building list):
//   - the town's unrest is held at TURMOIL, the holder's provinces next to it at DREAD
//   - the ruin cannot be resettled (scars.resettle refuses)
//   - every RISE_EVERY turns its faction, if alive, raises a band next to it that hunts the nearest city
// AI holders tear it down at once (at the first tick they hold it); the rebels leave it standing.
// Ticked by scars.tick (the local faction's turn start), after the damage effects.
// State: the building itself is the state (saved with the settlement); ::persistent.scars.prov[p].lairHeld counts turns.

let Spawn = require("ss63.spawn")
let K = require("ss63.evil_kin")
let C = require("ss63.court")

const CHAIN = "dark_lair"
const TURMOIL = 4
const DREAD = 1
const RISE_EVERY = 3
const BAND_MIN = 4
const BAND_MAX = 6
let KIND = { forest = "beast_lair", undead = "ossuary", hell = "hell_portal" }
let OWNER = { beast_lair = "forest", ossuary = "undead", hell_portal = "hell" }
let NAME = { beast_lair = "Beast Lair", ossuary = "Ossuary", hell_portal = "Hell Portal" }
let RISE_TEXT = {
    beast_lair = "the herds come back to their lair"
    ossuary = "the dead climb out of the ossuary"
    hell_portal = "daemons step through the portal"
}
// [unit, weight]; the first unit of a band is its leader's
let BAND = {
    forest = [["Ungor Spearmen", 4], ["Ungor Herd", 3], ["Gor Herd", 2], ["Centigors", 1]]
    undead = [["Undead Skeleton Spearmen", 4], ["Tomb Skeleton Archers", 2], ["Undead Zombies", 3], ["Grave guard", 1]]
    hell = [["Hell Marauders", 4], ["Hell Nurglings", 2], ["Hell Marauder Horsemen", 2], ["Hell Bloodletters", 1]]
}
let LEADER = { forest = "Gor Herd", undead = "Grave guard", hell = "Hell Axe Marauders" }

function say(msg) {
    error($"ss63.lairs: {msg}\n")
}

// every herd and dead domain (horde split 2026-12-11) and Hell; their lair kind follows K.template
function isEvil(f) {
    return f != null && K.isDark(f)
}

// the lair level standing in a settlement ("ossuary"...), or null
function lairOf(s) {
    if (s == null || !s.valid)
        return null
    let b = s.buildingOfChain(CHAIN)
    return (b != null && b.valid) ? b.levelName : null
}

function nameOf(level) {
    return NAME?[level] ?? "lair"
}

// "a Beast Lair", "an Ossuary"
function aName(level) {
    let n = nameOf(level)
    return ("AEIOU".indexof(n.slice(0, 1)) != null ? "an " : "a ") + n
}

// make sure an evil holder has its own lair here; true when one was planted
function claim(s, f) {
    if (!isEvil(f))
        return false
    let want = KIND[K.template(f)]
    let cur = lairOf(s)
    if (cur == want)
        return false
    if (cur != null)
        s.destroyBuilding(CHAIN, false)
    s.recruitPoolFrozen = false   // before the seed: a frozen settlement takes no pools
    let b = s.createBuilding(want)
    if (b != null) {
        // writing the level runs the engine's level_set, which seeds the pools the level grants (else they wait a turn)
        try { b.level = b.level } catch (e) { say($"pool seed in {s.name} failed: {e}") }
    }
    say($"{f.name} raised {aName(want)} in {s.name}" + (b == null ? " - REFUSED" : ""))
    return b != null
}

function tearDown(s, why) {
    let lvl = lairOf(s)
    if (lvl == null)
        return false
    let ok = s.destroyBuilding(CHAIN, false)
    say($"{nameOf(lvl)} in {s.name} torn down ({why}): {ok}")
    return ok
}

local seed = 0
function rnd(n) {
    if (seed == 0) {
        seed = 7919
        try { seed = seed ^ ::clock().tointeger() } catch (_e) {}
        try { seed = seed ^ (::game.campaign().turnNumber * 104729) } catch (_e) {}
        seed = (seed & 0x7FFFFFFF) | 1
    }
    seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
    return n <= 1 ? 0 : (seed >> 8) % n
}

function weighted(list) {
    local total = 0
    foreach (x in list)
        total += x[1]
    local r = rnd(total)
    foreach (x in list) {
        if (r < x[1])
            return x[0]
        r -= x[1]
    }
    return list[0][0]
}

// a band of the lair's faction next to the town; returns the army or null
function rise(s, level) {
    let fname = OWNER[level]
    // the land decides: a beast lair wakes the nearest living herd, an ossuary the nearest dead domain
    let f = fname == "hell" ? K.aliveNamed("hell") : K.holderAt(s.tileX, s.tileY, fname == "forest" ? "beast" : "dead")
    if (f == null)
        return null
    let turn = ::game.campaign().turnNumber
    let label = $"ss63_lair_{s.name}_{turn}"
    let army = Spawn.spawnNear(f, s.tileX, s.tileY, K.translate(f.name, [LEADER[fname]])[0], { label, exp = 1, radius = 4 })
    if (army == null) {
        say($"no tile for the rising at {s.name}")
        return null
    }
    let n = BAND_MIN + rnd(BAND_MAX - BAND_MIN + 1)
    let units = []
    for (local i = 1; i < n; ++i)
        units.append(weighted(BAND[fname]))
    Spawn.fill(army, K.translate(f.name, units), 1)
    try { require("ss63.evil_marches").addHunter(label, "city") } catch (e) { say($"hunter failed: {e}") }
    say($"rising at {s.name}: {f.name}, {army.unitCount} units")
    return army
}

// --- letter text (court voice, 2026-11-25) ----------------------------------------------------------------------------
// a title drawn from the ones that fit the engine's 40 characters (all of them when none fits)
function fitTitle(titles, seed) {
    let ok = titles.filter(@(t) t.len() <= 40)
    let pick = C.draw(ok.len() > 0 ? ok : titles, seed)
    return pick.len() == 0 ? pick : pick.slice(0, 1).toupper() + pick.slice(1)   // a title opening on "the Ruins of X"
}

function cap(s) {
    return s.len() == 0 ? s : s.slice(0, 1).toupper() + s.slice(1)
}

// what comes out of each lair, as a clause ("the dead climb out of the ossuary")
let LAIR_RISE = {
    ossuary = [
        "the dead climb out of the ossuary"
        "the bones in the ossuary get up and walk"
        "the ossuary empties itself onto the roads"
        "the dead in the ossuary wake and come looking for the living"
    ]
    beast_lair = [
        "the herds come back to their lair"
        "the herd returns to its lair in force"
        "goatmen pour out of the lair"
        "the beasts gather at the lair and come out hunting"
    ]
    hell_portal = [
        "daemons step through the portal"
        "the portal opens and daemons step through it"
        "the portal spits out another band of madmen and daemons"
        "something steps through the portal looking for a city to burn"
    ]
}
let LAIR_RISE_ANY = ["something comes out of it", "something crawls out of it", "it sends out its brood", "it wakes and sends out its band"]

// L = { n = "Ossuary" (N capitalised, for titles), an = "an Ossuary", An = "An Ossuary", r = what rises }, t = the town
let LAIR_T = {
    found = [
        @(L, t) $"{L.An} in {t}"
        @(L, t) $"Something Foul in {t}"
        @(L, t) $"The Dark Nests in {t}"
        @(L, t) $"A Nest in {t}"
        @(L, t) $"{t} Is Fouled"
    ]
    rise = [
        @(L, t) $"Out of the {L.N}"
        @(L, t) $"The {L.N} Opens"
        @(L, t) $"The {L.N} Wakes"
        @(L, t) $"A Rising at {t}"
        @(L, t) $"Again at {t}"
    ]
    gone = [
        @(L, t) $"The {L.N} Is Gone"
        @(L, t) $"Down Comes the {L.N}"
        @(L, t) $"{t} Breathes Again"
        @(L, t) $"The {L.N} at {t} Burns"
        @(L, t) $"{t} Is Clean"
    ]
}
let LAIR_FIND = [
    @(L, t) $"In the ruins of {t} our men found {L.an}."
    @(L, t) $"Clearing the ruins of {t}, our men came upon {L.an}, and two of them have not slept since."
    @(L, t) $"The dark left {L.an} behind in the ruins of {t}, and it is still in use."
    @(L, t) $"Under the rubble of {t} stands {L.an}, raised by whoever razed the town."
    @(L, t) $"Our garrison in {t} reports {L.an} in the ruins, and asks the Crown what in God's name to do with it."
]
let LAIR_CURSE = [
    @(L) $"While it stands the town will not settle, the lands around live in dread, and every few years {L.r}."
    @(L) $"As long as it stands the town stays unquiet, the provinces around it are afraid, and every few years {L.r}."
    @(L) $"While it stands there is no order in the town and no peace in the lands next to it, and every few years {L.r}."
    @(L) $"It keeps the town in turmoil and its neighbours in dread, and every few years {L.r}."
]
let LAIR_DEMOLISH = [   // 2026-11-29: a lair is cleared by a garrison over three years, not demolished
    "Tear it down first of all: a garrison of twenty or more must hold the ruin for three years and clear it."
    "The court wants it torn down before anything else: send a strong garrison to clear it, three years of work."
    "Clear it with the garrison, and do it first: three years, and it will cost men."
    "It comes down first, before a single house goes up: a garrison must root it out over three years."
    "The court is appalled that it stands at all. Put a strong garrison in the ruin and clear it."
]
let LAIR_OUT = [
    @(L, t, k) $"At {t} {L.r}: a host of {k} stands outside the walls."
    @(L, t, k) $"At {t} once again {L.r}, and a host of {k} now stands outside the walls."
    @(L, t, k) $"The garrison of {t} reports that {L.r}: a host of {k}, hunting the nearest city."
    @(L, t, k) $"A host of {k} has come out of the {L.n} at {t}, and it is making for the nearest city."
    @(L, t, k) $"The {L.n} at {t} has done what it was made for: a host of {k} stands outside the walls."
]
let LAIR_RISE_COURT = [
    "The court is appalled, and not surprised."
    "The court said this would happen, and takes no pleasure in being right."
    "The Crown wants them broken before they reach a town that still has people in it."
    "Filth, and more filth behind it."
    "Nobody at court is sleeping well tonight."
]
let LAIR_AGAIN = [
    @(L) $"It will come again while the {L.n} stands."
    @(L) $"And it will keep coming while the {L.n} stands."
    @(L) $"There will be more while the {L.n} stands."
    @(L) $"The {L.n} will send more until it is torn down."
]
let LAIR_DOWN = [
    @(L, t) $"The {L.n} in {t} has been pulled down and burnt to the last beam."
    @(L, t) $"Our men tore down the {L.n} in {t} and put what was left of it to the torch."
    @(L, t) $"The {L.n} at {t} is rubble now, and the rubble has been salted."
    @(L, t) $"Nothing is left of the {L.n} in {t} but ash and a smell the wind is slowly taking away."
    @(L, t) $"The {L.n} in {t} is down, though the sappers say its stones were warm to the touch."
]
let LAIR_DOWN_COURT = [
    "The land around breathes again."
    "The court breathes easier, and so does every village near it."
    "The Crown thanks the men who did it, and asks that they wash."
    "The court will not miss it."
    "One door fewer for the dark. The court counts it a good year's work."
]
let LAIR_RESETTLE = [
    "The ruin can be resettled now."
    "Nothing now stops the ruin being resettled."
    "Settlers may go back to the ruin whenever the treasury allows."
    "The ruin is free to be resettled."
]

// a lair letter: kind = "found" | "rise" | "gone", level = the lair level (may be null), units = the rising's size
function lairLetter(kind, level, town, units, seed) {
    let lv = level ?? ""
    let an = aName(lv)
    let L = { n = nameOf(lv), N = cap(nameOf(lv)), an, An = cap(an), r = C.draw(LAIR_RISE?[lv] ?? LAIR_RISE_ANY, [seed, "rise"]) }
    let title = fitTitle(LAIR_T[kind].map(@(f) f(L, town)), [seed, "title"])
    local parts = null
    if (kind == "found")
        parts = [C.draw(LAIR_FIND, [seed, "find"])(L, town), C.draw(LAIR_CURSE, [seed, "curse"])(L), C.draw(LAIR_DEMOLISH, [seed, "demolish"])]
    else if (kind == "rise")
        parts = [C.draw(LAIR_OUT, [seed, "out"])(L, town, units), C.draw(LAIR_RISE_COURT, [seed, "court"]), C.draw(LAIR_AGAIN, [seed, "again"])(L)]
    else
        parts = [C.draw(LAIR_DOWN, [seed, "down"])(L, town), C.draw(LAIR_DOWN_COURT, [seed, "court"]), C.draw(LAIR_RESETTLE, [seed, "resettle"])]
    return { title, body = " ".join(parts) }
}

function letter(key, title, body, s) {
    try {
        require("ss63.letters").send(key, "faction_troubled", title, body, { x = s.tileX, y = s.tileY })
    }
    catch (e) {
        say($"letter failed: {e}")
    }
}

// the letter of one lair event, its words drawn per occurrence (key + turn + tile)
function sendLair(kind, key, level, s, town, units) {
    let lt = lairLetter(kind, level, town, units, C.seedOf(key, ::game.campaign().turnNumber, s.tileX, s.tileY))
    letter(key, lt.title, lt.body, s)
}

// --- clearing a lair (2026-11-29): the garrison (20+ army points) is frozen CLEAR_TURNS and loses
// (CLEAR_COMMAND - its general's command)% of its men every turn; then the lair is torn down for good ---------------
function startClearing(s) {
    let Sc = require("ss63.scars")
    let D = require("ss63.scars_data")
    let prov = ::stratMap.region(s.regionId)?.name
    let p = ::persistent?.scars?.prov?[prov]
    if (p == null || lairOf(s) == null)
        return "there is no lair here"
    if (s.owner?.id != ::game.localFactionId())
        return "not our town"
    if (p?.lairClear != null)
        return "the clearing is already under way"
    let g = Sc.garrisonOf(prov)
    if (typeof g == "string")
        return g
    if (g.points < D.ARMY_POINTS_MIN)
        return $"the garrison is too weak ({g.points} of {D.ARMY_POINTS_MIN} points)"
    p.lairClear <- { started = ::game.campaign().turnNumber, done = 0 }
    require("ss63.freeze").hold($"sett:{prov}", D.CLEAR_TURNS)
    say($"{s.name}: clearing started by the garrison ({g.points} points)")
    return null
}

function clearing(s) {
    let prov = ::stratMap.region(s.regionId)?.name
    let c = ::persistent?.scars?.prov?[prov]?.lairClear
    if (c == null)
        return null
    return { turnsLeft = require("ss63.scars_data").CLEAR_TURNS - c.done }
}

// one turn of clearing; true when the lair came down this turn
function clearTick(prov, p, s, lvl, shown) {
    let Sc = require("ss63.scars")
    let D = require("ss63.scars_data")
    let g = Sc.garrisonOf(prov)
    if (typeof g == "string" || g.points < D.ARMY_POINTS_MIN) {
        p.lairClear <- null
        require("ss63.freeze").release($"sett:{prov}")
        letter($"lair:clearstop:{s.name}:{::game.campaign().turnNumber}", "The clearing has stopped",
            $"The garrison of {shown(s)} is too weak to go on clearing {aName(lvl)}. It needs twenty points of seasoned men again.", s)
        return false
    }
    let cmd = g.army.leader?.record?.command ?? 0
    local loss = D.CLEAR_COMMAND - cmd
    if (loss < 0)
        loss = 0
    Sc.bleed(g.army, @(_k) loss / 100.0)
    p.lairClear.done++
    say($"{s.name}: clearing turn {p.lairClear.done}/{D.CLEAR_TURNS}, command {cmd}, losses {loss}%")
    if (p.lairClear.done < D.CLEAR_TURNS)
        return false
    p.lairCleared <- true
    p.lairClear <- null
    tearDown(s, "cleared by the garrison")
    p.lairHeld <- 0
    letter($"lair:cleared:{s.name}:{::game.campaign().turnNumber}", $"{cap(nameOf(lvl))} cleared",
        $"After three years of hard fighting in the rubble the garrison of {shown(s)} has torn down {aName(lvl)}. The ruin can be resettled.", s)
    return true
}

// a lair still owed (never cleared) on a ruin: it cannot be resettled, and a demolish is planted back
function owed(p) {
    return p?.ruin != null && p?.lairLevel != null && !(p?.lairCleared ?? false)
}

// demolished from the building list (2026-11-29): it cannot simply be pulled down - it comes back. True when planted.
function replant(p, s, f, local_, shown) {
    if (f?.id != local_ || !owed(p))
        return false
    let b = s.createBuilding(p.lairLevel)
    if (b == null)
        return false
    letter($"lair:back:{s.name}:{::game.campaign().turnNumber}", $"{cap(aName(p.lairLevel))} cannot be pulled down",
        $"Our people tore at {aName(p.lairLevel)} in {shown(s)}, and by morning it stood again. It cannot simply be pulled down: a garrison of twenty or more must hold the ruin and clear it, three years of hard and bloody work.", s)
    say($"{nameOf(p.lairLevel)} in {s.name} demolished by hand - planted back")
    return true
}

// st = ::persistent.scars, nb = scars' neighbours(name), shown = scars' shownName(settlement)
function tick(st, nb, shown) {
    let local_ = ::game.localFactionId()
    // running save (2026-11-29): a lair already gone stays gone - only lairs standing now need clearing
    if (!(st?.lairsV2 ?? false)) {
        st.lairsV2 <- true
        foreach (name, p in st.prov) {
            if (p.ruin == null)
                continue
            let s = ::stratMap.findRegion(name)?.settlement
            if (s != null && s.valid && lairOf(s) == null)
                p.lairCleared <- true
        }
    }
    foreach (name, p in st.prov) {
        if (p.ruin == null)
            continue
        let s = ::stratMap.findRegion(name)?.settlement
        if (s == null || !s.valid)
            continue
        let f = s.owner
        if (isEvil(f)) {
            p.lairCleared <- false
            p.lairClear <- null
            claim(s, f)
            p.lairLevel <- lairOf(s)      // known even if we take it and demolish it before our first tick (null if refused)
            s.recruitPoolFrozen = false
            p.lairHeld <- 0
            continue
        }
        local lvl = lairOf(s)
        if (lvl != null)
            p.lairLevel <- lvl           // rebels too: a lair standing now is owed once we take the ruin
        if (f?.id != local_ && p?.lairClear != null) {
            p.lairClear <- null          // the clearing garrison is gone with the town
            require("ss63.freeze").release($"sett:{name}")
        }
        if (lvl == null && replant(p, s, f, local_, shown))
            lvl = lairOf(s)              // planted back: this turn's curse, rising and clearing still happen
        if (lvl == null) {
            if ((p?.lairHeld ?? 0) > 0 && f?.id == local_)
                sendLair("gone", $"lair:gone:{s.name}:{::game.campaign().turnNumber}", p?.lairLevel, s, shown(s), 0)
            p.lairHeld <- 0
            continue
        }
        if (f?.id == local_ && p?.lairClear != null && clearTick(name, p, s, lvl, shown))
            continue
        if (f == null || f.name == "slave")
            continue
        if (f.id != local_) {
            tearDown(s, $"{f.name} holds it")
            p.lairHeld <- 0
            p.lairCleared <- true        // torn down by its holder: gone for good, not a demolish to undo
            continue
        }
        let held = (p?.lairHeld ?? 0) + 1
        p.lairHeld <- held
        p.lairLevel <- lvl
        if ((s.turmoil ?? 0) < TURMOIL)
            s.turmoil = TURMOIL
        foreach (n in nb(name)) {
            let ns = ::stratMap.findRegion(n)?.settlement
            if (ns != null && ns.owner?.id == f.id && (ns.turmoil ?? 0) < DREAD)
                ns.turmoil = DREAD
        }
        if (held == 1)
            sendLair("found", $"lair:found:{s.name}:{::game.campaign().turnNumber}", lvl, s, shown(s), 0)
        if (held % RISE_EVERY == 0) {
            let army = rise(s, lvl)
            if (army != null)
                sendLair("rise", $"lair:rise:{s.name}:{::game.campaign().turnNumber}", lvl, s, shown(s), army.unitCount)
        }
    }
}

// what the UI shows for a settlement
function info(s) {
    let lvl = lairOf(s)
    if (lvl == null)
        return null
    return { level = lvl, name = nameOf(lvl), article = aName(lvl).slice(0, 1).toupper() + aName(lvl).slice(1), owner = OWNER[lvl], turmoil = TURMOIL, every = RISE_EVERY, rises = RISE_TEXT[lvl] }
}

// the letter test harness (script/dev/letter_matrix.nut): every letter kind with hand-made inputs, no save needed
function letterSamples() {
    let out = []
    let towns = ["Gdansk", "the Ruins of Constantinople", "Smolensk"]
    foreach (kind in ["found", "rise", "gone"])
        foreach (lvl in ["ossuary", "beast_lair", "hell_portal", null])
            foreach (i, town in towns) {
                let lt = lairLetter(kind, lvl, town, 4 + i, C.seedOf($"lair:{kind}:{town}:{60 + i * 9}", 60 + i * 9, 400 + i, 300))
                out.append({ family = $"{kind}/{lvl ?? "none"}", title = lt.title, body = lt.body })
            }
    return out
}

return { aName, lairOf, claim, tearDown, tick, rise, info, startClearing, clearing, owed, isEvil, nameOf, CHAIN, KIND, lairLetter, letterSamples }
