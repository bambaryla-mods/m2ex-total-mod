// Tanarukk port fix (CORE module, 2026-11-22). One-shot per campaign.
//
// Tanarukk started with no port and no ship it could build, so its Baltic towns (then Kalmar, Visby, Curland; Livonia
// since the 2026-12-18 moves) were cut off
// from each other and the heir's army sat on Gotland forever. The EDB now lets Tanarukk build tdp_ferry and a new
// campaign starts with the ports (descr_strat); this plants a level-1 port in every coastal Tanarukk town of a running
// campaign once, so existing saves get the same.
// State: ::persistent.tanarukk_fix.done

let U = require("ss63.util")

function say(msg) {
    error($"ss63.tanarukk_fix: {msg}\n")
}

function apply() {
    let st = U.saved("tanarukk_fix", { done = false })
    if (st.done)
        return
    let f = U.factionNamed("tanarukk")
    if (f == null || f.settlementCount == 0)
        return // not arrived yet (ME plan 3): arrivals.nut calls apply() again when Tanarukk settles
    local n = 0
    for (local i = 0; i < f.settlementCount; ++i) {
        let s = f.settlement(i)
        if (s == null || !s.valid)
            continue
        let chain = s.isCastle ? "castle_port" : "port"
        if (s.buildingOfChain(chain) != null)
            continue
        let reg = ::stratMap.region(s.regionId)
        if (reg == null || reg.seaConnectedCount == 0)
            continue   // landlocked (createPort asserts "This region cannot have a port")
        if (!s.hasPort)
            s.createPort(0, 0, false)
        let b = s.createBuilding(s.isCastle ? "c_port" : "port")
        if (b != null) {
            // writing the level seeds the pools it grants (the ferry) now instead of next turn
            try { b.level = b.level } catch (e) { say($"pool seed in {s.name} failed: {e}") }
            n++
        }
        say($"port in {s.name}: " + (b == null ? "REFUSED" : "built"))
    }
    say($"{n} ports planted")
    st.done = true
}

U.onMapReady("tanarukk_fix", function() {
    try { apply() } catch (e) { say($"failed: {e}") }
})

// The basic line only reached the pools on 2026-11-22, so in a running campaign they start near 0 and would take ~10
// turns to give a unit. Top each new pool up once. The engine adds new entries only when it rebuilds every pool at the
// start of a round, so this checks at every faction's turn start through the round after the first check, then stops.
// A new campaign has the pools from turn 0, so it is skipped before turn 2.
let SEED = { ["Mutate Boyz"] = 2.0, ["Mutate Stabbas"] = 2.0, ["Mutate Arrer Boyz"] = 2.0, tdp_ferry = 1.0 }
::events.on("FactionTurnStart", function(_e) {
    let st = U.saved("tanarukk_fix", { done = false, seedDone = false, seeded = {}, seedFrom = -1 })
    if (st.seedDone)
        return
    let turn = ::game.campaign()?.turnNumber ?? 0
    if (st.seedFrom < 0)
        st.seedFrom = turn
    if (turn < 2 || turn > st.seedFrom + 1) {
        st.seedDone = true
        return
    }
    try {
        let f = U.factionNamed("tanarukk")
        if (f == null || f.settlementCount == 0) {
            st.seedDone = true
            return
        }
        local n = 0
        for (local i = 0; i < f.settlementCount; ++i) {
            let s = f.settlement(i)
            if (s == null || !s.valid)
                continue
            for (local j = 0; j < s.recruitPoolCount; ++j) {
                let p = s.recruitPool(j)
                let name = ::units.at(p.unitTypeIndex)?.name
                let want = SEED?[name]
                let key = $"{s.name}/{name}"
                if (want == null || (key in st.seeded))
                    continue
                st.seeded[key] <- true
                if (p.available < want) {
                    s.setRecruitPool(p.unitTypeIndex, want)
                    n++
                }
            }
        }
        if (n > 0)
            say($"turn {turn}: {n} pools topped up")
    } catch (x) {
        st.seedDone = true
        say($"seed failed: {x}")
    }
})

return { apply }
