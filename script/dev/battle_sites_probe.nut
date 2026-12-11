// DEV: list every famous-battle marker (crossed swords) on the map, with size/victor/year.
// Run from the console:  script_run mods/SS6.3/script/dev/battle_sites_probe.nut
function say(msg) {
    println($"ss63.dev: {msg}")
    error($"ss63.dev: {msg}\n")
}

let w = ::stratMap.width()
let h = ::stratMap.height()
local n = 0
for (local y = 0; y < h; ++y)
    for (local x = 0; x < w; ++x) {
        let s = ::stratMap.tile(x, y)?.battleSite
        if (s == null || !s.valid)
            continue
        n++
        say($"site {x},{y} size={s.size} year={s.year} victor={s.victor} ({s.victorFaction}) loser={s.loser} ({s.loserFaction}) attackerWon={s.attackerWon}")
    }
say($"map {w}x{h}: {n} battle sites; turn {::game.campaign().turnNumber}")
for (local i = 0; i < ::game.factionCount(); ++i) {
    let f = ::game.faction(i)
    if (f?.name == "undead")
        say($"undead: status {f.status}, settlements {f.settlementCount}")
}
