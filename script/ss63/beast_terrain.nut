// Forest Hordes terrain beasts (user 2026-12-03): in snowy provinces Armored Trolls take the Bestigors' place, on the
// coasts and in swamps Daedroths do. Recruitment is gated in the EDB (hidden resources bm_snow / bm_shore); this module
// swaps the unit in the scripted garrisons (castles.nut, start_garrisons.nut). Data: beast_terrain_data.nut
// (_session_tools/beast_terrain.py). Not a UI module, no handlers: a pure helper.
// On the steppe the Pit Lords take the Minotaurs' place (user 2026-12-13; hidden resource bm_steppe): beast_steppe_data.nut
// (_session_tools/pit_lords.py). Open country is judged apart from snow / shore, so a province can be both.

let D = require("ss63.beast_terrain_data")
let OPEN = require("ss63.beast_steppe_data")

const BESTIGOR = "Bestigor Herd"
let BY_KIND = { snow = "tw_armored_trolls", shore = "tw_daedroths" }

// the unit to spawn instead of `name` in this province / settlement (either key may be null)
function remap(name, province = null, settlement = null) {
    if (name == OPEN.from)
        return (province != null && province in OPEN.prov) || (settlement != null && settlement in OPEN.sett) ? OPEN.to : name
    if (name != BESTIGOR)
        return name
    let kind = (province != null ? D.prov?[province] : null) ?? (settlement != null ? D.sett?[settlement] : null)
    return kind != null ? (BY_KIND?[kind] ?? name) : name
}

// a whole list (castle_data home lists, start garrison entries)
function remapAll(names, province = null, settlement = null) {
    return names.map(@(n) remap(n, province, settlement))
}

return { remap, remapAll }
