// People filter for the Commonwealth recruitment list. While the Recruitment tab of one of the player's
// settlement scrolls is open, a dropdown (2026-11-14; was a button column) stands in the parchment strip left of the grid: [All] plus
// one per group this settlement offers (its school, the auxilia peoples, Other).
//
// [All] is the native grid, untouched - unless the settlement offers more than the native grid's 33 cells (it does
// not scroll, so the rest were silently cut off; 2026-11-20), then [All] uses this script's grid too. Over 33 cards,
// this script's grid pages (< n/m > under the dropdown). Any other button lays this script's own grid exactly over the native one
// (the `available_training_options` element), 11 x 3 like it, holding only that group's options: the native card
// art, the pool count, a tooltip, and a click that queues the option through Settlement.queueRecruitmentOption -
// the same path the native card takes. Nothing in the game's data or state is changed to filter.
//
// (Why not filter the native list itself: M2 evaluates recruit_pool requirements when it updates pools - turn
// start, building changes - not when it builds the list, so a requirement flipped mid-turn changes nothing.)
//
// Unit -> group table: script/ss63/recruit_groups.nut, from _session_tools/gen_recruit_filter.py.
// Native element names: scripting/m2docs/available_ui_element_ids_strat.txt in the REX repo.

let { sw, sh, flex, Picture } = require("daRg")
let Behaviors = require("daRg.behaviors")
let { Watched } = require("frp")
let ui = require("game.ui")
let { min, max, floor } = require("math")
let data = require("ss63.recruit_groups")
let { px, makeTxt } = require("ss63.ui_kit")

const FACTION = "commonwealth"
const SCROLL = "own_settlement_info_scroll"
const RECRUIT_TAB = "settlement_info_recruitment_tab"
const GRID = "available_training_options"
const COLS = 11
const ROWS = 3
const REREAD_FRAMES = 6 // how often the options are re-read while the grid is up (a queued unit changes them)

// The button column sits in the empty parchment strip between the scroll's left border and the unit grid,
// measured as shares of the scroll's width (the layout scales with the scroll).
const STRIP_X = 0.050
const STRIP_W = 0.049

let labels = {}
foreach (g in data.groups)
    labels[g.id] <- g.label

// --- state ----------------------------------------------------------------------------------------------
let visible = Watched(false)       // the Recruitment tab of one of the player's settlement scrolls is up
let filter = Watched("all")        // "all" or a group id
let offered = Watched([])          // group ids this settlement's list offers, in button order
let column = Watched([0, 0, 0])    // the button column's screen x, y, width (physical pixels)
let grid = Watched([0, 0, 0, 0])   // the native grid's screen rect
let cards = Watched([])            // the filtered options: { index, picture, count, tip }
let dropOpen = Watched(false)      // the group dropdown's list is open
let overflow = Watched(false)      // this settlement offers more options than the native grid's 33 cells show
let page = Watched(0)              // the page of `cards` shown (COLS * ROWS a page)
local settlementKey = null
local cardsKey = ""
local frame = 0

function say(msg) {
    println($"ss63.recruit_filter: {msg}")
}

function groupsOf(opt) {
    let name = opt?.unitType?.name
    return name != null && name in data.units ? data.units[name] : ["other"]
}

// unit type index -> whole units banked in the pool: recruitPool(j) is { available, unitTypeIndex }.
function poolCounts(sett) {
    let out = {}
    for (local j = 0; j < (sett.recruitPoolCount ?? 0); ++j) {
        let p = sett.recruitPool(j)
        if (p?.unitTypeIndex != null && p?.available != null)
            out[p.unitTypeIndex] <- floor(p.available).tointeger()
    }
    return out
}

// -> { ids = group ids offered, in button order; count = number of options }
function readOffered(sett) {
    let present = {}
    local count = 0
    for (local i = 0; i < 300; ++i) {
        let opt = sett.recruitmentOption(i)
        if (opt == null)
            break
        ++count
        foreach (g in groupsOf(opt))
            present[g] <- true
    }
    return { ids = data.groups.filter(@(g) g.id in present).map(@(g) g.id), count }
}

// our grid covers the native one: a group is picked, or [All] has more options than the native grid shows
let covering = @() filter.get() != "all" || overflow.get()
let pageCount = @() max(1, (cards.get().len() + COLS * ROWS - 1) / (COLS * ROWS))

function readCards(sett, id) {
    let pools = poolCounts(sett)
    let out = []
    for (local i = 0; i < 300; ++i) {
        let opt = sett.recruitmentOption(i)
        if (opt == null)
            break
        if (id != "all" && groupsOf(opt).indexof(id) == null)
            continue
        let ut = opt?.unitType
        let name = ut?.displayName ?? ut?.name ?? "?"
        out.append({
            index = i
            picture = opt?.cardPath
            count = ut?.index != null && ut.index in pools ? pools[ut.index] : null
            tip = $"{name}\nCost: {opt?.cost ?? "?"}   Turns: {opt?.recruitTime ?? "?"}   Men: {opt?.soldierCount ?? "?"}"
        })
    }
    return out
}

let keyOf = @(list) ";".join(list.map(@(x) $"{x.index}:{x.picture}:{x.count}"))

function choose(id) {
    filter.set(id)
    page.set(0)
    if (!covering())
        return
    let sett = ui.settlementScroll()?.settlement
    if (sett == null)
        return
    let next = readCards(sett, id)
    cardsKey = keyOf(next)
    cards.set(next)
    say($"{sett.name}: {id} -> {next.len()} cards")
}

// --- per frame --------------------------------------------------------------------------------------------
function sync() {
    let tab = ui.element(RECRUIT_TAB)
    let sett = ui.settlementScroll()?.settlement
    let show = tab != null && tab.selected && sett != null && sett.owner?.name == FACTION
    if (show) {
        if (sett.name != settlementKey) {
            settlementKey = sett.name
            let o = readOffered(sett)
            offered.set(o.ids)
            overflow.set(o.count > COLS * ROWS)
            choose("all")
        }
        let scroll = ui.element(SCROLL)
        let c = scroll == null ? [max(0, tab.screenX - px(130)), tab.screenY + tab.screenHeight + px(6), px(110)]
            : [(scroll.screenX + scroll.screenWidth * STRIP_X).tointeger(), tab.screenY + tab.screenHeight + px(6),
               (scroll.screenWidth * STRIP_W).tointeger()]
        if (c[0] != column.get()[0] || c[1] != column.get()[1] || c[2] != column.get()[2])
            column.set(c)
        let g = ui.element(GRID)
        if (g != null) {
            let r = [g.screenX, g.screenY, g.screenWidth, g.screenHeight]
            if (r[0] != grid.get()[0] || r[1] != grid.get()[1] || r[2] != grid.get()[2] || r[3] != grid.get()[3])
                grid.set(r)
        }
        // Re-read the offered groups too, not only on a settlement change: switching towns with the scroll open, the
        // name flips before the game rebuilds the recruit list, so the first read can be the previous town's
        // (a school-less town's groups stuck on a schooled one, 2026-11-20).
        let reread = ++frame % REREAD_FRAMES == 0
        if (reread) {
            let o = readOffered(sett)
            let over = o.count > COLS * ROWS
            if (",".join(o.ids) != ",".join(offered.get()) || over != overflow.get()) {
                offered.set(o.ids)
                overflow.set(over)
                // keep the picked group if this list still has it; refresh the cards either way
                choose(filter.get() == "all" || o.ids.indexof(filter.get()) != null ? filter.get() : "all")
            }
        }
        if (covering() && reread) {
            let next = readCards(sett, filter.get())
            let key = keyOf(next)
            if (key != cardsKey) {
                cardsKey = key
                cards.set(next)
            }
        }
    }
    if (show != visible.get()) {
        visible.set(show)
        if (!show) {
            settlementKey = null
            filter.set("all")
            overflow.set(false)
            page.set(0)
            dropOpen.set(false)
        }
    }
    return {}
}

function recruit(index) {
    let sett = ui.settlementScroll()?.settlement
    if (sett == null)
        return
    if (!sett.queueRecruitmentOption(index))
        ui.hud.tooltip("Cannot recruit this unit now (money, slots or queue)")
    frame = REREAD_FRAMES - 1 // re-read on the next frame
}

// --- drawing ----------------------------------------------------------------------------------------------
let txt = makeTxt(13)

// Dropdown (user, 2026-11-14: the 48 renaissance nations do not fit a button column). The header in the strip shows
// the current group; clicking it opens the list of [All] + this settlement's groups, wrapped into columns so it never
// runs off the bottom of the screen. Picking one closes it.
const ROW_H = 22
const LIST_W = 150

function pick(id) {
    dropOpen.set(false)
    choose(id)
}

function listItem(id, label) {
    let state = Watched(0)
    return @() {
        watch = [state, filter]
        size = [px(LIST_W), px(ROW_H)]
        behavior = Behaviors.Button
        onElemState = @(sf) state.set(sf)
        onClick = @(_evt) pick(id)
        rendObj = ROBJ_BOX
        fillColor = filter.get() == id ? 0xF0584218 : (state.get() & S_HOVER) ? 0xF0302618 : 0xF01C140E
        borderColor = filter.get() == id ? 0xFFE8C66A : 0x80B89A5A
        borderWidth = px(1)
        padding = [0, px(6)]
        valign = ALIGN_CENTER
        children = txt(label, { fontSize = px(12), color = filter.get() == id ? 0xFFFFF4D0 : 0xFFF2E6C4 })
    }
}

let headerState = Watched(0)
let header = @() {
    watch = [offered, column, filter, dropOpen, headerState]
    pos = [column.get()[0], column.get()[1]]
    size = [column.get()[2], SIZE_TO_CONTENT]
    // one group alone is nothing to filter
    children = offered.get().len() < 2 ? null : {
        size = [flex(), SIZE_TO_CONTENT]
        behavior = Behaviors.Button
        onElemState = @(sf) headerState.set(sf)
        onClick = @(_evt) dropOpen.set(!dropOpen.get())
        rendObj = ROBJ_BOX
        fillColor = dropOpen.get() ? 0xF0584218 : (headerState.get() & S_HOVER) ? 0xF0302618 : 0xE81C140E
        borderColor = 0xFFE8C66A
        borderWidth = px(1)
        borderRadius = px(4)
        padding = [px(4), px(4)]
        halign = ALIGN_CENTER
        children = txt((filter.get() == "all" ? "All" : (labels?[filter.get()] ?? filter.get())) + (dropOpen.get() ? " ^" : " v"),
            { fontSize = px(12) })
    }
}

let dropList = @() {
    watch = [offered, column, dropOpen]
    children = !dropOpen.get() || offered.get().len() < 2 ? null : (function() {
        let ids = ["all"].extend(offered.get())
        let top = column.get()[1] + px(ROW_H + 6)
        let rows = max(1, floor((sh(100) - top - px(20)) / px(ROW_H + 2)).tointeger())
        let cols = []
        for (local i = 0; i < ids.len(); i += rows) {
            let part = ids.slice(i, min(i + rows, ids.len()))
            cols.append({
                flow = FLOW_VERTICAL
                gap = px(2)
                children = part.map(@(g) listItem(g, g == "all" ? "All" : labels[g]))
            })
        }
        return {
            pos = [column.get()[0], top]
            flow = FLOW_HORIZONTAL
            gap = px(2)
            stopMouse = true
            children = cols
        }
    })()
}

function card(c, x, y, w, h) {
    let state = Watched(0)
    // an empty pool: drawn darkened and not recruitable until it refills
    let empty = c.count != null && c.count < 1
    let tip = empty ? $"{c.tip}\nNone available - the pool refills over the coming turns" : c.tip
    return @() {
        watch = state
        pos = [x + 1, y + 1]
        size = [w - 2, h - 2]
        behavior = Behaviors.Button
        onElemState = @(sf) state.set(sf)
        onClick = @(_evt) empty ? ui.hud.tooltip(tip) : recruit(c.index)
        onHover = @(on) ui.hud.tooltip(on ? tip : "")
        children = [
            c.picture == null ? null : {
                rendObj = ROBJ_IMAGE, image = Picture(c.picture), size = flex(), color = empty ? 0xFF5A5A5A : 0xFFFFFFFF
            }
            empty ? { rendObj = ROBJ_SOLID, size = flex(), color = 0x60302820 } : null
            c.count == null ? null : txt($"{c.count}", {
                hplace = ALIGN_RIGHT, pos = [-px(4), 0], fontSize = px(16), color = empty ? 0xFF6A6A6A : 0xFF101010,
                fontFx = FFT_NONE
            })
            // NB: no leading "(" on this line - after the call above it would parse as calling that call's result
            state.get() & S_HOVER ? { rendObj = ROBJ_FRAME, size = flex(), color = 0xFFE8C66A, borderWidth = px(2) } : null
        ]
    }
}

// The cover over the native grid: parchment, the cell lines, then this group's cards in reading order.
let cover = @() {
    watch = [grid, cards, page]
    pos = [grid.get()[0], grid.get()[1]]
    size = [grid.get()[2], grid.get()[3]]
    rendObj = ROBJ_SOLID
    color = 0xFFE9DEC4
    stopMouse = true // nothing under it is clickable
    children = (function() {
        let cw = grid.get()[2] / COLS.tofloat()
        let ch = grid.get()[3] / ROWS.tofloat()
        let out = []
        for (local r = 0; r < ROWS; ++r)
            for (local k = 0; k < COLS; ++k)
                out.append({ rendObj = ROBJ_FRAME, pos = [k * cw, r * ch], size = [cw, ch], color = 0x50A08860, borderWidth = 1 })
        let per = COLS * ROWS
        let all = cards.get()
        let first = min(page.get(), pageCount() - 1) * per
        foreach (i, c in all.slice(first, min(first + per, all.len())))
            out.append(card(c, (i % COLS) * cw, (i / COLS) * ch, cw, ch))
        return out
    })()
}

// Pager in the strip under the dropdown, only when the cards run past one grid: < n/m >, stacked (the strip is narrow).
function pagerButton(label, delta) {
    let state = Watched(0)
    return @() {
        watch = [state, page, cards]
        size = [flex(), px(ROW_H)]
        behavior = Behaviors.Button
        onElemState = @(sf) state.set(sf)
        onClick = @(_evt) page.set(max(0, min(page.get() + delta, pageCount() - 1)))
        rendObj = ROBJ_BOX
        fillColor = (state.get() & S_HOVER) ? 0xF0302618 : 0xE81C140E
        borderColor = 0xFFE8C66A
        borderWidth = px(1)
        borderRadius = px(4)
        halign = ALIGN_CENTER
        valign = ALIGN_CENTER
        children = txt(label, { fontSize = px(13) })
    }
}

let pager = @() {
    watch = [cards, page, column]
    pos = [column.get()[0], column.get()[1] + px(ROW_H + 14)]
    size = [column.get()[2], SIZE_TO_CONTENT]
    flow = FLOW_VERTICAL
    gap = px(3)
    halign = ALIGN_CENTER
    children = pageCount() < 2 ? null : [
        pagerButton("<", -1)
        txt($"{min(page.get(), pageCount() - 1) + 1}/{pageCount()}", { fontSize = px(12), color = 0xFF2A1E10, fontFx = FFT_NONE })
        pagerButton(">", 1)
    ]
}

let root = @() {
    watch = [visible, filter, overflow]
    size = [sw(100), sh(100)]
    children = [
        { behavior = Behaviors.RtPropUpdate, update = sync }
        visible.get() ? header : null
        visible.get() && covering() ? cover : null
        visible.get() && covering() ? pager : null
        visible.get() ? dropList : null
    ]
}

return { root }
