// DEV TEST (2026-12-04, start randomizer plan Task 4). Copy to script/ss63/dev_hooks.nut, launch, choose an option in
// the front-end panel, start a NEW campaign. Logs at error level:
//   "SPT choice mode=<m> index=<i> seed=<s>"   the counters the Lua panel handed over (null = panel not loaded)
//   "SPT move <mode> <region> refused=<...>"   what start_move made of them
//   "SPT map Thorn=<owner> capital=<name>"     once the map is up
let U = require("ss63.util")
let SM = require("ss63.start_move")

function P(msg) { error($"SPT {msg}\n") }
function counter(name) {
    try { return ::game.eventCounter(name) } catch (_e) { return "ERR" }
}

// registered after start_move's own newGameLoaded handler (dev_hooks loads last), so the move has run
::events.on("newGameLoaded", function(...) {
    P($"choice mode={counter("ss63_start_mode")} index={counter("ss63_start_index")} seed={counter("ss63_start_seed")}")
    let st = SM.state()
    P($"move {st.mode} {st.region} capital={st.capital} refused={st.refused}")
})

local reported = false
::events.on("campaignTick", function(...) {
    if (reported || !U.mapUp())
        return
    reported = true
    let cw = U.factionNamed("commonwealth")
    let thorn = ::game.campaign().settlementByName("Thorn")
    P($"map Thorn={thorn?.owner?.name} capital={cw?.capital?.name} leader={cw?.leader?.character?.x},{cw?.leader?.character?.y}")
})
::events.on("unloadCampaign", function(...) { reported = false })
