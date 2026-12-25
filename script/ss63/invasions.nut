// Border invasions (CORE module, 2026-12-06; spec docs/superpowers/specs/2026-12-06-border-invasions-design.md).
// When the Commonwealth first borders a hostile faction (invasion_data.HOSTILE), that faction declares a war that can
// never end within 1..20 turns and gets an invasion force of its own units on the shared border, which hunts the
// Commonwealth (evil_marches hunters, mode "player"); its campaign AI is steered into an immediate invasion as well.
// Active only while the local player is the Commonwealth. Event handlers only: no game state at the top level.
//
// Trigger: neighbours.onGained, plus a map-ready sweep of neighbours.ever() (the first border reading on a save counts
// as meeting: user, 2026-12-06 "it just starts now"). Countdown checked at the Commonwealth's turn start; a faction that
// is dead or still a waiting arriver when it runs out stays due until it is alive.
// Stacks = round((Commonwealth full realm regions + invader full realm regions) x MULT[difficulty]), at least 1, no cap;
// each STACK units of the invader's own roster in the difficulty's militia/professional/elite ratio.
// The war is locked for the pair (Campaign.setForeverWar), re-applied on map open and at the invader's turn start.
//
// State (saved): ::persistent.invasions = { due = { name = turn }, done = { name = turn } }
// API: fire(name) -> { requested, placed, labels, x, y }, schedule(name, inTurns), state(), and the pure maths below.

let U = require("ss63.util")
let D = require("ss63.invasion_data")
let R = require("ss63.invasion_rosters")
let N = require("ss63.neighbours")
let Sp = require("ss63.spawn")
let { max, abs, min } = require("math")

const CW = "commonwealth"

function say(msg) {
    error($"ss63.invasions: {msg}\n")
}

function S() {
    return U.saved("invasions", { due = {}, done = {} })
}

function state() {
    return S()
}

function turnNow() {
    return ::game.campaign()?.turnNumber ?? 0
}

function active() {
    return ::game.localFaction()?.name == CW
}

let TIERS = ["militia", "prof", "elite"]
let KINDS = ["inf", "missile", "cav"]

function rankOr(rank) {
    return (rank == null || rank < 0 || rank >= D.MULT.len()) ? 3 : rank   // unknown = medium
}

// stacks = round((cwFull + invFull) x MULT[rank]), at least 1, no cap
function stackCount(cwFull, invFull, rank) {
    let x = (cwFull + invFull) * D.MULT[rankOr(rank)]
    return max(1, (x + 0.5).tointeger())
}

// split n by integer percents (largest remainder): pct = [a, b, c] summing to 100 -> [na, nb, nc] summing to n
function splitBy(pct, n) {
    let out = []
    let rest = []
    local left = n
    for (local i = 0; i < pct.len(); ++i) {
        out.append((pct[i] * n) / 100)
        left -= out[i]
        rest.append({ i, r = (pct[i] * n) % 100 })
    }
    rest.sort(function(a, b) {
        if (a.r != b.r)
            return b.r <=> a.r
        return a.i <=> b.i
    })
    for (local k = 0; left > 0; k = (k + 1) % rest.len(), --left)
        out[rest[k].i]++
    return out
}

function tierCounts(rank, n) {
    let s = splitBy(D.RATIO[rankOr(rank)], n)
    return { militia = s[0], prof = s[1], elite = s[2] }
}

// seeded pick from a non-empty array
function draw(arr, seed) {
    return arr[U.hash(seed) % arr.len()]
}

// The gate: which roster units may come now. { guns = bool, fired = { ESC_X = true } }.
// Units wait for the escalation stage that unlocks them in their faction's own recruitment (u.e; user 2026-12-06: "too
// big of a challenge before I have access to elite units"); gun units (u.g) also wait for D.GUN_STAGE.
function liveGate() {
    let c = ::game.campaign()
    let fired = {}
    let seen = { [D.GUN_STAGE] = true }
    foreach (_fac, tiers in R)
        foreach (_t, us in tiers)
            foreach (u in us)
                if (u?.e != null)
                    seen[u.e] <- true
    foreach (e, _ in seen)
        if ((c.getEventCounter(e) ?? 0) >= 1)
            fired[e] <- true
    return { guns = D.GUN_STAGE in fired, fired }
}

// the open-unit test for faction fac under gate. A faction with no open unit at all gets the units of its earliest
// stage, so an early invasion still has an army.
function openFn(fac, gate) {
    let gunOk = @(u) gate.guns || !u?.g
    let isOpen = @(u) gunOk(u) && (u?.e == null || (u.e in gate.fired))
    local any = false
    local first = null
    foreach (t in TIERS)
        foreach (u in R?[fac]?[t] ?? []) {
            if (isOpen(u))
                any = true
            else if (gunOk(u) && u?.d != null && (first == null || u.d < first))
                first = u.d
        }
    if (any || first == null)
        return isOpen
    return @(u) gunOk(u) && (u?.e == null || (u.e in gate.fired) || u.d <= first)
}

// the units of tier t (of kind k when given) in faction fac's roster that pass ok: unit tables { n, k, g, e, d }.
// Always a fresh array, never the roster's own (final review #4).
function pool(fac, t, k = null, ok = null) {
    return (R?[fac]?[t] ?? []).filter(@(u) (k == null || u.k == k) && (ok == null || ok(u)))
}

// candidates for one slot of tier t, kind k: same tier and kind; then any kind of that tier; then the adjacent tiers
// (militia: prof, elite; elite: prof, militia; prof: militia and elite, alternating by slot)
function candidates(fac, t, k, slot, ok) {
    local c = pool(fac, t, k, ok)
    if (c.len() > 0)
        return c
    c = pool(fac, t, null, ok)
    if (c.len() > 0)
        return c
    let order = t == "militia" ? ["prof", "elite"] : t == "elite" ? ["prof", "militia"]
        : (slot % 2 == 0 ? ["militia", "elite"] : ["elite", "militia"])
    foreach (o in order) {
        c = pool(fac, o, k, ok)
        if (c.len() > 0)
            return c
        c = pool(fac, o, null, ok)
        if (c.len() > 0)
            return c
    }
    return []
}

// the general's own unit: professional or elite infantry, else any infantry, else anything open
function generalPool(fac, ok) {
    local gpool = pool(fac, "prof", "inf", ok).extend(pool(fac, "elite", "inf", ok))
    if (gpool.len() == 0)
        gpool = pool(fac, "militia", "inf", ok)
    if (gpool.len() == 0)
        gpool = pool(fac, "militia", null, ok).extend(pool(fac, "prof", null, ok)).extend(pool(fac, "elite", null, ok))
    return gpool
}

// one stack: { general = unit type, units = [unit types x (STACK - 1)] }; the same seed gives the same stack.
// gate: see liveGate(); null = the live escalation counters.
function pickStack(fac, rank, seed, gate = null) {
    let ok = openFn(fac, gate ?? liveGate())
    let counts = tierCounts(rank, D.STACK)
    let gpool = generalPool(fac, ok)
    if (gpool.len() == 0)
        throw $"no roster for {fac}"
    let gen = draw(gpool, $"{seed}|general")
    // the general's unit takes one place of its own tier (of a higher one when that tier has no place left)
    local gt = pool(fac, "elite").indexof(gen) != null ? "elite" : (pool(fac, "prof").indexof(gen) != null ? "prof" : "militia")
    foreach (t in [gt, "elite", "prof", "militia"])
        if (counts[t] > 0) {
            counts[t]--
            break
        }
    let mix = [D.KIND_MIX.inf, D.KIND_MIX.missile, D.KIND_MIX.cav]
    let units = []
    local slot = 0
    foreach (t in TIERS) {
        let byKind = splitBy(mix, counts[t])
        foreach (ki, k in KINDS) {
            for (local j = 0; j < byKind[ki]; ++j, ++slot) {
                let c = candidates(fac, t, k, slot, ok)
                if (c.len() > 0)
                    units.append(draw(c, $"{seed}|{slot}").n)
            }
        }
    }
    return { general = gen.n, units }
}

// realm regions (realm_data) whose every province faction f holds
function fullRegions(f) {
    if (f == null)
        return 0
    let owned = U.ownedProvinces(f)
    local n = 0
    foreach (_id, r in U.realms().byId) {
        if (r.provinces.len() == 0)
            continue
        local all = true
        foreach (p in r.provinces)
            if (!(p in owned)) {
                all = false
                break
            }
        if (all)
            n++
    }
    return n
}

// ---- the invasion -------------------------------------------------------------------------------------------------

function lock(f, cw) {
    let c = ::game.campaign()
    let atWar = @() c.checkStance(::Enum.DiplomaticRelation.war, f, cw)
    try { require("ss63.kings_oath").notOurs(f.name) } catch (_e) {}     // no war of the king's (2026-12-25)
    try {
        if (!atWar() && !c.setStance(::Enum.DiplomaticRelation.war, f, cw))   // the invader declares
            say($"war {f.name} on {CW} refused by the engine")
    }
    catch (e) {
        say($"war {f.name} on {CW} failed: {e}")
    }
    try {
        if (!c.isForeverWar(f, cw))
            c.setForeverWar(f, cw, true)
        else if (!atWar()) {
            // locked but not at war (final review #5): set the lock again, which declares the war
            c.setForeverWar(f, cw, false)
            c.setForeverWar(f, cw, true)
            say($"{f.name} / {CW}: lock re-set to restore the war -> at war {atWar()}")
        }
    }
    catch (e) {
        say($"forever war {f.name} / {CW} failed: {e}")
    }
}

function ownerAt(x, y) {
    let t = ::stratMap.tile(x, y)
    return t == null ? null : ::stratMap.region(t.regionId)?.faction?.name
}

// spawn points, best first: the invader's settlements in regions bordering the Commonwealth, then its other settlements
// nearest the Commonwealth, then its capital. -> { front = [[x, y]], rest = [[x, y]] }
function spawnPoints(f, cw) {
    let mine = []
    for (local i = 0; i < cw.settlementCount; ++i) {
        let s = cw.settlement(i)
        if (s != null)
            mine.append([s.tileX, s.tileY])
    }
    let dist = function(x, y) {
        local d = 1 << 30
        foreach (p in mine)
            d = min(d, max(abs(p[0] - x), abs(p[1] - y)))
        return d
    }
    let front = [], rest = []
    for (local i = 0; i < ::stratMap.regionCount(); ++i) {
        let r = ::stratMap.region(i)
        if (r == null || r.faction?.name != f.name)
            continue
        let s = r.settlement
        if (s == null)
            continue
        if (cw.isNeighbourRegion(r.id))
            front.append([s.tileX, s.tileY])
        else
            rest.append([s.tileX, s.tileY, dist(s.tileX, s.tileY)])
    }
    rest.sort(@(a, b) a[2] <=> b[2])
    let cap = f.capital
    if (cap != null)
        rest.append([cap.tileX, cap.tileY])
    return { front, rest = rest.map(@(p) [p[0], p[1]]) }
}

const RADII = [3, 6, 10]

// where stack k tries to stand, best first -> [{ x, y, r, own }]. First pass on the invader's own land, then on any
// land that is not the Commonwealth's. In each pass the front points (rotated by k, so stacks spread along the front)
// widen through every radius before the other points are tried, nearest the Commonwealth first, never rotated
// (final review #1/#7, 2026-12-06).
function spawnOrder(pts, k) {
    let out = []
    foreach (own in [true, false]) {
        let n = pts.front.len()
        for (local j = 0; j < n; ++j) {
            let p = pts.front[(k + j) % n]
            foreach (r in RADII)
                out.append({ x = p[0], y = p[1], r, own })
        }
        foreach (p in pts.rest)
            foreach (r in RADII)
                out.append({ x = p[0], y = p[1], r, own })
    }
    return out
}

// one stack at the first attempt that takes it; `failed` (shared by one fire) remembers attempts that found no tile,
// which more stacks can only make fuller
function placeStack(f, attempts, stack, label, failed) {
    let ownLand = @(x, y) ownerAt(x, y) == f.name
    let notPlayer = @(x, y) ownerAt(x, y) != CW
    foreach (a in attempts) {
        let id = $"{a.x},{a.y},{a.r},{a.own}"
        if (id in failed)
            continue
        let army = Sp.spawnNear(f, a.x, a.y, stack.general, { label, radius = a.r, tileOk = a.own ? ownLand : notPlayer })
        if (army != null)
            return army
        failed[id] <- true
    }
    return null
}

// ---- the letter: hindsight, "we should have seen this coming" (pools in letters_data.nut) ---------------------------

// "an army" / "four armies" / "11 armies"
function armiesPhrase(n) {
    if (n == 1)
        return "an army"
    let VO = require("ss63.letters_voice")
    return $"{VO.NUMBER?[n] ?? n} armies"
}

function invasionLetter(name, prov, n, seed) {
    let T = require("ss63.letters_data")
    let VO = require("ss63.letters_voice")
    let C = require("ss63.court")
    let pool = name == "rhun" ? T.INVASION_RHUN_B : T.INVASION_B
    return {
        title = C.draw(T.INVASION_T, [seed, "title"])(VO.short(name))
        body = C.draw(pool, [seed, "body"])(VO.people(name), prov, armiesPhrase(n))
    }
}

function provinceAt(x, y) {
    let s = ::stratMap.region(::stratMap.tile(x, y)?.regionId ?? -1)?.settlement
    if (s == null)
        return "the border"
    try {
        return require("ss63.city_names").baseOf(s) ?? s.name
    }
    catch (_e) {
        return s.name
    }
}

function sendLetter(name, out) {
    let T = require("ss63.letters_data")
    let C = require("ss63.court")
    let key = $"invasion:{name}"
    let grp = T.FAC?[name]?.grp
    let pic = T.INVASION_PIC?[grp] ?? T.INVASION_PIC.default
    let m = invasionLetter(name, provinceAt(out.x, out.y), out.placed, C.seedOf(key, turnNow(), out.x, out.y))
    require("ss63.letters").send(key, pic, m.title, m.body, { urgent = true, once = true, x = out.x, y = out.y, annal = "invasion" })
}

// the letter harness (script/dev/letter_matrix.nut): every invader, one / a few / many armies
function letterSamples() {
    let out = []
    let C = require("ss63.court")
    foreach (name, _ in D.HOSTILE)
        foreach (i, n in [1, 4, 11])
            out.append(invasionLetter(name, "Kiev", n, C.seedOf("sample", name, i)).__merge({ family = name == "rhun" ? "rhun" : "invasion" }))
    return out
}

// the roster entry of unit type n for faction fac: { u, t } or null
function rosterEntry(fac, n) {
    foreach (t in TIERS)
        foreach (u in R?[fac]?[t] ?? [])
            if (u.n == n)
                return { u, t }
    return null
}

// cut a fresh unit's men to the old unit's share of its full size (a worn unit stays worn)
function keepShare(nu, men, full) {
    if (nu == null || men == null || full == null || full <= 0 || men >= full)
        return
    nu.soldiers = max(1, (nu.soldiersMax * men / full.tofloat() + 0.5).tointeger())
}

// Invasion stacks already on the map (the user's running save, 2026-12-06): every unit the gate holds back becomes an
// open unit of the same tier and kind, keeping its experience and its share of men. The general's own unit is left as
// it is: Character.swapBodyguard on these generals is a fatal engine assert (army.cpp "doesn't have a named general",
// 2026-12-06). gate: see liveGate(); null = the live counters. Returns { armies, swapped, kept, generals }.
function regate(gate = null) {
    gate = gate ?? liveGate()
    let out = { armies = 0, swapped = 0, kept = 0, generals = 0 }
    let c = ::game.campaign()
    foreach (label in require("ss63.evil_marches").hunterLabels()) {
        if (label.indexof("ss63_inv_") != 0)
            continue
        let rec = c.findCharacterByLabel(label)
        if (rec == null || !rec.valid || !rec.isAlive)
            continue
        let ch = rec.character
        let fac = ch?.faction?.name
        let army = ch?.army ?? ch?.bodyguard?.army
        if (fac == null || !(fac in R) || army == null || !army.valid || U.battlePending(army))
            continue
        out.armies++
        let ok = openFn(fac, gate)
        let todo = []
        for (local i = 0; i < army.unitCount; ++i) {
            let un = army.unit(i)
            let e = un == null ? null : rosterEntry(fac, un.type?.name)
            if (e != null && !ok(e.u))
                todo.append({ un, e, at = i })
        }
        foreach (i, x in todo) {
            // the leader's unit: linked to him, or first in the stack (a spawned general may not be linked)
            if (x.at == 0 || x.un.general != null || x.un.isGeneralUnit || (ch.bodyguard != null && ch.bodyguard.id == x.un.id)) {
                out.generals++
                continue
            }
            let pool2 = candidates(fac, x.e.t, x.e.u.k, i, ok)
            if (pool2.len() == 0) {
                out.kept++
                continue
            }
            let pick = draw(pool2, $"{label}|regate|{i}").n
            let men = x.un.soldiers, full = x.un.soldiersMax, xp = x.un.experience ?? 0
            x.un.kill()
            let nu = army.createUnit(pick, xp, 0, 0, -1)
            if (nu == null) {
                say($"regate {label}: {x.e.u.n} removed, {pick} could not be made")
                out.kept++
                continue
            }
            keepShare(nu, men, full)
            out.swapped++
        }
        if (todo.len() > 0)
            say($"regate {label}: {todo.len()} held-back unit(s)")
    }
    say($"regate: {out.armies} invasion armies, {out.swapped} units swapped, {out.kept} not swapped, {out.generals} generals' units left")
    return out
}

// one full stack of f's own roster at spawn point k of pts, or null when there is no room
function raiseStack(f, rank, pts, k, seed, label, failed) {
    let stack = pickStack(f.name, rank, seed)
    let army = placeStack(f, spawnOrder(pts, k), stack, label, failed)
    if (army == null)
        return null
    let made = Sp.fill(army, stack.units, 0)
    if (made < stack.units.len())
        say($"{label} has {1 + made} of {1 + stack.units.len()} units")
    return army
}

// a single host on the Commonwealth's border, as near as it gets to `town` of ours; no war, no letter (provoke.nut,
// 2026-12-25)
function raiseHost(f, label, town) {
    let cw = U.factionNamed(CW)
    if (f == null || cw == null || town == null || !(f.name in R))
        return null
    let pts = spawnPoints(f, cw)
    let far = @(p) max(abs(p[0] - town.tileX), abs(p[1] - town.tileY))
    pts.front.sort(@(a, b) far(a) <=> far(b))
    return raiseStack(f, require("ss63.difficulty").rank(), pts, 0, label, label, {})
}

function fire(name) {
    let out = { requested = 0, placed = 0, labels = [], x = -1, y = -1 }
    let f = U.factionNamed(name)
    let cw = U.factionNamed(CW)
    if (f == null || cw == null || !U.arrived(f) || name == "slave") {
        say($"fire {name}: not alive, nothing done")
        return out
    }
    if (!(name in R)) {
        say($"fire {name}: no invasion roster (re-run _session_tools/gen_invasion_data.py --apply), nothing done")
        return out
    }
    let rank = require("ss63.difficulty").rank()
    let cwFull = fullRegions(cw), invFull = fullRegions(f)
    out.requested = stackCount(cwFull, invFull, rank)
    let pts = spawnPoints(f, cw)
    let turn = turnNow()
    let EM = require("ss63.evil_marches")
    let failed = {}
    for (local k = 0; k < out.requested; ++k) {
        let label = $"ss63_inv_{name}_{turn}_{k}"
        let army = raiseStack(f, rank, pts, k, $"inv|{name}|{turn}|{k}", label, failed)
        if (army == null) {
            say($"fire {name}: stack {k} found no free tile (front {pts.front.len()}, rest {pts.rest.len()})")
            continue
        }
        EM.addHunter(label, "player")
        out.labels.append(label)
        out.placed++
        if (out.x < 0) {
            out.x = army.tileX
            out.y = army.tileY
        }
    }
    say($"invasion {name}: cwFull {cwFull} invFull {invFull} rank {rank} mult {D.MULT[rankOr(rank)]} -> requested {out.requested} placed {out.placed} (front points {pts.front.len()})")
    // nothing stands: no war, no letter, the invasion stays due and tries again next turn (final review #3)
    if (out.placed == 0) {
        say($"fire {name}: no stack placed, the invasion stays due")
        return out
    }
    lock(f, cw)
    let st = S()
    if (name in st.due)
        st.due.$rawdelete(name)
    st.done[name] <- turnNow()
    try {
        sendLetter(name, out)
    }
    catch (e) {
        say($"letter for {name} failed: {e}")
    }
    return out
}

function schedule(name, inTurns) {
    let st = S()
    if (name in st.done)
        return
    st.due[name] <- turnNow() + inTurns
}

// a newly met hostile neighbour: war in COUNTDOWN_MIN..COUNTDOWN_MAX turns
function meet(name) {
    let st = S()
    if (!active() || !(name in D.HOSTILE) || (name in st.due) || (name in st.done))
        return
    let t = D.COUNTDOWN_MIN + U.hash($"{name}|{turnNow()}") % (D.COUNTDOWN_MAX - D.COUNTDOWN_MIN + 1)
    schedule(name, t)
    say($"{name} borders the Commonwealth: invasion due in {t} turns")
}

function checkDue() {
    let st = S()
    let now = turnNow()
    let ready = []
    foreach (name, t in st.due)
        if (now >= t && (name in D.HOSTILE) && U.arrived(U.factionNamed(name)))
            ready.append(name)
    foreach (name in ready)
        fire(name)
}

// ---- wiring ---------------------------------------------------------------------------------------------------------

function safe(what, fn) {
    try {
        fn()
    }
    catch (e) {
        say($"{what} failed: {e}")
    }
}

N.onGained("invasions", @(name) safe($"meet {name}", @() meet(name)))

U.onMapReady("invasions", function() {
    // once per save: stacks raised before the unit gates existed get their held-back units swapped (user 2026-12-06)
    safe("regate", function() {
        let st = S()
        if ((st?.regated ?? 0) < 1) {
            regate()
            st.regated <- 1
        }
    })
    safe("baseline sweep", function() {
        N.scan()
        foreach (name, _ in N.ever())
            meet(name)
    })
})

function relockAll() {
    let cw = U.factionNamed(CW)
    if (cw == null)
        return
    foreach (name, _ in S().done) {
        let f = U.factionNamed(name)
        if (f != null && f.status == 0)
            lock(f, cw)
    }
}

U.onMapOpen("invasions", @() safe("relock", relockAll))

::events.on("FactionTurnStart", function(e) {
    let n = e?.faction?.name
    if (n == null)
        return
    if (n == CW && active())
        safe("countdown", checkDue)
    else if (n in S().done) {
        safe($"relock {n}", function() {
            let cw = U.factionNamed(CW)
            if (cw != null)
                lock(e.faction, cw)
        })
        safe($"hunt {n}", @() require("ss63.evil_marches").hunt(n))
    }
})

// the invader's campaign AI: an immediate, top-priority invasion of the Commonwealth, intense war
::events.on("calculateLtgd", function(p) {
    let l = p?.ltgd ?? p
    let n = l?.faction?.name
    if (n == null || !(n in S().done))
        return
    safe($"ltgd {n}", function() {
        let cw = U.factionNamed(CW)
        if (cw == null)
            return
        let a = l.attitudeTowards(cw.id)
        if (a != null) {
            a.invasionType = 1
            a.invadePriority = D.INVADE_PRIORITY
        }
        l.policy = 0
    })
})

return { stackCount, tierCounts, pickStack, regate, liveGate, fullRegions, spawnOrder, fire, raiseHost, schedule, state, letterSamples }
