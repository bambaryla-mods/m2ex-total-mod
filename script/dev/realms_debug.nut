// DEV: dump realm state. Run on the campaign map:   script_run mods/SS6.3/script/dev/realms_debug.nut
// Optional, set before running:
//   ::realmsForce <- { faction = "gondor", core = "gondor" }                 // give a core's regions to the faction
//   ::realmsForce <- { faction = "commonwealth", core = "commonwealth", set = "commonwealth.lithuania" }
//   add  turns = 5  to also run that many simulated FactionTurnStart calls for the faction afterwards
// Clear with:  ::realmsForce <- null

let D = require("ss63.realm_data")
let R = require("ss63.realm_titles")

function say(msg) {
    println($"realms_debug: {msg}")
}

function factionByName(name) {
    for (local i = 0; i < ::game.factionCount(); ++i) {
        let f = ::game.faction(i)
        if (f?.name == name)
            return f
    }
    return null
}

function giveRegions(f, ids) {
    local want = {}
    foreach (id in ids)
        want[id] <- true
    local moved = 0
    for (local i = 0; i < ::stratMap.regionCount(); ++i) {
        let r = ::stratMap.region(i)
        if (r != null && r.name in want) {
            r.faction = f
            moved++
        }
    }
    say($"moved {moved}/{ids.len()} regions to {f.name}")
}

let force = ::getroottable()?.realmsForce
if (force != null) {
    try {
        let f = factionByName(force.faction)
        if (f == null)
            say($"no faction {force.faction}")
        else {
            if ("core" in force)
                giveRegions(f, D.cores[force.core])
            if ("set" in force) {
                let parts = force.set.split(".")
                giveRegions(f, D.coreSets[parts[0]][parts[1]])
            }
            for (local i = 0; i < (force?.turns ?? 0); ++i)
                R.onTurnStart(f)
        }
    }
    catch (err) {
        say($"force failed: {err}")
    }
}

foreach (fname, rs in D.rulesets) {
    try {
        let f = factionByName(fname)
        if (f == null) {
            say($"{fname}: faction not found")
            continue
        }
        local owned = {}
        for (local i = 0; i < ::stratMap.regionCount(); ++i) {
            let r = ::stratMap.region(i)
            if (r != null && r.faction?.name == fname)
                owned[r.name] <- true
        }
        local n = 0
        foreach (k, v in owned)
            n++
        local cores = []
        foreach (cn, ids in D.cores) {
            local all = ids.len() > 0
            foreach (id in ids) {
                if (!(id in owned))
                    all = false
            }
            if (all)
                cores.append(cn)
        }
        local sets = []
        foreach (gn, group in D.coreSets) {
            foreach (sn, ids in group) {
                local all = ids.len() > 0
                foreach (id in ids) {
                    if (!(id in owned))
                        all = false
                }
                if (all)
                    sets.append($"{gn}.{sn}")
            }
        }
        let t = R.evaluate(f)
        let e = ::persistent?.realms?[fname]
        say($"{fname} [{rs.ruleset}] provinces={n} cores={cores} sets={sets}")
        say($"    target: rank {t?.rank} | {t?.name} | {t?.title}")
        if (e == null)
            say("    stored: none")
        else
            say($"    stored: rank {e.rank} | {e.name} | {e.title} | pending {e.pending} x{e.turns} | purse base {e.basePurse} bonus {e.appliedBonus} (now {f.kingsPurse})")
    }
    catch (err) {
        say($"{fname}: failed: {err}")
    }
}
