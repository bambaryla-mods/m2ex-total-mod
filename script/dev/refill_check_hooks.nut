// DEV (2026-12-03): rebel land refill in-game check (plan docs/superpowers/plans/2026-12-03-rebel-land-refill.md, Task 5).
// Copy to script/ss63/dev_hooks.nut, start a NEW campaign; logs REFILL lines at error level. No game changes.
let U = require("ss63.util")
local t = 0
::events.on("campaignTick", function(...) {
    let c = ::game.campaign()
    if (t < 0 || c == null || !U.mapUp())
        return
    if (++t != 150)
        return
    t = -1
    let n = {}
    for (local i = 0; i < c.settlementCount; ++i) {
        let s = c.settlement(i)
        if (s == null || s.isMinorSettlement)
            continue
        let f = s.owner?.name ?? "?"
        n[f] <- (n?[f] ?? 0) + 1
    }
    local line = ""
    foreach (f, k in n)
        line += $" {f}={k}"
    error($"REFILL: turn {c.turnNumber} settlements{line}\n")
    let ok = (n?.forest ?? 0) >= 260 && (n?.slave ?? 999) <= 130 && (n?.adunaim ?? 0) == 21
    error(ok ? "REFILL_OK\n" : "REFILL_BAD\n")
})
