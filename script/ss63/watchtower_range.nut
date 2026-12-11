// Watchtower sight range. Vanilla is 10 tiles; the map was doubled (2026-11-13), so 20 sees the same ground a vanilla
// tower did on the original map. Research adds to it (2026-11-22): every step of a proposal with `tower = n`
// (rom_beacons, bri_lookouts) adds n tiles, up to MAX. CORE module: event handlers only.
//
// Uses M2EX's game.setWatchtowerRange(tiles) (0..64). It is ONE global range - the AI's towers get it too (user: fine).
// It is NOT saved and recomputes every tower's fog on the spot, so it is re-applied on every map open
// (util.onMapOpen also covers a console script_reload) and by research.complete() when a tower step lands.

let U = require("ss63.util")

const RANGE = 20
const MAX = 32

local last = null

function range() {
    local r = RANGE
    // required here, not at the top: research is loaded later in CORE_MODULES
    let R = require("ss63.research")
    foreach (p in require("ss63.research_data").proposals)
        if (p?.tower != null)
            r += p.tower * R.steps(p.id)
    return r > MAX ? MAX : r
}

function apply() {
    let r = range()
    try {
        if (::game.setWatchtowerRange(r) != true)
            error($"ss63.watchtower_range: setWatchtowerRange({r}) refused\n")
        last = r
    }
    catch (e) {
        error($"ss63.watchtower_range: {e}\n")
    }
    return r
}

U.onMapOpen("watchtower_range", apply)

return { apply, lastApplied = @() last }
