// The SS6.3 mission system (CORE module, 2026-11-19; FEATURES_evil_taint.md 2.2). Generic: the evil taint set uses it
// first (hosts of the dark, the Hunters' Order); other sets can register their own kinds.
//
// A kind is registered by the module that owns it:
//   M.kind("host", { giver = "dark", forced = true,
//       check = @(m) "done" | "failed" | "void" | null,   // at the player's turn start and after each player win
//                                                         // ("void": the target vanished, closed with no effect)
//       reward = fn(m), penalty = fn(m),            // on done / on failed (deadline passed)
//       onAccept = fn(m) (optional),                 // an offered mission was accepted (spawn its target here)
//       text = @(m) { title, body, reward, penalty } })
// A mission is plain data in ::persistent.missions.open:
//   { id, kind, giver, key, state = "offered" | "active", since, due, span, expires, target = { x, y, ... }, data }
// Generators register with M.onTurn(name, fn): they run at the player's FactionTurnStart after the checks, in order.
// Letters: M.note(giver, text) collects lines; one letter per giver is sent at the end of the turn-start pass.
//
// State (saved): ::persistent.missions = { seq, open = [], done = [ {id, kind, giver, turn, result, title} ],
//                                          next = { giver -> turn }, wins = [ {x, y, turn, gen, n} ] }

let U = require("ss63.util")
let CO = require("ss63.court")

const CW = "commonwealth"
const MAX_ACTIVE = 3
const OFFER_TURNS = 4
const DECLINE_WAIT = 6
const END_WAIT = 3
const DONE_KEEP = 40
const WINS_KEEP = 16

let kinds = {}
let turnJobs = []     // { name, fn }
let notes = {}        // giver -> [lines] this turn
let liveWins = {}     // win n -> { army, leader } (this session only: references are not saved)
// --- the letters' words (court voice, 2026-11-25). One letter per giver and turn: a lead from the court, then the lines
// noted that turn (this module's offer / done / failed lines and the givers' own). The dark appals the court; the
// Hunters' Order is grim, useful and welcome.
let GIVER_TITLE = {
    dark = [
        "The Dark Stirs"
        "Ill News From the Marches"
        "The Dark Moves Again"
        "Filth at the Borders"
        "The Shadow Gathers"
        "Word of the Dark"
    ]
    order = [
        "The Hunters Write"
        "A Letter From the Hunters"
        "The Hunters' Order Reports"
        "Word From the Hunters"
        "The Hunters Send Word"
    ]
    other = [
        "Missions"
        "Tasks for the Crown"
        "Work for the Crown"
        "The Mission Board"
    ]
}
let GIVER_LEAD = {
    dark = [
        "The chancery has news from the dark corners of the realm, and none of it is good."
        "The dead, the herds and worse are at it again, and the court is sick of the sight of them."
        "More filth on the Commonwealth's doorstep, and the court is not in a forgiving mood."
        "Ill news from the marches, the kind the court reads standing up."
        "The dark has been busy, so the Crown must be busier."
    ]
    order = [
        "The Hunters' Order writes to the Crown, grim as ever."
        "A rider from the Hunters' Order, mud to the knees, brought this to court."
        "The Hunters have written again; they never write about the weather."
        "The Hunters' Order sends its respects, and its business."
        "The Hunters' Order has news, and the court is glad someone is out there doing the hunting."
    ]
    other = [
        "The chancery has word on the Crown's tasks."
        "News of the work in hand."
        "The mission board has changed."
        "The court has news of its errands."
    ]
}
let OFFER_LINE = [
    @(t) $"New mission offered: {t}. See the Missions board."
    @(t) $"A new task for the Crown: {t}. The Missions board has the terms."
    @(t) $"A new task waits on the Missions board: {t}."
    @(t) $"On offer, if the Crown will take it: {t} (see the Missions board)."
    @(t) $"The Missions board has a new name on it: {t}."
]
// r = the reward text from the kind ("" when it has none)
let DONE_LINE = [
    @(t, r) $"Done: {t}. The reward: {r}."
    @(t, r) $"It is done: {t}. In return, {r}."
    @(t, r) $"{t}: accomplished, and well. The reward: {r}."
    @(t, r) $"Struck off the board as done: {t}. What it earns us: {r}."
    @(t, r) $"Another task done, and done properly: {t}. The Crown's due: {r}."
]
let DONE_PLAIN = [
    @(t) $"Done: {t}."
    @(t) $"It is done: {t}."
    @(t) $"Struck off the board as done: {t}."
    @(t) $"{t}: accomplished."
]
// p = the penalty text from the kind ("" when it has none)
let FAIL_LINE = [
    @(t, p) $"Failed: {t}. The cost: {p}."
    @(t, p) $"Not done in time: {t}. What it costs us: {p}."
    @(t, p) $"The court has to report a failure: {t}. The price: {p}."
    @(t, p) $"It was not done: {t}. The penalty: {p}."
]
let FAIL_PLAIN = [
    @(t) $"Failed: {t}."
    @(t) $"It was not done: {t}."
    @(t) $"The court has to report a failure: {t}."
    @(t) $"{t}: failed."
]

// seed for one mission's line: the giver's letter key this turn, plus the mission
function lineSeed(giver, id, now) {
    return CO.seedOf($"missions:{giver}:{now}", now, id)
}

function offerLine(title, seed) {
    return CO.draw(OFFER_LINE, [seed, "offer"])(title)
}

function doneLine(title, reward, seed) {
    return reward != "" ? CO.draw(DONE_LINE, [seed, "done"])(title, reward) : CO.draw(DONE_PLAIN, [seed, "done"])(title)
}

function failLine(title, penalty, seed) {
    return penalty != "" ? CO.draw(FAIL_LINE, [seed, "fail"])(title, penalty) : CO.draw(FAIL_PLAIN, [seed, "fail"])(title)
}

// lines = what was noted for this giver this turn
function giverLetter(giver, lines, seed) {
    let key = (giver in GIVER_TITLE) ? giver : "other"
    let parts = [CO.draw(GIVER_LEAD[key], [seed, "lead"])]
    parts.extend(lines)
    return { title = CO.draw(GIVER_TITLE[key], [seed, "title"]), body = " ".join(parts) }
}
let GIVER_PIC = { dark = "horde_nearby", order = "great_council" }

function say(msg) {
    error($"ss63.missions: {msg}\n")
}

function S() {
    return U.saved("missions", { seq = 0, open = [], done = [], next = {}, wins = [], winSeq = 0 })
}

function turn() {
    return ::game.campaign()?.turnNumber ?? 0
}

function kind(name, def) {
    kinds[name] <- def
}

function onTurn(name, fn) {
    turnJobs.append({ name, fn })
}

function note(giver, line) {
    if (!(giver in notes))
        notes[giver] <- []
    notes[giver].append(line)
}

// active missions that count against MAX_ACTIVE: forced ones (the dark's hosts) always fit and are not counted
function activeCount() {
    local n = 0
    foreach (m in S().open)
        if (m.state == "active" && !(kinds?[m.kind]?.forced ?? false))
            n++
    return n
}

function openFor(kindName, key) {
    foreach (m in S().open)
        if (m.kind == kindName && m.key == key)
            return true
    return false
}

// is a stack label already the target of an open mission?
function targeted(label) {
    foreach (m in S().open)
        if (m.target?.label == label)
            return true
    return false
}

function offerOpen(giver) {
    foreach (m in S().open)
        if (m.giver == giver && m.state == "offered")
            return true
    return false
}

function giverFree(giver) {
    return !offerOpen(giver) && turn() >= (S().next?[giver] ?? 0)
}

function byId(id) {
    foreach (m in S().open)
        if (m.id == id)
            return m
    return null
}

function textOf(m) {
    try {
        return kinds[m.kind].text(m)
    }
    catch (e) {
        return { title = m.kind, body = $"({e})", reward = "", penalty = "" }
    }
}

function make(kindName, m, state) {
    let def = kinds[kindName]
    let st = S()
    st.seq++
    let now = turn()
    let span = m?.span ?? 10
    let out = {
        id = st.seq, kind = kindName, giver = def.giver, key = m?.key ?? "", state, since = now, span,
        due = now + span, expires = now + OFFER_TURNS, target = m?.target ?? {}, data = m?.data ?? {}
    }
    st.open.append(out)
    return out
}

// a forced mission: active at once
function start(kindName, m) {
    let out = make(kindName, m, "active")
    say($"started {kindName} #{out.id} ({out.key}), due turn {out.due}")
    return out
}

// an offer the player may accept
function offer(kindName, m) {
    let out = make(kindName, m, "offered")
    say($"offered {kindName} #{out.id} ({out.key})")
    note(out.giver, offerLine(textOf(out).title, lineSeed(out.giver, out.id, turn())))
    return out
}

function close(m, result) {
    let st = S()
    let t = textOf(m)
    st.open = st.open.filter(@(x) x.id != m.id)
    st.done.append({ id = m.id, kind = m.kind, giver = m.giver, turn = turn(), result, title = t.title })
    while (st.done.len() > DONE_KEEP)
        st.done.remove(0)
    if (result != "expired")
        st.next[m.giver] <- turn() + (result == "declined" ? DECLINE_WAIT : END_WAIT)
    say($"{m.kind} #{m.id} {result}")
    // the Chronicle: accepted missions and hosts that ended one way or the other
    if (m.state == "active" && (result == "done" || result == "failed" || result == "abandoned")) {
        let words = { done = "was accomplished", failed = "failed", abandoned = "was abandoned" }
        try {
            require("ss63.annals").add("dark", t.title, $"The task {words[result]}." + (result == "done" && (t?.reward ?? "") != "" ? $" The reward: {t.reward}." : ""),
                m.target?.x ?? -1, m.target?.y ?? -1)
        } catch (_e) {}
    }
}

function accept(id) {
    let m = byId(id)
    if (m == null || m.state != "offered")
        return "no such offer"
    if (activeCount() >= MAX_ACTIVE)
        return $"at most {MAX_ACTIVE} missions at once"
    m.state = "active"
    m.since = turn()
    m.due = m.since + m.span
    try {
        kinds[m.kind]?.onAccept?(m)
    }
    catch (e) {
        say($"onAccept {m.kind} #{m.id} failed: {e}")
    }
    return null
}

function decline(id) {
    let m = byId(id)
    if (m == null || m.state != "offered")
        return "no such offer"
    close(m, "declined")
    return null
}

function abandon(id) {
    let m = byId(id)
    if (m == null || m.state != "active")
        return "no such mission"
    if (kinds[m.kind]?.forced)
        return "the dark does not let you walk away"
    try { kinds[m.kind].penalty(m) } catch (e) { say($"penalty {m.kind} failed: {e}") }
    close(m, "abandoned")
    return null
}

// run the checks; quiet = no letters (after a battle, the turn-start pass reports)
function checkAll() {
    let now = turn()
    foreach (m in clone S().open) {
        if (m.state == "offered") {
            if (now >= m.expires)
                close(m, "expired")
            continue
        }
        let def = kinds?[m.kind]
        if (def == null)
            continue
        local r = null
        try {
            r = def.check(m)
        }
        catch (e) {
            say($"check {m.kind} #{m.id} failed: {e}")
        }
        if (r == "done") {
            try { def.reward(m) } catch (e) { say($"reward {m.kind} failed: {e}") }
            note(m.giver, doneLine(textOf(m).title, textOf(m)?.reward ?? "", lineSeed(m.giver, m.id, now)))
            close(m, "done")
        }
        else if (r == "void") {
            close(m, "vanished")   // its target is gone without the player (another army, a merge): no reward, no harm
        }
        else if (r == "failed") {
            try { def.penalty(m) } catch (e) { say($"penalty {m.kind} failed: {e}") }
            note(m.giver, failLine(textOf(m).title, textOf(m)?.penalty ?? "", lineSeed(m.giver, m.id, now)))
            close(m, "failed")
        }
    }
}

function flush() {
    let now = turn()
    foreach (giver, lines in notes) {
        if (lines.len() == 0)
            continue
        try {
            let key = $"missions:{giver}:{now}"
            let txt = giverLetter(giver, lines, CO.seedOf(key, now))
            require("ss63.letters").send(key, GIVER_PIC?[giver] ?? "great_council", txt.title, txt.body, { urgent = giver == "dark" })
        }
        catch (e) {
            say($"letter failed: {e}")
        }
    }
    notes.clear()
}

// --- shared checks ----------------------------------------------------------------------------------------------------
function labelGone(label) {
    let rec = ::game.campaign().findCharacterByLabel(label)
    return rec == null || !rec.valid || !rec.isAlive
}

// the character of a label, or null
function characterOf(label) {
    let rec = ::game.campaign().findCharacterByLabel(label)
    if (rec == null || !rec.valid || !rec.isAlive)
        return null
    return rec.character
}

function abs(v) {
    return v < 0 ? -v : v
}

// a player win within r tiles of (x, y) on or after turn `since`; returns the win entry or null.
// With a label: a win that beat that character counts wherever it was fought (targets that hunt move between checks).
function wonNear(x, y, since, r, label = null) {
    if (label != null && label != "")
        foreach (w in S().wins)
            if (w.turn >= since && (w?.beat ?? []).indexof(label) != null)
                return w
    foreach (w in S().wins)
        if (w.turn >= since && abs(w.x - x) <= r && abs(w.y - y) <= r)
            return w
    return null
}

// a player win on or after `since` that beat the stack led by `label` (its general may have got away)
function beaten(label, since) {
    if (label == null || label == "")
        return false
    foreach (w in S().wins)
        if (w.turn >= since && (w?.beat ?? []).indexof(label) != null)
            return true
    return false
}

function owns(settlementName) {
    return ::game.campaign().settlementByName(settlementName)?.owner?.name == CW
}

// is a Commonwealth general's army standing (in the field or in the town) in the province?
function armyIn(provName) {
    let cw = U.factionNamed(CW)
    let reg = ::stratMap.findRegion(provName)
    if (cw == null || reg == null)
        return false
    for (local i = 0; i < cw.armyCount; ++i) {
        let a = cw.army(i)
        if (a == null || !a.valid || a.isNavy || a.leader == null)
            continue
        if (a.regionId == reg.id)
            return true
    }
    return false
}

// the session's army and leader behind a win entry (null after a reload)
function winArmy(w) {
    return liveWins?[w?.n]
}

U.onBattleEnd("missions", function(b) {
    let cw = U.factionNamed(CW)
    if (cw == null)
        return
    for (local s = 0; s < b.sideCount; ++s) {
        let side = b.side(s)
        if (side == null || side.result != 2 || !side.hasFaction(cw.id))
            continue
        local army = null
        for (local a = 0; a < side.armyCount; ++a) {
            let ar = side.armySlot(a)?.army
            if (ar != null && ar.valid && ar.faction?.name == CW && (army == null || ar.unitCount > army.unitCount))
                army = ar
        }
        // the labels of the beaten armies' leaders (mission targets are labelled stacks)
        let beat = []
        for (local o = 0; o < b.sideCount; ++o) {
            let os = b.side(o)
            if (o == s || os == null || os.result == 2)
                continue
            for (local a = 0; a < os.armyCount; ++a) {
                local lb = ""
                try { lb = os.armySlot(a)?.army?.leader?.record?.label ?? "" } catch (_e) {}
                if (lb != "")
                    beat.append(lb)
            }
            // reinforcements that never marched on sit in the pending list, not the army list (2026-11-22)
            local pend = 0
            try { pend = os.pendingReinforcementCount ?? 0 } catch (_e) {}
            for (local a = 0; a < pend; ++a) {
                local lb = ""
                try { lb = os.reinforcement(a)?.leader?.record?.label ?? "" } catch (_e) {}
                if (lb != "" && beat.indexof(lb) == null)
                    beat.append(lb)
            }
        }
        let st = S()
        st.winSeq++
        st.wins.append({ x = b.strategyX, y = b.strategyY, turn = turn(), gen = army?.leader?.record?.displayName ?? "", n = st.winSeq, beat })
        while (st.wins.len() > WINS_KEEP)
            st.wins.remove(0)
        liveWins[st.winSeq] <- { army, leader = army?.leader }
        try {
            checkAll()   // a host destroyed now is credited now
        }
        catch (e) {
            say($"post-battle check failed: {e}")
        }
    }
})

::events.on("FactionTurnStart", function(e) {
    let f = e?.faction
    if (f == null || f.id != ::game.localFactionId() || f.name != CW || !U.mapUp())
        return
    try {
        checkAll()
    }
    catch (err) {
        say($"checks failed: {err}")
    }
    foreach (j in turnJobs) {
        try {
            j.fn()
        }
        catch (err) {
            say($"{j.name} failed: {err}")
        }
    }
    flush()
})

::events.on("unloadCampaign", function(...) {
    liveWins.clear()
    notes.clear()
})

// for the board
function view() {
    let st = S()
    return { open = st.open.map(@(m) { m, t = textOf(m), left = (m.state == "offered" ? m.expires : m.due) - turn(), forced = kinds?[m.kind]?.forced ?? false }),
        done = st.done, now = turn(), active = activeCount(), max = MAX_ACTIVE }
}

// --- letter samples for the dev harness (script/dev/letter_matrix.nut); no save needed ----------------------------------
function letterSamples() {
    let out = []
    let place = "the Ruins of Constantinople"
    foreach (tn in [21, 150, 444]) {
        let dark = [
            doneLine($"The restless dead at {place}", $"the dark faith in {place} is cut by half and held down for 10 years; the Hunters' favour", lineSeed("dark", 1, tn)),
            failLine("The Forest Hordes at Gdańsk", "Gdańsk loses order for 10 years, its fields are burnt, and the host goes hunting", lineSeed("dark", 2, tn)),
            $"The dead rise again on the cursed ground of {place}: 12 companies of them."
        ]
        let order = [
            offerLine($"Cut the root at {place}", lineSeed("order", 3, tn)),
            doneLine("Burn the barrow near Toruń", "", lineSeed("order", 4, tn)),
            failLine("Stand against the herds near Kraków", "the Order's favour", lineSeed("order", 5, tn))
        ]
        let other = [offerLine("Hold the ford at Narva", lineSeed("caravans", 6, tn)), failLine("Escort the envoy", "", lineSeed("caravans", 7, tn))]
        foreach (g in [["dark", dark], ["order", order], ["caravans", other]]) {
            let t = giverLetter(g[0], g[1], CO.seedOf($"missions:{g[0]}:{tn}", tn))
            out.append({ family = g[0], title = t.title, body = t.body })
        }
    }
    return out
}

return { kind, onTurn, note, targeted, start, offer, accept, decline, abandon, checkAll, flush, openFor, offerOpen, giverFree,
    activeCount, labelGone, characterOf, wonNear, beaten, owns, armyIn, winArmy, turn, view, byId, textOf, MAX_ACTIVE,
    offerLine, doneLine, failLine, giverLetter, letterSamples }
