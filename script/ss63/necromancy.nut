// Necromancy (2026-11-14): every undead army on the winning side of a battle raises its fallen. Each of its units
// gets back 20% of its full strength (Unit.soldiersMax), never above full. Runs once per battle when it ends, for AI
// and player battles alike (autoresolve included). PostBattle fires twice for some battles (test 2026-11-15), which
// refilled those hosts twice; util.onBattleEnd hands each battle out once.
// Not a UI module: registers one event handler, no top-level game access.

let U = require("ss63.util")
let K = require("ss63.evil_kin")
let { max, min } = require("math")

const REFRESH = 0.20

function necromancy(b) {
    local units = 0
    local men = 0
    for (local s = 0; s < b.sideCount; ++s) {
        let side = b.side(s)
        if (side == null || side.result != 2) // 2 = win
            continue
        for (local a = 0; a < side.armyCount; ++a) {
            let army = side.armySlot(a)?.army
            if (army == null || !K.isDead(army.faction))   // every dead domain (horde split 2026-12-11)
                continue
            for (local u = 0; u < army.unitCount; ++u) {
                let unit = army.unit(u)
                let full = unit?.soldiersMax ?? 0
                let now = unit?.soldiers ?? 0
                if (full <= 0 || now <= 0 || now >= full)
                    continue
                let add = min(full - now, max(1, (full * REFRESH + 0.5).tointeger()))
                unit.soldiers = now + add
                units++
                men += add
            }
        }
    }
    if (units > 0)
        println($"ss63 necromancy: {men} dead rise again in {units} undead units")
}

U.onBattleEnd("necromancy", necromancy)

return { necromancy }
