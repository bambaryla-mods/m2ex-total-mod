// Faction voices for the event letters (user, 2026-11-16: "each letter unique, depending on the faction or pair it should
// always read different"). Data plus the small composers that letters_world.nut and revival.nut call. No game access.
//
// Every faction has its own line for each situation, so a letter built from two factions (taker + loser, killer + victim,
// declarer + target) reads differently for every pair. Court voice (2026-11-25): every slot is a pool drawn with a seed
// per occurrence (send key + turn), plus the court's live relation to each side and its reaction to the matchup
// (court.nut, court_pools.nut). The same occurrence always reads the same; the next one draws again.
//
// Slots (functions take the city or region name):
//   take(c)  how they take a city          lose(c)  how they lose one         last(c)  down to their last city
//   war      they declare a war            warOn    war is declared on them    ally     they swear an alliance
//   up / down  they rise / fall a realm rank
//   slay     they destroyed a whole faction        fall     they were destroyed     end      their final defeat
//   rise(c)  they rise again at c (revival)        restored  the revolt has won its realm back
//   revolt = [display name while revolting, ruler title with %S]
// Lore: lore.md (2026-11-16). No em dashes in letter prose.

let T = require("ss63.letters_data")
let C = require("ss63.court")
let K = require("ss63.evil_kin")

// The faction voices live in court_voice_near/far/dark.nut (2026-11-25): every slot is a pool, drawn by voice().
let V = {}.__merge(require("ss63.court_voice_near")).__merge(require("ss63.court_voice_far")).__merge(require("ss63.court_voice_dark"))
// horde split 2026-12-11: the ten new herds and dead domains speak in their own name (court_voice_kin.nut)
let KV = require("ss63.court_voice_kin")
foreach (f in K.members("beast").extend(K.members("dead")))
    if (!(f in V))
        V[f] <- (K.isBeast(f) ? KV.beast : KV.dead)($"the {K.shownName(f)}", $"The {K.shownName(f)}")

// a voice for a faction with no entry (a faction added later): plain lines
let PLAIN = {
    take = [@(c) $"{c} has a new master, and the court has yet to learn much about them."]
    lose = [@(c) $"{c} is lost to its old masters."]
    last = [@(c) $"Only {c} is left to them."]
    war = ["War has been declared."]
    warOn = ["They are preparing for war."]
    ally = ["An oath was sworn."]
    up = ["They have risen in the world."]
    down = ["They have come down in the world."]
    slay = ["A whole people has been destroyed."]
    fall = ["They are gone."]
    end = ["They will not return."]
    rise = [@(c) $"They have risen again at {c}."]
    restored = ["They have a realm again."]
    atWar = ["We are at war with them."]
    allied = ["They are our allies."]
    revolt = null
}

// One people's voice with ONE line drawn from every pool, so callers keep the old shape: voice(n, seed).take(city),
// voice(n, seed).warOn. Pass a per-occurrence seed (court.seedOf); the same seed gives the same lines.
function voice(name, seed = "") {
    let src = V?[name] ?? V?[K.template(name)] ?? PLAIN   // every evil faction has its own entry (court_voice_kin)
    let out = {}
    foreach (slot, pool in src)
        out[slot] <- slot == "revolt" ? pool : C.draw(pool, [name, slot, seed])
    return out
}

// a stable hash of any number of strings, so one event always picks the same wording
function hash(parts) {
    local h = 5381
    foreach (p in parts) {
        let s = $"{p}"
        for (local i = 0; i < s.len(); ++i)
            h = ((h * 33) ^ s[i]) & 0x7fffffff
    }
    return h
}

function pick(list, parts) {
    return list[hash(parts) % list.len()]
}

function short(name) {
    if (name == "slave" || name == "")
        return "the Rebels"
    return T.FAC?[name]?.short ?? name
}

function people(name) {
    if (name == "slave" || name == "")
        return "the rebels"
    return T.FAC?[name]?.people ?? name
}

// sentence-joining that drops empty parts
let NUMBER = { [1] = "one", [2] = "two", [3] = "three", [4] = "four", [5] = "five", [6] = "six" }

function sentences(list) {
    local out = ""
    foreach (s in list) {
        if (s == null || s == "")
            continue
        // every part is a sentence: a part that opens on a name like "the Holy Roman Empire" gets its capital (2026-11-25)
        out += (out == "" ? "" : " ") + s.slice(0, 1).toupper() + s.slice(1)
    }
    return out
}

// ---- composing (court voice, 2026-11-25) -------------------------------------------------------------------------------
// Every composer takes a trailing seed (court.seedOf(send key, turn[, x, y])) and draws each title and each sentence slot
// with court.draw(pool, [seed, slot]). Two-sided letters add the court's live-relation lead for each side (relLine) and
// the court's reaction to the matchup (court.reaction); fit() keeps the body inside 4 sentences by dropping the least
// important parts first.

const MAX_TITLE = 40
const MAX_SENTENCES = 4
const KEEP = 9   // a part with this priority is never dropped

// sentences in a text: a . ! or ? followed by a space or the end (an ellipsis counts as none)
function countSentences(s) {
    local n = 0
    let len = s.len()
    for (local i = 0; i < len; ++i) {
        let ch = s[i]
        if (ch != '.' && ch != '!' && ch != '?')
            continue
        if (i + 1 < len && s[i + 1] != ' ')
            continue
        if (i > 0 && s[i - 1] == '.')
            continue
        n++
    }
    return (n == 0 && len > 0) ? 1 : n
}

// parts = [[text, priority], ...] in reading order. Drops the lowest priority part (the later one on a tie) until the
// body has at most `most` sentences; KEEP parts stay. Empty parts are skipped.
function fit(parts, most = MAX_SENTENCES) {
    let live = []
    local total = 0
    foreach (p in parts) {
        let s = p[0]
        if (s == null || s == "")
            continue
        let n = countSentences(s)
        live.append({ text = s, prio = p[1], n })
        total += n
    }
    while (total > most) {
        local at = -1
        foreach (i, p in live)
            if (p.prio < KEEP && (at < 0 || p.prio <= live[at].prio))
                at = i
        if (at < 0)
            break
        total -= live[at].n
        live.remove(at)
    }
    return sentences(live.map(@(p) p.text))
}

// the title drawn from `list` (built strings) if it fits the engine's 40 characters, else the first that fits, else the
// shortest one cut down
function fitTitle(list, seed) {
    if (list.len() == 0)
        return ""
    let drawn = C.draw(list, [seed, "title"])
    if (drawn.len() <= MAX_TITLE)
        return drawn
    local best = drawn
    foreach (s in list) {
        if (s.len() <= MAX_TITLE)
            return s
        if (s.len() < best.len())
            best = s
    }
    return best.slice(0, MAX_TITLE - 3) + "..."
}

// the seed a composer uses: the caller's, else one made of the letter's own parts (strings only)
function seedOr(seed, parts) {
    if (seed != null && seed != "")
        return seed
    local s = ""
    foreach (i, p in parts)
        s += (i == 0 ? "" : "|") + $"{p}"
    return s
}

// The court's live-relation lead for one people, "" when we are neither allied with them nor at war with them (and
// always for the rebels). A lead that opens with a pronoun ("We are at war with them ...") gets the people named in
// front of it, so a letter with two sides still says who it is about.
let LEAD_FRAME = [
    @(P) $"As for {P}, "
    @(P) $"Touching {P}, "
    @(P) $"On the matter of {P}, "
    @(P) $"Of {P}, the chancery adds that "
]
let LEAD_LOWER = { We = true, They = true, Our = true, Their = true, It = true, There = true, Every = true, Nobody = true, This = true, The = true }
function relLine(name, seed) {
    if (name == null || name == "" || name == "slave")
        return ""
    let s = C.relLead(name, seed)
    if (s == null || s == "")
        return ""
    // a voiced people's own atWar / allied lines already name them: frame only the generic band leads (lead, 2026-11-25)
    if (name in V)
        return s
    let sp = s.indexof(" ")
    let first = sp == null ? s : s.slice(0, sp)
    if (!(first in LEAD_LOWER))
        return s
    return C.draw(LEAD_FRAME, [seed, name, "frame"])(people(name)) + s.slice(0, 1).tolower() + s.slice(1)
}

// ---- composers -----------------------------------------------------------------------------------------------------------

// A2: an original capital changed hands. Pools: letters_data CAPITAL_TITLE, CAPITAL_FELL.
function capitalFell(city, was, now, seed = "") {
    let sd = seedOr(seed, ["capital", city, was, now])
    return {
        title = fitTitle(T.CAPITAL_TITLE.map(@(f) f(city, short(now))), sd)
        body = fit([
            [C.draw(T.CAPITAL_FELL, [sd, "open"])(city, people(was), people(now)), KEEP],
            [voice(now, sd).take(city), 4],
            [voice(was, sd).lose(city), 3],
            [relLine(now, sd), 5],
            [relLine(was, sd), 5],
            [C.reaction(now, was, sd), 6]
        ])
    }
}

// D3 opener: the Shadow (undead / hell / forest) took a city. letters_data SHADOW by group; old = people phrase of the
// loser, name = the occupier ("" when nobody stands in the city)
function shadowLine(now, city, region, old, name, seed = "") {
    let sd = seedOr(seed, ["shadow", city, now])
    local pool = null
    local who = name ?? ""
    if (now == "hell" && who == "")
        pool = T.SHADOW.hell_anon
    else if (K.isBeast(now) && who == "") {
        pool = T.SHADOW.beasts
        who = "its warlord"
    }
    else
        pool = T.SHADOW?[T.FAC?[now]?.grp ?? ""] ?? T.SHADOW.undead
    return C.draw(pool, [sd, "shadow"])(city, region, old, who)
}

// D3: the letter; opener = shadowLine()
function shadowTook(city, was, now, opener, seed = "") {
    let sd = seedOr(seed, ["shadow", city, was, now])
    return {
        title = fitTitle(T.SHADOW_TITLE.map(@(f) f(city, short(now))), sd)
        body = fit([
            [opener, KEEP],
            [voice(was, sd).lose(city), 3],
            [relLine(was, sd), 5],
            [relLine(now, sd), 5],
            [C.reaction(now, was, sd), 6]
        ])
    }
}

// E1: the player lost a whole realm region. Pools: letters_data REGION_LOST_T, REGION_LOST_B.
let REGION_LOST_CLOSE = [
    "The survivors are asking where the army was."
    "The Sejm is asking whose fault it was, loudly."
    "The refugees are on the roads, and the Crown owes them an answer."
    "The hetmans have been summoned to explain themselves."
    "The court wants it back, and soon."
]
function regionLost(region, by, seed = "") {
    let sd = seedOr(seed, ["regionlost", region, by])
    return {
        title = fitTitle(T.REGION_LOST_T.map(@(f) f(region, short(by))), sd)
        body = fit([
            [C.draw(T.REGION_LOST_B, [sd, "open"])(region, people(by)), KEEP],
            [voice(by, sd).take(region), 3],
            [relLine(by, sd), 5],
            [C.reaction(by, "commonwealth", sd), 6],
            [C.draw(REGION_LOST_CLOSE, [sd, "close"]), 4]
        ])
    }
}

// A3: down to the last city. Opener pool: letters_data LAST_CITY.
let LAST_T = [
    @(s) $"{s}: One City Left"
    @(s) $"{s} at the Brink"
    @(s) $"The Last Stand of {s}"
    @(s) $"{s} Down to One City"
    @(s) $"The Last Walls of {s}"
]
let LAST_REMARK = {
    self = [
        "The Crown will not let it be the last."
        "Every sabre we have left is riding to it."
        "The Sejm has stopped arguing, which tells you how bad it is."
        "We have been here before, and we came back."
    ]
    liked = [
        "The court is sending prayers, and would send more if it could."
        "The court grieves for them, and hopes the walls hold."
        "Good people, at the edge of ruin: the court wishes them luck."
        "If they fall, the world will be poorer, and the court will say so."
    ]
    disliked = [
        "The court will not pretend to be heartbroken."
        "The court is watching with interest, and not much sympathy."
        "Nobody at court is weeping."
        "The court suspects they will blame everyone but themselves."
    ]
    appalled = [
        "The court is praying the walls do not hold."
        "One more push, the court says, and the world will be cleaner for it."
        "Every decent people should lend a hand to whoever is at those walls."
        "The court has ordered the bells rung for the day it falls."
    ]
    neutral = [
        "The court noted it, and turned the page."
        "Whether the city holds is not the court's concern."
        "The chancery will keep the file open a little longer."
        "The court does not much mind how it ends."
    ]
}
function lastCity(name, city, seed = "") {
    let sd = seedOr(seed, ["lastcity", name, city])
    return {
        title = fitTitle(LAST_T.map(@(f) f(short(name))), sd)
        body = fit([
            [C.draw(T.LAST_CITY, [sd, "open"])(people(name), city), KEEP],
            [voice(name, sd).last(city), 8],
            [relLine(name, sd), 5],
            [C.draw(LAST_REMARK[C.band(name)], [sd, "remark"]), 6]
        ])
    }
}

// D4: war between two great powers; lead = the opening sentence (letters_world draws it from letters_data WAR), "" =
// a plain one. The court's view of the pair: court.reaction(declarer, target).
let WAR_T = [
    @(a, b) $"War: {a} Against {b}"
    @(a, b) $"{a} Against {b}"
    @(a, b) $"{a} and {b} at War"
    @(a, b) $"War Between {a} and {b}"
    @(a, b) $"{a} Versus {b}"
]
function war(a, b, lead, seed = "") {
    let sd = seedOr(seed, ["war", a, b])
    let open = (lead != null && lead != "") ? lead : C.draw(T.WAR.plain, [sd, "open"])(people(a), people(b))
    return {
        title = fitTitle(WAR_T.map(@(f) f(short(a), short(b))), sd)
        body = fit([
            [open, KEEP],
            [voice(a, sd).war, 3],
            [voice(b, sd).warOn, 2],
            [relLine(a, sd), 5],
            [relLine(b, sd), 5],
            [C.reaction(a, b, sd), 6]
        ])
    }
}

// alliance: no winner, so the court's view of the pair is its own pool, by the two bands in either order
let ALLY_T = [
    @(a, b) $"Alliance: {a} and {b}"
    @(a, b) $"An Oath Between {a} and {b}"
    @(a, b) $"A Pact Between {a} and {b}"
    @(a, b) $"{a} and {b} Allied"
    @(a, b) $"{a} and {b} Swear an Oath"
]
let BAND_ORDER = { self = 0, liked = 1, disliked = 2, appalled = 3, neutral = 4 }
let ALLY_PAIR = {
    ["self+self"] = [
        "The court has signed a treaty with itself, which the chancery calls efficient."
        "We are allied with ourselves, and the Sejm still found something to argue about."
        "A pact between Poland and Poland: the court considers it binding."
        "The chancery has filed this one under formalities."
    ],
    ["self+liked"] = [
        "The court is proud of this one."
        "The Sejm passed this treaty with cheers."
        "Good company, and the court intends to keep it."
        "The Crown has chosen its friends well."
    ],
    ["self+disliked"] = [
        "The court signed it with a steady hand and a straight face."
        "Necessity makes strange partners, and the court has found one."
        "The Sejm ratified it, holding its nose."
        "The court will keep its word, and an eye on theirs."
    ],
    ["self+appalled"] = [
        "God forgive us, the court signed it."
        "The priests refused to bless the treaty, and nobody blames them."
        "The court will not speak of this pact above a whisper."
        "The Sejm ratified it in a closed session, and nobody admits to voting for it."
    ],
    ["self+neutral"] = [
        "The court signed it without much thought."
        "A treaty of convenience, the chancery says."
        "The court sees no harm in it."
        "The Sejm approved it between two more interesting debates."
    ],
    ["liked+liked"] = [
        "Two friends of the Crown in one treaty: the court approves warmly."
        "The court could not have chosen better partners for them."
        "Good company keeps good company, and the court is glad of it."
        "The Sejm drank to both of them, and then to the treaty."
    ],
    ["liked+disliked"] = [
        "The court hopes our friends know what they are doing."
        "The court would have advised against it, had anyone asked."
        "Our friends have chosen strange company, and the court is watching to see who changes whom."
        "The court will not scold friends in public; in private it is another matter."
    ],
    ["liked+appalled"] = [
        "The court is appalled, and has said so to our friends' envoys."
        "Friends of the Crown in bed with that filth: the court is lost for words, and then finds several."
        "The priests are praying for our friends' souls, and the chancery for their good sense."
        "The court will be asking questions, and it expects answers."
    ],
    ["liked+neutral"] = [
        "The court wishes them well."
        "The court sees no harm in it."
        "A sensible arrangement, the chancery thinks."
        "The court has no objection, and our friends did not ask for one."
    ],
    ["disliked+disliked"] = [
        "Two nuisances have found each other, and the court is not surprised."
        "The court expects this pact to last until one of them finds a better offer."
        "Birds of a feather, the chancery notes."
        "The court will watch them both, which saves time."
    ],
    ["disliked+appalled"] = [
        "The court always suspected as much of them."
        "It is a match the court finds disgusting, and not at all surprising."
        "They deserve each other, and the court hopes they get each other."
        "The court has moved them both a little further down its list."
    ],
    ["disliked+neutral"] = [
        "The court does not much care."
        "The chancery noted it, between more pressing letters."
        "The court will see whether it lasts the winter."
        "Nobody at court was asked, and nobody at court minds."
    ],
    ["appalled+appalled"] = [
        "The filth has made a compact with the filth, and the court is not reassured."
        "Two plagues have joined hands, and every decent people should take note."
        "The court would prefer them killing each other, and expects they will be, soon enough."
        "The priests call it an unholy pact, and for once nobody is arguing."
    ],
    ["appalled+neutral"] = [
        "The court pities whoever signed it, and fears for them a little."
        "No good will come of it, and the court expects to be proved right."
        "The court wonders what was promised, and what will be eaten."
        "Somebody has made a terrible mistake, and the court suspects they will learn it soon."
    ],
    ["neutral+neutral"] = [
        "The court does not much care."
        "The chancery filed it with the weather reports."
        "A treaty between people the court rarely thinks about."
        "The court notes it, and goes back to more interesting matters."
    ],
}
function pairKey(a, b) {
    let x = C.band(a)
    let y = C.band(b)
    return (BAND_ORDER?[x] ?? 4) <= (BAND_ORDER?[y] ?? 4) ? $"{x}+{y}" : $"{y}+{x}"
}
function alliance(a, b, lead, seed = "") {
    let sd = seedOr(seed, ["ally", a, b])
    let open = (lead != null && lead != "") ? lead : C.draw(T.ALLY.plain, [sd, "open"])(people(a), people(b))
    return {
        title = fitTitle(ALLY_T.map(@(f) f(short(a), short(b))), sd)
        body = fit([
            [open, KEEP],
            [voice(a, sd).ally, 3],
            [voice(b, sd).ally, 2],
            [relLine(a, sd), 5],
            [relLine(b, sd), 5],
            [C.draw(ALLY_PAIR?[pairKey(a, b)] ?? [], [sd, "pair"]), 6]
        ])
    }
}

// rank change: the faction's own line after the body letters_world built
function rankLine(name, up, seed = "") {
    let v = voice(name, seed)
    return up ? v.up : v.down
}

// B1: a famous battlefield. win / lose are display names (people phrases); o.win / o.lose the engine names, or null.
// Every sentence is ONE sentence, so the court's reaction and a relation lead fit beside it.
let FIELD_TITLES = T.FIELD_TITLE
// normal beat normal / dark beat dark: who beat whom. (winner, loser, place)
let FIELD_OPEN = [
    @(w, l, p) $"{T.cap(w)} broke {l} near {p}, and the field is red as far as the eye can see."
    @(w, l, p) $"Near {p}, {l} met {w} and were cut to pieces."
    @(w, l, p) $"The armies of {w} and {l} clashed near {p}, and {w} held the field when the sun went down."
    @(w, l, p) $"{T.cap(l)} will remember {p}, because {w} slaughtered them there."
    @(w, l, p) $"{T.cap(w)} and {l} fought from dawn to dusk near {p}, until {l} fled and {w} were left counting their dead."
    @(w, l, p) $"Our observers write from {p}: {l} were routed by {w}, and the field is heaped with the slain."
    @(w, l, p) $"Near {p} the lines of {l} gave way at last, and {w} cut down the men who ran."
    @(w, l, p) $"The chancery has the report from {p}: {w} won, {l} paid for it, and the crows are fat."
]
// the dead will rise (follows FIELD_OPEN or FIELD_DARK_LEFT)
let FIELD_RISE = [
    "Not all the dead found peace, and the undead will rise from this stained ground."
    "Too many died too badly, and something under the turned earth means to walk."
    "The crows have not dared to land, because the fallen will not stay fallen."
    "The night after the battle the bodies began to twitch, and they will rise."
    "Nobody stayed to bury the dead, and the dead have noticed: they will not stay down."
    "Our priests warn that this field will not keep its dead, and our priests are rarely wrong about such things."
]
// dark beat dark: nothing rises
let FIELD_STILL = [
    "The fallen were creatures of the dark already, and no dark power can raise that evil twice."
    "The slain were of the dark already, so nothing will rise from this field."
    "Dark fought dark here, and the dark has nothing left to give back: the field stays still."
    "No power can raise what was already raised once, and the bones will stay where they fell."
]
// normal beat normal, and the dead stay down (the 20% case)
let FIELD_REST = [
    "The fallen were buried with every rite their people know, and this time the ground keeps its dead."
    "Priests walked the field for three days and blessed every grave, so nothing will rise here."
    "The victors dug long graves and said the old words over them, and the dead sleep soundly."
    "Pyres burned through the night, and by morning there was nothing left to rise."
    "Both sides sent men under truce to gather their fallen, and the field will stay quiet."
]
// a normal faction beat a dark power: nothing rises. (winner, dark host, faith of the winners, place)
let FIELD_GUARDED = [
    @(w, d, f, p) $"There was a great battle near {p} between {f} and {d}, and {w} took every care that the dark ones cannot rise again."
    @(w, d, f, p) $"{T.cap(f)} met {d} near {p} and held the field, then burned the dark dead to ash and salted the ground so that nothing rises."
    @(w, d, f, p) $"{T.cap(w)} broke {d} near {p}, and every fallen enemy was beheaded and burned before the victors made camp: nothing will rise."
    @(w, d, f, p) $"{T.cap(f)} won a great battle against {d} near {p}, and {w} kept watch until the last pyre burned out, so the dark ones will not rise again."
    @(w, d, f, p) $"Near {p}, {d} broke against the lines of {w}, who knew their enemy well: the bodies were burned, the ground blessed, and nothing will rise."
    @(w, d, f, p) $"{T.cap(w)} beat {d} near {p}, and their priests walked the field with torches all night so that no dark thing would rise."
]
// a dark power won and nothing rises, a pool per dark power. (faith of the losers, place)
let FIELD_FEAST = {
    forest = [
        @(f, p) $"The beasts won the day near {p} and ate well, and nothing rises from a feast."
        @(f, p) $"The beasts overran {f} near {p} and feasted for three days, and bones picked that clean do not rise."
        @(f, p) $"Near {p} the beasts tore {f} apart and ate what they killed, so there is not enough left of the dead to rise."
        @(f, p) $"The herds triumphed over {f} near {p}, and by dawn the field was picked too clean for anything to rise."
    ]
    undead = [
        @(f, p) $"The Undead won the day near {p} and marched on, trampling the bodies into paste, so no warrior remains to be raised."
        @(f, p) $"The Undead broke {f} near {p} and took the fallen into their own ranks before sunset, so nothing is left on the field to rise."
        @(f, p) $"Near {p} the Undead swept over {f} without ever stopping, and what was left of the slain was ground into the mud past all raising."
        @(f, p) $"The Undead won near {p}, and their necromancers claimed every corpse worth claiming, so nothing more will rise here."
    ]
    hell = [
        @(f, p) $"The demons of Hell triumphed over {f} near {p} and erased every trace of them: they shall not walk again."
        @(f, p) $"The Hell Host crushed {f} near {p} and set the whole field on fire, and nothing walks out of those flames."
        @(f, p) $"Near {p} the demons of Hell broke {f} and dragged the fallen down with them, body and soul, so they shall not walk again."
        @(f, p) $"{T.cap(f)} were beaten by the demons of Hell near {p}, and the demons left no bodies behind to rise, only scorched earth."
    ]
}
// a dark power won, and the dead it left behind rise. (dark host, faith of the losers, place); FIELD_RISE follows
let FIELD_DARK_LEFT = [
    @(d, f, p) $"{T.cap(d)} broke {f} near {p} and moved on before their work was done."
    @(d, f, p) $"{T.cap(d)} won the day near {p} but left the field in haste, and {f} lie where they fell."
    @(d, f, p) $"{T.cap(d)} routed {f} near {p} and pressed on after the survivors, leaving the slain unburied."
    @(d, f, p) $"The field near {p} belongs to {d} now, though they did not stay to claim it, and {f} lie there in heaps."
    @(d, f, p) $"{T.cap(d)} won near {p} and moved on in the night, leaving their dead many and restless."
]

// o = { kind, rises, dark, faith, salt, win, lose } from battlefield_dead.outcome() + letters_world (2026-11-25):
//   plain     normal beat normal          rises: FIELD_OPEN + FIELD_RISE, else FIELD_OPEN + FIELD_REST
//   guarded   normal beat a dark power    never rises: FIELD_GUARDED
//   dark_won  a dark power beat normal    rises: FIELD_DARK_LEFT + FIELD_RISE, else FIELD_FEAST[dark]
//   dark_only dark beat dark              never rises: FIELD_OPEN + FIELD_STILL
// plus the court's reaction to the matchup and a relation lead per side. seed "" = seeded by the field (o.salt).
function field(win, lose, place, o, seed = "") {
    let sd = seedOr(seed, [win, lose, place, o?.salt ?? ""])
    let d = @(pool, slot) C.draw(pool, [sd, slot])
    let dk = K.template(o?.dark ?? "")   // horde split 2026-12-11: the kind's host name and feast lines
    let dark = (dk in T.DARK_HOST) ? T.DARK_HOST[dk] : "the dark ones"
    let faith = o?.faith ?? "the living"
    local main = ""
    local close = ""
    if (o.kind == "guarded")
        main = d(FIELD_GUARDED, "guard")(win, dark, faith, place)
    else if (o.kind == "dark_won" && o.rises) {
        main = d(FIELD_DARK_LEFT, "left")(dark, faith, place)
        close = d(FIELD_RISE, "rise")
    }
    else if (o.kind == "dark_won")
        main = (dk in FIELD_FEAST) ? d(FIELD_FEAST[dk], "feast")(faith, place) : d(FIELD_DARK_LEFT, "left")(dark, faith, place)
    else if (o.kind == "dark_only") {
        main = d(FIELD_OPEN, "open")(win, lose, place)
        close = d(FIELD_STILL, "still")
    }
    else {
        main = d(FIELD_OPEN, "open")(win, lose, place)
        close = d(o.rises ? FIELD_RISE : FIELD_REST, "end")
    }
    let wn = o?.win ?? ""
    let ln = o?.lose ?? ""
    return {
        title = fitTitle(FIELD_TITLES.map(@(f) f(place)), sd)
        body = fit([
            [main, KEEP],
            [close, KEEP],
            [relLine(wn, sd), 5],
            [relLine(ln, sd), 4],
            [C.reaction(wn, ln, sd), 6]
        ])
    }
}

// ---- revival letters ---------------------------------------------------------------------------------------------------

// a faction destroyed (it will rise again)
let DEFEAT_T = [
    @(v, k) $"{v} Destroyed by {k}"
    @(v, k) $"The End of {v}?"
    @(v, k) $"The Fall of {v}"
    @(v, k) $"{v} Wiped From the Map"
    @(v, k) $"{v} Falls, For Now"
]
let DEFEAT_OPEN = [
    @(v, k) $"{T.cap(k)} destroyed {v}."
    @(v, k) $"{T.cap(v)} were wiped from the map by {k}."
    @(v, k) $"It is over for {v}: {k} took the last of their lands."
    @(v, k) $"The last town of {v} fell to {k}, and their realm with it."
    @(v, k) $"{T.cap(k)} finished off {v}, town by town."
]
let DEFEAT_CODA = [
    "Some say they will be back."
    "Their scattered people have not forgotten."
    "Few at court believe this is truly the end."
    "The chancery is keeping their file open, since such peoples have a way of returning."
    "Their exiles already talk of the day they come home."
]
function defeated(victim, killer, seed = "") {
    let sd = seedOr(seed, ["defeat", victim, killer])
    return {
        title = fitTitle(DEFEAT_T.map(@(f) f(short(victim), short(killer))), sd)
        body = fit([
            [C.draw(DEFEAT_OPEN, [sd, "open"])(people(victim), people(killer)), KEEP],
            [voice(killer, sd).slay, 3],
            [voice(victim, sd).fall, 2],
            [relLine(killer, sd), 5],
            [relLine(victim, sd), 4],
            [C.reaction(killer, victim, sd), 6],
            [C.draw(DEFEAT_CODA, [sd, "coda"]), 8]
        ])
    }
}

// the final, fourth defeat: the SHORT name of the victim (user, 2026-11-16)
let FINAL_T = [
    @(v, k) $"{v}: The Last Defeat"
    @(v, k) $"{v} Ended for Good by {k}"
    @(v, k) $"No Return for {v}"
    @(v, k) $"The Final Fall of {v}"
    @(v, k) $"{v} Gone for Good"
]
let FINAL_OPEN = [
    @(v, k) $"{T.cap(k)} defeated {v} for the last time."
    @(v, k) $"{T.cap(v)} fell to {k} for the fourth time, and the last."
    @(v, k) $"{T.cap(k)} ended {v}, and this time it is the end."
    @(v, k) $"For {v} it is over: {k} saw to it a fourth and final time."
]
let FINAL_CODA = [
    "Three times they rose from ruin; there will be no fourth."
    "They came back three times, and they will not come back again."
    "The chancery has closed their file for good."
    "Whatever was left of them has scattered past all gathering."
    "There is nobody left to raise their banner again."
]
function finalDefeat(victim, killer, seed = "") {
    let sd = seedOr(seed, ["final", victim, killer])
    return {
        title = fitTitle(FINAL_T.map(@(f) f(short(victim), short(killer))), sd)
        body = fit([
            [C.draw(FINAL_OPEN, [sd, "open"])(short(victim), people(killer)), KEEP],
            [voice(killer, sd).slay, 3],
            [C.draw(FINAL_CODA, [sd, "coda"]), 8],
            [voice(victim, sd).end, 4],
            [relLine(killer, sd), 5],
            [relLine(victim, sd), 2],
            [C.reaction(killer, victim, sd), 6]
        ])
    }
}

// slaughtered: destroyed while the whole home realm is in evil hands (holder = who holds it)
let SLAUGHTER_T = [
    @(v) $"{v}: Slaughtered to the Bone"
    @(v) $"The Annihilation of {v}"
    @(v) $"The End of {v}"
    @(v) $"{v} Put to the Sword"
    @(v) $"Nothing Left of {v}"
]
let SLAUGHTER_OPEN = [
    @(v, k, h) $"{T.cap(k)} struck the last blow against {v}, and {h} hold their homeland."
    @(v, k, h) $"{T.cap(v)} fell to {k}, and their homeland belongs to {h} now."
    @(v, k, h) $"The last of {v} fell to {k}, with {h} already camped in their homeland."
    @(v, k, h) $"{T.cap(k)} finished {v}, and the homeland they would have risen from is held by {h}."
]
let SLAUGHTER_CODA = [
    "Nothing is left of their people, and the land belongs to the dark now."
    "There will be no return, for the land they would rise from belongs to the dark."
    "Their homeland is dark ground now, and nobody rises from that."
    "The chancery has closed their file, and there is nobody left to reopen it."
    "Their towns are graveyards now, and the graves there do not stay closed."
]
function slaughtered(victim, killer, holder, seed = "") {
    let sd = seedOr(seed, ["slaughter", victim, killer, holder])
    return {
        title = fitTitle(SLAUGHTER_T.map(@(f) f(short(victim))), sd)
        body = fit([
            [C.draw(SLAUGHTER_OPEN, [sd, "open"])(short(victim), people(killer), people(holder)), KEEP],
            [voice(holder, sd).slay, 3],
            [C.draw(SLAUGHTER_CODA, [sd, "coda"]), 8],
            [relLine(killer, sd), 5],
            [relLine(victim, sd), 2],
            [C.reaction(killer, victim, sd), 6]
        ])
    }
}

// the revolt rises: who revolted from whom (holder = who holds the capital now, "" = nobody)
let RISE_ARMIES = [
    @(num, host, rn, against) $"{T.cap(num)} {host} of the {rn} took the field{against}."
    @(num, host, rn, against) $"The {rn} put {num} {host} in the field{against}."
    @(num, host, rn, against) $"{T.cap(num)} {host} marched out under the banner of the {rn}{against}."
    @(num, host, rn, against) $"The {rn} raised {num} {host}{against}, and more are said to be coming."
]
function rise(name, holder, city, revoltName, armies, seed = "") {
    let sd = seedOr(seed, ["rise", name, holder, city])
    let h = holder ?? ""
    let rn = revoltName ?? short(name)
    let num = NUMBER?[armies] ?? $"{armies}"
    let host = armies == 1 ? "army" : "armies"
    let against = h == "" ? "" : (h == "slave" ? " against the rebels who hold it" : $" against {people(h)}")
    let titles = [$"Uprising at {city}", $"Revolt in {city}: {rn}", $"{short(name)} Rises Again", $"{short(name)} Returns at {city}"]
    if (h != "")
        titles.append($"Revolt Against {short(h)}: the {rn}")
    return {
        title = fitTitle(titles, sd)
        body = fit([
            [voice(name, sd).rise(city), KEEP],
            [C.draw(RISE_ARMIES, [sd, "armies"])(num, host, rn, against), 8],
            [(h == "" || h == "slave") ? "" : voice(h, sd).warOn, 3],
            [relLine(name, sd), 5],
            [relLine(h, sd), 4],
            [h == "" ? "" : C.reaction(name, h, sd), 6]
        ])
    }
}

// the revolt has won its realm back
let RESTORED_T = [
    @(n, rn) $"{n} Restored"
    @(n, rn) $"The {rn} Prevails"
    @(n, rn) $"A Realm Again for {n}"
    @(n, rn) $"{n} Is Back"
    @(n, rn) $"The Return of {n}"
]
let RESTORED_NEW = [
    @(nn) $"It is now the {nn}."
    @(nn) $"It calls itself the {nn} now."
    @(nn) $"The chancery must now address it as the {nn}."
    @(nn) $"Its envoys ask to be received as the {nn}."
]
let RESTORED_REMARK = {
    self = [
        "The Crown is restored, and the court remembers who stood by it."
        "We are back, and the Sejm has already found something to argue about."
        "The Rzeczpospolita has a realm again, as it always will."
        "The court gives thanks, and then gets back to work."
    ]
    liked = [
        "The court is delighted, and has sent its congratulations."
        "Good: the world was poorer without them."
        "The Sejm drank to them, which it does not do for everybody."
        "The court always said they would be back."
    ]
    disliked = [
        "The court had hoped for a longer silence."
        "The court will send the usual congratulations, and not a word more."
        "They are back, and no doubt as tiresome as before."
        "The chancery has dusted off their file, with a sigh."
    ]
    appalled = [
        "God help their neighbours."
        "The court had prayed they were gone for good."
        "The filth is back, and the border garrisons have been told."
        "The priests call it a punishment, and the court cannot think of a better word."
    ]
    neutral = [
        "The court notes it."
        "The chancery has reopened their file."
        "Whether this matters, the court will learn in time."
        "Nobody at court had missed them, but nobody minds either."
    ]
}
function restored(name, revoltName, newName, seed = "") {
    let sd = seedOr(seed, ["restored", name])
    let rn = revoltName ?? short(name)
    let nn = newName ?? ""
    return {
        title = fitTitle(RESTORED_T.map(@(f) f(short(name), rn)), sd)
        body = fit([
            [voice(name, sd).restored, KEEP],
            [nn != "" ? C.draw(RESTORED_NEW, [sd, "new"])(nn) : "", 8],
            [relLine(name, sd), 5],
            [C.draw(RESTORED_REMARK[C.band(name)], [sd, "remark"]), 6]
        ])
    }
}

function revoltOf(name) {
    return voice(name)?.revolt
}

// ---- the Commonwealth's own letters (texts in letters_data) -------------------------------------------------------------

// school rules: kind = up1 / up2 / down / gone / pen / penEnd (letters_data BOON_T, BOON_B)
function boon(kind, label, n, text, seed = "") {
    let sd = seedOr(seed, ["rule", label, kind])
    return {
        title = fitTitle(T.BOON_T[kind].map(@(f) f(label)), sd)
        body = C.draw(T.BOON_B[kind], [sd, "body"])(label, n, text)
    }
}

// C4: an ethnic mercenary tier switched on (who = "Elven and Dwarven hosts")
function merc(who, seed = "") {
    let sd = seedOr(seed, ["merc", who])
    return {
        title = fitTitle(T.MERC_T.map(@(f) f(who)), sd)
        body = C.draw(T.MERC_B, [sd, "body"])(who)
    }
}

// C3: a general climbed the career ladder. lvl 1..6, name = his full name, who = the name in the title, rank = the rank
function career(lvl, name, who, rank, seed = "") {
    let sd = seedOr(seed, ["career", name, lvl])
    return {
        title = fitTitle(T.CAREER_TITLE.map(@(f) f(rank, who)), sd)
        body = C.draw(T.CAREER_TEXT[lvl], [sd, "body"])(name, rank)
    }
}

// C2: a school finished establishing in a realm region
function schoolOpens(school, region, city, seed = "") {
    let sd = seedOr(seed, ["school", region, city])
    return {
        title = fitTitle(T.SCHOOL_OPENS_T.map(@(f) f(city)), sd)
        body = C.draw(T.SCHOOL_OPENS_B, [sd, "body"])(school, region, city)
    }
}

// E2: a school passed half of the schooled provinces
function schoolTop(school, pct, seed = "") {
    let sd = seedOr(seed, ["schooltop", school])
    return {
        title = fitTitle(T.SCHOOL_TOP_T.map(@(f) f(school)), sd)
        body = C.draw(T.SCHOOL_TOP_B, [sd, "body"])(school, pct)
    }
}

// C1: a general was given a region title
function regionTitleLetter(name, word, region, seed = "") {
    let sd = seedOr(seed, ["title", region, name])
    return {
        title = fitTitle(T.REGION_TITLE_T.map(@(f) f(word, region)), sd)
        body = C.draw(T.REGION_TITLE_B, [sd, "body"])(name, word, region)
    }
}

// ---- samples for the letter harness (script/dev/letter_matrix.nut) -----------------------------------------------------
// Every composer above and every letters_data text, with sample factions of every band on both sides, "nosuchfaction",
// the rebels and the longest place names. Needs no running campaign except the live relation (court guards it).
function letterSamples() {
    let out = []
    let add = function(family, m) {
        out.append({ family, title = m?.title ?? "", body = m?.body ?? "" })
    }
    let SIDES = ["commonwealth", "gondor", "thorns", "dominion", "europa", "noldor", "silvan", "adunaim", "yrch", "undead", "hell", "forest",
        "dunland", "slave", "nosuchfaction"]
    let PLACES = ["the Ruins of Constantinople", "Kiev", "Lombardy", "Altishar-Luin Marches"]
    let pairs = []
    foreach (a in SIDES)
        foreach (b in SIDES)
            if (a != b)
                pairs.append([a, b])
    let sd = @(kind, i) C.seedOf("sample", kind, i)
    let darkF = ["undead", "hell", "forest"]
    let darkL = ["yrch", "undead", "hell", "forest"]
    let regions = ["Ukraine", "the Holy Roman Empire", "Lesser Poland"]

    foreach (i, pr in pairs) {
        let place = PLACES[i % PLACES.len()]
        add("capital", capitalFell(place, pr[0], pr[1], sd("capital", i)))
        add("war", war(pr[0], pr[1], C.draw(T.WAR[i % 2 == 0 ? "plain" : "kin"], sd("waropen", i))(people(pr[0]), people(pr[1])), sd("war", i)))
        add("war", war(pr[0], pr[1], "", sd("war0", i)))
        add("alliance", alliance(pr[0], pr[1], C.draw(T.ALLY[i % 2 == 0 ? "plain" : "kin"], sd("allyopen", i))(people(pr[0]), people(pr[1])), sd("ally", i)))
        add("defeated", defeated(pr[1], pr[0], sd("defeat", i)))
        add("finalDefeat", finalDefeat(pr[1], pr[0], sd("final", i)))
        add("slaughtered", slaughtered(pr[1], pr[0], darkF[i % 3], sd("slaughter", i)))
        add("rise", rise(pr[0], pr[1], place, voice(pr[0])?.revolt?[0] ?? short(pr[0]), 1 + i % 4, sd("rise", i)))
    }
    foreach (i, n in SIDES) {
        for (local k = 0; k < 3; ++k) {
            let place = PLACES[(i + k) % PLACES.len()]
            add("regionLost", regionLost(place, n, sd($"regionlost{k}", i)))
            add("lastCity", lastCity(n, place, sd($"last{k}", i)))
            add("rise", rise(n, k == 0 ? "" : "slave", place, voice(n)?.revolt?[0] ?? short(n), 2 + k, sd($"rise{k}", i)))
            add("restored", restored(n, voice(n)?.revolt?[0] ?? short(n), k == 0 ? "" : $"Kingdom of {short(n)}", sd($"restored{k}", i)))
            add("rankLine", { title = $"Rank line {short(n)}", body = rankLine(n, k != 1, sd($"rank{k}", i)) })
        }
    }
    // the Shadow took a city: every dark power, with and without a named occupier
    foreach (i, was in SIDES) {
        foreach (j, now in ["undead", "hell", "forest"]) {
            if (was == now)
                continue
            let place = PLACES[(i + j) % PLACES.len()]
            let who = (i + j) % 2 == 0 ? "" : "Azazel the Flayer"
            let s = sd("shadow", i * 3 + j)
            add("shadow", shadowTook(place, was, now, shadowLine(now, place, "the Holy Roman Empire", people(was), who, s), s))
        }
    }
    // battlefields: every outcome kind, winner and loser of the right sort
    let normal = ["commonwealth", "gondor", "thorns", "europa", "noldor", "silvan", "dunland", "slave", "nosuchfaction", "dominion"]
    let faiths = ["the Polish", "the Eneidain", "the Elves", "the rebels", "the living"]
    let outcomes = [
        { kind = "plain", rises = true, dark = null }
        { kind = "plain", rises = false, dark = null }
        { kind = "guarded", rises = false, dark = "undead" }
        { kind = "guarded", rises = false, dark = "hell" }
        { kind = "guarded", rises = false, dark = "forest" }
        { kind = "dark_won", rises = true, dark = "undead" }
        { kind = "dark_won", rises = true, dark = "forest" }
        { kind = "dark_won", rises = false, dark = "undead" }
        { kind = "dark_won", rises = false, dark = "hell" }
        { kind = "dark_won", rises = false, dark = "forest" }
        { kind = "dark_won", rises = false, dark = "something" }
        { kind = "dark_only", rises = false, dark = "undead" }
    ]
    foreach (oi, oc in outcomes) {
        for (local k = 0; k < 4; ++k) {
            let i = oi * 4 + k
            local w = normal[i % normal.len()]
            local l = normal[(i + 3) % normal.len()]
            if (oc.kind == "guarded")
                l = oc.dark
            else if (oc.kind == "dark_won") {
                w = darkF.indexof(oc.dark) != null ? oc.dark : "yrch"
                l = normal[i % normal.len()]
            }
            else if (oc.kind == "dark_only") {
                w = darkF[k % 3]
                l = darkL[(k + 1) % 4]
            }
            let o = oc.__merge({ win = w, lose = l, faith = faiths[i % faiths.len()], salt = $"{i},{i * 7},{2200 + i},{k}" })
            add($"field/{oc.kind}", field(people(w), people(l), PLACES[i % PLACES.len()], o, sd("field", i)))
        }
    }
    // a field with no faction ids (display names only)
    add("field/plain", field("the victors", "their foes", "the field", { kind = "plain", rises = true, dark = null, win = null, lose = null }, sd("field", 999)))

    // the Commonwealth's own letters
    let labels = ["Polonus", "Britonus", "Romanus", "Burgher", "Native"]
    let effects = ["cavalry 15% cheaper, refresh 1 turn faster", "guns & artillery 15% cheaper, refresh 1 turn faster; guns & artillery trained as veterans"]
    foreach (kind in ["up1", "up2", "down", "gone", "pen", "penEnd"]) {
        foreach (i, label in labels) {
            for (local k = 0; k < 3; ++k) {
                let n = kind == "gone" ? 0 : (kind == "pen" ? 12 + k : (kind == "penEnd" ? 0 : 3 + k))
                let text = (kind == "gone" || kind == "penEnd") ? "" : (kind == "pen" ? "cavalry 15% dearer, refresh 1 turn slower" : effects[k % 2])
                add($"boon/{kind}", boon(kind, label, n, text, sd($"boon{kind}{k}", i)))
            }
        }
    }
    foreach (i, who in ["Elven hosts", "Elven, Wales, Dwarven, Northmen, Germany, Balkans, Italy, East and Greece hosts", "Germany and Italy hosts", "Allied hosts"])
        for (local k = 0; k < 3; ++k)
            add("merc", merc(who, sd($"merc{k}", i)))
    foreach (trait, ranks in T.CAREER_RANKS) {
        for (local lvl = 1; lvl < T.CAREER_TEXT.len(); ++lvl) {
            for (local k = 0; k < 3; ++k) {
                let who = k == 2 ? "Wisniowiecki-Korybut" : "Zamoyski"
                add($"career/{lvl}", career(lvl, $"Jan {who}", who, ranks[lvl], sd($"career{trait}{k}", lvl)))
            }
        }
    }
    foreach (i, city in ["the Ruins of Constantinople", "Gdansk", "Torun"])
        for (local k = 0; k < 3; ++k)
            add("schoolOpens", schoolOpens(labels[(i + k) % labels.len()], regions[k], city, sd($"school{k}", i)))
    foreach (i, label in labels)
        for (local k = 0; k < 3; ++k)
            add("schoolTop", schoolTop(label, 51 + k * 7, sd($"top{k}", i)))
    foreach (i, wr in [["Duke", "Bohemia"], ["Knyaz", "Ukraine"], ["Lord Proprietor", "Carolinas"], ["Voivode", "the Ruins of Constantinople"]])
        for (local k = 0; k < 3; ++k)
            add("regionTitle", regionTitleLetter(k == 2 ? "Jan Wisniowiecki-Korybut" : "Jan Zamoyski", wr[0], wr[1], sd($"title{k}", i)))
    // legacy single texts in letters_data (no caller in the mod)
    add("legacy", { title = C.draw(T.FIELD_TITLE, "legacy")("Lombardy"), body = T.FIELD_BODY("the Rohirrim", "the Clans of Uruks", "Lombardy") })
    add("legacy", { title = C.draw(T.FIELD_TITLE, "legacy2")("Kiev"), body = T.FIELD_BODY_EVIL("the Undead Scourge", "the Hell Host", "Kiev") })
    return out
}

return { V, voice, hash, pick, short, people, capitalFell, shadowTook, shadowLine, regionLost, lastCity, war, alliance, rankLine, field,
    defeated, finalDefeat, slaughtered, rise, restored, revoltOf, sentences, NUMBER, countSentences, fit, fitTitle, relLine,
    boon, merc, career, schoolOpens, schoolTop, regionTitleLetter, letterSamples }
