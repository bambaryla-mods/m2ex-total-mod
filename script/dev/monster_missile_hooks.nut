// TEMP (2026-12-01): does monsterEffect count for MISSILE hits? Copy to script/ss63/dev_hooks.nut; DELETE after.
// Drives "Monster test: Missile" (_session_tools/monster_battles.py): Thorn Crossbowmen / Imperial Handgunners (player)
// each shoot one Bestigor Herd (AI, left to defend). EFFECT overrides monster_bane's value on the two shooter types.
// Per pair, from the first Bestigor lost: Bestigors lost and the shooter's battleStats().killed every 10 s; the pair
// ends after WINDOW s or once the shooter loses a man (melee reached it). Markers "MONMISS". Claude edits EFFECT.

const EFFECT = 0
const WINDOW = 90.0
let SHOOTERS = ["Thorn Crossbowmen", "Imperial Handgunners"]

function say(msg) {
    error($"MONMISS {msg}\n")
}

let P = { set = false, pairs = null, lastOrder = -10.0, allDone = false }

function men(u) {
    return u.isDead ? 0 : (u.soldiersInBattle ?? 0)
}

function kills(u) {
    return u.battleStats()?.killed ?? 0
}

function armyUnits(b, wantPlayer) {
    let mine = {}
    for (local i = 0; i < (b.playerArmyCount ?? 0); ++i) {
        let a = b.playerArmy(i)
        if (a != null)
            mine[a.index] <- true
    }
    let out = []
    for (local i = 0; i < (b.sideCount ?? 0); ++i)
        for (local j = 0; j < (b.side(i)?.armyCount ?? 0); ++j) {
            let a = b.side(i).armySlot(j)?.army
            if (a == null || ((a.index in mine) != wantPlayer))
                continue
            for (local k = 0; k < (a.unitCount ?? 0); ++k)
                if (a.unit(k) != null)
                    out.append(a.unit(k))
        }
    return out
}

function report(p, k, t, tag) {
    say($"pair={k} {tag} effect={EFFECT} type={p.s.type?.name} dt={(t - p.t0).tointeger()} bestLost={p.m0 - men(p.m)} shooterKills={kills(p.s) - p.sk0} shooterLost={p.s0 - men(p.s)} ammo={p.s.ammo ?? -1}")
}

::events.on("battleTick", function(...) {
    let b = ::battle.current()
    if (b == null)
        return
    if (!P.set) {
        P.set = true
        foreach (n in SHOOTERS) {
            let t = ::units.get(n)
            if (t == null) {
                say($"{n}: unit type not found")
                continue
            }
            t.monsterEffect = EFFECT
            say($"{n} monsterEffect={t.monsterEffect} proj={t.projectileName(0)} atk={t.attack(0)}")
        }
    }
    if (b.phase == 3 || b.phase == 4) {
        b.phase = b.phase + 1
        return
    }
    if (b.phase != 5 || P.allDone)
        return
    let t = (b.secondsPassed ?? 0.0).tofloat()
    if (P.pairs == null) {
        let s = armyUnits(b, true), m = armyUnits(b, false)
        P.pairs = []
        for (local k = 0; k < s.len() && k < m.len(); ++k)
            P.pairs.append({ s = s[k], m = m[k], sStart = men(s[k]), mStart = men(m[k]), t0 = null, s0 = 0, m0 = 0, sk0 = 0,
                nextRep = 0.0, done = false })
        say($"battle start pairs={P.pairs.len()}")
    }
    let order = t - P.lastOrder >= 4.0
    if (order)
        P.lastOrder = t
    local open = 0
    foreach (k, p in P.pairs) {
        if (p.done)
            continue
        ++open
        if (order && men(p.s) > 0 && men(p.m) > 0)
            p.s.attackUnit(p.m, false)
        if (p.t0 == null) {
            if (men(p.m) < p.mStart) {
                p.t0 = t
                p.m0 = p.mStart
                p.s0 = men(p.s)
                p.sk0 = 0
                say($"pair={k} first hit t={t.tointeger()}")
            }
            else if (t > 150.0) {
                p.done = true
                say($"pair={k} NO HITS")
            }
            continue
        }
        if (t >= p.nextRep) {
            p.nextRep = t + 10.0
            report(p, k, t, "tick")
        }
        if (t - p.t0 >= WINDOW || men(p.s) < p.s0 || men(p.m) == 0) {
            p.done = true
            report(p, k, t, "END")
        }
    }
    if (open == 0) {
        P.allDone = true
        say("DONE")
    }
})
