// DEV PROBE (2026-11-27): what happens to a Commonwealth general's bodyguard when he dies off the battlefield?
// Kills one non-king general (with other units in his stack) and one lone general; logs their stacks before and after,
// plus the death type characterDied reports. Copy to script/ss63/dev_hooks.nut; DELETE after testing.
function say(msg) {
    error($"ss63.bgprobe: {msg}\n")
}
let P = { step = 0, ticks = 0, watch = [] }

function types(a) {
    let out = []
    for (local i = 0; i < (a?.unitCount ?? 0); ++i) {
        let u = a.unit(i)
        out.append($"{u?.type?.name}{u?.general != null ? "*" : ""}[{u?.soldiers}] '{u?.name}'")
    }
    return ", ".join(out)
}

::events.on("characterDied", function(ch, ...) {
    try {
        say($"characterDied {ch?.record?.displayName} deathType={ch?.record?.deathType} (natural={::Enum?.DeathType?.diedNatural})")
    } catch (e) { say($"died hook: {e}") }
})

::events.on("campaignTick", function(...) {
    let f = ::game.localFaction()
    if (f == null)
        return
    ++P.ticks
    if (P.step == 0 && P.ticks >= 250) {
        P.step = 1
        local withUnits = null
        local alone = null
        for (local i = 0; i < f.armyCount; ++i) {
            let a = f.army(i)
            let ch = a?.leader
            if (a == null || ch == null || a.isNavy || a.inSettlement() != null)
                continue
            if (require("ss63.reigns").isKing(require("ss63.labels").ensureLabel(ch.record)))
                continue
            if (a.unitCount >= 3 && withUnits == null)
                withUnits = a
            else if (a.unitCount == 1 && alone == null)
                alone = a
        }
        // lone case: strip the stack down to the bodyguard first (unit 0 stays)
        if (alone == null && withUnits != null) {
            while (withUnits.unitCount > 1)
                withUnits.unit(withUnits.unitCount - 1).kill()
            alone = withUnits
            withUnits = null
            say($"stripped {alone.leader.record.displayName} to {alone.unitCount} unit(s)")
        }
        foreach (a in [withUnits, alone]) {
            if (a == null)
                continue
            let bg = a.leader.bodyguard
            say($"BEFORE {a.leader.record.displayName}: {types(a)}; bodyguard '{bg?.name}'")
            P.watch.append({ a, name = a.leader.record.displayName, bgName = bg?.name, x = a.tileX, y = a.tileY })
            a.leader.kill()
        }
    }
    else if (P.step == 1 && P.ticks >= 500) {
        P.step = 2
        foreach (w in P.watch) {
            say($"AFTER {w.name}: army valid={w.a?.valid} leader={w.a?.valid ? w.a.leader?.record?.displayName : "-"}: {w.a?.valid ? types(w.a) : "-"}")
            // the bodyguard unit anywhere in the faction?
            local found = false
            for (local i = 0; i < f.armyCount; ++i)
                for (local k = 0; k < (f.army(i)?.unitCount ?? 0); ++k)
                    if (f.army(i).unit(k)?.name == w.bgName && w.bgName != null)
                        found = true
            say($"  bodyguard '{w.bgName}' still in the faction: {found}")
        }
        say("DONE")
    }
})
