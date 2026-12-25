// The fallen of a people who only rise where that people fought (user 2026-12-13): Orc Skeletons after battles with orcs,
// Risen Elven Swordsmen and Death Riders after battles with elves. The units have no recruit line.
// battlefield_dead.nut (the rising after a famous battle) and haunt.nut (haunted ground) use this. The units themselves:
// _session_tools/orc_skeletons.py and undead_batch2.py. Every dead faction owns them, so they are put in AFTER
// evil_kin.translate.
// A count table is { orcs = sides, elves = sides }; a saved job or haunt entry serves as one (a missing field counts 0,
// true counts 1).

const SHARE = 0.4           // of a host's units per side of that people: one side 40%, both sides 80%; never the general's unit
let KIN = {
    orcs = {
        factions = ["yrch", "goblins", "uruks", "ondonti", "scros", "tanarukk"]
        units = ["orc_skeletons"]
    }
    elves = {
        factions = ["eldar", "galadhrim", "silvan", "lindon", "noldor"]
        units = ["risen_elf_swords", "risen_elf_swords", "risen_elf_riders"]      // taken in turn: one in three rides
    }
}

function sidesIn(counts, kin) {
    let n = counts?[kin] ?? 0
    return n == true ? 1 : (n == false ? 0 : n)
}

// how many sides have one of that people on them; has(side number, faction name)
function count(sides, has) {
    let out = {}
    foreach (kin, k in KIN) {
        local n = 0
        for (local i = 0; i < sides; ++i)
            if (k.factions.findvalue(@(f) has(i, f)) != null)
                n++
        out[kin] <- n
    }
    return out
}

// of a battle (a ::battle object)
let sidesOf = @(b) count(b.sideCount, function(i, name) {
    let f = ::game.campaign().factionByName(name)
    return f != null && (b.side(i)?.hasFaction(f.id) ?? false)
})

// of two faction names (either may be null)
let sidesNamed = @(win, lose) count(2, @(i, name) (i == 0 ? win : lose) == name)

// the larger count of each
function most(a, b) {
    let out = {}
    foreach (kin, _k in KIN)
        out[kin] <- sidesIn(a, kin) > sidesIn(b, kin) ? sidesIn(a, kin) : sidesIn(b, kin)
    return out
}

// the unit types that rise in a host of `n` units (the general's included)
function unitsFor(n, counts) {
    let out = []
    foreach (kin, k in KIN) {
        let m = ((n - 1) * SHARE * sidesIn(counts, kin) + 0.5).tointeger()
        for (local i = 0; i < m && out.len() < n - 1; ++i)
            out.append(k.units[i % k.units.len()])
    }
    return out
}

// the unit list with them in the places after the first (the general's unit)
function mix(units, counts) {
    let extra = unitsFor(units.len(), counts)
    return units.map(@(u, i) i >= 1 && i <= extra.len() ? extra[i - 1] : u)
}

let text = @(counts) $"{sidesIn(counts, "orcs")} orc sides, {sidesIn(counts, "elves")} elven sides"

return { KIN, sidesOf, sidesNamed, most, unitsFor, mix, text }
