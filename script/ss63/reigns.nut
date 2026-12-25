// Reigns, the end-of-reign verdict and the royal election (CORE module, 2026-11-19; FEATURES_chronicle_story.md 4-5,
// ideas 99 and 18). The Commonwealth's kings only.
//
// Verdict: when the king's reign ends, the Chronicle scores it from what changed since his crowning: provinces (+3 a
// province gained, -4 lost), realm rank (+12 / -15), the book's battle rows (net wins, crushing ones x3), the men lost
// a year, the people (+-1 per 2%), disgrace (our first city lost -25, a whole realm region lost -8), last wishes kept
// or broken (+-4); a reign under 3 years counts half. The tier gives the late king an epithet and his successor's mood
// for MOOD_TURNS: golden (+2 order in every town, Authority +1), hopeful (+1 order), steady, doubtful (Authority -1
// until 3 wins), bitter (Authority -2, unrest in the 3 most restless towns). Order lines are added live to the core
// buildings, gated on event counters (the sejm.nut pattern): not saved, re-added on every load; the counters are saved.
//
// The King's Oath (2026-12-25, kings_oath.nut): every seat of the Sejm has an oath (pending.oaths), its man swears it when
// he is crowned; a kept one is worth +15 under Honour, a broken one -15.
//
// Election (the local player is the Commonwealth and at least one school is established): the engine crowns its heir at
// once; he is shown as "Regent" (realm_titles) while the Sejm sits. One candidate per school with established
// provinces (the 4 biggest). The Regent stands for his own school and the general with the most Authority for his
// (user 2026-11-30; the best of another school if he shares the Regent's); every other school's man is generated (name
// from the school's pool, origin, age 28-55); a standing man who dies mid-Sejm gives way to a generated one, and a
// chosen Regent is simply crowned where he sits, a chosen general crowned where he stands. Beside the schools' men stand
// REALM_MEN men of random peoples whose land is free (user 2026-12-25; peoples.nut): each belongs to the school most of
// that land follows, so his reign is like any other. Over SESSIONS player turns a third of the schooled provinces vote
// each turn, by lot and not for their own school's man (user 2026-12-25): a man's chance of a vote is his following, 1 to 3,
// rolled at the summons and never shown. The player may back one (3 times, 5/10/15 thousand gold, each +5% of the votes
// cast so far); last wishes kept or broken add goodwill to their school's own man. After the last session
// one man is drawn with chance = his share, spawned by the capital with his school's bodyguard, made family and
// crowned (setLeader; the probe of 2026-11-19: it is refused unless isFamilyMember is set first, and the old leader's
// leader bit must be cleared by hand). His school gets the crown boon (school_boons). If his school is not the late
// king's, the verdict's mood comes to him halved ("a new broom"). If he cannot be spawned for 3 turns, the Regent is
// acclaimed instead.
//
// State (saved): ::persistent.reigns = { cur = { label, name, school, t0, y0, snap, elected }, past = [...],
//   pending = { regent, dead = past index, turn0, session, cands = [...], votes, backs, voted, used, tries,
//               crownAt = settlement name where a king from abroad is spawned (added on pick; absent/null = capital),
//               oaths = { seat -> oath or null }, follow = { seat -> 1..3 } } | null,
//     seat = "realm1" / "realm2", or the school id of a school's man (cands have no `seat` then: a Sejm from an old save
//     goes on); votes and backs are kept per seat too. A realm man also has `nation` = his people (peoples.nut)
//   mood = { tier, until, auth, authLabel, wins0, half }, king = { label, school }, outbox = [...], elections = [...],
//   menBetween = the men lost while a Sejm sat, in nobody's reign }

let U = require("ss63.util")
let D = require("ss63.chronicle_data")
let CO = require("ss63.court")
let { max, min, rand } = require("math")

const CW = "commonwealth"
let BODYGUARD = { Polonus = "Polish Swordsmen of Empire", Romanus = "Roman Swordsmen of Empire", Britonus = "British Swordsmen of Empire",
    Burgensis = "Swordsmen of Empire", Nativus = "European Sword Militia" }
let CAREER = { Polonus = "Military_Career_Polonus", Romanus = "Military_Career_Romanus", Britonus = "Military_Career_Britonus",
    Burgensis = "Military_Career_Burger", Nativus = "Military_Career_Native" }
const COUNTER_GOLDEN = "ss63_mood_golden"
const COUNTER_HOPEFUL = "ss63_mood_hopeful"
const COUNTER_HONOUR = "ss63_honour"

function say(msg) {
    error($"ss63.reigns: {msg}\n")
}

function S() {
    return U.saved("reigns", { cur = null, past = [], pending = null, mood = { tier = "", until = -1, auth = 0, authLabel = "", wins0 = 0, half = false },
        king = { label = "", school = "" }, outbox = [], elections = [], honourUntil = -1, menBetween = 0 })
}

local applying = false   // our own setLeader is running: its BecomesFactionLeader is not a succession
local retitle = -1       // ticks until the Regent's name is put back (the engine rebuilds the leader's name after a succession)

function C() {
    return ::game.campaign()
}

function turnNow() {
    return C()?.turnNumber ?? 0
}

function yearNow() {
    return (C()?.year ?? 0).tointeger()
}

function cw() {
    return U.factionNamed(CW)
}

function playerIsCw() {
    return ::game.localFaction()?.name == CW
}

function label(rec) {
    return require("ss63.labels").ensureLabel(rec)
}

function personal(rec) {
    let first = rec?.displayFirstName ?? ""
    let last = rec?.displayLastName ?? ""
    return last == "" ? first : (first == "" ? last : $"{first} {last}")
}

function A() {
    return require("ss63.annals")
}

function clamp(v, lo, hi) {
    return v < lo ? lo : v > hi ? hi : v
}

function rankNow() {
    return ::persistent?.realms?[CW]?.rank ?? 0
}

function realmName() {
    return ::persistent?.realms?[CW]?.name ?? "the Commonwealth"
}

function snapshot(f) {
    local pop = 0
    local prov = 0
    for (local i = 0; i < f.settlementCount; ++i) {
        let s = f.settlement(i)
        if (require("ss63.outposts").isOpen(s))      // a foundry is no conquest (2026-12-18)
            continue
        prov++
        pop += s?.population ?? 0
    }
    return { prov, pop, rank = rankNow(), realm = realmName(), seq = A().seq() }
}

// letters go out on the player's own turn (a death in the AI's turn waits for it)
function flush() {
    let st = S()
    if (st.outbox.len() == 0 || C()?.currentFaction?.name != ::game.localFaction()?.name)
        return
    let list = clone st.outbox
    st.outbox.clear()
    foreach (m in list) {
        try { require("ss63.letters").send(m.key, m.pic, m.title, m.body, { urgent = true, once = true }) } catch (_e) {}
    }
}

// a Chronicle row about the Commonwealth's crown: only in the Commonwealth player's own book
function row(kind, title, body, x = -1, y = -1, d = null) {
    if (playerIsCw())
        A().add(kind, title, body, x, y, d)
}

function portrait(why) {
    if (playerIsCw())
        try { require("ss63.world_portrait").request(why) } catch (_e) {}
}

function letter(key, pic, title, body) {
    if (!playerIsCw())
        return
    S().outbox.append({ key, pic, title, body })
    flush()
}


// --- order lines (moods, kept wishes) -------------------------------------------------------------------------------
local linesAdded = false
function addLines() {
    if (linesAdded)
        return
    linesAdded = true
    local n = 0
    let caps = ::Enum.BuildingCapability
    foreach (castle in [false, true]) {
        let core = ::buildings.coreBuilding(castle)
        if (core == null)
            continue
        for (local i = 0; i < ::buildings.levelCount(core); ++i) {
            let lv = ::buildings.level(core, i)
            if (lv == null)
                continue
            foreach (spec in [[2, COUNTER_GOLDEN], [1, COUNTER_HOPEFUL], [1, COUNTER_HONOUR]]) {
                if (::buildings.addCapability(lv, 0, caps.happinessBonus, spec[0], true, "factions { commonwealth, } and event_counter " + spec[1] + " 1") != null)
                    n++
            }
        }
    }
    say($"mood lines added: {n}")
}

function setCounter(name, v) {
    try { C().setEventCounter(name, v) } catch (e) { say($"counter {name} failed: {e}") }
}

// --- reigns -------------------------------------------------------------------------------------------------------
function kingRows(snapSeq) {
    let out = { won = 0, lostB = 0, crushW = 0, crushL = 0, men = 0, gained = 0, lostP = 0, capLost = 0, realmLost = 0, kept = 0, broken = 0, oath = 0 }
    foreach (r in A().since(snapSeq)) {
        let d = r?.d
        if (r.kind == "battle" && d != null) {
            if (d.w == 1) {
                out.won++
                if (d.c == 1)
                    out.crushW++
            }
            else if (d.w == -1) {   // 0 = a draw: neither
                out.lostB++
                if (d.c == 1)
                    out.crushL++
            }
            out.men += d.l
        }
        else if (r.kind == "capture")
            out.gained++
        else if (r.kind == "loss") {
            out.lostP++
            if ((d?.cap ?? 0) == 1)
                out.capLost++
        }
        else if (r.kind == "realmLost")
            out.realmLost++
        else if (r.kind == "wish" && d != null) {
            if ((d?.k ?? 0) > 0)
                out.kept++
            else if ((d?.k ?? 0) < 0)
                out.broken++
        }
        else if (r.kind == "oath")
            out.oath += d?.k ?? 0
    }
    return out
}

// the men lost since the last king was judged: the Sejm's own years
function menSinceVerdict() {
    let past = S().past
    let seq = past.len() > 0 ? past.top()?.seq1 : null
    return seq != null ? kingRows(seq).men : 0
}

function startReign(rec, how) {
    let f = cw()
    let st = S()
    let lb = label(rec)
    let name = personal(rec)
    local school = ""
    try { school = require("ss63.cw_generals").schoolOf(rec) ?? "" } catch (_e) {}
    st.menBetween += menSinceVerdict()
    st.cur = { label = lb, name, school, t0 = turnNow(), y0 = yearNow(), snap = snapshot(f), how }
    if (how == "init")
        row("reign", $"The Reign of {name}", $"When the Chronicle began, {name} ruled {realmName()}.")
    else if (how == "heir")
        row("reign", $"{name} Crowned", $"{name} was crowned at the head of {realmName()}.")
    say($"reign of {name} ({lb}) begins ({how})")
    try { require("ss63.legions").onCrowned(rec, how) } catch (e) { say($"legion failed: {e}") }   // the King's Legion (2026-12-03)
}

function tierOf(score) {
    foreach (t in D.TIERS)
        if (score >= t[0])
            return t
    return D.TIERS[D.TIERS.len() - 1]
}

// scores the reign in st.cur; returns the past entry (also stored)
function judge(how) {
    let st = S()
    let r = st.cur
    let f = cw()
    local oath = null
    try { oath = require("ss63.kings_oath").close() } catch (e) { say($"oath failed: {e}") }   // its row counts below
    let now = snapshot(f)
    let k = kingRows(r.snap.seq)
    let years = max(1, turnNow() - r.t0)
    let dprov = now.prov - r.snap.prov
    let drank = now.rank - r.snap.rank
    let pct = r.snap.pop > 0 ? (now.pop - r.snap.pop) * 100 / r.snap.pop : 0
    let parts = {
        land = clamp(dprov >= 0 ? 3 * dprov : 4 * dprov, -40, 40)
        crown = drank >= 0 ? 12 * drank : 15 * drank
        war = clamp((k.won - k.lostB) + 3 * k.crushW - 3 * k.crushL, -30, 30)
        blood = -min(20, (k.men / years) / 100)
        realm = clamp(pct / 2, -20, 20)
        disgrace = -25 * k.capLost - 8 * k.realmLost
        honour = 4 * k.kept - 4 * k.broken + D.OATH_SCORE * k.oath
    }
    local score = 0
    foreach (_p, v in parts)
        score += v
    if (years < 3)
        score = score / 2
    let tier = tierOf(score)
    local key = "other"
    local best = null
    foreach (p, v in parts) {
        let good = tier[0] >= 15
        if (tier[1] == "middling")
            break
        if (good ? (v > 0 && (best == null || v > best)) : (v < 0 && (best == null || v < best))) {
            best = v
            key = p
        }
    }
    let ep = D.EPITHETS[tier[1]]?[key] ?? D.EPITHETS[tier[1]].other
    let entry = { label = r.label, name = r.name, school = r.school, t0 = r.t0, t1 = turnNow(), y0 = r.y0, y1 = yearNow(), score, tier = tier[1],
        tierName = tier[2], epithet = ep, parts, stats = k, prov0 = r.snap.prov, prov1 = now.prov, realm0 = r.snap.realm, realm1 = now.realm,
        pct, how, elected = r?.elected, oath, seq1 = now.seq }
    st.past.append(entry)
    return entry
}

// --- the letters' words (court voice, 2026-11-25) ----------------------------------------------------------------------
// The schools' crowning lines stay in chronicle_data (VOICE.crown); the chancery's words are here.
let VERDICT_TITLES = [
    "The Judgement of the Chronicle"
    "The Chronicle Judges a Reign"
    "A Reign Weighed and Written"
    "The Verdict on the Late King"
    "Here Ends a Reign"
    "The Chronicle Has Spoken"
]
let V_END = [
    @(n, a, b) $"Here ends the reign of {n}, CF {a} to {b}."
    @(n, a, b) $"The reign of {n} is over: CF {a} to {b}."
    @(n, a, b) $"{n} held the crown from CF {a} to {b}, and holds it no longer."
    @(n, a, b) $"The Chronicle closes the book on {n}, King from CF {a} to {b}."
    @(n, a, b) $"From CF {a} to {b} the Commonwealth had {n} for its king."
]
// y = "12 years", d = "he won 3 battles and lost 1, took 2 cities, and saw X become Y"
let V_DEEDS = [
    @(y, d) $"In {y} {d}."
    @(y, d) $"Over {y} {d}."
    @(y, d) $"The count of his {y}: {d}."
    @(y, d) $"In his {y} on the throne {d}."
]
let V_RANK = [
    @(a, b) $"In his time {a} became {b}."
    @(a, b) $"He fought little and took little, yet in his time {a} became {b}."
    @(a, b) $"His mark on the map is small, but {a} became {b} under him."
    @(a, b) $"The Chronicle has few battles to write, but it notes that {a} became {b}."
]
let V_QUIET = [
    "His reign was too short to leave much mark on the Chronicle."
    "The Chronicle found little to write about him, and did not pad it."
    "He left the map much as he found it, which some at court count as a virtue."
    "The chroniclers sharpened their quills and found little to use them on."
]
let V_MEN = [
    @(n) $"{n} of his men did not come home."
    @(n) $"{n} of his soldiers lie in the ground for it."
    @(n) $"It cost {n} men who did not come home."
    @(n) $"{n} men of the Commonwealth paid for his reign with their lives."
    @(n) $"{n} soldiers did not come home, and their mothers know the number by heart."
]
let V_EPITHET = {
    good = [
        @(n, e) $"The chroniclers call him {n} {e}, and the szlachta drink to it."
        @(n, e) $"The Chronicle names him {n} {e}, and nobody at court argues."
        @(n, e) $"History will know him as {n} {e}."
        @(n, e) $"The chroniclers call him {n} {e}, and for once they are not flattering."
    ]
    middling = [
        @(n, e) $"The chroniclers call him {n} {e}."
        @(n, e) $"The Chronicle settles on {n} {e}, which pleases nobody and offends nobody."
        @(n, e) $"He goes into the book as {n} {e}, a fair name for a fair reign."
        @(n, e) $"The chroniclers argued for a week and settled on {n} {e}."
    ]
    bad = [
        @(n, e) $"The chroniclers call him {n} {e}, and they do not mean it kindly."
        @(n, e) $"The Chronicle names him {n} {e}; the court would rather it did not."
        @(n, e) $"History will remember him as {n} {e}, and the szlachta will remember it louder."
        @(n, e) $"The chroniclers write {n} {e}, and nobody at court has the heart to argue."
    ]
}
let TIER_GROUP = { glorious = "good", good = "good", middling = "middling", troubled = "bad", disastrous = "bad" }
// s = "His successor, whoever the Sejm chooses," / "His heir, X,"; m = the mood word; t = what it means
let V_SUCC = [
    @(s, m, t) $"{s} inherits a {m} realm: {t}."
    @(s, m, t) $"{s} takes over a {m} realm: {t}."
    @(s, m, t) $"{s} comes to a {m} realm: {t}."
    @(s, m, t) $"{s} will find the realm {m}: {t}."
]
let SUCC_ELECT = [
    "His successor, whoever the Sejm chooses,"
    "Whoever the Sejm crowns next"
    "The next king, once the szlachta have had their say,"
    "His successor, when the Sejm has done arguing,"
]
let SUCC_HEIR = [
    @(n) $"His heir, {n},"
    @(n) $"{n}, his heir,"
    @(n) $"The new king, {n},"
    @(n) $"{n}, who wears the crown now,"
]

let SUMMONS_TITLES = [
    "The Sejm Is Summoned"
    "The Throne Is Empty"
    "An Election Sejm Is Called"
    "The Szlachta Ride to the Sejm"
    "A Regent Holds the Realm"
    "The Commonwealth Will Choose"
]
let S_REGENT = [
    @(r) $"The throne is empty, and {r} holds the realm as Regent until the Sejm has chosen."
    @(r) $"The crown waits on its cushion while {r} keeps the realm as Regent and the Sejm decides who wears it."
    @(r) $"{r} holds the realm as Regent, and holds it carefully, for the Sejm will choose the next king."
    @(r) $"A free people chooses its kings, so the throne stands empty and {r} keeps the realm as Regent."
    @(r) $"Until the Sejm has spoken, the realm is in the hands of {r}, Regent."
]
// w = "one man stands" / "4 men stand", l = the list
let S_STAND = [
    @(w, l) $"Envoys have gone out: {w}, {l}."
    @(w, l) $"The envoys are back with names, and {w}: {l}."
    @(w, l) $"The lists are drawn up and {w}: {l}."
    @(w, l) $"The magnates have done their counting, and {w}: {l}."
    @(w, l) $"Every name is in, and {w}: {l}."
]
let S_VOTE = [
    @(y) $"The provinces vote over the next {y} years."
    @(y) $"The provinces will cast their votes over the next {y} years."
    @(y) $"Over the next {y} years the provinces will vote, and the szlachta will argue between votes."
    @(y) $"The voting runs {y} years, and the Crown may back a man, if it can afford to."
    @(y) $"The provinces have {y} years to vote, and every tavern in the realm has already decided."
]

let ACCLAIM_TITLES = [
    "The Sejm Has Chosen"
    "The Regent Is Acclaimed"
    "Long Live the King"
    "The Sejm Crowns the Regent"
    "Acclaimed by the Sejm"
]
let A_WHY = [
    @(w) $"The Sejm could not seat a foreign prince ({w})."
    @(w) $"The election came to nothing in the end: {w}."
    @(w) $"The deputies argued, voted and then found the matter out of their hands: {w}."
    @(w) $"Not every Sejm ends as it means to, and this one did not: {w}."
]
let A_DONE = [
    @(r) $"The Sejm acclaimed {r}, who had held the realm as Regent."
    @(r) $"So the Sejm acclaimed the Regent, {r}, by shouting, which the szlachta are very good at."
    @(r) $"{r}, who had kept the realm as Regent, was acclaimed King on the spot."
    @(r) $"The Regent, {r}, is King now, by acclamation and to general relief."
]

let CHOSEN_TITLES = [
    "The Sejm Has Chosen"
    "A King Is Elected"
    "Vivat Rex"
    "The Commonwealth Has a King"
    "The Szlachta Crown a King"
    "A New King for the Commonwealth"
]
let C_CHOSE = [
    @(n, o, p) $"The Sejm has chosen {n}, {o}, with {p} parts in a hundred of the voices."
    @(n, o, p) $"{n}, {o}, is King by the will of the Sejm, with {p} parts in a hundred of the voices."
    @(n, o, p) $"The votes are counted: {n}, {o}, takes the crown with {p} parts in a hundred."
    @(n, o, p) $"By {p} parts in a hundred of the voices, the Sejm has made {n}, {o}, King."
    @(n, o, p) $"The free electors have spoken for {n}, {o}, with {p} parts in a hundred of the voices."
]
let C_CARRIED = [
    @(s) $"He is of the {s} school, which will have the king's ear while he reigns."
    @(s) $"The votes came from every corner of the realm. The crown goes to the {s} school with him."
    @(s) $"The {s} deputies carried him in on their shoulders, very nearly literally."
    @(s) $"The {s} school has its man on the throne, and will expect to be remembered."
]
let C_LAID = [
    @(r) $"{r} laid down the regency and returned to his own name."
    @(r) $"The Regent, {r}, gave up the realm with good grace."
    @(r) $"{r} laid down the regency, and the court thanks him for keeping the chair warm."
    @(r) $"{r} has handed the realm to its king and gone back to his own name."
]

function successorText(elect, heirName, seed) {
    return elect ? CO.draw(SUCC_ELECT, [seed, "succ"]) : CO.draw(SUCC_HEIR, [seed, "succ"])(heirName)
}

function verdictText(e, successor, seed = "") {
    let years = max(1, e.y1 - e.y0)
    let s = e.stats
    let A_ = A()
    let rankLine = e.realm0 != e.realm1 ? $", and saw {e.realm0} become {e.realm1}" : ""
    let deeds = []
    if (s.won + s.lostB > 0)
        deeds.append($"he won {s.won} {s.won == 1 ? "battle" : "battles"} and lost {s.lostB}")
    if (s.gained + s.lostP > 0) {
        let who = deeds.len() == 0 ? "he " : ""
        let took = s.gained > 0 ? $"took {s.gained} {s.gained == 1 ? "city" : "cities"}" : ""
        let lost = s.lostP > 0 ? $"lost {s.lostP} {s.lostP == 1 ? "city" : "cities"}" : ""
        deeds.append(who + (took != "" && lost != "" ? $"{took} and {lost}" : took + lost))
    }
    let span = $"{years} {years == 1 ? "year" : "years"}"
    local what = CO.draw(V_QUIET, [seed, "quiet"])
    if (deeds.len() > 0)
        what = CO.draw(V_DEEDS, [seed, "deeds"])(span, ", ".join(deeds) + rankLine)
    else if (e.realm0 != e.realm1)
        what = CO.draw(V_RANK, [seed, "rank"])(e.realm0, e.realm1)
    let lines = [
        CO.draw(V_END, [seed, "end"])(e.name, e.y0, e.y1)
        what
        s.men > 0 ? CO.draw(V_MEN, [seed, "men"])(A_.thousands(s.men)) : ""
        CO.draw(V_EPITHET[TIER_GROUP?[e.tier] ?? "middling"], [seed, "epithet"])(e.name, e.epithet)
        successor != "" ? CO.draw(V_SUCC, [seed, "heir"])(successor, D.MOOD_NAME[e.tier], D.MOOD_TEXT[e.tier]) : ""
    ]
    return require("ss63.letters_voice").sentences(lines)
}

function verdictLetter(e, successor, seed) {
    return { title = CO.draw(VERDICT_TITLES, [seed, "title"]), body = verdictText(e, successor, seed) }
}

// regent = his name, names = ["Name (School)", ...], years = the sessions
function summonsText(regent, names, years, seed) {
    let n = names.len()
    let list = n <= 1 ? (n == 1 ? names[0] : "") : ", ".join(names.slice(0, n - 1)) + " and " + names[n - 1]
    let who = n == 1 ? "one man stands" : $"{n} men stand"
    return {
        title = CO.draw(SUMMONS_TITLES, [seed, "title"])
        body = require("ss63.letters_voice").sentences([CO.draw(S_REGENT, [seed, "regent"])(regent),
            n > 0 ? CO.draw(S_STAND, [seed, "stand"])(who, list) : "", CO.draw(S_VOTE, [seed, "vote"])(years)])
    }
}

function acclaimText(regent, why, seed) {
    return {
        title = CO.draw(ACCLAIM_TITLES, [seed, "title"])
        body = " ".join([CO.draw(A_WHY, [seed, "why"])(why), CO.draw(A_DONE, [seed, "done"])(regent)])
    }
}

// crownLine = the school's own words (chronicle_data VOICE.crown) or ""; regent = "" when there was none
function chosenText(name, origin, pct, school, crownLine, regent, seed) {
    return {
        title = CO.draw(CHOSEN_TITLES, [seed, "title"])
        body = require("ss63.letters_voice").sentences([CO.draw(C_CHOSE, [seed, "chose"])(name, origin, pct),
            CO.draw(C_CARRIED, [seed, "carried"])(school), crownLine, regent != "" ? CO.draw(C_LAID, [seed, "laid"])(regent) : ""])
    }
}

// --- moods -----------------------------------------------------------------------------------------------------------
function winsSince(seq) {
    return kingRows(seq).won
}

function addAuthority(rec, n) {
    if (rec == null || n == 0)
        return 0
    let before = rec.authority ?? 0
    rec.authority = clamp(before + n, 0, 10)
    return (rec.authority ?? before) - before
}

function clearMood() {
    let st = S()
    let m = st.mood
    if (m.auth != 0 && m.authLabel != "") {
        let rec = C().findCharacterByLabel(m.authLabel)
        if (rec != null && rec.isAlive)
            addAuthority(rec, -m.auth)
    }
    setCounter(COUNTER_GOLDEN, 0)
    setCounter(COUNTER_HOPEFUL, 0)
    st.mood = { tier = "", until = -1, auth = 0, authLabel = "", wins0 = 0, half = false }
}

function applyMood(tier, half, rec) {
    clearMood()
    if (!playerIsCw())
        return
    let st = S()
    let turns = half ? D.MOOD_TURNS / 2 : D.MOOD_TURNS
    local auth = 0
    if (tier == "glorious") {
        setCounter(half ? COUNTER_HOPEFUL : COUNTER_GOLDEN, 1)
        auth = half ? 0 : 1
    }
    else if (tier == "good")
        setCounter(COUNTER_HOPEFUL, 1)
    else if (tier == "troubled")
        auth = half ? 0 : -1
    else if (tier == "disastrous") {
        auth = half ? -1 : -2
        // unrest in the most restless towns
        let f = cw()
        let towns = []
        for (local i = 0; i < f.settlementCount; ++i) {
            let s = f.settlement(i)
            if (s != null && !require("ss63.outposts").isOpen(s))
                towns.append([s, s.stats()?.publicOrder ?? 100])
        }
        towns.sort(@(a, b) a[1] <=> b[1])
        foreach (t in towns.slice(0, min(3, towns.len())))
            try { t[0].turmoil = (t[0].turmoil ?? 0) + (half ? 1 : 2) } catch (_e) {}
    }
    let got = addAuthority(rec, auth)
    st.mood = { tier, until = turnNow() + turns, auth = got, authLabel = label(rec), wins0 = A().seq(), half }
    say($"mood {tier}{half ? " (halved)" : ""} for {turns} turns, authority {got}")
}

function moodTick() {
    let st = S()
    let m = st.mood
    if (st.honourUntil >= 0 && turnNow() >= st.honourUntil) {
        st.honourUntil = -1
        setCounter(COUNTER_HONOUR, 0)
    }
    if (m.tier == "")
        return
    let early = m.tier == "troubled" && winsSince(m.wins0) >= 3
    if (turnNow() >= m.until || early) {
        say($"mood {m.tier} ends{early ? " (3 victories)" : ""}")
        clearMood()
    }
}

// last_wishes: a kept wish, +1 order everywhere for HONOUR_TURNS (extends, does not stack)
function honour(turns) {
    let st = S()
    st.honourUntil = max(st.honourUntil, turnNow() + turns)
    setCounter(COUNTER_HONOUR, 1)
}

// --- the election -------------------------------------------------------------------------------------------------
let PE = require("ss63.peoples")
const REALM_MEN = 2        // men of freed peoples beside the schools' own
const FOLLOW = 3           // a man's following is 1 .. this

// what votes, backings and oaths are kept under
let seatId = @(c) c?.seat ?? c.school
let realmMan = @(c) c?.nation != null

function displayKey(k) {
    let shown = require("ss63.cw_name_pools").shown?[k]
    if (shown != null)
        return shown
    local s = k
    if (s.len() > 3 && s.slice(0, 3) == "PL_")
        s = s.slice(3)
    local out = ""
    foreach (ch in s)
        out += ch == '_' ? " " : ch.tochar()
    return out
}

// the schools that stand a man: those with established provinces, the CANDIDATES biggest
function standing() {
    let Sc = require("ss63.schools")
    let stats = Sc.stats()
    let list = []
    foreach (id in Sc.ORDER)
        if ((stats.done?[id] ?? 0) > 0)
            list.append([id, stats.done[id]])
    list.sort(@(a, b) b[1] <=> a[1])
    return list.slice(0, min(D.CANDIDATES, list.len())).map(@(e) e[0])
}

// the school id (schools.SCHOOLS key) a general is sworn to, or null
function schoolIdOf(rec) {
    if (rec == null)
        return null
    local trait = null
    try { trait = require("ss63.cw_generals").schoolOf(rec) } catch (_e) {}
    foreach (id, s in require("ss63.schools").SCHOOLS)
        if (s.trait == trait)
            return id
    return null
}

// a generated man of school `id` (slot i); `used` = last names already standing; null if the school has no name pool.
// realm = { nation, land, seat }: he comes from a freed people's land and carries its names
function freshCand(id, i, used, realm = null) {
    let people = require("ss63.schools").SCHOOLS[id].trait
    let pool = require("ss63.cw_name_pools")?[realm?.nation ?? D.POOL?[people] ?? "polish"]
    if (pool == null)
        return null
    let now = turnNow()
    let h = U.hash($"{now}:{realm?.nation ?? id}")
    local first = pool.first[h % pool.first.len()]
    local last = pool.last[(h / 7) % pool.last.len()]
    for (local tries = 1; (last in used) && tries < 10; ++tries)
        last = pool.last[(h / 7 + tries) % pool.last.len()]
    used[last] <- true
    let origins = D.ORIGIN?[people] ?? ["a lord of the realm"]
    let c = { school = id, people, first, last, name = $"{displayKey(first)} {displayKey(last)}", origin = origins[(h / 13) % origins.len()],
        age = 28 + (h / 17) % 28, label = $"ss63_king_{now}_{i}" }
    return realm == null ? c : c.__update({ nation = realm.nation, seat = realm.seat, origin = PE.origin(realm.nation, realm.land, h / 13) })
}

// the school most provinces of these realm regions follow, else the first that stands
function schoolOfLand(regions, ids) {
    let Sc = require("ss63.schools")
    let n = {}
    local best = ids[0]
    foreach (r in regions)
        foreach (p in U.realms().byId[r].provinces) {
            let s = Sc.schoolOf(p)
            if (s == null)
                continue
            n[s] <- (n?[s] ?? 0) + 1
            if (n[s] > (n?[best] ?? 0))
                best = s
        }
    return best
}

// REALM_MEN men of different peoples with a free region, by lot; ids = the standing schools, slots go on after theirs
function realmCands(ids, used) {
    let out = []
    if (ids.len() == 0)
        return out
    let FW = require("ss63.free_world")
    let held = FW.holdings()
    let able = PE.able(@(r) FW.isFree(U.realms().byId[r], held))
    foreach (k, p in PE.pick(able, REALM_MEN, @(n) rand() % n)) {
        let land = U.realms().byId[p.regions[rand() % p.regions.len()]]
        let c = freshCand(schoolOfLand(p.regions, ids), ids.len() + k, used, { nation = p.id, land = FW.shown(land), seat = $"realm{k + 1}" })
        if (c != null)
            out.append(c)
    }
    return out
}

// a living man of the realm standing for his school (user 2026-11-30); role = "regent" or "general"
function manCand(rec, id, role) {
    return { school = id, people = require("ss63.schools").SCHOOLS[id].trait, first = "", last = "", name = personal(rec),
        origin = D.ORIGIN_MAN[role], age = rec.age ?? 40, label = label(rec), man = true, role }
}

// a man who can still be crowned: alive, ours, a general of the family
function usable(rec) {
    if (rec == null || !rec.isAlive || !rec.isMale || rec.faction?.name != CW || rec.character?.typeName != "named character")
        return false
    try {
        if (require("ss63.legions").isLegatus(rec.label ?? ""))   // a Legatus can never be king (King's Legion, 2026-12-03)
            return false
    }
    catch (_e) {}
    return true
}

// the general with the most Authority whose school stands and is not taken (not the Regent)
function topGeneral(taken, regentLabel) {
    let f = cw()
    local best = null
    local bestId = null
    local bestA = -1
    for (local i = 0; i < (f?.characterRecordCount ?? 0); ++i) {
        let rec = f.characterRecord(i)
        if (!usable(rec) || !(rec.character?.isGeneral() ?? false) || (rec.label ?? "") == regentLabel)
            continue
        let id = schoolIdOf(rec)
        if (id == null || !(id in taken) || taken[id] != null)
            continue
        let a = rec.authority ?? 0
        if (a > bestA) {
            best = rec
            bestId = id
            bestA = a
        }
    }
    return best == null ? null : [best, bestId]
}

// one man per standing school (user 2026-11-30): the Regent stands for his own school, the general with the most
// Authority for his (the best of another school, if he shares the Regent's); every other school puts up a generated man
function makeCandidates(regentRec = null) {
    let ids = standing()
    let taken = {}
    foreach (id in ids)
        taken[id] <- null
    let rid = usable(regentRec) ? schoolIdOf(regentRec) : null
    if (rid != null && rid in taken)
        taken[rid] = manCand(regentRec, rid, "regent")
    let top = topGeneral(taken, regentRec != null ? label(regentRec) : "")
    if (top != null)
        taken[top[1]] = manCand(top[0], top[1], "general")
    let out = []
    let used = {}
    foreach (i, id in ids) {
        let c = taken[id] ?? freshCand(id, i, used)
        if (c != null)
            out.append(c)
    }
    try { out.extend(realmCands(ids, used)) } catch (e) { say($"no realm men: {e}") }
    return out
}

// mid-Sejm: a standing man who died (or left) gives way to a generated one of his school; a new Regent takes his
// school's slot from a generated man or from the Regent before him. Votes are counted per seat, so none are lost. The
// realm men keep their seats throughout.
function refreshCands() {
    let p = S().pending
    if (p == null || p?.drawn != null)
        return
    let used = {}
    foreach (c in p.cands)
        if (c.last != "")
            used[c.last] <- true
    foreach (i, c in p.cands) {
        if (c?.man && !usable(C().findCharacterByLabel(c.label))) {
            let n = freshCand(c.school, i, used)
            if (n != null) {
                say($"{c.name} can no longer stand: {n.name} stands for {c.school}")
                p.cands[i] = n
            }
        }
    }
    let regent = C().findCharacterByLabel(p.regent)
    let rid = usable(regent) ? schoolIdOf(regent) : null
    foreach (i, c in p.cands) {
        if (realmMan(c) || c.school != rid || c.label == p.regent || (c?.man && c?.role != "regent"))
            continue
        say($"the Regent {personal(regent)} stands for {rid}")
        p.cands[i] = manCand(regent, rid, "regent")
    }
    // the most respected general is gone (or became Regent): the next one steps up, if his school has a generated man
    if (p.cands.filter(@(c) c?.role == "general" && c.label != p.regent).len() > 0)
        return
    let taken = {}
    foreach (c in p.cands)
        if (!realmMan(c))
            taken[c.school] <- c?.man ? c : null
    let top = topGeneral(taken, p.regent)
    if (top == null)
        return
    foreach (i, c in p.cands)
        if (!realmMan(c) && c.school == top[1]) {
            p.cands[i] = manCand(top[0], top[1], "general")
            say($"{personal(top[0])} stands for {top[1]} as the realm's most respected general")
        }
}

function electionApplies() {
    if (!playerIsCw())
        return false
    try { return standing().len() > 0 } catch (_e) { return false }
}

function goodwillOf(school) {
    return ::persistent?.wishes?.goodwill?[school] ?? 0
}

// a kept or broken last wish counts for its school's own man
let goodwillFor = @(c) realmMan(c) ? 0 : goodwillOf(c.school) * D.GOODWILL

// votes per candidate index (cast + backing + goodwill, never below 0) and the total
function tally() {
    let p = S().pending
    let out = []
    local total = 0
    foreach (c in p?.cands ?? []) {
        let v = max(0, (p.votes?[seatId(c)] ?? 0) + (p.backs?[seatId(c)] ?? 0) + goodwillFor(c))
        out.append(v)
        total += v
    }
    return { votes = out, total }
}

function cast() {
    local n = 0
    foreach (_s, v in S().pending?.votes ?? {})
        n += v
    return n
}

// the Regent's traits (user 2026-11-21): CW_Regent (+5 Loyalty) while the Sejm sits; CW_Was_Regent (+3) once he lays the
// regency down (crowned successor or acclaimed himself); a Regent who steps down keeps his Kanclerz +10 years
function makeRegent(rec) {
    try { rec.addTrait("CW_Regent", 1) } catch (e) { say($"regent trait failed: {e}") }
}

function endRegency(rec, keepYears) {
    if (rec == null)
        return
    let already = (rec.traitLevel("CW_Was_Regent") ?? 0) > 0   // once only: a repeated unseat must not stack the years
    try { rec.removeTrait("CW_Regent") } catch (_e) {}
    if (!already)
        try { rec.addTrait("CW_Was_Regent", 1) } catch (e) { say($"was-regent trait failed: {e}") }
    if (keepYears && !already)
        try { require("ss63.service").addBonus(rec, 10) } catch (e) { say($"service bonus failed: {e}") }
    try { require("ss63.service").refresh() } catch (_e) {}
}

// every seat of the sitting Sejm has an oath its man can still swear
function dealOaths() {
    let p = S().pending
    if (p == null)
        return
    try { p.oaths <- require("ss63.kings_oath").deal(p.cands.map(seatId), p?.oaths, $"{p.turn0}") } catch (e) { say($"oaths failed: {e}") }
}

function crownOath(seat) {
    let line = require("ss63.kings_oath_rules").crownLine(S().pending?.oaths?[seat])
    return line == "" ? "" : $" {line}"
}

// "Czech, " before the school of a realm man
let peopleOf = @(c) realmMan(c) ? $"{PE.adjOf(c.nation)}, " : ""

function beginElection(regentRec, deadIndex) {
    let st = S()
    makeRegent(regentRec)
    let cands = makeCandidates(regentRec)
    st.pending = { regent = label(regentRec), dead = deadIndex, turn0 = turnNow(), session = 0, cands, votes = {}, backs = {}, voted = {}, used = 0, tries = 0, oaths = {}, follow = {} }
    foreach (c in cands)
        st.pending.follow[seatId(c)] <- 1 + rand() % FOLLOW
    dealOaths()
    let who = @(c) c?.role == "regent" ? $"the Regent {c.name}" : c?.role == "general" ? $"General {c.name}" : c.name
    let names = cands.map(@(c) $"{who(c)} ({peopleOf(c)}{require("ss63.schools").SCHOOLS[c.school].label})")
    let n = cands.len()
    let key = $"summons:{turnNow()}"
    let txt = summonsText(personal(regentRec), names, D.SESSIONS, CO.seedOf(key, turnNow()))
    let body = txt.body
    letter(key, "great_council", txt.title, body)
    row("reign", txt.title, body)
    try { require("ss63.realm_titles").applyAll() } catch (_e) {}
    retitle = 60
    say($"the Sejm is summoned: {n} candidates, regent {st.pending.regent}")
}

function session() {
    let st = S()
    let p = st.pending
    let Sc = require("ss63.schools")
    p.session++
    let f = cw()
    local n = 0
    let last = p.session >= D.SESSIONS
    let seats = p.cands.map(seatId)
    let nn = ::stratMap.regionCount()
    for (local i = 0; i < nn; ++i) {
        let reg = ::stratMap.region(i)
        if (reg == null || reg.isSea || reg.faction?.name != CW || (reg.name in p.voted))
            continue
        if (Sc.schoolOf(reg.name) == null)
            continue
        if (!last && U.hash(reg.name) % D.SESSIONS != p.session - 1)
            continue
        p.voted[reg.name] <- true
        let seat = PE.voter(seats, p?.follow, @(k) rand() % k)
        if (seat == null)
            continue
        p.votes[seat] <- (p.votes?[seat] ?? 0) + 1
        n++
    }
    say($"session {p.session}: {n} provinces voted")
}

function back(seat) {
    let st = S()
    let p = st.pending
    if (p == null)
        return "the Sejm is not sitting"
    if (p?.drawn != null)
        return "the Sejm has already chosen"
    if (p.used >= D.BACK_COST.len())
        return "you have backed a candidate three times already"
    if (p.cands.findindex(@(c) seatId(c) == seat) == null)
        return "no such candidate"
    let cost = D.BACK_COST[p.used]
    let f = cw()
    if (f.money < cost)
        return $"the treasury cannot spare {cost}"
    f.money = f.money - cost
    let add = max(1, (cast() * D.BACK_SHARE + 0.5).tointeger())
    p.backs[seat] <- (p.backs?[seat] ?? 0) + add
    p.used++
    say($"backed {seat} for {cost}: +{add} votes")
    return null
}

function draw() {
    let t = tally()
    let p = S().pending
    if (t.total <= 0)
        return p.cands[0]
    local roll = rand() % t.total
    foreach (i, v in t.votes) {
        if (roll < v)
            return p.cands[i]
        roll -= v
    }
    return p.cands[p.cands.len() - 1]
}

function endElection(rec, how, c) {
    let st = S()
    let p = st.pending
    let dead = p.dead >= 0 && p.dead < st.past.len() ? st.past[p.dead] : null
    // an acclaimed Regent keeps the oath of his own seat, if he stood
    let own = c ?? p.cands.findvalue(@(x) x.label == (rec.label ?? ""))
    let school = own?.school
    let oath = own != null ? p?.oaths?[seatId(own)] : null
    st.pending = null
    startReign(rec, how)
    try { require("ss63.kings_oath").swear(st.cur.label, st.cur.name, school, oath) } catch (e) { say($"oath failed: {e}") }
    st.king = c != null ? { label = st.cur.label, school = c.school } : { label = "", school = "" }
    try { U.saved("wishes", { goodwill = {} }).goodwill = {} } catch (_e) {}   // the wishes' goodwill is spent at this Sejm
    let half = dead != null && c != null && dead.school != "" && c.people != dead.school
    if (dead != null)
        applyMood(dead.tier, half, rec)
    try { require("ss63.school_boons").apply() } catch (e) { say($"boons failed: {e}") }
    try { require("ss63.realm_titles").applyAll() } catch (_e) {}
    try { require("ss63.service").refresh() } catch (_e) {}   // the new king's and the ex-Regent's ranks at once
    portrait("crown")
}

// p.cands index i: his share of the votes in percent
function shareOf(i) {
    let t = tally()
    return t.total > 0 ? (t.votes[i] * 100 / t.total) : (100 / max(1, t.votes.len()))
}

function acclaim(regentRec, why) {
    let st = S()
    let key = $"acclaim:{turnNow()}"
    let txt = acclaimText(personal(regentRec), why, CO.seedOf(key, turnNow()))
    let own = st.pending?.cands.findvalue(@(x) x.label == (regentRec.label ?? ""))
    let body = txt.body + (own != null ? crownOath(seatId(own)) : "")
    letter(key, "hungarian_king_coronation", txt.title, body)
    row("reign", $"{personal(regentRec)} Acclaimed King", body)
    st.elections.append({ year = yearNow(), name = personal(regentRec), school = "", pct = 100, by = "acclamation" })
    endRegency(regentRec, false)   // he is King now: the leader counts 20 years anyway
    endElection(regentRec, "acclaimed", null)
}

// the Regent hands over the crown (user 2026-11-20): off with the leader traits, the leader bit 1 and the was-leader
// bit 4. Bit 4 was kept at first for "Former Regent", but the engine names a man with it from the LEADER key, i.e.
// the king's title (user 2026-11-28: "he is still called a king"); realm_titles.fixHeir mends older saves. The
// regalia go by realm_titles.settleRegalia.
let LEADER_TRAITS = ["Factionleader", "FactionleaderTO", "FactionRegent", "FactionFutureRegent"]
function unseat(rec) {
    foreach (t in LEADER_TRAITS)
        try { rec.removeTrait(t) } catch (_e) {}
    endRegency(rec, true)
    try { rec.status = rec.status & ~5 } catch (e) { say($"unseat status failed: {e}") }
    try { rec.displayName = require("ss63.realm_titles").personalName(rec) } catch (_e) {}
}

// the Sejm chose the Regent himself: he already holds the crown, so no setLeader and no unseat
function crownRegent(regent, c, pct) {
    let st = S()
    let shown = personal(regent) != "" ? personal(regent) : c.name
    let Sc = require("ss63.schools")
    let key = $"chosen:{turnNow()}"
    let txt = chosenText(shown, c.origin, pct, Sc.SCHOOLS[c.school].label, D.VOICE?[c.people]?.crown ?? "", "", CO.seedOf(key, turnNow()))
    let body = txt.body + crownOath(seatId(c))
    letter(key, "hungarian_king_coronation", txt.title, body)
    row("reign", $"{shown} Elected King", body, regent.character?.tileX ?? -1, regent.character?.tileY ?? -1)
    st.elections.append({ year = yearNow(), name = shown, school = c.school, pct, by = "vote" })
    endRegency(regent, false)   // he is King now: the leader counts 20 years anyway
    endElection(regent, "elected", c)
    S().cur.elected <- { pct, school = c.school }
    say($"the Regent {shown} elected ({pct}%)")
}

// --- where a king brought from abroad is crowned (the player's pick on the Sejm page; null = the capital) -------------
function seatOf(f, name) {
    if (f == null || name == null)
        return null
    for (local i = 0; i < f.settlementCount; ++i) {
        let s = f.settlement(i)
        if (s?.name == name)
            return s
    }
    return null
}

function seatShown(s) {
    local n = null
    try { n = require("ss63.city_names").baseOf(s) } catch (_e) {}
    return n ?? s?.displayName ?? s?.name ?? "?"
}

// the Commonwealth's towns, capital first, then by population: [{ name, shown, capital }]
function crownSeats() {
    let f = cw()
    if (f == null)
        return []
    let capName = f?.capital?.name
    let all = []
    for (local i = 0; i < f.settlementCount; ++i) {
        let s = f.settlement(i)
        if (s != null && !require("ss63.outposts").isOpen(s))
            all.append({ name = s.name, shown = seatShown(s), capital = s.name == capName, pop = s?.population ?? 0 })
    }
    all.sort(@(a, b) ((b.capital ? 1 : 0) <=> (a.capital ? 1 : 0)) || (b.pop <=> a.pop) || (a.shown <=> b.shown))
    return all
}

// the chosen seat while the Sejm sits: { name, shown, capital }; falls back to the capital when the pick is lost
function crownAt() {
    let f = cw()
    let p = S().pending
    let s = seatOf(f, p?.crownAt) ?? f?.capital
    if (s == null)
        return null
    return { name = s.name, shown = seatShown(s), capital = s.name == f?.capital?.name }
}

// pick the seat (settlement internal name); returns an error string or null
function setCrownAt(name) {
    let p = S().pending
    if (p == null)
        return "The Sejm is not sitting."
    let f = cw()
    let s = seatOf(f, name)
    if (s == null)
        return "That town is not the Commonwealth's."
    p.crownAt <- s.name == f?.capital?.name ? null : s.name
    say($"the king will be crowned in {s.name}")
    return null
}

function crown(c0) {
    local c = c0
    let st = S()
    let p = st.pending
    let f = cw()
    let cap = seatOf(f, p?.crownAt) ?? f?.capital   // the player's chosen town while it is still ours, else the capital
    local regent = C().findCharacterByLabel(p.regent)
    if (regent == null || !regent.isAlive)
        regent = f?.leader   // the regent is gone: whoever holds the crown now
    let idx = p.cands.indexof(c) ?? 0
    let pct = shareOf(idx)
    if (regent == null) {
        st.pending = null   // no regent and no leader: there is no one to hand the crown over
        say("the Sejm dissolved: the Commonwealth has no leader")
        return
    }
    let man = c?.man ? C().findCharacterByLabel(c.label) : null
    if (c?.man && usable(man) && (man.label ?? "") == (regent.label ?? "")) {
        crownRegent(regent, c, pct)
        return
    }
    if (c?.man && !usable(man)) {
        // the chosen man died between the draw and the crowning: his school's votes go to a generated man
        let n = freshCand(c.school, idx, {})
        if (n == null) {
            acclaim(regent, "the chosen man did not live to be crowned")
            return
        }
        say($"{c.name} died before the crowning: {n.name} is crowned for {c.school}")
        p.cands[idx] = n
        c = n
    }
    // a standing general, or a man spawned on an earlier try (the crowning failed after him), is used again, not spawned
    local rec = null
    local at = [cap?.tileX ?? -1, cap?.tileY ?? -1]
    let old = C().findCharacterByLabel(c.label)
    if (c?.man) {
        rec = man
        at = [man.character?.tileX ?? at[0], man.character?.tileY ?? at[1]]
    }
    else if (old != null && old.isAlive && old.faction?.name == CW && old.character?.typeName == "named character")
        rec = old
    else {
        if (old != null) {
            try { old.label = $"{c.label}_old" } catch (_e) {}   // spawnArmy ignores a label that is already taken
        }
        local army = null
        let opts = { name = c.first, lastName = c.last, label = c.label, age = c.age, radius = 5,
                     family = true, type = ::Enum.CharacterType.namedCharacter }   // a real family man, not a named captain
        let unit = BODYGUARD?[c.people] ?? "European Sword Militia"
        if (cap != null)
            army = require("ss63.spawn").spawnNear(f, cap.tileX, cap.tileY, unit, opts)
        let home = f?.capital
        if (army == null && home != null && cap != null && home.name != cap.name) {
            say($"no room to crown {c.name} in {cap.name}: brought to the capital instead")
            army = require("ss63.spawn").spawnNear(f, home.tileX, home.tileY, unit, opts)
        }
        if (army == null) {
            p.tries++
            say($"no room to bring {c.name} to the capital (try {p.tries})")
            if (p.tries >= 3)
                acclaim(regent, "no foreign prince could reach the capital")
            return
        }
        rec = army.leader.record
        at = [army.tileX, army.tileY]
    }
    // the spawn above makes him a named character; isFamilyMember is what setLeader checks (and covers a reused man).
    // Do NOT re-type a captain with Character.typeId: he keeps the captain's model level and the tooltip asks for
    // a missing EMT_COMMONWEALTH_NAMED_CHARACTER_2 (2026-11-20) - replace him instead (dev/replace_king.nut).
    rec.isFamilyMember = true
    let shown = personal(rec) != "" ? personal(rec) : c.name   // the names file's own spelling (Polish letters)
    if (!c?.man)   // a standing general is sworn already
        try { require("ss63.schools").learn(rec, c.school, null) } catch (e) { say($"schooling failed: {e}") }
    try { U.saved("cwGenerals", { seen = {} }).seen[rec.label] <- true } catch (_e) {}   // his name is final
    applying = true
    local ok = false
    try { ok = f.setLeader(rec, true) } catch (e) { say($"setLeader failed: {e}") }
    applying = false
    if (!ok) {
        say($"setLeader refused {c.name}")
        acclaim(regent, "the crowning failed")
        return
    }
    if (regent != null && regent.isAlive)
        unseat(regent)
    try { require("ss63.realm_titles").settleRegalia(f) } catch (e) { say($"regalia failed: {e}") }
    let Sc = require("ss63.schools")
    let key = $"chosen:{turnNow()}"
    let txt = chosenText(shown, c.origin, pct, Sc.SCHOOLS[c.school].label, D.VOICE?[c.people]?.crown ?? "",
        regent != null ? personal(regent) : "", CO.seedOf(key, turnNow()))
    let body = txt.body + crownOath(seatId(c))
    letter(key, "hungarian_king_coronation", txt.title, body)
    row("reign", $"{shown} Elected King", body, at[0], at[1])
    st.elections.append({ year = yearNow(), name = shown, school = c.school, nation = c?.nation ?? "", pct, by = "vote" })
    endElection(rec, "elected", c)
    S().cur.elected <- { pct, school = c.school }
    say($"{shown} crowned ({pct}%)")
}


function electionTick() {
    let st = S()
    let p = st.pending
    if (p == null)
        return
    let due = p.turn0 + p.session + 1
    try { refreshCands() } catch (e) { say($"candidates refresh failed: {e}") }
    dealOaths()
    if (p.session < D.SESSIONS && turnNow() >= due)
        session()
    if (p.session >= D.SESSIONS) {
        if (p.cands.len() == 0) {
            local regent = C().findCharacterByLabel(p.regent)
            if (regent == null || !regent.isAlive)
                regent = cw()?.leader
            if (regent != null)
                acclaim(regent, "no man stood")
            else
                st.pending = null
            return
        }
        let c = p?.drawn != null ? p.cands[p.drawn] : draw()
        p.drawn <- p.cands.indexof(c) ?? 0
        U.whenSafe("reigns crown", function() {
            if (S().pending != null && S().pending?.drawn != null) {
                try { crown(S().pending.cands[S().pending.drawn]) } catch (e) { say($"crowning failed: {e}") }
            }
        })
    }
}

// --- succession ---------------------------------------------------------------------------------------------------
// review finding 2 (King's Legion): a Legatus can never be king. If the engine hands him the crown, his succession is
// skipped and, on the next safe tick (setLeader is refused inside the BecomesFactionLeader event), the crown goes to the
// family general with the most Authority who may be crowned; that handover runs the succession (verdict, election).
// Returns true when the crown is being moved on.
function legatusCrowned(newRec) {
    try {
        if (!require("ss63.legions").isLegatus(newRec.label ?? ""))
            return false
    }
    catch (_e) {
        return false
    }
    let f = cw()
    local best = null
    local bestA = -1
    for (local i = 0; i < (f?.characterRecordCount ?? 0); ++i) {
        let r = f.characterRecord(i)
        if (!usable(r) || !r.isFamilyMember || (r.label ?? "") == (newRec.label ?? ""))
            continue
        if ((r.authority ?? 0) > bestA) {
            best = r
            bestA = r.authority ?? 0
        }
    }
    if (best == null) {
        say($"the Legatus {newRec.label} holds the crown: no other man can take it")
        return false
    }
    let bl = label(best)
    let ll = newRec.label ?? ""
    U.whenSafe("reigns legatus", function() {
        let b = C().findCharacterByLabel(bl)
        let lg = C().findCharacterByLabel(ll)
        if (b == null || !b.isAlive)
            return
        local ok = false
        try { ok = cw().setLeader(b, true) } catch (e) { say($"setLeader failed: {e}") }
        if (!ok) {
            say($"setLeader refused {personal(b)}: the Legatus {ll} keeps the crown")
            return
        }
        if (lg != null && lg.isAlive)
            unseat(lg)
        say($"the Legatus {ll} cannot be king: the crown goes to {personal(b)}")
    })
    return true
}

function succession(newRec) {
    let st = S()
    if (newRec == null || legatusCrowned(newRec))
        return
    let lb = label(newRec)
    if (st.pending != null) {
        if (lb != st.pending.regent) {
            say($"the regent changed: {personal(newRec)}")
            let old = C().findCharacterByLabel(st.pending.regent)
            if (old != null)
                try { old.removeTrait("CW_Regent") } catch (_e) {}
            makeRegent(newRec)
            st.pending.regent = lb
            try { refreshCands() } catch (e) { say($"candidates refresh failed: {e}") }
            retitle = 60
        }
        return
    }
    if (st.cur == null) {
        startReign(newRec, "init")
        return
    }
    if (lb == st.cur.label)
        return
    let deadRec = C().findCharacterByLabel(st.cur.label)
    let how = deadRec != null && deadRec.isAlive ? "abdicated" : "died"
    let e = judge(how)
    let elect = electionApplies()
    let key = $"verdict:{e.label}"
    let seed = CO.seedOf(key, turnNow())
    let successor = successorText(elect, personal(newRec), seed)
    let txt = verdictLetter(e, successor, seed)
    let body = txt.body
    letter(key, "the_book_of_sentences", txt.title, body)
    row("reign", $"The Judgement of {e.name} {e.epithet}", body, -1, -1, { score = e.score })
    say($"verdict on {e.name}: {e.score} ({e.tier}, {e.epithet})")
    if (elect)
        beginElection(newRec, st.past.len() - 1)
    else {
        startReign(newRec, "heir")
        applyMood(e.tier, false, newRec)
        portrait("crown")
    }
}

::events.on("BecomesFactionLeader", function(p) {
    if (!U.mapUp() || applying)
        return
    try {
        let f = p?.faction
        if (f?.name != CW)
            return
        succession(p?.characterRecord ?? f.leader)
    }
    catch (e) {
        say($"succession failed: {e}")
    }
})

::events.on("FactionTurnStart", function(p) {
    if (!U.mapUp())
        return
    let f = p?.faction
    if (f?.name != CW)
        return
    try {
        let st = S()
        let l = f.leader
        if (l != null && st.cur != null && st.pending == null && (l.label ?? "") != st.cur.label)
            succession(l)
        if (f.name == ::game.localFaction()?.name) {
            electionTick()
            moodTick()
        }
        if (st.pending != null)
            retitle = 30
        flush()
    }
    catch (e) {
        say($"turn failed: {e}")
    }
})

::events.on("campaignTick", function(...) {
    if (retitle < 0 || --retitle > 0)
        return
    retitle = -1
    try { require("ss63.realm_titles").applyAll() } catch (e) { say($"retitle failed: {e}") }
})

U.onMapReady("reigns", function() {
    try { addLines() } catch (e) { say($"lines failed: {e}") }
    let f = cw()
    if (f == null)
        return
    let st = S()
    if (st.cur == null && st.pending == null) {
        if (f.leader == null)
            return false
        startReign(f.leader, "init")
    }
    if (st.pending != null && !("oaths" in st.pending))
        dealOaths()         // a Sejm that sat before the oaths existed (2026-12-25)
})

// --- API ----------------------------------------------------------------------------------------------------------
function isKing(lb) {
    let st = S()
    // the last king too: BecomesFactionLeader (and so a new reign) comes before the old king's characterDied
    return lb != "" && (st.cur?.label == lb || (st.past.len() > 0 && st.past[st.past.len() - 1].label == lb))
}

// the school id holding the crown boon: none while the Sejm sits, none once that king is dead
function kingSchool() {
    let st = S()
    if (st.pending != null || st.king.school == "" || st.cur?.label != st.king.label)
        return null
    return st.king.school
}

// who rules now, for the Chronicle's lines (free_world.nut)
function reigning() {
    let st = S()
    if (st.pending == null)
        return { name = st.cur?.name ?? "the Crown", label = st.cur?.label ?? "" }
    return { name = $"the Regent {personal(C().findCharacterByLabel(st.pending.regent) ?? cw()?.leader)}", label = $"regent:{st.pending.regent}" }
}

// the soldiers who did not come home in every reign so far
function menLost() {
    let st = S()
    local n = st.menBetween
    foreach (e in st.past)
        n += e?.stats.men ?? 0
    return n + (st.pending != null ? menSinceVerdict() : st.cur != null ? kingRows(st.cur.snap.seq).men : 0)
}

function view() {
    let st = S()
    local cands = []
    if (st.pending != null) {
        let t = tally()
        foreach (i, c0 in st.pending.cands) {
            let live = c0?.man ? C().findCharacterByLabel(c0.label) : null
            let c = live != null && live.isAlive ? c0.__merge({ age = live.age ?? c0.age }) : c0
            cands.append({ c, votes = t.votes[i], share = shareOf(i), cast = st.pending.votes?[seatId(c)] ?? 0, backs = st.pending.backs?[seatId(c)] ?? 0,
                goodwill = goodwillFor(c), oath = st.pending?.oaths?[seatId(c)], seat = seatId(c) })
        }
    }
    return { cur = st.cur, past = st.past, pending = st.pending, cands, mood = st.mood, elections = st.elections, turn = turnNow(),
        nextCost = st.pending != null && st.pending.used < D.BACK_COST.len() ? D.BACK_COST[st.pending.used] : -1,
        voted = st.pending == null ? 0 : st.pending.voted.len() }
}

// --- letter samples for the dev harness (script/dev/letter_matrix.nut); no save needed ----------------------------------
function letterSamples() {
    let out = []
    let zero = { won = 0, lostB = 0, crushW = 0, crushL = 0, men = 0, gained = 0, lostP = 0, capLost = 0, realmLost = 0, kept = 0, broken = 0, oath = 0 }
    let reigns = [
        [{ label = "k1", name = "Zygmunt Jagiellończyk", y0 = 2140, y1 = 2171, tier = "glorious", epithet = "the Conqueror", realm0 = "the Duchy of Prussia",
            realm1 = "the Kingdom of Poland", stats = zero.__merge({ won = 23, lostB = 4, gained = 11, lostP = 2, men = 18400 }) }, true, ""],
        [{ label = "k2", name = "Henryk Walezy", y0 = 2171, y1 = 2172, tier = "middling", epithet = "the Steady", realm0 = "the Kingdom of Poland",
            realm1 = "the Kingdom of Poland", stats = zero }, false, "Stefan Batory"],
        [{ label = "k3", name = "Michał Korybut", y0 = 2172, y1 = 2190, tier = "disastrous", epithet = "Lackland", realm0 = "the Kingdom of Poland",
            realm1 = "the Duchy of Prussia", stats = zero.__merge({ won = 1, lostB = 9, lostP = 6, men = 31250 }) }, true, ""],
        [{ label = "k4", name = "Jan Sobieski", y0 = 2190, y1 = 2194, tier = "good", epithet = "the Builder", realm0 = "the Duchy of Prussia",
            realm1 = "the Kingdom of Poland", stats = zero }, false, "August Mocny"]
    ]
    foreach (r in reigns)
        foreach (turn in [53, 81, 333]) {
            let seed = CO.seedOf($"verdict:{r[0].label}", turn)
            let t = verdictLetter(r[0], successorText(r[1], r[2], seed), seed)
            out.append({ family = "verdict", title = t.title, body = t.body })
        }
    let fields = [
        ["Krzysztof Opaliński", ["Jan Zamoyski (Polonus)"]],
        ["Jerzy Lubomirski", ["Jan Zamoyski (Polonus)", "Marcus Valerius Corvus (Romanus)", "Edward Fairfax (Britonus)", "Hans von Danzig (Burgher)", "Petr Pavel (Czech, Romanus)", "Béla Kovács (Hungarian, Polonus)"]],
        ["Adam Kazanowski", ["Marcus Valerius Corvus (Romanus)", "Bogdan Ostrogski (Native)"]]
    ]
    foreach (i, f in fields)
        foreach (turn in [54, 82, 334]) {
            let t = summonsText(f[0], f[1], D.SESSIONS, CO.seedOf($"summons:{turn + i}", turn + i))
            out.append({ family = "summons", title = t.title, body = t.body })
        }
    foreach (i, why in ["no foreign prince could reach the capital", "the crowning failed", "no man stood"])
        foreach (turn in [57, 85, 337]) {
            let t = acclaimText("Krzysztof Opaliński", why, CO.seedOf($"acclaim:{turn + i}", turn + i))
            out.append({ family = "acclaim", title = t.title, body = t.body })
        }
    let kings = [
        ["Jan Zamoyski", "a magnate of the Vistula marches", 61, "Polonus", "Polonus", "Krzysztof Opaliński"],
        ["Marcus Valerius Corvus", "a senator of the old consular families", 38, "Romanus", "Romanus", "Jerzy Lubomirski"],
        ["Hans von Danzig", "the guild-master of a free city", 100, "Burgher", "Burgensis", ""],
        ["Petr Pavel", "a Czech judge from Bohemia", 24, "Romanus", "Romanus", "Jerzy Lubomirski"]
    ]
    foreach (i, k in kings)
        foreach (turn in [57, 85, 337]) {
            let t = chosenText(k[0], k[1], k[2], k[3], D.VOICE?[k[4]]?.crown ?? "", k[5], CO.seedOf($"chosen:{turn + i}", turn + i))
            out.append({ family = "chosen", title = t.title, body = t.body })
        }
    return out
}

return { isKing, kingSchool, view, back, honour, usable, BODYGUARD, pendingRegent = @() S().pending?.regent ?? "", judge, succession, electionTick, all = @() S(),
    unseat, LEADER_TRAITS, verdictLetter, summonsText, acclaimText, chosenText, letterSamples, snapshot, letter, reigning, menLost, dealOaths, crownSeats, crownAt, setCrownAt }
