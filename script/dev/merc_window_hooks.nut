// Dev hook (plan Task 7 / Task 15, 2026-11-23): European mercenary windows. Copy to script/ss63/dev_hooks.nut, start a
// NEW campaign (pools live in the save), let it reach the map. Logs (error level, so they show with level=* error):
//   MERCWIN before  <counts>   at the first tick: start-window units on, the rest off
//   MERCWIN after_angmar <counts>  after ESC_ANGMAR is set to 1 and merc_pools.apply() runs:
//     Mailed Knights (start-1) closed, Cavalry Retainers (1-3) open, Halberdiers (always) still open
// Delete script/ss63/dev_hooks.nut afterwards.
let MP = require("ss63.merc_pools")
let DATA = require("ss63.merc_pool_data")?.europe ?? []
local done = false

function counts(c, units) {
    let out = {}
    foreach (u in units)
        out[u] <- [0, 0]              // [on, off]
    local bad = 0
    foreach (r in DATA) {
        if (!(r.unit in out))
            continue
        let e = c.mercPoolByName(r.pool)?.unit(r.idx)
        if (e == null || e.unitType?.name != r.unit) {
            bad++
            continue
        }
        out[r.unit][(e.replenishMax ?? 0) > 0 ? 0 : 1]++
    }
    local s = ""
    foreach (u, v in out)
        s += $"{u}: on {v[0]} off {v[1]}; "
    return s + $"bad {bad}"
}

::events.on("campaignTick", function(...) {
    if (done)
        return
    let c = ::game.campaign()
    if (c == null || !c.isOpen)
        return
    done = true
    let units = ["European Mailed Knights", "European Cavalry Retainers", "European Halberdiers"]
    MP.apply()
    error($"MERCWIN before {counts(c, units)}")
    c.setEventCounter("ESC_ANGMAR", 1)
    MP.apply()
    error($"MERCWIN after_angmar {counts(c, units)}")
})
