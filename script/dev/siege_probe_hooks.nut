// DEV PROBE (2026-11-26): a REAL siege battle against a SECONDARY settlement. Start from saves/claude_settle_probe.sav.
//   forest founds Stara_Wola (TOWN, secondary) in rebel Unalakleet, gets walls + a Gor garrison;
//   a commonwealth army with a cannon assaults it -> pre-battle panel (click Fight Battle by hand/automation);
//   in battle: skip deployment, after 15 s lock every forest unit's morale at routing; back on the map log the result.
// Copy to script/ss63/dev_hooks.nut to run; DELETE after testing.

let { abs } = require("math")
let Spawn = require("ss63.spawn")

function say(msg) {
    error($"ss63.siege: {msg}\n")
}

let P = { step = "wait", ticks = 0, bt = 0, routed = false, battleLogged = false }

let fac = @(n) ::game.campaign()?.factionByName(n)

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
    say($"{tag} {n}: count={r.settlementCount} main={r.settlement?.name} regionOwner={::game.regionOwner(r.index)?.name}")
    for (local i = 0; i < r.settlementCount; ++i) {
        let s = r.settlementAt(i)
        say($"{tag}   [{i}] {s?.name} owner={s?.owner?.name} minor={s?.isMinorSettlement} lvl={s?.level} walls={s?.fortificationLevel} pop={s?.population} garrison={s?.army?.unitCount} sieges={s?.siegeCount}")
    }
}

function stara() {
    let r = regionNamed("Unalakleet_Province")
    for (local i = 0; i < r.settlementCount; ++i)
        if (r.settlementAt(i)?.name == "Stara_Wola")
            return r.settlementAt(i)
    return null
}

foreach (ev in ["GeneralCaptureSettlement", "OccupySettlement", "SackSettlement", "PostBattle", "PreBattlePanelOpen"]) {
    let name = ev
    ::events.on(name, function(e) {
        local s = ""
        foreach (k in ["settlement", "faction", "targetFaction", "character"])
            try { let v = e?[k]; if (v != null) s += $" {k}={v?.name ?? v?.fullName}" } catch (_e) {}
        say($"EVENT {name}:{s}")
    })
}
::events.on("selectWorldpkgdesc", function(...) {
    local s = ""
    foreach (a in vargv)
        s += $" [{a}]"
    say($"EVENT selectWorldpkgdesc{s}")
    return null
})
::events.on("fortificationLevel", function(...) {
    local s = ""
    foreach (a in vargv)
        s += $" [{a}]"
    say($"EVENT fortificationLevel{s}")
    return null
})

function setup() {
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
                s = f.foundSettlement(t.x, t.y, "Stara_Wola", ::Enum.SettlementLevel.town, false, true)
            }
    say($"forest founded {s?.name} lvl={s?.level} at ({s?.tileX},{s?.tileY})")
    if (s == null)
        return false
    foreach (b in ["wooden_wall", "wooden_pallisade"]) {
        let made = s.createBuilding(b)
        say($"createBuilding({b}) -> {made?.name} walls now {s.fortificationLevel}")
        if (made != null)
            break
    }
    let g = s.createGarrisonArmy()
    foreach (u in ["Chieftain Bodyguard", "Gor Herd", "Gor Herd", "Gor Shieldbearers"])
        g?.createUnit(u, 0, 0, 0, -1)
    say($"garrison {g?.unitCount} units")
    descRegion("setup", "Unalakleet_Province")
    ::game.camera.jumpTo(s.tileX, s.tileY)
    let pa = Spawn.spawnNear(fac("commonwealth"), s.tileX + 2, s.tileY + 2, "European Sword Militia", { label = "probe_cw", radius = 5, exp = 3 })
    if (pa != null)
        Spawn.fill(pa, ["European Sword Militia", "European Sword Militia", "European Sword Militia", "European Sword Militia",
            "Polonus Cannon", "Polonus Cannon"], 3)
    say($"player army {pa?.unitCount} units; canAssault={pa?.canAssault(s)} canBesiege={pa?.canBesiege(s)}")
    if (pa == null)
        return false
    let ok = pa.besiegeSettlement(s, true)
    say($"besiegeSettlement(assault) -> {ok}")
    if (!ok)
        say($"besiegeSettlement(siege) -> {pa.besiegeSettlement(s, false)}")
    return true
}

::events.on("campaignTick", function(...) {
    if (::game.localFaction() == null)
        return
    ++P.ticks
    if (P.step == "wait" && P.ticks >= 200) {
        P.step = setup() ? "prebattle" : "done"
        P.ticks = 0
    }
    else if (P.step == "prebattle" && P.ticks % 300 == 0) {
        say($"PREBATTLE? tick {P.ticks} canEndTurn={::ui.canEndTurn()}")
        descRegion("waiting", "Unalakleet_Province")
    }
    else if (P.step == "after" && P.ticks % 300 == 0) {
        say($"POST tick {P.ticks} canEndTurn={::ui.canEndTurn()}")
        descRegion("after", "Unalakleet_Province")
        if (stara()?.owner?.name == "commonwealth") {
            say("DONE")
            P.step = "done"
        }
    }
})

::events.on("battleTick", function(...) {
    let b = ::battle.current()
    if (b == null)
        return
    P.step = "after"
    P.ticks = 0
    ++P.bt
    if (!P.battleLogged) {
        P.battleLogged = true
        let res = b.residence()
        say($"BATTLE phase={b.phase} residence={res} sides={b.sideCount}")
    }
    if (b.phase == 3 || b.phase == 4) {
        b.phase = b.phase + 1
        say($"phase -> {b.phase}")
        return
    }
    if (b.phase != 5 || P.bt % 120 != 0)
        return
    let str = ::battle.sideStrength(0)
    say($"t={b.secondsPassed} strength {str?.deployed}/{str?.remaining} vs {str?.enemyDeployed}/{str?.enemyRemaining}")
    if (b.secondsPassed < 15)
        return
    for (local i = 0; i < b.sideCount; ++i) {
        let side = b.side(i)
        if (side == null)
            continue
        for (local j = 0; j < side.armyCount; ++j) {
            let a = side.armySlot(j)?.army
            if (a?.faction?.name != "forest")
                continue
            for (local k = 0; k < a.unitCount; ++k)
                a.unit(k).morale = 6
            if (!P.routed)
                say($"routed {a.unitCount} forest units (side {i})")
            P.routed = true
        }
    }
})
