// Outposts: the pure rules (2026-12-18, docs/superpowers/specs/2026-12-18-outposts-design.md). No game access here.
//   KINDS                      the seven kinds in menu order; `marker` is the building that makes the place what it is
//                              (_session_tools/outposts/rules.py), `first` the first house of its line, raised with it
//   payBack(units, klass, cap) what a place gives back for the dearest `cap` units of its class: [{ klass, upkeep }]
//   refilled(men, full, pct)   the men of a unit after one turn's refill
//   workTurns(points)          how long an army of that many points (scars.armyPoints) builds; 0 = too weak (2026-12-24)
//   LIMIT                      kind -> "province" or "region": only one of ours there (user 2026-12-24); the rest are not limited
//   villageRent / innGold / manorGold   what these three earn (2026-12-24, outpost_turn.nut)
//   lordLevel(turns) lordBonus(gold, level) lordRefill(level)   the general in residence (outpost_lords.nut)
//   villageIncome(farm, mine, ores) the gold of a village's farms and mines: the engine's own rates (80 a farm level; ore
//                              value x 31.25 at the first mine, x 50 at the second; probe 2026-12-18)

let KINDS = [
    { id = "fortress", label = "Fortress", upkeep = "70-270", marker = null, first = null,
      effect = "One per province. Recruits and builds smiths, towers and walls. The only place behind walls." }
    { id = "village", label = "Village", upkeep = "none", marker = "outpost_village_site", first = null,
      effect = "Pays rent, less for each further one in the province. Farms, mines, logging. Pays back the upkeep of 5 militia units, raises a few." }
    { id = "foundry", label = "Foundry", upkeep = "none", marker = "outpost_foundry_site", first = null,
      effect = "One per region. The only place that makes siege engines and cannon." }
    { id = "inn", label = "Inn", upkeep = "none", marker = "outpost_inn_site", first = "i_brothel",
      effect = "The best one of a province earns a share of the town's trade. Pays back the upkeep of 10 professional units, refills troops, raises a few." }
    { id = "manor", label = "Noble manor", upkeep = "none", marker = "outpost_manor_site", first = "m_hamlet",
      effect = "The best one of a province collects rent from every village. Pays back the upkeep of 10 noble units, refills troops, raises a few." }
    { id = "monastery", label = "Monastery", upkeep = "none", marker = "outpost_monastery_site", first = null,
      effect = "One per region. Temples. The knightly orders are retrained here." }
    { id = "muster", label = "Mustering grounds", upkeep = "none", marker = "outpost_muster_site", first = null,
      effect = "One per region. Trains whole armies of the province's school from all our cities' pools. Legions retrain and gather here." }
]
const PRICE = 2500
const PRICE_CAPITAL_FORTRESS = 5000
const NAME_MAX = 40
const PEOPLE = 1200      // an open outpost's population: a unit leaves only where 500 stay behind (probe 2026-12-18)

// building level -> the share of men a place refills each turn, in percent
let REFILL = { i_brothel = 2, i_inn = 2, i_tavern = 5, i_coaching_house = 5, i_pleasure_palace = 10, m_hamlet = 2, m_manor = 5, m_palace_complex = 10 }
// kind -> { klass (outpost_data), cap } of the upkeep it gives back
let PAYS = { village = { klass = "village", cap = 5 }, inn = { klass = "inn", cap = 10 }, manor = { klass = "manor", cap = 10 } }

let LIMIT = { fortress = "province", foundry = "region", monastery = "region", muster = "region" }

// income (user 2026-12-24). Trade of our towns at turn 269: 0 to 4,400, about 1,000 in the middle.
const VILLAGE_RENT = 200
let VILLAGE_SHARE = [100, 75, 50, 25]      // percent of the rent: the oldest village of a province, the second, the third, every other
let INN_SHARE = { i_brothel = 20, i_inn = 25, i_tavern = 30, i_coaching_house = 40, i_pleasure_palace = 50 }    // percent of the main town's trade
let MANOR_RENT = { m_hamlet = 100, m_manor = 200, m_palace_complex = 300 }      // from each village of the province
const LOGGING = 100      // what the engine pays for a logging camp (rules.py LOGGING_PAY): taken back while the enemy is in the province

// the general in residence: turns there -> level of his trait
let LORD_TURNS = [3, 8, 15]
let LORD_PCT = [0, 25, 50, 75]     // more income from his village, inn or manor
let LORD_REFILL = [0, 2, 4, 6]     // percent of men a fortress's garrison regains a turn

// the works: 10 points build in 5 turns, every 5 more save a turn, 30 and up take one
const WORK_POINTS = 10
function workTurns(points) {
    if (points < WORK_POINTS)
        return 0
    let t = 5 - (points - WORK_POINTS) / 5
    return t < 1 ? 1 : t
}

function villageRent(rank) {
    return VILLAGE_RENT * VILLAGE_SHARE[rank < VILLAGE_SHARE.len() ? rank : VILLAGE_SHARE.len() - 1] / 100
}

function innGold(house, trade) {
    return trade > 0 ? trade * (INN_SHARE?[house] ?? 0) / 100 : 0
}

function manorGold(house, villages) {
    return villages * (MANOR_RENT?[house] ?? 0)
}

function lordLevel(turns) {
    local l = 0
    foreach (t in LORD_TURNS)
        if (turns >= t)
            l++
    return l
}

function lordBonus(gold, level) {
    return gold > 0 ? gold * LORD_PCT[level] / 100 : 0
}

function lordRefill(level) {
    return LORD_REFILL[level]
}

function kindOf(id) {
    return KINDS.findvalue(@(k) k.id == id)
}

function cost(id, isCapital) {
    return id == "fortress" && isCapital ? PRICE_CAPITAL_FORTRESS : PRICE
}

// what the player typed, fit for a map label: no control characters or braces, trimmed, at most NAME_MAX letters (UTF-8)
function cleanName(text) {
    local out = ""
    local letters = 0
    foreach (c in (text ?? "")) {
        if (c >= 0 && c < 32 || c == 127 || c == '{' || c == '}')
            continue
        if ((c & 0xC0) != 0x80 && ++letters > NAME_MAX)
            break
        out += c.tochar()
    }
    return out.strip()
}

function payBack(units, klass, cap) {
    let due = units.filter(@(u) u.klass == klass && u.upkeep > 0)
    due.sort(@(a, b) b.upkeep <=> a.upkeep)
    local gold = 0
    let n = due.len() < cap ? due.len() : cap
    for (local i = 0; i < n; ++i)
        gold += due[i].upkeep
    return { gold, n }
}

function refilled(men, full, pct) {
    if (men >= full || pct <= 0)
        return men
    local add = full * pct / 100
    if (add < 1)
        add = 1
    return men + add > full ? full : men + add
}

function villageIncome(farm, mine, ores) {
    local v = 0
    foreach (o in ores)
        v += o
    return farm * 80 + (mine <= 0 ? 0 : mine == 1 ? v * 125 / 4 : v * 50)
}

return { WORK_POINTS, workTurns, LIMIT, INN_SHARE, MANOR_RENT, LOGGING, villageRent, innGold, manorGold, lordLevel, lordBonus, lordRefill, KINDS, PAYS, REFILL, NAME_MAX, PEOPLE, kindOf, cost, cleanName, payBack, refilled, villageIncome }
