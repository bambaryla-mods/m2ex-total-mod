// DEV (2026-12-16): stand the Cut the Root camp at 721,758 (Khorgor) outside his fort, with the guard's own code.
// Console:   script_run mods/SS6.3/script/dev/stuck_turn_evict.nut      Results: "EVICT:" and "ss63.garrison_guard:" lines.
function say(msg) {
    error($"EVICT: {msg}\n")
}
let G = require("ss63.garrison_guard")
let ch = ::game.campaign().findCharacterByLabel("ss63_root_58_24")?.character
let ready = "marchOut" in G
say($"guard has marchOut {ready}, general {ch?.record?.shortName} at {ch?.x},{ch?.y} mp {ch?.movementPoints} in fort {ch?.fort != null}, garrison units {ch?.fort?.army?.unitCount}")
if (ch != null)
    say($"done: {G.marchOut(ch)}, at {ch.x},{ch.y} army units {ch.army?.unitCount} in fort {ch.fort != null}")
