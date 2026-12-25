// Foreign Legion Agreements (CORE module, 2026-12-14; docs/superpowers/specs/2026-12-14-foreign-legion-agreements-design.md).
// NOT the King's Legion (legions.nut).
//
// The 55 foreign nations (protectorate_data.nut) have no home regions any more. Research offers an agreement
// (research.nut); once it is done the player signs with ONE nation and gives it a headquarters: a realm region held whole,
// every province established, no other nation's seat in it. The region's provinces then carry the hidden resource
// prot_<nation> (schools.applyHidden), which the castle_keep recruit lines ask for, and castles.nut raises the castle the
// player has to take. An agreement is permanent: one nation per region, one seat per nation.
//
// State (saved): ::persistent.legionAgreements = {
//   open   = agreements researched but not placed yet
//   signed = { "<region id>": { nation, turn, rooted } }     rooted = the Commonwealth took the castle once (Chronicle)
// }

let U = require("ss63.util")
let PROT = require("ss63.protectorate_data")

const CW = "commonwealth"

function say(msg) {
    error($"ss63.agreements: {msg}\n")
}

function P() {
    return U.saved("legionAgreements", { open = 0, signed = {} })
}

function turnNow() {
    return ::game.campaign()?.turnNumber ?? 0
}

function schools() {
    return require("ss63.schools")
}

function regionName(regionId) {
    return U.realms().byId?[regionId]?.name ?? regionId
}

function labelOf(nationId) {
    return PROT.nations?[nationId]?.label ?? nationId
}

function nationOf(regionId) {
    return P().signed?[regionId]?.nation
}

function openCount() {
    return P().open
}

// regions that can take a headquarters now, by name
function freeRegions() {
    let out = []
    let signed = P().signed
    let S = schools()
    foreach (id, _r in U.realms().byId)
        if (!(id in signed) && S.regionFull(id))
            out.append(id)
    out.sort(@(a, b) regionName(a) <=> regionName(b))
    return out
}

// the share (0-100) of Polish faith in the region's capital: most of a legion's units ask for some in their province
function faithOf(regionId) {
    let s = ::stratMap.findRegion(U.realms().byId?[regionId]?.capital ?? "")?.settlement
    let id = ::game.religionId("polish") ?? -1
    return s == null || id < 0 ? 0 : ((s.religion(id) ?? 0.0) * 100.0 + 0.5).tointeger()
}

// nations without an agreement, by label
function unsigned() {
    let taken = {}
    foreach (_rid, e in P().signed)
        taken[e.nation] <- true
    let out = PROT.nations.keys().filter(@(n) !(n in taken))
    out.sort(@(a, b) labelOf(a) <=> labelOf(b))
    return out
}

// may research offer one more? every agreement not placed yet has a free region and a nation spoken for
function canOffer() {
    let regions = freeRegions().len()
    let nations = unsigned().len()
    return (regions < nations ? regions : nations) > P().open
}

function grant() {
    P().open++
    say($"agreement researched, {P().open} to place")
}

function chronicle(key, title, body) {
    try {
        require("ss63.letters").send(key, "great_council", title, body, { annal = "realm", quiet = true })
    }
    catch (e) {
        say($"chronicle failed: {e}")
    }
}

// null = signed, else the reason it was refused
function sign(nationId, regionId) {
    let st = P()
    if (st.open <= 0)
        return "no agreement is waiting"
    if (!(nationId in PROT.nations))
        return "unknown nation"
    if (unsigned().indexof(nationId) == null)
        return "that nation has signed already"
    if (regionId in st.signed)
        return "another legion has its seat there"
    if (!(regionId in U.realms().byId) || !schools().regionFull(regionId))
        return "the region is not wholly ours and settled"
    st.open--
    st.signed[regionId] <- { nation = nationId, turn = turnNow(), rooted = false }
    schools().applyHidden()
    let C = require("ss63.castles")
    if (C.armHeadquarters(regionId) == null && !C.buildingIn(regionId))
        st.signed[regionId].rooted = true    // castles of ours stand already: nothing to take
    chronicle($"legion_signed_{regionId}", $"Agreement with the {labelOf(nationId)} Legion",
        $"The Crown has signed with the {labelOf(nationId)} legion and given it a seat in {regionName(regionId)}.")
    say($"{nationId} signed, seat {regionId}")
    return null
}

// no castle could be raised for it: the agreement waits for another choice
function release(regionId) {
    let st = P()
    if (!(regionId in st.signed))
        return false
    say($"{regionId}: seat of {st.signed[regionId].nation} given up, the agreement is open again")
    st.signed.$rawdelete(regionId)
    st.open++
    schools().applyHidden()
    return true
}

// every agreement for the window: state "awaited" (the castle has not risen), "building" (the player builds
// one there), "enemy" (held by `holder`), "waiting" (the region is not whole) or "ours"
function list() {
    let C = require("ss63.castles")
    let out = []
    foreach (rid, e in P().signed) {
        let hq = C.headquartersOf(rid)
        let owner = hq.s?.owner?.name
        let state = hq.state == "awaited" ? "awaited"
            : hq.state == "none" && !e.rooted ? "building"
            : hq.state == "risen" && owner != CW ? "enemy"
            : !schools().regionFull(rid) ? "waiting" : "ours"
        out.append({ regionId = rid, regionName = regionName(rid), nationId = e.nation, label = labelOf(e.nation), state,
            holder = state == "enemy" && owner != null ? C.factionShown(owner) : "" })
    }
    out.sort(@(a, b) a.label <=> b.label)
    return out
}

// the first time a headquarters castle is ours: its Chronicle line (castles.nut: on a capture and at every turn start)
function rootPass() {
    let C = require("ss63.castles")
    foreach (rid, e in P().signed) {
        if (e.rooted)
            continue
        let hq = C.headquartersOf(rid)
        if (hq.state != "risen" || hq.s?.owner?.name != CW)
            continue
        e.rooted = true
        let label = labelOf(e.nation)
        chronicle($"legion_rooted_{rid}", $"The {label} Legion Takes Root",
            $"The {C.castleTitle(hq.prov)} has fallen, and the {label} legion musters in {regionName(rid)}.")
    }
}

return { P, list, rootPass, nationOf, freeRegions, unsigned, canOffer, grant, openCount, sign, release, labelOf, regionName, faithOf }
