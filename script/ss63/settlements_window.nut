// The Settlements window (UI module, 2026-12-21). A "Towns" button in map_overlays' stack opens it top-left, where the
// Army window opens (which closes).
//   By region  every realm region we hold something in: how many of its towns are ours and how many outposts of each kind
//              stand there ("1 +1" = one more being built). Hover a number for the names, click it for the list. The
//              column headers sort: click Foundry and the regions with one come first.
//   List       every town and outpost, or one kind, or one region: people, order, income, garrison, what it is building,
//              and Show, which selects it on the map. The name opens the game's own scroll (scroll_links.nut). The column headers sort here too.
// Rebuilt on open, on every click and every 60 frames while open. Data: ss63.outposts, ss63.castle_build (CORE).

let { sw, sh, flex } = require("daRg")
let Behaviors = require("daRg.behaviors")
let { Watched } = require("frp")
let ui = require("game.ui")
let U = require("ss63.util")
let { px, makeTxt, makeBtn } = require("ss63.ui_kit")
let R = require("ss63.outpost_rules")
let K = require("ss63.scroll_links")

const FACTION = "commonwealth"
const PAGE = 14
const W = 1290
const H = 600
const SHOW_LEFT = 10          // tiles: Show aims left of the place, so it stands clear of this window
const INK = 0xFFF2E6C4
const DIM = 0xFFB0A488
const FAINT = 0xFF6A5E4A
const GOLD = 0xFFE8C66A
const WARN = 0xFFE8A060

// the columns of both tabs: a town, then outpost_rules' kinds under names short enough for a column
let SHORT = { manor = "Manor", muster = "Muster" }
let KINDS = [{ id = "town", label = "Towns" }].extend(R.KINDS.map(@(k) { id = k.id, label = SHORT?[k.id] ?? k.label }))

let open = Watched(false)
let tab = Watched("regions")
let page = Watched(0)
let rev = Watched(0)
let visible = Watched(false)
let kindFilter = Watched("")     // "" = every kind
let regionFilter = Watched("")   // realm region name, "" = every region
let regionSort = Watched("name") // "name" or a kind
let listSort = Watched("name")   // a LIST column
local frame = 0

function bump() {
    rev.set(rev.get() + 1)
}

let aside = K.stepAside(function() {
    open.set(true)
    bump()
})

function sync() {
    let show = ui.hud.screen() == "campaign" && ::game.localFaction()?.name == FACTION
    aside.tick(show && !open.get())
    if (show != visible.get()) {
        visible.set(show)
        if (!show)
            open.set(false)
    }
    if (open.get() && ++frame % 60 == 0)
        bump()
    return {}
}

let txt = makeTxt(14)
let small = makeTxt(12)
let btn = makeBtn(makeTxt(13))
let nameLink = K.makeLink(txt)

// a town's or outpost's own scroll; on a narrow screen the window makes room and comes back after it
function openScroll(name) {
    let err = K.openTown(name)
    if (err != null)
        error($"ss63.settlements_window: {err}\n")
    else if (K.covers(px(8 + W))) {
        open.set(false)
        aside.start()
    }
}

function money(n) {
    let s = (n < 0 ? -n : n).tostring()
    let sign = n < 0 ? "-" : ""
    return s.len() > 3 ? $"{sign}{s.slice(0, s.len() - 3)},{s.slice(s.len() - 3)}" : $"{sign}{s}"
}

// --- data ---------------------------------------------------------------------------------------------------------------
function regionOf(prov) {
    return U.realms().byProvince?[prov]?.name ?? "Elsewhere"
}

// every town and outpost of ours and every outpost being built: [{ s (null = works), kind, name, region, works }]
function entries() {
    let O = require("ss63.outposts")
    let baseOf = require("ss63.city_names").baseOf
    let out = []
    let f = U.factionNamed(FACTION)
    for (local i = 0; i < (f?.settlementCount ?? 0); ++i) {
        let s = f.settlement(i)
        if (s == null)
            continue
        let site = O.siteOf(s)
        out.append({ s, kind = site?.kind ?? "town", name = O.shownOf(s.name) ?? baseOf(s), region = regionOf(::stratMap.region(s.regionId)?.name), works = null })
    }
    foreach (w in require("ss63.castle_build").buildsList())
        out.append({ s = null, kind = w.kind, name = w.title, region = regionOf(w.prov), works = w })
    return out
}

// [{ region, shown, total, cells = { kind -> { have, coming, names } } }]
function regionRows() {
    let rows = {}
    foreach (e in entries()) {
        if (!(e.region in rows))
            rows[e.region] <- { region = e.region, shown = require("ss63.city_names").regionShown(e.region), total = 0, cells = {} }
        let cells = rows[e.region].cells
        if (!(e.kind in cells))
            cells[e.kind] <- { have = 0, coming = 0, names = [] }
        let c = cells[e.kind]
        if (e.s != null)
            c.have++
        else
            c.coming++
        c.names.append(e.s != null ? e.name : $"{e.name} (being built)")
    }
    foreach (r in require("ss63.realm_data").regions)
        if (r.name in rows)
            rows[r.name].total = r.provinces.len()
    let out = rows.values()
    let k = regionSort.get()
    let score = @(r) (r.cells?[k].have ?? 0) * 100 + (r.cells?[k].coming ?? 0)
    out.sort(@(a, b) k == "name" ? a.shown <=> b.shown : (score(b) <=> score(a) || a.shown <=> b.shown))
    return out
}

function peopleOf(e) {
    return e.s?.population ?? 0
}

function menIn(e) {
    return e.s?.army?.unitCount ?? 0
}

// a town's income from the engine; an open outpost's is what outpost_turn gave us this turn, upkeep paid back included
function incomeOf(e, st) {
    return require("ss63.outposts").S()?.last?.sites?[e.s?.name ?? ""] ?? st?.netIncome
}

// what stands in the row's last column
function doing(e) {
    if (e.works != null)
        return e.works.paused ? "paused: the town is not ours" : $"ready in {e.works.left} turn{e.works.left == 1 ? "" : "s"}"
    let n = e.s.constructionQueueCount ?? 0
    let q = n == 0 ? null : e.s.queuedConstruction(0)
    if (q == null)
        return "-"
    let what = ::buildings.levelText(::buildings.level(q.buildingType, q.level), e.s.owner?.index ?? 0, 0)
    return $"{what} ({q.turnsRemaining})" + (n > 1 ? $" +{n - 1}" : "")
}

function listRows() {
    let k = kindFilter.get()
    let rg = regionFilter.get()
    let out = entries().filter(@(e) (k == "" || e.kind == k) && (rg == "" || e.region == rg))
    let by = listSort.get()
    if (by == "order" || by == "income")     // only these two need every settlement's figures
        foreach (e in out)
            e.st <- e.s?.stats()
    let low = by == "order"                  // the unhappiest first; money, people and men: the most first
    let value = @(e) by == "people" ? peopleOf(e) : by == "men" ? menIn(e) : by == "order" ? (e.st?.publicOrder ?? 9999) : (incomeOf(e, e.st) ?? -99999)
    out.sort(function(a, b) {
        local c = 0
        if (by == "region")
            c = a.region <=> b.region
        else if (by == "kind")
            c = KINDS.findindex(@(x) x.id == a.kind) <=> KINDS.findindex(@(x) x.id == b.kind)
        else if (by != "name")
            c = low ? value(a) <=> value(b) : value(b) <=> value(a)
        return c != 0 ? c : a.name <=> b.name
    })
    return out
}

// --- drawing ------------------------------------------------------------------------------------------------------------
// a clickable piece of text in a table
function link(label, w, onClick, extra = {}) {
    let state = Watched(0)
    let color = extra?.color ?? INK
    let tip = extra?.tip ?? ""
    return @() {
        watch = state
        size = [px(w), SIZE_TO_CONTENT]
        behavior = Behaviors.Button
        onElemState = @(sf) state.set(sf)
        onClick = @(_evt) onClick()
        onHover = @(on) ui.hud.tooltip(on ? tip : "")
        children = txt(label, { color = (state.get() & S_HOVER) ? 0xFFFFFFFF : color })
    }
}

function show(what) {
    tab.set(what)
    page.set(0)
    bump()
}

function openList(kind, region) {
    ui.hud.tooltip("")
    kindFilter.set(kind)
    regionFilter.set(region)
    show("list")
}

function sortHeader(label, w, which, key) {
    return link(which.get() == key ? $"{label} v" : label, w, function() { which.set(key); page.set(0); bump() }, { color = GOLD, tip = "Click to sort" })
}

const REGION_W = 260
const CELL_W = 120

function regionsBody() {
    let rows = regionRows()
    let kids = [{
        flow = FLOW_HORIZONTAL
        children = [sortHeader("Region", REGION_W, regionSort, "name")].extend(KINDS.map(@(k) sortHeader(k.label, CELL_W, regionSort, k.id)))
    }]
    let start = page.get() * PAGE
    foreach (row in rows.slice(start < rows.len() ? start : rows.len(), start + PAGE < rows.len() ? start + PAGE : rows.len())) {
        let r = row
        kids.append({
            flow = FLOW_HORIZONTAL
            padding = [px(5), 0]
            children = [link(r.shown, REGION_W, @() openList("", r.region), { tip = "Everything we hold here" })]
                .extend(KINDS.map(function(kind) {
                    let c = r.cells?[kind.id]
                    if (c == null)
                        return txt("-", { size = [px(CELL_W), SIZE_TO_CONTENT], color = FAINT })
                    let coming = c.coming > 0 ? $" +{c.coming}" : ""
                    return link(kind.id == "town" ? $"{c.have} of {r.total}" : $"{c.have}{coming}", CELL_W, @() openList(kind.id, r.region),
                        { tip = ", ".join(c.names), color = c.have > 0 ? INK : DIM })
                }))
        })
    }
    if (rows.len() == 0)
        kids.append(txt("We hold no town.", { color = DIM }))
    return { kids, count = rows.len(), footer = $"{rows.len()} regions. Hover a number for the names, click it for the list. +1 = one more being built." }
}

let LIST = [["name", "Name", 250], ["kind", "Kind", 120], ["region", "Region", 170], ["people", "People", 80], ["order", "Order", 70],
    ["income", "Income", 80], ["men", "Units", 60], ["", "Building now (turns)", 290]]

function showOnMap(e) {
    let x = e.s?.tileX ?? e.works.x
    let y = e.s?.tileY ?? e.works.y
    try {
        ::game.camera.jumpTo(x - SHOW_LEFT, y)
        if (e.s?.valid)
            ui.cardManager().selectedSettlement = e.s
    }
    catch (err) {
        error($"ss63.settlements_window: show failed: {err}\n")
    }
}

function listBody() {
    let rows = listRows()
    let labelOf = @(id) KINDS.findvalue(@(k) k.id == id).label
    let pick = @(id, label) btn(kindFilter.get() == id ? $"[ {label} ]" : label, function() { kindFilter.set(id); page.set(0); bump() })
    let kids = [
        {
            flow = FLOW_HORIZONTAL
            gap = px(6)
            children = [pick("", "All")].extend(KINDS.map(@(k) pick(k.id, k.label)))
                .append(regionFilter.get() == "" ? null : btn($"{require("ss63.city_names").regionShown(regionFilter.get())}  x",
                    function() { regionFilter.set(""); page.set(0); bump() }))
        }
        {
            flow = FLOW_HORIZONTAL
            children = LIST.map(@(c) c[0] == "" ? txt(c[1], { size = [px(c[2]), SIZE_TO_CONTENT], color = GOLD }) : sortHeader(c[1], c[2], listSort, c[0]))
        }
    ]
    let start = page.get() * PAGE
    foreach (row in rows.slice(start < rows.len() ? start : rows.len(), start + PAGE < rows.len() ? start + PAGE : rows.len())) {
        let e = row
        let st = e?.st ?? e.s?.stats()
        let order = st?.publicOrder
        let income = incomeOf(e, st)
        let values = [
            [e.name, e.s == null ? DIM : INK],
            [e.kind == "town" ? (e.s?.levelName ?? "Town") : labelOf(e.kind), INK],
            [require("ss63.city_names").regionShown(e.region), INK],
            [e.s == null ? "-" : money(e.s.population), INK],
            [order == null ? "-" : $"{order}%", order != null && order < 80 ? WARN : INK],
            [income == null ? "-" : money(income), income != null && income < 0 ? WARN : INK],
            [e.s == null ? "-" : $"{menIn(e)}", INK],
            [doing(e), DIM]
        ]
        kids.append({
            flow = FLOW_HORIZONTAL
            valign = ALIGN_CENTER
            children = values.map(@(v, i) i == 0 && e.s != null
                    ? nameLink(v[0], @() openScroll(e.s.name), { size = [px(LIST[i][2]), SIZE_TO_CONTENT], color = v[1] })
                    : txt(v[0], { size = [px(LIST[i][2]), SIZE_TO_CONTENT], color = v[1] }))
                .append(btn("Show", @() showOnMap(e), { size = [px(70), px(25)] }))
        })
    }
    if (rows.len() == 0)
        kids.append(txt("None. Outposts are built by an army in the field: Build here...", { color = DIM }))
    return { kids, count = rows.len(), footer = $"{rows.len()} places. Click a name for its scroll, a column to sort. (3) +2 = done in 3 turns, 2 more waiting." }
}

function windowBody() {
    local body = null
    try {
        body = tab.get() == "list" ? listBody() : regionsBody()
    }
    catch (e) {
        error($"ss63.settlements_window: draw failed: {e}\n")
        body = { kids = [txt($"Error: {e}", { color = WARN })], footer = "", count = 0 }
    }
    let pages = (body.count + PAGE - 1) / PAGE
    let turn = @(by) function() { page.set(page.get() + by); bump() }
    return {
        size = flex()
        flow = FLOW_VERTICAL
        gap = px(8)
        padding = px(16)
        children = [
            {
                size = [flex(), SIZE_TO_CONTENT]
                flow = FLOW_HORIZONTAL
                gap = px(12)
                children = [
                    txt("Settlements", { fontSize = px(22), color = 0xFFFFF4D0 })
                    btn(tab.get() == "regions" ? "[ By region ]" : "By region", @() show("regions"))
                    btn(tab.get() == "list" ? "[ List ]" : "List", @() openList("", ""))
                    { size = [flex(), 0] }
                    btn("Close", @() open.set(false))
                ]
            }
            {
                size = flex()
                flow = FLOW_VERTICAL
                gap = px(4)
                clipChildren = true
                children = body.kids
            }
            {
                flow = FLOW_HORIZONTAL
                gap = px(12)
                valign = ALIGN_CENTER
                children = [
                    pages > 1 ? btn("< Prev", turn(-1), { enabled = page.get() > 0 }) : null
                    pages > 1 ? txt($"page {page.get() + 1} of {pages}", { color = DIM }) : null
                    pages > 1 ? btn("Next >", turn(1), { enabled = page.get() + 1 < pages }) : null
                    small(body.footer, { color = DIM })
                ]
            }
        ]
    }
}

let windowFrame = @() {
    watch = [open, rev]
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

function openPanel(which = "regions") {
    try { require("ss63.army_panel").closePanel() } catch (_e) {}     // it sits in the same place
    kindFilter.set("")
    regionFilter.set("")
    open.set(true)
    show(which)
}

function launcher() {
    let state = Watched(0)
    let mo = require("ss63.map_overlays")
    return @() {
        watch = [state, open]
        pos = mo.btnPos(mo.SIDE_MODE ? 7 : 12)
        size = [px(86), px(24)]
        behavior = Behaviors.Button
        onElemState = @(sf) state.set(sf)
        onClick = @(_evt) open.get() ? open.set(false) : openPanel()
        onHover = @(on) ui.hud.tooltip(on ? "Our towns and outposts: which regions have a foundry, an inn, a monastery" : "")
        rendObj = ROBJ_BOX
        fillColor = open.get() ? 0xE0503C1C : (state.get() & S_HOVER) ? 0xE02C2014 : 0xC01C140E
        borderColor = open.get() ? GOLD : 0xFFB89A5A
        borderWidth = px(1)
        borderRadius = px(4)
        halign = ALIGN_CENTER
        valign = ALIGN_CENTER
        stopMouse = true
        children = small("Towns", { color = open.get() ? 0xFFFFE8B0 : INK, fontSize = px(13) })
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

return { root, openPanel, openList, closePanel = @() open.set(false), isOpen = @() open.get(), regionRows, listRows, listSort, regionSort }
