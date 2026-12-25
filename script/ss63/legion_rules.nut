// The King's Legion: pure rules (docs/features/2026-12-02-kings-legions-design.md; plan
// docs/superpowers/plans/2026-12-03-kings-legion.md). No game access: every function takes plain values.
// legions.nut (the game side) and legion_window.nut (the windows) build on it.
//
//   template(rank)            { units, stacks, Militia, Professional, Elite } for a realm rank 0-37
//   sejmTemplate(rank, size)  the Sejm's Legion: size full stacks, the tiers in the same shares as template(rank)
//   title(x) / whose(x)       "The Sejm's Legion" | "The Legion of <King>", and the same inside a sentence (x = pending, legion or settling)
//   unitType(line, tier, role) the EDU type name "<Line> <Tier> Legion <Role>" (line = the school trait, e.g. "Polonus")
//   isLegionType(name)        true for the 108 legion types only
//   roman(n), maniple(king, legatus, n)   "Legio <King> Maniple IV" / "Legio <King> Maniple <Legatus> II"
//   lookOf(escReached)        the era's armour look 1-3 from the count of escalation events reached
//   battle(st, result)        chevron banking after a battle (result 2 win, 0 defeat, else nothing)
//   shares(men, pcts)         whole men per city, summing exactly to men
//   verdict(rec)              "disgraced" | "average" | "great"
//   pendingExpired(own, n)    the muster's deadline: the crowning turn only (a crowning in the AI phase gets the next turn)

let LINES = ["Polonus", "Romanus", "Britonus", "Burgensis"]
let TIERS = ["Militia", "Professional", "Elite"]
let ROLES = ["Spearmen", "Halberdiers", "Archers", "Crossbowmen", "Infantry", "Handgunners", "Mounted Skirmishers", "Light Cavalry",
    "Heavy Cavalry"]
// the three armour looks of each tier (the user's upgrade path, docs/features/2026-12-02-legion-lines.md)
let LOOKS = { Militia = ["Watch", "Auxilia", "Triarii"], Professional = ["Hastati", "Principes", "Early Legion"],
    Elite = ["Legion", "Praetorians", "Urban Cohort"] }

const STACK = 19        // legion units per stack, besides the commander
const MAX_CHEV = 9
const MAX_BANK = 3
const MUNDI = 37
const GREAT_NET = 8     // net wins for a "great" verdict (plan decision 3)

// ranks 0-6: the user's table (2026-12-02); [units, stacks, militia, professional, elite]
let BASE = [[4, 1, 3, 1, 0], [7, 1, 4, 3, 0], [11, 1, 4, 6, 1], [16, 1, 4, 9, 3], [22, 2, 4, 12, 6], [29, 2, 3, 16, 10], [38, 2, 2, 20, 16]]

function roundPos(x) {
    return (x + 0.5).tointeger()
}

// above the Nadkrol (plan decision 1): 38 + 57 n / 31 units, militia gone from rank 8, the elite share climbing to 100%
function template(rank) {
    local r = rank < 0 ? 0 : (rank > MUNDI ? MUNDI : rank)
    if (r < BASE.len()) {
        let b = BASE[r]
        return { units = b[0], stacks = b[1], Militia = b[2], Professional = b[3], Elite = b[4] }
    }
    let n = r - 6
    let units = roundPos(38 + 57.0 * n / 31)
    let militia = r == 7 ? 1 : 0
    local elite = roundPos(units * (16.0 / 38 + 22.0 / 38 * n / 31))
    if (elite > units - militia)
        elite = units - militia
    let stacks = (units + STACK - 1) / STACK
    return { units, stacks, Militia = militia, Professional = units - militia - elite, Elite = elite }
}

// the Sejm Muster (user 2026-12-18): size 1-3 stacks of 19, the tiers in the King's Legion shares of the rank
function sejmTemplate(rank, size) {
    let k = template(rank)
    let stacks = size < 1 ? 1 : (size > 3 ? 3 : size)
    let units = STACK * stacks
    let elite = roundPos(units * k.Elite / k.units.tofloat())
    let militia = roundPos(units * k.Militia / k.units.tofloat())
    return { units, stacks, Militia = militia, Professional = units - militia - elite, Elite = elite }
}

function whose(x) {
    return x?.sejm ? "the Sejm's legion" : $"the legion of {x.kingName}"
}

function title(x) {
    return x?.sejm ? "The Sejm's Legion" : $"The Legion of {x.kingName}"
}

function unitType(line, tier, role) {
    return $"{line} {tier} Legion {role}"
}

function isLegionType(name) {
    if (typeof name != "string")
        return false
    foreach (line in LINES)
        foreach (tier in TIERS) {
            let pre = $"{line} {tier} Legion "
            if (name.len() > pre.len() && name.slice(0, pre.len()) == pre)
                return ROLES.indexof(name.slice(pre.len())) != null
        }
    return false
}

let NUMERALS = [[90, "XC"], [50, "L"], [40, "XL"], [10, "X"], [9, "IX"], [5, "V"], [4, "IV"], [1, "I"]]
function roman(n) {
    local out = ""
    local v = n
    foreach (p in NUMERALS)
        while (v >= p[0]) {
            out += p[1]
            v -= p[0]
        }
    return out
}

function maniple(king, legatus, n) {
    return legatus == null || legatus == "" ? $"Legio {king} Maniple {roman(n)}" : $"Legio {king} Maniple {legatus} {roman(n)}"
}

// plan decision 2: 0-3 escalation events -> look 1, 4-7 -> look 2, 8 or more -> look 3
function lookOf(escReached) {
    return escReached >= 8 ? 3 : (escReached >= 4 ? 2 : 1)
}

// A win repays a banked loss first, then adds a chevron, then banks (up to 3 at 9). A defeat spends a banked win first,
// then takes a chevron, then banks a loss; the 4th banked loss disbands the legion.
function battle(st, result) {
    local chev = st?.chev ?? 0
    local bankW = st?.bankW ?? 0
    local bankL = st?.bankL ?? 0
    if (result == 2) {
        if (bankL > 0)
            bankL--
        else if (chev < MAX_CHEV)
            chev++
        else if (bankW < MAX_BANK)
            bankW++
    }
    else if (result == 0) {
        if (bankW > 0)
            bankW--
        else if (chev > 0)
            chev--
        else
            bankL++
    }
    return { chev, bankW, bankL, disband = bankL > MAX_BANK }
}

// whole men per city: each share rounded down, the remainder to the biggest share
function shares(men, pcts) {
    let out = []
    local sum = 0
    local top = 0
    foreach (i, p in pcts) {
        let v = men * p / 100
        out.append(v)
        sum += v
        if (p > pcts[top])
            top = i
    }
    if (out.len() > 0)
        out[top] += men - sum
    return out
}

// review finding 5: the first surname from pool (starting at h) that is non-empty and not taken; null when none is left
function pickSurname(pool, h, taken) {
    let n = pool.len()
    for (local k = 0; k < n; ++k) {
        let s = pool[(h + k) % n]
        if (s != null && s != "" && !(s in taken))
            return s
    }
    return null
}

function verdict(rec) {
    if (rec?.disbanded)
        return "disgraced"
    return (rec?.wins ?? 0) - (rec?.losses ?? 0) >= GREAT_NET ? "great" : "average"
}

function pendingExpired(ownTurn, starts) {
    return ownTurn ? starts >= 1 : starts >= 2
}

return { LINES, TIERS, ROLES, LOOKS, STACK, template, sejmTemplate, title, whose, unitType, isLegionType, roman, maniple, lookOf, battle, shares, verdict, pendingExpired,
    pickSurname }
