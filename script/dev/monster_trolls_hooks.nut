// TEMP (2026-12-01): monster-category crash test + monster_bane value check. Copy to script/ss63/dev_hooks.nut;
// DELETE after. At the menu: prints the bonus of a few review cases. In "Monster test: Trolls" (monster_battles.py):
// skips deployment, sends each player unit at the enemy unit with the same index every 5 s, logs both sides' men and
// each enemy unit's monster/general flags every 10 s, "MONTROLL DONE" at END_AT. Markers "MONTROLL".

const EFFECT = 0   // unused; kept so the shared runner's sed has a line to rewrite
const END_AT = 120.0
let CHECK = ["Halberdiers", "aum Rhun Halberd", "British Halberdmen", "Roman Halberdmen", "Halberdmen",
    "Polish Light Halberds", "Aragonese Light Swords", "Lebennin Guardsmen", "Avari Spearmen", "me_troll_men_hunters",
    "Gondor Spearmen", "Gondor Pikemen", "ord_hunters_halb", "ord_hunters_bow", "Thorn Crossbowmen", "Imperial Handgunners"]

function say(msg) {
    error($"MONTROLL {msg}\n")
}

::events.on("gameInit", function(...) {
    let MB = require("ss63.monster_bane")
    say($"applied={MB.isApplied()}")
    foreach (n in CHECK) {
        let t = ::units.get(n)
        say($"value {n} = {t?.monsterEffect} ({t?.displayName} | {t?.primaryAnim} | sec {t?.secondaryAnim})")
    }
})

let P = { pairs = false, lastOrder = -10.0, nextLog = 0.0, done = false }

function men(u) {
    return u.isDead ? 0 : (u.soldiersInBattle ?? 0)
}

function sides(b) {
    let mine = {}
    for (local i = 0; i < (b.playerArmyCount ?? 0); ++i) {
        let a = b.playerArmy(i)
        if (a != null)
            mine[a.index] <- true
    }
    let out = { s = [], m = [] }
    for (local i = 0; i < (b.sideCount ?? 0); ++i)
        for (local j = 0; j < (b.side(i)?.armyCount ?? 0); ++j) {
            let a = b.side(i).armySlot(j)?.army
            if (a == null)
                continue
            for (local k = 0; k < (a.unitCount ?? 0); ++k)
                if (a.unit(k) != null)
                    out[(a.index in mine) ? "s" : "m"].append(a.unit(k))
        }
    return out
}

::events.on("battleTick", function(...) {
    let b = ::battle.current()
    if (b == null || P.done)
        return
    if (b.phase == 3 || b.phase == 4) {
        b.phase = b.phase + 1
        return
    }
    if (b.phase != 5)
        return
    let t = (b.secondsPassed ?? 0.0).tofloat()
    let u = sides(b)
    if (!P.pairs) {
        P.pairs = true
        foreach (e in u.m)
            say($"enemy {e.type?.name} men={men(e)} monster={e.isMonster()} general={e.isGeneralUnit} cat={e.type?.category}")
    }
    if (t - P.lastOrder >= 5.0) {
        P.lastOrder = t
        foreach (k, s in u.s)
            if (men(s) > 0 && !s.isEngaged && u.m.len() > 0) {
                local target = u.m[k % u.m.len()]
                if (men(target) == 0)
                    foreach (e in u.m)
                        if (men(e) > 0)
                            target = e
                if (men(target) > 0)
                    s.attackUnit(target, true)
            }
    }
    if (t >= P.nextLog) {
        P.nextLog = t + 10.0
        local line = ""
        foreach (e in u.s)
            line += $"{e.type?.name}={men(e)} "
        line += "|| "
        foreach (e in u.m)
            line += $"{e.type?.name}={men(e)} "
        say($"tick t={t.tointeger()} {line}")
    }
    if (t >= END_AT) {
        P.done = true
        say("DONE")
    }
})
