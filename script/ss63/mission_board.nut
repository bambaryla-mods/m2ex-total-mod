// The mission board (UI module, 2026-11-19; FEATURES_evil_taint.md 2.2).
// A "Missions" button in map_overlays' button stack opens one window: the dark's forced missions, the Hunters' Order
// (standing, active and offered missions with Accept / Decline / Abandon), and the last missions finished.
// The button reads "Missions !" while a forced mission is open. Rules: ss63.missions (CORE).

let { sw, sh, flex } = require("daRg")
let { min } = require("math")
let Behaviors = require("daRg.behaviors")
let { Watched } = require("frp")
let ui = require("game.ui")
let { px, makeTxt, makeBtn } = require("ss63.ui_kit")

const FACTION = "commonwealth"
const W = 920
const H = 980
const DONE_ROWS = 6

let INK = 0xFFF2E6C4
let DIM = 0xFFB0A488
let GOLD = 0xFFE8C66A
let WARN = 0xFFE8A060
let YES = 0xFF9CD08A
let NO = 0xFFE87A5E

let open = Watched(false)
let rev = Watched(0)
let message = Watched("")
let visible = Watched(false)
let alarm = Watched(false)     // a forced mission is open
let count = Watched(0)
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
            let open = ::persistent?.missions?.open ?? []
            local forced = false
            foreach (m in open)
                if (m.giver == "dark")
                    forced = true
            if (forced != alarm.get())
                alarm.set(forced)
            let n = open.len() + (::persistent?.wishes?.open?.len() ?? 0)   // last wishes count too (2026-11-27)
            if (n != count.get())
                count.set(n)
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

function act(fn) {
    let err = fn()
    message.set(err ?? "")
    bump()
}

function showOn(m) {
    let x = m.target?.x
    let y = m.target?.y
    if (x == null || y == null)
        return null
    return btn("Show on map", function() {
        try { ::stratMap.jumpCamera(x, y) } catch (e) { error($"ss63.mission_board: jump failed: {e}\n") }
        open.set(false)
    })
}

function missionRow(x) {
    let M = require("ss63.missions")
    let m = x.m
    let t = x.t
    let id = m.id
    let left = x.left
    let when = m.state == "offered" ? $"offer ends in {left}" : $"{left} {left == 1 ? "year" : "years"} left"
    let kids = [
        {
            size = [flex(), SIZE_TO_CONTENT]
            flow = FLOW_HORIZONTAL
            children = [
                txt((m.state == "offered" ? "Offered: " : "") + t.title, { color = x.forced ? NO : GOLD })
                { size = [flex(), 0] }
                small(when, { color = left <= 2 ? WARN : DIM })
            ]
        }
        small(t.body)
    ]
    if ((t?.reward ?? "") != "")
        kids.append(small("Reward: " + t.reward, { color = YES }))
    if ((t?.penalty ?? "") != "")
        kids.append(small((x.forced ? "If it stands: " : "If it fails: ") + t.penalty, { color = WARN }))
    let btns = []
    let jump = showOn(m)
    if (jump != null)
        btns.append(jump)
    if (m.state == "offered") {
        btns.append(btn("Accept", @() act(@() M.accept(id))))
        btns.append(btn("Decline", @() act(@() M.decline(id))))
    }
    else if (!x.forced)
        btns.append(btn("Abandon", @() act(@() M.abandon(id))))
    kids.append({ flow = FLOW_HORIZONTAL, gap = px(10), children = btns })
    return {
        size = [flex(), SIZE_TO_CONTENT]
        flow = FLOW_VERTICAL
        gap = px(3)
        padding = [px(6), px(10)]
        rendObj = ROBJ_BOX
        fillColor = 0x60000000
        borderColor = x.forced ? 0xFF8E3A2A : 0xFF5A4A2A
        borderWidth = px(1)
        borderRadius = px(3)
        children = kids
    }
}

// --- last wishes (2026-11-27, user: "put the general wish into the missions tab so I don't lose track") -----------------
// Read-only rows from last_wishes.view(); the Chronicle keeps the full letters. A company wish jumps to the company.
function wishView() {
    let LW = require("ss63.last_wishes")
    let v = LW.view()
    let D = require("ss63.chronicle_data")
    return v.open.map(function(w) {
        local x = w.x
        local y = w.y
        if (w.kind == "company") {
            let a = require("ss63.battle_ledger").findUnit(w.target)?.army
            x = a?.tileX ?? -1
            y = a?.tileY ?? -1
        }
        let gold = D.WISH_GOLD * (w?.lvl ?? 1) > D.WISH_GOLD_MIN ? D.WISH_GOLD * (w?.lvl ?? 1) : D.WISH_GOLD_MIN
        return { id = w.id, title = $"The last wish of {w.name}", body = $"\"{LW.clauseOf(w)}\"", left = w.due - v.turn,
                 reward = $"{gold} gold, +1 order in every town for {D.HONOUR_TURNS} years, his school's goodwill and a company of Oathkeepers",
                 penalty = "his school's goodwill", x, y }
    })
}

function wishRow(r) {
    let left = r.left
    let kids = [
        {
            size = [flex(), SIZE_TO_CONTENT]
            flow = FLOW_HORIZONTAL
            children = [
                txt(r.title, { color = GOLD })
                { size = [flex(), 0] }
                small($"{left} {left == 1 ? "year" : "years"} left", { color = left <= 2 ? WARN : DIM })
            ]
        }
        small(r.body)
        small("Reward: " + r.reward, { color = YES })
        small("If it fails: " + r.penalty, { color = WARN })
    ]
    let jump = r.x >= 0 && r.y >= 0 ? showOn({ target = { x = r.x, y = r.y } }) : null
    if (jump != null)
        kids.append({ flow = FLOW_HORIZONTAL, gap = px(10), children = [jump] })
    return {
        size = [flex(), SIZE_TO_CONTENT]
        flow = FLOW_VERTICAL
        gap = px(3)
        padding = [px(6), px(10)]
        rendObj = ROBJ_BOX
        fillColor = 0x60000000
        borderColor = 0xFF5A4A2A
        borderWidth = px(1)
        borderRadius = px(3)
        children = kids
    }
}

function section(title, sub, rows) {
    let kids = [{
        flow = FLOW_HORIZONTAL
        gap = px(16)
        valign = ALIGN_BOTTOM
        children = [txt(title, { fontSize = px(17), color = 0xFFFFF4D0 }), sub != "" ? small(sub, { color = DIM }) : null]
    }]
    kids.extend(rows)
    return { size = [flex(), SIZE_TO_CONTENT], flow = FLOW_VERTICAL, gap = px(5), children = kids }
}

function windowBody() {
    local kids = []
    try {
        let v = require("ss63.missions").view()
        let dark = v.open.filter(@(x) x.m.giver == "dark")
        let order = v.open.filter(@(x) x.m.giver == "order")
        let other = v.open.filter(@(x) x.m.giver != "dark" && x.m.giver != "order")
        kids.append(small($"Missions taken on: {v.active} of {v.max}. Hosts of the dark do not count: they come regardless.", { color = DIM }))
        kids.append(section("THE DARK", "", dark.len() > 0 ? dark.map(missionRow) : [small("No host stands at our gates.", { color = DIM })]))
        local standing = ""
        local known = true
        try {
            let Hn = require("ss63.hunters")
            known = Hn.known()
            standing = known ? $"Standing: {Hn.rankName()} (favour {Hn.favourOf()})" : ""
        }
        catch (_e) {}
        if (known)
            kids.append(section("THE HUNTERS' ORDER", standing, order.len() > 0 ? order.map(missionRow) : [small("The Order has nothing for us this year.", { color = DIM })]))
        let wishes = wishView()
        if (wishes.len() > 0)
            kids.append(section("LAST WISHES", "kept or broken by themselves; the Chronicle has the letters", wishes.map(wishRow)))
        if (other.len() > 0)
            kids.append(section("OTHER", "", other.map(missionRow)))
        let done = []
        for (local i = v.done.len() - 1; i >= 0 && done.len() < DONE_ROWS; --i)
            done.append(v.done[i])
        kids.append(section("FINISHED", "", done.len() > 0
            ? done.map(@(d) small($"CF {(::game.campaign().year + d.turn - ::game.campaign().turnNumber).tointeger()}: {d.title} ({d.result})", { color = d.result == "done" ? YES : d.result == "failed" || d.result == "abandoned" ? NO : DIM }))
            : [small("Nothing yet.", { color = DIM })]))
    }
    catch (e) {
        error($"ss63.mission_board: draw failed: {e}\n")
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
                    txt("Missions", { fontSize = px(22), color = 0xFFFFF4D0 })
                    { size = [flex(), 0] }
                    // knightly orders (2026-11-29): pools, refills, the Sejm petition
                    btn("Orders", function() {
                        open.set(false)
                        try { require("ss63.orders_window").openOverview() } catch (e) { message.set($"{e}") }
                    })
                    { size = [px(8), 0] }
                    btn("Close", @() open.set(false))
                ]
            }
            {
                size = flex()
                flow = FLOW_VERTICAL
                gap = px(10)
                clipChildren = true
                children = kids
            }
            message.get() != "" ? txt(message.get(), { color = WARN }) : null
        ]
    }
}

let windowFrame = @() {
    watch = [open, rev, message]
    size = [px(W), min(px(H), sh(100) - px(150))]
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
        watch = [state, open, alarm, count]
        pos = mo.btnPos(mo.SIDE_MODE ? -3 : 8)
        size = [px(86), px(24)]
        behavior = Behaviors.Button
        onElemState = @(sf) state.set(sf)
        onClick = function(_evt) {
            open.set(!open.get())
            message.set("")
            bump()
        }
        onHover = @(on) ui.hud.tooltip(on ? "Missions: hosts of the dark and the Hunters' Order" : "")
        rendObj = ROBJ_BOX
        fillColor = open.get() ? 0xE0503C1C : (state.get() & S_HOVER) ? 0xE02C2014 : 0xC01C140E
        borderColor = alarm.get() ? NO : open.get() ? GOLD : 0xFFB89A5A
        borderWidth = px(alarm.get() ? 2 : 1)
        borderRadius = px(4)
        halign = ALIGN_CENTER
        valign = ALIGN_CENTER
        stopMouse = true
        children = small(count.get() > 0 ? $"Missions {count.get()}" : "Missions", { color = alarm.get() ? 0xFFFFB0A0 : open.get() ? 0xFFFFE8B0 : INK, fontSize = px(13) })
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

return { root, wishView, openBoard = function() { open.set(true); bump() } }
