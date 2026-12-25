// The unsworn-generals popup (UI module, 2026-11-29; docs/superpowers/specs/2026-11-29-bodyguard-allegiance-design.md).
// It opens by itself when a new Commonwealth general appears while someone is unsworn (allegiance.popupSeq bumps),
// and from the Army window's "Unsworn generals" button. Each row: name, place, years, status, Show on map, Choose (the
// bodyguard window for him). Since 2026-12-06 it also lists sworn generals with a higher bodyguard tier open
// (allegiance.upgradable: free to change, years reach the tier, the tier has a unit in his line) below the unsworn. Close only hides it until the next bump. Anchored top-right, so the bodyguard window
// (top-left) can stand beside it.

let { sw, sh, flex } = require("daRg")
let Behaviors = require("daRg.behaviors")
let { Watched } = require("frp")
let A = require("ss63.allegiance")
let { px, makeTxt, makeBtn } = require("ss63.ui_kit")

const W = 720
const PAGE = 10

let open = Watched(false)
let covered = Watched(false)   // a letter is open: the window waits behind it
let rev = Watched(0)
let page = Watched(0)
let message = Watched("")

let txt = makeTxt(14)
let btn = makeBtn(txt)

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

function openWindow() {
    page.set(0)
    message.set("")
    open.set(true)
    rev.set(rev.get() + 1)
}

local bgWasOpen = false   // the bodyguard window (Choose): redraw our rows when it closes, a pick may have cleared one

function sync() {
    try { covered.set(::ui.events.anyOpen() == true) } catch (_e) {}
    try {
        let bgOpen = require("ss63.bodyguards").isOpen()
        if (bgWasOpen && !bgOpen && open.get())
            rev.set(rev.get() + 1)
        bgWasOpen = bgOpen
    }
    catch (_e) {}
    try {
        if (A.popupDue()) {
            A.popupShown()
            if (A.unsworn().len() > 0)
                openWindow()
        }
    }
    catch (_e) {}
    return {}
}

// unsworn generals first, then sworn ones with a higher bodyguard tier open (allegiance.upgradable); each by years
function rows() {
    let SV = require("ss63.service")
    let tiers = require("ss63.bodyguard_lines").tiers
    let out = []
    let add = @(u, rank, status) out.append({ label = u.label, name = u.rec.displayName ?? u.rec.fullName ?? "General",
        place = placeOf(u.ch), years = SV.yearsOf(u.rec), x = u.ch.x, y = u.ch.y, rank, status })
    foreach (u in A.unsworn())
        add(u, 0, "Unsworn")
    foreach (u in A.upgradable())
        add(u, 1, $"{tiers[u.to - 1]} open")
    out.sort(@(a, b) a.rank != b.rank ? a.rank <=> b.rank : b.years <=> a.years)
    return out
}

function body() {
    let rs = rows()
    let start = page.get() * PAGE
    let kids = [
        {
            size = [flex(), SIZE_TO_CONTENT]
            flow = FLOW_HORIZONTAL
            gap = px(12)
            valign = ALIGN_CENTER
            children = [
                txt("Unsworn generals & upgrades", { fontSize = px(20), color = 0xFFFFF4D0 })
                { size = [flex(), 0] }
                btn("Close", @() open.set(false))
            ]
        }
        txt(rs.len() == 0 ? "Every general has sworn his allegiance and has no higher tier open."
                : "Swear the unsworn to a bodyguard line; the others have a higher bodyguard tier open.",
            { fontSize = px(12), color = 0xFFC9B27A })
    ]
    for (local i = start; i < rs.len() && i < start + PAGE; ++i) {
        let r = rs[i]
        kids.append({
            size = [flex(), px(30)]
            flow = FLOW_HORIZONTAL
            gap = px(8)
            valign = ALIGN_CENTER
            children = [
                txt(r.name, { size = [px(190), SIZE_TO_CONTENT], fontSize = px(13) })
                txt(r.place, { size = [px(130), SIZE_TO_CONTENT], fontSize = px(12), color = 0xFFC9B27A })
                txt($"{r.years} y", { size = [px(40), SIZE_TO_CONTENT], fontSize = px(12) })
                txt(r.status, { size = [px(120), SIZE_TO_CONTENT], fontSize = px(12),
                    color = r.rank == 0 ? 0xFFE8A060 : 0xFF9CD08A })
                btn("Show", function() {
                    try { ::game.camera.jumpTo(r.x, r.y) } catch (e) { message.set($"cannot move the camera: {e}") }
                    rev.set(rev.get() + 1)
                })
                btn("Choose", @() require("ss63.bodyguards").openFor(r.label))
            ]
        })
    }
    let pages = (rs.len() + PAGE - 1) / PAGE
    kids.append({
        flow = FLOW_HORIZONTAL
        gap = px(12)
        children = [
            pages > 1 ? btn("< Prev", function() { if (page.get() > 0) page.set(page.get() - 1) }) : null
            pages > 1 ? txt($"page {page.get() + 1} of {pages}", { fontSize = px(12) }) : null
            pages > 1 ? btn("Next >", function() { if (page.get() + 1 < pages) page.set(page.get() + 1) }) : null
            message.get() != "" ? txt(message.get(), { color = 0xFFE8A060 }) : null
        ]
    })
    return kids
}

let frame = @() {
    watch = [open, rev, page, message]
    size = [px(W), SIZE_TO_CONTENT]
    pos = [sw(100) - px(W + 8), px(8)]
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
    watch = [open, covered]
    size = [sw(100), sh(100)]
    children = [
        { behavior = Behaviors.RtPropUpdate, update = sync }
        open.get() && !covered.get() ? frame : null
    ]
}

::events.on("unloadCampaign", function(...) {
    open.set(false)
})

return { root, openWindow }
