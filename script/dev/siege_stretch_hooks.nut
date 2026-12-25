// Measures a siege battle (made for _session_tools/settlement_stretch). Copy to script/ss63/dev_hooks.nut; DELETE
// the copy after. Markers "SIEGET" in system.log.txt: playable size, extent of the walls, units in deployment, then
// frame rate every 5 s and fighting strength about once a minute. MODE says what the attackers do:
//   storm  all of them run through the nearest gate, held open for them
//   jam    the same, but spearmen stand in spear wall right behind the gate and every attacker charges them
//   ai     the spear wall again, but the attackers are the CPU with its own rams; nobody gives them orders
//   rush   the spear wall, CPU attackers of any number of armies put before the gate, which is held open; always 1x
//   walls  the units with ladders and towers dock them, then everyone climbs
let MODE = "storm"
let LIVE = ""       // a script file to run every second, e.g. "script/dev/siege_live.nut": experiments in a running battle
let { max, min, sqrt, atan2, fabs, PI } = require("math")
let ui = require("game.ui")

// the overlay's clock (UI.time) is there only once the UI layer is up; this file compiles before it
function ms() {
    try { return 1000.0 * getroottable()["UI"].time.delta() } catch (_e) {}
    return 0.0
}

function fps() {
    try { return getroottable()["UI"].time.fps() } catch (_e) {}
    return -1.0
}

function say(msg) {
    error($"SIEGET {msg}\n")
}

let S = { slow = 0, frame = 0, info = false, nextLog = 0.0, worst = 0.0, sum = 0.0, n = 0, gate = null, gates = [], cx = 0.0, cy = 0.0, size = 0.0, ordered = false, block = [], jammed = -1.0, wall = null, climb = 1e9, side = 1, again = 0.0, camera = 0.0, live = 6.0, reply = "" }

function layout(b) {
    let r = b.residence()
    say($"map {b.mapWidth} x {b.mapHeight} conflict={b.conflictType} buildings={r?.buildingCount} rings={r?.perimeterCount} streets={r?.streetPositionCount}")
    if (r == null)
        return
    let box = {}
    for (local i = 0; i < r.buildingCount; ++i) {
        let g = r.building(i)
        if (g == null)
            continue
        let k = g.type
        if (!(k in box))
            box[k] <- [0, g.posX, g.posX, g.posY, g.posY, g.posZ]     // posY is the ground axis, posZ the height
        let q = box[k]
        q[0]++
        q[1] = min(q[1], g.posX); q[2] = max(q[2], g.posX)
        q[3] = min(q[3], g.posY); q[4] = max(q[4], g.posY); q[5] = max(q[5], g.posZ)
        if (k == 4)
            say($"gate {i} ring={g.perimeter} x={g.posX} z={g.posY} height={g.posZ} side={g.alliance}")
        if (k == 4 && g.perimeter == 0)
            S.gates.append(g)
    }
    foreach (k, q in box)
        say($"type {k}: {q[0]} x {q[1]}..{q[2]} z {q[3]}..{q[4]} top y {q[5]}")
    local x0 = 99999.0, x1 = -99999.0, z0 = 99999.0, z1 = -99999.0
    foreach (_k, q in box) {
        x0 = min(x0, q[1]); x1 = max(x1, q[2]); z0 = min(z0, q[3]); z1 = max(z1, q[4])
    }
    S.size = z1 - z0; S.cx = (x0 + x1) / 2; S.cy = (z0 + z1) / 2
    say($"settlement {x1 - x0} x {z1 - z0} centre {S.cx},{S.cy}")
}

// the outer gate nearest to the attackers
function pickGate(b) {
    if (S.gates.len() == 0)
        return
    S.side = S.gates[0].alliance == 0 ? 1 : 0
    let a = b.side(S.side).armySlot(0)?.army
    local x = 0.0, z = 0.0, n = 0
    for (local k = 0; k < (a?.unitCount ?? 0); ++k) {
        let u = a.unit(k)
        if (u != null) { x += u.x; z += u.z; n++ }
    }
    if (n == 0)
        return
    x /= n; z /= n
    local best = 1e12
    foreach (g in S.gates) {
        let d = (g.posX - x) * (g.posX - x) + (g.posY - z) * (g.posY - z)
        if (d < best) { best = d; S.gate = g }
    }
    say($"attackers are side {S.side} around {x},{z}; gate {S.gate.posX},{S.gate.posY}")
}

// every attacker is sent through that gate at once, which is handed to them first
function storm(b) {
    let g = S.gate
    let side = S.side
    // targets scale with the castle, so every size is sent to the same street
    let far = S.size * 0.21
    let step = S.size * 0.02
    // the way in: from the gate to the middle of the settlement
    local ix = S.cx - g.posX, iz = S.cy - g.posY
    let len = sqrt(ix * ix + iz * iz)
    ix /= len; iz /= len
    let a = b.side(side).armySlot(0)?.army
    local sent = 0
    local through = 0
    for (local k = 0; k < (a?.unitCount ?? 0); ++k) {
        let u = a.unit(k)
        if (u == null || u.soldiersInBattle == 0)
            continue
        if ((u.x - g.posX) * ix + (u.z - g.posY) * iz > 20.0)
            through++
        else if (u.moveTo(g.posX + ix * far - iz * (k % 5 - 2) * step, g.posY + iz * far + ix * (k % 5 - 2) * step, true))
            sent++
    }
    say($"storm: gate side {g.alliance} health {g.health}, {through} units through, {sent} sent")
}

function all(b, side) {
    let out = []
    for (local j = 0; j < (b.side(side)?.armyCount ?? 0); ++j) {
        let a = b.side(side).armySlot(j)?.army
        for (local k = 0; k < (a?.unitCount ?? 0); ++k)
            if (a.unit(k) != null)
                out.append(a.unit(k))
    }
    return out
}
function attackers(b) { return all(b, S.side) }
function defenders(b) { return all(b, 1 - S.side) }

// what the ones holding the gate are made of: foot that can form a spear wall; placeAt leaves men on a wall up there
function spears(a) {
    let out = []
    foreach (u in a) {
        if (u.soldiersInBattle > 150 && !u.isOnWalls && (u.specialAbility == ::Enum.SpecialAbility.phalanx || u.specialAbility == ::Enum.SpecialAbility.schiltrom || u.specialAbility == ::Enum.SpecialAbility.shieldWall))
            out.append(u)
    }
    return out
}

function jamSetup(b) {
    let g = S.gate
    local ix = S.cx - g.posX, iz = S.cy - g.posY
    let len = sqrt(ix * ix + iz * iz)
    ix /= len; iz /= len
    // straight in from the gate, which need not be the way to the middle
    if (fabs(ix) > fabs(iz)) { ix = ix > 0 ? 1.0 : -1.0; iz = 0.0 } else { iz = iz > 0 ? 1.0 : -1.0; ix = 0.0 }
    let d = defenders(b), a = attackers(b)
    let out = atan2(-ix, -iz) * 180.0 / PI
    foreach (k, u in spears(d)) {
        if (k >= 5)
            break
        let far = 22.0 + k * 9.0
        let ok = u.placeAt(g.posX + ix * far, g.posY + iz * far, out, 45)
        u.setBattleProperty(::Enum.UnitBattleProperty.guardMode, true); u.setBattleProperty(::Enum.UnitBattleProperty.skirmish, false)
        u.useSpecialAbility(false)
        S.block.append(u)
        say($"block {u.type.name} ability {u.specialAbility} placed {ok} at {u.x},{u.z} facing {u.angle}")
    }
    foreach (k, u in a) {
        let side = (k % 5 - 2) * 40.0, back = 60.0 + (k / 5) * 22.0
        if (MODE == "jam" || MODE == "rush")
            u.placeAt(g.posX - ix * back - iz * side, g.posY - iz * back + ix * side, out + 180.0, 40)
    }
}

function jam(b) {
    let a = attackers(b)
    local alive = 0, fighting = 0, inside = 0
    let g = S.gate
    let out2 = (g.posX - S.cx) * (g.posX - S.cx) + (g.posY - S.cy) * (g.posY - S.cy)
    foreach (u in S.block)
        if (u.valid && u.soldiersInBattle > 0)
            alive++
    foreach (k, u in a) {
        if (u.soldiersInBattle == 0)
            continue
        if (u.engagedCount > 0)
            fighting++
        if ((u.x - S.cx) * (u.x - S.cx) + (u.z - S.cy) * (u.z - S.cy) < out2)
            inside++
        if (MODE == "jam" && alive > 0)
            for (local j = 0; j < S.block.len(); ++j) {
                let v = S.block[(k + j) % S.block.len()]
                if (v.valid && v.soldiersInBattle > 0) { u.attackUnit(v, true); break }
            }
    }
    if (MODE == "ai") {                                  // fast until the crowd is there, 2 min as it is, then 30 s at 3x
        let now = (b.secondsPassed ?? 0.0).tofloat()
        if (S.jammed < 0.0 && fighting >= 15)
            S.jammed = now
        let since = S.jammed < 0.0 ? -1.0 : now - S.jammed
        b.speed = since < 0.0 || (since >= 120.0 && since < 210.0) ? 3.0 : 1.0
    }
    say($"jam: gate side {S.gate.alliance} health {S.gate.health}, {alive} blocking units left, {fighting} attackers in contact, {inside} units inside")
    local line = ""
    foreach (u in S.block)
        if (u.valid)
            line += $" {u.x.tointeger()},{u.z.tointeger()}:{u.soldiersInBattle}{u.isOnWalls ? "w" : ""} {u.actionStatusName};"
    say($"block now{line}")
}

// the outer wall piece nearest to a unit, towers and gates left out
function wallNear(b, u) {
    let r = b.residence()
    local best = 1e12, found = null
    for (local i = 0; i < r.buildingCount; ++i) {
        let w = r.building(i)
        if (w == null || w.type != 2 || w.perimeter != 0)
            continue
        let d = (w.posX - u.x) * (w.posX - u.x) + (w.posY - u.z) * (w.posY - u.z)
        if (d < best) { best = d; found = w }
    }
    return found
}

function walls(b, t) {
    let a = attackers(b)
    local up = 0
    foreach (k, u in a) {
        if (u.soldiersInBattle == 0)
            continue
        if (u.isOnWalls)
            up++
        for (local j = 0; j < u.siegeEngineCount; ++j) {
            let e = u.siegeEngine(j)
            say($"engine {e?.record?.name} unit {k} at {e?.x},{e?.y},{e?.z} angle {e?.angle} crew at {u.x},{u.z} walls {u.isOnWalls} {u.actionStatusName}")
        }
        if (!S.ordered && u.siegeEngineCount > 0) {
            let w = wallNear(b, u)
            say($"unit {k} sent to the wall at {w?.posX},{w?.posY}: {w != null ? u.attackBuilding(w) : false}")
            if (S.wall == null)
                S.wall = w
        }
    }
    say($"walls: {up} attackers up")
    if (!S.ordered)
        S.climb = t + 100.0
    if (t >= S.climb && S.wall != null) {
        S.climb = 1e9
        foreach (u in a) {
            if (u.soldiersInBattle > 0 && u.siegeEngineCount == 0)
                u.attackBuilding(wallNear(b, u))
        }
    }
}

function units(b) {
    for (local i = 0; i < b.sideCount; ++i)
        for (local j = 0; j < (b.side(i)?.armyCount ?? 0); ++j) {
            let a = b.side(i).armySlot(j)?.army
            local men = 0
            local line = ""
            for (local k = 0; k < (a?.unitCount ?? 0); ++k) {
                let u = a.unit(k)
                let m = u?.soldiersInBattle ?? 0
                men += m
                line += $" {u?.x?.tointeger()},{u?.z?.tointeger()}:{m}{u?.isOnWalls ? "w" : ""}"
            }
            say($"side {i} units={a?.unitCount} men={men}{line}")
        }
}

::events.on("battleTick", function(...) {
    let b = ::battle.current()
    if (b == null)
        return
    S.frame++
    let dt = ms()
    if (dt > 60.0) S.slow++
    S.worst = max(S.worst, dt); S.sum += dt; S.n++
    if (!S.info && b.phase >= 3) {
        S.info = true
        layout(b)
        units(b)
    }
    if (b.phase != 5) {
        if (b.phase >= 3 && S.frame % 200 == 0)
            say($"phase={b.phase} fps={fps()} end_deployment={ui.element("end_deployment")?.press()}")
        return
    }
    let t = (b.secondsPassed ?? 0.0).tofloat()
    if (MODE == "rush" && b.speed != 1.0)
        b.speed = 1.0
    if (S.gate == null)
        pickGate(b)
    if (MODE == "jam" || MODE == "rush" || MODE == "walls") {                               // the defenders' own AI would walk the block away
        let ai = b.side(1 - S.side).ai
        if (ai != null && ai.plan != 0)
            ai.plan = 0
    }
    if ((MODE == "storm" || MODE == "jam" || MODE == "rush") && t > 5.0 && S.gate != null && S.gate.alliance != S.side)
        S.gate.alliance = S.side                         // held open: the defenders take it back within seconds
    if (t > 5.0 && t >= S.again && S.gate != null) {     // again, because the battle AI gives its own orders too
        if (MODE == "storm")
            storm(b)
        else if (MODE == "walls")
            walls(b, t)
        else {
            if (!S.ordered)
                jamSetup(b)
            jam(b)
        }
        S.ordered = true
        S.again = t + 20.0
    }
    if (S.gate != null && t >= S.camera) {
        S.camera = 1e9                                  // once, then the player is free to look around
        b.cameraMoveTo(S.gate.posX, S.gate.posY)
    }
    if (LIVE != "" && t >= S.live) {                     // run whatever is in that file now, once per S id
        S.live = t + 1.0
        local r = ""
        try { r = getroottable()["UI"].eval("console", $"script_run {LIVE}") } catch (e) { r = $"{e}" }
        if (r != S.reply) { S.reply = r; say($"live: {r}") }
    }
    if (t >= S.nextLog) {
        S.nextLog = t + 5.0
        say($"t={t.tointeger()} speed={b.speed} fps={fps()} mean_ms={S.n > 0 ? S.sum / S.n : 0} worst_ms={S.worst} slow={S.slow}")
        S.slow = 0; S.worst = 0.0; S.sum = 0.0; S.n = 0
        if (t.tointeger() % 60 < 5)
            units(b)
    }
})
say("armed")
