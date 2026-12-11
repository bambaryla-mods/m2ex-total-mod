// Dev hook (2026-11-25): the Noldor / Dunland / Khand title ladders on a NEW campaign. Copy to script/ss63/dev_hooks.nut,
// start a campaign, read the LADDER lines (error level), delete after.
let U = require("ss63.util")
let RT = require("ss63.realm_titles")
let P = { done = false }

::events.on("campaignTick", function(...) {
    if (P.done || !U.mapUp())
        return
    P.done = true
    foreach (n in ["noldor", "dunland", "variags", "lindon", "rhudaur"]) {
        try {
            let e = RT.evaluate(U.factionNamed(n))
            error($"LADDER {n} rank={e?.rank} name={e?.name} title={e?.title}\n")
        } catch (err) { error($"LADDER {n} threw {err}\n") }
    }
    error("LADDER done\n")
})
