// Forts are packed up when their army leaves: the moment a fort is left without a garrison, it is removed.
// Every faction, the AI included.
//
// The engine fires UngarrisonedFort ("a fort is no longer garrisoned"; exports faction, fort, region_id) when the
// last army walks out. Removing the fort inside that handler would pull it out from under the move that is
// still being processed, so the handler only notes the fort's tile; the next campaign-map tick looks the fort
// up again, checks it is still empty and removes it through Faction.deleteFort, which the engine itself refuses
// while anyone is inside.
//
// descr_campaign_db's <destroy_empty_forts> stays on as the engine's own fallback for forts that start empty.
// Not a UI module: it only registers event handlers, so it is loaded at plugin load.

let pending = [] // [x, y] tiles of forts that just lost their garrison

function say(msg) {
    println($"ss63.fort_teardown: {msg}")
}

function fortAt(x, y) {
    for (local i = 0; i < ::game.factionCount(); ++i) {
        let f = ::game.faction(i)
        if (f == null)
            continue
        for (local k = 0; k < f.fortCount; ++k) {
            let fort = f.fort(k)
            if (fort != null && fort.x == x && fort.y == y)
                return fort
        }
    }
    return null
}

::events.on("UngarrisonedFort", function(e) {
    let fort = e?.fort
    if (fort != null && fort.valid)
        pending.append([fort.x, fort.y])
})

::events.on("campaignTick", function(...) {
    if (pending.len() == 0)
        return
    let tiles = clone pending
    pending.clear()
    foreach (t in tiles) {
        let fort = fortAt(t[0], t[1])
        if (fort == null)
            continue // already gone
        if (fort.army != null || fort.characterCount > 0)
            continue // someone moved (back) in: it is garrisoned again
        let owner = fort.owner
        let name = fort.displayName
        if (owner != null && owner.deleteFort(fort))
            say($"packed up {name} ({owner.name}) at {t[0]},{t[1]}")
        else
            say($"could not remove {name} at {t[0]},{t[1]}")
    }
})

return {}
