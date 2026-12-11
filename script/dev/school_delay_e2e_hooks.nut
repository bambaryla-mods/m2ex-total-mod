// DEV TEST (2026-11-22): spawn a general in a Polonus town, end real turns, log when he is schooled. Logs DELAYE2E:.
let U = require("ss63.util")
let T = { step = "start", start = -1, rec = null, name = "", lastEnded = -1, tries = 0 }
function say(msg) { error($"DELAYE2E: {msg}\n") }
::events.on("campaignTick", function(...) {
    let c = ::game.campaign()
    if (T.step == "done" || c == null || !U.mapUp() || c.currentFaction?.id != ::game.localFaction()?.id || !::ui.canEndTurn())
        return
    try {
        let G = require("ss63.cw_generals")
        if (T.step == "start") {
            let f = U.factionNamed("commonwealth")
            ::persistent.schools.prov[::stratMap.region(f.capital.regionId).name] <- { s = "polonus", done = true }
            require("ss63.schools").applyHidden()
            let army = require("ss63.spawn").spawnNear(f, f.capital.tileX, f.capital.tileY, "Volunteer Infantry BG",
                { type = ::Enum.CharacterType.namedCharacter, family = false, age = 30, radius = 4 })
            T.rec = army.leader.record
            T.start = c.turnNumber
            G.scan()
            say($"turn {c.turnNumber}: spawned {T.rec.displayName}, school {G.schoolOf(T.rec)}")
            T.step = "wait"
        }
        else if (c.turnNumber > T.start + 2 - (T.step == "wait2" ? 0 : 0) && T.step == "check") {
            T.step = "done"
            say($"turn {c.turnNumber}: {T.rec.displayName}, school {G.schoolOf(T.rec)}")
            say("=== DONE")
            return
        }
        if (T.step == "wait") {
            if (T.lastEnded != c.turnNumber && c.turnNumber > T.start)
                say($"turn {c.turnNumber}: {T.rec.displayName}, school {G.schoolOf(T.rec)}")
            if (c.turnNumber >= T.start + 2) {
                T.step = "done"
                say("=== DONE")
                return
            }
            T.lastEnded = c.turnNumber
            if (++T.tries % 30 != 1)
                return             // retry about twice a second: a waiting letter refuses the end of turn
            try { ::ui.events.clear() } catch (_e) {}
            try { ::ui.endTurn() } catch (_e) {}
        }
    }
    catch (e) {
        T.step = "done"
        say($"ERROR {e}")
        say("=== DONE")
    }
})
