// DEV PROBE (2026-11-22), Task 3 step 1: does a non-family named character spawned with an empty name get a name, and
// does cw_generals school + name him? One Native, one Polonus. Copy to script/ss63/dev_hooks.nut, autoload_test.lua, delete.
function say(msg) {
    error($"OFFPROBE: {msg}\n")
}
let U = require("ss63.util")
local done = false

function spawnOne(f, town, tag) {
    let Sp = require("ss63.spawn")
    let army = Sp.spawnNear(f, town.tileX, town.tileY, "Volunteer Infantry BG",
        { type = ::Enum.CharacterType.namedCharacter, family = false, age = 30, radius = 4 })
    if (army == null) {
        say($"{tag}: spawn failed")
        return null
    }
    let ch = army.leader
    let rec = ch.record
    say($"{tag}: spawned at {army.tileX},{army.tileY} units={army.unitCount} short='{rec.shortName}' display='{rec.displayName}' family={rec.isFamilyMember} age={rec.age}")
    try { require("ss63.cw_generals").scan() } catch (e) { say($"{tag}: scan threw {e}") }
    say($"{tag}: after scan short='{rec.shortName}' display='{rec.displayName}' school={require("ss63.cw_generals").schoolOf(rec)}")
    say($"{tag}: addTrait GoodCavalryGeneral 2 -> {rec.addTrait("GoodCavalryGeneral", 2)} level {rec.traitLevel("GoodCavalryGeneral")}; traits={rec.traitCount}")
    return ch
}

::events.on("campaignTick", function(...) {
    let c = ::game.campaign()
    if (done || c == null || !U.mapUp() || c.currentFaction?.id != ::game.localFaction()?.id || !::ui.canEndTurn())
        return
    done = true
    try {
        let f = U.factionNamed("commonwealth")
        let A = f.capital
        let prov = ::stratMap.region(A.regionId).name
        let sch = ::persistent.schools.prov
        sch[prov] <- { s = "native", done = true }
        require("ss63.schools").applyHidden()
        let a = spawnOne(f, A, "native")
        sch[prov] <- { s = "polonus", done = true }
        require("ss63.schools").applyHidden()
        let b = spawnOne(f, A, "polonus")
        foreach (ch in [a, b])
            if (ch != null)
                ch.kill()
    }
    catch (e) {
        say($"ERROR {e}")
    }
    say("=== DONE")
})
