// The King's Legion windows (UI module, 2026-12-03; docs/features/2026-12-02-kings-legions-design.md, plan
// docs/superpowers/plans/2026-12-03-kings-legion.md). Data and every rule: ss63/legions.nut (CORE).
//   Muster  one tab per stack (the king's first, then each Legatus); a grid of the 9 roles by the tiers the rank unlocks,
//           each cell the unit card, the count and - / +; what is left per tier; the stack's room; Muster (final).
//           The Sejm's Legion (2026-12-18) uses the same window; every one of its tabs is a Legatus's.
//   Settle  the men going home shared between the school's cities, 10% steps; Settle.
// Opens by itself when legions.seq() moves and a new muster / settling is waiting (the unsworn_window pattern), and from
// the Army window's "Muster the Legion" / "Settle the Legion" buttons. Close only hides it.

let { sw, sh, flex, Picture } = require("daRg")
let Behaviors = require("daRg.behaviors")
let { Watched } = require("frp")
let { px, makeTxt, makeBtn } = require("ss63.ui_kit")
let RL = require("ss63.legion_rules")

const CW = "commonwealth"
const W = 1220
const ROLE_W = 190
const CELL_W = 300
const ROW_H = 44
const INK = 0xFFF2E6C4
const DIM = 0xFFA89A7A
const WARN = 0xFFE8A060
const GOLD = 0xFFE8C66A

let open = Watched(false)
let covered = Watched(false)   // a letter is open: the window waits behind it (it opens by itself on the crowning turn)
let mode = Watched("muster")
let tab = Watched(0)
let rev = Watched(0)
let message = Watched("")
local lastSeq = -1
local lastMuster = ""
local lastSettle = ""
let cards = {}

let txt = makeTxt(14)
let small = makeTxt(12)
let big = makeTxt(20)
let btn = makeBtn(txt)
let sbtn = makeBtn(small)

function LG() {
    return require("ss63.legions")
}

function refresh() {
    rev.set(rev.get() + 1)
}

function openMuster() {
    mode.set("muster")
    tab.set(0)
    message.set("")
    open.set(true)
    refresh()
}

function openSettle() {
    mode.set("settle")
    message.set("")
    open.set(true)
    refresh()
}

function settlingNow() {
    let L = LG()
    return "settling" in L ? L.settling() : null
}

function sync() {
    try { covered.set(::ui.events.anyOpen() == true) } catch (_e) {}
    try {
        let s = LG().seq()
        if (s != lastSeq) {
            lastSeq = s
            let p = LG().pending()
            let mk = p == null ? "" : $"{p?.sejm ? "sejm" : p.king}:{p.turn}"
            let st = settlingNow()
            let sk = st == null ? "" : $"{st.king}:{st.turn}"
            if (p != null && mk != lastMuster) {
                lastMuster = mk
                openMuster()
            }
            else if (st != null && sk != lastSettle) {
                lastSettle = sk
                openSettle()
            }
            else if (open.get() && ((mode.get() == "muster" && p == null) || (mode.get() == "settle" && st == null)))
                open.set(false)   // mustered, settled or expired
            refresh()
        }
    }
    catch (_e) {}
    return {}
}

function cardOf(ut) {
    if (!(ut in cards)) {
        local path = null
        try { path = ::units.get(ut)?.cardPath(CW) } catch (_e) {}
        cards[ut] <- path != null && path != "" ? path : null
    }
    return cards[ut]
}

// --- muster ----------------------------------------------------------------------------------------------------------
function placedIn(p, si) {
    local n = 0
    foreach (_k, v in p.stacks[si].counts)
        n += v
    return n
}

function act(si, tier, role, delta) {
    let err = LG().setCount(si, tier, role, delta)
    message.set(err ?? "")
    refresh()
}

function cell(p, si, tier, role) {
    let ut = RL.unitType(p.line, tier, role)
    let n = p.stacks[si].counts?[$"{tier}|{role}"] ?? 0
    let path = cardOf(ut)
    return {
        size = [px(CELL_W), px(ROW_H)]
        flow = FLOW_HORIZONTAL
        valign = ALIGN_CENTER
        gap = px(6)
        children = [
            path == null ? { size = [px(30), px(40)] }
                : { rendObj = ROBJ_IMAGE, image = Picture(path), size = [px(30), px(40)], color = n > 0 ? 0xFFFFFFFF : 0xFF6A6A6A }
            sbtn("-", @() act(si, tier, role, -1))
            txt($"{n}", { size = [px(26), SIZE_TO_CONTENT], halign = ALIGN_CENTER, color = n > 0 ? GOLD : DIM })
            sbtn("+", @() act(si, tier, role, 1))
        ]
    }
}

function musterBody() {
    let p = LG().pending()
    if (p == null)
        return [txt("There is no legion to muster.", { color = DIM })]
    let tiers = RL.TIERS.filter(@(t) p.tpl[t] > 0)
    let si = tab.get() < p.stacks.len() ? tab.get() : 0
    let kids = []
    kids.append({
        size = [flex(), SIZE_TO_CONTENT]
        flow = FLOW_HORIZONTAL
        valign = ALIGN_CENTER
        gap = px(12)
        children = [
            big(RL.title(p), { color = 0xFFFFF4D0 })
            txt($"{p.line}, rank {p.rank}: {p.tpl.units} maniples in {p.tpl.stacks} {p.tpl.stacks == 1 ? "stack" : "stacks"}", { color = DIM })
            { size = [flex(), 0] }
            btn("Close", @() open.set(false))
        ]
    })
    let tabs = []
    foreach (i, _s in p.stacks) {
        let idx = i
        let name = p?.sejm ? $"Legatus {RL.roman(i + 1)}" : i == 0 ? "The King" : $"Legatus {RL.roman(i)}"
        tabs.append(btn(i == si ? $"[ {name} ]" : name, function() {
            tab.set(idx)
            message.set("")
            refresh()
        }))
    }
    tabs.append(txt($"   Room: {placedIn(p, si)} / {LG().roomOf(si)}", { color = INK }))
    kids.append({ flow = FLOW_HORIZONTAL, valign = ALIGN_CENTER, gap = px(8), children = tabs })
    let head = [txt("", { size = [px(ROLE_W), SIZE_TO_CONTENT] })]
    foreach (tier in tiers)
        head.append(txt($"{tier}: {RL.LOOKS[tier][p.look - 1]}", { size = [px(CELL_W), SIZE_TO_CONTENT], color = GOLD }))
    kids.append({ flow = FLOW_HORIZONTAL, children = head })
    foreach (role in RL.ROLES) {
        let row = [txt(role, { size = [px(ROLE_W), SIZE_TO_CONTENT] })]
        foreach (tier in tiers)
            row.append(cell(p, si, tier, role))
        kids.append({ flow = FLOW_HORIZONTAL, valign = ALIGN_CENTER, children = row })
    }
    let lefts = [txt("Left to place:", { size = [px(ROLE_W), SIZE_TO_CONTENT], color = DIM })]
    foreach (tier in tiers) {
        let l = LG().left(tier)
        lefts.append(txt($"{tier}: {l}", { size = [px(CELL_W), SIZE_TO_CONTENT], color = l > 0 ? WARN : INK }))
    }
    kids.append({ flow = FLOW_HORIZONTAL, children = lefts })
    if (p?.sejm) {
        let at = LG().groundOf(p)
        let row = [txt("Gather at:", { size = [px(ROLE_W), SIZE_TO_CONTENT], color = DIM })]
        foreach (g in LG().grounds()) {
            let name = g.name
            row.append(btn(g.name == at?.name ? $"[ {g.displayName} ]" : g.displayName, function() {
                message.set(LG().setGround(name) ?? "")
                refresh()
            }))
        }
        if (row.len() == 1)
            row.append(txt("no mustering grounds", { color = WARN }))
        kids.append({ flow = FLOW_HORIZONTAL, valign = ALIGN_CENTER, gap = px(8), children = row })
    }
    let why = LG().canMuster()
    kids.append({
        flow = FLOW_HORIZONTAL
        valign = ALIGN_CENTER
        gap = px(12)
        children = [
            btn("Muster", function() {
                let err = LG().muster()
                message.set(err ?? "")
                if (err == null)
                    open.set(false)
                refresh()
            }, { enabled = why == null })
            txt(why ?? ("Muster is final: maniples left unplaced are lost. Without a muster this year, " + (p?.sejm ? "the Sejm's men go home." : "the king gets no legion.")),
                { color = why == null ? DIM : WARN })
            message.get() != "" ? txt(message.get(), { color = WARN }) : null
        ]
    })
    return kids
}

// --- settle ------------------------------------------------------------------------------------------------------------
function settleBody() {
    let s = settlingNow()
    if (s == null)
        return [txt("There are no legionaries to settle.", { color = DIM }), btn("Close", @() open.set(false))]
    let kids = []
    kids.append({
        size = [flex(), SIZE_TO_CONTENT]
        flow = FLOW_HORIZONTAL
        valign = ALIGN_CENTER
        gap = px(12)
        children = [
            big($"{RL.title(s)} Goes Home", { color = 0xFFFFF4D0 })
            txt($"{s.men} men to settle in the cities of their school", { color = DIM })
            { size = [flex(), 0] }
            btn("Close", @() open.set(false))
        ]
    })
    let parts = RL.shares(s.men, s.cities.map(@(c) c.pct))
    foreach (i, c in s.cities) {
        let idx = i
        kids.append({
            flow = FLOW_HORIZONTAL
            valign = ALIGN_CENTER
            gap = px(8)
            children = [
                txt(c.name, { size = [px(260), SIZE_TO_CONTENT] })
                sbtn("-", function() { message.set(LG().setShare(idx, -10) ?? ""); refresh() })
                txt($"{c.pct}%", { size = [px(50), SIZE_TO_CONTENT], halign = ALIGN_CENTER, color = GOLD })
                sbtn("+", function() { message.set(LG().setShare(idx, 10) ?? ""); refresh() })
                txt($"{parts[i]} men", { color = c.pct > 0 ? INK : DIM })
            ]
        })
    }
    kids.append({
        flow = FLOW_HORIZONTAL
        valign = ALIGN_CENTER
        gap = px(12)
        children = [
            btn("Settle", function() {
                let err = LG().settle()
                message.set(err ?? "")
                if (err == null)
                    open.set(false)
                refresh()
            })
            txt("Unsettled at the end of the year, they share themselves out evenly.", { color = DIM })
            message.get() != "" ? txt(message.get(), { color = WARN }) : null
        ]
    })
    return kids
}

// --- frame ---------------------------------------------------------------------------------------------------------------
let frame = @() {
    watch = [open, mode, tab, rev, message]
    size = [px(W), SIZE_TO_CONTENT]
    pos = [px(8), px(8)]
    rendObj = ROBJ_BOX
    fillColor = 0xF21A140C
    borderColor = GOLD
    borderWidth = px(2)
    borderRadius = px(6)
    stopMouse = true
    flow = FLOW_VERTICAL
    gap = px(6)
    padding = px(14)
    children = (function() {
        try {
            return mode.get() == "settle" ? settleBody() : musterBody()
        }
        catch (e) {
            error($"ss63.legion_window: draw failed: {e}\n")
            return [txt($"Error: {e}", { color = WARN }), btn("Close", @() open.set(false))]
        }
    })()
}

let root = @() {
    watch = [open, covered]
    size = [sw(100), sh(100)]
    children = [
        { behavior = Behaviors.RtPropUpdate, update = sync }
        open.get() && !covered.get() ? frame : null
    ]
}

::events.on("unloadCampaign", function(...) {
    open.set(false)
    lastSeq = -1
    lastMuster = ""
    lastSettle = ""
})

return { root, openMuster, openSettle, isOpen = @() open.get(), mode = @() mode.get() }
