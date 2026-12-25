// The scarred land (CORE module, 2026-11-19; FEATURES_scarred_land.md): war damage (48), refugees (34), ruins (16)
// and veteran land grants (35). Frontier colonists (31) are not built yet.
//
// Every province carries a damage 0..100 (Sound / Scarred / Ravaged / Ruined). Battles, sieges, enemy armies near the
// town, captures, sacks and plague raise it; quiet years lower it. Damage keeps back growth (a script clamp on the
// population), scorches fields (Region.devastatedTileCount, which the engine books as devastation expense) and costs
// order (a Settlement.turmoil floor: the counter decays 1 a turn, so it is re-stamped every turn). Ravaged and ruined
// land loses people every turn; they walk to safe neighbouring provinces (refugees), which grow and are restless.
// When the undead, the forest hordes or the Hell Host take a town from anyone else, it is RAZED: every building but
// the walls, port and roads burns, 70% of the people above the floor flee, and it is shown as "Ruins of X" (the engine
// cannot raze or swap the model, so a ruin is a state: population pinned at the floor, pools frozen, no healing).
// Whoever takes it back must resettle it (gold; free for a revived faction; an AI does it by itself after a wait).
// The first school established in a resettled ruin gets a founding gift there. Gold funds or rushes the rebuilding;
// a veteran regiment can be settled in a border province (people, quiet, faster healing, a local militia).
// No data edits: every rule is here and in scars_data.nut. The tick runs once a turn, at the local player's turn start.
//
// State (saved): ::persistent.scars = { prov = { name -> { dmg, quiet, low, ruin, found, fund, vets, vetUntil,
//   vetHealUntil, vetLast } }, snap, owners, battles, hits, flows, militia, ruinsBySett, lastTick, init }

let U = require("ss63.util")
let D = require("ss63.scars_data")
let C = require("ss63.court")
let math = require("math")
let { min, max, sqrt } = math

const CW = "commonwealth"

function say(msg) {
    error($"ss63.scars: {msg}\n")
}

function S() {
    return U.saved("scars", { prov = {}, snap = {}, owners = {}, battles = [], hits = {}, flows = [], militia = [],
        ruinsBySett = {}, lastTick = -1, init = false, rev = 0 })
}

function P(name) {
    let st = S().prov
    if (!(name in st))
        st[name] <- { dmg = 0, quiet = 0, low = false, ruin = null, found = null, fund = null, vets = [], vetUntil = -1,
            vetHealUntil = -1, vetLast = -99 }
    return st[name]
}

function turnNow() {
    return ::game.campaign()?.turnNumber ?? 0
}

function bump() {
    S().rev++
}

function tierFor(dmg) {
    local t = 0
    foreach (i, at in D.TIERS)
        if (dmg >= at)
            t = i + 1
    return t
}

function damageOf(prov) {
    return S().prov?[prov]?.dmg ?? 0
}

function tierOf(prov) {
    let p = S().prov?[prov]
    if (p == null)
        return 0
    return p.ruin != null ? 3 : tierFor(p.dmg)
}

function ruinOf(prov) {
    return S().prov?[prov]?.ruin
}

function namePrefix(settName) {
    return settName in S().ruinsBySett ? D.PREFIX : ""
}

function isHorde(f) {
    return f != null && (f.name in D.RAZERS)
}

function cheb(ax, ay, bx, by) {
    let dx = ax - bx
    let dy = ay - by
    let adx = dx < 0 ? -dx : dx
    let ady = dy < 0 ? -dy : dy
    return adx > ady ? adx : ady
}

function atWar(a, b) {
    if (a == null || b == null || a.id == b.id)
        return false
    try {
        return ::game.campaign().checkStance(::Enum.DiplomaticRelation.war, a, b)
    }
    catch (_e) {
        return false
    }
}

function letter(key, picture, title, body, opts = null) {
    try {
        require("ss63.letters").send(key, picture, title, body, opts)
    }
    catch (e) {
        say($"letter failed: {e}")
    }
}

function shownName(s) {
    if (s == null)
        return "?"
    let b = require("ss63.city_names").baseOf(s) ?? s.name
    return b.len() > D.PREFIX.len() && b.slice(0, D.PREFIX.len()) == D.PREFIX ? b.slice(D.PREFIX.len()) : b
}

// --- letter text (court voice, 2026-11-25) ----------------------------------------------------------------------------
function capFirst(s) {
    return s.len() == 0 ? s : s.slice(0, 1).toupper() + s.slice(1)
}

// a title drawn from the ones that fit the engine's 40 characters (all of them when none fits)
function fitTitle(titles, seed) {
    let ok = titles.filter(@(t) t.len() <= 40)
    let pick = C.draw(ok.len() > 0 ? ok : titles, seed)
    return pick.len() == 0 ? pick : pick.slice(0, 1).toupper() + pick.slice(1)   // a title opening on "the Ruins of X"
}

// how a razing letter names the razer: "the Hell Host" (letters_data people), else the engine's display name
function peopleOf(f) {
    local who = f?.displayName ?? f?.name ?? "the enemy"
    try {
        let p = require("ss63.letters_voice").people(f.name)
        if (p != f.name)
            who = p
    }
    catch (_e) {}
    return who
}

// ---- a town razed: who = how the razer is named, t = the town
let RAZE_T = [
    @(t) $"{t} Lies in Ruins"
    @(t) $"The Ashes of {t}"
    @(t) $"{t} Is Razed"
    @(t) $"{t} Burns"
    @(t) $"Nothing Left of {t}"
    @(t) $"The Fall of {t}"
]
let RAZE_TOOK = [
    @(who, t) $"{capFirst(who)} took {t} and left nothing standing but the walls."
    @(who, t) $"{capFirst(who)} took {t} and burnt everything inside the walls."
    @(who, t) $"{capFirst(t)} has fallen to {who}, and nothing is left of it but the walls."
    @(who, t) $"{capFirst(who)} razed {t} down to its walls."
    @(who, t) $"Word has come that {who} took {t} and left only the walls standing."
]
let RAZE_COUNT = [
    @(b, f) $"Of {b} souls, {f} reached safety in the lands around; the rest are gone."
    @(b, f) $"Of its {b} people, {f} got away to the lands around, and the rest did not."
    @(b, f) $"Of the {b} who lived there, {f} reached safety, and the court will not guess what became of the others."
    @(b, f) $"Of {b} souls, only {f} reached the lands around alive."
    @(b, f) $"Out of {b} souls, {f} made it to safety; nobody else came out."
]
let RAZE_COURT = {
    undead = [
        "The court is appalled: the dead have no use for a town except to empty it."
        "God rest the fallen, and God help whoever the dead go to next."
        "We know this work; we watched it done to a whole world."
        "The dead did not even want the houses, only the people in them."
    ]
    forest = [
        "The beasts do not build and do not keep; they only murder, and they have murdered a town."
        "The herd has no use for walls or roofs, so it left none."
        "The court is appalled: not a cart, not a roof, not a dog was spared."
        "Murder is all the beastfolk know, and they know it very well."
    ]
    hell = [
        "The Hell Host burnt it for the pleasure of the smoke."
        "The court is appalled; even the stones were scorched."
        "Nobody at court needs to ask what the Host wanted there, because it wanted fire."
        "There is a smell on the wind from that direction, and the court knows exactly what it is."
    ]
    other = [
        "The court is appalled."
        "God rest the fallen."
        "The court will not forget who did this."
        "A town is gone from the map, and the court mourns it."
    ]
}
let RAZE_OURS = [
    "Whoever takes it back must resettle it."
    "Whoever takes it back will have to resettle it from nothing."
    "It must be retaken and resettled before it is a town again."
    "Taking it back is half the work, because it will also have to be resettled."
]
let RAZE_NEAR = [
    "It stands empty now, a ruin on our border."
    "It is an empty shell on our border now."
    "It sits on our border, an empty ruin and a bad neighbour."
    "Now it is a ruin on our doorstep, and the court does not like the look of it."
]

// razer = the razing faction's engine name, before / fled = people before and people who reached safety
function razeLetter(razer, who, town, before, fled, ours, seed) {
    return {
        title = fitTitle(RAZE_T.map(@(f) f(town)), [seed, "title"])
        body = " ".join([C.draw(RAZE_TOOK, [seed, "took"])(who, town), C.draw(RAZE_COUNT, [seed, "count"])(before, fled),
            C.draw(RAZE_COURT?[razer] ?? RAZE_COURT?[require("ss63.evil_kin").template(razer)] ?? RAZE_COURT.other, [seed, "court"]), C.draw(ours ? RAZE_OURS : RAZE_NEAR, [seed, "after"])])
    }
}

// ---- the founding charter of a resettled ruin: S = the school's name, g = the gift (scars_data CHARTER text)
let SCHOOL_NAME = { polonus = "Polonus", britonus = "Britonus", romanus = "Romanus", burgher = "Burgher", native = "Native" }
let CHARTER_T = [
    @(S, t) $"A Charter for {t}"
    @(S, t) $"{t} Remembers"
    @(S, t) $"A Gift to {t}"
    @(S, t) $"{t} Takes the {S} School"
    @(S, t) $"{t} Is Chartered"
]
let CHARTER_ROOT = [
    @(S, t) $"The {S} school is the first to take root in resettled {t}."
    @(S, t) $"Resettled {t} has its first school: the {S}, the first to put down roots there."
    @(S, t) $"The first school to settle in rebuilt {t} is the {S}."
    @(S, t) $"In resettled {t} the {S} school has taken root before any other."
]
let CHARTER_GIFT = [
    @(g) $"The town remembers who rebuilt it: {g}."
    @(g) $"In thanks for its rebuilding, {g}."
    @(g) $"To mark the founding, {g}."
    @(g) $"The charter is sealed and the gift given, and {g}."
]
let CHARTER_COURT = [
    "The court likes a town that remembers its friends."
    "A ruin a few years ago and a Commonwealth town today: the court is pleased."
    "The chancery files the charter with some pride."
    "Out of the ash the dark left, a town of ours, and the Crown is glad of it."
]

function charterLetter(school, town, gift, seed) {
    let S = SCHOOL_NAME?[school] ?? capFirst($"{school}")
    return {
        title = fitTitle(CHARTER_T.map(@(f) f(S, town)), [seed, "title"])
        body = " ".join([C.draw(CHARTER_ROOT, [seed, "root"])(S, town), C.draw(CHARTER_GIFT, [seed, "gift"])(gift), C.draw(CHARTER_COURT, [seed, "court"])])
    }
}

// ---- a ruin resettled by us
let RESETTLE_T = [
    @(t) $"{t} Is Resettled"
    @(t) $"Settlers Return to {t}"
    @(t) $"Life in {t} Again"
    @(t) $"{t} Lives Again"
    @(t) $"Smoke from the Chimneys of {t}"
]
let RESETTLE_BACK = [
    @(t) $"Settlers return to {t}."
    @(t) $"The first carts of settlers have rolled into {t}."
    @(t) $"{capFirst(t)} has people in it again, and they are our people."
    @(t) $"Families are moving back into {t} with ploughs, seed corn and a great deal of nerve."
]
let RESETTLE_WORK = [
    "The rubble is cleared, and the fields will be sown again."
    "The rubble has been carted off and the first fields are already ploughed."
    "The ash is swept out, the wells are cleaned, and the fields will be sown this spring."
    "The streets are cleared, and the bones of the old townsfolk have been given a decent burial."
]
let RESETTLE_HEAL = [
    "The town will heal, slowly, if war leaves it alone."
    "It will take years to heal, and peace to do it."
    "Give it quiet years and it will heal; give it war and it will not."
    "The scars will fade in time, if the dark stays away."
]
let RESETTLE_COURT = [
    "The court counts it a victory, and a better one than most."
    "The dark took it off the map, and the Commonwealth has put it back."
    "The chancery has struck the word Ruins from its maps with real pleasure."
    "The Crown is pleased, and says so."
]

function resettleLetter(town, seed) {
    return {
        title = fitTitle(RESETTLE_T.map(@(f) f(town)), [seed, "title"])
        body = " ".join([C.draw(RESETTLE_BACK, [seed, "back"])(town), C.draw(RESETTLE_WORK, [seed, "work"]),
            C.draw(RESETTLE_HEAL, [seed, "heal"]), C.draw(RESETTLE_COURT, [seed, "court"])])
    }
}

// ---- veterans given land: u = the unit's name, n = new people, m = the militia hired there ("" when none)
let VETS_T = [
    @(t) $"Land for the Veterans of {t}"
    @(t) $"Veterans Settle at {t}"
    @(t) $"Old Soldiers of {t}"
    @(t) $"Veterans at {t}"
    @(t) $"Land Grants at {t}"
    @(t) $"Ploughs for {t}"
]
let VETS_LAY = [
    @(u, t) $"{capFirst(u)} lays down its arms and takes land around {t}."
    @(u, t) $"{capFirst(u)} has hung up its weapons and taken land around {t}."
    @(u, t) $"The men of {u} trade their weapons for ploughs on the land around {t}."
    @(u, t) $"{capFirst(u)} is mustered out with honour and settled on the land around {t}."
]
let VETS_SOULS = [
    @(n) $"{n} new souls, old soldiers and their families, will keep the peace there."
    @(n) $"That is {n} new souls, veterans and their families, and nobody will raid that border in a hurry."
    @(n) $"{n} settlers, every one of them a veteran or a veteran's kin, now keep the peace there."
    @(n) $"With their families they number {n}, and the province is quieter for them already."
]
let VETS_MILITIA = [
    @(m) $"Their sons can be hired as {m}."
    @(m) $"Their sons can be raised there as {m}."
    @(m) $"When the border needs them, their sons will serve as {m}."
    @(m) $"The province can now recruit their sons as {m}."
]
let VETS_COURT = [
    "The court honours them, and they have earned their quiet."
    "The Crown thanks them, and so will the border."
    "Good men on good land, and a border the better for both."
    "The court can think of no better wall than old soldiers with farms to defend."
]

function vetsLetter(unit, town, add, mil, seed) {
    let parts = [C.draw(VETS_LAY, [seed, "lay"])(unit, town), C.draw(VETS_SOULS, [seed, "souls"])(add)]
    if ((mil ?? "") != "")
        parts.append(C.draw(VETS_MILITIA, [seed, "militia"])(mil))
    parts.append(C.draw(VETS_COURT, [seed, "court"]))
    return { title = fitTitle(VETS_T.map(@(f) f(town)), [seed, "title"]), body = " ".join(parts) }
}

// ---- refugees: into / outOf = [[town, people], ...] for our provinces
let REFUGEE_T = [
    "Refugees on the Roads"
    "The Roads Are Full"
    "People on the Move"
    "Carts and Bundles"
    "Families Flee the Fighting"
    "Strangers at the Gates"
]
let REFUGEE_LEAD = [
    "The war has put people on the roads."
    "The chancery has counted the carts on the roads this year."
    "War empties some towns and crowds others, and this year it has done both."
    "The roads are full of people carrying everything they own on their backs."
]
let REFUGEE_IN = [
    @(n, t) $"{n} refugees reached {t}"
    @(n, t) $"{n} refugees came into {t}"
    @(n, t) $"{t} took in {n} refugees"
    @(n, t) $"{n} homeless souls found shelter in {t}"
]
let REFUGEE_OUT = [
    @(n, t) $"{n} people fled {t}"
    @(n, t) $"{n} people left {t}"
    @(n, t) $"{t} lost {n} people to the roads"
    @(n, t) $"{n} souls abandoned {t}"
]
let REFUGEE_AFTER = [
    "Newcomers crowd the towns that take them in, and those towns grow restless for a while."
    "The towns that take them in grow crowded and restless for a while."
    "Where they arrive there is bread to find and tempers to cool, and those towns will be restless for a time."
    "The court asks the governors for patience, because crowded towns grow restless for a while."
]

function refugeesLetter(into, outOf, seed) {
    let lines = []
    foreach (i, x in into)
        lines.append(C.draw(REFUGEE_IN, [seed, "in", i])(x[1], x[0]))
    foreach (i, x in outOf)
        lines.append(C.draw(REFUGEE_OUT, [seed, "out", i])(x[1], x[0]))
    return {
        title = C.draw(REFUGEE_T, [seed, "title"])
        body = " ".join([C.draw(REFUGEE_LEAD, [seed, "lead"]), capFirst("; ".join(lines)) + ".", C.draw(REFUGEE_AFTER, [seed, "after"])])
    }
}

// ---- war damage healed
let REBUILT_T = [
    @(t) $"{t} Is Rebuilt"
    @(t) $"{t} Heals"
    @(t) $"New Roofs in {t}"
    @(t) $"{t} Grows Again"
    @(t) $"The Scars of {t} Fade"
]
let REBUILT_HEALED = [
    @(t) $"The scars of war have healed in {t}."
    @(t) $"{capFirst(t)} has mended."
    @(t) $"The last of the war damage in {t} has been put right."
    @(t) $"{capFirst(t)} is whole again."
]
let REBUILT_SIGNS = [
    "The fields are sown, the houses roofed, and the town grows as it did before."
    "Its markets are busy, its fields green, and its people growing in number again."
    "The burnt fields are green again, and the town is growing as it used to."
    "New roofs, full granaries and children in the streets: it grows as it did before the war."
]
let REBUILT_COURT = [
    "The court is glad of it."
    "The Crown is pleased; it was a long road back."
    "The chancery records it gladly: one scar fewer on the Commonwealth."
    "Good news is rarer than it should be, and the court savours this."
]

function rebuiltLetter(town, seed) {
    return {
        title = fitTitle(REBUILT_T.map(@(f) f(town)), [seed, "title"])
        body = " ".join([C.draw(REBUILT_HEALED, [seed, "healed"])(town), C.draw(REBUILT_SIGNS, [seed, "signs"]), C.draw(REBUILT_COURT, [seed, "court"])])
    }
}

// --- the province graph (static for a campaign) -------------------------------------------------------------------------
local graph = null    // province name -> [neighbour province names] (land, with a settlement)
function neighbours(name) {
    if (graph == null) {
        graph = {}
        let n = ::stratMap.regionCount()
        for (local i = 0; i < n; ++i) {
            let r = ::stratMap.region(i)
            if (r == null || r.isSea || r.settlement == null)
                continue
            let out = []
            for (local k = 0; k < r.neighbourCount; ++k) {
                let o = r.neighbour(k)?.region
                if (o != null && !o.isSea && o.settlement != null)
                    out.append(o.name)
            }
            graph[r.name] <- out
        }
    }
    return graph?[name] ?? []
}

::events.on("unloadCampaign", function(...) {
    graph = null
})

function regionNamed(name) {
    return ::stratMap.findRegion(name)
}

function bumpSnap(prov, n) {
    let snap = S().snap
    snap[prov] <- (snap?[prov] ?? 0) + n
}

// --- effects of one province: burnt fields and the unrest floor (re-stamped each tick) ---------------------------------
function effectsFor(name) {
    let st = S()
    let p = st.prov?[name]
    let r = regionNamed(name)
    let s = r?.settlement
    if (p == null || s == null)
        return
    let tier = p.ruin != null ? 3 : tierFor(p.dmg)
    let fertile = r.fertileTileCount ?? 0
    // the save keeps the region's devastated-tile count in a byte: after a load anything above 255 has wrapped, the extra
    // tiles stay scorched with nothing listing them, and no write can clear them again (2026-11-30: Kurgan 2304
    // scorched, count 0)
    let want = min(D.MAX_SCORCH, (fertile * D.BURNT[tier] + 0.5).tointeger())
    if (r.devastatedTileCount != want)
        r.devastatedTileCount = want
    if (p.vetUntil >= turnNow())
        s.turmoil = 0
    else if ((s.turmoil ?? 0) < D.TURMOIL[tier])
        s.turmoil = D.TURMOIL[tier]
    // the province's castles (castles.nut, 2026-11-26) share its war damage: the same unrest floor. Razing, resettling
    // and rushing act on the main town only.
    local all = []
    try { all = require("ss63.castles").castlesOf(name) } catch (_e) {}
    foreach (c in all)
        if (p.vetUntil < turnNow() && (c.turmoil ?? 0) < D.TURMOIL[tier])
            c.turmoil = D.TURMOIL[tier]
}

// --- damage ---------------------------------------------------------------------------------------------------
function addDamage(prov, n, why = "") {
    let p = P(prov)
    if (p.ruin != null)
        return
    p.dmg = min(100, max(0, p.dmg + n))
    if (n > 0)
        p.quiet = 0
    if (p.dmg >= D.TIERS[1])
        p.low = true
    bump()
}

// --- refugees -------------------------------------------------------------------------------------------------------
local arrivedThisTick = {}   // receiver -> people this tick (MAX_ARRIVAL cap)
local hotThisTick = {}       // provinces with an enemy near the town this tick (not safe)

function safeFor(fromReg, toName) {
    let p = S().prov?[toName]
    if (p?.ruin != null || tierFor(p?.dmg ?? 0) > 1 || (toName in hotThisTick))
        return null
    let r = regionNamed(toName)
    let s = r?.settlement
    if (s == null || isHorde(r.faction) || (s.siegeCount ?? 0) > 0)
        return null
    if (atWar(r.faction, fromReg.faction))
        return null
    return { reg = r, w = (s.population ?? 0).tofloat() * (r.faction?.id == fromReg.faction?.id ? 2.0 : 1.0) }
}

function safeTargets(reg) {
    let out = []
    let seen = { [reg.name] = true }
    foreach (n in neighbours(reg.name)) {
        seen[n] <- true
        let t = safeFor(reg, n)
        if (t != null)
            out.append(t)
    }
    if (out.len() > 0)
        return out
    foreach (n in neighbours(reg.name))
        foreach (m in neighbours(n)) {
            if (m in seen)
                continue
            seen[m] <- true
            let t = safeFor(reg, m)
            if (t != null)
                out.append(t)
        }
    return out
}

function flee(reg, n) {
    if (n <= 0)
        return 0
    let alive = (n * D.SURVIVE).tointeger()
    let targets = safeTargets(reg)
    local total = 0.0
    foreach (t in targets)
        total += t.w
    if (total <= 0.0)
        return 0
    local placed = 0
    foreach (t in targets) {
        let s = t.reg.settlement
        let room = (s.population * D.MAX_ARRIVAL).tointeger() - (arrivedThisTick?[t.reg.name] ?? 0)
        local k = (alive * t.w / total).tointeger()
        if (k > room)
            k = room
        if (k <= 0)
            continue
        s.population = s.population + k
        bumpSnap(t.reg.name, k)
        arrivedThisTick[t.reg.name] <- (arrivedThisTick?[t.reg.name] ?? 0) + k
        let share = k.tofloat() / max(1, s.population)
        let spike = share >= D.SPIKE_BIG ? 2 : share >= D.SPIKE_SMALL ? 1 : 0
        if (spike > 0)
            s.turmoil = (s.turmoil ?? 0) + spike     // decays by itself, 1 a turn
        S().flows.append({ from = reg.name, to = t.reg.name, n = k })
        placed += k
    }
    return placed
}

// people leave a province (never below its floor); returns how many left
function leave(reg, share) {
    let s = reg.settlement
    if (s == null || share <= 0.0)
        return 0
    let floorPop = s.populationMin ?? 500
    let n = ((s.population - floorPop) * share).tointeger()
    if (n <= 0)
        return 0
    s.population = s.population - n
    bumpSnap(reg.name, -n)
    return n
}

// --- ruins ---------------------------------------------------------------------------------------------------------
function refreshNames() {
    try { require("ss63.city_names").refresh() } catch (e) { say($"names refresh failed: {e}") }
}

function nearCw(s) {
    if (s.owner?.name == CW)
        return true
    let f = U.factionNamed(CW)
    if (f == null)
        return false
    for (local i = 0; i < f.settlementCount; ++i) {
        let o = f.settlement(i)
        if (o != null && cheb(o.tileX, o.tileY, s.tileX, s.tileY) <= D.LETTER_SIGHT)
            return true
    }
    return false
}

function raze(s, by, oldOwner = null) {
    let reg = ::stratMap.region(s.regionId)
    if (reg == null)
        return false
    let p = P(reg.name)
    if (p.ruin != null)
        return false
    let before = max(s.population, S().snap?[reg.name] ?? 0)
    let burnt = []
    for (local i = (s.constructionQueueCount ?? 0) - 1; i >= 0; --i)
        s.removeQueuedConstruction(i)
    for (local i = s.buildingCount - 1; i >= 0; --i) {
        let b = s.building(i)
        let t = b?.type
        if (t == null || (b.chainName in D.KEEP_CHAINS) || ::buildings.isCore(t) || ::buildings.isPort(t) || ::buildings.isNoDestroy(t))
            continue
        let ch = b.chainName
        if (s.destroyBuilding(ch, false))
            burnt.append(ch)
    }
    s.population = s.populationMin
    s.recruitPoolCount = 0
    s.recruitPoolFrozen = true   // freezer: prices.healStuck knows ruins (ruinsBySett)
    let c = ::game.campaign()
    p.ruin = { turn = turnNow(), by = by.name, year = c.year, reclaimed = -1, aiWait = 0, sett = s.name }
    p.dmg = 100
    p.low = true
    S().ruinsBySett[s.name] <- reg.name
    S().snap[reg.name] <- s.population
    arrivedThisTick = {}
    let fled = flee(reg, ((before - s.populationMin) * D.RAZE_FLEE).tointeger())
    S().owners[reg.name] <- by.name
    try {
        // the razer's lair rises in the rubble (lairs.nut): its people recruit there, so the ruin is not frozen for them
        let L = require("ss63.lairs")
        L.claim(s, by)
        if (L.isEvil(by))
            s.recruitPoolFrozen = false
    }
    catch (e) {
        say($"lair in {s.name} failed: {e}")
    }
    refreshNames()
    bump()
    say($"RAZED {s.name} by {by.name}: {before} people, {fled} reached safety, burnt {burnt.len()} chains")
    let wasCw = oldOwner == CW
    if (wasCw || nearCw(s)) {
        let key = $"scars:raze:{s.name}:{turnNow()}"
        let lt = razeLetter(by.name, peopleOf(by), shownName(s), before, fled, wasCw, C.seedOf(key, turnNow(), s.tileX, s.tileY))
        letter(key, "faction_troubled", lt.title, lt.body, { x = s.tileX, y = s.tileY })
    }
    return true
}

function levelOf(s) {
    let l = s.level ?? 0
    return l < 0 ? 0 : l >= D.RESETTLE_COST.len() ? D.RESETTLE_COST.len() - 1 : l
}

function costs(s) {
    let reg = ::stratMap.region(s.regionId)
    let p = S().prov?[reg?.name]
    let dmg = p?.dmg ?? 0
    return { resettle = D.RESETTLE_COST[levelOf(s)], settlers = D.RESETTLE_POP[levelOf(s)],
        fund = D.FUND_BASE + D.FUND_PER_POINT * dmg, rush = D.RUSH_PER_POINT * dmg }
}

function gift(prov, school) {
    let reg = regionNamed(prov)
    let s = reg?.settlement
    let g = D.CHARTER?[school]
    if (s == null || g == null)
        return ""
    try {
        if (g?.people != null) {
            let add = (D.RESETTLE_POP[levelOf(s)] * g.people).tointeger()
            s.population = s.population + add
            bumpSnap(prov, add)
        }
        else if (g?.building != null && !(s.isCastle && g?.unit != null)) {
            if (s.buildingOfChain(g.chain) == null)
                s.createBuilding(g.building)
        }
        else if (g?.unit != null) {
            let army = s.army ?? s.createGarrisonArmy()
            army?.createUnit(g.unit, 2, 0, 0, -1)
        }
    }
    catch (e) {
        say($"charter gift in {prov} failed: {e}")
    }
    return g.text
}

// called by schools.nut when a province is established in a school
function onEstablished(prov, school) {
    let p = S().prov?[prov]
    if (p?.found != "pending")
        return
    p.found = school
    let what = gift(prov, school)
    let s = regionNamed(prov)?.settlement
    say($"founding charter in {prov}: {school} ({what})")
    if (s?.owner?.name == CW) {
        let lt = charterLetter(school, shownName(s), what, C.seedOf($"scars:charter:{prov}", turnNow()))
        letter($"scars:charter:{prov}", "great_council", lt.title, lt.body)
    }
    bump()
}

function resettle(s, payer, free = false) {
    let reg = ::stratMap.region(s.regionId)
    let p = S().prov?[reg?.name]
    if (p?.ruin == null)
        return "not a ruin"
    if ((s.siegeCount ?? 0) > 0)
        return "the town is under siege"
    let L = require("ss63.lairs")
    let lair = L.lairOf(s)
    if (payer?.id == ::game.localFactionId() && (lair != null || L.owed(p)))
        return $"a garrison must clear the {L.nameOf(lair ?? p?.lairLevel)} first"   // demolishing it does not count (2026-11-29)
    if (lair != null)
        L.tearDown(s, "resettled")   // an AI (or a revived faction) clears it as it moves in
    let cost = free ? 0 : D.RESETTLE_COST[levelOf(s)]
    if ((payer?.money ?? 0) < cost)
        return $"not enough gold ({cost} needed)"
    payer.money = payer.money - cost
    let add = D.RESETTLE_POP[levelOf(s)] - s.population
    if (add > 0) {
        s.population = s.population + add
        bumpSnap(reg.name, add)
    }
    s.recruitPoolFrozen = false
    if (s.name in S().ruinsBySett)
        S().ruinsBySett.$rawdelete(s.name)
    p.ruin = null
    p.dmg = D.RESETTLE_DMG
    p.quiet = 0
    S().owners[reg.name] <- payer.name   // the capture that brought it back is not counted again at the next tick
    if (p.found == null)
        p.found = "pending"
    refreshNames()
    bump()
    say($"{s.name} resettled by {payer.name} for {cost}")
    if (payer.name == CW) {
        let lt = resettleLetter(shownName(s), C.seedOf($"scars:resettle:{s.name}", turnNow()))
        letter($"scars:resettle:{s.name}", "great_council", lt.title, lt.body)
        let school = require("ss63.schools").schoolOf(reg.name)
        if (school != null)
            onEstablished(reg.name, school)
    }
    return null
}

// --- gold --------------------------------------------------------------------------------------------------------------
function fund(prov) {
    let p = P(prov)
    let f = ::game.localFaction()
    if (p.ruin != null)
        return "resettle it first"
    if (p.dmg <= 0)
        return "nothing to rebuild"
    if (p.fund != null && p.fund.until >= turnNow())
        return "already funded"
    let s = regionNamed(prov)?.settlement
    let cost = costs(s).fund
    if (f.money < cost)
        return $"not enough gold ({cost} needed)"
    f.money = f.money - cost
    p.fund = { until = turnNow() + D.FUND_TURNS }
    bump()
    return null
}

function rush(prov, payer = null) {
    let p = P(prov)
    let f = payer ?? ::game.localFaction()
    if (p.ruin != null)
        return "resettle it first"
    if (p.dmg <= 0)
        return "nothing to rebuild"
    if (p?.rushAt != null)
        return "already being rebuilt"
    let cost = D.RUSH_PER_POINT * p.dmg
    if (f.money < cost)
        return $"not enough gold ({cost} needed)"
    f.money = f.money - cost
    p.rushAt <- turnNow() + 1   // paid now, rebuilt at the next turn (user 2026-11-20: a rush still takes a turn)
    bump()
    return null
}

// army points: each unit counts its chevrons + 1, at most 10 (user 2026-11-29)
function armyPoints(army) {
    if (army == null || !army.valid)
        return 0
    local n = 0
    for (local k = 0; k < (army.unitCount ?? 0); ++k) {
        let u = army.unit(k)
        if (u == null)
            continue
        let v = (u.experience ?? 0) + 1
        n += v > 10 ? 10 : v
    }
    return n
}

// what the garrison of prov's settlement can do: { army, points } or an error text
function garrisonOf(prov) {
    let s = regionNamed(prov)?.settlement
    let army = s?.army
    if (s == null || army == null || !army.valid || (army.unitCount ?? 0) == 0)
        return "no garrison in the town"
    return { s, army, points = armyPoints(army) }
}

// each unit of the army loses share(k) of its men (at least 1 man stays)
function bleed(army, share) {
    for (local k = 0; k < (army.unitCount ?? 0); ++k) {
        let u = army.unit(k)
        if (u == null)
            continue
        let men = u.soldiers ?? 0
        let lose = (men * share(k)).tointeger()
        if (lose > 0 && men > 1)
            u.soldiers = men - lose < 1 ? 1 : men - lose
    }
}

// The Commonwealth's Rush (2026-11-29): free, done by the town's garrison (20+ points). The garrison cannot move for
// RUSH_TURNS, every unit loses 0..10% of its men, one in four a chevron; the damage clears when the turns are over.
function rushArmy(prov) {
    let p = P(prov)
    if (p.ruin != null)
        return "resettle it first"
    if (p.dmg <= 0)
        return "nothing to rebuild"
    if (p?.rushAt != null)
        return "already being rebuilt"
    let g = garrisonOf(prov)
    if (typeof g == "string")
        return g
    if (g.points < D.ARMY_POINTS_MIN)
        return $"the garrison is too weak ({g.points} of {D.ARMY_POINTS_MIN} points)"
    if (U.battlePending(g.army))
        return "not while a battle is pending"
    let turn = turnNow()
    bleed(g.army, @(k) (U.hash($"rush:{prov}:{turn}:{k}") % 1001) / 1000.0 * D.RUSH_LOSS_MAX)
    for (local k = 0; k < (g.army.unitCount ?? 0); ++k) {
        let u = g.army.unit(k)
        if (u != null && (u.experience ?? 0) > 0 && !require("ss63.legion_rules").isLegionType(u.type?.name)   // the legion keeps its own chevrons
            && U.hash($"rushxp:{prov}:{turn}:{k}") % D.RUSH_CHEVRON_ONE_IN == 0)
            u.experience = u.experience - 1
    }
    require("ss63.freeze").hold($"sett:{prov}", D.RUSH_TURNS)
    p.rushAt <- turn + D.RUSH_TURNS
    bump()
    say($"{prov}: rushed by the garrison ({g.points} points), done on turn {p.rushAt}")
    return null
}

// Commonwealth upkeep for scarred land: UPKEEP_PER_POINT gold a turn per damage point, ruins included
function upkeepOf(prov) {
    return (S().prov?[prov]?.dmg ?? 0) * D.UPKEEP_PER_POINT
}

function upkeepTick(st) {
    let f = U.factionNamed(CW)
    if (f == null)
        return 0
    local total = 0
    foreach (name, p in st.prov)
        if ((p?.dmg ?? 0) > 0 && regionNamed(name)?.faction?.name == CW)
            total += p.dmg * D.UPKEEP_PER_POINT
    if (total > 0)
        f.money = f.money - total
    say($"scar upkeep {total} gold")
    return total
}

// rushes paid last turn are finished now
function rushTick(st) {
    let now = turnNow()
    foreach (name, p in st.prov) {
        if (p?.rushAt == null || p.rushAt > now)
            continue
        p.rushAt = null
        if (p.ruin == null)
            p.dmg = 0
    }
}

// --- veterans ----------------------------------------------------------------------------------------------------------
function isBorder(regName, factionName) {
    let r = regionNamed(regName)
    if (r?.faction?.name != factionName)
        return false
    foreach (n in neighbours(regName))
        if (regionNamed(n)?.faction?.name != factionName)
            return true
    return false
}

// the first unit of the regiment's upgrade family (unlocked), else its own type
function militiaOf(typeName) {
    let UD = require("ss63.unit_upgrade_data")
    let fam = UD?.family?[typeName]
    let prev = {}
    foreach (a, b in UD.next)
        // several chains can lead into one unit: stay in the regiment's family, and a militia unit wins
        // (Greystokes Rifles must not fall back to Thunderers, 2026-12-23)
        if (UD?.family?[a] == fam && fam != null && (!(b in prev) || UD?.tier?[a] == "militia"))
            prev[b] <- a
    local cur = typeName
    for (local i = 0; i < 6 && (cur in prev); ++i)
        cur = prev[cur]
    let gate = UD?.gate?[cur]
    if (gate != null) {
        let c = ::game.campaign()
        local ok = false
        foreach (alt in gate) {
            local all = true
            foreach (esc in alt)
                if ((c.getEventCounter(esc) ?? 0) < 1)
                    all = false
            if (all)
                ok = true
        }
        if (!ok)
            return typeName
    }
    return cur
}

function addMilitia(reg, typeName, xp) {
    let pool = reg.mercenaryPool
    let ut = ::units.get(militiaOf(typeName))
    if (pool == null || ut == null)
        return ""
    foreach (m in S().militia) {
        if (m.pool == pool.name && m.unit == ut.name) {
            let e = pool.unit(m.idx)
            if (e?.unitType?.name == ut.name) {
                e.maxUnits = min(D.MILITIA_MAX, e.maxUnits + 1)
                e.available = e.available + 1.0
                return ut.displayName ?? ut.name
            }
        }
    }
    try {
        let e = pool.addUnit(ut.index, min(2, xp / 3), (ut.recruitCost * D.MILITIA_PRICE).tointeger(), 0.08, 0.12, 1, 1.0, 0, 0, 0)
        if (e == null)
            return ""
        try { e.setReligion(::game.religionId("polish"), true) } catch (_e) {}
        S().militia.append({ pool = pool.name, idx = e.entryIndex, unit = ut.name, prov = reg.name })
    }
    catch (err) {
        say($"militia in {reg.name} failed: {err}")
        return ""
    }
    return ut.displayName ?? ut.name
}

function settleCheck(u) {
    if (u == null || !u.valid || u.army?.faction?.name != CW)
        return "not ours"
    if (u.isGeneralUnit || u.general != null)
        return "a general's bodyguard"
    if (u.isMercenary)
        return "mercenaries take gold, not land"
    if ((u.experience ?? 0) < D.VET_XP)
        return $"needs {D.VET_XP} chevrons"
    if ((u.soldiers ?? 0) < D.VET_MIN_MEN)
        return "too few men left"
    if (U.battlePending(u.army))
        return "a battle is pending"
    let reg = u.army.regionId != null ? ::stratMap.region(u.army.regionId) : null
    if (reg == null || reg.settlement == null || !isBorder(reg.name, CW))
        return "not a border province"
    if (turnNow() - (S().prov?[reg.name]?.vetLast ?? -99) < D.VET_COOLDOWN)
        return "land was granted here lately"
    return null
}

function grantLand(u) {
    let why = settleCheck(u)
    if (why != null)
        return why
    let reg = ::stratMap.region(u.army.regionId)
    let s = reg.settlement
    let typeName = u.type.name
    let men = u.soldiers
    let xp = u.experience ?? 0
    let uname = u.name ?? (u.type.displayName ?? typeName)
    if (!u.kill())
        return "the engine refused"
    let add = men * D.VET_POP_PER_MAN
    s.population = s.population + add
    bumpSnap(reg.name, add)
    let p = P(reg.name)
    p.dmg = max(0, p.dmg - D.VET_HEAL_NOW)
    p.vetUntil = turnNow() + D.VET_ORDER_TURNS
    p.vetHealUntil = turnNow() + D.VET_HEAL_TURNS
    p.vetLast = turnNow()
    p.vets.append({ turn = turnNow(), year = ::game.campaign().year, unit = typeName, name = uname, men })
    let mil = addMilitia(reg, typeName, xp)
    s.turmoil = 0
    bump()
    say($"{uname} settled in {reg.name}: +{add} people, militia '{mil}'")
    let lt = vetsLetter(uname, shownName(s), add, mil, C.seedOf($"scars:vets:{reg.name}:{turnNow()}", turnNow()))
    letter($"scars:vets:{reg.name}:{turnNow()}", "militarypromotion", lt.title, lt.body)
    return null
}

// --- the world tick --------------------------------------------------------------------------------------------------------
function provinces() {
    let out = []
    let n = ::stratMap.regionCount()
    for (local i = 0; i < n; ++i) {
        let r = ::stratMap.region(i)
        if (r != null && !r.isSea && r.settlement != null)
            out.append(r)
    }
    return out
}

function clampGrowth(st, regs) {
    foreach (r in regs) {
        let p = st.prov?[r.name]
        if (p == null || p.ruin != null)
            continue
        let tier = tierFor(p.dmg)
        if (tier == 0)
            continue
        let s = r.settlement
        let before = st.snap?[r.name]
        if (before == null || s.population <= before)
            continue
        let want = before + ((s.population - before) * D.GROWTH_KEPT[tier]).tointeger()
        if (want < s.population)
            s.population = want
    }
}

// { province -> { dmg, leave, kinds } } for this tick
function collect(st, regs) {
    let src = {}
    let add = function(name, d, l, why) {
        if (!(name in src))
            src[name] <- { dmg = 0, leave = 0.0, why = [] }
        src[name].dmg += d
        src[name].leave += l
        src[name].why.append(why)
    }
    // battles since the last tick
    foreach (b in st.battles) {
        let rid = ::game.tileRegionId(b.x, b.y)
        let r = rid == null ? null : ::stratMap.region(rid)
        if (r == null || r.isSea || r.settlement == null)
            continue
        let sq = sqrt(b.dead.tofloat())
        add(r.name, min(25, (2 + sq / 2).tointeger()), min(0.10, 0.01 + sq / 500.0), "battle")
    }
    // armies near the towns of their enemies
    hotThisTick = {}
    let byProv = {}
    foreach (r in regs)
        byProv[r.name] <- r
    for (local fi = 0; fi < ::game.factionCount(); ++fi) {
        let f = ::game.faction(fi)
        if (f == null || f.status != 0)
            continue
        for (local a = 0; a < f.armyCount; ++a) {
            let army = f.army(a)
            if (army == null || army.isNavy || army.tileX == null || army.inSettlement() != null)
                continue
            let rid = ::game.tileRegionId(army.tileX, army.tileY)
            let r = rid == null ? null : ::stratMap.region(rid)
            let s = r?.settlement
            if (s == null || cheb(army.tileX, army.tileY, s.tileX, s.tileY) > D.NEAR_TILES || !atWar(f, s.owner))
                continue
            hotThisTick[r.name] <- true
            if (isHorde(f))
                add(r.name, D.HORDE_NEAR, D.LEAVE_HORDE, "horde near")
            else
                add(r.name, D.ENEMY_NEAR, D.LEAVE_ENEMY, "enemy near")
        }
    }
    foreach (r in regs) {
        let s = r.settlement
        if ((s.siegeCount ?? 0) > 0)
            add(r.name, D.SIEGE, D.LEAVE_SIEGE, "siege")
        if (s.plagued)
            add(r.name, D.PLAGUE, D.LEAVE_PLAGUE, "plague")
        let hit = st.hits?[r.name]
        if (hit == "sack")
            add(r.name, D.SACK, D.LEAVE_SACK, "sacked")
        else if (hit == "exterminate")
            add(r.name, D.EXTERMINATE, 0.0, "exterminated")
        // captures the events missed (and every non-horde capture)
        let was = st.owners?[r.name]
        let now = r.faction?.name
        if (was != null && now != null && was != now) {
            if ((now in D.RAZERS) && !(was in D.RAZERS) && st.prov?[r.name]?.ruin == null)
                raze(s, r.faction, was)
            else
                add(r.name, D.CAPTURE, D.LEAVE_CAPTURE, "captured")
        }
    }
    return src
}

function damageAndLeave(st, regs, src) {
    let leavers = []
    foreach (r in regs) {
        let p = st.prov?[r.name]
        let sv = src?[r.name]
        if (sv != null && sv.dmg > 0)
            addDamage(r.name, sv.dmg)
        let pp = st.prov?[r.name]
        if (pp?.ruin != null)
            continue
        let share = (sv?.leave ?? 0.0) + D.LEAVE[tierFor(pp?.dmg ?? 0)]
        if (share > 0.0) {
            let n = leave(r, share)
            if (n > 0)
                leavers.append([r, n])
        }
    }
    arrivedThisTick = {}
    foreach (x in leavers)
        flee(x[0], x[1])
}

function heal(st, src) {
    let now = turnNow()
    foreach (name, p in st.prov) {
        if (p.ruin != null)
            continue
        if (name in src) {
            p.quiet = 0
            continue
        }
        p.quiet++
        if (p.dmg <= 0)
            continue
        let r = regionNamed(name)
        local h = D.HEAL
        if (r?.faction != null && r.faction.name != CW && !isHorde(r.faction))
            h += D.HEAL_AI
        if (r?.settlement?.governor != null)
            h += D.HEAL_GOVERNOR
        if (r?.faction?.name == CW || (p.fund != null && p.fund.until >= now))
            h += D.HEAL_FUND     // the Commonwealth rebuilds by itself at the funded rate (user 2026-11-29)
        if (p.vetHealUntil >= now)
            h += D.HEAL_VETS
        try { h += require("ss63.orders").healBonus(name) } catch (_e) {}   // Hospitaller company here (2026-11-29)
        p.dmg = max(0, p.dmg - h)
    }
}

function ruinsTick(st) {
    foreach (name, p in st.prov) {
        if (p.ruin == null)
            continue
        let r = regionNamed(name)
        let s = r?.settlement
        if (s == null)
            continue
        if (s.population > s.populationMin)
            s.population = s.populationMin
        let f = r.faction
        // an evil holder keeps its lair and recruits from it (lairs.tick claims it); anyone else gets nothing here
        s.recruitPoolFrozen = !isHorde(f)   // freezer: prices.healStuck knows ruins (ruinsBySett)
        if (f == null || isHorde(f) || f.name == CW || f.name == "slave")
            continue
        p.ruin.aiWait++
        let c = costs(s).resettle
        if (p.ruin.aiWait >= D.AI_RESETTLE_FREE)
            resettle(s, f, true)
        else if (p.ruin.aiWait >= D.AI_RESETTLE_PAID && f.money >= c)
            resettle(s, f, false)
    }
}

// a very rich AI rushes its worst Ravaged-or-worse province: at most one a turn per faction, and only while the gold left
// after paying is still AI_RUSH_RICH times the price (so it never spends what it needs for armies)
function aiRushTick(st) {
    let best = {}   // faction name -> [prov, dmg, faction]
    foreach (name, p in st.prov) {
        if (p.ruin != null || p.dmg < D.AI_RUSH_MIN || p?.rushAt != null)
            continue
        let f = regionNamed(name)?.faction
        if (f == null || f.name == CW || f.name == "slave" || isHorde(f) || f.id == ::game.localFactionId())
            continue
        if (D.RUSH_PER_POINT * p.dmg * (D.AI_RUSH_RICH + 1) > f.money)
            continue
        if (best?[f.name] == null || best[f.name][1] < p.dmg)
            best[f.name] <- [name, p.dmg, f]
    }
    foreach (fname, b in best)
        if (rush(b[0], b[2]) == null)
            say($"{fname} rushed the rebuilding of {b[0]} (damage {b[1]}, {D.RUSH_PER_POINT * b[1]} gold)")
}

function lettersTick(st) {
    // refugees reaching or leaving our provinces: one letter a turn
    let into = {}
    let outOf = {}
    foreach (fl in st.flows) {
        let a = regionNamed(fl.from)
        let b = regionNamed(fl.to)
        if (b?.faction?.name == CW)
            into[b.name] <- (into?[b.name] ?? 0) + fl.n
        if (a?.faction?.name == CW)
            outOf[a.name] <- (outOf?[a.name] ?? 0) + fl.n
    }
    let ins = []
    let outs = []
    foreach (name, n in into)
        if (n >= 100)
            ins.append([shownName(regionNamed(name)?.settlement), n])
    foreach (name, n in outOf)
        if (n >= 100)
            outs.append([shownName(regionNamed(name)?.settlement), n])
    if (ins.len() + outs.len() > 0) {
        let lt = refugeesLetter(ins, outs, C.seedOf($"scars:refugees:{turnNow()}", turnNow()))
        letter($"scars:refugees:{turnNow()}", "faction_troubled", lt.title, lt.body)
    }
    // provinces of ours that fell to Ravaged and are Sound again
    foreach (name, p in st.prov) {
        if (!p.low || p.ruin != null || tierFor(p.dmg) != 0)
            continue
        p.low = false
        let s = regionNamed(name)?.settlement
        if (s?.owner?.name == CW) {
            let lt = rebuiltLetter(shownName(s), C.seedOf($"scars:rebuilt:{name}:{turnNow()}", turnNow()))
            letter($"scars:rebuilt:{name}:{turnNow()}", "great_fair", lt.title, lt.body)
        }
    }
}

function snapshot(st, regs) {
    foreach (r in regs) {
        st.snap[r.name] <- r.settlement.population
        st.owners[r.name] <- r.faction?.name ?? ""
    }
}

function tick() {
    let st = S()
    let turn = turnNow()
    if (st.lastTick == turn)
        return
    st.lastTick = turn
    local t0 = -1.0
    try { t0 = ::clock() } catch (_e) {}
    let regs = provinces()
    st.flows = []
    if (st.init) {
        clampGrowth(st, regs)
        let src = collect(st, regs)
        damageAndLeave(st, regs, src)
        rushTick(st)
        heal(st, src)
        try { upkeepTick(st) } catch (e) { say($"upkeep failed: {e}") }
        ruinsTick(st)
        aiRushTick(st)
        lettersTick(st)
    }
    foreach (name, _p in st.prov)
        effectsFor(name)
    try {
        require("ss63.lairs").tick(st, neighbours, shownName)
    }
    catch (e) {
        say($"lairs tick failed: {e}")
    }
    snapshot(st, regs)
    // prune provinces with nothing left to remember
    foreach (name, p in clone st.prov)
        if (p.dmg <= 0 && p.ruin == null && p.fund == null && p.vets.len() == 0 && p.found == null && p.vetUntil < turn && !p.low)
            st.prov.$rawdelete(name)
    st.init = true
    st.battles = []
    st.hits = {}
    bump()
    local ms = ""
    try { ms = $" in {((::clock() - t0) * 1000).tointeger()} ms" } catch (_e) {}
    local hurt = 0
    foreach (_n, p in st.prov)
        if (p.dmg >= D.TIERS[0])
            hurt++
    say($"tick {turn}: {hurt} scarred provinces, {st.ruinsBySett.len()} ruins, {st.flows.len()} refugee moves{ms}")
}

::events.on("FactionTurnStart", function(e) {
    let f = e?.faction
    if (!U.mapUp() || f == null || f.id != ::game.localFactionId())
        return
    try {
        tick()
    }
    catch (err) {
        say($"tick failed: {err}")
    }
})

U.onBattleEnd("scars", function(b) {
    local dead = 0
    for (local s = 0; s < b.sideCount; ++s) {
        let ss = ::battle.sideStrength(s)
        dead += max(0, (ss?.deployed ?? 0) - (ss?.remaining ?? 0))
    }
    if (dead > 0)
        S().battles.append({ x = b.strategyX, y = b.strategyY, dead })
})

// a horde capture razes at once (evil_hosts.nut delegates here); sacks and exterminations are remembered for the tick
function onEvilTaken(s, f) {
    if (s == null || f == null || !(f.name in D.RAZERS))
        return false
    if (s.isMinorSettlement)    // a castle or outpost is not its province's town: no ruins, and its marker buildings stay (2026-12-18)
        return false
    let reg = ::stratMap.region(s.regionId)
    let was = S().owners?[reg?.name]
    local razed = false
    if (was != null && !(was in D.RAZERS) && S().init)
        razed = raze(s, f, was)
    if (!razed && S().prov?[reg?.name]?.ruin != null) {
        // an evil faction taking a ruin (or another evil faction's): its own lair, and it recruits there
        try {
            let L = require("ss63.lairs")
            L.claim(s, f)
            s.recruitPoolFrozen = false
        }
        catch (e) {
            say($"lair claim in {s.name} failed: {e}")
        }
        S().owners[reg.name] <- f.name
    }
    return razed
}

// a castle or outpost that is sacked does not scar the town of its province
function noteHit(s, kind) {
    let r = s == null || s.isMinorSettlement ? null : ::stratMap.region(s.regionId)
    if (r != null)
        S().hits[r.name] <- kind
}

foreach (ev in [["SackSettlement", "sack"], ["ExterminatePopulation", "exterminate"]]) {
    let kind = ev[1]
    ::events.on(ev[0], function(p, ...) {
        try {
            noteHit(p?.settlement ?? p?.region?.settlement, kind)
        }
        catch (_e) {}
    })
}

// --- for the UI -------------------------------------------------------------------------------------------------------
function card(s) {
    let reg = ::stratMap.region(s.regionId)
    if (reg == null)
        return null
    let st = S()
    let p = st.prov?[reg.name]
    let into = []
    foreach (fl in st.flows)
        if (fl.to == reg.name)
            into.append([shownName(regionNamed(fl.from)?.settlement), fl.n])
    let tier = tierOf(reg.name)
    return { prov = reg.name, dmg = p?.dmg ?? 0, tier, tierName = D.TIER_NAMES[tier], ruin = p?.ruin, fund = p?.fund,
        vets = p?.vets ?? [], vetUntil = p?.vetUntil ?? -1, found = p?.found, costs = costs(s), into, rushAt = p?.rushAt,
        upkeep = upkeepOf(reg.name), garrison = armyPoints(s.army), lairClear = p?.lairClear, lairOwed = require("ss63.lairs").owed(p),
        growthKept = D.GROWTH_KEPT[tier], burnt = D.BURNT[tier], leave = D.LEAVE[tier], turmoil = D.TURMOIL[tier],
        now = turnNow(), lair = require("ss63.lairs").info(s) }
}

U.onMapOpen("scars", function() {
    // ruins keep their name through every name refresh (city_names asks namePrefix); nothing else to re-apply
    return true
})

// the letter test harness (script/dev/letter_matrix.nut): every letter kind with hand-made inputs, no save needed
function letterSamples() {
    let out = []
    let towns = ["Gdansk", "the Ruins of Constantinople", "Olsztyn", "Smolensk"]
    let razers = [["undead", "the Dead Kings of the Sands"], ["forest", "the Forest Herds"], ["hell", "the Hell Host"], ["nosuchfaction", "Nosuchfaction"]]
    foreach (i, town in towns) {
        let seed = @(key) C.seedOf(key, 100 + i * 19, 500 + i, 250)
        foreach (j, r in razers) {
            let lt = razeLetter(r[0], r[1], town, 4000 + j * 1500, 1800 + i * 300, (i + j) % 2 == 0, seed($"scars:raze:{town}:{j}"))
            out.append({ family = $"raze/{r[0]}", title = lt.title, body = lt.body })
        }
        let school = ["polonus", "britonus", "romanus", "burgher", "native"][i]
        out.append(charterLetter(school, town, D.CHARTER[school].text, seed($"scars:charter:{town}")).__merge({ family = "charter" }))
        out.append(resettleLetter(town, seed($"scars:resettle:{town}")).__merge({ family = "resettle" }))
        out.append(vetsLetter(["1st Krakow Regiment", "Pospolite of Silesia", "Polish Halberdmen", "Volunteer Infantry"][i], town, 120 + i * 40,
            i == 2 ? "" : "Polish Militia", seed($"scars:vets:{town}")).__merge({ family = "vets" }))
        out.append(refugeesLetter([[town, 340 + i * 90]], i == 0 ? [] : [["Torun", 150 + i * 25], ["the Ruins of Constantinople", 220]],
            seed("scars:refugees")).__merge({ family = "refugees" }))
        out.append(rebuiltLetter(town, seed($"scars:rebuilt:{town}")).__merge({ family = "rebuilt" }))
    }
    return out
}

return { razeLetter, charterLetter, resettleLetter, vetsLetter, refugeesLetter, rebuiltLetter, letterSamples,
    damageOf, tierOf, ruinOf, namePrefix, addDamage, raze, resettle, costs, fund, rush, isBorder, settleCheck,
    grantLand, noteHit, hits = @() S().hits, onEvilTaken, onEstablished, card, tick, rushArmy, armyPoints, garrisonOf, bleed, upkeepOf, upkeepTick, flowsLastTurn = @() S().flows, rev = @() S().rev, flee, militiaOf }
