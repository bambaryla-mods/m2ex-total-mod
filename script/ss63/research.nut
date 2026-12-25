// School research (CORE module, 2026-11-21; docs/features/2026-11-21-school-research.md).
//
// Every EVERY turns (1 turn = 1 year) each established nation school (one with an established province the
// Commonwealth holds) offers ONE random proposal from research_data.proposals. The player accepts one or declines all;
// the offer stands until answered or replaced. Research then runs round(5 x (1 - the school's share of the held
// provinces)) turns, while the school's provinces pay: E no income, O -30% order, A pools emptied + frozen. On
// completion the proposal gains a step and its effect applies:
//   capability proposals - live lines on every level of both core buildings, gated factions { commonwealth } +
//                          event_counter ss63_res_<id>_<k> (one counter per step k, saved by the engine)
//   unit proposals       - Commonwealth-only unit types (research_groups.nut) written to base + steps x delta on every
//                          map open and Commonwealth turn start (the engine re-derives recruitCost at the end of turn),
//                          restored to base on unloadCampaign. Bases are read once per process, before any write.
// Capability lines are not saved and cost ~9 ms each, so they are added lazily (only those this save needs), once
// per process; their counters keep a different save in the same process unaffected.
// A Foreign Legion Agreement (2026-12-14, legion_agreements.nut) may stand next to the schools' cards: school = null, a
// flat 5 turns, no cost; on completion the player picks the nation and its headquarters region.
// Costs are charged through ss63/prices.nut (owner "research", 2026-11-22): E -> income, O -> order, A -> pools.
//
// State (saved): ::persistent.research = { steps = {id -> n}, offer = {turn, cards = [{school | null, id}]} | null,
//   active = {id, school, cost, startTurn, endTurn} | null, ledger = [{id, step, school, turn}] }

let U = require("ss63.util")
let D = require("ss63.research_data")
let G = require("ss63.research_groups")
let CO = require("ss63.court")

const CW = "commonwealth"
const EVERY = 10
const MAX_YEARS = 5.0
const LEDGER_KEEP = 60
let SCHOOL_IDS = ["polonus", "britonus", "romanus", "burgher"]
let COST_KIND = { E = "income", O = "order", A = "pools" }   // research cost letter -> prices kind

function say(msg) {
    error($"ss63.research: {msg}\n")
}

function P() {
    return U.saved("research", { steps = {}, offer = null, active = null, ledger = [] })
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

let byId = {}
foreach (p in D.proposals)
    byId[p.id] <- p
let AGREEMENT = D.agreement    // kept out of byId: steps, pools and prices all assume a school

function agreements() {
    return require("ss63.legion_agreements")
}

function nameOf(id) {
    return id == AGREEMENT.id ? AGREEMENT.name : byId?[id]?.name ?? id
}

function canAgree() {
    try { return agreements().canOffer() } catch (e) { say($"agreement check failed: {e}") }
    return false
}

// --- the letters' words (court voice, 2026-11-25): our own schools, proud and a little wry -----------------------------
let OFFER_T = [
    "The Schools Propose"
    "The Schools Have Ideas"
    "New Proposals From the Schools"
    "The Scholars Petition the Crown"
    "Proposals for the Crown"
]
// l = "Three-Field Rotation (Polonus), The Codex (Romanus)"
let OFFER_LEAD = [
    @(l) $"The schools of the realm have put their proposals to the Crown: {l}."
    @(l) $"Each school has sent the Crown its best idea, and its bill: {l}."
    @(l) $"The schools have come to court with proposals, drawings and a great deal of confidence: {l}."
    @(l) $"The learned men of the schools ask the Crown's leave to work on {l}."
    @(l) $"Fresh from the lecture halls and the parade grounds, the schools propose: {l}."
]
let OFFER_WRY = [
    "Every one of them swears his school's is the most important."
    "The school that is chosen pays for the work in its own provinces, and has said so with only a little sighing."
    "The schools not chosen will sulk, as schools do."
    "The smaller the school, the longer the work takes, and the louder it insists it is worth it."
    "The chancery has read them all and understood most of them."
]
let OFFER_OPEN = [
    "Open the Research window to choose one."
    "The Research window has the details; the Crown may choose one or none."
    "Choose one in the Research window, or decline them all."
    "The Crown may take up one of them in the Research window, and the rest go back to the drawing board."
]
// n is at most 24 characters (shortName), so every title fits in 40
let DONE_T = [
    @(n) $"Research Done: {n}"
    @(n) $"Finished: {n}"
    @(n) $"Delivered: {n}"
    @(n) $"{n} Is Ready"
    @(n) $"Work Complete: {n}"
]
let DONE_LEAD = [
    @(s, n, e) $"The {s} school has finished its work on {n}: {e}."
    @(s, n, e) $"{n} is done, and the {s} school is very pleased with itself: {e}."
    @(s, n, e) $"The {s} school reports to the Crown that {n} is ready: {e}."
    @(s, n, e) $"After much ink and some swearing, the {s} school has delivered {n}: {e}."
    @(s, n, e) $"Work on {n} is finished in the {s} provinces: {e}."
]
let DONE_PROUD = [
    @(s) $"The {s} provinces can stop paying for it now, and say so loudly."
    @(s) $"The {s} provinces have paid their share and are done paying."
    @(s) $"The court drinks to the {s}, who will mention this at every Sejm for years."
    @(s) $"The cost on the {s} provinces is lifted, and the Commonwealth is the stronger for it."
    @(s) $"Another reason the Commonwealth is no ordinary realm, and the {s} will not let anyone forget it."
]

function shortName(n) {
    return n.len() > 24 ? n.slice(0, 21) + "..." : n
}

// cards = [[proposal name, school name]]
function offerText(cards, seed) {
    let list = ", ".join(cards.map(@(c) $"{c[0]} ({c[1]})"))
    return {
        title = CO.draw(OFFER_T, [seed, "title"])
        body = " ".join([CO.draw(OFFER_LEAD, [seed, "lead"])(list), CO.draw(OFFER_WRY, [seed, "wry"]), CO.draw(OFFER_OPEN, [seed, "open"])])
    }
}

function doneText(name, school, effect, seed) {
    return {
        title = CO.draw(DONE_T, [seed, "title"])(shortName(name))
        body = CO.draw(DONE_LEAD, [seed, "lead"])(school, name, effect) + " " + CO.draw(DONE_PROUD, [seed, "proud"])(school)
    }
}

function letter(key, title, body) {
    try {
        // Chronicle only, no popup (user 2026-12-10: "research doesnt need an event")
        require("ss63.letters").send(key, "great_council", title, body, { annal = "school", quiet = true })
    }
    catch (e) {
        say($"letter failed: {e}")
    }
}

function setCounter(name, v) {
    try {
        C().setEventCounter(name, v)
    }
    catch (e) {
        say($"counter {name} failed: {e}")
    }
}

function counter(name) {
    return ::game.eventCounter(name) ?? 0
}

// --- capability lines (lazy, once per process) -----------------------------------------------------------------------
let added = {}   // condition counter -> true
function addLines(specs, cond, key) {
    if (key in added)
        return
    added[key] <- true
    let caps = ::Enum.BuildingCapability
    local n = 0
    foreach (castle in [false, true]) {
        let core = ::buildings.coreBuilding(castle)
        if (core == null)
            continue
        let levels = ::buildings.levelCount(core)
        for (local i = 0; i < levels; ++i) {
            let lv = ::buildings.level(core, i)
            if (lv == null)
                continue
            foreach (spec in specs) {
                if (::buildings.addCapability(lv, 0, caps[spec[0]], spec[1], true, cond) != null)
                    n++
            }
        }
    }
    if (n == 0)
        say($"no lines added for {key}")
}

function stepCounter(id, k) {
    return $"ss63_res_{id}_{k}"
}

function ensureStepLine(p, k) {
    let name = stepCounter(p.id, k)
    addLines([[p.capability.type, p.capability.value]], "factions { commonwealth, } and event_counter " + name + " 1", name)
}

// every line this save needs: the steps taken (the running cost's lines are prices.nut's)
function ensureLines() {
    foreach (id, n in P().steps) {
        let p = byId?[id]
        if (p?.capability == null)
            continue
        for (local k = 1; k <= n; ++k)
            ensureStepLine(p, k)
    }
}

// --- unit types -------------------------------------------------------------------------------------------------------
let bases = {}   // type name -> { "<stat>:<slot>" -> value } read before the first write of this process

function readStat(ut, stat, slot) {
    if (stat == "attack") return ut.attack(slot)
    if (stat == "charge") return ut.charge(slot)
    if (stat == "defence") return ut.defence(slot)
    if (stat == "shield") return ut.shield(slot)
    if (stat == "armour") return ut.armour(slot)
    if (stat == "range") return ut.range(slot)
    if (stat == "ammo") return ut.ammo(slot)
    if (stat == "morale") return ut.morale
    if (stat == "moveSpeedModifier") return ut.moveSpeedModifier
    if (stat == "recruitCost") return ut.recruitCost
    if (stat == "upkeep") return ut.upkeep
    throw $"unknown stat {stat}"
}

function clampStat(stat, v) {
    if (stat == "moveSpeedModifier")
        return v < 0.1 ? 0.1 : v
    local i = (v + (v < 0 ? -0.5 : 0.5)).tointeger()
    if (stat == "charge")
        i = i < 0 ? 0 : (i > 63 ? 63 : i)
    else if (stat == "range")
        i = i < 0 ? 0 : (i > 1023 ? 1023 : i)
    else if (stat == "recruitCost" || stat == "upkeep")
        i = i < 1 ? 1 : i
    else if (i < 0)
        i = 0
    return i
}

function writeStat(ut, stat, slot, v) {
    if (stat == "attack") return ut.setAttack(slot, v)
    if (stat == "charge") return ut.setCharge(slot, v)
    if (stat == "defence") return ut.setDefence(slot, v)
    if (stat == "shield") return ut.setShield(slot, v)
    if (stat == "armour") return ut.setArmour(slot, v)
    if (stat == "range") return ut.setRange(slot, v)
    if (stat == "ammo") return ut.setAmmo(slot, v)
    if (stat == "morale") ut.morale = v
    else if (stat == "moveSpeedModifier") ut.moveSpeedModifier = v
    else if (stat == "recruitCost") ut.recruitCost = v
    else if (stat == "upkeep") ut.upkeep = v
    return true
}

function slotOf(name, stat) {
    if (stat == "morale" || stat == "moveSpeedModifier" || stat == "recruitCost" || stat == "upkeep")
        return 0
    return G.slot?[name] ?? 0
}

function baseOf(ut, name, key, stat, slot) {
    if (!(name in bases))
        bases[name] <- {}
    if (!(key in bases[name]))
        bases[name][key] <- readStat(ut, stat, slot)
    return bases[name][key]
}

// base + steps x delta on every unit type the taken steps touch; types touched before but not now go back to base
function applyUnits() {
    let want = {}   // name -> key -> { stat, slot, add, mul }
    foreach (id, n in P().steps) {
        let u = byId?[id]?.unit
        if (u == null || n <= 0)
            continue
        foreach (name in (G?[u.group] ?? [])) {
            let slot = slotOf(name, u.stat)
            let key = $"{u.stat}:{slot}"
            if (!(name in want))
                want[name] <- {}
            if (!(key in want[name]))
                want[name][key] <- { stat = u.stat, slot, add = 0.0, mul = 0.0 }
            let w = want[name][key]
            if (u?.pct == true)
                w.mul += n * u.delta
            else
                w.add += n * u.delta
        }
    }
    local wrote = 0
    foreach (name, keys in want) {
        let ut = ::units.get(name)
        if (ut == null)
            continue
        foreach (key, w in keys) {
            let b = baseOf(ut, name, key, w.stat, w.slot)
            let v = clampStat(w.stat, b * (1.0 + w.mul) + w.add)
            if (readStat(ut, w.stat, w.slot) != v) {
                writeStat(ut, w.stat, w.slot, v)
                wrote++
            }
        }
    }
    foreach (name, keys in bases) {
        let ut = ::units.get(name)
        if (ut == null)
            continue
        foreach (key, b in keys) {
            if (want?[name]?[key] != null)
                continue
            let parts = key.split(":")
            let slot = parts[1].tointeger()
            if (readStat(ut, parts[0], slot) != b) {
                writeStat(ut, parts[0], slot, b)
                wrote++
            }
        }
    }
    return wrote
}

function restoreUnits() {
    foreach (name, keys in bases) {
        let ut = ::units.get(name)
        if (ut == null)
            continue
        foreach (key, b in keys) {
            let parts = key.split(":")
            writeStat(ut, parts[0], parts[1].tointeger(), b)
        }
    }
}

// --- schools -----------------------------------------------------------------------------------------------------
function schoolStats() {
    return require("ss63.schools").stats()
}

function established() {
    let st = schoolStats()
    let out = []
    foreach (s in SCHOOL_IDS)
        if ((st.done?[s] ?? 0) > 0)
            out.append(s)
    return out
}

function shareOf(school) {
    let st = schoolStats()
    return st.total == 0 ? 0.0 : (st.done?[school] ?? 0).tofloat() / st.total
}

function yearsFor(school) {
    let y = MAX_YEARS * (1.0 - shareOf(school))
    return (y + 0.5).tointeger()
}

// the Commonwealth settlements whose province holds the school
function schoolSettlements(school) {
    return require("ss63.prices").settlementsOf(school)
}

// --- the offer --------------------------------------------------------------------------------------------------------
function poolOf(school) {
    let steps = P().steps
    let out = []
    foreach (p in D.proposals)
        if (p.school == school && (steps?[p.id] ?? 0) < p.cap)
            out.append(p)
    return out
}

function offerNow() {
    let now = turnNow()
    let cards = []
    foreach (s in established()) {
        let pool = poolOf(s)
        if (pool.len() == 0)
            continue
        cards.append({ school = s, id = pool[U.hash($"{now}:{s}") % pool.len()].id })
    }
    if (canAgree())
        cards.append({ school = null, id = AGREEMENT.id })
    if (cards.len() == 0) {
        P().offer = null
        return false
    }
    P().offer = { turn = now, cards }
    // no letter: the research window opens by itself for a new offer (user 2026-12-10)
    say($"offer on turn {now}: " + ", ".join(cards.map(@(c) c.id)))
    return true
}

function decline() {
    if (P().offer == null)
        return false
    P().offer = null
    return true
}

// the ledger row of a finished work (step 0 = an agreement)
function book(id, step, school) {
    let l = P().ledger
    l.append({ id, step, school, turn = turnNow() })
    while (l.len() > LEDGER_KEEP)
        l.remove(0)
}

function complete() {
    let st = P()
    let a = st.active
    if (a == null)
        return false
    if (a.id == AGREEMENT.id) {
        st.active = null
        agreements().grant()
        book(a.id, 0, null)
        return true     // the Research window opens by itself for the choice
    }
    let p = byId?[a.id]
    st.active = null
    require("ss63.prices").lift("research", a.school, COST_KIND[a.cost])
    if (p == null)
        return false
    let n = (st.steps?[a.id] ?? 0) + 1
    st.steps[a.id] <- n
    if (p?.capability != null) {
        ensureStepLine(p, n)
        setCounter(stepCounter(p.id, n), 1)
    }
    book(a.id, n, a.school)
    applyUnits()
    if (p?.tower != null)
        try { require("ss63.watchtower_range").apply() } catch (e) { say($"watchtower range failed: {e}") }
    let key = $"research_done:{a.id}:{n}"
    let txt = doneText(p.name, D.schoolNames[a.school], p.effect, CO.seedOf(key, turnNow()))
    letter(key, txt.title, txt.body)
    say($"completed {a.id} step {n}")
    return true
}

function accept(id) {
    let st = P()
    if (st.active != null || st.offer == null)
        return false
    local card = null
    foreach (c in st.offer.cards)
        if (c.id == id)
            card = c
    let now = turnNow()
    if (card != null && id == AGREEMENT.id) {
        if (!canAgree())    // the free region is gone since the offer was made
            return false
        st.offer = null
        st.active = { id, school = null, cost = null, startTurn = now, endTurn = now + AGREEMENT.years }
        say($"accepted {id}, {AGREEMENT.years} years")
        return true
    }
    let p = byId?[id]
    if (card == null || p == null)
        return false
    let years = yearsFor(card.school)
    st.offer = null
    st.active = { id, school = card.school, cost = p.cost, startTurn = now, endTurn = now + years }
    if (years <= 0)
        return complete()
    require("ss63.prices").charge("research", card.school, COST_KIND[p.cost], years)
    say($"accepted {id} ({card.school}), {years} year(s)")
    return true
}

// --- the turn ---------------------------------------------------------------------------------------------------
function turnStart() {
    let st = P()
    let now = turnNow()
    if (st.active != null && now >= st.active.endTurn)
        complete()
    if (now > 0 && now % EVERY == 0 && st.offer?.turn != now && st.active == null)
        offerNow()
    applyUnits()
}

::events.on("FactionTurnStart", function(e) {
    if (e?.faction?.name != CW || ::game.localFaction()?.name != CW)
        return
    try {
        turnStart()
    }
    catch (err) {
        say($"turn start failed: {err}")
    }
})

U.onMapReady("research", function() {
    ensureLines()
})

U.onMapOpen("research", function() {
    applyUnits()
})

::events.on("unloadCampaign", function(...) {
    try {
        restoreUnits()
    }
    catch (e) {
        say($"restore failed: {e}")
    }
})

const NO_COST = "no school pays for it"

// --- for the UI ------------------------------------------------------------------------------------------------------
function cardOf(c) {
    if (c.id == AGREEMENT.id)
        return { agreement = true, school = null, schoolName = "", id = c.id, name = AGREEMENT.name, flavour = AGREEMENT.flavour,
            effect = AGREEMENT.effect, years = AGREEMENT.years, costText = NO_COST }
    let p = byId[c.id]
    let step = (P().steps?[c.id] ?? 0) + 1
    let years = yearsFor(c.school)
    let school = D.schoolNames[c.school]
    let touches = p?.unit != null ? $"{(G?[p.unit.group] ?? []).len()} unit types" : p?.tower != null ? "every watchtower in the world" : "every province"
    return { agreement = false, school = c.school, schoolName = school, id = p.id, name = p.name, flavour = p.flavour, effect = p.effect,
        step, cap = p.cap, cost = p.cost, costText = years <= 0 ? "no cost: the school is large enough to finish at once" : D.costText[p.cost](school, years),
        years, touches }
}

function nextOffer() {
    let now = turnNow()
    return now - now % EVERY + EVERY
}

function view() {
    let st = P()
    let a = st.active
    return { now = turnNow(), nextOffer = nextOffer(), steps = st.steps, ledger = st.ledger,
        offer = st.offer == null ? null : { turn = st.offer.turn, cards = st.offer.cards.map(cardOf) },
        active = a == null ? null : a.id == AGREEMENT.id
            ? a.__merge({ agreement = true, name = AGREEMENT.name, schoolName = "", effect = AGREEMENT.effect, costText = NO_COST })
            : a.__merge({ agreement = false, name = byId?[a.id]?.name ?? a.id, schoolName = D.schoolNames?[a.school] ?? a.school,
            effect = byId?[a.id]?.effect ?? "", costText = D.costText[a.cost](D.schoolNames?[a.school] ?? a.school, a.endTurn - turnNow()) }),
        proposals = byId, agreement = AGREEMENT }
}

function upcoming() {
    let st = P()
    let out = []
    if (st.active != null)
        out.append({ turn = st.active.endTurn, turnMax = st.active.endTurn, kind = "council", title = $"{nameOf(st.active.id)} completes" })
    let n = nextOffer()
    out.append({ turn = n, turnMax = n, kind = "council", title = "The schools will propose research" })
    return out
}

function steps(id) {
    return P().steps?[id] ?? 0
}

// --- letter samples for the dev harness (script/dev/letter_matrix.nut); no save needed ----------------------------------
function letterSamples() {
    let out = []
    let props = D.proposals
    foreach (i, turn in [10, 120, 470]) {
        let cards = []
        foreach (k, s in ["polonus", "romanus", "britonus", "burgher"])
            if (k <= i + 1) {
                let pool = props.filter(@(p) p.school == s)
                if (pool.len() > 0)
                    cards.append([pool[(turn + k) % pool.len()].name, D.schoolNames[s]])
            }
        let a = offerText(cards, CO.seedOf("research_offer", turn))
        out.append({ family = "offer", title = a.title, body = a.body })
    }
    // the longest names and a too-long one for the title cut
    let done = [["Village Barber-Surgeons", "polonus", "+1 population health (less squalor) in every province"],
        ["The Codex", "romanus", "+10% law in every province"], ["Sabre from the Saddle", "polonus", "+1 attack for mounted swordsmen"],
        ["The Great Survey of the Ruins of Constantinople", "burgher", "+5% trade income in every province"]]
    foreach (i, d in done)
        foreach (turn in [15, 140, 480]) {
            let t = doneText(d[0], D.schoolNames[d[1]], d[2], CO.seedOf($"research_done:{i}:1", turn))
            out.append({ family = "done", title = t.title, body = t.body })
        }
    return out
}

return { view, accept, decline, upcoming, steps, offerNow, complete, applyUnits, restoreUnits, yearsFor, shareOf, established,
    poolOf, schoolSettlements, stepCounter, bases, offerText, doneText, letterSamples }
