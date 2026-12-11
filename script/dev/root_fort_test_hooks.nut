// DEV TEST (2026-11-27, plan docs/superpowers/plans/2026-11-27-castle-placement-rework.md Task 5): Cut the Root on a
// dark host dug in at a wall-less fort (hunters.nut). On saves/claude_test.sav: Thorn tainted with the herds' faith,
// the Order known, an offer forced, accepted; the camp checked; a faction with no host leader refused; the host killed.
// Copy to script/ss63/dev_hooks.nut to run; DELETE after testing.

let C = require("ss63.castles")
let M = require("ss63.missions")
let H = require("ss63.hunters")
let T = require("ss63.taint")

function say(msg) {
    error($"ss63.rootfort: {msg}\n")
}

function check(tag, ok, info = "") {
    say($"{ok ? "PASS" : "FAIL"} {tag} {info}")
}

let P = { step = "wait", ticks = 0 }

function openOf(kind) {
    return (::persistent?.missions?.open ?? []).filter(@(m) m.kind == kind)
}

::events.on("campaignTick", function(...) {
    if (::game.localFaction() == null)
        return
    ++P.ticks
    let st = P.step
    let cw = ::game.localFaction()
    try {
        if (st == "wait" && P.ticks >= 300) {
            P.step = "x"
            let thorn = ::stratMap.findRegion("Thorn_Province").settlement
            thorn.setReligion(T.faithId("wild"), 0.45)
            H.H().known = true
            H.H().favour = 999
            ::persistent.missions.next.order <- 0
            let castles0 = C.S().prov.len()
            let made = H.offerTurn("cut_root")
            let off = openOf("cut_root")
            let m = off.len() > 0 ? off[0] : null
            let root = m == null ? null : ::game.campaign().settlementByName(m.target.settlement)
            check("offer targets the root town, no castle raised", made && root != null && !C.isCastle(root) && C.S().prov.len() == castles0,
                $"made={made} target={m?.target?.settlement} owner={root?.owner?.name} castles {castles0}->{C.S().prov.len()}")
            P.id <- m?.id
            P.owner <- root?.owner?.name
            let money = cw.money
            say($"accept -> {M.accept(m.id)}")
            let label = m?.target?.label ?? ""
            let ch = label == "" ? null : M.characterOf(label)
            let fo = ch?.fort
            check("host dug in at a wall-less fort", fo != null && fo.owner?.name == P.owner && fo.fortificationLevel == -1 && fo.army != null,
                $"label={label} ch={ch?.record?.fullName} fort={fo != null} owner={fo?.owner?.name} walls={fo?.fortificationLevel} army={fo?.army?.unitCount}")
            check("Commonwealth treasury untouched", cw.money == money, $"{money} -> {cw.money}")
            P.label <- label
            local camp = null
            local threw = null
            try { camp = H.rootCamp("slave", thorn.tileX + 6, thorn.tileY, "ss63_root_test") } catch (e) { threw = e }
            check("no host leader -> refused quietly", camp == null && threw == null, $"{camp} {threw}")
            P.step = "kill"
            P.ticks = 0
        }
        else if (st == "kill" && P.ticks >= 60) {
            let ch = M.characterOf(P.label)
            let fo = ch?.fort
            let a = fo?.army ?? ch?.army
            for (local i = (a?.unitCount ?? 0) - 1; i >= 0; --i)
                try { a.unit(i)?.kill() } catch (_e) {}
            try { ch?.kill() } catch (_e) {}
            P.step = "after"
            P.ticks = 0
        }
        else if (st == "after" && P.ticks >= 60) {
            M.checkAll()
            let still = openOf("cut_root").filter(@(m) m.id == P.id && m.state == "active")
            check("host gone -> mission closed", still.len() == 0 && M.characterOf(P.label) == null, $"open={still.len()}")
            say("DONE")
            P.step = "done"
        }
    }
    catch (e) {
        say($"FAIL threw {e} at {st}")
        say("DONE")
        P.step = "done"
    }
})
