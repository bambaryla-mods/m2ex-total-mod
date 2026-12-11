// DEV (2026-11-30): one-off live thaw of stuck castle pools, same rules as prices.healStuck (which needs a restart to load).
// Console:  script_run mods/SS6.3/script/dev/thaw_castles.nut
function say(msg) {
    error($"[thaw] {msg}\n")
}

try {
    let c = ::game.campaign()
    let ord = ::persistent?.orders
    let pr = ::persistent?.prices
    let sc = ::persistent?.scars
    if ((ord?.freezeUntil ?? -1) > (c.turnNumber ?? 0))
        say("Sejm freeze active - nothing thawed")
    else {
        let f = c.factionByName("commonwealth")
        for (local i = 0; i < f.settlementCount; ++i) {
            let s = f.settlement(i)
            if (s == null || !s.recruitPoolFrozen)
                continue
            let ruinProv = sc?.ruinsBySett?[s.name]
            if ((pr?.frozen?[s.name] ?? false) || ord?.frozen?.indexof(s.name) != null || (ruinProv != null && sc?.prov?[ruinProv]?.ruin != null)) {
                say($"{s.name} kept frozen (held by a freeze or a ruin)")
                continue
            }
            s.recruitPoolFrozen = false
            let k = s.buildingOfChain("castle_keep")
            if (k != null)
                k.level = k.level
            say($"{s.name} THAWED, pools now {s.recruitPoolCount}")
        }
    }
}
catch (e) {
    say($"failed: {e}")
}
