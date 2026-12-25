// DEV TEST (2026-12-25): the King's Oath and the Free World (kings_oath.nut, free_world.nut). Throwaway campaign as the
// Commonwealth. Each function is one step, a few seconds apart (armies and crownings wait for a safe tick):
//   rules, setup, elect, crown, kept, kept2, broken, death, world, world2. Lines: OATH PASS / FAIL / DONE.
let U = require("ss63.util")
let L = require("ss63.kings_oath_rules")
let K = require("ss63.kings_oath")
let F = require("ss63.free_world")
let R = require("ss63.reigns")
let D = require("ss63.chronicle_data")
let A = require("ss63.annals")
let log = @(s) error($"{s}\n")
local bad = 0
let check = function(tag, ok, info = "") { if (!ok) bad++; log($"OATH {ok ? "PASS" : "FAIL"} {tag} {info}") }
let cw = @() U.factionNamed("commonwealth")
let done = function(what) { log($"OATH DONE {what}: {bad} failed"); let b = bad; bad = 0; return b }
let of = @(kind, region = "", name = "") { kind, region, name }
let take = @(p, f) ::stratMap.findRegion(p).settlement.changeOwner(f, false)
let armies = function() {
    let out = []
    let f = cw()
    for (local i = 0; i < f.armyCount; ++i)
        if ((f.army(i)?.leader?.record?.label ?? "").startswith("ss63_oath_"))
            out.append(f.army(i))
    return out
}
let last = @(kind) A.rows().filter(@(r) r.kind == kind).slice(-1)?[0]
let memo = {}

function rules() {
    let lands = ["a", "b", "c", "d"].map(@(x) { id = x, name = x.toupper() })
    let ctx = { regions = lands, free = {}, dark = true }
    let seats = ["polonus", "romanus", "britonus", "burgher"]
    let twice = function(t) {
        let v = t.values().filter(@(o) o != null)
        foreach (i, a in v) foreach (b in v.slice(i + 1)) if (L.same(a, b)) return true
        return false
    }
    local ok = true
    let first = {}
    for (local i = 0; i < 200; ++i) {
        let t = L.deal(ctx, seats, {}, $"{i}")
        let kinds = {}
        foreach (_s, o in t) kinds[o.kind] <- true
        if (kinds.len() != 4 || twice(t) || t.values().findindex(@(o) o.kind == "liberate" && o.region != "a") != null) ok = false
        first[L.deal(ctx, ["polonus"], {}, $"{i}").polonus.kind] <- true
    }
    check("four men, four kinds, the nearest region", ok)
    check("a lone candidate can bring any kind", first.len() == 4, $"{first.len()}")
    let few = L.deal({ regions = lands, free = {}, dark = false }, seats, {}, "x")
    check("no dark near: two regions", !twice(few) && few.values().filter(@(o) o.kind == "liberate").len() == 2)
    let none = L.deal({ regions = [], free = {}, dark = false }, seats, {}, "x")
    check("nothing left to swear", !twice(none) && none.values().filter(@(o) o == null).len() == 2)
    let old = L.deal(ctx, seats, {}, "y")
    let same = L.deal(ctx, seats, old, "z")
    check("a seat keeps its oath", seats.findindex(@(s) !L.same(old[s], same[s])) == null)
    let anew = L.deal(ctx.__merge({ free = { a = true } }), seats, old, "z")
    let s = seats.findvalue(@(q) old[q].kind == "liberate")
    check("a freed region gives way", anew[s].region == "b" && !twice(anew) && seats.findindex(@(q) q != s && !L.same(old[q], anew[q])) == null)
    check("at his death", L.atDeath("liberate", 50) == "broken" && L.atDeath("dark", 50) == "broken" && L.atDeath("peace", 9) == "void"
        && L.atDeath("peace", 10) == "kept" && L.atDeath("yield", 9) == "void" && L.atDeath("yield", 10) == "kept")
    let kings = F.kingsOf({ a = { king = "X", label = "x" }, b = { king = "", label = "" }, c = { king = "Y", label = "y1" }, d = { king = "Y", label = "y1" }, e = { king = "Y", label = "y2" } })
    check("the kings who freed the world, two of one name", kings.len() == 3 && kings[0][0] == "Y" && kings[0][1] == 2)
    return done("rules")
}

// the world the rules get, checked against the map; the start gives no milestones
function setup() {
    let w = K.world()
    let mine = U.ownedProvinces(cw())
    local ok = true
    foreach (r in w.regions) {
        let lacks = U.realms().byId[r.id].provinces.filter(@(p) !(p in mine)).len()
        if (lacks < 1 || lacks > 4) ok = false
    }
    check("regions on offer lack one to four", ok && w.regions.len() > 0, ", ".join(w.regions.map(@(r) $"{r.name} {r.d}")))
    check("nothing freed on the first turn", last("free") == null && ::persistent.freeWorld.turn0 == ::game.campaign().turnNumber, $"{::persistent.freeWorld.freed.len()} at the start")
    ::persistent.freeWorld.turn0 = 999      // from here the milestones count
    // two schools stand
    let Sc = require("ss63.schools")
    let P = mine.keys()
    P.sort()
    foreach (i, p in P) ::persistent.schools.prov[p] <- { s = i % 2 ? "romanus" : "polonus", done = true, left = 0, native = false }
    log($"OATH stats {", ".join(Sc.stats().done.keys())}")
    return done("setup")
}

function elect() {
    memo.king <- cw().leader.label
    cw().leader.character.kill()
    return done("elect")
}

// the Sejm sits: oaths dealt, then the man of `kind` (or the first) is made the only choice and crowned
function crown(oath) {
    let p = R.all().pending
    check("the Sejm sits", p != null)
    if (p == null) return done("crown")
    check("every seat has an oath", p.cands.findindex(@(c) !(c.school in p.oaths)) == null, ", ".join(p.cands.map(@(c) $"{c.name}: {L.clause(p.oaths[c.school])}")))
    // the crowning is put off and his region is freed meanwhile: he swears another
    let s0 = p.cands[0].school
    let had = p.oaths[s0]
    p.drawn <- 0
    p.oaths[s0] = of("liberate", ::persistent.freeWorld.freed.keys()?[0] ?? "", "Freed")
    R.dealOaths()
    let free1 = ::persistent.freeWorld.freed.len() > 0
    check("a freed region is not sworn", !free1 || p.oaths[s0].name != "Freed", free1 ? L.clause(p.oaths[s0]) : "(no free region yet)")
    p.oaths[s0] = oath ?? had
    p.session = D.SESSIONS
    p.drawn <- 0
    memo.school <- p.cands[0].school
    R.electionTick()
    return done("crown")
}

function sworn(kind) {
    let o = K.view().cur
    check($"the king swore {kind}", o?.kind == kind && o.king == R.all().cur.label && o.school == memo.school, o == null ? "nothing" : $"{o.kingName} {L.clause(o)}; {K.progress(o)}")
    let r = A.rows().filter(@(x) x.kind == "reign").slice(-1)[0]
    check("the coronation says so", r.body.indexof("he swore") != null, r.body.slice(-80))
    return done("sworn")
}

// every missing province of the sworn region is taken
function kept() {
    let o = K.view().cur
    memo.had <- armies().len()
    ::persistent.freeWorld.freed.clear()
    foreach (p in U.realms().byId[o.region].provinces)
        if (::stratMap.findRegion(p).faction?.name != "commonwealth") take(p, cw())
    K.look()
    F.look()
    check("kept at once", K.view().cur.result == "kept")
    check("a line in the Chronicle", last("oath")?.d.k == 1 && last("free") != null, $"{last("free")?.title}: {last("free")?.body}")
    K.look()
    check("only once", K.view().owed + armies().len() - memo.had == 1)
    return done("kept")
}

function army() {
    let a = armies()
    check("one army of 20 came", a.len() - memo.had == 1 && K.view().owed == 0 && a.top().unitCount == 20, $"{a.len()} {a?.top().unitCount}")
    let units = {}
    for (local i = 0; i < a.top().unitCount; ++i) units[a.top().unit(i).type.name] <- true
    let r = a.top().leader.record
    check("all Oathkeepers, all kinds", units.keys().findindex(@(u) D.WISH_UNITS.indexof(u) == null) == null && units.len() == D.WISH_UNITS.len(), $"{units.len()}")
    check("under a sworn general", require("ss63.allegiance").allegianceOf(r) != null, r.displayName)
    let c = cw().capital
    log($"OATH army at {a.top().tileX},{a.top().tileY}, capital {c.tileX},{c.tileY}")
    return done("army")
}

// st.cur is replaced by a made-up oath, so every kind is seen without an election each
function put(kind, region = "", name = "", age = 0) {
    let c = R.all().cur
    ::persistent.letters.done.$rawdelete($"oath:{c.label}")
    K.swear(c.label, c.name, memo?.school ?? "polonus", of(kind, region, name))
    K.view().cur.t0 -= age
    return K.view().cur
}

function wars() {
    let W = ::Enum.DiplomaticRelation
    let c = ::game.campaign()
    let foe = []
    for (local i = 0; i < ::game.factionCount() && foe.len() < 2; ++i) {
        let f = ::game.faction(i)
        if (U.arrived(f) && f.name != "slave" && f.name != "commonwealth" && !(f.name in require("ss63.evil_kin").darkSet()) && !(f.name in K.warsNow()))
            foe.append(f)
    }
    let dark = U.factionNamed("undead") ?? U.factionNamed("hell")
    local o = put("peace")
    c.setStance(W.war, foe[0], cw()); K.notOurs(foe[0].name); K.look()
    check("a script's war is not his", o.result == "", foe[0].name)
    if (dark != null) { c.setStance(W.war, cw(), dark); K.look(); check("war on the dark is allowed", o.result == "", dark.name) }
    c.setStance(W.war, cw(), foe[1]); K.look()
    check("our own war breaks it", o.result == "broken" && last("oath").d.k == -1, last("oath").body)
    foreach (f in foe) c.setStance(W.peace, cw(), f)
    // one who sleeps but is at war with us from the start (the Tanarukk): waking is no new war
    let t = U.factionNamed("tanarukk")
    let status = t.status
    o = put("peace")
    check("a sleeper's old war is known", status != 0 && c.checkStance(W.war, cw(), t) && "tanarukk" in o.wars, $"status {status}")
    t.status = 0; K.look(); t.status = status
    check("his waking is not the king's war", o.result == "")
    // declared by others since the last count, and he dies before our turn start is through
    o.warsAt -= 1
    c.setStance(W.war, foe[0], cw()); K.look()
    check("a war from the turn before is not his", o.result == "")
    c.setStance(W.peace, cw(), foe[0])
    // declares and dies in the same breath
    o = put("peace", "", "", 30)
    c.setStance(W.war, cw(), foe[1])
    check("a war in his last hour breaks it", K.close().result == "broken")
    c.setStance(W.peace, cw(), foe[1])
    o = put("yield")
    K.look()
    check("nothing lost", o.result == "")
    let p = U.ownedProvinces(cw()).keys().findvalue(@(x) x != cw().capital.name && ::stratMap.findRegion(x).settlement.name != cw().capital.name)
    take(p, U.factionNamed("slave")); K.look()
    check("a province lost breaks it", o.result == "broken", $"{p}: {last("oath").body}")
    take(p, cw())
    return done("wars")
}

// what the king's end does to every kind; close() is what reigns.judge calls
function ends() {
    let gone = U.ownedProvinces(cw()).keys().findvalue(@(x) ::stratMap.findRegion(x).settlement.name != cw().capital.name)
    memo.had <- armies().len()
    let owed = K.view().owed
    let end = function(kind, age, prep = null) { let o = put(kind, "Zaragoza", "Aragon", age); if (prep != null) prep(o); let r = K.close(); return r?.result }
    check("peace, 9 years", end("peace", 9) == "void" && K.view().owed == owed)
    check("yield, 9 years", end("yield", 9) == "void")
    check("a region not freed", end("liberate", 30) == "broken")
    check("the dark not beaten back", end("dark", 30, function(o) { foreach (i in [1, 2, 3, 4]) o.taken[$"p{i}"] <- true }) == "broken")
    check("the dark beaten back", end("dark", 3, function(o) { foreach (i in [1, 2, 3, 4, 5]) o.taken[$"p{i}"] <- true }) == "kept")
    check("a province lost in his last year", end("yield", 30, function(_o) { take(gone, U.factionNamed("slave")) }) == "broken")
    take(gone, cw())
    check("peace, 10 years", end("peace", 10) == "kept")
    check("both armies are owed", K.view().owed == owed + 2, $"{K.view().owed}")
    check("no oath, no word", K.close() == null)
    // the verdict: +15 / -15 under Honour
    let c = R.all().cur
    let score = function(kind, age) { c.snap.seq = A.seq(); put(kind, "Zaragoza", "Aragon", age); let e = R.judge("died"); R.all().past.pop(); return [e.parts.honour, e.oath.result] }
    let a = score("yield", 10)
    let b = score("liberate", 10)
    let v = score("peace", 5)
    check("the verdict", a[0] == 15 && b[0] == -15 && v[0] == 0, $"{a[0]} {b[0]} {v[0]}")
    put("dark")
    return done("ends")
}

// parts of the world and the ending, with made-up holdings; run last: it marks the save as finished
function world() {
    let part = require("ss63.world_parts")
    let all = {}
    let india = {}
    foreach (r in require("ss63.realm_data").regions)
        foreach (p in r.provinces) {
            all[p] <- true
            if (part.parts[part.of[r.id]] == "India") india[p] <- true
        }
    let n0 = A.rows().len()
    F.look(india)
    let rows = A.rows().slice(n0)
    check("a part freed: its regions and one letter", rows.len() == 20 && rows.top().title.indexof("India") != null, rows.top().body)
    F.look(india)
    check("only once", A.rows().len() == n0 + 20)
    F.look(all)
    check("the ending", last("free").title == "The World Is Free" && ::persistent.freeWorld.done >= 0, last("free").body)
    let n1 = A.rows().len()
    F.look({})
    F.look(all)
    check("lost and taken back: no second time", A.rows().len() == n1)
    return done("world")
}

return { rules, setup, elect, crown, sworn, kept, army, wars, ends, world, put, of, take }
