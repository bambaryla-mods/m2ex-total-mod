// DEV TEST (2026-11-26, plan Task 8) on saves/claude_test.sav: Polish regional troops in castles.
//   Prussia (Gdansk, Thorn, Palanga) made whole + established (Palanga handed over by script, Polonus done everywhere);
//   commonwealth castles raised in Gdansk (capital, lvl 3 keep_castle) and Thorn (lvl 1 keep_motte); end turn; then
//   the castles' recruitment lists: Thorn = volunteers + Polish militia only, Gdansk = + Polish professionals, no elites.
// Copy to script/ss63/dev_hooks.nut to run; DELETE after testing.

let C = require("ss63.castles")
let S = require("ss63.schools")

function say(msg) {
    error($"ss63.tpol: {msg}\n")
}

let P = { step = "wait", ticks = 0, turnSeen = -1 }

function recruits(s) {
    let out = []
    for (local i = 0; i < 80; ++i) {
        let o = s?.recruitmentOption(i)
        if (o == null)
            break
        out.append(o?.unitType?.name ?? "?")
    }
    return out
}

::events.on("campaignTick", function(...) {
    if (::game.localFaction() == null)
        return
    ++P.ticks
    let cw = ::game.localFaction()
    if (P.step == "wait" && P.ticks >= 250) {
        let pal = ::stratMap.findRegion("Palanga_Province").settlement
        say($"Palanga changeOwner -> {pal.changeOwner(cw, true)}")
        let sp = ::persistent.schools
        sp.assigned["Gdansk"] <- { s = "polonus", turn = 0 }
        foreach (p in ["Gdansk_Province", "Thorn_Province", "Palanga_Province"])
            sp.prov[p] <- { s = "polonus", done = true }
        let qi = sp.queue.indexof("Gdansk")
        if (qi != null)
            sp.queue.remove(qi)
        foreach (p in ["Gdansk_Province", "Thorn_Province"]) {
            C.S().due.$rawdelete(p)
            let c = C.rise(p, "commonwealth")
            say($"{p}: {c?.name} lvl {c?.level} keep {c?.buildingOfChain("castle_keep")?.levelName}")
        }
        say($"regionFull(Gdansk) = {S.regionFull("Gdansk")}")
        S.applyHidden()
        let r = ::stratMap.findRegion("Thorn_Province")
        say($"Thorn hidden: region_full={r.hasHiddenResource("region_full")} prot_poland={r.hasHiddenResource("prot_poland")}")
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
                let list = recruits(c)
                say($"{p} castle {c?.name} owner {c?.owner?.name} lvl {c?.level}: {", ".join(list)}")
            }
            let m = ::stratMap.findRegion("Thorn_Province").settlement
            say($"main Thorn: {", ".join(recruits(m))}")
            say($"regionFull(Gdansk) = {S.regionFull("Gdansk")}")
            say("DONE")
            P.step = "done"
        }
        else if (t == P.turnSeen && P.ticks % 600 == 0) {
            ::ui.events.clear()
            say($"turn: waiting (canEndTurn={::ui.canEndTurn()}) endTurn -> {::ui.endTurn()}")
        }
    }
})
