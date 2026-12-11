// DEV PROBE (2026-12-04): after a randomized start the new home's provinces do not count as Commonwealth territory
// (watchtowers refused "in enemy territory"). Read-only: logs every ownership record the engine keeps for the new
// home and the old one, and what the Commonwealth's stacks would get from the watchtower check.
// Run in game from the console:   script_run mods/SS6.3/script/dev/territory_probe.nut
// Output: system.log.txt, lines starting "ss63.terr:".

function say(msg) {
    println($"ss63.terr: {msg}")
    error($"ss63.terr: {msg}\n")
}

function fname(id) {
    if (id == null || id < 0)
        return $"{id}"
    return ::game.faction(id)?.name ?? $"#{id}"
}

function why(a) {
    local r = null
    try { r = a.fieldConstructionTest(1) } catch (e) { return $"threw {e}" }
    foreach (k, v in ::Enum.FieldConstruction)
        if (v == r)
            return k
    return $"{r}"
}

let st = ::persistent?.ss63?.startMove ?? ::persistent?.startMove
say($"startMove state: region={st?.region} capital={st?.capital} done={st?.done}")

let c = ::game.campaign()
let PROVS = ["Kermanshah_Province", "Tabriz_Province", "Ardabil_Province", "Thorn_Province", "Gdansk_Province"]
foreach (p in PROVS) {
    let r = ::stratMap.findRegion(p)
    if (r == null) {
        say($"{p}: not found")
        continue
    }
    let s = r.settlement
    // tile influence over the region: count tiles per Tile.factionId inside a box around the town
    let counts = {}
    local n = 0
    if (s != null) {
        for (local x = s.tileX - 40; x <= s.tileX + 40; ++x)
            for (local y = s.tileY - 40; y <= s.tileY + 40; ++y) {
                let t = ::stratMap.tile(x, y)
                if (t == null || t.regionId != r.index)
                    continue
                ++n
                let k = fname(t.factionId)
                counts[k] <- (counts?[k] ?? 0) + 1
            }
    }
    let parts = []
    foreach (k, v in counts)
        parts.append($"{k}={v}")
    say($"{p}: region.faction={r.faction?.name} regionOwner={::game.regionOwner(r.index)?.name} main={s?.name} owner={s?.owner?.name} count={r.settlementCount} tiles={n} influence[{", ".join(parts)}]")
}

let cw = ::game.localFaction()
for (local i = 0; i < (cw?.armyCount ?? 0); ++i) {
    let a = cw.army(i)
    if (a == null)
        continue
    let t = ::stratMap.tile(a.tileX, a.tileY)
    let reg = t == null ? null : ::stratMap.region(t.regionId)
    say($"army {i} at {a.tileX},{a.tileY} leader={a.leader?.record?.shortName} region={reg?.name} tile.factionId={fname(t?.factionId)} inEnemyTerritory={a.leader?.inEnemyTerritory} watchtower={why(a)}")
}
say("done")
