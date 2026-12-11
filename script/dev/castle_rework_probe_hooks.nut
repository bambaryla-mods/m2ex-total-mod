// DEV PROBE (2026-11-27, plan docs/superpowers/plans/2026-11-27-castle-placement-rework.md Task 0).
// Start from saves/claude_test.sav (commonwealth turn 1). Curland + Rostock (rebel, non-nation) are handed to the
// Commonwealth.
//   P1  a Commonwealth general's army relocated into Curland: createFort() from script - fort? cost? army inside?
//   P4  movementPoints = 0, then moveTo 3 tiles away: does it stay?
//   P3  a forest host (taint.spawnHost) near Rostock: createFort, fortificationLevel = -1, cost
//   P2  the swap: army steps off -> fort removed (teardown or deleteFort) -> foundSettlement lvl 1 on the freed tile ->
//       army back in; a lvl 3 castle in Rostock for the wall reading; save, load, read again; end one turn (P3/P4)
// Copy to script/ss63/dev_hooks.nut to run; DELETE after testing.

let U = require("ss63.util")

function say(msg) {
    error($"ss63.probe: {msg}\n")
}

let P = { step = "wait", ticks = 0, turnSeen = -1 }

function freeTile(reg, cx, cy, minR, maxR) {
    for (local rad = minR; rad <= maxR; ++rad)
        for (local dx = -rad; dx <= rad; ++dx)
            for (local dy = -rad; dy <= rad; ++dy) {
                if (dx * dx + dy * dy < rad * rad - rad || dx * dx + dy * dy > rad * rad + rad)
                    continue
                let t = ::stratMap.tile(cx + dx, cy + dy)
                if (t == null || t.regionId != reg.index || !t.isLand || t.isImpassable || t.hasRiver || t.hasSettlement
                    || t.hasFort || t.hasWatchtower || t.characterCount > 0 || t.hasPort)
                    continue
                local clear = true
                for (local i = -1; i <= 1 && clear; ++i)
                    for (local j = -1; j <= 1 && clear; ++j) {
                        let n = ::stratMap.tile(t.x + i, t.y + j)
                        if (n != null && (n.hasSettlement || n.hasFort || n.hasWatchtower || n.hasPort || n.characterCount > 0) && !(i == 0 && j == 0))
                            clear = false
                    }
                if (clear)
                    return t
            }
    return null
}

function general(f) {
    for (local a = 0; a < f.armyCount; ++a) {
        let army = f.army(a)
        let ch = army?.leader
        if (army != null && ch != null && !(army.isNavy ?? false) && army.unitCount >= 2)
            return ch
    }
    return null
}

function fortAt(x, y) {
    for (local i = 0; i < ::game.factionCount(); ++i) {
        let f = ::game.faction(i)
        for (local k = 0; k < (f?.fortCount ?? 0); ++k) {
            let fo = f.fort(k)
            if (fo != null && fo.x == x && fo.y == y)
                return fo
        }
    }
    return null
}

function settlementIn(prov, name) {
    let r = ::stratMap.findRegion(prov)
    for (local i = 0; i < (r?.settlementCount ?? 0); ++i)
        if (r.settlementAt(i)?.name == name)
            return r.settlementAt(i)
    return null
}

function fortDesc(fo) {
    return fo == null ? "null" : $"fort owner={fo.owner?.name} walls={fo.fortificationLevel} army={fo.army?.unitCount} at ({fo.x},{fo.y})"
}

function sDesc(s) {
    return s == null ? "null" : $"{s.name} lvl={s.level} castle={s.isCastle} minor={s.isMinorSettlement} walls={s.fortificationLevel} owner={s.owner?.name} garrison={s.army?.unitCount} leader={s.army?.leader?.record?.fullName} at ({s.tileX},{s.tileY})"
}

::events.on("campaignTick", function(...) {
    if (::game.localFaction() == null)
        return
    ++P.ticks
    let st = P.step
    let cw = ::game.localFaction()
    if (st == "wait" && P.ticks >= 250) {
        foreach (p in ["Curland_Province", "Rostock_Province"]) {
            let m = ::stratMap.findRegion(p).settlement
            say($"setup {p}: changeOwner -> {m.changeOwner(cw, true)} owner={m.owner?.name}")
        }
        let reg = ::stratMap.findRegion("Curland_Province")
        let m = reg.settlement
        let t = freeTile(reg, m.tileX, m.tileY, 5, 9)
        let ch = general(cw)
        if (t == null || ch == null) {
            say($"setup FAILED tile={t?.x} ch={ch?.record?.fullName}")
            P.step = "done"
            return
        }
        say($"setup ch={ch.record?.fullName} army={ch.army?.unitCount} from ({ch.x},{ch.y}) inSettlement={ch.settlement?.name}")
        say($"setup relocate({t.x},{t.y}) -> {ch.relocate(t.x, t.y)} now ({ch.x},{ch.y})")
        P.ch <- ch
        P.x <- ch.x
        P.y <- ch.y
        let tile = ::stratMap.tile(P.x, P.y)
        say($"P2 tile ground={tile.groundTypeName} type={tile.groundType} hills/climate={tile.climate} choke={tile.choke}")
        // P1
        let m0 = cw.money
        local fo = null
        try { fo = ch.createFort() } catch (e) { say($"P1 createFort threw {e}") }
        say($"P1 createFort -> {fortDesc(fo)} cost={m0 - cw.money} inFort={ch.army?.inFort() != null} chFort={ch.fort != null} money={cw.money}")
        // P4
        try { ch.movementPoints = 0.0 } catch (e) { say($"P4 write threw {e}") }
        say($"P4 movementPoints={ch.movementPoints} moveTo -> {ch.moveTo(P.x + 3, P.y)}")
        // P3
        let forest = U.factionNamed("forest")
        let T = require("ss63.taint")
        let D = require("ss63.taint_data")
        let r2 = ::stratMap.findRegion("Rostock_Province")
        let t2 = freeTile(r2, r2.settlement.tileX, r2.settlement.tileY, 6, 12)
        local host = null
        if (t2 != null)
            host = T.spawnHost(forest, t2.x, t2.y, 4, D.HOST_POOL.forest, "Chieftain Bodyguard", "ss63_probe_root")
        say($"P3 host -> {host?.unitCount} at ({host?.tileX},{host?.tileY}) leader={host?.leader?.record?.fullName}")
        if (host?.leader != null) {
            let fm0 = forest.money
            local f2 = null
            try { f2 = host.leader.createFort() } catch (e) { say($"P3 createFort threw {e}") }
            say($"P3 createFort -> {fortDesc(f2)} cost={fm0 - forest.money}")
            if (f2 != null) {
                try { f2.fortificationLevel = -1 } catch (e) { say($"P3 walls write threw {e}") }
                say($"P3 after walls=-1 -> {fortDesc(f2)}")
                P.hx <- f2.x
                P.hy <- f2.y
            }
        }
        P.step = "moved"
        P.ticks = 0
    }
    else if (st == "moved" && P.ticks >= 90) {
        let ch = P.ch
        say($"P4 after moveTo: at ({ch.x},{ch.y}) (was ({P.x},{P.y})) mp={ch.movementPoints}")
        say($"P1 fort now -> {fortDesc(fortAt(P.x, P.y))}")
        // P2: step off
        say($"P2 relocate off -> {ch.relocate(P.x + 1, P.y)} now ({ch.x},{ch.y})")
        say($"P2 right after: {fortDesc(fortAt(P.x, P.y))}")
        P.step = "off"
        P.ticks = 0
    }
    else if (st == "off" && P.ticks >= 60) {
        local fo = fortAt(P.x, P.y)
        say($"P2 60 ticks after stepping off: {fortDesc(fo)} (null = fort_teardown removed it)")
        if (fo != null) {
            local r = null
            try { r = cw.deleteFort(fo) } catch (e) { say($"P2 deleteFort threw {e}") }
            say($"P2 deleteFort -> {r}, after: {fortDesc(fortAt(P.x, P.y))}")
        }
        let s = cw.foundSettlement(P.x, P.y, "Curland_Castle", 1, true, true)
        say($"P2 found lvl1 on freed tile -> {sDesc(s)}")
        if (s == null) {
            local alt = null
            for (local i = -2; i <= 2 && alt == null; ++i)
                for (local j = -2; j <= 2 && alt == null; ++j)
                    if (i != 0 || j != 0)
                        alt = cw.foundSettlement(P.x + i, P.y + j, "Curland_Castle", 1, true, true)
            say($"P2 found lvl1 within 2 -> {sDesc(alt)}")
        }
        let r2 = ::stratMap.findRegion("Rostock_Province")
        let t3 = freeTile(r2, r2.settlement.tileX, r2.settlement.tileY, 4, 8)
        if (t3 != null)
            say($"P2 found lvl3 Rostock -> {sDesc(cw.foundSettlement(t3.x, t3.y, "Rostock_Castle", 3, true, true))}")
        P.step = "in"
        P.ticks = 0
    }
    else if (st == "in" && P.ticks >= 30) {
        let ch = P.ch
        let s = settlementIn("Curland_Province", "Curland_Castle")
        if (s != null) {
            say($"P2 relocate onto castle -> {ch.relocate(s.tileX, s.tileY)} ch at ({ch.x},{ch.y})")
            P.step = "in2"
        }
        else
            P.step = "save"
        P.ticks = 0
    }
    else if (st == "in2" && P.ticks >= 30) {
        let ch = P.ch
        let s = settlementIn("Curland_Province", "Curland_Castle")
        say($"P2 after relocate: castle {sDesc(s)}; ch army settlement={ch.settlement?.name}")
        if ((s?.army?.leader?.record?.fullName ?? "") != ch.record?.fullName) {
            say($"P2 moveTo castle -> {ch.moveTo(s.tileX, s.tileY)}")
        }
        P.step = "in3"
        P.ticks = 0
    }
    else if (st == "in3" && P.ticks >= 120) {
        let s = settlementIn("Curland_Province", "Curland_Castle")
        say($"P2 after moveTo: castle {sDesc(s)}; ch at ({P.ch.x},{P.ch.y}) army settlement={P.ch.settlement?.name}")
        P.step = "save"
        P.ticks = 0
    }
    else if (st == "save" && P.ticks >= 30) {
        say($"save -> {::game.save("claude_rework_probe")}")
        P.step = "reload"
        P.ticks = 0
        say($"load -> {::game.load("claude_rework_probe.sav")}")
    }
    else if (st == "reload" && P.ticks >= 250) {
        say($"P2 reloaded Curland -> {sDesc(settlementIn("Curland_Province", "Curland_Castle"))}")
        say($"P2 reloaded Rostock -> {sDesc(settlementIn("Rostock_Province", "Rostock_Castle"))}")
        say($"P3 reloaded host fort -> {fortDesc(fortAt(P?.hx ?? -1, P?.hy ?? -1))}")
        P.turnSeen = ::game.campaign().turnNumber
        ::ui.events.clear()
        say($"endTurn -> {::ui.endTurn()}")
        P.step = "turn"
        P.ticks = 0
    }
    else if (st == "turn") {
        let t = ::game.campaign()?.turnNumber ?? -1
        if (t != P.turnSeen && P.ticks > 150) {
            say($"P3 after end turn host fort -> {fortDesc(fortAt(P?.hx ?? -1, P?.hy ?? -1))}")
            say("DONE")
            P.step = "done"
        }
        else if (t == P.turnSeen && P.ticks % 600 == 0) {
            ::ui.events.clear()
            say($"turn: waiting (canEndTurn={::ui.canEndTurn()}) endTurn -> {::ui.endTurn()}")
        }
    }
})
