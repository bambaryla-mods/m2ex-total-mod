// DEV TEST (2026-11-26, plan Tasks 5-7) on saves/claude_test.sav (commonwealth turn 1).
//   6  a crafted native region (Prussia = "Gdansk") -> migrateNative clears it, sweep re-queues it, choose is free
//   5a Gdansk's countdown forced -> forest castle + forced castle_root; the castle handed to the player -> done + reward
//   5b a cut_root offer from a tainted Thorn: its target is a castle (spawned in the root province when missing)
//   7  war damage 60 on Gdansk -> after the turn the castle's unrest floor equals the main town's; labels English
// Copy to script/ss63/dev_hooks.nut to run; DELETE after testing.

let C = require("ss63.castles")
let S = require("ss63.schools")
let M = require("ss63.missions")
let H = require("ss63.hunters")
let T = require("ss63.taint")

function say(msg) {
    error($"ss63.t567: {msg}\n")
}
function check(tag, ok, info = "") {
    say($"{ok ? "PASS" : "FAIL"} {tag} {info}")
}

let P = { step = "wait", ticks = 0, turnSeen = -1 }

function openOf(kind) {
    return (::persistent?.missions?.open ?? []).filter(@(m) m.kind == kind)
}

::events.on("campaignTick", function(...) {
    if (::game.localFaction() == null)
        return
    ++P.ticks
    let st = P.step
    let cw = ::game.localFaction()
    if (st == "wait" && P.ticks >= 250) {
        // --- 6 ---
        let sp = ::persistent.schools
        sp.assigned["Gdansk"] <- { s = "native", turn = 0 }
        foreach (p in ["Gdansk_Province", "Thorn_Province", "Palanga_Province"])
            sp.prov[p] <- { s = "native", done = true }
        sp.nativeMigrated <- false
        let n = S.migrateNative()
        local natives = 0
        foreach (_k, v in sp.prov)
            if (v.s == "native")
                natives++
        check("6 migrate", n >= 1 && !("Gdansk" in sp.assigned) && S.isFree("Gdansk") && natives == 0, $"n={n} natives={natives}")
        S.sweep()
        check("6 re-queued", sp.queue.indexof("Gdansk") != null, $"queue={", ".join(sp.queue)}")
        let m0 = cw.money
        let r = S.choose("Gdansk", "polonus")
        check("6 free choice", r == null && cw.money == m0 && !S.isFree("Gdansk"), $"r={r} money {m0}->{cw.money}")
        // --- 5a ---
        C.S().due["Gdansk_Province"].turn = ::game.campaign().turnNumber
        C.tick()
        let gc = C.castleOf("Gdansk_Province")
        let cr = openOf("castle_root")
        check("5a forced mission", gc != null && cr.len() == 1 && cr[0].target.settlement == gc.name && cr[0].state == "active", $"{gc?.name} owner={gc?.owner?.name} missions={cr.len()}")
        let fav0 = H.favourOf()
        let money1 = cw.money
        let ok = gc?.changeOwner(cw, true)
        M.checkAll()
        check("5a done on capture", ok && openOf("castle_root").len() == 0 && H.favourOf() > fav0 && cw.money > money1, $"changeOwner={ok} favour {fav0}->{H.favourOf()} money {money1}->{cw.money}")
        // --- 5b ---
        let thorn = ::stratMap.findRegion("Thorn_Province").settlement
        thorn.setReligion(T.faithId("wild"), 0.45)
        H.H().known = true
        H.H().favour = 999
        ::persistent.missions.next.order <- 0
        let made = H.offerTurn("cut_root")
        let off = openOf("cut_root")
        let tgt = off.len() > 0 ? off[0].target.settlement : null
        let tc = tgt == null ? null : ::game.campaign().settlementByName(tgt)
        check("5b offer targets a castle", made && tgt != null && C.isCastle(tc), $"made={made} target={tgt} owner={tc?.owner?.name} minor={tc?.isMinorSettlement}")
        // --- 7 ---
        require("ss63.scars").addDamage("Gdansk_Province", 60, "test")
        require("ss63.city_names").refresh()
        say($"labels: main {::stratMap.findRegion("Gdansk_Province").settlement.displayName} / castle {gc?.displayName}")
        check("7 castle label English", (gc?.displayName ?? "").indexof("Gdansk") == 0, gc?.displayName)
        P.turnSeen = ::game.campaign().turnNumber
        ::ui.events.clear()
        say($"endTurn -> {::ui.endTurn()}")
        P.step = "turn"
        P.ticks = 0
    }
    else if (st == "turn") {
        let t = ::game.campaign()?.turnNumber ?? -1
        if (t != P.turnSeen && P.ticks > 200 && P.ticks % 200 == 0) {
            let main = ::stratMap.findRegion("Gdansk_Province").settlement
            let gc = C.castleOf("Gdansk_Province")
            check("7 castle unrest floor", gc != null && (gc.turmoil ?? 0) >= 1 && (gc.turmoil ?? 0) >= (main.turmoil ?? 0) - 1, $"main {main.turmoil} castle {gc?.turmoil} dmg {require("ss63.scars").damageOf("Gdansk_Province")}")
            say("DONE")
            P.step = "done"
        }
        else if (t == P.turnSeen && P.ticks % 600 == 0) {
            ::ui.events.clear()
            say($"turn: waiting (canEndTurn={::ui.canEndTurn()}) endTurn -> {::ui.endTurn()}")
        }
    }
})
