// STALE since 2026-12-24: only one fortress per province (outpost_rules.LIMIT), a second order is refused now.
// DEV TEST (2026-12-18): several castles in one province, and none over the border. Throwaway campaign only (new game, turn 1).
// Run it as a snippet: log(msg) is given (script/dev/drive), or copy to script/ss63/dev_hooks.nut with a log of your own.
// Lines: CMULTI PASS / FAIL / DONE.
let { min } = require("math")
let C = require("ss63.castles")
let B = require("ss63.castle_build")
let U = require("ss63.util")
let cw = U.factionNamed("commonwealth")
const PROV = "Thorn_Province"
let reg = ::stratMap.findRegion(PROV)
let say = @(m) log($"CMULTI {m}")
local bad = 0
let check = function(tag, ok, info = "") { if (!ok) bad++; say($"{ok ? "PASS" : "FAIL"} {tag} {info}") }

let gens = []
for (local i = 0; i < cw.armyCount; ++i) {
    let a = cw.army(i)
    let ch = a?.leader
    if (a != null && ch != null && !(a.isNavy ?? false) && ch.settlement == null && ch.fort == null) gens.append(ch)
}
// the region's tiles by kind
let border = [], forest = [], good = []
let m = reg.settlement
for (local x = m.tileX - 22; x <= m.tileX + 22; ++x)
    for (local y = m.tileY - 22; y <= m.tileY + 22; ++y) {
        let t = ::stratMap.tile(x, y)
        if (t == null || t.regionId != reg.index || !t.isLand || t.isImpassable || t.hasRiver || t.characterCount > 0) continue
        local clear = true
        for (local i = -2; i <= 2; ++i) for (local j = -2; j <= 2; ++j) {
            let n = ::stratMap.tile(x + i, y + j)
            if (n == null || n.hasSettlement || n.hasFort || n.hasPort || n.hasWatchtower || n.characterCount > 0) clear = false
        }
        if (!clear) continue
        if (t.isBorder) border.append(t)
        else if (t.groundType == ::Enum.StrategyGroundType.denseForest) forest.append(t)
        else good.append(t)
    }
say($"{gens.len()} generals, tiles: border {border.len()} dense forest {forest.len()} good {good.len()}")
let far = function(list, used) { foreach (t in list) { local ok = true; foreach (u in used) if ((t.x - u[0]) * (t.x - u[0]) + (t.y - u[1]) * (t.y - u[1]) < 25) ok = false; if (ok) { used.append([t.x, t.y]); return t } } return null }
let used = []

// 1. what canBuild refuses is what the engine refuses
let refused = @(l) l.filter(@(t) cw.foundSettlement(t.x, t.y, "Border_Probe", 1, true, true) == null).len()
let b5 = border.slice(0, min(40, border.len())), f5 = forest.slice(0, min(40, forest.len()))
local r = refused(b5)
check("engine refuses border tiles", r == b5.len(), $"{r}/{b5.len()}")
if (f5.len() > 0) { r = refused(f5); check("engine refuses dense forest", r == f5.len(), $"{r}/{f5.len()}") }

// 2. no tile tried for a castle lies in another province
local out = 0
foreach (t in border) foreach (s in B.sites(PROV, { x = t.x, y = t.y })) if (::stratMap.tile(s.x, s.y).regionId != reg.index) out++
check("sites stay in the province", out == 0 && border.len() > 0, $"{out} outside")

// 3. a legion's castle on its way keeps the first number
let k0 = C.nextKey(PROV)
C.S().due[PROV] <- { turn = 999, tries = 0, region = null, tried = [] }
let k1 = C.nextKey(PROV)
C.S().due.$rawdelete(PROV)
check("countdown keeps its key", k0 == PROV && k1 == $"{PROV}#2", $"{k0} {k1}")

// 4. border refused with its reason; two builders in one province at once
cw.money = 100000
// a border tile where the engine does raise a fort
local bt = null
foreach (t in border) {
    gens[0].relocate(t.x, t.y)
    if (gens[0].x == t.x && gens[0].y == t.y && gens[0].army.fieldConstructionTest(0) == ::Enum.FieldConstruction.ok) { bt = t; break }
}
used.append([bt.x, bt.y])
let onB = ::stratMap.tile(gens[0].x, gens[0].y).isBorder
let cb = B.canBuild(gens[0].army)
check("border tile refused", onB && !cb.ok && cb.reason == "on the province border", $"{onB} {cb.reason}")
let spots = []
foreach (i in [1, 2]) {
    let t = far(good, used)
    gens[i].relocate(t.x, t.y)
    let o = B.order(gens[i].army)
    spots.append([gens[i].x, gens[i].y])
    check($"order {i}", o.ok, o.reason)
}
// 5. the old fault: works standing on a border tile (a save from before)
let fo = gens[0].createFort()
let key = C.nextKey(PROV)
C.S().building[key] <- { name = C.nameFor(key, m.name), left = 1, level = 1, cost = 0, x = bt.x, y = bt.y, paused = false, phase = "build" }
check("fort on the border", fo != null, key)
say($"works: {", ".join(B.buildsList().map(@(x) $"{x.title} {x.left}"))}")
foreach (_, b in C.S().building) b.left = 1
B.pass()
local ticks = 0
local done = false
::events.on("campaignTick", function(...) {
    if (++ticks % 400 == 0 && !done) ::ui.events.closeCurrent()      // the player reads his letter and closes it
    if (done || (ticks < 2500 && (C.S().building.len() > 0 || C.castlesOf(PROV).findindex(@(s) s.army == null) != null))) return
    done = true
    try {
        let names = []
        foreach (s in C.castlesOf(PROV)) {
            names.append(s.name)
            say($"castle {s.name} '{s.displayName}' {s.owner.name} ({s.tileX},{s.tileY}) region {::stratMap.region(s.regionId).name} units {s.army?.unitCount}")
        }
        check("three castles in the province", names.len() == 3 && C.S().building.len() == 0 && C.castlesIn(U.realms().byProvince?[PROV]?.id ?? "prussia").len() >= 0, $"{names.len()}")
        foreach (p in spots) check("stands on the army's own tile", ::stratMap.tile(p[0], p[1]).settlement != null, $"{p[0]},{p[1]}")
        check("every army is inside its castle", C.castlesOf(PROV).findindex(@(s) (s.army?.unitCount ?? 0) < 1) == null && cw.fortCount == 0)
        let bs = C.castleOf(key)
        check("border works stay in the province", bs != null && bs.regionId == reg.index, $"({bs?.tileX},{bs?.tileY})")
        local stray = 0
        for (local i = 0; i < cw.settlementCount; ++i) { let s = cw.settlement(i); if (C.isCastle(s) && s.regionId != reg.index) stray++ }
        check("no castle elsewhere", stray == 0, $"{stray}")
        local all = true
        foreach (rid, x in U.realms().byId) if (x.provinces.indexof(PROV) != null) all = C.castlesIn(rid).len() == 3
        check("the region counts all three", all)
        C.growPass(); C.convertCulture()
        // a rebel hold on the third castle breaks only that one
        C.castleOf(key).changeOwner(U.factionNamed("slave"), false)
        check("one castle lost", C.castlesOf(PROV).filter(@(s) s.owner.name == "commonwealth").len() == 2)
    }
    catch (e) check("threw", false, e)
    say($"DONE {bad} failed")
})
