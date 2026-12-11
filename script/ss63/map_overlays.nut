// The strategy-map panel: four mode buttons by the campaign's bottom-left panel open a flat 2D map of all regions -
// the pre-rendered parchment background (data/ui/ss63/region_map_bg.png, _session_tools/gen_region_map_bg.py) tinted
// per province, with the region labels. One button per mode: [Schools] school in each settlement, [Diplomatic] current
// holder's faction colour, [Regions] the 85 realm regions in alternating colours (script/ss63/region_map_colours.nut,
// _session_tools/gen_region_map_colours.py), [Core] each realm's core provinces in its faction colour.
//
// Buttons sit left of the campaign's bottom-left panel (ultrawide) or in a row above it (16:9). All are off by default.
// [On map] (2026-12-03) paints the modes on the 3D campaign map itself instead (map_tint.nut draws it): while it is
// on, the mode buttons pick what the map shows and the flat panel stays shut.
// Region data: script/ss63/realm_data.nut (regions list); province tile rectangles: region_map_rects.nut.
// (The badges and labels on the 3D map, and the engine-texture tint, were dropped on 2026-11-10 and their code removed
// on 2026-11-15: daRg cannot draw an engine texture handle.)

let { sw, sh, flex, Picture } = require("daRg")
let Behaviors = require("daRg.behaviors")
let { Watched } = require("frp")
let { hud } = require("game.ui")
let { min, max } = require("math")
let U = require("ss63.util")
let RECTS = require("ss63.region_map_rects")
// not shown in any map mode: the ice frame round the map is one huge region, its fill glitches
let NO_TINT = { Wasteland_Province = true }
let { px, bandLeft, makeTxt } = require("ss63.ui_kit")
let abs = @(v) v < 0 ? -v : v

// Buttons: next to the campaign's bottom-left panel (art.nut campaign.left: h 240, 35 px overflow strip to its left,
// minimap opening at y = 48). Ultrawide: vertical stack just left of it. 16:9 (no room): a row above its frieze.
// (Constants must come before the lets below that use them.)
const BTN_W = 86
const BTN_H = 24
const PANEL_H = 240
const PANEL_OVERFLOW = 35
const PANEL_RADAR_Y = 48
const FLIP_Y = true          // M2TW tile y grows northward; image y = mapH - 1 - tileY. Set false to un-flip.
let MAP_TILES_W = RECTS.tilesW // the campaign map in tiles (1674 x 887 since 2026-11-13)
let MAP_TILES_H = RECTS.tilesH
const LAND_R = 214           // the parchment in region_map_bg.png (gen_region_map_bg.py LAND)
const LAND_G = 200
const LAND_B = 164
const OVERLAP = 0.35         // tiles each tint strip is grown by, to close the seams between strips
const SEA_FILL = 0xFF263E5C
const WARN = 0xFFE87A5E

let PANEL_TOP = sh(100) - px(PANEL_H)
let STACK_X = bandLeft - px(PANEL_OVERFLOW) - px(BTN_W) - px(8)
let SIDE_MODE = STACK_X - px(BTN_W) - px(6) >= px(8)   // room for two columns
// Ultrawide: two columns. Right (next to the panel) = map modes, left = windows. slot -> [col, row]
let SIDE_GRID = {
    [0] = [1, 0], [1] = [1, 1], [2] = [1, 2], [3] = [1, 3], [-1] = [1, 4], [-2] = [1, 5], // Schools Diplomatic Regions Core Scars Taint
    [-4] = [0, 0], [-3] = [0, 1], [4] = [0, 2], [5] = [0, 3], [6] = [0, 4], [-5] = [0, 5] // Chronicle Missions Sejm Army Research Espionage
}
function btnPos(slot) {
    if (!SIDE_MODE)
        return [bandLeft + px(8) + slot * (px(BTN_W) + px(6)), PANEL_TOP - px(BTN_H) - px(6)]
    let g = SIDE_GRID?[slot] ?? [1, slot]
    return [STACK_X - (1 - g[0]) * (px(BTN_W) + px(6)), PANEL_TOP + px(PANEL_RADAR_Y) + g[1] * (px(BTN_H) + px(6))]
}

const INK = 0xFFF2E6C4
const INK_DIM = 0xFFB0A488
const GOLD = 0xFFB89A5A
const GREY = 0xFF9A9A9A

// --- state ------------------------------------------------------------------------------------------------
let visible = Watched(false)   // campaign screen up
let mapOn = Watched(false)     // the flat Map panel
let mapMode = Watched("schools") // what the Map panel colours: schools | diplomatic | regions | core
let mapTint = Watched([])      // ROBJ_VECTOR_CANVAS commands: owner-coloured province rectangles
let mapBg = Picture("ui/ss63/region_map_bg.png") // data/-relative, through the mod overlay
let mapLines = Picture("ui/ss63/region_map_lines.png") // sea + coast + borders, land transparent: drawn over the tint
let mapNotice = Watched("")    // red one-liner when the texture could not be made
let mapKeys = Watched([])      // legend swatches for the diplomatic / core modes: [{ color, label }]
let schoolPct = Watched("")     // Schools mode: the share of the realm each school holds
let schoolBoons = Watched([])   // Schools mode: [text] one line per active realm boon
let mapLabels = Watched([])    // [{ fx, fy, text, c }] fractions of the image
let tintOn = Watched(false)    // the modes are painted on the 3D map (map_tint.nut follows this)
let tintMode = Watched("diplomatic") // which mode the 3D map shows

local frame = 0
local mapTurn = -1             // turn the tint was last built for

function say(msg) {
    println($"ss63 map_overlays: {msg}")
}

// --- data gathering (not per frame) -----------------------------------------------------------------------
function factionColour(f) {
    try {
        let r = f.record
        if (r != null)
            return 0xFF000000 | (r.primaryRed << 16) | (r.primaryGreen << 8) | r.primaryBlue
    }
    catch (_e) {
    }
    return 0xFFFFFFFF
}

// Resolves label anchors once per toggle-on: the region's centre tile (region_map_rects.nut centers - the tile
// deepest inside the region, north up), falling back to the capital settlement. tx/ty are game tile coordinates
// (y grows northward), so the north-up centre is flipped back.
function gatherRegions() {
    let out = []
    try {
        let regions = require("ss63.realm_data").regions
        let centers = RECTS?.centers ?? {}
        let tilesH = MAP_TILES_H
        foreach (r in regions) {
            try {
                let provs = []
                foreach (pid in r.provinces) {
                    let p = ::stratMap.findRegion(pid)
                    if (p != null)
                        provs.append(p)
                }
                let c = centers?[r.id]
                local tx = null
                local ty = null
                if (c != null) {
                    tx = c[0]
                    ty = tilesH - 1 - c[1]
                }
                else {
                    let s = ::stratMap.findRegion(r.capital)?.settlement
                    if (s == null)
                        continue
                    tx = s.tileX
                    ty = s.tileY
                }
                out.append({ id = r.id, name = r.name, tx = tx, ty = ty, provinces = provs })
            }
            catch (e) {
                say($"region {r?.name}: {e}")
            }
        }
    }
    catch (e) {
        say($"gatherRegions failed: {e}")
    }
    return out
}

// --- flat map: texture + labels ---------------------------------------------------------------------------
function currentTurn() {
    try {
        let c = ::game.campaign()
        if (c != null && c.isOpen)
            return c.turnNumber
    }
    catch (_e) {
    }
    return -1
}

function labelsNow() {
    let out = []
    local boon = {}   // Schools mode: region id -> 1/2, the realm boon cluster it is part of
    if (mapMode.get() == "schools") {
        try {
            boon = require("ss63.school_boons").regionTiers()
        }
        catch (e) {
            error($"ss63 map_overlays: boon tiers failed: {e}")
        }
    }
    foreach (rd in gatherRegions()) {
        let ty = FLIP_Y ? (MAP_TILES_H - 1 - rd.ty) : rd.ty
        let mark = (boon?[rd.id] ?? 0) == 2 ? " **" : (boon?[rd.id] ?? 0) == 1 ? " *" : ""
        out.append({
            fx = (rd.tx + 0.5) / MAP_TILES_W
            fy = (ty + 0.5) / MAP_TILES_H
            text = rd.name + mark
            c = INK // neutral: the colours on this map are the schools
        })
    }
    return out
}

// Map panel colours: the nationality school standing in each province's settlement. No school = the parchment.
let SCHOOL_FILL = [
    { id = "polonus",  label = "Polonus",  color = 0xFFF4F2EC } // white
    { id = "romanus",  label = "Romanus",  color = 0xFFB8463C } // red
    { id = "britonus", label = "Britonus", color = 0xFF5E9A4E } // green
    { id = "burgher",  label = "Burgher",  color = 0xFF55524E } // dark grey
    { id = "native",   label = "Native",   color = 0xFF3E8C88 } // teal
]
const FOCUS_FILL = 0xFFE8C66A  // the region a school is being chosen for
local focusRegion = null       // region id highlighted on the Schools map (set by openMap)

// --- per-mode province colours ------------------------------------------------------------------------------
// Each returns a function (provinceName, Region) -> null (parchment shows), an argb, or an array of argbs (stripes).
const REBEL_FILL = 0xFF8A8A8A
const STRIPE_ROWS = 2        // tile rows per stripe where a province is the core of several realms
// alternating region colours (index from region_map_colours.nut; neighbouring regions never share one)
let REGION_PALETTE = [0xFFC9A66B, 0xFF8FAE7A, 0xFF7F9BB8, 0xFFB98579, 0xFFA48FBE, 0xFF7FB3AA]
let MODE_TITLES = {
    schools = "Schools of the Realm"
    diplomatic = "Diplomatic Map"
    regions = "Regions of the Realm"
    core = "Core Kingdoms"
    scars = "Scarred Land"
    taint = "The Dark Faiths"
}

// Scars mode (scars.nut, 2026-11-19): war damage by tier, ruins in black and red stripes. Sound land shows parchment.
let SCAR_FILL = [null, 0xFFD9A441, 0xFFC0502E, 0xFF6E1E1A]
let RUIN_FILL = [0xFF1A1A1A, 0xFF6E1E1A]
function scarsColourFn() {
    let Sc = require("ss63.scars")
    return function(name, _reg) {
        if (Sc.ruinOf(name) != null)
            return RUIN_FILL
        return SCAR_FILL[Sc.tierOf(name)]
    }
}

function liveFaction(name) {
    try {
        return U.factionNamed(name)
    }
    catch (_e) {
    }
    return null
}

// live record colour when the faction is in the campaign, else descr_sm_factions' primary colour
function colourOfFactionName(name) {
    let f = liveFaction(name)
    if (f != null)
        return factionColour(f)
    try {
        return require("ss63.region_map_colours").factionColour?[name] ?? GREY
    }
    catch (_e) {
    }
    return GREY
}

// Schools mode: the school chosen per province (schools.nut). Established = solid; still being established = stripes of
// the school colour and parchment; the region a choice is open for = gold.
function schoolColourFn() {
    let S = require("ss63.schools")
    let fillOf = {}
    foreach (f in SCHOOL_FILL)
        fillOf[f.id] <- f.color
    let focus = {}
    foreach (p in (focusRegion == null ? [] : (S.regionById?[focusRegion]?.provinces ?? [])))
        focus[p] <- true
    let LAND = 0xFF000000 | (LAND_R << 16) | (LAND_G << 8) | LAND_B
    return function(name, _reg) {
        if (name in focus)
            return FOCUS_FILL
        let done = S.schoolOf(name)
        if (done != null)
            return fillOf[done]
        let pend = S.pendingOf(name)
        return pend == null ? null : [fillOf[pend], LAND]
    }
}

function diplomaticColourFn() {
    return function(_name, reg) {
        let f = reg.faction
        if (f == null || f.name == "slave")
            return REBEL_FILL
        return factionColour(f)
    }
}

function regionColourFn() {
    let C = require("ss63.region_map_colours").regionColour
    let byProvince = {}
    foreach (r in require("ss63.realm_data").regions) {
        let idx = C?[r.id]
        if (idx == null)
            continue
        foreach (p in r.provinces)
            byProvince[p] <- REGION_PALETTE[idx % REGION_PALETTE.len()]
    }
    return @(name, _reg) byProvince?[name]
}

// province -> [argb] of every realm whose core it is (a province shared by two cores is striped)
function coreColourFn() {
    let byProvince = {}
    foreach (fname, provs in require("ss63.realm_data").cores) {
        let c = colourOfFactionName(fname)
        foreach (p in provs) {
            if (!(p in byProvince))
                byProvince[p] <- []
            byProvince[p].append(c)
        }
    }
    return @(name, _reg) byProvince?[name]
}

// Taint mode (taint.nut, 2026-11-19): the dead's faith in violet, the herds' in green, four steps by tier; land the dark
// holds solid; haunted provinces striped ghost-blue, herd-marked woods striped red.
let DEAD_FILL = [null, 0xFFB7A6CF, 0xFF8466AE, 0xFF4E2F7A]
let WILD_FILL = [null, 0xFFA9C79A, 0xFF6E9C5A, 0xFF35602A]
let DEAD_LAND = 0xFF2A1838
let WILD_LAND = 0xFF1C3014
let HAUNT_FILL = 0xFF9FD6E8
let MARK_FILL = 0xFFC0402E
function taintColourFn() {
    let T = require("ss63.taint")
    local Hn = null
    local Mk = null
    try { Hn = require("ss63.haunt") } catch (_e) {}
    try { Mk = require("ss63.herd_marks") } catch (_e) {}
    return function(name, reg) {
        let o = reg?.faction?.name
        local fill = null
        if (o == "undead" || o == "hell")
            fill = DEAD_LAND
        else if (o == "forest")
            fill = WILD_LAND
        else {
            let st = reg?.settlement
            if (st != null) {
                let d = T.darkOf(st)
                fill = (d.kind == "dead" ? DEAD_FILL : WILD_FILL)[T.tierOf(d.share)]
            }
        }
        let stripe = (Hn?.level(name) ?? 0) > 0 ? HAUNT_FILL : (Mk?.level(name) ?? 0) > 0 ? MARK_FILL : null
        return stripe == null ? fill : [fill ?? (0xFF000000 | (LAND_R << 16) | (LAND_G << 8) | LAND_B), stripe]
    }
}

function colourFnFor(mode) {
    if (mode == "taint")
        return taintColourFn()
    if (mode == "scars")
        return scarsColourFn()
    if (mode == "diplomatic")
        return diplomaticColourFn()
    if (mode == "regions")
        return regionColourFn()
    if (mode == "core")
        return coreColourFn()
    return schoolColourFn()
}

// The engine draws a limited number of items per frame for the panel (a canvas of ~5600 rectangles left room for
// only ~20 of the 89 labels). So vertically stacked strips whose edges are within MERGE_TOL tiles are joined into one
// taller rectangle; the lines image on top hides the small spill at coasts and borders.
const MERGE_TOL = 4 // one 4-tile block of region_map_rects.nut (the tint is built on 4x4 blocks since the 1674x887 map)
let TINT_SX = 100.0 / MAP_TILES_W
let TINT_SY = 100.0 / MAP_TILES_H
function mergeStrips(rs) {
    rs.sort(@(a, b) a[1] <=> b[1] || a[0] <=> b[0])
    let out = []
    local open = []
    foreach (r in rs) {
        let y = r[1]
        open = open.filter(@(o) o[1] + o[3] >= y)
        local merged = false
        foreach (o in open) {
            if (o[1] + o[3] == y && abs(o[0] - r[0]) <= MERGE_TOL && abs((o[0] + o[2]) - (r[0] + r[2])) <= MERGE_TOL) {
                let nx = min(o[0], r[0])
                let ne = max(o[0] + o[2], r[0] + r[2])
                o[0] = nx
                o[2] = ne - nx
                o[3] += r[3]
                merged = true
                break
            }
        }
        if (!merged) {
            let n = [r[0], r[1], r[2], r[3]]
            open.append(n)
            out.append(n)
        }
    }
    return out.map(@(o) [VECTOR_RECTANGLE, o[0] * TINT_SX, o[1] * TINT_SY, (o[2] + OVERLAP) * TINT_SX, (o[3] + OVERLAP) * TINT_SY])
}

// The tint as ROBJ_VECTOR_CANVAS commands: every province's rectangles (script/ss63/region_map_rects.nut,
// tiles, north up) filled with the mode's colour. daRg cannot draw an engine texture handle (Picture("tex:N")
// came out empty in game), so MapImage.makeTexture is not used.

// the same for any colour function (name, Region) -> argb | [argb...] | null; the Chronicle's world portraits use it
function tintWith(colourOf) {
    let R = RECTS
    // Opaque colours: daRg colours are premultiplied, so translucent fills washed out and translucent row strips
    // left visible seams. Opaque strips can overlap freely, so each one is grown by OVERLAP tiles to close the
    // seams; region_map_lines.png on top restores the sea, the coast and the borders.
    let byColour = {} // argb -> [VECTOR_RECTANGLE commands]
    let add = function(argb, x, y, w, h) {
        if (!(argb in byColour))
            byColour[argb] <- []
        byColour[argb].append([x, y, w, h])
    }
    foreach (name, rs in R.provinces) {
        if (name in NO_TINT)
            continue
        let reg = ::stratMap.findRegion(name)
        if (reg == null)
            continue
        let col = colourOf(name, reg)
        if (col == null)
            continue // the parchment shows through
        for (local i = 0; i + 3 < rs.len(); i += 4) {
            if (typeof col != "array" || col.len() == 1) {
                add(typeof col == "array" ? col[0] : col, rs[i], rs[i + 1], rs[i + 2], rs[i + 3])
                continue
            }
            // stripes: one colour per STRIPE_ROWS band of map rows
            for (local row = 0; row < rs[i + 3]; row++) {
                let y = rs[i + 1] + row
                add(col[(y / STRIPE_ROWS) % col.len()], rs[i], y, rs[i + 2], 1)
            }
        }
    }
    let cmds = [[VECTOR_WIDTH, 0]]
    foreach (argb, list in byColour) {
        cmds.append([VECTOR_COLOR, argb])
        cmds.append([VECTOR_FILL_COLOR, argb])
        cmds.extend(mergeStrips(list))
    }
    return cmds
}

function tintCommands(mode) {
    return tintWith(colourFnFor(mode))
}

// Legend swatches [{ color, label }] for the faction modes: who holds land now (most provinces first), or every
// realm with a core. The schools and regions legends are fixed and built with the panel.
function legendKeysFor(mode) {
    let out = []
    if (mode == "diplomatic") {
        let count = {}
        let facs = {}
        local rebels = 0
        let n = ::stratMap.regionCount()
        for (local i = 0; i < n; i++) {
            let r = ::stratMap.region(i)
            if (r == null || r.isSea || r.name in NO_TINT)
                continue
            let f = r.faction
            if (f == null || f.name == "slave") {
                rebels++
                continue
            }
            count[f.name] <- (count?[f.name] ?? 0) + 1
            facs[f.name] <- f
        }
        let names = count.keys()
        names.sort(function(a, b) {
            let d = count[b] <=> count[a]
            return d != 0 ? d : a <=> b
        })
        foreach (nm in names) {
            let f = facs[nm]
            let dn = (f.displayName ?? "") != "" ? f.displayName : nm
            out.append({ color = factionColour(f), label = $"{dn} ({count[nm]})" })
        }
        if (rebels > 0)
            out.append({ color = REBEL_FILL, label = $"Rebels ({rebels})" })
    }
    else if (mode == "scars") {
        out.append({ color = SCAR_FILL[1], label = "Scarred" })
        out.append({ color = SCAR_FILL[2], label = "Ravaged" })
        out.append({ color = SCAR_FILL[3], label = "Ruined" })
        out.append({ color = RUIN_FILL[0], label = "a ruin (razed)" })
    }
    else if (mode == "taint") {
        out.append({ color = DEAD_FILL[1], label = "the dead's faith: uneasy" })
        out.append({ color = DEAD_FILL[2], label = "tainted" })
        out.append({ color = DEAD_FILL[3], label = "fallen" })
        out.append({ color = WILD_FILL[1], label = "the herds' faith: uneasy" })
        out.append({ color = WILD_FILL[2], label = "tainted" })
        out.append({ color = WILD_FILL[3], label = "fallen" })
        out.append({ color = DEAD_LAND, label = "held by the dead / Hell" })
        out.append({ color = WILD_LAND, label = "held by the herds" })
        out.append({ color = HAUNT_FILL, label = "haunted ground" })
        out.append({ color = MARK_FILL, label = "herd-marked woods" })
    }
    else if (mode == "core") {
        let D = require("ss63.realm_data")
        let names = D.cores.keys()
        names.sort()
        foreach (nm in names)
            out.append({ color = colourOfFactionName(nm), label = D.rulesets?[nm]?.stem ?? nm })
    }
    return out
}

// "Of our 23 provinces: Polonus 35% · Romanus 9% · ... · establishing 4% · no school 30%"
function schoolShareText() {
    let st = require("ss63.schools").stats()
    if (st.total == 0)
        return ""
    let pct = @(n) $"{(100.0 * n / st.total + 0.5).tointeger()}%"
    let parts = []
    local pend = 0
    foreach (f in SCHOOL_FILL) {
        let n = st.done?[f.id] ?? 0
        pend += st.pend?[f.id] ?? 0
        if (n > 0)
            parts.append($"{f.label} {pct(n)}")
    }
    if (pend > 0)
        parts.append($"establishing {pct(pend)}")
    if (st.none > 0)
        parts.append($"no school {pct(st.none)}")
    return $"Of our {st.total} provinces:  " + "   ".join(parts)
}

// "Britonus realm (4 regions): guns & artillery 15% cheaper, refresh 1 turn faster"
function boonLines() {
    let out = []
    try {
        foreach (b in require("ss63.school_boons").status()) {
            if (b.bad)
                out.append({ t = $"{b.label} under-represented ({b.size}% of regions, under a third): {b.text}", c = WARN })
            else
                out.append({ t = $"{b.label} realm ({b.size} regions): {b.text}", c = GOLD })
        }
    }
    catch (e) {
        error($"ss63 map_overlays: boons failed: {e}")
    }
    return out
}

// force = the panel was just opened; otherwise the tint is rebuilt only when the turn changed.
function buildMap(force) {
    try {
        let turn = currentTurn()
        if (!force && turn == mapTurn)
            return
        mapTurn = turn
        try {
            mapLabels.set(labelsNow())
        }
        catch (e) {
            error($"ss63 map_overlays: labels failed: {e}")
        }
        local problem = ""
        try {
            mapTint.set(tintCommands(mapMode.get()))
            mapKeys.set(legendKeysFor(mapMode.get()))
            if (mapMode.get() == "schools") {
                schoolPct.set(schoolShareText())
                schoolBoons.set(boonLines())
            }
        }
        catch (e) {
            problem = $"Map tint failed: {e}. Labels only."
            error($"ss63 map_overlays: {problem}")
        }
        mapNotice.set(problem)
    }
    catch (e) {
        error($"ss63 map_overlays: buildMap failed: {e}")
    }
}

try {
    ::events.on("FactionTurnStart", function(...) {
        if (mapOn.get())
            buildMap(false)
    })
    ::events.on("unloadCampaign", function(...) {
        mapOn.set(false)
        mapTurn = -1
    })
}
catch (e) {
    say($"events.on unavailable: {e}")
}

// Runs every frame (RtPropUpdate): tracks the campaign screen, and rebuilds an open panel's tint when the turn changes.
function sync() {
    try {
        let show = hud.screen() == "campaign"
        if (show != visible.get()) {
            visible.set(show)
            if (!show)
                mapOn.set(false)
        }
        if (show && mapOn.get() && ++frame % 30 == 0)
            buildMap(false)
    }
    catch (e) {
        say($"sync failed: {e}")
    }
    return {}
}

// --- drawing ----------------------------------------------------------------------------------------------
let txt = makeTxt(12)

// One button per Map panel mode. Clicking the open mode closes the panel; any other mode opens/switches to it.
// With [On map] on, the button picks the mode painted on the 3D map instead.
function modeBtn(label, mode, tip, slot) {
    let state = Watched(0)
    let lit = @() tintOn.get() ? tintMode.get() == mode : (mapOn.get() && mapMode.get() == mode)
    return @() {
        watch = [state, mapOn, mapMode, tintOn, tintMode]
        pos = btnPos(slot)
        size = [px(BTN_W), px(BTN_H)]
        behavior = Behaviors.Button
        onElemState = @(sf) state.set(sf)
        onClick = function(_evt) {
            if (tintOn.get()) {
                tintMode.set(mode)
                return
            }
            if (mapOn.get() && mapMode.get() == mode) {
                mapOn.set(false)
                return
            }
            focusRegion = null
            mapMode.set(mode)
            mapOn.set(true)
            buildMap(true)
        }
        onHover = @(on) hud.tooltip(on ? tip : "")
        rendObj = ROBJ_BOX
        fillColor = lit() ? 0xE0503C1C : (state.get() & S_HOVER) ? 0xE02C2014 : 0xC01C140E
        borderColor = lit() ? 0xFFE8C66A : GOLD
        borderWidth = px(1)
        borderRadius = px(4)
        halign = ALIGN_CENTER
        valign = ALIGN_CENTER
        stopMouse = true
        children = txt(label, { color = lit() ? 0xFFFFE8B0 : INK, fontSize = px(13) })
    }
}

// [On map]: one row above the first mode button
function makeTintBtn() {
    let state = Watched(0)
    let p0 = btnPos(0)
    return @() {
        watch = [state, tintOn]
        pos = [p0[0], p0[1] - px(BTN_H) - px(6)]
        size = [px(BTN_W), px(BTN_H)]
        behavior = Behaviors.Button
        onElemState = @(sf) state.set(sf)
        onClick = function(_evt) {
            let v = !tintOn.get()
            if (v)
                mapOn.set(false)
            tintOn.set(v)
        }
        onHover = @(on) hud.tooltip(on ? "Paint the map modes on the campaign map itself; the buttons below pick the mode" : "")
        rendObj = ROBJ_BOX
        fillColor = tintOn.get() ? 0xE0503C1C : (state.get() & S_HOVER) ? 0xE02C2014 : 0xC01C140E
        borderColor = tintOn.get() ? 0xFFE8C66A : GOLD
        borderWidth = px(1)
        borderRadius = px(4)
        halign = ALIGN_CENTER
        valign = ALIGN_CENTER
        stopMouse = true
        children = txt("On map", { color = tintOn.get() ? 0xFFFFE8B0 : INK, fontSize = px(13) })
    }
}

let mapBtns = [
    modeBtn("Schools", "schools", "Map of the schools: which nationality a general gains in each province", 0)
    modeBtn("Diplomatic", "diplomatic", "Map of who holds each province now, in faction colours", 1)
    modeBtn("Regions", "regions", "Map of the realm regions, each in its own colour", 2)
    modeBtn("Core", "core", "Map of the core kingdom lands of each realm, in faction colours", 3)
    // above the stack on ultrawide (slots 4-5 are the Sejm and the Army), at the end of the row on 16:9
    modeBtn("Scars", "scars", "Map of the scarred land: war damage, ruins and last year's refugees", SIDE_MODE ? -1 : 6)
    modeBtn("Taint", "taint", "Map of the dark faiths: the dead's and the herds' faith in each province, haunted ground and herd-marked woods", SIDE_MODE ? -2 : 7)
    makeTintBtn()
]

// --- the Map panel ------------------------------------------------------------------------------------------
let MAP_PAD = 10
let mapW = min(px(1536), (sh(100) - px(120)) * MAP_TILES_W / MAP_TILES_H)
let mapH = mapW * MAP_TILES_H / MAP_TILES_W
let panelW = mapW + px(MAP_PAD * 2)

// halo copies per label: whatever the per-frame item budget leaves after the tint (see mergeStrips)
const ITEM_BUDGET = 5000
function mapLabel(l, copies) {
    return {
        pos = [l.fx * mapW, l.fy * mapH]
        size = [0, 0]
        children = {
            pos = [-px(60), -px(7)]
            size = [px(120), SIZE_TO_CONTENT]
            halign = ALIGN_CENTER
            // dark halo (4 offset copies) so the name reads on any tint, light or dark
            children = [[-1, 0], [1, 0], [0, -1], [0, 1]].slice(0, copies).map(@(o) {
                size = [px(120), SIZE_TO_CONTENT]
                halign = ALIGN_CENTER
                pos = [o[0] * px(1), o[1] * px(1)]
                children = txt(l.text, { color = 0xFF000000, fontSize = px(11) })
            }).append({
                size = [px(120), SIZE_TO_CONTENT]
                halign = ALIGN_CENTER
                children = txt(l.text, { color = l.c, fontSize = px(11) })
            })
        }
    }
}

function makeCloseBtn() {
    let state = Watched(0)
    return @() {
        watch = state
        size = [px(70), px(BTN_H)]
        behavior = Behaviors.Button
        onElemState = @(sf) state.set(sf)
        onClick = @(_evt) mapOn.set(false)
        rendObj = ROBJ_BOX
        fillColor = (state.get() & S_HOVER) ? 0xE02C2014 : 0xC01C140E
        borderColor = GOLD
        borderWidth = px(1)
        borderRadius = px(4)
        halign = ALIGN_CENTER
        valign = ALIGN_CENTER
        stopMouse = true
        children = txt("Close", { fontSize = px(13) })
    }
}
let closeBtn = makeCloseBtn()

// labels in their own element, so the heavy tint canvas below does not share a redraw with them
let labelLayer = @() {
    watch = [mapLabels, mapTint]
    size = [mapW, mapH]
    children = function() {
        let labels = mapLabels.get()
        let copies = max(0, min(4, (ITEM_BUDGET - mapTint.get().len()) / max(1, labels.len()) - 1))
        return labels.map(@(l) mapLabel(l, copies))
    }()
}

// The tint is cut into several canvases: one canvas with thousands of commands made the text drawn after it vanish
// (only the first few labels showed). Each chunk repeats the current colour so it stands alone.
const CANVAS_CHUNK = 100000
function tintCanvases(cmds) {
    let out = []
    local cur = []
    local col = null
    local fill = null
    let flush = function() {
        if (cur.len() > 0)
            out.append({ rendObj = ROBJ_VECTOR_CANVAS, size = [mapW, mapH], lineWidth = 0, commands = cur })
        cur = []
    }
    foreach (c in cmds) {
        if (cur.len() >= CANVAS_CHUNK) {
            flush()
            cur.append([VECTOR_WIDTH, 0])
            if (col != null) {
                cur.append(col)
                cur.append(fill)
            }
        }
        if (c[0] == VECTOR_COLOR)
            col = c
        else if (c[0] == VECTOR_FILL_COLOR)
            fill = c
        cur.append(c)
    }
    flush()
    return out
}

let mapArea = @() {
    watch = mapTint
    size = [mapW, mapH]
    rendObj = ROBJ_SOLID
    color = SEA_FILL
    children = [
        { rendObj = ROBJ_IMAGE, image = mapBg, size = [mapW, mapH] }
    ].extend(tintCanvases(mapTint.get())).extend([
        { rendObj = ROBJ_IMAGE, image = mapLines, size = [mapW, mapH] }
        labelLayer
    ])
}

// one swatch per school colour, plus the parchment for "no school"
function swatch(color, label) {
    return {
        flow = FLOW_HORIZONTAL
        valign = ALIGN_CENTER
        gap = px(5)
        children = [
            { rendObj = ROBJ_BOX, size = [px(14), px(14)], fillColor = color, borderColor = 0xFF000000, borderWidth = px(1) }
            txt(label, { color = INK })
        ]
    }
}
let legendItems = SCHOOL_FILL.map(@(f) swatch(f.color, f.label))
legendItems.append(swatch(0xFF000000 | (LAND_R << 16) | (LAND_G << 8) | LAND_B, "no school"))
legendItems.append(txt("Striped: still being established.", { color = INK_DIM }))
let schoolLegend = {
    flow = FLOW_HORIZONTAL
    valign = ALIGN_CENTER
    gap = px(18)
    children = legendItems
}

const KEYS_PER_ROW = 8
let LAND_FILL = 0xFF000000 | (LAND_R << 16) | (LAND_G << 8) | LAND_B

// the legend under the map for the current mode
function legendRows() {
        let mode = mapMode.get()
        if (mode == "schools") {
            let srows = [schoolLegend, txt(schoolPct.get(), { color = INK })]
            if (schoolBoons.get().len() == 0)
                srows.append(txt("No realm boons yet: 3 adjacent regions of one school give one, 5 a stronger one (* and ** on the map). A school under a third of the regions is penalised.", { color = INK_DIM }))
            foreach (b in schoolBoons.get())
                srows.append(txt(b.t, { color = b.c }))
            return srows
        }
        if (mode == "regions")
            return [txt("Each colour block is one realm region; neighbouring regions never share a colour.", { color = INK_DIM })]
        let rows = []
        let keys = mapKeys.get()
        for (local i = 0; i < keys.len(); i += KEYS_PER_ROW)
            rows.append({
                flow = FLOW_HORIZONTAL
                valign = ALIGN_CENTER
                gap = px(18)
                children = keys.slice(i, min(i + KEYS_PER_ROW, keys.len())).map(@(k) swatch(k.color, k.label))
            })
        if (mode == "taint") {
            local line = ""
            try {
                let sm = require("ss63.taint").summary()
                let n = sm.tiers[0] + sm.tiers[1] + sm.tiers[2] + sm.tiers[3]
                line = $"Our {n} towns: clean {sm.tiers[0]}, uneasy {sm.tiers[1]}, tainted {sm.tiers[2]}, fallen {sm.tiers[3]}.  Hosts at the gates: {sm.hosts}.  Dark faith: 10% uneasy, 25% tainted, 50% fallen."
            }
            catch (_e) {}
            rows.append(txt(line, { color = INK_DIM }))
        }
        else if (mode == "scars") {
            local ruins = 0
            local ours = 0
            local moved = 0
            try {
                let Sc = require("ss63.scars")
                let n = ::stratMap.regionCount()
                for (local i = 0; i < n; i++) {
                    let r = ::stratMap.region(i)
                    if (r != null && Sc.ruinOf(r.name) != null) {
                        ruins++
                        if (r.faction?.name == "commonwealth")
                            ours++
                    }
                }
                foreach (fl in Sc.flowsLastTurn())
                    moved += fl.n
            }
            catch (_e) {}
            rows.append(txt($"Ruins {ruins} (ours {ours}).  Refugees last year: {moved} people moved.  War damage heals in quiet years; ravaged land loses people.", { color = INK_DIM }))
        }
        else if (mode == "core")
            rows.append({
                flow = FLOW_HORIZONTAL
                valign = ALIGN_CENTER
                gap = px(18)
                children = [
                    swatch(LAND_FILL, "no realm's core")
                    txt("Striped provinces belong to the cores of two realms.", { color = INK_DIM })
                ]
            })
        else
            rows.append(txt("Provinces are coloured by the faction holding them now.", { color = INK_DIM }))
        return rows
}

let modeLegend = @() {
    watch = [mapMode, mapKeys, schoolPct, schoolBoons]
    flow = FLOW_VERTICAL
    gap = px(4)
    children = legendRows()
}

let mapTitle = @() {
    watch = mapMode
    size = [flex(), SIZE_TO_CONTENT]
    children = txt(MODE_TITLES?[mapMode.get()] ?? "Map", { fontSize = px(16), color = 0xFFF8EDD0 })
}

let mapPanel = @() {
    watch = [mapOn, mapNotice]
    pos = [(sw(100) - panelW) / 2, max(px(8), (sh(100) - (mapH + px(110))) / 2)]
    size = [panelW, SIZE_TO_CONTENT]
    rendObj = ROBJ_BOX
    fillColor = 0xE81C140E
    borderColor = GOLD
    borderWidth = px(1)
    borderRadius = px(4)
    padding = px(MAP_PAD)
    flow = FLOW_VERTICAL
    gap = px(6)
    stopMouse = true
    children = !mapOn.get() ? null : [
        {
            size = [flex(), SIZE_TO_CONTENT]
            flow = FLOW_HORIZONTAL
            valign = ALIGN_CENTER
            children = [
                mapTitle
                closeBtn
            ]
        }
        mapNotice.get() == "" ? null : txt(mapNotice.get(), { color = WARN })
        mapArea
        modeLegend
    ]
}

function rootChildren() {
    let out = [{ behavior = Behaviors.RtPropUpdate, update = sync }]
    if (visible.get()) {
        foreach (b in mapBtns)
            out.append(b)
        if (mapOn.get())
            out.append(mapPanel)
    }
    return out
}

let root = @() {
    watch = [visible, mapOn]
    size = [sw(100), sh(100)]
    children = rootChildren()
}

// Open the Map panel in a mode as if its button was pressed (dev scripts, school_choice). focus = a realm region id
// drawn in gold on the Schools map.
function openMap(mode = "schools", focus = null) {
    focusRegion = focus
    mapMode.set(mode)
    mapOn.set(true)
    buildMap(true)
}

return { root, mapOn, openMap, btnPos, visible, SIDE_MODE, tintWith, mapBg, mapLines, factionColour, SEA_FILL, MAP_TILES_W, MAP_TILES_H,
    tintOn, tintMode, colourFnFor, NO_TINT }
