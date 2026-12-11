// ME plan 1, Task 0.2 (TEMP): copy to script/ss63/dev_hooks.nut with limits_probe.py applied; logs MEPROBE lines.
local done = false
::events.on("campaignTick", function(...) {
    if (done)
        return
    done = true
    local names = {}
    let n = ::buildings.hiddenResourceCount()
    for (local i = 0; i < n; i++)
        names[::buildings.hiddenResourceName(i)] <- true
    error($"MEPROBE units={::units.count()} idx_last={::units.indexOf("me_probe_519")} hidden={n} res_last={"me_probe_res_17" in names} factions={::game.factionCount()}\n")
})
