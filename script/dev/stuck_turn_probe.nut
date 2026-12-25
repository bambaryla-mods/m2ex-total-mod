// DEV (2026-12-16): what a stuck AI turn looks like from the inside. READ ONLY, changes nothing.
// Run in game from the console while the turn is stuck:   script_run mods/SS6.3/script/dev/stuck_turn_probe.nut
// Results go to system.log.txt as "STUCK: ...". Run it twice, a few seconds apart: what differs is still moving.

function say(msg) {
    error($"STUCK: {msg}\n")
}

function read(fn) {
    try { return fn() } catch (e) { return $"ERR({e})" }
}

function who(ch) {
    if (ch == null)
        return "-"
    return read(@() $"{ch.record?.shortName ?? "?"}/{ch.record?.label ?? ""}#{ch.index}")
}

function place(a) {
    let s = read(@() a.inSettlement()?.name)
    let f = read(@() a.inFort() != null)
    return s != null ? $"IN {s}" : (f == true ? "IN FORT" : "field")
}

function armyLine(a) {
    if (a == null)
        return "no army"
    return read(@() $"army#{a.index} {a.faction?.name} at {a.tileX},{a.tileY} {place(a)} units {a.unitCount} navy {a.isNavy} leader {who(a.leader)} inBattle {a.inBattle} outcome {a.battleOutcome} finished {a.battleFinished} besieging {a.besiegedSettlement?.name ?? (a.besiegedFort != null ? "fort" : "-")} aboard {a.transportingNavy != null}")
}

function busy(a) {
    return read(@() a.inBattle || a.battleFinished || (a.battleOutcome ?? 0) != 0) == true
}

let C = ::game.campaign()
let cur = C.currentFaction
say($"==== turn {C.turnNumber} faction {cur?.name} slot {C.factionTurnIndex} tick {C.tickCount} paused {C.isPaused} battle.current {::battle.current() != null}")

// 1. everybody: stacks the game still counts as fighting, and garrisons that carry a general
for (local fi = 0; fi < C.factionCount; ++fi) {
    let f = C.factionByOrder(fi)
    if (f == null)
        continue
    for (local i = 0; i < f.armyCount; ++i) {
        let a = f.army(i)
        if (a == null || !a.valid)
            continue
        if (busy(a))
            say($"BUSY {armyLine(a)}")
        if (place(a) != "field" && a.leader != null)
            say($"GARRISON WITH GENERAL {armyLine(a)}")
    }
}

// 2. the faction whose turn it is, in full
if (cur != null) {
    for (local i = 0; i < cur.armyCount; ++i)
        say($"A {armyLine(cur.army(i))}")
    for (local i = 0; i < cur.characterCount; ++i) {
        let ch = cur.character(i)
        if (ch == null)
            continue
        say(read(@() $"C {who(ch)} {ch.typeName} at {ch.x},{ch.y} action {ch.actionState} mp {ch.movementPoints} canMove {ch.canMove()} dying {ch.markedForDeath} sett {ch.settlement?.name ?? "-"} fort {ch.fort != null} army {ch.army != null ? ch.army.index : "-"} bodyguardArmy {ch.bodyguard?.army != null ? ch.bodyguard.army.index : "-"} visiting {ch.visitingArmy != null ? ch.visitingArmy.index : "-"}"))
    }
    for (local i = 0; i < cur.settlementCount; ++i) {
        let s = cur.settlement(i)
        if (s == null)
            continue
        say(read(@() $"S {s.name} at {s.tileX},{s.tileY} sieges {s.siegeCount} governor {who(s.governor)} garrison {s.army != null ? s.army.index : "-"} leader {who(s.army?.leader)}"))
    }
}
say("==== end")
