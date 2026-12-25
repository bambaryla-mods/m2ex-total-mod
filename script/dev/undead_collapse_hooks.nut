// Automated check of undead_collapse.nut (2026-12-14). Copy to script/ss63/dev_hooks.nut; DELETE the copy after.
// Needs the historical battle UND_Collapse_01 (_session_tools/undead_collapse_battle.py --apply).
// Ends deployment, sends every undead unit charging, then breaks the morale of one undead unit every 4 s, so
// undead_collapse.nut kills them while their men are on the move. Markers "UNDTEST" in system.log.txt.
let ui = require("game.ui")
let RD = require("ss63.battle_roster_data")

function say(msg) {
    error($"UNDTEST {msg}\n")
}

let S = { frame = 0, charged = false, next = 14.0, list = null, at = 0, endAt = 0.0, done = false, nextLog = 0.0 }

::events.on("battleTick", function(...) {
    let b = ::battle.current()
    if (b == null || S.done)
        return
    S.frame++
    if (b.phase != 5) {
        if (S.frame % 30 == 0) {
            let e = ui.element("end_deployment")
            say($"phase={b.phase} end_deployment={e?.press()}")
        }
        return
    }
    let t = (b.secondsPassed ?? 0.0).tofloat()
    if (S.list == null) {
        S.list = []
        for (local i = 0; i < b.sideCount; ++i)
            for (local j = 0; j < (b.side(i)?.armyCount ?? 0); ++j) {
                let a = b.side(i).armySlot(j)?.army
                for (local k = 0; k < (a?.unitCount ?? 0); ++k) {
                    let u = a.unit(k)
                    if (u?.type?.name in RD.undead)
                        S.list.append(u)
                }
            }
        S.next = t + 14.0
        say($"conflict, {S.list.len()} undead units")
    }
    if (!S.charged && t > S.next - 10.0) {
        S.charged = true
        foreach (u in S.list)
            u.attackClosest(180.0, true)
        say("charge ordered")
    }
    if (t >= S.next && S.at < S.list.len()) {
        let u = S.list[S.at]
        say($"rout {S.at} {u.type?.name} men={u.soldiersInBattle} moving={!u.isHalted} t={t}")
        u.morale = ::Enum.UnitMorale.routing
        S.at++
        S.next = t + 4.0
        S.endAt = t + 30.0
    }
    if (t >= S.nextLog) {
        S.nextLog = t + 5.0
        local s = ""
        foreach (u in S.list)
            s += $"{u.valid ? u.soldiersInBattle : -1} "
        say($"t={t.tointeger()} men: {s}")
    }
    if (S.at >= S.list.len() && t > S.endAt) {
        S.done = true
        say("END no crash")
    }
})

// menu: log the named elements, so the battle can be started by element.press() instead of mouse clicks
let M = { n = 0 }
::events.on("campaignTick", function(...) {
    M.n++
    if (M.n == 60 || M.n == 400) {
        say($"menu tick {M.n}")
        say(ui.dump())
    }
})
say("hooks armed")
