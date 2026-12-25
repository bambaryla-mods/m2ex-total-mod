// The King's Oath: which oaths are offered, when a death keeps one, and the words (2026-12-25; kings_oath.nut holds the
// state). No game access: everything here can be tested with made-up worlds (script/dev/kings_oath_test.nut).
//
// An oath = { kind, region, name }:  liberate (region = realm region id, name = as shown), peace, yield, dark.
// A world (ctx) = { regions = [{ id, name }] nearest first, far = the ones that lack more than LACKS_MAX, fewest first,
// free = { region id -> true }, dark = bool }

let U = require("ss63.util")
let CO = require("ss63.court")

const MIN_TURNS = 10       // "start no war" and "yield no province" need a reign this long
const DARK_GOAL = 5
const LACKS_MAX = 4        // a region offered lacks one to this many provinces, unless six men need more oaths

let same = @(a, b) a.kind == b.kind && a.region == b.region
let plain = @(kind) { kind, region = "", name = "" }

// may he still swear it? (a region freed meanwhile is no oath)
function valid(o, ctx) {
    return o != null && !(o.kind == "liberate" && (o.region in ctx.free))
}

// { seat -> oath or null }: a seat keeps its old oath while it is valid; the others get one each, every kind once before a
// second region is offered, and no two seats the same. The far regions are sworn only when nothing else is left (2026-12-25:
// six men may stand)
function deal(ctx, seats, old, seed) {
    let out = {}
    let used = []
    foreach (s in seats) {
        let o = old?[s]
        if (valid(o, ctx)) {
            out[s] <- o
            used.append(o)
        }
    }
    let asOaths = @(list) list.filter(@(r) !(r.id in ctx.free)).map(@(r) { kind = "liberate", region = r.id, name = r.name })
    let lands = asOaths(ctx.regions)
    let kinds = [plain("peace"), plain("yield")]
    if (ctx.dark)
        kinds.append(plain("dark"))
    if (lands.len() > 0)
        kinds.append(lands[0])
    kinds.sort(@(a, b) U.hash($"{seed}:{a.kind}") <=> U.hash($"{seed}:{b.kind}"))
    let pool = [].extend(kinds).extend(lands).extend(asOaths(ctx?.far ?? []))
    // a second region only when its kind is already there: kinds first, so a seat renewed later does not double one
    foreach (s in seats) {
        if (s in out)
            continue
        let fresh = pool.filter(@(o) used.findindex(@(u) same(u, o)) == null)
        let o = fresh.findvalue(@(x) used.findindex(@(u) u.kind == x.kind) == null) ?? fresh?[0]
        out[s] <- o
        if (o != null)
            used.append(o)
    }
    return out
}

// an oath still open when his reign ends
function atDeath(kind, turns) {
    if (kind == "liberate" || kind == "dark")
        return "broken"
    return turns >= MIN_TURNS ? "kept" : "void"
}

// "he swore ..." / "Swears ..."
function clause(o) {
    if (o == null)
        return "nothing"
    if (o.kind == "liberate")
        return $"to liberate {o.name}"
    if (o.kind == "peace")
        return "to start no war"
    if (o.kind == "yield")
        return "to yield no province"
    return $"to take {DARK_GOAL} provinces from the dark"
}

// what it asks, for the Sejm page and the Oaths page
function terms(o) {
    if (o == null)
        return ""
    if (o.kind == "liberate")
        return "every province of it ours before he dies"
    if (o.kind == "peace")
        return $"wars others start do not count; judged at his death, after {MIN_TURNS} years at least"
    if (o.kind == "yield")
        return $"not one, in all his reign; judged at his death, after {MIN_TURNS} years at least"
    return "from the undead, the Forest Herds or the Hell Host"
}

// --- the letters --------------------------------------------------------------------------------------------------------
let KEPT_T = ["The King Has Kept His Word", "An Oath Is Kept", "The Oathkeepers Ride to the King"]
let KEPT_DEAD_T = ["The Old King Kept His Word", "An Oath Is Kept", "A Reign Ends, Its Oath Kept"]
let KEPT_B = [
    @(n, c) $"{n} swore {c}, and it is done."
    @(n, c) $"The Sejm remembers what {n} swore when it chose him: {c}. He has kept his word."
    @(n, c) $"{n} swore {c} before the whole Sejm. Today the marshal struck the oath from the list of things promised and wrote it among the things done."
]
let ARMY = {
    now = "The Oathkeepers serve only those who keep theirs. Twenty companies of them are coming to the capital to serve him."
    after = "The Oathkeepers came too late to serve him. Twenty companies of them will serve his successor instead."
}
let BROKEN_T = ["The King Has Broken His Oath", "An Oath Is Broken", "The King's Word Is Not Kept"]
let BROKEN_B = {
    liberate = [
        @(n, c) $"{n} swore {c}, and his reign ended with it undone."
        @(n, c) $"The reign of {n} is over, and what he swore to the Sejm was never done: {c}."
    ]
    dark = [
        @(n, c) $"{n} swore {c}, and his reign ended before he had done it."
        @(n, c) $"The reign of {n} is over, and the dark still holds what he swore to take from it."
    ]
    peace = [
        @(n, c) $"{n} swore {c}. Now he has declared one, and every deputy who voted for him has heard."
        @(n, c) $"The heralds have carried our declaration of war, and with it the end of the oath {n} gave to the Sejm: {c}."
    ],
    ["yield"] = [
        @(n, c) $"{n} swore {c}. One has fallen, and the oath with it."
        @(n, c) $"A province is lost, and so is the word of {n}, who swore {c}."
    ]
}
let BROKEN_END = "The Chronicle has written it down and will weigh it when it judges him."
let BROKEN_END_DEAD = "The Chronicle has weighed it in his judgement."

// dead = his reign is over
function resultText(result, name, o, dead, seed) {
    let c = clause(o)
    if (result == "kept")
        return { title = CO.draw(dead ? KEPT_DEAD_T : KEPT_T, [seed, "title"]), body = CO.draw(KEPT_B, [seed, "body"])(name, c) + " " + (dead ? ARMY.after : ARMY.now) }
    return { title = CO.draw(BROKEN_T, [seed, "title"]),
        body = CO.draw(BROKEN_B[o.kind], [seed, "body"])(name, c) + " " + (dead ? BROKEN_END_DEAD : BROKEN_END) }
}

function crownLine(o) {
    return o == null ? "" : $"With his hand on the crown he swore {clause(o)}."
}

function letterSamples() {
    let out = []
    let oaths = [{ kind = "liberate", region = "x", name = "Lamedon & Anfalas" }, plain("peace"), plain("yield"), plain("dark")]
    foreach (o in oaths)
        foreach (turn in [31, 205, 412])
            foreach (result in ["kept", "broken"]) {
                let t = resultText(result, "Marcus Valerius Corvus", o, turn == 205, CO.seedOf($"oath:{o.kind}", turn))
                out.append({ family = $"oath_{result}", title = t.title, body = $"{t.body} {crownLine(o)}" })
            }
    return out
}

return { MIN_TURNS, DARK_GOAL, LACKS_MAX, same, valid, deal, atDeath, clause, terms, resultText, crownLine, letterSamples }
