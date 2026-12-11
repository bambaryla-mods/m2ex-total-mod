// DEV TEST (2026-12-06, border invasions; plan docs/superpowers/plans/2026-12-06-border-invasions.md).
// Copy to script/ss63/dev_hooks.nut to run on claude_test.sav; DELETE that copy after testing.
// Logs "ss63.invt: PASS|FAIL|INFO <case> <detail>" and the last line "ss63.invt: DONE pass=N fail=M".

let U = require("ss63.util")

let P = { step = "pure", ticks = 0, pass = 0, fail = 0 }

function say(msg) {
    error($"ss63.invt: {msg}\n")
}
function check(ok, name, detail = "") {
    if (ok)
        P.pass++
    else
        P.fail++
    say($"{ok ? "PASS" : "FAIL"} {name} {detail}")
}

// held back under the strictest gate (nothing fired): guns, and staged units unless the faction has no open unit at all
// (then its earliest stage's units come)
let STRICT = { guns = false, fired = {} }
function heldFn(fac) {
    let R = require("ss63.invasion_rosters")
    local open = false, first = null
    foreach (t in ["militia", "prof", "elite"])
        foreach (u in R[fac][t])
            if (!u?.g) {
                if (u?.e == null)
                    open = true
                else if (first == null || u.d < first)
                    first = u.d
            }
    return @(u) u?.g || (u?.e != null && (open || u.d > first))
}

function rosterUnit(fac, n) {
    let R = require("ss63.invasion_rosters")
    foreach (t in ["militia", "prof", "elite"])
        foreach (u in R[fac][t])
            if (u.n == n)
                return u
    return null
}

// ---- Task 2: pure composition -------------------------------------------------------------------------------------
function pureTests() {
    let I = require("ss63.invasions")
    let D = require("ss63.invasion_data")
    let R = require("ss63.invasion_rosters")
    check(I.stackCount(0, 0, 3) == 1, "stackCount 0+0 medium = 1", $"{I.stackCount(0, 0, 3)}")
    check(I.stackCount(8, 10, 5) == 27, "stackCount 8+10 very hard = 27", $"{I.stackCount(8, 10, 5)}")
    check(I.stackCount(3, 2, 1) == 3, "stackCount 3+2 very easy = 3 (2.5 rounds up)", $"{I.stackCount(3, 2, 1)}")
    check(I.stackCount(4, 1, 4) == 6, "stackCount 4+1 hard = 6", $"{I.stackCount(4, 1, 4)}")
    let hell = I.tierCounts(7, 20)
    check(hell.militia + hell.prof + hell.elite == 20 && hell.elite == 8, "tierCounts hell", $"{hell.militia}/{hell.prof}/{hell.elite}")
    let ve = I.tierCounts(1, 20)
    check(ve.militia == 16 && ve.elite == 0 && ve.militia + ve.prof + ve.elite == 20, "tierCounts very easy", $"{ve.militia}/{ve.prof}/{ve.elite}")
    // tanarukk: small roster (5/2/3)
    let inRoster = function(fac, n) {
        foreach (t in ["militia", "prof", "elite"])
            foreach (u in R[fac][t])
                if (u.n == n)
                    return u
        return null
    }
    let tz = I.pickStack("tanarukk", 7, "t")
    check(tz.units.len() == 19, "pickStack tanarukk 19 units", $"{tz.units.len()}")
    check(tz.units.filter(@(n) inRoster("tanarukk", n) == null).len() == 0, "pickStack tanarukk all in roster")
    check(inRoster("tanarukk", tz.general)?.k == "inf", "pickStack tanarukk general infantry", tz.general)
    let a1 = I.pickStack("uruks", 3, "a"), a2 = I.pickStack("uruks", 3, "a"), b = I.pickStack("uruks", 3, "b")
    check(",".join(a1.units) == ",".join(a2.units) && a1.general == a2.general, "pickStack deterministic")
    say($"INFO seed a vs b differ: {",".join(a1.units) != ",".join(b.units)}")
    foreach (f, _ in D.HOSTILE) {
        local ok = false, det = ""
        try {
            let s = I.pickStack(f, 4, "all")
            ok = s.units.len() == 19 && s.general != null
            det = $"{s.general} + {s.units.len()}"
        }
        catch (e) {
            det = $"{e}"
        }
        check(ok, $"pickStack {f}", det)
    }
    // "gunpowder units should wait" + units wait for their own escalation stage (user 2026-12-06)
    let all = { guns = true, fired = {} }
    foreach (_f, tiers in R)
        foreach (_t, us in tiers)
            foreach (u in us)
                if (u?.e != null)
                    all.fired[u.e] <- true
    local early = [], gunsLate = 0, stagedLate = 0, full = true
    foreach (f, _ in D.HOSTILE) {
        let held = heldFn(f)
        foreach (sd in ["g1", "g2", "g3", "g4"]) {
            let s0 = I.pickStack(f, 7, sd, STRICT)
            full = full && s0.units.len() == 19
            foreach (n in [s0.general].extend(s0.units))
                if (held(inRoster(f, n)))
                    early.append($"{f}:{n}")
            foreach (n in I.pickStack(f, 7, sd, all).units) {
                if (inRoster(f, n)?.g)
                    gunsLate++
                if (inRoster(f, n)?.e != null)
                    stagedLate++
            }
        }
    }
    check(early.len() == 0 && full, "pickStack holds back guns and staged units before their stage", ", ".join(early))
    check(gunsLate > 0 && stagedLate > 0, "pickStack: they come once their stage fired", $"{gunsLate} gun, {stagedLate} staged")
    let gate = I.liveGate()
    local live = []
    foreach (f, _ in D.HOSTILE)
        foreach (n in I.pickStack(f, 7, "live").units) {
            let u = inRoster(f, n)
            if (u?.g && !gate.guns)
                live.append($"{f}:{n}")
        }
    check(live.len() == 0, "pickStack reads the live counters", $"{D.GUN_STAGE} fired {gate.guns}, {gate.fired.len()} stages fired; {", ".join(live)}")
    // review #1/#7: placement attempts = front first (rotated by stack) through every radius, own land before any other
    // non-player land, the other points in distance order (never rotated)
    let pts = { front = [[1, 1], [2, 2]], rest = [[10, 10], [20, 20], [30, 30]] }
    let at = I.spawnOrder(pts, 3)
    let key = @(a) $"{a.x},{a.y},{a.r},{a.own}"
    check(key(at[0]) == "2,2,3,true" && key(at[1]) == "2,2,6,true" && key(at[2]) == "2,2,10,true", "spawnOrder: front point widens first",
        at.len() > 2 ? $"{key(at[0])} {key(at[1])} {key(at[2])}" : "short")
    check(at.len() > 6 && key(at[3]) == "1,1,3,true" && key(at[6]) == "10,10,3,true", "spawnOrder: rest after the whole front, nearest first",
        at.len() > 6 ? $"{key(at[3])} {key(at[6])}" : "short")
    let firstAny = at.filter(@(a) !a.own)
    check(firstAny.len() > 0 && key(firstAny[0]) == "2,2,3,false" && at.len() == 30, "spawnOrder: own land before any land", $"{at.len()} attempts")
    let me = ::game.localFaction()
    let fr = I.fullRegions(me)
    check(typeof fr == "integer" && fr >= 0, "fullRegions(player)", $"{me?.name} {fr}")
}

// ---- Task 3: player-only hunter mode -------------------------------------------------------------------------------
// an alive hostile faction other than the player
function anyHostile() {
    let D = require("ss63.invasion_data")
    foreach (n in ["uruks", "yrch", "goblins", "adunaim", "rhun", "imperium", "noldor", "ondonti", "scros", "duergar", "laconum", "tanarukk"]) {
        let f = U.factionNamed(n)
        if (f != null && U.arrived(f) && (n in D.HOSTILE))
            return f
    }
    return null
}

function ownerOf(t) {
    if (t == null)
        return null
    return t.kind == "city" ? t.settlement?.owner?.name : t.army?.faction?.name
}

function huntTests() {
    let EM = require("ss63.evil_marches")
    let Sp = require("ss63.spawn")
    let me = ::game.localFaction()
    let f = anyHostile()
    check(f != null, "hunt: a hostile faction is alive", $"{f?.name}")
    if (f == null)
        return
    // a rebel town: "city" mode would go for it, "player" mode must not
    local reb = null
    let c = ::game.campaign()
    for (local i = 0; i < c.settlementCount && reb == null; ++i) {
        let s = c.settlement(i)
        if (s != null && s.valid && s.owner?.name == "slave")
            reb = s
    }
    check(reb != null, "hunt: a rebel town exists", $"{reb?.name}")
    if (reb == null)
        return
    let unit = require("ss63.invasions").pickStack(f.name, 3, "hunt").general
    let army = Sp.spawnNear(f, reb.tileX, reb.tileY, unit, { radius = 4 })
    check(army != null, "hunt: spawned a test stack", $"{f.name} {unit} near {reb.name}")
    if (army == null)
        return
    try { c.setStance(::Enum.DiplomaticRelation.war, f, me) } catch (e) { say($"INFO war set failed: {e}") }
    let tc = EM.nearestTarget(f, army, "city")
    say($"INFO city mode picks {ownerOf(tc)}")
    let tp = EM.nearestTarget(f, army, "player")
    check(ownerOf(tp) == me.name, "hunt: player mode targets the player", $"{tp?.kind} {ownerOf(tp)}")
}

// ---- Task 4: fire, schedule, lock, placement, AI stance --------------------------------------------------------------
let T4 = { f1 = null, f2 = null, dead = null, tiles = {}, labels = [], cwTurns = 0, atEnd = -1, ltgdSeen = false }

::events.on("FactionTurnStart", function(e) {
    if (e?.faction?.name == ::game.localFaction()?.name)
        T4.cwTurns++
})

::events.on("calculateLtgd", function(p) {
    if (T4.f2 == null || T4.ltgdSeen)
        return
    try {
        let l = p?.ltgd ?? p
        if (l?.faction?.name != T4.f2)
            return
        T4.ltgdSeen = true
        let a = l.attitudeTowards(::game.localFaction().id)
        check(a?.invasionType == 1 && a?.invadePriority == require("ss63.invasion_data").INVADE_PRIORITY,
            "ltgd: invader steered at the player", $"type {a?.invasionType} prio {a?.invadePriority} policy {l?.policy}")
    }
    catch (e) {
        check(false, "ltgd readback threw", $"{e}")
    }
})

function regionOwner(label) {
    let rec = ::game.campaign().findCharacterByLabel(label)
    let army = rec?.character?.army
    if (army == null)
        return null
    return ::stratMap.region(army.regionId)?.faction?.name
}

function tileOf(label) {
    let a = ::game.campaign().findCharacterByLabel(label)?.character?.army
    return a == null ? null : $"{a.tileX},{a.tileY}"
}

// the running-save case (user 2026-12-06): stacks already standing get their held-back units swapped by regate()
function regateTests(labels) {
    let I = require("ss63.invasions")
    let R = require("ss63.invasion_rosters")
    let c = ::game.campaign()
    let ch = c.findCharacterByLabel(labels[0])?.character
    let army = ch?.army
    let fac = ch?.faction?.name
    let held = heldFn(fac)
    // plant held-back units: two ordinary slots, and the general's own unit when the engine lets it be swapped
    local planted = []
    foreach (t in ["elite", "prof", "militia"])
        foreach (u in R[fac][t])
            if (held(u)) {
                if (planted.len() < 2)
                    planted.append(u.n)
            }
    foreach (n in planted) {
        for (local i = 1; i < army.unitCount; ++i) {   // from the front: the units planted so far sit at the back
            let un = army.unit(i)
            if (un.general == null && un.id != ch.bodyguard?.id) {
                un.kill()
                break
            }
        }
        army.createUnit(n, 2, 0, 0, -1)
    }
    // (no swapBodyguard here: on these generals it is a fatal engine assert, 2026-12-06)
    let genUnit = army.unit(0).type.name
    say($"INFO regate plant in {fac}: {", ".join(planted)}; general's unit {genUnit}")
    let countOf = @(l) c.findCharacterByLabel(l)?.character?.army?.unitCount ?? -1
    let before = labels.map(countOf)
    let rg = I.regate(STRICT)
    local left = []
    foreach (l in labels) {
        let a = c.findCharacterByLabel(l)?.character?.army
        for (local i = 0; i < (a?.unitCount ?? 0); ++i) {
            let un = a.unit(i)
            let u = rosterUnit(fac, un.type.name)
            if (u != null && held(u) && i > 0 && un.general == null && !un.isGeneralUnit)
                left.append($"{l}:{u.n}")
        }
    }
    check(rg.swapped >= planted.len() && rg.kept == 0, "regate: held-back units swapped",
        $"armies {rg.armies} swapped {rg.swapped} kept {rg.kept} generals {rg.generals}")
    check(left.len() == 0, "regate: no held-back unit left", ", ".join(left))
    check(",".join(labels.map(countOf)) == ",".join(before), "regate: stacks keep their size", ",".join(labels.map(countOf)))
    let gen = c.findCharacterByLabel(labels[0])
    let lead = gen?.character?.army?.unit(0)?.type?.name
    check(gen != null && gen.isAlive && lead == genUnit, "regate: the general and his own unit untouched",
        $"{lead} (was {genUnit}), bodyguard {gen?.character?.bodyguard?.type?.name}")
    let again = I.regate(STRICT)
    check(again.swapped == 0, "regate: a second pass changes nothing", $"{again.swapped}")
}

function fireTests() {
    let I = require("ss63.invasions")
    let D = require("ss63.invasion_data")
    let N = require("ss63.neighbours")
    let c = ::game.campaign()
    let me = ::game.localFaction()
    // f1: a hostile faction, bordering the player when one does; scheduled for now -> fires at the next player turn
    // f2: another hostile faction that does NOT border the player -> fired directly (fallback placement)
    let alive = []
    foreach (n, _ in D.HOSTILE) {
        let f = U.factionNamed(n)
        if (f != null && U.arrived(f))
            alive.append(n)
        else if (T4.dead == null)
            T4.dead = n
    }
    alive.sort()
    foreach (n in alive)
        if (T4.f1 == null && N.isNeighbour(n))
            T4.f1 = n
    foreach (n in alive)
        if (T4.f2 == null && n != T4.f1 && !N.isNeighbour(n))
            T4.f2 = n
    if (T4.f1 == null)
        foreach (n in alive)
            if (T4.f1 == null && n != T4.f2)
                T4.f1 = n
    say($"INFO f1 {T4.f1} f2 {T4.f2} dead/waiting {T4.dead}")
    let f2 = U.factionNamed(T4.f2)
    let want = I.stackCount(I.fullRegions(me), I.fullRegions(f2), require("ss63.difficulty").rank())
    let r = I.fire(T4.f2)
    check(r.requested == want, "fire: stack count follows the formula", $"{r.requested} want {want}")
    check(r.placed == r.requested, "fire: every stack placed (no shared border)", $"{r.placed}/{r.requested}")
    check(c.checkStance(::Enum.DiplomaticRelation.war, f2, me), "fire: at war")
    check(c.isForeverWar(f2, me), "fire: forever war")
    let hunters = {}
    foreach (h in ::persistent?.evilMarches?.hunters ?? [])
        hunters[h.label] <- h.mode
    local onCw = 0, notHunting = 0
    foreach (l in r.labels) {
        if (regionOwner(l) == me.name)
            onCw++
        if (hunters?[l] != "player")
            notHunting++
        T4.tiles[l] <- tileOf(l)
    }
    T4.labels = r.labels
    local short = 0
    foreach (l in r.labels) {
        let a = ::game.campaign().findCharacterByLabel(l)?.character?.army
        if ((a?.unitCount ?? 0) != 20)
            short++
    }
    check(short == 0, "fire: every stack has 20 units", $"{short} short")
    regateTests(r.labels)
    // review #3/#6: a faction with no roster (svart) must not get a war lock, a done mark or a throw
    let sv = U.factionNamed("svart")
    if (sv != null && U.arrived(sv)) {
        local rs = null
        try { rs = I.fire("svart") } catch (e) { say($"INFO fire svart threw {e}") }
        check(rs != null && rs.placed == 0 && I.state().done?.svart == null && !c.isForeverWar(sv, me), "fire: no roster burns nothing")
        I.schedule("svart", 0)
    }
    check(onCw == 0, "fire: no stack on player land", $"{onCw}")
    check(notHunting == 0 && r.labels.len() == r.placed, "fire: every stack hunts the player", $"{notHunting} of {r.labels.len()}")
    check(I.state().done?[T4.f2] != null, "fire: recorded as done")
    // Task 5: the letter and the Chronicle row
    check(require("ss63.letters").fired($"invasion:{T4.f2}"), "letter: invasion letter sent", $"invasion:{T4.f2}")
    let rows = (::persistent?.annals?.rows ?? []).filter(@(r) r.kind == "invasion")
    check(rows.len() > 0, "letter: Chronicle row", rows.len() > 0 ? $"[{rows.top().title}] {rows.top().body}" : "")
    I.schedule(T4.f1, 0)
    check(I.state().due?[T4.f1] != null, "schedule: f1 due", $"{I.state().due?[T4.f1]}")
    if (T4.dead != null) {
        I.schedule(T4.dead, 0)
        check(I.state().due?[T4.dead] != null, "schedule: dead/waiting due", T4.dead)
    }
    else
        say("INFO no dead/waiting hostile faction to test")
}

function afterTurnTests() {
    let I = require("ss63.invasions")
    let c = ::game.campaign()
    let me = ::game.localFaction()
    let f1 = U.factionNamed(T4.f1)
    check(I.state().done?[T4.f1] != null && I.state().due?[T4.f1] == null, "turn: f1 fired at the player's turn start")
    check(c.isForeverWar(f1, me), "turn: f1 forever war")
    if (T4.dead != null)
        check(I.state().due?[T4.dead] != null && I.state().done?[T4.dead] == null, "turn: dead/waiting stays due")
    let sv = U.factionNamed("svart")
    if (sv != null && U.arrived(sv))
        check(I.state().done?.svart == null && !c.isForeverWar(sv, me), "turn: a non-hostile due faction never invades")
    local moved = 0, alive = 0
    foreach (l in T4.labels) {
        let now = tileOf(l)
        if (now != null)
            alive++
        if (now != null && now != T4.tiles[l])
            moved++
    }
    check(moved > 0, "turn: f2 stacks moved on their turn", $"{moved} of {alive} alive ({T4.labels.len()} spawned)")
    check(T4.ltgdSeen, "turn: calculateLtgd ran for f2")
}

function endTurn() {
    T4.atEnd = T4.cwTurns
    ::ui.events.clear()
    say($"INFO endTurn -> {::ui.endTurn()}")
    P.ticks = 0
}

::events.on("campaignTick", function(...) {
    if (!U.mapUp() || P.step == "done")
        return
    P.ticks++
    if (P.ticks < 200)
        return
    try {
        if (P.step == "pure") {
            pureTests()
            P.step = "hunt"
        }
        else if (P.step == "hunt") {
            huntTests()
            P.step = "fire"
        }
        else if (P.step == "fire") {
            fireTests()
            endTurn()
            P.step = "turn"
        }
        else if (P.step == "turn") {
            if (T4.cwTurns == T4.atEnd) {
                if (P.ticks % 3000 == 0 && ::ui.canEndTurn()) {
                    ::ui.events.clear()
                    say($"INFO stuck? endTurn -> {::ui.endTurn()}")
                }
                return
            }
            if (P.ticks < 500)
                return
            afterTurnTests()
            P.step = "letters"
        }
        else if (P.step == "letters") {
            let r = require("dev.letter_matrix").run()
            let mod = r.lines.filter(@(l) l.indexof("LTEST MODULE invasions:") != null)
            check(mod.len() == 1 && mod[0].indexof(": 0 samples") == null, "letters: invasion samples", mod.len() > 0 ? mod[0] : "none")
            check(r.fail == 0, "letters: matrix clean", $"fail={r.fail}")
            // Task 6: a save for dev/invasion_reload_hooks.nut (lock must survive save/load)
            check(::game.save("claude_invasion_test"), "save: claude_invasion_test.sav written")
            P.step = "done"
            say($"DONE pass={P.pass} fail={P.fail}")
        }
    }
    catch (e) {
        check(false, $"step {P.step} threw", $"{e}")
        P.step = "done"
        say($"DONE pass={P.pass} fail={P.fail}")
    }
})
