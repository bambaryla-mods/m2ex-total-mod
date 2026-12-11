// PARKED probe (2026-11-30): why Ondonti land (Sibir, Baraba, Irtysh) is scorched. Read-only.
// To run: copy to script/ss63/dev_hooks.nut, launch with an autoload of the save, read DEVPROBE lines, delete the copy.
function say(msg) {
    error($"DEVPROBE: {msg}\n")
}

local tick = 0
local done = false

::events.on("campaignTick", function(...) {
    if (done || ++tick < 120)
        return
    done = true
    try {
        let c = ::game.campaign()
        let Sc = require("ss63.scars")
        say($"turn {c.turnNumber}")
        // every province of the Ondonti and their neighbours east of the Urals: scorch vs war damage
        local watch = {}
        for (local i = 0; i < ::stratMap.regionCount(); ++i) {
            let r = ::stratMap.region(i)
            if (r == null || r.isSea || r.settlement == null)
                continue
            let fertile = r.fertileTileCount ?? 0
            let dev = r.devastatedTileCount ?? 0
            let owner = r.faction?.name ?? "-"
            if (owner == "ondonti" || (fertile > 0 && dev * 2 >= fertile))
                say($"{r.name} owner {owner} fertile {fertile} scorched {dev} scarsDmg {Sc.damageOf(r.name)}")
            if (owner == "ondonti")
                watch[i] <- r.name
        }
        // armies standing in Ondonti provinces
        for (local fi = 0; fi < ::game.factionCount(); ++fi) {
            let f = ::game.faction(fi)
            if (f == null || f.status != 0)
                continue
            for (local a = 0; a < f.armyCount; ++a) {
                let army = f.army(a)
                if (army == null || army.isNavy || army.tileX == null)
                    continue
                let rid = ::game.tileRegionId(army.tileX, army.tileY)
                if (rid in watch)
                    say($"army {f.name} ({army.unitCount} units) in {watch[rid]} at {army.tileX},{army.tileY} inTown {army.inSettlement() != null}")
            }
        }
        say("done")
    }
    catch (e) {
        say($"failed: {e}")
    }
})
