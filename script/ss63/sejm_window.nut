// The Sejm window (UI module, 2026-11-19; FEATURES_realm.md 2.3).
// A "Sejm" button in map_overlays' button stack (slot 4) opens one window with three faces:
//   1. the catalogue (no motion, cooldown over): pick a boon to put to the vote; each region's mood and chance listed
//   2. the vote (a motion is being voted on): the tally so far and every region's vote
//   3. the terms (the motion passed): the deciding school's sizes, Accept one or Reject (free)
// The button shows a gold dot while terms wait for an answer. Rules: ss63.sejm (CORE).

let { sw, sh, flex } = require("daRg")
let Behaviors = require("daRg.behaviors")
let { Watched } = require("frp")
let ui = require("game.ui")
let { px, makeTxt, makeBtn } = require("ss63.ui_kit")

const FACTION = "commonwealth"
const SLOT = 4
const W = 900
const H = 620
const ROWS = 22

let INK = 0xFFF2E6C4
let DIM = 0xFFB0A488
let GOLD = 0xFFE8C66A
let WARN = 0xFFE8A060
let YES = 0xFF9CD08A
let NO = 0xFFE87A5E

let open = Watched(false)
let rev = Watched(0)
let message = Watched("")
let visible = Watched(false)
let waiting = Watched(false)   // terms wait for an answer
let picked = Watched(1)        // the size chosen on the terms face
local frame = 0

function bump() {
    rev.set(rev.get() + 1)
}

function sync() {
    let show = ui.hud.screen() == "campaign" && ::game.localFaction()?.name == FACTION
    if (show != visible.get()) {
        visible.set(show)
        if (!show)
            open.set(false)
    }
    if (++frame % 30 == 0) {
        try {
            let w = require("ss63.sejm").view().motion?.state == "terms"
            if (w != waiting.get())
                waiting.set(w)
        }
        catch (_e) {}
        if (open.get() && frame % 90 == 0)
            bump()
    }
    return {}
}

let txt = makeTxt(14)
let small = makeTxt(12)
let btn = makeBtn(txt)
let sn = @(s) require("ss63.sejm_data").schoolNames?[s] ?? s

function act(fn) {
    let err = fn()
    message.set(err ?? "")
    bump()
}

function regionRow(r, showVote) {
    let pct = (r.p * 100 + 0.5).tointeger()
    let mood = r.mood == null ? "-" : $"{(r.mood + 0.5).tointeger()}%"
    let vote = r.vote == null ? (showVote ? "to vote" : "") : r.vote.yes ? "FOR" : "against"
    return {
        flow = FLOW_HORIZONTAL
        children = [
            small(r.name, { size = [px(240), SIZE_TO_CONTENT] })
            small(sn(r.school), { size = [px(120), SIZE_TO_CONTENT], color = DIM })
            small($"mood {mood}", { size = [px(120), SIZE_TO_CONTENT] })
            small($"chance {pct}%", { size = [px(120), SIZE_TO_CONTENT] })
            showVote ? small(vote, { color = r.vote == null ? DIM : r.vote.yes ? YES : NO }) : null
        ]
    }
}

function regionList(v, showVote) {
    let rows = v.regions.slice(0, v.regions.len() < ROWS ? v.regions.len() : ROWS).map(@(r) regionRow(r, showVote))
    if (v.regions.len() > ROWS)
        rows.append(small($"... and {v.regions.len() - ROWS} more regions", { color = DIM }))
    return rows
}

function catalogueFace(v) {
    let S = require("ss63.sejm")
    local expect = 0.0
    foreach (r in v.regions)
        expect += r.p
    let kids = [
        txt($"The Crown may put one motion to the regions. {v.regions.len()} {v.regions.len() == 1 ? "region" : "regions"} will vote over two years.")
        small($"Each region votes yes with a chance of its towns' mood / 2. Expected: about {(expect + 0.5).tointeger()} of {v.regions.len()} for.", { color = DIM })
    ]
    if (v.canRaise != null)
        kids.append(txt(v.canRaise, { color = WARN }))
    foreach (b in require("ss63.sejm_data").boons) {
        let id = b.id
        let no = S.refusal(id)
        kids.append({
            flow = FLOW_HORIZONTAL
            gap = px(12)
            valign = ALIGN_CENTER
            children = [
                btn(b.title, @() act(@() S.raise(id)), { enabled = v.canRaise == null && no == null, size = [px(200), SIZE_TO_CONTENT] })
                small(no ?? b.line, { color = no == null ? DIM : WARN })
            ]
        })
    }
    kids.append(small("The school that carries the vote sets the size, and names a price nobody can foresee: pledged regions, lost taxes or trade, drained ranks, restless towns or idle masons.", { color = DIM }))
    kids.append(small("You may refuse its terms at no cost.", { color = DIM }))
    kids.extend(regionList(v, false))
    return kids
}

function voteFace(v) {
    let S = require("ss63.sejm")
    let m = v.motion
    let b = S.boonOf(m.boon)
    let t = v.tally
    local voted = 0
    foreach (_k, _x in m.votes)
        voted++
    let by = []
    foreach (s, n in t.by)
        by.append($"{sn(s)} {n}")
    return [
        txt($"The Sejm votes on: {b?.title ?? m.boon}", { color = GOLD, fontSize = px(17) })
        txt($"For {t.yes}   Against {t.no}   ({voted} of {v.regions.len()} regions have voted; the count ends in {m.raised + S.VOTE_TURNS - v.now} year(s))")
        small(by.len() > 0 ? "Votes for, by school: " + ", ".join(by) : "No votes yet. Half the regions vote next year, the rest the year after.", { color = DIM })
    ].extend(regionList(v, true))
}

function termsFace(v) {
    let S = require("ss63.sejm")
    let m = v.motion
    let b = S.boonOf(m.boon)
    let t = v.tally
    let school = sn(m.decider)
    let kids = [
        txt($"The Sejm passed '{b?.title ?? m.boon}', {t.yes} to {t.no}.", { color = GOLD, fontSize = px(17) })
        txt($"The {school} deputies carried the vote ({t.by?[m.decider] ?? 0} of {t.yes} votes for). Their terms:")
    ]
    // one size: plain terms, not a picker that looks like a button (user 2026-11-20)
    if (m.maxSize <= 1)
        kids.append(txt(b.sizeText(1) + "  -  " + S.priceText(m?.price ?? "pledge", m.decider, 1), { color = GOLD }))
    for (local n = m.maxSize; n >= 1 && m.maxSize > 1; --n) {
        let size = n
        let chosen = picked.get() == size
        kids.append(btn((chosen ? "(o) " : "( ) ") + b.sizeText(size) + "  -  " + S.priceText(m?.price ?? "pledge", m.decider, size),
            function() { picked.set(size); bump() }, { size = [flex(), SIZE_TO_CONTENT] }))
    }
    kids.append({
        flow = FLOW_HORIZONTAL
        gap = px(14)
        children = [
            btn("Accept", @() act(@() S.accept(picked.get() <= m.maxSize ? picked.get() : m.maxSize)))
            btn("Reject: the Crown will manage without", @() act(@() S.reject()))
        ]
    })
    kids.append(small($"Unanswered, the terms lapse in {m.termsUntil - v.now} year(s), as a rejection.", { color = DIM }))
    return kids
}

function footer(v) {
    let parts = []
    foreach (pl in v.pledges)
        parts.append($"{pl.left} region(s) pledged to the {sn(pl.school)}")
    foreach (pr in (v?.prices ?? [])) {
        local title = pr.kind
        foreach (d in require("ss63.sejm_data").prices)
            if (d.kind == pr.kind)
                title = d.title
        parts.append($"{title} ({sn(pr.school)}), {pr.until - v.now} year(s) left")
    }
    if (v.timed.build >= 0)
        parts.append($"builders' grant to {v.timed.build - v.now} more year(s)")
    if (v.timed.order >= 0)
        parts.append($"peace in the towns {v.timed.order - v.now} more year(s)")
    if (v.history.len() > 0) {
        let h = v.history[v.history.len() - 1]
        parts.append($"last motion: {require("ss63.sejm").boonOf(h.boon)?.title ?? h.boon}, {h.result}")
    }
    return parts.len() > 0 ? "   |   ".join(parts) : "No pledges or prices outstanding."
}

function windowBody() {
    local kids = null
    local foot = ""
    try {
        let v = require("ss63.sejm").view()
        let m = v.motion
        kids = m == null ? catalogueFace(v) : m.state == "terms" ? termsFace(v) : voteFace(v)
        foot = footer(v)
    }
    catch (e) {
        error($"ss63.sejm_window: draw failed: {e}\n")
        kids = [txt($"Error: {e}", { color = WARN })]
    }
    return {
        size = flex()
        flow = FLOW_VERTICAL
        gap = px(8)
        padding = px(16)
        children = [
            {
                size = [flex(), SIZE_TO_CONTENT]
                flow = FLOW_HORIZONTAL
                children = [
                    txt("The Sejm of the Rzeczpospolita", { fontSize = px(22), color = 0xFFFFF4D0 })
                    { size = [flex(), 0] }
                    btn("Close", @() open.set(false))
                ]
            }
            {
                size = flex()
                flow = FLOW_VERTICAL
                gap = px(5)
                clipChildren = true
                children = kids
            }
            message.get() != "" ? txt(message.get(), { color = WARN }) : null
            small(foot, { color = DIM })
        ]
    }
}

let windowFrame = @() {
    watch = [open, rev, message, picked]
    size = [px(W), px(H)]
    pos = [px(8), px(8)]
    rendObj = ROBJ_BOX
    fillColor = 0xF21A140C
    borderColor = GOLD
    borderWidth = px(2)
    borderRadius = px(6)
    stopMouse = true
    children = windowBody()
}

function launcher() {
    let state = Watched(0)
    let bp = require("ss63.map_overlays").btnPos
    return @() {
        watch = [state, open, waiting]
        pos = bp(SLOT)
        size = [px(86), px(24)]
        behavior = Behaviors.Button
        onElemState = @(sf) state.set(sf)
        onClick = function(_evt) {
            open.set(!open.get())
            message.set("")
            picked.set(1)
            bump()
        }
        onHover = @(on) ui.hud.tooltip(on ? "The Sejm: put a motion to the regions" : "")
        rendObj = ROBJ_BOX
        fillColor = open.get() ? 0xE0503C1C : (state.get() & S_HOVER) ? 0xE02C2014 : 0xC01C140E
        borderColor = open.get() || waiting.get() ? GOLD : 0xFFB89A5A
        borderWidth = px(waiting.get() ? 2 : 1)
        borderRadius = px(4)
        halign = ALIGN_CENTER
        valign = ALIGN_CENTER
        stopMouse = true
        children = small(waiting.get() ? "Sejm *" : "Sejm", { color = open.get() || waiting.get() ? 0xFFFFE8B0 : INK, fontSize = px(13) })
    }
}
let launchBtn = launcher()

let root = @() {
    watch = [visible, open]
    size = [sw(100), sh(100)]
    children = [
        { behavior = Behaviors.RtPropUpdate, update = sync }
        visible.get() ? launchBtn : null
        visible.get() && open.get() ? windowFrame : null
    ]
}

return { root, openWindow = function() { open.set(true); bump() }, closeWindow = @() open.set(false) }
