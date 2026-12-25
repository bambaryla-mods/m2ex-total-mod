// The Research window (UI module, 2026-11-21; docs/features/2026-11-21-school-research.md).
// A "Research" button in map_overlays' button stack (left column, row 4 on ultrawide; slot 11 in the 16:9 row) opens
// one window: the schools' proposals while an offer waits (one row per school: Accept, or Decline all), otherwise the
// research under way, the next offer and the ledger. It opens by itself when a new offer is made. Rules: ss63.research.
// Foreign Legion Agreements (2026-12-14, legion_agreements.nut): a researched agreement shows the choice page first - the
// nation, its units, the headquarters region - until the player signs or presses Later; the status page lists the legions.

let { sw, sh, flex } = require("daRg")
let Behaviors = require("daRg.behaviors")
let { Watched } = require("frp")
let ui = require("game.ui")
let { px, makeTxt, makeBtn } = require("ss63.ui_kit")

const FACTION = "commonwealth"
const W = 980
const H = 730        // four schools' cards + the agreement's + Decline all
const PENDING_H = 40 // one line more while an agreement waits beside an offer
const LEDGER_ROWS = 12
const CHOICE_W = 1280
const CHOICE_H = 760
const NATION_COLS = 4
const REGION_ROWS = 15
const LEGION_ROWS = 22

let INK = 0xFFF2E6C4
let DIM = 0xFFB0A488
let GOLD = 0xFFE8C66A
let WARN = 0xFFE8A060

let open = Watched(false)
let rev = Watched(0)
let message = Watched("")
let visible = Watched(false)
let waiting = Watched(false)   // an offer waits for an answer
let choosing = Watched(false)  // a researched agreement can be placed now
let later = Watched(false)     // the player put the choice off
let nation = Watched(null)
let region = Watched(null)
let regionPage = Watched(0)
local lastOfferSeen = -1
local lastOpenSeen = 0         // agreements to place when the window last opened for them
local frame = 0

function bump() {
    rev.set(rev.get() + 1)
}

function L() {
    return require("ss63.legion_agreements")
}

// can an agreement be placed now? freeRegions() walks every region, so only while one is open
function checkChoice() {
    let n = L().openCount()
    let can = n > 0 && L().freeRegions().len() > 0
    if (can != choosing.get())
        choosing.set(can)
    return can ? n : 0
}

::events.on("unloadCampaign", function(...) {
    lastOpenSeen = 0
    lastOfferSeen = -1
    message.set("")
    choosing.set(false)
    later.set(false)
    nation.set(null)
    region.set(null)
})

let covered = Watched(false)   // a letter is open: the window waits behind it

function sync() {
    try { covered.set(::ui.events.anyOpen() == true) } catch (_e) {}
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
                message.set("")
                open.set(true)
                bump()
            }
            if (show) {
                let n = checkChoice()
                if (n > lastOpenSeen) {    // a new agreement, or the first free region for a waiting one
                    later.set(false)
                    message.set("")
                    open.set(true)
                    bump()
                }
                lastOpenSeen = n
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
                children = c.agreement ? [
                    txt(c.name, { color = GOLD, fontSize = px(16) })
                    small(c.flavour, { color = DIM })
                    txt(c.effect)
                    small($"Takes {c.years} years;  {c.costText}", { color = WARN })
                ] : [
                    txt($"{c.schoolName}:  {c.name}", { color = GOLD, fontSize = px(16) })
                    small(c.flavour, { color = DIM })
                    txt($"{c.effect}   (step {c.step} of {c.cap}; {c.touches})")
                    small($"{COST_WORD[c.cost]} cost:  {c.costText}", { color = WARN })
                ]
            }
            btn("Accept", @() act(@() R.accept(id), c.agreement
                ? "No region is free for a headquarters any more." : "The proposal could not be accepted."))
        ]
    }
}

// an agreement the player put off, or one without a free region
function pendingLine() {
    if (choosing.get())
        return [btn("Place the Foreign Legion Agreement", function() {
            later.set(false)
            message.set("")
            bump()
        })]
    if (L().openCount() > 0)
        return [txt("A Foreign Legion Agreement waits: no region is free for a headquarters.", { color = WARN })]
    return []
}

function offerFace(v) {
    let R = require("ss63.research")
    let kids = pendingLine().extend([
        txt("The schools put their proposals to the Crown. Accept one; the others lapse.")
        small("A larger school finishes sooner, but its cost falls on more provinces.", { color = DIM })
    ])
    foreach (c in v.offer.cards)
        kids.append(cardRow(c))
    kids.append(btn("Decline all", @() act(@() R.decline(), "Nothing to decline.")))
    return kids
}

// --- the choice page ------------------------------------------------------------------------------------------------
function item(label, selected, w, onClick) {
    let state = Watched(0)
    return @() {
        watch = state
        size = [px(w), px(26)]
        behavior = Behaviors.Button
        onElemState = @(sf) state.set(sf)
        onClick = function(_evt) {
            onClick()
            message.set("")
            bump()
        }
        rendObj = ROBJ_BOX
        fillColor = selected ? 0xF0584218 : (state.get() & S_HOVER) ? 0xE02C2014 : 0xC01C140E
        borderColor = selected ? GOLD : 0xFF5A4C32
        borderWidth = px(1)
        borderRadius = px(3)
        padding = [0, px(8)]
        valign = ALIGN_CENTER
        clipChildren = true
        children = small(label, { color = selected ? 0xFFFFF4D0 : INK })
    }
}

function column(kids, extra = {}) {
    return { flow = FLOW_VERTICAL, gap = px(4), children = kids }.__update(extra)
}

// the nation's troops by tier: militia and professionals in one column, elites in the next (up to 30 units); a unit
// shows the Polish faith it asks for, in the warning colour when the chosen region's capital has less (`have`, null = none
// chosen)
function unitColumns(id, have) {
    if (id == null)
        return [small("Pick a nation to see its troops.", { color = DIM })]
    let AD = require("ss63.agreement_data")
    let u = AD.units?[id]
    return [[["militia", "Militia"], ["prof", "Professionals"]], [["elite", "Elites"]]].map(function(tiers) {
        let kids = []
        foreach (t in tiers) {
            let list = u?[t[0]] ?? []
            if (list.len() == 0)
                continue
            kids.append(txt(t[1], { color = GOLD }))
            foreach (n in list) {
                let need = AD.faith?[n] ?? 0
                kids.append(small($"  {::units.get(n)?.displayName ?? n}{need > 0 ? $"  ({need}%)" : ""}",
                    { color = have != null && have < need ? WARN : INK }))
            }
        }
        return column(kids, { size = [flex(), SIZE_TO_CONTENT], gap = px(2) })
    })
}

function choiceFace() {
    let A = L()
    let nations = A.unsigned()
    let regions = A.freeRegions()
    if (nation.get() != null && nations.indexof(nation.get()) == null)
        nation.set(null)
    if (region.get() != null && regions.indexof(region.get()) == null)
        region.set(null)
    let nid = nation.get()
    let rid = region.get()

    let rows = (nations.len() + NATION_COLS - 1) / NATION_COLS
    let cols = []
    for (local c = 0; c < NATION_COLS; ++c) {
        let kids = []
        for (local i = c * rows; i < nations.len() && i < (c + 1) * rows; ++i) {
            let n = nations[i]
            kids.append(item(A.labelOf(n), n == nid, 130, @() nation.set(n)))
        }
        cols.append(column(kids))
    }

    let pages = (regions.len() + REGION_ROWS - 1) / REGION_ROWS
    if (regionPage.get() >= pages)
        regionPage.set(pages > 0 ? pages - 1 : 0)
    let page = regionPage.get()
    let places = []
    for (local i = page * REGION_ROWS; i < regions.len() && i < (page + 1) * REGION_ROWS; ++i) {
        let r = regions[i]
        places.append(item($"{A.regionName(r)}  ({A.faithOf(r)}%)", r == rid, 250, @() region.set(r)))
    }
    if (pages > 1)
        places.append({
            flow = FLOW_HORIZONTAL
            gap = px(8)
            valign = ALIGN_CENTER
            children = [
                btn("<", @() regionPage.set(page > 0 ? page - 1 : pages - 1))
                small($"{page + 1}/{pages}")
                btn(">", @() regionPage.set(page + 1 < pages ? page + 1 : 0))
            ]
        })

    let ready = nid != null && rid != null
    let label = ready ? $"Sign with the {A.labelOf(nid)} legion, seat in {A.regionName(rid)}" : "Sign"
    return [
        txt("Our envoys are back: one foreign nation will serve the Crown. Choose the nation, and the region it makes its home.")
        small("An agreement is for good. Within 6 turns a castle is found in the region, in enemy hands: take it, and the legion musters there.", { color = DIM })
        small("Until it falls, the region's own professional and elite regiments cannot be raised either.", { color = DIM })
        small("In brackets: the share of Polish faith a unit needs in its province, and what the region's capital has now. Some units also wait for later times.", { color = DIM })
        {
            size = flex()
            flow = FLOW_HORIZONTAL
            gap = px(18)
            margin = [px(6), 0, 0, 0]
            children = [
                column([txt("Nation", { color = GOLD }), { flow = FLOW_HORIZONTAL, gap = px(5), children = cols }])
                { size = [flex(), SIZE_TO_CONTENT], flow = FLOW_HORIZONTAL, gap = px(8), children = unitColumns(nid, rid != null ? A.faithOf(rid) : null) }
                column([txt("Headquarters", { color = GOLD })].extend(places), { size = [px(250), SIZE_TO_CONTENT] })
            ]
        }
        {
            flow = FLOW_HORIZONTAL
            gap = px(12)
            children = [
                btn(label, function() {
                    let why = A.sign(nid, rid)
                    if (why == null) {
                        message.set($"The {A.labelOf(nid)} legion has its seat in {A.regionName(rid)}.")
                        nation.set(null)
                        region.set(null)
                        lastOpenSeen = checkChoice()
                    }
                    else
                        message.set($"Not signed: {why}.")
                    bump()
                }, { enabled = ready })
                btn("Later", function() {
                    later.set(true)
                    bump()
                })
            ]
        }
    ]
}

let STATE_TEXT = {
    awaited = @(_e) "a castle is being sought"
    enemy = @(e) e.holder != "" ? $"the castle is held by {e.holder}" : "the castle is in enemy hands"
    building = @(_e) "your castle is being built"
    waiting = @(_e) "waiting: the region is not wholly ours"
    ours = @(_e) "mustering"
}

function legionLines() {
    let list = L().list()
    if (list.len() == 0)
        return []
    let kids = [txt("Foreign legions", { color = GOLD })]
    foreach (i, e in list) {
        if (i >= LEGION_ROWS) {
            kids.append(small($"... and {list.len() - i} more", { color = DIM }))
            break
        }
        kids.append(small($"{e.label}, {e.regionName}:  {STATE_TEXT[e.state](e)}", { color = e.state == "enemy" || e.state == "waiting" ? WARN : INK }))
    }
    return kids
}

function statusFace(v) {
    let kids = pendingLine()
    let a = v.active
    if (a != null) {
        let left = a.endTurn - v.now
        kids.append(txt($"Under way: {a.name}{a.agreement ? "" : $" ({a.schoolName})"}", { color = GOLD, fontSize = px(17) }))
        kids.append(txt($"{a.effect}  -  {left} year(s) left"))
        kids.append(small($"Cost: {a.costText}", { color = WARN }))
    }
    else
        kids.append(txt("No research under way.", { color = GOLD, fontSize = px(17) }))
    kids.append(txt($"The schools will propose again in {v.nextOffer - v.now} year(s)."))
    let done = [small("Completed research:", { color = DIM })]
    if (v.ledger.len() == 0)
        done.append(small("none yet", { color = DIM }))
    let n = v.ledger.len()
    for (local i = n - 1; i >= 0 && i >= n - LEDGER_ROWS; --i) {
        let r = v.ledger[i]
        if (r.id == v.agreement.id) {
            done.append(small($"{r.turn}: {v.agreement.name}"))
            continue
        }
        let p = v.proposals?[r.id]
        done.append(small($"{r.turn}: {p?.name ?? r.id} (step {r.step})  -  {p?.effect ?? ""}"))
    }
    kids.append({
        size = [flex(), SIZE_TO_CONTENT]
        flow = FLOW_HORIZONTAL
        gap = px(20)
        children = [column(done, { size = [flex(), SIZE_TO_CONTENT] }), column(legionLines())]
    })
    return kids
}

function closeWindow() {
    message.set("")
    open.set(false)
}

function choiceOpen() {
    return choosing.get() && !later.get()
}

function windowBody() {
    local kids = null
    try {
        let v = require("ss63.research").view()
        kids = choiceOpen() ? choiceFace() : v.offer != null ? offerFace(v) : statusFace(v)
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
                    txt(choiceOpen() ? "A Foreign Legion Seeks a Home" : "Research of the Schools", { fontSize = px(22), color = 0xFFFFF4D0 })
                    { size = [flex(), 0] }
                    btn("Close", closeWindow)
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
    watch = [open, rev, message, choosing, later, waiting, regionPage]
    size = choiceOpen() ? [px(CHOICE_W), px(CHOICE_H)] : [px(W), px(waiting.get() && L().openCount() > 0 ? H + PENDING_H : H)]
    pos = [px(8), px(8)]
    rendObj = ROBJ_BOX
    fillColor = 0xF21A140C
    borderColor = GOLD
    borderWidth = px(2)
    borderRadius = px(6)
    stopMouse = true
    children = windowBody()
}

let star = @() waiting.get() || choosing.get()

function launcher() {
    let state = Watched(0)
    let mo = require("ss63.map_overlays")
    return @() {
        watch = [state, open, waiting, choosing]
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
        borderColor = open.get() || star() ? GOLD : 0xFFB89A5A
        borderWidth = px(star() ? 2 : 1)
        borderRadius = px(4)
        halign = ALIGN_CENTER
        valign = ALIGN_CENTER
        stopMouse = true
        children = small(star() ? "Research *" : "Research", { color = open.get() || star() ? 0xFFFFE8B0 : INK, fontSize = px(13) })
    }
}
let launchBtn = launcher()

let root = @() {
    watch = [visible, open, covered]
    size = [sw(100), sh(100)]
    children = [
        { behavior = Behaviors.RtPropUpdate, update = sync }
        visible.get() ? launchBtn : null
        visible.get() && open.get() && !covered.get() ? windowFrame : null
    ]
}

return { root, openWindow = function() { open.set(true); bump() }, closeWindow,
    laterForTest = function() { later.set(true); bump() }, pageForTest = @(n) regionPage.set(n),
    pickForTest = function(n, r) { nation.set(n); region.set(r); bump() } }   // dev hooks
