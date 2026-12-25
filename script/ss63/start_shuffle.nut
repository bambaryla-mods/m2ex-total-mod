// Randomized AI starts, turn-0 side (2026-12-18). The front end (youneuoy_data/plugins/lua/start_shuffle.lua) may hand
// factions of one group each other's whole start holdings (start_shuffle_data.nut, from
// _session_tools/gen_start_shuffle.py). This module reads at newGameLoaded who holds which home and keeps the data
// that names a faction's start land in step:
//   - realm cores: a faction's core is the core of the home it took. Dominions (Commonwealth ranks) do NOT move: one
//     following its people would sit on another dominion's land (Yrch on Indie) and one conquest would count twice
//   - the faith of a home whose new holder believes otherwise (Angmar among the Northmen): the holder's faith takes the
//     share the old holder's had
//   - start garrisons: a town of a swapped home gets its holder's garrison units (castle_data.garrison), not the table's
// The draw is saved (::persistent.startShuffle.took), so a loaded save puts the same cores back; a campaign without a
// shuffle stores {} and changes nothing. CORE module, right after start_move.

let U = require("ss63.util")
let DATA = require("ss63.start_shuffle_data")
let R = require("ss63.realm_data")

function say(msg) {
    println($"ss63.start_shuffle: {msg}")
    error($"ss63.start_shuffle: {msg}\n")
}

// the generated tables, before any shuffle touched them
let DEF_CORES = {}
foreach (f, l in R.cores)
    DEF_CORES[f] <- clone l

function state() {
    return U.saved("startShuffle", { took = {}, read = false })
}

function settlementOf(prov) {
    let name = R.provinces?[prov]?.settlement
    return name == null ? null : ::game.campaign()?.settlementByName(name)
}

// province -> the faction whose default home it is
let HOME_OF = {}
foreach (f, provs in DATA.homes)
    foreach (p in provs)
        HOME_OF[p] <- f

function setCores(took) {
    let cores = {}
    foreach (f, l in DEF_CORES)
        if (!(f in took))
            cores[f] <- clone l
    foreach (f, h in took)
        if (h in DEF_CORES)
            cores[f] <- clone DEF_CORES[h]
    R.cores.clear()
    foreach (f, l in cores)
        R.cores[f] <- l
}

function reset() {
    R.cores.clear()
    foreach (f, l in DEF_CORES)
        R.cores[f] <- clone l
}

// who holds which default home: the holder of a home's capital
function readTook() {
    let took = {}
    foreach (g in DATA.groups)
        foreach (h in g.factions) {
            let s = settlementOf(DATA.homes[h][0])
            let f = s?.owner?.name
            if (f != null && f != h && g.factions.indexof(f) != null)
                took[f] <- h
        }
    return took
}

function fixFaiths(took) {
    local n = 0
    foreach (f, h in took) {
        let fr = U.factionNamed(f)?.religionId ?? -1
        let hr = U.factionNamed(h)?.religionId ?? -1
        if (fr < 0 || hr < 0 || fr == hr)
            continue
        foreach (p in DATA.homes[h]) {
            let s = settlementOf(p)
            if (s == null)
                continue
            let v = s.religion(hr)
            if (v > s.religion(fr)) {
                s.setReligion(fr, v)
                n++
            }
        }
    }
    return n
}

function onNew() {
    let st = state()
    st.took = readTook()
    st.read = true
    setCores(st.took)
    let parts = []
    foreach (f, h in st.took)
        parts.append($"{f}->{h}")
    parts.sort()
    local faiths = 0
    try {
        faiths = fixFaiths(st.took)
    }
    catch (e) {
        say($"faith fix failed: {e}")
    }
    say(parts.len() == 0 ? "no shuffle this campaign" : $"{parts.len()} homes swapped: {" ".join(parts)}; {faiths} faiths set")
}

// a start garrison for a town of a swapped home: its holder's own garrison units, as many as the table gives; null
// for every other town (start_garrisons.nut then uses its table)
function garrisonFor(name) {
    let took = state().took
    if (took.len() == 0)
        return null
    local prov = null
    foreach (p, v in R.provinces)
        if (v.settlement == name) {
            prov = p
            break
        }
    let h = prov == null ? null : HOME_OF?[prov]
    if (h == null)
        return null
    local holder = null
    foreach (f, hh in took)
        if (hh == h)
            holder = f
    if (holder == null)
        return null
    let list = require("ss63.castle_data").garrison?[holder]
    if (list == null || list.len() == 0)
        return null
    let entry = require("ss63.start_garrison_data")?[name]
    let n = entry == null ? 1 : (type(entry) == "array" ? entry.len() : 1)
    let out = []
    for (local i = 0; i < n; ++i)
        out.append(list[i % list.len()])
    return out
}

function took() {
    return clone state().took
}

// the faction holding `def`'s default home in this campaign (def itself without a shuffle or when it kept its home)
function holderOf(def) {
    foreach (f, h in state().took)
        if (h == def)
            return f
    return def
}

::events.on("newGameLoaded", function(...) {
    try {
        onNew()
    }
    catch (e) {
        say($"newGameLoaded failed: {e}")
    }
})
// a loaded save: the cores of its own draw
U.onMapReady("start_shuffle", function() {
    let st = state()
    if (st.read)
        setCores(st.took)
    else
        reset()
})
::events.on("unloadCampaign", @(...) reset())

return { garrisonFor, took, holderOf }
