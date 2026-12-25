// Years of service (CORE module, 2026-11-21; docs/features/2026-11-21-generals-service.md).
//
// A Commonwealth general's service is counted in years (1 turn = 1 year) from the turn he is first seen as a general.
// The generals already there on the first run (the 5 starters of a new campaign) begin with START_YEARS. The faction
// heir (the Kanclerz) counts HEIR_BONUS more while he is heir; a Regent who hands the crown over keeps it for good
// (reigns.nut calls addBonus). The faction leader counts as at least LEADER_MIN.
//
//   level   = min(6, years / 5 + 1): his school's Military_Career_* trait is SET to it (the trait has no effects and no
//             triggers; its 6 rank names are the old ranks 3..8)
//   upkeep  = (level - 1) x UPKEEP gold a turn, charged at Commonwealth turn start; the heir and the leader pay none
//   tiers   = bodyguards.nut opens bodyguard tiers by yearsOf
//
// State (saved): ::persistent.service = { since = {label -> turn}, bonus = {label -> years}, started, lastCharged }

let U = require("ss63.util")

const FACTION = "commonwealth"
const START_YEARS = 10
const HEIR_BONUS = 10
const LEADER_MIN = 20
const STEP = 5
const LEVELS = 6
const UPKEEP = 100      // was 1000; the user cut it to a tenth 2026-12-24

// people key (cw_generals.schoolOf) -> career trait
let SCHOOL_CAREER = { Polonus = "Military_Career_Polonus", Romanus = "Military_Career_Romanus",
    Britonus = "Military_Career_Britonus", Burgensis = "Military_Career_Burger",
    Renaissance = "Military_Career_Renaissance", Nativus = "Military_Career_Native" }

function say(msg) {
    error($"ss63.service: {msg}\n")
}

function P() {
    return U.saved("service", { since = {}, bonus = {}, started = false, lastCharged = -1 })
}

function turnNow() {
    return ::game.campaign()?.turnNumber ?? 0
}

function labelOf(rec) {
    return require("ss63.labels").ensureLabel(rec) ?? ""
}

function yearsOf(rec) {
    if (rec == null)
        return 0
    let st = P()
    let l = labelOf(rec)
    local y = 0
    if (l != "" && l in st.since) {
        y = turnNow() - st.since[l]
        if (y < 0)
            y = 0
    }
    // the heir's +10 and an ex-Regent's kept +10 are the same years: they do not add up
    let bonus = l != "" ? (st.bonus?[l] ?? 0) : 0
    y += (rec.isHeir() && HEIR_BONUS > bonus) ? HEIR_BONUS : bonus
    if (rec.isLeader() && y < LEADER_MIN)
        y = LEADER_MIN
    return y
}

function levelOf(rec) {
    let l = yearsOf(rec) / STEP + 1
    return l > LEVELS ? LEVELS : l
}

function upkeepOf(rec) {
    if (rec == null || rec.isHeir() || rec.isLeader())
        return 0
    return (levelOf(rec) - 1) * UPKEEP
}

// permanent extra years (a Regent who stepped down keeps his Kanclerz years)
function addBonus(rec, n) {
    let l = labelOf(rec)
    if (l == "")
        return
    let st = P()
    st.bonus[l] <- (st.bonus?[l] ?? 0) + n
}

function careerTrait(rec) {
    local s = null
    try { s = require("ss63.cw_generals").schoolOf(rec) } catch (_e) {}
    return s == null ? null : SCHOOL_CAREER?[s]
}

// every living Commonwealth general: [{ ch, rec }]
function generals() {
    let out = []
    let f = U.factionNamed(FACTION)
    if (f == null)
        return out
    for (local i = 0; i < f.characterCount; ++i) {
        let ch = f.character(i)
        let rec = ch?.record
        if (ch == null || rec == null || !ch.isGeneral() || !rec.isAlive || !rec.isMale)
            continue
        out.append({ ch, rec })
    }
    return out
}

// note newcomers in the ledger and set every general's career trait to his level
function refresh() {
    let st = P()
    let now = turnNow()
    let first = !st.started
    st.started = true
    local added = 0
    foreach (g in generals()) {
        let l = labelOf(g.rec)
        if (l == "")
            continue
        if (!(l in st.since)) {
            st.since[l] <- first ? now - START_YEARS : now
            added++
        }
        let trait = careerTrait(g.rec)
        if (trait == null)
            continue       // unschooled: his years still count, the rank comes once he is schooled
        let lvl = levelOf(g.rec)
        if ((g.rec.traitLevel(trait) ?? 0) != lvl)
            g.rec.addTrait(trait, lvl)
    }
    if (added > 0)
        say($"{added} general(s) entered the service ledger{first ? $" (starters, {START_YEARS} years)" : ""}")
}

function charge() {
    let st = P()
    let now = turnNow()
    if (st.lastCharged == now)
        return
    st.lastCharged = now
    let f = U.factionNamed(FACTION)
    if (f == null)
        return
    local total = 0
    local n = 0
    foreach (g in generals()) {
        let c = upkeepOf(g.rec)
        if (c > 0) {
            total += c
            n++
        }
    }
    if (total > 0)
        f.money = f.money - total
    say($"service upkeep {total} gold for {n} general(s)")
}

function safe(name, fn) {
    try {
        fn()
    }
    catch (e) {
        say($"{name} failed: {e}")
    }
}

U.onMapReady("service", @() safe("refresh", refresh))

::events.on("FactionTurnStart", function(e) {
    if (e?.faction?.name != FACTION)
        return
    safe("refresh", refresh)
    safe("charge", charge)
})

return { yearsOf, levelOf, upkeepOf, addBonus, refresh, generals, UPKEEP, LEVELS }
