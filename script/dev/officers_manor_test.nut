// DEV TEST (2026-12-24): the Sejm's officers report to chosen manors. For a copy of a save with manors. OMAN PASS / FAIL / DONE.
let U = require("ss63.util")
let OF = require("ss63.officers")
let O = require("ss63.outposts")
let cw = U.factionNamed("commonwealth")
local bad = 0
let say = @(m) log($"OMAN {m}")
let check = function(tag, ok, info = "") { if (!ok) bad++; say($"{ok ? "PASS" : "FAIL"} {tag} {info}") }
let count = function() { local n = 0; foreach (g in require("ss63.service").generals()) ++n; return n }
let before = count()
require("ss63.sejm").grant("generals", 3, "polonus", {}, null)
let p = OF.pending()
check("six wait, none raised yet", p?.men.len() == 6 && count() == before)
check("every man has a first choice", p.men.findindex(@(m) m.at == null) == null, " ".join(p.men.map(@(m) $"{m.school}>{m.at}")))
let ms = OF.manors()
foreach (m in ms) say($"{m.shown} {m.prov} {m.school} units {m.units} room {m.room}")
let full = ms.findvalue(@(m) m.units >= 20)
if (full != null) check("a full manor is refused", OF.choose(0, full.name) != null, OF.choose(0, full.name))
check("a strange name is refused", OF.choose(0, "Nowhere") != null)
let roomy = ms.filter(@(m) m.units <= 10)
check("two to one manor", OF.choose(0, roomy[0].name) == null && OF.choose(1, roomy[0].name) == null)
check("one to another", OF.choose(2, roomy[1].name) == null)
check("one to a town", OF.choose(3, null) == null && p.men[3].at == null)
let want = p.men.map(@(m) m.at)
root.oman <- { want, before }
say($"DONE {bad} failed")
