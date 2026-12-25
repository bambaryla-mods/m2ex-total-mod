// DEAD since 2026-12-18: the bar became the Build menu (build_menu.nut), tested by outposts_menu_test.nut.
// DEV TEST (2026-11-27, plan Task 4): the "Raise a castle" bar (ss63/castle_build_ui.nut) and the Army window's
// Castles tab. On saves/claude_test.sav. Curland handed to the Commonwealth; a general placed there and selected.
// The turn-1 Schools of the Realm popups are answered (Polonus, in memory only: nothing is saved).
// Markers: "SHOT bar" (screenshot the bar), "SHOT tab" (screenshot the Castles tab), DONE.
// Copy to script/ss63/dev_hooks.nut to run; DELETE after testing.

function say(msg) {
    error($"ss63.cbui: {msg}\n")
}

function check(tag, ok, info = "") {
    say($"{ok ? "PASS" : "FAIL"} {tag} {info}")
}

let P = { step = "wait", ticks = 0 }

function freeTile(reg, cx, cy, minR, maxR) {
    for (local rad = minR; rad <= maxR; ++rad)
        for (local dx = -rad; dx <= rad; ++dx)
            for (local dy = -rad; dy <= rad; ++dy) {
                let t = ::stratMap.tile(cx + dx, cy + dy)
                if (t == null || t.regionId != reg.index || !t.isLand || t.isImpassable || t.hasRiver || t.hasSettlement
                    || t.hasFort || t.hasWatchtower || t.characterCount > 0 || t.hasPort)
                    continue
                local clear = true
                for (local i = -2; i <= 2 && clear; ++i)
                    for (local j = -2; j <= 2 && clear; ++j) {
                        let n = ::stratMap.tile(t.x + i, t.y + j)
                        if (n != null && !(i == 0 && j == 0) && (n.hasSettlement || n.hasFort || n.hasWatchtower || n.hasPort || n.characterCount > 0 || !n.isLand))
                            clear = false
                    }
                if (clear && dx * dx + dy * dy >= minR * minR)
                    return t
            }
    return null
}

function answerSchools() {
    let SC = require("ss63.school_choice")
    let S = require("ss63.schools")
    for (local i = 0; i < 6; ++i) {
        let rid = SC.current.get()
        if (rid == null)
            break
        say($"school for {rid}: {S.choose(rid, "polonus", true)}")
        SC.current.set(null)
    }
    try { require("ss63.map_overlays").mapOn.set(false) } catch (_e) {}
}

::events.on("campaignTick", function(...) {
    if (::game.localFaction() == null)
        return
    ++P.ticks
    let st = P.step
    let cw = ::game.localFaction()
    try {
        if (st == "wait" && P.ticks >= 300) {
            answerSchools()
            let reg = ::stratMap.findRegion("Curland_Province")
            reg.settlement.changeOwner(cw, true)
            for (local a = 0; a < cw.armyCount; ++a) {
                let ch = cw.army(a)?.leader
                if (ch != null && ch.settlement == null && ch.fort == null) {
                    P.ch <- ch
                    break
                }
            }
            let t = freeTile(reg, reg.settlement.tileX, reg.settlement.tileY, 5, 12)
            P.ch.relocate(t.x, t.y)
            try { ::game.camera.moveTo(t.x, t.y) } catch (_e) {}
            say($"select -> {P.ch.select()}")
            P.step = "field"
            P.ticks = 0
        }
        else if (st == "field" && P.ticks >= 120) {
            answerSchools()
            let s = require("ss63.castle_build_ui").state()
            check("button in the field", s.visible && s.label.indexof("2,500") != null && s.reason == "", $"{s.visible} '{s.label}' '{s.reason}'")
            say("SHOT bar")
            P.step = "order"
            P.ticks = 0
        }
        else if (st == "order" && P.ticks >= 300) {
            let r = require("ss63.castle_build_ui").click()
            check("click orders", r?.ok ?? false, r?.reason)
            P.ch.select()
            P.step = "fort"
            P.ticks = 0
        }
        else if (st == "fort" && P.ticks >= 90) {
            let s = require("ss63.castle_build_ui").state()
            check("hidden for the builder in its fort", !s.visible && s.reason == "inside a settlement or fort", $"{s.visible} '{s.reason}'")
            say("SHOT fort")
            require("ss63.army_panel").openPanel("castles")
            P.step = "tab"
            P.ticks = 0
        }
        else if (st == "tab" && P.ticks >= 60) {
            say("SHOT tab")
            say("DONE")
            P.step = "done"
        }
    }
    catch (e) {
        say($"FAIL threw {e} at {st}")
        say("DONE")
        P.step = "done"
    }
})
