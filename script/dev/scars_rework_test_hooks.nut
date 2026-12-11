// DEV TEST (2026-11-29, plan Tasks 10 rest + 16) on saves/claude_allegiance_test.sav. Copy to script/ss63/dev_hooks.nut;
// DELETE after testing. Logs "ss63.allgt: PASS|FAIL|SKIP <case> <detail>", "STAGE <name>" for screenshots, then "DONE".

let A = require("ss63.allegiance")
let SV = require("ss63.service")
let Sc = require("ss63.scars")
let Lr = require("ss63.lairs")
let F = require("ss63.freeze")
let AS = require("ss63.army_sort")

function say(msg) {
    error($"ss63.allgt: {msg}\n")
}
function check(ok, name, detail = "") {
    say($"{ok ? "PASS" : "FAIL"} {name} {detail}")
}

let P = { step = "wait", ticks = 0, cwTurns = 0, atEnd = -1, t = {}, turnsDone = 0 }

::events.on("FactionTurnStart", function(e) {
    if (e?.faction?.name == "commonwealth")
        P.cwTurns++
})

function cw() {
    return ::game.localFaction()
}
function endTurn() {
    P.atEnd = P.cwTurns
    ::ui.events.clear()
    say($"endTurn -> {::ui.endTurn()}")
    P.ticks = 0
}
// the schools prompt for a ruin we took blocks End Turn: put every queued region off
function clearSchoolPrompts() {
    let S = require("ss63.schools")
    for (local i = 0; i < 20 && S.queueHead() != null; ++i) {
        let h = S.queueHead()
        S.later(typeof h == "table" ? (h?.regionId ?? h?.id) : h)
    }
    try { require("ss63.research_window").closeWindow() } catch (_e) {}
}

function newTurn() {
    clearSchoolPrompts()
    if (P.cwTurns == P.atEnd) {
        if (P.ticks % 3000 == 0 && ::ui.canEndTurn()) {
            ::ui.events.clear()
            say($"stuck? endTurn -> {::ui.endTurn()}")
        }
        return false
    }
    return P.ticks > 400
}
function men(army) {
    local n = 0
    for (local k = 0; k < (army?.unitCount ?? 0); ++k)
        n += army.unit(k)?.soldiers ?? 0
    return n
}
function strengthen(s, n) {
    let g = s.army ?? s.createGarrisonArmy()
    for (local i = 0; i < n; ++i)
        g?.createUnit("bord spe", 9, 0, 0, -1)
    return s.army
}
function provOf(s) {
    return ::stratMap.region(s.regionId)?.name
}

// two Commonwealth towns that are not the capital and have no general inside: one for the rush, one emptied for refusal
function pickTowns() {
    let f = cw()
    let out = []
    for (local i = 0; i < f.settlementCount; ++i) {
        let s = f.settlement(i)
        if (s == null || s == f.capital || s.isCastle)
            continue
        let p = ::persistent.scars.prov?[provOf(s)]
        if (p?.ruin != null)
            continue
        if ((s.army?.leader) != null)
            continue
        out.append(s)
        if (out.len() == 2)
            break
    }
    return out
}

function setup() {
    let f = cw()
    let st = ::persistent.scars
    st.lairsV2 <- true    // the one-time running-save pass must not count the lair this test demolishes as long gone
    // --- army sort: every Commonwealth field army with 4+ units, and one garrison
    let armies = []
    for (local i = 0; i < f.armyCount && armies.len() < 3; ++i) {
        let a = f.army(i)
        if (a != null && !a.isNavy && (a.unitCount ?? 0) >= 4 && a.inSettlement() == null)
            armies.append(a)
    }
    P.t.armies <- armies
    // --- heal + upkeep + rush on town A; refusal on town B
    let towns = pickTowns()
    if (towns.len() < 2) {
        say("SKIP scars: not enough towns")
        return
    }
    let sa = towns[0]
    let sb = towns[1]
    let pa = provOf(sa)
    let pb = provOf(sb)
    P.t.pa <- pa
    P.t.sa <- sa
    // upkeep: direct
    let p0 = st.prov?[pa]
    if (p0 == null)
        st.prov[pa] <- { dmg = 0, quiet = 0, low = false, ruin = null, found = null, fund = null, vets = [], vetUntil = -1, vetHealUntil = -1, vetLast = -99 }
    st.prov[pa].dmg = 30
    local expect = 0
    foreach (name, p in st.prov)
        if ((p?.dmg ?? 0) > 0 && ::stratMap.findRegion(name)?.faction?.name == "commonwealth")
            expect += p.dmg * 50
    let m0 = f.money
    let got = Sc.upkeepTick(st)
    check(got == expect && f.money == m0 - expect, "upkeep", $"charged {got}, expected {expect}, money {m0} -> {f.money}")
    // rush refused: town B emptied of units except one weak, damage set
    if (st.prov?[pb] == null)
        st.prov[pb] <- { dmg = 0, quiet = 0, low = false, ruin = null, found = null, fund = null, vets = [], vetUntil = -1, vetHealUntil = -1, vetLast = -99 }
    st.prov[pb].dmg = 30
    let gb = Sc.garrisonOf(pb)
    let weak = typeof gb == "string" || gb.points < 20
    if (weak)
        check(Sc.rushArmy(pb) != null, "rush_refuse", $"{typeof gb == "string" ? gb : gb.points}")
    else
        say($"SKIP rush_refuse (town B garrison has {gb.points} points)")
    // rush on A with a strong garrison
    let ga = strengthen(sa, 3)
    let men0 = men(ga)
    let money1 = f.money
    let err = Sc.rushArmy(pa)
    check(err == null, "rush.start", $"err={err} points={Sc.armyPoints(ga)}")
    check(F.left($"sett:{pa}") == 2, "rush.frozen", $"{F.left($"sett:{pa}")}")
    check(men(ga) <= men0 && men(ga) >= (men0 * 0.89).tointeger(), "rush.losses", $"{men0} -> {men(ga)}")
    check(f.money == money1, "rush.free")
    P.t.rushDue <- ::persistent.scars.prov[pa].rushAt
    // heal: a third town with damage 30, no rush
    P.t.healProv <- null
    for (local i = 0; i < f.settlementCount; ++i) {
        let s = f.settlement(i)
        let pr = provOf(s)
        if (s == null || pr == pa || pr == pb || s.governor != null || (st.prov?[pr]?.ruin != null))
            continue
        if (st.prov?[pr] == null)
            st.prov[pr] <- { dmg = 0, quiet = 0, low = false, ruin = null, found = null, fund = null, vets = [], vetUntil = -1, vetHealUntil = -1, vetLast = -99 }
        st.prov[pr].dmg = 30
        P.t.healProv <- pr
        break
    }
    // --- heir naming retest (Task 10): a fresh Apostate made heir
    let Sp = require("ss63.spawn")
    let army = Sp.spawnNear(f, f.capital.tileX, f.capital.tileY, "Volunteer Infantry BG",
        { type = ::Enum.CharacterType.namedCharacter, family = false, age = 30, radius = 4 })
    let ap = army.leader.record
    A.swear(ap, "santiago")
    check((ap.displayName ?? "").indexof("Sir ") == 0, "heir.apostate_named", $"'{ap.displayName}'")
    let oldHeir = f.heir
    ap.isFamilyMember = true
    f.heir = ap
    if (f.heir == ap) {
        require("ss63.region_titles").reapplyNames()
        check((ap.displayName ?? "").indexof("Sir ") != 0, "heir.royal_name_wins", $"'{ap.displayName}'")
        f.heir = oldHeir
        require("ss63.region_titles").reapplyNames()
        if (ap.isHeir())
            say($"SKIP heir.back_to_sir (the engine keeps his heir status after f.heir is written back: '{ap.displayName}')")
        else
            check((ap.displayName ?? "").indexof("Sir ") == 0, "heir.back_to_sir", $"'{ap.displayName}'")
    }
    else
        say("SKIP heir.royal_name_wins (the engine refused the heir)")
    // sort the armies one at a time (army_sort keeps one job) - checked once the queue is empty
    P.t.sortQueue <- clone armies
    say($"sorting {armies.len()} armies")
}

function lairTest() {
    let f = cw()
    let st = ::persistent.scars
    let nb = @(_n) []
    let shown = @(s) s.name
    local ruin = null
    foreach (name, p in st.prov)
        if (p.ruin != null) {
            ruin = name
            break
        }
    if (ruin != null) {
        let s = ::stratMap.findRegion(ruin).settlement
        if (s.owner?.id != f.id)
            s.changeOwner(f, true)
        if (Lr.lairOf(s) == null)
            s.createBuilding("ossuary")
        st.prov[ruin].lairLevel <- Lr.lairOf(s)
        st.prov[ruin].lairCleared <- false
        strengthen(s, 3)
        P.t.ruin <- ruin
        P.t.ruinS <- s
        check(Lr.lairOf(s) != null, "lair.setup", $"{ruin} {Lr.lairOf(s)}")
        let ok = s.destroyBuilding("dark_lair", false)
        say($"demolished by hand: {ok}, lair now {Lr.lairOf(s)}")
    }
    else
        say("SKIP lair (no ruin on the map)")
    if (P.t?.ruinS == null)
        return
    let s = P.t.ruinS
    Lr.tick(st, nb, shown)
    check(Lr.lairOf(s) != null, "lair_guard", $"lair {Lr.lairOf(s)}")
    let err = Lr.startClearing(s)
    check(err == null, "lair_clear.start", $"err={err} points={Sc.armyPoints(s.army)}")
    check(F.left($"sett:{P.t.ruin}") == 3, "lair_clear.frozen", $"{F.left($"sett:{P.t.ruin}")}")
    let m0 = men(s.army)
    let cmd = s.army?.leader?.record?.command ?? 0
    Lr.tick(st, nb, shown)
    let m1 = men(s.army)
    let want = m0 - (m0 * (15 - cmd) / 100.0).tointeger()
    check(m1 < m0 && m1 >= want - s.army.unitCount, "lair_clear.losses", $"{m0} -> {m1} (cmd {cmd}, expected about {want})")
    check(Lr.clearing(s)?.turnsLeft == 2, "lair_clear.progress", $"{Lr.clearing(s)?.turnsLeft}")
    Lr.tick(st, nb, shown)
    Lr.tick(st, nb, shown)
    check(Lr.lairOf(s) == null && (st.prov[P.t.ruin]?.lairCleared ?? false), "lair_clear.done", $"lair {Lr.lairOf(s)}")
    Lr.tick(st, nb, shown)
    check(Lr.lairOf(s) == null, "lair_clear.stays_gone", $"lair {Lr.lairOf(s)}")
}

function sortNext() {
    if (AS.busy())
        return false
    if (P.t.sortQueue.len() > 0) {
        let a = P.t.sortQueue.pop()
        P.t.sortDone <- (P.t?.sortDone ?? [])
        P.t.sortDone.append(a)
        AS.sortArmy(a)
        return false
    }
    return true
}

function checkSort() {
    foreach (i, a in P.t.armies) {
        let names = []
        for (local k = 0; k < a.unitCount; ++k)
            names.append($"{a.unit(k)?.type?.name}")
        check(AS.inOrder(a), $"sort.army{i}", ", ".join(names))
    }
    // garrison: the capital's
    let g = cw().capital?.army
    if (g != null && g.unitCount >= 3) {
        AS.sortArmy(g)
        P.t.garrison <- g
    }
}

function afterTurn(n) {
    let st = ::persistent.scars
    if (n == 1) {
        if (P.t?.healProv != null) {
            let d = st.prov?[P.t.healProv]?.dmg ?? 0
            check(d <= 25, "heal5", $"{P.t.healProv}: 30 -> {d}")
        }
        if (P.t?.garrison != null)
            check(AS.inOrder(P.t.garrison), "sort.garrison")
        check(F.left($"sett:{P.t.pa}") == 1, "rush.frozen_next_turn", $"{F.left($"sett:{P.t.pa}")}")
    }
    if (n == 2) {
        check((st.prov?[P.t.pa]?.dmg ?? 0) == 0, "rush.cleared", $"dmg {st.prov?[P.t.pa]?.dmg} rushAt {P.t.rushDue}")
        lairTest()
    }
}

::events.on("campaignTick", function(...) {
    if (::game.localFaction() == null)
        return
    ++P.ticks
    try {
        if (P.step == "wait" && P.ticks >= 400 && (::persistent?.allegiance?.migrated ?? false)) {
            P.step = "sorting"
            setup()
            P.ticks = 0
        }
        else if (P.step == "sorting" && P.ticks >= 60 && sortNext() && P.ticks >= 200) {
            checkSort()
            P.step = "win1"
            P.ticks = 0
            // windows for screenshots
            clearSchoolPrompts()
            let us = A.unsworn()
            if (us.len() > 0) {
                require("ss63.bodyguards").openFor(us[0].label)
                say("STAGE window_unsworn")
            }
        }
        else if (P.step == "win1" && P.ticks >= 600) {
            local sworn = null
            foreach (g in SV.generals())
                if (A.allegianceOf(g.rec) == "Polonus" && !g.rec.isLeader())
                    sworn = g
            if (sworn != null) {
                require("ss63.bodyguards").openFor(require("ss63.labels").ensureLabel(sworn.rec))
                say("STAGE window_sworn")
            }
            P.step = "win2"
            P.ticks = 0
        }
        else if (P.step == "win2" && P.ticks >= 600) {
            require("ss63.bodyguards").closeWindow()
            P.step = "turns"
            P.ticks = 0
            endTurn()
        }
        else if (P.step == "turns" && newTurn()) {
            P.turnsDone++
            afterTurn(P.turnsDone)
            if (P.turnsDone >= 2) {
                P.step = "done"
                say("DONE")
            }
            else
                endTurn()
        }
    }
    catch (e) {
        say($"FAIL exception in {P.step}: {e}")
        P.step = "done"
        say("DONE")
    }
})
