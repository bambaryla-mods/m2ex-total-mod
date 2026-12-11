// DEV TEST (2026-11-27, plan docs/superpowers/plans/2026-11-27-castle-placement-rework.md Task 2):
// automatic castles only in nation provinces, at castle_sites.py's site. On saves/claude_test.sav (commonwealth turn 1).
// Copy to script/ss63/dev_hooks.nut to run; DELETE after testing.

let C = require("ss63.castles")

function say(msg) {
    error($"ss63.crework: {msg}\n")
}

function check(tag, ok, info = "") {
    say($"{ok ? "PASS" : "FAIL"} {tag} {info}")
}

let abs = @(v) v < 0 ? -v : v
let P = { step = "wait", ticks = 0 }
const OTHER = "Curland_Province"   // rebel, not in a nation region

function near(s, x, y) {
    return s != null && abs(s.tileX - x) <= 3 && abs(s.tileY - y) <= 3
}

::events.on("campaignTick", function(...) {
    if (::game.localFaction() == null)
        return
    ++P.ticks
    if (P.step != "wait" || P.ticks < 250)
        return
    P.step = "done"
    try {
        check("isNationProv", ("isNationProv" in C) && C.isNationProv("Kassa_Province") && !C.isNationProv(OTHER))
        check("arm non-nation", C.arm(OTHER, 1, 1, "slave") == false, $"due={C.S().due?[OTHER]?.turn}")
        check("rise non-nation", C.rise(OTHER, "slave") == null)
        let k = C.rise("Kassa_Province", "slave")
        check("kassa at site", near(k, 885, 719), $"{k?.name} at ({k?.tileX},{k?.tileY})")
        let t = C.rise("Tbilisi_Province", "slave")
        check("tbilisi at site", near(t, 1200, 632), $"{t?.name} at ({t?.tileX},{t?.tileY})")
        check("migration armed", ("Thorn_Province" in C.S().due) && ("Gdansk_Province" in C.S().due))
    }
    catch (e) {
        say($"FAIL threw {e}")
    }
    say("DONE")
})
