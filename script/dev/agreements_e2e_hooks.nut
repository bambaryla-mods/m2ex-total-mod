// DEV E2E (2026-12-14, plan 2026-12-14-foreign-legion-agreements Task 7): the whole loop over real end turns on
// saves/claude_agreements_test.sav (a copy of a Quicksave). Copy to script/ss63/dev_hooks.nut to run, delete after.
// Krakow's region kept whole -> the natural offer on a turn divisible by 10 -> accept -> 5 turns -> sign Lithuania -> the
// castle rises within 6 turns -> taken by script -> one turn later its recruitment lists Lithuanians.
// On a losing front the towns fall in every AI turn and the list is rightly empty: agreements_probe_hooks.nut fills the garrisons.
let U = require("ss63.util")
let L = require("ss63.legion_agreements")
let C = require("ss63.castles")
let R = require("ss63.research")
let S = require("ss63.schools")

const REG = "Krakow"
const ID = "legion_agreement"
let P = { step = "start", ticks = 0, turn = -1, signed = -1, before = {}, log = {} }

let say = @(m) error($"AGR: {m}\n")
let check = @(n, ok, d = "") say($"{ok ? "PASS" : "FAIL"} {n} {d}")
let cw = @() U.factionNamed("commonwealth")
let town = @(p) ::stratMap.findRegion(p).settlement

function keepWhole() {    // the AI's conquests undone, so only our own code is under test
    foreach (p in U.realms().byId[REG].provinces) {
        if (town(p).owner?.name != "commonwealth")
            town(p).changeOwner(cw(), true)
        ::persistent.schools.prov[p] <- { s = "polonus", done = true }
    }
    ::persistent.schools.assigned[REG] <- { s = "polonus", turn = 0 }
    let hq = C.headquartersOf(REG)
    foreach (c in C.castlesIn(REG))
        if (c.prov != hq.prov && c.s.owner?.name != "commonwealth")
            c.s.changeOwner(cw(), true)
    S.applyHidden()
}

function recruits(s) {
    let out = []
    for (local i = 0; i < 120; ++i) {
        let o = s?.recruitmentOption(i)
        if (o == null)
            break
        out.append(o?.unitType?.name ?? "?")
    }
    return out
}

let lith = @(s) recruits(s).filter(@(n) n.indexof("Lithuanian") != null)

function endTurn() {
    let SC = require("ss63.school_choice")
    for (local i = 0; i < 8; ++i) {
        let rid = SC.current.get()
        if (rid == null)
            break
        S.choose(rid, "polonus", true)
        SC.current.set(null)
    }
    try { require("ss63.map_overlays").mapOn.set(false) } catch (_e) {}
    try { require("ss63.research_window").closeWindow() } catch (_e) {}
    try { ::ui.events.clear() } catch (_e) {}
    return ::ui.endTurn()
}

function turnWork(now) {
    keepWhole()
    if (P.step == "start") {
        P.before = clone C.S().prov
        ::persistent.legionAgreements <- { open = 0, signed = {} }
        ::persistent.research.active = null
        ::persistent.research.offer = null
        P.step = "offer"
    }
    else if (P.step == "offer" && R.view().offer != null) {
        let has = R.view().offer.cards.filter(@(c) c.id == ID).len() == 1
        check("offer_natural", now % 10 == 0 && has, $"turn {now}")
        check("accept", R.accept(ID))
        P.step = "research"
    }
    else if (P.step == "research" && L.openCount() > 0) {
        check("done_in_5", now % 10 == 5, $"turn {now}")
        say($"save open -> {::game.save("claude_agr_open")}")
        P.step = "sign"
    }
    else if (P.step == "sign") {
        let r = L.sign("lithuania", REG)
        check("signed", r == null && C.headquartersOf(REG).state == "awaited", $"{r} {C.headquartersOf(REG).prov}")
        P.signed = now
        say($"save countdown -> {::game.save("claude_agr_countdown")}")
        P.step = "rise"
    }
    else if (P.step == "rise" && C.headquartersOf(REG).state == "risen") {
        let s = C.headquartersOf(REG).s
        check("rose_in_6", now - P.signed >= 1 && now - P.signed <= 6, $"{now - P.signed} turns, {s.name} held by {s.owner?.name}, {s.army?.unitCount} units")
        check("none_before_fall", s.owner?.name != "commonwealth" && lith(s).len() == 0, ",".join(lith(s)))
        s.changeOwner(cw(), true)
        P.step = "taken"
    }
    else if (P.step == "taken") {
        let s = C.headquartersOf(REG).s
        if (s.owner?.name != "commonwealth") {
            say("castle lost to the AI again, handed back")
            s.changeOwner(cw(), true)
            return true
        }
        let l = lith(s)
        check("recruits_after", l.indexof("Lithuanian Medium Halberds") != null && l.indexof("Lithuanian Pikes") != null, ",".join(l))
        check("state_ours", L.list().len() == 1 && L.list()[0].state == "ours" && L.P().signed[REG].rooted)
        let extra = C.S().prov.keys().filter(@(p) !(p in P.before) && C.S().prov[p]?.hq == null && !(C.S().prov[p]?.built ?? false))
        check("no_other_castles", extra.len() == 0, ",".join(extra))
        check("home_silent", lith(C.castleOf("Vilnius2_Province")).len() == 0 && !::stratMap.findRegion("Vilnius2_Province").hasHiddenResource("prot_lithuania"))
        return false
    }
    return true
}

::events.on("campaignTick", function(...) {
    let c = ::game.campaign()
    if (P.step == "done" || c == null || !U.mapUp())
        return
    ++P.ticks
    if (c.currentFaction?.id != ::game.localFaction()?.id || P.ticks < 250)
        return
    if (c.turnNumber == P.turn) {
        if (P.ticks % 400 == 0 && ::ui.canEndTurn())
            endTurn()
        return
    }
    if (!::ui.canEndTurn())
        return
    P.turn = c.turnNumber
    P.ticks = 100
    try {
        if (turnWork(P.turn)) {
            say($"turn {P.turn} step {P.step} endTurn -> {endTurn()}")
            return
        }
    }
    catch (e) { say($"FAIL threw {e} at {P.step}") }
    P.step = "done"
    say("=== DONE")
})
