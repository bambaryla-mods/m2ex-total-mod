// PARKED probe (2026-11-30): per-tile devastation in the Ondonti lands (Sibir, Baraba, Irtysh). Read-only.
// To run: copy to script/ss63/dev_hooks.nut, launch with autoload_devastation.lua, read DEVTILES lines, delete the copy.
function say(msg) {
    error($"DEVTILES: {msg}\n")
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
                let rid = ::game.tileRegionId(x, y)
                let r = rid == null ? null : ::stratMap.region(rid)
                let name = r?.name ?? "?"
                if (!(name in per))
                    per[name] <- { land = 0, dev = 0, lv = {}, defor = 0, owner = r?.faction?.name ?? "-", minx = 9999, maxx = -1, miny = 9999, maxy = -1 }
                let p = per[name]
                p.land++
                if (t.isDeforested)
                    p.defor++
                let lv = t.devastationLevel ?? 0
                if (lv > 0) {
                    p.dev++
                    p.lv[lv] <- (p.lv?[lv] ?? 0) + 1
                    if (x < p.minx) p.minx = x
                    if (x > p.maxx) p.maxx = x
                    if (y < p.miny) p.miny = y
                    if (y > p.maxy) p.maxy = y
                }
            }
        foreach (name, p in per) {
            let lvs = ", ".join(p.lv.keys().map(@(k) $"L{k}:{p.lv[k]}"))
            say($"{name} owner {p.owner} land {p.land} devastated {p.dev} [{lvs}] box {p.minx}-{p.maxx} x {p.miny}-{p.maxy} deforested {p.defor} regionCount {::stratMap.findRegion(name)?.devastatedTileCount}")
        }
        say("done")
    }
    catch (e) {
        say($"failed: {e}")
    }
})
