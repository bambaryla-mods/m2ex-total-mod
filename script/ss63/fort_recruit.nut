// Recruiting for a fort. With one of the player's forts selected, the HD campaign HUD's train disc - greyed out
// natively for a fort - is made clickable: a click opens the recruitment of the player's NEAREST settlement
// (straight-line distance; cities and castles). Whatever is queued there in that session is tagged for the fort:
// the settlement trains it normally (its own queue, cost and turns), and when those units come out they form one
// group per settlement, fort and turn, which marches to the fort's TILE - and keeps walking there if the fort is
// gone by the time it arrives.
//
// How, step by step:
//   queue    the queue's unit types are read when the fort session opens and when it closes; what was added in
//            between (as a multiset) becomes orders: persistent.fortRecruit.orders[settlement] = [[type, x, y]].
//            At the player's turn end the orders are trimmed to what is still in the queue (cancelled items).
//   trained  UnitTrained: a unit of an ordered type trained in that settlement takes the first such order.
//   group    next campaign tick: a captain (CharacterType.general, not family) is spawned on a free tile next to
//            the settlement carrying a copy of the first unit (type, experience, upgrades, men; the original is
//            removed), the other units are transferred into his stack as they are, and he is ordered to the tile.
//   march    every player turn start the groups (found again by script label) are re-ordered to their tile until
//            they stand on it; a group whose captain is gone is dropped.
// All of it lives in the plugin's `persistent` table, so it survives save and load.

let { sw, sh } = require("daRg")
let Behaviors = require("daRg.behaviors")
let { Watched } = require("frp")
let ui = require("game.ui")
let { abs, sqrt } = require("math")
let { px, bandLeft, makeTxt } = require("ss63.ui_kit")
let Spawn = require("ss63.spawn")

// --- layout: the base HD HUD's campaign right panel and its train disc (script/ui/art.nut) ------------------
let { campaign } = require("ui.art")            // the base HUD's own layout: an M2EX update may move the disc
let RIGHT_PANEL_H = campaign.right.h
let RIGHT_PANEL_X = 1920 - (campaign.right?.w ?? 320)
let TRAIN_DISC = campaign.discs.filter(@(d) d.name == "train")[0]
const RECRUIT_TAB = "settlement_info_recruitment_tab"
const GRID = "available_training_options"
const OPEN_WAIT_FRAMES = 120 // how long a fort session waits for the recruitment scroll to open

function say(msg) {
    println($"ss63.fort_recruit: {msg}")
}

// --- persistent state -------------------------------------------------------------------------------------
function P() {
    return require("ss63.util").saved("fortRecruit", { orders = {}, groups = [], nextId = 1 })
}

let localFaction = @() ::game.localFaction()

// --- helpers ----------------------------------------------------------------------------------------------
function dist2(ax, ay, bx, by) {
    return (ax - bx) * (ax - bx) + (ay - by) * (ay - by)
}

function nearestSettlement(x, y) {
    let f = localFaction()
    local best = null, bestD = 0
    for (local i = 0; i < (f?.settlementCount ?? 0); ++i) {
        let s = f.settlement(i)
        if (s == null || require("ss63.outposts").isOpen(s))     // an open outpost raises next to nothing
            continue
        let d = dist2(s.tileX, s.tileY, x, y)
        if (best == null || d < bestD) {
            best = s
            bestD = d
        }
    }
    return best
}

function settlementByName(name) {
    let f = localFaction()
    for (local i = 0; i < (f?.settlementCount ?? 0); ++i) {
        let s = f.settlement(i)
        if (s != null && s.name == name)
            return s
    }
    return null
}

function queueTypes(sett) {
    let out = []
    for (local i = 0; i < (sett.recruitmentQueueCount ?? 0); ++i) {
        let t = sett.queuedRecruitment(i)?.unitType?.index
        if (t != null)
            out.append(t)
    }
    return out
}

function counts(list) {
    let c = {}
    foreach (t in list)
        c[t] <- (c?[t] ?? 0) + 1
    return c
}

// A free land tile next to the settlement, the one nearest the fort first.
function spawnTile(sett, fx, fy) {
    for (local r = 1; r <= 3; ++r) {
        let ring = []
        for (local dx = -r; dx <= r; ++dx)
            for (local dy = -r; dy <= r; ++dy) {
                if (abs(dx) != r && abs(dy) != r)
                    continue
                let x = sett.tileX + dx, y = sett.tileY + dy
                if (x < 0 || y < 0 || x >= ::stratMap.width() || y >= ::stratMap.height())
                    continue
                let t = ::stratMap.tile(x, y)
                if (t != null && t.isLand && ::game.isTileFree(x, y))
                    ring.append([x, y])
            }
        if (ring.len() > 0) {
            ring.sort(@(a, b) dist2(a[0], a[1], fx, fy) <=> dist2(b[0], b[1], fx, fy))
            return ring[0]
        }
    }
    return null
}

// --- the fort session: the recruitment opened from a fort --------------------------------------------------
local session = null // { fx, fy, sett, before, seen, wait }
let sessionUp = Watched(false)
let banner = Watched(null) // [x, y, w] while the session's scroll is open

function openFor(fort) {
    let s = nearestSettlement(fort.x, fort.y)
    if (s == null) {
        ui.hud.tooltip("You have no settlement to recruit from")
        return
    }
    session = { fx = fort.x, fy = fort.y, sett = s.name, before = queueTypes(s), seen = false, wait = OPEN_WAIT_FRAMES }
    sessionUp.set(true)
    ui.showRecruitment(s)
    say($"fort at {fort.x},{fort.y}: recruiting from {s.name}")
}

function closeSession() {
    let s = settlementByName(session.sett)
    if (s != null) {
        let before = counts(session.before)
        let added = []
        foreach (t in queueTypes(s)) {
            if ((before?[t] ?? 0) > 0)
                before[t]--
            else
                added.append(t)
        }
        if (added.len() > 0) {
            let orders = P().orders
            if (!(session.sett in orders))
                orders[session.sett] <- []
            foreach (t in added)
                orders[session.sett].append([t, session.fx, session.fy])
            say($"{session.sett}: {added.len()} unit(s) queued for the fort at {session.fx},{session.fy}")
        }
    }
    session = null
    sessionUp.set(false)
    banner.set(null)
}

function syncSession() {
    if (session == null)
        return
    let tab = ui.element(RECRUIT_TAB)
    let open = tab != null && tab.selected && ui.settlementScroll()?.settlement?.name == session.sett
    if (open) {
        session.seen = true
        let g = ui.element(GRID)
        if (g != null) {
            // between "Units available for hire" and "Recruitment Slots Remaining", under the grid
            let b = [(g.screenX + g.screenWidth * 0.29).tointeger(), g.screenY + g.screenHeight + px(2),
                     (g.screenWidth * 0.27).tointeger()]
            let cur = banner.get()
            if (cur == null || cur[0] != b[0] || cur[1] != b[1] || cur[2] != b[2])
                banner.set(b)
        }
    }
    else if (session.seen || --session.wait <= 0)
        closeSession()
}

// --- trained units -> marching groups ---------------------------------------------------------------------
let trained = [] // { unit, sett, fx, fy } waiting for the next tick

::events.on("UnitTrained", function(e) {
    let f = localFaction()
    let sett = e?.settlement
    let unit = e?.unit
    if (f == null || sett == null || unit == null || e?.faction?.id != f.id)
        return
    let orders = P().orders?[sett.name]
    if (orders == null)
        return
    let t = unit.type?.index
    foreach (i, o in orders)
        if (o[0] == t) {
            trained.append({ unit, sett = sett.name, fx = o[1], fy = o[2] })
            orders.remove(i)
            break
        }
})

function spawnGroup(settName, fx, fy, units) {
    let f = localFaction()
    let sett = settlementByName(settName)
    let live = units.filter(@(u) u != null && u.valid)
    if (sett == null || live.len() == 0)
        return
    let tile = spawnTile(sett, fx, fy)
    if (tile == null) {
        say($"{settName}: no free tile to march out from; {live.len()} unit(s) stay in the garrison")
        return
    }
    let p = P()
    let label = $"ss63_fortescort_{p.nextId}"
    p.nextId++
    let u0 = live[0]
    let army = Spawn.spawnAt(f, tile[0], tile[1], { name = "Escort", lastName = settName, label, age = 30,
        unitIndex = u0.type.index, exp = u0.experience, weapon = u0.weaponLevel, armour = u0.armourLevel, soldiers = u0.soldiers })
    if (army == null) {
        say($"{settName}: could not form the group at {tile[0]},{tile[1]}; the units stay in the garrison")
        return
    }
    u0.kill() // its copy leads the group
    for (local i = 1; i < live.len(); ++i)
        live[i].army = army
    let leader = army.leader
    let ok = leader?.moveTo(fx, fy) ?? false
    p.groups.append({ label, x = fx, y = fy })
    say($"{settName}: {live.len()} unit(s) march to {fx},{fy} as {label} (order {ok ? "accepted" : "refused"})")
}

function formGroups() {
    if (trained.len() == 0)
        return
    let batch = clone trained
    trained.clear()
    let groups = {}
    foreach (t in batch) {
        let key = $"{t.sett}|{t.fx}|{t.fy}"
        if (!(key in groups))
            groups[key] <- { sett = t.sett, fx = t.fx, fy = t.fy, units = [] }
        groups[key].units.append(t.unit)
    }
    foreach (g in groups)
        spawnGroup(g.sett, g.fx, g.fy, g.units)
}

// --- marching orders, every player turn start ---------------------------------------------------------------
local reorder = false

function marchGroups() {
    let f = localFaction()
    if (f == null)
        return
    let keep = []
    foreach (g in P().groups) {
        let c = f.findCharacterByLabel(g.label)?.character
        if (c == null || !c.valid)
            continue // the group is gone (destroyed, merged, disbanded)
        if (c.x == g.x && c.y == g.y)
            continue // arrived: the player has it from here
        c.moveTo(g.x, g.y)
        keep.append(g)
    }
    P().groups = keep
}

::events.on("FactionTurnStart", function(e) {
    if (e?.faction?.id == localFaction()?.id)
        reorder = true
})

// Orders whose queue item was cancelled: trim each settlement's orders to what is still queued.
::events.on("FactionTurnEnd", function(e) {
    if (e?.faction?.id != localFaction()?.id)
        return
    let orders = P().orders
    foreach (name, list in orders) {
        let s = settlementByName(name)
        if (s == null) {
            orders[name] = []
            continue
        }
        let queued = counts(queueTypes(s))
        let kept = []
        foreach (o in list)
            if ((queued?[o[0]] ?? 0) > 0) {
                queued[o[0]]--
                kept.append(o)
            }
        orders[name] = kept
    }
})

::events.on("campaignTick", function(...) {
    formGroups()
    if (reorder) {
        reorder = false
        marchGroups()
    }
})

// --- the button and the banner ----------------------------------------------------------------------------
let selectedFort = Watched(null) // [x, y, nearest settlement name, tiles] while one of the player's forts is selected

function hdCampaignHud() {
    try {
        return ::options.hdFeature(::Enum.HdFeature.campaignHud)
    }
    catch (_e) {
        return false
    }
}

function sync() {
    let fort = ui.hud.screen() == "campaign" && hdCampaignHud() ? ui.cardManager().selectedFort : null
    let mine = fort != null && fort.owner?.id == localFaction()?.id
    local next = null
    if (mine) {
        let s = nearestSettlement(fort.x, fort.y)
        next = [fort.x, fort.y, s?.name ?? "", s == null ? 0 : sqrt(dist2(s.tileX, s.tileY, fort.x, fort.y)).tointeger()]
    }
    let cur = selectedFort.get()
    if ((cur == null) != (next == null) || (next != null && (cur[0] != next[0] || cur[1] != next[1] || cur[2] != next[2])))
        selectedFort.set(next)
    syncSession()
    return {}
}

let txt = makeTxt(13)

function trainButton() {
    let state = Watched(0)
    return @() {
        watch = [state, selectedFort]
        pos = [bandLeft + px(RIGHT_PANEL_X + TRAIN_DISC.x), sh(100) - px(RIGHT_PANEL_H) + px(TRAIN_DISC.y)]
        size = [px(TRAIN_DISC.size), px(TRAIN_DISC.size)]
        behavior = Behaviors.Button
        onElemState = @(sf) state.set(sf)
        onClick = function(_evt) {
            let fort = ui.cardManager().selectedFort
            if (fort != null)
                openFor(fort)
        }
        onHover = function(on) {
            let f = selectedFort.get()
            ui.hud.tooltip(!on || f == null ? ""
                : f[2] == "" ? "No settlement to recruit from"
                : $"Recruit for this fort from {f[2]} ({f[3]} tiles away) - the units march here when trained")
        }
        rendObj = ROBJ_BOX
        fillColor = (state.get() & S_HOVER) ? 0x30E8C66A : 0x00000000
        borderColor = (state.get() & S_HOVER) ? 0xFFFFE08A : 0xC0E8C66A
        borderWidth = px(3)
        borderRadius = px(TRAIN_DISC.size / 2)
    }
}

let bannerView = @() {
    watch = banner
    children = banner.get() == null ? null : {
        pos = [banner.get()[0], banner.get()[1]]
        size = [banner.get()[2], SIZE_TO_CONTENT]
        rendObj = ROBJ_BOX
        fillColor = 0xE81C140E
        borderColor = 0xFFE8C66A
        borderWidth = px(1)
        borderRadius = px(4)
        padding = [px(3), px(6)]
        halign = ALIGN_CENTER
        children = txt(session == null ? "" : $"For the fort at {session.fx},{session.fy}: queued units march there",
            { fontSize = px(12), color = 0xFFFFE8B0 })
    }
}

let root = @() {
    watch = [selectedFort, sessionUp]
    size = [sw(100), sh(100)]
    children = [
        { behavior = Behaviors.RtPropUpdate, update = sync }
        selectedFort.get() != null ? trainButton() : null
        sessionUp.get() ? bannerView : null
    ]
}

return { root, nearestSettlement }
