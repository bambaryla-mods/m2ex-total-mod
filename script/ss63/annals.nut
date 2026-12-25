// The Chronicle's store and capture (CORE module, 2026-11-19; FEATURES_chronicle_story.md 2-3, idea 19).
// The in-game name is "Chronicle"; ss63/chronicle.nut is the older rulers/lords name registry and keeps its name.
//
// One row per entry, written as finished text (title + body) when it happens, in the letters' voice:
//   - every letter sent with opts.annal = kind (letters.nut) is also written here, even when the letter itself is held
//     back by the 3-a-turn limit: capitals, the Shadow's conquests, realm ranks, schools, titles, revivals
//   - the player's own captures and losses (an owner diff at the player's turn end and turn start)
//   - wars and peaces with factions that have ever bordered the player (neighbours.nut; a stance diff at the player's turn start)
//   - the player's battles with BATTLE_MIN_MEN men in all, and every siege
//   - the deaths of great generals (career level GREAT_LEVEL+, a region title, the heir, or GREAT_WINS book wins);
//     kings are written by reigns.nut. A death hands its record to last_wishes.onGreatDeath.
// Rows carry a small `d` table of numbers the verdict (reigns.nut) counts: battle { w, c, l, f }, loss { cap }.
// d.g (battle, capture; since 2026-12-25) is the label of our general there, for the book's link to him.
// The digest of each of the player's battles is also kept in memory (not saved) for last wishes (who killed him).
//
// State (saved): ::persistent.annals = { seq, read, init, rows = [{ n, turn, year, kind, x, y, title, body, d }],
//   mine = { province -> true }, wars = { faction -> true }, fame = { label -> { name, school, b, w, c, l, last } } }

let U = require("ss63.util")
let D = require("ss63.chronicle_data")
let VO = require("ss63.letters_voice")
let T = require("ss63.letters_data")
let { max, min } = require("math")

function say(msg) {
    error($"ss63.annals: {msg}\n")
}

function S() {
    return U.saved("annals", { seq = 0, read = 0, init = false, rows = [], mine = {}, wars = {}, fame = {} })
}

local version = 0   // bumped on every add; the book polls it

function turnNow() {
    return ::game.campaign()?.turnNumber ?? 0
}

function yearNow() {
    let y = ::game.campaign()?.year ?? 0
    return y.tointeger()
}

function me() {
    return ::game.localFaction()
}

// the oldest row of the lowest importance goes first; importance 3 rows are kept for the whole campaign
function fold(st) {
    foreach (imp in [1, 2]) {
        foreach (i, row in st.rows) {
            if ((D.KINDS?[row.kind]?.imp ?? 1) == imp) {
                st.rows.remove(i)
                return
            }
        }
    }
}

// d: a small table of numbers (or null). Returns the row number, or -1.
function add(kind, title, body, x = -1, y = -1, d = null) {
    let c = ::game.campaign()
    if (c == null || !c.isOpen || !U.mapUp())
        return -1
    let st = S()
    st.seq++
    let row = { n = st.seq, turn = c.turnNumber, year = yearNow(), kind, x = x ?? -1, y = y ?? -1, title = title ?? "", body = require("ss63.letters").paragraphs(body ?? "") }
    if (d != null)
        row.d <- d
    st.rows.append(row)
    for (local guard = 0; st.rows.len() > D.MAX_ROWS && guard < 5; ++guard)
        fold(st)
    version++
    say($"[{kind}] {row.title}")
    return st.seq
}

// --- small text helpers -----------------------------------------------------------------------------------------
let abs = @(v) v < 0 ? -v : v

function thousands(n) {
    local s = $"{n}"
    local out = ""
    while (s.len() > 3) {
        out = "," + s.slice(s.len() - 3) + out
        s = s.slice(0, s.len() - 3)
    }
    return s + out
}

function cityName(s) {
    let n = s?.displayName ?? s?.name ?? "the city"
    let at = n.indexof(",")
    return at == null ? n : n.slice(0, at)
}

function placeAt(x, y) {
    let t = ::stratMap.tile(x, y)
    let reg = t == null ? null : ::stratMap.region(t.regionId)
    if (reg == null || reg.isSea)
        return "the sea"
    return reg.settlement != null ? cityName(reg.settlement) : (reg.displayName ?? reg.name)
}

function careerName(rec) {
    let c = U.careerOf(rec)
    if (c.trait == null || c.level <= 0)
        return ""
    return T.CAREER_RANKS?[c.trait]?[c.level] ?? ""
}

function schoolOf(rec) {
    try { return require("ss63.cw_generals").schoolOf(rec) } catch (_e) { return null }
}

// --- captures and losses: the player's provinces, diffed -----------------------------------------------------------
function provincesOf(f) {
    return U.ownedProvinces(f)
}

function diffOwners() {
    let pl = me()
    if (pl == null)
        return
    let st = S()
    let cur = provincesOf(pl)
    let was = ::persistent?.lettersWorld?.owners ?? {}
    let caps = ::persistent?.lettersWorld?.caps ?? {}
    foreach (p, _ in cur) {
        if (p in st.mine)
            continue
        let s = ::stratMap.findRegion(p)?.settlement
        if (s == null)
            continue
        let from = was?[p] ?? ""
        let city = cityName(s)
        local taker = ""
        local g = ""   // his label: the book makes a link of him while he lives
        try {
            let rec = s.character(0)?.record
            taker = rec?.displayName ?? ""
            if (rec != null && taker != "")
                g = require("ss63.labels").ensureLabel(rec)
        } catch (_e) {}
        let who = taker != "" ? taker : $"the army of {VO.people(pl.name)}"
        let k = [city, from, "take"]
        let open = from == "" || from == pl.name ? $"{city} opened its gates to {who}."
            : VO.pick([$"{city} opened its gates to {who}.", $"{who} took {city} from {VO.people(from)}.", $"{T.cap(VO.people(from))} lost {city} to {who}."], k)
        let title = VO.pick([$"{city} Taken", $"The Taking of {city}", $"{city} Under Our Banners"], k)
        let isCap = from != "" && caps?[from] == p
        add("capture", title, VO.sentences([T.cap(open), VO.voice(pl.name, $"{turnNow()}|{city}").take(city), isCap ? $"It was the old capital of {VO.people(from)}." : ""]), s.tileX, s.tileY, isCap ? { cap = 1, f = from, g } : { f = from, g })
        if (isCap)
            try { require("ss63.world_portrait").request("capital") } catch (_e) {}
    }
    foreach (p, _ in st.mine) {
        if (p in cur)
            continue
        let reg = ::stratMap.findRegion(p)
        let s = reg?.settlement
        if (s == null)
            continue
        let now = reg.faction?.name ?? "slave"
        let city = cityName(s)
        let k = [city, now, "lose"]
        let isCap = caps?[pl.name] == p
        add("loss", VO.pick([$"{city} Lost", $"The Loss of {city}", $"{city} Falls to {VO.short(now)}"], k),
            VO.sentences([VO.pick([$"{T.cap(VO.people(now))} took {city} from us.", $"{city} fell to {VO.people(now)}."], k), VO.voice(now, $"{turnNow()}|{city}").take(city),
                isCap ? "It was our first city in this world, and the chroniclers wrote this page in black." : ""]),
            s.tileX, s.tileY, isCap ? { cap = 1, f = now } : { f = now })
    }
    st.mine = cur
}

// --- wars and peaces with the factions that have ever bordered the player ------------------------------------------
function diffWars() {
    let pl = me()
    if (pl == null)
        return
    let c = ::game.campaign()
    let st = S()
    let N = require("ss63.neighbours")
    N.scan()
    foreach (name, _ in N.ever()) {
        let f = U.factionNamed(name)
        if (f == null || f.status != 0)
            continue
        local war = false
        try { war = c.checkStance(::Enum.DiplomaticRelation.war, pl, f) } catch (_e) { continue }
        let was = name in st.wars
        if (war && !was) {
            st.wars[name] <- true
            add("war", VO.pick([$"War with {VO.short(name)}", $"{VO.short(name)} at War with Us", $"The War Against {VO.short(name)}"], [name, turnNow()]),
                VO.sentences([$"{T.cap(VO.people(pl.name))} and {VO.people(name)} went to war.", VO.voice(name, $"{turnNow()}|war").warOn]), -1, -1, { f = name })
        }
        else if (!war && was) {
            st.wars.$rawdelete(name)
            add("peace", VO.pick([$"Peace with {VO.short(name)}", $"The War with {VO.short(name)} Ends"], [name, turnNow()]),
                $"The war with {VO.people(name)} was over, for now.", -1, -1, { f = name })
        }
    }
}

// --- battles ------------------------------------------------------------------------------------------------------
let recent = []   // the last 8 digests of the player's battles (not saved)

function generalsOf(side) {
    let out = []
    for (local a = 0; a < (side?.armyCount ?? 0); ++a) {
        local rec = null
        try { rec = side.armySlot(a)?.army?.leader?.record } catch (_e) {}
        if (rec == null)
            continue
        let label = require("ss63.labels").ensureLabel(rec)
        out.append([label, rec.displayName ?? "", rec.faction?.name ?? ""])
    }
    return out
}

function digest(b) {
    let pl = me()
    if (pl == null)
        return null
    let d = { turn = turnNow(), x = b.strategyX, y = b.strategyY, mine = -1, sides = [], siege = false }
    try { d.siege = b.conflictType == 3 || b.conflictType == 4 } catch (_e) {}   // 3 siege, 4 sally (2 open field)
    for (local i = 0; i < b.sideCount; ++i) {
        let s = b.side(i)
        let str = ::battle.sideStrength(i)
        let facs = []
        for (local j = 0; j < (s?.factionCount ?? 0); ++j)
            facs.append(s.faction(j)?.name ?? "slave")
        if (facs.indexof(pl.name) != null)
            d.mine = i
        d.sides.append({ facs, result = s?.result ?? 0, success = s?.success ?? 0, men = str?.deployed ?? 0, left = str?.remaining ?? 0, gens = [] })
    }
    if (d.mine < 0)
        return null
    let LW = require("ss63.letters_world")
    if (!LW.nearEyes(LW.playerEyes(pl), d.x, d.y))
        return null
    foreach (i, side in d.sides)
        side.gens = generalsOf(b.side(i))
    return d
}

function fameOf(label) {
    return S().fame?[label]
}

// result: 2 won, 1 draw, else lost
function bumpFame(gen, result, crushing) {
    let st = S()
    let label = gen[0]
    if (label == "")
        return
    if (!(label in st.fame)) {
        if (st.fame.len() >= 400) {
            // the longest-quiet entries go first
            local oldest = null
            foreach (k, e in st.fame)
                if (oldest == null || e.last < st.fame[oldest].last)
                    oldest = k
            if (oldest != null)
                st.fame.$rawdelete(oldest)
        }
        local school = ""
        try { school = schoolOf(::game.campaign().findCharacterByLabel(label)) ?? "" } catch (_e) {}
        st.fame[label] <- { name = gen[1], school, b = 0, w = 0, c = 0, l = 0, last = 0 }
    }
    let e = st.fame[label]
    e.b++
    if (result == 2)
        e.w++
    else if (result != 1)
        e.l++
    if (crushing)
        e.c++
    e.last = turnNow()
    if (gen[1] != "")
        e.name = gen[1]
}

function battleRow(d) {
    let pl = me()
    let my = d.sides[d.mine]
    local foe = null
    foreach (i, s in d.sides)
        if (i != d.mine && (foe == null || s.men > foe.men))
            foe = s
    if (foe == null)
        return
    local total = 0
    foreach (s in d.sides)
        total += s.men
    if (total < D.BATTLE_MIN_MEN && !d.siege)
        return
    let place = placeAt(d.x, d.y)
    let enemy = foe.facs.len() > 0 ? foe.facs[0] : "slave"
    let gen = my.gens.len() > 0 && my.gens[0][1] != "" ? my.gens[0][1] : $"the army of {VO.people(pl.name)}"
    let won = my.result == 2
    let draw = my.result == 1
    let crushing = won ? my.success >= 3 : (foe.result == 2 && foe.success >= 3)
    let k = [place, enemy, d.turn]
    let e = VO.people(enemy)
    local open
    if (won)
        open = VO.pick(crushing ? D.CRUSHED : D.WON, k)(gen, e, place)
    else if (draw)
        open = $"{gen} and {VO.people(enemy)} fought near {place} until dark, and neither side would call it a victory."
    else
        open = VO.pick(crushing ? D.ROUTED : D.LOST, k)(gen, e, place)
    open = T.cap(open)
    let lost = max(0, my.men - my.left)
    let elost = max(0, foe.men - foe.left)
    let tally = $"Of {thousands(my.men)} men {VO.people(pl.name)} lost {thousands(lost)}; {VO.people(enemy)} left {thousands(elost)} of {thousands(foe.men)} on the field."
    local extra = ""
    if (won && crushing) {
        let sch = my.gens.len() > 0 ? (S().fame?[my.gens[0][0]]?.school ?? "") : ""
        extra = D.VOICE?[sch]?.field ?? ""
    }
    let title = VO.pick(d.siege ? D.SIEGE_T : D.BATTLE_T, k)(place)
    add("battle", title, VO.sentences([open, tally, extra]), d.x, d.y, { w = won ? 1 : draw ? 0 : -1, c = crushing ? 1 : 0, l = lost, f = enemy, g = my.gens.len() > 0 ? my.gens[0][0] : "" })
}

U.onBattleEnd("annals", function(b) {
    let d = digest(b)
    if (d == null)
        return
    recent.append(d)
    if (recent.len() > 8)
        recent.remove(0)
    let my = d.sides[d.mine]
    local foeWon = false
    foreach (i, s in d.sides)
        if (i != d.mine && s.result == 2 && s.success >= 3)
            foeWon = true
    foreach (g in my.gens)
        bumpFame(g, my.result, my.result == 2 ? my.success >= 3 : foeWon)
    battleRow(d)
})

// --- deaths --------------------------------------------------------------------------------------------------------
function deathKind(t) {
    let DT = ::Enum?.DeathType ?? {}
    if (t == DT?.diedInBattle) return "battle"
    if (t == DT?.diedNatural) return "natural"
    if (t == DT?.plague) return "plague"
    if (t == DT?.assassinated || t == DT?.poisoned || t == DT?.executed || t == DT?.executedPrisoner) return "murder"
    if (t == DT?.diedInDisaster || t == DT?.starvation || t == DT?.sunk) return "other"
    return null
}

let pendingDeaths = []   // copied inside characterDied (the reference dies with the handler), written a tick later

function titleRegionOf(label) {
    foreach (rid, l in ::persistent?.regionTitles?.holders ?? {})
        if (l == label)
            return rid
    return null
}

function battleNear(x, y) {
    let now = turnNow()
    for (local i = recent.len() - 1; i >= 0; --i) {
        let d = recent[i]
        if (d.turn == now && max(abs(d.x - x), abs(d.y - y)) <= 3)
            return d
    }
    return null
}

::events.on("characterDied", function(ch, ...) {
    if (!U.mapUp())
        return
    try {
        let rec = ch?.record
        let pl = me()
        if (rec == null || pl == null || rec.faction?.name != pl.name || !rec.isMale)
            return
        local gen = true
        try { gen = ch.isGeneral() } catch (_e) {}
        if (!gen)
            return
        let label = require("ss63.labels").ensureLabel(rec)
        if (label == "")
            return
        local isKing = false
        try { isKing = require("ss63.reigns").isKing(label) } catch (_e) {}
        if (isKing)
            return
        let sons = []
        try {
            foreach (k in rec.children())
                if (k != null && k.isMale && k.isAlive && !k.isChild)
                    sons.append([require("ss63.labels").ensureLabel(k), k.displayName ?? ""])
        } catch (_e) {}
        local besieging = ""
        try { besieging = ch.army?.besiegedSettlement?.name ?? "" } catch (_e) {}
        // his company (2026-11-27): kept by company_survival.nut on a natural death, the target of the "company" wish
        local company = null
        try {
            let bg = ch.bodyguard
            let c = (bg != null && bg.valid && (bg.name ?? "") != "")
                ? { type = bg.type.name, men = bg.soldiers, exp = bg.experience ?? 0, armour = bg.armourLevel ?? 0, name = bg.name }
                : require("ss63.company_survival").companyOf(label)   // the engine detaches the bodyguard before this event
            if (c != null)
                company = c.__merge({ x = ch.x ?? -1, y = ch.y ?? -1 })
        } catch (_e) {}
        let career = U.careerOf(rec)
        // the plain name: displayName carries the rank the engine shows, and the row puts the career rank in front itself
        let first = rec.displayFirstName ?? ""
        let last = rec.displayLastName ?? ""
        let plain = last == "" ? first : (first == "" ? last : $"{first} {last}")
        pendingDeaths.append({
            label, name = plain != "" ? plain : (rec.displayName ?? ""), short = rec.displayLastName ?? "", rank = careerName(rec), lvl = career.level,
            school = schoolOf(rec) ?? "", x = ch.x ?? -1, y = ch.y ?? -1, regionId = ch.regionId ?? -1, age = rec.age ?? 0,
            heir = rec.isHeir(), deathType = rec.deathType ?? 0, sons, besieging, titleRegion = titleRegionOf(label),
            turn = turnNow(), family = rec.isFamilyMember, company
        })
    }
    catch (e) {
        say($"characterDied failed: {e}")
    }
})

function isGreat(d) {
    if (d.lvl >= D.GREAT_LEVEL || d.heir || d.titleRegion != null)
        return true
    return (fameOf(d.label)?.w ?? 0) >= D.GREAT_WINS
}

function writeDeath(d) {
    local t = d.deathType
    if (deathKind(t) == null) {
        try { t = ::game.campaign().findCharacterByLabel(d.label)?.deathType ?? t } catch (_e) {}
    }
    local kind = deathKind(t)
    let near = battleNear(d.x, d.y)
    if (kind == null && t == 0 && near != null)
        kind = "battle"
    if (kind == null)
        return   // not a death (retired, disbanded, bribed, married off...)
    d.kind <- kind
    d.battle <- near
    if (kind == "natural")
        try { require("ss63.company_survival").keep(d) } catch (e) { say($"company survival failed: {e}") }
    if (!isGreat(d))
        return
    let place = d.x >= 0 ? placeAt(d.x, d.y) : "home"
    let full = d.rank != "" && d.name.indexof(d.rank) == null ? $"{d.rank} {d.name}" : d.name
    let wins = fameOf(d.label)?.w ?? 0
    let body = VO.sentences([D.DEATH_B[kind](full, place), wins > 0 ? $"He had won {wins} {wins == 1 ? "battle" : "battles"}." : "",
        D.VOICE?[d.school]?.obit ?? ""])
    add("death", D.DEATH_T[kind](d.name), body, d.x, d.y)
    try { require("ss63.last_wishes").onGreatDeath(d) } catch (e) { say($"last wish failed: {e}") }
}

::events.on("campaignTick", function(...) {
    if (pendingDeaths.len() == 0)
        return
    let list = clone pendingDeaths
    pendingDeaths.clear()
    foreach (d in list) {
        try { writeDeath(d) } catch (e) { say($"death row failed: {e}") }
    }
})

// --- wiring ---------------------------------------------------------------------------------------------------------
function isPlayer(f) {
    return f != null && f.name == me()?.name
}

U.onMapReady("annals", function() {
    let st = S()
    if (st.init)
        return
    let pl = me()
    if (pl == null)
        return false
    st.mine = provincesOf(pl)
    let c = ::game.campaign()
    let N = require("ss63.neighbours")
    N.scan()
    foreach (name, _ in N.ever()) {
        let f = U.factionNamed(name)
        try {
            if (f != null && c.checkStance(::Enum.DiplomaticRelation.war, pl, f))
                st.wars[name] <- true
        } catch (_e) {}
    }
    st.init = true
    if (pl.name == "commonwealth")
        add("prologue", D.PROLOGUE_T, D.PROLOGUE)
    say("the Chronicle begins")
})

::events.on("FactionTurnEnd", function(p) {
    if (!U.mapUp() || !S().init || !isPlayer(p?.faction))
        return
    try { diffOwners() } catch (e) { say($"owner diff failed: {e}") }
})

// before letters_world's FactionTurnStart scan replaces lettersWorld.owners (the "taken from" faction comes from it)
::events.on("PreFactionTurnStart", function(p) {
    if (!U.mapUp() || !S().init || !isPlayer(p?.faction))
        return
    try { diffOwners() } catch (e) { say($"owner diff failed: {e}") }
})

::events.on("FactionTurnStart", function(p) {
    if (!U.mapUp() || !S().init || !isPlayer(p?.faction))
        return
    try { diffWars() } catch (e) { say($"war diff failed: {e}") }
})

::events.on("unloadCampaign", function(...) {
    recent.clear()
    pendingDeaths.clear()
})

// --- read API ---------------------------------------------------------------------------------------------------------
return {
    add, fameOf, thousands, placeAt, cityName,
    rows = @() S().rows
    seq = @() S().seq
    version = @() version
    unread = @() max(0, S().seq - S().read)
    markRead = function() { S().read = S().seq; version++ }
    recent = @() recent
    since = function(n) {
        let out = []
        foreach (r in S().rows)
            if (r.n > n)
                out.append(r)
        return out
    }
}
