// Dev hook (2026-11-25): try the Middle-earth protectorate choice yourself on a NEW campaign.
// On the first map tick the Commonwealth is handed the capital of every Middle-earth protectorate realm the REBELS hold
// (factions' own capitals are left alone), with Polish faith set there so the protectorate's militia can recruit.
// From the next turn the "Schools of the Realm" prompt asks about each realm, one at a time: answer "Keep it native"
// to establish its protectorate. Copy to script/ss63/dev_hooks.nut; delete it when done.
let U = require("ss63.util")
let REALMS = ["Anorien", "Lossarnach", "Anfalas", "Kings_Land", "Tharbad", "Emyn_Beraid", "Dale", "Iron_Hills", "East_Moria",
              "Dorwinion", "Druwaith_Iaur", "High_Pass", "Celebrant", "Elven_Mirkwood", "Lower_Anduin_Vale"]

::events.on("campaignTick", function(...) {
    if (!U.mapUp())
        return
    let st = U.saved("dev_meprot_try", { done = false })
    if (st.done)
        return
    st.done = true
    let cw = U.factionNamed("commonwealth")
    let polish = ::game.religionId("polish")
    foreach (name in REALMS) {
        let s = ::game.campaign().settlementByName(name)
        if (s == null) {
            error($"MEPROT_TRY {name}: no settlement\n")
            continue
        }
        let owner = s.owner?.name ?? "?"
        if (owner != "slave") {
            error($"MEPROT_TRY {name}: held by {owner}, skipped\n")
            continue
        }
        local ok = false
        try { ok = s.changeOwner(cw, false) } catch (e) { error($"MEPROT_TRY {name}: changeOwner threw {e}\n") }
        try { s.setReligion(polish, 1.0) } catch (_e) {}
        error($"MEPROT_TRY {name}: given={ok}\n")
    }
})
