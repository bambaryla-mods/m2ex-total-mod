// DEV TEST (2026-12-18, plan outposts Task 5): the Build menu. A campaign whose Commonwealth has a general in the field in a
// province of ours with legal ground around (a fresh one does). Lines: OMENU PASS / FAIL / DONE.
let U = require("ss63.util")
let M = require("ss63.build_menu")
let B = require("ss63.castle_build")
let C = require("ss63.castles")
let cw = U.factionNamed("commonwealth")
local bad = 0
let say = @(m) log($"OMENU {m}")
let check = function(tag, ok, info = "") { if (!ok) bad++; say($"{ok ? "PASS" : "FAIL"} {tag} {info}") }
const PROV = "Thorn_Province"
let reg = ::stratMap.findRegion(PROV)
let m = reg.settlement
local g = null
for (local i = 0; i < cw.armyCount; ++i) { let ch = cw.army(i)?.leader; if (ch != null && !(cw.army(i).isNavy ?? false) && ch.settlement == null && ch.fort == null) g = ch }
local spot = null
for (local rad = 4; rad < 24 && spot == null; ++rad) for (local x = m.tileX - rad; x <= m.tileX + rad && spot == null; ++x) for (local y = m.tileY - rad; y <= m.tileY + rad; ++y) {
    let t = ::stratMap.tile(x, y)
    if (t != null && t.regionId == reg.index && !B.badGround(x, y) && t.characterCount == 0) { spot = t; break }
}
g.relocate(spot.x, spot.y)
cw.money = 100000
let first = @(k) require("ss63.outpost_names").proposals(k, PROV, g)[0]
local ticks = 0
local done = false
::events.on("campaignTick", function(...) {
    if (done) return
    ++ticks
    if (ticks == 60) g.select()
    if (ticks < 180) return
    done = true
    try {
        let s = M.state()
        check("bar shows for a general in the field", s.visible && s.ok, $"{s.reason}")
        M.openMenu()
        let rows = M.state().rows
        check("seven rows with prices", rows.len() == 7 && rows.findindex(@(r) r.price != 2500 && r.id != "fortress") == null && rows[0].id == "fortress", $"{rows.len()}")
        check("a name is suggested", M.state().name == first("fortress"), M.state().name)
        M.pick("foundry")
        check("the suggestion follows the kind", M.state().name == first("foundry") && first("foundry") != first("fortress"), M.state().name)
        M.another()
        check("another name is another", M.state().name != first("foundry") && M.state().name != "", M.state().name)
        M.setName("Żabi Róg")
        M.pick("inn")
        check("a typed name stays", M.state().name == "Żabi Róg" && M.state().kind == "inn", M.state().name)
        cw.money = 100
        check("too poor", !M.state().ok && M.state().reason == "too poor" && !M.confirm().ok, M.state().reason)
        cw.money = 100000
        let r = M.confirm()
        let w = B.buildsList()
        check("confirm starts the works", r.ok && w.len() == 1 && w[0].kind == "inn" && w[0].title == "Żabi Róg", $"{r.reason} {w?[0].title}")
        check("the window closes", !M.state().open)
        check("no bar inside the works", !M.state().visible, M.state().reason)
    }
    catch (e) check("threw", false, e)
    say($"DONE {bad} failed")
})
