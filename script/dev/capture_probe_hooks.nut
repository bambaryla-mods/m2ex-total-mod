// DEV PROBE (2026-11-26): capturing SECONDARY settlements. Start from saves/claude_settle_probe.sav
// (commonwealth turn 1; Nowa_Wola = player secondary in rebel Yukon_Province).
//   A  forest army assaults Yukon (rebel MAIN, 2 units) while Nowa_Wola (player secondary) stands in the region
//   B  forest army walks into Nowa_Wola (no garrison)
//   C  forest founds Stara_Wola (secondary) in Unalakleet; a commonwealth army takes it (player capture choice)
//   then save claude_capture_probe, load it, end one turn, log each time.
// Copy to script/ss63/dev_hooks.nut to run; DELETE after testing.

let { abs } = require("math")
let Spawn = require("ss63.spawn")

function say(msg) {
    error($"ss63.capture: {msg}\n")
}

let P = { step = "wait", ticks = 0, staraXY = null, turnSeen = -1 }

let fac = @(n) ::game.campaign()?.factionByName(n)

function regionNamed(n) {
    for (local i = 0; i < ::stratMap.regionCount(); ++i) {
        let r = ::stratMap.region(i)
        if (r?.name == n)
            return r
    }
    return null
}

function settIn(rn, sn) {
    let r = regionNamed(rn)
    if (r == null)
        return null
    for (local i = 0; i < r.settlementCount; ++i)
        if (r.settlementAt(i)?.name == sn)
            return r.settlementAt(i)
    return null
}

function descRegion(tag, n) {
    let r = regionNamed(n)
    let own = ::game.regionOwner(r.index)
    say($"{tag} {n}: count={r.settlementCount} main={r.settlement?.name} regionOwner={own?.name}")
    for (local i = 0; i < r.settlementCount; ++i) {
        let s = r.settlementAt(i)
        let a = s?.army
        say($"{tag}   [{i}] {s?.name} owner={s?.owner?.name} minor={s?.isMinorSettlement} pop={s?.population} garrison={a?.unitCount} gen={a?.character?.fullName} lvl={s?.level}")
    }
}

function state(tag) {
    descRegion(tag, "Yukon_Province")
    descRegion(tag, "Unalakleet_Province")
    say($"{tag} setts: commonwealth={fac("commonwealth")?.settlementCount} forest={fac("forest")?.settlementCount}")
}

function payload(e) {
    local out = ""
    foreach (k in ["settlement", "faction", "character", "targetFaction", "targetSettlement"]) {
        try {
            let v = e?[k]
            if (v != null)
                out += $" {k}={v?.name ?? v?.fullName}"
        }
        catch (_e) {}
    }
    return out
}
foreach (ev in ["OccupySettlement", "SackSettlement", "ExterminatePopulation", "GeneralCaptureSettlement", "CitySacked"]) {
    let name = ev
    ::events.on(name, function(e) {
        say($"EVENT {name}:{payload(e)}")
    })
}
::events.on("turnChanged", function(...) {
    say($"EVENT turnChanged {vargv.len() > 0 ? vargv[0] : "?"}")
})

function beasts(x, y, label) {
    let f = fac("forest")
    let a = Spawn.spawnNear(f, x, y, "Chieftain Bodyguard", { label, exp = 2, radius = 5 })
    if (a != null)
        Spawn.fill(a, ["Gor Herd", "Gor Herd", "Gor Herd", "Gor Herd", "Minotaurs", "Minotaurs", "Minotaurs"], 2)
    say($"spawned forest {label}: {a?.unitCount} units at ({a?.character?.tileX},{a?.character?.tileY})")
    return a
}

function attack(a, s, tag) {
    if (a == null || s == null) {
        say($"{tag}: missing army or settlement")
        return
    }
    say($"{tag}: canAssault={a.canAssault(s)} canBesiege={a.canBesiege(s)} besiegeSettlement(assault) -> {a.besiegeSettlement(s, true)}")
}

// wait until settlement `sn` in `rn` is no longer owned by `was`, or time out
function waitOwner(rn, sn, was, limit, tag, next) {
    let s = settIn(rn, sn)
    if (s != null && s.owner?.name != was) {
        say($"{tag}: {sn} now owned by {s.owner?.name} after {P.ticks} ticks")
        state(tag)
        P.ticks = 0
        P.step = next
    }
    else if (s == null) {
        say($"{tag}: {sn} GONE after {P.ticks} ticks")
        state(tag)
        P.ticks = 0
        P.step = next
    }
    else if (P.ticks % 300 == 0) {
        say($"{tag}: still {was} at tick {P.ticks} (canEndTurn={::ui.canEndTurn()})")
        if (P.ticks >= limit) {
            say($"{tag}: TIMEOUT")
            state(tag)
            P.ticks = 0
            P.step = next
        }
    }
}

function tick(...) {
    if (::game.localFaction() == null)
        return
    ++P.ticks
    let st = P.step
    if (st == "wait") {
        if (P.ticks < 200)
            return
        state("start")
        let y = settIn("Yukon_Province", "Yukon")
        ::game.camera.jumpTo(y.tileX, y.tileY)
        attack(beasts(y.tileX + 2, y.tileY + 2, "probe_beasts_a"), y, "A")
        P.ticks = 0
        P.step = "A"
    }
    else if (st == "A")
        waitOwner("Yukon_Province", "Yukon", "slave", 2400, "A", "B0")
    else if (st == "B0") {
        if (P.ticks < 120)
            return
        let n = settIn("Yukon_Province", "Nowa_Wola")
        ::game.camera.jumpTo(n.tileX, n.tileY)
        attack(beasts(n.tileX - 2, n.tileY - 2, "probe_beasts_b"), n, "B")
        P.ticks = 0
        P.step = "B"
    }
    else if (st == "B")
        waitOwner("Yukon_Province", "Nowa_Wola", "commonwealth", 2400, "B", "C0")
    else if (st == "C0") {
        if (P.ticks < 120)
            return
        let r = regionNamed("Unalakleet_Province")
        let m = r.settlement
        let f = fac("forest")
        local s = null
        for (local rad = 3; rad <= 7 && s == null; ++rad)
            for (local dx = -rad; dx <= rad && s == null; ++dx)
                for (local dy = -rad; dy <= rad && s == null; ++dy) {
                    if (abs(dx) != rad && abs(dy) != rad)
                        continue
                    let t = ::stratMap.tile(m.tileX + dx, m.tileY + dy)
                    if (t == null || t.regionId != r.index || !t.isLand || t.isImpassable || t.hasSettlement || t.hasArmy
                        || t.hasWatchtower || t.characterCount > 0)
                        continue
                    s = f.foundSettlement(t.x, t.y, "Stara_Wola", ::Enum.SettlementLevel.village, false, true)
                }
        say($"C: forest founded {s?.name} at ({s?.tileX},{s?.tileY})")
        if (s == null) {
            P.step = "save"
            return
        }
        descRegion("C0", "Unalakleet_Province")
        ::game.camera.jumpTo(s.tileX, s.tileY)
        let pa = Spawn.spawnNear(fac("commonwealth"), s.tileX + 2, s.tileY + 2, "European Sword Militia", { label = "probe_cw", radius = 5 })
        if (pa != null)
            Spawn.fill(pa, ["European Sword Militia", "European Sword Militia", "European Sword Militia"], 0)
        say($"C: player army {pa?.unitCount} units at ({pa?.character?.tileX},{pa?.character?.tileY})")
        attack(pa, s, "C")
        P.ticks = 0
        P.step = "C"
    }
    else if (st == "C") {
        if (P.ticks == 400)
            say("C_SHOT")
        waitOwner("Unalakleet_Province", "Stara_Wola", "forest", 3600, "C", "save")
    }
    else if (st == "save") {
        if (P.ticks < 200)
            return
        say($"save -> {::game.save("claude_capture_probe")}")
        P.step = "reload"
        P.ticks = 0
        say($"load -> {::game.load("claude_capture_probe.sav")}")
    }
    else if (st == "reload") {
        if (P.ticks < 200)
            return
        state("reloaded")
        P.turnSeen = ::game.campaign()?.turnNumber ?? -1
        say($"endTurn (turn {P.turnSeen}, canEndTurn={::ui.canEndTurn()}) -> {::ui.endTurn()}")
        P.ticks = 0
        P.step = "turn"
    }
    else if (st == "turn") {
        let t = ::game.campaign()?.turnNumber ?? -1
        if (t != P.turnSeen && P.ticks > 100) {
            if (P.ticks % 200 != 0)
                return
            state("next-turn")
            say("DONE")
            P.step = "done"
        }
        else if (P.ticks % 600 == 0)
            say($"turn: waiting (turn {t}, canEndTurn={::ui.canEndTurn()}, endTurn -> {::ui.endTurn()})")
    }
}

::events.on("campaignTick", tick)
