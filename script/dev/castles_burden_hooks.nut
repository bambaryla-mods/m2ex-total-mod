// DEV TEST (2026-11-26, user follow-up) on saves/claude_test.sav: castles are a burden, "Castle of X" names, and the
// Commonwealth's culture on castles it takes.
//   a forest castle rises in Thorn_Province (lvl 1) and Gdansk_Province (lvl 3); both handed to the commonwealth;
//   culture converted; after an end turn: each castle's stats (income components) vs the main town's.
// Copy to script/ss63/dev_hooks.nut to run; DELETE after testing.

let C = require("ss63.castles")

function say(msg) {
    error($"ss63.tburden: {msg}\n")
}
function check(tag, ok, info = "") {
    say($"{ok ? "PASS" : "FAIL"} {tag} {info}")
}

let P = { step = "wait", ticks = 0, turnSeen = -1 }

function money(tag, s) {
    let st = s?.stats()
    if (st == null) {
        say($"{tag}: no stats")
        return
    }
    local line = ""
    foreach (k, v in st)
        if (typeof v != "table" && typeof v != "array" && (k.tolower().indexof("income") != null || k.tolower().indexof("tax") != null
            || k.tolower().indexof("farm") != null || k.tolower().indexof("trade") != null || k.tolower().indexof("min") != null
            || k.tolower().indexof("expend") != null))
            line += $" {k}={v}"
    say($"{tag} {s.name}:{line}")
}

::events.on("campaignTick", function(...) {
    let cw = ::game.localFaction()
    if (cw == null)
        return
    ++P.ticks
    if (P.step == "wait" && P.ticks >= 250) {
        foreach (p in ["Thorn_Province", "Gdansk_Province"]) {
            C.S().due.$rawdelete(p)
            let c = C.rise(p, "forest")
            say($"{p}: {c?.name} disp={c?.displayName} plan={c?.planFactionId} owner={c?.owner?.name}")
            say($"changeOwner -> {c?.changeOwner(cw, true)}")
        }
        C.convertCulture()
        require("ss63.city_names").refresh()
        foreach (p in ["Thorn_Province", "Gdansk_Province"]) {
            let c = C.castleOf(p)
            check($"culture {p}", c?.planFactionId == cw.id, $"plan={c?.planFactionId} cw={cw.id}")
            check($"name {p}", (c?.displayName ?? "").indexof("Castle of ") == 0, c?.displayName)
        }
        money("before castle", C.castleOf("Thorn_Province"))
        money("before main", ::stratMap.findRegion("Thorn_Province").settlement)
        say($"multipliers: ownFaction={::stratMap.secondarySettlements.incomeOwnFaction()} base={::stratMap.secondarySettlements.incomeBase()}")
        P.money0 <- cw.money
        P.turnSeen = ::game.campaign().turnNumber
        ::ui.events.clear()
        say($"endTurn -> {::ui.endTurn()}")
        P.step = "turn"
        P.ticks = 0
    }
    else if (P.step == "turn") {
        let t = ::game.campaign()?.turnNumber ?? -1
        if (t != P.turnSeen && P.ticks > 200 && P.ticks % 200 == 0) {
            foreach (p in ["Thorn_Province", "Gdansk_Province"]) {
                let c = C.castleOf(p)
                money($"after castle lvl{c?.level}", c)
                let net = c?.stats()?.netIncome ?? 0
                check($"burden {p}", net < 0, $"netIncome={net}")
            }
            money("after main", ::stratMap.findRegion("Thorn_Province").settlement)
            say("DONE")
            P.step = "done"
        }
        else if (t == P.turnSeen && P.ticks % 600 == 0) {
            ::ui.events.clear()
            say($"waiting (canEndTurn={::ui.canEndTurn()}) endTurn -> {::ui.endTurn()}")
        }
    }
})
