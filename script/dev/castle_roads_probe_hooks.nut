// DEV PROBE (2026-12-10): do roads built in a castle (secondary settlement) draw anything, and do they touch the
// region's road level (one per region)? Start from saves/claude_test.sav (copy of the user's Quicksave).
//   A  player-held castle: construction options (does c_roads show?), then createBuilding(c_roads)
//   B  castle in a region whose MAIN town has paved roads or better: createBuilding(c_roads) -> does roadLevel drop?
//   log region.roadLevel, campaign.roadCount, road tiles around each castle; again after 60 ticks and after an end turn.
// DELETE after testing (copy kept as script/dev/castle_roads_probe_hooks.nut).

function say(msg) {
    error($"ss63.roadprobe: {msg}\n")
}

let P = { step = "wait", ticks = 0, turnSeen = -1, picks = [] }

function tabStr(t) {
    if (t == null)
        return "null"
    local s = ""
    foreach (k, v in t)
        s += $" {k}={v}"
    return s
}

function roadTiles(s, rad) {
    local n = 0
    for (local dx = -rad; dx <= rad; ++dx)
        for (local dy = -rad; dy <= rad; ++dy) {
            let t = ::stratMap.tile(s.tileX + dx, s.tileY + dy)
            if (t != null && t.hasRoad)
                ++n
        }
    return n
}

function mainRoad(r) {
    let m = r.settlement
    let b = m?.buildingOfChain("hinterland_roads") ?? m?.buildingOfChain("hinterland_castle_roads")
    return b == null ? "none" : $"{b.chainName}:{b.levelName}"
}

function state(tag) {
    say($"{tag} campaign.roadCount={::game.campaign()?.roadCount}")
    foreach (p in P.picks) {
        let r = p.r
        let s = p.s
        let cb = s.buildingOfChain("hinterland_castle_roads") ?? s.buildingOfChain("hinterland_roads")
        say($"{tag} [{p.kind}] {s.name} ({s.owner?.name}) in {r.name}: region.roadLevel={r.roadLevel} main={r.settlement?.name} mainRoads={mainRoad(r)} castleRoads={cb?.levelName} castleTileRoad={::stratMap.tile(s.tileX, s.tileY)?.hasRoad} roadTiles r1={roadTiles(s, 1)} r2={roadTiles(s, 2)} r4={roadTiles(s, 4)} internal={r.internalRoad?.coordCount}")
    }
}

function pick() {
    let me = ::game.localFaction()
    local mine = null, paved = null, castles = 0
    for (local i = 0; i < ::stratMap.regionCount(); ++i) {
        let r = ::stratMap.region(i)
        if (r == null || r.isSea)
            continue
        for (local j = 1; j < r.settlementCount; ++j) {
            let s = r.settlementAt(j)
            if (s == null || !s.isCastle)
                continue
            ++castles
            let ml = r.settlement?.buildingOfChain("hinterland_roads") ?? r.settlement?.buildingOfChain("hinterland_castle_roads")
            if (mine == null && s.owner?.name == me.name)
                mine = { kind = "A-mine", r = r, s = s }
            else if (paved == null && ml != null && ml.level >= 1 && s.owner?.name != me.name)
                paved = { kind = "B-paved", r = r, s = s }
        }
    }
    say($"castles on map: {castles}, player={me.name}")
    foreach (p in [mine, paved])
        if (p != null)
            P.picks.append(p)
}

::events.on("campaignTick", function(...) {
    if (::game.localFaction() == null)
        return
    ++P.ticks
    let st = P.step
    if (st == "wait" && P.ticks >= 200) {
        pick()
        state("0-before")
        foreach (p in P.picks) {
            let s = p.s
            let co = s.constructionOptions()
            say($"[{p.kind}] construction:{tabStr(co)}")
            for (local i = 0; i < (co?.count ?? 0); ++i)
                say($"[{p.kind}]   c[{i}]{tabStr(s.constructionOption(i))}")
            let b = s.createBuilding(s.isCastle ? "c_roads" : "roads")
            say($"[{p.kind}] createBuilding -> {b?.chainName}:{b?.levelName}")
        }
        state("1-instant")
        P.step = "settle"
        P.ticks = 0
    }
    else if (st == "settle" && P.ticks >= 60) {
        state("2-60ticks")
        P.turnSeen = ::game.campaign()?.turnNumber ?? -1
        ::ui.events.clear()
        say($"endTurn -> {::ui.endTurn()}")
        P.step = "turn"
        P.ticks = 0
    }
    else if (st == "turn") {
        let t = ::game.campaign()?.turnNumber ?? -1
        if (t != P.turnSeen && P.ticks > 100 && P.ticks % 100 == 0) {
            state("3-nextturn")
            say("DONE")
            P.step = "done"
        }
        else if (t == P.turnSeen && P.ticks % 600 == 0) {
            ::ui.events.clear()
            say($"turn: waiting (canEndTurn={::ui.canEndTurn()}) endTurn -> {::ui.endTurn()}")
        }
    }
})
