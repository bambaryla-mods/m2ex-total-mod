// Dynamic event letters: what triggers them (CORE module: event handlers only, touches no game state at the top level).
// The sender and its rules (player only, rate limit, cooldowns) are ss63/letters.nut; the wording is ss63/letters_data.nut.
//
// Most letters come from ONE scan at the start of the local player's turn, which compares the world with what it saw last
// turn. That needs no knowledge of the engine's event payloads and cannot double-fire:
//   A2  an ORIGINAL capital (the first capital a faction was seen with) changed hands - once per faction
//   A3  a faction is down to a single settlement
//   D3  undead / Hell Host / beastmen took a settlement
//   E1  the Commonwealth lost every province it held in a realm region
//   C3  a Commonwealth general rose on the Page -> Hetman career ladder
//   R   a faction moved up or down a realm rank (Duchy -> Kingdom ...), told by who the faction is to the player
//   C2  a school finished establishing in a realm region
//   C4  an ethnic mercenary tier was switched on                E2  a school passed 50% of schooled provinces
// Event hooks: D4 (war / alliance between great powers: FactionWarDeclared, FactionAllianceDeclared) and the direct calls from
// battlefield_dead (B1) and region_titles (C1).
//
// The very first scan on a save only records the state: nothing that already happened is announced.
// State (saved): ::persistent.lettersWorld = { init, caps, owners, counts, peak, rank, schoolTop }

let L = require("ss63.letters")
let T = require("ss63.letters_data")
let VO = require("ss63.letters_voice")   // per-faction wording (2026-11-16): every faction / pair reads differently
let C = require("ss63.court")            // the court voice (2026-11-25): stance, live relation, seeded pools, silence
let R = require("ss63.realm_data")
let U = require("ss63.util")
let { max } = require("math")

const CW = "commonwealth"
const MIN_POWER = 5          // settlements each side needs for a D4 war / alliance letter
const SHADOW_MIN_POP = 0
const TOP_SHARE = 50         // E2: percent of schooled provinces
const SCHOOLS_MIN_TOP = 8    // E2 needs this many schooled provinces
const MERC_ESC = ["ESC_ANGMAR", "ESC_LEVIES", "ESC_DOMINION"]
let SHADOW_FACS = require("ss63.evil_kin").darkSet()   // horde split 2026-12-11: all twelve and Hell

function say(msg) {
    println($"ss63.letters_world: {msg}")
    error($"ss63.letters_world: {msg}\n")
}

let W_DEFAULTS = {
    init = false, caps = {}, owners = {}, counts = {}, peak = {}, ranks = {}, career = {}, boonTier = {}, pen = {},
    schoolTop = {}, regionsDone = {}, mercDone = {}
}

function W() {
    return U.saved("lettersWorld", W_DEFAULTS)
}

// ---- small helpers ----------------------------------------------------------------------------------------------------

function player() {
    return ::game.localFaction()
}

function factionNamed(name) {
    return U.factionNamed(name)
}

// "the Eneidain of Gondor" for a faction (engine name); falls back to the display name, then the raw name.
function phrase(name) {
    if (name == "slave" || name == "")
        return "the rebels"
    return T.FAC?[name]?.people ?? factionNamed(name)?.displayName ?? name
}

function shortOf(name) {
    return T.FAC?[name]?.short ?? factionNamed(name)?.displayName ?? name
}

function groupOf(name) {
    return T.FAC?[name]?.grp ?? ""
}

function turnNow() {
    return ::game.campaign()?.turnNumber ?? 0
}

function provinceOfRegionIndex(i) {
    return ::stratMap.region(i)?.name
}

function realmNameOf(province) {
    return U.realms().byProvince?[province]?.name
}

// "Kiev, Ukraine" (name plus region title) -> "Kiev"
function settlementName(s) {
    let n = s?.displayName ?? s?.name ?? "the city"
    let at = n.indexof(",")
    return at == null ? n : n.slice(0, at)
}

// ---- the owner scan (A2, D3, E1) ---------------------------------------------------------------------------------------

function recordCapitals(st) {
    for (local i = 0; i < ::game.factionCount(); ++i) {
        let f = ::game.faction(i)
        if (f == null || f.name in T.SILENT || f.name in st.caps)
            continue
        let cap = f.capital
        if (cap == null)
            continue
        let prov = provinceOfRegionIndex(cap.regionId)
        if (prov != null)
            st.caps[f.name] <- prov
    }
}

// Greater Demon / warlord name: the first character standing in the settlement now.
function occupierName(s) {
    try {
        let c = s.character(0)
        return c?.record?.fullName ?? ""
    }
    catch (e) {
        return ""
    }
}

function onCaptured(st, prov, was, now) {
    let reg = ::stratMap.findRegion(prov)
    let s = reg?.settlement
    if (s == null)
        return
    let me = L.playerName()
    let city = settlementName(s)
    let opts = { x = s.tileX, y = s.tileY }
    // A2: an original capital fell (not the player's own: the engine already tells him)
    // (not when the Shadow took it: D3 below tells that capture, and two letters for one city read as a duplicate)
    // (no letter at all when Mordor is either side: court.silent)
    if (st.caps?[was] == prov && was != me && now != me && !(now in SHADOW_FACS) && !C.silent(was, now)) {
        let o = { x = opts.x, y = opts.y, once = true, annal = "capital" }
        let key = $"capital:{was}"
        let m = VO.capitalFell(city, was, now, C.seedOf(key, turnNow(), opts.x, opts.y))
        L.send(key, "constantinople_fall", m.title, m.body, o)
    }
    // D3: the Shadow took a city (not from the rebels: nobody mourns a rebel town, user 2026-11-16)
    if ((now in SHADOW_FACS) && was != me && was != "slave" && !C.silent(was, now)) {
        let region = realmNameOf(prov) ?? reg.displayName ?? prov
        let name = occupierName(s)
        let key = $"shadow:{now}"
        let sd = C.seedOf(key, turnNow(), opts.x, opts.y)
        let body = VO.shadowLine(now, city, region, phrase(was), name, sd)   // letters_data SHADOW (hell_anon / its warlord)
        let m = VO.shadowTook(city, was, now, body, sd)
        L.send(key, "horde_destruction", m.title, m.body, { x = opts.x, y = opts.y, cooldown = 2, annal = "shadow" })
    }
}

function scanOwners(st) {
    let cur = {}
    let n = ::stratMap.regionCount()
    for (local i = 0; i < n; ++i) {
        let reg = ::stratMap.region(i)
        if (reg == null || reg.isSea || reg.settlement == null)
            continue
        cur[reg.name] <- reg.faction?.name ?? "slave"
    }
    let me = L.playerName()
    if (st.init) {
        foreach (prov, now in cur) {
            let was = st.owners?[prov]
            if (was != null && was != now) {
                try {
                    onCaptured(st, prov, was, now)
                }
                catch (e) {
                    say($"onCaptured {prov} failed: {e}")
                }
            }
        }
    }
    // E1: Commonwealth lost every province it held in a realm region
    foreach (r in R.regions) {
        local nowN = 0
        foreach (p in r.provinces)
            if (cur?[p] == CW)
                nowN++
        let before = st.peak?[r.id] ?? 0
        if (st.init && me == CW && before >= 2 && nowN == 0) {
            local by = "slave"
            foreach (p in r.provinces)
                if ((cur?[p] ?? CW) != CW) {
                    by = cur[p]
                    break
                }
            let capReg = ::stratMap.findRegion(r.capital)?.settlement
            if (!C.silent(by)) {
                let key = $"regionlost:{r.id}"
                let m = VO.regionLost(r.name, by, C.seedOf(key, turnNow(), capReg?.tileX ?? -1, capReg?.tileY ?? -1))
                L.send(key, "settlement_taken", m.title, m.body,
                    { x = capReg?.tileX ?? -1, y = capReg?.tileY ?? -1, cooldown = 20, annal = "realmLost" })
            }
            st.peak[r.id] <- 0
        }
        else
            st.peak[r.id] <- (nowN == 0) ? 0 : max(before, nowN)
    }
    st.owners = cur
}

// ---- A3: the per-faction scan -------------------------------------------------------------------------------------------

// "near the player" for annals.nut (battles): within SIGHT tiles of one of the player's characters or settlements. Engine
// visibility flags (fowVisible, tileVisibility, rememberedOwner, isKnown) are not line of sight (2026-11-18).
const SIGHT = 15   // tiles (Chebyshev); about a general's line of sight on the doubled map

// the player's eyes: every character and settlement tile, as flat [x0, y0, x1, y1, ...]
function playerEyes(pl) {
    let eyes = []
    for (local i = 0; i < pl.characterCount; ++i) {
        let ch = pl.character(i)
        if (ch != null && (ch.x ?? -1) >= 0)
            eyes.extend([ch.x, ch.y])
    }
    for (local i = 0; i < pl.settlementCount; ++i) {
        let s = pl.settlement(i)
        if (s != null)
            eyes.extend([s.tileX, s.tileY])
    }
    return eyes
}

function nearEyes(eyes, x, y) {
    if (x == null || y == null || x < 0)
        return false
    for (local i = 0; i < eyes.len(); i += 2) {
        let dx = eyes[i] - x
        let dy = eyes[i + 1] - y
        if (dx <= SIGHT && dx >= -SIGHT && dy <= SIGHT && dy >= -SIGHT)
            return true
    }
    return false
}

function scanFactions(st) {
    let pl = player()
    if (pl == null)
        return
    for (local i = 0; i < ::game.factionCount(); ++i) {
        let f = ::game.faction(i)
        if (f == null || f.name == pl.name || f.name in T.SILENT || !(f.name in T.FAC))
            continue
        if (!U.arrived(f))
            continue // dead, or an arriver still waiting (ME plan 3)
        // A3: down to the last city
        let n = f.settlementCount
        let prev = st.counts?[f.name] ?? n
        st.counts[f.name] <- n
        if (st.init && n == 1 && prev > 1 && !C.silent(f.name)) {
            let s = f.capital
            let key = $"lastcity:{f.name}"
            let m = VO.lastCity(f.name, settlementName(s), C.seedOf(key, turnNow(), s?.tileX ?? -1, s?.tileY ?? -1))
            L.send(key, "faction_troubled", m.title, m.body,
                { x = s?.tileX ?? -1, y = s?.tileY ?? -1, cooldown = 40, annal = "world" })
        }
    }
}

// ---- faction rank changes (every faction in the realm ladders, across the map) ---------------------------------------------

// the ruler's personal name (first + last, without the title realm_titles puts in front), "" when there is none
function rulerName(f) {
    local l = null
    try {
        l = f.leader
    }
    catch (e) {
        l = null
    }
    if (l == null)
        return ""
    let first = l.displayFirstName ?? ""
    let last = l.displayLastName ?? ""
    return last == "" ? first : (first == "" ? last : $"{first} {last}")
}

// realm_titles ruler title -> words: "King %S" -> "King", "King %S, Grand Duke of Lithuania" -> "King, Grand Duke of Lithuania"
function rulerTitle(t) {
    if (t == null)
        return ""
    let at = t.indexof("%S")
    if (at == null)
        return t
    local before = t.slice(0, at)
    while (before.len() > 0 && before[before.len() - 1] == ' ')
        before = before.slice(0, before.len() - 1)
    local after = t.slice(at + 2)
    while (after.len() > 0 && (after[0] == ',' || after[0] == ' '))
        after = after.slice(1)
    return after == "" ? before : $"{before}, {after}" // Polish titles have several parts: "Król Polski, Wielki Książę Litewski"
}

// ---- "a sovereign of many": the ruler's crowns for the rank-up letter (2026-11-15) ----------------------------------------

const SOV_MAX = 8 // crowns named in the letter; the rest are counted

// "King %S" + "Denethor" -> "King Denethor"; "Król Polski %S, Wielki Książę Litewski" -> "Król Polski Jan Zamoyski"
function styledRuler(t, name) {
    if (t == null || t == "")
        return name
    local s = t
    let comma = s.indexof(",")
    if (comma != null)
        s = s.slice(0, comma)
    let at = s.indexof("%S")
    return at == null ? $"{s} {name}" : s.slice(0, at) + name + s.slice(at + 2)
}

// "a, b" -> ["a", "b"] (no string split in these modules)
function splitComma(s) {
    let out = []
    local rest = s
    while (true) {
        let at = rest.indexof(", ")
        if (at == null) {
            if (rest != "")
                out.append(rest)
            return out
        }
        out.append(rest.slice(0, at))
        rest = rest.slice(at + 2)
    }
}

function joinAnd(list) {
    if (list.len() == 1)
        return list[0]
    local s = ""
    for (local i = 0; i < list.len() - 1; ++i)
        s += (i == 0 ? "" : ", ") + list[i]
    return $"{s} and {list[list.len() - 1]}"
}

function allIn(set, ids) {
    if (ids == null || ids.len() == 0)
        return false
    foreach (id in ids)
        if (!(id in set))
            return false
    return true
}

// The crowns of the faction's ruler: his own realm title ("King of Gondor"; every part of a Polish title), the whole
// core of any other people he holds ("King of Arnor"), then every realm he holds entire that those crowns do not
// already cover ("Duke of Bohemia", words from realm_words.nut). null when there is only the one crown.
function sovereignTitles(f, fname, e, ruleset) {
    let W = require("ss63.realm_words")
    let owned = U.ownedProvinces(f)
    let covered = {}
    let crowns = []
    let rt = rulerTitle(e.title)
    local more = 0
    if (ruleset == CW) {
        // the title up to its dominion lists ("Pan Francji, Italii" would split into false crowns); the dominions are then
        // named once each, as the title words them, and their provinces count as covered (review 2026-12-03)
        local cut = rt
        foreach (mark in [", Pan ", ", Pogromca "]) {
            let at = cut.indexof(mark)
            if (at != null)
                cut = cut.slice(0, at)
        }
        foreach (p in splitComma(cut))
            crowns.append(p)
        foreach (setName, ids in R.coreSets?[CW] ?? {})
            if (allIn(owned, ids))
                foreach (id in ids)
                    covered[id] <- true
        foreach (id in e?.won ?? []) {
            let d = R.dominions?[id]
            if (d == null)
                continue
            foreach (p in d.provinces)
                covered[p] <- true
            if (crowns.len() >= SOV_MAX) {
                more++
                continue
            }
            crowns.append(d.kind == "purge" ? $"Pogromca {d.people}" : $"Pan {d.gen}")
        }
    }
    else if (rt != "") {
        if (rt.indexof(" of ") != null)
            crowns.append(rt) // "Emperor of Mankind"
        else {
            let at = e.name.indexof(" of ")
            let land = at != null ? e.name.slice(at + 4) : (R.rulesets?[fname]?.stem ?? shortOf(fname))
            crowns.append($"{rt} of {land}")
        }
    }
    foreach (id in R.cores?[fname] ?? [])
        covered[id] <- true
    foreach (other, ids in R.cores) {
        if (other == fname || !allIn(owned, ids) || allIn(covered, ids))
            continue
        let stem = R.rulesets?[other]?.stem ?? other
        if (crowns.len() == 0 || crowns[0].indexof(stem) == null) // "High King of Gondor and Arnor" already says it
            crowns.append($"{W.coreWordFor(ruleset)} of {stem}")
        foreach (id in ids)
            covered[id] <- true
    }
    foreach (r in R.regions) {
        if (!allIn(owned, r.provinces) || allIn(covered, r.provinces))
            continue
        if (crowns.len() >= SOV_MAX) {
            more++
            continue
        }
        crowns.append($"{W.wordFor(r.name, ruleset)} of {r.name}")
    }
    let name = rulerName(f)
    if (crowns.len() < 2 || name == "")
        return null
    local list = ""
    if (more == 0)
        list = joinAnd(crowns)
    else {
        foreach (i, c in crowns)
            list += (i == 0 ? "" : ", ") + c
        list += $", and lord of {more} more lands"
    }
    return { ruler = styledRuler(e.title, name), list = list }
}

// The rank letter: the court's line by stance (self = the player's own faction), the ruler's new style, the people's own
// up / down line and the live relation lead. P is the short name ("Eriador"), not the people phrase: "recognised Eriador
// as the Kingdom of Eriador" (2026-11-15). Pure text: letterSamples() calls it too.
function rankLetter(fname, own, up, nm, co, sov, ruler, rtitle, seed) {
    let short = VO.short(fname)   // = shortOf for every faction in FAC (the scan needs FAC), without a game lookup
    let band = C.band(fname)
    let key = own ? "self" : (band == "self" ? "liked" : band)
    let main = up ? C.draw(T.RANK_UP[key], [seed, "rank"])(short, nm, co, sov) : C.draw(T.RANK_DOWN[key], [seed, "rank"])(short, nm, co)
    let rl = (ruler != "" && rtitle != "") ? C.draw(up ? T.RANK_RULER_UP : T.RANK_RULER_DOWN, [seed, "ruler"])(ruler, rtitle, short) : ""
    let titles = up ? T.RANK_UP_TITLE.map(@(f) f(nm, short)) : T.RANK_DOWN_TITLE.map(@(f) f(short))
    return {
        title = VO.fitTitle(titles, seed)
        body = VO.fit([[main, 9], [rl, 6], [VO.rankLine(fname, up, seed), 4], [VO.relLine(fname, seed), 5]])
    }
}

function scanRanks(st) {
    let me = player()
    if (me == null)
        return
    foreach (fname, e in ::persistent?.realms ?? {}) {
        let prev = st.ranks?[fname]
        st.ranks[fname] <- { rank = e.rank, name = e.name }
        if (prev == null || !st.init || prev.rank == e.rank)
            continue
        let f = factionNamed(fname)
        if (f == null || !(fname in T.FAC) || C.silent(fname))
            continue
        let up = e.rank > prev.rank
        let own = fname == me.name
        let ruleset = R.rulesets?[fname]?.ruleset ?? "europa"
        let co = T.COUNCIL?[ruleset] ?? "the Council of Lords"
        let cap = f.capital
        local sov = null
        if (up) {
            try {
                sov = sovereignTitles(f, fname, e, ruleset)
            }
            catch (err) {
                say($"sovereign titles failed for {fname}: {err}")
            }
        }
        let key = $"rank:{fname}:{e.rank}"
        let m = rankLetter(fname, own, up, e.name, co, sov, rulerName(f), rulerTitle(e.title), C.seedOf(key, turnNow()))
        L.send(key, up ? "hungarian_king_coronation" : "faction_troubled", m.title, m.body,
            { x = cap?.tileX ?? -1, y = cap?.tileY ?? -1, cooldown = 10, annal = own ? "rank" : "world" })
    }
}

// ---- school rules --------------------------------------------------------------------------------------------------------

function schoolRule(kind, label, n, text, school) {
    let key = $"rule:{school}:{kind}"
    let m = VO.boon(kind, label, n, text, C.seedOf(key, turnNow()))   // letters_data BOON_T / BOON_B
    L.send(key, "science_de_docta_ignorantia", m.title, m.body, { cooldown = 10 })
}

function scanSchoolRules(st) {
    let entries = require("ss63.school_boons").status()
    let tier = {}
    let pen = {}
    let info = {}
    foreach (e in entries) {
        if (e.bad)
            pen[e.school] <- true
        else
            tier[e.school] <- e.tier
        info[$"{e.school}:{e.bad}"] <- e
    }
    if (st.init) {
        foreach (school in ["polonus", "britonus", "romanus", "burgher", "native"]) {
            let was = st.boonTier?[school] ?? 0
            let now = tier?[school] ?? 0
            let e = info?[$"{school}:false"]
            let wasPen = (school in st.pen)
            let nowPen = (school in pen)
            if (nowPen && !wasPen)
                schoolRule("pen", info[$"{school}:true"].label, info[$"{school}:true"].size, info[$"{school}:true"].text, school)
            else if (wasPen && !nowPen)
                schoolRule("penEnd", school.slice(0, 1).toupper() + school.slice(1), 0, "", school)   // same key, picture and cooldown
            if (now > was && e != null)
                schoolRule(now == 2 ? "up2" : "up1", e.label, e.size, e.text, school)
            else if (now < was && !nowPen) {
                let label = school.slice(0, 1).toupper() + school.slice(1)
                if (now == 0)
                    schoolRule("gone", label, 0, "", school)
                else if (e != null)
                    schoolRule("down", e.label, e.size, e.text, school)
            }
        }
    }
    st.boonTier = tier
    st.pen = pen
}

// ---- C2, C3, C4, E2, E3: Commonwealth-only checks ------------------------------------------------------------------------

function whoOf(esc) {
    let seen = {}
    let out = []
    foreach (r in require("ss63.merc_pool_data").ethnic) {
        if (r.esc != esc)
            continue
        let i1 = r.pool.indexof("_")
        let rest = i1 == null ? "" : r.pool.slice(i1 + 1)
        let i2 = rest.indexof("_")
        let fam = i2 == null ? rest : rest.slice(0, i2)
        if (fam == "" || fam in seen)
            continue
        seen[fam] <- true
        out.append(fam)
    }
    return out
}

function listOf(a) {
    if (a.len() == 0)
        return "Allied"
    if (a.len() == 1)
        return a[0]
    local s = ""
    for (local i = 0; i < a.len(); ++i)
        s += (i == 0 ? "" : (i == a.len() - 1 ? " and " : ", ")) + a[i]
    return s
}

function scanCommonwealth(st) {
    let c = ::game.campaign()
    // C4: mercenary tiers switched on by the escalation events
    foreach (esc in MERC_ESC) {
        if (esc in st.mercDone)
            continue
        if ((c.getEventCounter(esc) ?? 0) < 1)
            continue
        st.mercDone[esc] <- true
        if (!st.init)
            continue
        let fams = whoOf(esc)
        let who = listOf(fams) + " hosts"
        let key = $"merc:{esc}"
        let m = VO.merc(who, C.seedOf(key, turnNow()))
        L.send(key, "landsknechts", m.title, m.body, { once = true })
    }
    // school rules: a cluster boon gained / improved / lost, a school under-represented / recovered
    scanSchoolRules(st)
    // C3: generals climbing the Page -> Hetman career ladder (the strongest promotion of the turn first)
    let me = player()
    let promos = []
    for (local i = 0; i < me.characterCount; ++i) {
        let ch = me.character(i)
        let rec = ch?.record
        if (ch == null || rec == null || !ch.isGeneral() || !rec.isAlive || rec.isLeader())
            continue // the faction leader is a king, not a page: he is outside the career ladder
        let label = require("ss63.labels").ensureLabel(rec)
        if (label == "")
            continue
        let career = U.careerOf(rec)
        let lvl = career.level
        let trait = career.trait ?? U.CAREER_TRAITS[0]
        let old = st.career?[label]
        st.career[label] <- lvl
        if (st.init && old != null && lvl > old && lvl < T.CAREER_TEXT.len())
            promos.append({ label = label, lvl = lvl, trait = trait, rec = rec, ch = ch })
    }
    promos.sort(@(a, b) b.lvl <=> a.lvl)
    foreach (pr in promos) {
        let name = pr.rec.displayName ?? "A general"
        let last = pr.rec.displayLastName ?? ""
        let rank = T.CAREER_RANKS[pr.trait][pr.lvl]
        let key = $"career:{pr.label}:{pr.lvl}"
        let m = VO.career(pr.lvl, name, last != "" ? last : name, rank, C.seedOf(key, turnNow(), pr.ch.x, pr.ch.y))
        L.send(key, "militarypromotion", m.title, m.body, { x = pr.ch.x, y = pr.ch.y, once = true, quiet = true })     // no popup (user 2026-12-24)
    }
    // C2 and E2 / E3 need the schools module
    let S = require("ss63.schools")
    foreach (regionId, a in ::persistent?.schools?.assigned ?? {}) {
        if (regionId in st.regionsDone)
            continue
        if (!S.regionEstablished(regionId))
            continue
        st.regionsDone[regionId] <- true
        if (!st.init)
            continue
        let r = S.regionById?[regionId]
        let capSett = ::stratMap.findRegion(r.capital)?.settlement
        let label = S.SCHOOLS[a.s].label
        let key = $"school:{regionId}"
        let m = VO.schoolOpens(label, r.name, settlementName(capSett), C.seedOf(key, turnNow(), capSett?.tileX ?? -1, capSett?.tileY ?? -1))
        L.send(key, "first_printing_press", m.title, m.body, { x = capSett?.tileX ?? -1, y = capSett?.tileY ?? -1, once = true, annal = "school" })
    }
    let stats = S.stats()
    local sum = 0
    foreach (id, n in stats.done)
        sum += n
    foreach (id in ["polonus", "britonus", "romanus", "burgher"]) {
        let n = stats.done[id]
        let pct = sum > 0 ? (n * 100 / sum) : 0
        let label = S.SCHOOLS[id].label
        // dominance, re-armed when it drops under 45%
        if (sum >= SCHOOLS_MIN_TOP && pct > TOP_SHARE) {
            if (!(id in st.schoolTop)) {
                st.schoolTop[id] <- true
                if (st.init) {
                    let key = $"schooltop:{id}"
                    let m = VO.schoolTop(label, pct, C.seedOf(key, turnNow()))
                    L.send(key, "science_de_docta_ignorantia", m.title, m.body, { cooldown = 40 })
                }
            }
        }
        else if (pct < TOP_SHARE - 5 && (id in st.schoolTop))
            st.schoolTop.$rawdelete(id)
    }
}

// ---- the turn scan ---------------------------------------------------------------------------------------------------------

function scan() {
    let st = W()
    recordCapitals(st)
    scanOwners(st)
    scanFactions(st)
    scanRanks(st)
    if (L.playerName() == CW)
        scanCommonwealth(st)
    if (!st.init) {
        st.init = true
        say("baseline recorded; letters start with the next change")
    }
}

function safeScan(what) {
    if (!U.mapUp())
        return
    try {
        scan()
    }
    catch (e) {
        say($"{what} scan failed: {e}")
    }
}

// ---- D4: war / alliance between two great powers -------------------------------------------------------------------------

function sideOf(p, names) {
    foreach (n in names) {
        let f = p?[n]
        if (f != null && f.name != null)
            return f
    }
    return null
}

function onDiplomacy(kind, p) {
    if (!U.mapUp() || !W().init)
        return
    try {
        let a = sideOf(p, ["faction", "declaringFaction", "firstFaction"])
        let b = sideOf(p, ["targetFaction", "otherFaction", "secondFaction", "target"])
        if (a == null || b == null) {
            say($"{kind}: payload had no two factions")
            return
        }
        let me = L.playerName()
        if (a.name == me || b.name == me || a.name in T.SILENT || b.name in T.SILENT || C.silent(a.name, b.name))
            return
        if (a.settlementCount < MIN_POWER || b.settlementCount < MIN_POWER)
            return
        if (!(a.name in T.FAC) || !(b.name in T.FAC))
            return
        let ga = groupOf(a.name)
        let gb = groupOf(b.name)
        let kin = (ga == gb) && (ga in T.KIN)
        let pa = phrase(a.name)
        let pb = phrase(b.name)
        let pair = a.id < b.id ? $"{a.name}:{b.name}" : $"{b.name}:{a.name}"
        // the opener: kin or plain (letters_data WAR / ALLY); our live relation to each side and the court's view of the
        // pair are added by the composer (court.relLead, court.reaction / ALLY_PAIR)
        if (kind == "war") {
            let key = $"war:{pair}"
            let sd = C.seedOf(key, turnNow())
            let open = C.draw(kin ? T.WAR.kin : T.WAR.plain, [sd, "open"])(pa, pb)
            let m = VO.war(a.name, b.name, open, sd)
            L.send(key, "diplomacy_war_declared", m.title, m.body, { cooldown = 15, annal = "world" })
        }
        else {
            let key = $"ally:{pair}"
            let sd = C.seedOf(key, turnNow())
            let open = C.draw(kin ? T.ALLY.kin : T.ALLY.plain, [sd, "open"])(pa, pb)
            let m = VO.alliance(a.name, b.name, open, sd)
            L.send(key, "polish_alliance", m.title, m.body, { cooldown = 15, annal = "world" })
        }
    }
    catch (e) {
        say($"{kind} letter failed: {e}")
    }
}

// ---- direct calls from other modules -----------------------------------------------------------------------------------

// how a letter names a faction's faith ("the Elves"); the rebels are "the rebels"
function faithOf(name) {
    if (name == null)
        return "the living"
    if (name == "slave")
        return "the rebels"
    let id = factionNamed(name)?.religionId ?? -1
    let rel = id >= 0 ? ::game.religionName(id) : ""
    return T.FAITH?[rel] ?? "the living"
}

// B1: battlefield_dead noticed a famous battle (the crossed swords).
// o: battlefield_dead.outcome() = { kind, rises, win, lose, dark } (2026-11-25)
function battlefield(x, y, site, o) {
    if (!U.mapUp())
        return
    try {
        if (C.silent(o?.win, o?.lose))
            return   // Mordor fought there: no letter
        local place = "the field"
        let tile = ::stratMap.tile(x, y)
        let prov = tile != null ? provinceOfRegionIndex(tile.regionId) : null
        if (prov != null)
            place = realmNameOf(prov) ?? ::stratMap.region(tile.regionId)?.displayName ?? prov
        let win = o.win != null ? phrase(o.win) : (site?.victorFaction ?? "the victors")
        let lose = o.lose != null ? phrase(o.lose) : (site?.loserFaction ?? "their foes")
        // the faith of the side that is not dark (the loser when a dark power won)
        let faith = faithOf(o.kind == "dark_won" ? o.lose : o.win)
        let key = $"field:{x},{y}"
        let m = VO.field(win, lose, place, o.__merge({ faith, salt = $"{x},{y},{site?.year},{site?.size}" }), C.seedOf(key, turnNow(), x, y))
        L.send(key, "battle_of_crecy", m.title, m.body, { x = x, y = y, annal = "world" })
    }
    catch (e) {
        say($"battlefield letter failed: {e}")
    }
}

// C1: region_titles gave a general a region title (called only for the player's faction).
function regionTitle(name, word, region) {
    if (!U.mapUp())
        return
    try {
        let key = $"title:{region}"
        let m = VO.regionTitleLetter(name, word, region, C.seedOf(key, turnNow()))
        L.send(key, "welcome_regional_titles", m.title, m.body, { cooldown = 10, annal = "title" })
    }
    catch (e) {
        say($"title letter failed: {e}")
    }
}

// ---- wiring ---------------------------------------------------------------------------------------------------------------

// a save with no baseline yet records it as soon as its map is up
U.onMapReady("letters_world", function() {
    if (!W().init)
        safeScan("map load")
})

::events.on("FactionTurnStart", function(e) {
    let f = e?.faction
    if (f != null && f.isPlayerControlled == 1)
        safeScan("turn")
})

::events.on("FactionWarDeclared", @(p, ...) onDiplomacy("war", p))
::events.on("FactionAllianceDeclared", @(p, ...) onDiplomacy("alliance", p))

// revival.nut: a revolt ended and realm_titles re-seated the faction; take its rank as the new baseline so the rank scan
// does not announce a promotion or demotion against the rank it held before it died
function rebaseRank(fname) {
    let e = ::persistent?.realms?[fname]
    if (e != null)
        W().ranks[fname] <- { rank = e.rank, name = e.name }
}

// ---- samples for the letter harness (script/dev/letter_matrix.nut): the letters this file builds itself -------------------
// rank up / down for every band (and our own), with and without "a sovereign of many" and a ruler line; the school rules.
function letterSamples() {
    let out = []
    let FACS = ["commonwealth", "gondor", "thorns", "dominion", "europa", "noldor", "silvan", "adunaim", "yrch", "undead", "hell",
        "forest", "dunland", "slave", "nosuchfaction"]
    let NAMES = ["Kingdom of Gondor", "Grand Duchy of Altishar-Luin", "Most Serene Commonwealth of the Two Nations", "Duchy of Thorns"]
    let COUNCILS = ["the Council of the Eneidain Houses", "the Black Conclave", "the High Council of the Eldar", "the European Council of Lords"]
    let SOV = { ruler = "King Denethor", list = "King of Gondor, King of Arnor and Duke of Bohemia" }
    let RTITLES = ["King", "King, Grand Duke of Lithuania", "High King", ""]
    foreach (i, fname in FACS) {
        for (local k = 0; k < 4; ++k) {
            let up = k != 1 && k != 3
            let own = fname == "commonwealth" && k < 2
            let m = rankLetter(fname, own, up, NAMES[(i + k) % NAMES.len()], COUNCILS[(i + k) % COUNCILS.len()], k == 2 ? SOV : null,
                k == 3 ? "" : "Denethor", RTITLES[k], C.seedOf("sample", "rank", i, k))
            out.append({ family = up ? "rank/up" : "rank/down", title = m.title, body = m.body })
        }
    }
    let labels = ["Polonus", "Britonus", "Romanus", "Burgher", "Native"]
    foreach (kind in ["up1", "up2", "down", "gone", "pen", "penEnd"]) {
        foreach (i, label in labels) {
            for (local k = 0; k < 3; ++k) {
                let n = (kind == "gone" || kind == "penEnd") ? 0 : (kind == "pen" ? 10 + k * 5 : 3 + k)
                let text = (kind == "gone" || kind == "penEnd") ? "" : (kind == "pen" ? "basic units: -1 pool, refresh 1 turn slower"
                    : "cavalry 15% cheaper, refresh 1 turn faster")
                let m = VO.boon(kind, label, n, text, C.seedOf("sample", $"rule:{label}:{kind}", k))
                out.append({ family = $"rule/{kind}", title = m.title, body = m.body })
            }
        }
    }
    return out
}

return { scan, battlefield, faithOf, regionTitle, onDiplomacy, schoolRule, rebaseRank, playerEyes, nearEyes, letterSamples,
    sovereignTitles }
