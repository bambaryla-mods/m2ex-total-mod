// PARKED probe (2026-11-30): scorched tiles (Tile.isScorched) in the Ondonti lands vs the region's devastated list.
// To run: copy to script/ss63/dev_hooks.nut, launch with autoload_devastation.lua, read DEVSCORCH lines, delete the copy.
function say(msg) {
    error($"DEVSCORCH: {msg}\n")
}

local tick = 0
local done = false

::events.on("campaignTick", function(...) {
    if (done || ++tick < 120)
        return
    done = true
    try {
        let per = {}
        for (local x = 1380; x <= 1640; ++x)
            for (local y = 690; y <= 960; ++y) {
                let t = ::stratMap.tile(x, y)
                if (t == null || !t.isLand)
                    continue
                let r = ::stratMap.region(t.regionId)
                let name = r?.name ?? "?"
                if (!(name in per))
                    per[name] <- { land = 0, sc = 0, owner = r?.faction?.name ?? "-", fert = r?.fertileTileCount, list = r?.devastatedTileCount }
                per[name].land++
                if (t.isScorched)
                    per[name].sc++
            }
        foreach (name, p in per)
            say($"{name} owner {p.owner} land {p.land} scorched {p.sc} fertile {p.fert} devastatedList {p.list}")
        local row = []
        for (local x = 1440; x <= 1530; x += 3) {
            let t = ::stratMap.tile(x, 829)
            row.append($"{x}:{::stratMap.region(t.regionId)?.name}/{t.groundTypeName}/{t.isScorched ? "S" : "-"}{t.isDevastated ? "D" : "-"}{t.isDeforested ? "F" : "-"}")
        }
        say("row y=829 " + " ".join(row))
        say("done")
    }
    catch (e) {
        say($"failed: {e}")
    }
})
