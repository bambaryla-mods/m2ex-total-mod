// DEV: dump the player's capital's recruitment pool data to the log, to find where the native card's
// "available" number lives. Run from the console:  script_run mods/SS6.3/script/dev/dump_recruit_pools.nut

function say(msg) {
    println($"ss63.dev: {msg}")
    error($"ss63.dev: {msg}\n") // visible at SS6.3's error-only log level too
}

function describe(t) {
    if (t == null)
        return "null"
    if (typeof t != "table")
        return $"{t}"
    local s = ""
    foreach (k, v in t)
        s = $"{s} {k}={typeof v == "instance" ? $"{v?.name ?? "<instance>"}#{v?.index}" : v}"
    return s
}

let sett = ::game.localFaction()?.capital
if (sett == null) {
    say("no capital")
    return
}
say($"{sett.name}: recruitPoolCount={sett.recruitPoolCount} recruitCapabilityCount={sett.recruitCapabilityCount} recruitPoolFrozen={sett.recruitPoolFrozen}")
for (local j = 0; j < 4; ++j)
    say($"recruitPool({j}):{describe(sett.recruitPool(j))}")
for (local j = 0; j < 6; ++j)
    say($"recruitCapability({j}):{describe(sett.recruitCapability(j))}")
say($"recruitmentOption(0):{describe(sett.recruitmentOption(0))}")
say($"recruitmentOptions():{describe(sett.recruitmentOptions())}")
