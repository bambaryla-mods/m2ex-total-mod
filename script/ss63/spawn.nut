// Raising a general and his stack on the campaign map (battlefield_dead, evil_marches, fort_recruit; 2026-11-15).
// No game access at the top level.
//
//   spawnAt(f, x, y, o)          Faction.spawnArmy on that tile, or null. o = { name, lastName, label, age, unitIndex,
//                                exp, weapon, armour, soldiers, family, type }; missing: "", "", "", 40, -, 0, 0, 0, -1,
//                                false, CharacterType.general (a captain: off the tree, whatever isFamilyMember says later)
//   spawnNear(f, x, y, unit, o)  a general whose first unit is `unit` (type name) on the nearest land tile that takes
//                                him: findValidTileNear first, then rings around (x, y) out to o.radius (default 3);
//                                o.tileOk(x, y), when given, must accept the tile (invasions.nut: never player land)
//   (before turn 85 both put an ordinary unit in a monster's place: monster_gate.nut)
//   fill(army, units, exp)       adds units (type names) while the stack has room; returns how many were made
//
// spawnArmy's subFaction is undocumented: "none" is -1 or 31, so both are tried. It throws on an occupied or bad tile.
// NEVER spawn for the rebel faction: it has no family tree and the engine crashes (see evil_marches.placeAmbushes).

let { abs, max } = require("math")
let GATE = require("ss63.monster_gate")

const MAX_STACK = 20

function spawnAt(f, x, y, o) {
    foreach (sub in [-1, 31]) {
        try {
            let army = f.spawnArmy(o?.name ?? "", o?.lastName ?? "", o?.type ?? ::Enum.CharacterType.general, o?.label ?? "", "",
                x, y, o?.age ?? 40, o?.family ?? false, sub, o.unitIndex, o?.exp ?? 0, o?.weapon ?? 0, o?.armour ?? 0, o?.soldiers ?? -1)
            if (army != null)
                return army
        }
        catch (_e) {
            // occupied or invalid tile, or a refused sub-faction: try the next
        }
    }
    return null
}

function spawnNear(f, x, y, unit, o) {
    let unitIndex = ::units.indexOf(GATE.swap(unit))
    if (unitIndex < 0) {
        error($"ss63 spawn: no unit type '{unit}'\n")
        return null
    }
    let spots = []
    try {
        let t = ::stratMap.findValidTileNear(x, y, ::Enum.CharacterType.general)
        if (t != null)
            spots.append([t.x, t.y])
    }
    catch (_e) {
    }
    let radius = o?.radius ?? 3
    for (local r = 0; r <= radius; ++r)
        for (local dx = -r; dx <= r; ++dx)
            for (local dy = -r; dy <= r; ++dy)
                if (max(abs(dx), abs(dy)) == r)
                    spots.append([x + dx, y + dy])
    let args = clone o
    args.unitIndex <- unitIndex
    foreach (p in spots) {
        if (!::stratMap.isInBounds(p[0], p[1]))
            continue
        if (!(::stratMap.tile(p[0], p[1])?.isLand ?? false))
            continue
        if (o?.tileOk != null && !o.tileOk(p[0], p[1]))
            continue
        let army = spawnAt(f, p[0], p[1], args)
        if (army != null)
            return army
    }
    return null
}

function fill(army, units, exp) {
    local made = 0
    foreach (u in units) {
        if (army.unitCount >= MAX_STACK)
            break
        if (army.createUnit(GATE.swap(u), exp, 0, 0, -1) != null)
            made++
    }
    return made
}

return { spawnAt, spawnNear, fill }
