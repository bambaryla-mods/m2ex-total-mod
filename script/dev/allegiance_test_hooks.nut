// DEV TEST (2026-11-29, bodyguard allegiance, plan Task 10) on saves/claude_allegiance_test.sav (copy of the user's
// Quicksave). Copy to script/ss63/dev_hooks.nut to run; DELETE after testing.
// Logs "ss63.allgt: PASS|FAIL|SKIP <case> <detail>", "ss63.allgt: STAGE <name>" for screenshots, then "ss63.allgt: DONE".

let A = require("ss63.allegiance")
let L = require("ss63.bodyguard_lines")
let SV = require("ss63.service")

function say(msg) {
    error($"ss63.allgt: {msg}\n")
}
function check(ok, name, detail = "") {
    say($"{ok ? "PASS" : "FAIL"} {name} {detail}")
}

let P = { step = "wait", ticks = 0, cwTurns = 0, atEnd = -1, t = {} }

::events.on("FactionTurnStart", function(e) {
    if (e?.faction?.name == "commonwealth")
        P.cwTurns++
})

function cw() {
    return ::game.localFaction()
}
function label(rec) {
    return require("ss63.labels").ensureLabel(rec)
}
function rec(l) {
    return ::game.campaign().findCharacterByLabel(l)
}
function endTurn() {
    P.atEnd = P.cwTurns
    ::ui.events.clear()
    say($"endTurn -> {::ui.endTurn()}")
    P.ticks = 0
}
function newTurn() {
    if (P.cwTurns == P.atEnd) {
        if (P.ticks % 3000 == 0 && ::ui.canEndTurn()) {
            ::ui.events.clear()
            say($"stuck? endTurn -> {::ui.endTurn()}")
        }
        return false
    }
    return P.ticks > 300
}

function spawnSix() {
    let f = cw()
    let s = f.capital
    let Sp = require("ss63.spawn")
    let out = []
    for (local i = 0; i < 6; ++i) {
        let army = Sp.spawnNear(f, s.tileX, s.tileY, "Volunteer Infantry BG",
            { type = ::Enum.CharacterType.namedCharacter, family = false, age = 25 + i, radius = 4 })
        if (army != null)
            out.append(label(army.leader.record))
    }
    return out
}

function polishShare(s) {
    return s.religion(::game.religionId("polish")) ?? 0.0
}

function stage1() {
    let f = cw()
    // --- migrate
    let st = ::persistent.allegiance
    check(st.migrated == true, "migrate.flag")
    local notBg = []
    local high = []
    local wrongLine = []
    foreach (g in SV.generals()) {
        let bt = g.ch.bodyguard?.type?.name
        if (bt != null && bt != A.DEFAULT_BG)
            notBg.append($"{g.rec.displayName}:{bt}")
        foreach (t in ["Polonus_Schooling", "Roman_Schooling", "British_Schooling", "Burger_Schooling"])
            if ((g.rec.traitLevel(t) ?? 0) > 1)
                high.append(g.rec.displayName)
        let a = A.allegianceOf(g.rec)
        if (a != null && A.lineOf(g.rec) == null)
            wrongLine.append(g.rec.displayName)
    }
    check(notBg.len() == 0, "migrate.bodyguards", ", ".join(notBg))
    check(high.len() == 0, "migrate.schooling_L1", ", ".join(high))
    check(wrongLine.len() == 0, "migrate.lines", ", ".join(wrongLine))
    P.t.orig <- A.unsworn().map(@(u) u.label)
    say($"unsworn at start: {P.t.orig.len()}")
    // --- popup: spawning generals bumps the counter
    let seq0 = A.popupSeq()
    P.t.six <- spawnSix()
    check(P.t.six.len() == 6, "spawn6", $"{P.t.six.len()}")
    A.detect()
    check(A.popupSeq() > seq0, "popup.seq", $"{seq0} -> {A.popupSeq()}")
    let us = A.unsworn().map(@(u) u.label)
    local all = true
    foreach (l in P.t.six)
        if (us.indexof(l) == null)
            all = false
    check(all, "popup.unsworn_lists_new")
}

function stage2() {
    let f = cw()
    let lines = ["polonus", "burgensis", "romanus", "britonus", "oathkeepers", "dawnguard"]
    let traits = ["Polonus_Schooling", "Burger_Schooling", "Roman_Schooling", "British_Schooling", "Apostate", "Hunter_of_the_Dark"]
    foreach (i, l in P.t.six) {
        let r = rec(l)
        let err = A.swear(r, lines[i])
        check(err == null && (r.traitLevel(traits[i]) ?? 0) == 1 && A.lineOf(r) == lines[i], $"swear.{lines[i]}",
            $"err={err} lvl={r.traitLevel(traits[i])} line={A.lineOf(r)} name='{r.displayName}'")
    }
    let ap = rec(P.t.six[4])
    let hu = rec(P.t.six[5])
    check((ap.displayName ?? "").indexof("Sir ") == 0, "name.apostate", $"'{ap.displayName}'")
    let hn = hu.displayName ?? ""
    check(hn.indexof("Brother ") == 0 && hn.indexof(", of the Dawnguard") != null, "name.hunter", $"'{hn}'")
    // a second swear to another allegiance is refused
    check(A.swear(rec(P.t.six[0]), "romanus") != null, "swear.refuse_other")
    // --- lock + free
    let B = require("ss63.bodyguards")
    let pol = rec(P.t.six[0]).character
    let money0 = f.money
    let e1 = B.applyChoice(pol, "polonus", "bord spe")
    check(e1 == null && pol.bodyguard?.type?.name == "bord spe", "change.t1", $"err={e1} now={pol.bodyguard?.type?.name}")
    check(f.money == money0, "free", $"{money0} -> {f.money}")
    let c = A.canChange(pol.record)
    check(!c.ok && c.why == "next change in 3 years", "lock", c.why)
    check(B.applyChoice(pol, "polonus", "LuchnikiC") != null, "lock.refuses")
    // --- training: burgher, +6 years, T1 -> T2
    let bur = rec(P.t.six[1]).character
    SV.addBonus(bur.record, 6)
    let e2 = B.applyChoice(bur, "burgensis", "Swordsmen of Empire")
    check(e2 == null && A.trainingLeft(bur.record) == 2, "training.start", $"err={e2} left={A.trainingLeft(bur.record)}")
    check((bur.movementPoints ?? 1) == 0, "training.frozen_now", $"{bur.movementPoints}")
    // line switch within the allegiance (sworn general picks from another of his lines) is allowed; another allegiance's line is not
    let rom = rec(P.t.six[2]).character
    check(B.applyChoice(rom, "polonus", "bord spe") != null, "line.other_allegiance_refused")
    let e3 = B.applyChoice(rom, "templar", "LuchnikiC")
    check(e3 == null && A.lineOf(rom.record) == "templar", "line.switch", $"err={e3} line={A.lineOf(rom.record)}")
    // --- faith (Apostate province)
    let reg = ::stratMap.region(ap.character.regionId)
    let s = reg?.settlement
    if (s != null && s.owner?.name == "commonwealth") {
        let before = polishShare(s)
        let r = A.faithTick()
        let after = polishShare(s)
        check(r.apostate >= 1 && after > before, "faith.apostate", $"{before} -> {after} ({r.apostate} provinces)")
    }
    else
        say("SKIP faith.apostate (not in a Commonwealth province)")
    // --- officer
    let made = require("ss63.sejm").raiseOfficers(f, ["polonus"])
    local ok = false
    local det = ""
    foreach (g in SV.generals()) {
        if ((g.rec.displayName ?? "") == (made?[0]?.name ?? "#")) {
            ok = A.allegianceOf(g.rec) == "Polonus" && ["polonus", "black_laurel", "lazarus"].indexof(A.lineOf(g.rec)) != null
            det = $"{A.allegianceOf(g.rec)} {A.lineOf(g.rec)}"
        }
    }
    check(ok, "officer", det)
    // --- heir naming: make the Apostate heir, then give the heir back
    let oldHeir = f.heir
    f.heir = ap
    require("ss63.region_titles").reapplyNames()
    check((ap.displayName ?? "").indexof("Sir ") != 0, "heir.royal_name_wins", $"'{ap.displayName}'")
    f.heir = oldHeir
    require("ss63.region_titles").reapplyNames()
    check((ap.displayName ?? "").indexof("Sir ") == 0, "heir.back_to_sir", $"'{ap.displayName}'")
    // --- lordship release
    let RT = ::persistent?.regionTitles
    local holder = null
    foreach (rid, l in (RT?.holders ?? {}))
        if ((RT?.holderFac?[l] ?? "") == "commonwealth") {
            holder = l
            break
        }
    if (holder != null) {
        require("ss63.region_titles").releaseHolder(holder)
        local still = false
        foreach (rid, l in RT.holders)
            if (l == holder)
                still = true
        check(!still, "lordship.release", holder)
    }
    else
        say("SKIP lordship.release (no Commonwealth holder)")
    // --- sea
    local seaGen = null
    foreach (g in SV.generals()) {
        let a = g.ch.bodyguard?.army
        if (a != null && (a.isNavy == true || a.transportingNavy != null))
            seaGen = g.ch
    }
    if (seaGen != null)
        check(A.swapBodyguard(seaGen, "bord spe") != null, "sea.refused")
    else
        say("SKIP sea (no general at sea)")
    // window screenshots: a sworn Romanus (templar line) and an unsworn original
    B.openFor(P.t.six[2])
    say("STAGE window_sworn")
}

function stage3() {
    let B = require("ss63.bodyguards")
    B.closeWindow()
    if (P.t.orig.len() > 0) {
        B.openFor(P.t.orig[0])
        say("STAGE window_unsworn")
    }
}

function stage4() {
    require("ss63.bodyguards").closeWindow()
    require("ss63.unsworn_window").openWindow()
    say("STAGE popup")
}

function afterTurn() {
    let bur = rec(P.t.six[1])
    check(A.trainingLeft(bur) == 1 && (bur.character?.movementPoints ?? 1) == 0, "training.next_turn",
        $"left={A.trainingLeft(bur)} mp={bur.character?.movementPoints}")
    let pol = rec(P.t.six[0])
    check(A.lockLeft(pol) == 2, "lock.counts_down", $"{A.lockLeft(pol)}")
    local still = 0
    foreach (l in P.t.orig)
        if (!A.isSworn(rec(l)))
            still++
    check(still == P.t.orig.len(), "no_auto_school", $"{still}/{P.t.orig.len()} still unsworn")
    let hu = rec(P.t.six[5])
    check((hu.displayName ?? "").indexof(", of the Dawnguard") != null, "name.hunter_kept", $"'{hu.displayName}'")
}

::events.on("campaignTick", function(...) {
    if (::game.localFaction() == null)
        return
    ++P.ticks
    try {
        if (P.step == "wait" && P.ticks >= 400 && (::persistent?.allegiance?.migrated ?? false)) {
            P.step = "s1"
            stage1()
            P.ticks = 0
        }
        else if (P.step == "s1" && P.ticks >= 60) {
            P.step = "s2"
            stage2()
            P.ticks = 0
        }
        else if (P.step == "s2" && P.ticks >= 200) {
            P.step = "s3"
            stage3()
            P.ticks = 0
        }
        else if (P.step == "s3" && P.ticks >= 200) {
            P.step = "s4"
            stage4()
            P.ticks = 0
        }
        else if (P.step == "s4" && P.ticks >= 200) {
            require("ss63.unsworn_window")
            P.step = "turn"
            endTurn()
        }
        else if (P.step == "turn" && newTurn()) {
            P.step = "done"
            afterTurn()
            say("DONE")
        }
    }
    catch (e) {
        say($"FAIL exception in {P.step}: {e}")
        P.step = "done"
        say("DONE")
    }
})
