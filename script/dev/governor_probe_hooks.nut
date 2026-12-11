// DEV PROBE (2026-12-10, new-general placement). Copy to script/ss63/dev_hooks.nut, launch with autoload_test.lua.
// How does a general inside a governed town get into an ungoverned one, with his bodyguard, as its governor?
// Logs "GOVP ..." at error level, "GOVP DONE" at the end.
let U = require("ss63.util")

function P(msg) { error($"GOVP {msg}\n") }

function nm(ch) { return ch == null ? "-" : $"{ch.record?.shortName}#{ch.index}" }

function town(s) {
    let kids = []
    for (local i = 0; i < (s.characterCount ?? 0); ++i) {
        let c = s.character(i)
        if (c != null && c.isGeneral())
            kids.append(nm(c))
    }
    return $"{s.name} gov={nm(s.governor)} chars=[{", ".join(kids)}] garrison={s.army?.unitCount ?? 0} siege={s.siegeCount}"
}

function report(tag, g, src, dst) {
    P($"{tag}: g={nm(g)} in={g.settlement?.name ?? "-"} at=({g.x},{g.y}) bgArmy={g.bodyguard?.army?.index ?? "-"} gArmy={g.army?.index ?? "-"} bg={g.bodyguard?.type?.name ?? "-"}")
    P($"{tag}: src {town(src)} armyIdx={src.army?.index ?? "-"}")
    P($"{tag}: dst {town(dst)} armyIdx={dst.army?.index ?? "-"}")
}

local ticks = 0
local stage = 0
local g = null, src = null, dst = null
::events.on("campaignTick", function(...) {
    ++ticks
    if (stage == 0 && ticks == 60) {
        stage = 1
        let f = U.factionNamed("commonwealth")
        let ungov = []
        for (local i = 0; i < f.settlementCount; ++i) {
            let s = f.settlement(i)
            P($"town {town(s)} minor={s.isMinorSettlement}")
            if (s.governor == null && (s.siegeCount ?? 0) == 0)
                ungov.append(s)
            if (src == null && s.governor != null)
                for (local k = 0; k < s.characterCount; ++k) {
                    let c = s.character(k)
                    if (c != null && c.isGeneral() && c.bodyguard != null && c.index != s.governor.index) {
                        src = s
                        g = c
                    }
                }
        }
        P($"ungoverned: {ungov.len()}  source: {src?.name ?? "-"} g={nm(g)}")
        if (g == null || ungov.len() == 0) {
            P("nothing to probe")
            P("DONE")
            return
        }
        dst = ungov[0]
        report("before", g, src, dst)
        let f2 = g.faction
        let a = f2.splitArmy([g.bodyguard], src.tileX, src.tileY + 1)
        P($"split -> {a?.index ?? "null"} leader={nm(a?.leader)} units={a?.unitCount}")
        report("after split", g, src, dst)
    }
    else if (stage == 1 && ticks == 150) {
        report("split settled", g, src, dst)
        P($"relocate -> {g.relocate(dst.tileX, dst.tileY + 1)}")
        report("after relocate", g, src, dst)
        P($"mp={g.movementPoints} canMove={g.canMove()}")
        P($"moveTo -> {g.moveTo(dst.tileX, dst.tileY)}")
        stage = 3
    }
    else if (stage == 3 && ticks == 152) {
        stage = 1
        P($"moveTo(2) -> {g.moveTo(dst.tileX, dst.tileY)}")
    }
    else if (stage == 1 && ticks == 300) {
        stage = 2
        report("after wait", g, src, dst)
        if (g.settlement?.index == dst.index && dst.governor?.index != g.index) {
            dst.governor = g
            P("appointed by script")
            report("after appoint", g, src, dst)
        }
        P("DONE")
    }
})
