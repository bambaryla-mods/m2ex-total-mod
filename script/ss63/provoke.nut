// Provoke (CORE module, 2026-12-25; spec docs/superpowers/specs/2026-12-25-provoke-neighbour-design.md).
// The Commonwealth frees the world and does not start wars, and the AI seldom starts them either: the Provoke tab of the
// Espionage window (espionage.nut) makes a neighbour do it. Allies and protectorates too ("Traitors and evil!", user).
//
// ask(name) only notes it. At that faction's next turn start:
//   - its field armies of MIN_UNITS or more within TURNS turns' march of one of our towns are picked, ARMIES at most,
//     nearest first; when there is none, one host of its own units is raised on the border (invasions.raiseHost).
//     Neither: it tries again next turn, and the tab says so.
//   - it declares an ordinary war (never a forever war), the Chronicle says who attacked whom, and the armies march on the
//     town or field army of ours that is the shortest walk away (evil_marches.orderTo gives the order).
// The orders are repeated at each of its turns until it besieges us or fights us, until no army of it is left near, or
// until MARCH turns have passed; peace, its death or a lost border before the start end it as well. Then its own AI leads
// the armies again. A battle one side withdrew from does not count.
// Never touched: garrisons, pinned ambushes, registered hunters. Not on the list: the dead factions (their AI leads them,
// user 2026-12-06). The invasion countdown of invasions.nut runs on by itself.
//
// State (saved): ::persistent.provoke = { jobs = { faction -> { stage = "asked"|"march", rel, until, host, stuck? } } }
// API: rows() -> [{ name, shown, rel = "peace"|"war"|"ally"|"vassal"|"lord", armies, town, stage = ""|"asked"|"march", left,
//      stuck }],
//      ask(name) -> error string or null, callOff(name), jobs()

let U = require("ss63.util")
let N = require("ss63.neighbours")
let K = require("ss63.evil_kin")
let EM = require("ss63.evil_marches")
let { max, abs } = require("math")

const CW = "commonwealth"
const ARMIES = 3
const MIN_UNITS = 5   // a smaller band is no invasion: it does not come, and does not stop a host being raised
const TURNS = 3       // neighbouring towns lie about 20 tiles apart, which is three turns' march
const REACH = 30      // tiles as the crow flies: three turns cover about 25; the pathfinder is asked only inside it
const LOOKS = 8       // armies the pathfinder is asked about, nearest first
const MARCH = 5
const WITHDRAWAL = 6  // Battle.conflictType

function say(msg) {
    error($"ss63.provoke: {msg}\n")
}

function jobs() {
    return U.saved("provoke", { jobs = {} }).jobs
}

function turnNow() {
    return ::game.campaign()?.turnNumber ?? 0
}

function active() {
    return ::game.localFaction()?.name == CW
}

function stance(rel, a, b) {
    return ::game.campaign().checkStance(::Enum.DiplomaticRelation[rel], a, b)
}

function relation(f, cw) {
    if (stance("war", f, cw))
        return "war"
    if (stance("suzerain", cw, f))
        return "vassal"
    if (stance("suzerain", f, cw))
        return "lord"
    return stance("alliance", f, cw) ? "ally" : "peace"
}

function townsOf(cw) {
    let out = []
    for (local i = 0; i < cw.settlementCount; ++i) {
        let s = cw.settlement(i)
        if (s != null && s.valid)
            out.append(s)
    }
    return out
}

function nearestTown(towns, x, y) {
    local best = null, bestD = 1 << 30
    foreach (s in towns) {
        let d = max(abs(s.tileX - x), abs(s.tileY - y))
        if (d < bestD) {
            bestD = d
            best = s
        }
    }
    return { town = best, d = bestD }
}

function besieges(a) {
    return a.besiegedSettlement != null || a.besiegedFort != null
}

// what of ours this army walks to with the least effort: { town = the nearest town, t = what it is sent at }, or null.
// By the pathfinder, never by plain distance: a town across the bay may have no road.
function wayTo(ch) {
    let d = ch.movementDigest(::Enum.PathSearchType.avoidZoc, TURNS)
    local town = null, best = null
    foreach (r in d?.settlements ?? [])
        if (r.settlement?.owner?.name == CW && (town == null || r.moveCost < town.moveCost))
            town = r
    foreach (r in d?.armies ?? []) {
        let a = r.army
        if (a?.faction?.name == CW && !a.isNavy && a.transportingNavy == null && a.inSettlement() == null && a.inFort() == null
            && (best == null || r.moveCost < best.moveCost))
            best = r
    }
    if (town == null)
        return null
    return { town = town.settlement, t = best != null && best.moveCost < town.moveCost ? { kind = "army", army = best.army }
        : { kind = "city", settlement = town.settlement } }
}

// its armies that can come, nearest first: [{ army, ch, town, t }]
function nearArmies(f, cw) {
    let towns = townsOf(cw)
    let seen = []
    for (local i = 0; i < f.armyCount; ++i) {
        let a = f.army(i)
        if (a == null || !a.valid || a.isNavy || a.tileX == null || a.unitCount < MIN_UNITS || a.inSettlement() != null || a.inFort() != null
            || a.transportingNavy != null || besieges(a))
            continue
        let ch = a.leader
        if (ch == null || EM.isScripted(ch.record?.label))
            continue
        let n = nearestTown(towns, a.tileX, a.tileY)
        if (n.town != null && n.d <= REACH)
            seen.append({ army = a, ch, d = n.d })
    }
    seen.sort(@(a, b) a.d <=> b.d)
    let out = []
    foreach (e in seen.slice(0, seen.len() < LOOKS ? seen.len() : LOOKS)) {
        let w = wayTo(e.ch)
        if (w == null)
            continue
        out.append({ army = e.army, ch = e.ch, town = w.town, t = w.t })
        if (out.len() == ARMIES)
            break
    }
    return out
}

function townName(s) {
    if (s == null)
        return "our border"
    try {
        return require("ss63.city_names").baseOf(s) ?? s.displayName ?? s.name
    }
    catch (_e) {
        return s.displayName ?? s.name
    }
}

// where a host would come from: the town of ours nearest to any town of theirs
function borderTown(f, cw) {
    let towns = townsOf(cw)
    local best = { town = null, d = 1 << 30 }
    for (local i = 0; i < f.settlementCount; ++i) {
        let s = f.settlement(i)
        let n = s == null ? null : nearestTown(towns, s.tileX, s.tileY)
        if (n != null && n.d < best.d)
            best = n
    }
    return best.town
}

function canProvoke(name) {
    return active() && !K.isDead(name) && N.isNeighbour(name) && U.arrived(U.factionNamed(name))
}

// --- the tab ----------------------------------------------------------------------------------------------------------
local lookKey = ""
let looks = {}   // faction -> { armies, town }: the pathfinder is asked once a turn, not at every redraw

function look(f, cw) {
    let key = $"{turnNow()}|{cw.settlementCount}"
    if (key != lookKey) {
        looks.clear()
        lookKey = key
    }
    if (!(f.name in looks)) {
        let near = nearArmies(f, cw)
        looks[f.name] <- { armies = near.len(), town = townName(near.len() > 0 ? near[0].town : borderTown(f, cw)) }
    }
    return looks[f.name]
}

function rows() {
    let cw = U.factionNamed(CW)
    if (cw == null || !active())
        return []
    N.scan()
    let out = []
    // one that lost its border on the way is still marching
    foreach (name, _ in N.current().__merge(jobs())) {
        let f = U.factionNamed(name)
        if (!canProvoke(name) && (jobs()?[name].stage != "march" || !U.arrived(f)))
            continue
        let l = look(f, cw)
        let j = jobs()?[name]
        out.append({ name, shown = f.displayName ?? name, rel = relation(f, cw), armies = l.armies, town = l.town,
            stage = j?.stage ?? "", left = j?.stage == "march" ? max(0, j.until - turnNow()) : 0, stuck = j?.stuck ?? false })
    }
    out.sort(@(a, b) a.shown <=> b.shown)
    return out
}

function ask(name) {
    if (!canProvoke(name))
        return "They do not border us."
    if (name in jobs())
        return "They are already on their way."
    jobs()[name] <- { stage = "asked", rel = "", until = turnNow() + MARCH, host = "" }
    say($"{name}: asked on turn {turnNow()}")
    return null
}

function callOff(name) {
    if (jobs()?[name].stage == "asked")
        jobs().$rawdelete(name)
}

function finish(name, why) {
    if (name in jobs()) {
        jobs().$rawdelete(name)
        say($"{name}: over, {why}")
    }
}

// --- their turn -------------------------------------------------------------------------------------------------------
function chronicle(f, rel, town) {
    let st = ::persistent?.annals
    if (!(st?.init ?? false))
        return
    let VO = require("ss63.letters_voice")
    let who = require("ss63.letters_data").cap(VO.people(f.name))
    let short = VO.short(f.name)
    let to = townName(town)
    let e = rel == "ally" ? [$"The Treason of {short}", $"{who} swore friendship to us and broke it. They tore up the treaty, declared war and marched on {to}."]
        : rel == "vassal" ? [$"The Broken Oath of {short}", $"{who} swore us an oath and took our protection. They broke the one and forgot the other, declared war and marched on {to}."]
        : [$"Attacked by {short}", $"{who} declared war on the Commonwealth and marched on {to}. The first blow was theirs."]
    require("ss63.annals").add("war", e[0], e[1], town?.tileX ?? -1, town?.tileY ?? -1, { f = f.name })
    st.wars[f.name] <- true   // annals.diffWars would add its neutral "went to war" entry
}

function besiegesUs(f, cw) {
    for (local i = 0; i < f.armyCount; ++i) {
        let a = f.army(i)
        if (a?.besiegedSettlement?.owner?.name == cw.name || a?.besiegedFort?.owner?.name == cw.name)
            return true
    }
    return false
}

// Its campaign AI has to want the war too: without this the engine drops the attack order ("the LTGD says not to
// invade", seen 2026-12-25). Written before the orders, and again whenever the AI works its plans out anew.
function push(ltgd) {
    let a = ltgd?.attitudeTowards(U.factionNamed(CW).id)
    if (a == null)
        return
    a.invasionType = 1
    a.invadePriority = require("ss63.invasion_data").INVADE_PRIORITY
    a.wantsPeace = false
}

function march(f, armies) {
    push(f.ai?.ltgd)
    foreach (e in armies) {
        let { army, ch, t } = e
        let goal = t.kind == "army" ? t.army : t.settlement
        say($"{f.name}: {army.unitCount} units at {army.tileX},{army.tileY} -> {t.kind} {goal.tileX},{goal.tileY}")
        EM.orderTo(ch, army, t, @() wayTo(ch)?.t)
    }
}

function hostOf(f, j) {
    let ch = j.host == "" ? null : ::game.campaign().findCharacterByLabel(j.host)?.character
    let army = ch?.army
    if (army == null || !army.valid || army.inSettlement() != null || army.inFort() != null || besieges(army))
        return null
    let w = wayTo(ch)   // raised farther than TURNS from us: straight for the nearest thing of ours
    let t = w?.t ?? EM.nearestTarget(f, army, "player")
    return t == null ? null : { army, ch, town = w?.town, t }
}

function removeHost(j) {
    let ch = j.host == "" ? null : ::game.campaign().findCharacterByLabel(j.host)?.character
    let a = ch?.army
    for (local i = (a?.unitCount ?? 0) - 1; i >= 0; --i)
        a.unit(i)?.kill()
    if (ch != null && ch.valid && !(ch.markedForDeath ?? false))
        ch.kill()
}

function theirTurn(f) {
    let name = f.name
    let cw = U.factionNamed(CW)
    let j = jobs()[name]
    if (cw == null || cw.settlementCount == 0 || !U.arrived(f))
        return finish(name, "one side is gone")
    let R = ::Enum.DiplomaticRelation
    if (j.stage == "march" && !stance("war", f, cw))
        return finish(name, "peace")
    if (turnNow() >= j.until)
        return finish(name, "time is up")
    if (besiegesUs(f, cw))
        return finish(name, "they besiege us")
    local armies = nearArmies(f, cw)
    if (j.stage == "asked") {
        N.scan()
        if (!canProvoke(name))
            return finish(name, "no longer a neighbour")
        if (armies.len() == 0) {
            let label = $"ss63_provoke_{name}_{turnNow()}"
            let army = require("ss63.invasions").raiseHost(f, label, borderTown(f, cw))
            if (army == null) {
                j.stuck <- true
                return say($"{name}: no army near and no room for a host, trying again next turn")
            }
            j.host = label
            j.stuck <- false
        }
        j.rel = relation(f, cw)
        if (j.rel != "war" && !::game.campaign().setStance(R.war, f, cw)) {
            removeHost(j)
            return finish(name, "the engine refused the war")
        }
        j.stage = "march"
        j.until = turnNow() + MARCH
        say($"{name}: was {j.rel}, marches with {armies.len()} armies{j.host != "" ? " (a raised host)" : ""}")
        if (j.rel != "war")
            try { chronicle(f, j.rel, armies.len() > 0 ? armies[0].town : borderTown(f, cw)) } catch (e) { say($"chronicle failed: {e}") }
    }
    let h = hostOf(f, j)
    if (h != null && armies.findvalue(@(e) e.army.index == h.army.index) == null)
        armies.append(h)
    if (armies.len() == 0)
        return finish(name, "no army of theirs is near any more")
    march(f, armies)
}

::events.on("FactionTurnStart", function(e) {
    let f = e?.faction
    if (f == null || !U.mapUp() || !active() || !(f.name in jobs()))
        return
    try {
        theirTurn(f)
    }
    catch (err) {
        say($"{f.name}: turn failed: {err}")
    }
})

// a dead faction has no turn of its own any more
::events.on("FactionTurnEnd", function(e) {
    if (e?.faction?.name != CW || !U.mapUp() || !active())
        return
    foreach (name in jobs().keys())
        if (!U.arrived(U.factionNamed(name)))
            finish(name, "the faction is gone")
})

U.onBattleEnd("provoke", function(b) {
    if (!active() || jobs().len() == 0 || b.conflictType == WITHDRAWAL)
        return
    let there = {}
    for (local i = 0; i < b.sideCount; ++i) {
        let s = b.side(i)
        for (local k = 0; k < (s?.factionCount ?? 0); ++k)
            there[s.faction(k)?.name ?? ""] <- i
    }
    if (!(CW in there))
        return
    foreach (name in jobs().keys())
        if (jobs()[name].stage == "march" && name in there && there[name] != there[CW])
            finish(name, "they fought us")
})

::events.on("calculateLtgd", function(p) {
    let l = p?.ltgd ?? p
    let n = l?.faction?.name
    if (n == null || !active() || jobs()?[n].stage != "march")
        return
    try {
        push(l)
    }
    catch (err) {
        say($"{n}: AI push failed: {err}")
    }
})

::events.on("unloadCampaign", function(...) {
    lookKey = ""
    looks.clear()
})

return { rows, ask, callOff, jobs }
