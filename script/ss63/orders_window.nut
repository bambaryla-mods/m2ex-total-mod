// The Orders window (UI module, 2026-11-29; knightly orders, rules in ss63.orders).
// Choice mode opens by itself on the Commonwealth's campaign map while a won Hunters' mission waits for an answer: one
// row per order (companies left, its characteristic, "Send for them"), and "Refuse the reward". Overview mode opens from
// the mission board's "Orders" button: the same rows with "Ask the Sejm" (that order back to full, all recruiting stops).

let { sw, sh, flex } = require("daRg")
let { min } = require("math")
let Behaviors = require("daRg.behaviors")
let { Watched } = require("frp")
let ui = require("game.ui")
let { px, makeTxt, makeBtn } = require("ss63.ui_kit")

const FACTION = "commonwealth"
const W = 900
const CHECK_FRAMES = 30

let INK = 0xFFF2E6C4
let DIM = 0xFFB0A488
let GOLD = 0xFFE8C66A
let WARN = 0xFFE8A060
let YES = 0xFF9CD08A

let mode = Watched(null)      // null | "choice" | "overview"
let rev = Watched(0)
let message = Watched("")
let visible = Watched(false)
local frame = 0
local dismissed = -1          // pending id the player closed the window on ("Later"): reopens next turn

function O() {
    return require("ss63.orders")
}

function bump() {
    rev.set(rev.get() + 1)
}

function sync() {
    try {
        let show = ui.hud.screen() == "campaign" && ::game.localFaction()?.name == FACTION
        if (show != visible.get())
            visible.set(show)
        if (!show || ++frame % CHECK_FRAMES != 0)
            return {}
        if (mode.get() == null) {
            let p = ::persistent?.orders?.pending ?? []
            if (p.len() > 0 && p[0].id != dismissed)
                mode.set("choice")
        }
        else if (mode.get() == "choice" && (::persistent?.orders?.pending ?? []).len() == 0)
            mode.set(null)
    }
    catch (e) {
        error($"ss63.orders_window: sync failed: {e}\n")
    }
    return {}
}

::events.on("FactionTurnStart", function(...) { dismissed = -1 })

let txt = makeTxt(14)
let small = makeTxt(12)
let btn = makeBtn(txt)

function act(fn) {
    let err = fn()
    message.set(err ?? "")
    bump()
}

function enemyWord(e0) {
    let e = require("ss63.evil_kin").template(e0)   // horde split: a herd / dead domain by its kind
    return e == "undead" ? "the walking dead" : e == "hell" ? "the Hell Host" : e == "forest" ? "the herds" : "the dark"
}

function orderRow(o, v, choosing) {
    let empty = o.left <= 0
    let btns = []
    if (choosing)
        btns.append(btn(empty ? "No one left" : $"Send for them ({min(v.companies, o.left)})", @() act(@() O().choose(0, o.id)), { enabled = !empty }))
    else {
        let full = o.left >= o.max
        btns.append(btn(full ? "Full strength" : "Ask the Sejm", @() act(@() O().petition(o.id)), { enabled = !full && !v.freezing }))
    }
    return {
        size = [flex(), SIZE_TO_CONTENT]
        flow = FLOW_HORIZONTAL
        valign = ALIGN_CENTER
        gap = px(10)
        rendObj = ROBJ_BOX
        fillColor = empty ? 0x60201A14 : 0x80241A10
        borderColor = 0xFF5A4C32
        borderWidth = px(1)
        borderRadius = px(4)
        padding = [px(5), px(10)]
        children = [
            {
                size = [flex(), SIZE_TO_CONTENT]
                flow = FLOW_VERTICAL
                gap = px(2)
                children = [
                    txt($"{o.title.slice(0, 1).toupper()}{o.title.slice(1)}   {o.left} of {o.max} companies", { color = empty ? 0xFF7A6C52 : INK })
                    small(o.trait, { color = empty ? 0xFF6A5C44 : DIM })
                ]
            }
        ].extend(btns)
    }
}

function windowBody() {
    local kids = []
    let m = mode.get()
    try {
        let v = O().view()
        let choosing = m == "choice" && v.pending.len() > 0
        if (choosing) {
            let r = v.pending[0]
            kids.append(txt("A hunt is won. Which order answers the Hunters' call?", { fontSize = px(19), color = 0xFFFFF4D0 }))
            kids.append(small($"Our victory over {enemyWord(r.enemy)} (turn {r.turn}). Up to {v.companies} companies: they join "
                + "the winning army if it has room, else the nearest town."
                + (v.pending.len() > 1 ? $"  {v.pending.len() - 1} more rewards wait after this one." : ""), { color = DIM }))
        }
        else {
            kids.append(txt("The knightly orders", { fontSize = px(19), color = 0xFFFFF4D0 }))
            kids.append(small(v.freezing ? $"The orders are searching for their chosen ones: no recruiting until turn {v.freezeUntil}."
                : "Ask the Sejm to bring one order back to full strength: while the brothers search, ALL recruiting stops "
                + $"for 3 turns.", { color = v.freezing ? WARN : DIM }))
        }
        let nth = v.every == 1 ? "" : v.every == 2 ? "2nd " : v.every == 3 ? "3rd " : $"{v.every}th "
        kids.append(small($"Refused rewards: {v.refusals % v.every} of {v.every} (every {nth}refusal gives the emptiest order 2 companies)", { color = DIM }))
        foreach (o in v.orders)
            kids.append(orderRow(o, v, choosing))
        let last = v.log.len() > 0 ? v.log[v.log.len() - 1] : null
        if (last != null)
            kids.append(small($"Last: turn {last.turn}: {last.text}", { color = YES }))
        let foot = []
        if (choosing) {
            foot.append(btn("Refuse the reward", @() act(@() O().refuse(0))))
            foot.append(btn("Later", function() {
                dismissed = v.pending[0].id
                mode.set(null)
                message.set("")
            }))
        }
        else
            foot.append(btn("Close", function() { mode.set(null); message.set("") }))
        foot.append(txt(message.get(), { color = WARN, fontSize = px(13) }))
        kids.append({ size = [flex(), SIZE_TO_CONTENT], flow = FLOW_HORIZONTAL, valign = ALIGN_CENTER, gap = px(10), children = foot })
    }
    catch (e) {
        error($"ss63.orders_window: draw failed: {e}\n")
        kids = [txt($"Error: {e}", { color = WARN }), btn("Close", @() mode.set(null))]
    }
    return kids
}

let windowFrame = @() {
    watch = [mode, rev, message]
    size = [px(W), SIZE_TO_CONTENT]
    pos = [(sw(100) - px(W)) / 2, min(px(60), sh(5))]
    rendObj = ROBJ_BOX
    fillColor = 0xF21A140C
    borderColor = GOLD
    borderWidth = px(2)
    borderRadius = px(6)
    padding = px(14)
    flow = FLOW_VERTICAL
    gap = px(6)
    clipChildren = true
    stopMouse = true
    children = windowBody()
}

let root = @() {
    watch = [visible, mode]
    size = [sw(100), sh(100)]
    children = [
        { behavior = Behaviors.RtPropUpdate, update = sync }
        visible.get() && mode.get() != null ? windowFrame : null
    ]
}

return { root, openOverview = function() { mode.set("overview"); message.set(""); bump() } }
