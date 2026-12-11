// PARKED probe (2026-11-18). To rerun: copy to script/ss63/dev_hooks.nut, launch with autoload_test.lua, then delete the copy.
// TEMP PROBE (2026-11-18): why do the HD rack's unit-count numbers vanish? Logs, per rack card, every change in
// what cardManager().rackFace reports for the number (rack.nut's text reads number / numberShown / numberBlinkOn),
// and how long a blink stays off. On the campaign map it also cycles the selection through the player's armies
// and settlements once, so every card gets looked at. Markers: "RACKNUM" in system.log.txt. DELETE after testing.

let { cardManager } = require("game.ui")

const CYCLE = false // true = auto-select every army/settlement once (Claude's test runs only; it steals the selection)
const MAX_LINES = 4000
const STUCK_FRAMES = 180

local lines = 0
local frame = 0
local lastCount = -1
local lastScreen = ""
let last = {}      // pool index -> signature
let blinkOff = {}  // pool index -> frame the blink went off

function say(msg) {
    if (lines >= MAX_LINES)
        return
    lines++
    error($"RACKNUM f{frame} {msg}\n")
}

function sigOf(unit, f) {
    if (f == null)
        return "FACE=null"
    let hasNumber = "number" in f
    return $"has={hasNumber} n={f?.number} shown={f?.numberShown} unk={f?.numberUnknown?.picture} type={f?.typeUnknown?.picture} wh={f?.width}x{f?.height} battle={f?.battle}"
}

function scan(screen) {
    frame++
    let cards = cardManager()
    if (cards == null)
        return
    let count = cards.rackCount
    if (count != lastCount || screen != lastScreen) {
        say($"[{screen}] rackCount {lastCount} -> {count}")
        lastCount = count
        lastScreen = screen
    }
    for (local i = 0; i < count; ++i) {
        let unit = cards.rackUnit(i)
        let f = cards.rackFace(i)
        let sig = sigOf(unit, f)
        let men = screen == "battle" ? unit?.soldiersInBattle : unit?.soldiers
        if (!(i in last) || last[i] != sig) {
            say($"[{screen}] card {i} id={unit?.id} {unit?.type?.name} men={men} :: {sig}")
            last[i] <- sig
        }
        // the blink: rack.nut sets opacity 0 while numberBlinkOn is false
        let blinkOn = f?.numberBlinkOn ?? true
        if (!blinkOn && !(i in blinkOff))
            blinkOff[i] <- frame
        else if (blinkOn && (i in blinkOff)) {
            let off = frame - blinkOff[i]
            if (off >= STUCK_FRAMES)
                say($"[{screen}] card {i} id={unit?.id} blink was OFF for {off} frames")
            blinkOff.$rawdelete(i)
        }
        if ((i in blinkOff) && frame - blinkOff[i] == STUCK_FRAMES)
            say($"[{screen}] card {i} id={unit?.id} {unit?.type?.name} blink STUCK OFF {STUCK_FRAMES}+ frames, colour={f?.numberColour}")
    }
}

// Campaign only: select each own army, then each own settlement, 40 ticks apart, once.
let targets = []
local built = false
local at = 0
local wait = 0

function buildTargets() {
    built = true
    let f = ::game.localFaction()
    if (f == null)
        return
    for (local i = 0; i < f.characterCount; ++i) {
        let c = f.character(i)
        if (c?.army != null)
            targets.append({ kind = "char", obj = c, name = c?.fullName ?? c?.typeName })
    }
    for (local i = 0; i < f.settlementCount; ++i) {
        let s = f.settlement(i)
        if (s != null)
            targets.append({ kind = "sett", obj = s, name = s?.name })
    }
    say($"cycle: {targets.len()} targets")
}

function cycle() {
    if (!built)
        buildTargets()
    if (at > targets.len())
        return
    if (wait > 0) {
        wait--
        return
    }
    if (at == targets.len()) {
        say("cycle DONE")
        at++
        return
    }
    let t = targets[at]
    at++
    wait = 40
    let cards = cardManager()
    try {
        if (t.kind == "char")
            cards.selectedCharacter = t.obj
        else
            cards.selectedSettlement = t.obj
        say($"select {t.kind} {t.name}")
    }
    catch (e) {
        say($"select {t.kind} {t.name} FAILED {e}")
    }
}

// Claude's test runs only: select the first army, then reorder its cards twice the way the HUD's drop does.
// Markers RACKNUM STAGE <name> tell the screenshot loop when to capture.
const REPRO = true
local reproFrame = 0
function repro() {
    reproFrame++
    let cards = cardManager()
    if (reproFrame == 30) {
        let f = ::game.localFaction()
        for (local i = 0; i < f.characterCount; ++i) {
            let c = f.character(i)
            if ((c?.army?.unitCount ?? 0) >= 6) {
                cards.selectedCharacter = c
                say($"STAGE select {c?.fullName} units={c.army.unitCount}")
                break
            }
        }
    }
    else if (reproFrame == 90)
        say("STAGE pre")
    else if (reproFrame == 150 || reproFrame == 270) {
        let n = cards.rackCount
        let mover = cards.rackUnit(n - 1)
        let target = cards.rackUnit(1)
        mover?.select(::Enum.SelectMode.replace)
        let ok = target == null ? false : cards.moveSelectionToUnit(target, true)
        say($"STAGE reorder {mover?.type?.name} before {target?.type?.name} ok={ok}")
    }
    else if (reproFrame == 210)
        say("STAGE post1")
    else if (reproFrame == 330)
        say("STAGE post2")
}

::events.on("campaignTick", function(...) {
    scan("campaign")
    if (CYCLE)
        cycle()
    if (REPRO)
        repro()
})
::events.on("battleTick", @(...) scan("battle"))
