// The school prompt (UI module, 2026-11-12). When schools.nut has a region waiting (its first province taken) for a choice, this
// opens the Schools map with that region in gold and draws the choice window on top of it:
//   "My lord, we have set foot in <region>. Which of our nations gets a hold of it?"
// Five answers (the user's wording) map to Polonus / Britonus / Romanus / Burgher / Native. Each shows its price
// (schools.costOf) and how long it takes; native is disabled where no native people live. "Decide later" asks again
// at the next turn start. One region at a time.

let { sw, sh, flex } = require("daRg")
let Behaviors = require("daRg.behaviors")
let { Watched } = require("frp")
let { hud } = require("game.ui")
let S = require("ss63.schools")
let R = require("ss63.realm_data")
let { px, makeTxt } = require("ss63.ui_kit")

const FACTION = "commonwealth"
const CHECK_FRAMES = 30
const WIN_W = 760

const INK = 0xFFF2E6C4
const INK_DIM = 0xFFC9B27A
const GOLD = 0xFFE8C66A
const WARN = 0xFFE8A060

let ANSWERS = [
    { id = "polonus",  text = "The nobles of Polonia will receive control of the region." }
    { id = "britonus", text = "The aristocracy of Britania deserve this reward." }
    { id = "romanus",  text = "The Romanus Senate should take it into fief." }
    { id = "burgher",  text = "Nobles have enough land. Let's see what the towns folk can do with it." }
]

function say(msg) {
    println($"ss63.school_choice: {msg}")
}

// --- state ------------------------------------------------------------------------------------------------------
let current = Watched(null)    // region id the window is open for
let atTop = Watched(false)     // the window sits at the top (the region is in the south half of the map)
let rev = Watched(0)
let message = Watched("")
local frame = 0

function regionTitle(r) {
    return R.polishRegions?[r.name] ?? r.name
}

// the window goes to the half of the screen away from the region
function regionInSouth(regionId) {
    try {
        let M = require("ss63.region_map_rects")
        let c = M.centers?[regionId]
        if (c != null)
            return c[1] > M.tilesH / 2   // the south half of the map (2026-11-24: Middle-earth added 100 rows south)
    }
    catch (_e) {
    }
    return false
}

function openFor(regionId) {
    current.set(regionId)
    message.set("")
    atTop.set(regionInSouth(regionId))
    try {
        require("ss63.map_overlays").openMap("schools", regionId)
    }
    catch (e) {
        say($"openMap failed: {e}")
    }
}

function closeAll() {
    current.set(null)
    message.set("")
    try {
        require("ss63.map_overlays").mapOn.set(false)
    }
    catch (_e) {
    }
}

function pick(id) {
    let rid = current.get()
    if (rid == null)
        return
    let err = S.choose(rid, id)
    if (err != null) {
        message.set($"Refused: {err}")
        rev.set(rev.get() + 1)
        return
    }
    closeAll()      // the next queued region (if any) opens on the next check
}

function decideLater() {
    let rid = current.get()
    if (rid != null)
        S.later(rid)
    closeAll()
}

function sync() {
    try {
        frame++
        if (frame % CHECK_FRAMES != 0)
            return {}
        // a letter is open: the prompt and its map step back, and a check after the letter closes asks again
        if (::ui.events.anyOpen() == true) {
            if (current.get() != null)
                closeAll()
            return {}
        }
        let onMap = hud.screen() == "campaign" && ::game.localFaction()?.name == FACTION
        local head = onMap ? S.queueHead() : null
        // a region pledged to a school by the Sejm (sejm.nut) takes it without the prompt
        if (head != null && head != current.get()) {
            local kept = false
            try { kept = require("ss63.sejm").keepPledge(head) } catch (_e) {}
            if (kept)
                head = S.queueHead()
        }
        if (head == current.get())
            return {}
        if (head == null)
            current.set(null)
        else
            openFor(head)
    }
    catch (e) {
        say($"sync failed: {e}")
    }
    return {}
}

// --- drawing ----------------------------------------------------------------------------------------------------
let txt = makeTxt(15)

function answerBtn(a, sub, enabled) {
    let state = Watched(0)
    return @() {
        watch = state
        size = [flex(), SIZE_TO_CONTENT]
        behavior = Behaviors.Button
        onElemState = @(sf) state.set(sf)
        onClick = @(_evt) enabled ? pick(a.id) : null
        rendObj = ROBJ_BOX
        fillColor = !enabled ? 0xE8201A14 : (state.get() & S_HOVER) ? 0xF0584218 : 0xE81C140E
        borderColor = enabled ? 0xFFB89A5A : 0xFF5A4C32
        borderWidth = px(1)
        borderRadius = px(4)
        padding = [px(6), px(12)]
        flow = FLOW_VERTICAL
        gap = px(2)
        stopMouse = true
        children = [
            txt(a.text, { color = enabled ? INK : 0xFF7A6C52 })
            txt(sub, { fontSize = px(12), color = enabled ? INK_DIM : 0xFF6A5C44 })
        ]
    }
}

function smallBtn(label, onClick) {
    let state = Watched(0)
    return @() {
        watch = state
        behavior = Behaviors.Button
        onElemState = @(sf) state.set(sf)
        onClick = @(_evt) onClick()
        rendObj = ROBJ_BOX
        fillColor = (state.get() & S_HOVER) ? 0xE02C2014 : 0xC01C140E
        borderColor = 0xFFB89A5A
        borderWidth = px(1)
        borderRadius = px(4)
        padding = [px(4), px(12)]
        stopMouse = true
        children = txt(label, { fontSize = px(13) })
    }
}

function windowBody() {
    let rid = current.get()
    let r = rid == null ? null : S.regionById?[rid]
    if (r == null)
        return []
    let money = ::game.localFaction()?.money ?? 0
    let turns = r.provinces.len()
    let free = S.isFree(rid)
    let rows = [
        txt($"My lord, we have set foot in {regionTitle(r)}.", { fontSize = px(20), color = 0xFFFFF4D0 })
        txt("Which of our nations gets a hold of it?", { fontSize = px(17) })
        txt($"Treasury: {money} gold.   The choice is final and stays with the land even if it is lost.", { fontSize = px(13), color = INK_DIM })
    ]
    // the native school is gone (secondary castles, 2026-11-26): the four nation schools only; a region that had chosen
    // native is asked again, free (schools.migrateNative)
    foreach (a in ANSWERS) {
        let cost = free ? 0 : S.costOf(a.id)
        local ok = money >= cost
        local sub = free ? $"Free (the old Protectorate is dissolved)  -  one province a turn as we hold them ({turns} in all)  -  elite regiments once the whole land is ours"
            : $"Cost {cost} gold  -  one province a turn as we hold them ({turns} in all)  -  elite regiments once the whole land is ours"
        if (money < cost)
            sub += "  (not enough gold)"
        rows.append(answerBtn(a, sub, ok))
    }
    rows.append({
        size = [flex(), SIZE_TO_CONTENT]
        flow = FLOW_HORIZONTAL
        valign = ALIGN_CENTER
        gap = px(12)
        children = [
            smallBtn("Decide later", decideLater)
            txt(message.get(), { color = WARN, fontSize = px(13) })
        ]
    })
    return rows
}

let windowFrame = @() {
    watch = [current, rev, message, atTop]
    size = [px(WIN_W), SIZE_TO_CONTENT]
    pos = [(sw(100) - px(WIN_W)) / 2, atTop.get() ? px(70) : sh(100) - px(560)]
    rendObj = ROBJ_BOX
    fillColor = 0xF21A140C
    borderColor = GOLD
    borderWidth = px(2)
    borderRadius = px(6)
    padding = px(16)
    flow = FLOW_VERTICAL
    gap = px(8)
    stopMouse = true
    children = windowBody()
}

let root = @() {
    watch = current
    size = [sw(100), sh(100)]
    children = [
        { behavior = Behaviors.RtPropUpdate, update = sync }
        current.get() != null ? windowFrame : null
    ]
}

return { root, openFor, current }
