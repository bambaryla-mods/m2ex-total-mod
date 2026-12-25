// Outposts (CORE module, 2026-12-18; docs/superpowers/specs/2026-12-18-outposts-design.md): the secondary settlements the
// player raises through the Build menu. castle_build.nut does the works; this file remembers what stands where.
// A fortress is a castle (castles.nut, "<Town>_Castle"). The other six are OPEN: founded as a city of level 0, they carry the
// hidden building open_outpost plus the marker of their kind (data by _session_tools/outposts), never grow and never get
// walls. The markers decide what can be built and raised there; scripts ask siteOf / isOpen / held.
//
// State (saved): ::persistent.outposts = {
//   sites  = { "<internal settlement name>": { kind, shown, prov, founded } }
//   nextNo = int          the number in the next open outpost's internal name, <Town>_<n>_<kind>
// }
// An open work's key in castles.building is "<Province>@<n>" (castles.provOf cuts it).

let U = require("ss63.util")
let R = require("ss63.outpost_rules")
let C = require("ss63.castles")

const CW = "commonwealth"
const OPEN = "open_outpost"
const OPEN_CHAIN = "outpost_open"

function S() {
    return U.saved("outposts", { sites = {}, nextNo = 1 })
}

// { kind, shown, prov } of an outpost; a castle the player never named (a legion's headquarters) is a fortress; else null
function siteOf(s) {
    if (s == null || !(s?.isMinorSettlement ?? false))
        return null
    let e = S().sites?[s.name]
    if (e != null)
        return e
    return C.isCastle(s) ? { kind = "fortress", shown = s.displayName, prov = ::stratMap.region(s.regionId)?.name } : null
}

function isOpen(s) {
    return (siteOf(s)?.kind ?? "fortress") != "fortress"
}

// the name the player gave to the settlement with this internal name
function shownOf(internalName) {
    return S().sites?[internalName].shown
}

// the Commonwealth's outposts of a kind
function held(kindId) {
    let out = []
    let cw = U.factionNamed(CW)
    for (local i = 0; i < (cw?.settlementCount ?? 0); ++i) {
        let s = cw.settlement(i)
        if (siteOf(s)?.kind == kindId)
            out.append(s)
    }
    return out
}

function nextKey(prov) {
    let st = S()
    return $"{prov}@{st.nextNo++}"
}

// a freshly founded settlement becomes an outpost of its kind: markers, first house, name
function register(s, kindId, shown, prov) {
    let k = R.kindOf(kindId)
    if (kindId != "fortress") {
        foreach (b in [OPEN, k.marker, k.first])
            if (b != null && s.createBuilding(b) == null)
                error($"ss63.outposts: {s.name}: {b} refused\n")
        s.population = R.PEOPLE
    }
    s.displayName = shown
    S().sites[s.name] <- { kind = kindId, shown, prov, founded = ::game.campaign()?.turnNumber ?? 0 }
}

// an open outpost's markers, put back when something took them: without them it would cost nothing and could grow walls
function mend(s, kindId) {
    foreach (b in [OPEN, R.kindOf(kindId).marker])
        if (!s.hasBuildingLevel(b, false) && s.createBuilding(b) == null)
            error($"ss63.outposts: {s.name}: {b} refused\n")
}

// the player cannot pull the markers down either (the building database is not saved, so at every map)
U.onMapReady("outposts", function() {
    foreach (c in [OPEN_CHAIN].extend(R.KINDS.filter(@(k) k.marker != null).map(@(k) $"outpost_{k.id}")))
        if (!::buildings.setNoDestroy(::buildings.byName(c), true))
            error($"ss63.outposts: {c} can still be demolished\n")
})

return { S, mend, siteOf, isOpen, shownOf, held, nextKey, register }
