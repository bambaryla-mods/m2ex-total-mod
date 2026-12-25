// STALE since 2026-12-24: villages pay rent now, so the hand counts below are too low. See outposts_income_test.nut.
// DEV TEST (2026-12-18, plan outposts Task 6): pay-back, refill, village income. Run after outposts_found_test.nut in the same
// throwaway campaign (it needs the seven outposts). Lines: OTURN PASS / FAIL / DONE.
let U = require("ss63.util")
let R = require("ss63.outpost_rules")
let O = require("ss63.outposts")
let T = require("ss63.outpost_turn")
let K = require("ss63.outpost_data")
let cw = U.factionNamed("commonwealth")
local bad = 0
let say = @(m) log($"OTURN {m}")
let check = function(tag, ok, info = "") { if (!ok) bad++; say($"{ok ? "PASS" : "FAIL"} {tag} {info}") }
let eq = @(a, g, n) a.gold == g && a.n == n

// rules
let us = [["inn", 100], ["inn", 300], ["village", 50], ["inn", 200]].map(@(x) { klass = x[0], upkeep = x[1] })
check("dearest first", eq(R.payBack(us, "inn", 2), 500, 2))
check("no upkeep takes no place", eq(R.payBack([{ klass = "inn", upkeep = 0 }, { klass = "inn", upkeep = 70 }], "inn", 1), 70, 1))
check("nobody", eq(R.payBack([], "inn", 10), 0, 0))
check("refill", R.refilled(50, 100, 2) == 52 && R.refilled(10, 20, 2) == 11 && R.refilled(99, 100, 10) == 100 && R.refilled(100, 100, 5) == 100)
check("village income", R.villageIncome(0, 0, [20]) == 0 && R.villageIncome(4, 0, []) == 320 && R.villageIncome(0, 1, [20]) == 625 && R.villageIncome(1, 2, [9, 5]) == 780)

// refill by house
let inn = O.held("inn")[0], manor = O.held("manor")[0], village = O.held("village")[0]
let levels = function(s, chain, want) {
    let b = s.buildingOfChain(chain)
    let got = []
    foreach (i, _ in want) { b.level = i; got.append(T.refillPct(s)) }
    b.level = 0
    return got
}
let show = @(a) ", ".join(a.map(@(x) x.tostring()))
let gi = levels(inn, "inn_house", [2, 2, 5, 5, 10]), gm = levels(manor, "manor_house", [2, 5, 10])
check("inn refill by level", show(gi) == "2, 2, 5, 5, 10", show(gi))
check("manor refill by level", show(gm) == "2, 5, 10", show(gm))
check("village refills nobody", T.refillPct(village) == 0)

let unitsOf = function(s) { let out = []; for (local k = 0; k < (s.army?.unitCount ?? 0); ++k) out.append(s.army.unit(k)); return out }
let clear = function(s) { foreach (u in unitsOf(s)) if ((u.isGeneralUnit ?? 0) != 1) u.kill() }
let add = function(s, type, n) { let out = []; for (local k = 0; k < n; ++k) out.append(s.createGarrisonArmy().createUnit(type, 0, 0, 0, -1)); return out }
let run = function() { O.S().paidTurn <- -1; let m = cw.money; let r = T.run(); return { got = cw.money - m, r } }
foreach (s in [inn, manor, village]) clear(s)
// what is left pays and refills on its own (generals): measure against it
let zero = run()
say($"generals only: {zero.got}")
let mil = add(village, "Polish Swordsmen of Empire", 7)
let pro = add(village, "Roman legion", 1)
let up = mil[0].type.upkeep
let a = run()
check("village pays five militia, not the professional", a.got - zero.got == 5 * up, $"{a.got - zero.got} = 5 x {up} (professional {pro[0].type.upkeep}, class {K[pro[0].type.name]})")
let m0 = cw.money
T.run()
check("once a turn", cw.money == m0)
village.createBuilding("v_farms_1")
check("farms pay 80", run().got - a.got == 80)
// refill
let hurt = add(inn, "Roman legion", 1)[0], legion = add(inn, "Polonus Elite Legion Spearmen", 1)[0], order = add(inn, "ord_templar_spear", 1)[0]
foreach (u in [hurt, legion, order]) u.soldiers = 100
run()
check("the inn refills 2%", hurt.soldiers == R.refilled(100, hurt.soldiersMax, 2) && hurt.soldiers > 100, $"{hurt.soldiers}/{hurt.soldiersMax}")
check("legions and orders are not refilled", legion.soldiers == 100 && order.soldiers == 100)
// besieged: nobody is refilled, the upkeep still comes back. The engine besieges no place without walls (it goes straight to
// battle, tried 2026-12-19), so a stand-in carries the count.
let sieged = { siegeCount = 1, army = inn.army, population = R.PEOPLE, regionId = inn.regionId, buildingOfChain = @(c) inn.buildingOfChain(c) }
hurt.soldiers = 100
let calm = T.runOne(inn, "inn")
hurt.soldiers = 100
let tight = T.runOne(sieged, "inn")
check("besieged: paid, not refilled", tight.men == 0 && hurt.soldiers == 100 && tight.gold == calm.gold && tight.gold > 0, $"{calm.gold} {calm.men} -> {tight.gold} {tight.men}")
check("people held", village.population == R.PEOPLE && inn.population == R.PEOPLE)
// the engine charges a unit by the men left (measured 2026-12-19), so that is what comes back
let stand = @(army) { siegeCount = 1, army, population = R.PEOPLE, regionId = inn.regionId, buildingOfChain = @(c) inn.buildingOfChain(c) }
let whole = T.runOne(stand({ unitCount = 1, unit = @(i) pro[0] }), "inn").gold
pro[0].soldiers = pro[0].soldiersMax / 2
let half = T.runOne(stand({ unitCount = 1, unit = @(i) pro[0] }), "inn").gold
check("half the men, half the upkeep back", whole == pro[0].type.upkeep && half == whole / 2, $"{whole} {half}")
// a general's own unit never counts, though its type is a noble one
let gen = require("ss63.spawn").spawnNear(cw, inn.tileX + 3, inn.tileY, "Polish Nobles", { name = "Jan", lastName = "Kowal", label = "oturn_gen", age = 30,
    radius = 4, family = true, type = ::Enum.CharacterType.namedCharacter })
check("a general's unit is not paid back", K?["Polish Nobles"] == "manor" && T.runOne(stand(gen), "manor").gold == 0, $"{gen.unit(0).type.name}")
// the markers cannot be pulled down; lost some other way, they come back
foreach (c in ["outpost_open", "outpost_village", "outpost_foundry", "outpost_inn", "outpost_manor", "outpost_monastery", "outpost_muster"])
    check($"{c} cannot be demolished", ::buildings.isNoDestroy(::buildings.byName(c)))
inn.destroyBuilding("outpost_inn", false)
inn.destroyBuilding("outpost_open", false)
let gone = !inn.hasBuildingLevel("open_outpost", false) && !inn.hasBuildingLevel("outpost_inn_site", false)
run()
check("lost markers come back", inn.hasBuildingLevel("open_outpost", false) && inn.hasBuildingLevel("outpost_inn_site", false), $"gone before: {gone}")
// lost to another faction: pays nothing
foreach (u in unitsOf(inn)) u.soldiers = u.soldiersMax      // else the refill changes what the inn is paid
let b = run()
village.changeOwner(U.factionNamed("slave"), false)
check("a lost village pays nothing", run().got == b.got - 5 * up - 80, $"{b.got}")
say($"DONE {bad} failed")
