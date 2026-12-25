// The Chronicle (UI module, 2026-11-19; FEATURES_chronicle_story.md 3.6, 4.3, 5.1, 6.1, 7.1).
// A "Chronicle" button in map_overlays' button stack opens a two-page book over the map:
//   Annals  the campaign year by year (annals.nut), filters, paged two pages to a spread, [map] on placed entries
//   Reigns  the kings with their epithets and verdicts (reigns.nut), the current reign and its mood, the elections
//   World   the world portraits (world_portrait.nut), redrawn with map_overlays' Diplomatic tint, and the live map
//   Wars    the wars being fought now and the dead of each side (war_ledger.nut)
//   Free World  the regions that are wholly ours, on the map (free_world.nut, 2026-12-25)
//   Oaths   the king's oath and those before it (kings_oath.nut), last wishes open, kept and broken (last_wishes.nut)
//   Sejm    while the Election Sejm sits: the candidates, their votes and chances, and backing one
// Underlined names (living generals, towns we know) open the game's own scroll; the book closes for it and comes back after.
// The book opens by itself on the Sejm page once per voting session. Text is word-wrapped here (ROBJ_TEXT does not wrap).

let { sw, sh, flex } = require("daRg")
let { min, max } = require("math")
let Behaviors = require("daRg.behaviors")
let { Watched } = require("frp")
let ui = require("game.ui")
let { px, makeTxt, makeBtn } = require("ss63.ui_kit")
let K = require("ss63.scroll_links")
let D = require("ss63.chronicle_data")

const CW = "commonwealth"
let PARCH = 0xFFE6D7B0
let PARCH_DARK = 0xFFD8C69A
let INK = 0xFF2A2018
let FADED = 0xFF6A5E52
let RUBRIC = 0xFF8E2A1E
let GOLD = 0xFFB89A5A
let GOOD = 0xFF2E6A2A
let BAD = 0xFF8E2A1E

const BODY = 14
let LINE_H = px(19)
let BW = min(px(1500), sw(100) - px(40))
let BH = min(px(900), sh(100) - px(120))
let PAD = px(18)
let PAGE_W = (BW - PAD * 3) / 2
let HEAD_H = px(46)
let FOOT_H = px(42)
let PAGE_H = BH - HEAD_H - FOOT_H - PAD * 2
let CPL = max(30, (PAGE_W / (px(BODY) * 0.56)).tointeger())

let visible = Watched(false)
let bookOn = Watched(false)
let rev = Watched(0)
let unread = Watched(0)
let sejm = Watched(false)
local tab = "annals"
local filter = "all"
local spread = 0
local pages = []
local reignSel = -1
local worldSel = -1
local warPage = 0
local message = ""
local frame = 0
local seenVersion = -1
local shownSession = -1
let wrapCache = {}
local tintCache = { key = null, tint = null }

function bump() {
    rev.set(rev.get() + 1)
}

function say(msg) {
    error($"ss63.chronicle_book: {msg}\n")
}

let ink = makeTxt(BODY)
let inkS = makeTxt(12)
let inkL = makeTxt(17)
let inkXL = makeTxt(22)
let btnTxt = makeTxt(13)
let btn = makeBtn(btnTxt)
function I(fn, str, color = null) {
    return fn(str, { color = color ?? INK, fontFxColor = 0x00000000 })
}

let aside = K.stepAside(function() {
    bookOn.set(true)
    bump()
})
let linkOf = { [ink] = K.makeLink(ink), [inkS] = K.makeLink(inkS), [inkL] = K.makeLink(inkL) }

function toScroll(fn, id) {
    let err = fn(id)
    if (err != null) {
        say(err)
        return
    }
    bookOn.set(false)
    aside.start()
}

// the same text, as a link when the general lives / the town is known
function linked(fn, str, open, id, color = null) {
    return linkOf[fn](str, @() toScroll(open, id), { color = color ?? INK, hover = RUBRIC, fx = false })
}
function man(fn, str, label, color = null) {
    return K.general(label) != null ? linked(fn, str, K.openGeneral, label, color) : I(fn, str, color)
}
function town(fn, str, name, color = null) {
    return K.townNamed(name) != null ? linked(fn, str, K.openTown, name, color) : I(fn, str, color)
}

// --- wrapping -------------------------------------------------------------------------------------------------
function wrap(text, cpl) {
    let lines = []
    local line = ""
    local rest = text
    while (rest.len() > 0) {
        let at = rest.indexof(" ")
        let word = at == null ? rest : rest.slice(0, at)
        rest = at == null ? "" : rest.slice(at + 1)
        if (word == "")
            continue
        if (line == "")
            line = word
        else if (line.len() + 1 + word.len() <= cpl)
            line = line + " " + word
        else {
            lines.append(line)
            line = word
        }
    }
    if (line != "")
        lines.append(line)
    return lines
}

// a letter's paragraphs: a blank line between two of them
function wrapBody(body) {
    let out = []
    local rest = body
    while (true) {
        let at = rest.indexof("\n")
        let part = at == null ? rest : rest.slice(0, at)
        if (part == "")
            out.append(" ")
        else
            out.extend(wrap(part, CPL))
        if (at == null)
            return out
        rest = rest.slice(at + 1)
    }
}

function bodyLines(row) {
    if (!(row.n in wrapCache))
        wrapCache[row.n] <- wrapBody(row.body)
    return wrapCache[row.n]
}

// --- annals paging --------------------------------------------------------------------------------------------
function inFilter(row) {
    return filter == "all" || (D.KINDS?[row.kind]?.grp ?? "world") == filter
}

function paginate() {
    let per = max(6, (PAGE_H - px(34)) / LINE_H)   // the filter strip takes the top of the pages
    let out = []
    local cur = []
    local used = 0
    foreach (row in require("ss63.annals").rows()) {
        if (!inFilter(row))
            continue
        let need = 2 + bodyLines(row).len()   // the title line, the body, and the gap after it
        if (used + need > per && cur.len() > 0) {
            out.append(cur)
            cur = []
            used = 0
        }
        cur.append(row)
        used += need
    }
    if (cur.len() > 0)
        out.append(cur)
    return out
}

function lastSpread() {
    return pages.len() > 0 ? (pages.len() - 1) / 2 : 0
}

function jump(x, y) {
    try { ::stratMap.jumpCamera(x, y) } catch (e) { say($"jump failed: {e}") }
    bookOn.set(false)
}

function entryView(row) {
    let g = K.general(row?.d?.g)
    let s = K.townAt(row.x, row.y)
    let kids = [{
        size = [flex(), SIZE_TO_CONTENT]
        flow = FLOW_HORIZONTAL
        gap = px(8)
        valign = ALIGN_CENTER
        children = [
            I(inkS, $"CF {row.year}", RUBRIC),
            I(ink, row.title.toupper(), INK),
            { size = [flex(), 0] },
            g != null ? man(inkS, g.record.displayName ?? "our general", row.d.g, FADED) : null,
            s != null ? town(inkS, require("ss63.annals").cityName(s), s.name, FADED) : null,
            row.x >= 0 ? btn("map", @() jump(row.x, row.y)) : null
        ]
    }]
    foreach (l in bodyLines(row))
        kids.append(I(ink, l, 0xFF3A2E22))
    return { size = [flex(), SIZE_TO_CONTENT], flow = FLOW_VERTICAL, gap = px(1), children = kids }
}

function pageView(list, footer) {
    return {
        size = [PAGE_W, flex()]
        flow = FLOW_VERTICAL
        gap = px(10)
        clipChildren = true
        children = (list ?? []).map(entryView)
    }
}

function filterStrip() {
    let kids = []
    foreach (f in D.FILTERS) {
        let id = f[0]
        kids.append(btn((filter == id ? "> " : "") + f[1], function() {
            filter = id
            pages = paginate()
            spread = lastSpread()
            bump()
        }))
    }
    return { flow = FLOW_HORIZONTAL, gap = px(6), children = kids }
}

function annalsBody() {
    let a = spread * 2
    return {
        size = flex()
        flow = FLOW_VERTICAL
        gap = px(8)
        children = [
            filterStrip(),
            {
                size = flex()
                flow = FLOW_HORIZONTAL
                gap = PAD
                children = [
                    pageView(pages?[a], null),
                    { size = [px(1), flex()], rendObj = ROBJ_SOLID, color = GOLD },
                    pageView(pages?[a + 1], null)
                ]
            }
        ]
    }
}

function annalsFoot() {
    let n = pages.len()
    let a = spread * 2
    let reign = require("ss63.reigns").view().cur
    return [
        btn("<< First", function() { spread = 0; bump() }, { enabled = spread > 0 }),
        btn("< Prev", function() { spread = max(0, spread - 1); bump() }, { enabled = spread > 0 }),
        I(inkS, n == 0 ? "the book is empty" : $"folios {a + 1}-{min(n, a + 2)} of {n}", FADED),
        btn("Next >", function() { spread = min(lastSpread(), spread + 1); bump() }, { enabled = spread < lastSpread() }),
        btn("Last >>", function() { spread = lastSpread(); bump() }, { enabled = spread < lastSpread() }),
        { size = [flex(), 0] },
        reign != null ? I(inkS, $"Reign of {reign.name} (CF {reign.y0}-)", FADED) : null
    ]
}

// --- the King's Oath (2026-12-25) ---------------------------------------------------------------------------------------
let oathRules = require("ss63.kings_oath_rules")
let RESULT = { kept = ["KEPT", "He kept it.", GOOD], broken = ["BROKEN", "He broke it.", BAD], ["void"] = ["-", "He did not live to prove it.", FADED] }
function oathState(o) {
    return o.result == "" ? require("ss63.kings_oath").progress(o) : o.result
}

// --- reigns ----------------------------------------------------------------------------------------------------
let STARS = { glorious = "*****", good = "****", middling = "***", troubled = "**", disastrous = "*" }

function partLines(e) {
    let s = e.stats
    let A = require("ss63.annals")
    let text = {
        land = $"{e.prov0} -> {e.prov1} cities ({s.gained} taken, {s.lostP} lost)"
        crown = e.realm0 != e.realm1 ? $"{e.realm0} -> {e.realm1}" : "no change of rank"
        war = $"{s.won} won, {s.lostB} lost, {s.crushW} crushing"
        blood = $"{A.thousands(s.men)} men lost"
        realm = $"people {e.pct >= 0 ? "+" : ""}{e.pct}%"
        disgrace = s.capLost + s.realmLost > 0 ? $"{s.capLost} first city lost, {s.realmLost} realm regions lost" : "none"
        honour = $"{s.kept} wishes kept, {s.broken} broken" + (e?.oath == null ? "" : $"; his oath {e.oath.result == "void" ? "untested" : e.oath.result}")
    }
    let rows = []
    foreach (p in D.PARTS) {
        let v = e.parts?[p[0]] ?? 0
        rows.append({
            size = [flex(), SIZE_TO_CONTENT]
            flow = FLOW_HORIZONTAL
            children = [
                I(ink, p[1], INK).__update({ size = [px(110), SIZE_TO_CONTENT] }),
                I(ink, text[p[0]], FADED),
                { size = [flex(), 0] },
                I(ink, v > 0 ? $"+{v}" : $"{v}", v > 0 ? GOOD : v < 0 ? BAD : FADED)
            ]
        })
    }
    return rows
}

// the King's Legion of that king (legions.nut, 2026-12-03): its fate once it went home, or its service while it serves
function legionLines(label) {
    let st = ::persistent?.legions
    if (st == null || label == null)
        return []
    let f = st?.fates?[label]
    if (f != null)
        return [$"His legion ({f.wins} won, {f.losses} lost): {f.line}."]
    foreach (L in st?.active ?? [])
        if (L.king == label) {
            local n = 0
            foreach (s in L.stacks)
                n += s.units.len()
            let left = L.raised + 20 - (::game.campaign()?.turnNumber ?? 0)
            return [$"His legion serves: {n} maniples, {L.wins} won and {L.losses} lost, home in {left} {left == 1 ? "year" : "years"}."]
        }
    return []
}

function reignsBody() {
    let R = require("ss63.reigns")
    let v = R.view()
    let left = [I(inkL, "THE KINGS OF THE COMMONWEALTH", RUBRIC)]
    foreach (i, e in v.past) {
        let idx = i
        left.append(btn($"{e.name} {e.epithet}   CF {e.y0}-{e.y1}   {STARS?[e.tier] ?? ""}", function() { reignSel = idx; bump() }))
    }
    if (v.cur != null)
        left.append(btn($"> {v.cur.name} (reigning)   CF {v.cur.y0}-", function() { reignSel = -1; bump() }))
    if (v.pending != null)
        left.append(btn("The Sejm is sitting: open the Election", function() { tab = "sejm"; bump() }))
    left.append({ size = [0, px(10)] })
    left.append(I(inkL, "ELECTIONS", RUBRIC))
    if (v.elections.len() == 0)
        left.append(I(ink, "No king has been elected yet.", FADED))
    foreach (el in v.elections) {
        let lbl = el.school != "" ? require("ss63.schools").SCHOOLS?[el.school]?.label ?? el.school : ""
        let adj = require("ss63.peoples").adjOf(el?.nation ?? "")
        left.append(I(ink, el.by == "vote" ? $"CF {el.year}  {el.name}, {el.pct}% ({adj != "" ? $"{adj}, " : ""}{lbl})" : $"CF {el.year}  {el.name}, by acclamation", INK))
    }
    let right = []
    if (reignSel >= 0 && reignSel < v.past.len()) {
        let e = v.past[reignSel]
        right.append(I(inkL, D.VERDICT_T.toupper(), RUBRIC))
        right.append(I(ink, $"{e.name}, called {e.epithet}", INK))
        right.append(I(ink, $"CF {e.y0} to {e.y1} ({max(1, e.y1 - e.y0)} years){e?.elected != null ? $", elected with {e.elected.pct}%" : ""}", FADED))
        if (e?.oath != null)
            right.append(I(ink, $"He swore {oathRules.clause(e.oath)}. {RESULT[e.oath.result][1]}", RESULT[e.oath.result][2]))
        right.append({ size = [0, px(8)] })
        right.extend(partLines(e))
        right.append({ size = [0, px(8)] })
        right.append(I(ink, $"{e.tierName.toupper()} ({e.score}). His successor inherited a {D.MOOD_NAME[e.tier]} realm:", INK))
        foreach (l in wrap(D.MOOD_TEXT[e.tier] + ".", CPL))
            right.append(I(ink, l, FADED))
        foreach (para in legionLines(e.label)) {
            right.append({ size = [0, px(8)] })
            right.append(I(inkL, "THE LEGION", RUBRIC))
            foreach (l in wrap(para, CPL))
                right.append(I(ink, l, FADED))
        }
    }
    else if (v.cur != null) {
        right.append(I(inkL, "THE REIGN NOW", RUBRIC))
        right.append({ flow = FLOW_HORIZONTAL, children = [man(ink, v.cur.name, v.cur.label), I(ink, $", since CF {v.cur.y0}", INK)] })
        if (v.pending != null)
            right.append(I(ink, "The throne is empty: the Sejm is choosing a king.", BAD))
        let o = require("ss63.kings_oath").view().cur
        if (o != null)
            right.append(I(ink, $"He swore {oathRules.clause(o)}: {oathState(o)}.", o.result == "" ? INK : RESULT[o.result][2]))
        let m = v.mood
        if (m.tier != "") {
            let left_ = max(0, m.until - v.turn)
            right.append({ size = [0, px(8)] })
            right.append(I(ink, $"The realm is {D.MOOD_NAME[m.tier]}{m.half ? " (by half: a new broom)" : ""}, for {left_} more years:", INK))
            foreach (l in wrap((m.half ? (D?.MOOD_HALF?[m.tier] ?? D.MOOD_TEXT[m.tier]) : D.MOOD_TEXT[m.tier]) + ".", CPL))
                right.append(I(ink, l, FADED))
        }
        foreach (para in legionLines(v.cur.label)) {
            right.append({ size = [0, px(8)] })
            right.append(I(inkL, "THE LEGION", RUBRIC))
            foreach (l in wrap(para, CPL))
                right.append(I(ink, l, FADED))
        }
        right.append({ size = [0, px(8)] })
        foreach (l in wrap("When this king dies, the Chronicle will judge his reign: the land won and lost, the realm's rank, the battles, the men lost, the people, and the oath and last wishes kept. The verdict sets his successor's mood for 10 years.", CPL))
            right.append(I(ink, l, FADED))
    }
    return {
        size = flex()
        flow = FLOW_HORIZONTAL
        gap = PAD
        children = [
            { size = [PAGE_W, flex()], flow = FLOW_VERTICAL, gap = px(4), clipChildren = true, children = left },
            { size = [px(1), flex()], rendObj = ROBJ_SOLID, color = GOLD },
            { size = [PAGE_W, flex()], flow = FLOW_VERTICAL, gap = px(3), clipChildren = true, children = right }
        ]
    }
}

// --- world ------------------------------------------------------------------------------------------------------
let MAP_H = PAGE_H - px(70)
local MAP_W = BW - PAD * 2
function mapSize() {
    let mo = require("ss63.map_overlays")
    let w = min(MAP_W, MAP_H * mo.MAP_TILES_W / mo.MAP_TILES_H)
    return [w, w * mo.MAP_TILES_H / mo.MAP_TILES_W]
}

local worldZoom = null       // the page's own zoom (map_zoom.nut), made with the first World page
function zoomOf(mo) {
    if (worldZoom == null)
        worldZoom = require("ss63.map_zoom").make({ tilesW = mo.MAP_TILES_W, tilesH = mo.MAP_TILES_H, sea = mo.SEA_FILL, bg = mo.mapBg, lines = mo.mapLines })
    return worldZoom
}

function worldBody() {
    let mo = require("ss63.map_overlays")
    let WP = require("ss63.world_portrait")
    let VO = require("ss63.letters_voice")
    let list = WP.list()
    let live = worldSel < 0 || worldSel >= list.len()
    let p = live ? null : list[worldSel]
    let key = live ? $"live:{::game.campaign()?.turnNumber}" : $"p:{p.turn}:{p.year}"
    let size = mapSize()
    if (tintCache.key != key) {
        local fn
        if (live)
            fn = function(_n, reg) {
                let f = reg.faction
                return f == null || f.name == "slave" ? 0xFF8A8A8A : mo.factionColour(f)
            }
        else {
            let idx = WP.indexMap()
            let pp = p
            fn = function(n, _reg) {
                let i = idx?[n]
                if (i == null || pp.n != WP.provinces().len())
                    return null
                return pp.col[pp.owner[i] - 33]
            }
        }
        tintCache = { key, tint = mo.tintOf(fn) }
    }
    // legend and summary
    let counts = {}
    local year = 0
    local war = []
    local ally = []
    local me = ::game.localFaction()?.name ?? CW
    if (live) {
        year = (::game.campaign()?.year ?? 0).tointeger()
        let n = ::stratMap.regionCount()
        for (local i = 0; i < n; ++i) {
            let reg = ::stratMap.region(i)
            if (reg == null || reg.isSea || reg.settlement == null)
                continue
            let nm = reg.faction?.name ?? "slave"
            counts[nm] <- (counts?[nm] ?? 0) + 1
        }
    }
    else {
        year = p.year
        foreach (i, _ in WP.provinces()) {
            if (i >= p.owner.len())
                break
            let nm = p.fac[p.owner[i] - 33]
            counts[nm] <- (counts?[nm] ?? 0) + 1
        }
        war = p.war.map(@(i) VO.short(p.fac[i]))
        ally = p.ally.map(@(i) VO.short(p.fac[i]))
        me = p?.me ?? me
    }
    let ranked = []
    foreach (nm, c in counts)
        ranked.append([nm, c])
    ranked.sort(@(a, b) b[1] <=> a[1])
    let keys = []
    foreach (r in ranked.slice(0, min(12, ranked.len()))) {
        local colour = 0xFF8A8A8A
        if (live) {
            let f = r[0] == "slave" ? null : require("ss63.util").factionNamed(r[0])
            colour = f != null ? mo.factionColour(f) : 0xFF8A8A8A
        }
        else
            colour = p.col[p.fac.indexof(r[0]) ?? 0]
        keys.append({
            flow = FLOW_HORIZONTAL
            gap = px(4)
            valign = ALIGN_CENTER
            children = [
                { size = [px(14), px(14)], rendObj = ROBJ_SOLID, color = colour },
                I(inkS, $"{VO.short(r[0])} {r[1]}", INK)
            ]
        })
    }
    let mine = counts?[me] ?? 0
    local summary = $"CF {year}. {VO.short(me)} holds {mine} provinces"
    if (war.len() > 0)
        summary += "; at war with " + ", ".join(war)
    if (ally.len() > 0)
        summary += "; allied with " + ", ".join(ally)
    summary += "."
    let label = live ? "The world now" : $"The world in CF {p.year} ({p.why == "decade" ? "every ten years" : p.why == "crown" ? "a coronation" : p.why == "capital" ? "an old capital taken" : "the Chronicle begins"})"
    let changed = !live && p.n != WP.provinces().len()
    return {
        size = flex()
        flow = FLOW_VERTICAL
        gap = px(6)
        halign = ALIGN_CENTER
        children = [
            {
                size = [flex(), SIZE_TO_CONTENT]
                flow = FLOW_HORIZONTAL
                gap = px(8)
                valign = ALIGN_CENTER
                children = [
                    I(inkL, label.toupper(), RUBRIC),
                    { size = [flex(), 0] },
                    btn("< Earlier", function() { worldSel = (worldSel < 0 ? list.len() : worldSel) - 1; if (worldSel < 0) worldSel = 0; bump() }, { enabled = list.len() > 0 && worldSel != 0 }),
                    btn("Later >", function() { worldSel = worldSel < 0 ? -1 : worldSel + 1; if (worldSel >= list.len()) worldSel = -1; bump() }, { enabled = worldSel >= 0 }),
                    btn("Now", function() { worldSel = -1; bump() }, { enabled = worldSel >= 0 })
                ]
            },
            changed ? I(ink, "The map has changed since this portrait was drawn.", BAD) : zoomOf(mo).element(size, tintCache.tint),
            I(ink, summary, INK),
            // two rows: twelve names in one ran over the edge of the book
            { size = [flex(), SIZE_TO_CONTENT], flow = FLOW_HORIZONTAL, gap = px(12), halign = ALIGN_CENTER, children = keys.slice(0, min(6, keys.len())) },
            { size = [flex(), SIZE_TO_CONTENT], flow = FLOW_HORIZONTAL, gap = px(12), halign = ALIGN_CENTER, children = keys.slice(min(6, keys.len())) }
        ]
    }
}

// --- the free world (2026-12-25) ---------------------------------------------------------------------------------------
function freeBody() {
    let mo = require("ss63.map_overlays")
    let F = require("ss63.free_world")
    let v = F.view()
    local mine = 0
    foreach (_id, n in v.held)
        mine += n
    let key = $"free:{::game.campaign()?.turnNumber}:{mine}:{v.free}"
    if (tintCache.key != key)
        tintCache = { key, tint = mo.tintOf(F.colours(v.held)) }
    let SIDE = px(330)
    let full = mapSize()
    let w = min(full[0], MAP_W - SIDE - PAD)
    let swatch = @(colour, str) { flow = FLOW_HORIZONTAL, gap = px(4), valign = ALIGN_CENTER,
        children = [{ size = [px(14), px(14)], rendObj = ROBJ_BOX, fillColor = colour, borderColor = INK, borderWidth = px(1) }, I(inkS, str, INK)] }
    let side = [I(inkL, "PARTS OF THE WORLD", RUBRIC)]
    foreach (p in v.parts)
        side.append({ size = [SIDE, SIZE_TO_CONTENT], flow = FLOW_HORIZONTAL,
            children = [I(ink, p.name, INK), { size = [flex(), 0] }, I(ink, $"{p.free} of {p.total}", p.free == p.total ? GOOD : FADED)] })
    side.append({ size = [0, px(12)] })
    side.append(I(inkL, "NEAREST TO FREEDOM", RUBRIC))
    if (v.near.len() == 0)
        side.append(I(ink, "We hold no part of an unfree region.", FADED))
    foreach (e in v.near) {
        side.append(I(ink, e.name, INK))
        let kids = [I(inkS, "still lacks", FADED)]
        foreach (t in e.towns.slice(0, min(2, e.towns.len())))
            kids.append(town(inkS, t.shown, t.name, FADED))
        if (e.towns.len() > 2)
            kids.append(I(inkS, $"and {e.towns.len() - 2} more", FADED))
        side.append({ size = [SIDE, SIZE_TO_CONTENT], flow = FLOW_HORIZONTAL, gap = px(6), clipChildren = true, children = kids })
    }
    return {
        size = flex()
        flow = FLOW_VERTICAL
        gap = px(8)
        children = [
            {
                size = [flex(), SIZE_TO_CONTENT]
                flow = FLOW_HORIZONTAL
                gap = px(16)
                valign = ALIGN_CENTER
                children = [
                    I(inkL, v.done >= 0 ? "THE WORLD WAS SET FREE" : "THE FREE WORLD", RUBRIC),
                    I(ink, $"{v.free} of {v.total} regions are free", INK),
                    { size = [flex(), 0] },
                    swatch(F.FREE, "free: every province ours"), swatch(F.PART, "partly ours"), swatch(F.DARK, "not free")
                ]
            },
            { size = flex(), flow = FLOW_HORIZONTAL, gap = PAD, children = [
                zoomOf(mo).element([w, w * full[1] / full[0]], tintCache.tint),
                { size = [SIDE, flex()], flow = FLOW_VERTICAL, gap = px(4), clipChildren = true, children = side }
            ] }
        ]
    }
}

// --- wars -------------------------------------------------------------------------------------------------------
// the left page our own wars, the right page everybody else's; both turn together
let WARS_A_PAGE = max(5, (PAGE_H - px(110)) / px(24))
local warPages = 1
function warRow(r) {
    let VO = require("ss63.letters_voice")
    let A = require("ss63.annals")
    let wide = PAGE_W - PAD      // the two pages and the line between them take a little more than the book has
    let half = (wide - px(200)) / 2
    let name = @(n) n == CW ? "The Commonwealth" : VO.short(n)
    return {
        size = [wide, px(20)]
        flow = FLOW_HORIZONTAL
        children = [
            { size = [half, SIZE_TO_CONTENT], clipChildren = true, children = I(ink, name(r.a), INK) },
            I(ink, A.thousands(r.da), RUBRIC).__update({ size = [px(90), SIZE_TO_CONTENT], halign = ALIGN_RIGHT }),
            I(ink, "-", FADED).__update({ size = [px(20), SIZE_TO_CONTENT], halign = ALIGN_CENTER }),
            I(ink, A.thousands(r.db), RUBRIC).__update({ size = [px(90), SIZE_TO_CONTENT] }),
            { size = [half, SIZE_TO_CONTENT], clipChildren = true, halign = ALIGN_RIGHT, children = I(ink, name(r.b), INK) }
        ]
    }
}

function warList(title, rows, empty) {
    let kids = [I(inkL, title, RUBRIC)]
    if (rows.len() == 0)
        kids.append(I(ink, empty, FADED))
    let at = warPage * WARS_A_PAGE
    if (at < rows.len())
        foreach (r in rows.slice(at, min(rows.len(), at + WARS_A_PAGE)))
            kids.append(warRow(r))
    return { size = [PAGE_W, flex()], flow = FLOW_VERTICAL, gap = px(4), clipChildren = true, children = kids }
}

function warsBody() {
    let v = require("ss63.war_ledger").view()
    warPages = max(1, (max(v.ours.len(), v.others.len()) + WARS_A_PAGE - 1) / WARS_A_PAGE)
    warPage = min(warPage, warPages - 1)
    return {
        size = flex()
        flow = FLOW_VERTICAL
        gap = px(8)
        children = [
            {
                size = flex()
                flow = FLOW_HORIZONTAL
                gap = PAD
                children = [
                    warList("OUR WARS", v.ours, "We are at peace with the whole world."),
                    { size = [px(1), flex()], rendObj = ROBJ_SOLID, color = GOLD },
                    warList("THE WARS OF THE WORLD", v.others, "No blood has been counted in other wars yet.")
                ]
            },
            I(inkS, $"The dead of every battle since CF {v.since}, each side's beside its name. A war that ends leaves the ledger.", FADED)
        ]
    }
}

function warsFoot() {
    if (warPages < 2)
        return []
    return [
        btn("< Prev", function() { warPage = max(0, warPage - 1); bump() }, { enabled = warPage > 0 }),
        I(inkS, $"page {warPage + 1} of {warPages}", FADED),
        btn("Next >", function() { warPage = min(warPages - 1, warPage + 1); bump() }, { enabled = warPage + 1 < warPages })
    ]
}

// --- oaths ------------------------------------------------------------------------------------------------------
// the town of a wish that names one (take: that town; hold: the first town of the region)
function wishTown(w) {
    let s = w.kind == "take" ? K.townNamed(w.target) : w.kind == "hold" ? K.townAt(w.x, w.y) : null
    return s == null ? null : town(ink, require("ss63.annals").cityName(s), s.name, FADED)
}

function oathsBody() {
    let W = require("ss63.last_wishes")
    let v = W.view()
    let KO = require("ss63.kings_oath").view()
    let rows = [I(inkL, "THE KING'S OATH", RUBRIC)]
    let line = @(mark, colour, who, what, end) {
        size = [flex(), SIZE_TO_CONTENT]
        flow = FLOW_HORIZONTAL
        gap = px(10)
        children = [
            I(ink, mark, colour).__update({ size = [px(70), SIZE_TO_CONTENT] }),
            { size = [px(420), SIZE_TO_CONTENT], children = who },
            I(ink, what, INK),
            { size = [flex(), 0] },
            I(ink, end, FADED)
        ]
    }
    if (KO.cur != null) {
        let o = KO.cur
        rows.append(line(o.result == "" ? "SWORN" : RESULT[o.result][0], o.result == "" ? RUBRIC : RESULT[o.result][2],
            man(ink, $"{o.kingName} (CF {o.year})", o.king), oathRules.clause(o), oathState(o)))
        if (o.result == "")
            rows.append(I(inkS, $"{oathRules.terms(o)}", FADED))
    }
    else
        rows.append(I(ink, sejm.get() ? "The Sejm is choosing a king: every man who stands has said what he will swear."
            : "This king has sworn nothing. A king the Sejm elects swears an oath at his crowning.", FADED))
    if (KO.owed > 0)
        rows.append(I(ink, "The Oathkeepers are on the road and will gather at the first of our towns with room for them.", FADED))
    for (local i = KO.past.len() - 1; i >= max(0, KO.past.len() - 6); --i) {
        let o = KO.past[i]
        rows.append(line(RESULT[o.result][0], RESULT[o.result][2], I(ink, $"{o.kingName} (CF {o.year}-{o.ended})", INK), oathRules.clause(o), ""))
    }
    foreach (l in wrap($"A kept oath brings twenty companies of Oathkeepers and {D.OATH_SCORE} points on the king's verdict; a broken one takes {D.OATH_SCORE} away.", CPL * 2))
        rows.append(I(ink, l, FADED))
    rows.append({ size = [0, px(10)] })
    if (::game.localFaction()?.name != CW)
        rows.clear()            // only the Commonwealth's kings are elected
    rows.append(I(inkL, "LAST WISHES", RUBRIC))
    if (v.open.len() == 0 && v.done.len() == 0)
        rows.append(I(ink, "No great general has left a last wish yet.", FADED))
    foreach (w in v.open) {
        let ww = w
        rows.append({
            size = [flex(), SIZE_TO_CONTENT]
            flow = FLOW_HORIZONTAL
            gap = px(10)
            valign = ALIGN_CENTER
            children = [
                I(ink, "OPEN", RUBRIC).__update({ size = [px(70), SIZE_TO_CONTENT] }),
                I(ink, $"{w.name} (CF {w.year})", INK).__update({ size = [px(420), SIZE_TO_CONTENT] }),
                I(ink, "\"" + W.clauseOf(w) + "\"", INK),
                { size = [flex(), 0] },
                I(ink, $"{max(0, w.due - v.turn)} years left", FADED),
                wishTown(ww),
                ww.x >= 0 ? btn("map", @() jump(ww.x, ww.y)) : null
            ]
        })
    }
    for (local i = v.done.len() - 1; i >= 0 && rows.len() < 30; --i) {
        let w = v.done[i]
        rows.append({
            size = [flex(), SIZE_TO_CONTENT]
            flow = FLOW_HORIZONTAL
            gap = px(10)
            children = [
                I(ink, w.result == "kept" ? "KEPT" : "BROKEN", w.result == "kept" ? GOOD : BAD).__update({ size = [px(70), SIZE_TO_CONTENT] }),
                I(ink, $"{w.name} (CF {w.year})", INK).__update({ size = [px(420), SIZE_TO_CONTENT] }),
                I(ink, "\"" + W.clauseOf(w) + "\"", FADED)
            ]
        })
    }
    rows.append({ size = [0, px(10)] })
    foreach (l in wrap($"A kept wish: {D.WISH_GOLD_MIN} gold or more from his estate, +1 order in every town for {D.HONOUR_TURNS} years, and his school's goodwill at the next Sejm. A broken one costs that goodwill. Both are weighed in the king's verdict.", CPL * 2))
        rows.append(I(ink, l, FADED))
    return { size = flex(), flow = FLOW_VERTICAL, gap = px(5), clipChildren = true, children = rows }
}

// --- the Election Sejm -----------------------------------------------------------------------------------------------
function sejmBody() {
    let R = require("ss63.reigns")
    let v = R.view()
    let p = v.pending
    if (p == null)
        return I(ink, "The Sejm is not sitting.", FADED)
    let Sc = require("ss63.schools")
    let regent = ::game.campaign().findCharacterByLabel(p.regent)
    local maxV = 1
    foreach (c in v.cands)
        maxV = max(maxV, c.votes)
    let BAR = px(300)
    let rows = [
        I(inkXL, $"THE ELECTION SEJM OF CF {(::game.campaign()?.year ?? 0).tointeger()}", RUBRIC),
        {
            flow = FLOW_HORIZONTAL
            children = [
                I(ink, $"Session {min(p.session, D.SESSIONS)} of {D.SESSIONS}. {v.voted} provinces have voted. Regent: ", INK),
                man(ink, regent == null ? "?" : $"{regent.displayFirstName ?? ""} {regent.displayLastName ?? ""}", p.regent)
            ]
        },
        { size = [0, px(8)] }
    ]
    foreach (x in v.cands) {
        let c = x.c
        let seat = x.seat
        let extra = (x.backs > 0 ? $" +{x.backs} backed" : "") + (x.goodwill != 0 ? $" {x.goodwill > 0 ? "+" : ""}{x.goodwill} goodwill" : "")
        rows.append({
            size = [flex(), SIZE_TO_CONTENT]
            flow = FLOW_HORIZONTAL
            gap = px(12)
            valign = ALIGN_CENTER
            children = [
                {
                    size = [px(520), SIZE_TO_CONTENT]
                    flow = FLOW_VERTICAL
                    children = [
                        man(ink, $"{c.name}, {c.age}", c.label),
                        I(inkS, c.origin, FADED),
                        I(ink, $"Swears {oathRules.clause(x.oath)}", RUBRIC),
                        x.oath != null ? I(inkS, oathRules.terms(x.oath), FADED) : null
                    ]
                },
                {
                    size = [px(130), SIZE_TO_CONTENT]
                    flow = FLOW_VERTICAL
                    children = [
                        I(ink, Sc.SCHOOLS[c.school].label, INK),
                        c?.nation != null ? I(inkS, require("ss63.peoples").adjOf(c.nation), RUBRIC) : null
                    ]
                },
                { size = [BAR, px(16)], rendObj = ROBJ_SOLID, color = PARCH_DARK, children = { size = [max(px(2), BAR * x.votes / maxV), px(16)], rendObj = ROBJ_SOLID, color = RUBRIC } },
                I(ink, $"{x.cast}{extra}", INK).__update({ size = [px(200), SIZE_TO_CONTENT] }),
                I(inkL, $"{x.share}%", INK).__update({ size = [px(70), SIZE_TO_CONTENT] }),
                btn(v.nextCost > 0 ? $"Back him: {v.nextCost}" : "No more backing", function() {
                    message = R.back(seat) ?? ""
                    bump()
                }, { enabled = v.nextCost > 0 })
            ]
        })
    }
    rows.append({ size = [0, px(10)] })
    // where a king brought from abroad is crowned: cycle through our towns, or take the town selected on the map
    let seats = R.crownSeats()
    let at = R.crownAt()
    if (seats.len() > 0 && at != null) {
        local i = 0
        foreach (k, s in seats)
            if (s.name == at.name)
                i = k
        let pick = function(name) {
            message = R.setCrownAt(name) ?? ""
            bump()
        }
        rows.append({
            size = [flex(), SIZE_TO_CONTENT]
            flow = FLOW_HORIZONTAL
            gap = px(12)
            valign = ALIGN_CENTER
            children = [
                I(ink, "Crowning in:", INK),
                btn("<", @() pick(seats[(i + seats.len() - 1) % seats.len()].name), { enabled = seats.len() > 1 }),
                { size = [px(320), SIZE_TO_CONTENT], halign = ALIGN_CENTER, children = town(inkL, at.shown + (at.capital ? " (capital)" : ""), at.name, RUBRIC) },
                btn(">", @() pick(seats[(i + 1) % seats.len()].name), { enabled = seats.len() > 1 }),
                btn("Selected town", function() {
                    local s = null
                    try { s = require("game.ui").cardManager()?.selectedSettlement } catch (_e) {}
                    if (s == null) {
                        message = "Select one of our towns on the map first."
                        bump()
                        return
                    }
                    pick(s.name)
                }),
                btn("Capital", @() pick(seats[0].name), { enabled = seats[0].capital && !at.capital })   // seats[0] is the capital
            ]
        })
        rows.append(I(inkS, "A king brought from abroad is crowned here. A Regent or a standing general chosen by the Sejm is crowned where he stands.", FADED))
    }
    foreach (l in wrap($"The schools put forward their men, and up to two more, drawn by lot, come from the peoples whose land is free. Each year a third of the schooled provinces vote, and no one can tell for whom: they are not bound to their own school, and some men simply have more friends than others. After the last session the Sejm draws its king: each man's chance is his share of the voices. Backing a man adds {(D.BACK_SHARE * 100).tointeger()} parts in a hundred of the votes cast so far, three times at most. The king's school gets the crown boon while he reigns; if it is not the late king's school, the late reign's mood comes to him only by half. The king swears his oath at the crowning: kept, it brings twenty companies of Oathkeepers.", CPL * 2))
        rows.append(I(ink, l, FADED))
    if (message != "")
        rows.append(I(ink, message, BAD))
    return { size = flex(), flow = FLOW_VERTICAL, gap = px(6), clipChildren = true, children = rows }
}

// --- the book --------------------------------------------------------------------------------------------------
function tabBtn(id, label) {
    return btn((tab == id ? "> " : "") + label, function() {
        tab = id
        message = ""
        if (id == "annals") {
            pages = paginate()
            spread = lastSpread()
        }
        bump()
    })
}

function bookBody() {
    local body = null
    local foot = []
    try {
        if (tab == "annals") {
            body = annalsBody()
            foot = annalsFoot()
        }
        else if (tab == "reigns")
            body = reignsBody()
        else if (tab == "world")
            body = worldBody()
        else if (tab == "free")
            body = freeBody()
        else if (tab == "wars") {
            body = warsBody()
            foot = warsFoot()
        }
        else if (tab == "oaths")
            body = oathsBody()
        else
            body = sejmBody()
    }
    catch (e) {
        say($"draw failed: {e}")
        body = I(ink, $"Error: {e}", BAD)
    }
    let tabs = [tabBtn("annals", "Annals"), tabBtn("reigns", "Reigns"), tabBtn("world", "World"), tabBtn("wars", "Wars"), tabBtn("oaths", "Oaths")]
    if (::game.localFaction()?.name == CW)
        tabs.insert(3, tabBtn("free", "Free World"))
    if (sejm.get())
        tabs.append(tabBtn("sejm", "Election Sejm"))
    return {
        size = flex()
        flow = FLOW_VERTICAL
        gap = px(8)
        children = [
            {
                size = [flex(), HEAD_H - px(8)]
                flow = FLOW_HORIZONTAL
                gap = px(6)
                valign = ALIGN_CENTER
                children = tabs.extend([
                    { size = [flex(), 0] },
                    I(inkXL, ::game.localFaction()?.name == CW ? "THE CHRONICLE OF THE COMMONWEALTH" : "THE CHRONICLE", INK),
                    { size = [flex(), 0] },
                    btn("Close", @() bookOn.set(false))
                ])
            },
            { size = [flex(), px(1)], rendObj = ROBJ_SOLID, color = GOLD },
            { size = flex(), children = body },
            foot.len() > 0 ? { size = [flex(), FOOT_H - px(8)], flow = FLOW_HORIZONTAL, gap = px(8), valign = ALIGN_CENTER, children = foot } : null
        ]
    }
}

let bookFrame = @() {
    watch = [rev, sejm]
    pos = [(sw(100) - BW) / 2, max(px(8), (sh(100) - BH) / 2 - px(40))]
    size = [BW, BH]
    rendObj = ROBJ_BOX
    fillColor = PARCH
    borderColor = GOLD
    borderWidth = px(3)
    borderRadius = px(6)
    padding = PAD
    stopMouse = true
    children = bookBody()
}

function openBook(which = "annals") {
    aside.stop()
    tab = which
    message = ""
    pages = paginate()
    spread = lastSpread()
    worldSel = -1
    warPage = 0
    worldZoom?.reset()
    reignSel = -1
    try { require("ss63.map_overlays").mapOn.set(false) } catch (_e) {}
    bookOn.set(true)
    try { require("ss63.annals").markRead() } catch (_e) {}
    unread.set(0)
    bump()
}

function sync() {
    let show = ui.hud.screen() == "campaign"
    if (show != visible.get()) {
        visible.set(show)
        if (!show)
            bookOn.set(false)
    }
    aside.tick(show && !bookOn.get())
    if (!show || ++frame % 30 != 0)
        return {}
    try {
        let A = require("ss63.annals")
        if (A.version() != seenVersion) {
            seenVersion = A.version()
            unread.set(A.unread())
            if (bookOn.get() && tab == "annals") {
                pages = paginate()
                bump()
            }
        }
        if (bookOn.get() && require("ss63.map_overlays").mapOn.get())
            bookOn.set(false)
        // the Election Sejm: its tab while it sits, and the book opens by itself once per session
        let p = ::persistent?.reigns?.pending
        let sitting = p != null && ::game.localFaction()?.name == CW
        if (sitting != sejm.get())
            sejm.set(sitting)
        if (sitting && p.session != shownSession && ::ui.canEndTurn()) {
            shownSession = p.session
            openBook("sejm")
        }
        if (bookOn.get() && frame % 90 == 0 && tab != "annals" && tab != "world" && tab != "free")
            bump()
    }
    catch (e) {
        say($"sync failed: {e}")
    }
    return {}
}

::events.on("unloadCampaign", function(...) {
    wrapCache.clear()
    tintCache = { key = null, tint = null }
    aside.stop()
    bookOn.set(false)
    shownSession = -1
    seenVersion = -1
})

function launcher() {
    let state = Watched(0)
    let mo = require("ss63.map_overlays")
    return @() {
        watch = [state, bookOn, unread, sejm]
        pos = mo.btnPos(mo.SIDE_MODE ? -4 : 9)
        size = [px(86), px(24)]
        behavior = Behaviors.Button
        onElemState = @(sf) state.set(sf)
        onClick = function(_evt) {
            if (bookOn.get())
                bookOn.set(false)
            else
                openBook(sejm.get() ? "sejm" : "annals")
        }
        onHover = @(on) ui.hud.tooltip(on ? "The Chronicle: the annals of the campaign, the kings and their verdicts, the world as it stood, the regions set free, the wars and their dead, oaths and last wishes" : "")
        rendObj = ROBJ_BOX
        fillColor = bookOn.get() ? 0xE0503C1C : (state.get() & S_HOVER) ? 0xE02C2014 : 0xC01C140E
        borderColor = sejm.get() ? 0xFFE8C66A : bookOn.get() ? 0xFFE8C66A : GOLD
        borderWidth = px(sejm.get() ? 2 : 1)
        borderRadius = px(4)
        halign = ALIGN_CENTER
        valign = ALIGN_CENTER
        stopMouse = true
        children = makeTxt(13)(unread.get() > 0 ? $"Chronicle {min(99, unread.get())}" : "Chronicle", { color = unread.get() > 0 ? 0xFFFFE8B0 : 0xFFF2E6C4 })
    }
}
let launchBtn = launcher()

let root = @() {
    watch = [visible, bookOn]
    size = [sw(100), sh(100)]
    children = [
        { behavior = Behaviors.RtPropUpdate, update = sync },
        visible.get() ? launchBtn : null,
        visible.get() && bookOn.get() ? bookFrame : null
    ]
}

// tests: open the World page at portrait i (-1 = the live map)
function showPortrait(i) {
    openBook("world")
    worldSel = i
    bump()
}

return { root, openBook, bookOn, showPortrait, legionLines }
