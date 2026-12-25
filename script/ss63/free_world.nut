// The Free World (CORE module, 2026-12-25; docs/superpowers/specs/2026-12-25-kings-oath-free-world-design.md).
// A realm region is free while every province of it is the Commonwealth's. Protectorates do not count (user); castles and
// outposts are not provinces. The Chronicle's Free World page shows it on the map; the parts of the world are world_parts.nut.
// Milestones, each once: a region freed (a line in the Chronicle), a whole part of the world (a letter), every region (the ending).
// What is ours on the campaign's first turn is only recorded: it was never freed.
//
// State (saved): ::persistent.freeWorld = { turn0, freed = { region id -> { turn, year, king, label } }, parts = { index -> turn }, done }
// king = "" for what we began with.

let U = require("ss63.util")
let CO = require("ss63.court")
let P = require("ss63.world_parts")
let { min } = require("math")

const CW = "commonwealth"
let FREE = 0xFFD9A520      // every province ours
let PART = 0xFFF6E9B4      // ours, in a region that is not free yet
let DARK = 0xFF776C5D      // the rest
const NEAR = 5

function say(msg) {
    error($"ss63.free_world: {msg}\n")
}

function S() {
    return U.saved("freeWorld", { turn0 = -1, freed = {}, parts = {}, done = -1 })
}

function turnNow() {
    return ::game.campaign()?.turnNumber ?? 0
}

function active() {
    return ::game.localFaction()?.name == CW
}

function regions() {
    return require("ss63.realm_data").regions
}

function shown(r) {
    return require("ss63.city_names").regionShown(r.name)
}

// { region id -> provinces of it that are ours }; regions without one are missing. own = { province id -> true } (tests)
function holdings(own = null) {
    let mine = own ?? U.ownedProvinces(U.factionNamed(CW))
    let of = U.realms().byProvince
    let out = {}
    foreach (p, _ in mine) {
        let r = of?[p]
        if (r != null)
            out[r.id] <- (out?[r.id] ?? 0) + 1
    }
    return out
}

function isFree(r, held) {
    return (held?[r.id] ?? 0) == r.provinces.len()
}

// --- the words -----------------------------------------------------------------------------------------------------
let FREED_T = [@(n) $"{n} Is Free", @(n) $"{n} Set Free", @(n) $"The Freeing of {n}"]
let FREED_B = [
    @(n, c) $"The last province of {n} came under the Commonwealth, and the whole land was free. That made {c}."
    @(n, c) $"All of {n} stood under our laws at last. The Chronicle counted {c}."
    @(n, c) $"No lord, chief or warlord held a foot of {n} any more. That made {c}."
]
let PART_T = [@(p) $"Free: {p}", @(p) $"All Free: {p}"]
let PART_B = [
    @(p, n) $"{p}: every one of its {n} regions is free. No other power holds a town there, and the Sejm has ordered the bells rung in all of them."
    @(p, n) $"There is no unfree land left in this part of the world: {p}, {n} regions, all of it ours to keep and to answer for."
    @(p, n) $"The riders came in from every road with the same news. {p} is free, all {n} regions of it."
]
let END_T = "The World Is Free"

function countText(n) {
    return $"{n} free {n == 1 ? "region" : "regions"} of {regions().len()}"
}

// kings = [[name, regions freed], ...], most first; men = the soldiers who did not come home
function endText(kings, men) {
    let list = kings.slice(0, min(8, kings.len())).map(@(k) $"{k[0]} ({k[1]})")
    if (kings.len() > 8)
        list.append($"{kings.len() - 8} more")
    let who = list.len() < 2 ? (list?[0] ?? "nobody the Chronicle can name")
        : ", ".join(list.slice(0, list.len() - 1)) + " and " + list[list.len() - 1]
    return " ".join([
        "We came to this world from a dying one, with three nations and a handful of towns. Today there is no region left in it that is not free."
        $"These kings did it, and beside each stands the number of regions freed in his reign: {who}."
        men > 0 ? $"At least {require("ss63.annals").thousands(men)} of our soldiers did not live to see it." : ""
        "The Chronicle has nothing left to ask of the Commonwealth. The Commonwealth may still have things to ask of itself."
    ].filter(@(s) s != ""))
}

function kingsOf(freed) {
    let n = {}              // by label: two kings may share a name
    foreach (_id, e in freed)
        if (e.king != "") {
            if (!(e.label in n))
                n[e.label] <- [e.king, 0]
            n[e.label][1]++
        }
    let out = n.values()
    out.sort(@(a, b) (b[1] <=> a[1]) || (a[0] <=> b[0]))
    return out
}

// --- the milestones --------------------------------------------------------------------------------------------------
function letter(key, pic, title, body) {
    try { require("ss63.letters").send(key, pic, title, body, { urgent = true, once = true, annal = "free" }) } catch (e) { say($"letter {key} failed: {e}") }
}

// own (tests) as in holdings
function look(own = null) {
    if (!U.mapUp() || !active())
        return
    let st = S()
    let now = turnNow()
    if (st.turn0 < 0)
        st.turn0 = now
    let quiet = now == st.turn0
    let held = holdings(own)
    let left = P.parts.map(@(_) 0)
    let news = []
    local free = 0
    foreach (r in regions()) {
        if (!isFree(r, held)) {
            left[P.of[r.id]]++
            continue
        }
        free++
        if (!(r.id in st.freed))
            news.append(r)
    }
    let R = require("ss63.reigns")
    foreach (r in news) {
        let who = R.reigning()
        st.freed[r.id] <- { turn = now, year = (::game.campaign()?.year ?? 0).tointeger(), king = quiet ? "" : who.name, label = who.label }
        if (quiet)
            continue
        let cap = ::stratMap.findRegion(r.capital)?.settlement
        let seed = CO.seedOf($"free:{r.id}", now)
        let name = shown(r)
        require("ss63.annals").add("free", CO.draw(FREED_T, [seed, "title"])(name), CO.draw(FREED_B, [seed, "body"])(name, countText(free)),
            cap?.tileX ?? -1, cap?.tileY ?? -1)
    }
    foreach (i, n in left) {
        if (n > 0 || i in st.parts)
            continue
        st.parts[i] <- now
        let part = i
        let seed = CO.seedOf($"freepart:{i}", now)
        if (!quiet)
            letter($"freepart:{i}", "great_fair", CO.draw(PART_T, [seed, "title"])(P.parts[i]),
                CO.draw(PART_B, [seed, "body"])(P.parts[i], regions().filter(@(r) P.of[r.id] == part).len()))
    }
    if (free == regions().len() && st.done < 0) {
        st.done = now
        letter("freeworld", "hungarian_king_coronation", END_T, endText(kingsOf(st.freed), R.menLost()))
        say("every region is free")
    }
}

function lookSafely() {
    try { look() } catch (e) { say($"look failed: {e}") }
}

U.onMapReady("free_world", lookSafely)

::events.on("FactionTurnStart", function(e) {
    if (e?.faction?.name == CW)
        lookSafely()
})

// a region freed in our own turn is written down at once; one gained in somebody else's waits for our turn start
::events.on("GeneralCaptureSettlement", function(...) {
    if (U.mapUp() && active() && ::game.campaign()?.currentFaction?.name == CW)
        U.whenSafe("free_world", lookSafely)
})

// --- the page (chronicle_book.nut) -------------------------------------------------------------------------------------
function view() {
    let held = holdings()
    let parts = P.parts.map(@(name) { name, free = 0, total = 0 })
    let near = []
    local free = 0
    foreach (r in regions()) {
        let part = parts[P.of[r.id]]
        part.total++
        if (isFree(r, held)) {
            part.free++
            free++
        }
        else if (r.id in held)
            near.append({ r, lacks = r.provinces.len() - held[r.id] })
    }
    near.sort(@(a, b) (a.lacks <=> b.lacks) || (b.r.provinces.len() <=> a.r.provinces.len()) || (a.r.name <=> b.r.name))
    let A = require("ss63.annals")
    return { free, total = regions().len(), parts, done = S().done, held,
        near = near.slice(0, min(NEAR, near.len())).map(function(e) {
            let towns = []
            foreach (p in e.r.provinces) {
                let reg = ::stratMap.findRegion(p)
                if (reg?.settlement != null && reg.faction?.name != CW)
                    towns.append(reg.settlement)
            }
            return { id = e.r.id, name = shown(e.r), lacks = e.lacks, towns = towns.map(@(s) { name = s.name, shown = A.cityName(s) }) }
        }) }
}

// province -> colour, for map_overlays.tintOf; held = view().held
function colours(held) {
    let of = U.realms().byProvince
    return function(name, reg) {
        if (reg.faction?.name != CW)
            return DARK
        let r = of?[name]
        return r != null && isFree(r, held) ? FREE : PART
    }
}

function letterSamples() {
    let out = []
    foreach (turn in [40, 41, 42, 300]) {
        let seed = CO.seedOf("sample", turn)
        out.append({ family = "freed", title = CO.draw(FREED_T, [seed, "title"])("Lamedon & Anfalas"), body = CO.draw(FREED_B, [seed, "body"])("Lamedon & Anfalas", countText(turn)) })
        out.append({ family = "freepart", title = CO.draw(PART_T, [seed, "title"])(P.parts[3]), body = CO.draw(PART_B, [seed, "body"])(P.parts[3], 35) })
    }
    out.append({ family = "freeworld", title = END_T, body = endText([["Jan Zamoyski", 140], ["the Regent Hans von Danzig", 3], ["Edward Fairfax", 1]], 1284000) })
    return out
}

return { holdings, isFree, look, view, colours, kingsOf, endText, countText, shown, letterSamples, FREE, PART, DARK }
