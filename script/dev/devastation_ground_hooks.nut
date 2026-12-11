// PARKED experiment (2026-11-30): does Tile.setGroundType (away and back) clear an orphaned scorched tile (Kurgan)?
// Runs on a COPY of a save (claude_devastation.sav); never saves. Copy to script/ss63/dev_hooks.nut, delete after.
function say(msg) {
    error($"DEVGROUND: {msg}\n")
}

function st(t) {
    let r = ::stratMap.region(t.regionId)
    return $"ground {t.groundType} ({t.groundTypeName}) scorched {t.isScorched} | region fertile {r.fertileTileCount} count {r.devastatedTileCount}"
}

local tick = 0
local done = false

::events.on("campaignTick", function(...) {
    if (done || ++tick < 120)
        return
    done = true
    try {
        let forest = ::stratMap.tile(1449, 829)       // Dense forest in Kurgan
        say($"forest tile: {st(forest)}")
        let picked = []
        for (local x = 1440; x <= 1487 && picked.len() < 3; ++x) {
            let t = ::stratMap.tile(x, 829)
            if (t != null && t.isScorched && ::stratMap.region(t.regionId)?.name == "Kurgan_Province")
                picked.append(t)
        }
        foreach (i, t in picked) {
            let g = t.groundType
            say($"tile {t.x},{t.y} before: {st(t)}")
            if (i == 0) {
                say($"  same type -> {t.setGroundType(g)}: {st(t)}")
            }
            else if (i == 1) {
                say($"  to forest -> {t.setGroundType(forest.groundType)}: {st(t)}")
                say($"  back      -> {t.setGroundType(g)}: {st(t)}")
            }
            else {
                let other = g == 0 ? 1 : 0
                say($"  to type {other} -> {t.setGroundType(other)}: {st(t)}")
                say($"  back      -> {t.setGroundType(g)}: {st(t)}")
            }
        }
        say("done")
    }
    catch (e) {
        say($"failed: {e}")
    }
})
