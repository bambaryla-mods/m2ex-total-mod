// DEV TEST (2026-11-29, regional batch plan Task 9) on saves/claude_regional_test.sav (copy of the user's Quicksave):
//   - prot_<nation> on one province of each of the 14 new realms (after schools.applyHidden)
//   - Venice's nation on Emilia-Romagna, Ragusa shown as Dubrovnik
//   - Bohemia (Prague + Bratislava) handed to the Commonwealth, made whole + established, a castle raised at Prague
//     (capital -> keep level 3 = keep_castle); end turn; the castle's recruitment list must hold Bohemian units.
// Copy to script/ss63/dev_hooks.nut to run; DELETE after testing.

let C = require("ss63.castles")
let S = require("ss63.schools")

function say(msg) {
    error($"[rb] {msg}\n")
}

let P = { step = "wait", ticks = 0, turnSeen = -1 }
let NATIONS = [["Prague_Province", "bohemia"], ["Vienna_Province", "austria"], ["Munich_Province", "bavaria"],
               ["Baia_Province", "romania"], ["Brasov_Province", "vlach"], ["Durazzo_Province", "albania"],
               ["Bobovac_Province", "bosnia"], ["Zagreb_Province", "croatia"], ["Genoa_Province", "genoa"],
               ["Florence_Province", "florence"], ["Naples_Province", "naples"], ["Rome_Province", "papal"],
               ["Iconium_Province", "karaman"], ["Caffa_Province", "tatars"]]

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

function armies(f) {
    local n = 0
    try { n = f.armiesNum } catch (e) { n = -1 }
    return n
}

::events.on("campaignTick", function(...) {
    if (::game.localFaction() == null)
        return
    ++P.ticks
    let cw = ::game.localFaction()
    if (P.step == "wait" && P.ticks >= 250) {
        say($"loaded: faction {cw.name} turn {::game.campaign().turnNumber} armies {armies(cw)}")
        let PD = require("ss63.protectorate_data")
        say($"venice region {", ".join(PD.nations.venice.regions)} ; Zagreb -> {PD.regionNation?.Zagreb} ; Munich -> {PD.regionNation?.Munich} ; Caffa -> {PD.regionNation?.Caffa}")
        try {
            let rs = ::stratMap.findRegion("Ragusa_Province").settlement
            local shown = "?"
            try { shown = rs.localizedName } catch (e) { shown = $"(no localizedName: {e})" }
            say($"Ragusa settlement {rs.name} shown as {shown}")
        } catch (e) { say($"Ragusa lookup failed: {e}") }
        // hand Bohemia over, whole + established, then the hidden resources
        let sp = ::persistent.schools
        foreach (p in ["Prague_Province", "Bratislava_Province"]) {
            let st = ::stratMap.findRegion(p).settlement
            if (st.owner?.name != cw.name)
                say($"{p} changeOwner from {st.owner?.name} -> {st.changeOwner(cw, true)}")
            sp.prov[p] <- { s = "polonus", done = true }
        }
        sp.assigned["Prague"] <- { s = "polonus", turn = 0 }
        let qi = sp.queue.indexof("Prague")
        if (qi != null)
            sp.queue.remove(qi)
        S.applyHidden()
        local ok = 0
        foreach (pr in NATIONS) {
            let has = ::stratMap.findRegion(pr[0]).hasHiddenResource($"prot_{pr[1]}")
            if (has)
                ++ok
            else
                say($"MISSING prot_{pr[1]} on {pr[0]}")
        }
        say($"prot ok {ok}/{NATIONS.len()}")
        C.S().due.$rawdelete("Prague_Province")
        let c = C.rise("Prague_Province", "commonwealth")
        say($"castle Prague risen: {c?.name} lvl {c?.level} keep {c?.buildingOfChain("castle_keep")?.levelName}")
        say($"regionFull(Prague) = {S.regionFull("Prague")}")
        S.applyHidden()
        let r = ::stratMap.findRegion("Prague_Province")
        say($"Prague hidden: region_full={r.hasHiddenResource("region_full")} prot_bohemia={r.hasHiddenResource("prot_bohemia")}")
        P.turnSeen = ::game.campaign().turnNumber
        ::ui.events.clear()
        say($"endTurn -> {::ui.endTurn()}")
        P.step = "turn"
        P.ticks = 0
    }
    else if (P.step == "turn") {
        let t = ::game.campaign()?.turnNumber ?? -1
        if (t != P.turnSeen && P.ticks > 200 && P.ticks % 200 == 0) {
            let c = C.castleOf("Prague_Province")
            let list = recruits(c)
            let boh = list.filter(@(n) n.indexof("Bohemian") != null)
            say($"Prague castle {c?.name} owner {c?.owner?.name} lvl {c?.level}: {", ".join(list)}")
            say($"Bohemian units in the Keep: {boh.len()} ({", ".join(boh)})")
            say($"after turn: armies {armies(cw)}")
            say("DONE")
            P.step = "done"
        }
        else if (t == P.turnSeen && P.ticks % 600 == 0) {
            ::ui.events.clear()
            say($"turn: waiting (canEndTurn={::ui.canEndTurn()}) endTurn -> {::ui.endTurn()}")
        }
    }
})
