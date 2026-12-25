// World portraits (CORE module, 2026-11-19; FEATURES_chronicle_story.md 7, idea 98).
//
// A portrait is what the Diplomatic map shows: every province in its holder's colour. It is taken at the player's turn
// start every PORTRAIT_EVERY turns, and on the great events (request(why): a coronation, the player taking an old
// capital), at most one a turn. The Chronicle's World page redraws it with map_overlays' own tint code.
// The owners are packed one character per province (index into fac + 33) in region_map_rects' sorted province order,
// so a portrait costs a few dozen persistent entries, not 608. Colours are copied: they can change later.
//
// State (saved): ::persistent.portraits = { last, want, list = [{ year, turn, why, n, owner, fac = [], col = [], war = [], ally = [], held }] }

let U = require("ss63.util")
let D = require("ss63.chronicle_data")

const CW = "commonwealth"

function say(msg) {
    error($"ss63.world_portrait: {msg}\n")
}

function S() {
    return U.saved("portraits", { last = -99, want = "", list = [] })
}

local order = null
function provinces() {
    if (order == null) {
        order = []
        foreach (name, _ in require("ss63.region_map_rects").provinces)
            order.append(name)
        order.sort()
    }
    return order
}

function colourOf(f) {
    try {
        let r = f.record
        if (r != null)
            return 0xFF000000 | (r.primaryRed << 16) | (r.primaryGreen << 8) | r.primaryBlue
    }
    catch (_e) {}
    return 0xFFFFFFFF
}

function take(why) {
    let c = ::game.campaign()
    let pl = ::game.localFaction()
    if (c == null || pl == null)
        return
    let st = S()
    let fac = []
    let col = []
    let idx = {}
    local owner = ""
    local held = 0
    foreach (p in provinces()) {
        let reg = ::stratMap.findRegion(p)
        let f = reg?.faction
        let name = f?.name ?? "slave"
        if (!(name in idx)) {
            idx[name] <- fac.len()
            fac.append(name)
            col.append(name == "slave" ? 0xFF8A8A8A : colourOf(f))
        }
        if (name == pl.name)
            held++
        owner += (idx[name] + 33).tochar()
    }
    let war = []
    let ally = []
    foreach (i, name in fac) {
        if (name == pl.name || name == "slave")
            continue
        let f = U.factionNamed(name)
        if (f == null)
            continue
        try {
            if (c.checkStance(::Enum.DiplomaticRelation.war, pl, f))
                war.append(i)
            else if (c.checkStance(::Enum.DiplomaticRelation.alliance, pl, f))
                ally.append(i)
        } catch (_e) {}
    }
    let year = c.year.tointeger()
    st.list.append({ year, turn = c.turnNumber, why, n = provinces().len(), owner, fac, col, war, ally, held, me = pl.name })
    while (st.list.len() > D.PORTRAIT_MAX)
        st.list.remove(1)   // the first portrait stays: the world as the Chronicle found it
    st.last = c.turnNumber
    st.want = ""
    require("ss63.annals").add("portrait", $"The World in CF {year}", $"The chroniclers drew the world as it stood in CF {year}: {held} provinces under our banners. (Chronicle, the World page.)")
    say($"portrait {year} ({why}): {fac.len()} holders")
}

function request(why) {
    S().want = why
}

::events.on("FactionTurnStart", function(p) {
    if (!U.mapUp() || p?.faction?.name != ::game.localFaction()?.name)
        return
    try {
        let st = S()
        let now = ::game.campaign().turnNumber
        if (st.last == now)
            return
        if (st.list.len() == 0)
            take("first")
        else if (st.want != "")
            take(st.want)
        else if (now - st.last >= D.PORTRAIT_EVERY)
            take("decade")
    }
    catch (e) {
        say($"portrait failed: {e}")
    }
})

// the owner of province name in portrait p, as { name, col }; null when the map has changed since
function holderIn(p, prov) {
    if (p.n != provinces().len())
        return null
    let i = provinces().indexof(prov)
    if (i == null)
        return null
    let k = p.owner[i] - 33
    return { name = p.fac[k], col = p.col[k] }
}

function indexMap() {
    let out = {}
    foreach (i, p in provinces())
        out[p] <- i
    return out
}

return { request, take, holderIn, indexMap, provinces, list = @() S().list }
