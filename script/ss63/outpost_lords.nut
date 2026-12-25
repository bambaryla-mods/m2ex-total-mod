// The generals who live in our outposts (CORE module, 2026-12-24). update() is called by outpost_turn.nut once a turn.
//
// A general who has spent R.LORD_TURNS (3 / 8 / 15) turns in an outpost becomes its lord: he takes the trait of its kind at
// level 1 / 2 / 3. One lord per outpost, one lordship per general. He keeps it on campaign for AWAY_TURNS turns, then
// loses it; he loses it at once when the place is lost. The trait's own effects (data by _session_tools/outpost_lords.py)
// go with him everywhere; what he adds to the place itself (levelAt: more income, or a fortress's refill) counts only while
// he is there.
//
// State (saved): ::persistent.outposts.lords = { "<label>": { site = "<settlement name>", kind, turns, away } }; an entry
// below level 1 is a guest on his way to becoming the lord.

let U = require("ss63.util")
let R = require("ss63.outpost_rules")
let O = require("ss63.outposts")
let SV = require("ss63.service")

const CW = "commonwealth"
const AWAY_TURNS = 10
let TRAITS = { fortress = "CW_Lord_Fortress", village = "CW_Lord_Village", foundry = "CW_Lord_Foundry", inn = "CW_Lord_Inn",
    manor = "CW_Lord_Manor", monastery = "CW_Lord_Monastery", muster = "CW_Lord_Muster" }

function lords() {
    let st = O.S()
    if (!("lords" in st))
        st.lords <- {}
    return st.lords
}

// the outpost of ours he is in: { name, kind } or null
function homeOf(ch) {
    let s = ch.settlement
    let site = s?.owner?.name == CW ? O.siteOf(s) : null
    return site == null ? null : { name = s.name, kind = site.kind }
}

function setTrait(rec, kind, level) {
    let t = TRAITS[kind]
    if ((rec.traitLevel(t) ?? 0) == level)
        return
    if (level > 0)
        rec.addTrait(t, level)
    else
        rec.removeTrait(t)
}

function update() {
    let st = lords()
    let ours = {}        // the outposts we hold
    foreach (k in R.KINDS)
        foreach (s in O.held(k.id))
            ours[s.name] <- true
    let ensureLabel = require("ss63.labels").ensureLabel
    let men = {}         // label -> { rec, home }
    foreach (g in SV.generals()) {
        let l = ensureLabel(g.rec)
        if (l != "")
            men[l] <- { rec = g.rec, home = homeOf(g.ch) }
    }
    // those already counted: one more turn at home, or one more away
    let lorded = {}      // outpost -> true once it has a lord
    foreach (l, e in clone st) {
        let m = men?[l]
        let here = m?.home?.name == e.site
        if (here) {
            e.turns++
            e.away = 0
        }
        else
            e.away++
        if (m == null || !(e.site in ours) || (!here && (R.lordLevel(e.turns) == 0 || e.away > AWAY_TURNS))) {
            if (m != null)
                setTrait(m.rec, e.kind, 0)
            st.$rawdelete(l)
        }
        else if ((m.rec.traitLevel(TRAITS[e.kind]) ?? 0) > 0)
            lorded[e.site] <- true
    }
    // the longest guest of a place without a lord becomes its lord; the others stay guests at 2 turns
    let next = {}
    foreach (l, e in st)
        if (!(e.site in lorded) && R.lordLevel(e.turns) > 0) {
            let was = next?[e.site]
            if (was == null || SV.yearsOf(men[l].rec) > SV.yearsOf(men[was].rec) || (SV.yearsOf(men[l].rec) == SV.yearsOf(men[was].rec) && l < was))
                next[e.site] <- l
        }
    foreach (l, e in st) {
        let rec = men[l].rec
        let isLord = next?[e.site] == l || (rec.traitLevel(TRAITS[e.kind]) ?? 0) > 0
        if (isLord)
            setTrait(rec, e.kind, R.lordLevel(e.turns))
        else if (R.lordLevel(e.turns) > 0)
            e.turns = 2      // another man is lord here: he waits
    }
    // newcomers: this is their first turn
    foreach (l, m in men)
        if (!(l in st) && m.home != null)
            st[l] <- { site = m.home.name, kind = m.home.kind, turns = 1, away = 0 }
}

// the level of the lord who is in this outpost right now, 0 without one
function levelAt(s) {
    let st = lords()
    foreach (l, e in st)
        if (e.site == s.name && e.away == 0 && R.lordLevel(e.turns) > 0)
            return R.lordLevel(e.turns)
    return 0
}

return { update, levelAt, lords, TRAITS }
