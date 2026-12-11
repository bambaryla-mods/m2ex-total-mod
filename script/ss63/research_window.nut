// The Research window (UI module, 2026-11-21; docs/features/2026-11-21-school-research.md).
// A "Research" button in map_overlays' button stack (left column, row 4 on ultrawide; slot 11 in the 16:9 row) opens
// one window: the schools' proposals while an offer waits (one row per school: Accept, or Decline all), otherwise the
// research under way, the next offer and the ledger. It opens by itself when a new offer is made. Rules: ss63.research.

let { sw, sh, flex } = require("daRg")
let Behaviors = require("daRg.behaviors")
let { Watched } = require("frp")
let ui = require("game.ui")
let { px, makeTxt, makeBtn } = require("ss63.ui_kit")

const FACTION = "commonwealth"
const W = 980
const H = 600
const LEDGER_ROWS = 12

let INK = 0xFFF2E6C4
let DIM = 0xFFB0A488
let GOLD = 0xFFE8C66A
let WARN = 0xFFE8A060

let open = Watched(false)
let rev = Watched(0)
let message = Watched("")
let visible = Watched(false)
let waiting = Watched(false)   // an offer waits for an answer
local lastOfferSeen = -1
local frame = 0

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
    if (++frame % 30 == 0) {
        try {
            let t = require("ss63.research").view().offer?.turn
            let w = t != null
            if (w != waiting.get())
                waiting.set(w)
            if (t != null && t != lastOfferSeen && show) {
                lastOfferSeen = t
                open.set(true)
                bump()
            }
        }
        catch (_e) {}
        if (open.get() && frame % 90 == 0)
            bump()
    }
    return {}
}

let txt = makeTxt(14)
let small = makeTxt(12)
let btn = makeBtn(txt)

function act(fn, failMsg) {
    let ok = fn()
    message.set(ok ? "" : failMsg)
    bump()
}

let COST_WORD = { E = "Economy", O = "Order", A = "Army" }

function cardRow(c) {
    let R = require("ss63.research")
    let id = c.id
    return {
        size = [flex(), SIZE_TO_CONTENT]
        rendObj = ROBJ_BOX
        fillColor = 0x80100C08
        borderColor = 0xFF5A4C32
        borderWidth = px(1)
        borderRadius = px(4)
        padding = px(10)
        flow = FLOW_HORIZONTAL
        gap = px(14)
        valign = ALIGN_CENTER
        children = [
            {
                size = [flex(), SIZE_TO_CONTENT]
                flow = FLOW_VERTICAL
                gap = px(3)
                children = [
                    txt($"{c.schoolName}:  {c.name}", { color = GOLD, fontSize = px(16) })
                    small(c.flavour, { color = DIM })
                    txt($"{c.effect}   (step {c.step} of {c.cap}; {c.touches})")
                    small($"{COST_WORD[c.cost]} cost:  {c.costText}", { color = WARN })
                ]
            }
            btn("Accept", @() act(@() R.accept(id), "The proposal could not be accepted."))
        ]
    }
}

function offerFace(v) {
    let R = require("ss63.research")
    let kids = [
        txt("The schools put their proposals to the Crown. Accept one; the others lapse.")
        small("A larger school finishes sooner, but its cost falls on more provinces.", { color = DIM })
    ]
    foreach (c in v.offer.cards)
        kids.append(cardRow(c))
    kids.append(btn("Decline all", @() act(@() R.decline(), "Nothing to decline.")))
    return kids
}

function statusFace(v) {
    let kids = []
    let a = v.active
    if (a != null) {
        let left = a.endTurn - v.now
        kids.append(txt($"Under way: {a.name} ({a.schoolName})", { color = GOLD, fontSize = px(17) }))
        kids.append(txt($"{a.effect}  -  {left} year(s) left"))
        kids.append(small($"Cost: {a.costText}", { color = WARN }))
    }
    else
        kids.append(txt("No research under way.", { color = GOLD, fontSize = px(17) }))
    kids.append(txt($"The schools will propose again in {v.nextOffer - v.now} year(s)."))
    kids.append(small("Completed research:", { color = DIM }))
    if (v.ledger.len() == 0)
        kids.append(small("none yet", { color = DIM }))
    let n = v.ledger.len()
    for (local i = n - 1; i >= 0 && i >= n - LEDGER_ROWS; --i) {
        let r = v.ledger[i]
        let p = v.proposals?[r.id]
        kids.append(small($"{r.turn}: {p?.name ?? r.id} (step {r.step})  -  {p?.effect ?? ""}"))
    }
    return kids
}

function windowBody() {
    local kids = null
    try {
        let v = require("ss63.research").view()
        kids = v.offer != null ? offerFace(v) : statusFace(v)
    }
    catch (e) {
        error($"ss63.research_window: draw failed: {e}\n")
        kids = [txt($"Error: {e}", { color = WARN })]
    }
    return {
        size = flex()
        flow = FLOW_VERTICAL
        gap = px(8)
        padding = px(16)
        children = [
            {
                size = [flex(), SIZE_TO_CONTENT]
                flow = FLOW_HORIZONTAL
                children = [
                    txt("Research of the Schools", { fontSize = px(22), color = 0xFFFFF4D0 })
                    { size = [flex(), 0] }
                    btn("Close", @() open.set(false))
                ]
            }
            {
                size = flex()
                flow = FLOW_VERTICAL
                gap = px(6)
                clipChildren = true
                children = kids
            }
            message.get() != "" ? txt(message.get(), { color = WARN }) : null
        ]
    }
}

let windowFrame = @() {
    watch = [open, rev, message]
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
        watch = [state, open, waiting]
        pos = mo.btnPos(mo.SIDE_MODE ? 6 : 11)
        size = [px(86), px(24)]
        behavior = Behaviors.Button
        onElemState = @(sf) state.set(sf)
        onClick = function(_evt) {
            open.set(!open.get())
            message.set("")
            bump()
        }
        onHover = @(on) ui.hud.tooltip(on ? "Research: the schools' proposals and the work under way" : "")
        rendObj = ROBJ_BOX
        fillColor = open.get() ? 0xE0503C1C : (state.get() & S_HOVER) ? 0xE02C2014 : 0xC01C140E
        borderColor = open.get() || waiting.get() ? GOLD : 0xFFB89A5A
        borderWidth = px(waiting.get() ? 2 : 1)
        borderRadius = px(4)
        halign = ALIGN_CENTER
        valign = ALIGN_CENTER
        stopMouse = true
        children = small(waiting.get() ? "Research *" : "Research", { color = open.get() || waiting.get() ? 0xFFFFE8B0 : INK, fontSize = px(13) })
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

return { root, openWindow = function() { open.set(true); bump() }, closeWindow = @() open.set(false) }
