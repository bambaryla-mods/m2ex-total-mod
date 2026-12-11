// DEV TEST (2026-11-21) for the Research window, Task 4: establishes two schools, makes an offer, then accepts it after
// ~25 s so both faces can be screenshotted. Copy to script/ss63/dev_hooks.nut; delete after.
function say(msg) {
    error($"RESUI: {msg}\n")
}
let U = require("ss63.util")
local ticks = 0
local stage = 0
::events.on("campaignTick", function(...) {
    let c = ::game.campaign()
    if (stage >= 2 || c == null || !U.mapUp() || c.currentFaction?.id != ::game.localFaction()?.id || !::ui.canEndTurn())
        return
    ticks++
    try {
        if (stage == 0 && ticks > 60) {
            let f = U.factionNamed("commonwealth")
            let sch = ::persistent.schools
            for (local i = 0; i < f.settlementCount; ++i) {
                let s = f.settlement(i)
                sch.prov[::stratMap.region(s.regionId).name] <- { s = i == 0 ? "polonus" : "burgher", done = true }
            }
            require("ss63.schools").applyHidden()
            ::persistent.research <- { steps = {}, offer = null, active = null, ledger = [] }
            say($"offer -> {require("ss63.research").offerNow()}")
            stage = 1
            ticks = 0
            say("=== OFFER UP")
        }
        else if (stage == 1 && ticks > 1500) {
            let R = require("ss63.research")
            let id = R.view().offer.cards[0].id
            say($"accept {id} -> {R.accept(id)}")
            stage = 2
            say("=== ACCEPTED")
        }
    }
    catch (e) {
        say($"ERROR {e}")
        stage = 2
    }
})
