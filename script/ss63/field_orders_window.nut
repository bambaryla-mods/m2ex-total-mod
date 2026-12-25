// The "Without orders" popup (UI module, 2026-12-20): which generals and captains stand in the field with nothing to do, see
// field_orders.nut. It opens by itself at the start of a turn when there is anyone, drops a man as soon as he is
// given an order and closes when the list is empty. Close hides it until the next turn. Top left; main.nut lists it
// before the other top-left windows, so those open on top of it.

let { sw, sh, flex } = require("daRg")
let Behaviors = require("daRg.behaviors")
let { Watched } = require("frp")
let F = require("ss63.field_orders")
let { px, makeTxt, makeBtn } = require("ss63.ui_kit")

const W = 560
const PAGE = 10
const LOOK_EVERY = 20   // frames between two looks at the list while it is open

let open = Watched(false)
let covered = Watched(false)   // a letter is open: the window waits behind it
let list = Watched([])         // rows: { label, name, place, units, x, y }
let page = Watched(0)

let txt = makeTxt(14)
let btn = makeBtn(txt)

function rows() {
    let out = F.idle().map(function(g) {
        let reg = ::stratMap.region(g.ch.regionId)
        return { label = g.label, name = g.rec.displayName ?? g.rec.fullName ?? "Captain", units = g.units,
            place = reg?.displayName ?? reg?.name ?? "-", x = g.ch.x, y = g.ch.y }
    })
    out.sort(@(a, b) a.name <=> b.name)
    return out
}

function sameRows(a, b) {
    if (a.len() != b.len())
        return false
    foreach (i, r in a)
        if (r.label != b[i].label || r.units != b[i].units)
            return false
    return true
}

function refresh() {
    let rs = rows()
    if (!sameRows(rs, list.get()))
        list.set(rs)
    if (page.get() * PAGE >= rs.len())
        page.set(0)
    if (rs.len() == 0)
        open.set(false)
}

local frames = 0
local failed = false
function sync() {
    try { covered.set(::ui.events.anyOpen() == true) } catch (_e) {}
    if (++frames % LOOK_EVERY != 0)
        return {}
    try {
        if (F.popupDue()) {
            F.popupShown()
            page.set(0)
            open.set(true)
        }
        if (open.get())
            refresh()
    }
    catch (e) {
        if (!failed)    // once, not every frame
            error($"ss63.field_orders_window: {e}\n")
        failed = true
        open.set(false)
    }
    return {}
}

function show(r) {
    try {
        ::game.camera.jumpTo(r.x, r.y)
        foreach (g in F.idle())
            if (g.label == r.label)
                g.ch.select()
    }
    catch (e) {
        error($"ss63.field_orders_window: cannot show {r.name}: {e}\n")
    }
}

function body() {
    let rs = list.get()
    let start = page.get() * PAGE
    let kids = [
        {
            size = [flex(), SIZE_TO_CONTENT]
            flow = FLOW_HORIZONTAL
            gap = px(12)
            valign = ALIGN_CENTER
            children = [
                txt($"Without orders ({rs.len()})", { fontSize = px(20), color = 0xFFFFF4D0 })
                { size = [flex(), 0] }
                btn("Close", @() open.set(false))
            ]
        }
    ]
    for (local i = start; i < rs.len() && i < start + PAGE; ++i) {
        let r = rs[i]
        kids.append({
            size = [flex(), px(30)]
            flow = FLOW_HORIZONTAL
            gap = px(8)
            valign = ALIGN_CENTER
            children = [
                txt(r.name, { size = [px(210), SIZE_TO_CONTENT], fontSize = px(13) })
                txt(r.place, { size = [px(150), SIZE_TO_CONTENT], fontSize = px(12), color = 0xFFC9B27A })
                txt(r.units == 1 ? "1 unit" : $"{r.units} units", { size = [px(60), SIZE_TO_CONTENT], fontSize = px(12) })
                btn("Show", @() show(r))
            ]
        })
    }
    let pages = (rs.len() + PAGE - 1) / PAGE
    if (pages > 1)
        kids.append({
            flow = FLOW_HORIZONTAL
            gap = px(12)
            valign = ALIGN_CENTER
            children = [
                btn("< Prev", function() { if (page.get() > 0) page.set(page.get() - 1) })
                txt($"page {page.get() + 1} of {pages}", { fontSize = px(12) })
                btn("Next >", function() { if (page.get() + 1 < pages) page.set(page.get() + 1) })
            ]
        })
    return kids
}

let frame = @() {
    watch = [list, page]
    size = [px(W), SIZE_TO_CONTENT]
    pos = [px(8), px(8)]
    rendObj = ROBJ_BOX
    fillColor = 0xF21A140C
    borderColor = 0xFFE8C66A
    borderWidth = px(2)
    borderRadius = px(6)
    stopMouse = true
    flow = FLOW_VERTICAL
    gap = px(6)
    padding = px(14)
    children = body()
}

let root = @() {
    watch = [open, covered, list]
    size = [sw(100), sh(100)]
    children = [
        { behavior = Behaviors.RtPropUpdate, update = sync }
        open.get() && !covered.get() && list.get().len() > 0 ? frame : null
    ]
}

::events.on("unloadCampaign", function(...) {
    open.set(false)
    list.set([])
})

return { root }
