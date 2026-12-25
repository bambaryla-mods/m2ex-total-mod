// The Hunters' Order (CORE module, 2026-11-19; FEATURES_evil_taint.md 6). A voice, not a building: letters, a column
// on the mission board, and a standing (favour) that grows with what the Commonwealth does against the dark.
//
// It writes first when the first host comes or the player first beats an evil army. From then on it offers one mission
// at a time (missions.nut "order" giver): cut the root (Hunters+), burn the barrow, stand against the herds (the Grand
// Hunt), and the offers haunt.nut / herd_marks.nut register (lay the dead to rest, break the herd-mark).
// Rewards: faith cut back, favour; the general who wins the deciding battle gains a point in "Hates the Undead"
// (HatesCumans) or its beastfolk twin (HatesKievan_Rus), two at the Grand Hunt; his units +1 chevron. Since 2026-11-29
// (knightly orders, orders.nut) every won mission also lets the player pick which knightly order sends companies, and the
// gold reward is gone (user): payout() pays nothing.
//
// State (saved): ::persistent.hunters = { known, favour, hosts, slain }

let U = require("ss63.util")
let M = require("ss63.missions")
let D = require("ss63.taint_data")
let T = require("ss63.taint")
let K = require("ss63.evil_kin")   // horde split 2026-12-11: herds / dead domains by kind, the land decides
let C = require("ss63.court")
let { max, min } = require("math")

const CW = "commonwealth"
let offerers = []   // { name, rank, fn }: fn() -> made an offer (bool)

function say(msg) {
    error($"ss63.hunters: {msg}\n")
}

function H() {
    return U.saved("hunters", { known = false, favour = 0, hosts = 0, slain = 0 })
}

function rankOf() {
    local r = 0
    foreach (i, x in D.RANKS)
        if (H().favour >= x[0])
            r = i
    return r
}

function rankName() {
    return D.RANKS[rankOf()][1]
}

// --- letter text (court voice, 2026-11-25): the chancery reports what the Order writes -------------------------------
let INTRO_T = [
    "The Hunters' Order"
    "A Letter from the Hunters"
    "The Grand Huntsman Writes"
    "The Order Steps Forward"
    "Hunters at Court"
]
let INTRO = {
    arrive = [
        "A letter has reached the chancery from the Hunters' Order, who crossed with us from the dying Earth and fought the dark there before the Crossing."
        "The Grand Huntsman has written to the Crown: his Order crossed with us out of the old world, and it knows the dark better than any man at court."
        "The Hunters' Order has written to the Crown at last: they fought this on the dying Earth, they say, and it has followed us here."
        "The old soldiers of the Crossing, the Hunters' Order, send word to the chancery that what hunted us on the dying Earth has found us again."
    ]
    warn = [
        "They warn that the dark faith goes before it, town by town, and where it takes root the hosts come."
        "Their warning is plain: the dark faith comes first, and the hosts follow wherever it takes root."
        "The Grand Huntsman writes that the faith of the dead and the herd is its scout, and the hosts march to every town where it takes root."
        "The Order says the dark sends its faith ahead, town by town, and its hosts come to wherever that faith has rooted."
    ]
    court = [
        "The court is appalled to learn the old horror crossed with us, and glad the Hunters did too."
        "Nobody at court wanted to hear it, and nobody at court doubts it."
        "The Crown has read the letter twice and doubled the guard on the chapels."
        "The court had hoped the dead stayed behind with the old world; they did not, and neither, thank God, did the Hunters."
    ]
    board = [
        "They are few, but they know where to cut, and their missions will be on the board."
        "Their missions will be found on the board."
        "The Order will post its missions on the board, and the court advises taking them."
        "Look for their missions on the board."
    ]
}
// by the rank reached: [1] = Hunters, [2] = the Grand Hunt
let RANK_T = [
    null,
    ["The Order: Hunters", "We Are Hunters Now", "The Order Names Us Hunters", "Among the Hunters", "The Hunters Take Us In"],
    ["The Order: the Grand Hunt", "The Grand Hunt Is Called", "The Grand Hunt Rides", "The Order Calls the Hunt", "Horns for the Grand Hunt"]
]
let RANK_NEWS = [
    null,
    [
        "The Order counts the Commonwealth among the Hunters now."
        "The Grand Huntsman writes that the Commonwealth no longer watches the dark but hunts it, and the Order names us Hunters."
        "The Hunters' Order has taken the Commonwealth into its ranks as Hunters."
        "By the Order's reckoning we have earned the name of Hunters."
    ],
    [
        "The Grand Hunt is called."
        "The Order has called the Grand Hunt, and it has called it for us."
        "The Grand Huntsman has sounded the horn for the Grand Hunt."
        "For the first time since the Crossing, the Order has called the Grand Hunt."
    ]
]
let RANK_PROMISE = [
    null,
    [
        "They will show us the roots of the dark, and pay better for the work."
        "From now on the Order will point us at the roots of the dark, and its purse opens wider for the work."
        "They promise to name the towns that feed the dark faith, and to pay more for every one we cut out."
        "The roots of the dark will be shown to us, and the Order pays better from now on."
    ],
    [
        "Where the herds pour out of the forest, the Order will ride with us."
        "When the herds come out of the forest, the Order rides beside our armies."
        "Wherever the great herds march, the Order means to meet them with us."
        "They will ride with us against the great herds of the forest."
    ]
]
let RANK_COURT = [
    null,
    [
        "The court is flattered, which does not happen often."
        "The chancery has framed the letter."
        "The court likes being paid for work it would have done anyway."
        "The Crown accepts the honour and asks only that the work go on."
    ],
    [
        "The court is proud, and the army is already sharpening its spears."
        "God speed the Hunt, and God help the herds."
        "The court has never cheered a letter so loudly."
        "The beasts have had the forest to themselves too long, and the court says so."
    ]
]

function introLetter(seed) {
    return {
        title = C.draw(INTRO_T, [seed, "title"])
        body = " ".join([C.draw(INTRO.arrive, [seed, "arrive"]), C.draw(INTRO.warn, [seed, "warn"]),
            C.draw(INTRO.court, [seed, "court"]), C.draw(INTRO.board, [seed, "board"])])
    }
}

// after = the rank reached (1 or 2)
function rankLetter(after, seed) {
    let r = after >= 2 ? 2 : 1
    return {
        title = C.draw(RANK_T[r], [seed, "title"])
        body = " ".join([C.draw(RANK_NEWS[r], [seed, "news"]), C.draw(RANK_PROMISE[r], [seed, "promise"]), C.draw(RANK_COURT[r], [seed, "court"])])
    }
}

function letter(key, title, body, opts = null) {
    try { require("ss63.letters").send(key, "great_council", title, body, opts) } catch (_e) {}
}

function introduce() {
    let h = H()
    if (h.known)
        return
    h.known = true
    say("the Order writes for the first time")
    let lt = introLetter(C.seedOf("hunters:intro", M.turn()))
    letter("hunters:intro", lt.title, lt.body, { once = true, urgent = true })
}

function favour(n, why) {
    let h = H()
    let before = rankOf()
    h.favour = max(0, h.favour + n)
    say($"favour {n > 0 ? "+" : ""}{n} ({why}): {h.favour}")
    let after = rankOf()
    if (after > before) {
        let lt = rankLetter(after, C.seedOf($"hunters:rank:{after}", M.turn()))
        letter($"hunters:rank:{after}", lt.title, lt.body, { once = true })
    }
}

// the gold reward is gone (knightly orders, 2026-11-29, user): a won mission brings an order's companies instead
function payout(_gold) {
    return 0
}

// the winner of the deciding battle: a trait point and a chevron for his units (this session's armies only)
// TESTWUP phase 3 (2026-11-27): the Order's companies for a won hunt (Dawnguard vs the dead and Hell, the Order's own vs
// the forest). They join the winning army while it has room, else the Commonwealth town nearest the battle (the capital
// when the win is not known). Returns the letter clause, "" when nothing is given.
// Knightly orders (2026-11-29): the companies no longer come straight from the Order (D.ORDER_UNITS); the win is queued
// and the player picks which knightly order answers (orders.nut + orders_window.nut).
function orderUnits(w, enemy, army) {
    try {
        return require("ss63.orders").queue(w, enemy, "hunt", null, null, army)
    }
    catch (e) {
        say($"order reward failed: {e}")
        return ""
    }
}

function rewardWinner(w, enemy) {
    let live = M.winArmy(w)
    let army = live?.army
    let units = orderUnits(w, enemy, (army != null && army.valid) ? army : null)
    if (army == null || !army.valid)
        return units
    local chevrons = 0
    for (local i = 0; i < army.unitCount; ++i) {
        let u = army.unit(i)
        if (u != null && !u.isDead && (u.experience ?? 0) < 9 && !require("ss63.legion_rules").isLegionType(u.type?.name)) {
            u.experience = (u.experience ?? 0) + 1
            chevrons++
        }
    }
    let trait = D.ORDER_TRAIT?[enemy]
    let rec = live?.leader?.record
    if (trait != null && rec != null && rec.valid) {
        try { rec.addTraitPoints(trait, rankOf() >= 2 ? 2 : 1) } catch (e) { say($"trait failed: {e}") }
    }
    let honour = rec != null ? $"{rec.displayName} and his men are honoured ({chevrons} units +1 chevron)" : ""
    return honour == "" ? units : (units == "" ? honour : $"{honour}; {units}")
}

// a host of the dark destroyed (taint.nut)
function hostSlain(m) {
    H().hosts++
    introduce()
    favour(1, "host")
    let w = M.wonNear(m.target.x, m.target.y, m.since, 3, m.target.label)
    let txt = rewardWinner(w, m.data.faction)
    if (txt != "")
        M.note("order", $"The Order honours the victors at {T.shown(::game.campaign().settlementByName(m.target.settlement))}: {txt}.")
}

// --- shared target helpers ---------------------------------------------------------------------------------------------
function cwTowns() {
    let cw = U.factionNamed(CW)
    let out = []
    if (cw != null)
        for (local i = 0; i < cw.settlementCount; ++i) {
            let s = cw.settlement(i)
            if (!require("ss63.outposts").isOpen(s))      // a village or inn is no town to hunt around
                out.append(s)
        }
    return out
}

function nearestCw(x, y) {
    local best = null
    local bestD = 1 << 30
    foreach (s in cwTowns()) {
        let d = T.cheb(x, y, s.tileX, s.tileY)
        if (d < bestD) {
            bestD = d
            best = s
        }
    }
    return { s = best, d = bestD }
}

// Commonwealth settlements bordering a province
function cwNeighbours(provName) {
    let reg = ::stratMap.findRegion(provName)
    let out = []
    if (reg == null)
        return out
    for (local i = 0; i < reg.neighbourCount; ++i) {
        let n = reg.neighbour(i)?.region
        if (n != null && !n.isSea && n.settlement?.owner?.name == CW)
            out.append(n.settlement)
    }
    return out
}

// the settlement feeding a town's dark faith: dark-held, up to ROOT_DEPTH provinces out, highest share of the faith
function rootOf(s, kind) {
    let holders = {}
    foreach (n in (kind == "wild" ? K.members("beast") : K.members("dead").extend(["hell"])))
        holders[n] <- true
    let id = T.faithId(kind)
    let start = ::stratMap.region(s.regionId)
    let seen = { [start.name] = true }
    local ring = [start]
    local best = null
    local bestShare = -1.0
    for (local depth = 0; depth < D.ROOT_DEPTH; ++depth) {
        let next = []
        foreach (r in ring)
            for (local i = 0; i < r.neighbourCount; ++i) {
                let n = r.neighbour(i)?.region
                if (n == null || n.isSea || n.name in seen)
                    continue
                if ((r.neighbour(i)?.crossingCount ?? 1) == 0)
                    continue
                seen[n.name] <- true
                next.append(n)
                let ns = n.settlement
                if (ns == null || !(ns.owner?.name in holders))
                    continue
                let sh = ns.religion(id) ?? 0.0
                if (sh > bestShare + 0.001 || (best != null && sh > bestShare - 0.001 && T.cheb(s.tileX, s.tileY, ns.tileX, ns.tileY) < T.cheb(s.tileX, s.tileY, best.tileX, best.tileY))) {
                    best = ns
                    bestShare = sh
                }
            }
        if (best != null)
            break
        ring = next
    }
    return best
}

// --- burn the barrow / stand against the herds: a labelled stack to destroy ----------------------------------------------
function stackCheck(m) {
    if ((m.target?.label ?? "") == "")
        return "void"   // its stack never rose (no room, or the faction is gone)
    let ch = M.characterOf(m.target.label)
    // beaten in battle is enough (2026-11-22): no chasing a general who got away; his remnant scatters
    if (ch != null && M.beaten(m.target.label, m.since)) {
        T.scatter(ch, m.target.label)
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

// --- cut the root --------------------------------------------------------------------------------------------------
// The root of a town's dark faith is a dark-held settlement up to ROOT_DEPTH provinces out. Since 2026-11-27
// (docs/features/2026-11-27-castle-placement-rework-design.md 6.4) an accepted offer raises the root's host, dug in at
// a camp near it: a fort with NO wall (user 2026-11-27: fort walls don't fit the dark hosts). Beating the host is the
// mission (stackCheck, like every stack mission). A foreign legion's castle that rises in dark hands still
// starts the FORCED castle_root mission at that castle (castles.nut -> startCastleRoot): taking it is the mission.
let ROOT_BASE = {
    giver = "order", forced = false
    reward = function(m) {
        let town = ::game.campaign().settlementByName(m.data.town)
        if (town?.owner?.name == CW)
            T.cleanse(town, m.data.faith, D.ROOT_KEEP)
        foreach (n in cwNeighbours(::stratMap.region(::game.campaign().settlementByName(m.target.settlement).regionId).name))
            if (n.name != m.data.town)
                T.cleanse(n, m.data.faith, D.ROOT_NEAR_KEEP)
        m.data.paid <- payout(D.ROOT_GOLD)
        favour(1, "cut_root")
        // knightly orders (2026-11-29): a won mission lets the player pick an order's companies
        let w = M.wonNear(m.target?.x ?? -99, m.target?.y ?? -99, m.since, 3, m.target?.label)
        let txt = orderUnits(w, m.data.faith == "wild" ? "forest" : "undead", null)
        if (txt != "")
            M.note("order", txt + ".")
    }
    penalty = @(m) favour(-1, "cut_root")
}

function rootText(m, body) {
    let root = T.shown(::game.campaign().settlementByName(m.target.settlement))
    let town = T.shown(::game.campaign().settlementByName(m.data.town))
    let what = m.data.faith == "wild" ? "the herds'" : "the dead's"
    return {
        title = $"Cut the root at {root}"
        body = body(root, town, what)
        reward = $"that faith in {town} cut to a quarter (and halved in our other towns bordering {root}), the Order's favour, companies from a knightly order of your choice"
        penalty = "the Order's favour"
    }
}

// the root's host, dug in at a wall-less fort near (x, y). Only a named general can raise a fort (probe 2026-11-27: a
// captain gets notNamedCharacter), so the host is led by one (off the family tree); the engine also refuses a fort
// right by a town, so he walks the rings 3-6 around (x, y) until the ground takes one. Returns the host's army, or null.
function fortOk(army) {
    try { return army.fieldConstructionTest(0) == ::Enum.FieldConstruction.ok } catch (_e) { return false }
}

function rootCamp(fname, x, y, label) {
    let f = T.aliveFaction(fname)
    let leader = D.HOST_LEADER?[K.template(fname)]   // the host tables are per kind; spawnHost re-casts the units
    let pool = D.HOST_POOL?[K.template(fname)]
    if (f == null || leader == null || pool == null) {
        say($"root camp: no host for {fname}")
        return null
    }
    let n = D.BARROW_SIZE[0] + T.rnd(D.BARROW_SIZE[1] - D.BARROW_SIZE[0] + 1)
    let army = T.spawnHost(f, x, y, n, pool, leader, label, { type = ::Enum.CharacterType.namedCharacter, family = false })
    if (army == null) {
        say($"root camp: no room for {fname}'s host near ({x},{y})")
        return null
    }
    let ch = army.leader
    local tries = 0
    for (local r = 3; r <= 6 && !fortOk(army) && tries < 24; ++r)
        for (local dx = -r; dx <= r && !fortOk(army) && tries < 24; ++dx)
            foreach (dy in [-r, r]) {
                let t = ::stratMap.tile(x + dx, y + dy)
                if (t == null || !t.isLand || t.isImpassable || t.characterCount > 0 || t.hasSettlement || t.hasFort)
                    continue
                tries++
                ch.relocate(t.x, t.y)
                if (fortOk(army))
                    break
            }
    local fo = null
    if (fortOk(army)) {
        let money = f.money
        try { fo = ch.createFort() } catch (e) { say($"root camp: fort failed: {e}") }
        f.money = money    // the dark host pays nothing for its camp
        if (fo != null)
            try { fo.fortificationLevel = -1 } catch (e) { say($"root camp: wall: {e}") }
    }
    require("ss63.evil_marches").addAmbush(label)
    say($"root camp: {fname} host {label} at ({ch?.x},{ch?.y}), fort {fo != null ? "dug in" : "none (no ground for one)"}")
    return fo?.army ?? army
}

let ROOT_DEF = clone ROOT_BASE
ROOT_DEF.check <- @(m) stackCheck(m)
ROOT_DEF.onAccept <- function(m) {
    if ((m.target?.label ?? "") != "")
        return
    let root = ::game.campaign().settlementByName(m.target.settlement)
    let fname = root?.owner?.name ?? ""
    let label = $"ss63_root_{M.turn()}_{m.id}"
    let army = !K.isDark(fname) ? null : rootCamp(fname, root.tileX, root.tileY, label)
    if (army == null)
        return
    m.target.label <- label
    m.target.x = army.tileX
    m.target.y = army.tileY
}
ROOT_DEF.text <- @(m) rootText(m, @(root, town, what) $"{root} feeds {what} faith in {town}, and its host has dug in at a camp nearby. Break that host, and their hold on {town} breaks.")
M.kind("cut_root", ROOT_DEF)

let CASTLE_ROOT_DEF = clone ROOT_BASE
CASTLE_ROOT_DEF.forced = true
CASTLE_ROOT_DEF.check <- @(m) M.owns(m.target.settlement) ? "done" : M.turn() >= m.due ? "failed" : null
CASTLE_ROOT_DEF.text <- @(m) rootText(m, @(root, town, what) $"{root} feeds {what} faith in {town}. Take it, and their hold on {town} breaks.")
M.kind("castle_root", CASTLE_ROOT_DEF)

function castleName(main) {
    return $"{main.name}_Castle"
}

function rootOpen(name) {
    return M.openFor("cut_root", name) || M.openFor("castle_root", name)
}

// a dark castle rose in a province the Commonwealth took (castles.nut): the forced mission at it
function startCastleRoot(castle, prov) {
    let main = ::stratMap.findRegion(prov)?.settlement
    let holder = castle.owner?.name ?? ""
    let faith = K.isBeast(holder) ? "wild" : "dead"
    if (main == null || rootOpen(castle.name))
        return null
    let m = M.start("castle_root", { key = castle.name, span = D.ROOT_TURNS, target = { settlement = castle.name, x = castle.tileX, y = castle.tileY },
        data = { town = main.name, faith } })
    let what = faith == "wild" ? "the herds" : holder == "hell" ? "the Hell Host" : "the dead"
    M.note("order", $"A castle of {what} has risen in the hills above {T.shown(main)}: the {T.shown(castle)}. The Order bids us cut the root there.")
    return m
}

function offerCutRoot() {
    local best = null
    foreach (s in cwTowns()) {
        let d = T.darkOf(s)
        if (T.tierOf(d.share) == 0)
            continue
        let root = rootOf(s, d.kind)
        if (root == null || rootOpen(castleName(root)) || rootOpen(root.name))
            continue
        if (best == null || d.share > best.share)
            best = { town = s.name, root, share = d.share, kind = d.kind }
    }
    if (best == null)
        return false
    // the root town itself; its host digs in at a camp when the offer is taken (ROOT_DEF.onAccept)
    let target = best.root
    M.offer("cut_root", { key = target.name, span = D.ROOT_TURNS, target = { settlement = target.name, x = target.tileX, y = target.tileY, label = "" },
        data = { town = best.town, faith = best.kind } })
    return true
}

M.kind("barrow", {
    giver = "order", forced = false
    check = stackCheck
    onAccept = function(m) {
        if (m.target?.label != null && m.target.label != "")
            return
        let und = K.holderAt(m.target.x, m.target.y, "dead")   // the nearest dead domain raises the barrow
        if (und == null)
            return
        let label = $"ss63_barrow_{M.turn()}_{m.id}"
        let n = D.BARROW_SIZE[0] + T.rnd(D.BARROW_SIZE[1] - D.BARROW_SIZE[0] + 1)
        let army = T.spawnHost(und, m.target.x, m.target.y, n, D.HOST_POOL.undead, "Undead Black Knights", label)
        if (army == null) {
            say("no room for the barrow host")
            return
        }
        require("ss63.evil_marches").addAmbush(label)
        m.target.label <- label
        m.target.x = army.tileX
        m.target.y = army.tileY
        m.data.units <- army.unitCount
    }
    reward = function(m) {
        let near = nearestCw(m.target.x, m.target.y).s
        if (near != null)
            T.cleanse(near, "dead", 0.5)
        m.data.paid <- payout(D.BARROW_GOLD)
        favour(1, "barrow")
        let txt = rewardWinner(M.wonNear(m.target.x, m.target.y, m.since, 3, m.target.label), "undead")
        if (txt != "")
            M.note("order", txt + ".")
    }
    penalty = function(m) {
        favour(-1, "barrow")
        try { require("ss63.evil_marches").release(m.target.label, "city") } catch (_e) {}
    }
    text = function(m) {
        let near = T.shown(nearestCw(m.target.x, m.target.y).s)
        return {
            title = $"Burn the barrow near {near}"
            body = m.data?.existing ? $"A host of the dead lies up in a barrow near {near}, waiting. Find it and destroy it."
                                    : $"The dead stir in an old barrow near {near}. Accept, and they will rise; then destroy them."
            reward = $"the dead's faith in {near} halved, the Order's favour, honours for the victor, companies from a knightly order of your choice"
            penalty = "the Order's favour, and the host goes hunting"
        }
    }
})

function undeadStackNear() {
    // a pinned ambush stack of the dead, or an undead field army, within BARROW_RANGE of our land
    let EM = U.saved("evilMarches", { ambush = [] })
    foreach (label in EM.ambush) {
        let ch = M.characterOf(label)
        let a = ch?.army
        if (a == null || !a.valid || a.tileX == null)
            continue
        let dead = K.isDead(a.faction)   // any dead domain's stack (horde split 2026-12-11)
        if (dead && nearestCw(a.tileX, a.tileY).d <= D.BARROW_RANGE && !M.targeted(label))
            return { label, x = a.tileX, y = a.tileY, units = a.unitCount }
    }
    return null
}

function offerBarrow() {
    let st = undeadStackNear()
    if (st != null) {
        M.offer("barrow", { key = st.label, span = D.BARROW_TURNS, target = { label = st.label, x = st.x, y = st.y }, data = { existing = true, units = st.units } })
        return true
    }
    if (K.alive("dead").len() == 0)
        return false
    // a barrow out in the land beyond one of our towns
    let towns = cwTowns()
    if (towns.len() == 0)
        return false
    // a land tile 6-10 out from one of our towns, outside our own provinces (dark land first)
    let s = towns[T.rnd(towns.len())]
    let dirs = [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, -1], [1, -1], [-1, 1]]
    let k0 = T.rnd(8)
    local spot = null
    for (local pass = 0; pass < 2 && spot == null; ++pass)
        for (local k = 0; k < dirs.len() && spot == null; ++k) {
            let d = dirs[(k + k0) % 8]
            for (local r = 6; r <= 10 && spot == null; ++r) {
                let t = ::stratMap.tile(s.tileX + d[0] * r, s.tileY + d[1] * r)
                if (t == null || !t.isLand)
                    continue
                let o = ::stratMap.region(t.regionId)?.faction?.name
                if (o != CW && (pass == 1 || (o in T.DARK)))
                    spot = [s.tileX + d[0] * r, s.tileY + d[1] * r]
            }
        }
    if (spot == null || M.openFor("barrow", $"{spot[0]},{spot[1]}"))
        return false
    let x = spot[0]
    let y = spot[1]
    M.offer("barrow", { key = $"{x},{y}", span = D.BARROW_TURNS, target = { label = "", x, y }, data = { existing = false } })
    return true
}

M.kind("stand_herds", {
    giver = "order", forced = false
    check = stackCheck
    reward = function(m) {
        m.data.paid <- payout(D.STAND_GOLD)
        favour(2, "stand_herds")
        let txt = rewardWinner(M.wonNear(m.target.x, m.target.y, m.since, 3, m.target.label), "forest")
        if (txt != "")
            M.note("order", txt + ".")
    }
    penalty = @(m) favour(-1, "stand_herds")
    text = function(m) {
        let near = T.shown(nearestCw(m.target.x, m.target.y).s)
        return {
            title = $"Stand against the herds near {near}"
            body = $"A great herd out of the northern forest is on the march near {near}. The Grand Hunt rides: meet it and break it."
            reward = $"the Order's favour (+2), honours for the victor, companies from a knightly order of your choice"
            penalty = "the Order's favour"
        }
    }
})

function offerStand() {
    let EM = U.saved("evilMarches", { hunters = [] })
    foreach (h in EM.hunters) {
        if (h.label.indexof("ss63_incursion_") == null || M.targeted(h.label))
            continue
        let a = M.characterOf(h.label)?.army
        if (a == null || !a.valid || a.tileX == null || nearestCw(a.tileX, a.tileY).d > D.BARROW_RANGE)
            continue
        M.offer("stand_herds", { key = h.label, span = D.STAND_TURNS, target = { label = h.label, x = a.tileX, y = a.tileY } })
        return true
    }
    return false
}

// --- offers --------------------------------------------------------------------------------------------------------
// other modules add their own (haunt.nut, herd_marks.nut): fn() -> bool
function addOffer(name, rank, fn) {
    offerers.append({ name, rank, fn })
}

addOffer("stand_herds", 2, offerStand)
addOffer("cut_root", 1, offerCutRoot)
addOffer("barrow", 0, offerBarrow)

function offerTurn(force = null) {
    if (!H().known || (!M.giverFree("order") && force == null))
        return false
    let r = rankOf()
    let list = offerers.filter(@(o) o.rank <= r && (force == null || o.name == force))
    if (list.len() == 0)
        return false
    // start the round at a random offerer so one kind does not crowd out the rest
    let k = T.rnd(list.len())
    for (local i = 0; i < list.len(); ++i) {
        let o = list[(k + i) % list.len()]
        try {
            if (o.fn())
                return true
        }
        catch (e) {
            say($"offer {o.name} failed: {e}")
        }
    }
    return false
}

M.onTurn("hunters", @() offerTurn())

// first contact: the first player win over an evil army
U.onBattleEnd("hunters", function(b) {
    let cw = U.factionNamed(CW)
    if (cw == null)
        return
    local mine = -1
    for (local s = 0; s < b.sideCount; ++s)
        if (b.side(s)?.hasFaction(cw.id) && b.side(s).result == 2)
            mine = s
    if (mine < 0)
        return
    for (local s = 0; s < b.sideCount; ++s) {
        if (s == mine)
            continue
        let side = b.side(s)
        local evil = false
        foreach (n, _v in T.DARK) {
            let f = U.factionNamed(n)
            if (f != null && side?.hasFaction(f.id))
                evil = true
        }
        if (!evil)
            continue
        let ss = ::battle.sideStrength(s)
        H().slain += max(0, (ss?.deployed ?? 0) - (ss?.remaining ?? 0))
        introduce()
    }
})

// the letter test harness (script/dev/letter_matrix.nut): every letter kind, no save needed
function letterSamples() {
    let out = []
    foreach (i in [0, 1, 2, 3]) {
        let a = introLetter(C.seedOf("hunters:intro", 20 + i * 17))
        out.append({ family = "intro", title = a.title, body = a.body })
        foreach (r in [1, 2]) {
            let b = rankLetter(r, C.seedOf($"hunters:rank:{r}", 30 + i * 11))
            out.append({ family = $"rank{r}", title = b.title, body = b.body })
        }
    }
    return out
}

return { introLetter, rankLetter, letterSamples, introduce, favour, hostSlain, payout, rewardWinner, rankOf, rankName, known = @() H().known, favourOf = @() H().favour,
    addOffer, offerTurn, cwNeighbours, cwTowns, nearestCw, rootOf, stackCheck, H, startCastleRoot, rootCamp }
