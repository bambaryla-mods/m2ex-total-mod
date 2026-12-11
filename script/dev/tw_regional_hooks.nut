// DEV TEST (2026-11-27, TESTWUP phase 3 Task 3) on saves/claude_test.sav: Cascadian Legions recruit in Cascadia castles.
//   Realm "Vancouver" (Vancouver, Spokane, Ozette) handed to the Commonwealth by script, Polonus established everywhere;
//   commonwealth castle raised in Vancouver_Province; end turn; then its recruit list (expect Cascadian prof units, no
//   elites at a level-3 keep, no Republican units) and a non-Cascadia check (Thorn province must not carry prot_cascadia).
// Copy to script/ss63/dev_hooks.nut to run; DELETE after testing.

let C = require("ss63.castles")
let S = require("ss63.schools")

function say(msg) {
    error($"ss63.twp3: {msg}\n")
}

let P = { step = "wait", ticks = 0, turnSeen = -1 }
let PROVS = ["Vancouver_Province", "Spokane_Province", "Ozette_Province"]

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
        foreach (p in PROVS) {
            let s = ::stratMap.findRegion(p).settlement
            if (s.owner?.name != "commonwealth")
                say($"{p} changeOwner -> {s.changeOwner(cw, true)}")
        }
        let sp = ::persistent.schools
        sp.assigned["Vancouver"] <- { s = "polonus", turn = 0 }
        foreach (p in PROVS)
            sp.prov[p] <- { s = "polonus", done = true }
        let qi = sp.queue.indexof("Vancouver")
        if (qi != null)
            sp.queue.remove(qi)
        C.S().due.$rawdelete("Vancouver_Province")
        let c = C.rise("Vancouver_Province", "commonwealth")
        say($"Vancouver castle: {c?.name} lvl {c?.level} keep {c?.buildingOfChain("castle_keep")?.levelName}")
        say($"regionFull(Vancouver) = {S.regionFull("Vancouver")}")
        S.applyHidden()
        let r = ::stratMap.findRegion("Vancouver_Province")
        say($"Vancouver hidden: region_full={r.hasHiddenResource("region_full")} prot_cascadia={r.hasHiddenResource("prot_cascadia")} prot_republic={r.hasHiddenResource("prot_republic")}")
        let t = ::stratMap.findRegion("Thorn_Province")
        say($"Thorn hidden: prot_cascadia={t.hasHiddenResource("prot_cascadia")}")
        P.turnSeen = ::game.campaign().turnNumber
        ::ui.events.clear()
        say($"endTurn -> {::ui.endTurn()}")
        P.step = "turn"
        P.ticks = 0
    }
    else if (P.step == "turn") {
        let t = ::game.campaign()?.turnNumber ?? -1
        if (t != P.turnSeen && P.ticks > 200 && P.ticks % 200 == 0) {
            let c = C.castleOf("Vancouver_Province")
            let list = recruits(c)
            say($"Vancouver castle {c?.name} owner {c?.owner?.name} lvl {c?.level}: {", ".join(list)}")
            let cas = list.filter(@(n) n.indexof("tw_cascadian") == 0)
            let rep = list.filter(@(n) n.indexof("tw_republican") == 0)
            say((cas.len() > 0 && rep.len() == 0 ? "PASS" : "FAIL") + $" cascadian {cas.len()} republican {rep.len()}")
            let m = ::stratMap.findRegion("Vancouver_Province").settlement
            let ml = recruits(m).filter(@(n) n.indexof("tw_") == 0)
            say((ml.len() == 0 ? "PASS" : "FAIL") + $" main town has no tw_ units: {", ".join(ml)}")
            say("DONE")
            P.step = "done"
        }
        else if (t == P.turnSeen && P.ticks % 600 == 0) {
            ::ui.events.clear()
            say($"turn: waiting (canEndTurn={::ui.canEndTurn()}) endTurn -> {::ui.endTurn()}")
        }
    }
})
