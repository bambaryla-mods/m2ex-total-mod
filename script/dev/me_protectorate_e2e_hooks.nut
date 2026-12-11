// Dev hook (ME plan 4b Task 6, 2026-11-25): Middle-earth protectorates end to end on a NEW campaign. Copy to
// script/ss63/dev_hooks.nut; logs MEPROT lines at error level. Delete the dev_hooks.nut afterwards.
// Anorien (realm "Anorien": Anorien, East_Osgiliath, Anorien_Fields, Cair_Andros, West_Osgiliath) = Gondorian protectorate.
let S = require("ss63.schools")
let U = require("ss63.util")
let P = { stage = 0, turn = -1, ticks = 0 }
error("MEPROT hooks loaded\n")

function say(msg) {
    error($"MEPROT {msg}\n")
}

function res(prov) {
    let reg = ::stratMap.findRegion(prov)
    if (reg == null)
        return "?"
    local s = ""
    foreach (r in ["prot_gondor", "prot_lebennin", "school_native", "cw_mil", "region_full", "region_cap", "region_noncap"])
        s += $"{r}={reg.hasHiddenResource(r) ? 1 : 0} "
    return s
}

function give(name, f) {
    let sett = ::game.campaign().settlementByName(name)
    if (sett == null)
        return $"no settlement {name}"
    local ok = false
    try { ok = sett.changeOwner(f, false) } catch (e) { say($"changeOwner {name} threw {e}") }
    // CW recruit lines (Europe's too) carry 'region_religion polish 20': a fresh conquest recruits nothing until the
    // faith spreads, so the test sets it (the gate itself is the existing design)
    if (f?.name == "commonwealth")
        try { sett.setReligion(::game.religionId("polish"), 1.0) } catch (e) { say($"setReligion {name} threw {e}") }
    return ok
}

function describe(t) {
    if (t == null)
        return "null"
    if (typeof t != "table")
        return $"{t}"
    local s = ""
    foreach (k, v in t)
        s = $"{s} {k}={typeof v == "instance" ? $"{v?.name ?? "<instance>"}" : v}"
    return "{" + s + " }"
}

function pool(name) {
    let sett = ::game.campaign().settlementByName(name)
    if (sett == null)
        return $"no settlement {name}"
    local out = []
    for (local i = 0; i < 80; ++i) {
        let opt = sett.recruitmentOption(i)
        if (opt == null)
            break
        out.append(describe(opt))
    }
    for (local j = 0; j < (sett.recruitCapabilityCount ?? 0); ++j)
        out.append("cap:" + describe(sett.recruitCapability(j)))
    local b = []
    try { b.append($"barracks level {sett.buildingOfChain("barracks")?.level} caps {sett.recruitCapabilityCount}") } catch (e) { b.append($"{e}") }
    return $"{name}: [{" | ".join(out)}] buildings [{", ".join(b)}]"
}

function endTurn() {
    try { ::ui.events.clear() } catch (_e) {}
    try { ::ui.endTurn() } catch (e) { say($"endTurn threw {e}") }
}

function stage0() {
    foreach (r in ["Anorien", "South_Ithilien", "Lossarnach", "Anfalas", "Tharbad", "Emyn_Beraid", "Druwaith_Iaur", "Mithlond"])
        say($"offer {r}=[{", ".join(S.nativeFamilies(r))}]")
    let f = U.factionNamed("commonwealth")
    say($"give Anorien: {give("Anorien", f)}")
    say($"choose: {S.choose("Anorien", "native", true) ?? "ok"} | school={S.regionSchool("Anorien")} | protectorateOf={S.protectorateOf("Anorien")}")
    S.applyHidden()
    say($"res capital-only | full={S.regionFull("Anorien")} | Anorien: {res("Anorien_Province")}")
}

function stage1() {
    say($"pool (capital only, turn {::game.campaign().turnNumber}) {pool("Anorien")}")
    let f = U.factionNamed("commonwealth")
    foreach (s in ["East_Osgiliath", "Anorien_Fields", "Cair_Andros", "West_Osgiliath"])
        say($"give {s}: {give(s, f)}")
    let st = ::persistent.schools
    st.assigned["Anorien"].turn = st.assigned["Anorien"].turn - 1
    st.lastProgressTurn = -1
    S.progress()
    S.applyHidden()
    say($"res whole realm | full={S.regionFull("Anorien")} | Anorien: {res("Anorien_Province")} | East_Osgiliath: {res("East_Osgiliath_Province")}")
    local inCluster = false
    try {
        foreach (cl in require("ss63.school_boons").clusters())
            if (cl.regions.indexof("Anorien") != null)
                inCluster = true
    } catch (err) { say($"clusters threw {err}") }
    say($"boon cluster contains Anorien: {inCluster}")
}

function stage2() {
    say($"pool (whole realm, turn {::game.campaign().turnNumber}) {pool("Anorien")}")
    say($"pool (whole realm) {pool("East_Osgiliath")}")
    say("done")
}

::events.on("campaignTick", function(...) {
    let c = ::game.campaign()
    if (c == null || !c.isOpen || P.stage > 2)
        return
    P.ticks++
    if (c.currentFaction?.id != ::game.localFaction()?.id)
        return
    if (P.turn >= 0 && c.turnNumber <= P.turn) {
        if (P.ticks % 200 == 0)
            endTurn()                         // the turn is still ours: popups ate the first end-turn
        return
    }
    try {
        if (P.stage == 0) stage0()
        else if (P.stage == 1) stage1()
        else stage2()
    } catch (err) { say($"stage {P.stage} threw {err}") }
    P.stage++
    P.turn = c.turnNumber
    if (P.stage <= 2)
        endTurn()
})
