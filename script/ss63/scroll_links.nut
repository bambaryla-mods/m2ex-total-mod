// Names in our windows that open the game's own scrolls (2026-12-25; needs M2EX 24/12). UI ONLY, like ui_kit; required by
// army_panel, settlements_window and chronicle_book, not listed in main.nut.
//   general(label)      the living general on the map with that character label, or null
//   townNamed(name), townAt(x, y)   a settlement the player has discovered (townAt: the one of that tile's province), or null.
//                       showSettlement answers true for an undiscovered town but opens nothing, hence the check here.
//   openGeneral(label), openTown(name)   raise the scroll; an error string, or null when it worked. A general in his own
//                       town gets the town's scroll with him in it (the engine's rule); a foreign town the spy view.
//   makeLink(txt)       link(label, onClick, extra): text with a line under it, gold under the mouse; extra as for txt,
//                       plus fx = false for the Chronicle's flat ink, hover = the colour under the mouse
//   stepAside(back)     for a window the scroll would lie under: start() after closing it, tick(onMap) every frame, and
//                       back() is called once when the scroll is closed again. stop() forgets it.
// The scrolls stand in the right half of the screen; covers(right edge) tells whether a window reaches into it.

let { sw, flex } = require("daRg")
let Behaviors = require("daRg.behaviors")
let { Watched } = require("frp")
let ui = require("game.ui")
let { px } = require("ss63.ui_kit")

// the scrolls above and everything that can be opened from them
let SCROLLS = ["own_settlement_info_scroll", "enemy_settlement_info_scroll", "own_character_info_scroll",
    "own_named_character_info_scroll", "enemy_character_info_scroll", "own_army_info_scroll", "own_garrison_info_scroll",
    "own_navy_info_scroll", "enemy_army_info_scroll", "own_agent_info_scroll", "agent_info_scroll", "unit_info_scroll",
    "building_info_scroll", "building_browser_scroll", "building_explorer_scroll", "advanced_settlement_info_scroll",
    "trade_summary_scroll", "family_tree_scroll", "fort_info_scroll"]
const CLOSED_FRAMES = 15    // one scroll replacing another leaves a short gap
const OPEN_FRAMES = 90      // it never opened

function anyOpen() {
    foreach (n in SCROLLS)
        if (ui.isScrollOpen(n))
            return true
    return false
}

function general(label) {
    if ((label ?? "") == "")
        return null
    let rec = ::game.campaign()?.findCharacterByLabel(label)
    return rec != null && rec.isAlive ? rec.character : null
}

function known(s) {
    return s != null && (s.owner?.name == ::game.localFaction()?.name || s.fowVisible) ? s : null
}

function townNamed(name) {
    return (name ?? "") == "" ? null : known(::game.campaign()?.settlementByName(name))
}

function townAt(x, y) {
    if ((x ?? -1) < 0 || (y ?? -1) < 0)
        return null
    let t = ::stratMap.tile(x, y)
    return t == null ? null : known(::stratMap.region(t.regionId)?.settlement)
}

function openGeneral(label) {
    let ch = general(label)
    if (ch == null)
        return "He is no longer on the map."
    return ui.showCharacter(ch) ? null : "His scroll cannot be opened now."
}

function openTown(name) {
    let s = townNamed(name)
    if (s == null)
        return "We know nothing of that town."
    return ui.showSettlement(s) ? null : "Its scroll cannot be opened now."
}

function makeLink(txt) {
    return function(label, onClick, extra = {}) {
        let state = Watched(0)
        let color = extra?.color ?? 0xFFF2E6C4
        let hover = extra?.hover ?? 0xFFFFD870
        let fx = extra?.fx ?? true
        let line = @() {
            watch = state
            behavior = Behaviors.Button
            onElemState = @(sf) state.set(sf)
            onClick = @(_evt) onClick()
            children = [
                txt(label, { color = (state.get() & S_HOVER) ? hover : color }.__update(fx ? {} : { fontFxColor = 0x00000000 }))
                { size = [flex(), px(1)], vplace = ALIGN_BOTTOM, rendObj = ROBJ_SOLID, color = (state.get() & S_HOVER) ? hover : color }
            ]
        }
        return "size" in extra ? { size = extra.size, clipChildren = true, children = line } : line
    }
}

function stepAside(back) {
    local waiting = false
    local seen = false
    local quiet = 0
    local turn = -1
    return {
        start = function() {
            waiting = true
            seen = false
            quiet = 0
            turn = ::game.campaign()?.turnNumber ?? -1
        }
        stop = function() { waiting = false }
        tick = function(onMap) {
            if (!waiting)
                return
            if (!onMap || (::game.campaign()?.turnNumber ?? -1) != turn) {
                waiting = false
                return
            }
            if (anyOpen()) {
                seen = true
                quiet = 0
            }
            else if (++quiet >= (seen ? CLOSED_FRAMES : OPEN_FRAMES)) {
                waiting = false
                back()
            }
        }
    }
}

return { general, townNamed, townAt, openGeneral, openTown, makeLink, stepAside, anyOpen, covers = @(right) right > sw(52) }
