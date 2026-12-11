// Dev hook (plan Task 11, 2026-11-23): Native Protectorates end to end on claude_test.sav. Copy to
// script/ss63/dev_hooks.nut; logs PROT lines at error level. Delete the dev_hooks.nut afterwards.
// Bulgaria (realm region "Vidin" = Vidin + Sofia) is a 1-region protectorate.
let S = require("ss63.schools")
let U = require("ss63.util")
local done = false
error("PROT hooks loaded\n")

function say(msg) {
    error($"PROT {msg}\n")
}

function res(prov) {
    let reg = ::stratMap.findRegion(prov)
    if (reg == null)
        return "?"
    local s = ""
    foreach (r in ["school_native", "prot_bulgaria", "prot_serbia", "cw_mil", "region_full", "region_cap", "region_noncap"])
        s += $"{r}={reg.hasHiddenResource(r) ? 1 : 0} "
    return s
}

function give(name, f) {
    let sett = ::game.campaign().settlementByName(name)
    if (sett == null)
        return $"no settlement {name}"
    local ok = false
    try { ok = sett.changeOwner(f, false) } catch (e) { say($"changeOwner {name} threw {e}") }
    return ok
}

function run() {
    let f = U.factionNamed("commonwealth")
    let slave = U.factionNamed("slave")
    say($"offer Vidin=[{", ".join(S.nativeFamilies("Vidin"))}] | offer Rennes(non-protectorate)=[{", ".join(S.nativeFamilies("Rennes"))}] | protectorateOf(Vidin)={S.protectorateOf("Vidin")}")
    say($"give Vidin: {give("Vidin", f)}")
    say($"choose: {S.choose("Vidin", "native", true) ?? "ok"} | school={S.regionSchool("Vidin")}")
    S.applyHidden()
    say($"one province held | full={S.regionFull("Vidin")} | Vidin: {res("Vidin_Province")} | Sofia: {res("Sofia_Province")}")
    say($"give Sofia: {give("Sofia", f)}")
    // next turn start: provinces taken after the choice are established by progress() (not on the choice turn)
    let st = ::persistent.schools
    st.assigned["Vidin"].turn = st.assigned["Vidin"].turn - 1
    st.lastProgressTurn = -1
    S.progress()
    S.applyHidden()
    say($"whole region held + next turn | full={S.regionFull("Vidin")} | Vidin: {res("Vidin_Province")} | Sofia: {res("Sofia_Province")}")
    local inCluster = false
    try {
        foreach (cl in require("ss63.school_boons").clusters())
            if (cl.regions.indexof("Vidin") != null)
                inCluster = true
    } catch (err) { say($"clusters threw {err}") }
    say($"boon cluster contains Vidin: {inCluster}")
    say($"lose Sofia: {give("Sofia", slave)}")
    S.applyHidden()
    say($"after losing Sofia | full={S.regionFull("Vidin")} | Vidin: {res("Vidin_Province")}")
    say($"retake Sofia: {give("Sofia", f)}")
    S.applyHidden()
    say($"after retaking Sofia | full={S.regionFull("Vidin")} | Sofia: {res("Sofia_Province")}")
}

::events.on("campaignTick", function(...) {
    if (done)
        return
    let c = ::game.campaign()
    if (c == null || !c.isOpen)
        return
    done = true
    say("tick reached")
    try { run() } catch (err) { say($"hook threw {err}") }
})
