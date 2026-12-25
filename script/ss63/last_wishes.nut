// Last wishes (CORE module, 2026-11-19; FEATURES_chronicle_story.md 6, idea 81).
//
// When a great Commonwealth general dies (annals.nut decides who is great and calls onGreatDeath), a letter "found
// among his papers" asks for one concrete thing, in his school's voice, with a deadline. First match wins:
//   avenge  he fell in battle against an army with a general: that general dies (any cause), or we beat his faction 3 times
//   take    he died besieging a town: the Commonwealth holds it
//   hold    he held a region title: the Commonwealth still holds all of that realm region at the deadline (losing any
//           province of it before then breaks the wish)
//   son     he leaves a grown son: the son wins his first honours (Battle_Honours: Victor) or a region title
//   take    otherwise: the nearest rebel or enemy town within 25 tiles of where he died
// At most WISH_OPEN wishes are open, and one new wish a turn. Kept: WISH_GOLD x his career level (at least
// WISH_GOLD_MIN), +1 order in every town for HONOUR_TURNS (reigns.honour), +goodwill for his school at the next Sejm,
// +4 on the king's verdict (the annals row). Broken (failed or expired): -goodwill, -4 on the verdict. Nothing else.
//
// State (saved): ::persistent.wishes = { seq, last, open = [{ id, who, name, school, lvl, kind, target, tname, x, y, t0, due, seq0, d }],
//   done = [{ id, who, name, kind, tname, result, turn, year }], goodwill = { school id -> n } }

let U = require("ss63.util")
let D = require("ss63.chronicle_data")
let CO = require("ss63.court")
let { max, min } = require("math")

const CW = "commonwealth"
const DONE_KEEP = 60
let SCHOOL_ID = { Polonus = "polonus", Romanus = "romanus", Britonus = "britonus", Burgensis = "burgher", Nativus = "native", Renaissance = "native" }
let abs = @(v) v < 0 ? -v : v

function say(msg) {
    error($"ss63.last_wishes: {msg}\n")
}

function S() {
    return U.saved("wishes", { seq = 0, last = -1, open = [], done = [], goodwill = {} })
}

function C() {
    return ::game.campaign()
}

function turnNow() {
    return C()?.turnNumber ?? 0
}

function A() {
    return require("ss63.annals")
}

function cw() {
    return U.factionNamed(CW)
}

function atWar(f) {
    try { return C().checkStance(::Enum.DiplomaticRelation.war, cw(), f) } catch (_e) { return false }
}

function letter(key, pic, title, body, x, y) {
    try { require("ss63.letters").send(key, pic, title, body, { urgent = true, once = true, x, y }) } catch (_e) {}
}

// --- choosing the wish --------------------------------------------------------------------------------------------
function nearestFoeTown(x, y) {
    local best = null
    local bd = 26
    let n = ::stratMap.regionCount()
    for (local i = 0; i < n; ++i) {
        let reg = ::stratMap.region(i)
        let s = reg?.settlement
        if (reg == null || reg.isSea || s == null)
            continue
        let o = reg.faction
        if (o?.name == CW || (o?.name != "slave" && !atWar(o)))
            continue
        let d = max(abs(s.tileX - x), abs(s.tileY - y))
        if (d < bd) {
            bd = d
            best = s
        }
    }
    return best
}

function chooseWish(d) {
    // avenge: the enemy general of the battle he fell in
    if (d.kind == "battle" && d.battle != null) {
        foreach (i, side in d.battle.sides) {
            if (i == d.battle.mine)
                continue
            foreach (g in side.gens) {
                if (g[0] != "" && g[1] != "")
                    return { kind = "avenge", target = g[0], tname = g[1], extra = g[2] }
            }
        }
    }
    if (d.besieging != "") {
        let s = C().settlementByName(d.besieging)
        if (s != null && s.owner?.name != CW)
            return { kind = "take", target = s.name, tname = A().cityName(s), x = s.tileX, y = s.tileY }
    }
    if (d.titleRegion != null) {
        let r = U.realms().byId?[d.titleRegion]
        if (r != null && r.provinces.filter(@(p) ::stratMap.findRegion(p)?.faction?.name != CW).len() == 0) {
            let cap = ::stratMap.findRegion(r.capital)?.settlement
            return { kind = "hold", target = d.titleRegion, tname = r.name, x = cap?.tileX ?? -1, y = cap?.tileY ?? -1 }
        }
    }
    // keep his company (2026-11-27, replaces "make a soldier of my son"): a natural death, his company kept by
    // company_survival.nut; the target is its regiment-name key (battle_ledger.stemOf)
    if (d.kind == "natural" && (d?.company?.name ?? "") != "")
        return { kind = "company", target = require("ss63.battle_ledger").stemOf(d.company.name), tname = d.company.name }
    if (d.x >= 0) {
        let s = nearestFoeTown(d.x, d.y)
        if (s != null)
            return { kind = "take", target = s.name, tname = A().cityName(s), x = s.tileX, y = s.tileY }
    }
    return null
}

function howDied(d) {
    if (d.kind == "battle")
        return "fell in battle"
    if (d.kind == "natural")
        return "died"
    if (d.kind == "plague")
        return "died of the plague"
    if (d.kind == "murder")
        return "was murdered"
    return "died"
}

// --- the letters' words (court voice, 2026-11-25). The general's own lines stay in chronicle_data (VOICE.wish,
// WISH_CLAUSE, WISH_LINE); the chancery frames them. ----------------------------------------------------------------------
function capFirst(s) {
    if (s == "" || s[0] < 'a' || s[0] > 'z')
        return s
    return s.slice(0, 1).toupper() + s.slice(1)
}

// titles take his short name (last name); kept/broken take his full name, so their prefixes stay short
let WISH_TITLES = [
    @(n) $"The Last Wish of {n}"
    @(n) $"Last Letter of {n}"
    @(n) $"{n}'s Last Wish"
    @(n) $"Last Words of {n}"
    @(n) $"{n} Asks One Thing"
]
let WISH_LEAD = [
    @(f, h, p, y) $"Among the papers of {f}, who {h} near {p} in CF {y}, the chancery found a letter for the Crown."
    @(f, h, p, y) $"{f} {h} near {p} in CF {y}, and left a sealed letter for the Crown among his papers."
    @(f, h, p, y) $"His aides brought it to court unopened: the last letter of {f}, who {h} near {p} in CF {y}."
    @(f, h, p, y) $"The Crown has a letter from beyond the grave: {f} {h} near {p} in CF {y}, and had written this first."
    @(f, h, p, y) $"Sewn into the lining of his coat was a letter from {f}, who {h} near {p} in CF {y}."
]
// an avenge wish: who killed him, by the court's band (court.band; the respectful get their own)
let WISH_FOE = {
    liked = [
        @(w) $"That it was {w} who killed him is a grief the court had not looked for."
        @(w) $"The court had hoped never to quarrel with {w}, and now it holds a dead man's debt against them."
        @(w) $"It was {w}, of all people, and the court takes no pleasure in the debt."
        @(w) $"{capFirst(w)} are friends on most days; on that day they killed one of ours, and the debt stands."
    ]
    // Rhun, Angmar, the Imperium: worthy rivals, not friends (court.stance "respectful")
    respectful = [
        @(w) $"It was {w} who killed him, a worthy enemy, and the debt is owed all the same."
        @(w) $"The court respects {w}, and will respect them more once this is paid."
        @(w) $"Against {w} the debt will be dear to collect, and the court will collect it."
        @(w) $"A soldier's death at the hands of {w}, and a soldier's debt to settle."
    ]
    disliked = [
        @(w) $"It was {w} who killed him, and the court needs very little persuading."
        @(w) $"{capFirst(w)} have owed us for a long time; now the bill has a name on it."
        @(w) $"The court was already short of patience with {w}."
        @(w) $"Few at court will weep for {w} when the debt is collected."
    ]
    appalled = [
        @(w) $"He was killed by {w}, and the court will not rest easy until the debt is paid in full."
        @(w) $"{capFirst(w)} took him; the court asks only how soon."
        @(w) $"No man at court will argue against avenging him on {w}."
        @(w) $"A debt owed by {w} is one every soldier of the Commonwealth will gladly collect."
    ]
    neutral = [
        @(w) $"It was {w} who killed him, whoever they think they are."
        @(w) $"The court knew little of {w} before, but it knows this."
        @(w) $"{capFirst(w)} will learn that the Commonwealth keeps its dead men's accounts."
        @(w) $"The court did not much care about {w} before; it does now."
    ]
}
let WISH_FOE_OWN = {
    adunaim = [
        @(w) $"Of course it was {w}. Of bloody course it was."
        @(w) $"{capFirst(w)} drove the Eneidain out of Middle-earth, and now they have killed one of ours; the court has two debts to collect."
        @(w) $"It was {w}, and the court's patience with them was thin before this."
        @(w) $"The Eneidain will want to help with this one: it was {w}."
    ]
}
let WISH_DUE = [
    @(t) $"The Chronicle will wait {t} years for the answer."
    @(t) $"The Chronicle gives the Crown {t} years to answer him."
    @(t) $"He gave us {t} years; the Chronicle will hold us to it."
    @(t) $"The chancery has marked the date: in {t} years the Chronicle asks whether it was done."
    @(t) $"In {t} years the Chronicle will write down whether we kept faith with him."
]
let KEPT_TITLES = [
    @(n) $"{n}'s Wish Is Kept"
    @(n) $"The Wish of {n} Kept"
    @(n) $"Kept: {n}'s Wish"
    @(n) $"{n} May Rest"
    @(n) $"Faith Kept With {n}"
]
let KEPT_LEAD = [
    @(n, cl) $"The last wish of {n} was kept: \"{cl}\"."
    @(n, cl) $"{n} asked one thing of the Crown, \"{cl}\", and it is done."
    @(n, cl) $"It is done, as {n} asked: \"{cl}\"."
    @(n, cl) $"The Commonwealth has kept faith with {n}: \"{cl}\"."
    @(n, cl) $"Word has gone to the grave of {n}: \"{cl}\", and so it was."
]
let KEPT_REWARD = [
    @(g, t) $"His estate pays {g} gold into the treasury, and every town keeps +1 order for {t} years."
    @(g, t) $"His estate sends {g} gold, and every town is the calmer for it: +1 order for {t} years."
    @(g, t) $"The realm is the prouder for it: {g} gold from his estate, and +1 order in every town for {t} years."
    @(g, t) $"The towns drink to his memory, +1 order everywhere for {t} years, and his heirs send {g} gold with their thanks."
]
let KEPT_CLOSE = [
    "His school remembers it, and will remember it at the next Sejm."
    "His comrades say so in every tavern, and they will say it again in the Sejm."
    "The chancery has written it down twice, once for the Chronicle and once for his school."
    "It will count for his school's own man when the Sejm next chooses a king."
    "A promise to a dead man is the hardest kind to keep, and we kept it."
]
let BROKEN_TITLES = [
    @(n) $"{n}'s Wish Broken"
    @(n) $"We Failed {n}"
    @(n) $"Broken: {n}'s Wish"
    @(n) $"No Rest for {n}"
    @(n) $"{n}'s Wish Unkept"
]
let BROKEN_LEAD = [
    @(n, cl) $"The last wish of {n} was not kept: \"{cl}\"."
    @(n, cl) $"{n} asked the Crown for one thing, \"{cl}\", and the Crown did not deliver it."
    @(n, cl) $"The time is up, and the wish of {n} is still unkept: \"{cl}\"."
    @(n, cl) $"We failed {n}: \"{cl}\" was all he asked, and it was not done."
]
let BROKEN_CLOSE = [
    "His old comrades say so, loudly, in the Sejm."
    "His school has not forgotten, and its deputies will remind the Crown at the next Sejm."
    "The Chronicle has it in ink, and his comrades have it in their mouths."
    "His old regiment drinks to him this year, and not to the Crown."
    "The szlachta will bring it up at the Sejm, at length and with feeling."
]

// i = { full, short, how, place, year, turns, opener, line, foe }: the letter found among his papers
function wishText(i, seed) {
    let VO = require("ss63.letters_voice")
    local foe = ""
    if (i.foe != null && i.foe != "" && !CO.silent(i.foe) && i.foe != CW) {
        let pool = WISH_FOE_OWN?[i.foe] ?? WISH_FOE?[CO.stance(i.foe)] ?? WISH_FOE?[CO.band(i.foe)]
        if (pool != null)
            foe = CO.draw(pool, [seed, "foe"])(VO.people(i.foe))
    }
    return {
        title = CO.draw(WISH_TITLES, [seed, "title"])(i.short)
        body = VO.sentences([CO.draw(WISH_LEAD, [seed, "lead"])(i.full, i.how, i.place, i.year), $"\"{i.opener} {i.line}\"",
            foe, CO.draw(WISH_DUE, [seed, "due"])(i.turns)])
    }
}

function keptText(name, clause, gold, turns, seed) {
    return {
        title = CO.draw(KEPT_TITLES, [seed, "title"])(name)
        body = " ".join([CO.draw(KEPT_LEAD, [seed, "lead"])(name, clause), CO.draw(KEPT_REWARD, [seed, "reward"])(gold, turns),
            CO.draw(KEPT_CLOSE, [seed, "close"])])
    }
}

function brokenText(name, clause, seed) {
    return {
        title = CO.draw(BROKEN_TITLES, [seed, "title"])(name)
        body = " ".join([CO.draw(BROKEN_LEAD, [seed, "lead"])(name, clause), CO.draw(BROKEN_CLOSE, [seed, "close"])])
    }
}

function onGreatDeath(d) {
    if (::game.localFaction()?.name != CW)
        return
    let st = S()
    if (st.open.len() >= D.WISH_OPEN || st.last == turnNow())
        return
    let w = chooseWish(d)
    if (w == null)
        return
    st.seq++
    st.last = turnNow()
    let turns = D.WISH_TURNS[w.kind]
    let year = (C()?.year ?? 0).tointeger()
    let wish = { id = st.seq, who = d.label, name = d.name, school = d.school, lvl = d.lvl, kind = w.kind, target = w.target, tname = w.tname,
        x = w?.x ?? d.x, y = w?.y ?? d.y, t0 = turnNow(), due = turnNow() + turns, seq0 = A().seq(), extra = w?.extra ?? "", year }
    st.open.append(wish)
    let clause = D.WISH_CLAUSE[w.kind](w.tname)
    let v = D.VOICE?[d.school]
    let opener = v != null ? v.wish(clause) : $"One thing I ask: {clause}."
    let place = d.x >= 0 ? A().placeAt(d.x, d.y) : "home"
    let full = d.rank != "" && d.name.indexof(d.rank) == null ? $"{d.rank} {d.name}" : d.name
    let short = d.short != "" ? d.short : d.name
    let key = $"wish:{wish.id}"
    let txt = wishText({ full, short, how = howDied(d), place, year, turns, opener, line = D.WISH_LINE[w.kind],
        foe = w.kind == "avenge" ? (w?.extra ?? "") : "" }, CO.seedOf(key, turnNow()))
    let title = txt.title
    let body = txt.body
    letter(key, "messenger", title, body, wish.x, wish.y)
    A().add("wish", title, body, wish.x, wish.y, { k = 0 })
    say($"wish #{wish.id} ({w.kind} {w.tname}) from {d.name}")
}

// --- keeping ------------------------------------------------------------------------------------------------------
function winsAgainst(fname, seq0) {
    local n = 0
    foreach (r in A().since(seq0))
        if (r.kind == "battle" && (r?.d?.w ?? 0) == 1 && (r?.d?.f ?? "") == fname)
            n++
    return n
}

function holdsAll(rid) {
    let r = U.realms().byId?[rid]
    if (r == null)
        return false
    foreach (p in r.provinces)
        if (::stratMap.findRegion(p)?.faction?.name != CW)
            return false
    return true
}

// "kept" | "broken" | null
function judge(w) {
    let now = turnNow()
    if (w.kind == "avenge") {
        let rec = C().findCharacterByLabel(w.target)
        if (rec == null || !rec.isAlive || (w.extra != "" && winsAgainst(w.extra, w.seq0) >= 3))
            return "kept"
    }
    else if (w.kind == "take") {
        if (C().settlementByName(w.target)?.owner?.name == CW)
            return "kept"
    }
    else if (w.kind == "hold") {
        if (!holdsAll(w.target))
            return "broken"
        if (now >= w.due)
            return "kept"
        return null
    }
    else if (w.kind == "company") {
        if (require("ss63.battle_ledger").findUnit(w.target) == null)
            return "broken"
        if (now >= w.due)
            return "kept"
        return null
    }
    else if (w.kind == "son") {                         // old saves: wishes opened before 2026-11-27
        let rec = C().findCharacterByLabel(w.target)
        if (rec == null || !rec.isAlive)
            return "broken"
        local titled = false
        foreach (_rid, l in ::persistent?.regionTitles?.holders ?? {})
            if (l == w.target)
                titled = true
        if ((rec.traitLevel("Battle_Honours") ?? 0) >= 1 || titled)
            return "kept"
    }
    return now >= w.due ? "broken" : null
}

function finish(w, result) {
    let st = S()
    st.open = st.open.filter(@(x) x.id != w.id)
    let year = (C()?.year ?? 0).tointeger()
    st.done.append({ id = w.id, who = w.who, name = w.name, kind = w.kind, tname = w.tname, result, turn = turnNow(), year })
    while (st.done.len() > DONE_KEEP)
        st.done.remove(0)
    let sid = SCHOOL_ID?[w.school]
    let clause = D.WISH_CLAUSE[w.kind](w.tname)
    if (result == "kept") {
        let gold = max(D.WISH_GOLD_MIN, D.WISH_GOLD * w.lvl)
        let f = cw()
        if (f != null)
            f.money = f.money + gold
        try { require("ss63.reigns").honour(D.HONOUR_TURNS) } catch (_e) {}
        if (sid != null)
            st.goodwill[sid] <- (st.goodwill?[sid] ?? 0) + 1
        let key = $"wishkept:{w.id}"
        let txt = keptText(w.name, clause, gold, D.HONOUR_TURNS, CO.seedOf(key, turnNow()))
        // TESTWUP phase 3: one Oathkeeper company, at the town nearest the wish (one call; wishes get a redesign later)
        let oath = require("ss63.reward_units").give(D.WISH_UNITS, 1, null, w.x, w.y, $"wish #{w.id}")
        let body = oath.len() == 0 ? txt.body : $"{txt.body} The {oath[0]} come to serve the Crown in his memory."
        letter(key, "militarypromotion", txt.title, body, w.x, w.y)
        A().add("wish", $"The Wish of {w.name} Kept", body, w.x, w.y, { k = 1 })
    }
    else {
        if (sid != null)
            st.goodwill[sid] <- (st.goodwill?[sid] ?? 0) - 1
        let key = $"wishbroken:{w.id}"
        let txt = brokenText(w.name, clause, CO.seedOf(key, turnNow()))
        let body = txt.body
        letter(key, "faction_troubled", txt.title, body, w.x, w.y)
        A().add("wish", $"The Wish of {w.name} Broken", body, w.x, w.y, { k = -1 })
    }
    say($"wish #{w.id} {result}")
}

::events.on("FactionTurnStart", function(p) {
    if (!U.mapUp() || p?.faction?.name != CW || ::game.localFaction()?.name != CW)
        return
    foreach (w in clone S().open) {
        try {
            let r = judge(w)
            if (r != null)
                finish(w, r)
        }
        catch (e) {
            say($"check #{w.id} failed: {e}")
        }
    }
})

function view() {
    let st = S()
    return { open = st.open, done = st.done, goodwill = st.goodwill, turn = turnNow() }
}

// --- letter samples for the dev harness (script/dev/letter_matrix.nut); no save needed ----------------------------------
function letterSamples() {
    let out = []
    // [school, kind, target name, foe faction, full name, short name, death kind, place, years]
    let cases = [
        ["Polonus", "avenge", "Lord Ar-Belzagar", "adunaim", "Hetman Stanisław Koniecpolski", "Koniecpolski", "battle", "Olsztyn", 20],
        ["Romanus", "avenge", "Gorbag the Flayer", "yrch", "Legatus Marek Żółkiewski", "Żółkiewski", "battle", "the Ruins of Constantinople", 20],
        ["Britonus", "avenge", "Captain Aldamir", "gondor", "Colonel Jan Chodkiewicz", "Chodkiewicz", "battle", "Pavia", 20],
        ["Burgensis", "take", "the Ruins of Constantinople", "", "Stanisław Koniecpolski", "", "plague", "Varna", 15],
        ["Nativus", "hold", "Lamedon & Anfalas", "", "Bogdan Chmielnicki", "Chmielnicki", "natural", "home", 10],
        ["Polonus", "company", "Kompania Piotra Radziwiłła", "", "Rotmistrz Piotr Radziwiłł", "Radziwiłł", "natural", "Gdańsk", 20],
        ["Romanus", "avenge", "a nameless captain", "nosuchfaction", "Legatus Adam Kmita", "Kmita", "battle", "Narva", 20],
        ["Polonus", "avenge", "Warchief Urzog", "uruks", "Hetman Jakub Sobieski", "Sobieski", "battle", "Osgiliath", 20],
        ["Britonus", "avenge", "Khan Temur of the Aral", "rhun", "Colonel Tomasz Zamoyski", "Zamoyski", "battle", "Samarkand", 20]
    ]
    let deaths = { battle = "fell in battle", natural = "died", plague = "died of the plague", murder = "was murdered" }
    foreach (k, c in cases) {
        let clause = D.WISH_CLAUSE[c[1]](c[2])
        let opener = D.VOICE[c[0]].wish(clause)
        foreach (turn in [31, 205, 412]) {
            let t = wishText({ full = c[4], short = c[5] != "" ? c[5] : c[4], how = deaths[c[6]], place = c[7], year = 5 + turn,
                turns = c[8], opener, line = D.WISH_LINE[c[1]], foe = c[3] }, CO.seedOf($"wish:{k}", turn))
            out.append({ family = $"wish_{c[1]}", title = t.title, body = t.body })
        }
    }
    let plain = ["Stanisław Koniecpolski", "Bogdan Chmielnicki", "Piotr Radziwiłł", "Adam Kmita"]   // w.name has no rank
    foreach (k, c in cases.slice(3, 7)) {
        let clause = D.WISH_CLAUSE[c[1]](c[2])
        foreach (turn in [44, 260, 499]) {
            let a = keptText(plain[k], clause, 1500 * (k + 2), D.HONOUR_TURNS, CO.seedOf($"wishkept:{k}", turn))
            out.append({ family = "kept", title = a.title, body = a.body })
            let b = brokenText(plain[k], clause, CO.seedOf($"wishbroken:{k}", turn))
            out.append({ family = "broken", title = b.title, body = b.body })
        }
    }
    return out
}

return { onGreatDeath, chooseWish, view, clauseOf = @(w) D.WISH_CLAUSE[w.kind](w.tname), wishText, keptText, brokenText, letterSamples }
