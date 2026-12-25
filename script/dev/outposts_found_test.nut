// DEV TEST (2026-12-18, plan outposts Task 4): kinds, names and founding. Throwaway campaign only (new game, turn 1).
// A snippet: log(msg) is given (script/dev/drive). Lines: OFOUND PASS / FAIL / DONE.
let U = require("ss63.util")
let R = require("ss63.outpost_rules")
let O = require("ss63.outposts")
let C = require("ss63.castles")
let B = require("ss63.castle_build")
let cw = U.factionNamed("commonwealth")
const PROV = "Thorn_Province"
let reg = ::stratMap.findRegion(PROV)
local bad = 0
let say = @(m) log($"OFOUND {m}")
let check = function(tag, ok, info = "") { if (!ok) bad++; say($"{ok ? "PASS" : "FAIL"} {tag} {info}") }

// rules
check("prices", R.cost("village", true) == 2500 && R.cost("fortress", false) == 2500 && R.cost("fortress", true) == 5000)
let N = require("ss63.outpost_names")
let first = @(k) N.proposals(k, PROV)[0]
let isOne = @(name, words) words.findindex(@(w) name.indexof($"{w} ") == 0) != null
check("default names", N.places(PROV).indexof(first("village")) != null && isOne(first("fortress"), ["Twierdza", "Forteca", "Zamek", "Kamieniec"])
    && isOne(first("foundry"), ["Huta", "Odlewnia"]) && N.hasWord(first("foundry"), first("village")), first("fortress"))
check("whole words only", N.hasWord("Huta Mir II", "Mir") && !N.hasWord("Huta Mirów", "Mir"))
check("clean name", R.cleanName("  Żabi {Róg}\n ") == "Żabi Róg", R.cleanName("  Żabi {Róg}\n "))
check("clean empty", R.cleanName("") == "" && R.cleanName(" \t{} ") == "")
local long = ""
for (local i = 0; i < 50; ++i) long += "ż"
check("clean long", R.cleanName(long).len() == 80 && R.cleanName(long) == long.slice(0, 80), $"{R.cleanName(long).len()} bytes")
check("seven kinds", R.KINDS.len() == 7 && R.kindOf("inn").first == "i_brothel" && R.kindOf("manor").first == "m_hamlet" && R.kindOf("village").first == null)

// seven generals, each on his own ground
let gens = []
for (local i = 0; i < cw.armyCount && gens.len() < 8; ++i) { let ch = cw.army(i)?.leader; if (ch != null && !(cw.army(i).isNavy ?? false) && ch.settlement == null && ch.fort == null) gens.append(ch) }
let m = reg.settlement
let used = []
let spot = function() {
    for (local rad = 4; rad < 24; ++rad) for (local x = m.tileX - rad; x <= m.tileX + rad; ++x) for (local y = m.tileY - rad; y <= m.tileY + rad; ++y) {
        let t = ::stratMap.tile(x, y)
        if (t == null || t.regionId != reg.index || B.badGround(x, y) || t.characterCount > 0 || t.hasRoad) continue
        if (used.findindex(@(u) (u[0] - x) * (u[0] - x) + (u[1] - y) * (u[1] - y) < 25) != null) continue
        used.append([x, y])
        return t
    }
    return null
}
// extra generals where the faction has too few
while (gens.len() < 7) {
    let t = spot()
    let a = require("ss63.spawn").spawnNear(cw, t.x, t.y, "Volunteer Infantry BG", { name = "Jan", lastName = "Nowak", label = $"ofound_{gens.len()}", age = 30, exp = 9,      // 10 points: enough to build (2026-12-24)
        radius = 3, family = true, type = ::Enum.CharacterType.namedCharacter })
    let ch = a?.leader
    if (ch == null) break
    gens.append(ch)
}
local i = 0
let orders = function() {
    say($"{gens.len()} generals")
    cw.money = 200000
    foreach (k in R.KINDS) {
        if (i >= gens.len()) break
        let g = gens[i++]
        let t = spot()
        g.relocate(t.x, t.y)
        let before = cw.money
        let typed = k.id == "muster" ? "" : $"Test {k.id}"
        let o = B.order(g.army, k.id, typed)
        check($"order {k.id}", o.ok && before - cw.money == R.cost(k.id, require("ss63.castle_data").prov[PROV].capital), $"{o.reason} paid {before - cw.money}")
    }
    let works = B.buildsList()
    check("works carry kind and name", works.len() == i && works.findindex(@(w) w.kind == "village" && w.title == "Test village") != null, $"{works.len()}")
    check("an open work blocks no headquarters", !C.buildingIn("nowhere"))
}
local ticks = 0
local done = false
::events.on("campaignTick", function(...) {
    // all in one frame crashed the engine's event queue (2026-12-18): spawn, order and swap each get their own ticks
    if (done) return
    if (++ticks == 60) return orders()
    if (ticks == 180) { foreach (_, b in C.S().building) b.left = 1; return B.pass() }
    if (ticks % 300 == 0) ::ui.events.closeCurrent()
    if (ticks < 200 || (ticks < 4000 && C.S().building.len() > 0)) return
    done = true
    try {
        local n = 0
        for (local j = 1; j < reg.settlementCount; ++j) {
            let s = reg.settlementAt(j)
            let x = O.siteOf(s)
            if (x == null) { check($"site {s.name}", false); continue }
            n++
            let k = R.kindOf(x.kind)
            let open = x.kind != "fortress"
            let has = @(l) s.hasBuildingLevel(l, false)
            check($"{x.kind} stands", O.isOpen(s) == open && C.isCastle(s) != open && (open ? s.level == 0 && s.fortificationLevel < 0 : s.level >= 1), $"{s.name} '{s.displayName}' L{s.level} wall {s.fortificationLevel}")
            check($"{x.kind} buildings", open ? has("open_outpost") && has(k.marker) && (k.first == null || has(k.first)) : s.buildingOfChain("castle_keep") != null)
            check($"{x.kind} name", s.displayName == x.shown && (x.kind == "muster" ? isOne(x.shown, ["Obóz", "Fort"]) : x.shown == $"Test {x.kind}"), $"'{s.displayName}' {x.shown}")
        }
        check("all stand", n == i, $"{n}/{i}")
        require("ss63.city_names").refresh()
        local same = true
        for (local j = 1; j < reg.settlementCount; ++j) if (reg.settlementAt(j).displayName != O.siteOf(reg.settlementAt(j))?.shown) same = false
        check("names survive the name pass", same)
        check("only the fortress is a castle", C.castlesOf(PROV).len() == 1)
        check("held by kind", O.held("village").len() == 1 && O.held("fortress").len() == 1 && O.held("muster").len() == 1)
        check("a second muster gets its own name", first("muster") != O.held("muster")[0].displayName, first("muster"))
    }
    catch (e) check("threw", false, e)
    say($"DONE {bad} failed")
})
