// The Army window (UI module, 2026-11-19; FEATURES_army.md 1.5, 2.7, 3.5).
// An "Army" button in map_overlays' button stack (slot 5) opens a window top-left with four tabs:
//   Honours     every honoured regiment, its roll (place, year, odds, losses, heroic) and its chevron floor
//   Volunteers  every volunteer company, its home town, the end of its term, and - while it asks to go home -
//               the three answers (pay / hold by force / let go)
// Underlined names open the game's own scrolls (scroll_links.nut): a general, the town he is in, a volunteer company's home.
// Data: ss63.honours, ss63.volunteers (CORE). Rebuilt on open, on every click and every 60 frames while open.

let { sw, sh, flex } = require("daRg")
let Behaviors = require("daRg.behaviors")
let { Watched } = require("frp")
let ui = require("game.ui")
let { px, makeTxt, makeBtn } = require("ss63.ui_kit")
let K = require("ss63.scroll_links")

const FACTION = "commonwealth"
const SLOT = 5
const PAGE = 14
const W = 1290
const H = 600

let open = Watched(false)
let tab = Watched("honours")
let page = Watched(0)
let rev = Watched(0)
let message = Watched("")
let visible = Watched(false)
local frame = 0
local resumeAfterGuard = false // the window closed itself for the bodyguard window: reopen once that one closes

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
    if (resumeAfterGuard && !require("ss63.bodyguards").isOpen()) {
        resumeAfterGuard = false
        if (show) {
            open.set(true)
            bump()
        }
    }
    return {}
}

let txt = makeTxt(14)
let small = makeTxt(12)
let btn = makeBtn(txt)
let link = K.makeLink(txt)

// open a scroll (fn returns an error string or null); on a narrow screen the window makes room and comes back after it
function toScroll(fn, id) {
    let err = fn(id)
    message.set(err ?? "")
    if (err == null && K.covers(px(8 + W))) {
        open.set(false)
        aside.start()
    }
    bump()
}
let ROMAN = ["", "I", "II", "III"]
let INK = 0xFFF2E6C4
let DIM = 0xFFB0A488
let GOLD = 0xFFE8C66A
let WARN = 0xFFE8A060

function yearOf(turn) {
    let c = ::game.campaign()
    if (c == null)
        return turn
    return $"CF {(c.year + (turn - c.turnNumber)).tointeger()}"
}

function pct(v) {
    return (v * 100 + 0.5).tointeger()
}

// --- Honours tab ------------------------------------------------------------------------------------------------------
function honourRows() {
    let H_ = require("ss63.honours")
    let L = require("ss63.battle_ledger")
    let rows = []
    foreach (key, e in H_.all()) {
        if (e.roll.len() == 0)
            continue
        let u = e.gone == null ? L.findUnit(key) : null
        let name = u?.name ?? H_.decorate(key, e.stem)
        let lines = e.roll.map(@(r) $"{r.shown} {yearOf(r.turn)}   1:{(r.odds * 10 + 0.5).tointeger() / 10.0}   -{pct(r.cost)}%{r.heroic ? "   heroic" : ""}")
        rows.append({ name, lines, floor = e.floor, gone = e.gone != null, last = e.roll[e.roll.len() - 1].turn })
    }
    // serving regiments first, the gone ones at the end; each part by the latest honour
    rows.sort(function(a, b) {
        let g = (a.gone ? 1 : 0) <=> (b.gone ? 1 : 0)
        return g != 0 ? g : b.last <=> a.last
    })
    return rows
}

function honoursBody() {
    let rows = honourRows()
    let start = page.get() * PAGE
    let kids = [
        {
            flow = FLOW_HORIZONTAL
            children = [
                txt("Regiment", { size = [px(500), SIZE_TO_CONTENT], color = GOLD })
                txt("Honours", { size = [px(340), SIZE_TO_CONTENT], color = GOLD })
                txt("Floor", { color = GOLD })
            ]
        }
    ]
    local n = 0
    for (local i = start; i < rows.len() && n < PAGE; ++i) {
        let r = rows[i]
        n++
        kids.append({
            flow = FLOW_HORIZONTAL
            children = [
                txt(r.gone ? $"{r.name}  (gone)" : r.name, { size = [px(500), SIZE_TO_CONTENT], color = r.gone ? DIM : INK })
                {
                    size = [px(340), SIZE_TO_CONTENT]
                    flow = FLOW_VERTICAL
                    children = r.lines.map(@(l) small(l, { color = r.gone ? DIM : INK }))
                }
                txt(r.gone ? "-" : ROMAN[r.floor < 4 ? r.floor : 3], { color = GOLD })
            ]
        })
    }
    if (rows.len() == 0)
        kids.append(txt("No regiment has earned a battle honour yet. Honours come from hard victories: outnumbered, or bloody, or close.", { color = DIM }))
    local total = 0
    foreach (r in rows)
        total += r.lines.len()
    return { kids, footer = $"{rows.len()} regiments, {total} honours. Each of the first three honours is +1 chevron, and the chevrons never fall below that count.", count = rows.len() }
}

// --- Volunteers tab -----------------------------------------------------------------------------------------------------
function answer(fn, key) {
    let err = fn(key)
    message.set(err ?? "")
    bump()
}

function volunteerBody() {
    let V = require("ss63.volunteers")
    let L = require("ss63.battle_ledger")
    let D = require("ss63.volunteer_data")
    let money = ::game.localFaction()?.money ?? 0
    let rows = []
    foreach (key, ct in V.records()) {
        let u = L.findUnit(key)
        if (u == null)
            continue
        rows.append({ key, ct, u })
    }
    rows.sort(@(a, b) a.ct.ends <=> b.ct.ends)
    let started = V.started()
    let kids = [
        {
            flow = FLOW_HORIZONTAL
            children = [
                txt("Company", { size = [px(300), SIZE_TO_CONTENT], color = GOLD })
                txt("Type", { size = [px(220), SIZE_TO_CONTENT], color = GOLD })
                txt("Home", { size = [px(150), SIZE_TO_CONTENT], color = GOLD })
                txt("Term", { color = GOLD })
            ]
        }
    ]
    let start = page.get() * PAGE
    local n = 0
    for (local i = start; i < rows.len() && n < PAGE; ++i) {
        let r = rows[i]
        n++
        let home = ::game.campaign()?.settlementByName(r.ct.home)
        let homeName = home != null ? (require("ss63.city_names").baseOf(home) ?? r.ct.home) : r.ct.home
        let asking = r.ct.state == "asking"
        let term = !started ? "starts with the first school" : asking ? "WANTS TO GO HOME" : $"to {yearOf(r.ct.ends)} ({r.ct.ends - ::game.campaign().turnNumber} turns)"
        let cost = V.costOf(r.u)
        let key = r.key
        kids.append({
            flow = FLOW_VERTICAL
            children = [
                {
                    flow = FLOW_HORIZONTAL
                    children = [
                        txt(r.u.name ?? key, { size = [px(300), SIZE_TO_CONTENT] })
                        txt(V.typeLabel(r.ct), { size = [px(220), SIZE_TO_CONTENT] })
                        K.townNamed(r.ct.home) != null
                            ? link(homeName, @() toScroll(K.openTown, r.ct.home), { size = [px(150), SIZE_TO_CONTENT] })
                            : txt(homeName, { size = [px(150), SIZE_TO_CONTENT] })
                        txt(term, { color = asking ? WARN : INK })
                    ]
                }
                asking ? {
                    flow = FLOW_HORIZONTAL
                    gap = px(10)
                    padding = [px(2), 0, px(4), px(300)]
                    children = [
                        btn($"Pay to stay ({cost})", @() answer(V.pay, key), { enabled = money >= cost })
                        btn($"Hold by force ({V.FORCE_MIN}-{V.FORCE_MAX}% desert)", @() answer(V.force, key))
                        btn($"Let them go (+{r.u.soldiers} people)", @() answer(V.letGo, key))
                    ]
                } : null
            ]
        })
    }
    if (rows.len() == 0)
        kids.append(txt("No volunteer companies in service. Volunteers are raised in the barracks and named after their town.", { color = DIM }))
    let foot = started
        ? $"Volunteers serve {V.TERM} years, then ask to go home. Treasury: {money}."
        : "Terms start once the realm has its first established school."
    return { kids, footer = foot, count = rows.len() }
}

// --- Generals tab (2026-11-21, docs/features/2026-11-21-generals-service.md) ------------------------------------------
let HONOURS = ["-", "Victor", "Decorated Veteran", "Hero"]

function placeOf(ch) {
    let s = ch.settlement
    if (s != null)
        return s.displayName ?? s.name
    let army = ch.bodyguard?.army ?? ch.army
    let reg = ::stratMap.region(ch.regionId)
    if (army?.transportingNavy != null || army?.isNavy == true || reg?.isSea == true)
        return "at sea"
    return reg?.displayName ?? reg?.name ?? "-"
}

function generalRows() {
    let SV = require("ss63.service")
    let U = require("ss63.util")
    let RANKS = require("ss63.letters_data").CAREER_RANKS
    let rows = []
    foreach (g in SV.generals()) {
        let rec = g.rec
        let ch = g.ch
        let years = SV.yearsOf(rec)
        let c = U.careerOf(rec)
        let names = c.trait != null ? RANKS?[c.trait] : null
        local rank = names != null ? names[c.level < names.len() ? c.level : names.len() - 1] : "unsworn"
        try {
            let A = require("ss63.allegiance")
            let a = A.allegianceOf(rec)
            if (a == "Apostate")
                rank = "Apostate"
            else if (a == "Hunter")
                rank = A.hunterRank(rec)
        }
        catch (_e) {}
        let h = rec.traitLevel("Battle_Honours") ?? 0
        let army = ch.bodyguard?.army ?? ch.army
        local men = 0
        let n = army?.unitCount ?? 0
        for (local i = 0; i < n; ++i)
            men += army.unit(i)?.soldiers ?? 0
        rows.append({
            name = rec.displayName ?? rec.fullName ?? "General"
            place = placeOf(ch)
            town = ch.settlement?.name ?? ""
            rank = $"{rank} ({years} years)"
            honours = HONOURS[h < HONOURS.len() ? h : HONOURS.len() - 1]
            army = n > 0 ? $"{n} units, {men} men" : "-"
            upkeep = SV.upkeepOf(rec)
            order = rec.isLeader() ? 0 : rec.isHeir() ? 1 : 2
            years = years
            x = ch.x
            y = ch.y
            label = require("ss63.labels").ensureLabel(rec)
        })
    }
    rows.sort(function(a, b) {
        let o = a.order <=> b.order
        return o != 0 ? o : b.years <=> a.years
    })
    return rows
}

function showOnMap(x, y) {
    try { ::game.camera.jumpTo(x, y) } catch (e) { message.set($"cannot move the camera: {e}") }
    bump()
}

// the bodyguard window sits where this one does, so step aside for it and come back when it closes.
// Works wherever the general is: the native scroll button that also opens it is missing for a general in a town.
function chooseBodyguard(label) {
    if (label == "") {
        message.set("this general has no label to open the bodyguard window with")
        return
    }
    let BG = require("ss63.bodyguards")
    BG.openFor(label)
    if (BG.isOpen()) {
        resumeAfterGuard = true
        open.set(false)
    }
}

function generalsBody() {
    let rows = generalRows()
    let start = page.get() * PAGE
    let W_ = [px(260), px(170), px(300), px(100), px(160), px(60)]
    let kids = [
        {
            flow = FLOW_HORIZONTAL
            children = [
                txt("General", { size = [W_[0], SIZE_TO_CONTENT], color = GOLD })
                txt("Where", { size = [W_[1], SIZE_TO_CONTENT], color = GOLD })
                txt("Rank (service)", { size = [W_[2], SIZE_TO_CONTENT], color = GOLD })
                txt("Honours", { size = [W_[3], SIZE_TO_CONTENT], color = GOLD })
                txt("Army", { size = [W_[4], SIZE_TO_CONTENT], color = GOLD })
                txt("Upkeep", { size = [W_[5], SIZE_TO_CONTENT], color = GOLD })
            ]
        }
    ]
    local n = 0
    for (local i = start; i < rows.len() && n < PAGE; ++i) {
        let r = rows[i]
        n++
        let x = r.x
        let y = r.y
        let label = r.label
        kids.append({
            flow = FLOW_HORIZONTAL
            valign = ALIGN_CENTER
            children = [
                label != ""
                    ? link(r.name, @() toScroll(K.openGeneral, label), { size = [W_[0], SIZE_TO_CONTENT], color = r.order < 2 ? GOLD : INK })
                    : txt(r.name, { size = [W_[0], SIZE_TO_CONTENT], color = r.order < 2 ? GOLD : INK })
                r.town != ""
                    ? link(r.place, @() toScroll(K.openTown, r.town), { size = [W_[1], SIZE_TO_CONTENT] })
                    : txt(r.place, { size = [W_[1], SIZE_TO_CONTENT] })
                txt(r.rank, { size = [W_[2], SIZE_TO_CONTENT] })
                txt(r.honours, { size = [W_[3], SIZE_TO_CONTENT], color = r.honours == "-" ? DIM : INK })
                txt(r.army, { size = [W_[4], SIZE_TO_CONTENT] })
                txt(r.upkeep > 0 ? $"+{r.upkeep}" : "-", { size = [W_[5], SIZE_TO_CONTENT], color = r.upkeep > 0 ? WARN : DIM })
                btn("Show", @() showOnMap(x, y))
                btn("Bodyguard", @() chooseBodyguard(label))
            ]
        })
    }
    if (rows.len() == 0)
        kids.append(txt("The Commonwealth has no generals in the field.", { color = DIM }))
    local total = 0
    foreach (r in rows)
        total += r.upkeep
    return { kids, footer = $"{rows.len()} generals. Service upkeep {total} gold a turn: {require("ss63.service").UPKEEP} per rank above the first (the King and the Kanclerz pay none).", count = rows.len() }
}

// --- outposts being built (castle_build.nut, 2026-11-27; seven kinds since 2026-12-18) ------------------------------------------------------------------
function worksBody() {
    let B = require("ss63.castle_build")
    let rows = B.buildsList()
    let start = page.get() * PAGE
    let R = require("ss63.outpost_rules")
    let W_ = [px(330), px(200), px(220), px(260)]
    let kids = [
        {
            flow = FLOW_HORIZONTAL
            children = [
                txt("Outpost", { size = [W_[0], SIZE_TO_CONTENT], color = GOLD })
                txt("Kind", { size = [W_[1], SIZE_TO_CONTENT], color = GOLD })
                txt("Province", { size = [W_[2], SIZE_TO_CONTENT], color = GOLD })
                txt("Works", { size = [W_[3], SIZE_TO_CONTENT], color = GOLD })
            ]
        }
    ]
    local n = 0
    for (local i = start; i < rows.len() && n < PAGE; ++i) {
        let r = rows[i]
        n++
        let x = r.x
        let y = r.y
        kids.append({
            flow = FLOW_HORIZONTAL
            valign = ALIGN_CENTER
            children = [
                txt(r.title, { size = [W_[0], SIZE_TO_CONTENT], color = INK })
                txt(R.kindOf(r.kind).label, { size = [W_[1], SIZE_TO_CONTENT] })
                txt(" ".join(r.prov.split("_").filter(@(w) w != "Province")), { size = [W_[2], SIZE_TO_CONTENT] })
                txt(r.paused ? "paused: the town is not ours" : $"{r.left} turn{r.left == 1 ? "" : "s"} left",
                    { size = [W_[3], SIZE_TO_CONTENT], color = r.paused ? WARN : INK })
                btn("Show", @() showOnMap(x, y))
            ]
        })
    }
    if (rows.len() == 0)
        kids.append(txt("Nothing is being built. Select an army in the field of a province we hold and press Build here.", { color = DIM }))
    let last = require("ss63.outposts").S()?.last
    let back = last == null ? "" : $" This turn the outposts brought {last.gold} florins and refilled {last.men} men."
        + ((last?.raided ?? 0) > 0 ? $" {last.raided} earned nothing: enemy or rebel armies are in their provinces." : "")
    return { kids, footer = $"{rows.len()} works. An army of 10 points builds in 5 turns, 15 in 4, 30 in 1, and cannot move meanwhile.{back}", count = rows.len() }
}

// --- the window ---------------------------------------------------------------------------------------------------------
// the King's Legion (2026-12-03): a muster or a settling waiting for the player
// and the Sejm's officers waiting for a manor (2026-12-24)
function legionButton() {
    try {
        if (require("ss63.officers").pending() != null)
            return btn("Post the officers", function() { require("ss63.officers_window").openWindow() })
        let L = require("ss63.legions")
        if (L.pending() != null)
            return btn("Muster the Legion", function() { require("ss63.legion_window").openMuster() })
        if ("settling" in L && L.settling() != null)
            return btn("Settle the Legion", function() { require("ss63.legion_window").openSettle() })
    }
    catch (e) {
        error($"ss63.army_panel: legion button failed: {e}\n")
    }
    return null
}

function tabBtn(label, id) {
    return btn(tab.get() == id ? $"[ {label} ]" : label, function() {
        tab.set(id)
        page.set(0)
        message.set("")
        bump()
    })
}

function windowBody() {
    local body = null
    try {
        let t = tab.get()
        body = t == "honours" ? honoursBody() : t == "generals" ? generalsBody() : t == "works" ? worksBody() : volunteerBody()
    }
    catch (e) {
        error($"ss63.army_panel: draw failed: {e}\n")
        body = { kids = [txt($"Error: {e}", { color = WARN })], footer = "", count = 0 }
    }
    let pages = (body.count + PAGE - 1) / PAGE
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
                    txt("Army", { fontSize = px(22), color = 0xFFFFF4D0 })
                    tabBtn("Honours", "honours")
                    tabBtn("Volunteers", "volunteers")
                    tabBtn("Generals", "generals")
                    tabBtn("Works", "works")
                    btn("Unsworn & upgrades", function() {
                        try { require("ss63.unsworn_window").openWindow() } catch (e) { message.set($"{e}") }
                    })
                    btn("Train an army", function() {
                        open.set(false)     // both stand in the same corner
                        try { require("ss63.training_window").openWindow() } catch (e) { message.set($"{e}") }
                    })
                    legionButton()
                    { size = [flex(), 0] }
                    btn("Close", @() open.set(false))
                ]
            }
            {
                size = flex()
                flow = FLOW_VERTICAL
                gap = px(6)
                clipChildren = true
                children = body.kids
            }
            message.get() != "" ? txt(message.get(), { color = WARN }) : null
            {
                flow = FLOW_HORIZONTAL
                gap = px(12)
                children = [
                    pages > 1 ? btn("< Prev", function() { if (page.get() > 0) { page.set(page.get() - 1); bump() } }) : null
                    pages > 1 ? txt($"page {page.get() + 1} of {pages}", { color = DIM }) : null
                    pages > 1 ? btn("Next >", function() { if (page.get() + 1 < pages) { page.set(page.get() + 1); bump() } }) : null
                    small(body.footer, { color = DIM })
                ]
            }
        ]
    }
}

let windowFrame = @() {
    watch = [open, rev, tab, page, message]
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
    let bp = require("ss63.map_overlays").btnPos
    return @() {
        watch = [state, open]
        pos = bp(SLOT)
        size = [px(86), px(24)]
        behavior = Behaviors.Button
        onElemState = @(sf) state.set(sf)
        onClick = function(_evt) {
            open.set(!open.get())
            message.set("")
            bump()
        }
        onHover = @(on) ui.hud.tooltip(on ? "The army: regiment honours, volunteer companies and generals" : "")
        rendObj = ROBJ_BOX
        fillColor = open.get() ? 0xE0503C1C : (state.get() & S_HOVER) ? 0xE02C2014 : 0xC01C140E
        borderColor = open.get() ? GOLD : 0xFFB89A5A
        borderWidth = px(1)
        borderRadius = px(4)
        halign = ALIGN_CENTER
        valign = ALIGN_CENTER
        stopMouse = true
        children = small("Army", { color = open.get() ? 0xFFFFE8B0 : INK, fontSize = px(13) })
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

function openPanel(which = "honours") {
    tab.set(which)
    page.set(0)
    open.set(true)
    bump()
}

return { root, openPanel, closePanel = @() open.set(false), isOpen = @() open.get() }
