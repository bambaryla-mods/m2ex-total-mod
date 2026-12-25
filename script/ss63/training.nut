// Training grounds (CORE module, 2026-12-24): one of our mustering grounds (outposts.nut) trains a whole army at once out of
// the recruitment pools of all our cities. Only units of the school of the ground's own province (recruit_groups.nut). The
// units leave the cities' pools and are paid for at the order, at the cities' own prices; TURNS turns later they stand in
// the ground's garrison, with the experience and upgrades their city gives. Window: training_window.nut.
//
// One army at a time in each ground, MAX units; one order can fill any number of grounds (2026-12-25, user). An order can be called off in the turn it was given (all back). A ground
// under siege lets nobody out until it is relieved; a ground lost loses the army in it. Units that find no room in the
// garrison wait for it (every turn start, or Collect in the window).
//
// State (saved): ::persistent.training = { orders = { "<ground's internal name>" -> { school, shown, turn, due, cost, told,
//   units = [ { t = unit type name, xp, armour, weapon, city = internal name, cost } ] } } }

let U = require("ss63.util")
let { floor } = require("math")

const CW = "commonwealth"
const TURNS = 5
const MAX = 20
let GROUP_OF = { britonus = "british" }     // school -> its group in recruit_groups.nut, where the two differ

function say(msg) {
    error($"ss63.training: {msg}\n")
}

function S() {
    return U.saved("training", { orders = {} })
}

function cw() {
    return U.factionNamed(CW)
}

function turnNow() {
    return ::game.campaign()?.turnNumber ?? 0
}

function letter(key, title, body, s) {
    try {
        require("ss63.letters").send(key, "hungarian_king_coronation", title, body,
            { annal = "legion", urgent = true, x = s?.tileX ?? -1, y = s?.tileY ?? -1 })
    }
    catch (e) { say($"letter {key} failed: {e}") }
}

function grounds() {
    return require("ss63.outposts").held("muster")
}

function besieged(s) {
    return (s?.siegeCount ?? 0) > 0
}

function schoolOf(ground) {
    return require("ss63.schools").schoolOf(::stratMap.region(ground.regionId)?.name)
}

function schoolLabel(school) {
    return require("ss63.schools").SCHOOLS?[school]?.label ?? school
}

function orderOf(ground) {
    return S().orders?[ground.name]
}

function poolsOf(s) {
    let out = {}
    for (local i = 0; i < (s.recruitPoolCount ?? 0); ++i) {
        let p = s.recruitPool(i)
        if (p != null)
            out[p.unitTypeIndex] <- p.available
    }
    return out
}

// what our cities have ready of a school: [ { t, name, left, lots = [ { s, ut, n, cost, xp, armour, weapon } ] } ], dearest first.
// A lot is one city's; the best trained come first, then the fullest pool.
function stock(school) {
    let by = {}
    let f = cw()
    if (f == null || school == null)
        return []
    let groups = require("ss63.recruit_groups").units
    let want = GROUP_OF?[school] ?? school
    for (local i = 0; i < f.settlementCount; ++i) {
        let s = f.settlement(i)
        if (s == null || s.isMinorSettlement || besieged(s))
            continue
        let pools = poolsOf(s)
        for (local o = 0; o < 300; ++o) {
            let q = s.recruitmentOption(o)
            if (q == null)
                break
            let ut = q?.unitType           // null: an agent
            if (ut == null || q?.retrainingUnit != null || (groups?[ut.name] ?? []).indexof(want) == null)
                continue
            let n = floor(pools?[ut.index] ?? 0.0).tointeger()
            if (n < 1)
                continue
            if (!(ut.name in by))
                by[ut.name] <- { t = ut.name, name = ut.displayName ?? ut.name, left = 0, lots = [] }
            by[ut.name].left += n
            by[ut.name].lots.append({ s, ut = ut.index, n, cost = q.cost, xp = q.experience, armour = q.armourUpgrade, weapon = q.weaponUpgrade })
        }
    }
    let out = []
    foreach (_t, e in by) {
        e.lots.sort(@(a, b) b.xp <=> a.xp || b.n <=> a.n || a.s.name <=> b.s.name)
        out.append(e)
    }
    out.sort(@(a, b) b.lots[0].cost <=> a.lots[0].cost || a.name <=> b.name)
    return out
}

// the units a choice ({ type -> number }) would take, city by city: { n, cost, short, take = [ { lot, t } ] }. used = what the
// armies before it took already ({ type -> { city -> number } }); this one's units are added to it.
function quote(st, picks, used) {
    let out = { n = 0, cost = 0, short = false, take = [] }
    foreach (e in st) {
        local want = picks?[e.t] ?? 0
        if (want < 1)
            continue
        if (!(e.t in used))
            used[e.t] <- {}
        let gone = used[e.t]
        foreach (lot in e.lots)
            for (local k = gone?[lot.s.name] ?? 0; k < lot.n && want > 0; ++k) {
                want--
                gone[lot.s.name] <- k + 1
                out.n++
                out.cost += lot.cost
                out.take.append({ lot, t = e.t })
            }
        if (want > 0)
            out.short = true
    }
    foreach (t, n in picks)
        if (n > 0 && st.findindex(@(e) e.t == t) == null)
            out.short = true
    return out
}

// all the planned armies out of the same pools, in the order of the grounds: { n, cost, short, by = { ground's name -> quote } }.
// plans = { "<ground's internal name>" -> { type -> number } }; stockOf(school) = its stock()
function quoteAll(plans, stockOf) {
    let out = { n = 0, cost = 0, short = false, by = {} }
    let used = {}
    foreach (g in grounds()) {
        let q = g.name in plans ? quote(stockOf(schoolOf(g)), plans[g.name], used) : null
        if (q == null || (q.n == 0 && !q.short))
            continue
        out.by[g.name] <- q
        out.n += q.n
        out.cost += q.cost
        out.short = out.short || q.short
    }
    return out
}

// why this ground takes no order now, or null
function closed(ground) {
    if (grounds().findindex(@(s) s.name == ground?.name) == null)
        return "This mustering ground is not ours"
    if (orderOf(ground) != null)
        return "An army is already in training here"
    if (besieged(ground))
        return "The grounds are besieged"
    if (schoolOf(ground) == null)
        return "This province has no military school yet"
    return null
}

function takeFrom(s, ut, n) {
    return s.setRecruitPool(ut, (poolsOf(s)?[ut] ?? 0.0) - n)
}

// the plans cut down to what the cities still have and to the grounds that still take an order
function fit(plans, stockOf) {
    let out = {}
    let gone = {}
    foreach (g in grounds()) {
        if (!(g.name in plans) || closed(g) != null)
            continue
        let mine = {}
        foreach (e in stockOf(schoolOf(g))) {
            let free = e.left - (gone?[e.t] ?? 0)
            let want = plans[g.name]?[e.t] ?? 0
            let n = want < free ? want : free
            if (n > 0) {
                mine[e.t] <- n
                gone[e.t] <- (gone?[e.t] ?? 0) + n
            }
        }
        if (mine.len() > 0)
            out[g.name] <- mine
    }
    return out
}

// one army in each planned ground, all or none: null when they are in training, else what stands in the way (nothing is
// taken or paid then)
function order(plans) {
    if (U.battlePending(null))
        return "Not during a battle"
    let gs = grounds()
    foreach (name, picks in plans) {
        if (picks.findvalue(@(n) n > 0) == null)
            continue
        let g = gs.findvalue(@(s) s.name == name)
        let why = closed(g)
        if (why != null)
            return g == null ? why : $"{g.displayName}: {why}"
    }
    let read = {}
    let all = quoteAll(plans, function(school) {
        if (!(school in read))
            read[school] <- stock(school)
        return read[school]
    })
    if (all.short)
        return "The cities no longer have all of these units"
    if (all.n == 0)
        return "Choose at least one unit"
    foreach (g in gs)
        if ((all.by?[g.name]?.n ?? 0) > MAX)
            return $"{g.displayName}: an army holds {MAX} units"
    let f = cw()
    if (f.money < all.cost)
        return all.by.len() == 1 ? "We cannot pay for this army" : "We cannot pay for these armies"
    local made = 0
    foreach (g in gs) {
        if (!(g.name in all.by))
            continue
        let units = []
        local cost = 0
        foreach (x in all.by[g.name].take) {
            if (!takeFrom(x.lot.s, x.lot.ut, 1)) {      // not seen to happen: the unit stays in its city, unpaid
                say($"{x.lot.s.name}: the pool of {x.t} refused")
                continue
            }
            units.append({ t = x.t, xp = x.lot.xp, armour = x.lot.armour, weapon = x.lot.weapon, city = x.lot.s.name, cost = x.lot.cost })
            cost += x.lot.cost
        }
        if (units.len() == 0)
            continue
        let school = schoolOf(g)
        f.money = f.money - cost
        S().orders[g.name] <- { school, shown = g.displayName, turn = turnNow(), due = turnNow() + TURNS, cost, told = false, units }
        made++
        say($"{g.name}: {units.len()} {school} units in training for {cost}")
    }
    return made > 0 ? null : "The cities gave no units"
}

function cancelable(ground) {
    let o = orderOf(ground)
    return o != null && o.turn == turnNow()
}

function cancel(ground) {
    let o = orderOf(ground)
    if (o == null)
        return "Nothing is in training here"
    if (!cancelable(ground))
        return "The men are already on their way"
    let f = cw()
    let at = {}
    for (local i = 0; i < f.settlementCount; ++i)
        at[f.settlement(i).name] <- f.settlement(i)
    foreach (u in o.units)
        if (u.city in at)
            takeFrom(at[u.city], ::units.indexOf(u.t), -1)
    f.money = f.money + o.cost
    S().orders.$rawdelete(ground.name)
    return null
}

// the trained men into the garrison, as many as it has room for; how many went in
function release(ground) {
    let o = orderOf(ground)
    if (o == null || turnNow() < o.due || besieged(ground))
        return 0
    let a = ground.army ?? ground.createGarrisonArmy()
    if (a == null || U.battlePending(a))
        return 0
    let wait = []
    local made = 0
    foreach (u in o.units) {
        if (a.unitCount < MAX && a.createUnit(u.t, u.xp, u.armour, u.weapon, -1) != null)
            made++
        else
            wait.append(u)
    }
    o.units = wait
    let x = wait.len()
    if (x == 0)
        S().orders.$rawdelete(ground.name)
    if (made > 0)
        try { require("ss63.unit_names").sweep() } catch (e) { say($"naming failed: {e}") }
    if (!o.told && (made > 0 || x > 0)) {
        o.told = true
        letter($"training:{ground.name}:{o.due}", "An Army Stands Ready", $"The {schoolLabel(o.school)} army trained at {ground.displayName} is ready to march."
            + (x == 0 ? "" : $" {x} of its {made + x} units wait outside for room in the garrison: move some men out and press Collect."), ground)
    }
    say($"{ground.name}: {made} units released, {x} wait")
    return made
}

function turnTick() {
    let here = {}
    foreach (g in grounds())
        here[g.name] <- g
    let lost = []
    foreach (name, _o in S().orders)
        if (!(name in here))
            lost.append(name)
    foreach (name in lost) {
        let o = S().orders[name]
        S().orders.$rawdelete(name)
        letter($"training:lost:{name}:{o.due}", "An Army Lost in Training", $"{o.shown} is no longer ours. The {schoolLabel(o.school)} army in training there is lost with it.", null)
    }
    foreach (_n, g in here)
        try { release(g) } catch (e) { say($"{g.name}: release failed: {e}") }
}

function tickSoon() {
    if (::game.localFaction()?.name == CW)
        U.whenSafe("training", function() { turnTick() })
}

::events.on("FactionTurnStart", function(e) {
    if (e?.faction?.name == CW)
        tickSoon()
})
U.onMapReady("training", tickSoon)     // the autosave of a turn start is written before that turn's armies come out

return { TURNS, MAX, grounds, schoolOf, schoolLabel, orderOf, stock, quoteAll, fit, closed, order, cancel, cancelable, release, turnTick, turnNow }
