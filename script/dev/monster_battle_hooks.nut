// TEMP (2026-12-01) monster-category A/B test. Copy to script/ss63/dev_hooks.nut; DELETE the copy after.
// PASSIVE: the user fights "Monster test: Spears" (_session_tools/monster_battles.py) themselves. Battle 1 after a
// launch runs with monsterEffect EFFECTS[0] (+30) on every spear/pike/halberd type, battle 2 with EFFECTS[1] (0), and so on.
// Logs both sides' men every 5 s, summary at END_AT. Markers "MONBATTLE" in system.log.txt.

const EFFECTS = [30, 0, 30, 0]
const END_AT = 600.0

function say(msg) {
    error($"MONBATTLE {msg}\n")
}

let P = { run = -1, lastT = 0.0, ordered = false, nextOrder = 0.0, nextLog = 0.0, done = false, start = null }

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
    say($"monsterEffect={v} on {n} polearm types (Gondor Spearmen reads {::units.get("Gondor Spearmen")?.monsterEffect})")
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

function eachUnit(b, fn) {
    let mine = playerArmies(b)
    for (local i = 0; i < (b.sideCount ?? 0); ++i) {
        let side = b.side(i)
        for (local j = 0; j < (side?.armyCount ?? 0); ++j) {
            let a = side.armySlot(j)?.army
            if (a == null)
                continue
            for (local k = 0; k < (a.unitCount ?? 0); ++k) {
                let u = a.unit(k)
                if (u != null)
                    fn(u, a.index in mine)
            }
        }
    }
}

function tally(b) {
    let s = {}
    eachUnit(b, function(u, _mine) {
        let n = u.type?.name ?? "?"
        if (!(n in s))
            s[n] <- 0
        s[n] += (u.isDead ? 0 : (u.soldiersInBattle ?? 0))
    })
    return s
}

function fmt(s) {
    local out = ""
    foreach (n, v in s)
        out += $"{n}={v} "
    return out
}

::events.on("battleTick", function(...) {
    let b = ::battle.current()
    if (b == null)
        return
    let t = (b.secondsPassed ?? 0.0).tofloat()
    let rewound = t + 1.0 < P.lastT
    P.lastT = t
    if (P.run < 0 || rewound) {
        P.run++
        P.ordered = false
        P.nextOrder = 0.0
        P.nextLog = 0.0
        P.done = false
        P.start = null
        setEffect(EFFECTS[P.run % EFFECTS.len()])
        say($"battle run={P.run} phase={b.phase}")
    }
    if (b.phase != 5 || P.done)
        return
    if (P.start == null) {
        P.start = tally(b)
        say($"start {fmt(P.start)}")
    }
    if (t >= P.nextLog) {
        P.nextLog = t + 5.0
        say($"t={t.tointeger()} {fmt(tally(b))}")
    }
    if (t >= END_AT) {
        P.done = true
        say($"END run={P.run} effect={EFFECTS[P.run % EFFECTS.len()]} {fmt(tally(b))}")
    }
})
