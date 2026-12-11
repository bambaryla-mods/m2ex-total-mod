// Prices on a school's provinces (CORE module, 2026-11-22; docs/features/2026-11-22-sejm-prices-generals-watchtowers.md).
// One place for every cost that hits the provinces of one Commonwealth school: research's E/O/A costs and the Sejm's
// random prices. A price is { owner, school, kind, until }; owners ("research", "sejm") never see each other's.
//
// Kinds:
//   income  no income at all       tax/trade/farm/mine IncomeBonus -100 (research proof 2026-11-21: ~0 income)
//   tax     no tax income          taxableIncomeBonus -100
//   trade   no trade income        tradingIncomeBonus -100
//   order   -30% public order      populationUnrestBonus +6 (a negative happinessBonus is clamped at 0)
//   pools   recruitment pools emptied (to 0, never below) on every charge, and frozen while the price runs
//   masons  every queued construction item frozen while the price runs
// The line kinds are live capability lines on every core-building level, gated
//   hidden_resource school_<s> and event_counter ss63_price_<s>_<kind> 1
// so a province joining the school mid-price pays too. tax and trade are switched off while income runs on the same
// school, so two -100 lines never stack into negative income. Lines are not saved and cost ~9 ms each: added lazily,
// once per process per counter. Counters are saved by the engine.
// pools/masons are per settlement, re-asserted at every Commonwealth turn start (masons also right after a building is
// queued); the settlements frozen are remembered, so one that leaves the school - or is lost to another faction - is
// thawed too.
//
// State (saved): ::persistent.prices = { list = [{owner, school, kind, until}], frozen = {name -> true}, masons = {name -> true} }

let U = require("ss63.util")

const CW = "commonwealth"
let SCHOOLS = ["polonus", "britonus", "romanus", "burgher"]   // native removed 2026-11-26
let KINDS = {
    income = { lines = [["taxableIncomeBonus", -100], ["tradingIncomeBonus", -100], ["farmIncomeBonus", -100], ["mineIncomeBonus", -100]] }
    tax = { lines = [["taxableIncomeBonus", -100]] }
    trade = { lines = [["tradingIncomeBonus", -100]] }
    order = { lines = [["populationUnrestBonus", 6]] }
    pools = { scripted = true }
    masons = { scripted = true }
}
let SHADOWED_BY_INCOME = { tax = true, trade = true }
let TEXT = {
    income = @(school, years) $"{school} provinces give no income for {years} year(s)"
    tax = @(school, years) $"{school} provinces pay no tax for {years} year(s)"
    trade = @(school, years) $"{school} provinces get no trade income for {years} year(s)"
    order = @(school, years) $"public order -30% in {school} provinces for {years} year(s)"
    pools = @(school, years) $"{school} recruitment pools emptied and frozen for {years} year(s)"
    masons = @(school, years) $"no building work in {school} provinces for {years} year(s)"
}

function say(msg) {
    error($"ss63.prices: {msg}\n")
}

function P() {
    let st = U.saved("prices", { list = [], frozen = {}, masons = {} })
    if (!("frozen" in st))
        st.frozen <- {}
    if (!("masons" in st))
        st.masons <- {}
    return st
}

function turnNow() {
    return ::game.campaign()?.turnNumber ?? 0
}

function counterName(school, kind) {
    return $"ss63_price_{school}_{kind}"
}

function setCounter(name, v) {
    try {
        ::game.campaign().setEventCounter(name, v)
    }
    catch (e) {
        say($"counter {name} failed: {e}")
    }
}

// --- capability lines (lazy, once per process) -----------------------------------------------------------------------
let added = {}   // counter name -> true
function ensureLines(school, kind) {
    let name = counterName(school, kind)
    if (name in added)
        return
    added[name] <- true
    let caps = ::Enum.BuildingCapability
    let cond = "hidden_resource school_" + school + " and event_counter " + name + " 1"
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
            foreach (spec in KINDS[kind].lines)
                if (::buildings.addCapability(lv, 0, caps[spec[0]], spec[1], true, cond) != null)
                    n++
        }
    }
    if (n == 0)
        say($"no lines added for {name}")
}

// --- settlements ------------------------------------------------------------------------------------------------------
function settlementsOf(school) {
    let f = U.factionNamed(CW)
    let out = []
    if (f == null)
        return out
    let res = "school_" + school
    for (local i = 0; i < f.settlementCount; ++i) {
        let s = f.settlement(i)
        let r = s == null ? null : ::stratMap.region(s.regionId)
        if (r != null && r.hasHiddenResource(res))
            out.append(s)
    }
    return out
}

// any owner: a frozen settlement the Commonwealth has lost must still be thawed (the engine keeps the flag on capture)
// castles too (2026-11-30: a main-town-only lookup missed them, so frozen castles stayed frozen after a pools charge)
function settlementNamed(name) {
    return ::game.campaign()?.settlementByName(name)
}

function setMasons(s, on) {
    let q = s.constructionQueueCount ?? 0
    for (local k = 0; k < q; ++k)
        try { s.setQueuedConstruction(k, 10, on ? 1 : 0) } catch (_e) {}
}

// --- state -------------------------------------------------------------------------------------------------------------
function rawOn(school, kind) {
    foreach (p in P().list)
        if (p.school == school && p.kind == kind)
            return true
    return false
}

function isOn(school, kind) {
    if (!rawOn(school, kind))
        return false
    return !(kind in SHADOWED_BY_INCOME && rawOn(school, "income"))
}

// A frozen settlement never refills its pools. 2026-11-30: 8 Polonus castles stayed frozen for good after a pools charge
// ended (the thaw's lookup missed secondary settlements), so every sync also thaws a Commonwealth settlement that is
// frozen while nothing holds it frozen: not our pools charge, not the orders' Sejm freeze, not a ruin (scars.nut).
// A NEW freezer of Commonwealth pools must be added here, or this thaws it at the next sync.
function healStuck(wantPools) {
    let f = U.factionNamed(CW)
    if (f == null)
        return
    let ord = ::persistent?.orders
    if ((ord?.freezeUntil ?? -1) > turnNow())
        return                                   // the Sejm freeze holds every settlement until it ends
    let sc = ::persistent?.scars
    for (local i = 0; i < f.settlementCount; ++i) {
        let s = f.settlement(i)
        if (s == null || !s.valid || !s.recruitPoolFrozen || s.name in wantPools)
            continue
        if (ord?.frozen?.indexof(s.name) != null)
            continue
        let ruinProv = sc?.ruinsBySett?[s.name]
        if (ruinProv != null && sc?.prov?[ruinProv]?.ruin != null)
            continue
        s.recruitPoolFrozen = false
        // rewriting the Keep's level runs the engine's level_set, which seeds its pools now instead of next turn
        let k = s.buildingOfChain("castle_keep")
        if (k != null)
            try { k.level = k.level } catch (e) { say($"pool seed in {s.name} failed: {e}") }
        say($"thawed stuck pools in {s.name}")
    }
}

// counters for the line kinds, freezes for the scripted ones
function sync() {
    let st = P()
    foreach (school in SCHOOLS) {
        foreach (kind, k in KINDS) {
            if (k?.scripted)
                continue
            let want = isOn(school, kind)
            if (want)
                ensureLines(school, kind)
            let name = counterName(school, kind)
            if ((::game.eventCounter(name) ?? 0) != (want ? 1 : 0))
                setCounter(name, want ? 1 : 0)
        }
    }
    // pools: freeze where wanted, thaw what we froze and no longer want
    let wantPools = {}
    let wantMasons = {}
    foreach (school in SCHOOLS) {
        if (rawOn(school, "pools"))
            foreach (s in settlementsOf(school))
                wantPools[s.name] <- s
        if (rawOn(school, "masons"))
            foreach (s in settlementsOf(school))
                wantMasons[s.name] <- s
    }
    foreach (name, s in wantPools) {
        if (s.recruitPoolFrozen != true)
            s.recruitPoolFrozen = true   // freezer: healStuck (above) knows this one
        st.frozen[name] <- true
    }
    foreach (name in st.frozen.keys()) {
        if (name in wantPools)
            continue
        // under the Sejm freeze it stays frozen; healStuck thaws it once that freeze is over
        let s = settlementNamed(name)
        if (s != null && s.recruitPoolFrozen && (::persistent?.orders?.freezeUntil ?? -1) <= turnNow())
            s.recruitPoolFrozen = false
        st.frozen.$rawdelete(name)
    }
    healStuck(wantPools)
    foreach (name, s in wantMasons) {
        setMasons(s, true)
        st.masons[name] <- true
    }
    foreach (name in st.masons.keys()) {
        if (name in wantMasons)
            continue
        let s = settlementNamed(name)
        if (s != null)
            setMasons(s, false)
        st.masons.$rawdelete(name)
    }
}

// --- API ------------------------------------------------------------------------------------------------------------------
function charge(owner, school, kind, years) {
    if (!(kind in KINDS) || years == null || years <= 0) {
        say($"refused charge {owner} {school} {kind} {years}")
        return false
    }
    let until = turnNow() + years
    local found = null
    foreach (p in P().list)
        if (p.owner == owner && p.school == school && p.kind == kind)
            found = p
    if (found != null)
        found.until = found.until > until ? found.until : until
    else
        P().list.append({ owner, school, kind, until })
    if (kind == "pools")
        foreach (s in settlementsOf(school))
            if ((s.recruitPoolCount ?? 0) > 0)
                s.recruitPoolCount = 0   // writable to 0 only: empties the pools as a capture does
    sync()
    return true
}

function lift(owner, school, kind) {
    let st = P()
    let before = st.list.len()
    st.list = st.list.filter(@(p) !(p.owner == owner && p.school == school && p.kind == kind))
    sync()
    return st.list.len() < before
}

function active() {
    return P().list.map(@(p) clone p)
}

function text(kind, schoolName, years) {
    return kind in TEXT ? TEXT[kind](schoolName, years) : kind
}

function turnStart() {
    let st = P()
    let now = turnNow()
    let gone = st.list.filter(@(p) p.until <= now)
    st.list = st.list.filter(@(p) p.until > now)
    foreach (p in gone)
        say($"{p.owner} price {p.kind} on {p.school} ended")
    sync()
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

// A building queued during the turn must be frozen before the end of turn: the engine advances construction BEFORE
// FactionTurnEnd fires (final review 2026-11-22: a 1-turn building dodged Idle masons). AddedToBuildingQueue marks the
// masons freeze dirty and the next tick re-applies it (whether or not the item is in the queue when the event fires).
local masonsDirty = false
::events.on("AddedToBuildingQueue", function(e) {
    if (P().list.len() > 0)
        masonsDirty = true
})

::events.on("campaignTick", function(...) {
    if (!masonsDirty)
        return
    masonsDirty = false
    try {
        sync()
    }
    catch (err) {
        say($"queue re-freeze failed: {err}")
    }
})

U.onMapReady("prices", function() {
    try {
        sync()
    }
    catch (err) {
        say($"map ready failed: {err}")
    }
})

return { KINDS, charge, lift, active, isOn, counterName, settlementsOf, text, turnStart, sync }
