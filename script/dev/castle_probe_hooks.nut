// DEV PROBE (2026-11-26, plan docs/superpowers/plans/2026-11-26-secondary-castles.md Task 3): the castle Keep go/no-go.
// Start from saves/claude_test.sav (commonwealth turn 1: Thorn + Gdansk).
//   A  found a commonwealth CASTLE at level 1 in Thorn_Province and one at level 3 in Gdansk_Province (secondary)
//   B  plant keep_motte / keep_castle; log level, core building, isCastle, buildings, construction options of castle
//      AND main town, recruitment options
//   C  raise castle A to level 2 and its Keep to keep_wooden (Building.level)
//   D  end one turn; log recruitment options again (pools fill at turn start)
//   E  save claude_castle_probe, load, log again
// Copy to script/ss63/dev_hooks.nut to run; DELETE after testing.

let { abs } = require("math")

function say(msg) {
    error($"ss63.castleprobe: {msg}\n")
}

let P = { step = "wait", ticks = 0, turnSeen = -1 }

function regionNamed(n) {
    for (local i = 0; i < ::stratMap.regionCount(); ++i) {
        let r = ::stratMap.region(i)
        if (r?.name == n)
            return r
    }
    return null
}

function tabStr(t) {
    if (t == null)
        return "null"
    local s = ""
    foreach (k, v in t)
        s += $" {k}={v}"
    return s
}

function castleIn(prov, name) {
    let r = regionNamed(prov)
    for (local i = 0; i < r.settlementCount; ++i)
        if (r.settlementAt(i)?.name == name)
            return r.settlementAt(i)
    return null
}

function found(prov, name, level) {
    let r = regionNamed(prov)
    let m = r.settlement
    let f = ::game.localFaction()
    for (local rad = 3; rad <= 8; ++rad)
        for (local dx = -rad; dx <= rad; ++dx)
            for (local dy = -rad; dy <= rad; ++dy) {
                if (abs(dx) != rad && abs(dy) != rad)
                    continue
                let t = ::stratMap.tile(m.tileX + dx, m.tileY + dy)
                if (t == null || t.regionId != r.index || !t.isLand || t.isImpassable || t.hasSettlement || t.hasArmy
                    || t.hasWatchtower || t.hasFort || t.characterCount > 0)
                    continue
                let s = f.foundSettlement(t.x, t.y, name, level, true, true)
                if (s != null)
                    return s
            }
    return null
}

function describe(tag, s) {
    if (s == null) {
        say($"{tag}: null")
        return
    }
    say($"{tag}: {s.name} lvl={s.level} castle={s.isCastle} minor={s.isMinorSettlement} walls={s.fortificationLevel} pop={s.population} owner={s.owner?.name} disp={s.displayName}")
    local bl = ""
    for (local i = 0; i < s.buildingCount; ++i) {
        let b = s.building(i)
        bl += $" {b?.chainName}:{b?.levelName}"
    }
    say($"{tag}   buildings:{bl}")
    let co = s.constructionOptions()
    say($"{tag}   construction:{tabStr(co)}")
    for (local i = 0; i < (co?.count ?? 0); ++i)
        say($"{tag}     c[{i}]{tabStr(s.constructionOption(i))}")
    say($"{tag}   recruitment:{tabStr(s.recruitmentOptions())}")
    for (local i = 0; i < 60; ++i) {
        let o = s.recruitmentOption(i)
        if (o == null)
            break
        say($"{tag}     r[{i}]{tabStr(o)}")
    }
}

function all(tag) {
    describe($"{tag} castleA", castleIn("Thorn_Province", "Thorn_Castle"))
    describe($"{tag} mainThorn", regionNamed("Thorn_Province").settlement)
    describe($"{tag} castleB", castleIn("Gdansk_Province", "Gdansk_Castle"))
}

::events.on("campaignTick", function(...) {
    if (::game.localFaction() == null)
        return
    ++P.ticks
    let st = P.step
    if (st == "wait" && P.ticks >= 200) {
        let a = found("Thorn_Province", "Thorn_Castle", 1)
        let b = found("Gdansk_Province", "Gdansk_Castle", 3)
        say($"founded A={a?.name} lvl={a?.level} castle={a?.isCastle}  B={b?.name} lvl={b?.level} castle={b?.isCastle}")
        foreach (pair in [[a, "keep_motte"], [b, "keep_castle"]]) {
            let k = pair[0]?.createBuilding(pair[1])
            say($"createBuilding({pair[1]}) -> {k?.chainName}:{k?.levelName}")
        }
        if (a != null)
            a.displayName = "Torun Castle TEST"
        all("B")
        P.step = "raise"
        P.ticks = 0
    }
    else if (st == "raise" && P.ticks >= 60) {
        let a = castleIn("Thorn_Province", "Thorn_Castle")
        if (a != null) {
            try { a.level = 2 } catch (e) { say($"level=2 threw {e}") }
            say($"after level=2: lvl={a.level}")
            let k = a.buildingOfChain("castle_keep")
            if (k != null) {
                try { k.level = 1 } catch (e) { say($"keep level=1 threw {e}") }
                say($"keep now {k.levelName}")
            }
        }
        all("C")
        P.turnSeen = ::game.campaign()?.turnNumber ?? -1
        ::ui.events.clear()
        say($"endTurn -> {::ui.endTurn()}")
        P.step = "turn"
        P.ticks = 0
    }
    else if (st == "turn") {
        let t = ::game.campaign()?.turnNumber ?? -1
        if (t != P.turnSeen && P.ticks > 100 && P.ticks % 100 == 0) {
            all("D")
            say($"save -> {::game.save("claude_castle_probe")}")
            P.step = "reload"
            P.ticks = 0
            say($"load -> {::game.load("claude_castle_probe.sav")}")
        }
        else if (t == P.turnSeen && P.ticks % 600 == 0) {
            ::ui.events.clear()
            say($"turn: waiting (canEndTurn={::ui.canEndTurn()}) endTurn -> {::ui.endTurn()}")
        }
    }
    else if (st == "reload" && P.ticks >= 200) {
        all("E")
        say("DONE")
        P.step = "done"
    }
})
