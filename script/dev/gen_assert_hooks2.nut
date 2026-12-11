// army.cpp(2702) repro on demand (2026-11-25): a general merged into a stack whose own general's bodyguard is not in
// slot 0. Copy to script/ss63/dev_hooks.nut, start a new campaign, delete after.
let U = require("ss63.util")
let P = { ticks = 0 }
function say(msg) {
    error($"GENTEST {msg}\n")
}
function dump(a) {
    local s = $"{a.faction?.name} at {a.tileX},{a.tileY} leader={a.leader?.record?.fullName} n={a.unitCount}:"
    for (local i = 0; i < a.unitCount; ++i) {
        let u = a.unit(i)
        s += $" [{i}:{u.type.name} men={u.soldiers} gen={u.general?.record?.fullName} merc={u.isMercenary} tGU={u.type.generalUnit} cat={u.type.category}]"
    }
    return s
}
function bgSlot(a) {
    for (local i = 0; i < a.unitCount; ++i)
        if (a.unit(i)?.general != null)
            return i
    return -1
}
function gens(a) {
    local n = 0
    for (local i = 0; i < a.unitCount; ++i)
        if (a.unit(i)?.general != null)
            n++
    return n
}
// the faction's stack led by `name`, and a second single-general field stack small enough to merge into it
function pair(fname, name) {
    let f = U.factionNamed(fname)
    local big = null
    local other = null
    for (local k = 0; k < f.armyCount; ++k) {
        let a = f.army(k)
        if (a == null || a.isNavy || a.leader == null)
            continue
        let nm = a.leader.record?.fullName ?? ""
        if (nm.indexof(name) == 0)
            big = a
    }
    for (local k = 0; k < f.armyCount; ++k) {
        let a = f.army(k)
        if (a == null || a.isNavy || a.leader == null || big == null || a.index == big.index)
            continue
        if (gens(a) == 1 && bgSlot(a) == 0 && a.unitCount + big.unitCount <= 20 && (other == null || a.unitCount < other.unitCount))
            other = a
    }
    return [big, other]
}
function mergeTest(tag, fname, name) {
    let p = pair(fname, name)
    if (p[0] == null || p[1] == null) {
        say($"{tag}: no pair for {fname}/{name}")
        return
    }
    say($"{tag} start: target {dump(p[0])} <- source {dump(p[1])}")
    let r = p[1].mergeInto(p[0], true)
    say($"{tag} end: {r != null ? dump(r) : "null"}")
}
function armyAt(f, x, y) {
    for (local k = 0; k < f.armyCount; ++k) {
        let a = f.army(k)
        if (a != null && a.tileX == x && a.tileY == y)
            return a
    }
    return null
}
let spawned = []
function scriptSpawn(tag, fname, near, units) {
    let f = U.factionNamed(fname)
    let big = pair(fname, near)[0]
    local t = null
    for (local r = 2; r <= 6 && t == null; ++r)
        for (local dx = -r; dx <= r && t == null; ++dx)
            for (local dy = -r; dy <= r && t == null; ++dy) {
                let x = big.tileX + dx
                let y = big.tileY + dy
                let tl = ::stratMap.isInBounds(x, y) ? ::stratMap.tile(x, y) : null
                if (tl != null && tl.isLand && armyAt(f, x, y) == null && spawned.indexof($"{x},{y}") == null && tl?.settlement == null && tl?.character == null && tl?.army == null)
                    t = [x, y]
            }
    spawned.append($"{t[0]},{t[1]}")
    local args = $"\n faction {fname}\n character random_name, named character, age 30, x {t[0]}, y {t[1]}, family\n"
    foreach (u in units)
        args += $" unit {u} exp 1 armour 0 weapon_lvl 0\n"
    args += " end\n"
    local ok = null
    try { ok = ::game.runScriptCommand("spawn_army", args) } catch (e) { ok = $"threw {e}" }
    let a = armyAt(f, t[0], t[1])
    say($"{tag}: runScriptCommand -> {ok}; {a != null ? dump(a) : "no army at the tile"}")
}
// heal 1: re-create the plain units standing in front of the general's bodyguard (they come back at the end)
function healRecreate(a) {
    local guard = 0
    while (bgSlot(a) > 0 && guard++ < 20) {
        let u = a.unit(0)
        let rec = { t = u.type.name, xp = u.experience, al = u.armourLevel, wl = u.weaponLevel, men = u.soldiers }
        u.kill()
        a.createUnit(rec.t, rec.xp, rec.al, rec.wl, rec.men)
    }
}
// heal 2: split the front units off and merge them back
function healSplit(a) {
    let f = a.faction
    let front = []
    for (local i = 0; i < bgSlot(a); ++i)
        front.append(a.unit(i))
    for (local r = 1; r <= 3; ++r)
        for (local dx = -r; dx <= r; ++dx)
            for (local dy = -r; dy <= r; ++dy) {
                let x = a.tileX + dx
                let y = a.tileY + dy
                if (!::stratMap.isInBounds(x, y) || !(::stratMap.tile(x, y)?.isLand ?? false))
                    continue
                local n = null
                try { n = f.splitArmy(front, x, y) } catch (_e) { n = null }
                if (n != null) {
                    say($"healSplit: split to {dump(n)}")
                    let r2 = n.mergeInto(a, true)
                    say($"healSplit: merged back -> {r2 != null ? dump(r2) : "null"}")
                    return
                }
            }
    say("healSplit: no tile")
}
function phaseA() {
    scriptSpawn("S1 merc cavalry first", "gondor", "Camen", ["Gondor Cavalry", "Gondor Spearmen", "Gondor Spearmen"])
    scriptSpawn("S2 infantry first", "gondor", "Camen", ["Gondor Spearmen", "Gondor Cavalry", "Gondor Spearmen"])
    scriptSpawn("S3 merc cavalry alone", "gondor", "Camen", ["Gondor Cavalry"])
    scriptSpawn("S4 non-merc cavalry first", "rohan", "Erkenbrand", ["eorlingas", "militia", "militia"])
    scriptSpawn("S5 merc cavalry first (rohan rider)", "rohan", "Erkenbrand", ["rohan rider", "militia", "militia"])
    let n = pair("norgebor", "Nori")[0]
    healRecreate(n)
    say($"H1 after healRecreate: {dump(n)}")
    let d = pair("dale", "Authari")[0]
    healSplit(d)
    say($"H2 after healSplit: {dump(d)}")
}
function phaseB() {
    mergeTest("E6 (healed by re-create, expect none)", "norgebor", "Nori")
    mergeTest("E7 (healed by split+merge, expect none)", "dale", "Authari")
    mergeTest("E8 (untouched, expect ASSERT)", "arnor", "Curuven")
    say("done")
}
::events.on("campaignTick", function(...) {
    if (::game.campaign() == null || !U.mapUp())
        return
    P.ticks++
    try {
        if (P.ticks == 30)
            phaseA()
        if (P.ticks == 90)
            phaseB()
    }
    catch (e) {
        say($"threw {e}")
    }
})
