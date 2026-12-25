// Attrition in the dark lands (CORE module, 2026-11-19; FEATURES_realm.md section 3; replaces the dropped winter idea).
//
// An army of the living that ENDS its faction's turn in the field on a province held by the undead, the Hell Host or
// the forest hordes loses men: RATE[holder] of each unit's current men (at least 1 man while above the floor).
// Floors: a unit never drops below FLOOR of its full strength from this, a general's bodyguard never below GENERAL_FLOOR.
// Shelter: inside a settlement or fort, a fleet or aboard one. Exempt: the evil factions themselves, the rebels (the
// static ambush stacks) and hordes (revival raises factions as hordes for a turn). Only the local player bleeds
// (AI_ATTRITION = false since 2026-11-19).
// Once per faction per turn (the `done` key), so a reload or a second FactionTurnEnd never applies it twice.
// The player gets a toll letter the turn after losses and a once-only primer the first time an army stands in dark land.
//
// State (saved): ::persistent.darkAttrition = { done = {"turn:faction" -> true}, toll = { turn, total, report } }

let U = require("ss63.util")
let C = require("ss63.court")
let K = require("ss63.evil_kin")

const CW = "commonwealth"
const FLOOR = 0.25
const GENERAL_FLOOR = 0.5
const AI_ATTRITION = false     // player only (user, 2026-11-19); true = AI factions bleed too
const DRY = false               // true: log only
let RATE = { undead = 0.05, hell = 0.08, forest = 0.02 }
let EXEMPT = K.darkSet()   // every herd, dead domain and Hell (horde split 2026-12-11), and the rebels
EXEMPT.slave <- true
let LAND = { undead = "the dead lands", hell = "the burning land", forest = "the beast lands" }

function say(msg) {
    error($"ss63.dark_attrition: {msg}\n")
}

function P() {
    return U.saved("darkAttrition", { done = {}, toll = {} })
}

// --- letter text (court voice, 2026-11-25) ----------------------------------------------------------------------------
function capFirst(s) {
    return s.len() == 0 ? s : s.slice(0, 1).toupper() + s.slice(1)
}

let TOLL_T = [
    "Losses in the Dark Lands"
    "The Dark Lands Take Their Due"
    "Men Lost in the Open"
    "A Toll in Bad Country"
    "The Bill from the Dark Lands"
]
let TOLL_LEAD = [
    "The lands of the enemy took their toll on our armies camped in the open."
    "Bad ground cost us men this year, as the court said it would."
    "The court regrets to report what the dark lands took from our armies in the field."
    "Camping on the enemy's ground has its price, and the army paid it."
    "Cursed country and cursed nights: the dark lands bled our armies camped in the open."
]
// how a letter names the land, by its dark holder
let TOLL_LAND = {
    undead = ["the dead lands", "the lands of the dead", "the country of the dead", "the grave lands"]
    hell = ["the burning land", "the scorched country of the Hell Host", "the ash lands", "the Hell Host's burning ground"]
    forest = ["the beast lands", "the lands of the beasts", "the herd country", "the beasts' country"]
}
let TOLL_LINE = [
    @(who, n, land) $"{who} lost {n} men in {land}"
    @(who, n, land) $"{who} buried {n} men in {land}"
    @(who, n, land) $"{who} left {n} men behind in {land}"
    @(who, n, land) $"{who} lost {n} men to {land}"
]
let TOLL_ADVICE = [
    "Taking a settlement there, or raising a fort, keeps the men under a roof."
    "A town taken or a fort raised there would keep them under a roof."
    "The court reminds the generals that a settlement or a fort keeps the men under a roof."
    "Men inside walls do not bleed like this, so take a settlement there or raise a fort."
    "Under a roof, in a town or a fort, the dark lands take nothing."
]

// report = [{ who, n, holder }]: the armies that lost men last turn
function tollLetter(report, seed) {
    let lines = []
    foreach (i, r in report) {
        let land = C.draw(TOLL_LAND?[r.holder] ?? LAND?[r.holder] ?? "the dark lands", [seed, "land", i])
        lines.append(C.draw(TOLL_LINE, [seed, "line", i])(r.who, r.n, land))
    }
    return {
        title = C.draw(TOLL_T, [seed, "title"])
        body = " ".join([C.draw(TOLL_LEAD, [seed, "lead"]), capFirst("; ".join(lines)) + ".", C.draw(TOLL_ADVICE, [seed, "advice"])])
    }
}

let PRIMER_T = [
    "The Dark Lands Take Their Toll"
    "Bad Ground"
    "A Warning for the Generals"
    "Camping in Cursed Country"
    "The Price of the Open Field"
]
let PRIMER_LEAD = [
    "Our armies stand on land held by the enemies of all living things."
    "Our armies have set foot in the dark lands, where nothing living is welcome."
    "The army has crossed into country that the dead, the beasts or the Hell Host call their own."
    "Our banners now stand on ground held by the enemies of everything that breathes."
]
// f, u, h = the yearly toll in percent in forest, undead and hell land
let PRIMER_RATES = [
    @(f, u, h) $"Every year spent camped in the open there costs men: {f}% in the beast lands, {u}% in the dead lands, {h}% in the burning land."
    @(f, u, h) $"Each year in the open there costs every unit a share of its men: {f}% where the beasts hold the land, {u}% where the dead do, {h}% where the Hell Host does."
    @(f, u, h) $"The ground bleeds an army camped in the open: {f}% of its men a year in the beasts' woods, {u}% in the dead lands, {h}% in the burning land."
    @(f, u, h) $"An army that ends its year in the open there loses men, {f}% in the beast lands, {u}% in the dead lands and {h}% in the burning land."
]
let PRIMER_SHELTER = [
    "A settlement or a fort shelters them."
    "Inside a settlement or a fort they lose nothing."
    "A town or a fort keeps them safe from it."
    "The court advises walls: a settlement or a fort shelters the men."
]

function pct(r) {
    return (r * 100 + 0.5).tointeger()
}

function primerLetter(seed) {
    return {
        title = C.draw(PRIMER_T, [seed, "title"])
        body = " ".join([C.draw(PRIMER_LEAD, [seed, "lead"]), C.draw(PRIMER_RATES, [seed, "rates"])(pct(RATE.forest), pct(RATE.undead), pct(RATE.hell)),
            C.draw(PRIMER_SHELTER, [seed, "shelter"])])
    }
}

// the holder of the land under a tile, when it is one of the dark factions, else null
function darkAt(x, y) {
    let t = ::stratMap.tile(x, y)
    if (t == null || !t.isLand)
        return null
    let h = ::stratMap.region(t.regionId)?.faction?.name
    if (h == null || !K.isDark(h))
        return null
    let k = K.template(h)   // a herd's land bleeds like the forest's, a dead domain's like the undead's
    return k in RATE ? k : null
}

function busy(a) {
    return a.inBattle || a.battleFinished || (a.battleOutcome ?? 0) != 0
}

function sheltered(a) {
    return a.isNavy || a.transportingNavy != null || a.tileX == null || a.inSettlement() != null || a.inFort() != null
}

function cutFor(u, rate) {
    let full = u.soldiersMax ?? u.soldiers
    let keep = ((u.general != null ? GENERAL_FLOOR : FLOOR) * full).tointeger()
    let cur = u.soldiers
    if (cur <= keep)
        return 0
    local cut = (cur * rate + 0.5).tointeger()
    if (cut < 1)
        cut = 1
    return cur - cut < keep ? cur - keep : cut
}

// men this army would lose at turn end, or 0 (the UI calls it too)
function projected(a) {
    if (a == null || !a.valid || sheltered(a))
        return { men = 0, holder = null, rate = 0.0 }
    let h = darkAt(a.tileX, a.tileY)
    if (h == null)
        return { men = 0, holder = null, rate = 0.0 }
    let rate = RATE[h]
    local n = 0
    for (local i = 0; i < a.unitCount; ++i) {
        let u = a.unit(i)
        if (u != null && !u.isDead)
            n += cutFor(u, rate)
    }
    return { men = n, holder = h, rate }
}

function bleed(a, rate) {
    local lost = 0
    for (local i = 0; i < a.unitCount; ++i) {
        let u = a.unit(i)
        if (u == null || u.isDead)
            continue
        let cut = cutFor(u, rate)
        if (cut > 0 && !DRY)
            u.soldiers = u.soldiers - cut
        lost += cut
    }
    return lost
}

function pass(f) {
    let st = P()
    let now = ::game.campaign().turnNumber
    let key = $"{now}:{f.name}"
    if (key in st.done)
        return
    st.done[key] <- true
    local total = 0
    let report = []
    for (local i = 0; i < f.armyCount; ++i) {
        let a = f.army(i)
        if (a == null || !a.valid || busy(a) || sheltered(a))
            continue
        let h = darkAt(a.tileX, a.tileY)
        if (h == null)
            continue
        let n = bleed(a, RATE[h])
        total += n
        if (n > 0)
            report.append({ who = a.leader?.record?.displayName ?? "an army", x = a.tileX, y = a.tileY, n, holder = h })
    }
    if (f.id == ::game.localFactionId())
        st.toll = { turn = now, total, report }
    if (total > 0)
        say($"{f.name} lost {total} men in the dark lands{DRY ? " (dry run)" : ""}")
}

function affected(f) {
    if (f == null || (f.name in EXEMPT) || f.isHorde)
        return false
    return f.id == ::game.localFactionId() || AI_ATTRITION
}

::events.on("FactionTurnEnd", function(e) {
    let f = e?.faction
    if (!U.mapUp() || !affected(f))
        return
    try {
        pass(f)
    }
    catch (err) {
        say($"{f?.name} failed: {err}")
    }
})

function exposedArmies(f) {
    let out = []
    for (local i = 0; i < f.armyCount; ++i) {
        let a = f.army(i)
        let p = projected(a)
        if (p.men > 0)
            out.append({ army = a, men = p.men, holder = p.holder })
    }
    return out
}

::events.on("FactionTurnStart", function(e) {
    let f = e?.faction
    if (f == null || f.id != ::game.localFactionId())
        return
    try {
        let st = P()
        // drop the done keys of older turns
        let now = ::game.campaign().turnNumber
        foreach (k, _v in clone st.done) {
            let t = k.slice(0, k.indexof(":")).tointeger()
            if (t < now - 1)
                st.done.$rawdelete(k)
        }
        let letters = require("ss63.letters")
        let toll = st.toll
        if ((toll?.total ?? 0) > 0 && toll.turn == now - 1) {
            let lt = tollLetter(toll.report, C.seedOf($"dark:toll:{now}", now))
            letters.send($"dark:toll:{now}", "faction_troubled", lt.title, lt.body)
            st.toll = {}
        }
        if (!letters.fired("dark:primer") && exposedArmies(f).len() > 0) {
            let lt = primerLetter(C.seedOf("dark:primer", now))
            letters.send("dark:primer", "faction_troubled", lt.title, lt.body, { once = true })
        }
    }
    catch (err) {
        say($"turn start failed: {err}")
    }
})

// the letter test harness (script/dev/letter_matrix.nut): both letters with hand-made reports, no save needed
function letterSamples() {
    let out = []
    let reports = [
        [{ who = "Jan Zamoyski", n = 37, holder = "undead" }],
        [{ who = "Stefan Czarniecki", n = 112, holder = "hell" }, { who = "an army", n = 9, holder = "forest" }],
        [{ who = "an army", n = 4, holder = "forest" }, { who = "Hetman of the Ruins of Constantinople", n = 58, holder = "undead" }, { who = "Piotr", n = 21, holder = "hell" }],
        [{ who = "Mikolaj Radziwill", n = 15, holder = "nosuchholder" }]
    ]
    foreach (i, rep in reports) {
        out.append(tollLetter(rep, C.seedOf($"dark:toll:{80 + i * 7}", 80 + i * 7)).__merge({ family = "toll" }))
        out.append(primerLetter(C.seedOf("dark:primer", 12 + i * 23)).__merge({ family = "primer" }))
    }
    return out
}

return { projected, darkAt, RATE, LAND, exposedArmies, tollLetter, primerLetter, letterSamples }
