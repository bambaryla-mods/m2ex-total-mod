// DEV TEST (2026-12-24): incomes, limits, lords and the generals' pay. For a late save with many outposts (a copy); it writes
// treasury, traits and counters. Lines: OINC PASS / FAIL / DONE.
let U = require("ss63.util")
let R = require("ss63.outpost_rules")
let O = require("ss63.outposts")
let T = require("ss63.outpost_turn")
let LD = require("ss63.outpost_lords")
let SV = require("ss63.service")
let B = require("ss63.castle_build")
let cw = U.factionNamed("commonwealth")
local bad = 0
let say = @(m) log($"OINC {m}")
let check = function(tag, ok, info = "") { if (!ok) bad++; say($"{ok ? "PASS" : "FAIL"} {tag} {info}") }
let run = function() { O.S().paidTurn <- -1; let m = cw.money; let r = T.run(); return { r, got = cw.money - m } }

check("rent falls", R.villageRent(0) == 200 && R.villageRent(1) == 150 && R.villageRent(2) == 100 && R.villageRent(3) == 50 && R.villageRent(9) == 50)
check("inn", R.innGold("i_pleasure_palace", 4420) == 2210 && R.innGold("i_brothel", 0) == 0 && R.innGold(null, 500) == 0)
check("manor", R.manorGold("m_manor", 3) == 600)
check("lord", R.lordLevel(2) == 0 && R.lordLevel(3) == 1 && R.lordLevel(8) == 2 && R.lordLevel(99) == 3 && R.lordBonus(200, 2) == 100 && R.lordBonus(-100, 3) == 0)

// pay
local pay = 0
foreach (g in SV.generals()) pay += SV.upkeepOf(g.rec)
check("generals' pay", pay > 0 && SV.UPKEEP == 100, $"{pay}")

// incomes without lords, by hand
O.S().lords <- {}
let raided = T.raidedRegions()
let inc = T.incomes(raided)
let byProv = {}
foreach (k in ["village", "inn", "manor"]) foreach (s in O.held(k)) {
    let p = ::stratMap.region(s.regionId).name
    if (!(p in byProv)) byProv[p] <- { rid = s.regionId, village = [], inn = [], manor = [] }
    byProv[p][k].append(s)
}
local cut = 0
foreach (p, v in byProv) {
    let g = @(l) l.map(@(s) inc?[s.name] ?? 0)
    let trade = ::stratMap.region(v.rid).settlement.stats().tradeIncome
    say($"{p} raided {v.rid in raided} trade {trade} villages {" ".join(g(v.village))} inns {" ".join(v.inn.map(@(s) s.buildingOfChain("inn_house")?.levelName))} {" ".join(g(v.inn))} manors {" ".join(v.manor.map(@(s) s.buildingOfChain("manor_house")?.levelName))} {" ".join(g(v.manor))}")
    if (v.rid in raided) {
        cut++
        check($"{p} cut off", v.village.findindex(@(s) (inc?[s.name] ?? 0) != (s.hasBuildingLevel("v_logging", false) ? -100 : 0)) == null && v.inn.findindex(@(s) s.name in inc) == null && v.manor.findindex(@(s) s.name in inc) == null)
        continue
    }
    if (v.inn.len() > 0) check($"{p} inn", v.inn.filter(@(s) s.name in inc).len() == 1)
    if (v.manor.len() > 0) check($"{p} manor", v.manor.filter(@(s) s.name in inc).len() == 1 && v.manor.findindex(@(s) inc?[s.name] == R.manorGold(s.buildingOfChain("manor_house")?.levelName, v.village.len())) != null)
}

// lords: first turn, third, eighth
let inn = O.held("inn").findvalue(@(s) !(s.regionId in raided) && (inc?[s.name] ?? 0) > 0)
let guests = SV.generals().filter(@(g) g.ch.settlement != null && O.siteOf(g.ch.settlement) != null)
say($"guests {guests.len()}")
LD.update()
check("counted, no lord on the first turn", LD.lords().len() == guests.len() && guests.findindex(@(g) LD.levelAt(g.ch.settlement) != 0) == null, $"{LD.lords().len()}")
LD.update()
LD.update()
let g0 = guests[0]
let s0 = g0.ch.settlement
let kind = O.siteOf(s0).kind
check("lord after three turns", LD.levelAt(s0) == 1, $"{g0.rec.fullName} {s0.name} {LD.levelAt(s0)}")
foreach (g in guests) say($"{g.rec.fullName} {O.siteOf(g.ch.settlement).kind} trait {g.rec.traitLevel(LD.TRAITS[O.siteOf(g.ch.settlement).kind])}")
for (local i = 0; i < 5; ++i) LD.update()
check("level 2 after eight", LD.levelAt(s0) == 2)
let vg = guests.findvalue(@(g) O.siteOf(g.ch.settlement).kind == "village" && !(g.ch.settlement.regionId in raided))
if (vg != null) {
    let s = vg.ch.settlement
    let was = inc[s.name]
    check("the lord raises the village", T.incomes(raided)[s.name] == was + was / 2, $"{was} -> {T.incomes(raided)[s.name]}")
}
// away: a copy of the entry pointing at another place we hold, then at one we do not
let label = require("ss63.labels").ensureLabel(g0.rec)
let other = O.held(kind).findvalue(@(s) s.index != s0.index && guests.findindex(@(g) g.ch.settlement.index == s.index) == null)
if (other != null) {
    let e = LD.lords()[label]
    e.site = other.name
    for (local i = 0; i < 10; ++i) LD.update()
    check("keeps it ten turns away, no bonus there", LD.lords()?[label].site == other.name && LD.levelAt(other) == 0 && g0.rec.traitLevel(LD.TRAITS[kind]) == 2)
    LD.update()
    check("loses it on the eleventh", g0.rec.traitLevel(LD.TRAITS[kind]) == 0 && LD.lords()?[label].site == s0.name && LD.lords()[label].turns == 1, $"{LD.lords()?[label].site}")
}
LD.lords()[label] <- { site = "Nowhere_9_inn", kind = "inn", turns = 20, away = 0 }
g0.rec.addTrait("CW_Lord_Inn", 3)
LD.update()
check("a lost place takes it at once", g0.rec.traitLevel("CW_Lord_Inn") == 0)

// a castellan refills
let fg = guests.findvalue(@(g) O.siteOf(g.ch.settlement).kind == "fortress")
if (fg != null) {
    let s = fg.ch.settlement
    let u = s.army.unit(s.army.unitCount - 1)
    let full = u.soldiers
    u.soldiers = u.soldiersMax / 2
    let half = u.soldiers
    LD.lords()[require("ss63.labels").ensureLabel(fg.rec)] <- { site = s.name, kind = "fortress", turns = 15, away = 0 }
    T.runFortress(s)
    check("castellan refills 6%", u.soldiers == half + u.soldiersMax * 6 / 100 || require("ss63.legion_rules").isLegionType(u.type.name), $"{u.type.name} {half} -> {u.soldiers} of {u.soldiersMax}")
    u.soldiers = full
}

// the whole turn
let r = run()
check("money matches the books", r.got == r.r.gold && r.r.sites.reduce(@(a, b) a + b, 0) == r.r.gold, $"{r.got} gold, {r.r.earned} earned, {r.r.raided} cut off, {r.r.men} men")

// limits
let provOf = @(s) ::stratMap.region(s.regionId).name
check("fortress: one per province", B.limitReason("fortress", provOf(O.held("fortress")[0])) == "only one fortress per province", B.limitReason("fortress", provOf(O.held("fortress")[0])))
foreach (k in ["foundry", "monastery", "muster"]) {
    let p = provOf(O.held(k)[0])
    let mates = U.realms().byProvince[p].provinces
    check($"{k}: one per region", mates.findindex(@(m) B.limitReason(k, m) == "") == null, $"{p} and {mates.len() - 1} more: {B.limitReason(k, p)}")
}
check("the rest unlimited", ["village", "inn", "manor"].findindex(@(k) B.limitReason(k, provOf(O.held(k)[0])) != "") == null)
let free = @(k) U.realms().byProvince.keys().findvalue(@(p) B.limitReason(k, p) == "")
let fp = free("foundry")
let works = require("ss63.castles").S().building
works[$"{fp}@999"] <- { name = "x", kind = "foundry", shown = "x", left = 5, cost = 0, x = 0, y = 0 }
check("works count too", B.limitReason("foundry", fp) != "" && B.limitReason("monastery", fp) == B.limitReason("monastery", fp), fp)
works.$rawdelete($"{fp}@999")
check("works gone, free again", B.limitReason("foundry", fp) == "")
say($"DONE {bad} failed")
