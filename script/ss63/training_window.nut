// The training grounds window (UI module, 2026-12-24). Every rule and all data: ss63/training.nut (CORE).
// One tab per mustering ground; the units of its province's school our cities have ready, each with its card, price, the
// number ready and - / +; the army's size and price. Every ground keeps its own choice, and Train orders all of them at once
// (2026-12-25); what one army takes is no longer ready for the others. While an army is in training: its units, the turns left, and
// Call off (in the turn of the order) or Collect (when units wait for room). Opened from the Army window.

let { sw, sh, flex, Picture } = require("daRg")
let { Watched } = require("frp")
let { px, makeTxt, makeBtn } = require("ss63.ui_kit")

const CW = "commonwealth"
const W = 1320
const COLS = 3
const CELL_W = 428
const ROW_H = 44
const TABS_A_ROW = 4
const DIM = 0xFFA89A7A
const WARN = 0xFFE8A060
const GOLD = 0xFFE8C66A

let open = Watched(false)
let rev = Watched(0)
let message = Watched("")
local sel = null        // the chosen ground's internal name
local plans = {}        // ground's internal name -> { unit type -> number }: the armies not ordered yet
local stocks = {}       // school -> training.stock(), read when first looked at and dropped by reload()
local drawnTurn = -1
let cards = {}

let txt = makeTxt(14)
let small = makeTxt(12)
let big = makeTxt(20)
let btn = makeBtn(txt)
let sbtn = makeBtn(small)

function T() {
    return require("ss63.training")
}

function money(n) {
    return require("ss63.annals").thousands(n)
}

function refresh() {
    rev.set(rev.get() + 1)
}

function ground() {
    return T().grounds().findvalue(@(s) s.name == sel)
}

function stockOf(school) {
    if (!(school in stocks))
        stocks[school] <- T().stock(school)
    return stocks[school]
}

function choose(name) {
    sel = name
    message.set("")
    refresh()
}

// the pools read anew, the plans cut to what is left
function reload() {
    stocks = {}
    plans = T().fit(plans, stockOf)
    drawnTurn = T().turnNow()
    if (ground() == null) {
        let gs = T().grounds()
        sel = gs.len() > 0 ? gs[0].name : null
    }
}

function openWindow() {
    reload()
    choose(sel)
    open.set(true)
}

// what the armies planned for the other grounds take of a unit type
function elsewhere(t) {
    local n = 0
    foreach (name, picks in plans)
        if (name != sel)
            n += picks?[t] ?? 0
    return n
}

function cardOf(ut) {
    if (!(ut in cards)) {
        local path = null
        try { path = ::units.get(ut)?.cardPath(CW) } catch (_e) {}
        cards[ut] <- path != null && path != "" ? path : null
    }
    return cards[ut]
}

function cardView(ut, lit = true) {
    let path = cardOf(ut)
    return path == null ? { size = [px(30), px(40)] }
        : { rendObj = ROBJ_IMAGE, image = Picture(path), size = [px(30), px(40)], color = lit ? 0xFFFFFFFF : 0xFF8A8A8A }
}

// left = how many of the type this ground may have, n = the size of its army
function step(t, delta, left, n) {
    if (!(sel in plans))
        plans[sel] <- {}
    let picks = plans[sel]
    let now = picks?[t] ?? 0
    message.set("")
    if (delta > 0 && now >= left)
        message.set(elsewhere(t) > 0 ? "The other armies you plan take the rest of them" : "No city has another one ready")
    else if (delta > 0 && n >= T().MAX)
        message.set($"An army holds {T().MAX} units")
    else if (now + delta >= 0)
        picks[t] <- now + delta
    refresh()
}

function cell(e, n) {
    let t = e.t
    let now = plans?[sel]?[t] ?? 0
    let left = e.left - elsewhere(t)
    let xp = e.lots[0].xp
    return {
        size = [px(CELL_W), px(ROW_H)]
        flow = FLOW_HORIZONTAL
        valign = ALIGN_CENTER
        gap = px(6)
        children = [
            cardView(t, now > 0)
            {
                size = [px(258), SIZE_TO_CONTENT]
                flow = FLOW_VERTICAL
                clipChildren = true
                children = [
                    small(e.name, { color = now > 0 ? 0xFFFFF4D0 : 0xFFF2E6C4 })
                    small($"{money(e.lots[0].cost)} florins, {left} ready{xp > 0 ? $", up to {xp} chevron{xp == 1 ? "" : "s"}" : ""}", { color = DIM })
                ]
            }
            sbtn("-", @() step(t, -1, left, n), { enabled = now > 0 })
            txt($"{now}", { size = [px(24), SIZE_TO_CONTENT], halign = ALIGN_CENTER, color = now > 0 ? GOLD : DIM })
            sbtn("+", @() step(t, 1, left, n))
        ]
    }
}

function grid(cells) {
    let rows = []
    for (local i = 0; i < cells.len(); i += COLS)
        rows.append({ flow = FLOW_HORIZONTAL, children = cells.slice(i, i + COLS < cells.len() ? i + COLS : cells.len()) })
    return rows
}

function act(err) {
    reload()
    choose(sel)
    message.set(err ?? "")
}

function trainingBody(g, o) {
    let left = o.due - T().turnNow()
    let counts = {}
    let types = []      // dearest first, as they were taken
    foreach (u in o.units) {
        if (!(u.t in counts))
            types.append(u.t)
        counts[u.t] <- (counts?[u.t] ?? 0) + 1
    }
    let cells = []
    foreach (t in types)
        cells.append({
            size = [px(CELL_W), px(ROW_H)]
            flow = FLOW_HORIZONTAL
            valign = ALIGN_CENTER
            gap = px(8)
            children = [cardView(t), txt($"{counts[t]} x"), small(::units.get(t)?.displayName ?? t)]
        })
    let kids = [txt(left > 0 ? $"{o.units.len()} units in training, ready in {left} {left == 1 ? "turn" : "turns"}"
        : $"{o.units.len()} trained units wait for room in the garrison", { color = left > 0 ? GOLD : WARN })]
    kids.extend(grid(cells))
    let foot = []
    if (T().cancelable(g))
        foot.append(btn("Call off", @() act(T().cancel(g))), txt($"All {money(o.cost)} florins come back, this turn only.", { color = DIM }))
    else if (left <= 0)
        foot.append(btn("Collect", @() act(T().release(g) > 0 ? null : (g.siegeCount ?? 0) > 0 ? "The grounds are besieged" : "There is no room in the garrison")))
    else
        foot.append(txt("If the grounds fall, the army is lost.", { color = DIM }))
    kids.append({ flow = FLOW_HORIZONTAL, valign = ALIGN_CENTER, gap = px(12), children = foot })
    return kids
}

function orderBody(g, all) {
    let why = T().closed(g)
    if (why != null)
        return [txt(why, { color = WARN })]
    let st = stockOf(T().schoolOf(g))
    let n = all.by?[g.name]?.n ?? 0
    let kids = []
    if (st.len() == 0)
        kids.append(txt("No city has a unit of this school ready.", { color = WARN }))
    kids.extend(grid(st.map(@(e) cell(e, n))))
    kids.append({
        flow = FLOW_HORIZONTAL
        valign = ALIGN_CENTER
        gap = px(12)
        children = [
            txt($"This army: {n} / {T().MAX} units, {money(all.by?[g.name]?.cost ?? 0)} florins", { color = GOLD })
            btn("Clear", function() { plans.$rawdelete(sel); message.set(""); refresh() }, { enabled = n > 0 })
        ]
    })
    return kids
}

// every planned army and the one button that orders them all
function trainRow(all) {
    let gold = ::game.localFaction()?.money ?? 0
    let armies = all.by.len()
    let block = all.n == 0 ? "Choose units for one or more of the grounds above, one army in each."
        : all.cost > gold ? (armies == 1 ? "We cannot pay for this army" : "We cannot pay for all of them") : null
    return {
        flow = FLOW_HORIZONTAL
        valign = ALIGN_CENTER
        gap = px(12)
        children = [
            btn(armies > 1 ? $"Train all {armies} armies" : "Train", @() act(T().order(plans)), { enabled = block == null })
            txt($"{all.n} {all.n == 1 ? "unit" : "units"}, {money(all.cost)} of {money(gold)} florins", { color = GOLD })
            txt(block ?? $"They leave the cities now and stand in their grounds in {T().TURNS} turns.", { color = DIM })
        ]
    }
}

// what a ground's tab says after its name
function tabNote(s, all) {
    let o = T().orderOf(s)
    let n = all.by?[s.name]?.n ?? 0
    let left = o == null ? 0 : o.due - T().turnNow()
    return o != null ? (left > 0 ? $", {left} {left == 1 ? "turn" : "turns"}" : ", waiting") : n > 0 ? $", {n}/{T().MAX}" : ""
}

function body() {
    let kids = [{
        size = [flex(), SIZE_TO_CONTENT]
        flow = FLOW_HORIZONTAL
        valign = ALIGN_CENTER
        gap = px(12)
        children = [
            big("Train an Army", { color = 0xFFFFF4D0 })
            txt("from the recruitment pools of all our cities", { color = DIM })
            { size = [flex(), 0] }
            btn("Close", @() open.set(false))
        ]
    }]
    let gs = T().grounds()
    if (gs.len() == 0) {
        kids.append(txt("The Commonwealth has no mustering grounds. An army in the field builds them: select one and press Build.", { color = WARN }))
        return kids
    }
    if (T().turnNow() != drawnTurn || ground() == null)     // left open over a turn, or the ground fell
        reload()
    let all = T().quoteAll(plans, stockOf)
    let tabs = gs.map(function(s) {
        let name = s.name
        let sc = T().schoolOf(s)
        let label = $"{s.displayName} ({sc == null ? "no school" : T().schoolLabel(sc)}{tabNote(s, all)})"
        return btn(name == sel ? $"[ {label} ]" : label, @() choose(name))
    })
    for (local i = 0; i < tabs.len(); i += TABS_A_ROW)
        kids.append({ flow = FLOW_HORIZONTAL, gap = px(8), children = tabs.slice(i, i + TABS_A_ROW < tabs.len() ? i + TABS_A_ROW : tabs.len()) })
    let g = ground()
    let o = T().orderOf(g)
    kids.extend(o != null ? trainingBody(g, o) : orderBody(g, all))
    if (all.n > 0 || gs.findvalue(@(s) T().closed(s) == null) != null)
        kids.append(trainRow(all))
    if (message.get() != "")
        kids.append(txt(message.get(), { color = WARN }))
    return kids
}

let frame = @() {
    watch = [open, rev, message]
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
            error($"ss63.training_window: draw failed: {e}\n")
            return [txt($"Error: {e}", { color = WARN }), btn("Close", @() open.set(false))]
        }
    })()
}

let root = @() {
    watch = open
    size = [sw(100), sh(100)]
    children = open.get() ? frame : null
}

::events.on("unloadCampaign", function(...) {
    open.set(false)
    sel = null
    plans = {}
    stocks = {}
})
// the window would show last turn's pools
::events.on("FactionTurnEnd", function(...) { if (open.get()) open.set(false) })

return { root, openWindow, isOpen = @() open.get(), choose, step }
