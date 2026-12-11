// TEMP (2026-12-01) monster-category duel test. Copy to script/ss63/dev_hooks.nut; DELETE the copy after.
// Drives "Monster test: Duel" (_session_tools/monster_battles.py): 3 isolated pairs, Uruk spearguard (player) vs
// Minotaurs (AI). Sets monsterEffect = EFFECT on every spear/pike/halberd infantry type, orders each pair at each other,
// and measures each pair over the first WINDOW seconds after contact: men lost per side and battleStats().killed.
// Markers "MONDUEL" in system.log.txt. Claude edits EFFECT before each launch.

const EFFECT = 0
const WINDOW = 60.0

function say(msg) {
    error($"MONDUEL {msg}\n")
}

let P = { set = false, pairs = null, lastOrder = -10.0, allDone = false, lastT = 0.0 }

function isPole(t) {
    let a = (t?.primaryAnim ?? "").tolower()
    return a.indexof("spear") != null || a.indexof("pike") != null || a.indexof("halberd") != null
}

function setEffect(v) {
    local n = 0
    for (local i = 0; i < ::units.count(); ++i) {
        let t = ::units.at(i)
        if (t != null && t.category == ::Enum.UnitCategory.infantry && isPole(t)) {
            t.monsterEffect = v
            ++n
        }
    }
    let sg = ::units.get("me_uruk_hai_spearguard")
    say($"monsterEffect={v} on {n} polearm types; spearguard reads {sg?.monsterEffect} anim={sg?.primaryAnim}")
}

function playerArmies(b) {
    let out = {}
    for (local i = 0; i < (b.playerArmyCount ?? 0); ++i) {
        let a = b.playerArmy(i)
        if (a != null)
            out[a.index] <- true
    }
    return out
}

function armyUnits(b, wantPlayer) {
    let mine = playerArmies(b)
    let out = []
    for (local i = 0; i < (b.sideCount ?? 0); ++i) {
        let side = b.side(i)
        for (local j = 0; j < (side?.armyCount ?? 0); ++j) {
            let a = side.armySlot(j)?.army
            if (a == null || ((a.index in mine) != wantPlayer))
                continue
            for (local k = 0; k < (a.unitCount ?? 0); ++k) {
                let u = a.unit(k)
                if (u != null)
                    out.append(u)
            }
        }
    }
    return out
}

function men(u) {
    return u.isDead ? 0 : (u.soldiersInBattle ?? 0)
}

function kills(u) {
    return u.battleStats()?.killed ?? 0
}

function sameUnit(a, b) {
    return a != null && b != null && a.index == b.index && a.generation == b.generation
}

function report(p, k, t, tag) {
    let s = p.s, m = p.m
    local cross = ""
    for (local i = 0; i < (s.engagedCount ?? 0); ++i)
        if (!sameUnit(s.engaged(i), m))
            cross = " CROSS"
    say($"pair={k} {tag} effect={EFFECT} dt={(t - p.t0).tointeger()} spearLost={p.s0 - men(s)} minoLost={p.m0 - men(m)} spearKills={kills(s) - p.sk0} minoKills={kills(m) - p.mk0} spearMen={men(s)} minoMen={men(m)}{cross}")
}

::events.on("battleTick", function(...) {
    let b = ::battle.current()
    if (b == null)
        return
    let t = (b.secondsPassed ?? 0.0).tofloat()
    if (t + 1.0 < P.lastT) {   // a new battle in the same launch
        P.pairs = null
        P.allDone = false
        P.lastOrder = -10.0
    }
    P.lastT = t
    if (!P.set) {
        P.set = true
        setEffect(EFFECT)
    }
    if (b.phase == 3 || b.phase == 4) {
        b.phase = b.phase + 1
        return
    }
    if (b.phase != 5 || P.allDone)
        return
    if (P.pairs == null) {
        let mine = playerArmies(b)
        for (local i = 0; i < (b.sideCount ?? 0); ++i) {
            let side = b.side(i)
            for (local j = 0; j < (side?.armyCount ?? 0); ++j) {
                let a = side.armySlot(j)?.army
                if (a == null)
                    continue
                for (local k = 0; k < (a.unitCount ?? 0); ++k) {
                    let u = a.unit(k)
                    say($"dump side={i} slot={j} army={a.index} player={a.index in mine} fac={a.faction?.name} unit={k} id={u?.index}:{u?.generation} type={u?.type?.name} men={u == null ? -1 : men(u)} gen={u?.isGeneralUnit}")
                }
            }
        }
        let s = armyUnits(b, true), m = armyUnits(b, false)
        P.pairs = []
        for (local k = 0; k < s.len() && k < m.len(); ++k)
            P.pairs.append({ s = s[k], m = m[k], sStart = men(s[k]), mStart = men(m[k]), nextRep = 0.0, t0 = null, s0 = 0, m0 = 0, sk0 = 0, mk0 = 0, half = false, done = false })
        say($"battle start pairs={P.pairs.len()} spear={s.len()} mino={m.len()} men s={s.map(men)} m={m.map(men)}")
    }
    let order = t - P.lastOrder >= 3.0
    if (order)
        P.lastOrder = t
    local open = 0
    foreach (k, p in P.pairs) {
        if (p.done)
            continue
        ++open
        if (p.t0 == null) {
            if (men(p.s) < p.sStart || men(p.m) < p.mStart) {   // first man lost = contact (isEngaged reads true at t=0)
                p.t0 = t
                p.s0 = men(p.s)
                p.m0 = men(p.m)
                p.sk0 = kills(p.s)
                p.mk0 = kills(p.m)
                say($"pair={k} contact t={t.tointeger()} spearMen={p.s0} minoMen={p.m0}")
            }
            else if (t > 240.0) {
                p.done = true
                say($"pair={k} NO CONTACT")
                continue
            }
        }
        if (order && !p.s.isEngaged) {
            p.s.attackUnit(p.m, true)
            p.m.attackUnit(p.s, true)
        }
        if (p.t0 != null && t >= p.nextRep) {
            p.nextRep = t + 10.0
            report(p, k, t, "tick")
        }
        if (p.t0 != null && (t - p.t0 >= WINDOW || men(p.s) == 0 || men(p.m) == 0)) {
            p.done = true
            report(p, k, t, "END")
        }
    }
    if (open == 0) {
        P.allDone = true
        say("DONE")
    }
})
