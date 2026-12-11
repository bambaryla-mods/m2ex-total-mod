// The Hell Host marches at half speed (power pass 2026-11-22, user: "hell armies capped at 50% normal movement,
// regardless if general or captain - that will balance out their conquests"). CORE module: event handlers only.
// Spec: docs/features/2026-11-21-cw-power-pass.md.
//
// At the start of every Hell turn (the engine has refilled movement by then) every unit of every Hell land stack gets
// half its campaign movement points (Unit.movePoints), and the leader's own pool is halved too (Character.movementPoints
// writes the character's pool and mirrors it onto the bodyguard). A stack moves as far as its slowest member allows,
// so halving every member halves the stack for the whole turn, also after its first step. Stacks that appear mid-turn
// (spawned_on_event) are caught at the next Hell turn start.

let U = require("ss63.util")

const FACTION = "hell"
const FACTOR = 0.5

function say(msg) {
    println($"ss63.hell_march: {msg}")
}

function halve(f) {
    local stacks = 0
    for (local i = 0; i < f.armyCount; ++i) {
        let a = f.army(i)
        if (a == null || a.isNavy)
            continue
        local touched = false
        // review 2026-11-22: read every character pool FIRST (movementPoints reads the minimum over the character and
        // what travels with it), halve every unit, then SET the characters to half of what was read. Setting (not
        // multiplying) mirrors the same value onto a bodyguard, so nothing is halved twice - captains included.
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
            if (u == null)
                continue
            let mp = u.movePoints ?? 0
            if (mp > 0) {
                u.movePoints = mp * FACTOR
                touched = true
            }
        }
        foreach (cp in chars) {
            if (cp[1] > 0) {
                U.setMovement(cp[0], cp[1] * FACTOR)
                touched = true
            }
        }
        if (touched)
            stacks++
    }
    return stacks
}

::events.on("FactionTurnStart", function(e) {
    let f = e?.faction
    if (f == null || f.name != FACTION)
        return
    try {
        say($"halved {halve(f)} stacks")
    }
    catch (err) {
        error($"ss63.hell_march: failed: {err}\n")
    }
})

return { halve }
