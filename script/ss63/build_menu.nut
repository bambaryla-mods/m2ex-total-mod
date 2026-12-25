// The Build menu (UI module, 2026-12-18; docs/superpowers/specs/2026-12-18-outposts-design.md). It replaces "Raise a castle".
// While the player's selected Commonwealth army stands in the field, a small bar above the HUD's right-hand panel (moved
// there from the middle 2026-12-21) offers "Build here...", or - greyed - says why not here. Under it "Upgrade all" takes
// every unit of the army that is ready one step up (ss63.unit_upgrade); that row also shows in towns, forts and without a
// general, when there is something to upgrade: with a town or fort selected it is the garrison's. The button opens the window: the seven kinds of
// outpost_rules.nut with their price, upkeep and effect, a box for the name, and Build. Hidden inside a settlement or fort
// (a building army sits in its fort), at sea and without a general. Rules: ss63.castle_build (CORE).

let { sw, sh, flex, set_kb_focus } = require("daRg")
let Behaviors = require("daRg.behaviors")
let { Watched } = require("frp")
let ui = require("game.ui")
let { textField } = require("ui.forms")
let { px, bandLeft, makeTxt, makeBtn } = require("ss63.ui_kit")
let R = require("ss63.outpost_rules")

const FACTION = "commonwealth"
const BTN_W = 150
const WIN_W = 1400
let { campaign } = require("ui.art")       // the base HUD's own layout, 1080p px
let BAR_RIGHT = 1920 - (campaign.right?.w ?? 320) + 240                          // just left of the right-hand spire
let BAR_BOTTOM = campaign.right.h - (campaign.right?.solidY ?? 0) + 22           // clear of the faction ring and tabs
const GOLD = 0xFFE8C66A
const DIM = 0xFFB0A488
const WARN = 0xFFE8A060
let HIDDEN = ["inside a settlement or fort", "at sea", "no general"]

let info = Watched(null)       // { army, reason, ok, prov, build = the Build row shows, ups, upCost, poor }
let message = Watched("")
let open = Watched(false)
let kind = Watched("fortress")
let name = Watched("")
local suggested = ""           // the name the menu put in the box: it changes with the kind until the player types
local turn = 0                 // which of outpost_names' proposals that is ("Another name" takes the next)
local frame = 0
local lastSig = ""

function B() {
    return require("ss63.castle_build")
}

function UU() {
    return require("ss63.unit_upgrade")
}

function selectedArmy() {
    let ch = ui.cardManager()?.selectedCharacter
    if (ch == null || !ch.valid || ch.faction?.name != FACTION)
        return null
    return ch.bodyguard?.army ?? ch.army
}

// whose units "Upgrade all" takes: the selected army, else the garrison of the selected town or fort
function upgradeArmy() {
    let a = selectedArmy()
    if (a != null)
        return a
    let cm = ui.cardManager()
    let g = cm?.selectedSettlement?.army ?? cm?.selectedFort?.army
    return g?.faction?.name == FACTION ? g : null
}

// The unit cards keep a retyped unit's old picture until something else has been selected for a few frames (the engine
// refuses an empty selection). So: select another of our towns, and what was selected again BACK_FRAMES later (sync).
const BACK_FRAMES = 4
local back = null              // { slot, what, frames }
function refreshCards() {
    let cm = ui.cardManager()
    let slot = cm?.selectedCharacter != null ? "selectedCharacter" : cm?.selectedSettlement != null ? "selectedSettlement" : "selectedFort"
    let what = cm?[slot]
    let f = upgradeArmy()?.faction
    if (what == null || f == null)
        return
    let mine = slot == "selectedSettlement" ? what.name : null
    local other = f.capital
    for (local i = 0; i < f.settlementCount && (other == null || other.name == mine); ++i)
        other = f.settlement(i)
    if (other == null || other.name == mine)
        return
    cm.selectedSettlement = other
    back = { slot, what, frames = BACK_FRAMES }
}

function money(n) {
    let s = n.tostring()
    return s.len() > 3 ? $"{s.slice(0, s.len() - 3)},{s.slice(s.len() - 3)}" : s
}

// may the selected army build this kind here?
function compute(kindId) {
    let a = selectedArmy()
    if (a == null)
        return { visible = false, reason = "no general", ok = false, army = null, prov = null }
    let c = B().canBuild(a, kindId)
    return { visible = HIDDEN.indexof(c.reason) == null, reason = c.reason, ok = c.ok, army = a, prov = c.prov, points = c.points, turns = c.turns }
}

function closeMenu() {
    set_kb_focus(null)     // else the keys keep going to a box nobody sees
    open.set(false)
}

function suggest() {
    let prov = compute(kind.get()).prov
    let all = prov == null ? [""] : require("ss63.outpost_names").proposals(kind.get(), prov, selectedArmy()?.leader)
    let next = all[turn % all.len()]
    if (name.get() == suggested || name.get() == "")
        name.set(next)
    suggested = next
}

function pick(id) {
    kind.set(id)
    turn = 0
    suggest()
}

// "Another name": the next proposal, also over a typed one
function another() {
    ++turn
    name.set("")
    suggest()
}

function setName(text) {
    name.set(text)
}

function openMenu() {
    kind.set(B().limitReason("fortress", compute("fortress").prov) == "" ? "fortress" : "village")
    suggested = ""
    turn = 0
    name.set("")
    message.set("")
    open.set(true)
    suggest()
}

function sync() {
    if (back != null) {
        if (--back.frames <= 0) {
            let b = back
            back = null
            try {
                if (b.what.valid)
                    ui.cardManager()[b.slot] = b.what
            }
            catch (e) {
                error($"ss63.build_menu: reselect failed: {e}\n")
            }
        }
        return {}
    }
    if (++frame % 20 != 0)
        return {}
    local next = null
    try {
        if (ui.hud.screen() == "campaign") {
            let s = compute(open.get() ? kind.get() : "village")   // every kind costs the same or less than a fortress
            let a = upgradeArmy()
            let up = a == null ? null : UU().plan(a)
            let ups = up?.units.len() ?? 0
            if (s.visible || ups > 0 || (a != null && message.get() != "" && a.index == info.get()?.army.index))
                next = { army = a, reason = s.reason, ok = s.ok, prov = s.prov, points = s?.points ?? 0, turns = s?.turns ?? 0, build = s.visible, ups, upCost = up?.cost ?? 0,
                    poor = (up?.cost ?? 0) > (a?.faction.money ?? 0) }
        }
    }
    catch (e) {
        error($"ss63.build_menu: sync failed: {e}\n")
    }
    let sig = next == null ? "" : $"{next.reason}|{next.army?.index}|{next.prov}|{next.build}|{next.points}|{next.ups}|{next.upCost}|{next.poor}"
    if (sig != lastSig) {
        if (next?.army?.index != info.get()?.army?.index) {
            message.set("")
            if (open.get())
                closeMenu()      // another army, or none: the window belonged to the last one
        }
        lastSig = sig
        info.set(next)
    }
    return {}
}

// Upgrade all: one step up for every unit of the selected army that is ready, as far as the gold goes
function upgradeAll() {
    let a = upgradeArmy()
    if (a == null)
        return null
    let r = UU().upgradeAll(a)
    message.set(r.done == 0 ? (r.error ?? "Nothing to upgrade.")
        : $"Upgraded {r.done} unit{r.done == 1 ? "" : "s"} for {money(r.cost)} gold." + (r.left > 0 ? $" {r.left} left: {r.error}." : ""))
    lastSig = "*"
    if (r.done > 0)
        refreshCards()
    return r
}

// Build: the works start under the selected army; { ok, reason }
function confirm() {
    let a = selectedArmy()
    let r = a == null ? { ok = false, reason = "no general" } : B().order(a, kind.get(), name.get())
    if (r.ok)
        closeMenu()
    message.set(r.ok ? "" : $"Not here: {r.reason}.")      // begun: the army is in its fort now and the bar is gone
    lastSig = "*"    // force the next sync to redraw, also when there is nothing left to show
    return r
}

// for tests: what the bar and the window show right now
function state() {
    let s = compute(open.get() ? kind.get() : "village")
    let cap = require("ss63.castle_data").prov?[s.prov]?.capital ?? false
    return { visible = s.visible, reason = s.reason, ok = s.ok, open = open.get(), kind = kind.get(), name = name.get(),
        rows = R.KINDS.map(@(k) { id = k.id, price = R.cost(k.id, cap) }) }
}

let small = makeTxt(12)
let txt = makeTxt(14)
let title = makeTxt(20)
let btn = makeBtn(makeTxt(13))

// one row of the bar: a note, then the button at the right edge
function barRow(note, color, label, onClick, enabled) {
    return {
        flow = FLOW_HORIZONTAL
        gap = px(10)
        valign = ALIGN_CENTER
        children = [
            note == "" ? null : small(note, { color })
            btn(label, onClick, { enabled, size = [px(BTN_W), SIZE_TO_CONTENT] })
        ]
    }
}

function barBody() {
    let i = info.get()
    return {
        rendObj = ROBJ_BOX
        fillColor = 0xEC1A140C
        borderColor = GOLD
        borderWidth = px(1)
        borderRadius = px(4)
        padding = [px(6), px(8)]
        flow = FLOW_VERTICAL
        halign = ALIGN_RIGHT
        gap = px(5)
        stopMouse = true
        children = [
            i.build ? barRow(i.ok ? "" : $"not here: {i.reason}", WARN, "Build here...", openMenu, i.ok) : null
            barRow(i.ups == 0 ? "no unit is ready" : $"{i.ups} unit{i.ups == 1 ? "" : "s"}, {money(i.upCost)} gold",
                i.ups > 0 && i.poor ? WARN : DIM, "Upgrade all", @() upgradeAll(), i.ups > 0)
            message.get() != "" ? small(message.get(), { color = GOLD }) : null
        ]
    }
}

let bar = @() {
    watch = [info, message]
    size = [bandLeft + px(BAR_RIGHT), sh(100) - px(BAR_BOTTOM)]
    halign = ALIGN_RIGHT
    valign = ALIGN_BOTTOM
    children = info.get() == null ? null : barBody()
}

let COLS = [190, 90, 100, 920]

function kindRow(k, cap) {
    let sf = Watched(0)
    let id = k.id
    return @() {
        watch = [sf, kind]
        behavior = Behaviors.Button
        onElemState = @(s) sf.set(s)
        onClick = @(...) pick(id)
        rendObj = ROBJ_BOX
        fillColor = kind.get() == id ? 0xF05A4420 : (sf.get() & S_HOVER) ? 0xF03A2C18 : 0x00000000
        borderColor = kind.get() == id ? GOLD : 0xFF5A4C32
        borderWidth = px(1)
        borderRadius = px(3)
        padding = [px(6), px(8)]
        flow = FLOW_HORIZONTAL
        valign = ALIGN_CENTER
        children = [
            txt(k.label, { size = [px(COLS[0]), SIZE_TO_CONTENT] })
            txt(money(R.cost(id, cap)), { size = [px(COLS[1]), SIZE_TO_CONTENT] })
            txt(k.upkeep, { size = [px(COLS[2]), SIZE_TO_CONTENT] })
            small(k.effect, { size = [px(COLS[3]), SIZE_TO_CONTENT], color = DIM })
        ]
    }
}

let nameBox = textField(name, { width = px(420), maxChars = R.NAME_MAX })

function worksText(i) {
    let n = i?.turns ?? 0
    let when = n == 0 ? $"The army has {i?.points ?? 0} points and needs {R.WORK_POINTS}: 1 a unit and 1 for each chevron."
        : $"This army has {i.points} points: the works take {n} turn{n == 1 ? "" : "s"}, and it cannot move until they are done."
    return when + " What it builds can never be removed."
}

let window = @() {
    watch = [info, kind, message]
    hplace = ALIGN_CENTER
    pos = [0, sh(14)]
    size = [px(WIN_W), SIZE_TO_CONTENT]
    rendObj = ROBJ_BOX
    fillColor = 0xF41A140C
    borderColor = GOLD
    borderWidth = px(2)
    borderRadius = px(5)
    padding = px(16)
    flow = FLOW_VERTICAL
    gap = px(6)
    stopMouse = true
    children = [
        title("What shall the army build here?", { color = 0xFFFFF4D0 })
        {
            flow = FLOW_HORIZONTAL
            padding = [px(4), px(8), 0, px(8)]
            children = ["Kind", "Price", "Upkeep", "What it does"].map(@(h, i) small(h, { size = [px(COLS[i]), SIZE_TO_CONTENT], color = GOLD }))
        }
    ]
        .extend(R.KINDS.map(@(k) kindRow(k, require("ss63.castle_data").prov?[info.get()?.prov].capital ?? false)))
        .append(
            {
                flow = FLOW_HORIZONTAL
                gap = px(10)
                valign = ALIGN_CENTER
                padding = [px(8), 0, 0, 0]
                children = [txt("Name"), nameBox, btn("Another name", another), small($"or click the box and type; up to {R.NAME_MAX} letters", { color = DIM })]
            }
            small(worksText(info.get()), { color = WARN })
            {
                flow = FLOW_HORIZONTAL
                gap = px(10)
                valign = ALIGN_CENTER
                children = [
                    btn("Build", @() confirm(), { enabled = info.get()?.ok ?? false })
                    btn("Cancel", closeMenu)
                    info.get()?.ok ? null : small($"not here: {info.get()?.reason}", { color = WARN })
                    message.get() != "" ? small(message.get(), { color = GOLD }) : null
                ]
            }
        )
}

let root = @() {
    watch = [info, open]
    size = [sw(100), sh(100)]
    children = [
        { behavior = Behaviors.RtPropUpdate, update = sync }
        info.get() != null && !(open.get() && info.get().build) ? bar : null
        info.get()?.build && open.get() ? window : null
    ]
}

return { root, state, openMenu, pick, another, setName, confirm, upgradeAll, barInfo = @() info.get(), says = @() message.get() }
