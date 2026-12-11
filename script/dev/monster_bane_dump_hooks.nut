// TEMP (2026-12-01): dump monster_bane's bonuses at the main menu. Copy to script/ss63/dev_hooks.nut; DELETE after.
let MB = require("ss63.monster_bane")
::events.on("gameInit", function(...) {
    error($"MONBANE applied={MB.isApplied()}\n")
    MB.dump()
    foreach (n in ["Minotaurs", "Mountain Trolls", "Chieftain Bodyguard", "me_trolls_of_the_white_hand", "me_blue_crag_troll_hurlers"])
        error($"MONBANE monster {n} cat={::units.get(n)?.category}\n")
    error("MONBANE DUMPDONE\n")
})
