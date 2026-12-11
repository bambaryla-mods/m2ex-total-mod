// Auto-accept the engine's "Bride Presented" offer (event bride_available_for_family_member).
// Uses ui.events.accept - the engine's own accept path, same as the native button; no simulated click.
// Gate on the list's needsInput: ui.events.needsAnswer reads false for this message.
// Scanned from `draw` too, because campaignTick stops while the offer's modal scroll is open.

const MATCH = ["bride", "suitor", "offered_for_marriage"]

local lastCount = -1

function isMarriageOffer(m) {
    let ev = (m?.event ?? "").tolower()
    foreach (s in MATCH)
        if (ev.indexof(s) != null)
            return true
    return false
}

function scan() {
    let n = ::ui.events.count()
    if (n == lastCount)
        return
    lastCount = n
    if (n == 0)
        return
    foreach (m in ::ui.events.list()) {
        if (!m?.needsInput || !isMarriageOffer(m))
            continue
        let ok = ::ui.events.accept(m.id)
        error($"ss63: auto_marriage accept [{m?.event}] -> {ok}\n")
    }
}

local failed = false
function safeScan(...) {
    if (failed)
        return
    try
        scan()
    catch (e) {
        failed = true
        error($"ss63: auto_marriage disabled: {e}\n")
    }
}

::events.on("campaignTick", safeScan)
::events.on("draw", safeScan)
::events.on("unloadCampaign", function(...) { lastCount = -1; failed = false })

return {}
