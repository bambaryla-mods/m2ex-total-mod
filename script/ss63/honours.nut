// Regiment honours (CORE module, 2026-11-19; FEATURES_army.md section 2).
//
// After a HARD Commonwealth victory the 1-3 regiments that did the most earn a battle honour named after the nearest
// settlement (in a siege: the besieged town). The first honour goes into the name, Polish style:
// "3. Brygada Olsztyńska spod Olsztyna" (genitive from city_genitive_data.nut; a town without one gives " (Kalisz)").
// Later honours only go into the roll. Each of the first three honours gives +1 chevron at once, and the regiment's
// chevrons never fall below its honour count (re-applied at every Commonwealth turn start).
// A general's company is keyed "bg:<label>" and carries its honours with him; unit_names asks decorate() for its name.
// When he dies, dead_guard leaves the company behind under the same name, and the entry is re-keyed to that name.
//
// State (saved): ::persistent.honours = { units = { key -> { stem, type, floor, gone, missing, roll = [...] } } }
//   roll entry: { turn, year, place, shown, suffix, enemy, odds, cost, heroic }

let U = require("ss63.util")
let L = require("ss63.battle_ledger")
let CO = require("ss63.court")
let { min } = require("math")

const CW = "commonwealth"
const MAX_FLOOR = 3       // only the first three honours raise chevrons
const MAX_NAME = 64       // longer names keep the honour in the roll only (probe P5 may change this)
const STYLE = "spod"      // "spod" (Polish genitive) or "of"
const MISSING_SWEEPS = 2  // turn sweeps a unit may be absent before its entry counts as gone
// what makes a victory hard (FEATURES_army.md 2.2) and who earns it (2.3)
const MIN_ODDS = 0.6
const HARD_ODDS = 1.25
const HARD_COST = 0.25
const HEROIC_ODDS = 2.0
const HEROIC_COST = 0.40

function say(msg) {
    error($"ss63.honours: {msg}\n")
}

function S() {
    return U.saved("honours", { units = {} })
}

function suffixFor(place) {
    if (STYLE == "of")
        return $" of {place.shown}"
    return place.gen != null ? $" spod {place.gen}" : $" ({place.shown})"
}

// --- queries (UI, unit_names) -------------------------------------------------------------------------------------
function entry(key) {
    return key == null ? null : S().units?[key]
}

function count(key) {
    return entry(key)?.roll.len() ?? 0
}

// the name a unit with this key should carry: plain + the first honour's suffix (if it fits)
function decorate(key, plain) {
    let e = entry(key)
    if (e == null || e.roll.len() == 0 || plain == null)
        return plain
    e.stem = plain
    let full = plain + e.roll[0].suffix
    return full.len() <= MAX_NAME ? full : plain
}

function all() {
    return S().units
}

// unit_upgrade: a retype costs chevrons; the floor must not undo that
function onRetyped(key, newXp) {
    let e = entry(key)
    if (e != null && e.floor > newXp)
        e.floor = newXp
}

// --- the award ----------------------------------------------------------------------------------------------------
function hardness(cw, kind) {
    if (cw.result != 2 || kind == 5 || kind == 6 || cw.odds < MIN_ODDS)
        return null
    if (!(cw.odds >= HARD_ODDS || cw.cost >= HARD_COST || cw.success == 0))
        return null
    return { heroic = cw.odds >= HEROIC_ODDS || (cw.odds >= 1.0 && cw.cost >= HEROIC_COST) }
}

function pick(rows, n) {
    let cands = []
    foreach (r in rows) {
        if (r.routed || r.start <= 0 || r.end <= 0)
            continue
        let k = r.killed.tofloat() / r.start
        let b = r.lost.tofloat() / r.start
        local ok = false
        local score = 0.0
        if (r.source == "snap") {
            ok = r.xpGained >= 1 || b >= 0.35
            score = r.xpGained + b
        }
        else {
            ok = k >= 0.5 || b >= 0.35 || r.xpGained >= 2
            score = k + 0.75 * b + (r.isBg ? 0.25 : 0.0)
        }
        if (ok)
            cands.append({ row = r, score })
    }
    cands.sort(@(a, b) b.score <=> a.score)
    return cands.slice(0, min(n, cands.len())).map(@(c) c.row)
}

function award(u, key, s) {
    if (require("ss63.legion_rules").isLegionType(u?.type?.name))   // the King's Legion lives by its own chevrons (2026-12-03)
        return false
    let st = S().units
    if (!(key in st))
        st[key] <- { stem = L.stemOf(u.name ?? ""), type = u.type?.name ?? "", floor = 0, gone = null, missing = 0, roll = [] }
    let e = st[key]
    e.roll.append(s)
    e.missing = 0
    if (e.floor < MAX_FLOOR) {
        e.floor++
        u.experience = min(9, (u.experience ?? 0) + 1)
    }
    if (u.general == null) {
        let want = decorate(key, e.stem)
        if (want != null && want != "" && u.name != want)
            u.name = want
    }
    else {
        // a company's name is unit_names' job; it asks decorate() on its next sweep
        try { require("ss63.unit_names").sweep() } catch (_e) {}
    }
    return true
}

// --- the letter's words (court voice, 2026-11-25) ----------------------------------------------------------------------
function capFirst(s) {
    if (s == "" || s[0] < 'a' || s[0] > 'z')
        return s
    return s.slice(0, 1).toupper() + s.slice(1)
}

let TITLES = [
    @(p) $"Honours of {p}"
    @(p) $"Honours at {p}"
    @(p) $"{capFirst(p)} Remembered"
    @(p) $"The Roll of {p}"
    @(p) $"Glory at {p}"
    @(p) $"They Held at {p}"
]
let LEAD = [
    @(p, l) $"The Crown honours the regiments that held at {p}: {l}."
    @(p, l) $"At {p} these regiments did the hard work, and the Crown has noticed: {l}."
    @(p, l) $"The Crown sets the name of {p} on the colours of {l}."
    @(p, l) $"The field at {p} was won the hard way, and these regiments won it: {l}."
    @(p, l) $"When {p} hung in the balance, these regiments tipped it: {l}."
]
let LEAD_HEROIC = [
    @(p, l) $"The Crown honours the regiments that held at {p} against all odds: {l}."
    @(p, l) $"At {p} the odds said run, and these regiments did not listen: {l}."
    @(p, l) $"Outnumbered at {p}, these regiments stood and won it anyway: {l}."
    @(p, l) $"The chancery has checked the numbers from {p} twice and still cannot believe them: {l} held."
    @(p, l) $"Nobody at court expected {p} to be won, and these regiments did not ask the court: {l}."
]
// who was beaten, by the court's band (court.band; the respectful get their own); `w` = the people's name
let FOE = {
    liked = [
        @(w) $"It was {w} across the field, friends on any other day, so the court takes its pride quietly."
        @(w) $"That the enemy was {w} takes some of the shine off it; the court wishes them a swift peace."
        @(w) $"The court would rather have toasted {w} than beaten them, but beaten they were, and fairly."
        @(w) $"{capFirst(w)} fought well, which only makes the honour heavier."
    ]
    // Rhun, Angmar, the Imperium: worthy rivals, not friends (court.stance "respectful")
    respectful = [
        @(w) $"Beating {w} is no small thing, and the court says so with a straight face and a full glass."
        @(w) $"It was {w} on the other side, and the court respects them too much to gloat, though only just."
        @(w) $"A win over {w} is an honour worth having; they are no easy enemy."
        @(w) $"The court thinks well of {w}, which only makes this sweeter."
    ]
    disliked = [
        @(w) $"That it was {w} they beat makes the wine taste better."
        @(w) $"The enemy was {w}, and nobody at court lost sleep over the result."
        @(w) $"{capFirst(w)} will think twice before they try the Commonwealth again."
        @(w) $"A lesson in manners for {w}, delivered in person."
    ]
    appalled = [
        @(w) $"The enemy was {w}, and the world is cleaner for every one of them left on that field."
        @(w) $"{capFirst(w)} came, and far fewer of them went home; the court drinks to it."
        @(w) $"Against {w} there is no such thing as too much honour."
        @(w) $"Every priest in the realm is giving thanks, for it was {w} they faced."
    ]
    neutral = [
        @(w) $"The enemy was {w}, for whatever that is worth."
        @(w) $"It was {w} on the other side, which the court notes and moves on from."
        @(w) $"Against {w}, true, but a hard field is a hard field whoever holds it."
        @(w) $"The court did not ask much about {w}; it asked about our regiments."
    ]
}
// the Adunaim get their own (user: angry at their bullshit)
let FOE_OWN = {
    adunaim = [
        @(w) $"It was {w}, and the Eneidain will want to hear every word of it."
        @(w) $"The bloody Adunaim, beaten on a hard field: the court asks for the story twice."
        @(w) $"{capFirst(w)} drove our friends out of Middle-earth; today they met someone who did not run."
        @(w) $"Of all the people to beat, {w} are the ones the court enjoys most."
    ]
}
let CLOSE = [
    "Their names will carry the battle, and their veterans will not be forgotten."
    "The battle goes into their names, and the Crown will see that it stays there."
    "Their colours carry a new name; their veterans carry a new swagger."
    "Let every recruit who joins them learn where that name came from."
    "The chroniclers have it written down, and so do the regiments, on their flags."
    "Their sergeants will be insufferable for a year, and they have earned it."
]

// place = where it was won (shown name), list = the regiments, enemy = engine faction name ("" if none)
function honoursText(place, list, heroic, enemy, seed) {
    let VO = require("ss63.letters_voice")
    let lead = CO.draw(heroic ? LEAD_HEROIC : LEAD, [seed, "lead"])(place, list)
    local foe = ""
    if (enemy != null && enemy != "" && !CO.silent(enemy) && enemy != CW) {
        let pool = FOE_OWN?[enemy] ?? FOE?[CO.stance(enemy)] ?? FOE?[CO.band(enemy)]
        if (pool != null)
            foe = CO.draw(pool, [seed, "foe"])(VO.people(enemy))
    }
    return {
        title = CO.draw(TITLES, [seed, "title"])(place)
        body = VO.sentences([lead, foe, CO.draw(CLOSE, [seed, "close"])])
    }
}

L.onBattle("honours", function(rec) {
    let h = hardness(rec.cw, rec.kind)
    say($"{rec.place.shown}: odds {rec.cw.odds} cost {rec.cw.cost} success {rec.cw.success} -> {h == null ? "not hard" : h.heroic ? "HEROIC" : "hard"}")
    if (h == null)
        return
    let picks = pick(rec.cw.units, h.heroic ? 3 : 2)
    if (picks.len() == 0)
        return
    let s = {
        turn = rec.turn, year = rec.year, place = rec.place.internal, shown = rec.place.shown,
        suffix = suffixFor(rec.place), enemy = rec.enemies.len() > 0 ? rec.enemies[0] : "",
        odds = rec.cw.odds, cost = rec.cw.cost, heroic = h.heroic
    }
    let keys = picks.map(@(p) p.key)
    U.whenSafe("honours", function() {
        let names = []
        foreach (key in keys) {
            let u = L.findUnit(key)
            if (u == null || award(u, key, clone s) == false)
                continue
            names.append(u.name ?? key)
        }
        if (names.len() == 0)
            return
        let list = ", ".join(names)
        say($"honours of {s.shown}: {list}")
        try {
            let key = $"honours:{rec.key}"
            let txt = honoursText(s.shown, list, h.heroic, s.enemy, CO.seedOf(key, rec.turn))
            require("ss63.letters").send(key, "battle_of_crecy", txt.title, txt.body)
        }
        catch (e) {
            say($"letter failed: {e}")
        }
    })
})

// --- turn start: floors, names, the missing --------------------------------------------------------------------------
function rekeyCompanies(st) {
    // a company whose general died: dead_guard left it behind under its name; find it by that name and re-key it
    foreach (key, e in clone st) {
        if (!L.isBgKey(key) || e.gone != null || L.findUnit(key) != null)
            continue
        let stem = e.stem
        if (stem == null || stem == "" || stem in st)
            continue
        let u = L.findUnit(stem)
        if (u == null)
            continue
        st[stem] <- e
        st.$rawdelete(key)
        say($"{stem}: company re-keyed after its general's death")
    }
}

function turnStart() {
    let st = S().units
    rekeyCompanies(st)
    foreach (key, e in st) {
        if (e.gone != null)
            continue
        let u = L.findUnit(key)
        if (u == null) {
            if (++e.missing >= MISSING_SWEEPS)
                e.gone = { turn = ::game.campaign().turnNumber }
            continue
        }
        e.missing = 0
        if ((u.experience ?? 0) < e.floor)
            u.experience = e.floor
        if (u.general == null) {
            // re-assert the honour name only while the unit still carries its own stem (merges keep the larger name)
            let want = decorate(key, e.stem)
            if (L.stemOf(u.name ?? "") == e.stem && u.name != want)
                u.name = want
        }
    }
}

::events.on("FactionTurnStart", function(e) {
    if (e?.faction?.name != CW)
        return
    U.whenSafe("honours", function() {
        turnStart()
    })
})

// --- letter samples for the dev harness (script/dev/letter_matrix.nut); no save needed ----------------------------------
function letterSamples() {
    let out = []
    let cases = [
        ["Olsztyn", "3. Brygada Olsztyńska spod Olsztyna, 1. Hufiec \"Gdańsk\"", false, "adunaim"],
        ["the Ruins of Constantinople", "1. Pułk Husarski spod Konstantynopola, 2. Hufiec \"Elbląg\", 4. Legio Polonica", true, "yrch"],
        ["Kalisz", "2. Regiment of Foot (Kalisz)", false, "gondor"],
        ["Lwów", "5. Hufiec \"Lwów\", 1. Brygada Kujawska", true, "europa"],
        ["Pinsk", "7. Hufiec \"Pińsk\"", false, "slave"],
        ["Narva", "1. Hufiec \"Narwa\"", true, "nosuchfaction"],
        ["Osgiliath", "3. Legio Polonica", false, "uruks"],
        ["Smolensk", "2. Brygada Litewska", false, ""],
        ["Athabasca", "6. Hufiec \"Płock\", 2. Pułk Dragonów", true, "dominion"]
    ]
    foreach (c in cases)
        foreach (turn in [9, 140, 377]) {
            let t = honoursText(c[0], c[1], c[2], c[3], CO.seedOf($"honours:{turn}:{c[0]}", turn))
            out.append({ family = c[2] ? "heroic" : "hard", title = t.title, body = t.body })
        }
    return out
}

return { decorate, count, entry, all, onRetyped, hardness, pick, award, turnStart, honoursText, letterSamples }
