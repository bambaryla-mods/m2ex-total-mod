// ship_guard.nut (CORE) - crash fix 2026-11-15. tdp_ferry, dromon and holk were flagged general_unit in the EDU, so the
// engine's random general-unit rotation could hand a LAND general a ship as his bodyguard. In battle the engine drops
// the ship ("naval unit 'tdp_ferry' is in a land army") and then crashes reading its officers
// (unit.cpp officer_num_get assert). The EDU flag is gone now; this cleans up the stacks a save already carries:
//   - a ship that is a land general's bodyguard -> swapped for the faction's own land bodyguard unit
//   - any other ship in a land stack            -> removed
// Runs over every faction when the campaign map loads, and over each faction at its turn start.
// 2026-12-06: same for siege engines. Yrch "Rocket Launcher" was flagged general_unit, so orc generals rode rocket
// carts; battles with them crashed on the first tick (HeroAbilityManager::EnsureAbilitiesBuilt). A land general whose
// bodyguard is a siege unit gets the faction's own bodyguard; siege units that are not bodyguards stay.
// CORE module: event handlers only.

const SHIPS = ["tdp_ferry", "dromon", "holk"]
const UNFLAG = ["tdp_ferry", "dromon", "holk", "Rocket Launcher"]

function say(msg) {
    println($"ss63.ship_guard: {msg}")
    error($"ss63.ship_guard: {msg}\n")
}

function isShip(u) {
    return u?.type?.category == ::Enum.UnitCategory.ship
}

// belt and braces: a save could carry the old flag in its own copy of the rotation
function isSiege(u) {
    return u?.type?.category == ::Enum.UnitCategory.siege
}

function unflagShips() {
    foreach (n in UNFLAG) {
        let t = ::units.get(n)
        if (t == null)
            continue
        try { t.generalUnit = false } catch (e) {}
        try { t.bodyguardPool = false } catch (e) {}
    }
}

function landBodyguardFor(f, ch) {
    // battlefield_dead's "Wight" lords are raised by the undead and some end up rebel: keep them undead
    let nm = ch.record?.fullName ?? ""
    if (nm.len() >= 5 && nm.slice(0, 5) == "Wight" && ::units.get("Undead Wight Guard") != null)
        return "Undead Wight Guard"
    foreach (up in [false, true]) {
        let t = ::units.generalUnit(f.index, up)
        if (t != null && t.category != ::Enum.UnitCategory.ship && t.category != ::Enum.UnitCategory.siege)
            return t.name
    }
    return null
}

function cleanFaction(f) {
    local fixed = 0
    for (local i = 0; i < (f?.armyCount ?? 0); ++i) {
        let a = f.army(i)
        if (a == null || a.isNavy)
            continue
        let lead = a.leader
        let bg = lead?.bodyguard
        if (bg != null && isSiege(bg)) {
            let engineName = bg.type.name
            let want = landBodyguardFor(f, lead)
            if (want != null && lead.swapBodyguard(want, bg.experience ?? 0, 0, 0)) {
                say($"{f.name}: {lead.record?.fullName ?? "general"} at {a.tileX},{a.tileY} had a {engineName} bodyguard -> {want}")
                fixed++
            }
            else
                say($"{f.name}: could not swap the {engineName} bodyguard at {a.tileX},{a.tileY}")
        }
        for (local j = a.unitCount - 1; j >= 0; --j) {
            let u = a.unit(j)
            if (!isShip(u))
                continue
            let shipName = u.type.name
            let ch = a.leader
            if (ch != null && ch.bodyguard != null && ch.bodyguard.index == u.index) {
                let want = landBodyguardFor(f, ch)
                if (want != null && ch.swapBodyguard(want, u.experience ?? 0, 0, 0)) {
                    say($"{f.name}: {ch.record?.fullName ?? "general"} at {a.tileX},{a.tileY} had a {shipName} bodyguard -> {want}")
                    fixed++
                    continue
                }
                say($"{f.name}: could not swap the {shipName} bodyguard at {a.tileX},{a.tileY}")
            }
            if (a.unitCount > 1 || ch == null) {
                u.kill()
                say($"{f.name}: removed a {shipName} from the land stack at {a.tileX},{a.tileY}")
                fixed++
            }
        }
    }
    return fixed
}

function safeClean(f) {
    try { return cleanFaction(f) } catch (e) { error($"ss63.ship_guard: {f?.name} failed: {e}\n") }
    return 0
}

// once per campaign (util.onMapReady); false = the campaign is not open yet, try again next tick
function onLoad() {
    let c = ::game.campaign()
    if (c == null || !c.isOpen)
        return false
    try { unflagShips() } catch (e) { error($"ss63.ship_guard: unflag failed: {e}\n") }
    local n = 0
    for (local i = 0; i < c.factionCount; ++i)
        n += safeClean(c.factionByOrder(i))
    if (n > 0)
        say($"load: fixed {n} ship/siege bodyguards and ships in land stacks")
    return true
}

require("ss63.util").onMapReady("ship_guard", onLoad)
::events.on("FactionTurnStart", function(e) {
    if (e?.faction != null)
        safeClean(e.faction)
})

return { cleanFaction }
