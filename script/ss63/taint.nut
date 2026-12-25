// Evil taint: corruption spread and the hosts it draws (CORE module, 2026-11-19; FEATURES_evil_taint.md 2.1, 3).
//
// Corruption IS faith: a settlement's dark share = its `evil` + `beastmen` religion. The engine spreads both by itself
// (probe 2026-11-19: Gdansk beastmen 9% -> 16% in 3 turns), so there is no spread model here, only:
//   - extra pressure from haunted ground (haunt.nut) and herd-marked woods (herd_marks.nut)
//   - locks: a faith cut back by a mission cannot climb above its new share for LOCK_TURNS (a written share drifts
//     back about 6 points a turn otherwise, probe 2026-11-19)
//   - the hosts: each player turn one realm-wide roll; a tier 1+ town may draw a host of the dark, a forced mission
//     ("host"): destroy it before the deadline or the town pays (unrest, and plague / burnt land / flight by kind)
//   - omens: letters only
// Tiers: Clean < 10% <= Uneasy < 25% <= Tainted < 50% <= Fallen.
//
// State (saved): ::persistent.taint = { lastHost = {town -> turn}, locks = {town -> {id, cap, until}},
//                                       unrest = {town -> until}, hosts = n }

let U = require("ss63.util")
let M = require("ss63.missions")
let D = require("ss63.taint_data")
let Spawn = require("ss63.spawn")
let C = require("ss63.court")
let K = require("ss63.evil_kin")
let { max, min } = require("math")

const CW = "commonwealth"
let DARK = K.darkSet()   // every herd and dead domain (horde split 2026-12-11) and Hell

function say(msg) {
    error($"ss63.taint: {msg}\n")
}

function S() {
    return U.saved("taint", { lastHost = {}, locks = {}, unrest = {}, hosts = 0 })
}

local EVIL = -1
local BEAST = -1
function ids() {
    if (EVIL < 0) {
        EVIL = ::game.religionId("evil") ?? -1
        BEAST = ::game.religionId("beastmen") ?? -1
    }
}

function faithId(kind) {
    ids()
    return kind == "wild" ? BEAST : EVIL
}

function darkOf(s) {
    ids()
    let ev = s?.religion(EVIL) ?? 0.0
    let bm = s?.religion(BEAST) ?? 0.0
    return { share = ev + bm, ev, bm, kind = ev >= bm ? "dead" : "wild" }
}

function tierOf(share) {
    local t = 0
    foreach (i, v in D.TIERS)
        if (share >= v)
            t = i + 1
    return t
}

function shown(s) {
    if (s == null)
        return "?"
    try { return require("ss63.city_names").baseOf(s) ?? s.name } catch (_e) { return s.name }
}

local seed = 0
function rnd(n) {
    if (seed == 0) {
        seed = 4241
        try { seed = seed ^ ::clock().tointeger() } catch (_e) {}
        try { seed = seed ^ (::game.campaign().turnNumber * 7919) } catch (_e) {}
        seed = (seed & 0x7FFFFFFF) | 1
    }
    seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
    return n <= 1 ? 0 : (seed >> 8) % n
}

function weighted(list) {
    local total = 0
    foreach (x in list)
        total += x[1]
    local r = rnd(total)
    foreach (x in list) {
        if (r < x[1])
            return x[0]
        r -= x[1]
    }
    return list[0][0]
}

function cheb(ax, ay, bx, by) {
    let dx = ax - bx
    let dy = ay - by
    return max(dx < 0 ? -dx : dx, dy < 0 ? -dy : dy)
}

// --- letter text (court voice, 2026-11-25) ----------------------------------------------------------------------------
// a title drawn from the ones that fit the engine's 40 characters (all of them when none fits)
function fitTitle(titles, seed) {
    let ok = titles.filter(@(t) t.len() <= 40)
    let pick = C.draw(ok.len() > 0 ? ok : titles, seed)
    return pick.len() == 0 ? pick : pick.slice(0, 1).toupper() + pick.slice(1)   // a title opening on "the Ruins of X"
}

// host letters, by the sending faction: title(town), open(units, town), court; then the order and the penalty
let HOST_T = {
    undead = [
        @(t) $"The Barrow Host at {t}"
        @(t) $"The Dead March on {t}"
        @(t) $"Graves Open at {t}"
        @(t) $"Dead Men at {t}"
        @(t) $"{t}: the Dead Rise"
    ]
    hell = [
        @(t) $"The Burning Host at {t}"
        @(t) $"Hell Marches on {t}"
        @(t) $"Daemons Near {t}"
        @(t) $"Hellfire at {t}"
        @(t) $"{t} Smells Smoke"
    ]
    forest = [
        @(t) $"The Warherd at {t}"
        @(t) $"The Herd Gathers at {t}"
        @(t) $"Horns at {t}"
        @(t) $"Goatmen at {t}"
        @(t) $"{t} Hears the Herd"
    ]
}
let HOST_OPEN = {
    undead = [
        @(n, t) $"The Barrow Host has risen near {t}: {n} companies of the dead, drawn by the dark faith that has rooted in the town."
        @(n, t) $"Out of the old graves near {t} the dead have stood up, {n} companies of them, and they walk towards the faith that called them."
        @(n, t) $"The Barrow Host, {n} companies of bone and rot, has climbed out of the earth near {t}, where the dark faith has taken root."
        @(n, t) $"Riders from {t} report the dead on the march: {n} companies, called up by the dark faith in the town."
        @(n, t) $"The dead have answered the faith that took root in {t}, and {n} companies of them now stand within sight of its walls."
    ]
    hell = [
        @(n, t) $"The Burning Host marches on {t}, {n} companies of madmen and daemons, drawn by the dark faith that has rooted there."
        @(n, t) $"Something has climbed out of the ground near {t}, and it brought {n} companies of the Burning Host with it."
        @(n, t) $"Smoke on the horizon at {t}: the Burning Host, {n} companies strong, is coming for the town that prayed to the dark."
        @(n, t) $"Scouts from {t} saw the grass burn under marching feet: {n} companies of the Burning Host, and they are not lost."
        @(n, t) $"The Hell Host has sent {n} companies after {t}, where the dark faith has opened a door that should have stayed shut."
    ]
    forest = [
        @(n, t) $"The Warherd gathers in the woods by {t}: {n} companies of goatmen, drawn by the herd faith in the town."
        @(n, t) $"Horns all night in the woods by {t}, and at dawn the Warherd stood among the trees, {n} companies strong."
        @(n, t) $"The herd has come for the ones who prayed to it: {n} companies of the Warherd wait in the forest outside {t}."
        @(n, t) $"Woodcutters fled into {t} with word of the Warherd, {n} companies of gors and goatmen massing at the treeline."
        @(n, t) $"The beastfolk smell the faith in {t} like blood in water, and {n} companies of the Warherd have come to the woods by it."
    ]
}
let HOST_COURT = {
    undead = [
        "The court is appalled: we left one world to the dead, and we will not hand them this one."
        "Every man at court knows what the dead did to the old world, and nobody here means to let it happen twice."
        "God rot them; the Crown wants them back in the ground, and this time they stay there."
        "The chancery has no words for this that a clerk may write, so it will say only this: burn them."
        "The dead do not tire and do not bargain, and neither, the Crown reminds the army, will we."
    ]
    hell = [
        "The court has seen their like before, on a dying Earth, and it remembers what they left of it."
        "The Crown is appalled, and for once the whole court agrees on something."
        "There is no treaty with fire, only the putting out of it."
        "Our grandfathers fled their kind across the Crossing, and the Commonwealth is done fleeing."
        "God help the town if the army is late, because nothing else will."
    ]
    forest = [
        "The court is appalled: these things murder for the joy of it and call it living."
        "The beasts have no cities, no law and no mercy, and they will be shown none."
        "The court would like their horns on the chancery wall and the rest of them in a pit."
        "Every herd broken now is one that never comes back bigger, so break this one."
        "Goatmen are weak one by one and never come one by one, so the army had better bring enough men."
    ]
}
let HOST_ORDER = [
    @(y) $"Defeat it in battle within {y} years; a beaten host scatters."
    @(y) $"The army has {y} years to bring it to battle and beat it, and a beaten host breaks apart."
    @(y) $"Beat it in the field within {y} years and it scatters."
    @(y) $"It must be met and beaten within {y} years; once beaten, it scatters."
    @(y) $"Within {y} years it must be brought to battle and defeated, and a host that loses scatters."
]
let HOST_PENALTY = [
    @(p) $"If it is left standing: {p}."
    @(p) $"Should it stand: {p}."
    @(p) $"The price of failure: {p}."
    @(p) $"If the army fails, {p}."
    @(p) $"Leave it be, and {p}."
]

// the host letter: kind = the sender (undead / hell / forest), penalty = the mission's penalty text (factual, kept whole)
function hostLetter(kind, town, units, span, penalty, seed) {
    let k = kind in HOST_T ? kind : "undead"
    let body = [
        C.draw(HOST_OPEN[k], [seed, "open"])(units, town),
        C.draw(HOST_COURT[k], [seed, "court"]),
        C.draw(HOST_ORDER, [seed, "order"])(span)
    ]
    if ((penalty ?? "") != "")
        body.append(C.draw(HOST_PENALTY, [seed, "penalty"])(penalty))
    return { title = fitTitle(HOST_T[k].map(@(f) f(town)), [seed, "title"]), body = " ".join(body) }
}

// an omen letter: kind = "dead" | "wild"
function omenLetter(kind, town, seed) {
    let o = D.OMENS?[kind] ?? D.OMENS.dead
    return {
        title = fitTitle(o.titles.map(@(f) f(town)), [seed, "title"])
        body = " ".join([C.draw(o.sign, [seed, "sign"])(town), C.draw(o.folk, [seed, "folk"]), C.draw(o.court, [seed, "court"])])
    }
}

// --- cutting a faith back ------------------------------------------------------------------------------------------
// keep = share left (0.5 halves it); the lock holds it there for `turns`
function cleanse(s, kind, keep, turns = null) {
    if (s == null || !s.valid)
        return 0.0
    let id = faithId(kind)
    let before = s.religion(id) ?? 0.0
    let after = before * keep
    s.setReligion(id, after)
    S().locks[$"{s.name}|{id}"] <- { town = s.name, id, cap = after, until = M.turn() + (turns ?? D.LOCK_TURNS) }
    say($"{s.name}: {kind} faith {(before * 100).tointeger()}% -> {(after * 100).tointeger()}%")
    return before - after
}

// unrest floor for a while (the host penalty)
function unrest(s, turns) {
    if (s == null)
        return
    S().unrest[s.name] <- M.turn() + turns
    if ((s.turmoil ?? 0) < D.FAIL_UNREST)
        s.turmoil = D.FAIL_UNREST
}

// --- the turn-start passes -------------------------------------------------------------------------------------------
// sources = [{ prov, kind, add, cap, spread }] from haunt / herd_marks
function sources() {
    let out = []
    foreach (m in ["ss63.haunt", "ss63.herd_marks"]) {
        try { out.extend(require(m).sources()) } catch (_e) {}
    }
    return out
}

function addFaith(s, id, add, cap) {
    if (s == null || !s.valid || (s.owner?.name in DARK))
        return
    let cur = s.religion(id) ?? 0.0
    if (cur >= cap)
        return
    s.setReligion(id, min(cap, cur + add))
}

function prePass() {
    let st = S()
    let now = M.turn()
    // pressure from haunted / marked land
    foreach (src in sources()) {
        let reg = ::stratMap.findRegion(src.prov)
        if (reg == null)
            continue
        let id = faithId(src.kind)
        addFaith(reg.settlement, id, src.add, src.cap)
        if (src?.spread) {
            for (local i = 0; i < reg.neighbourCount; ++i) {
                let n = reg.neighbour(i)?.region
                if (n != null && !n.isSea)
                    addFaith(n.settlement, id, src.add, src.cap)
            }
        }
    }
    // locks after the pressure: a cleansed town stays down
    foreach (name, lk in clone st.locks) {
        if (lk.until < now) {
            st.locks.$rawdelete(name)
            continue
        }
        let s = ::game.campaign().settlementByName(lk?.town ?? name)
        if (s != null && (s.religion(lk.id) ?? 0.0) > lk.cap + 0.001)
            s.setReligion(lk.id, lk.cap)
    }
}

::events.on("PreFactionTurnStart", function(e) {
    let f = e?.faction
    if (f == null || f.id != ::game.localFactionId() || !U.mapUp())
        return
    try {
        prePass()
    }
    catch (err) {
        say($"pre pass failed: {err}")
    }
})

function unrestPass() {
    let st = S()
    let now = M.turn()
    foreach (name, until in clone st.unrest) {
        if (until < now) {
            st.unrest.$rawdelete(name)
            continue
        }
        let s = ::game.campaign().settlementByName(name)
        if (s != null && s.owner?.name == CW && (s.turmoil ?? 0) < D.FAIL_UNREST)
            s.turmoil = D.FAIL_UNREST
    }
}

// --- hosts -----------------------------------------------------------------------------------------------------------
function aliveFaction(name) {
    let f = U.factionNamed(name)
    return (f != null && (f.status ?? 0) == 0) ? f : null
}

// the nearest settlement held by one of `names`: { s, f } or null
function nearestHeld(x, y, names) {
    local best = null
    local bestD = 1 << 30
    foreach (n in names) {
        let f = aliveFaction(n)
        if (f == null)
            continue
        for (local i = 0; i < f.settlementCount; ++i) {
            let s = f.settlement(i)
            if (s == null)
                continue
            let d = cheb(x, y, s.tileX, s.tileY)
            if (d < bestD) {
                bestD = d
                best = { s, f }
            }
        }
    }
    return best
}

// which faction sends a host to this town, by its dark faith
function senderFor(s, d) {
    // horde split 2026-12-11: the land decides - the herd / dead domain nearest to the town sends it
    let near = nearestHeld(s.tileX, s.tileY, K.members("dead").extend(["hell"]))?.f
    // Hell when it is the nearest; else the dead whose land this is (holderAt: in Europe not the nearest, 2026-12-14)
    let dark = K.isDead(near) ? K.holderAt(s.tileX, s.tileY, "dead") : near
    let beast = K.holderAt(s.tileX, s.tileY, "beast")
    return d.kind == "wild" ? (beast ?? dark) : (dark ?? beast)
}

// a tile `range` out from the town towards (tx, ty); woodland preferred for the herds
function hostSpot(s, tx, ty, range, wood) {
    let dx = tx - s.tileX
    let dy = ty - s.tileY
    let len = max(1, cheb(tx, ty, s.tileX, s.tileY))
    let r = range[0] + rnd(range[1] - range[0] + 1)
    local x = s.tileX + (dx * r / len)
    local y = s.tileY + (dy * r / len)
    if (wood) {
        for (local k = 0; k <= 3; ++k)
            for (local ox = -k; ox <= k; ++ox)
                for (local oy = -k; oy <= k; ++oy) {
                    let t = ::stratMap.tile(x + ox, y + oy)
                    if (t != null && t.isLand && t.groundType == ::Enum.StrategyGroundType.woodland)
                        return [x + ox, y + oy]
                }
    }
    return [x, y]
}

// extra: more spawn options (e.g. { type = ::Enum.CharacterType.namedCharacter } - only a named general can raise a fort)
function spawnHost(f, x, y, n, pool, leader, label, extra = null) {
    let o = { label, exp = 1, radius = 4 }
    foreach (k, v in (extra ?? {}))
        o[k] <- v
    // pools name the old forest / undead units: re-cast into the sender's own roster (horde split; Hell is unchanged)
    let army = Spawn.spawnNear(f, x, y, K.translate(f.name, [leader])[0], o)
    if (army == null)
        return null
    let units = []
    for (local i = 1; i < n; ++i)
        units.append(weighted(pool))
    Spawn.fill(army, K.translate(f.name, units), 1)
    return army
}

function raiseHost(s, d, f) {
    let k = K.template(f.name)   // the host tables are kept per kind: forest / undead / hell
    let target = nearestHeld(s.tileX, s.tileY, [f.name])?.s
    let spot = hostSpot(s, target?.tileX ?? s.tileX, target?.tileY ?? (s.tileY + 6), D.HOST_RANGE[k], k == "forest")
    let size = D.HOST_SIZE[k]
    let n = size[0] + rnd(size[1] - size[0] + 1)
    let pool = clone D.HOST_POOL[k]
    if (tierOf(d.share) >= 2 && (k in D.HOST_ELITE))
        pool.extend(D.HOST_ELITE[k])
    let turn = M.turn()
    let label = $"ss63_host_{turn}_{s.name}_{S().hosts}"   // unique: a win naming a label must never match another host
    let army = spawnHost(f, spot[0], spot[1], n, pool, D.HOST_LEADER[k], label)
    if (army == null) {
        say($"no room for a host near {s.name}")
        return null
    }
    let EM = require("ss63.evil_marches")
    if (k == "hell")
        EM.addHunter(label, "city")
    else
        EM.addAmbush(label)
    S().lastHost[s.name] <- turn
    S().hosts++
    let m = M.start("host", { key = s.name, span = D.HOST_DUE[k], target = { settlement = s.name, label, x = army.tileX, y = army.tileY },
        data = { faction = k, sender = f.name, faith = d.kind, units = army.unitCount } })
    let t = M.textOf(m)
    try {
        let lt = hostLetter(k, shown(s), army.unitCount, m.span, t?.penalty, C.seedOf($"host:{label}", turn, army.tileX, army.tileY))
        require("ss63.letters").send($"host:{label}", "horde_nearby", lt.title, lt.body, { urgent = true, x = army.tileX, y = army.tileY, annal = "dark" })
    } catch (_e) {}
    say($"HOST {label}: {f.name}, {army.unitCount} units at {army.tileX},{army.tileY} for {s.name} ({(d.share * 100).tointeger()}% dark)")
    try { require("ss63.hunters").introduce() } catch (_e) {}
    return m
}

// one realm-wide roll a turn; force = a town name (tests)
function hostRoll(force = null) {
    let cw = U.factionNamed(CW)
    if (cw == null)
        return null
    let st = S()
    let now = M.turn()
    local total = 0
    let pool = []
    for (local i = 0; i < cw.settlementCount; ++i) {
        let s = cw.settlement(i)
        if (s == null || require("ss63.outposts").isOpen(s))
            continue
        let d = darkOf(s)
        let w = D.HOST_WEIGHT[tierOf(d.share)]
        if (force != null && s.name == force) {
            let f = senderFor(s, d)
            return f == null ? null : raiseHost(s, d, f)
        }
        if (w == 0 || M.openFor("host", s.name) || now - (st.lastHost?[s.name] ?? -99) < D.HOST_COOLDOWN)
            continue
        total += w
        pool.append([[s, d], w])
    }
    if (force != null || pool.len() == 0 || rnd(100) >= min(total, D.HOST_CAP))
        return null
    let pick = weighted(pool)
    let f = senderFor(pick[0], pick[1])
    return f == null ? null : raiseHost(pick[0], pick[1], f)
}

function omen() {
    let cw = U.factionNamed(CW)
    if (cw == null || rnd(100) >= D.OMEN_CHANCE)
        return
    let pool = []
    for (local i = 0; i < cw.settlementCount; ++i) {
        let s = cw.settlement(i)
        if (require("ss63.outposts").isOpen(s))
            continue
        let d = darkOf(s)
        if (tierOf(d.share) > 0)
            pool.append([[s, d], tierOf(d.share)])
    }
    if (pool.len() == 0)
        return
    let p = weighted(pool)
    let town = shown(p[0])
    try {
        let o = omenLetter(p[1].kind, town, C.seedOf($"omen:{p[0].name}", M.turn()))
        require("ss63.letters").send($"omen:{p[0].name}", p[1].kind == "dead" ? "great_comet" : "faction_troubled",
            o.title, o.body, { cooldown = D.OMEN_COOLDOWN, x = p[0].tileX, y = p[0].tileY, annal = "dark", quiet = true })
    } catch (_e) {}
}

function harm(m) {
    let s = ::game.campaign().settlementByName(m.target.settlement)
    if (s == null || s.owner?.name != CW)
        return ""
    unrest(s, D.FAIL_TURNS)
    let k = m.data.faction
    if (k == "undead") {
        s.plagued = true
        return "plague"
    }
    let reg = ::stratMap.region(s.regionId)
    if (k == "hell") {
        try { require("ss63.scars").addDamage(reg.name, D.BURN, "burning host") } catch (e) { say($"burn failed: {e}") }
        return "burnt"
    }
    let n = max(0, ((s.population - s.populationMin) * D.FLIGHT).tointeger())
    s.population = max(s.populationMin, s.population - n)   // scars.flee only settles them elsewhere
    try { require("ss63.scars").flee(reg, n) } catch (_e) {}
    return "flight"
}

let PENALTY = {
    undead = "plague breaks out in the town"
    hell = "the land around it burns (war damage +30)"
    forest = "5% of its people flee"
}

// a beaten host's survivors break up: the whole stack is removed (its general goes with his bodyguard). Waits for a
// safe moment (not mid-battle); the hunter/ambush lists forget a label whose character is gone.
function scatter(ch, label) {
    let army = ch.army
    if (army == null || !army.valid)
        return
    U.whenSafe("taint scatter", function() {
        if (!army.valid)
            return
        let n = army.unitCount
        for (local i = army.unitCount - 1; i >= 0; --i)
            try { army.unit(i)?.kill() } catch (_e) {}
        say($"host {label} beaten: {n} remnant units scattered")
    }, army)
}

M.kind("host", {
    giver = "dark", forced = true
    check = function(m) {
        if (!M.owns(m.target.settlement))
            return "void"   // the town is no longer ours: the host has nothing to answer for
        let ch = M.characterOf(m.target.label)
        // beating the host in battle is enough (user 2026-11-20): the routed remnant scatters instead of being hunted
        if (ch != null && M.beaten(m.target.label, m.since)) {
            scatter(ch, m.target.label)
            return "done"
        }
        if (ch != null) {
            let a = ch.army
            if (a != null && a.valid && a.tileX != null) {
                m.target.x = a.tileX
                m.target.y = a.tileY
            }
            return M.turn() >= m.due ? "failed" : null
        }
        return M.wonNear(m.target.x, m.target.y, m.since, 3, m.target.label) != null ? "done" : "void"
    }
    reward = function(m) {
        let s = ::game.campaign().settlementByName(m.target.settlement)
        if (s != null && s.owner?.name == CW)
            cleanse(s, m.data.faith, D.REWARD_KEEP)
        try { require("ss63.hunters").hostSlain(m) } catch (e) { say($"hunters: {e}") }
    }
    penalty = function(m) {
        let what = harm(m)
        try { require("ss63.evil_marches").release(m.target.label, "city") } catch (_e) {}
        say($"host {m.target.label} stood: {what}")
    }
    text = function(m) {
        let s = ::game.campaign().settlementByName(m.target.settlement)
        let town = shown(s)
        let k = m.data.faction
        let host = D.HOST_NAME[k]
        let Host = host.slice(0, 1).toupper() + host.slice(1)
        let verb = k == "hell" ? "marches on" : k == "forest" ? "gathers in the woods by" : "has risen near"
        return {
            title = $"{Host} at {town}"
            body = $"{Host} ({m.data.units} units) {verb} {town}, drawn by the dark faith that has taken root there. Defeat it in battle within {m.span} years; a beaten host scatters."
            reward = $"the dark faith in {town} is cut by half and held down for {D.LOCK_TURNS} years; the Hunters' favour"
            penalty = $"{town} loses order for {D.FAIL_TURNS} years, {PENALTY[k]}, and the host goes hunting"
        }
    }
})

M.onTurn("taint", function() {
    unrestPass()
    hostRoll()
    omen()
})

// for the Taint map and the hunters
function summary() {
    let cw = U.factionNamed(CW)
    let tiers = [0, 0, 0, 0]
    if (cw != null)
        for (local i = 0; i < cw.settlementCount; ++i) {
            let s = cw.settlement(i)
            if (!require("ss63.outposts").isOpen(s))
                tiers[tierOf(darkOf(s).share)]++
        }
    local hosts = 0
    foreach (x in M.view().open)
        if (x.m.kind == "host")
            hosts++
    return { tiers, hosts }
}

// the letter test harness (script/dev/letter_matrix.nut): every letter kind with hand-made inputs, no save needed
function letterSamples() {
    let out = []
    let towns = ["Gdansk", "the Ruins of Constantinople", "Torun", "Krakow"]
    foreach (k in ["undead", "hell", "forest"])
        foreach (i, town in towns) {
            let pen = $"{town} loses order for {D.FAIL_TURNS} years, {PENALTY[k]}, and the host goes hunting"
            let lt = hostLetter(k, town, 5 + i, D.HOST_DUE[k], pen, C.seedOf($"host:ss63_host_{100 + i}_{town}_{i}", 100 + i * 7, 300 + i, 200 - i))
            out.append({ family = $"host/{k}", title = lt.title, body = lt.body })
        }
    foreach (kind in ["dead", "wild"])
        foreach (i, town in towns) {
            let o = omenLetter(kind, town, C.seedOf($"omen:{town}", 40 + i * 13))
            out.append({ family = $"omen/{kind}", title = o.title, body = o.body })
        }
    return out
}

return { darkOf, tierOf, faithId, cleanse, unrest, hostRoll, raiseHost, nearestHeld, aliveFaction, summary, shown,
    rnd, weighted, spawnHost, cheb, scatter, DARK, hostLetter, omenLetter, letterSamples }
