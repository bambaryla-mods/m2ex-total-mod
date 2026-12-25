// DEV TEST (2026-12-18, plan outposts Task 8): the Sejm Muster needs a mustering ground. Throwaway campaign.
// Lines: OMUST PASS / FAIL / DONE.
let U = require("ss63.util")
let O = require("ss63.outposts")
let L = require("ss63.legions")
let SJ = require("ss63.sejm")
let B = require("ss63.castle_build")
let cw = U.factionNamed("commonwealth")
local bad = 0
let say = @(m) log($"OMUST {m}")
let check = function(tag, ok, info = "") { if (!ok) bad++; say($"{ok ? "PASS" : "FAIL"} {tag} {info}") }
const NONE = "The Commonwealth has no mustering grounds"
let reg = ::stratMap.findRegion("Thorn_Province")
let m = reg.settlement
let found = function(no, r0) {
    for (local rad = r0; rad < 24; ++rad) for (local x = m.tileX - rad; x <= m.tileX + rad; ++x) for (local y = m.tileY - rad; y <= m.tileY + rad; ++y) {
        let t = ::stratMap.tile(x, y)
        if (t == null || t.regionId != reg.index || B.badGround(x, y) || t.characterCount > 0) continue
        let s = cw.foundSettlement(x, y, $"Thorn_9{no}_muster", 0, false, true)
        if (s != null) { O.register(s, "muster", $"Ground {no}", "Thorn_Province"); return s }
    }
    return null
}
let st = L.state()
let keep = st.pending, queue = st.queue
st.pending = null
st.queue = []
// none
foreach (s in O.held("muster")) s.changeOwner(U.factionNamed("slave"), false)
check("no ground: the motion is refused", SJ.refusal("levy") == NONE && SJ.refusal("order") != NONE, $"{SJ.refusal("levy")}")
check("accept does not ask for a ground", SJ.blocked("levy") == null, $"{SJ.blocked("levy")}")
check("a plan without a ground says so", L.onSejmMuster(1, "polonus", { rank = 0 }) == null && L.canMuster() == NONE, $"{L.canMuster()}")
// one
let a = found(1, 5)
let p = st.pending
let tier = ["Militia", "Professional", "Elite"].findvalue(@(t) p.tpl[t] > 0)
let put = L.setCount(0, tier, "Infantry", 1)
check("one ground is chosen already", L.canMuster() == null, $"{put} {L.canMuster()}")
// two
let b = found(2, 12)
check("two grounds: the player chooses", L.canMuster() == "Choose a mustering ground", $"{L.canMuster()}")
check("grounds lists both", L.grounds().len() == 2)
check("no such ground", L.setGround("Thorn") != null)
check("chosen", L.setGround(b.name) == null && L.canMuster() == null, $"{L.canMuster()}")
// the chosen one is lost
b.changeOwner(U.factionNamed("slave"), false)
check("the chosen ground is lost: the other serves", L.canMuster() == null && L.groundOf(p).name == a.name, $"{L.canMuster()}")
check("and the plan stays", st.pending == p)
let before = {}
for (local i = 0; i < cw.armyCount; ++i) before[cw.army(i).index] <- true
let err = L.muster()
local far = 0, n = 0
for (local i = 0; i < cw.armyCount; ++i) {
    let x = cw.army(i)
    if (x.index in before) continue
    n++
    let dx = x.tileX - a.tileX, dy = x.tileY - a.tileY
    if (dx * dx + dy * dy > 72) far++
}
check("the legion gathers at the ground", err == null && n == 1 && far == 0, $"{err} {n} new, {far} far")
check("busy now", SJ.blocked("levy") != null && SJ.refusal("levy") == SJ.blocked("levy"))
// a king's plan asks for no ground
a.changeOwner(U.factionNamed("slave"), false)
st.pending = { king = "nobody", kingName = "x", school = "polonus", line = "Polonus", rank = 0, tpl = p.tpl, look = 1, turn = 0, ownTurn = true, starts = 0, tick = 0, stacks = [{ counts = {} }] }
check("a king's plan needs no ground", L.canMuster() == "The king is dead", L.canMuster())
st.pending = keep
st.queue = queue
say($"DONE {bad} failed")
