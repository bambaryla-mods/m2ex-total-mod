// The bodyguard window for Commonwealth generals (UI module; reworked 2026-11-29,
// docs/superpowers/specs/2026-11-29-bodyguard-allegiance-design.md).
//
// On the character scroll the native "show bodyguard" button (show_bodygaurd_unit_button - the engine's spelling) is
// covered by an invisible button of ours; the unsworn-generals popup opens the window too (openFor). The window shows a
// line dropdown and the line's fixed 8 rows x 4 tiers grid (bodyguard_lines.nut); a gap is drawn as an empty box, so
// every line looks the same.
//  - Unsworn: every line is offered; "Swear to <line>" swears him without changing the unit; picking a unit swears him
//    to that line as well.
//  - Sworn: only his allegiance's lines. Any pick is allowed (up, down, sideways), free of charge.
//  - Tiers open at TIER_YEARS of service. After a change the window is locked 3 years; a change up a tier also freezes
//    him for 2 years (allegiance.noteChange / freeze.nut).
//  - The swap keeps experience, upgrade levels, men and the unit name (allegiance.swapBodyguard).

let { sw, sh, flex } = require("daRg")
let Behaviors = require("daRg.behaviors")
let { Watched } = require("frp")
let ui = require("game.ui")
let L = require("ss63.bodyguard_lines")
let A = require("ss63.allegiance")
let { px, makeTxt, makeBtn } = require("ss63.ui_kit")

const FACTION = "commonwealth"
const NATIVE_BUTTON = "show_bodygaurd_unit_button"

function say(msg) {
    error($"ss63.bodyguards: {msg}\n")
}

function unitLabel(name) {
    return (name == null || name == "") ? "none" : (::units.get(name)?.displayName ?? name)
}

function labelOf(rec) {
    return require("ss63.labels").ensureLabel(rec) ?? ""
}

function characterByLabel(label) {
    let rec = label == null ? null : ::game.campaign()?.findCharacterByLabel(label)
    let ch = rec?.character
    // a captain may read no bodyguard unit: the window still opens (he can swear; a unit pick says why it cannot swap)
    if (ch == null || !(rec?.isAlive ?? false) || ch.faction?.name != FACTION || !ch.isGeneral())
        return null
    return ch
}

// --- model ----------------------------------------------------------------------------------------------------------

function offeredLines(rec) {
    let a = A.allegianceOf(rec)
    if (a != null)
        return clone L.allegiances[a].lines
    let out = []
    foreach (k in L.order)
        out.extend(L.allegiances[k].lines)
    return out
}

// An unsworn general's window opens on the first line of the school of the province he stands in (established, else
// pending, else his realm region's choice); nothing is sworn until he picks. Null where no school is set.
function localLine(ch) {
    let prov = ::stratMap.region(ch.regionId ?? -1)?.name
    if (prov == null)
        return null
    let S = require("ss63.schools")
    let rid = S.regionIdOf(prov)
    let school = S.schoolOf(prov) ?? S.pendingOf(prov) ?? (rid == null ? null : S.regionSchool(rid))
    if (school == null)
        return null
    foreach (a in L.allegiances)
        if (a.school == school)
            return a.lines[0]
    return null
}

function buildModel(ch, lineKey) {
    let rec = ch.record
    let sworn = A.allegianceOf(rec)
    let offered = offeredLines(rec)
    let curLine = A.lineOf(rec)
    let here = curLine == null ? localLine(ch) : null
    let fallback = curLine ?? ((here != null && offered.indexof(here) != null) ? here : offered[0])
    let lk = (lineKey != null && offered.indexof(lineKey) != null) ? lineKey : fallback
    let cur = ch.bodyguard?.type?.name ?? ""
    let years = require("ss63.service").yearsOf(rec)
    let can = A.canChange(rec)
    let line = L.lines[lk]
    let cols = []
    foreach (t, row in line.cells) {
        let need = A.TIER_YEARS[t]
        let open = years >= need
        let cells = []
        foreach (r, typ in row) {
            if (typ == null) {
                cells.append({ gap = true })
                continue
            }
            let isCur = typ == cur
            let exists = ::units.get(typ) != null
            let ok = open && !isCur && can.ok && exists
            let why = !open ? $"needs {need} years of service" : isCur ? "current" : !can.ok ? can.why : !exists ? "unknown unit" : ""
            cells.append({ gap = false, name = typ, current = isCur, ok, why })
        }
        cols.append({ tier = t + 1, need, open, cells })
    }
    return { rec, label = labelOf(rec), sworn, offered, line = lk, current = cur, years, can, cols,
        training = A.trainingLeft(rec), lock = A.lockLeft(rec) }
}

// Swap to `typeName` from line `lineKey`. Returns an error text or null.
function applyChoice(ch, lineKey, typeName) {
    let m = buildModel(ch, lineKey)
    if (m.line != lineKey)
        return "That line is not open to this general"
    local cell = null
    local tier = 0
    foreach (c in m.cols)
        foreach (u in c.cells)
            if (!u.gap && u.name == typeName) {
                cell = u
                tier = c.tier
            }
    if (cell == null)
        return "Unknown unit"
    if (!cell.ok)
        return cell.why != "" ? $"Cannot pick this unit: {cell.why}" : "Cannot pick this unit"
    let rec = ch.record
    let prevLine = A.lineOf(rec) ?? lineKey
    local fromTier = A.tierOfType(prevLine, m.current)
    if (fromTier < 1)
        fromTier = 1
    let err = A.swapBodyguard(ch, typeName)
    if (err != null)
        return err
    local swearErr = null
    if (m.sworn == null) {
        swearErr = require("ss63.cw_generals").swornHere(rec, @() A.swear(rec, lineKey))
        if (swearErr != null)
            say($"{m.label}: swear after the swap refused: {swearErr}")
    }
    else if (lineKey != prevLine)
        A.setLine(rec, lineKey)
    A.noteChange(rec, fromTier, tier)
    say($"{m.label}: {lineKey} / {typeName} (tier {fromTier} -> {tier})")
    return swearErr == null ? null : $"Bodyguard changed, but: {swearErr}"
}

function swearOnly(ch, lineKey) {
    return require("ss63.cw_generals").swornHere(ch.record, @() A.swear(ch.record, lineKey))
}

// --- state ----------------------------------------------------------------------------------------------------------
let button = Watched([0, 0, 0, 0])   // the native button's screen rect; width 0 = hidden
let open = Watched(false)
let lineSel = Watched(null)
let ddOpen = Watched(false)
let pick = Watched(null)
let rev = Watched(0)
let message = Watched("")
local shownFor = null                // label of the general the window is for
local viaScroll = false              // opened from the character scroll: close when the scroll moves to someone else

function scrollGeneral() {
    let ch = ui.characterScrollCharacter()
    if (ch == null || ch.faction?.name != FACTION || !ch.isGeneral() || ch.bodyguard == null)
        return null
    return ch
}

function target() {
    return characterByLabel(shownFor)
}

function closeWindow() {
    open.set(false)
    ddOpen.set(false)
    pick.set(null)
    lineSel.set(null)
    message.set("")
    shownFor = null
    viaScroll = false
}

function openFor(label, fromScroll = false) {
    if (characterByLabel(label) == null) {
        say($"openFor {label}: no living Commonwealth general with that label")
        return
    }
    shownFor = label
    viaScroll = fromScroll
    lineSel.set(null)
    pick.set(null)
    ddOpen.set(false)
    message.set("")
    open.set(true)
    rev.set(rev.get() + 1)
}

function sync() {
    let sc = scrollGeneral()
    let el = sc == null ? null : ui.element(NATIVE_BUTTON)
    if (el == null) {
        if (button.get()[2] != 0)
            button.set([0, 0, 0, 0])
    }
    else {
        let r = [el.screenX, el.screenY, el.screenWidth, el.screenHeight]
        let b = button.get()
        if (r[0] != b[0] || r[1] != b[1] || r[2] != b[2] || r[3] != b[3])
            button.set(r)
    }
    if (open.get()) {
        if (target() == null)
            closeWindow()
        else if (viaScroll && (sc == null || labelOf(sc.record) != shownFor))
            closeWindow()
    }
    return {}
}

function confirm() {
    let ch = target()
    if (ch == null || pick.get() == null)
        return
    let m = buildModel(ch, lineSel.get())
    let err = applyChoice(ch, m.line, pick.get())
    pick.set(null)
    lineSel.set(m.line)
    message.set(err ?? "Done")
    rev.set(rev.get() + 1)
}

function swear() {
    let ch = target()
    if (ch == null)
        return
    let m = buildModel(ch, lineSel.get())
    let err = swearOnly(ch, m.line)
    lineSel.set(m.line)
    message.set(err ?? $"Sworn to {L.lines[m.line].label}")
    rev.set(rev.get() + 1)
}

// --- drawing --------------------------------------------------------------------------------------------------------
let txt = makeTxt(14)
let btn = makeBtn(txt)
const ROW_H = 40
const LABEL_W = 150
const COL_W = 228

function lineTitle(k) {
    let l = L.lines[k]
    let a = L.allegiances[l.allegiance].label
    return a == l.label ? a : $"{a}: {l.label}"
}

function cellBox(u, selected) {
    if (u.gap)
        return {
            size = [px(COL_W), px(ROW_H - 4)]
            rendObj = ROBJ_BOX
            fillColor = 0x40080604
            borderColor = 0x2088704A
            borderWidth = px(1)
        }
    let state = Watched(0)
    return @() {
        watch = state
        size = [px(COL_W), px(ROW_H - 4)]
        behavior = Behaviors.Button
        onElemState = @(sf) state.set(sf)
        onClick = @(_evt) u.ok ? pick.set(u.name) : message.set(u.why)
        rendObj = ROBJ_BOX
        fillColor = selected ? 0xF0584218 : u.current ? 0xC0403016 : (u.ok && (state.get() & S_HOVER)) ? 0xF0302618 : 0x80100C08
        borderColor = selected || u.current ? 0xFFE8C66A : 0x40B89A5A
        borderWidth = px(1)
        padding = [0, px(6)]
        valign = ALIGN_CENTER
        clipChildren = true
        children = txt(unitLabel(u.name), {
            fontSize = px(12)
            color = u.current ? 0xFFE8C66A : u.ok ? 0xFFF2E6C4 : 0xFF7A6C52
        })
    }
}

function grid(m, picked) {
    let header = [{ size = [px(LABEL_W), px(ROW_H)] }]
    foreach (c in m.cols)
        header.append({
            size = [px(COL_W), px(ROW_H)]
            flow = FLOW_VERTICAL
            children = [
                txt($"{L.tiers[c.tier - 1]}", { fontSize = px(15), color = c.open ? 0xFFFFF4D0 : 0xFF7A6C52 })
                txt(c.open ? "open" : $"after {c.need} years", { fontSize = px(11), color = c.open ? 0xFFC9B27A : 0xFF8A7A5C })
            ]
        })
    let rows = [{ flow = FLOW_HORIZONTAL, gap = px(6), children = header }]
    foreach (r, name in L.rows) {
        let kids = [{ size = [px(LABEL_W), px(ROW_H - 4)], valign = ALIGN_CENTER, children = txt(name, { fontSize = px(13), color = 0xFFC9B27A }) }]
        foreach (c in m.cols)
            kids.append(cellBox(c.cells[r], !c.cells[r].gap && picked == c.cells[r].name))
        rows.append({ flow = FLOW_HORIZONTAL, gap = px(6), children = kids })
    }
    return { pos = [px(24), px(150)], flow = FLOW_VERTICAL, gap = px(4), children = rows }
}

function chooseLine(k) {
    lineSel.set(k)
    pick.set(null)
    ddOpen.set(false)
    message.set("")
}

function windowBody() {
    let ch = target()
    if (ch == null)
        return { size = flex() }
    let m = buildModel(ch, lineSel.get())
    let picked = pick.get()
    let allegiance = m.sworn == null ? "Unsworn" : L.allegiances[m.sworn].label
    let state = m.training > 0 ? $"In training: {m.training} years" : m.lock > 0 ? $"Next change in {m.lock} years" : "Free to change"
    let dropState = Watched(0)
    let canDrop = m.offered.len() > 1
    let dropBtn = @() {
        watch = dropState
        pos = [px(70), 0]
        size = [px(420), px(34)]
        behavior = Behaviors.Button
        onElemState = @(sf) dropState.set(sf)
        onClick = @(_evt) canDrop ? ddOpen.set(!ddOpen.get()) : null
        rendObj = ROBJ_BOX
        fillColor = (dropState.get() & S_HOVER) && canDrop ? 0xF0584218 : 0xE81C140E
        borderColor = 0xFFB89A5A
        borderWidth = px(1)
        borderRadius = px(4)
        padding = [0, px(12)]
        valign = ALIGN_CENTER
        children = txt(canDrop ? $"{lineTitle(m.line)}   v" : lineTitle(m.line), { fontSize = px(15) })
    }
    let ddList = {
        pos = [px(24 + 70), px(96 + 36)]
        size = [px(420), SIZE_TO_CONTENT]
        flow = FLOW_VERTICAL
        rendObj = ROBJ_BOX
        fillColor = 0xFA14100A
        borderColor = 0xFFE8C66A
        borderWidth = px(1)
        stopMouse = true
        children = m.offered.map(function(k) {
            let st = Watched(0)
            return @() {
                watch = st
                size = [flex(), px(26)]
                behavior = Behaviors.Button
                onElemState = @(sf) st.set(sf)
                onClick = @(_evt) chooseLine(k)
                rendObj = ROBJ_SOLID
                color = (st.get() & S_HOVER) ? 0xF0584218 : (k == m.line ? 0xF0302618 : 0x00000000)
                padding = [0, px(12)]
                valign = ALIGN_CENTER
                children = txt(lineTitle(k), { fontSize = px(13) })
            }
        })
    }
    let buttons = [
        btn(picked == null ? "Select a unit" : $"Confirm: {unitLabel(picked)}", confirm, { enabled = picked != null })
    ]
    if (m.sworn == null)
        buttons.append(btn($"Swear to {L.lines[m.line].label}", swear))
    buttons.append(btn("Close", closeWindow))
    buttons.append(txt(message.get(), { color = 0xFFE8A060 }))
    return {
        size = flex()
        children = [
            txt($"{m.rec.displayName ?? m.rec.fullName ?? "General"}", { pos = [px(24), px(18)], fontSize = px(24), color = 0xFFFFF4D0 })
            txt($"Allegiance: {allegiance}     {m.years} years of service     Bodyguard: {unitLabel(m.current)}     {state}",
                { pos = [px(24), px(56)], fontSize = px(14) })
            { pos = [px(24), px(96)], size = [px(520), px(34)], children = [txt("Line", { pos = [0, px(8)] }), dropBtn] }
            txt(m.sworn == null ? "Swearing to a line is permanent; it names him" : "Bodyguard changes are free",
                { pos = [px(560), px(104)], fontSize = px(13), color = 0xFFC9B27A })
            grid(m, picked)
            {
                pos = [px(24), px(560)]
                size = [px(1120), px(40)]
                flow = FLOW_HORIZONTAL
                gap = px(16)
                valign = ALIGN_CENTER
                children = buttons
            }
            ddOpen.get() ? ddList : null
        ]
    }
}

let windowFrame = @() {
    watch = [open, lineSel, ddOpen, pick, rev, message]
    size = [px(1170), px(620)]
    pos = [px(8), px(8)]
    rendObj = ROBJ_BOX
    fillColor = 0xF21A140C
    borderColor = 0xFFE8C66A
    borderWidth = px(2)
    borderRadius = px(6)
    stopMouse = true
    children = windowBody()
}

let cover = @() {
    watch = button
    pos = [button.get()[0], button.get()[1]]
    size = [button.get()[2], button.get()[3]]
    behavior = Behaviors.Button
    stopMouse = true
    onClick = function(_evt) {
        let ch = scrollGeneral()
        if (ch != null)
            openFor(labelOf(ch.record), true)
    }
    onHover = @(on) ui.hud.tooltip(on ? "Choose bodyguard" : "")
}

let root = @() {
    watch = [button, open]
    size = [sw(100), sh(100)]
    children = [
        { behavior = Behaviors.RtPropUpdate, update = sync }
        button.get()[2] > 0 ? cover : null
        open.get() ? windowFrame : null
    ]
}

return { root, openFor, applyChoice, buildModel, swearOnly, closeWindow, isOpen = @() open.get() }
