// DEV PROBE 2 (2026-11-27, plan Task 0 follow-up). saves/claude_test.sav.
//   P2b  the swap with the WHOLE stack: createFort under a Commonwealth general in Curland, then Army.moveTo one tile off
//        (and, if units stay behind, fortArmy.mergeInto(genArmy, true)); deleteFort; found lvl 1 on the freed tile;
//        stack back in with Army.moveTo / Character.relocate.
//   P3b  why a forest host's createFort returned null: forest money, tile ground, then money topped up and retried; a
//        second host on open ground; if still null, a Commonwealth fort handed over with Fort.owner = forest.
// Copy to script/ss63/dev_hooks.nut to run; DELETE after testing.

let U = require("ss63.util")

function say(msg) {
    error($"ss63.probe2: {msg}\n")
}

let P = { step = "wait", ticks = 0 }

function freeTile(reg, cx, cy, minR, maxR, open = false) {
    for (local rad = minR; rad <= maxR; ++rad)
        for (local dx = -rad; dx <= rad; ++dx)
            for (local dy = -rad; dy <= rad; ++dy) {
                if (dx * dx + dy * dy < rad * rad - rad || dx * dx + dy * dy > rad * rad + rad)
                    continue
                let t = ::stratMap.tile(cx + dx, cy + dy)
                if (t == null || t.regionId != reg.index || !t.isLand || t.isImpassable || t.hasRiver || t.hasSettlement
                    || t.hasFort || t.hasWatchtower || t.characterCount > 0 || t.hasPort)
                    continue
                if (open && (t.groundTypeName ?? "").tolower().indexof("forest") != null)
                    continue
                local clear = true
                for (local i = -1; i <= 1 && clear; ++i)
                    for (local j = -1; j <= 1 && clear; ++j) {
                        let n = ::stratMap.tile(t.x + i, t.y + j)
                        if (n != null && !(i == 0 && j == 0) && (n.hasSettlement || n.hasFort || n.hasWatchtower || n.hasPort || n.characterCount > 0 || !n.isLand))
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
        if (army != null && ch != null && !(army.isNavy ?? false) && army.unitCount >= 2 && ch.settlement == null)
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

function fortDesc(fo) {
    return fo == null ? "null" : $"fort owner={fo.owner?.name} walls={fo.fortificationLevel} army={fo.army?.unitCount} chars={fo.characterCount} at ({fo.x},{fo.y})"
}

function settlementIn(prov, name) {
    let r = ::stratMap.findRegion(prov)
    for (local i = 0; i < (r?.settlementCount ?? 0); ++i)
        if (r.settlementAt(i)?.name == name)
            return r.settlementAt(i)
    return null
}

::events.on("campaignTick", function(...) {
    if (::game.localFaction() == null)
        return
    ++P.ticks
    let st = P.step
    let cw = ::game.localFaction()
    if (st == "wait" && P.ticks >= 250) {
        P.step = "x"
        let reg = ::stratMap.findRegion("Curland_Province")
        say($"setup Curland changeOwner -> {reg.settlement.changeOwner(cw, true)}")
        let t = freeTile(reg, reg.settlement.tileX, reg.settlement.tileY, 5, 10, true)
        let ch = general(cw)
        say($"setup ch={ch?.record?.fullName} army={ch?.army?.unitCount} relocate({t?.x},{t?.y}) -> {ch?.relocate(t.x, t.y)} ground={t?.groundTypeName}")
        let fo = ch.createFort()
        say($"P2b createFort -> {fortDesc(fo)} chFort={ch.fort != null} chArmy={ch.army?.unitCount}")
        P.ch <- ch
        P.x <- ch.x
        P.y <- ch.y
        // P3b
        let forest = U.factionNamed("forest")
        say($"P3b forest money={forest.money} alive={forest.status}")
        let T = require("ss63.taint")
        let D = require("ss63.taint_data")
        let r2 = ::stratMap.findRegion("Rostock_Province")
        let t2 = freeTile(r2, r2.settlement.tileX, r2.settlement.tileY, 6, 14, true)
        say($"P3b open tile ({t2?.x},{t2?.y}) ground={t2?.groundTypeName}")
        let host = T.spawnHost(forest, t2.x, t2.y, 4, D.HOST_POOL.forest, "Chieftain Bodyguard", "ss63_probe2_root")
        let hl = host?.leader
        say($"P3b host {host?.unitCount} at ({host?.tileX},{host?.tileY}) leader={hl?.record?.fullName} type={hl?.typeName} ground={::stratMap.tile(host.tileX, host.tileY)?.groundTypeName}")
        local f1 = null
        try { f1 = hl.createFort() } catch (e) { say($"P3b createFort threw {e}") }
        say($"P3b createFort as is -> {fortDesc(f1)} money={forest.money}")
        if (f1 == null) {
            forest.money = forest.money + 5000
            try { f1 = hl.createFort() } catch (e) { say($"P3b createFort threw {e}") }
            say($"P3b createFort with +5000 -> {fortDesc(f1)} money={forest.money}")
        }
        if (f1 == null) {
            // hand a Commonwealth-built fort to the forest host's tile owner: build with a CW general next door
            let cg = null
            for (local a = 0; a < cw.armyCount; ++a) {
                let army = cw.army(a)
                if (army?.leader != null && army.leader != ch && army.leader.settlement == null && army.leader.fort == null) {
                    P.cg <- army.leader
                    break
                }
            }
            let t3 = freeTile(r2, host.tileX, host.tileY, 3, 8, true)
            if (P?.cg != null && t3 != null) {
                say($"P3b cw helper relocate({t3.x},{t3.y}) -> {P.cg.relocate(t3.x, t3.y)}")
                let f3 = P.cg.createFort()
                say($"P3b cw fort -> {fortDesc(f3)}")
                if (f3 != null) {
                    P.f3x <- f3.x
                    P.f3y <- f3.y
                    local off = null
                    try { off = f3.army.moveTo(f3.x + 1, f3.y + 1, false) } catch (e) { say($"P3c fort army moveTo threw {e}") }
                    say($"P3c helper fort.army.moveTo off -> {off?.unitCount}; fort {fortDesc(fortAt(f3.x, f3.y))}")
                    local own = null
                    try { own = f3.changeOwner(forest, false) } catch (e) { say($"P3c changeOwner threw {e}") }
                    say($"P3c changeOwner(forest) -> {own}; fort {fortDesc(fortAt(f3.x, f3.y))}")
                    local inn = null
                    try { inn = host.moveTo(f3.x, f3.y, true) } catch (e) { say($"P3c host moveTo threw {e}") }
                    say($"P3c host moveTo fort -> {inn?.unitCount}; fort {fortDesc(fortAt(f3.x, f3.y))} hostLeader.fort={hl?.fort != null}")
                    let ff = fortAt(f3.x, f3.y)
                    if (ff != null) {
                        try { ff.fortificationLevel = -1 } catch (e) { say($"P3c walls threw {e}") }
                        say($"P3c walls -1 -> {fortDesc(ff)}")
                    }
                }
            }
        }
        else {
            try { f1.fortificationLevel = -1 } catch (e) { say($"P3b walls write threw {e}") }
            say($"P3b walls -1 -> {fortDesc(f1)}")
        }
        P.hl <- hl
        P.step = "off"
        P.ticks = 0
    }
    else if (st == "off" && P.ticks >= 60) {
        let ch = P.ch
        let fo = fortAt(P.x, P.y)
        let a = fo?.army
        say($"P2b before: {fortDesc(fo)} fortArmy leader={a?.leader?.record?.fullName}")
        local moved = null
        try { moved = a.moveTo(P.x + 1, P.y, false) } catch (e) { say($"P2b army.moveTo threw {e}") }
        say($"P2b army.moveTo off -> {moved?.unitCount} ch at ({ch.x},{ch.y}) chFort={ch.fort != null}; fort now {fortDesc(fortAt(P.x, P.y))}")
        if (P?.f3x != null) {
            let f3 = fortAt(P.f3x, P.f3y)
            say($"P3c host fort 60 ticks later -> {fortDesc(f3)}")
        }
        P.step = "del"
        P.ticks = 0
    }
    else if (st == "del" && P.ticks >= 60) {
        let ch = P.ch
        local fo = fortAt(P.x, P.y)
        say($"P2b 60 ticks later: {fortDesc(fo)}")
        if (fo != null && (fo.army?.unitCount ?? 0) > 0 && ch.army != null && fo.army != ch.army) {
            local m = null
            try { m = fo.army.mergeInto(ch.army, true) } catch (e) { say($"P2b mergeInto threw {e}") }
            say($"P2b fort army mergeInto general's -> {m?.unitCount}; fort {fortDesc(fortAt(P.x, P.y))}")
        }
        fo = fortAt(P.x, P.y)
        if (fo != null)
            say($"P2b deleteFort -> {cw.deleteFort(fo)}; fort {fortDesc(fortAt(P.x, P.y))}")
        let s = cw.foundSettlement(P.x, P.y, "Curland_Castle", 1, true, true)
        say($"P2b found lvl1 on freed tile -> {s?.name} lvl={s?.level} walls={s?.fortificationLevel} at ({s?.tileX},{s?.tileY})")
        if (s != null) {
            local back = null
            try { back = ch.army.moveTo(s.tileX, s.tileY, true) } catch (e) { say($"P2b army.moveTo castle threw {e}") }
            say($"P2b army.moveTo castle -> {back?.unitCount}; ch.settlement={ch.settlement?.name} ch at ({ch.x},{ch.y})")
        }
        P.step = "end"
        P.ticks = 0
    }
    else if (st == "end" && P.ticks >= 60) {
        let s = settlementIn("Curland_Province", "Curland_Castle")
        if (P?.f3x != null)
            say($"P3c host fort at the end -> {fortDesc(fortAt(P.f3x, P.f3y))}")
        say($"P2b final: castle {s?.name} army={s?.army?.unitCount} leader={s?.army?.leader?.record?.fullName}; ch.settlement={P.ch.settlement?.name} chArmy={P.ch.army?.unitCount}")
        say("DONE")
        P.step = "done"
    }
})
