// DEV PROBE (2026-11-26): Faction.foundSettlement.
// Needs a NEW campaign where descr_strat has no settlement for Unalakleet_Province (and no towers there).
//   1. log the empty region
//   2. found its MAIN settlement for the player at the region's site (fallback: scan region tiles)
//   3. found a SECONDARY village in Yukon_Province (main = rebel village) for the player
//   4. save to claude_settle_probe.sav (own file), load it back, log both again
// Copy to script/ss63/dev_hooks.nut to run; DELETE after testing.

let { abs } = require("math")

function say(msg) {
    error($"ss63.settle: {msg}\n")
}

let P = { step = "wait", ticks = 0, mainXY = null, secXY = null }

function regionNamed(n) {
    for (local i = 0; i < ::stratMap.regionCount(); ++i) {
        let r = ::stratMap.region(i)
        if (r?.name == n)
            return r
    }
    return null
}

function descRegion(tag, n) {
    let r = regionNamed(n)
    if (r == null) {
        say($"{tag} {n}: NO REGION")
        return
    }
    let own = ::game.regionOwner(r.index)
    say($"{tag} {n}: id={r.index} settlementCount={r.settlementCount} main={r.settlement?.name} site=({r.settlementX},{r.settlementY}) owner={own?.name}")
    for (local i = 0; i < r.settlementCount; ++i) {
        let s = r.settlementAt(i)
        say($"{tag}   [{i}] {s?.name} owner={s?.owner?.name} level={s?.level} castle={s?.isCastle} minor={s?.isMinorSettlement} xy=({s?.tileX},{s?.tileY}) pop={s?.population} garrison={s?.army?.unitCount} port={s?.port != null}")
    }
}

function tileOk(t, rid) {
    return t != null && t.regionId == rid && t.isLand && !t.isImpassable && !t.hasSettlement && !t.hasFort
        && !t.hasWatchtower && !t.hasArmy && t.characterCount == 0
}

// try the site first, then tiles of the region spiralling out from it
function found(f, r, x0, y0, name, level, secondary, minR) {
    let tries = []
    if (minR == 0)
        tries.append([x0, y0])
    for (local rad = (minR > 0 ? minR : 1); rad <= 8; ++rad)
        for (local dx = -rad; dx <= rad; ++dx)
            for (local dy = -rad; dy <= rad; ++dy)
                if (abs(dx) == rad || abs(dy) == rad)
                    tries.append([x0 + dx, y0 + dy])
    local n = 0
    foreach (xy in tries) {
        let t = ::stratMap.tile(xy[0], xy[1])
        if (!tileOk(t, r.index))
            continue
        ++n
        let s = f.foundSettlement(xy[0], xy[1], name, level, false, secondary)
        say($"found {name} secondary={secondary} at ({xy[0]},{xy[1]}) ground={t.groundTypeName} -> {s?.name}")
        if (s != null)
            return xy
        if (n >= 12)
            break
    }
    return null
}

function tick(...) {
    let f = ::game.localFaction()
    if (f == null)
        return
    ++P.ticks
    if (P.step == "wait") {
        if (P.ticks < 200)
            return
        say($"player={f.name} setts={f.settlementCount}")
        descRegion("before", "Unalakleet_Province")
        descRegion("before", "Yukon_Province")
        P.step = "main"
    }
    else if (P.step == "main") {
        let r = regionNamed("Unalakleet_Province")
        P.mainXY = found(f, r, r.settlementX, r.settlementY, "Unalakleet", ::Enum.SettlementLevel.village, false, 0)
        descRegion("after-main", "Unalakleet_Province")
        say($"player setts now {f.settlementCount}")
        if (P.mainXY != null) {
            ::game.camera.jumpTo(P.mainXY[0], P.mainXY[1])
            ::game.camera.setZoom(0.3)
        }
        P.ticks = 0
        P.step = "shot1"
    }
    else if (P.step == "shot1") {
        if (P.ticks == 5)
            say("SHOT1")
        if (P.ticks < 400)
            return
        let r = regionNamed("Yukon_Province")
        let m = r.settlement
        P.secXY = m == null ? null : found(f, r, m.tileX, m.tileY, "Nowa_Wola", ::Enum.SettlementLevel.village, true, 3)
        descRegion("after-sec", "Yukon_Province")
        if (P.secXY != null)
            ::game.camera.jumpTo(P.secXY[0], P.secXY[1])
        P.ticks = 0
        P.step = "shot2"
    }
    else if (P.step == "shot2") {
        if (P.ticks == 5)
            say("SHOT2")
        if (P.ticks < 400)
            return
        say($"save -> {::game.save("claude_settle_probe")}")
        P.step = "reload"
        say($"load -> {::game.load("claude_settle_probe.sav")}")
        P.ticks = 0
    }
    else if (P.step == "reload") {
        if (P.ticks < 200)
            return
        say("RELOADED")
        descRegion("reloaded", "Unalakleet_Province")
        descRegion("reloaded", "Yukon_Province")
        say($"player setts {f.settlementCount}")
        if (P.mainXY != null)
            ::game.camera.jumpTo(P.mainXY[0], P.mainXY[1])
        P.ticks = 0
        P.step = "shot3"
    }
    else if (P.step == "shot3") {
        if (P.ticks == 5)
            say("SHOT3")
        if (P.ticks > 300) {
            say("DONE")
            P.step = "done"
        }
    }
}

::events.on("campaignTick", tick)
