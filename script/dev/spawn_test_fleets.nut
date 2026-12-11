// DEV: spawn one-ship test fleets near the player's capital to look at the ETW ship flags.
// Run in game from the console:   script_run mods/SS6.3/script/dev/spawn_test_fleets.nut
// Do not keep a save made after running it - the fleets are test props.

let { abs, max } = require("math")

const SHIP = "holk Spawn"          // owned by every faction
let FACTIONS = [null, "gondor", "harad"] // null = the player
let CENTER = [210, 248] // where to look for sea; null = around the player's capital

function say(msg) {
    println($"ss63.dev: {msg}")
    error($"ss63.dev: {msg}\n") // also visible at SS6.3's error-only log level
}

function factionByName(name) {
    for (local i = 0; i < ::game.factionCount(); ++i) {
        let f = ::game.faction(i)
        if (f != null && f.name == name)
            return f
    }
    return null
}

function isFreeSea(x, y) {
    if (x < 0 || y < 0 || x >= ::stratMap.width() || y >= ::stratMap.height())
        return false
    let t = ::stratMap.tile(x, y)
    // not game.isTileFree: it answers false for every sea tile. spawnArmy refuses an occupied tile itself.
    return t != null && !t.isLand
}

// Free sea tiles in rings around (cx, cy), nearest first, spaced 2 apart so the fleets do not touch.
function seaTiles(cx, cy, want) {
    let out = []
    for (local r = 0; r <= 80 && out.len() < want; ++r)
        for (local dx = -r; dx <= r && out.len() < want; ++dx)
            for (local dy = -r; dy <= r && out.len() < want; ++dy) {
                if (max(abs(dx), abs(dy)) != r)
                    continue
                let x = cx + dx, y = cy + dy
                if (!isFreeSea(x, y))
                    continue
                local near = false
                foreach (p in out)
                    if (abs(p[0] - x) < 3 && abs(p[1] - y) < 3)
                        near = true
                if (!near)
                    out.append([x, y])
            }
    return out
}

let me = ::game.localFaction()
let capital = me?.capital
if (me == null || capital == null) {
    say("no player faction or capital - is a campaign running?")
    return
}
let unitIndex = ::units.indexOf(SHIP)
if (unitIndex < 0) {
    say($"no unit type '{SHIP}'")
    return
}

// diagnostics: what the 41x41 box around the capital looks like to the script
{
    local land = 0, sea = 0, seaFree = 0, nulls = 0
    let grounds = {}
    for (local dx = -20; dx <= 20; ++dx)
        for (local dy = -20; dy <= 20; ++dy) {
            let x = capital.tileX + dx, y = capital.tileY + dy
            if (x < 0 || y < 0 || x >= ::stratMap.width() || y >= ::stratMap.height())
                continue
            let t = ::stratMap.tile(x, y)
            if (t == null) { nulls++; continue }
            grounds[t.groundType] <- (grounds?[t.groundType] ?? 0) + 1
            if (t.isLand) land++
            else { sea++; if (::game.isTileFree(x, y)) seaFree++ }
        }
    local g = ""
    foreach (k, v in grounds)
        g = $"{g} {k}:{v}"
    say($"map {::stratMap.width()}x{::stratMap.height()}; box around capital: land {land}, sea {sea} (free {seaFree}), null {nulls}; ground types{g}")
}

let cx = CENTER != null ? CENTER[0] : capital.tileX
let cy = CENTER != null ? CENTER[1] : capital.tileY
let spots = seaTiles(cx, cy, FACTIONS.len())
say($"searching from {cx},{cy}")
{
    let t = ::stratMap.tile(cx, cy)
    say(t == null ? "centre tile: null" : $"centre tile: isLand {t.isLand}, ground {t.groundType}, free {::game.isTileFree(cx, cy)}")
}
say($"capital {capital.name} at {capital.tileX},{capital.tileY}; {spots.len()} sea spots found")

local first = null
foreach (i, name in FACTIONS) {
    if (i >= spots.len())
        break
    let f = name == null ? me : factionByName(name)
    if (f == null) {
        say($"no faction {name}")
        continue
    }
    let x = spots[i][0]
    let y = spots[i][1]
    local army = null
    foreach (sub in [-1, 31]) { // subFaction "none": the engine's value is not documented, so try both
        try {
            army = f.spawnArmy("Test", "Fleet", ::Enum.CharacterType.admiral, "", "", x, y, 30, false, sub, unitIndex, 0, 0, 0, -1)
        }
        catch (e) {
            say($"spawnArmy({f.name}, sub {sub}) threw: {e}")
        }
        if (army != null)
            break
    }
    say(army != null ? $"{f.name} fleet at {x},{y}" : $"{f.name}: spawn failed at {x},{y}")
    if (army != null && first == null)
        first = [x, y]
}

if (first != null) {
    ::game.camera.jumpTo(first[0], first[1])
    ::game.camera.setZoom(0.1)
}
