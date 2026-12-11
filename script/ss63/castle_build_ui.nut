// "Raise a castle" button (UI module, 2026-11-27; docs/features/2026-11-27-castle-placement-rework-design.md 6.3).
// While the player's selected Commonwealth army stands in the field, a small bar above the unit rack (above the dark-land
// plaque's slot) offers to raise a castle on the army's own tile: the price, or - greyed - why not here. Hidden inside a
// settlement or fort (a building army sits in its fort), at sea and without a general. Rules: ss63.castle_build (CORE).

let { sw, sh } = require("daRg")
let Behaviors = require("daRg.behaviors")
let { Watched } = require("frp")
let ui = require("game.ui")
let { px, bandLeft, makeTxt, makeBtn } = require("ss63.ui_kit")

const FACTION = "commonwealth"
const BAR_W = 760
const MIDDLE_H = 213   // the HD HUD's middle panel (art.nut campaign.middle.h)
let HIDDEN = ["inside a settlement or fort", "at sea", "no general"]

let info = Watched(null)     // { army, label, reason, ok }
let message = Watched("")
local frame = 0
local lastSig = ""

function B() {
    return require("ss63.castle_build")
}

function selectedArmy() {
    let ch = ui.cardManager()?.selectedCharacter
    if (ch == null || !ch.valid || ch.faction?.name != FACTION)
        return null
    return ch.bodyguard?.army ?? ch.army
}

function money(n) {
    let s = n.tostring()
    return s.len() > 3 ? $"{s.slice(0, s.len() - 3)},{s.slice(s.len() - 3)}" : s
}

function compute() {
    let a = selectedArmy()
    if (a == null)
        return { visible = false, label = "", reason = "no general", ok = false, army = null }
    let c = B().canBuild(a)
    let label = $"Raise a castle ({money(c.cost)})"
    return { visible = HIDDEN.indexof(c.reason) == null, label, reason = c.reason, ok = c.ok, army = a }
}

function sync() {
    if (++frame % 20 != 0)
        return {}
    local next = null
    try {
        if (ui.hud.screen() == "campaign") {
            let s = compute()
            if (s.visible)
                next = s
        }
    }
    catch (e) {
        error($"ss63.castle_build_ui: sync failed: {e}\n")
    }
    let sig = next == null ? "" : $"{next.label}|{next.reason}|{next.army?.index}"
    if (sig != lastSig) {
        if (next?.army?.index != info.get()?.army?.index)
            message.set("")
        lastSig = sig
        info.set(next)
    }
    return {}
}

// for tests and the button: order a castle with the selected army
function click() {
    let a = selectedArmy()
    let r = a == null ? { ok = false, reason = "no general" } : B().order(a)
    message.set(r.ok ? "The army digs in. The castle stands in 5 turns; the army stays to build it." : $"Not here: {r.reason}.")
    lastSig = "*"    // force the next sync to redraw, also when there is nothing left to show
    return r
}

// for tests: what the bar shows for the selected army right now
function state() {
    let s = compute()
    return { visible = s.visible, label = s.label, reason = s.reason }
}

let small = makeTxt(12)
let btn = makeBtn(makeTxt(13))

let bar = @() {
    watch = [info, message]
    pos = [bandLeft + ((px(1920) - px(BAR_W)) / 2).tointeger(), sh(100) - px(MIDDLE_H) - px(86) - px(44)]
    size = [px(BAR_W), SIZE_TO_CONTENT]
    rendObj = ROBJ_BOX
    fillColor = 0xEC1A140C
    borderColor = 0xFFE8C66A
    borderWidth = px(1)
    borderRadius = px(4)
    padding = [px(4), px(10)]
    flow = FLOW_VERTICAL
    gap = px(2)
    stopMouse = true
    children = info.get() == null ? null : [
        {
            flow = FLOW_HORIZONTAL
            gap = px(10)
            valign = ALIGN_CENTER
            children = [
                btn(info.get().label, @() click(), { enabled = info.get().ok })
                info.get().ok
                    ? small("here: 5 turns, the army stays to build it; upkeep as any castle", { color = 0xFFB0A488 })
                    : small($"not here: {info.get().reason}", { color = 0xFFE8A060 })
            ]
        }
        message.get() != "" ? small(message.get(), { color = 0xFFE8C66A }) : null
    ]
}

let root = @() {
    watch = info
    size = [sw(100), sh(100)]
    children = [
        { behavior = Behaviors.RtPropUpdate, update = sync }
        info.get() != null ? bar : null
    ]
}

return { root, state, click }
