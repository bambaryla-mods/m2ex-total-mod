// DEV (2026-11-22): accept a fake Officers' Commissions motion at size 2 (Polonus carried, Burgher runner-up, price tax),
// then select one new officer and centre the camera, for a screenshot. Copy to script/ss63/dev_hooks.nut, delete after.
let U = require("ss63.util")
local step = 0
local wait = 0
local before = {}
function labels(f) {
    let out = {}
    for (local a = 0; a < f.armyCount; ++a)
        if (f.army(a)?.leader != null)
            out[f.army(a).leader.record.label] <- f.army(a)
    return out
}
::events.on("campaignTick", function(...) {
    let c = ::game.campaign()
    if (step >= 2 || c == null || !U.mapUp() || c.currentFaction?.id != ::game.localFaction()?.id || !::ui.canEndTurn())
        return
    try {
        let f = U.factionNamed("commonwealth")
        if (step == 0) {
            if (++wait < 60)
                return
            let S = require("ss63.sejm")
            let A = f.capital
            local B = null
            for (local i = 0; i < f.settlementCount; ++i)
                if (f.settlement(i).name != A.name)
                    B = f.settlement(i)
            ::persistent.schools.prov[::stratMap.region(A.regionId).name] <- { s = "polonus", done = true }
            ::persistent.schools.prov[::stratMap.region(B.regionId).name] <- { s = "burgher", done = true }
            require("ss63.schools").applyHidden()
            let now = c.turnNumber
            let v = S.voters()
            ::persistent.sejm.motion = { boon = "generals", raised = now - 2, halves = [v],
                votes = { [v[0]] = { yes = true, p = 1.0, school = "polonus" } },
                state = "terms", decider = "polonus", maxSize = 2, termsUntil = now + 2, price = "tax" }
            before = labels(f)
            error($"OFFUI: accept -> {S.accept(2)}\n")
            step = 1
            wait = 0
            return
        }
        if (++wait < 20)
            return
        step = 2
        local first = null
        foreach (lbl, ar in labels(f))
            if (!(lbl in before)) {
                error($"OFFUI: new officer {ar.leader.record.displayName} at {ar.tileX},{ar.tileY} traits {ar.leader.record.traitCount}\n")
                first = first ?? ar
            }
        if (first != null) {
            ::game.camera.moveTo(first.tileX, first.tileY)
            first.leader.select()
        }
        error("OFFUI: === DONE\n")
    }
    catch (e) {
        step = 2
        error($"OFFUI: ERROR {e}\n")
        error("OFFUI: === DONE\n")
    }
})
