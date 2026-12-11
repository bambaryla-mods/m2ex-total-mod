// DEV TEST (2026-11-27): on a NEW campaign, the undead's cold/mountain settlements start with Draugr garrisons
// (start_garrison_overrides via tw_build/draugr_garrisons.py). Copy to script/ss63/dev_hooks.nut; DELETE after testing.
function say(msg) {
    error($"ss63.twp3g: {msg}\n")
}
let P = { done = false, ticks = 0 }
let SETTS = ["Bamyan", "Faizabad", "Firozkoh", "Ghazni", "Gilgit", "Kabul", "Srinagar", "Thanesar", "Pueblo_Bonito"]

::events.on("campaignTick", function(...) {
    if (P.done || ::game.localFaction() == null || ++P.ticks < 400)
        return
    P.done = true
    local ok = 0
    foreach (n in SETTS) {
        let s = ::game.campaign().settlementByName(n)
        let a = s?.army
        let types = []
        for (local i = 0; i < (a?.unitCount ?? 0); ++i)
            types.append(a.unit(i)?.type?.name ?? "?")
        let dr = types.filter(@(t) t.indexof("tw_draugr") == 0).len()
        if (dr > 0)
            ok++
        say($"{n} owner {s?.owner?.name}: {dr} Draugr of {types.len()}: {", ".join(types)}")
    }
    say($"{ok == SETTS.len() ? "PASS" : "FAIL"} {ok}/{SETTS.len()} settlements hold Draugr. DONE")
})
