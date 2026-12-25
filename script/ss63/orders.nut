// The knightly orders (CORE module, 2026-11-29; docs/superpowers/specs/2026-11-29-knightly-orders-design.md).
//
// The Hunters' Order cannot field its own men for long: when one of its missions is won, the player picks which of ten
// knightly orders sends the companies (3, drawn from that order's 10-unit roster). Each order has a limited pool
// (Teutons 20, the rest 10). Refilling: the Sejm petition (one order back to full, ALL recruiting stops for 3 turns), or
// refusing rewards (every 3rd refusal gives the emptiest order 2 companies).
// Characteristics (one company = the full effect; land effects need a company in any Commonwealth army in the province):
//   Templars / Eagle Watch / Dawnguard: Hell / beastmen / undead lose 10% of their men at the start of a FOUGHT battle
//     (autoresolve has no battle ticks; shrinking units while a battle is set up asserts in the engine)
//   St Lazarus: after a battle the army survives, 15% of each non-order unit's losses come back (snapshot when the
//     prebattle panel opens, so fought and autoresolved battles of the player both count)
//   Knights of the Tau: +20% campaign movement (every unit's movePoints and the characters' pools, at the Commonwealth turn start)
//   Montesa: +20% public order through the script-planted building order_montesa (edb area)
//   Hospitallers: scars heal +3 a turn faster (scars.heal asks healBonus)
//   Santiago: every non-Polish faith -2 points a turn, Polish gains them; Hunters' Order: beastmen faith -3, Polish gains
//   Teutons: the biggest pool
// State (saved): ::persistent.orders = { pool = {id: n}, pending = [{id, turn, x, y, enemy, why}], nextId, refusals,
//   freezeUntil, frozen = [settlement names], montesa = {settlement name: true}, log = [...] }

let U = require("ss63.util")
let { min } = require("math")
local D = null
try { D = require("ss63.orders_data") } catch (_e) { D = null }   // removed data = the module stays idle

const CW = "commonwealth"
const LOG_KEEP = 30

function say(msg) {
    error($"ss63.orders: {msg}\n")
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

function orderOf(id) {
    foreach (o in D?.ORDERS ?? [])
        if (o.id == id)
            return o
    return null
}

function P() {
    let p = U.saved("orders", { pool = {}, pending = [], nextId = 1, refusals = 0, freezeUntil = -1, frozen = [], montesa = {}, log = [] })
    foreach (o in D?.ORDERS ?? [])
        if (!(o.id in p.pool))
            p.pool[o.id] <- o.pool
    return p
}

function note(line) {
    let p = P()
    p.log.append({ turn = turnNow(), text = line })
    while (p.log.len() > LOG_KEEP)
        p.log.remove(0)
}

local seed = 0
function rnd(n) {
    if (seed == 0) {
        local s = 7247
        try { s = s ^ ::clock().tointeger() } catch (_e) {}
        try { s = s ^ (turnNow() * 104729) } catch (_e) {}
        seed = s == 0 ? 1 : s
    }
    seed = (seed * 1103515245 + 12345) & 0x7fffffff
    return (seed >> 8) % n
}

function cheb(ax, ay, bx, by) {
    let dx = ax - bx
    let dy = ay - by
    let adx = dx < 0 ? -dx : dx
    let ady = dy < 0 ? -dy : dy
    return adx > ady ? adx : ady
}

// --- who is in an army ------------------------------------------------------------------------------------------------
function ordersIn(army) {
    let out = {}
    if (army == null || !army.valid || D == null)
        return out
    for (local i = 0; i < army.unitCount; ++i) {
        let u = army.unit(i)
        let o = D.UNIT_ORDER?[u?.type?.name ?? ""]
        if (o != null && (u.soldiers ?? 0) > 0)
            out[o] <- true
    }
    return out
}

function isOrderUnit(u) {
    return D != null && (D.UNIT_ORDER?[u?.type?.name ?? ""] != null)
}

// --- rewards ----------------------------------------------------------------------------------------------------------
let liveArmies = {}   // pending id -> the winning army (this session only)

// a won Hunters' mission: queue the choice (the window opens on the Commonwealth's map). Returns the letter clause.
function queue(w, enemy, why, x = null, y = null, army = null) {
    if (D == null)
        return ""
    let p = P()
    local px = w?.x ?? x
    local py = w?.y ?? y
    if (px == null) {
        let cap = cw()?.capital
        px = cap?.tileX ?? 0
        py = cap?.tileY ?? 0
    }
    let id = p.nextId
    p.nextId = id + 1
    p.pending.append({ id, turn = turnNow(), x = px, y = py, enemy = enemy ?? "", why = why ?? "hunt" })
    if (army != null && army.valid)
        liveArmies[id] <- army
    say($"reward queued #{id} ({why}, {enemy}) at {px},{py}")
    return "the knightly orders await your word on who answers (the Orders window)"
}

function armyNear(x, y) {
    let f = cw()
    if (f == null)
        return null
    local best = null
    local bestD = 3
    for (local i = 0; i < f.armyCount; ++i) {
        let a = f.army(i)
        if (a == null || !a.valid || a.isNavy || a.tileX == null)
            continue
        let d = cheb(a.tileX, a.tileY, x, y)
        if (d < bestD) {
            bestD = d
            best = a
        }
    }
    return best
}

function pendingAt(idx) {
    let p = P()
    return (idx >= 0 && idx < p.pending.len()) ? p.pending[idx] : null
}

// the emptiest order (fewest companies left; ties: the first in the list)
function emptiest() {
    let p = P()
    local best = null
    foreach (o in D.ORDERS)
        if (best == null || p.pool[o.id] < p.pool[best.id])
            best = o
    return best
}

function drop(idx) {
    let p = P()
    let r = p.pending[idx]
    p.pending.remove(idx)
    if (r.id in liveArmies)
        liveArmies.$rawdelete(r.id)
    return r
}

// choose(idx, orderId) -> null on success, else the reason
function choose(idx, orderId) {
    let r = pendingAt(idx)
    let o = orderOf(orderId)
    if (r == null || o == null)
        return "nothing to choose"
    let p = P()
    let n = min(D.COMPANIES, p.pool[o.id])
    if (n <= 0)
        return $"{o.title} has no one left to send"
    local army = liveArmies?[r.id]
    if (army == null || !army.valid)
        army = armyNear(r.x, r.y)
    let oid = o.id
    // companies that find no room when they are created later go back to the pool (review 2026-11-29)
    let names = require("ss63.reward_units").give(o.units, n, army, r.x, r.y, $"order {o.id}", function(placed, wanted) {
        if (placed < wanted) {
            let q = P()
            q.pool[oid] = min(orderOf(oid).pool, q.pool[oid] + wanted - placed)
            note($"{wanted - placed} companies of {orderOf(oid).title} found no room and went home")
        }
    })
    if (names.len() == 0)
        return "there is nowhere to put them (no town or army with room)"
    p.pool[o.id] = p.pool[o.id] - names.len()
    drop(idx)
    note($"{o.title} sent {", ".join(names)} ({p.pool[o.id]} left)")
    try { require("ss63.missions").note("order", $"{o.title} answer the Hunters' call: {", ".join(names)}.") } catch (_e) {}
    return null
}

// refuse(idx): every REFUSE_EVERY-th refusal gives the emptiest order REFUSE_GIVE companies (capped at its pool size)
function refuse(idx) {
    let r = pendingAt(idx)
    if (r == null)
        return "nothing to refuse"
    let p = P()
    drop(idx)
    p.refusals++
    if (p.refusals % D.REFUSE_EVERY == 0) {
        let o = emptiest()
        let before = p.pool[o.id]
        p.pool[o.id] = min(o.pool, before + D.REFUSE_GIVE)
        note($"reward refused; the orders took note: {o.title} {before} -> {p.pool[o.id]}")
    }
    else
        note($"reward refused ({p.refusals % D.REFUSE_EVERY} of {D.REFUSE_EVERY} towards a refill)")
    return null
}

// --- the Sejm petition and the recruitment freeze ----------------------------------------------------------------------
function freezeActive() {
    return P().freezeUntil > turnNow()
}

function isRuin(s) {
    try {
        let reg = ::stratMap.region(s.regionId)
        return reg != null && require("ss63.scars").ruinOf(reg.name) != null
    }
    catch (_e) {
        return false
    }
}

// every Commonwealth settlement: pools emptied and frozen; the ones we froze are remembered
function freezeTick() {
    let p = P()
    let f = cw()
    if (f == null)
        return
    if (freezeActive()) {
        local n = 0
        for (local i = 0; i < f.settlementCount; ++i) {
            let s = f.settlement(i)
            if (s == null || !s.valid)
                continue
            if (!s.recruitPoolFrozen && p.frozen.indexof(s.name) == null)
                p.frozen.append(s.name)
            if (p.frozen.indexof(s.name) != null) {
                s.recruitPoolCount = 0
                s.recruitPoolFrozen = true   // freezer: prices.healStuck knows this one (freezeUntil / frozen)
                n++
            }
        }
        say($"recruitment frozen in {n} settlements until turn {p.freezeUntil}")
        return
    }
    if (p.frozen.len() == 0)
        return
    local n = 0
    foreach (name in p.frozen) {
        let s = C().settlementByName(name)
        if (s != null && s.valid && !isRuin(s)) {      // whoever holds it now: a town lost meanwhile thaws too (review)
            s.recruitPoolFrozen = false
            n++
        }
    }
    p.frozen.clear()
    note("the orders have found their chosen ones: recruitment resumes")
    say($"recruitment thawed in {n} settlements")
}

// petition(orderId) -> null on success, else the reason
function petition(orderId) {
    let o = orderOf(orderId)
    if (o == null)
        return "no such order"
    let p = P()
    if (freezeActive())
        return "the orders are still searching for the last chosen ones"
    if (p.pool[o.id] >= o.pool)
        return $"{o.title} is at full strength"
    p.pool[o.id] = o.pool
    p.freezeUntil = turnNow() + D.FREEZE_TURNS
    freezeTick()
    note($"the Sejm asked {o.title} to replenish its ranks; all recruiting stops for {D.FREEZE_TURNS} turns")
    try {
        require("ss63.letters").send($"orders:petition:{turnNow()}", "great_council", $"The Sejm petitions {o.title}",
            $"At the Sejm's request {o.title} will fill its ranks again. While the brothers search the Commonwealth for their "
            + $"chosen ones, every hand that could carry a pike is spoken for: no regiment can be raised for {D.FREEZE_TURNS} turns.",
            { urgent = true })
    }
    catch (_e) {}
    return null
}

// --- presence in provinces (land characteristics) -----------------------------------------------------------------------
local presenceTurn = -1
local presence = {}   // region name -> { orderId = true }
function presenceMap() {
    if (presenceTurn == turnNow())
        return presence
    presence = {}
    presenceTurn = turnNow()
    let f = cw()
    if (f == null)
        return presence
    for (local i = 0; i < f.armyCount; ++i) {
        let a = f.army(i)
        if (a == null || !a.valid || a.isNavy || a.regionId == null)
            continue
        let reg = ::stratMap.region(a.regionId)
        if (reg == null)
            continue
        foreach (o, _v in ordersIn(a)) {
            if (!(reg.name in presence))
                presence[reg.name] <- {}
            presence[reg.name][o] <- true
        }
    }
    return presence
}

function present(regionName, orderId) {
    return presenceMap()?[regionName]?[orderId] ?? false
}

// scars.heal asks: extra healing for a province where a Hospitaller company stands
function healBonus(provName) {
    if (D == null)
        return 0
    try { return present(provName, "hospitaller") ? D.SCAR_HEAL : 0 } catch (_e) { return 0 }
}

local POLISH = -1
local BEAST = -1
function faithIds() {
    if (POLISH < 0) {
        POLISH = ::game.religionId("polish") ?? -1
        BEAST = ::game.religionId("beastmen") ?? -1
    }
}

// move `take` (capped at what each faith holds) from the listed faiths to the Polish one. setReligion rescales every
// other faith on each call (review 2026-11-29), so the target histogram is computed from ONE snapshot and written in
// a few passes: each pass moves every share closer, and the targets sum to 1, so it settles on them.
function shiftFaith(s, ids, take) {
    if (s == null || !s.valid || POLISH < 0)
        return 0.0
    let n = ::game.religionCount() ?? 0
    let want = []
    for (local i = 0; i < n; ++i)
        want.append(s.religion(i) ?? 0.0)
    local moved = 0.0
    foreach (id in ids) {
        if (id == POLISH || id < 0 || id >= n)
            continue
        let t = want[id] < take ? want[id] : take
        if (t > 0.0001) {
            want[id] -= t
            moved += t
        }
    }
    if (moved <= 0.0)
        return 0.0
    want[POLISH] += moved
    for (local pass = 0; pass < 4; ++pass)
        for (local i = 0; i < n; ++i)
            if ((want[i] - (s.religion(i) ?? 0.0)) * (want[i] - (s.religion(i) ?? 0.0)) > 0.0000001)
                s.setReligion(i, want[i])
    return moved
}

function landTick() {
    presenceTurn = -1            // always fresh: companies come and go within a turn
    faithIds()
    let n = ::game.religionCount() ?? 0
    let all = []
    for (local i = 0; i < n; ++i)
        all.append(i)
    let map = presenceMap()
    let p = P()
    local santiago = 0
    local hunters = 0
    foreach (regName, orders in map) {
        let reg = ::stratMap.findRegion(regName)
        let s = reg?.settlement
        if (s == null || !s.valid || s.owner?.name != CW)
            continue
        if (orders?.santiago)
            santiago += shiftFaith(s, all, D.SANTIAGO_FAITH) > 0 ? 1 : 0
        if (orders?.hunters && BEAST >= 0)
            hunters += shiftFaith(s, [BEAST], D.HUNTERS_FAITH) > 0 ? 1 : 0
    }
    // Montesa encampments: planted where a company stands, struck where none does
    let want = {}
    foreach (regName, orders in map) {
        if (!orders?.montesa)
            continue
        let s = ::stratMap.findRegion(regName)?.settlement
        if (s != null && s.valid && s.owner?.name == CW)
            want[s.name] <- s
    }
    foreach (name, _v in clone p.montesa) {
        if (name in want)
            continue
        let s = C().settlementByName(name)
        if (s != null && s.valid && s.buildingOfChain(D.MONTESA_CHAIN) != null)
            s.destroyBuilding(D.MONTESA_CHAIN, false)
        p.montesa.$rawdelete(name)
    }
    foreach (name, s in want) {
        if (s.buildingOfChain(D.MONTESA_CHAIN) == null && s.createBuilding(D.MONTESA_LEVEL) == null)
            say($"{name}: Montesa encampment refused")
        p.montesa[name] <- true
    }
    say($"land: santiago {santiago}, hunters {hunters}, montesa {want.len()}")
}

// Knights of the Tau: every unit of the stack and the characters with it get 20% more movement this turn (hell_march's pattern:
// read every character pool first, scale every unit, then SET the characters to the scaled value read)
function tauTick() {
    let f = cw()
    if (f == null)
        return
    local stacks = 0
    for (local i = 0; i < f.armyCount; ++i) {
        let a = f.army(i)
        if (a == null || !a.valid || a.isNavy || !(ordersIn(a)?.tau ?? false))
            continue
        let chars = []
        if (a.leader != null)
            chars.append([a.leader, a.leader.movementPoints ?? 0])
        for (local j = 0; j < (a.characterCount ?? 0); ++j) {
            let ch = a.character(j)
            if (ch != null)
                chars.append([ch, ch.movementPoints ?? 0])
        }
        for (local k = 0; k < a.unitCount; ++k) {
            let u = a.unit(k)
            let mp = u?.movePoints ?? 0
            if (mp > 0)
                u.movePoints = mp * D.TAU_MOVE
        }
        foreach (cp in chars)
            if (cp[1] > 0)
                U.setMovement(cp[0], cp[1] * D.TAU_MOVE)
        stacks++
    }
    if (stacks > 0)
        say($"tau march: {stacks} stacks")
}

::events.on("FactionTurnStart", function(e) {
    let f = e?.faction
    if (D == null || f == null || f.name != CW || f.id != ::game.localFactionId() || !U.mapUp())
        return
    presenceTurn = -1
    foreach (job in [freezeTick, landTick, tauTick]) {
        try { job() } catch (err) { say($"turn job failed: {err}") }
    }
})

// --- battles ----------------------------------------------------------------------------------------------------------
// Templars / Eagle Watch / Dawnguard: the dark loses PREKILL_SHARE of its men once, at the first deployment tick
local killedFor = null
::events.on("PreBattle", function(...) { killedFor = null })

function prekill(b) {
    let cwF = cw()
    if (cwF == null)
        return
    let mine = {}            // side index -> { orderId = true }
    for (local s = 0; s < b.sideCount; ++s) {
        let side = b.side(s)
        if (side == null || !side.hasFaction(cwF.id))
            continue
        mine[s] <- {}
        for (local a = 0; a < side.armyCount; ++a)
            foreach (o, _v in ordersIn(side.armySlot(a)?.army))
                mine[s][o] <- true
    }
    if (mine.len() == 0)
        return
    let hits = {}            // dark faction name -> true when an order on the CW side hunts it
    foreach (_s, orders in mine)
        foreach (o, _v in orders)
            if (o in D.PREKILL)
                hits[D.PREKILL[o]] <- true
    if (hits.len() == 0)
        return
    local units = 0
    local men = 0
    for (local s = 0; s < b.sideCount; ++s) {
        if (s in mine)
            continue
        let side = b.side(s)
        for (local a = 0; a < (side?.armyCount ?? 0); ++a) {
            let army = side.armySlot(a)?.army
            // horde split 2026-12-11: an order hunting "forest" / "undead" hunts every herd / dead domain
            if (army == null || !army.valid || !(require("ss63.evil_kin").template(army.faction?.name ?? "") in hits))
                continue
            for (local i = 0; i < army.unitCount; ++i) {
                let u = army.unit(i)
                let n = u?.soldiersInBattle ?? 0
                let k = (n * D.PREKILL_SHARE).tointeger()
                if (k > 0) {
                    u.soldiersInBattle = n - k
                    units++
                    men += k
                }
            }
        }
    }
    say($"prekill: {men} men in {units} enemy units ({", ".join(hits.keys())})")
}

::events.on("battleTick", function(...) {
    if (D == null || killedFor != null || !U.mapUp())   // historical / custom battles have no campaign behind them
        return
    try {
        let b = ::battle.current()
        if (b == null || (b.phase ?? 0) < 3)
            return
        killedFor = true
        prekill(b)
    }
    catch (e) {
        killedFor = true
        say($"prekill failed: {e}")
    }
})

// St Lazarus: snapshot the Commonwealth units of armies with Lazarites before the battle; after it, 15% of each
// non-order unit's losses come back (written when no battle is pending)
local lazSnap = []    // [{ unit, men }]
// PreBattlePanelOpen + battle.recent(): on the campaign side battle.current() is null (review 2026-11-29), recent()
// is the battle being set up (battle_ledger does the same). The panel opens before a fought and an autoresolved battle.
::events.on("PreBattleWithdrawal", function(...) { lazSnap = [] })
::events.on("PreBattlePanelOpen", function(...) {
    lazSnap = []
    killedFor = null
    if (D == null)
        return
    try {
        let b = ::battle.recent()
        let cwF = cw()
        if (b == null || cwF == null)
            return
        for (local s = 0; s < b.sideCount; ++s) {
            let side = b.side(s)
            if (side == null || !side.hasFaction(cwF.id))
                continue
            for (local a = 0; a < side.armyCount; ++a) {
                let army = side.armySlot(a)?.army
                if (army == null || army.faction?.name != CW || !(ordersIn(army)?.lazarus ?? false))
                    continue
                for (local i = 0; i < army.unitCount; ++i) {
                    let u = army.unit(i)
                    if (u != null && !isOrderUnit(u))
                        lazSnap.append({ unit = u, men = u.soldiers })
                }
            }
        }
    }
    catch (e) {
        say($"lazarus snapshot failed: {e}")
    }
})

U.onBattleEnd("orders.lazarus", function(_b) {
    if (D == null || lazSnap.len() == 0)
        return
    let todo = []
    foreach (r in lazSnap) {
        let u = r.unit
        if (u == null || !u.valid || (u.soldiers ?? 0) <= 0)
            continue
        let lost = r.men - u.soldiers
        let back = (lost * D.LAZARUS_SHARE + 0.5).tointeger()
        if (back > 0)
            todo.append({ u, back })
    }
    lazSnap = []
    if (todo.len() == 0)
        return
    U.whenSafe("orders.lazarus", function() {
        local men = 0
        foreach (t in todo) {
            if (!t.u.valid)
                continue
            let cap = t.u.soldiersMax ?? (t.u.soldiers + t.back)
            let want = min(cap, t.u.soldiers + t.back)
            if (want > t.u.soldiers) {
                men += want - t.u.soldiers
                t.u.soldiers = want
            }
        }
        if (men > 0)
            note($"the Lazarite brothers tended the wounded: {men} men back in the ranks")
    })
})

// --- views for the window ---------------------------------------------------------------------------------------------
function view() {
    let p = P()
    return {
        orders = (D?.ORDERS ?? []).map(@(o) { id = o.id, name = o.name, title = o.title, max = o.pool, left = p.pool?[o.id] ?? 0, trait = o.trait })
        pending = p.pending.map(@(r) clone r)
        refusals = p.refusals
        every = D?.REFUSE_EVERY ?? 3
        freezeUntil = p.freezeUntil
        freezing = freezeActive()
        turn = turnNow()
        log = p.log.map(@(l) clone l)
        companies = D?.COMPANIES ?? 3
    }
}

return { queue, choose, refuse, petition, view, healBonus, ordersIn, present, freezeTick, landTick, tauTick, prekill,
    shiftFaith, faithIds,
    emptiest, ready = @() D != null }
