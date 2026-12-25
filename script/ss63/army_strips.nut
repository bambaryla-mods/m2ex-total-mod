// Army info strip on the native unit info scroll (UI module, 2026-11-19; FEATURES_army.md 2.7, 3.5).
// For a Commonwealth unit with battle honours and/or a volunteer term, a small strip sits right of the scroll:
//   HONOURS  Grodno 2149, Wilno 2153 - chevrons never below II
//   VOLUNTEERS  raised in Gdańsk - serve to 2151 (2 turns left)           or, when they ask to go home:
//   THEY WANT TO GO HOME   [Pay to stay 310] [Hold by force] [Let them go]
// For a volunteer TYPE shown in a recruitment list (unitScroll().unitType): "Volunteers: serve 4 years, then ask to go home".

let { sw, sh } = require("daRg")
let Behaviors = require("daRg.behaviors")
let { Watched } = require("frp")
let ui = require("game.ui")
let { px, makeTxt, makeBtn } = require("ss63.ui_kit")

const FACTION = "commonwealth"
const SCROLL = "unit_info_scroll"
const STRIP_W = 560

let ROMAN = ["", "I", "II", "III"]
let rect = Watched([0, 0, 0, 0])     // the scroll's rect; width 0 = no strip
let content = Watched(null)          // { key, lines, asking, typeOnly }
let rev = Watched(0)
let message = Watched("")
local lastSig = ""
local lastKey = null
local frame = 0

function yearOf(turn) {
    let c = ::game.campaign()
    return c == null ? turn : $"CF {(c.year + (turn - c.turnNumber)).tointeger()}"
}

function build() {
    let sc = ui.unitScroll()
    let u = sc?.unit
    let V = require("ss63.volunteers")
    if (u == null || !u.valid) {
        let t = sc?.unitType
        if (t != null && ((t.name ?? "") in require("ss63.volunteer_data").types))
            return { key = null, typeOnly = true, asking = false, lines = [V.started()
                ? $"Volunteers: serve {V.TERM} years, then ask to go home"
                : $"Volunteers: serve {V.TERM} years, then ask to go home (terms start with your first school)"] }
        return null
    }
    if (u.army?.faction?.name != FACTION)
        return null
    let L = require("ss63.battle_ledger")
    let key = L.unitKey(u)
    if (key == null)
        return null
    let lines = []
    let e = require("ss63.honours").entry(key)
    if (e != null && e.roll.len() > 0) {
        let places = ", ".join(e.roll.map(@(r) $"{r.shown} {yearOf(r.turn)}"))
        lines.append($"HONOURS  {places}  -  chevrons never below {ROMAN[e.floor < 4 ? e.floor : 3]}")
    }
    local asking = false
    let st = V.isVolunteer(u) ? V.status(key) : null
    if (st != null) {
        let home = ::game.campaign()?.settlementByName(st.home)
        let homeName = home != null ? (require("ss63.city_names").baseOf(home) ?? st.home) : st.home
        asking = st.state == "asking"
        if (!st.started)
            lines.append($"VOLUNTEERS  raised in {homeName}  -  terms start with your first school")
        else if (asking)
            lines.append($"THEY WANT TO GO HOME  (answer by {yearOf(st.deadline)}; no answer = they go home to {homeName})")
        else
            lines.append($"VOLUNTEERS  raised in {homeName}  -  serve to {yearOf(st.ends)} ({st.turnsLeft} turns left)")
    }
    if (lines.len() == 0)
        return null
    return { key, lines, asking, typeOnly = false, men = u.soldiers, cost = V.costOf(u) }
}

function sync() {
    if (++frame % 10 != 0)
        return {}
    local c = null
    local el = null
    try {
        c = ui.hud.screen() == "campaign" ? build() : null
        el = c == null ? null : ui.element(SCROLL)
    }
    catch (e) {
        error($"ss63.army_strips: sync failed: {e}\n")
    }
    if (c == null || el == null) {
        if (rect.get()[2] != 0)
            rect.set([0, 0, 0, 0])
        if (lastSig != "") {
            lastSig = ""
            message.set("")
        }
        return {}
    }
    let r = [el.screenX, el.screenY, el.screenWidth, el.screenHeight]
    let cur = rect.get()
    if (r[0] != cur[0] || r[1] != cur[1] || r[2] != cur[2] || r[3] != cur[3])
        rect.set(r)
    let sig = $"{c.key}|{" ".join(c.lines)}|{c.asking}"
    if (sig != lastSig) {
        if (c.key != lastKey)
            message.set("")
        lastKey = c.key
        lastSig = sig
        content.set(c)
        rev.set(rev.get() + 1)
    }
    return {}
}

let txt = makeTxt(13)
let btn = makeBtn(makeTxt(13))

function answer(fnName) {
    let c = content.get()
    if (c?.key == null)
        return
    let V = require("ss63.volunteers")
    let err = V[fnName](c.key)
    message.set(err ?? (fnName == "letGo" ? "They are going home." : "Done."))
    lastSig = ""
}

function stripBody() {
    let c = content.get()
    if (c == null)
        return null
    let kids = c.lines.map(@(l) txt(l, { color = l.slice(0, 4) == "THEY" ? 0xFFE8A060 : 0xFFF2E6C4 }))
    if (c.asking) {
        let money = ::game.localFaction()?.money ?? 0
        let V = require("ss63.volunteers")
        kids.append({
            flow = FLOW_HORIZONTAL
            gap = px(8)
            children = [
                btn($"Pay to stay ({c.cost})", @() answer("pay"), { enabled = money >= c.cost })
                btn($"Hold by force ({V.FORCE_MIN}-{V.FORCE_MAX}% desert)", @() answer("force"))
                btn($"Let them go (+{c.men} people)", @() answer("letGo"))
            ]
        })
    }
    if (message.get() != "")
        kids.append(txt(message.get(), { color = 0xFFE8A060 }))
    return kids
}

let stripBox = @() {
    watch = [rev, message]
    size = SIZE_TO_CONTENT
    rendObj = ROBJ_BOX
    fillColor = 0xEC1A140C
    borderColor = 0xFFE8C66A
    borderWidth = px(1)
    borderRadius = px(4)
    padding = [px(6), px(10)]
    flow = FLOW_VERTICAL
    gap = px(4)
    stopMouse = true
    children = stripBody()
}

// right of the scroll (the native unit info scroll fills the top-left of the screen, so there is no room above it),
// level with its title
let strip = @() {
    watch = [rect, rev, message]
    pos = [rect.get()[0] + rect.get()[2] + px(8), rect.get()[1] + px(70)]
    children = stripBox
}

let root = @() {
    watch = rect
    size = [sw(100), sh(100)]
    children = [
        { behavior = Behaviors.RtPropUpdate, update = sync }
        rect.get()[2] > 0 ? strip : null
    ]
}

return { root }
