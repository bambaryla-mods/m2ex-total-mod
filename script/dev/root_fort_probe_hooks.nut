// DEV PROBE (2026-11-27, Task 5): why createFort fails for a forest host switched to the Commonwealth.
// Copy to script/ss63/dev_hooks.nut to run; DELETE after testing.

let T = require("ss63.taint")
let D = require("ss63.taint_data")
let U = require("ss63.util")

function say(msg) {
    error($"ss63.rfprobe: {msg}\n")
}

function why(a) {
    local r = null
    try { r = a.fieldConstructionTest(0) } catch (e) { return $"threw {e}" }
    foreach (k, v in ::Enum.FieldConstruction)
        if (v == r)
            return k
    return r
}

let P = { step = "wait", ticks = 0 }

::events.on("campaignTick", function(...) {
    if (::game.localFaction() == null)
        return
    ++P.ticks
    if (P.step != "wait" || P.ticks < 300)
        return
    P.step = "done"
    try {
        let cw = ::game.localFaction()
        let forest = U.factionNamed("forest")
        let plock = ::game.campaign().settlementByName("Plock")
        let Spawn = require("ss63.spawn")
        foreach (spot in [[plock.tileX + 8, plock.tileY + 4], [plock.tileX - 6, plock.tileY - 2]]) {
            let army = Spawn.spawnNear(forest, spot[0], spot[1], "Chieftain Bodyguard",
                { label = $"ss63_rfprobe_{spot[0]}", type = ::Enum.CharacterType.namedCharacter, family = false, radius = 4 })
            Spawn.fill(army, ["Gor Herd", "Ungor Spearmen", "Gor Herd"], 1)
            let ch = army?.leader
            let t = ::stratMap.tile(army.tileX, army.tileY)
            say($"NAMED host {ch?.record?.fullName} at ({army.tileX},{army.tileY}) ground={t?.groundTypeName} test as forest={why(army)}")
            local f0 = null
            try { f0 = ch.createFort() } catch (e) { say($"forest createFort threw {e}") }
            say($"forest createFort as forest -> {f0 != null} walls={f0?.fortificationLevel}")
            if (f0 != null) {
                try { f0.fortificationLevel = -1 } catch (e) { say($"walls threw {e}") }
                say($"walls -1 -> {f0.fortificationLevel} owner={f0.owner?.name} army={f0.army?.unitCount}")
                continue
            }
            army.faction = cw
            say($"after army.faction=cw: army={army.faction?.name} leader={ch?.faction?.name} test={why(army)}")
            local fo = null
            try { fo = ch.createFort() } catch (e) { say($"createFort threw {e}") }
            say($"createFort -> {fo != null} ")
            if (fo == null) {
                // a Commonwealth general on the same tile: does a fort go up there at all?
                for (local a = 0; a < cw.armyCount; ++a) {
                    let g = cw.army(a)?.leader
                    if (g != null && g.settlement == null && g.fort == null && g != ch) {
                        g.relocate(army.tileX + 1, army.tileY)
                        say($"cw general at ({g.x},{g.y}) test={why(g.army)} createFort -> {g.createFort() != null}")
                        break
                    }
                }
            }
        }
    }
    catch (e) {
        say($"threw {e}")
    }
    say("DONE")
})
