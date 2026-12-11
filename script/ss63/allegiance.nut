// Bodyguard allegiance (CORE module, 2026-11-29; docs/superpowers/specs/2026-11-29-bodyguard-allegiance-design.md).
//
// A Commonwealth general's allegiance is one of the four schools (Polonus/Burgensis/Romanus/Britonus, the *_Schooling
// trait at level 1) or Apostate / Hunter of the Dark (their own traits). Nothing grants it by where he stands: he
// swears in the bodyguard window (swear), or arrives sworn (starting generals, crowned kings, Sejm officers).
// Each allegiance has 2-3 bodyguard lines (bodyguard_lines.nut); his line is the one his bodyguard was last taken from.
//
// Rules: a bodyguard change is free; after any change his window is locked LOCK_TURNS (3 years); a change up a tier
// also freezes him for TRAIN_TURNS (2 years, freeze.nut). Schooling never grows: every *_Schooling above level 1 is set
// back to 1 at each Commonwealth turn start.
// Faith: where an Apostate stands, 0.02 of every other faith goes Polish a turn; where a Hunter stands, 0.03 of every
// dark faith (evil, beastmen, angmari). Once per province per allegiance.
// The running save is migrated once (migrate): every general back to Commonwealth Bodyguards, locked to his school.
//
// State (saved): ::persistent.allegiance = { migrated, line = {label -> line key}, lockUntil = {label -> turn},
//   known = {label -> true}, seq (bumped when the unsworn popup should open), bumpedAfterMigrate }

let U = require("ss63.util")
let L = require("ss63.bodyguard_lines")
let F = require("ss63.freeze")

const FACTION = "commonwealth"
const DEFAULT_BG = "Volunteer Infantry BG"
const LOCK_TURNS = 3
const TRAIN_TURNS = 2
const APOSTATE_FAITH = 0.02
const HUNTER_FAITH = 0.03
let TIER_YEARS = [0, 5, 10, 20]
let HUNTER_RANKS = [[20, "Master"], [10, "Marshal"], [5, "Commander"], [0, "Brother"]]
let SCHOOL_TRAITS = ["Polonus_Schooling", "Roman_Schooling", "British_Schooling", "Burger_Schooling"]
let DARK_FAITHS = ["evil", "beastmen", "angmari"]
let LEGACY_TRAITS = ["Native_Schooling", "Renaissance_Schooling", "Military_Career_Native", "Military_Career_Renaissance"]

function say(msg) {
    error($"ss63.allegiance: {msg}\n")
}

function P() {
    return U.saved("allegiance", { migrated = false, line = {}, lockUntil = {}, known = {}, seq = 0, bumpedAfterMigrate = false })
}

function turnNow() {
    return ::game.campaign()?.turnNumber ?? 0
}

function labelOf(rec) {
    return require("ss63.labels").ensureLabel(rec) ?? ""
}

function generals() {
    return require("ss63.service").generals()
}

// --- who he is -----------------------------------------------------------------------------------------------------

function allegianceOf(rec) {
    if (rec == null)
        return null
    let s = require("ss63.cw_generals").schoolOf(rec)
    return (s != null && s in L.allegiances) ? s : null
}

function isSworn(rec) {
    return allegianceOf(rec) != null
}

function lineOf(rec) {
    let a = allegianceOf(rec)
    if (a == null)
        return null
    let l = P().line?[labelOf(rec)]
    if (l != null && L.lines?[l]?.allegiance == a)
        return l
    return L.allegiances[a].lines[0]
}

function isRoyal(rec) {
    if (rec.isLeader() || rec.isHeir())
        return true
    local regent = ""
    try { regent = require("ss63.reigns").pendingRegent() } catch (_e) {}
    return regent != "" && regent == labelOf(rec)
}

function hunterRank(rec) {
    let y = require("ss63.service").yearsOf(rec)
    foreach (r in HUNTER_RANKS)
        if (y >= r[0])
            return r[1]
    return "Brother"
}

function epithetOf(rec) {
    let l = lineOf(rec)
    return l == null ? null : L.lines[l].epithet
}

// 1..4 when the type sits in that line, else 0. The Commonwealth Bodyguards are tier 1 in every line.
function tierOfType(lineKey, typeName) {
    if (typeName == DEFAULT_BG)
        return 1
    let line = L.lines?[lineKey]
    if (line == null)
        return 0
    foreach (t, row in line.cells)
        if (row.indexof(typeName) != null)
            return t + 1
    return 0
}

// --- locks ---------------------------------------------------------------------------------------------------------

function lockLeft(rec) {
    let u = P().lockUntil?[labelOf(rec)]
    if (u == null)
        return 0
    let n = u - turnNow()
    return n > 0 ? n : 0
}

function trainingLeft(rec) {
    return F.left($"char:{labelOf(rec)}")
}

function canChange(rec) {
    let t = trainingLeft(rec)
    if (t > 0)
        return { ok = false, why = $"in training, {t} years" }
    let n = lockLeft(rec)
    if (n > 0)
        return { ok = false, why = $"next change in {n} years" }
    return { ok = true, why = "" }
}

function noteChange(rec, fromTier, toTier) {
    let label = labelOf(rec)
    if (label == "")
        return                            // no label, no lock: never a key shared by everyone
    P().lockUntil[label] <- turnNow() + LOCK_TURNS
    if (toTier > fromTier)
        F.hold($"char:{label}", TRAIN_TURNS)
}

// --- swearing ------------------------------------------------------------------------------------------------------

function rename(rec) {
    try { require("ss63.cw_generals").scan() } catch (e) { say($"name scan failed: {e}") }
    try { require("ss63.region_titles").reapplyNames() } catch (e) { say($"reapplyNames failed: {e}") }
}

// Swear an unsworn general to a line (sets the allegiance trait at level 1 and renames him), or move a sworn one to
// another line of his own allegiance. Returns an error text or null.
function swear(rec, lineKey) {
    let line = L.lines?[lineKey]
    if (rec == null || line == null)
        return "Unknown line"
    let a = line.allegiance
    let cur = allegianceOf(rec)
    if (cur != null && cur != a)
        return $"He is sworn to {L.allegiances[cur].label}"
    let label = labelOf(rec)
    if (label == "")
        return "He has no script label"
    if (cur == null) {
        let al = L.allegiances[a]
        let S = require("ss63.schools")
        S.bindPupil(rec, null)
        foreach (t in LEGACY_TRAITS)       // retired schools: they would outrank the new allegiance in schoolOf
            if ((rec.traitLevel(t) ?? 0) > 0)
                rec.removeTrait(t)
        if (al.school != null) {
            if (!S.learn(rec, al.school, null))
                return "The schools refused him"
        }
        else {
            rec.addTrait(al.trait, 1)
            S.bindPupil(rec, a.tolower())
        }
        if (allegianceOf(rec) != a) {      // a captain holds no traits: nothing stuck
            if ((rec.traitLevel(al.trait) ?? 0) > 0)
                rec.removeTrait(al.trait)
            S.bindPupil(rec, null)
            return "He cannot be sworn: only a named general holds an allegiance"
        }
        if (a == "Apostate" || a == "Hunter")
            try { require("ss63.region_titles").releaseHolder(label) } catch (e) { say($"releaseHolder failed: {e}") }
        say($"{label} swore to {a} ({lineKey})")
    }
    P().line[label] <- lineKey
    rename(rec)
    // his school's battle model at once, not at the next turn (2026-12-03 review: a battle the same turn showed the default)
    try { require("ss63.general_models").apply() } catch (e) { say($"general_models failed: {e}") }
    return null
}

function setLine(rec, lineKey) {
    let a = allegianceOf(rec)
    if (a == null || L.lines?[lineKey]?.allegiance != a)
        return false
    P().line[labelOf(rec)] <- lineKey
    if (a == "Hunter")
        rename(rec)
    // a line can carry its own general model (Hospitallers / Teutons, batch 2 review 2026-12-03): re-apply now
    try { require("ss63.general_models").apply() } catch (e) { say($"general_models failed: {e}") }
    return true
}

// a random line of a schools.nut school id (Sejm officers)
function randomLineFor(schoolId, seed) {
    foreach (a in L.order) {
        let al = L.allegiances[a]
        if (al.school == schoolId)
            return al.lines[U.hash(seed) % al.lines.len()]
    }
    return null
}

// --- the swap itself (bodyguards.nut and the migration) ----------------------------------------------------------

function swapBodyguard(ch, unitName) {
    let bg = ch?.bodyguard
    let ut = ::units.get(unitName)
    if (bg == null || ut == null)
        return "No bodyguard to change"
    let army = bg.army
    if (U.battlePending(army))
        return "Cannot change the bodyguard while a battle is pending"
    if (army != null && (army.isNavy == true || army.transportingNavy != null))
        return "Cannot change the bodyguard at sea"
    // swapBodyguard builds a fresh unit (a plain retype infantry -> cavalry hides the horses); keep the old unit's
    // experience, upgrade levels, men and name.
    let xp = bg.experience ?? 0
    let wl = bg.weaponLevel ?? 0
    let al = bg.armourLevel ?? 0
    let men = bg.soldiers
    let uname = bg.name
    if (!ch.swapBodyguard(unitName, xp, wl, al))
        return "The engine refused the change"
    let nb = ch.bodyguard
    if (nb != null) {
        if (men != null && nb.soldiers > men)
            nb.soldiers = men
        if (uname != null && uname != "")
            nb.name = uname
    }
    if (ch.bodyguard?.type?.name != unitName)
        return "The engine refused the change"
    return null
}

// --- the unsworn ---------------------------------------------------------------------------------------------------

function unsworn() {
    let out = []
    foreach (g in generals())
        if (g.ch.bodyguard != null && !isSworn(g.rec))   // captains (no bodyguard unit) hold no traits and cannot swear
            out.append({ ch = g.ch, rec = g.rec, label = labelOf(g.rec) })
    return out
}

// Sworn generals free to change (no lock, no training) whose line has a tier above their bodyguard's that their years
// of service open, with at least one real unit in it. `to` = the highest such tier (1..4), `from` = his current tier.
function upgradeFor(rec, curType) {
    let a = allegianceOf(rec)
    if (a == null || !canChange(rec).ok)
        return null
    let lk = lineOf(rec)
    local from = tierOfType(lk, curType)
    if (from < 1)
        foreach (other in L.allegiances[a].lines)
            if (from < 1)
                from = tierOfType(other, curType)
    if (from < 1)
        from = 1
    let years = require("ss63.service").yearsOf(rec)
    local to = 0
    foreach (t, row in L.lines[lk].cells) {
        if (t + 1 <= from || years < TIER_YEARS[t])
            continue
        foreach (typ in row)
            if (typ != null && ::units.get(typ) != null) {
                to = t + 1
                break
            }
    }
    return to > from ? { line = lk, from, to } : null
}

function upgradable() {
    let out = []
    foreach (g in generals()) {
        let cur = g.ch.bodyguard?.type?.name
        if (cur == null)
            continue
        let up = upgradeFor(g.rec, cur)
        if (up != null)
            out.append({ ch = g.ch, rec = g.rec, label = labelOf(g.rec), line = up.line, from = up.from, to = up.to })
    }
    return out
}

function popupSeq() {
    return P().seq
}

// the popup is due when the counter moved since it was last shown (saved, so a bump made before the UI loaded counts)
function popupDue() {
    return P().seq != (P()?.seen ?? 0)
}

function popupShown() {
    P().seen <- P().seq
}

function bump() {
    P().seq++
}

function detect() {
    let st = P()
    local fresh = false
    foreach (g in generals()) {
        if (g.ch.bodyguard == null)
            continue           // a captain is not a new general (he cannot swear)
        let l = labelOf(g.rec)
        if (l == "" || l in st.known)
            continue
        st.known[l] <- true
        fresh = true
        require("ss63.posting").queue(l)   // a visitor in a governed town goes to govern the nearest ungoverned one
    }
    if (fresh && unsworn().len() > 0)
        bump()
}

function clampSchooling() {
    foreach (g in generals())
        foreach (t in SCHOOL_TRAITS)
            if ((g.rec.traitLevel(t) ?? 0) > 1)
                g.rec.addTrait(t, 1)
}

function prune() {
    let st = P()
    let camp = ::game.campaign()
    foreach (tab in [st.line, st.lockUntil, st.known]) {
        let drop = []
        foreach (l, _v in tab) {
            let rec = camp?.findCharacterByLabel(l)
            if (rec == null || !rec.isAlive)
                drop.append(l)
        }
        foreach (l in drop)
            tab.$rawdelete(l)
    }
}

// --- faith ---------------------------------------------------------------------------------------------------------

function faithTick() {
    let O = require("ss63.orders")
    O.faithIds()
    let n = ::game.religionCount() ?? 0
    let all = []
    for (local i = 0; i < n; ++i)
        all.append(i)
    let dark = []
    foreach (name in DARK_FAITHS) {
        let id = ::game.religionId(name) ?? -1
        if (id >= 0)
            dark.append(id)
    }
    let apostate = {}
    let hunter = {}
    foreach (g in generals()) {
        let a = allegianceOf(g.rec)
        if (a != "Apostate" && a != "Hunter")
            continue
        let reg = ::stratMap.region(g.ch.regionId)
        if (reg == null || reg.isSea == true)
            continue
        if (a == "Apostate")
            apostate[reg.name] <- true
        else
            hunter[reg.name] <- true
    }
    local na = 0
    local nh = 0
    foreach (name, _t in apostate) {
        let s = ::stratMap.findRegion(name)?.settlement
        if (s != null && s.valid && s.owner?.name == FACTION && O.shiftFaith(s, all, APOSTATE_FAITH) > 0)
            na++
    }
    foreach (name, _t in hunter) {
        let s = ::stratMap.findRegion(name)?.settlement
        if (s != null && s.valid && s.owner?.name == FACTION && dark.len() > 0 && O.shiftFaith(s, dark, HUNTER_FAITH) > 0)
            nh++
    }
    return { apostate = na, hunter = nh }
}

// --- the running save, once ------------------------------------------------------------------------------------------

local migrating = false   // jobs for this load are queued (reset on unloadCampaign)
// The running save, once: every general back to Commonwealth Bodyguards, locked to his school. The swap list is SAVED
// (st.toSwap) on the first run, so a reload while one is still pending (a general at sea) only retries those labels.
function migrate() {
    let st = P()
    if (st.migrated || migrating)
        return
    migrating = true
    if (!("toSwap" in st)) {
        local sworn = 0
        local open = 0
        foreach (g in generals()) {
            let l = labelOf(g.rec)
            if (l == "" || g.ch.bodyguard == null)
                continue
            st.known[l] <- true
            let a = allegianceOf(g.rec)            // read BEFORE clamping: his highest school is the one he keeps
            let keep = a == null ? null : L.allegiances[a].trait
            foreach (t in SCHOOL_TRAITS) {
                let lv = g.rec.traitLevel(t) ?? 0
                if (lv > 0 && keep != null && t != keep)
                    g.rec.removeTrait(t)           // an old record with two schools keeps only the winner
                else if (lv > 1)
                    g.rec.addTrait(t, 1)
            }
            if (a != null) {
                if (!(l in st.line))
                    st.line[l] <- L.allegiances[a].lines[0]
                sworn++
            }
            else
                open++
        }
        U.saved("bodyguards", { chosen = {} }).chosen.clear()
        st.toSwap <- {}
        foreach (g in generals()) {
            let cur = g.ch.bodyguard?.type?.name
            let l = labelOf(g.rec)
            if (cur != null && cur != DEFAULT_BG && l != "")
                st.toSwap[l] <- true
        }
        say($"migrating: {sworn + open} generals ({sworn} sworn, {open} unsworn, {st.toSwap.len()} swaps)")
    }
    let finishIfDone = function() {
        if (st.toSwap.len() > 0 || st.migrated)
            return
        st.migrated = true
        migrating = false
        say("migrated")
        if (!st.bumpedAfterMigrate) {
            st.bumpedAfterMigrate = true
            if (unsworn().len() > 0)
                bump()
        }
    }
    let camp = ::game.campaign()
    foreach (label, _v in clone st.toSwap) {
        let rec = camp?.findCharacterByLabel(label)
        let ch = rec?.character
        if (ch == null || !(rec?.isAlive ?? false) || ch.bodyguard == null || ch.bodyguard?.type?.name == DEFAULT_BG) {
            st.toSwap.$rawdelete(label)
            continue
        }
        U.whenSafe("allegiance-migrate", function() {
            try {
                if (!(label in st.toSwap))
                    return true
                if (ch == null || !ch.valid) {
                    st.toSwap.$rawdelete(label)
                    finishIfDone()
                    return true
                }
                let army = ch.bodyguard?.army
                if (army != null && (army.isNavy == true || army.transportingNavy != null))
                    return false   // wait until he lands (saved: a reload retries only him)
                let err = swapBodyguard(ch, DEFAULT_BG)
                if (err != null && err.indexof("battle") != null)
                    return false
                if (err != null)
                    say($"migration swap for {label} failed: {err}")
            }
            catch (e) {
                say($"migration swap for {label} threw: {e}")
            }
            if (label in st.toSwap)
                st.toSwap.$rawdelete(label)
            finishIfDone()
            return true
        }, ch.bodyguard?.army)
    }
    finishIfDone()
}

// --- wiring --------------------------------------------------------------------------------------------------------

function safe(name, fn) {
    try {
        fn()
    }
    catch (e) {
        say($"{name} failed: {e}")
    }
}

U.onMapReady("allegiance", @() safe("migrate", migrate))

::events.on("FactionTurnStart", function(e) {
    if (e?.faction?.name != FACTION)
        return
    safe("clampSchooling", clampSchooling)
    safe("prune", prune)
    safe("detect", detect)
    safe("faithTick", faithTick)
})

::events.on("FactionTurnEnd", function(e) {
    if (e?.faction?.name == FACTION)
        safe("detect", detect)
})

local ticks = 0
::events.on("campaignTick", function(...) {
    if (++ticks % 40 != 0 || !P().migrated)
        return
    safe("detect", detect)
})

::events.on("unloadCampaign", function(...) {
    migrating = false
})

return { allegianceOf, isSworn, lineOf, isRoyal, hunterRank, epithetOf, tierOfType, lockLeft, trainingLeft, canChange,
    noteChange, swear, setLine, randomLineFor, swapBodyguard, unsworn, upgradeFor, upgradable, popupSeq, popupDue, popupShown, bump, detect, clampSchooling, prune,
    faithTick, migrate, DEFAULT_BG, TIER_YEARS }
