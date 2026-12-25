// DEV (2026-12-16): repair a stuck AI turn whose garrison still has its general attached as commander.
// A general inside a fort normally commands nothing (his bodyguard is a unit of the unled garrison); the AI asserts
// "Found a garrison which has a general" on one that does. This detaches him, for the faction whose turn it is only.
// Run in game from the console while the turn is stuck:   script_run mods/SS6.3/script/dev/stuck_turn_repair.nut
// Results go to system.log.txt as "REPAIR: ...".

function say(msg) {
    error($"REPAIR: {msg}\n")
}

let cur = ::game.campaign().currentFaction
say($"==== faction {cur?.name}")
let bad = []
for (local i = 0; i < (cur?.armyCount ?? 0); ++i) {
    let a = cur.army(i)
    if (a == null || !a.valid || a.isNavy || a.leader == null)
        continue
    if (a.inFort() != null || a.inSettlement() != null)
        bad.append(a)
}
foreach (a in bad) {
    let ch = a.leader
    let name = ch.record?.shortName
    say($"before: army {a.index} at {a.tileX},{a.tileY} leader {name}, bodyguard in army {ch.bodyguard?.army?.index}")
    if (ch.bodyguard?.army?.index != a.index) {
        say("his bodyguard is not in this garrison - left alone")
        continue
    }
    try {
        ch.army = null
    } catch (e) {
        say($"detach refused: {e}")
    }
    say($"after: army valid {a.valid} units {a.unitCount} leader {a.leader?.record?.shortName}, {name} valid {ch.valid} at {ch.x},{ch.y} in fort {ch.fort != null} bodyguard in army {ch.bodyguard?.army?.index}")
}
say($"==== end, {bad.len()} found")
