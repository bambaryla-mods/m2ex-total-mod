// DEV: test region titles. Gives the Commonwealth the whole Prussia region (Gdansk, Thorn, Palanga), then runs three
// simulated turn ends: a Commonwealth general who is NOT the faction leader and stands inside Gdansk should become
// "<name>, Duke of Prussia" with the ancillary region_Gdansk. USE A THROWAWAY SAVE - Palanga really changes hands.
//
// Before running: move a non-leader Commonwealth general into Gdansk.
//   script_run mods/SS6.3/script/dev/realms_test_prussia.nut
//
// Output: system.log.txt, lines starting "realms_test:".

let D = require("ss63.realm_data")
let T = require("ss63.region_titles")

function say(msg) {
    println($"realms_test: {msg}")
    error($"realms_test: {msg}")
}

function factionByName(name) {
    for (local i = 0; i < ::game.factionCount(); ++i) {
        let g = ::game.faction(i)
        if (g?.name == name)
            return g
    }
    return null
}

let f = factionByName("commonwealth")
if (f == null) {
    say("no commonwealth faction")
    return
}

local prussia = null
foreach (r in D.regions) {
    if (r.name == "Prussia")
        prussia = r
}
if (prussia == null) {
    say("no region named Prussia in realm_data")
    return
}

local want = {}
foreach (id in prussia.provinces)
    want[id] <- true
for (local i = 0; i < ::stratMap.regionCount(); ++i) {
    let r = ::stratMap.region(i)
    if (r != null && r.name in want && r.faction?.name != "commonwealth") {
        try {
            r.faction = f
            say($"gave {r.name} to the Commonwealth")
        }
        catch (err) {
            say($"could not give {r.name}: {err}")
        }
    }
}

// who is standing in the capital?
local found = 0
for (local i = 0; i < f.characterCount; ++i) {
    let c = f.character(i)
    if (c == null || !c.isGeneral() || c.settlement == null)
        continue
    if (::stratMap.region(c.settlement.regionId)?.name == prussia.capital) {
        found++
        say($"in {prussia.capital}: '{c.record?.displayName}' leader={c.record?.isLeader()}")
    }
}
if (found == 0)
    say($"no Commonwealth general stands in {prussia.capital} - move one there and run this again")

for (local turn = 1; turn <= 3; ++turn) {
    T.tick(f)
    say($"after simulated turn end {turn}: holder of {prussia.id} = {::persistent?.regionTitles?.holders?[prussia.id]}")
}
for (local i = 0; i < f.characterCount; ++i) {
    let rec = f.character(i)?.record
    if (rec != null && rec.hasAncillary("region_" + prussia.id))
        say($"title holder: '{rec.displayName}'")
}
