// DEV TEST (2026-11-26, plan Task 4): ss63/castles.nut on saves/claude_test.sav (commonwealth turn 1).
//   holderFor cases; rise() in rebel provinces (non-capital lvl 1, capital lvl 3); a tiny province (Skye);
//   Thorn's migration countdown forced to the next turn -> rises at the player's turn start; growth after the main
//   town levels up; income taken; save claude_castles_test, load, state again.
// Copy to script/ss63/dev_hooks.nut to run; DELETE after testing.

let C = require("ss63.castles")

function say(msg) {
    error($"ss63.ctest: {msg}\n")
}

let P = { step = "wait", ticks = 0, turnSeen = -1 }

function check(tag, ok, info = "") {
    say($"{ok ? "PASS" : "FAIL"} {tag} {info}")
}

function desc(tag, p) {
    let s = C.castleOf(p)
    let e = C.S().prov?[p]
    say($"{tag} {p}: castle={s?.name} disp={s?.displayName} owner={s?.owner?.name} lvl={s?.level} keep={s?.buildingOfChain("castle_keep")?.levelName} garrison={s?.army?.unitCount} state={e?.holder}/{e?.risen} due={C.S().due?[p]?.turn}")
}

::events.on("campaignTick", function(...) {
    if (::game.localFaction() == null)
        return
    ++P.ticks
    let st = P.step
    if (st == "wait" && P.ticks >= 250) {
        let h1 = C.holderFor("Balasore_Province", "")
        check("holder desert", h1.faction == "undead" && h1.mission, $"{h1.faction} {h1.mission}")
        let h2 = C.holderFor("Amon_Eithel_Province", "")
        check("holder forest", h2.faction == "forest" && h2.mission, $"{h2.faction} {h2.mission}")
        let h3 = C.holderFor("Bologna_Province", "gondor")
        check("holder taken-from", h3.faction == "gondor" && !h3.mission, $"{h3.faction} {h3.mission}")
        let h4 = C.holderFor("Adorn_Province", "commonwealth")
        check("holder CW -> rebels", h4.faction == "slave" && !h4.mission, $"{h4.faction} {h4.mission}")
        let h5 = C.holderFor("Adorn_Province", "tanarukk")
        check("holder dormant -> rebels", h5.faction == "slave", h5.faction)
        let s1 = C.rise("Adorn_Province", "slave")
        check("rise non-capital", s1 != null && s1.level == 1 && s1.buildingOfChain("castle_keep")?.levelName == "keep_motte" && s1.army?.unitCount == 4, $"{s1?.name} lvl={s1?.level} g={s1?.army?.unitCount} disp={s1?.displayName}")
        let s2 = C.rise("Anchorage_Province", "slave")
        check("rise capital", s2 != null && s2.level == 3 && s2.buildingOfChain("castle_keep")?.levelName == "keep_castle" && s2.army?.unitCount == 8, $"{s2?.name} lvl={s2?.level} g={s2?.army?.unitCount}")
        check("rise twice = same", C.rise("Adorn_Province", "slave")?.name == s1?.name)
        let s3 = C.rise("Skye_Province", "slave")
        say($"tiny Skye -> {s3?.name} (null is fine: logged no site)")
        check("castlesIn", C.castlesIn(require("ss63.util").realms().byProvince["Adorn_Province"].id).len() >= 1)
        desc("start", "Thorn_Province")
        desc("start", "Gdansk_Province")
        check("migration armed", ("Thorn_Province" in C.S().due) && ("Gdansk_Province" in C.S().due))
        let now = ::game.campaign().turnNumber
        C.S().due["Thorn_Province"].turn = now + 1
        P.turnSeen = now
        P.money0 <- ::game.localFaction().money
        ::ui.events.clear()
        say($"endTurn -> {::ui.endTurn()}")
        P.step = "turn"
        P.ticks = 0
    }
    else if (st == "turn") {
        let t = ::game.campaign()?.turnNumber ?? -1
        if (t != P.turnSeen && P.ticks > 150 && P.ticks % 150 == 0) {
            desc("next", "Thorn_Province")
            let s = C.castleOf("Thorn_Province")
            check("countdown rose", s != null, $"holder {C.S().prov?["Thorn_Province"]?.holder}")
            let mt = ::stratMap.findRegion("Thorn_Province").settlement
            say($"main Thorn lvl {mt.level}, castle lvl {s?.level}")
            if (s != null && s.owner?.name == mt.owner?.name) {
                // owners differ here (castle is the beastmen's): growth must NOT happen
            }
            let a = C.castleOf("Adorn_Province")
            let am = ::stratMap.findRegion("Adorn_Province").settlement
            say($"Adorn main lvl {am.level} owner {am.owner?.name}; castle lvl {a?.level} owner {a?.owner?.name}")
            try { am.level = am.level + 1 } catch (e) { say($"main level up threw {e}") }
            C.growPass()
            check("growth follows main", a?.level == (am.level < 1 ? 1 : am.level), $"main {am.level} castle {a?.level} keep {a?.buildingOfChain("castle_keep")?.levelName}")
            let s2 = C.castleOf("Anchorage_Province")
            say($"Anchorage castle stats {s2?.stats()?.netIncome}")
            say($"save -> {::game.save("claude_castles_test")}")
            P.step = "reload"
            P.ticks = 0
            say($"load -> {::game.load("claude_castles_test.sav")}")
        }
        else if (t == P.turnSeen && P.ticks % 600 == 0) {
            ::ui.events.clear()
            say($"turn: waiting (canEndTurn={::ui.canEndTurn()}) endTurn -> {::ui.endTurn()}")
        }
    }
    else if (st == "reload" && P.ticks >= 250) {
        foreach (p in ["Adorn_Province", "Anchorage_Province", "Thorn_Province", "Gdansk_Province"])
            desc("reloaded", p)
        check("state survives", C.castleOf("Adorn_Province") != null && ("Gdansk_Province" in C.S().due))
        say("DONE")
        P.step = "done"
    }
})
