// DEV: test the rank ladder. Gives the Commonwealth every province of core Poland (Gniezno, Krakow, Plock, Lodz,
// Thorn, Lviv), then runs simulated turn starts one by one and logs the rank after each: the promotion to
// "Kingdom of Poland" should land on the 5th. USE A THROWAWAY SAVE - the provinces really change hands.
//
//   script_run mods/SS6.3/script/dev/realms_test_kingdom.nut
//
// Output: system.log.txt, lines starting "realms_test:".

let D = require("ss63.realm_data")
let R = require("ss63.realm_titles")

function say(msg) {
    println($"realms_test: {msg}")
    error($"realms_test: {msg}")
}

function factionByName(name) {
    for (local i = 0; i < ::game.factionCount(); ++i) {
        let f = ::game.faction(i)
        if (f?.name == name)
            return f
    }
    return null
}

let f = factionByName("commonwealth")
if (f == null) {
    say("no commonwealth faction")
    return
}

local want = {}
foreach (id in D.cores.commonwealth)
    want[id] <- true
local moved = 0
for (local i = 0; i < ::stratMap.regionCount(); ++i) {
    let r = ::stratMap.region(i)
    if (r != null && r.name in want && r.faction?.name != "commonwealth") {
        try {
            r.faction = f
            moved++
        }
        catch (err) {
            say($"could not give {r.name}: {err}")
        }
    }
}
say($"gave {moved} province(s) of core Poland to the Commonwealth")

let t = R.evaluate(f)
say($"target now: rank {t?.rank} | {t?.name} | {t?.title}")
for (local turn = 1; turn <= 5; ++turn) {
    R.onTurnStart(f)
    let e = ::persistent?.realms?.commonwealth
    say($"after simulated turn {turn}: rank {e?.rank} | {e?.name} | {e?.title} | waiting for rank {e?.pending} x{e?.turns}")
}
say($"faction display name is now '{f.displayName}', leader '{f.leader?.displayName}', king's purse {f.kingsPurse}")
