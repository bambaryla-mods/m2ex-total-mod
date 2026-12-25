// The Sejm (CORE module, 2026-11-19; FEATURES_realm.md section 2).
//
// The player raises a motion (a boon from sejm_data.boons) at most every EVERY turns. Over VOTE_TURNS turns the realm
// regions vote, half at each Commonwealth turn start: a region votes yes with chance = the mean public order of the
// Commonwealth's towns in it / 200 (order tops out at 200%), rolled from a seed so a reload gives the same result.
// Passed when yes > no. The school with the most yes votes then names its terms: size 1..min(3, its yes votes) of
// the boon, and a PRICE drawn at random (seeded) from sejm_data.prices (2026-11-22): pledged regions (the next n regions
// the Commonwealth conquers take that school, for free and without the school prompt), or a tax/trade/order/pools/masons
// price on that school's provinces for a time that grows with n, charged through ss63/prices.nut (owner "sejm"). The player accepts one size or rejects at no cost. With no school among the yes votes,
// size 1 is granted with no pledge. Unanswered terms lapse after TERMS_TURNS (as a rejection).
// Pledges are kept here (schools.queueHead -> schools.choose(region, school, true)) and by school_choice.nut, which
// asks keepPledge() before it opens its prompt.
//
// Builders' grant finishes queued buildings at once and Full ranks fills the recruitment pools (2026-11-20; they were
// a timed build bonus and a War chest). The timed boon (Peace in the towns; the build line stays for old saves) is capability lines added LIVE to every level of the two core
// building chains, gated on an event counter. buildings.addCapability edits are not saved, so they are added again on
// every load (once per process); the counters are saved by the engine.
//
// State (saved): ::persistent.sejm = { nextRaise, motion, pledges = [{school, left, boon, turn}], timed = {build, order},
//   history = [{turn, boon, result, school, size}] }
//   motion = { boon, raised, halves = [[regionId...], [...]], votes = {regionId -> {yes, p, school}}, state, decider,
//              maxSize, termsUntil }   state: "voting" | "terms"

let U = require("ss63.util")
let D = require("ss63.sejm_data")
let CO = require("ss63.court")
let { min } = require("math")

const CW = "commonwealth"
const EVERY = 3
const VOTE_TURNS = 2
const MAX_SIZE = 3
const TERMS_TURNS = 2
const HISTORY_KEEP = 20
const VETERAN_CHEVRONS = 3 // per unit in each of the `size` largest field armies (user 2026-11-20: 1 was not worth it)
const TIMED_TURNS = 5      // per size
const BUILD_BONUS = 40     // % faster construction (stone and wooden buildings; SS gives "protector" 40 on defences)
const ORDER_BONUS = 2      // happiness_bonus points (5% public order each)
const COUNTER_BUILD = "ss63_sejm_build"
const COUNTER_ORDER = "ss63_sejm_order"

function say(msg) {
    error($"ss63.sejm: {msg}\n")
}

function P() {
    return U.saved("sejm", { nextRaise = 0, motion = null, pledges = [], timed = { build = -1, order = -1 }, history = [] })
}

function C() {
    return ::game.campaign()
}

function turnNow() {
    return C()?.turnNumber ?? 0
}

function cw() {
    return U.factionNamed(CW)
}

function boonOf(id) {
    let want = id == "warchest" ? "pools" : id   // the War chest became Full ranks (2026-11-20); an older motion still resolves
    foreach (b in D.boons)
        if (b.id == want)
            return b
    return null
}

function priceOf(id) {
    foreach (p in D.prices)
        if (p.id == id)
            return p
    return null
}

// the lords' price for a passed motion: seeded, so a reload draws the same one
function drawPrice(m) {
    return D.prices[U.hash($"{m.raised}:{m.boon}:price") % D.prices.len()].id
}

function priceText(priceId, school, size) {
    let sn = D.schoolNames?[school] ?? school
    let p = priceOf(priceId) ?? priceOf("pledge")
    if (p.kind == null)
        return size == 1 ? $"the next region conquered goes to the {sn}" : $"the next {size} regions conquered go to the {sn}"
    return $"{p.title}: " + require("ss63.prices").text(p.kind, sn, p.years(size))
}

function regionName(id) {
    return U.realms().byId?[id]?.name ?? id
}

function letter(key, title, body) {
    try {
        require("ss63.letters").send(key, "great_council", title, body, { urgent = true })
    }
    catch (e) {
        say($"letter failed: {e}")
    }
}

// --- the live capability lines (timed boons) -------------------------------------------------------------------------
local linesAdded = false   // once per process: the edits outlive a campaign, and each call appends another line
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
        let levels = ::buildings.levelCount(core)
        for (local i = 0; i < levels; ++i) {
            let lv = ::buildings.level(core, i)
            if (lv == null)
                continue
            foreach (spec in [[caps.constructionTimeBonusStone, BUILD_BONUS, COUNTER_BUILD], [caps.constructionTimeBonusWooden, BUILD_BONUS, COUNTER_BUILD],
                              [caps.happinessBonus, ORDER_BONUS, COUNTER_ORDER]]) {
                let line = ::buildings.addCapability(lv, 0, spec[0], spec[1], true, "factions { commonwealth, } and event_counter " + spec[2] + " 1")
                if (line != null)
                    n++
            }
        }
    }
    say($"timed-boon lines added: {n}")
}

function setCounter(name, on) {
    try {
        C().setEventCounter(name, on ? 1 : 0)
    }
    catch (e) {
        say($"counter {name} failed: {e}")
    }
}

function expireTimed() {
    let t = P().timed
    let now = turnNow()
    if (t.build >= 0 && now >= t.build) {
        t.build = -1
        setCounter(COUNTER_BUILD, false)
        say("builders' grant ended")
    }
    if (t.order >= 0 && now >= t.order) {
        t.order = -1
        setCounter(COUNTER_ORDER, false)
        say("peace in the towns ended")
    }
}

// --- the boons ---------------------------------------------------------------------------------------------------
// the school's town nearest the capital, else any town nearest it; besieged towns are passed over (null: nothing is left)
function levyTile(f, school) {
    let S = require("ss63.schools")
    let cap = f.capital
    local best = null
    local bestD = 1 << 30
    local other = null
    local otherD = 1 << 30
    for (local i = 0; i < f.settlementCount; ++i) {
        let s = f.settlement(i)
        if (s == null || (s.siegeCount ?? 0) > 0 || require("ss63.outposts").isOpen(s))
            continue
        let prov = ::stratMap.region(s.regionId)?.name
        let dx = s.tileX - (cap?.tileX ?? s.tileX)
        let dy = s.tileY - (cap?.tileY ?? s.tileY)
        let d = dx * dx + dy * dy
        if (d < otherD) {
            otherD = d
            other = s
        }
        if (school != null && S.schoolOf(prov) != school)
            continue
        if (d < bestD) {
            bestD = d
            best = s
        }
    }
    return best ?? other
}

// Builders' grant (2026-11-20, rebuilt 2026-12-21): the first n items of every Commonwealth town's construction queue are
// finished now, one at a time. Engine facts, probed 2026-12-21:
//   - process_cq <settlement> without an amount finishes ONE item, whatever its help text says
//   - an item with no turns left (percentBuilt set to 100) is never finished, by process_cq or by the end of the turn;
//     one turn left (field 8 = 1) finishes. Never write 100%.
//   - a frozen item is refused (the grant's own price can be Idle masons, charged just before this runs): thawed first
// Returns how many of the first n were finished in town s.
function finishItems(s, n) {
    let want = min(n, s.constructionQueueCount ?? 0)
    for (local got = 0; got < want; ++got) {
        let before = s.constructionQueueCount
        let it = s.queuedConstruction(0)
        let frozen = it?.frozen == true
        if (frozen)
            s.setQueuedConstruction(0, 10, 0)
        if ((it?.turnsRemaining ?? 1) < 1)
            s.setQueuedConstruction(0, 8, 1)
        let reply = ::game.runConsoleCommand("process_cq", $"{s.name} 1")
        if ((s.constructionQueueCount ?? 0) >= before) {
            if (frozen)
                s.setQueuedConstruction(0, 10, 1)
            say($"builders: {s.name} - {got} of {want} finished, {it?.levelName} (level {it?.level}) refused: '{reply}'")
            return got
        }
    }
    return want
}

function finishQueues(f, n) {
    local towns = 0, done = 0, owed = 0
    for (local i = 0; i < f.settlementCount; ++i) {
        let s = f.settlement(i)
        let q = s?.constructionQueueCount ?? 0
        if (q == 0)
            continue
        towns++
        owed += min(n, q)
        try { done += finishItems(s, n) } catch (e) { say($"builders: {s.name} failed: {e}") }
    }
    say($"builders' grant x{n}: {done} of {owed} buildings finished in {towns} towns with a queue")
    return done
}

// Before 2026-12-21 the grant set items the engine had refused to 100%, which jammed them for good. Only that leaves an
// item with no turns left, so on load every such item at the head of a queue is finished, and one further back gets its
// last turn back.
function healJammed(f) {
    local done = 0, eased = 0
    for (local i = 0; i < (f?.settlementCount ?? 0); ++i) {
        let s = f.settlement(i)
        let q = s?.constructionQueueCount ?? 0
        local head = 0
        while (head < q && (s.queuedConstruction(head)?.turnsRemaining ?? 1) < 1)
            head++
        for (local k = head; k < q; ++k)
            if ((s.queuedConstruction(k)?.turnsRemaining ?? 1) < 1 && s.setQueuedConstruction(k, 8, 1))
                eased++
        if (head > 0)
            done += finishItems(s, head)
    }
    if (done + eased > 0)
        say($"jammed buildings: {done} finished, {eased} given their last turn back")
}

// Full ranks (2026-11-20, user: "process_rq instead"): every Commonwealth town's recruitment queue is trained at once
// by the engine's process_rq; the size gives that many rounds (now, then at the next Commonwealth turn starts).
function trainQueues(f) {
    local towns = 0, units = 0
    for (local i = 0; i < f.settlementCount; ++i) {
        let s = f.settlement(i)
        let q = s?.recruitmentQueueCount ?? 0
        if (s == null || q == 0)
            continue
        try { ::game.runConsoleCommand("process_rq", s.name) } catch (e) { say($"process_rq {s.name} threw: {e}"); continue }
        let left = s.recruitmentQueueCount ?? 0
        if (left < q) {
            towns++
            units += q - left
        }
    }
    say($"full ranks: {units} units trained in {towns} towns")
    return units
}

function veterans(f, n) {
    let armies = []
    for (local a = 0; a < f.armyCount; ++a) {
        let army = f.army(a)
        if (army == null || army.isNavy || army.inSettlement() != null || army.leader == null)
            continue
        armies.append(army)
    }
    armies.sort(@(a, b) b.unitCount <=> a.unitCount)
    local units = 0
    for (local i = 0; i < n && i < armies.len(); ++i) {
        let army = armies[i]
        for (local k = 0; k < army.unitCount; ++k) {
            let u = army.unit(k)
            if (u != null && (u.experience ?? 0) < 9 && !require("ss63.legion_rules").isLegionType(u.type?.name)) {   // the legion keeps its own chevrons
                u.experience = min(9, (u.experience ?? 0) + VETERAN_CHEVRONS)
                units++
            }
        }
    }
    return units
}

// --- Officers' Commissions ----------------------------------------------------------------------------------------------
let OFFICER_SCHOOLS = ["polonus", "britonus", "romanus", "burgher"]   // native removed 2026-11-26

// 2 from the winner; size 2 adds the 2 best other schools by yes votes, size 3 four more spots (all the others). Ties:
// more established provinces. A school with no established province here gives its spot back to the winner, and so
// does a spot with no school left for it (only 3 others since native left, 2026-11-26; fixed 2026-12-06).
function officerSchools(winner, by, size) {
    let done = require("ss63.schools").stats().done
    let others = OFFICER_SCHOOLS.filter(@(s) s != winner)
    others.sort(function(a, b) {
        let v = (by?[b] ?? 0) <=> (by?[a] ?? 0)
        if (v != 0)
            return v
        let d = (done?[b] ?? 0) <=> (done?[a] ?? 0)
        return d != 0 ? d : OFFICER_SCHOOLS.indexof(a) <=> OFFICER_SCHOOLS.indexof(b)
    })
    let extra = size >= 3 ? 4 : size == 2 ? 2 : 0
    let out = [winner, winner]
    for (local i = 0; i < extra; ++i)
        out.append(i < others.len() && (done?[others[i]] ?? 0) > 0 ? others[i] : winner)
    return out
}

function largestSchool() {
    let done = require("ss63.schools").stats().done
    local best = "polonus"
    foreach (s in OFFICER_SCHOOLS)
        if ((done?[s] ?? 0) > (done?[best] ?? 0))
            best = s
    return best
}

// one general per entry, alone with the engine's general unit, next to places[i] (a manor, officers.nut) or, without one,
// next to the school's town nearest the capital; he is sworn to a random line of that school (allegiance.swear) and named.
// Returns [{ name, school, ch, at = the manor he is to enter or null }] of those raised.
function raiseOfficers(f, schools, places = null) {
    let Sp = require("ss63.spawn")
    let now = turnNow()
    let made = []
    foreach (i, s in schools) {
        let manor = places?[i]
        let town = manor ?? levyTile(f, s) ?? f.capital
        if (town == null)
            continue
        let spec = { type = ::Enum.CharacterType.namedCharacter, family = false, age = 25 + U.hash($"{now}:{i}:age") % 11, radius = 4 }
        if (manor != null)
            spec.tileOk <- @(x, y) ::stratMap.tile(x, y)?.regionId == manor.regionId
        let army = Sp.spawnNear(f, town.tileX, town.tileY, "Volunteer Infantry BG", spec)
        if (army == null) {
            say($"officer {i + 1} ({s}): no tile near {town.name}")
            continue
        }
        let rec = army.leader.record
        let pool = D.officerTraits?[s] ?? []
        if (pool.len() > 0) {
            let k = U.hash($"{now}:{s}:{i}") % pool.len()
            foreach (t in [pool[k], pool[(k + 1) % pool.len()]])
                if (!rec.addTrait(t, 2))
                    say($"officer trait {t} refused")
        }
        // 2026-11-29: no province schooling any more - he arrives sworn to a random line of the school he was raised for
        try {
            let A = require("ss63.allegiance")
            let err = A.swear(rec, A.randomLineFor(s, $"{now}:{i}:line"))
            if (err != null)
                say($"officer {i + 1} ({s}): swear refused: {err}")
        }
        catch (e) { say($"officer {i + 1} ({s}): swear failed: {e}") }
        if (manor != null)
            require("ss63.posting").keep(require("ss63.labels").ensureLabel(rec))    // else he is sent on to a town without a governor
        made.append({ rec, school = s, ch = army.leader, at = manor })
    }
    try { require("ss63.cw_generals").scan() } catch (e) { say($"cw_generals scan failed: {e}") }
    say($"officers raised: {made.len()} of {schools.len()}")
    return made.map(@(o) { name = o.rec.displayName ?? "", school = o.school, ch = o.ch, at = o.at })
}

// the letter about the officers raised
function reportOfficers(made, priceLine) {
    let lines = ", ".join(made.map(@(o) $"{o.name} ({D.schoolNames?[o.school] ?? o.school}{o.at == null ? "" : $", to {o.at.displayName}"})"))
    let key = $"sejm:officers:{turnNow()}"
    let txt = D.officersLetter(lines, priceLine, CO.seedOf(key, turnNow()))
    letter(key, txt.title, txt.body)
}

function grant(boonId, size, school, by = null, priceLine = null) {
    let f = cw()
    if (f == null)
        return
    let t = P().timed
    let now = turnNow()
    if (boonId == "levy") {
        let err = require("ss63.legions").onSejmMuster(size, school)   // the Sejm Muster (2026-12-18): the player picks the companies
        if (err != null)
            say($"no muster: {err}")
    }
    else if (boonId == "pools" || boonId == "warchest") {
        U.whenSafe("sejm", function() { trainQueues(f) })
        P().poolRefills <- (P()?.poolRefills ?? 0) + size - 1   // the rest at the next Commonwealth turn starts
    }
    else if (boonId == "build")
        U.whenSafe("sejm", function() { finishQueues(f, size) })
    else if (boonId == "order") {
        addLines()
        t.order = (t.order > now ? t.order : now) + TIMED_TURNS * size
        setCounter(COUNTER_ORDER, true)
    }
    else if (boonId == "generals")
        require("ss63.officers").begin(officerSchools(school ?? largestSchool(), by ?? {}, size), priceLine)     // the player picks their manors
    else if (boonId == "veterans")
        U.whenSafe("sejm", function() { say($"veterans' muster: {veterans(f, size)} units +{VETERAN_CHEVRONS} chevrons") })
    say($"granted {boonId} x{size} ({school ?? "crown"})")
}

// --- the vote ------------------------------------------------------------------------------------------------------
// realm regions where the Commonwealth holds at least one settlement
function voters() {
    let out = []
    foreach (r in require("ss63.realm_data").regions) {
        foreach (p in r.provinces) {
            if (::stratMap.findRegion(p)?.faction?.name == CW) {
                out.append(r.id)
                break
            }
        }
    }
    return out
}

function moodOf(regionId) {
    let r = U.realms().byId?[regionId]
    if (r == null)
        return null
    local sum = 0.0
    local n = 0
    foreach (p in r.provinces) {
        let reg = ::stratMap.findRegion(p)
        let s = reg?.settlement
        if (s == null || reg.faction?.name != CW)
            continue
        let st = s.stats()
        sum += (st?.publicOrder ?? 100).tofloat()
        n++
    }
    return n == 0 ? null : sum / n
}

function chance(regionId) {
    let m = moodOf(regionId)
    if (m == null)
        return null
    let p = m / 200.0
    return p < 0.0 ? 0.0 : p > 1.0 ? 1.0 : p
}

function schoolOfRegion(regionId) {
    return require("ss63.schools").regionSchool(regionId) ?? "crown"
}

function tally(m) {
    local yes = 0
    local no = 0
    let by = {}
    foreach (_rid, v in m.votes) {
        if (v.yes) {
            yes++
            by[v.school] <- (by?[v.school] ?? 0) + 1
        }
        else
            no++
    }
    return { yes, no, by }
}

function close(m, result, size = 0) {
    let st = P()
    st.history.append({ turn = turnNow(), boon = m.boon, result, school = m?.decider ?? "", size })
    if (st.history.len() > HISTORY_KEEP)
        st.history.remove(0)
    st.motion = null
    say($"motion {m.boon} closed: {result} (size {size})")
}

// the deciding school: most yes votes ("crown" excluded); ties go to the school with more provinces
function decider(by) {
    let done = require("ss63.schools").stats().done
    local best = null
    foreach (s, n in by) {
        if (s == "crown")
            continue
        if (best == null || n > by[best] || (n == by[best] && (done?[s] ?? 0) > (done?[best] ?? 0)))
            best = s
    }
    return best
}

function resolve(m) {
    let t = tally(m)
    let b = boonOf(m.boon)
    if (t.yes <= t.no) {
        let key = $"sejm:end:{turnNow()}"
        let txt = D.failLetter(b.title, t.yes, t.no, CO.seedOf(key, turnNow()))
        letter(key, txt.title, txt.body)
        close(m, "failed")
        return
    }
    m.decider <- decider(t.by)
    m.maxSize <- m.decider == null ? 1 : min(MAX_SIZE, t.by[m.decider])
    m.termsUntil <- turnNow() + TERMS_TURNS
    m.state = "terms"
    if (m.decider == null) {
        let key = $"sejm:end:{turnNow()}"
        let txt = D.passLetter(b.title, null, t.yes, t.no, null, CO.seedOf(key, turnNow()))
        letter(key, txt.title, txt.body)
        grant(m.boon, 1, null)
        close(m, "passed", 1)
        return
    }
    m.price <- drawPrice(m)
    let sn = D.schoolNames?[m.decider] ?? m.decider
    let price = priceText(m.price, m.decider, 1) + (m.maxSize > 1 ? " (more for a bigger grant)" : "")
    let key = $"sejm:end:{turnNow()}"
    let txt = D.passLetter(b.title, sn, t.yes, t.no, price, CO.seedOf(key, turnNow()))
    letter(key, txt.title, txt.body)
    say($"motion {m.boon} passed, {m.decider} price {m.price}")
}

function countHalf() {
    let m = P().motion
    if (m == null || m.state != "voting")
        return
    let k = turnNow() - m.raised        // 1 and 2
    if (k < 1)
        return
    let lines = []
    for (local h = 0; h < k && h < m.halves.len(); ++h) {
        foreach (rid in m.halves[h]) {
            if (rid in m.votes)
                continue
            let p = chance(rid)
            if (p == null)
                continue                    // lost since the motion was raised: no vote
            let roll = (U.hash($"{m.raised}:{rid}") % 1000) / 1000.0
            let v = { yes = roll < p, p, school = schoolOfRegion(rid) }
            m.votes[rid] <- v
            lines.append($"{regionName(rid)} {v.yes ? "for" : "against"} ({(p * 100 + 0.5).tointeger()}%)")
        }
    }
    let t = tally(m)
    local left = 0
    foreach (half in m.halves)
        foreach (rid in half)
            if (!(rid in m.votes))
                left++
    if (lines.len() > 0) {
        let key = $"sejm:vote:{turnNow()}"
        let txt = D.tallyLetter(boonOf(m.boon).title, t.yes, t.no, ", ".join(lines), k >= VOTE_TURNS ? 0 : left, CO.seedOf(key, turnNow()))
        letter(key, txt.title, txt.body)
    }
    if (k >= VOTE_TURNS)
        resolve(m)
}

// --- pledges ---------------------------------------------------------------------------------------------------------
// Called with the region at the head of the school queue. True when a pledge decided its school.
function keepPledge(regionId) {
    if (regionId == null)
        return false
    let S = require("ss63.schools")
    foreach (pl in P().pledges) {
        if (pl.left <= 0)
            continue
        if (pl.school == "native" && S.nativeFamilies(regionId).len() == 0)
            continue                        // no native people here: this pledge waits for the next region
        let err = S.choose(regionId, pl.school, true)
        if (err != null) {
            say($"pledge to {pl.school} could not take {regionId}: {err}")
            continue
        }
        pl.left--
        let sn = D.schoolNames?[pl.school] ?? pl.school
        let key = $"sejm:pledge:{regionId}"
        let txt = D.pledgeLetter(regionName(regionId), sn, pl.left, CO.seedOf(key, turnNow()))
        letter(key, txt.title, txt.body)
        P().pledges = P().pledges.filter(@(x) x.left > 0)
        return true
    }
    return false
}

function keepPledges() {
    for (local guard = 0; guard < 8; ++guard) {
        if (!keepPledge(require("ss63.schools").queueHead()))
            return
    }
}

// --- the player's actions (window) -------------------------------------------------------------------------------------
function canRaise() {
    let st = P()
    if (st.motion != null)
        return "A motion is already before the Sejm"
    if (turnNow() < st.nextRaise)
        return $"The Sejm will hear a new motion in {st.nextRaise - turnNow()} year(s)"
    if (voters().len() == 0)
        return "No region can vote"
    return null
}

// why this one motion is refused although the Sejm would hear one, or null
function blocked(boonId) {
    return boonId == "levy" ? require("ss63.legions").sejmBusy() : null
}

// why the player cannot raise this motion: also a Sejm Muster with no mustering ground to gather at (outposts, 2026-12-18).
// A vote already under way, and its terms, only ask blocked(): the ground may fall and be retaken meanwhile.
function refusal(boonId) {
    let L = require("ss63.legions")
    return blocked(boonId) ?? (boonId == "levy" && L.grounds().len() == 0 ? L.NO_GROUND : null)
}

function raise(boonId) {
    let err = canRaise() ?? refusal(boonId)
    if (err != null)
        return err
    let b = boonOf(boonId)
    if (b == null)
        return "Unknown boon"
    let now = turnNow()
    let regs = voters()
    regs.sort(@(a, c) U.hash($"{a}:{now}") <=> U.hash($"{c}:{now}"))
    let half = (regs.len() + 1) / 2
    let st = P()
    st.motion = { boon = boonId, raised = now, halves = [regs.slice(0, half), regs.slice(half)], votes = {}, state = "voting" }
    st.nextRaise = now + EVERY
    let key = $"sejm:raise:{now}"
    let txt = D.raiseLetter(b.title, regs.len(), CO.seedOf(key, now))
    letter(key, txt.title, txt.body)
    say($"motion {boonId} raised, {regs.len()} regions vote")
    return null
}

function accept(size) {
    let m = P().motion
    if (m == null || m.state != "terms")
        return "No terms to answer"
    if (size < 1 || size > m.maxSize)
        return "That size is not on offer"
    let busy = blocked(m.boon)
    if (busy != null)
        return busy
    grant(m.boon, size, m.decider, tally(m).by, m.decider == null ? null : priceText(m?.price ?? "pledge", m.decider, size))
    if (m.decider != null) {
        let p = priceOf(m?.price ?? "pledge") ?? priceOf("pledge")
        if (p.kind == null)
            P().pledges.append({ school = m.decider, left = size, boon = m.boon, turn = turnNow() })
        else
            require("ss63.prices").charge("sejm", m.decider, p.kind, p.years(size))
    }
    close(m, "passed", size)
    keepPledges()
    return null
}

function reject() {
    let m = P().motion
    if (m == null || m.state != "terms")
        return "No terms to answer"
    close(m, "rejected")
    return null
}

// --- the turn ---------------------------------------------------------------------------------------------------
::events.on("FactionTurnStart", function(e) {
    if (e?.faction?.name != CW || ::game.localFaction()?.name != CW)
        return
    try {
        expireTimed()
        if ((P()?.poolRefills ?? 0) > 0) {
            P().poolRefills--
            let f = cw()
            U.whenSafe("sejm", function() { trainQueues(f) })
        }
        countHalf()
        let m = P().motion
        if (m != null && m.state == "terms" && turnNow() >= m.termsUntil)
            close(m, "lapsed")
        keepPledges()
    }
    catch (err) {
        say($"turn start failed: {err}")
    }
})

U.onMapReady("sejm", function() {
    let t = P().timed
    if (t.build >= 0 || t.order >= 0)
        addLines()
    if (::game.localFaction()?.name == CW)
        U.whenSafe("sejm", function() { healJammed(cw()) })
})

// --- for the UI ------------------------------------------------------------------------------------------------------
function view() {
    let st = P()
    let regs = []
    foreach (rid in voters()) {
        let m = moodOf(rid)
        regs.append({ id = rid, name = regionName(rid), mood = m, p = m == null ? 0.0 : (m / 200.0 > 1.0 ? 1.0 : m / 200.0),
            school = schoolOfRegion(rid), vote = st.motion?.votes?[rid] })
    }
    regs.sort(@(a, b) a.name <=> b.name)
    let prices = require("ss63.prices").active().filter(@(p) p.owner == "sejm")
    return { motion = st.motion, regions = regs, canRaise = canRaise(), pledges = st.pledges, timed = st.timed, prices,
        history = st.history, now = turnNow(), tally = st.motion == null ? null : tally(st.motion) }
}

function upcoming() {
    let st = P()
    let out = []
    let now = turnNow()
    if (st.motion?.state == "voting")
        out.append({ turn = st.motion.raised + VOTE_TURNS, turnMax = st.motion.raised + VOTE_TURNS, kind = "council", title = "The Sejm counts its votes" })
    else if (st.motion == null && st.nextRaise > now)
        out.append({ turn = st.nextRaise, turnMax = st.nextRaise, kind = "council", title = "A motion may be put to the Sejm" })
    return out
}

// --- letter samples for the dev harness (script/dev/letter_matrix.nut); no save needed ----------------------------------
function letterSamples() {
    let out = []
    let add = function(family, t) {
        out.append({ family, title = t.title, body = t.body })
    }
    foreach (i, turn in [12, 87, 301]) {
        let b = D.boons[(i * 2 + 5) % D.boons.len()].title   // Officers' Commissions, Full ranks, Peace in the towns
        add("raise", D.raiseLetter(b, [14, 1, 37][i], CO.seedOf($"sejm:raise:{turn}", turn)))
        add("tally", D.tallyLetter(b, [3, 9, 1][i], [2, 4, 0][i], ["Mazovia for (63%), Lamedon & Anfalas against (41%)",
            "Southern Mirkwood for (88%)", "Upper Mississippi against (12%), Pomerania for (70%), Ruthenia for (54%)"][i], [5, 0, 1][i],
            CO.seedOf($"sejm:vote:{turn}", turn)))
        let school = D.schoolNames[["polonus", "burgher", "romanus"][i]]
        let price = priceText(D.prices[(i * 3) % D.prices.len()].id, ["polonus", "burgher", "romanus"][i], 1) + " (more for a bigger grant)"
        add("pass", D.passLetter(b, school, 9, 4, price, CO.seedOf($"sejm:end:{turn}", turn)))
        add("pass_crown", D.passLetter(b, null, 6, 5, null, CO.seedOf($"sejm:end:{turn + 1}", turn + 1)))
        add("officers", D.officersLetter(["Jan Zamoyski (Polonus), Marek Sobieski (Polonus), Edward Fairfax (Britonus), Gaius Octavius (Romanus)",
            "Hans Kleist (Burgher), Otto Brandt (Burgher)", ""][i], [price, null, price][i], CO.seedOf($"sejm:officers:{turn}", turn)))
        add("fail", D.failLetter(b, [2, 0, 7][i], [9, 1, 8][i], CO.seedOf($"sejm:end:{turn + 2}", turn + 2)))
        add("pledge", D.pledgeLetter(["Lamedon & Anfalas", "Northern Mirkwood", "Mazovia"][i], school, [2, 1, 0][i],
            CO.seedOf($"sejm:pledge:{turn}", turn)))
    }
    return out
}

return { raise, blocked, refusal, levyTile, accept, reject, canRaise, keepPledge, keepPledges, view, upcoming, boonOf, chance, moodOf, voters, countHalf, resolve,
    grant, addLines, drawPrice, priceText, priceOf, officerSchools, raiseOfficers, reportOfficers, EVERY, VOTE_TURNS, letterSamples }
