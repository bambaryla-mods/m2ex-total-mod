// Beastmen-marked forests (CORE module, 2026-11-19; FEATURES_evil_taint.md 5, idea 96).
//
// Woods the beastfolk use for years become marked: Herd Wood / Herdstone Wood / Heart of the Herds (m 1-3).
//   use: at each forest turn end, +1 per forest army on a forest tile of an eligible province (+3 if it sat 2+ turns),
//        -1 a turn with none there; m from use 25 / 60 / 120 (use capped at 160); at most MARK_MAX marked at once
//   eligible: at least MARK_MIN_WOOD forest tiles (herd_forest_data.nut) and a frontier (forest-held and bordering a
//        non-evil province, or held by anyone else)
//   a mark: herds out of the heart every 15/10/6 turns (4-6 / 6-8 / 8-12 units, hunting the nearest city), beastmen
//        faith into the province and its neighbours (taint.nut pressure), great incursions sooner (evil_marches)
// The Hunters' Order (Hunters+) offers "Break the herd-mark": destroy the herdstone host that accepting pins at the
// heart, then hold the province 2 turns. Reward: m - 1 (m 0 = 30 turns immune), beastmen faith halved there and in
// our neighbouring towns.
//
// State (saved): ::persistent.herdMarks = { prov -> { use, m, heart = [x, y], lastHerd, immune } }

let U = require("ss63.util")
let M = require("ss63.missions")
let D = require("ss63.taint_data")
let T = require("ss63.taint")
let WOOD = require("ss63.herd_forest_data")
let K = require("ss63.evil_kin")   // horde split 2026-12-11: every herd wears the woods; the nearest herd comes out
let { max, min } = require("math")

const CW = "commonwealth"

function say(msg) {
    error($"ss63.herd_marks: {msg}\n")
}

function S() {
    return U.saved("herdMarks", {})
}

function rec(prov) {
    let st = S()
    if (!(prov in st))
        st[prov] <- { use = 0, m = 0, heart = null, lastHerd = -99, immune = -1 }
    return st[prov]
}

function level(prov) {
    return S()?[prov]?.m ?? 0
}

function frontier(reg) {
    let o = reg.faction?.name
    if (!K.isBeast(o))
        return true
    for (local i = 0; i < reg.neighbourCount; ++i) {
        let n = reg.neighbour(i)?.region
        if (n != null && !n.isSea && !(n.faction?.name in T.DARK))
            return true
    }
    return false
}

function markFor(use) {
    local m = 0
    foreach (i, v in D.MARK_AT)
        if (use >= v)
            m = i + 1
    return m
}

function relevel() {
    let st = S()
    let now = M.turn()
    let ranked = []
    foreach (prov, e in st) {
        let want = e.immune >= now ? 0 : markFor(e.use)
        e.m = want
        if (want > 0)
            ranked.append([prov, e.use])
    }
    if (ranked.len() > D.MARK_MAX) {
        ranked.sort(@(a, b) b[1] <=> a[1])
        foreach (x in ranked.slice(D.MARK_MAX))
            st[x[0]].m = 0
    }
}

function isForestTile(t) {
    let g = t?.groundType
    return g == ::Enum.StrategyGroundType.woodland || g == ::Enum.StrategyGroundType.denseForest
}

::events.on("FactionTurnEnd", function(p) {
    let f = p?.faction
    if (!K.isBeast(f) || !U.mapUp())
        return
    try {
        let hit = {}
        for (local i = 0; i < f.armyCount; ++i) {
            let a = f.army(i)
            if (a == null || !a.valid || a.isNavy || a.tileX == null || a.inSettlement() != null || a.inFort() != null)
                continue
            let t = ::stratMap.tile(a.tileX, a.tileY)
            if (t == null || !isForestTile(t))
                continue
            let reg = ::stratMap.region(t.regionId)
            if (reg == null || (WOOD?[reg.name] ?? 0) < D.MARK_MIN_WOOD || !frontier(reg))
                continue
            hit[reg.name] <- (hit?[reg.name] ?? 0) + (((a.leader?.sedentaryTurns ?? 0) >= 2) ? 3 : 1)
            rec(reg.name).heart = [a.tileX, a.tileY]
        }
        foreach (prov, e in S()) {
            if (prov in hit)
                e.use = min(D.MARK_USE_MAX, e.use + hit[prov])
            else if (e.use > 0)
                e.use--
        }
        let before = {}
        foreach (prov, e in S())
            before[prov] <- e.m
        relevel()
        foreach (prov, e in S())
            if (e.m > (before?[prov] ?? 0)) {
                say($"{prov} is now {D.MARK_NAMES[e.m]} (use {e.use})")
                if (require("ss63.hunters").nearestCw(e.heart?[0] ?? 0, e.heart?[1] ?? 0).d <= 15)
                    M.note("dark", $"The herds have marked the woods of {T.shown(::stratMap.findRegion(prov)?.settlement)}: a {D.MARK_NAMES[e.m]} now.")
            }
    }
    catch (err) {
        say($"use scan failed: {err}")
    }
})

// herds out of the marked woods, at the forest's own turn start
::events.on("FactionTurnStart", function(p) {
    let f = p?.faction
    // once a round, on the first living herd's turn; each mark's herd belongs to the herd nearest to its heart
    if (!K.isBeast(f) || !U.mapUp() || (f.status ?? 0) != 0 || f.name != K.firstAlive("beast"))
        return
    try {
        let now = M.turn()
        foreach (prov, e in S()) {
            if (e.m <= 0 || e.heart == null || now - e.lastHerd < D.MARK_EVERY[e.m])
                continue
            let band = D.MARK_BAND[e.m]
            let n = band[0] + T.rnd(band[1] - band[0] + 1)
            let label = $"ss63_herd_{now}_{prov}"
            let owner = K.holderAt(e.heart[0], e.heart[1], "beast") ?? f
            let army = T.spawnHost(owner, e.heart[0], e.heart[1], n, D.HOST_POOL.forest, "Chieftain Bodyguard", label)
            e.lastHerd = now
            if (army == null)
                continue
            require("ss63.evil_marches").addHunter(label, "city")
            say($"a herd of {army.unitCount} out of {prov}")
        }
    }
    catch (err) {
        say($"herds failed: {err}")
    }
})

function strongMarks() {
    local n = 0
    foreach (_p, e in S())
        if (e.m >= 3)
            n++
    return n
}

function sources() {
    let out = []
    foreach (prov, e in S())
        if (e.m > 0)
            out.append({ prov, kind = "wild", add = e.m * D.MARK_FAITH, cap = D.MARK_CAP[e.m], spread = true })
    return out
}

// --- break the herd-mark (an Order mission) ---------------------------------------------------------------------
M.kind("herd_mark", {
    giver = "order", forced = false
    onAccept = function(m) {
        let e = S()?[m.target.prov]
        let f = (e == null || e.heart == null) ? null : K.holderAt(e.heart[0], e.heart[1], "beast")
        if (e == null || f == null || e.heart == null)
            return
        let label = $"ss63_herdstone_{M.turn()}_{m.id}"
        let army = T.spawnHost(f, e.heart[0], e.heart[1], max(1, e.m) * 3 + 3, (clone D.HOST_POOL.forest).extend(D.HOST_ELITE.forest), "Chieftain Bodyguard", label)
        if (army == null)
            return
        require("ss63.evil_marches").addAmbush(label)
        m.target.label <- label
        m.target.x = army.tileX
        m.target.y = army.tileY
    }
    check = function(m) {
        let now = M.turn()
        if ((m.target?.label ?? "") == "")
            return "void"   // the herdstone host never rose
        if (!(m.data?.broken ?? false)) {
            let ch = M.characterOf(m.target.label)
            // beaten in battle counts even when its chieftain got away - e.g. the host lost as a reinforcing stack
            // (2026-11-22); the remnant scatters like a beaten dark host
            if (ch != null && M.beaten(m.target.label, m.since))
                T.scatter(ch, m.target.label)
            else if (ch != null) {
                if (ch.army?.tileX != null) {
                    m.target.x = ch.army.tileX
                    m.target.y = ch.army.tileY
                }
                return now >= m.due ? "failed" : null
            }
            if (M.wonNear(m.target.x, m.target.y, m.since, 3, m.target.label) == null)
                return now >= m.due ? "failed" : null
            m.data.broken <- true
            m.data.brokenTurn <- now
        }
        // the hold counts from the turn after the stone fell
        if (now > (m.data?.brokenTurn ?? -1) && m.data?.heldTurn != now) {
            m.data.heldTurn <- now
            m.data.held <- M.armyIn(m.target.prov) ? (m.data?.held ?? 0) + 1 : 0
        }
        if ((m.data?.held ?? 0) >= D.BREAK_HOLD)
            return "done"
        return now >= m.due ? "failed" : null
    }
    reward = function(m) {
        let e = S()?[m.target.prov]
        if (e != null) {
            let m1 = max(0, e.m - 1)
            e.use = m1 == 0 ? 0 : D.MARK_AT[m1 - 1]
            if (m1 == 0)
                e.immune = M.turn() + D.MARK_IMMUNE
            relevel()
        }
        let H = require("ss63.hunters")
        let reg = ::stratMap.findRegion(m.target.prov)
        if (reg?.settlement?.owner?.name == CW)
            T.cleanse(reg.settlement, "wild", D.BREAK_KEEP)
        foreach (n in H.cwNeighbours(m.target.prov))
            T.cleanse(n, "wild", D.BREAK_KEEP)
        m.data.paid <- H.payout(2500)
        H.favour(1, "herd_mark")
        let txt = H.rewardWinner(M.wonNear(m.target.x, m.target.y, m.since, 3, m.target.label), "forest")
        if (txt != "")
            M.note("order", txt + ".")
    }
    penalty = function(m) {
        require("ss63.hunters").favour(-1, "herd_mark")
        if ((m.target?.label ?? "") != "")
            try { require("ss63.evil_marches").release(m.target.label, "city") } catch (_e) {}
    }
    text = function(m) {
        let reg = ::stratMap.findRegion(m.target.prov)
        let where = T.shown(reg?.settlement)
        let mk = max(1, level(m.target.prov))
        let stage = (m.data?.broken ?? false) ? $" The herdstone is broken: hold the province ({m.data?.held ?? 0} of {D.BREAK_HOLD} years)." : ""
        return {
            title = $"Break the herd-mark in the woods of {where}"
            body = $"The woods of {where} are a {D.MARK_NAMES[mk]}. Accept, and the herds gather at their stone: destroy them there, then hold the province {D.BREAK_HOLD} years.{stage}"
            reward = $"the mark weakens (gone: {D.MARK_IMMUNE} years' peace), the herds' faith halved there and in our towns around, the Order's favour, companies from a knightly order of your choice"
            penalty = "the Order's favour, and the herd goes hunting"
        }
    }
})

require("ss63.hunters").addOffer("herd_mark", 1, function() {
    foreach (prov, e in S()) {
        if (e.m <= 0 || e.heart == null || M.openFor("herd_mark", prov))
            continue
        let reg = ::stratMap.findRegion(prov)
        if (reg == null)
            continue
        local near = reg.faction?.name == CW
        if (!near)
            near = require("ss63.hunters").cwNeighbours(prov).len() > 0
        if (!near)
            continue
        M.offer("herd_mark", { key = prov, span = D.BREAK_TURNS, target = { prov, x = e.heart[0], y = e.heart[1], label = "" } })
        return true
    }
    return false
})

// tests: set a province's use directly
function debugSet(prov, use, heart = null) {
    let e = rec(prov)
    e.use = use
    if (heart != null)
        e.heart = heart
    relevel()
    return e
}

return { level, strongMarks, sources, debugSet, relevel, all = @() S() }
