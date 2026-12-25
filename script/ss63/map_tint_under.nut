// map_tint's layer on M2EX's ::uiTools "under" layer (script/ui/tools.nut, M2EX build of 2026-12-11): drawn over the
// 3D campaign map but under the HD HUD and the native scrolls. Registered by map_tint.nut; ui/tools.nut requires this
// file and calls it once per scene with ctl = map_tint's Watched, which holds the layer while the tint is on, else null.

let { sw, sh } = require("daRg")

return @(slot) @() {
    watch = slot
    size = [sw(100), sh(100)]
    children = slot.get() == null ? [] : [slot.get()]
}
