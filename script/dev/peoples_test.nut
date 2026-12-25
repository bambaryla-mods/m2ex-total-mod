// DEV TEST (2026-12-25): the peoples of the Commonwealth (peoples.nut, cw_generals.nut, reigns.nut). Throwaway campaign as
// the Commonwealth. One step at a time, a few seconds apart:
//   rules, lands, swear, sworn, elect, sits, vote, old, crown, crowned. Lines: PEOPLE PASS / FAIL / DONE.
let U = require("ss63.util")
let PE = require("ss63.peoples")
let R = require("ss63.reigns")
let D = require("ss63.chronicle_data")
let A = require("ss63.annals")
let G = require("ss63.cw_generals")
let B = require("ss63.bodyguards")
let Sc = require("ss63.schools")
let POOLS = require("ss63.cw_name_pools")
let { rand } = require("math")
let log = @(s) error($"{s}\n")
local bad = 0
let check = function(tag, ok, info = "") { if (!ok) bad++; log($"PEOPLE {ok ? "PASS" : "FAIL"} {tag} {info}") }
let cw = @() U.factionNamed("commonwealth")
let done = function(what) { log($"PEOPLE DONE {what}: {bad} failed"); let b = bad; bad = 0; return b }
let memo = {}
let key = @(n) "_".join(n.split(" "))
let inPool = @(rec, pool) POOLS[pool].first.findindex(@(n) key(n) == rec.shortName) != null && POOLS[pool].last.findindex(@(n) key(n) == rec.lastName) != null
let region = @(id) U.realms().byId[id]
let takeAll = function(id) {
    foreach (p in region(id).provinces)
        if (::stratMap.findRegion(p).faction?.name != "commonwealth")
            ::stratMap.findRegion(p).settlement.changeOwner(cw(), false)
}

function rules() {
    let roll = @(n) rand() % n
    let able = PE.able(@(r) r in { Prague = 1, Esztergom = 1, London = 1, Munich = 1, Rheims = 1, Dijon = 1 })
    check("only freed peoples, no English or Germans", able.len() == 3 && able.findindex(@(p) p.id == "english" || p.id == "german") == null, ", ".join(able.map(@(p) p.id)))
    check("only the free regions", able.findvalue(@(p) p.id == "french").regions.len() == 2)
    let seen = {}
    local ok = true
    for (local i = 0; i < 300; ++i) {
        let two = PE.pick(able, 2, roll)
        if (two.len() != 2 || two[0].id == two[1].id) ok = false
        foreach (p in two) seen[p.id] <- true
    }
    check("two different ones, all in turn", ok && seen.len() == 3 && able.len() == 3)
    check("one or none", PE.pick(able.slice(0, 1), 2, roll).len() == 1 && PE.pick([], 2, roll).len() == 0)
    let n = { a = 0, b = 0, c = 0 }
    for (local i = 0; i < 6000; ++i) n[PE.voter(["a", "b", "c"], { a = 1, b = 3 }, roll)]++
    check("votes by following, 1 when unknown", n.b > 3300 && n.b < 3900 && n.a > 1000 && n.a < 1400 && n.c > 1000 && n.c < 1400, $"{n.a} {n.b} {n.c}")
    check("nobody stands", PE.voter([], null, roll) == null)
    let K = require("ss63.kings_oath_rules")
    let six = ["a", "b", "c", "d", "e", "f"]
    let ctx = { regions = [{ id = "r1", name = "R1" }], far = [1, 2, 3, 4].map(@(i) { id = $"f{i}", name = $"F{i}" }), free = {}, dark = false }
    let o = K.deal(ctx, six, {}, "x").values()
    check("six men, six oaths, the far lands last", o.findindex(@(x) x == null) == null && o.filter(@(x) x.name.startswith("F")).len() == 3 && o.findindex(@(x) x.name == "F4") == null)
    check("and none when the near ones do", K.deal(ctx.__merge({ dark = true }), six.slice(0, 4), {}, "x").values().findindex(@(x) x.name.startswith("F")) == null)
    check("a and an", PE.origin("irish", "X", 0) == "an Irish lord from X" && PE.origin("czech", "X", 0) == "a Czech lord from X")
    check("the lands", PE.ofRegion("Prague") == "czech" && PE.ofRegion("Gdansk") == null && PE.ofProvince("Prague_Province") == "czech" && PE.ofProvince("nowhere") == null)
    return done("rules")
}

// Czechia, Hungary and France are ours; two schools stand
function lands() {
    foreach (id in ["Prague", "Esztergom", "Dijon"]) takeAll(id)
    let P = U.ownedProvinces(cw()).keys()
    P.sort()
    foreach (i, p in P) ::persistent.schools.prov[p] <- { s = i % 2 ? "romanus" : "polonus", done = true, left = 0, native = false }
    foreach (p in region("Prague").provinces) ::persistent.schools.prov[p].s = "romanus"
    return done("lands")
}

// a new general by each town, unsworn
function men() {
    foreach (i, t in [["Prague_Province", "czech"], ["Gdansk_Province", "latin"], ["Esztergom_Province", "hungarian"]]) {
        let s = ::stratMap.findRegion(t[0]).settlement
        let army = require("ss63.spawn").spawnNear(cw(), s.tileX, s.tileY, "Volunteer Infantry BG", { name = "Adam", lastName = "Nowak", label = $"ppl_{i}", age = 30,
            radius = 3, family = true, type = ::Enum.CharacterType.namedCharacter })
        log($"PEOPLE man {i} {army?.leader?.record?.displayName} at {army?.tileX},{army?.tileY}, region {::stratMap.region(army?.leader?.regionId ?? 0)?.name}")
    }
    return done("men")
}

// the player swears them all to the Romanus
function swear() {
    let L = require("ss63.bodyguard_lines").lines
    let line = L.findindex(@(l) l.allegiance == "Romanus")
    foreach (i, pool in ["czech", "latin", "hungarian"]) {
        let rec = ::game.campaign().findCharacterByLabel($"ppl_{i}")
        let before = rec.displayName
        let err = B.swearOnly(rec.character, line)
        check($"named at once, {pool}", err == null && inPool(rec, pool), $"{before} -> {rec.displayName} [{rec.shortName} {rec.lastName}] {err ?? ""}")
        memo[$"n{i}"] <- rec.displayName
    }
    G.scan()
    check("and only once", [0, 1, 2].findindex(@(i) ::game.campaign().findCharacterByLabel($"ppl_{i}").displayName != memo[$"n{i}"]) == null)
    check("nothing left over", (::persistent.cwGenerals?.sworn.len() ?? 0) == 0)
    return done("swear")
}

function elect() {
    cw().leader.character.kill()
    return done("elect")
}

function sits() {
    let p = R.all().pending
    check("the Sejm sits", p != null)
    if (p == null) return done("sits")
    let realm = p.cands.filter(@(c) c?.nation != null)
    check("two men of the realms, last", realm.len() == 2 && p.cands.len() == 4 && realm[0].nation != realm[1].nation && p.cands[2] == realm[0], ", ".join(p.cands.map(@(c) $"{c.name}, {c.origin} ({c.school})")))
    check("each with a seat, a following and an oath", p.cands.findindex(@(c) !((c?.seat ?? c.school) in p.oaths) || !((p.follow?[c?.seat ?? c.school] ?? 0) in { [1] = 1, [2] = 1, [3] = 1 })) == null)
    let cz = realm.findvalue(@(c) c.nation == "czech")
    check("a Czech of the school his land follows", cz == null || cz.school == "romanus", cz == null ? "(no Czech this time)" : "")
    let row = A.rows().filter(@(r) r.kind == "reign").top()
    check("the summons names their people", row.body.indexof($"({PE.adjOf(realm[0].nation)}, ") != null, row.body)
    let labels = {}
    foreach (c in p.cands) labels[c.label] <- true
    check("labels differ", labels.len() == p.cands.len())
    return done("sits")
}

// a session, a backing, the page's numbers
function vote() {
    let p = R.all().pending
    p.turn0 -= 1
    R.electionTick()
    local n = 0
    foreach (_s, v in p.votes) n += v
    check("a third voted", p.session == 1 && n == p.voted.len() && n > 0, $"{n} votes: {", ".join(p.votes.keys().map(@(k) $"{k} {p.votes[k]}"))}")
    cw().money = 100000
    let v0 = R.view().cands.findvalue(@(x) x.seat == "realm1")
    let e = R.back("realm1")
    let v1 = R.view().cands.findvalue(@(x) x.seat == "realm1")
    check("backing a realm man", e == null && v1.backs == v0.backs + 1 && v1.votes == v0.votes + 1, $"{e}")
    check("his school's man gains nothing", R.view().cands.filter(@(x) x.backs > 0).len() == 1)
    check("no such seat", R.back("nobody") != null)
    U.saved("wishes", { goodwill = {} }).goodwill <- { romanus = 2 }
    check("goodwill goes to the school's own man", R.view().cands.filter(@(x) x.goodwill > 0).len() == 1 && R.view().cands.findvalue(@(x) x.goodwill > 0)?.seat == "romanus")
    U.saved("wishes", { goodwill = {} }).goodwill <- {}
    return done("vote")
}

// a Sejm of an old save: four seats named after schools, no followings
function old() {
    let st = R.all()
    let keep = st.pending
    let own = keep.cands.filter(@(c) c?.nation == null)
    st.pending = { regent = keep.regent, dead = keep.dead, turn0 = keep.turn0 - 5, session = 1, cands = own, votes = { polonus = 3, romanus = 2 }, backs = { polonus = 1 },
        voted = {}, used = 1, tries = 0, oaths = {} }
    R.dealOaths()
    check("its oaths", own.findindex(@(c) !(c.school in st.pending.oaths)) == null)
    check("its votes", R.view().cands.findvalue(@(x) x.seat == "polonus").votes == 4)
    R.electionTick()
    local n = 0
    foreach (_s, v in st.pending.votes) n += v
    check("it votes on", n == 5 + st.pending.voted.len() && n > 5, $"{n}")
    st.pending = keep
    return done("old")
}

// a man of the realms is chosen
function crown() {
    let p = R.all().pending
    let i = p.cands.findindex(@(c) c?.nation == "czech") ?? 2
    memo.c <- p.cands[i]
    memo.oath <- p.oaths[p.cands[i].seat]
    p.session = D.SESSIONS
    p.drawn <- i
    R.electionTick()
    return done("crown")
}

function crowned() {
    let k = cw().leader
    let c = memo.c
    check("he is king", R.all().pending == null && k.label == c.label && inPool(k, c.nation), $"{k.displayName}, was shown as {c.name}")
    check("the page spelled his name as the game does", R.all().cur.name == c.name, R.all().cur.name)
    check("his school", R.all().king.school == c.school && G.schoolOf(k) == Sc.SCHOOLS[c.school].trait)
    let e = R.all().elections.top()
    check("the list of elections", e.nation == c.nation && e.school == c.school)
    let o = require("ss63.kings_oath").view().cur
    check("his own oath", memo.oath == null ? o == null : o.kind == memo.oath.kind && o.king == c.label)
    log($"PEOPLE letter: {A.rows().filter(@(r) r.kind == "reign").top().body}")
    G.scan()
    check("his name stays", inPool(cw().leader, c.nation))
    return done("crowned")
}

return { rules, lands, men, swear, elect, sits, vote, old, crown, crowned }
