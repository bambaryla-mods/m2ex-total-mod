// The King's Legion (CORE module, 2026-12-03; docs/features/2026-12-02-kings-legions-design.md, plan
// docs/superpowers/plans/2026-12-03-kings-legion.md). Every crowning of the player's Commonwealth king (reigns.startReign)
// offers a legion of his school, sized by the realm rank. The player picks its maniples in the muster window
// (legion_window.nut) before the crowning turn ends; no muster = no legion this reign. Pure rules: legion_rules.nut.
//
// The Sejm Muster (2026-12-18, docs/superpowers/specs/2026-12-18-numeriil-sudmerigo-design.md): a passed Levy motion musters a
// second kind of legion through the same window: sejm = true on the pending plan, the legion, its stacks and its settling. Its
// school is the ruler's, every stack (0 too) is led by a new Legatus and gathers at a mustering ground the player picks (outposts, 2026-12-18), it outlives the king, a dead
// Legatus's maniples serve on and never desert, and only one can exist at a time (sejmBusy).
//
// State (saved): ::persistent.legions = {
//   pending = null | { king, kingName, school, line, rank, tpl, look, turn, ownTurn, starts, stacks = [ { counts = { "<tier>|<role>" -> n } } ], at }   (at = a Sejm plan's mustering ground)
//   active  = [ L ], fates = { kingLabel -> { verdict, line, wins, losses, why, men } }, done = { kingLabel -> true },
//   settling = null | { king, kingName, school, men, turn, ownTurn, starts, cities = [ { prov, name, pct } ] },
//   queue = [ pending plans behind the open one ],
//   dismissed = { legatusLabel -> true } }   (Legati sent home: company_survival must not keep their companies)
//   L = { king, kingName, school, line, look, rank, raised, wins, losses, stacks = [ { cmd, chev, bankW, bankL,
//         units = [ { name, unitType, sep } ] } ] }   (stack 0 = the king's; cmd = the commander's label)
// Not a UI module: no game access at the top level.

let U = require("ss63.util")
let RL = require("ss63.legion_rules")

const CW = "commonwealth"
const SERVICE = 20     // years a legion serves
// the 12 escalation surges (descr_events historic events, turns 55-555): how many have fired picks the armour look
let ESCALATIONS = ["ESC_ANGMAR", "ESC_MORDOR", "ESC_SVARTA", "ESC_ISENGARD", "ESC_GOBLINS", "ESC_TANARUKK", "ESC_DOMINION",
    "ESC_ADUNAIM", "ESC_EUROPA", "ESC_IMPERIUM", "ESC_UNDEAD", "ESC_HELLHOST"]

local bumps = 0
local armyHook = null   // tests: stands in for kingArmy(rec)
local kingAliveHook = null   // tests: stands in for alive(king label)
// review finding 1: a muster / settling made during a Commonwealth turn start must not count that start, and only a
// crowning while the player can act is "his own turn" (cwLive: from the first tick after the CW turn start to its end)
local tickCount = 0
local cwLive = false
let fwd = {}   // functions declared further down, called from above (Quirrel resolves names at compile time)   // the windows watch this (not saved: onMapReady bumps again when something is pending)

function say(msg) {
    error($"ss63.legions: {msg}\n")
}

function S() {
    return U.saved("legions", { pending = null, active = [], fates = {}, done = {}, settling = null, queue = [], dismissed = {} })
}

function C() {
    return ::game.campaign()
}

function turnNow() {
    return C()?.turnNumber ?? 0
}

function cw() {
    return U.factionNamed(CW)
}

function playerIsCw() {
    return ::game.localFaction()?.name == CW
}

function labelOf(rec) {
    return require("ss63.labels").ensureLabel(rec)
}

function personal(rec) {
    let first = rec?.displayFirstName ?? ""
    let last = rec?.displayLastName ?? ""
    return last == "" ? first : (first == "" ? last : $"{first} {last}")
}

function bump() {
    bumps++
}

function letter(key, title, body) {
    try {
        require("ss63.letters").send(key, "hungarian_king_coronation", title, body, { annal = "legion", urgent = true })
    }
    catch (e) {
        say($"letter {key} failed: {e}")
    }
}

function schoolIdOf(trait) {
    foreach (id, s in require("ss63.schools").SCHOOLS)
        if (s.trait == trait)
            return id
    return null
}

function escalationsReached() {
    local n = 0
    foreach (e in ESCALATIONS) {
        try {
            if ((C().getEventCounter(e) ?? 0) > 0)
                n++
        }
        catch (_e) {}
    }
    return n
}

// --- the muster plan ------------------------------------------------------------------------------------------------
function pending() {
    return S().pending
}

function kingRec(p) {
    return p == null ? null : C()?.findCharacterByLabel(p.king)
}

// the stack the king commands (his bodyguard's army when he is not its leader), or null
function kingArmy(rec) {
    if (armyHook != null)
        return armyHook(rec)
    let ch = rec?.character
    if (ch == null || !ch.valid)
        return null
    return ch.army ?? ch.bodyguard?.army
}

function placed(si) {
    local n = 0
    foreach (_k, v in S().pending.stacks[si].counts)
        n += v
    return n
}

function left(tier) {
    let p = S().pending
    if (p == null)
        return 0
    local used = 0
    foreach (s in p.stacks)
        foreach (k, v in s.counts)
            if (k.slice(0, tier.len() + 1) == tier + "|")
                used += v
    return p.tpl[tier] - used
}

// tab 0 = the king's own army (its free slots, at most 19); a Legatus's tab = a fresh stack of 19
function roomOf(si) {
    let p = S().pending
    if (p == null)
        return 0
    if (si > 0 || p?.sejm)
        return RL.STACK
    let army = kingArmy(kingRec(p))
    if (army == null)
        return 0
    let free = 20 - army.unitCount
    return free < 0 ? 0 : (free > RL.STACK ? RL.STACK : free)
}

function setCount(si, tier, role, delta) {
    let p = S().pending
    if (p == null)
        return "Nothing to muster"
    if (si < 0 || si >= p.stacks.len())
        return "No such stack"
    if (RL.TIERS.indexof(tier) == null || RL.ROLES.indexof(role) == null)
        return "No such maniple"
    let key = $"{tier}|{role}"
    let counts = p.stacks[si].counts
    let cur = counts?[key] ?? 0
    if (delta < 0) {
        if (cur <= 0)
            return "None to remove"
        counts[key] <- cur - 1
        bump()
        return null
    }
    if (left(tier) <= 0)
        return $"No {tier} maniples left"
    if (placed(si) >= roomOf(si))
        return si == 0 && !p?.sejm ? $"The king's army is full ({roomOf(0)} free)" : "This stack is full (19)"
    counts[key] <- cur + 1
    bump()
    return null
}

// --- where the Sejm's legion gathers (outposts, 2026-12-18): one of our mustering grounds; the king's gathers at the king ---
const NO_GROUND = "The Commonwealth has no mustering grounds"

function grounds() {
    return require("ss63.outposts").held("muster")
}

// the ground a Sejm plan gathers at: the chosen one, or the only one; null when the player has to choose (or has none)
function groundOf(p) {
    let gs = grounds()
    return gs.findvalue(@(s) s.name == p?.at) ?? (gs.len() == 1 ? gs[0] : null)
}

function setGround(name) {
    let p = S().pending
    if (!(p?.sejm ?? false))
        return "Nothing to muster"
    if (grounds().findindex(@(s) s.name == name) == null)
        return "No such mustering ground"
    p.at <- name
    bump()
    return null
}

// why Muster cannot go ahead now, or null
function canMuster() {
    let p = S().pending
    if (p == null)
        return "Nothing to muster"
    if (p?.sejm) {
        let at = groundOf(p)
        if (at == null)
            return grounds().len() == 0 ? NO_GROUND : "Choose a mustering ground"
        if ((at.siegeCount ?? 0) > 0)
            return $"{at.displayName} is besieged"
        foreach (si, _s in p.stacks)
            if (placed(si) > 0)
                return null
        return "Choose at least one maniple"
    }
    let rec = kingRec(p)
    if (rec == null || !rec.isAlive)
        return "The king is dead"
    let ch = rec.character
    if (ch == null || !ch.valid)
        return "The king is not on the map"
    let army = kingArmy(rec)
    if (army == null)
        return "The king has no army"
    if (army.isNavy || army.transportingNavy != null)
        return "The king is at sea"
    if ((army.inSettlement()?.siegeCount ?? 0) > 0 || (army.inFort()?.siegeCount ?? 0) > 0)
        return "The king is besieged"   // review finding 4: no spawning among the besiegers
    local total = 0
    foreach (si, _s in p.stacks) {
        let n = placed(si)
        total += n
        if (n > roomOf(si))
            return si == 0 ? $"Make room in the king's army: {roomOf(0)} free" : "A Legatus's stack holds at most 19"
    }
    if (total == 0)
        return "Choose at least one maniple"
    return null
}

// --- the plans waiting for the player ---
// one plan is open at a time. The king's goes first; a Sejm plan waits behind it and is offered for a full year of its own
function propose(p) {
    let st = S()
    let old = st.pending
    if (old != null && (p?.sejm ?? false)) {
        st.queue.append(p)
        return
    }
    if (old?.sejm)
        st.queue.append(old)
    st.pending = p
    bump()
}

function nextPlan() {
    let st = S()
    st.pending = null
    if (st.queue.len() > 0) {
        let p = st.queue[0]
        st.queue.remove(0)
        p.turn = turnNow()
        p.ownTurn = C()?.currentFaction?.name == CW
        p.starts = 0
        p.tick = tickCount
        st.pending = p
    }
    bump()
}

// why the Sejm cannot muster a legion now, or null (user: not while a levied legion already exists)
function sejmBusy() {
    let st = S()
    if (st.pending?.sejm || st.queue.len() > 0)
        return "The Sejm's Legion still waits to be mustered"
    foreach (L in st.active)
        if (L?.sejm) {
            let n = L.raised + SERVICE - turnNow()
            return $"The Sejm's Legion still serves, for {n} more {n == 1 ? "year" : "years"}"
        }
    return null
}

// a passed Sejm Muster: size 1-3 stacks of the ruler's school. fallback = the school that carried the vote. Returns a reason or null
function onSejmMuster(size, fallback = null, opts = null) {
    let busy = sejmBusy()
    if (busy != null)
        return busy
    local school = null
    local line = null
    try { line = require("ss63.cw_generals").schoolOf(cw()?.leader) } catch (_e) {}
    if (line != null && line != "")
        school = schoolIdOf(line)
    let SCH = require("ss63.schools").SCHOOLS
    if (school == null) {
        school = fallback in SCH ? fallback : "polonus"
        line = SCH[school].trait
    }
    let rank = opts?.rank ?? (::persistent?.realms?.commonwealth?.rank ?? 0)
    let tpl = RL.sejmTemplate(rank, size)
    let stacks = []
    for (local i = 0; i < tpl.stacks; ++i)
        stacks.append({ counts = {} })
    propose({ sejm = true, king = $"sejm_{turnNow()}", kingName = "the Sejm", school, line, rank, tpl, look = RL.lookOf(escalationsReached()),
        turn = turnNow(), ownTurn = C()?.currentFaction?.name == CW, starts = 0, tick = tickCount, stacks })
    letter($"legion:raise:sejm:{turnNow()}", "The Sejm's Legion",
        $"The Sejm grants the Crown a {line} legion for {SERVICE} years. Open the Army window and choose its maniples before the year is out. It gathers at one of our mustering grounds, and its Legati come with it.")
    say($"the Sejm's legion: {tpl.units} {line} maniples in {tpl.stacks} stack(s) wait to be mustered")
    return null
}

// a crowning (reigns.startReign) or the first load of a running save (decision 8). opts (tests): { rank, school }
function onCrowned(rec, how, opts = null) {
    if (rec == null || !playerIsCw())
        return
    let st = S()
    let lbl = labelOf(rec)
    if (lbl == "" || lbl in st.done)
        return
    foreach (L in st.active)
        if (L.king == lbl)
            return
    local line = opts?.school
    if (line == null)
        try { line = require("ss63.cw_generals").schoolOf(rec) } catch (_e) {}
    let school = line != null && line != "" ? schoolIdOf(line) : null
    if (school == null) {
        st.done[lbl] <- true
        say($"{personal(rec)} has no school: no legion ({how})")
        return
    }
    // review finding 6: a dead king's legion goes home now, so its maniples do not fill the new king's army
    fwd.homeDead(st)
    let rank = opts?.rank ?? (::persistent?.realms?.commonwealth?.rank ?? 0)
    let tpl = RL.template(rank)
    let stacks = []
    for (local i = 0; i < tpl.stacks; ++i)
        stacks.append({ counts = {} })
    let c = C()
    propose({ king = lbl, kingName = personal(rec), school, line, rank, tpl, look = RL.lookOf(escalationsReached()), turn = turnNow(),
        ownTurn = cwLive && c?.currentFaction?.name == CW, starts = 0, tick = tickCount, stacks })
    letter($"legion:raise:{lbl}", $"The Legion of {personal(rec)}",
        "Your legion waits to be mustered: open the Army window and choose its maniples before the year is out.")
    say($"{personal(rec)} crowned ({how}): a {line} legion of {tpl.units} maniples in {tpl.stacks} stack(s) waits to be mustered")
}

// --- muster ---------------------------------------------------------------------------------------------------------
// the armour probe (2026-12-03): createUnit's armourLevel is the upgrade COUNT (it reads back 0, 1, 2 and clamps there),
// so look k = level k - 1
function armourFor(look) {
    return look < 1 ? 0 : (look > 3 ? 2 : look - 1)
}

function isLegatus(lbl) {
    if (lbl == null || lbl == "")
        return false
    foreach (L in S().active)
        foreach (si, s in L.stacks)
            if ((si > 0 || L?.sejm) && s.cmd == lbl)
                return true
    return false
}

function legionOf(unitName) {
    foreach (L in S().active)
        foreach (si, s in L.stacks)
            foreach (u in s.units)
                if (u.name == unitName)
                    return [L, si]
    return null
}

// creates the stack's maniples in `army`, tier by tier, role by role; returns how many were made
function fillStack(army, counts, L, stack, legatusLast) {
    let armour = armourFor(L.look)
    local n = 0
    foreach (tier in RL.TIERS)
        foreach (role in RL.ROLES) {
            let k = counts?[$"{tier}|{role}"] ?? 0
            for (local i = 0; i < k; ++i) {
                let ut = RL.unitType(L.line, tier, role)
                if (army.unitCount >= 20) {
                    say($"{L.kingName}: no room for {ut}")
                    continue
                }
                let u = army.createUnit(ut, 0, armour, 0, -1)
                if (u == null) {
                    say($"{L.kingName}: createUnit failed for {ut}")
                    continue
                }
                n++
                u.name = RL.maniple(L?.sejm ? "Sejmu" : L.kingName, legatusLast, n)
                stack.units.append({ name = u.name, unitType = ut, sep = 0 })
            }
        }
    return n
}

// a Legatus: a family general of the king's school, sworn at once (the unsworn popup must not ask for him)
function spawnLegatus(f, L, i, x, y) {
    let pool = require("ss63.cw_name_pools")?[require("ss63.chronicle_data").POOL?[L.line] ?? "polish"]
    if (pool == null)
        return null
    let h = U.hash($"{turnNow()}:{L.king}:{i}")
    let lbl = $"ss63_legatus_{L.king}_{turnNow()}_{i}"   // review finding 8: the king's label keeps two kings' Legati apart
    if (!("surnames" in L))
        L.surnames <- {}
    let last = RL.pickSurname(pool.last, (h / 7) % pool.last.len(), L.surnames) ?? pool.last[(h / 7) % pool.last.len()]
    L.surnames[last] <- true
    let R = require("ss63.reigns")
    let army = require("ss63.spawn").spawnNear(f, x, y, R.BODYGUARD?[L.line] ?? "European Sword Militia",
        { name = pool.first[h % pool.first.len()], lastName = last, label = lbl, age = 35 + h % 16,
          radius = 5, family = true, type = ::Enum.CharacterType.namedCharacter })
    if (army == null)
        return null
    let rec = army.leader.record
    rec.isFamilyMember = true
    let A = require("ss63.allegiance")
    let err = A.swear(rec, A.randomLineFor(L.school, lbl))
    if (err != null)
        say($"Legatus {lbl} could not be sworn: {err}")
    try { U.saved("cwGenerals", { seen = {} }).seen[labelOf(rec)] <- true } catch (_e) {}   // his name is final (his REAL label)
    return army
}

// Muster: final. Unspent budget is lost; the pending plan becomes an active legion.
function muster() {
    let why = canMuster()
    if (why != null)
        return why
    let st = S()
    let p = st.pending
    let sejm = p?.sejm ?? false
    let f = cw()
    local x = 0
    local y = 0
    let L = { king = p.king, kingName = p.kingName, school = p.school, line = p.line, look = p.look, rank = p.rank, raised = turnNow(),
        wins = 0, losses = 0, stacks = [] }
    if (sejm) {
        L.sejm <- true
        let at = groundOf(p)
        x = at.tileX
        y = at.tileY
    }
    else {
        let rec = kingRec(p)
        let s0 = { cmd = p.king, chev = 0, bankW = 0, bankL = 0, units = [] }
        fillStack(kingArmy(rec), p.stacks[0].counts, L, s0, null)
        L.stacks.append(s0)
        x = rec.character.x
        y = rec.character.y
    }
    for (local si = sejm ? 0 : 1; si < p.stacks.len(); ++si) {
        if (placed(si) == 0)
            continue
        let la = spawnLegatus(f, L, si, x, y)
        if (la == null) {
            say($"{p.kingName}: no room for Legatus {si}: his maniples are lost")
            continue
        }
        let s = { cmd = labelOf(la.leader.record), chev = 0, bankW = 0, bankL = 0, units = [] }
        if (sejm)
            s.sejm <- true
        local shown = la.leader.record.displayLastName ?? ""
        foreach (o in L.stacks)
            if (o?.shown == shown)
                shown = ""
        if (shown == "")
            shown = RL.roman(sejm ? si + 1 : si)   // no surname, or one another stack shows: the stack's numeral keeps the names apart
        s.shown <- shown
        fillStack(la, p.stacks[si].counts, L, s, shown)
        L.stacks.append(s)
    }
    if (L.stacks.len() == 0)
        return "There is no room near the mustering grounds to gather the legion"   // nothing made: the plan stays open
    if (!sejm)
        st.done[p.king] <- true
    st.active.append(L)
    nextPlan()
    fwd.heirGuard()   // review finding 2: a fresh Legatus must not stay heir until the next turn start
    local n = 0
    foreach (s in L.stacks)
        n += s.units.len()
    letter($"legion:mustered:{p.king}", $"{RL.title(p)} Mustered", sejm
        ? $"{n} maniples of the {p.line} legion have gathered, each stack under its own Legatus. They serve the Sejm for twenty years, whoever wears the crown."
        : $"{n} maniples of the {p.line} legion stand by the king, sworn to him for twenty years or until his death.")
    say($"the legion of {p.kingName} mustered: {n} maniples in {L.stacks.len()} stack(s)")
    return null
}

// --- staying together (Task 5) ------------------------------------------------------------------------------------------
const DESERT_AT = 4   // separated at 4 Commonwealth turn starts in a row = 3 years apart: they desert

// every named unit of the Commonwealth's armies (garrisons included): name -> [units] (review finding 5: names can repeat)
function unitsByName() {
    let out = {}
    let f = cw()
    if (f == null)
        return out
    for (local a = 0; a < f.armyCount; ++a) {
        let army = f.army(a)
        if (army == null || !army.valid)
            continue
        for (local i = 0; i < army.unitCount; ++i) {
            let u = army.unit(i)
            let n = u?.name ?? ""
            if (n == "")
                continue
            if (!(n in out))
                out[n] <- []
            out[n].append(u)
        }
    }
    return out
}

// the unit stands in the same army or garrison as its commander (as its general or as one of its travelling generals)
function together(u, cmd) {
    let a = u?.army
    if (a == null || !a.valid || cmd == null || cmd == "")
        return false
    if ((a.leader?.record?.label ?? "") == cmd)
        return true
    let ba = C()?.findCharacterByLabel(cmd)?.character?.bodyguard?.army   // a king in a garrison he does not lead
    if (ba != null && ba.valid && ba.index == a.index && ba.generation == a.generation)
        return true
    for (local i = 0; i < a.characterCount; ++i)
        if ((a.character(i)?.record?.label ?? "") == cmd)
            return true
    return false
}

// review finding 9: wait while any of these units' armies is still in post-battle resolution, not only while a battle is
// open (U.battlePending(army) reads inBattle / battleOutcome / battleFinished)
function mustWait(units) {
    if (U.battlePending(null))
        return true
    foreach (u in units)
        if (u != null && u.valid && u.army != null && U.battlePending(u.army))
            return true
    return false
}

function firstBusyArmy(units) {
    foreach (u in units)
        if (u != null && u.valid && u.army != null && U.battlePending(u.army))
            return u.army
    return null
}

function removeUnits(list, why) {
    function kill() {
        foreach (u in list)
            if (u != null && u.valid)
                u.soldiers = 0
    }
    if (mustWait(list))
        U.whenSafe($"legions {why}", kill, firstBusyArmy(list))
    else
        kill()
}

function alive(lbl) {
    let r = C()?.findCharacterByLabel(lbl)
    return r != null && r.isAlive
}

function kingAlive(lbl) {
    return kingAliveHook != null ? kingAliveHook(lbl) : alive(lbl)
}

// a dead Legatus's maniples answer to the king (plan decision 7): they must rejoin him or desert
function relinkFallen(L) {
    for (local si = L.stacks.len() - 1; si >= 1; --si) {
        let s = L.stacks[si]
        if (alive(s.cmd))
            continue
        L.stacks[0].units.extend(s.units)
        L.stacks.remove(si)
        say($"the Legatus {s.cmd} of {L.kingName} is gone: {s.units.len()} maniples now answer to the king")
    }
}

function separationPass(L, live, claimed) {
    foreach (s in L.stacks) {
        let keep = []
        let gone = []
        local warn = false
        foreach (u in s.units) {
            // same-named units: the one standing with this stack's commander first, then any not yet claimed
            local lu = null
            foreach (c in live?[u.name] ?? [])
                if (!(c.id in claimed) && together(c, s.cmd)) {
                    lu = c
                    break
                }
            if (lu == null)
                foreach (c in live?[u.name] ?? [])
                    if (!(c.id in claimed)) {
                        lu = c
                        break
                    }
            if (lu == null)
                continue   // dead, disbanded or renamed: out of the legion
            claimed[lu.id] <- true
            if (together(lu, s.cmd)) {
                u.sep = 0
                keep.append(u)
                continue
            }
            u.sep++
            if (u.sep == 1)
                warn = true
            if (u.sep >= DESERT_AT)
                gone.append(lu)
            else
                keep.append(u)
        }
        s.units = keep
        let who = s.cmd == L.king ? L.kingName : (C()?.findCharacterByLabel(s.cmd)?.displayName ?? "their Legatus")
        if (warn)
            letter($"legion:apart:{s.cmd}", "The Legion Stands Apart",
                $"Maniples of the legion of {L.kingName} have been parted from {who}. Put us back with him within three years, or we go home.")
        if (gone.len() > 0) {
            removeUnits(gone, "desert")
            letter($"legion:desert:{s.cmd}", "The Legion Deserts",
                $"{gone.len()} {gone.len() == 1 ? "maniple" : "maniples"} of the legion of {L.kingName}, three years apart from {who}, have gone home.")
            say($"{gone.len()} maniple(s) of {L.kingName} deserted")
        }
    }
}

// a Legatus can never be king: hand the heir's place to the family general with the most Authority (Review Focus 2)
function heirGuard() {
    let f = cw()
    if (f == null)
        return
    local heir = null
    local best = null
    local bestA = -1
    for (local i = 0; i < f.characterRecordCount; ++i) {
        let r = f.characterRecord(i)
        if (r == null || !r.isAlive)
            continue
        let lbl = r.label ?? ""
        if (r.isHeir())
            heir = r
        if ((r.status & 1) != 0 || !r.isFamilyMember || !r.isMale || isLegatus(lbl) || r.character?.typeName != "named character")
            continue
        let a = r.authority ?? 0
        if (a > bestA) {
            best = r
            bestA = a
        }
    }
    if (heir == null || !isLegatus(heir.label ?? "") || best == null)
        return
    heir.status = heir.status & ~2   // setAsHeir does not clear the old heir's bit (probe 2026-12-03)
    best.setAsHeir(true)
    say($"the Legatus {heir.label} was heir: the heir is now {best.label}")
}

// --- going home (Task 6 core; the settling is Task 7) -------------------------------------------------------------------
let VERDICT_LINES = {
    disgraced = "they were disgraced and disbanded due to the king's inept command"
    average = "they were mostly useful and returned to their fields"
    great = "their majestic victories brought them an aura of sainthood when they came back to their cities"
}

// --- settling (Task 7) -------------------------------------------------------------------------------------------------
function settling() {
    return S().settling
}

// the Commonwealth's cities of that school, in map order
function schoolCities(school) {
    let Sc = require("ss63.schools")
    let out = []
    for (local i = 0; i < ::stratMap.regionCount(); ++i) {
        let r = ::stratMap.region(i)
        if (r == null || r.faction?.name != CW || r.settlement == null || Sc.schoolOf(r.name) != school)
            continue
        let s = r.settlement
        local shown = s.displayName ?? s.name
        try { shown = require("ss63.city_names").baseOf(s.name) ?? shown } catch (_e) {}
        out.append({ prov = r.name, name = shown, pct = 0 })
    }
    return out
}

// 10% steps; the shares always add up to 100 (taken from / given to the others, biggest first / smallest first)
function setShare(i, delta) {
    let s = S().settling
    if (s == null)
        return "Nothing to settle"
    if (i < 0 || i >= s.cities.len())
        return "No such city"
    let step = delta > 0 ? 10 : -10
    let c = s.cities[i]
    if (step > 0 && c.pct + step > 100)
        return "All the men already go there"
    if (step < 0 && c.pct < 10)
        return "No men go there"
    local other = null
    foreach (j, o in s.cities) {
        if (j == i)
            continue
        if (step > 0 ? o.pct >= 10 && (other == null || o.pct > other.pct) : (other == null || o.pct < other.pct))
            other = o
    }
    if (other == null)
        return step > 0 ? "No other city has men to give" : "There is no other city"
    c.pct += step
    other.pct -= step
    bump()
    return null
}

function settle() {
    let st = S()
    let s = st.settling
    if (s == null)
        return "Nothing to settle"
    let parts = RL.shares(s.men, s.cities.map(@(c) c.pct))
    local placed = 0
    let lines = []
    foreach (i, c in s.cities) {
        if (parts[i] <= 0)
            continue
        let r = ::stratMap.findRegion(c.prov)
        if (r == null || r.faction?.name != CW || r.settlement == null)
            continue   // lost since: those men are lost with it
        r.settlement.population = r.settlement.population + parts[i]
        placed += parts[i]
        lines.append($"{parts[i]} in {c.name}")
    }
    st.settling = null
    bump()
    letter($"legion:settled:{s.king}", "The Legion Settles",
        placed > 0 ? $"The veterans of {RL.whose(s)} have settled: " + ", ".join(lines) + "." : $"None of the veterans of {RL.whose(s)} found a home.")
    say($"the legion of {s.kingName} settled {placed} of {s.men} men")
    return null
}

// the turn ended unsettled (plan decision 4): the men are shared evenly
function settleEvenly() {
    let s = S().settling
    if (s == null)
        return
    let n = s.cities.len()
    foreach (i, c in s.cities)
        c.pct = 100 / n + (i < 100 % n ? 1 : 0)
    settle()
}

// The legion's service ends (why: "died", "served", "disgraced" or, for a Sejm's legion with no company left, "lost"): every maniple leaves the map, every Legatus with
// it, and the Chronicle gets its verdict. Returns the men who went home alive.
function goHome(L, why) {
    let st = S()
    let idx = st.active.indexof(L)
    if (idx == null)
        return 0
    st.active.remove(idx)
    let live = unitsByName()
    local men = 0
    let units = []
    foreach (s in L.stacks)
        foreach (u in s.units)
            foreach (lu in live?[u.name] ?? [])
                if (lu.valid && units.indexof(lu) == null) {
                    men += lu.soldiers ?? 0
                    units.append(lu)
                    break
                }
    removeUnits(units, "home")
    let chars = []
    let guards = []
    foreach (si, s in L.stacks) {
        let r = si > 0 || L?.sejm ? C()?.findCharacterByLabel(s.cmd) : null
        if (r != null && (r.isLeader() || r.isHeir()))
            continue   // the crown fell to him while he served (reigns.legatusCrowned): he stays, only his maniples go
        if (r != null && r.isAlive && r.character != null) {
            chars.append(r.character)
            guards.append(r.character.bodyguard)
            st.dismissed[s.cmd] <- true
        }
    }
    // review finding 3: the Legatus's own company goes with him (company_survival skips dismissed Legati)
    function dismiss() {
        foreach (ch in chars)
            if (ch.valid) {
                let bg = ch.bodyguard
                if (bg != null && bg.valid)
                    bg.soldiers = 0
                if (ch.valid)
                    ch.kill()
            }
    }
    if (mustWait(guards))
        U.whenSafe("legions legati", dismiss, firstBusyArmy(guards))
    else
        dismiss()
    let v = why == "disgraced" ? "disgraced" : RL.verdict({ disbanded = false, wins = L.wins, losses = L.losses })
    let line = L?.sejm && v == "disgraced" ? "they were disgraced and disbanded after inept command" : VERDICT_LINES[v]
    if (!L?.sejm)   // the Chronicle keeps these per king
        st.fates[L.king] <- { verdict = v, line, wins = L.wins, losses = L.losses, why, men }
    if (why != "disgraced" && why != "lost" && men > 0) {
        settleEvenly()   // an older settling still open is closed first
        let cities = schoolCities(L.school)
        if (cities.len() > 0) {
            let n = cities.len()
            foreach (i, c in cities)
                c.pct = 100 / n + (i < 100 % n ? 1 : 0)
            st.settling = { sejm = L?.sejm ?? false, king = L.king, kingName = L.kingName, school = L.school, men, turn = turnNow(),
                ownTurn = cwLive && C()?.currentFaction?.name == CW, starts = 0, tick = tickCount, cities }
        }
        else
            say($"no {L.school} city is ours: the {men} men of {L.kingName}'s legion are lost")
    }
    bump()
    let body = why == "lost" ? "Not one company of the Sejm's legion is left, and its Legati have laid down their command. The Sejm may be asked for another."
        : why == "disgraced" ? $"After defeat upon defeat, {RL.whose(L)} is no more: {line}."
        : why == "died" ? $"With {L.kingName} dead, his legion goes home: {line}." : $"Twenty years served, {RL.whose(L)} goes home: {line}."
    letter($"legion:home:{L.king}", why == "lost" ? "The Sejm's Legion Is Lost" : why == "disgraced" ? "The Legion Disbanded" : "The Legion Goes Home", body)
    say($"the legion of {L.kingName} went home ({why}, {v}): {men} men, {L.wins} wins, {L.losses} defeats")
    return men
}

// --- chevrons (Task 6) -------------------------------------------------------------------------------------------------
// battle_ledger record: every stack with a maniple in the battle takes the result once, if its maniples made contact;
// then every maniple of that stack carries exactly the stack's chevrons (the engine's own experience gain is overwritten)
function onBattleRecord(rec) {
    let res = rec?.cw?.result
    if (res == null || !playerIsCw())
        return
    let hits = []   // [L, si, contact]
    foreach (row in rec.cw?.units ?? []) {
        let hit = legionOf(row?.name ?? "")
        if (hit == null)
            continue
        local found = null
        foreach (h in hits)
            if (h[0] == hit[0] && h[1] == hit[1])
                found = h
        let contact = (row?.killed ?? 0) > 0 || (row?.lost ?? 0) > 0
        if (found == null)
            hits.append([hit[0], hit[1], contact])
        else if (contact)
            found[2] = true
    }
    let counted = []
    let fought = []
    let disband = []
    foreach (h in hits) {
        if (!h[2])
            continue   // a draw-like withdrawal: no contact, nothing changes
        let L = h[0]
        let s = L.stacks[h[1]]
        let n = RL.battle(s, res)
        s.chev = n.chev
        s.bankW = n.bankW
        s.bankL = n.bankL
        fought.append(s)
        if (counted.indexof(L) == null && (res == 2 || res == 0)) {
            counted.append(L)
            if (res == 2)
                L.wins++
            else
                L.losses++
        }
        if (n.disband && disband.indexof(L) == null)
            disband.append(L)
    }
    function stamp() {
        let live = unitsByName()
        foreach (s in fought)
            foreach (u in s.units)
                foreach (lu in live?[u.name] ?? [])
                    if (lu.valid && (s?.sejm || together(lu, s.cmd)))
                        lu.experience = s.chev
    }
    if (fought.len() > 0) {
        if (U.battlePending(null))
            U.whenSafe("legions chevrons", stamp)
        else
            stamp()
    }
    foreach (L in disband)
        goHome(L, "disgraced")
}

require("ss63.battle_ledger").onBattle("legions", function(rec) {
    try {
        onBattleRecord(rec)
    }
    catch (e) {
        say($"battle failed: {e}")
    }
})

// --- turns ------------------------------------------------------------------------------------------------------------
function turnTick() {
    let st = S()
    let set = st.settling
    if (set != null && (set?.tick ?? -1) != tickCount) {
        set.starts++
        if (RL.pendingExpired(set.ownTurn, set.starts))
            settleEvenly()
    }
    foreach (L in clone st.active) {
        if (!L?.sejm && !kingAlive(L.king))
            goHome(L, "died")
        else if (turnNow() >= L.raised + SERVICE)
            goHome(L, "served")
    }
    if (st.active.len() > 0) {
        let live = unitsByName()
        let claimed = {}
        foreach (L in clone st.active) {
            if (L?.sejm) {   // no desertion: whoever leads them leads them
                local left = 0
                foreach (s in L.stacks) {
                    s.units = s.units.filter(@(u) u.name in live)
                    left += s.units.len()
                }
                if (left == 0)
                    goHome(L, "lost")
                continue
            }
            relinkFallen(L)
            separationPass(L, live, claimed)
        }
        heirGuard()
    }
    let p = st.pending
    if (p != null && (p?.tick ?? -1) != tickCount) {
        p.starts++
        if (RL.pendingExpired(p.ownTurn, p.starts)) {
            if (!p?.sejm)
                st.done[p.king] <- true
            nextPlan()
            letter($"legion:lost:{p.king}", "The Legion Never Mustered",
                $"The year passed and no legion was mustered: the men went home without ever serving {p.kingName}.")
            say($"the legion of {p.kingName} was never mustered")
        }
    }
}

fwd.heirGuard <- heirGuard
fwd.homeDead <- function(st) {
    foreach (L in clone st.active)
        if (!L?.sejm && !kingAlive(L.king))
            goHome(L, "died")
}

::events.on("campaignTick", function(...) {
    tickCount++
    if (!cwLive && U.mapUp() && playerIsCw() && C()?.currentFaction?.name == CW)
        cwLive = true
})

::events.on("FactionTurnEnd", function(e) {
    if (e?.faction?.name == CW)
        cwLive = false
})

::events.on("BecomesFactionLeader", function(e) {
    if (!U.mapUp() || e?.faction?.name != CW || !playerIsCw())
        return
    try {
        heirGuard()
    }
    catch (err) {
        say($"heir guard failed: {err}")
    }
})

::events.on("FactionTurnStart", function(e) {
    if (!U.mapUp() || e?.faction?.name != CW || !playerIsCw())
        return
    cwLive = false   // the player acts from the next tick
    try {
        turnTick()
    }
    catch (err) {
        say($"turn failed: {err}")
    }
})

// decision 8: a running save whose king has no legion record yet is offered one now, once
U.onMapReady("legions", function() {
    if (!playerIsCw())
        return
    let st = S()
    if (st.pending != null)
        bump()
    if (st.pending != null && !st.pending?.sejm)
        return
    let cur = require("ss63.reigns").view()?.cur
    if (cur == null)
        return
    let rec = C()?.findCharacterByLabel(cur.label)
    if (rec != null && rec.isAlive)
        onCrowned(rec, "init")
})

return { state = S, pending, seq = @() bumps, setCount, left, roomOf, canMuster, grounds, groundOf, setGround, NO_GROUND, onCrowned, onSejmMuster, sejmBusy, turnTick, muster, armourFor, isLegatus,
    legionOf, onBattleRecord, goHome, settling, setShare, settle, mustWait, wasLegatus = @(lbl) lbl in S().dismissed,
    setArmyHook = function(fn) { armyHook = fn },
    setKingAliveHook = function(fn) { kingAliveHook = fn } }
