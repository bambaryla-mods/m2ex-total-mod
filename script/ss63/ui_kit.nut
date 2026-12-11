// Shared look for the SS6.3 UI modules (2026-11-15). UI ONLY: it uses daRg's compile-time names (ROBJ_*, FFT_*), which
// exist only once the GUI is up, so no CORE module may require it (main.nut loads the UI modules on the first map).
//
//   px(v)          1080p pixels -> screen pixels, rounded the way the base HD HUD rounds them (scale = the factor)
//   bandLeft       the left edge of the centred 1920-wide HUD band (ultrawide screens)
//   makeTxt(size)  the mod's text maker (ink, font, shadow) at that 1080p size: txt("Hello", { color = ... })
//   makeBtn(txt)   the window button of bodyguards / unit_upgrade, labelled with that txt: btn(label, onClick, { enabled, size })

let { sw, sh, Fonts } = require("daRg")
let Behaviors = require("daRg.behaviors")
let { Watched } = require("frp")
let { min } = require("math")

let scale = min(sw(100) / 1920.0, sh(100) / 1080.0)
let px = @(v) (v * scale + 0.5).tointeger().tofloat()
let bandLeft = ((sw(100) - px(1920)) / 2).tointeger()

function makeTxt(size) {
    let fs = px(size)
    return @(str, extra = {}) {
        rendObj = ROBJ_TEXT
        text = str
        font = Fonts?.verdana_sml ?? 0
        fontSize = fs
        color = 0xFFF2E6C4
        fontFx = FFT_SHADOW
        fontFxColor = 0xFF000000
    }.__update(extra)
}

function makeBtn(txt) {
    return function(label, onClick, extra = {}) {
        let state = Watched(0)
        let enabled = extra?.enabled ?? true
        return @() {
            watch = state
            behavior = Behaviors.Button
            onElemState = @(sf) state.set(sf)
            onClick = @(_evt) enabled ? onClick() : null
            rendObj = ROBJ_BOX
            fillColor = !enabled ? 0xE8201A14 : (state.get() & S_HOVER) ? 0xF0584218 : 0xE81C140E
            borderColor = enabled ? 0xFFB89A5A : 0xFF5A4C32
            borderWidth = px(1)
            borderRadius = px(4)
            padding = [px(6), px(14)]
            halign = ALIGN_CENTER
            valign = ALIGN_CENTER
            size = extra?.size ?? SIZE_TO_CONTENT
            children = txt(label, { color = enabled ? 0xFFF2E6C4 : 0xFF7A6C52 })
        }
    }
}

return { scale, px, bandLeft, makeTxt, makeBtn }
