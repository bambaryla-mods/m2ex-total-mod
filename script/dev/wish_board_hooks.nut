// DEV TEST (2026-11-27): open last wishes are listed on the Missions board. Adds a test "company" wish and a "take"
// wish, checks mission_board.wishView(), opens the board for a screenshot. Copy to script/ss63/dev_hooks.nut; DELETE after.
function say(msg) {
    error($"ss63.twwb: {msg}\n")
}
let P = { done = false, ticks = 0 }
::events.on("campaignTick", function(...) {
    let f = ::game.localFaction()
    if (P.done || f == null || ++P.ticks < 300)
        return
    P.done = true
    let now = ::game.campaign().turnNumber
    let L = require("ss63.battle_ledger")
    local u = null
    for (local i = 0; i < f.armyCount && u == null; ++i)
        for (local k = 1; k < (f.army(i)?.unitCount ?? 0); ++k)
            if (f.army(i).unit(k)?.general == null && L.unitKey(f.army(i).unit(k)) != null) { u = f.army(i).unit(k); break }
    let town = f.settlement(0)
    let tmpl = { who = "", school = "Polonus", lvl = 2, x = -1, y = -1, t0 = now, seq0 = 0, extra = "", year = 0 }
    ::persistent.wishes.open.append(tmpl.__merge({ id = 99911, name = "Jan Testowy", kind = "company", target = L.unitKey(u),
        tname = u.name, due = now + 20 }))
    ::persistent.wishes.open.append(tmpl.__merge({ id = 99912, name = "Piotr Testowy", kind = "take", target = "Konigsberg",
        tname = "Königsberg", x = town.tileX, y = town.tileY, due = now + 7 }))
    let B = require("ss63.mission_board")
    let rows = ("wishView" in B) ? B.wishView() : []
    let a = rows.filter(@(r) r.id == 99911)?[0]
    let b = rows.filter(@(r) r.id == 99912)?[0]
    say($"{a != null && a.left == 20 && a.body.indexof(u.name) != null ? "PASS" : "FAIL"} company wish listed: {a?.title} / {a?.body} / {a?.left}")
    say($"{b != null && b.left == 7 ? "PASS" : "FAIL"} take wish listed: {b?.title} / {b?.body} / {b?.left}")
    B.openBoard()
    say("DONE")
})
