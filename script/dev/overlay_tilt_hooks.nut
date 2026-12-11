// DEV probe (2026-12-03), parked: the on-map tint's camera under R / F / Q / E / wheel and at the map's edges.
// Turns the tint on, then logs once a second how far the tint's projection is from the engine's ("OVLS" lines:
// errMean / errMax in pixels over the province names in view) while the tester presses keys; then jumps the camera
// to the west, north and east edges and a corner. Copy to script/ss63/dev_hooks.nut to use.
let U = require("ss63.util")

function say(s) {
    error($"OVL: {s}\n")
}

local cx = 0
local cy = 0
local t = 0
::events.on("campaignTick", function(...) {
    if (t < 0 || ::game.campaign() == null || !U.mapUp())
        return
    t++
    try {
        if (t == 60) {
            cx = ::stratMap.cameraX().tointeger()
            cy = ::stratMap.cameraY().tointeger()
            say("=== UP")
        }
        else if (t == 100) {
            let MO = require("ss63.map_overlays")
            MO.tintMode.set("regions")
            MO.tintOn.set(true)
        }
        else if (t == 150)
            say("=== Q0")
        else if (t == 850) {
            ::game.camera.jumpTo(8, cy)
            say("=== W")
        }
        else if (t == 910) {
            ::game.camera.jumpTo(cx, ::stratMap.height() - 4)
            say("=== N")
        }
        else if (t == 970) {
            ::game.camera.jumpTo(::stratMap.width() - 6, cy)
            say("=== E")
        }
        else if (t == 1030) {
            ::game.camera.jumpTo(4, 4)
            say("=== SW")
        }
        else if (t == 1090)
            ::game.camera.jumpTo(cx, cy)
        if (t >= 150 && t % 10 == 0) {
            let s = require("ss63.map_tint").stats()
            let vc = ::stratMap.viewCorners()
            error($"OVLS {t} frames={s.frames} eye={s.eye} cosPitch={s.cosPitch} sinYaw={s.sinYaw} errMean={s.errMean} errMax={s.errMax} errN={s.errN} labels={s.labels} provinces={s.provinces} clipped={s.clipped} cam {::stratMap.cameraX()} {::stratMap.cameraY()} vc {vc[0].x} {vc[0].y} {vc[1].x} {vc[1].y} {vc[2].x} {vc[2].y} {vc[3].x} {vc[3].y}\n")
        }
        if (t == 1120) {
            say("=== DONE")
            t = -1
        }
    }
    catch (e) {
        say($"step {t} THREW {e}")
    }
})
