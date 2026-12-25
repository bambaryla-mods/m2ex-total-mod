// On-map tint (2026-12-03): paints a map mode directly over the 3D campaign map - every visible province filled in
// the mode's colour, with its name, and a gold outline round the province under the cursor.
//
// How: the province outlines (script/ss63/region_outlines.nut, tiles, made by _session_tools/gen_region_outlines.py)
// are projected to the screen EVERY frame and drawn as filled polygons on one vector canvas. Nothing is cached
// between frames, so the tint cannot lag behind the camera. The borders are drawn once each from the same file's
// arcs: thin inside a realm, heavy where the colour changes, and along the coast. A strip at the top names the
// province under the cursor and who holds it. Settlements get no label of their own.
//
// Projection: the campaign camera, measured against game.camera.worldToScreen on 2026-12-03. Vertical field of
// view 45 degrees, always. stratMap.cameraX/Y is the ground point under the eye, always. The rest moves:
//   wheel / setZoom   the distance to the point looked at
//   R / F             the pitch, 48 to 85 degrees down (53.13 until the player touches it), orbiting that point
//   Q / E             the yaw, about 64 degrees either way
// stratMap.viewCorners gives the ground under the top screen row (far left, far right) and under the row at the top
// of the HUD panel (near left, near right). The direction of a row is the yaw; its width against its distance from
// the eye's ground point is the pitch; its width is the eye's height (readCamera). A corner west or south of the
// map comes back clamped to 0, so the far row, the near row and the two sides are tried in turn.
// A point (dx, dy from the eye's ground point, h tiles high) then lands at
//     depth = (dx sinYaw + dy cosYaw) cosPitch + (eye - h) sinPitch
//     sx = centreX + focal * (dx cosYaw - dy sinYaw) / depth
//     sy = centreY - focal * ((dx sinYaw + dy cosYaw) sinPitch - (eye - h) cosPitch) / depth
// The engine's own worldToScreen is not used per vertex: it answers null for anything off screen, and a polygon
// needs its off-screen corners too.
//
// Layer: M2EX's ::uiTools "under" layer (script/ui/tools.nut, via map_tint_under.nut), UNDER the HUD and the native
// scrolls. Without it (an older M2EX build) it falls back to this module's overlay layer, which draws over the HUD.
//
// What is shown and whether: map_overlays.nut's tintOn / tintMode (the "On map" button and the mode buttons).
//   stats()   numbers of the last frame, for dev probes

let { sw, sh, Fonts } = require("daRg")
let Behaviors = require("daRg.behaviors")
let { Watched } = require("frp")
let { hud } = require("game.ui")
let { sqrt, sin, cos } = require("math")
let { px } = require("ss63.ui_kit")
let MO = require("ss63.map_overlays")
let DATA = require("ss63.region_outlines")

// the camera (see the header)
const TAN_HALF_FOV = 0.41421356
const M_PER_TILE = 1702.3  // Tile.terrainHeight units per tile
const NEAR_ROW = 0.80587   // the screen row of viewCorners' near corners (the top of the HUD panel), as a share of the height

const ALPHA = 165          // fill opacity, 0-255
const LINE_W = 2.0         // the canvas default; every group below sets its own
const INNER_LINE = 0x8C000000 // a border inside one colour (premultiplied)
const INNER_W = 1.5
const REALM_LINE = 0xF0000000 // a border where the colour changes
const REALM_W = 4.0
const COAST_LINE = 0xC8000000
const COAST_W = 2.5
const W_EPS = 0.3          // depth below this share of the eye's height = behind the eye: the polygon is clipped there
const MARGIN = 3.0         // tiles around the view box still drawn
const STRIPE = 2.5         // tiles per stripe, where a mode gives a province several colours
const RECOLOUR_EVERY = 300 // frames between colour refreshes (ownership can change mid-turn)
const MAX_LABELS = 70
const MIN_FONT = 11.0
const MAX_FONT = 54.0

let SW = sw(100).tofloat()
let SH = sh(100).tofloat()
let PX = 100.0 / SW        // pixels -> canvas percent
let PY = 100.0 / SH
let FOCAL = SH * 0.5 / TAN_HALF_FOV
let HALF_W = SW * 0.5
let HALF_H = SH * 0.5
let B_FAR = HALF_H                   // the top screen row, in pixels above the screen's centre
let B_NEAR = HALF_H - NEAR_ROW * SH  // the near corners' row (below the centre, so negative)

local geo = null           // per province: outline, label line, Region; built once per campaign (buildGeo)
local arcs = null          // every border once: { t = x, y, q triples, bb, pa, pb = the provinces, kind }
local byRegionId = {}
local active = false       // the layer is installed
local mode = ""            // the mode the colours were gathered for
local colourGen = 0        // bumped when a recolour changed something: the labels are rebuilt (their ink follows the fill)
local colourSum = -1
local colourTurn = -1
local hoverId = -1
let hoverText = Watched("")  // "Province - holder" for the province under the cursor
local last = { frames = 0, polys = 0, points = 0, provinces = 0, clipped = 0, labels = 0, lines = 0,
    eye = 0.0, cosPitch = 0.0, sinYaw = 0.0, errMean = -1.0, errMax = -1.0, errN = 0 }

// the camera of this frame (readCamera)
local camX = 0.0           // the ground point under the eye
local camY = 0.0
local eyeH = 0.0           // the eye's height, tiles
local cT = 0.6             // pitch: cos, sin (the engine's default until the first frame)
local sT = 0.8
local cP = 1.0             // yaw: cos, sin; 0 looks north, positive is turned towards the east
local sP = 0.0
// the projection's coefficients, in canvas percent (see project)
local kw1 = 0.0, kw2 = 0.0, kw3 = 0.0, kw4 = 0.0
local kx1 = 0.0, kx2 = 0.0
local ky1 = 0.0, ky2 = 0.0, ky3 = 0.0, ky4 = 0.0
local wMin = 0.0

let abs = @(v) v < 0 ? -v : v

// daRg colours are premultiplied
function premul(argb, a) {
    let r = (argb >> 16) & 0xFF, g = (argb >> 8) & 0xFF, b = argb & 0xFF
    return (a << 24) | ((r * a / 255) << 16) | ((g * a / 255) << 8) | (b * a / 255)
}
let isLight = @(argb) (((argb >> 16) & 0xFF) * 299 + ((argb >> 8) & 0xFF) * 587 + (argb & 0xFF) * 114) > 150000

// degrees, screen sense (y down, so clockwise is positive); good to a third of a degree
function angleOf(dx, dy) {
    let ax = abs(dx), ay = abs(dy)
    if (ax + ay < 1e-6)
        return 0.0
    let t = ax > ay ? ay / ax : ax / ay
    local a = t * (45.0 + 15.5 * (1.0 - t))   // atan in degrees, for 0..1
    if (ay > ax)
        a = 90.0 - a
    if (dx < 0)
        a = 180.0 - a
    return dy < 0 ? -a : a
}

// --- geometry, once per campaign ------------------------------------------------------------------------------
function heightAt(x, y, w, h) {
    local tx = (x + 0.5).tointeger(), ty = (y + 0.5).tointeger()
    if (tx < 0) tx = 0
    if (ty < 0) ty = 0
    if (tx >= w) tx = w - 1
    if (ty >= h) ty = h - 1
    return ::stratMap.tile(tx, ty)?.terrainHeight ?? 0.0
}

// A flat [x, y, ...] outline as { t = [x, y, h, ...], bb = [x0, y0, x1, y1] }. h = the ground's height there, in
// tiles. Sea floor is below zero, but the water surface is what shows.
function lifted(flat, w, h) {
    let n = flat.len() / 2
    let t = array(n * 3)
    local x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9
    for (local i = 0; i < n; i++) {
        let x = flat[i * 2].tofloat(), y = flat[i * 2 + 1].tofloat()
        let th = heightAt(x, y, w, h)
        t[i * 3] = x
        t[i * 3 + 1] = y
        t[i * 3 + 2] = th > 0.0 ? th / M_PER_TILE : 0.0
        if (x < x0) x0 = x
        if (x > x1) x1 = x
        if (y < y0) y0 = y
        if (y > y1) y1 = y
    }
    return { t = t, bb = [x0, y0, x1, y1] }
}

function buildGeo() {
    let w = ::stratMap.width(), h = ::stratMap.height()
    let out = []
    let ids = {}
    let byName = {}
    local idx = 0
    foreach (name, p in DATA.provinces) {
        // no fill, name or hover; its borders with real provinces fall through to the coast line below
        if (name in MO.NO_TINT)
            continue
        let reg = ::stratMap.findRegion(name)
        if (reg == null)
            continue
        let polys = p.polys.map(@(flat) lifted(flat, w, h))
        local text = name
        try {
            let dn = reg.displayName
            if (dn != null && dn != "")
                text = dn
        }
        catch (_e) {
        }
        let lth = heightAt(p.lx, p.ly, w, h)
        let e = {
            idx = idx++, name = name, reg = reg, polys = polys, bands = null
            bb = [p.bb[0].tofloat(), p.bb[1].tofloat(), p.bb[2].tofloat(), p.bb[3].tofloat()]
            fill = 0, stripes = null, light = false, ckey = 0, line = 0
            text = text, chars = text.len()
            // the label line (region_outlines.nut); lh = the height it is drawn at, lg = the real ground under its
            // middle (tiles; sea floor is below zero)
            lx = p.lx.tofloat(), ly = p.ly.tofloat(), lh = lth > 0.0 ? lth / M_PER_TILE : 0.0, lg = lth / M_PER_TILE
            ldx = p.ldx.tofloat(), ldy = p.ldy.tofloat(), lpx = p.lpx.tofloat(), lpy = p.lpy.tofloat()
            pos = { x = -9999.0, y = 0.0, rot = 0.0, sc = 1.0, seen = -1 }
        }
        out.append(e)
        ids[reg.id] <- e
        byName[name] <- e
    }
    let lines = []
    foreach (ar in DATA.arcs) {
        // a side not in geo (sea, map edge, NO_TINT) is null: the arc is drawn as coast
        local pa = byName?[ar.a], pb = ar.b == "" ? null : byName?[ar.b]
        if (pa == null) {
            pa = pb
            pb = null
        }
        if (pa == null)
            continue
        let l = lifted(ar.pts, w, h)
        lines.append({ t = l.t, bb = l.bb, pa = pa, pb = pb, kind = 2 })
    }
    geo = out
    arcs = lines
    byRegionId = ids
}

// --- stripes --------------------------------------------------------------------------------------------------
// the part of a polygon (x, y, h triples) with y >= lim (keep = 1) or y <= lim (keep = -1)
function clipY(pts, lim, keep) {
    let n = pts.len() / 3
    let out = []
    for (local j = 0; j < n; j++) {
        let k = (j + 1) % n
        let ya = pts[j * 3 + 1], yb = pts[k * 3 + 1]
        let ina = (ya - lim) * keep >= 0, inb = (yb - lim) * keep >= 0
        if (ina) {
            out.append(pts[j * 3])
            out.append(ya)
            out.append(pts[j * 3 + 2])
        }
        if (ina != inb) {
            let t = (lim - ya) / (yb - ya)
            out.append(pts[j * 3] + (pts[k * 3] - pts[j * 3]) * t)
            out.append(lim)
            out.append(pts[j * 3 + 2] + (pts[k * 3 + 2] - pts[j * 3 + 2]) * t)
        }
    }
    return out
}

// a province cut into level bands of STRIPE tiles: [{ k = band number, pts }]
function bandsOf(p) {
    if (p.bands != null)
        return p.bands
    let out = []
    let k0 = (p.bb[1] / STRIPE).tointeger() - 1, k1 = (p.bb[3] / STRIPE).tointeger() + 1
    foreach (poly in p.polys) {
        for (local k = k0; k <= k1; k++) {
            local pts = clipY(poly.t, k * STRIPE, 1)
            if (pts.len() < 9)
                continue
            pts = clipY(pts, (k + 1) * STRIPE, -1)
            if (pts.len() >= 9)
                out.append({ k = k, pts = pts })
        }
    }
    p.bands = out
    return out
}

// --- colours --------------------------------------------------------------------------------------------------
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

function recolour() {
    let colourOf = MO.colourFnFor(mode)
    local sum = 0
    foreach (p in geo) {
        local col = null
        try {
            col = colourOf(p.name, p.reg)
        }
        catch (_e) {
        }
        if (typeof col == "array" && col.len() == 1)
            col = col[0]
        if (typeof col == "array") {
            p.fill = 0
            p.stripes = col.map(@(c) premul(c, ALPHA))
            bandsOf(p)
            p.light = isLight(col[0]) && isLight(col[1])
            p.ckey = col[0] * 3 + col[1]
            p.line = col[0]
        }
        else {
            p.fill = col == null ? 0 : premul(col, ALPHA)
            p.stripes = null
            p.light = col != null && isLight(col)
            p.ckey = col == null ? 0 : col
            p.line = col == null ? 0xFF9A9A9A : col
        }
        sum = (sum * 31 + p.ckey) & 0x3FFFFFFF
    }
    // a border: 0 inside one colour, 1 where the colour changes, 2 coast or map edge
    foreach (ar in arcs)
        ar.kind = ar.pb == null ? 2 : ar.pa.ckey == ar.pb.ckey ? 0 : 1
    if (sum != colourSum) {
        colourSum = sum
        colourGen++
    }
    colourTurn = currentTurn()
}

// --- per frame ------------------------------------------------------------------------------------------------
let EMPTY = []

// A polygon (x, y, h triples) as a VECTOR_POLY command in canvas percent, or null when none of it is on screen.
function project(poly) {
    let n = poly.len()
    let cmd = array(1 + (n / 3) * 2)
    cmd[0] = VECTOR_POLY
    local lx = 1e9, hx = -1e9, ly = 1e9, hy = -1e9
    local k = 1
    local behind = false
    for (local i = 0; i < n; i += 3) {
        let dx = poly[i] - camX, dy = poly[i + 1] - camY, h = poly[i + 2]
        let w = kw1 * dx + kw2 * dy + kw3 - kw4 * h
        if (w < wMin) {
            behind = true
            break
        }
        let sx = 50.0 + (kx1 * dx + kx2 * dy) / w
        let sy = 50.0 - (ky1 * dx + ky2 * dy + ky3 + ky4 * h) / w
        if (sx < lx) lx = sx
        if (sx > hx) hx = sx
        if (sy < ly) ly = sy
        if (sy > hy) hy = sy
        cmd[k++] = sx
        cmd[k++] = sy
    }
    if (!behind)
        return (hx < 0.0 || lx > 100.0 || hy < 0.0 || ly > 100.0) ? null : cmd
    // part of it is behind the eye: clip against depth >= wMin (Sutherland-Hodgman, homogeneous coordinates)
    last.clipped++
    let out = [VECTOR_POLY]
    let cnt = n / 3
    for (local j = 0; j < cnt; j++) {
        let a = j * 3, b = ((j + 1) % cnt) * 3
        let ax = poly[a] - camX, ay = poly[a + 1] - camY, ah = poly[a + 2]
        let bx = poly[b] - camX, by = poly[b + 1] - camY, bh = poly[b + 2]
        let wa = kw1 * ax + kw2 * ay + kw3 - kw4 * ah, wb = kw1 * bx + kw2 * by + kw3 - kw4 * bh
        let xa = kx1 * ax + kx2 * ay, ya = ky1 * ax + ky2 * ay + ky3 + ky4 * ah
        let ina = wa >= wMin, inb = wb >= wMin
        if (ina) {
            out.append(50.0 + xa / wa)
            out.append(50.0 - ya / wa)
        }
        if (ina != inb) {
            let t = (wMin - wa) / (wb - wa)
            let xb = kx1 * bx + kx2 * by, yb = ky1 * bx + ky2 * by + ky3 + ky4 * bh
            out.append(50.0 + (xa + (xb - xa) * t) / wMin)
            out.append(50.0 - (ya + (yb - ya) * t) / wMin)
        }
    }
    return out.len() < 7 ? null : out
}

// An open line (x, y, h triples) as VECTOR_LINE commands appended to out: none when it is off screen, several when
// it dips behind the eye.
function projectLine(t, out) {
    let n = t.len()
    let first = out.len()
    local cmd = null
    local lx = 1e9, hx = -1e9, ly = 1e9, hy = -1e9
    local pw = 0.0, pxh = 0.0, pyh = 0.0
    for (local i = 0; i < n; i += 3) {
        let dx = t[i] - camX, dy = t[i + 1] - camY, h = t[i + 2]
        let w = kw1 * dx + kw2 * dy + kw3 - kw4 * h
        let xh = kx1 * dx + kx2 * dy, yh = ky1 * dx + ky2 * dy + ky3 + ky4 * h
        let inside = w >= wMin
        if (i > 0 && inside != (pw >= wMin)) {
            let k = (wMin - pw) / (w - pw)
            let ix = 50.0 + (pxh + (xh - pxh) * k) / wMin, iy = 50.0 - (pyh + (yh - pyh) * k) / wMin
            if (inside)
                cmd = [VECTOR_LINE, ix, iy]
            else {
                cmd.append(ix)
                cmd.append(iy)
                out.append(cmd)
                cmd = null
            }
        }
        if (inside) {
            if (cmd == null)
                cmd = [VECTOR_LINE]
            let sx = 50.0 + xh / w, sy = 50.0 - yh / w
            if (sx < lx) lx = sx
            if (sx > hx) hx = sx
            if (sy < ly) ly = sy
            if (sy > hy) hy = sy
            cmd.append(sx)
            cmd.append(sy)
        }
        pw = w
        pxh = xh
        pyh = yh
    }
    if (cmd != null && cmd.len() >= 5)
        out.append(cmd)
    if (hx < 0.0 || lx > 100.0 || hy < 0.0 || ly > 100.0)
        out.resize(first)
}

// One point (dx, dy from the eye's ground point, h tiles high) in screen pixels, into qx / qy. False when it is
// behind the eye.
local qx = 0.0
local qy = 0.0
function toScreen(dx, dy, h) {
    let w = kw1 * dx + kw2 * dy + kw3 - kw4 * h
    if (w < wMin)
        return false
    qx = (50.0 + (kx1 * dx + kx2 * dy) / w) / PX
    qy = (50.0 - (ky1 * dx + ky2 * dy + ky3 + ky4 * h) / w) / PY
    return true
}

// --- the camera -----------------------------------------------------------------------------------------------
// viewCorners clamps a corner west or south of the map to 0 (north and east of it they run on, unclamped): a
// clamped corner says nothing about the camera
let offMap = @(c) c.x < 0.01 || c.y < 0.01

// Yaw, pitch and eye height from the two corners of one screen row (b = its pixels above the screen's centre).
// The row runs along the camera's right; its middle is v tiles ahead of the eye's ground point and it is `width`
// tiles wide, and  halfScreenWidth * v / (width / 2) = focal cos(pitch) + b sin(pitch).
function solveRow(l, r, b) {
    let rx = r.x - l.x, ry = r.y - l.y
    let width = sqrt(rx * rx + ry * ry)
    if (width < 0.5)
        return false
    let cp = rx / width, sp = -ry / width
    let v = ((l.x + r.x) * 0.5 - camX) * sp + ((l.y + r.y) * 0.5 - camY) * cp
    let q = HALF_W * v / (width * 0.5)
    let r2 = FOCAL * FOCAL + b * b
    let disc = r2 - q * q
    if (disc < 0.0)
        return false
    let root = sqrt(disc)
    let c = (FOCAL * q - b * root) / r2, s = (b * q + FOCAL * root) / r2
    if (s < 0.6 || c < 0.0)   // flatter than 37 degrees or past straight down: not this camera
        return false
    cT = c
    sT = s
    cP = cp
    sP = sp
    eyeH = width * 0.5 * (FOCAL * s - b * c) / HALF_W
    return true
}

// The same from the far and near corner of one screen side (a = -HALF_W left, HALF_W right). How much further
// from the eye's ground point the far corner is than the near one falls steadily as the pitch steepens: bisection.
function solveSide(far, near, a) {
    let fx = far.x - camX, fy = far.y - camY, nx = near.x - camX, ny = near.y - camY
    let df = fx * fx + fy * fy, dn = nx * nx + ny * ny
    if (dn < 1e-6 || df < 1e-6)
        return false
    let want = df / dn
    local lo = 0.70, hi = 1.50   // radians: 40 to 86 degrees
    local th = 0.0, c = 0.0, s = 0.0
    for (local i = 0; i < 22; i++) {
        th = (lo + hi) * 0.5
        c = cos(th)
        s = sin(th)
        let mf = FOCAL * c + B_FAR * s, mn = FOCAL * c + B_NEAR * s
        let tf = 1.0 / (FOCAL * s - B_FAR * c), tn = 1.0 / (FOCAL * s - B_NEAR * c)
        if ((a * a + mf * mf) * tf * tf > want * (a * a + mn * mn) * tn * tn)
            lo = th
        else
            hi = th
    }
    if (th < 0.72 || th > 1.49)   // ran into an end: these two corners do not fit this camera
        return false
    let mf = FOCAL * c + B_FAR * s, tf = 1.0 / (FOCAL * s - B_FAR * c)
    let e = sqrt(df / ((a * a + mf * mf) * tf * tf))
    let u = e * tf * a, v = e * tf * mf   // the far corner, right of and ahead of the eye's ground point
    let d = u * u + v * v
    cT = c
    sT = s
    cP = (u * fx + v * fy) / d
    sP = (v * fx - u * fy) / d
    eyeH = e
    return true
}

// Only the eye height, from one corner (a, b = its screen pixels right of and above the centre), with the yaw and
// pitch of the last frame that had more to go on.
function solveHeight(corner, a, b) {
    let gx = corner.x - camX, gy = corner.y - camY
    let m = FOCAL * cT + b * sT, den = FOCAL * sT - b * cT
    if (den < 1.0)
        return false
    let e = sqrt((gx * gx + gy * gy) / (a * a + m * m)) * den
    if (e < 0.5)
        return false
    eyeH = e
    return true
}

function readCamera() {
    let vc = ::stratMap.viewCorners()
    if (vc == null || vc.len() < 4)
        return false
    camX = ::stratMap.cameraX()
    camY = ::stratMap.cameraY()
    let fl = vc[0], fr = vc[1], nl = vc[2], nr = vc[3]
    let hasFl = !offMap(fl), hasFr = !offMap(fr), hasNl = !offMap(nl), hasNr = !offMap(nr)
    let ok = (hasFl && hasFr && solveRow(fl, fr, B_FAR))
        || (hasNl && hasNr && solveRow(nl, nr, B_NEAR))
        || (hasFr && hasNr && solveSide(fr, nr, HALF_W))
        || (hasFl && hasNl && solveSide(fl, nl, -HALF_W))
        || (hasFr && solveHeight(fr, HALF_W, B_FAR))
        || (hasFl && solveHeight(fl, -HALF_W, B_FAR))
        || (hasNr && solveHeight(nr, HALF_W, B_NEAR))
        || (hasNl && solveHeight(nl, -HALF_W, B_NEAR))
    if (!ok && eyeH < 0.5)
        return false   // nothing to go on yet; otherwise the last frame's yaw, pitch and height stand
    let fx = FOCAL * PX, fy = FOCAL * PY
    kw1 = sP * cT
    kw2 = cP * cT
    kw3 = eyeH * sT
    kw4 = sT
    kx1 = fx * cP
    kx2 = -fx * sP
    ky1 = fy * sP * sT
    ky2 = fy * cP * sT
    ky3 = -fy * eyeH * cT
    ky4 = fy * cT
    wMin = W_EPS * eyeH
    return true
}

let FONT_STEPS = [11, 13, 15, 18, 21, 25, 30, 36, 43, 52]
let labelSet = Watched([])   // [{ p, fs, size }] the labels on screen; each element reads p.pos every frame
local labelHash = 0

function frame() {
    last.frames++
    if (geo == null || !readCamera())
        return EMPTY
    // the ground the screen shows, as a box of tiles: the four screen corners on flat ground, and some room
    local bx0 = 1e9, by0 = 1e9, bx1 = -1e9, by1 = -1e9
    for (local i = 0; i < 4; i++) {
        let a = (i & 1) != 0 ? HALF_W : -HALF_W, b = (i & 2) != 0 ? HALF_H : -HALF_H
        local den = FOCAL * sT - b * cT
        if (den < FOCAL * 0.05)
            den = FOCAL * 0.05
        let u = eyeH * a / den, v = eyeH * (FOCAL * cT + b * sT) / den
        let x = camX + u * cP + v * sP, y = camY - u * sP + v * cP
        if (x < bx0) bx0 = x
        if (x > bx1) bx1 = x
        if (y < by0) by0 = y
        if (y > by1) by1 = y
    }
    let m = MARGIN + eyeH * 0.05
    bx0 -= m
    by0 -= m
    bx1 += m
    by1 += m

    let f = last.frames
    let diag = f % 60 == 0
    local eSum = 0.0, eMax = 0.0, eN = 0
    if (f % 3 == 0) {
        local hid = -1
        try {
            hid = ::stratMap.hoveredTile()?.regionId ?? -1
        }
        catch (_e) {
        }
        if (hid != hoverId) {
            hoverId = hid
            local line = ""
            let hv = byRegionId?[hid]
            if (hv != null) {
                try {
                    let hf = hv.reg.faction
                    let holder = hf == null || hf.name == "slave" ? "Rebels" : (hf.displayName ?? "") != "" ? hf.displayName : hf.name
                    line = $"{hv.text}  -  {holder}"
                }
                catch (_e) {
                    line = hv.text
                }
            }
            hoverText.set(line)
        }
    }

    // the fills carry no outline of their own: the borders are drawn after them, from the arcs
    let cmds = [[VECTOR_WIDTH, 0.0], [VECTOR_COLOR, 0]]
    local labels = []
    local polys = 0, points = 0, provinces = 0
    last.clipped = 0
    foreach (p in geo) {
        let bb = p.bb
        if (bb[2] < bx0 || bb[0] > bx1 || bb[3] < by0 || bb[1] > by1)
            continue
        provinces++
        if (p.stripes != null) {
            let ns = p.stripes.len()
            local cur = -1
            foreach (b in p.bands) {
                let cmd = project(b.pts)
                if (cmd == null)
                    continue
                let ci = ((b.k % ns) + ns) % ns
                if (ci != cur) {
                    cmds.append([VECTOR_FILL_COLOR, p.stripes[ci]])
                    cur = ci
                }
                cmds.append(cmd)
            }
        }
        else if (p.fill != 0) {
            local drawn = false
            foreach (poly in p.polys) {
                let pb = poly.bb
                if (pb[2] < bx0 || pb[0] > bx1 || pb[3] < by0 || pb[1] > by1)
                    continue
                let cmd = project(poly.t)
                if (cmd == null)
                    continue
                if (!drawn) {
                    cmds.append([VECTOR_FILL_COLOR, p.fill])
                    drawn = true
                }
                cmds.append(cmd)
                polys++
                points += poly.t.len() / 3
            }
        }
        // the label: its middle, the end of its line and the edge of the room across it, on screen (pixels)
        let u0 = p.lx - camX, v0 = p.ly - camY
        if (!toScreen(u0, v0, p.lh))
            continue
        let sx = qx, sy = qy
        if (sx < -SW * 0.03 || sx > SW * 1.03 || sy < -SH * 0.03 || sy > SH * 1.03)
            continue
        if (!toScreen(u0 + p.ldx, v0 + p.ldy, p.lh))
            continue
        local ex = qx - sx, ey = qy - sy
        if (!toScreen(u0 + p.lpx, v0 + p.lpy, p.lh))
            continue
        let ax = qx - sx, ay = qy - sy
        let along = 2.0 * sqrt(ex * ex + ey * ey), across = 2.0 * sqrt(ax * ax + ay * ay)
        local fs = across * 0.5
        let fit = along * 0.85 / (p.chars * 0.46)
        if (fit < fs)
            fs = fit
        if (fs < MIN_FONT)
            continue
        if (fs > MAX_FONT)
            fs = MAX_FONT
        local step = FONT_STEPS[0]
        foreach (s in FONT_STEPS)
            if (s <= fs)
                step = s
        if (fs > step * 1.25)
            fs = step * 1.25
        // a turned camera can leave the line pointing left: the name still reads left to right
        if (ex < 0.0) {
            ex = -ex
            ey = -ey
        }
        let st = p.pos
        st.x = sx
        st.y = sy
        st.rot = angleOf(ex, ey)
        st.sc = fs / step
        st.seen = f
        labels.append({ p = p, fs = step, size = fs })
        if (diag) {
            // check the model against the engine, which stands the point on the real ground (sea floor included)
            let es = ::game.camera.worldToScreen(p.lx, p.ly, 0)
            if (es != null && toScreen(u0, v0, p.lg)) {
                let dx = qx - es.x, dy = qy - es.y
                let e = sqrt(dx * dx + dy * dy)
                eSum += e
                eN++
                if (e > eMax) eMax = e
            }
        }
    }
    // the borders, each once: inside a colour, then the coast, then where the colour changes
    let inner = [[VECTOR_WIDTH, INNER_W], [VECTOR_COLOR, INNER_LINE]]
    let coast = [[VECTOR_WIDTH, COAST_W], [VECTOR_COLOR, COAST_LINE]]
    let realm = [[VECTOR_WIDTH, REALM_W], [VECTOR_COLOR, REALM_LINE]]
    foreach (ar in arcs) {
        let bb = ar.bb
        if (bb[2] < bx0 || bb[0] > bx1 || bb[3] < by0 || bb[1] > by1)
            continue
        projectLine(ar.t, ar.kind == 0 ? inner : ar.kind == 1 ? realm : coast)
    }
    last.lines = inner.len() + coast.len() + realm.len() - 6
    cmds.extend(inner)
    cmds.extend(coast)
    cmds.extend(realm)

    // the province under the cursor: a soft gold band with a bright line in it
    let hp = byRegionId?[hoverId]
    if (hp != null) {
        let outline = []
        foreach (poly in hp.polys) {
            let cmd = project(poly.t)
            if (cmd != null)
                outline.append(cmd)
        }
        if (outline.len() > 0) {
            cmds.append([VECTOR_FILL_COLOR, 0])
            cmds.append([VECTOR_WIDTH, LINE_W * 4.0])
            cmds.append([VECTOR_COLOR, 0x70705C14])
            cmds.extend(outline)
            cmds.append([VECTOR_WIDTH, LINE_W * 1.5])
            cmds.append([VECTOR_COLOR, 0xFFFFD84A])
            cmds.extend(outline)
        }
    }

    // labels: the biggest MAX_LABELS; the elements are rebuilt only when the set or a font step changes
    if (labels.len() > MAX_LABELS) {
        labels.sort(@(x, y) y.size <=> x.size)
        for (local i = MAX_LABELS; i < labels.len(); i++)
            labels[i].p.pos.seen = -1
        labels.resize(MAX_LABELS)
    }
    local hash = colourGen
    foreach (l in labels)
        hash = (hash * 31 + l.p.idx * 64 + l.fs) & 0x3FFFFFFF
    if (hash != labelHash) {
        labelHash = hash
        labelSet.set(labels)
    }

    last.polys = polys
    last.points = points
    last.provinces = provinces
    last.labels = labels.len()
    last.eye = eyeH
    last.cosPitch = cT
    last.sinYaw = sP
    if (diag) {
        last.errMean = eN > 0 ? eSum / eN : -1.0
        last.errMax = eMax
        last.errN = eN
    }
    return cmds
}

// --- drawing --------------------------------------------------------------------------------------------------
let canvas = {
    rendObj = ROBJ_VECTOR_CANVAS
    size = [sw(100), sh(100)]
    lineWidth = LINE_W
    commands = EMPTY
    behavior = Behaviors.RtPropUpdate
    update = function() {
        if (hud.screen() != "campaign")
            return { commands = EMPTY }
        try {
            return { commands = frame() }
        }
        catch (e) {
            if (last.frames % 300 == 1)
                error($"ss63.map_tint: frame failed: {e}\n")
            return { commands = EMPTY }
        }
    }
}

const LABEL_W = 900          // the box a name is centred in, pixels: wider than any name
function labelElem(l) {
    let st = l.p.pos
    let light = l.p.light
    // a label that left the screen waits off it until the set is rebuilt
    let place = @() {
        transform = st.seen < last.frames - 1 ? { translate = [-9999.0, 0.0] }
            : { translate = [st.x, st.y], rotate = st.rot, scale = [st.sc, st.sc] }
    }
    return {
        key = $"{l.p.name}:{l.fs}:{light}"
        size = [0, 0]
        behavior = Behaviors.RtPropUpdate
        update = place
        children = {
            pos = [-LABEL_W / 2, -l.fs * 0.62]
            size = [LABEL_W, SIZE_TO_CONTENT]
            halign = ALIGN_CENTER
            children = {
                rendObj = ROBJ_TEXT
                text = l.p.text
                font = Fonts?.tnr ?? Fonts?.verdana_sml ?? 0
                fontSize = l.fs
                color = light ? 0xFF20160A : 0xFFFFF6DC
                fontFx = FFT_SHADOW
                fontFxColor = light ? 0xB0FFFFFF : 0xFF000000
            }
        }
    }.__update(place())
}

let labelLayer = @() {
    watch = labelSet
    size = [sw(100), sh(100)]
    children = labelSet.get().map(labelElem)
}

let hoverStrip = @() {
    watch = hoverText
    size = [sw(100), SIZE_TO_CONTENT]
    pos = [0, px(10)]
    halign = ALIGN_CENTER
    children = hoverText.get() == "" ? null : {
        rendObj = ROBJ_BOX
        fillColor = 0xE61C140E
        borderColor = 0xFFB89A5A
        borderWidth = px(1)
        borderRadius = px(4)
        padding = [px(5), px(14)]
        children = {
            rendObj = ROBJ_TEXT
            text = hoverText.get()
            font = Fonts?.verdana_sml ?? 0
            fontSize = px(15)
            color = 0xFFF2E6C4
        }
    }
}

let layer = {
    size = [sw(100), sh(100)]
    children = [canvas, labelLayer, hoverStrip]
}

// M2EX's under-the-HUD layer for script tools (script/ui/tools.nut, `layer = "under"`, since the 2026-12-11 build):
// ui/tools.nut draws ss63.map_tint_under, which shows whatever underSlot holds. main.nut keeps tools.overlay in its
// overlay root, so the registration is noticed.
let underSlot = Watched(null)
local underReady = false
try {
    if (require("ui.tools")?.under != null) {
        if (::getroottable()?.uiTools == null)
            ::uiTools <- {}
        ::uiTools.ss63_map_tint <- { module = "ss63.map_tint_under", ctl = underSlot, layer = "under" }
        underReady = true
    }
}
catch (e) {
    error($"ss63.map_tint: no under layer, drawing over the HUD: {e}\n")
}

let fallbackOn = Watched(false)   // no under layer: the layer goes into this module's own (over-the-HUD) root

function setActive(v) {
    if (v == active)
        return
    if (v) {
        try {
            if (geo == null)
                buildGeo()
            mode = MO.tintMode.get()
            recolour()
        }
        catch (e) {
            error($"ss63.map_tint: could not start: {e}\n")
            geo = null
            MO.tintOn.set(false)
            return
        }
    }
    active = v
    if (underReady)
        underSlot.set(v ? layer : null)
    else
        fallbackOn.set(v)
}

::events.on("unloadCampaign", function(...) {
    MO.tintOn.set(false)
    setActive(false)
    geo = null
    arcs = null
    byRegionId = {}
    labelSet.set([])
    labelHash = 0
    hoverId = -1
    hoverText.set("")
    eyeH = 0.0
    cT = 0.6
    sT = 0.8
    cP = 1.0
    sP = 0.0
})

// follows map_overlays' switch and mode, and keeps the colours fresh
function sync() {
    try {
        let want = MO.tintOn.get() && hud.screen() == "campaign"
        if (want != active)
            setActive(want)
        if (active) {
            let m = MO.tintMode.get()
            if (m != mode) {
                mode = m
                recolour()
            }
            else if (last.frames % RECOLOUR_EVERY == RECOLOUR_EVERY - 1 || (last.frames % 30 == 0 && currentTurn() != colourTurn))
                recolour()
        }
    }
    catch (e) {
        if (last.frames % 300 == 1)
            error($"ss63.map_tint: sync failed: {e}\n")
    }
    return {}
}

let root = @() {
    watch = fallbackOn
    size = [sw(100), sh(100)]
    children = [
        { behavior = Behaviors.RtPropUpdate, update = sync }
        fallbackOn.get() ? layer : null
    ]
}

return { root, stats = @() last, isOn = @() active }
