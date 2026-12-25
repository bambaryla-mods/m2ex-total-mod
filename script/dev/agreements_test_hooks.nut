// DEV TEST (2026-12-14) for Foreign Legion Agreements (plan docs/superpowers/plans/2026-12-14-foreign-legion-agreements.md).
// Run: copy to script/ss63/dev_hooks.nut, launch with autoload_agreements.lua, delete the copy after. Changes the loaded
// campaign (throwaway save). Logs AGR: PASS/FAIL lines and === DONE.
let U = require("ss63.util")

function say(msg) {
    error($"AGR: {msg}\n")
}

local fails = 0
function check(name, ok, detail = "") {
    if (!ok)
        fails++
    say($"{ok ? "PASS" : "FAIL"} {name} {ok ? "" : detail}")
}

const REG = "Krakow"
const REG2 = "Gniezno"
const HOME = "Vilnius2"
const NAT = "lithuania"
const RES = "prot_lithuania"

function cw() { return U.factionNamed("commonwealth") }
function S() { return require("ss63.schools") }
function A() { return require("ss63.legion_agreements") }
function provs(rid) { return U.realms().byId[rid].provinces }
function town(p) { return ::stratMap.findRegion(p).settlement }

function dropCastles(rid) {   // castles of an older campaign on this save: ours, so the region can be whole
    let C = require("ss63.castles")
    foreach (c in C.castlesIn(rid))
        if (c.s.owner?.name != "commonwealth")
            c.s.changeOwner(cw(), true)
}

function makeWhole(rid) {
    let sch = ::persistent.schools
    foreach (p in provs(rid)) {
        if (town(p).owner?.name != "commonwealth")
            town(p).changeOwner(cw(), true)
        sch.prov[p] <- { s = "polonus", done = true }
    }
    sch.assigned[rid] <- { s = "polonus", turn = 0 }
    dropCastles(rid)
    S().applyHidden()
}

function tagged(res) {
    let out = []
    for (local i = 0; i < ::stratMap.regionCount(); ++i) {
        let r = ::stratMap.region(i)
        if (r != null && !r.isSea && r.hasHiddenResource(res))
            out.append(r.name)
    }
    out.sort()
    return out
}

function testAgreements() {
    let AD = require("ss63.agreement_data")
    check("unit_lists", AD.units.len() == 64 && AD.faith["Albanian Light Archers"] == 20)
    let L = A()
    ::persistent.legionAgreements <- { open = 0, signed = {} }
    makeWhole(HOME)
    check("home_gives_nothing", S().regionFull(HOME) && tagged(RES).len() == 0, $"full {S().regionFull(HOME)} tagged {tagged(RES).len()}")
    makeWhole(REG)
    let free1 = L.freeRegions().indexof(REG) != null
    town(provs(REG)[1]).changeOwner(U.factionNamed("slave"), true)
    check("free_region", free1 && L.freeRegions().indexof(REG) == null, $"whole {free1}")
    let st = ::persistent.legionAgreements
    st.open = 1
    let r0 = L.sign(NAT, REG)
    check("sign_not_whole", r0 != null && st.open == 1 && st.signed.len() == 0, $"{r0}")
    makeWhole(REG)
    st.open = L.freeRegions().len()
    let full = L.canOffer()
    st.open = 0
    check("can_offer", !full && L.canOffer(), $"at the limit {full}, at 0 {L.canOffer()}")
    let r1 = L.sign(NAT, REG)
    check("sign_needs_open", r1 != null && st.signed.len() == 0, $"{r1}")
    L.grant()
    let r2 = L.sign(NAT, REG)
    check("sign_ok", r2 == null && st.open == 0 && L.nationOf(REG) == NAT, $"{r2}")
    let want = clone provs(REG)
    want.sort()
    let got = tagged(RES)
    check("tag_only_there", ",".join(want) == ",".join(got), ",".join(got))
    makeWhole(REG2)
    st.open = 1
    check("one_per_region", L.sign("scotland", REG) != null && L.nationOf(REG) == NAT)
    check("one_per_nation", L.sign(NAT, REG2) != null && L.nationOf(REG2) == null)
    check("unsigned_list", L.unsigned().len() == 63 && L.unsigned().indexof(NAT) == null, $"{L.unsigned().len()}")
    L.release(REG)
    check("release", L.nationOf(REG) == null && tagged(RES).len() == 0 && st.open == 2, $"open {st.open}")
}

// a castle-less region of 2+ provinces in the beast zone (the save's old castles keep the home regions busy)
function plainRegion(skip) {
    let C = require("ss63.castles")
    let D = require("ss63.castle_data")
    let ids = U.realms().byId.keys()
    ids.sort()
    foreach (id in ids) {
        let r = U.realms().byId[id]
        if (skip.indexof(id) != null || r.provinces.len() < 2 || r.provinces.len() > 3 || D.prov?[r.capital]?.zone != "forest" || C.castlesIn(id).len() > 0)
            continue
        if (r.provinces.filter(@(p) (p in C.S().building) || town(p) == null || (town(p).siegeCount ?? 0) > 0).len() == 0)
            return id
    }
    return null
}

function near(v, lo, hi) { return v >= lo && v <= hi }

function testCastles() {
    let L = A()
    let C = require("ss63.castles")
    let CB = require("ss63.castle_build")
    let now = ::game.campaign().turnNumber
    let slave = U.factionNamed("slave")
    let oldCastles = ::persistent.castles
    let st = ::persistent.legionAgreements
    st.open = 0
    st.signed = {}

    // a fresh start: empty castle state, the Commonwealth's provinces held from the beginning
    ::persistent.castles <- { prov = clone oldCastles.prov, building = clone oldCastles.building }
    C.tick()
    check("no_start_castles", C.S().due.len() == 0, $"due {C.S().due.len()}")

    // a conquest: remembered, no countdown
    let conq = "Aland_Province"
    town(conq).changeOwner(slave, true)
    C.tick()
    town(conq).changeOwner(cw(), true)
    C.tick()
    check("no_conquest_castle", C.S().due.len() == 0, $"due {",".join(C.S().due.keys())}")
    check("taken_from", C.S()?.taken?[conq] == "slave", $"{C.S()?.taken?[conq]}")

    // signing arms the capital
    let X = plainRegion([])
    let cap = U.realms().byId[X].capital
    makeWhole(X)
    st.open = 1
    let r = L.sign(NAT, X)
    let hq = C.headquartersOf(X)
    check("arm_capital", r == null && hq.state == "awaited" && hq.prov == cap && near(C.S().due[cap].turn, now + 1, now + 6), $"{X} {r} {hq.state} {hq.prov}")
    check("list_awaited", L.list().len() == 1 && L.list()[0].state == "awaited" && L.list()[0].nationId == NAT)

    // the player cannot build one there meanwhile
    local ar = null
    for (local i = 0; i < cw().armyCount && ar == null; ++i) {
        let a = cw().army(i)
        if (a != null && !(a.isNavy ?? false) && a.leader != null && a.leader.settlement == null && a.leader.fort == null && a.leader.faction?.name == "commonwealth")
            ar = a
    }
    if (ar == null)
        say("NOTE no general in the field for build_refused")
    else {
        let m = town(cap)
        local t = null
        for (local d = 3; d < 9 && t == null; ++d)
            for (local k = -d; k <= d && t == null; ++k)
                foreach (q in [[k, -d], [k, d]])
                    t = t ?? C.freeTile(::stratMap.findRegion(cap), m.tileX + q[0], m.tileY + q[1])
        ar.leader.relocate(t.x, t.y)
        let cb = CB.canBuild(ar.leader.army ?? ar)
        check("build_refused", !cb.ok && cb.reason == "a castle is rising here", $"{cb.prov} {cb.reason}")
    }

    // the town lost: the countdown waits
    C.S().due[cap].turn = now
    town(cap).changeOwner(slave, true)
    C.tick()
    check("paused_waits", C.castleOf(cap) == null && (cap in C.S().due))
    town(cap).changeOwner(cw(), true)
    let want = C.holderFor(cap, C.S()?.taken?[cap]).faction
    C.tick()
    let c = C.castleOf(cap)
    check("paused_rises", c != null && !(cap in C.S().due), $"{c?.name}")
    check("castle_facts", c?.level == 3 && c?.army?.unitCount == 16 && c?.owner?.name == want && C.S().prov?[cap]?.hq == X,
        $"lvl {c?.level} units {c?.army?.unitCount} owner {c?.owner?.name} want {want} hq {C.S().prov?[cap]?.hq}")
    check("before_fall", !S().regionFull(X) && L.list()[0].state == "enemy" && L.list()[0].holder != "", $"{L.list()[0].state} {L.list()[0].holder}")
    c.changeOwner(cw(), true)
    C.tick()
    S().applyHidden()
    check("after_fall", S().regionFull(X) && L.list()[0].state == "ours" && st.signed[X].rooted == true, $"{S().regionFull(X)} {L.list()[0].state} {st.signed[X].rooted}")
    let lines = @() require("ss63.annals").rows().filter(@(a) (a?.title ?? "") == "The Lithuanian Legion Takes Root").len()
    local n1 = -1
    try { n1 = lines() } catch (e) { say($"NOTE annals not read: {e}") }
    c.changeOwner(slave, true)
    let lost = L.list()[0].state
    C.tick()
    c.changeOwner(cw(), true)
    C.tick()
    local n2 = -1
    try { n2 = lines() } catch (_e) {}
    check("retaken", lost == "enemy" && L.list()[0].state == "ours" && n1 == 1 && n2 == 1, $"{lost} {L.list()[0].state} lines {n1} {n2}")

    // the capital has a castle already: the next province
    let Y = plainRegion([X])
    let capY = U.realms().byId[Y].capital
    makeWhole(Y)
    C.rise(capY, "slave").changeOwner(cw(), true)
    st.open = 1
    check("capital_busy", L.sign("scotland", Y) == null && C.headquartersOf(Y).state == "awaited" && C.headquartersOf(Y).prov != capY, $"{Y} {C.headquartersOf(Y).prov}")

    // no site in the rest of the region, but a castle of ours stands there: that one serves, the agreement stays
    let noSite = function(id) {
        C.test.noSites = true
        local rounds = 0
        while (C.headquartersOf(id).state == "awaited" && rounds < 30) {
            foreach (_p, d in C.S().due)
                d.turn = now
            C.tick()
            rounds++
        }
        C.test.noSites = false
        C.tick()
        return rounds
    }
    local open0 = st.open
    local rounds = noSite(Y)
    check("no_site_castle_serves", st.signed?[Y].rooted == true && st.open == open0 && C.headquartersOf(Y).state == "none", $"open {st.open} rounds {rounds} {C.headquartersOf(Y).state}")

    // a castle of the player's own being built in the last free province: wait for it
    L.release(Y)
    let rest = provs(Y).filter(@(p) C.castleOf(p) == null)
    foreach (p in rest)
        C.S().building[p] <- { name = "test", left = 3, level = 1, cost = 0, x = 0, y = 0, paused = false, phase = "test" }
    let stateOf = @(id) L.list().filter(@(e) e.regionId == id)?[0].state
    let rb = L.sign("scotland", Y)
    C.tick()
    check("building_waits", rb == null && stateOf(Y) == "building" && st.signed[Y].rooted == false, $"{rb} {stateOf(Y)}")
    foreach (p in rest)
        C.S().building.$rawdelete(p)
    C.tick()
    check("building_abandoned", C.headquartersOf(Y).state == "awaited", C.headquartersOf(Y).state)
    foreach (p, d in clone C.S().due)
        if (d?.region == Y)
            C.S().due.$rawdelete(p)
    L.release(Y)

    // no site anywhere and no castle: every province is tried, then the agreement comes back with a letter
    let W = plainRegion([X, Y])
    makeWhole(W)
    st.open = 1
    L.sign("scotland", W)
    open0 = st.open
    rounds = noSite(W)
    let title = $"No Ground for the {L.labelOf("scotland")} Legion"
    let told = require("ss63.annals").rows().filter(@(a) (a?.title ?? "") == title).len()
    check("no_site", !(W in st.signed) && st.open == open0 + 1 && C.headquartersOf(W).state == "none", $"open {st.open} rounds {rounds} {C.headquartersOf(W).state}")
    check("no_site_letter", told == 1, $"{told} of {title}")

    // who holds it: the faction the province was taken from, only while at war with it
    let plainProv = C.S().prov.keys().filter(@(p) require("ss63.castle_data").prov?[p] != null && require("ss63.castle_data").prov[p]?.zone == null)?[0]
    local foe = null
    local friend = null
    let war = ::Enum.DiplomaticRelation.war
    for (local k = 0; k < ::game.campaign().factionCount; ++k) {
        let f = ::game.campaign().factionByOrder(k)
        if (f == null || f.name == "commonwealth" || f.name == "slave" || f.status != 0 || ["tanarukk", "europa", "imperium", "rhudaur", "hell"].indexof(f.name) != null)
            continue
        if (::game.campaign().checkStance(war, cw(), f))
            foe = foe ?? f.name
        else
            friend = friend ?? f.name
    }
    let h1 = foe == null ? null : C.holderFor(plainProv, foe).faction
    let h2 = friend == null ? null : C.holderFor(plainProv, friend).faction
    check("holder_at_war", foe != null && h1 == foe, $"{plainProv} {foe} -> {h1}")
    check("holder_at_peace", friend != null && h2 == "slave", $"{plainProv} {friend} -> {h2}")

    // every province has one: no new castle
    let Z = Y
    foreach (p in provs(Z))
        if (C.castleOf(p) == null)
            C.rise(p, "slave").changeOwner(cw(), true)
    makeWhole(Z)
    st.open = 1
    let rz = L.sign("scotland", Z)
    let lz = L.list().filter(@(e) e.regionId == Z)
    check("all_busy", rz == null && C.headquartersOf(Z).state == "none" && lz.len() == 1 && lz[0].state == "ours", $"{rz} {C.headquartersOf(Z).state}")
    let other = provs(Z).filter(@(p) p != U.realms().byId[Z].capital)[0]
    town(other).changeOwner(slave, true)
    check("not_whole", stateOf(Z) == "waiting", stateOf(Z))
    town(other).changeOwner(cw(), true)

    // a countdown of an older save
    C.S().due["Aland_Province"] <- { turn = now + 3, from = "slave", tries = 0 }
    C.tick()
    check("old_countdown", !("Aland_Province" in C.S().due) && C.castleOf("Aland_Province") == null)
}

function testResearch() {
    let L = A()
    let R = require("ss63.research")
    let ID = "legion_agreement"
    let now = ::game.campaign().turnNumber
    ::persistent.research <- { steps = {}, offer = null, active = null, ledger = [] }
    let st = ::persistent.legionAgreements
    let rst = ::persistent.research
    let has = @() (R.view().offer?.cards ?? []).filter(@(c) c.id == ID).len() == 1
    st.signed = {}
    makeWhole(REG)
    makeWhole(REG2)
    let free = L.freeRegions().len()
    st.open = free             // every free region is spoken for
    R.offerNow()
    check("card_absent", free >= 2 && !has(), $"free {free} card {has()}")
    st.open = free - 1
    R.offerNow()
    let o = R.view().offer
    check("card_present", has() && o.cards.len() > 1 && o.cards.filter(@(c) c.id == ID)[0].agreement, $"{o?.cards.len()}")
    st.open = free             // the last free region went away meanwhile
    check("accept_stale", R.accept(ID) == false && rst.offer != null && rst.active == null)
    st.open = 0
    check("accept_ok", R.accept(ID) == true && rst.active?.endTurn == now + 5 && rst.offer == null
        && (::persistent?.prices.list ?? []).filter(@(x) x.owner == "research").len() == 0, $"{rst.active?.endTurn}")
    check("upcoming_name", R.upcoming()[0].title == "Foreign Legion Agreement completes", R.upcoming()[0].title)
    let a = R.view().active
    check("active_view", a.agreement && a.schoolName == "" && a.name == "Foreign Legion Agreement")
    R.complete()
    check("complete", L.openCount() == 1 && rst.active == null && rst.ledger.len() == 1 && rst.ledger[0].id == ID && rst.steps.len() == 0)
    R.offerNow()
    check("repeatable", has())
    let other = R.view().offer.cards.filter(@(c) c.id != ID)[0]
    let ok = R.accept(other.id)
    let charged = (::persistent?.prices.list ?? []).filter(@(x) x.owner == "research").len()
    let y = (rst.active?.endTurn ?? now) - now
    if (rst.active != null)
        R.complete()
    check("schools_unchanged", ok && (charged == 1 || y == 0) && rst.steps?[other.id] == 1
        && (::persistent?.prices.list ?? []).filter(@(x) x.owner == "research").len() == 0, $"{other.id} ok {ok} charged {charged} steps {rst.steps?[other.id]}")
}

let TESTS = [["agreements", testAgreements], ["castles", testCastles], ["research", testResearch]]
local ticks = 0
local at = -1
::events.on("campaignTick", function(...) {
    if (::game.campaign() == null || !U.mapUp() || at >= TESTS.len() || ++ticks < 200)
        return
    if (at < 0) {
        say($"turn {::game.campaign().turnNumber}")
        at = 0
    }
    let t = TESTS[at++]
    try {
        t[1]()
    }
    catch (e) {
        check(t[0], false, $"threw {e}")
    }
    if (at >= TESTS.len()) {
        say($"fails {fails}")
        say("=== DONE")
    }
})
