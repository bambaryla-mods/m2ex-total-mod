// Zoom for the flat maps (2026-12-24): the Map panel (map_overlays.nut) and the Chronicle's World page draw their map
// through make(). Mouse wheel = zoom at the cursor, drag = move, buttons in the lower left corner = +, -, the whole world
// and the parts of the world (map_views.nut, generated). UI ONLY, like ui_kit.nut.
//
// let zoom = make({ tilesW, tilesH, sea, bg, lines, names })     one per map: it keeps its own view
//   zoom.element(size, tint, marks)   the map: size = [w, h] on screen; tint = tinter(...); marks(w, h) = extra children over
//                                     the whole picture of that size (the boon stars), or null
//   zoom.reset()                      back to the whole world
// let tint = tinter(build)            the colours of one mode: build(set) makes the rectangles of a set, when first needed
//
// The engine draws ~5000 items a frame for the UI (more, and the names vanish), so only the rectangles on screen are sent,
// from the finest set that stays under MAX_ITEMS with the names: "coarse" (6-tile blocks) shows as stairs along the borders when
// zoomed in, "mid" and "fine" (region_map_rects_mid.nut, _fine.nut) do not. From NAMES_FROM on the region names are text of
// a fixed size instead of the stretched picture.

let { flex } = require("daRg")
let Behaviors = require("daRg.behaviors")
let { Watched } = require("frp")
let { min, max } = require("math")
let { px, makeTxt } = require("ss63.ui_kit")

const MAX_ZOOM = 8.0
const MAX_ITEMS = 4600     // rectangles and names together; the rest of the window needs some too
const NAME_ITEMS = 5       // a name and its four dark copies
const MID_FROM = 1.4      // not tried below: too many for a view that wide, only time lost
const FINE_FROM = 2.9
const NAMES_FROM = 1.9
const STEP = 1.4          // one press of + or -, one notch of the wheel
const BTN_W = 104
const BTN_H = 20
const INK = 0xFFF2E6C4
const GOLD = 0xFFB89A5A

let clamp = @(v, a, b) max(a, min(b, v))

// a view: z = magnification, x / y = the middle of the picture on screen, in fractions of the whole picture
function clampView(z, x, y) {
    let zz = clamp(z, 1.0, MAX_ZOOM)
    let h = 0.5 / zz
    return { z = zz, x = clamp(x, h, 1.0 - h), y = clamp(y, h, 1.0 - h) }
}

// the view that shows a box of fractions
function boxView(x0, y0, x1, y1) {
    return clampView(min(1.0 / (x1 - x0), 1.0 / (y1 - y0)), (x0 + x1) / 2.0, (y0 + y1) / 2.0)
}

// zoom by f with the point (fx, fy) of the window (fractions of it) staying where it is
function zoomAt(v, f, fx, fy) {
    let z = clamp(v.z * f, 1.0, MAX_ZOOM)
    return clampView(z, v.x + (fx - 0.5) * (1.0 / v.z - 1.0 / z), v.y + (fy - 0.5) * (1.0 / v.z - 1.0 / z))
}

// the commands of a tint that touch the view; colours that draw nothing are left out; null = more than limit (0 = none)
function cull(cmds, v, limit = 0) {
    let h = 50.0 / v.z
    let x0 = v.x * 100.0 - h
    let x1 = v.x * 100.0 + h
    let y0 = v.y * 100.0 - h
    let y1 = v.y * 100.0 + h
    let out = [[VECTOR_WIDTH, 0]]
    local col = null
    local fill = null
    foreach (c in cmds) {
        let op = c[0]
        if (op == VECTOR_RECTANGLE) {
            if (c[1] > x1 || c[2] > y1 || c[1] + c[3] < x0 || c[2] + c[4] < y0)
                continue
            if (col != null) {
                out.append(col, fill)
                col = null
            }
            out.append(c)
            if (limit > 0 && out.len() > limit)
                return null
        }
        else if (op == VECTOR_COLOR)
            col = c
        else if (op == VECTOR_FILL_COLOR)
            fill = c
    }
    return out
}

// what to draw of a tint in a view: the finest set that fits
function pick(tint, v, names = 0) {
    let limit = MAX_ITEMS - names * NAME_ITEMS
    if (v.z < 1.001)
        return tint.commands("coarse")
    return (v.z >= FINE_FROM ? cull(tint.commands("fine"), v, limit) : null)
        ?? (v.z >= MID_FROM ? cull(tint.commands("mid"), v, limit) : null)
        ?? cull(tint.commands("coarse"), v)
}

let txt = makeTxt(11)

function button(label, onClick, w = BTN_W) {
    let state = Watched(0)
    return @() {
        watch = state
        size = [px(w), px(BTN_H)]
        behavior = Behaviors.Button
        onElemState = @(sf) state.set(sf)
        onClick = @(_evt) onClick()
        rendObj = ROBJ_BOX
        fillColor = (state.get() & S_HOVER) ? 0xF0584218 : 0xD81C140E
        borderColor = GOLD
        borderWidth = px(1)
        borderRadius = px(3)
        halign = ALIGN_CENTER
        valign = ALIGN_CENTER
        stopMouse = true
        children = txt(label)
    }
}

// where on the element the mouse is, in fractions of it; the middle when the event does not tell
function pointOf(evt, size) {
    try {
        let r = evt?.targetRect
        let l = r?.l ?? evt?.target.getScreenPosX()
        let t = r?.t ?? evt?.target.getScreenPosY()
        if (l != null && t != null && evt?.screenX != null)
            return [clamp((evt.screenX - l) / size[0], 0.0, 1.0), clamp((evt.screenY - t) / size[1], 0.0, 1.0)]
    }
    catch (_e) {
    }
    return [0.5, 0.5]
}

local nameList = null     // [{ fx, fy, text }] every realm region at its label anchor
function regionNames() {
    if (nameList == null) {
        nameList = []
        let R = require("ss63.region_map_rects")
        foreach (r in require("ss63.realm_data").regions) {
            let c = R.centers?[r.id]
            if (c != null)
                nameList.append({ fx = (c[0] + 0.5) / R.tilesW, fy = (c[1] + 0.5) / R.tilesH, text = r.name })
        }
    }
    return nameList
}

function nameText(n, w, h) {
    return {
        pos = [n.fx * w - px(90), n.fy * h - px(8)]
        size = [px(180), px(16)]
        halign = ALIGN_CENTER
        valign = ALIGN_CENTER
        // dark copies round it: readable on any colour and on the parchment (the font's own glow and shadow are too faint)
        children = [[-1, 0], [1, 0], [0, -1], [0, 1]].map(@(o) {
            pos = [o[0] * px(1), o[1] * px(1)]
            children = txt(n.text, { fontSize = px(12), color = 0xFF000000, fontFx = FFT_NONE })
        }).append(txt(n.text, { fontSize = px(12), fontFx = FFT_NONE }))
    }
}

function tinter(build) {
    let made = {}
    return {
        commands = function(set) {
            if (!(set in made))
                made[set] <- build(set)
            return made[set]
        }
    }
}

function make(o) {
    let view = Watched(clampView(1.0, 0.5, 0.5))
    let set = @(v) view.set(v)
    let by = @(f) set(zoomAt(view.get(), f, 0.5, 0.5))

    let buttons = [
        {
            flow = FLOW_HORIZONTAL
            gap = px(4)
            children = [button("+", @() by(STEP), (BTN_W - 4) / 2), button("-", @() by(1.0 / STEP), (BTN_W - 4) / 2)]
        }
        button("Whole world", @() set(clampView(1.0, 0.5, 0.5)))
    ]
    foreach (b in require("ss63.map_views")) {
        let box = b
        buttons.append(button(box[0], @() set(boxView(box[1].tofloat() / o.tilesW, box[2].tofloat() / o.tilesH, box[3].tofloat() / o.tilesW, box[4].tofloat() / o.tilesH))))
    }
    let column = {
        size = flex()
        halign = ALIGN_LEFT
        valign = ALIGN_BOTTOM
        padding = px(6)
        children = { flow = FLOW_VERTICAL, gap = px(3), children = buttons }
    }

    let content = function(size, tint, marks) {
        let v = view.get()
        let w = size[0] * v.z
        let h = size[1] * v.z
        let r = 0.5 / v.z
        let names = v.z < NAMES_FROM ? []
            : regionNames().filter(@(n) n.fx > v.x - r && n.fx < v.x + r && n.fy > v.y - r && n.fy < v.y + r)
        let kids = [
            { rendObj = ROBJ_IMAGE, image = o.bg, size = [w, h] }
            { rendObj = ROBJ_VECTOR_CANVAS, size = [w, h], lineWidth = 0, commands = pick(tint, v, names.len()) }
            { rendObj = ROBJ_IMAGE, image = o.lines, size = [w, h] }
        ]
        if (v.z >= NAMES_FROM)
            kids.extend(names.map(@(n) nameText(n, w, h)))
        else if (o?.names != null)
            kids.append({ rendObj = ROBJ_IMAGE, image = o.names, size = [w, h] })
        if (marks != null)
            kids.extend(marks(w, h))
        return { pos = [-(v.x - 0.5 / v.z) * w, -(v.y - 0.5 / v.z) * h], size = [w, h], children = kids }
    }

    return {
        view
        reset = @() set(clampView(1.0, 0.5, 0.5))
        element = @(size, tint, marks = null) @() {
            watch = view
            size
            rendObj = ROBJ_SOLID
            color = o.sea
            clipChildren = true
            behavior = [Behaviors.TrackMouse, Behaviors.MoveResize]
            moveResizeModes = MR_AREA
            onMoveResize = function(dx, dy, _dw, _dh) {
                let v = view.get()
                if (v.z > 1.001)
                    set(clampView(v.z, v.x - dx.tofloat() / (size[0] * v.z), v.y - dy.tofloat() / (size[1] * v.z)))
                return {}
            }
            onMouseWheel = function(evt) {
                let p = pointOf(evt, size)
                set(zoomAt(view.get(), evt.button > 0 ? STEP : 1.0 / STEP, p[0], p[1]))
            }
            children = [content(size, tint, marks), column]
        }
    }
}

return { make, tinter, clampView, boxView, zoomAt, cull, pick, MAX_ZOOM, FINE_FROM, NAMES_FROM }
