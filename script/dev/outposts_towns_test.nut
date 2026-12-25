// DEV TEST (2026-12-19, plan outposts Task 9): the scripts that look for a town pass open outposts over. Throwaway campaign.
// Not before outposts_found_test.nut in one campaign (its foundry would be counted there). Lines: OTOWN PASS / FAIL / DONE.
let U = require("ss63.util")
let O = require("ss63.outposts")
let B = require("ss63.castle_build")
let cw = U.factionNamed("commonwealth")
local bad = 0
let say = @(m) log($"OTOWN {m}")
let check = function(tag, ok, info = "") { if (!ok) bad++; say($"{ok ? "PASS" : "FAIL"} {tag} {info}") }
let reg = ::stratMap.findRegion("Thorn_Province")
let m = reg.settlement
let towns0 = U.towns(cw)
let prov0 = require("ss63.reigns").snapshot(cw)
local s = null
for (local rad = 6; rad < 24 && s == null; ++rad) for (local x = m.tileX - rad; x <= m.tileX + rad && s == null; ++x) for (local y = m.tileY - rad; y <= m.tileY + rad && s == null; ++y) {
    let t = ::stratMap.tile(x, y)
    if (t == null || t.regionId != reg.index || B.badGround(x, y) || t.characterCount > 0) continue
    s = cw.foundSettlement(x, y, "Thorn_95_foundry", 0, false, true)
}
O.register(s, "foundry", "Test Foundry", "Thorn_Province")
check("the foundry stands and is open", O.isOpen(s), s.name)
check("a castle or town is not", !O.isOpen(m))

let from = { index = -1, tileX = s.tileX, tileY = s.tileY }
let no = require("ss63.posting").nearestOpen(from)
check("posting.nearestOpen", no?.name != s.name, no?.name)
check("reigns.crownSeats", require("ss63.reigns").crownSeats().findvalue(@(e) (e?.name ?? e) == s.name) == null)
let near = require("ss63.reward_units").townsByDistance(cw, s.tileX, s.tileY)
check("reward_units.townsByDistance", near.len() > 0 && near.findvalue(@(e) e.name == s.name) == null, near[0].name)
let fake = { capital = s, settlementCount = cw.settlementCount, settlement = @(i) cw.settlement(i) }
check("sejm.levyTile", require("ss63.sejm").levyTile(fake, null)?.name != s.name)
check("taint.hostRoll", require("ss63.taint").hostRoll(s.name) == null)
let p1 = require("ss63.reigns").snapshot(cw)
check("the reign record", p1.prov == prov0.prov && p1.pop == prov0.pop, $"{prov0.prov} -> {p1.prov}")

check("fort recruits from a town", require("ss63.fort_recruit").nearestSettlement(s.tileX, s.tileY)?.name != s.name)
check("towns counted without outposts", towns0 > 0 && U.towns(cw) == towns0, $"{towns0} of {cw.settlementCount}")
let hits = require("ss63.scars").hits
hits().$rawdelete(reg.name)
require("ss63.scars").noteHit(s, "sack")
check("a sacked outpost does not scar the province", !(reg.name in hits()))
require("ss63.scars").noteHit(m, "sack")
check("a sacked town does", hits()?[reg.name] == "sack")
hits().$rawdelete(reg.name)
// an evil faction takes it: no ruins in a province whose town still stands
let SC = require("ss63.scars")
let evil = U.factionNamed("papal_states")
s.changeOwner(evil, false)
check("no ruin from a taken outpost", !SC.onEvilTaken(s, evil) && SC.ruinOf(reg.name) == null && O.siteOf(s)?.kind == "foundry", $"{SC.ruinOf(reg.name)}")
say($"DONE {bad} failed")
