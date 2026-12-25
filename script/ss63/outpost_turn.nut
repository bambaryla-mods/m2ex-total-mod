// What the outposts give back at the start of every Commonwealth turn (CORE module, 2026-12-18;
// docs/superpowers/specs/2026-12-18-outposts-design.md):
//   - a village, inn or noble manor pays back the upkeep of the dearest units of its class standing in it: 5 militia, 10
//     professional, 10 noble (outpost_data.nut, from the unit viewer's tags), never a general's own unit. The engine has charged
//     it a moment before, by the men left.
//   - a village pays rent, an inn takes a share of the main town's trade, a manor collects from the province's villages
//     (2026-12-24, incomes()). The general who lives there adds to it (outpost_lords.nut). Nothing of this comes in while an
//     enemy or rebel army stands in the province, and the logging camp's 100, which the engine pays, is taken back.
//   - a fortress refills its garrison when a castellan lives there
//   - an inn or manor refills the units inside by 2 / 5 / 10% of full strength, by the level of its house; never under siege,
//     and never a legion's or an order's unit (those are retrained: outpost_retrain.nut)
//   - the gold of farms and mines: a village's, and the few mines standing in other outposts. The engine's multiplier for secondary settlements stays 0 (castles.zeroIncome):
//     turned on, it gives every castle and outpost some 350 a turn (probe 2026-12-18).
//   - every open outpost is held at R.PEOPLE: fewer, and no unit can leave; many, and it riots.
//
// Saved: ::persistent.outposts.paidTurn, the turn already paid for, and .last = { gold, men, earned, raided, sites = { settlement name ->
// gold } } for the Works tab and the Settlements window.

let { max } = require("math")
let U = require("ss63.util")
let R = require("ss63.outpost_rules")
let O = require("ss63.outposts")
let K = require("ss63.outpost_data")
let RL = require("ss63.legion_rules")
let LD = require("ss63.outpost_lords")

const CW = "commonwealth"

let orderUnits = {}
foreach (o in require("ss63.orders_data").ORDERS)
    foreach (u in o.units)
        orderUnits[u] <- true

function levelOf(s, chain) {
    return s.buildingOfChain(chain)?.level ?? -1
}

function refillPct(s) {
    foreach (chain in ["inn_house", "manor_house"]) {
        let b = s.buildingOfChain(chain)
        if (b != null)
            return R.REFILL?[b.levelName] ?? 0
    }
    return 0
}

function unitsIn(s) {
    let out = []
    let a = s.army
    for (local i = 0; i < (a?.unitCount ?? 0); ++i) {
        let u = a.unit(i)
        if (u != null && !u.isDead)
            out.append(u)
    }
    return out
}

// isGeneralUnit reads false for some bodyguards; general is set then
function ofGeneral(u) {
    return (u.isGeneralUnit ?? false) || u.general != null
}

// the engine charges a unit by the men it has left (measured 2026-12-19)
function charged(u) {
    return (u.type?.upkeep ?? 0) * u.soldiers / max(1, u.soldiersMax)
}

// the values of what can be mined around a main town (hasMine: the type can have a mine)
function oresOf(main) {
    let ores = []
    for (local i = 0; i < (main?.resourceCount ?? 0); ++i) {
        let r = main.resource(i)
        if (r?.hasMine ?? false)
            ores.append(r.value)
    }
    return ores
}

function villageGold(s) {
    return R.villageIncome(levelOf(s, "village_farms") + 1, levelOf(s, "village_mines") + 1, oresOf(::stratMap.region(s.regionId)?.settlement))
}

// village mines ask for the hidden resource village_ore (outposts/edb.py): regions with something to mine have it
const ORE = "village_ore"
function markOre() {
    for (local i = 0; i < ::stratMap.regionCount(); ++i) {
        let reg = ::stratMap.region(i)
        if (reg == null || reg.isSea)
            continue
        let want = oresOf(reg.settlement).len() > 0
        if (reg.hasHiddenResource(ORE) != want)
            reg.setHiddenResource(ORE, want)
    }
}

// region ids where a land army of the rebels or of somebody at war with us stands
function raidedRegions() {
    let out = {}
    let atWar = require("ss63.castles").atWar
    for (local i = 0; i < ::game.factionCount(); ++i) {
        let f = ::game.faction(i)
        if (f == null || f.name == CW || f.armyCount == 0 || !atWar(f.name))
            continue
        for (local a = 0; a < f.armyCount; ++a) {
            let x = f.army(a)
            if (x == null || (x.isNavy ?? false))
                continue
            let t = ::stratMap.tile(x.tileX, x.tileY)
            if (t != null)
                out[t.regionId] <- true
        }
    }
    return out
}

// the best house of its line first, then the oldest
function bestFirst(rates) {
    return @(a, b) (rates?[b.house] ?? 0) <=> (rates?[a.house] ?? 0) || a.founded <=> b.founded || a.s.name <=> b.s.name
}

// what our villages, inns and manors earn this turn: { "<settlement name>" -> gold }
function incomes(raided) {
    let provs = {}       // region id -> { village, inn, manor = [{ s, house, founded }] }
    foreach (kind, chain in { village = null, inn = "inn_house", manor = "manor_house" })
        foreach (s in O.held(kind)) {
            if (!(s.regionId in provs))
                provs[s.regionId] <- { village = [], inn = [], manor = [] }
            provs[s.regionId][kind].append({ s, house = chain == null ? null : s.buildingOfChain(chain)?.levelName, founded = O.siteOf(s)?.founded ?? 0 })
        }
    let out = {}
    foreach (rid, p in provs) {
        if (rid in raided) {
            foreach (v in p.village)
                if (v.s.hasBuildingLevel("v_logging", false))
                    out[v.s.name] <- -R.LOGGING
            continue
        }
        p.village.sort(bestFirst({}))
        p.inn.sort(bestFirst(R.INN_SHARE))
        p.manor.sort(bestFirst(R.MANOR_RENT))
        foreach (i, v in p.village)
            out[v.s.name] <- R.villageRent(i) + villageGold(v.s)
        let main = ::stratMap.region(rid)?.settlement
        if (p.inn.len() > 0 && main?.owner?.name == CW)
            out[p.inn[0].s.name] <- R.innGold(p.inn[0].house, main.stats()?.tradeIncome ?? 0)
        if (p.manor.len() > 0)
            out[p.manor[0].s.name] <- R.manorGold(p.manor[0].house, p.village.len())
        foreach (k in ["village", "inn", "manor"])
            foreach (x in p[k])
                if (x.s.name in out)
                    out[x.s.name] += R.lordBonus(out[x.s.name], LD.levelAt(x.s))
    }
    return out
}

function refill(us, pct) {
    local men = 0
    foreach (u in us) {
        let name = u.type?.name
        if (name in orderUnits || RL.isLegionType(name))
            continue
        let now = u.soldiers
        let want = R.refilled(now, u.soldiersMax, pct)
        if (want > now) {
            u.soldiers = want
            men += want - now
        }
    }
    return men
}

// earned: what incomes() says of this place; raided: an enemy army stands in its province
function runOne(s, kind, earned = 0, raided = false) {
    local gold = earned
    local men = 0
    let us = unitsIn(s)
    let pays = R.PAYS?[kind]
    if (pays != null)
        gold += R.payBack(us.filter(@(u) !ofGeneral(u)).map(@(u) { klass = K?[u.type?.name], upkeep = charged(u) }), pays.klass, pays.cap).gold
    if (kind != "village" && !raided)
        gold += villageGold(s)      // mines the old rule let into other outposts pay too (user 2026-12-21); no new ones can be built there
    let pct = (s.siegeCount ?? 0) > 0 ? 0 : refillPct(s)
    if (pct > 0)
        men = refill(us, pct)
    if (O.siteOf(s) != null)
        O.mend(s, kind)
    if (s.population != R.PEOPLE)
        s.population = R.PEOPLE
    return { gold, men }
}

// a castellan's garrison regains men; not under siege
function runFortress(s) {
    let pct = (s.siegeCount ?? 0) > 0 ? 0 : R.lordRefill(LD.levelAt(s))
    return pct > 0 ? refill(unitsIn(s), pct) : 0
}

// st.last, once a turn for the Commonwealth's outposts
function run() {
    let st = O.S()
    let now = ::game.campaign()?.turnNumber ?? 0
    let sum = { gold = 0, men = 0, earned = 0, raided = 0, sites = {} }
    if (st?.paidTurn == now)
        return sum
    st.paidTurn <- now
    let cw = U.factionNamed(CW)
    try { LD.update() } catch (e) { error($"ss63.outpost_turn: lords: {e}\n") }
    local raided = {}
    local earned = {}
    try {
        raided = raidedRegions()
        earned = incomes(raided)
    }
    catch (e) { error($"ss63.outpost_turn: incomes: {e}\n") }
    foreach (s in O.held("fortress"))
        try { sum.men += runFortress(s) } catch (e) { error($"ss63.outpost_turn: {s.name}: {e}\n") }
    foreach (k in R.KINDS) {
        if (k.id == "fortress")
            continue
        foreach (s in O.held(k.id))
            try {
                let cut = s.regionId in raided
                let e = earned?[s.name] ?? 0
                let r = runOne(s, k.id, e, cut)
                sum.gold += r.gold
                sum.earned += e
                sum.sites[s.name] <- r.gold
                if (cut && ["village", "inn", "manor"].indexof(k.id) != null)
                    sum.raided++
                sum.men += r.men
            }
            catch (e) { error($"ss63.outpost_turn: {s.name}: {e}\n") }
    }
    if (sum.gold != 0)
        cw.money = cw.money + sum.gold
    st.last <- sum
    if (sum.gold != 0 || sum.men != 0)
        error($"ss63.outpost_turn: {sum.gold} gold ({sum.earned} earned, the rest upkeep and old mines), {sum.raided} places cut off by the enemy, {sum.men} men refilled\n")
    return sum
}

::events.on("FactionTurnStart", function(e) {
    let f = e?.faction
    if (f != null && f.name == CW && f.name == ::game.localFaction()?.name)
        U.whenSafe("outpost_turn", function() { run() })
})

U.onMapReady("village_ore", markOre)

return { run, runOne, runFortress, incomes, raidedRegions, refillPct, markOre }
