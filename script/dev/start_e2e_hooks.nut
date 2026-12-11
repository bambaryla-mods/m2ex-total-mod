// DEV TEST (2026-12-04, start randomizer plan Task 5). Copy to script/ss63/dev_hooks.nut and launch. Start a NEW
// campaign once per mode below, in one game session (the VM survives a quit to menu): each newGameStart takes the next
// mode. Per campaign, once the map is up: the move's checks, the letter and audit(); then one end turn and audit() again.
// Logs at error level: "SE2E check <mode> PASS|FAIL <name> <detail>", "SE2E PASS|FAIL <mode>", then "SE2E NEXT" (quit to
// the menu and start the next campaign) or "SE2E ALL DONE".
let { abs } = require("math")
let U = require("ss63.util")
let SM = require("ss63.start_move")
let POOL = require("ss63.start_pool_data")

let MODES = [
    { label = "world", ch = { mode = "world", seed = 7 } }
    { label = "numerica", ch = { mode = "part", part = "Numerica", seed = 3 } }
    { label = "pick_beastmen_belarus", ch = { mode = "pick", region = "Mensk", seed = 1 } }
    { label = "pick_undead_egypt", ch = { mode = "pick", region = "Cairo", seed = 1 } }
    { label = "pick_rebel_kazakh", ch = { mode = "pick", region = "Jaiksk", seed = 1 } }
    { label = "pick_argyll_lord", ch = { mode = "pick", region = "Argyll", seed = 1 } }   // Skye's captain is cleared
    // a Pick whose province changed hands before the move: refused, Poland, and the "start_refused" letter at turn 1
    { label = "refused_pick", refuse = true, ch = { mode = "pick", region = "Esztergom", seed = 1,
        beforeMove = @(_e) ::stratMap.findRegion("Munkacs_Province")?.settlement?.changeOwner(U.factionNamed("rhun"), false) } }
    { label = "poland", ch = { mode = "poland", seed = 1 } }
]

function P(msg) { error($"SE2E {msg}\n") }

const START = 5          // the first mode of this launch (one launch per mode works too: bump it between launches)
local run = START - 1    // index into MODES of the running campaign
local fails = 0
local phase = 0         // 0 wait for the map, 1 turn ended, waiting for turn 1, 2 done
local ticks = 0
local cwTurn = -1        // the campaign turn of the Commonwealth's last turn start

function cur() { return MODES[run] }
function check(name, ok, detail = "") {
    if (!ok)
        fails++
    P($"check {cur().label} {ok ? "PASS" : "FAIL"} {name} {detail}")
}

::events.on("newGameStart", function(...) {
    run = (run + 1) % MODES.len()
    fails = 0
    phase = 0
    ticks = 0
    cwTurn = -1
    SM.setChoice(cur().ch)
    P($"start {cur().label}")
})
::events.on("FactionTurnStart", function(e) {
    if (e?.faction?.name == "commonwealth")
        cwTurn = ::game.campaign()?.turnNumber ?? -1
})

function regionById(id) {
    foreach (r in POOL.regions)
        if (r.id == id)
            return r
    return null
}
function near(ch, x, y, r) {
    return ch != null && abs(ch.x - x) <= r && abs(ch.y - y) <= r
}
function letterSent(key) {
    foreach (row in ::persistent?.letters?.log ?? [])
        if (row?.key == key)
            return true
    return key in (::persistent?.letters?.done ?? {})
}

function moved() {
    let st = SM.state()
    let c = ::game.campaign()
    let cw = U.factionNamed("commonwealth")
    let e = regionById(st.region)
    check("moved", st.done && e != null && st.refused == null, $"{st.mode} {st.region} refused={st.refused}")
    if (e == null)
        return
    let s0 = c.settlementByName(e.home[0].settlement), s1 = c.settlementByName(e.home[1].settlement)
    let thorn = c.settlementByName("Thorn"), gdansk = c.settlementByName("Gdansk")
    P($"{cur().label}: {e.name} ({e.part}, {e.land}) capital {e.capital}")
    check("owners", s0?.owner?.name == "commonwealth" && s1?.owner?.name == "commonwealth" && thorn?.owner?.name == "slave"
        && gdansk?.owner?.name == "slave", $"{s0?.owner?.name} {s1?.owner?.name} Thorn={thorn?.owner?.name} Gdansk={gdansk?.owner?.name}")
    check("capital", cw?.capital?.name == e.capital, $"{cw?.capital?.name}")
    let leader = cw?.leader?.character, heir = cw?.heir?.character
    check("leader_at_capital", near(leader, s0.tileX, s0.tileY, 5), $"{leader?.x},{leader?.y} vs {s0.tileX},{s0.tileY}")
    check("heir_at_second_town", near(heir, s1.tileX, s1.tileY, 5), $"{heir?.x},{heir?.y} vs {s1.tileX},{s1.tileY}")
    local away = []
    for (local i = 0; i < cw.characterCount; ++i) {
        let ch = cw.character(i)
        if (ch != null && ch.x >= 0 && !near(ch, s0.tileX, s0.tileY, 6) && !near(ch, s1.tileX, s1.tileY, 6))
            away.append($"{ch.record?.shortName}@{ch.x},{ch.y}")
    }
    check("everyone_home", away.len() == 0, ", ".join(away))
    let bm = ::game.religionId("beastmen"), pl = ::game.religionId("polish")
    check("faith", abs((thorn?.religion(bm) ?? 0) - 0.5) < 0.06 && abs((s0?.religion(pl) ?? 0) - 0.5) < 0.06,
        $"Thorn beastmen {thorn?.religion(bm)} home polish {s0?.religion(pl)}")
}

function letterCheck() {
    let st = SM.state()
    check("letter", letterSent($"start_{st.region}") && st.lettered, $"lettered={st.lettered}")
}

function stayed() {
    let st = SM.state()
    let c = ::game.campaign()
    let cw = U.factionNamed("commonwealth")
    let thorn = c.settlementByName("Thorn"), gdansk = c.settlementByName("Gdansk")
    let refuse = cur()?.refuse ?? false
    check("poland", st.done && st.region == null && st.mode == "poland" && (st.refused != null) == refuse,
        $"{st.mode} {st.region} {st.refused}")
    check("owners", thorn?.owner?.name == "commonwealth" && gdansk?.owner?.name == "commonwealth" && cw?.capital?.name == "Thorn",
        $"Thorn={thorn?.owner?.name} Gdansk={gdansk?.owner?.name} capital={cw?.capital?.name}")
    // the Poland start exactly as descr_strat has it: the king governs Thorn with his 15 units as its garrison
    let king = cw?.leader?.character
    check("king_in_thorn", king?.x == 822 && king?.y == 781 && (thorn?.army?.unitCount ?? 0) >= 15,
        $"king {king?.x},{king?.y} Thorn garrison {thorn?.army?.unitCount}")
    let pl = ::game.religionId("polish")
    check("faith_unchanged", (thorn?.religion(pl) ?? 0) >= 0.85, $"Thorn polish {thorn?.religion(pl)}")
    local any = false
    foreach (k, _ in ::persistent?.letters?.done ?? {})
        any = any || k.indexof("start_") == 0
    if (!refuse)
        check("no_letter", !any && !st.lettered)
}

function auditCheck(when) {
    let a = SM.audit()
    check($"audit_{when}", a.len() == 0, "; ".join(a))
}

::events.on("campaignTick", function(...) {
    if (run < 0 || phase >= 2 || !U.mapUp() || ++ticks < 120)
        return
    if (phase == 0) {
        if (cur().ch.mode == "poland" || (cur()?.refuse ?? false))
            stayed()
        else {
            moved()
            auditCheck("map")
        }
        phase = 1
        ticks = 0
        ::ui.events.clear()
        P($"endTurn -> {::ui.endTurn()}")
        return
    }
    // phase 1: wait for the Commonwealth's next turn
    if (cwTurn < 1) {
        if (ticks % 3000 == 0 && ::ui.canEndTurn()) {
            ::ui.events.clear()
            P($"stuck? endTurn -> {::ui.endTurn()}")
        }
        return
    }
    if (ticks < 300)
        return
    if (cur()?.refuse ?? false)
        check("refused_letter", letterSent("start_refused") && SM.state().lettered, $"lettered={SM.state().lettered}")
    else if (cur().ch.mode != "poland") {
        letterCheck()
        auditCheck("turn1")
    }
    phase = 2
    P($"{fails == 0 ? "PASS" : "FAIL"} {cur().label}")
    P(run == MODES.len() - 1 ? "ALL DONE" : "NEXT")
})
