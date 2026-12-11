// Espionage (UI module, 2026-11-21): a debug window with every faction's treasury and income right now.
// An "Espionage" button in map_overlays' button stack opens it top-left. Columns:
//   Treasury      Faction.money
//   Income        Faction.projectedIncome - what the treasury gains at the end of this turn (the HUD's bracket number)
//   Net           Faction.netIncome - farms + trade + taxes + mining + king's purse - upkeep - wages
//   Since start   money - treasuryAtTurnStart: everything this round, script grants (expansion aid) included
//   Towns         settlementCount
// Click a column header to sort by it. Rebuilt every 60 frames while open.

let { sw, sh, flex } = require("daRg")
let Behaviors = require("daRg.behaviors")
let { Watched } = require("frp")
let ui = require("game.ui")
let { px, makeTxt, makeBtn } = require("ss63.ui_kit")
let U = require("ss63.util")

const FACTION = "commonwealth"
const PAGE = 22
const W = 900
const H = 700

let open = Watched(false)
let page = Watched(0)
let sortBy = Watched("money")
let rev = Watched(0)
let visible = Watched(false)
local frame = 0

let txt = makeTxt(14)
let small = makeTxt(12)
let btn = makeBtn(txt)
let INK = 0xFFF2E6C4
let DIM = 0xFFB0A488
let GOLD = 0xFFE8C66A
let GOOD = 0xFF9AD08A
let BAD = 0xFFE88A6A

function bump() {
    rev.set(rev.get() + 1)
}

function sync() {
    let show = ui.hud.screen() == "campaign" && ::game.localFaction()?.name == FACTION
    if (show != visible.get()) {
        visible.set(show)
        if (!show)
            open.set(false)
    }
    if (open.get() && ++frame % 60 == 0)
        bump()
    return {}
}

function num(v) {
    local n = v < 0 ? -v : v
    local s = n.tostring()
    local out = ""
    while (s.len() > 3) {
        out = "," + s.slice(s.len() - 3) + out
        s = s.slice(0, s.len() - 3)
    }
    return (v < 0 ? "-" : "") + s + out
}

function signed(v) {
    return v > 0 ? $"+{num(v)}" : num(v)
}

function rows() {
    let c = ::game.campaign()
    let out = []
    if (c == null)
        return out
    for (local i = 0; i < c.factionCount; ++i) {
        let f = c.factionByOrder(i)
        if (f == null || U.waiting(f.name))
            continue // an arriver still waiting is not on the board yet (ME plan 3)
        local r = null
        try {
            r = {
                name = f.displayName ?? f.name
                key = f.name
                money = f.money
                income = f.projectedIncome
                net = f.netIncome
                since = f.money - f.treasuryAtTurnStart
                towns = f.settlementCount
                me = f.name == FACTION
            }
        }
        catch (e) {
            r = { name = f.name, key = f.name, money = 0, income = 0, net = 0, since = 0, towns = 0, me = false, err = $"{e}" }
        }
        out.append(r)
    }
    let k = sortBy.get()
    out.sort(@(a, b) k == "name" ? a.name <=> b.name : b[k] <=> a[k])
    return out
}

let COLS = [["name", "Faction", 230], ["money", "Treasury", 130], ["income", "Income", 120], ["net", "Net", 120],
    ["since", "Since start", 120], ["towns", "Towns", 70]]

function header() {
    return {
        flow = FLOW_HORIZONTAL
        children = COLS.map(function(c) {
            let id = c[0]
            return {
                size = [px(c[2]), SIZE_TO_CONTENT]
                behavior = Behaviors.Button
                onClick = function(_evt) {
                    sortBy.set(id)
                    page.set(0)
                    bump()
                }
                children = txt(sortBy.get() == id ? $"{c[1]} v" : c[1], { color = GOLD })
            }
        })
    }
}

function windowBody() {
    local list = []
    local err = ""
    try {
        list = rows()
    }
    catch (e) {
        err = $"{e}"
        error($"ss63.espionage: draw failed: {e}\n")
    }
    let pages = (list.len() + PAGE - 1) / PAGE
    let pg = (page.get() >= pages && pages > 0) ? pages - 1 : page.get()
    let start = pg * PAGE
    let kids = [header()]
    for (local i = start; i < list.len() && i < start + PAGE; ++i) {
        let r = list[i]
        let colour = r.me ? GOLD : INK
        kids.append({
            flow = FLOW_HORIZONTAL
            children = [
                txt(r.name, { size = [px(COLS[0][2]), SIZE_TO_CONTENT], color = colour })
                txt(num(r.money), { size = [px(COLS[1][2]), SIZE_TO_CONTENT], color = colour })
                txt(signed(r.income), { size = [px(COLS[2][2]), SIZE_TO_CONTENT], color = r.income < 0 ? BAD : GOOD })
                txt(signed(r.net), { size = [px(COLS[3][2]), SIZE_TO_CONTENT], color = r.net < 0 ? BAD : GOOD })
                txt(signed(r.since), { size = [px(COLS[4][2]), SIZE_TO_CONTENT], color = r.since < 0 ? BAD : r.since > 0 ? GOOD : DIM })
                txt(r.towns.tostring(), { size = [px(COLS[5][2]), SIZE_TO_CONTENT], color = DIM })
            ]
        })
    }
    if (err != "")
        kids.append(txt($"Error: {err}", { color = BAD }))
    local total = 0
    foreach (r in list)
        if (!r.me)
            total += r.money
    return {
        size = flex()
        flow = FLOW_VERTICAL
        gap = px(6)
        padding = px(16)
        children = [
            {
                size = [flex(), SIZE_TO_CONTENT]
                flow = FLOW_HORIZONTAL
                gap = px(12)
                children = [
                    txt("Espionage", { fontSize = px(22), color = 0xFFFFF4D0 })
                    small("debug: every treasury, right now", { color = DIM })
                    { size = [flex(), 0] }
                    btn("Close", @() open.set(false))
                ]
            }
            {
                size = flex()
                flow = FLOW_VERTICAL
                gap = px(4)
                clipChildren = true
                children = kids
            }
            {
                flow = FLOW_HORIZONTAL
                gap = px(12)
                children = [
                    pages > 1 ? btn("< Prev", function() { if (page.get() > 0) { page.set(page.get() - 1); bump() } }) : null
                    pages > 1 ? txt($"page {pg + 1} of {pages}", { color = DIM }) : null
                    pages > 1 ? btn("Next >", function() { if (page.get() + 1 < pages) { page.set(page.get() + 1); bump() } }) : null
                    small($"{list.len()} factions. Everyone else holds {num(total)} gold.", { color = DIM })
                ]
            }
            small("Income: end-of-turn change. Since start: this round so far, script grants included.", { color = DIM })
        ]
    }
}

let windowFrame = @() {
    watch = [open, rev, page, sortBy]
    size = [px(W), px(H)]
    pos = [px(8), px(8)]
    rendObj = ROBJ_BOX
    fillColor = 0xF21A140C
    borderColor = GOLD
    borderWidth = px(2)
    borderRadius = px(6)
    stopMouse = true
    children = windowBody()
}

function launcher() {
    let state = Watched(0)
    let mo = require("ss63.map_overlays")
    return @() {
        watch = [state, open]
        pos = mo.btnPos(mo.SIDE_MODE ? -5 : 10)
        size = [px(86), px(24)]
        behavior = Behaviors.Button
        onElemState = @(sf) state.set(sf)
        onClick = function(_evt) {
            open.set(!open.get())
            page.set(0)
            bump()
        }
        onHover = @(on) ui.hud.tooltip(on ? "Espionage (debug): every faction's treasury and income" : "")
        rendObj = ROBJ_BOX
        fillColor = open.get() ? 0xE0503C1C : (state.get() & S_HOVER) ? 0xE02C2014 : 0xC01C140E
        borderColor = open.get() ? GOLD : 0xFFB89A5A
        borderWidth = px(1)
        borderRadius = px(4)
        halign = ALIGN_CENTER
        valign = ALIGN_CENTER
        stopMouse = true
        children = small("Espionage", { color = open.get() ? 0xFFFFE8B0 : INK, fontSize = px(13) })
    }
}
let launchBtn = launcher()

let root = @() {
    watch = [visible, open]
    size = [sw(100), sh(100)]
    children = [
        { behavior = Behaviors.RtPropUpdate, update = sync }
        visible.get() ? launchBtn : null
        visible.get() && open.get() ? windowFrame : null
    ]
}

return { root, openPanel = function() { open.set(true); bump() }, closePanel = @() open.set(false) }
