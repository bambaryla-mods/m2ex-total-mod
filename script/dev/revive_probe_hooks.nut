// PARKED probe (2026-11-16). To rerun: copy to script/ss63/dev_hooks.nut, launch with autoload_test.lua, then delete the copy.
// DEV PROBE (2026-11-16): can a destroyed faction be brought back with the Squirrel API alone (no campaign script)?
// Kills two small AI factions for real, ends turns until the engine marks them dead, then revives:
//   A = former settlement handed back + family general spawned there + setLeader
//   B = family general spawned in the field only, no settlement
// then ends a turn, saves, reloads and ends one more turn, logging the state each time. DELETE after testing.

function say(msg) {
    error($"ss63.revive: {msg}\n")
}

let P = {
    step = "start", waitTurn = -1, endTries = 0,
    a = null, b = null,           // faction names
    aSetts = [], bSetts = [],     // former settlement names
    aUnit = -1, bUnit = -1,       // EDU index of a unit each owned
    aName = "", bName = "",       // old leader first names
    deathTurns = 0, reloaded = false
}

let fac = @(n) ::game.campaign()?.factionByName(n)

local lastBergen = ""
function settState() {
    if (P.aSetts.len() == 0)
        return ""
    let s2 = P.bSetts.len() > 0 ? ::game.campaign()?.settlementByName(P.bSetts[0]) : null
    let s = ::game.campaign()?.settlementByName(P.aSetts[0])
    return $"[{s2?.name} owner={s2?.owner?.name} garrison={s2?.army?.unitCount}] {s?.name} owner={s?.owner?.name} order={s?.publicOrderLastTurn} rioting={s?.rioting} scriptRebel={s?.scriptRebel} sinceRebellion={s?.turnsSinceRebellion} garrison={s?.army?.unitCount}"
}
function describe(tag, n) {
    let f = fac(n)
    if (f == null) {
        say($"{tag} {n}: no faction")
        return
    }
    let lead = f.leader
    say($"{tag} {n}: status={f.status} setts={f.settlementCount} chars={f.characterCount} armies={f.armyCount} leader={lead?.fullName} (family={lead?.isFamilyMember} head={lead?.isFamilyHead} disp={lead?.displayName}) heir={f.heir?.fullName} money={f.money} ai={f.ai != null} player={f.isPlayerControlled}")
}

function unitOf(f) {
    for (local i = 0; i < f.armyCount; ++i) {
        let a = f.army(i)
        if (a == null)
            continue
        for (local j = 0; j < a.unitCount; ++j) {
            let u = a.unit(j)
            if (u?.type != null && j > 0) // skip slot 0, usually the bodyguard
                return u.type.index
        }
    }
    return -1
}

// every army's units (generals' bodyguards take them along), then any character left standing
function purge(n) {
    let f = fac(n)
    let armies = []
    for (local i = 0; i < f.armyCount; ++i)
        armies.append(f.army(i))
    local units = 0
    foreach (a in armies) {
        if (a == null || !a.valid)
            continue
        for (local j = a.unitCount - 1; j >= 0; --j) {
            let u = a.unit(j)
            if (u != null) {
                try { u.kill(); units++ } catch (e) { say($"unit kill threw {e}") }
            }
        }
    }
    let chars = []
    for (local i = 0; i < f.characterCount; ++i)
        chars.append(f.character(i))
    foreach (c in chars)
        if (c?.valid)
            c.kill()
    say($"purge {n}: {armies.len()} armies, {units} units, {chars.len()} characters")
}

function kill(n) {
    let f = fac(n)
    let slave = fac("slave")
    let setts = []
    for (local i = 0; i < f.settlementCount; ++i)
        setts.append(f.settlement(i).name)
    let msg = ::game.runConsoleCommand("kill_faction", n)
    say($"kill_faction {n}: '{msg}' setts were {", ".join(setts)}")
    foreach (sn in setts)
        say($"  {sn} now owned by {::game.campaign().settlementByName(sn)?.owner?.name}")
    return setts
}

// rebels, the papal faction, and the spawned_on_event factions are not fair test subjects
let SKIP = ["slave", "papal_states", "hell", "silvan", "europa", "dominion", "adunaim", "svart", "imperium", "undead", "forest"]

function pickVictims() {
    let local_ = ::game.localFaction()
    let cands = []
    for (local i = 0; i < ::game.factionCount(); ++i) {
        let f = ::game.faction(i)
        if (f == null || f.id == local_?.id || f.status != 0 || f.settlementCount < 1 || SKIP.indexof(f.name) != null)
            continue
        cands.append({ n = f.name, s = f.settlementCount, c = f.characterCount })
    }
    cands.sort(@(x, y) (x.s * 100 + x.c) <=> (y.s * 100 + y.c))
    foreach (c in cands)
        say($"cand {c.n} setts={c.s} chars={c.c}")
    return cands
}

function endTurn() {
    try { ::ui.events.clear() } catch (_e) {}
    local ok = false
    try { ok = ::ui.endTurn() } catch (e) { say($"endTurn threw {e}") }
    say($"endTurn -> {ok}")
    return ok
}

function myTurnReady() {
    let c = ::game.campaign()
    return c != null && c.currentFaction?.id == ::game.localFaction()?.id && ::ui.canEndTurn()
}

function spawnFamily(n, x, y, unit, name) {
    let f = fac(n)
    let tries = [[x, y]]
    for (local dx = -2; dx <= 2; ++dx)
        for (local dy = -2; dy <= 2; ++dy)
            tries.append([x + dx, y + dy])
    foreach (p in tries)
        foreach (sub in [-1, 31]) {
            try {
                let army = f.spawnArmy(name, "", ::Enum.CharacterType.general, $"revive_{n}", "", p[0], p[1], 35, true, sub, unit, 1, 0, 0, -1)
                if (army != null) {
                    let rec = army.leader?.record
                    say($"spawn {n}: army at {p[0]},{p[1]} sub={sub} units={army.unitCount} leader={rec?.fullName} family={rec?.isFamilyMember} head={rec?.isFamilyHead}")
                    if (rec != null) {
                        try { rec.isFamilyMember = true } catch (e) { say($"isFamilyMember threw {e}") }
                        try { rec.isFamilyHead = true } catch (e) { say($"isFamilyHead threw {e}") }
                        say($"spawn {n}: after flags family={rec.isFamilyMember} head={rec.isFamilyHead}")
                    }
                    return army
                }
            }
            catch (_e) {}
        }
    say($"spawn {n}: FAILED near {x},{y}")
    return null
}

function reviveHorde(key) {
    let n = P[key]
    let f = fac(n)
    let sett = ::game.campaign().settlementByName(P[$"{key}Setts"][0])
    f.status = 0
    f.isHorde = true
    let army = spawnFamily(n, sett.tileX + 3, sett.tileY + 3, P[$"{key}Unit"], P[$"{key}Name"])
    if (army?.leader != null)
        say($"{key}: setLeader -> {f.setLeader(army.leader.record, true)}")
    f.money = 5000
    describe($"{key} revived as horde", n)
}

function handBack(key) {
    let n = P[key]
    let f = fac(n)
    let sett = ::game.campaign().settlementByName(P[$"{key}Setts"][0])
    local ok = false
    try { ok = sett.changeOwner(f, false) } catch (e) { say($"{key} changeOwner threw {e}") }
    if (key == "a") {
        f.isHorde = false   // A: drop the horde flag once settled; B keeps it
        try { f.capital = sett } catch (e) { say($"capital threw {e}") }
    }
    say($"{key} handBack {sett.name} -> {ok}, owner {sett.owner?.name}, horde={f.isHorde}")
    describe($"{key} after handBack", n)
}

function tick(...) {
    if (P.step == "done")
        return
    if (!myTurnReady())
        return
    let turn = ::game.campaign().turnNumber
    if (P.waitTurn >= 0 && turn <= P.waitTurn) {
        // still our turn: the end-turn was refused (a message waiting?) - retry now and then
        P.endTries++
        if (P.endTries % 100 == 0) {
            local evs = -1
            try { evs = ::ui.events.count() } catch (_e) {}
            say($"retry end turn (tick {P.endTries}, events {evs}, open {::ui.events.anyOpen()})")
            try { ::ui.events.closeCurrent() } catch (_e) {}
            endTurn()
        }
        return
    }
    P.endTries = 0
    try {
        if (P.step == "start") {
            say($"=== probe start, turn {turn}, player {::game.localFaction()?.name}")
            let cands = pickVictims()
            P.a = cands[0].n
            P.b = cands[1].n
            foreach (key in ["a", "b"]) {
                let f = fac(P[key])
                P[$"{key}Unit"] = unitOf(f)
                P[$"{key}Name"] = f.leader?.shortName ?? ""
                describe($"before kill", P[key])
            }
            say($"units: A={P.aUnit} B={P.bUnit}, names: A={P.aName} B={P.bName}")
            P.aSetts = kill(P.a)
            P.bSetts = kill(P.b)
            describe("right after kill", P.a)
            describe("right after kill", P.b)
            P.step = "dying"
            P.waitTurn = turn
            endTurn()
        }
        else if (P.step == "dying") {
            describe($"turn {turn}", P.a)
            describe($"turn {turn}", P.b)
            P.deathTurns++
            if ((fac(P.a).status == 0 || fac(P.b).status == 0) && P.deathTurns < 4) {
                if (fac(P.a).status == 0)
                    purge(P.a)
                if (fac(P.b).status == 0)
                    purge(P.b)
                P.waitTurn = turn
                endTurn()
                return
            }
            say("=== reviving (both as hordes)")
            reviveHorde("a")
            reviveHorde("b")
            P.step = "survive"
            P.waitTurn = turn
            endTurn()
        }
        else if (P.step == "survive") {
            describe($"turn {turn} horde round", P.a)
            describe($"turn {turn} horde round", P.b)
            say("=== handing settlements back")
            handBack("a")
            handBack("b")
            P.step = "handed"
            P.waitTurn = turn
            endTurn()
        }
        else if (P.step == "handed") {
            describe($"turn {turn} after handBack round", P.a)
            describe($"turn {turn} after handBack round", P.b)
            say($"settlements: {settState()}")
            let ok = ::game.save("claude_revive_probe2")
            say($"save -> {ok}")
            if (!ok)
                return       // retried next tick
            P.step = "reloaded"
            P.waitTurn = -1
            say($"load -> {::game.load("claude_revive_probe2")}")
        }
        else if (P.step == "reloaded") {
            describe("after reload", P.a)
            describe("after reload", P.b)
            P.step = "final"
            P.waitTurn = turn
            endTurn()
        }
        else if (P.step == "final") {
            describe($"turn {turn} final", P.a)
            describe($"turn {turn} final", P.b)
            say("=== PROBE DONE")
            P.step = "done"
        }
    }
    catch (e) {
        say($"PROBE ERROR in {P.step}: {e}")
        P.step = "done"
    }
}

::events.on("campaignTick", tick)
::events.on("FactionDestroyed", function(p) {
    say($"FactionDestroyed event: {p?.faction?.name} (turn of {::game.campaign()?.currentFaction?.name}, step {P.step}) {settState()}")
})
::events.on("FactionTurnStart", function(p) {
    let n = p?.faction?.name
    if (P.step != "start" && P.step != "dying") {
        let st = settState()
        if (st != lastBergen)
            say($"settlement @ {n} turn start: {st}")
        lastBergen = st
    }
    if (P.step != "start" && P.step != "dying" && P.step != "done" && (n == P.a || n == P.b))
        describe($"FactionTurnStart", n == "slave" ? P.a : n)
})
