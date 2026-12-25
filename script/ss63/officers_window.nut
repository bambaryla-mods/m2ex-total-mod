// "Officers' Commissions": where each general of the Sejm reports (UI module, 2026-12-24). Rules and state: ss63/officers.nut.
// Opens by itself when officers are waiting, behind any open letter, and from the Army window's "Post the officers". Pick a
// man in the upper rows, then a manor below; the choice moves on to the next man. Close only hides it.

let { sw, sh, flex } = require("daRg")
let Behaviors = require("daRg.behaviors")
let { Watched } = require("frp")
let { px, makeTxt, makeBtn } = require("ss63.ui_kit")

const W = 1220
const COLS = 3
const INK = 0xFFF2E6C4
const DIM = 0xFFA89A7A
const WARN = 0xFFE8A060
const GOLD = 0xFFE8C66A

let open = Watched(false)
let covered = Watched(false)
let man = Watched(0)
let rev = Watched(0)
let message = Watched("")
local lastSeq = -1
local lastTurn = -1

let txt = makeTxt(14)
let big = makeTxt(20)
let btn = makeBtn(txt)

function OF() {
    return require("ss63.officers")
}

function openWindow() {
    man.set(0)
    message.set("")
    open.set(true)
    rev.set(rev.get() + 1)
}

function sync() {
    try {
        covered.set(::ui.events.anyOpen() == true)
        let p = OF().pending()
        if (OF().seq() != lastSeq || (p != null && p.turn != lastTurn)) {
            lastSeq = OF().seq()
            if (p == null)
                open.set(false)
            else if (p.turn != lastTurn) {
                lastTurn = p.turn
                openWindow()
            }
            rev.set(rev.get() + 1)
        }
    }
    catch (_e) {}
    return {}
}

function choose(name) {
    let err = OF().choose(man.get(), name)
    message.set(err ?? "")
    if (err == null && man.get() + 1 < (OF().pending()?.men.len() ?? 0))
        man.set(man.get() + 1)
    rev.set(rev.get() + 1)
}

function body() {
    let p = OF().pending()
    if (p == null)
        return [txt("No officer is waiting.", { color = DIM }), btn("Close", @() open.set(false))]
    let names = require("ss63.sejm_data").schoolNames
    let short = @(prov) " ".join((prov ?? "").split("_").filter(@(w) w != "Province"))
    let list = OF().manors()
    let kids = [{
        size = [flex(), SIZE_TO_CONTENT]
        flow = FLOW_HORIZONTAL
        valign = ALIGN_CENTER
        gap = px(12)
        children = [
            big("Officers' Commissions", { color = 0xFFFFF4D0 })
            txt("Where shall each general report?", { color = DIM })
            { size = [flex(), 0] }
            btn("Close", @() open.set(false))
        ]
    }]
    foreach (i, m in p.men) {
        let idx = i
        let at = list.findvalue(@(x) x.name == m.at)
        let label = $"General {i + 1}, {names?[m.school] ?? m.school}"
        kids.append({
            flow = FLOW_HORIZONTAL
            valign = ALIGN_CENTER
            gap = px(12)
            children = [
                btn(man.get() == i ? $"[ {label} ]" : label, function() { man.set(idx); message.set("") }, { size = [px(260), SIZE_TO_CONTENT] })
                txt(at != null ? $"{at.shown}, {short(at.prov)}" : "a town of his school", { color = at != null ? GOLD : DIM })
            ]
        })
    }
    kids.append(txt($"Send General {man.get() + 1} to:", { color = GOLD }))
    let mine = p.men?[man.get()].at
    let cells = list.map(function(x) {
        let name = x.name
        let full = x.room <= 0 && name != mine
        let school = x.school == null ? "" : $", {names?[x.school] ?? x.school}"
        return {
            size = [px(390), SIZE_TO_CONTENT]
            flow = FLOW_VERTICAL
            children = [
                btn(name == mine ? $"[ {x.shown} ]" : x.shown, @() choose(name), { enabled = !full, size = [px(380), SIZE_TO_CONTENT] })
                txt($"{short(x.prov)}{school}, {x.units} unit{x.units == 1 ? "" : "s"}{full ? ", no room" : ""}", { color = full ? WARN : DIM, fontSize = px(12) })
            ]
        }
    })
    for (local i = 0; i < cells.len(); i += COLS)
        kids.append({ flow = FLOW_HORIZONTAL, children = cells.slice(i, i + COLS < cells.len() ? i + COLS : cells.len()) })
    kids.append(btn(mine == null ? "[ A town of his school ]" : "A town of his school", @() choose(null), { size = [px(380), SIZE_TO_CONTENT] }))
    kids.append({
        flow = FLOW_HORIZONTAL
        valign = ALIGN_CENTER
        gap = px(12)
        children = [
            btn("Send them", function() {
                message.set(OF().send() ?? "")
                rev.set(rev.get() + 1)
            })
            txt("Not sent this year, they go where they stand above.", { color = DIM })
            message.get() != "" ? txt(message.get(), { color = WARN }) : null
        ]
    })
    return kids
}

let frame = @() {
    watch = [open, man, rev, message]
    size = [px(W), SIZE_TO_CONTENT]
    pos = [px(8), px(8)]
    rendObj = ROBJ_BOX
    fillColor = 0xF21A140C
    borderColor = GOLD
    borderWidth = px(2)
    borderRadius = px(6)
    stopMouse = true
    flow = FLOW_VERTICAL
    gap = px(6)
    padding = px(14)
    children = (function() {
        try {
            return body()
        }
        catch (e) {
            error($"ss63.officers_window: draw failed: {e}\n")
            return [txt($"Error: {e}", { color = WARN }), btn("Close", @() open.set(false))]
        }
    })()
}

let root = @() {
    watch = [open, covered]
    size = [sw(100), sh(100)]
    children = [
        { behavior = Behaviors.RtPropUpdate, update = sync }
        open.get() && !covered.get() ? frame : null
    ]
}

::events.on("unloadCampaign", function(...) {
    open.set(false)
    lastSeq = -1
    lastTurn = -1
})

return { root, openWindow, choose, pick = @(i) man.set(i), isOpen = @() open.get() }
