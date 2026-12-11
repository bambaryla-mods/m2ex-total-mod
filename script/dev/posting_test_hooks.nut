// DEV TEST (2026-12-10): new-general posting + the unsworn window's default line. Copy to script/ss63/dev_hooks.nut,
// launch with autoload_test.lua (claude_test.sav). Logs "POST ..." at error level, "POST DONE" at the end.
let U = require("ss63.util")
let A = require("ss63.allegiance")
let PO = require("ss63.posting")

function P(msg) { error($"POST {msg}\n") }
function nm(ch) { return ch == null ? "-" : $"{ch.record?.shortName}#{ch.index}" }

local ticks = 0
local stage = 0
local g = null, label = null, expect = null
::events.on("campaignTick", function(...) {
    ++ticks
    if (stage == 0 && ticks == 60) {
        stage = 1
        let f = U.factionNamed("commonwealth")
        for (local i = 0; i < f.characterCount && g == null; ++i) {
            let c = f.character(i)
            if (PO.postedFrom(c) != null)
                g = c
        }
        if (g == null) {
            P("FAIL no visitor general in a governed town")
            P("DONE")
            return
        }
        label = require("ss63.labels").ensureLabel(g.record)
        expect = PO.nearestOpen(g.settlement)
        P($"visitor {nm(g)} in {g.settlement.name} (gov {nm(g.settlement.governor)}), nearest open = {expect?.name}")
        ::persistent.allegiance.known.$rawdelete(label)
        A.detect()
        P($"queued: {label in ::persistent.posting.queue}")
    }
    else if (stage == 1 && ticks == 800) {
        stage = 2
        let ok = expect != null && expect.governor?.index == g.index
        P($"{ok ? "PASS" : "FAIL"} posting: {nm(g)} governor of {expect?.name}: {nm(expect?.governor)}; queue left {::persistent.posting.queue.len()}")
        P($"bodyguard army {g.bodyguard?.army?.index} town army {expect?.army?.index}")
        // the window's default line
        let B = require("ss63.bodyguards")
        let f = U.factionNamed("commonwealth")
        local unsworn = null
        local unswornDiff = false
        for (local i = 0; i < f.characterCount; ++i) {
            let c = f.character(i)
            if (c == null || !c.isGeneral() || c.bodyguard == null)
                continue
            let prov = ::stratMap.region(c.regionId)?.name
            P($"line {nm(c)} in {prov}: sworn={A.allegianceOf(c.record)} default={B.buildModel(c, null).line}")
            let here = ::stratMap.region(c.regionId)?.name
            let S0 = require("ss63.schools")
            let sch = S0.schoolOf(here) ?? S0.regionSchool(S0.regionIdOf(here))
            let own = A.allegianceOf(c.record)
            let ownSchool = own == null ? null : require("ss63.bodyguard_lines").allegiances[own].school
            if (c.index != g.index && sch != null && (unsworn == null || (sch != ownSchool && unswornDiff == false))) {
                unsworn = c
                unswornDiff = sch != ownSchool
            }
        }
        // make one general unsworn and check again
        foreach (t in ["Polonus_Schooling", "Roman_Schooling", "British_Schooling", "Burger_Schooling", "Apostate", "Hunter_of_the_Dark"])
            if ((unsworn.record.traitLevel(t) ?? 0) > 0)
                unsworn.record.removeTrait(t)
        let prov = ::stratMap.region(unsworn.regionId)?.name
        let S = require("ss63.schools")
        P($"unsworn {nm(unsworn)} in {prov}: school={S.schoolOf(prov)} pending={S.pendingOf(prov)} region={S.regionSchool(S.regionIdOf(prov))} sworn={A.allegianceOf(unsworn.record)} default={B.buildModel(unsworn, null).line}")
        B.openFor(require("ss63.labels").ensureLabel(unsworn.record))
        P("window open")
    }
    else if (stage == 2 && ticks == 900) {
        stage = 3
        P("DONE")
    }
})
