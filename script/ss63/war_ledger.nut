// The dead of the wars still being fought (CORE module, 2026-12-24): the Chronicle's Wars page.
//
// Every finished battle, the AI's own included, adds each side's losses (battle.sideStrength: deployed - remaining, after
// the healing) to its wars. A faction's losses are shared evenly between the factions it was at war with across the field;
// on a side of several factions each one's part is taken from its armies' own records (BattleArmy), evenly if those are
// empty. Rebels are nobody's war. A war that ends is dropped, so a new war between the same two starts at nought.
//
// State (saved): ::persistent.warLedger = { since = year the counting began, wars = { "<a>|<b>" -> [a's dead, b's dead] } }
//                (a < b by internal name)
//   view()   { since, me, ours = [ row ], others = [ row ] }, row = { a, b, da, db }; ours: a is the player's faction, every
//            war listed; others: only wars with dead. Bloodiest first.

let U = require("ss63.util")

const REBELS = "slave"

function say(msg) {
    error($"ss63.war_ledger: {msg}\n")
}

function S() {
    return U.saved("warLedger", { since = (::game.campaign()?.year ?? 0).tointeger(), wars = {} })
}

function atWar(a, b) {
    try { return ::game.campaign().checkStance(::Enum.DiplomaticRelation.war, a, b) == true } catch (_e) { return false }
}

function add(a, b, n) {
    let first = a < b
    let key = first ? $"{a}|{b}" : $"{b}|{a}"
    let wars = S().wars
    if (!(key in wars))
        wars[key] <- [0, 0]
    wars[key][first ? 0 : 1] += n
}

// n into `parts` whole parts that add up to n
function split(n, parts) {
    let out = []
    for (local i = 0; i < parts; ++i)
        out.append(n * (i + 1) / parts - n * i / parts)
    return out
}

function factionsOf(side) {
    let out = []
    for (local k = 0; k < side.factionCount; ++k) {
        let f = side.faction(k)
        if (f != null && out.findindex(@(o) o.name == f.name) == null)
            out.append(f)
    }
    return out
}

// faction name -> its part of the side's `dead`
function lossesOf(side, factions, dead) {
    let out = {}
    if (factions.len() == 1) {
        out[factions[0].name] <- dead
        return out
    }
    let lost = {}
    foreach (f in factions)
        lost[f.name] <- 0
    local sum = 0
    for (local a = 0; a < side.armyCount; ++a) {
        let name = side.armySlot(a)?.army?.faction?.name
        let st = side.armyStats(a)
        if (st == null || !(name in lost))
            continue
        for (local k = 0; k < st.unitCount; ++k) {
            let n = st.unitStats(k)?.soldiersLost ?? 0
            lost[name] += n
            sum += n
        }
    }
    local left = dead
    foreach (i, f in factions) {
        let n = i == factions.len() - 1 ? left : sum > 0 ? (dead.tofloat() * lost[f.name] / sum).tointeger() : dead / factions.len()
        out[f.name] <- n
        left -= n
    }
    return out
}

function record(b) {
    let sides = []
    for (local i = 0; i < b.sideCount; ++i)
        sides.append(factionsOf(b.side(i)))
    foreach (i, mine in sides) {
        let z = ::battle.sideStrength(i)
        let dead = (z?.deployed ?? 0) - (z?.remaining ?? 0)
        if (dead <= 0 || mine.len() == 0)
            continue
        let part = lossesOf(b.side(i), mine, dead)
        foreach (f in mine) {
            let me = f
            if (me.name == REBELS || part[me.name] <= 0)
                continue
            let foes = []
            foreach (j, theirs in sides)
                if (j != i)
                    foes.extend(theirs.filter(@(o) o.name != REBELS && o.name != me.name && atWar(me, o)))
            foreach (k, n in split(part[me.name], foes.len()))
                add(me.name, foes[k].name, n)
        }
    }
}

function pairOf(key) {
    let at = key.indexof("|")
    return [key.slice(0, at), key.slice(at + 1)]
}

// the pair's factions while both live and fight each other, else null
function fighting(key) {
    let p = pairOf(key).map(@(n) U.factionNamed(n))
    return p[0] != null && p[1] != null && p[0].status == 0 && p[1].status == 0 && atWar(p[0], p[1]) ? p : null
}

function prune() {
    let wars = S().wars
    let over = []
    foreach (key, _d in wars)
        if (fighting(key) == null)
            over.append(key)
    foreach (key in over)
        wars.$rawdelete(key)
    return over.len()
}

function view() {
    let st = S()
    let c = ::game.campaign()
    let me = ::game.localFaction()
    let ours = []
    let others = []
    if (c == null || me == null)
        return { since = st.since, me = "", ours, others }
    for (local i = 0; i < ::game.factionCount(); ++i) {
        let f = ::game.faction(i)
        if (f == null || f.name == REBELS || f.name == me.name || !U.arrived(f) || !atWar(me, f))
            continue
        let first = me.name < f.name
        let d = st.wars?[first ? $"{me.name}|{f.name}" : $"{f.name}|{me.name}"] ?? [0, 0]
        ours.append({ a = me.name, b = f.name, da = d[first ? 0 : 1], db = d[first ? 1 : 0] })
    }
    foreach (key, d in st.wars) {
        let p = pairOf(key)
        if (p[0] == me.name || p[1] == me.name || d[0] + d[1] == 0 || fighting(key) == null)
            continue
        others.append({ a = p[0], b = p[1], da = d[0], db = d[1] })
    }
    let bloodiest = @(x, y) (y.da + y.db) <=> (x.da + x.db) || x.a <=> y.a || x.b <=> y.b
    ours.sort(bloodiest)
    others.sort(bloodiest)
    return { since = st.since, me = me.name, ours, others }
}

U.onMapReady("war_ledger", function() { S() })     // the counting starts now, not at the first battle
U.onBattleEnd("war_ledger", record)

::events.on("FactionTurnStart", function(e) {
    if (e?.faction?.name == null || e.faction.name != ::game.localFaction()?.name)
        return
    try { prune() } catch (err) { say($"prune failed: {err}") }
})

return { state = S, view, record, prune, split, lossesOf }
