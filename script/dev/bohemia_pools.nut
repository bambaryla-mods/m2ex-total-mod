// DEV (2026-11-30): what Prague_Castle offers. Console:  script_run mods/SS6.3/script/dev/bohemia_pools.nut
function say(msg) {
    error($"[bohemia5] {msg}\n")
}

try {
    let c = ::game.campaign()
    let o = ::persistent?.orders
    let pr = ::persistent?.prices
    say($"turn={c.turnNumber} orders.freezeUntil={o?.freezeUntil} orders.frozen={o?.frozen?.len()} prices.list={pr?.list?.len()} prices.frozen={pr?.frozen?.keys()?.len()}")
    let f = c.factionByName("commonwealth")
    for (local i = 0; i < f.settlementCount; ++i) {
        let s = f.settlement(i)
        if (s != null && (s.name.indexof("_Castle") != null || s.recruitPoolFrozen || (s.recruitPoolCount ?? 0) == 0))
            say($"cw {s.name} lvl={s.level} frozen={s.recruitPoolFrozen} pools={s.recruitPoolCount}")
    }
    let reg =::stratMap.findRegion("Prague_Province")
    say($"Prague_Province hidden prot_bohemia={reg.hasHiddenResource("prot_bohemia")} region_full={reg.hasHiddenResource("region_full")} settlements={reg.settlementCount}")
    for (local si = 0; si < reg.settlementCount; ++si) {
        let s = reg.settlementAt(si)
        say($"{s.name} owner={s.owner?.name} lvl={s.level} frozen={s.recruitPoolFrozen} pools={s.recruitPoolCount} caps={s.recruitCapabilityCount}")
        local b = ""
        for (local i = 0; i < s.buildingCount; ++i)
            b += $" {s.building(i)?.chainName}/{s.building(i)?.levelName}"
        say($"  buildings:{b}")
        for (local j = 0; j < (s.recruitPoolCount ?? 0); ++j) {
            let p = s.recruitPool(j)
            say($"  pool {::units.at(p?.unitTypeIndex)?.name} available={p?.available}")
        }
        local opts = ""
        try {
            foreach (o in (s.recruitmentOptions() ?? []))
                opts += $" [{o?.unitType?.name}]"
        }
        catch (e) {
            opts = $" (options failed: {e})"
        }
        say($"  options:{opts}")
    }
}
catch (e) {
    say($"failed: {e}")
}
