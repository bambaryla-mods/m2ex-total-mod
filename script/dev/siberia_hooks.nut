// DEV TEST (2026-12-04): the 31 far-east Siberia settlements on the turn-0 world (new campaign / menu world).
// Copy to script/ss63/dev_hooks.nut to run; DELETE after testing.
function say(msg) { error($"ss63.tsib: {msg}\n") }
let WANT = [
    { s = "Mangazeya", owner = "forest", level = 1, units = 3 },
    { s = "Turukhansk", owner = "forest", level = 1, units = 3 },
    { s = "Verkhneimbatsk", owner = "forest", level = 1, units = 3 },
    { s = "Vakh", owner = "forest", level = 1, units = 3 },
    { s = "Narym", owner = "forest", level = 1, units = 4 },
    { s = "Ketsk", owner = "forest", level = 1, units = 3 },
    { s = "Yartsevo", owner = "forest", level = 1, units = 3 },
    { s = "Makovsky", owner = "forest", level = 1, units = 3 },
    { s = "Yeniseysk", owner = "forest", level = 1, units = 4 },
    { s = "Tomsk", owner = "forest", level = 1, units = 4 },
    { s = "Mariinsk", owner = "forest", level = 1, units = 3 },
    { s = "Achinsk", owner = "forest", level = 1, units = 3 },
    { s = "Kolyvan", owner = "forest", level = 1, units = 3 },
    { s = "Barnaul", owner = "undead", level = 1, units = 4 },
    { s = "Kuznetsk", owner = "undead", level = 1, units = 4 },
    { s = "Biysk", owner = "undead", level = 5, units = 10 },
    { s = "Ulala", owner = "undead", level = 1, units = 4 },
    { s = "Katon_Karagay", owner = "undead", level = 1, units = 4 },
    { s = "Kosh_Agach", owner = "undead", level = 1, units = 4 },
    { s = "Zmeinogorsk", owner = "undead", level = 1, units = 4 },
    { s = "Ust_Kamenogorsk", owner = "undead", level = 1, units = 4 },
    { s = "Zaysan", owner = "undead", level = 1, units = 4 },
    { s = "Altay", owner = "undead", level = 1, units = 4 },
    { s = "Chuguchak", owner = "slave", level = 1, units = 4 },
    { s = "Karamay", owner = "slave", level = 1, units = 4 },
    { s = "Manas", owner = "undead", level = 1, units = 4 },
    { s = "Beshbalik", owner = "undead", level = 1, units = 4 },
    { s = "Turpan", owner = "undead", level = 1, units = 4 },
    { s = "Kucha", owner = "undead", level = 1, units = 6 },
    { s = "Karashahr", owner = "undead", level = 1, units = 6 },
    { s = "Cherchen", owner = "undead", level = 1, units = 6 },
    { s = "Ondontian_Folly", owner = "forest", level = 4, units = 16 }
]
local done = false
local ticks = 0
::events.on("campaignTick", function(...) {
    if (done) return
    if (++ticks < 400) return
    done = true
    local bad = 0
    foreach (w in WANT) {
        let s = ::stratMap.findSettlement(w.s)
        if (s == null) { say($"FAIL {w.s}: missing"); bad++; continue }
        let own = s.owner?.name
        let n = s.army != null ? s.army.unitCount : 0
        let ok = own == w.owner
        if (!ok) bad++
        say($"{ok ? "PASS" : "FAIL"} {w.s} owner={own} want={w.owner} level={s.level} units={n} want={w.units}")
    }
    say($"DONE bad={bad}")
})
