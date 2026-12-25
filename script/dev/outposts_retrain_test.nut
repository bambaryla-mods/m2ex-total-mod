// DEV TEST (2026-12-18, plan outposts Task 7): retrain-only pools of the monastery and the mustering grounds. Any campaign.
// (That a damaged unit really retrains and keeps its name was seen in the game, probes P3/P4.) Lines: ORETR PASS / FAIL / DONE.
let RT = require("ss63.outpost_retrain")
let RL = require("ss63.legion_rules")
let D = require("ss63.orders_data")
local bad = 0
let say = @(m) log($"ORETR {m}")
let check = function(tag, ok, info = "") { if (!ok) bad++; say($"{ok ? "PASS" : "FAIL"} {tag} {info}") }
say($"first install added {RT.install()}")
let pools = function(chain) {
    let lv = ::buildings.level(::buildings.byName(chain), 0)
    let out = { units = {}, only = true, n = 0 }
    for (local i = 0; i < ::buildings.capabilityCount(lv, 1); ++i) {
        let p = ::buildings.capability(lv, 1, i)
        out.n++
        out.units[::units.at(::buildings.capabilityPayload(p)).name] <- true
        if (!::buildings.capabilityRetrainOnly(p)) out.only = false
    }
    return out
}
let m = pools("outpost_monastery"), g = pools("outpost_muster")
let orders = {}
foreach (o in D.ORDERS) foreach (u in o.units) orders[u] <- true
foreach (u in require("ss63.chronicle_data").WISH_UNITS) orders[u] <- true      // the Oathkeepers (2026-12-24)
check("monastery: every order unit once", m.n == orders.len() && orders.filter(@(_, u) !(u in m.units)).len() == 0, $"{m.n} / {orders.len()}")
check("muster: the 108 legion types once", g.n == 108 && g.units.filter(@(_, u) !RL.isLegionType(u)).len() == 0, $"{g.n}")
check("retrain only", m.only && g.only)
check("again adds nothing", RT.install() == 0)
check("no doubles in the village either", pools("outpost_village").units.len() == pools("outpost_village").n)
say($"DONE {bad} failed")
