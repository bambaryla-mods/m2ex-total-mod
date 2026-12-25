// DEV TEST (2026-12-24): an army's points decide how long it builds, and it is pinned meanwhile. Copy of a save. BPT PASS / FAIL.
let U = require("ss63.util")
let R = require("ss63.outpost_rules")
let B = require("ss63.castle_build")
let Sc = require("ss63.scars")
let cw = U.factionNamed("commonwealth")
local bad = 0
let say = @(m) log($"BPT {m}")
let check = function(tag, ok, info = "") { if (!ok) bad++; say($"{ok ? "PASS" : "FAIL"} {tag} {info}") }
check("turns", ",".join([9, 10, 14, 15, 20, 25, 30, 90].map(@(p) R.workTurns(p))) == "0,5,5,4,3,2,1,1")
local pick = null
foreach (g in require("ss63.service").generals()) {
    let a = g.ch.bodyguard?.army
    if (a == null || g.ch.settlement != null || g.ch.fort != null || a.unitCount < 5) continue
    let c = B.canBuild(a, "village")
    if (c.ok || c.reason.indexof("too weak") != null) { pick = a; break }
}
let xp = []
for (local i = 0; i < pick.unitCount; ++i) { xp.append(pick.unit(i).experience); pick.unit(i).experience = 0 }
let n = pick.unitCount
let c0 = B.canBuild(pick, "village")
check("points = units without chevrons", c0.points == n && c0.points == Sc.armyPoints(pick) && c0.turns == R.workTurns(n), $"{n} units, {c0.points} points, {c0.turns} turns, '{c0.reason}'")
pick.unit(1).experience = 9
check("a full unit counts ten", B.canBuild(pick, "village").points == n + 9)
let weak = require("ss63.spawn").spawnNear(cw, pick.tileX + 4, pick.tileY, "Volunteer Infantry BG", { name = "Jan", lastName = "Nowak", label = "bpt_weak", age = 30, radius = 5, type = ::Enum.CharacterType.namedCharacter })
let cwk = B.canBuild(weak, "village")
check("one fresh unit is too weak", !cwk.ok && (cwk.reason.indexof("too weak") != null || cwk.reason == "bad ground"), cwk.reason)
check("and its order is refused", !B.order(weak, "village", "x").ok)
pick.unit(1).experience = 0
local need = 30 - n                // one-turn works
for (local i = 0; i < n && need > 0; ++i) { let v = need > 9 ? 9 : need; pick.unit(i).experience = v; need -= v }
root.bpt <- { ch = pick.leader, x = pick.tileX, y = pick.tileY, n }
let c1 = B.canBuild(pick, "village")
let o = B.order(pick, "village", "Test Works")
let b = B.buildsList().findvalue(@(w) w.title == "Test Works")
check("30 points: one turn", o.ok && c1.points >= 30 && b?.left == 1, $"{c1.points} points, left {b?.left} {o.reason}")
let fa = root.bpt.ch.fort?.army ?? root.bpt.ch.bodyguard.army
local moving = 0
for (local i = 0; i < fa.unitCount; ++i) if ((fa.unit(i).movePoints ?? 0) > 0) moving++
check("general and every unit pinned", moving == 0 && root.bpt.ch.movementPoints <= 0.01, $"{moving} of {fa.unitCount} can move, general {root.bpt.ch.movementPoints}")
say($"DONE {bad} failed")
