// DEV LIVE TEST (2026-12-03) for the King's Legion (plan docs/superpowers/plans/2026-12-03-kings-legion.md).
// THROWAWAY SAVE ONLY: it crowns, spawns, moves and removes units for real.
// To run: copy to script/ss63/dev_hooks.nut, launch with autoload_test.lua, read "LEGLIVE" lines, delete the copy.
let U = require("ss63.util")
let RL = require("ss63.legion_rules")
let { abs, rand } = require("math")

function say(msg) {
    error($"LEGLIVE {msg}\n")
}

local pass = 0, fail = 0
function check(name, ok, got = "") {
    if (ok) {
        pass++
        say($"{name} PASS")
    }
    else {
        fail++
        say($"{name} FAIL {got}")
    }
}

function T(name, fn) {
    try {
        let r = fn()
        check(name, r[0], r.len() > 1 ? r[1] : "")
    }
    catch (e) {
        check(name, false, $"error {e}")
    }
}

function LG() {
    return require("ss63.legions")
}

function cwF() {
    return U.factionNamed("commonwealth")
}

function king() {
    return cwF()?.leader
}

// the test king needs a school (a throwaway save: give him Polonus if he has none)
function schoolKing() {
    let k = king()
    if (require("ss63.cw_generals").schoolOf(k) == null)
        require("ss63.schools").learn(k, "polonus", null)
    return k
}

function resetLegions() {
    let st = LG().state()
    st.pending = null
    st.done = {}
}

// ---- Task 2: state, crowning, budget ------------------------------------------------------------------------------
function task2() {
    let k = schoolKing()
    T("crown_makes_pending", function() {
        resetLegions()
        LG().onCrowned(k, "heir")
        let p = LG().pending()
        let rank = ::persistent?.realms?.commonwealth?.rank ?? 0
        let line = require("ss63.cw_generals").schoolOf(k)
        let t = RL.template(rank)
        return [p != null && p.rank == rank && p.line == line && p.tpl.units == t.units && p.stacks.len() == t.stacks,
            p == null ? "no pending" : $"rank {p.rank}/{rank} line {p.line}/{line} units {p.tpl.units}/{t.units} stacks {p.stacks.len()}"]
    })
    T("set_count_budget", function() {
        resetLegions()
        LG().onCrowned(k, "heir", { rank = 0 })
        local errs = []
        foreach (i in [0, 1, 2])
            errs.append(LG().setCount(0, "Militia", "Spearmen", 1))
        let leftAfter = LG().left("Militia")
        let over = LG().setCount(0, "Militia", "Archers", 1)
        let none = LG().setCount(0, "Elite", "Archers", 1)
        return [errs[0] == null && errs[2] == null && leftAfter == 0 && over != null && none != null,
            $"{errs[0]} {errs[2]} left {leftAfter} over '{over}' none '{none}'"]
    })
    T("room_cap", function() {
        resetLegions()
        LG().onCrowned(k, "heir", { rank = 6 })
        let room = LG().roomOf(0)
        local placed = 0
        local refused = null
        for (local i = 0; i < 25 && refused == null; ++i) {
            refused = LG().setCount(0, "Professional", RL.ROLES[i % 9], 1)
            if (refused == null)
                placed++
        }
        return [placed == room && refused != null && LG().roomOf(1) == 19, $"room {room} placed {placed} refused '{refused}'"]
    })
    T("no_school_no_pending", function() {
        resetLegions()
        LG().onCrowned(k, "heir", { school = "" })
        return [LG().pending() == null, ""]
    })
    T("expiry", function() {
        resetLegions()
        LG().onCrowned(k, "heir", { rank = 0 })
        LG().pending().ownTurn = true
        LG().pending().tick <- -1   // made in an earlier tick (review finding 1: a start in the same tick does not count)
        LG().turnTick()
        let lbl = require("ss63.labels").ensureLabel(k)
        return [LG().pending() == null && ::persistent?.letters?.annaled?[$"legion:lost:{lbl}"] != null && (lbl in LG().state().done),
            $"{LG().pending() == null}"]
    })
}

// ---- Task 3: muster ------------------------------------------------------------------------------------------------
function resetAll() {
    resetLegions()
    LG().state().active = []
    LG().state().settling = null
}

function unitsNamed(army, prefix) {
    let out = []
    for (local i = 0; i < army.unitCount; ++i) {
        let u = army.unit(i)
        if (u != null && (u.name ?? "").indexof(prefix) == 0)
            out.append(u)
    }
    return out
}

function armourProbe() {
    let army = king().character.army ?? king().character.bodyguard.army
    let ut = RL.unitType("Polonus", "Militia", "Spearmen")
    foreach (lv in [0, 1, 2, 3, 6]) {
        let u = army.createUnit(ut, 0, lv, 0, -1)
        say($"PROBE armour {lv} -> armourLevel {u?.armourLevel} card {u?.cardPath}")
        if (u != null)
            u.soldiers = 0
    }
}

function task3() {
    let k = schoolKing()
    try { armourProbe() } catch (e) { say($"PROBE error {e}") }
    let kname = LG().state().pending?.kingName ?? require("ss63.reigns").view().cur.name
    T("muster_king_stack", function() {
        resetAll()
        LG().onCrowned(k, "heir", { rank = 0 })
        let p = LG().pending()
        foreach (i in [0, 1, 2])
            LG().setCount(0, "Militia", "Spearmen", 1)
        LG().setCount(0, "Professional", "Infantry", 1)
        let army = king().character.army ?? king().character.bodyguard.army
        let before = army.unitCount
        let err = LG().muster()
        let mine = unitsNamed(army, $"Legio {p.kingName} Maniple ")
        let names = mine.map(@(u) u.name)
        let want = LG().armourFor(p.look)
        local okTypes = mine.len() == 4
        foreach (u in mine)
            if (!RL.isLegionType(u.type?.name) || u.experience != 0 || u.armourLevel != want)
                okTypes = false
        return [err == null && army.unitCount == before + 4 && names.indexof($"Legio {p.kingName} Maniple IV") != null && okTypes,
            $"err {err} count {before}->{army.unitCount} names {", ".join(names)} armour want {want}"]
    })
    T("budget_lost", function() {
        let L = LG().state().active.top()
        return [LG().pending() == null && L.stacks[0].units.len() == 4 && (L.king in LG().state().done), $"{L.stacks[0].units.len()}"]
    })
    T("muster_legatus", function() {
        resetAll()
        LG().onCrowned(k, "heir", { rank = 4 })
        let p = LG().pending()
        LG().setCount(1, "Professional", "Spearmen", 1)
        let err = LG().muster()
        let L = LG().state().active.top()
        let cmd = L.stacks.len() > 1 ? L.stacks[1].cmd : ""
        let rec = ::game.campaign().findCharacterByLabel(cmd)
        if (rec == null)
            return [false, $"err {err} no legatus ({cmd})"]
        let ch = rec.character
        let kc = king().character
        let near = ch != null && kc != null && abs(ch.x - kc.x) <= 6 && abs(ch.y - kc.y) <= 6
        local sworn = true
        foreach (u in require("ss63.allegiance").unsworn())
            if (u.label == cmd)
                sworn = false
        let army = ch.army ?? ch.bodyguard.army
        let last = rec.displayLastName ?? ""
        let named = unitsNamed(army, $"Legio {p.kingName} Maniple {last} I").len() == 1
        return [err == null && rec.isAlive && rec.isFamilyMember && near && sworn && named && LG().isLegatus(cmd)
            && require("ss63.cw_generals").schoolOf(rec) == p.line,
            $"err {err} alive {rec.isAlive} family {rec.isFamilyMember} near {near} sworn {sworn} named {named} school {require("ss63.cw_generals").schoolOf(rec)}"]
    })
    T("legatus_not_candidate", function() {
        let L = LG().state().active.top()
        let rec = ::game.campaign().findCharacterByLabel(L.stacks[1].cmd)
        return [rec != null && !require("ss63.reigns").usable(rec), ""]
    })
    T("muster_refused_at_sea", function() {
        resetAll()
        LG().onCrowned(k, "heir", { rank = 0 })
        LG().setCount(0, "Militia", "Spearmen", 1)
        LG().setArmyHook(@(_rec) { isNavy = false, transportingNavy = {}, unitCount = 1 })
        let why = LG().canMuster()
        let err = LG().muster()
        LG().setArmyHook(null)
        return [why == "The king is at sea" && err == why && LG().pending() != null, $"{why} | {err}"]
    })
}

// ---- Task 4: the muster window -----------------------------------------------------------------------------------
let LATER = []   // [tick, fn]: checks that need the UI to catch up
function task4() {
    let k = schoolKing()
    resetAll()
    LG().onCrowned(k, "heir", { rank = 4 })
    LG().pending().turn = 999      // the window opens once per plan, and this king's was shown when the map opened
    LG().setCount(0, "Militia", "Spearmen", 1)
    LG().setCount(0, "Professional", "Heavy Cavalry", 1)
    LG().setCount(1, "Elite", "Archers", 1)
    LATER.append([400, function() {
        T("window_opens", function() {
            let W = require("ss63.legion_window")
            return [W.isOpen() && W.mode() == "muster", $"open {W.isOpen()}"]
        })
    }])
}

// ---- Task 5: staying together ------------------------------------------------------------------------------------
// a fresh legion: 2 maniples with the king (if he has room) and a Legatus with 3
function freshLegion() {
    resetAll()
    let k = schoolKing()
    LG().onCrowned(k, "heir", { rank = 4 })
    foreach (i in [0, 1])
        LG().setCount(0, "Militia", "Spearmen", 1)
    foreach (i in [0, 1, 2])
        LG().setCount(1, "Professional", "Infantry", 1)
    let err = LG().muster()
    if (err != null)
        say($"freshLegion: {err}")
    return LG().state().active.top()
}

function findUnit(name) {
    let f = cwF()
    for (local a = 0; a < f.armyCount; ++a) {
        let army = f.army(a)
        if (army == null)
            continue
        for (local i = 0; i < army.unitCount; ++i) {
            let u = army.unit(i)
            if (u != null && u.name == name)
                return u
        }
    }
    return null
}

function task5() {
    let L = freshLegion()
    let s1 = L.stacks[1]
    let lead = ::game.campaign().findCharacterByLabel(s1.cmd).character
    let home = lead.army ?? lead.bodyguard.army
    // a second army of ours to move units into: the king's (it may be full; then any other army with room)
    local other = null
    let f = cwF()
    for (local a = 0; a < f.armyCount && other == null; ++a) {
        let ar = f.army(a)
        if (ar != null && ar.valid && ar.unitCount < 20 && !ar.isNavy && !(ar.index == home.index && ar.generation == home.generation))
            other = ar
    }
    let apartName = s1.units[0].name   // separated at the 1st tick below, deserts at the 4th
    let backName = s1.units[1].name
    T("apart_warns", function() {
        findUnit(apartName).army = other
        LG().turnTick()
        return [s1.units[0].sep == 1 && ::persistent?.letters?.annaled?[$"legion:apart:{s1.cmd}"] != null, $"sep {s1.units[0].sep}"]
    })
    T("not_yet_after_3", function() {
        findUnit(backName).army = other
        LG().turnTick()
        LG().turnTick()
        let rec = s1.units.filter(@(x) x.name == apartName)
        return [rec.len() == 1 && rec[0].sep == 3 && (findUnit(apartName)?.soldiers ?? 0) > 0, $"recorded {rec.len()}"]
    })
    T("back_resets", function() {
        findUnit(backName).army = home
        LG().turnTick()
        let rec = s1.units.filter(@(x) x.name == backName)
        return [rec.len() == 1 && rec[0].sep == 0, $"recorded {rec.len()}"]
    })
    T("desert_on_4th", function() {
        let u = findUnit(apartName)   // soldiers = 0 removes it at the engine's next update
        return [(u == null || !u.valid || (u.soldiers ?? 0) == 0) && s1.units.filter(@(x) x.name == apartName).len() == 0,
            $"unit {u?.soldiers} recorded {s1.units.filter(@(x) x.name == apartName).len()}"]
    })
    T("missing_unit_dropped", function() {
        let name = s1.units[0].name
        findUnit(name).name = "Renamed by the player"
        LG().turnTick()
        return [s1.units.filter(@(x) x.name == name).len() == 0, ""]
    })
    T("heir_guard", function() {
        let rec = ::game.campaign().findCharacterByLabel(s1.cmd)
        rec.setAsHeir(true)
        LG().turnTick()
        local heir = null
        for (local i = 0; i < f.characterRecordCount; ++i) {
            let r = f.characterRecord(i)
            if (r != null && r.isAlive && r.isHeir())
                heir = r
        }
        return [heir != null && !LG().isLegatus(heir.label ?? ""), $"heir {heir?.label}"]
    })
    T("legatus_death_relinks", function() {
        let L2 = freshLegion()
        let st1 = L2.stacks[1]
        let n = st1.units.len()
        let rec = ::game.campaign().findCharacterByLabel(st1.cmd)
        rec.character.kill()
        LG().turnTick()
        let s0 = L2.stacks[0]
        local moved = 0
        foreach (u in s0.units)
            if (u.name.indexof("Maniple") != null && u.sep > 0)
                moved++
        return [L2.stacks.len() == 1 && moved == n, $"stacks {L2.stacks.len()} moved {moved}/{n}"]
    })
}

// ---- Task 6: chevrons ----------------------------------------------------------------------------------------------
// rank 7: the king's stack and two Legati, two maniples each (the king's army may be full on the test save)
function threeStacks() {
    resetAll()
    LG().onCrowned(schoolKing(), "heir", { rank = 7 })
    foreach (si in [1, 2])
        foreach (i in [0, 1])
            LG().setCount(si, "Professional", "Spearmen", 1)
    let err = LG().muster()
    if (err != null)
        say($"threeStacks: {err}")
    return LG().state().active.top()
}

function fakeBattle(stack, result, contact = true) {
    let rows = stack.units.map(@(u) { key = u.name, name = u.name, killed = contact ? 12 : 0, lost = contact ? 5 : 0, isBg = false })
    return { key = $"test:{::game.campaign().turnNumber}:{rand()}", turn = ::game.campaign().turnNumber, kind = 0, auto = true,
        cw = { result, success = 2, units = rows } }
}

function xpOf(stack) {
    return stack.units.map(@(u) findUnit(u.name)?.experience ?? -1)
}

function task6() {
    T("win_plus_one", function() {
        let L = threeStacks()
        LG().onBattleRecord(fakeBattle(L.stacks[1], 2))
        let a = xpOf(L.stacks[1])
        let b = xpOf(L.stacks[2])
        return [a.len() == 2 && a.filter(@(x) x == 1).len() == 2 && b.filter(@(x) x == 0).len() == 2 && L.wins == 1,
            $"{a.len()} {b.len()} wins {L.wins}"]
    })
    T("twelve_two", function() {
        let L = threeStacks()
        let s = L.stacks[1]
        foreach (i in [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11])
            LG().onBattleRecord(fakeBattle(s, 2))
        foreach (i in [0, 1])
            LG().onBattleRecord(fakeBattle(s, 0))
        let a = xpOf(s)
        return [a.filter(@(x) x == 9).len() == 2 && s.chev == 9 && s.bankW == 1 && L.wins == 12 && L.losses == 2,
            $"chev {s.chev} bankW {s.bankW}"]
    })
    T("no_contact", function() {
        let L = threeStacks()
        let s = L.stacks[2]
        LG().onBattleRecord(fakeBattle(s, 2))
        LG().onBattleRecord(fakeBattle(s, 0, false))
        return [s.chev == 1 && L.losses == 0, $"chev {s.chev} losses {L.losses}"]
    })
    T("four_banked_disband", function() {
        let L = threeStacks()
        let names = []
        foreach (s in L.stacks)
            foreach (u in s.units)
                names.append(u.name)
        foreach (i in [0, 1, 2, 3])
            LG().onBattleRecord(fakeBattle(L.stacks[1], 0))
        local alive = 0
        foreach (n in names)
            if ((findUnit(n)?.soldiers ?? 0) > 0)
                alive++
        let fate = LG().state().fates?[L.king]
        let gone = LG().state().active.indexof(L) == null
        return [alive == 0 && gone && fate?.verdict == "disgraced", $"alive {alive} gone {gone} fate {fate?.verdict}"]
    })
    T("honours_skips_legion", function() {
        let L = threeStacks()
        let s = L.stacks[1]
        let u = findUnit(s.units[0].name)
        let before = [u.experience, u.name]
        require("ss63.honours").award(u, u.name, { turn = 0, year = 0, place = "Torun", shown = "Toruń", suffix = " spod Torunia", enemy = "",
            odds = 2.0, cost = 0.5, heroic = true })
        return [u.experience == before[0] && u.name == before[1], $"{before[0]}->{u.experience} {u.name}"]
    })
}

// ---- Task 7: going home ---------------------------------------------------------------------------------------------
// two held provinces made Polonus-schooled in the save's own school table (throwaway save)
function schoolCities() {
    let f = cwF()
    let st = U.saved("schools", { prov = {} })
    let out = []
    for (local i = 0; i < ::stratMap.regionCount() && out.len() < 2; ++i) {
        let r = ::stratMap.region(i)
        if (r != null && r.faction?.name == "commonwealth" && r.settlement != null) {
            st.prov[r.name] <- { s = "polonus", done = true }
            out.append(r.name)
        }
    }
    return out
}

function popOf(prov) {
    return ::stratMap.findRegion(prov)?.settlement?.population ?? -1
}

function task7() {
    let cities = schoolCities()
    T("served_twenty", function() {
        let L = threeStacks()
        let lg = L.stacks[1].cmd
        L.raised = ::game.campaign().turnNumber - 20
        LG().turnTick()
        let s = LG().settling()
        let lgRec = ::game.campaign().findCharacterByLabel(lg)
        let gone = LG().state().active.indexof(L) == null
        if (s == null)
            return [false, $"no settling, gone {gone}"]
        let provs = s.cities.map(@(c) c.prov)
        local schoolOnly = true
        foreach (c in s.cities)
            if (require("ss63.schools").schoolOf(c.prov) != "polonus")
                schoolOnly = false
        let before = cities.map(@(p) popOf(p))
        let want = RL.shares(s.men, s.cities.map(@(c) c.pct))
        let err = LG().settle()
        local popOk = true
        foreach (i, p in cities) {
            let j = provs.indexof(p)
            if (j != null && abs(popOf(p) - before[i] - want[j]) > 1)
                popOk = false
        }
        let fate = LG().state().fates?[L.king]
        return [gone && (lgRec == null || !lgRec.isAlive) && schoolOnly && s.cities.len() >= 2 && s.cities[0].pct == s.cities[1].pct
            && err == null && popOk && fate?.verdict == "average" && LG().settling() == null,
            $"gone {gone} legatus dead {lgRec == null || !lgRec.isAlive} cities {s.cities.len()} pop {popOk} fate {fate?.verdict} err {err}"]
    })
    T("set_share", function() {
        let L = threeStacks()
        L.raised = ::game.campaign().turnNumber - 20
        LG().turnTick()
        let a0 = LG().settling().cities[0].pct
        let err = LG().setShare(0, 10)
        let cs = LG().settling().cities
        local sum = 0
        foreach (c in cs)
            sum += c.pct
        LG().settle()
        return [err == null && cs[0].pct == a0 + 10 && sum == 100, $"err {err} {cs[0].pct} sum {sum}"]
    })
    T("king_died", function() {
        let L = threeStacks()
        LG().setKingAliveHook(@(_lbl) false)
        LG().turnTick()
        LG().setKingAliveHook(null)
        let gone = LG().state().active.indexof(L) == null
        if (LG().settling() != null)
            LG().settle()
        return [gone && LG().state().fates?[L.king]?.why == "died", $"gone {gone}"]
    })
    T("unsettled_split", function() {
        let L = threeStacks()
        L.raised = ::game.campaign().turnNumber - 20
        LG().turnTick()
        let s = LG().settling()
        if (s == null)
            return [false, "no settling"]
        let before = cities.map(@(p) popOf(p))
        s.ownTurn = true
        s.tick <- -1   // opened in an earlier tick (review finding 1)
        LG().turnTick()
        local rose = 0
        foreach (i, p in cities)
            if (popOf(p) > before[i])
                rose++
        return [LG().settling() == null && rose == cities.len(), $"rose {rose}/{cities.len()}"]
    })
    T("home_no_city", function() {
        let L = threeStacks()
        L.school = "burgher"
        let names = L.stacks[1].units.map(@(u) u.name)
        L.raised = ::game.campaign().turnNumber - 20
        LG().turnTick()
        local alive = 0
        foreach (n in names)
            if ((findUnit(n)?.soldiers ?? 0) > 0)
                alive++
        return [LG().settling() == null && alive == 0 && LG().state().fates?[L.king]?.verdict != null, $"alive {alive}"]
    })
    T("chronicle_line", function() {
        let lbl = require("ss63.labels").ensureLabel(king())
        let lines = require("ss63.chronicle_book").legionLines(lbl)
        let fate = LG().state().fates?[lbl]
        return [fate != null && lines.len() > 0 && lines.top().indexof(fate.line) != null, $"{lines.len()} lines"]
    })
}

// ---- final review fixes (2026-12-03) ---------------------------------------------------------------------------------
function aliveUnits() {
    let f = cwF()
    local n = 0
    for (local a = 0; a < f.armyCount; ++a) {
        let ar = f.army(a)
        for (local i = 0; i < (ar?.unitCount ?? 0); ++i)
            if ((ar.unit(i)?.soldiers ?? 0) > 0)
                n++
    }
    return n
}

function otherGeneral() {
    let f = cwF()
    let k = king()
    for (local i = 0; i < f.characterRecordCount; ++i) {
        let r = f.characterRecord(i)
        if (r != null && r.isAlive && r.character?.typeName == "named character" && r.label != k.label && !LG().isLegatus(r.label ?? ""))
            return r
    }
    return null
}

function review() {
    T("r1_crown_at_turn_start", function() {
        resetAll()
        LG().onCrowned(schoolKing(), "heir", { rank = 0 })
        LG().turnTick()   // the same event: reigns crowns inside FactionTurnStart, then legions' turn pass runs
        return [LG().pending() != null, "expired in the event that made it"]
    })
    T("r4_besieged", function() {
        resetAll()
        LG().onCrowned(schoolKing(), "heir", { rank = 0 })
        LG().setCount(0, "Militia", "Spearmen", 1)
        LG().setArmyHook(@(_r) { isNavy = false, transportingNavy = null, unitCount = 1, inSettlement = @() { siegeCount = 1 }, inFort = @() null })
        let why = LG().canMuster()
        LG().setArmyHook(null)
        return [why == "The king is besieged", $"{why}"]
    })
    T("r5_dup_name_no_false_desert", function() {
        let L = threeStacks()
        let name = L.stacks[1].units[0].name
        findUnit(L.stacks[2].units[0].name).name = name
        LG().turnTick()
        let rec = L.stacks[1].units.filter(@(u) u.name == name)
        return [rec.len() == 1 && rec[0].sep == 0, $"recorded {rec.len()} sep {rec.len() > 0 ? rec[0].sep : -1}"]
    })
    T("r8_legatus_label_marked", function() {
        let L = threeStacks()
        let seen = U.saved("cwGenerals", { seen = {} }).seen
        return [L.stacks[1].cmd != L.stacks[2].cmd && seen?[L.stacks[1].cmd] == true && seen?[L.stacks[2].cmd] == true,
            $"{L.stacks[1].cmd} {L.stacks[2].cmd}"]
    })
    T("r9_must_wait_post_battle", function() {
        let resolving = { valid = true, army = { valid = true, inBattle = false, battleOutcome = 0, battleFinished = true } }
        let calm = { valid = true, army = { valid = true, inBattle = false, battleOutcome = 0, battleFinished = false } }
        return [LG().mustWait([resolving]) && !LG().mustWait([calm]), ""]
    })
    T("r6_old_legion_home_at_crowning", function() {
        let L = threeStacks()
        let r2 = otherGeneral()
        if (r2 == null)
            return [false, "no other general"]
        LG().setKingAliveHook(@(lbl) lbl != L.king)
        LG().onCrowned(r2, "heir", { rank = 0, school = "Polonus" })
        LG().setKingAliveHook(null)
        return [LG().state().fates?[L.king]?.why == "died" && LG().state().active.indexof(L) == null, $"{LG().state().fates?[L.king]?.why}"]
    })
    // review finding 3: a dismissed Legatus leaves no company behind (checked after company_survival's safe job), run on
    // its own after the window check so no other phase changes units in between
    local before = 0
    local gone = 0
    LATER.append([450, function() {
        let L3 = threeStacks()
        foreach (s in L3.stacks)
            gone += s.units.len()
        gone += L3.stacks.len() - 1
        before = aliveUnits()
        LG().goHome(L3, "served")
        if (LG().settling() != null)
            LG().settle()
    }])
    LATER.append([600, function() {
        T("r3_legati_leave_no_company", function() {
            let after = aliveUnits()
            return [after == before - gone, $"{before} -> {after}, want -{gone}"]
        })
    }])
    // review finding 2 (after the other checks: it changes the leader); the crown moves on the next safe tick
    LATER.append([700, function() {
        let L = threeStacks()
        let lg = ::game.campaign().findCharacterByLabel(L.stacks[1].cmd)
        lg.isFamilyMember = true
        let ok = cwF().setLeader(lg, true)
        T("r2_precondition_legatus_crowned", @() [ok && (cwF().leader?.label ?? "") == L.stacks[1].cmd, $"ok {ok} leader {cwF().leader?.label}"])
    }])
    LATER.append([800, function() {
        T("r2_legatus_never_crowned", function() {
            let lead = cwF().leader
            return [lead != null && !LG().isLegatus(lead.label ?? ""), $"leader {lead?.label}"]
        })
    }])
}

// ---- the Sejm Muster (2026-12-18) -----------------------------------------------------------------------------------
// a Sejm legion gathers at a mustering ground (outposts, 2026-12-18): raise one in the capital's province when there is none
function ensureGround() {
    let O = require("ss63.outposts")
    let cap = cwF().capital
    for (local r = 4; r < 20 && O.held("muster").len() == 0; ++r)
        for (local x = cap.tileX - r; x <= cap.tileX + r; ++x) {
            let t = ::stratMap.tile(x, cap.tileY + r)
            if (t == null || t.regionId != cap.regionId || t.characterCount > 0 || require("ss63.castle_build").badGround(t.x, t.y))
                continue
            let s = cwF().foundSettlement(t.x, t.y, "Test_99_muster", 0, false, true)
            if (s != null) {
                O.register(s, "muster", "Test Ground", ::stratMap.region(cap.regionId).name)
                break
            }
        }
}

function resetSejm() {
    resetAll()
    LG().state().queue = []
    LG().setKingAliveHook(null)
    ensureGround()
}

function sejmLegion(size) {
    resetSejm()
    let err = LG().onSejmMuster(size, "romanus", { rank = 4 })
    if (err != null)
        say($"sejmLegion: {err}")
    for (local i = 0; i < size; ++i) {
        LG().setCount(i, "Militia", "Spearmen", 1)
        LG().setCount(i, "Professional", "Infantry", 1)
    }
    let m = LG().muster()
    if (m != null)
        say($"sejmLegion muster: {m}")
    return LG().state().active.len() > 0 ? LG().state().active.top() : null
}

function sejmTask() {
    let SJ = require("ss63.sejm")
    let k = schoolKing()
    T("sejm_pending", function() {
        resetSejm()
        let err = LG().onSejmMuster(2, "romanus", { rank = 4 })
        let p = LG().pending()
        return [err == null && p.sejm && p.stacks.len() == 2 && LG().roomOf(0) == 19 && p.line == require("ss63.cw_generals").schoolOf(k)
            && LG().canMuster() == "Choose at least one maniple", $"{err} {p?.line} {LG().canMuster()}"]
    })
    T("sejm_one_at_a_time", function() {
        let why = LG().onSejmMuster(1, null)
        return [why != null && SJ.blocked("levy") == why && SJ.blocked("pools") == null, $"{why}"]
    })
    T("sejm_queue", function() {
        // a crowning while the Sejm's plan is open: the king's goes first, the Sejm's comes back with a full year
        let ka = king().character.army ?? king().character.bodyguard.army      // the earlier cases filled it: make room
        foreach (u in unitsNamed(ka, "Legio"))
            u.kill()
        LG().onCrowned(k, "heir", { rank = 0 })
        let first = LG().pending()
        LG().setCount(0, "Militia", "Spearmen", 1)
        let err = LG().muster()
        let p = LG().pending()
        return [!(first?.sejm ?? false) && err == null && p?.sejm && p.starts == 0 && LG().sejmBusy() != null, $"{err} {p?.king}"]
    })
    T("sejm_muster", function() {
        let L = sejmLegion(2)
        local ok = L != null && L.stacks.len() == 2
        foreach (s in L.stacks) {
            let r = ::game.campaign().findCharacterByLabel(s.cmd)
            let a = r?.character?.army ?? r?.character?.bodyguard?.army
            if (r == null || !LG().isLegatus(s.cmd) || a == null || a.isNavy || unitsNamed(a, "Legio Sejmu Maniple ").len() != 2
                    || require("ss63.cw_generals").schoolOf(r) != L.line)
                ok = false
        }
        let karmy = king().character.army ?? king().character.bodyguard.army
        return [ok && unitsNamed(karmy, "Legio Sejmu").len() == 0 && SJ.blocked("levy") != null && LG().pending() == null,
            $"{L?.stacks.len()} '{SJ.blocked("levy")}'"]
    })
    T("sejm_outlives_king", function() {
        LG().setKingAliveHook(@(_l) false)
        LG().turnTick()
        LG().setKingAliveHook(null)
        return [LG().state().active.len() == 1 && LG().state().active[0]?.sejm, $"{LG().state().active.len()}"]
    })
    T("sejm_general_dead_companies_stay", function() {
        let L = LG().state().active[0]
        let names = L.stacks[0].units.map(@(u) u.name)
        L.stacks[0].cmd = "no_such_man"
        for (local i = 0; i < 6; ++i)
            LG().turnTick()
        return [LG().state().active.len() == 1 && L.stacks.len() == 2 && L.stacks[0].units.len() == 2 && names.filter(@(n) findUnit(n) != null).len() == 2,
            $"{L.stacks.len()} {L.stacks[0].units.len()}"]
    })
    T("sejm_twenty_years", function() {
        let L = LG().state().active[0]
        L.raised = ::game.campaign().turnNumber - 19
        LG().turnTick()
        let at19 = LG().state().active.len()
        L.raised = ::game.campaign().turnNumber - 20
        LG().turnTick()
        let s = LG().settling()
        return [at19 == 1 && LG().state().active.len() == 0 && SJ.blocked("levy") == null && (s == null || s.sejm) && !(L.king in LG().state().fates),
            $"{at19} {LG().state().active.len()} settling {s?.men}"]
    })
    T("sejm_crowned_legatus_stays", function() {
        // a Legatus of the Sejm who wears the crown by now keeps his life and his company when the years are up
        let L = sejmLegion(1)
        let mine = L.stacks[0].cmd
        let kl = king().label
        let bg = king().character.bodyguard.soldiers
        L.stacks[0].cmd = kl
        LG().goHome(L, "served")
        let r = king()
        let dism = kl in LG().state().dismissed
        let left = ::game.campaign().findCharacterByLabel(mine)
        if (left?.isAlive)
            left.character?.kill()
        return [r.label == kl && r.isAlive && r.character.bodyguard.soldiers == bg && !dism, $"{r.label} {r.isAlive} {dism}"]
    })
    T("sejm_levy_town", function() {
        // besieged towns are passed over; no capital is no error
        let f = cwF()
        let real = []
        for (local i = 0; i < f.settlementCount; ++i)
            real.append(f.settlement(i))
        let fake = @(s, siege) { regionId = s.regionId, tileX = s.tileX, tileY = s.tileY, siegeCount = siege, name = s.name }
        let towns = [fake(real[0], 1), fake(real[1], 0)]
        let fk = { capital = null, settlementCount = 2, settlement = @(i) towns[i] }
        let a = SJ.levyTile(fk, null)
        towns[1] = fake(real[1], 2)
        return [a?.name == real[1].name && SJ.levyTile(fk, null) == null && SJ.levyTile(f, null) != null, $"{a?.name}"]
    })
    T("sejm_lost", function() {
        let L = sejmLegion(1)
        foreach (s in L.stacks)
            s.units = [{ name = "gone", unitType = "", sep = 0 }]
        LG().turnTick()
        return [LG().state().active.len() == 0 && LG().sejmBusy() == null, ""]
    })
    T("sejm_expiry", function() {
        resetSejm()
        LG().onSejmMuster(1, null, { rank = 0 })
        LG().pending().ownTurn = true
        LG().pending().tick = -1
        LG().turnTick()
        return [LG().pending() == null && LG().sejmBusy() == null, ""]
    })
    resetSejm()
}

let PHASES = [task2, task3, task5, task6, task7, review, sejmTask, task4]   // task4 last: its window check runs after the other phases

function run() {
    if (cwF() == null) {
        say("FAIL no commonwealth")
        say("DONE 0/1")
        return
    }
    foreach (ph in PHASES) {
        try {
            ph()
        }
        catch (e) {
            check("phase_error", false, $"{e}")
        }
    }
    LATER.sort(@(a, b) a[0] <=> b[0])
    if (LATER.len() == 0)
        say($"DONE {pass}/{pass + fail}")
}

local ticks = 0
local done = false
::events.on("campaignTick", function(...) {
    if (!U.mapUp())
        return
    ++ticks
    if (!done && ticks >= 250) {
        done = true
        run()
        return
    }
    if (done && LATER.len() > 0 && ticks >= LATER[0][0]) {
        let job = LATER.remove(0)
        try {
            job[1]()
        }
        catch (e) {
            check("later_error", false, $"{e}")
        }
        if (LATER.len() == 0)
            say($"DONE {pass}/{pass + fail}")
    }
})
