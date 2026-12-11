// DEV TEST (2026-11-30): the bodyguard window opens for an unsworn general (captains included) and he can swear there.
// Copy to script/ss63/dev_hooks.nut; DELETE after testing.
let A = require("ss63.allegiance")
function say(msg) {
    error($"ss63.allgt: {msg}\n")
}
function check(ok, name, detail = "") {
    say($"{ok ? "PASS" : "FAIL"} {name} {detail}")
}
local n = 0
local who = null
::events.on("campaignTick", function(...) {
    if (::game.localFaction() == null || !(::persistent?.allegiance?.migrated ?? false))
        return
    n++
    try {
        let B = require("ss63.bodyguards")
        if (n == 300) {
            try { require("ss63.research_window").closeWindow() } catch (_e) {}
            let us = A.unsworn()
            if (us.len() == 0) {
                say("SKIP window.unsworn (nobody unsworn)")
                n = 2000
                return
            }
            who = us[0]
            say($"unsworn {us[0].rec.displayName}: bodyguard {us[0].ch.bodyguard?.type?.name}")
            B.openFor(who.label)
            check(B.isOpen(), "window.unsworn_opens")
            let m = B.buildModel(who.ch, null)
            check(m.offered.len() == 16 && m.sworn == null, "window.unsworn_all_lines", $"{m.offered.len()}")
            say("STAGE window_unsworn")
        }
        else if (n == 900 && who != null) {
            let err = B.swearOnly(who.ch, "britonus")
            check((who.ch.bodyguard == null) == (err != null) && (err != null || A.allegianceOf(who.rec) == "Britonus"), "window.swear_or_refuse_captain", $"err={err} now '{who.rec.displayName}'")
            B.closeWindow()
            B.openFor(who.label)
            let m = B.buildModel(who.ch, null)
            check(m.offered.len() == 3, "window.sworn_lines", $"{m.offered.len()}")
            say("STAGE window_sworn2")
        }
        else if (n == 1500)
            say("DONE")
    }
    catch (e) {
        say($"FAIL exception: {e}")
        say("DONE")
        n = 2000
    }
})
