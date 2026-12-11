// Dark-land plaque (UI module, 2026-11-19; FEATURES_realm.md 3.3 A).
// While the player's selected army stands in the field on land held by the undead, the Hell Host or the forest hordes,
// a plaque above the unit rack says what the turn end will cost and offers the native fort panel when the engine allows
// a fort there. Rules: ss63.dark_attrition (CORE).

let { sw, sh } = require("daRg")
let Behaviors = require("daRg.behaviors")
let { Watched } = require("frp")
let ui = require("game.ui")
let { px, bandLeft, makeTxt, makeBtn } = require("ss63.ui_kit")

const FACTION = "commonwealth"
const PLAQUE_W = 560
const MIDDLE_H = 213   // the HD HUD's middle panel (art.nut campaign.middle.h)

let info = Watched(null)   // { who, men, rate, land, fortOk, fortWhy }
local frame = 0
local lastSig = ""

// "inEnemyTerritory" -> "in enemy territory"
function words(k) {
    local out = ""
    foreach (c in k)
        out += (c >= 'A' && c <= 'Z') ? " " + (c + 32).tochar() : c.tochar()
    return out
}

function selectedArmy() {
    let ch = ui.cardManager()?.selectedCharacter
    if (ch == null || !ch.valid)
        return null
    let a = ch.bodyguard?.army ?? ch.army
    return a?.faction?.name == FACTION ? a : null
}

function sync() {
    if (++frame % 20 != 0)
        return {}
    local next = null
    try {
        if (ui.hud.screen() == "campaign") {
            let a = selectedArmy()
            let D = require("ss63.dark_attrition")
            let p = a == null ? null : D.projected(a)
            if (p != null && p.holder != null) {
                local fortOk = false
                local fortWhy = ""
                try {
                    let r = a.fieldConstructionTest(0)   // 0 = fort
                    fortOk = r == ::Enum.FieldConstruction.ok
                    if (!fortOk)
                        foreach (k, v in ::Enum.FieldConstruction)
                            if (v == r)
                                fortWhy = words(k)
                }
                catch (_e) {}
                next = { army = a, who = a.leader?.record?.displayName ?? "This army", men = p.men,
                    rate = (p.rate * 100 + 0.5).tointeger(), land = D.LAND[p.holder], fortOk, fortWhy }
            }
        }
    }
    catch (e) {
        error($"ss63.dark_attrition_ui: sync failed: {e}\n")
    }
    let sig = next == null ? "" : $"{next.who}|{next.men}|{next.fortOk}"
    if (sig != lastSig) {
        lastSig = sig
        info.set(next)
    }
    return {}
}

let txt = makeTxt(14)
let small = makeTxt(12)
let btn = makeBtn(small)

let plaque = @() {
    watch = info
    pos = [bandLeft + ((px(1920) - px(PLAQUE_W)) / 2).tointeger(), sh(100) - px(MIDDLE_H) - px(86)]
    size = [px(PLAQUE_W), px(78)]
    rendObj = ROBJ_BOX
    fillColor = 0xEC1A140C
    borderColor = 0xFFE87A5E
    borderWidth = px(1)
    borderRadius = px(4)
    padding = [px(6), px(12)]
    flow = FLOW_VERTICAL
    gap = px(3)
    stopMouse = true
    children = info.get() == null ? null : [
        txt($"THE DARK LANDS   {info.get().who}", { color = 0xFFE8C66A })
        small($"{info.get().land}: {info.get().rate}% of the men a year.   At turn end: -{info.get().men} men.")
        info.get().fortOk
            ? btn("Raise a fort (shelter)", function() { try { ::ui.showFieldConstruction(info.get().army) } catch (_e) {} })
            : small($"Shelter: take a settlement or stand in a fort{info.get().fortWhy != "" ? $" (no fort here: {info.get().fortWhy})" : ""}.", { color = 0xFFB0A488 })
    ]
}

let root = @() {
    watch = info
    size = [sw(100), sh(100)]
    children = [
        { behavior = Behaviors.RtPropUpdate, update = sync }
        info.get() != null ? plaque : null
    ]
}

return { root }
