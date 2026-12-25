// The scarred land UI (UI module, 2026-11-19; FEATURES_scarred_land.md 5.3, 8.3, 9.3).
//   - a card right of the player's own settlement scroll: war damage and what it costs, refugees that arrived, veterans
//     settled, and [Fund rebuilding] / [Rush]; for a ruin, the ruin card with [Resettle]
//   - a "Settle" button on the unit card (slot 2 right of Disband; unit_upgrade's "Up" is slot 1) and its land-grant window
// Rules: ss63.scars (CORE).

let { sw, sh, flex } = require("daRg")
let Behaviors = require("daRg.behaviors")
let { Watched } = require("frp")
let ui = require("game.ui")
let { px, makeTxt, makeBtn } = require("ss63.ui_kit")

const FACTION = "commonwealth"
const SCROLL = "own_settlement_info_scroll"
const DISBAND = "disband_unit_button"
const CARD_W = 500
const WINDOW_END = 616   // the Army and Towns windows (8 + 600) and a gap: the card goes under them, their links open this scroll

let INK = 0xFFF2E6C4
let DIM = 0xFFB0A488
let GOLD = 0xFFE8C66A
let WARN = 0xFFE8A060
let TIER_COL = [0xFF9CD08A, 0xFFD9A441, 0xFFE07A4E, 0xFFE05040]

let cardPos = Watched(null)      // [x, y] or null
let cardRev = Watched(0)
let settleRect = Watched(null)   // [x, y, w, h] or null
let grantOpen = Watched(false)
let message = Watched("")
local cardSett = null
local lastSig = ""
local frame = 0

function same(a, b) {
    if (a == null || b == null)
        return a == b
    if (a.len() != b.len())
        return false
    foreach (i, v in a)
        if (b[i] != v)
            return false
    return true
}

function sync() {
    if (++frame % 6 != 0)
        return {}
    try {
        let Sc = require("ss63.scars")
        let onMap = ui.hud.screen() == "campaign"
        let sett = onMap ? ui.settlementScroll()?.settlement : null
        let el = sett?.owner?.name == FACTION ? ui.element(SCROLL) : null
        local pos = null
        if (el != null) {
            // right of the scroll if there is room, else left of it (the scroll sits on the right half of the screen)
            let right = el.screenX + el.screenWidth + px(8)
            let left = el.screenX - px(CARD_W) - px(8)
            let under = require("ss63.army_panel").isOpen() || require("ss63.settlements_window").isOpen()
            pos = right + px(CARD_W) <= sw(100) ? [right, el.screenY + px(60)]
                : [left > 0 ? left : 0, under ? px(WINDOW_END) : el.screenY + px(60)]
        }
        if (!same(pos, cardPos.get()))
            cardPos.set(pos)
        let sig = pos == null ? "" : $"{sett.name}|{Sc.rev()}|{(::game.localFaction()?.money ?? 0) / 100}"
        if (sig != lastSig) {
            if (cardSett?.name != sett?.name)
                message.set("")
            lastSig = sig
            cardSett = pos == null ? null : sett
            cardRev.set(cardRev.get() + 1)
        }
        let u = onMap ? ui.unitScroll()?.unit : null
        let d = (u != null && u.valid && u.army?.faction?.name == FACTION && !u.isGeneralUnit && u.general == null) ? ui.element(DISBAND) : null
        local btn = null
        if (d != null) {
            let gap = (d.screenWidth * 0.1).tointeger()
            btn = [d.screenX + 2 * (d.screenWidth + gap), d.screenY, d.screenWidth, d.screenHeight]
        }
        if (!same(btn, settleRect.get()))
            settleRect.set(btn)
        if (btn == null && grantOpen.get())
            grantOpen.set(false)
    }
    catch (e) {
        error($"ss63.scars_ui: sync failed: {e}\n")
    }
    return {}
}

let txt = makeTxt(13)
let small = makeTxt(12)
let btn = makeBtn(txt)

function bar(dmg) {
    let n = (dmg / 10.0 + 0.5).tointeger()
    local s = ""
    for (local i = 0; i < 10; ++i)
        s += i < n ? "#" : "."
    return s
}

function act(fn) {
    let err = fn()
    message.set(err ?? "Done.")
    lastSig = ""
}

function pct(v) {
    return $"{(v * 100 + 0.5).tointeger()}%"
}

// "undead" -> the faction's shown name
function U_displayOf(fname) {
    let f = ::game.campaign()?.factionByName(fname)
    let d = f?.displayName ?? ""
    return d != "" ? d : fname
}

function cardBody() {
    let s = cardSett
    if (s == null || !s.valid)
        return []
    let Sc = require("ss63.scars")
    let c = Sc.card(s)
    if (c == null)
        return []
    let money = ::game.localFaction()?.money ?? 0
    let name = require("ss63.city_names").baseOf(s) ?? s.name
    let kids = []
    if (c.ruin != null) {
        let who = U_displayOf(c.ruin.by)
        kids.append(txt($"Ruins of {name}", { color = WARN, fontSize = px(16) }))
        kids.append(small($"Razed by {who} in CF {c.ruin.year.tointeger()}. {s.population} souls in the rubble:"))
        kids.append(small("no growth, no recruits, all the fields burnt. The walls stand."))
        kids.append(small("Buildings can be raised, but nobody lives here to use them.", { color = DIM }))
        if (c.lair != null) {
            let D = require("ss63.scars_data")
            kids.append(txt($"{c.lair.article} stands here.", { color = WARN }))
            kids.append(small($"Unrest at least {c.lair.turmoil}, dread in our lands around, and every {c.lair.every} years", { color = WARN }))
            kids.append(small($"{c.lair.rises}. A garrison must clear it: {D.CLEAR_TURNS} years, frozen, losing men.", { color = WARN }))
            let cl = require("ss63.lairs").clearing(s)
            if (cl != null)
                kids.append(small($"Clearing: {cl.turnsLeft} more year(s). The garrison loses (15 - command)% a year.", { color = GOLD }))
            else
                kids.append(btn($"Clear the lair ({c.garrison} points, needs {D.ARMY_POINTS_MIN})",
                    @() act(@() require("ss63.lairs").startClearing(s)), { enabled = c.garrison >= D.ARMY_POINTS_MIN }))
        }
        let siege = (s.siegeCount ?? 0) > 0
        let cost = c.costs.resettle
        kids.append(btn($"Resettle - {cost} gold  (+{c.costs.settlers} settlers)", @() act(@() Sc.resettle(s, ::game.localFaction())),
            { enabled = !siege && money >= cost && c.lair == null && !c.lairOwed }))
        kids.append(small("After resettling: damage 60 (Ravaged), healing a little each year.", { color = DIM }))
        kids.append(small("The first school established here gives the town a founding charter.", { color = DIM }))
        if (siege)
            kids.append(small("Not while the town is under siege.", { color = WARN }))
    }
    else {
        kids.append({
            flow = FLOW_HORIZONTAL
            gap = px(10)
            children = [
                txt($"WAR DAMAGE  {bar(c.dmg)}  {c.dmg}", { color = TIER_COL[c.tier] })
                txt(c.tierName.toupper(), { color = TIER_COL[c.tier] })
            ]
        })
        if (c.tier == 0)
            kids.append(small(c.dmg > 0 ? "Sound: the last scars are healing." : "Sound: no scars of war.", { color = DIM }))
        else {
            kids.append(small($"Growth kept: {pct(c.growthKept)}.  Fields burnt: {pct(c.burnt)}.  Unrest at least {c.turmoil}."))
            if (c.leave > 0)
                kids.append(small($"{(c.leave * 100 + 0.5).tointeger()}% of the people leave each year.", { color = WARN }))
        }
        if (c.dmg > 0)
            kids.append(small($"Rebuilding by itself, 5 a year. Upkeep: {c.upkeep} gold a year until healed.", { color = GOLD }))
        foreach (x in c.into)
            kids.append(small($"+{x[1]} refugees from {x[0]} last year (restless for a while)."))
        foreach (v in c.vets)
            kids.append(small($"Veterans: {v.name}, {v.men} men, settled CF {v.year.tointeger()}." + (c.vetUntil >= c.now ? $" Keeping the peace {c.vetUntil - c.now} more year(s)." : ""), { color = DIM }))
        if (c.found == "pending") {
            kids.append(small("Resettled ruin: the first school established here", { color = GOLD }))
            kids.append(small("brings a founding charter.", { color = GOLD }))
        }
        let D = require("ss63.scars_data")
        if (c.dmg > 0 && c?.rushAt != null)
            kids.append(small($"Rebuilding rushed by the garrison: whole again in {c.rushAt > c.now ? c.rushAt - c.now : 0} year(s).", { color = GOLD }))
        else if (c.dmg > 0) {
            kids.append(btn($"Rush with the garrison ({c.garrison} points, needs {D.ARMY_POINTS_MIN})", @() act(@() Sc.rushArmy(c.prov)),
                { enabled = c.garrison >= D.ARMY_POINTS_MIN }))
            kids.append(small($"The garrison cannot move for {D.RUSH_TURNS} years, loses up to 10% of its men and maybe a chevron.", { color = DIM }))
        }
    }
    if (message.get() != "")
        kids.append(small(message.get(), { color = WARN }))
    return kids
}

let cardBox = @() {
    watch = [cardRev, message]
    size = [px(CARD_W), SIZE_TO_CONTENT]
    rendObj = ROBJ_BOX
    fillColor = 0xEC1A140C
    borderColor = 0xFFB89A5A
    borderWidth = px(1)
    borderRadius = px(4)
    padding = [px(8), px(12)]
    flow = FLOW_VERTICAL
    gap = px(4)
    stopMouse = true
    children = cardBody()
}

let card = @() {
    watch = cardPos
    pos = cardPos.get() ?? [0, 0]
    children = cardBox
}

// --- Settle (veteran land grant) ----------------------------------------------------------------------------------------
function currentUnit() {
    let u = ui.unitScroll()?.unit
    return (u != null && u.valid) ? u : null
}

let settleBtn = @() {
    watch = settleRect
    pos = [settleRect.get()?[0] ?? 0, settleRect.get()?[1] ?? 0]
    size = [settleRect.get()?[2] ?? 0, settleRect.get()?[3] ?? 0]
    behavior = Behaviors.Button
    stopMouse = true
    rendObj = ROBJ_BOX
    fillColor = 0xE81C140E
    borderColor = 0xFFE8C66A
    borderWidth = px(2)
    borderRadius = px(6)
    halign = ALIGN_CENTER
    valign = ALIGN_CENTER
    onClick = function(_evt) {
        message.set("")
        grantOpen.set(!grantOpen.get())
    }
    onHover = function(on) {
        local tip = ""
        if (on) {
            let why = require("ss63.scars").settleCheck(currentUnit())
            tip = why == null ? "Settle these veterans on the land here" : $"Settle: {why}"
        }
        ui.hud.tooltip(tip)
    }
    children = small("Settle", { fontSize = px(15), color = 0xFFFFF4D0 })
}

function grantBody() {
    let u = currentUnit()
    let Sc = require("ss63.scars")
    if (u == null)
        return []
    let why = Sc.settleCheck(u)
    let reg = u.army?.regionId != null ? ::stratMap.region(u.army.regionId) : null
    let town = reg?.settlement
    let D = require("ss63.scars_data")
    let mil = Sc.militiaOf(u.type?.name ?? "")
    let milName = ::units.get(mil)?.displayName ?? mil
    let men = u.soldiers ?? 0
    return [
        txt("Land grant", { fontSize = px(20), color = 0xFFFFF4D0 })
        txt($"{u.name ?? u.type?.displayName}  -  {men} men, {u.experience ?? 0} chevrons")
        small(town != null ? $"Settle them around {require("ss63.city_names").baseOf(town) ?? town.name}:" : "No town here.")
        small($"  + {men * D.VET_POP_PER_MAN} people (the veterans and their families)")
        small($"  + no unrest there for {D.VET_ORDER_TURNS} years")
        small($"  + their sons can be hired there as {milName} (up to {D.MILITIA_MAX})")
        small($"  - war damage {D.VET_HEAL_NOW} at once, and heals faster for {D.VET_HEAL_TURNS} years")
        small("The regiment leaves the army for good.", { color = DIM })
        {
            flow = FLOW_HORIZONTAL
            gap = px(14)
            children = [
                btn("Grant the land", function() {
                    let err = Sc.grantLand(currentUnit())
                    message.set(err ?? "")
                    if (err == null)
                        grantOpen.set(false)
                }, { enabled = why == null })
                btn("Close", @() grantOpen.set(false))
            ]
        }
        why != null ? small($"Not possible: {why}.", { color = WARN }) : null
        message.get() != "" ? small(message.get(), { color = WARN }) : null
    ]
}

let grantWindow = @() {
    watch = [grantOpen, message, settleRect]
    size = [px(520), SIZE_TO_CONTENT]
    pos = [px(8), px(8)]
    rendObj = ROBJ_BOX
    fillColor = 0xF21A140C
    borderColor = GOLD
    borderWidth = px(2)
    borderRadius = px(6)
    padding = px(16)
    flow = FLOW_VERTICAL
    gap = px(6)
    stopMouse = true
    children = grantBody()
}

let root = @() {
    watch = [cardPos, settleRect, grantOpen]
    size = [sw(100), sh(100)]
    children = [
        { behavior = Behaviors.RtPropUpdate, update = sync }
        cardPos.get() != null ? card : null
        settleRect.get() != null ? settleBtn : null
        grantOpen.get() && settleRect.get() != null ? grantWindow : null
    ]
}

return { root, openGrant = @() grantOpen.set(true) }
