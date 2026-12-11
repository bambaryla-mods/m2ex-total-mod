// DEV: one-shot read-only dump of Unalakleet's settlements (siege probe 2026-11-26). Run: script_run mods/SS6.3/script/dev/siege_state.nut
for (local i = 0; i < ::stratMap.regionCount(); ++i) {
    let r = ::stratMap.region(i)
    if (r?.name != "Unalakleet_Province")
        continue
    error($"ss63.state: {r.name} count={r.settlementCount} main={r.settlement?.name} regionOwner={::game.regionOwner(r.index)?.name}\n")
    for (local j = 0; j < r.settlementCount; ++j) {
        let s = r.settlementAt(j)
        error($"ss63.state:   [{j}] {s?.name} owner={s?.owner?.name} minor={s?.isMinorSettlement} lvl={s?.level} walls={s?.fortificationLevel} pop={s?.population} garrison={s?.army?.unitCount} gen={s?.army?.character?.fullName}\n")
    }
    error($"ss63.state: commonwealth setts={::game.localFaction()?.settlementCount}\n")
}
