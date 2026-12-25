// Haunted ground (CORE module, 2026-11-19; FEATURES_evil_taint.md 4, idea 95). The deliberate exception to the
// 2026-11-15 rule that nothing rises where the dark fought (decision D4): this is slow and province-level.
//
// Where the undead win a big battle (losers lost HAUNT_MIN men; HAUNT_BIG for two steps), the province becomes
// Restless / Haunted / Accursed (h 1-3, never decays). Held by anyone but the undead or the Hell Host it:
//   - adds h x 0.5% evil faith a turn (taint.nut pressure pass, capped)
//   - raises the dead now and then at the battle site (1/3/5% a player turn, 6 turns apart): 4/6/8 units hunting
// The Hunters' Order offers "Lay the dead to rest" for a haunted Commonwealth province: hold it with a general's army
// for 3/4/5 turns and beat the rising that accepting provokes. Then h = 0 and the evil faith there drops to a quarter.
//
// State (saved): ::persistent.haunt = { prov -> { h, x, y, t, lastRise, orcs, elves } }
//   orcs / elves = true once they lost a battle to the dead there: their fallen rise with the rest (2026-12-13; optional)

let U = require("ss63.util")
let M = require("ss63.missions")
let D = require("ss63.taint_data")
let T = require("ss63.taint")
let K = require("ss63.evil_kin")
let R = require("ss63.risen_kin")
let Spawn = require("ss63.spawn")
let { max, min } = require("math")

const CW = "commonwealth"
let SAFE = { hell = true }   // holders the haunting does not trouble: Hell and every dead domain (horde split 2026-12-11)
foreach (n in K.members("dead"))
    SAFE[n] <- true

function say(msg) {
    error($"ss63.haunt: {msg}\n")
}

function S() {
    return U.saved("haunt", {})
}

function level(prov) {
    return S()?[prov]?.h ?? 0
}

function haunt(prov, steps, x, y) {
    let st = S()
    if (!(prov in st))
        st[prov] <- { h = 0, x, y, t = M.turn(), lastRise = -99 }
    let e = st[prov]
    let before = e.h
    e.h = min(3, e.h + steps)
    e.x = x
    e.y = y
    e.t = M.turn()
    if (e.h > before)
        say($"{prov} is now {D.HAUNT_NAMES[e.h]} (h {e.h})")
    return e
}

U.onBattleEnd("haunt", function(b) {
    let doms = K.alive("dead")
    if (doms.len() == 0)
        return
    local won = false
    local dead = 0
    for (local s = 0; s < b.sideCount; ++s) {
        let side = b.side(s)
        let ss = ::battle.sideStrength(s)
        if (side?.result == 2 && doms.filter(@(f) side.hasFaction(f.id)).len() > 0)
            won = true
        else if (side?.result != 2)
            dead += max(0, (ss?.deployed ?? 0) - (ss?.remaining ?? 0))
    }
    if (!won || dead < D.HAUNT_MIN)
        return
    let t = ::stratMap.tile(b.strategyX, b.strategyY)
    let reg = t == null ? null : ::stratMap.region(t.regionId)
    if (reg == null || reg.isSea || reg.settlement == null)
        return
    let e = haunt(reg.name, dead >= D.HAUNT_BIG ? 2 : 1, b.strategyX, b.strategyY)
    foreach (kin, n in R.sidesOf(b))
        if (n > 0)
            e[kin] <- true
})

// faith pressure for taint.prePass
function sources() {
    let out = []
    foreach (prov, e in S()) {
        if (e.h <= 0)
            continue
        let reg = ::stratMap.findRegion(prov)
        if (reg == null || (reg.faction?.name in SAFE))
            continue
        out.append({ prov, kind = "dead", add = e.h * D.HAUNT_FAITH, cap = D.HAUNT_CAP[e.h], spread = false })
    }
    return out
}

// a band of the dead at the site; returns the army or null
function rise(prov, units, label) {
    let e = S()?[prov]
    let und = e == null ? null : K.holderAt(e.x, e.y, "dead")   // the land decides: the nearest dead domain
    if (e == null || und == null)
        return null
    let kin = R.unitsFor(units, e)
    let army = T.spawnHost(und, e.x, e.y, units - kin.len(), D.HOST_POOL.undead, "Undead Skeleton Warriors", label)
    if (army == null)
        say($"no room for a rising in {prov}")
    else
        Spawn.fill(army, kin, 1)
    return army
}

M.onTurn("haunt", function() {
    let now = M.turn()
    foreach (prov, e in S()) {
        if (e.h <= 0 || now - e.lastRise < D.HAUNT_GAP || T.rnd(100) >= D.HAUNT_RISE[e.h])
            continue
        let reg = ::stratMap.findRegion(prov)
        if (reg == null || (reg.faction?.name in SAFE))
            continue
        let label = $"ss63_haunt_{now}_{prov}"
        let army = rise(prov, D.HAUNT_BAND[e.h], label)
        if (army == null)
            continue
        e.lastRise = now
        require("ss63.evil_marches").addHunter(label, "any")
        say($"the dead rise in {prov}: {army.unitCount} units")
        if (reg.faction?.name == CW || require("ss63.hunters").nearestCw(e.x, e.y).d <= 15)
            M.note("dark", $"The dead rise again on the {D.HAUNT_NAMES[e.h].tolower()} ground of {T.shown(reg.settlement)}: {army.unitCount} companies of them.")
    }
})

// --- lay the dead to rest (an Order mission) -----------------------------------------------------------------------
M.kind("lay_rest", {
    giver = "order", forced = false
    onAccept = function(m) {
        let label = $"ss63_layrest_{M.turn()}_{m.id}"
        let army = rise(m.target.prov, D.HAUNT_BAND[max(1, level(m.target.prov))], label)
        if (army != null) {
            require("ss63.evil_marches").addHunter(label, "any")
            m.data.band <- label
            m.data.bx <- army.tileX
            m.data.by <- army.tileY
        }
    }
    check = function(m) {
        let prov = m.target.prov
        let now = M.turn()
        if (m.data?.heldTurn != now) {
            m.data.heldTurn <- now
            m.data.held <- M.armyIn(prov) ? (m.data?.held ?? 0) + 1 : 0
        }
        local bandDone = true
        if ((m.data?.band ?? "") != "" && !(m.data?.bandBeaten ?? false)) {
            let ch = M.characterOf(m.data.band)
            // beaten in battle is enough (2026-11-22): no chasing a general who got away; the remnant scatters
            if (ch != null && M.beaten(m.data.band, m.since))
                T.scatter(ch, m.data.band)
            else if (ch != null) {
                bandDone = false
                if (ch.army?.tileX != null) {
                    m.data.bx = ch.army.tileX
                    m.data.by = ch.army.tileY
                }
            }
            else
                bandDone = M.wonNear(m.data.bx, m.data.by, m.since, 3, m.data.band) != null || (m.data?.bandBeaten ?? false)
            if (bandDone)
                m.data.bandBeaten <- true
        }
        if (bandDone && (m.data?.held ?? 0) >= m.data.need)
            return "done"
        return now >= m.due ? "failed" : null
    }
    reward = function(m) {
        let e = S()?[m.target.prov]
        if (e != null) {
            e.h = 0
            foreach (kin, _k in R.KIN)
                e[kin] <- false
        }
        let reg = ::stratMap.findRegion(m.target.prov)
        if (reg?.settlement?.owner?.name == CW)
            T.cleanse(reg.settlement, "dead", D.LAY_KEEP)
        let H = require("ss63.hunters")
        m.data.paid <- H.payout(1500)
        H.favour(1, "lay_rest")
        let txt = H.rewardWinner(M.wonNear(m.data?.bx ?? -99, m.data?.by ?? -99, m.since, 3, m.data?.band), "undead")
        if (txt != "")
            M.note("order", txt + ".")
    }
    penalty = @(m) require("ss63.hunters").favour(-1, "lay_rest")
    text = function(m) {
        let reg = ::stratMap.findRegion(m.target.prov)
        let town = T.shown(reg?.settlement)
        let h = max(1, level(m.target.prov))
        let held = m.data?.held ?? 0
        let band = (m.data?.band ?? "") == "" ? "" : (m.data?.bandBeaten ?? false) ? " The rising is beaten." : " The rising walks the province."
        return {
            title = $"Lay the dead of {town} to rest"
            body = $"The ground of {town} is {D.HAUNT_NAMES[h].tolower()}. Stand a general's army in the province for {m.data.need} years running ({held} so far) and beat the rising that comes when the rites begin.{band}"
            reward = "the haunting ends, the dead's faith there drops to a quarter, the Order's favour, honours for the victor, companies from a knightly order of your choice"
            penalty = "the Order's favour"
        }
    }
})

require("ss63.hunters").addOffer("lay_rest", 0, function() {
    foreach (prov, e in S()) {
        if (e.h <= 0 || M.openFor("lay_rest", prov))
            continue
        let reg = ::stratMap.findRegion(prov)
        if (reg?.faction?.name != CW)
            continue
        M.offer("lay_rest", { key = prov, span = D.LAY_TURNS, target = { prov, x = e.x, y = e.y }, data = { need = D.HAUNT_HOLD[e.h], held = 0 } })
        return true
    }
    return false
})

return { level, haunt, sources, rise, all = @() S() }
