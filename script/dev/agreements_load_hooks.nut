// DEV (2026-12-14): prints the agreements of a loaded save (save/load check, plan Task 7 Step 3).
let U = require("ss63.util")
local t = 0
::events.on("campaignTick", function(...) {
    if (t < 0 || ::game.campaign() == null || !U.mapUp() || ++t < 200)
        return
    t = -1
    let L = require("ss63.legion_agreements")
    let l = L.list().map(@(e) $"{e.nationId}@{e.regionId}:{e.state}")
    let hq = require("ss63.castles").headquartersOf("Krakow")
    let r = ::stratMap.findRegion("Krakow_Province")
    error($"AGR: LOADED turn {::game.campaign().turnNumber} open {L.openCount()} list [{", ".join(l)}] hq {hq.state} {hq.prov} due {require("ss63.castles").S().due?[hq.prov]?.turn} tag {r.hasHiddenResource("prot_lithuania")}\n")
    error("AGR: === DONE\n")
})
