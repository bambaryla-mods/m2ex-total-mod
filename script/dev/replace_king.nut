// DEV one-off (2026-11-20): replace a Commonwealth king who was crowned as a captain-general (the Election Sejm spawned
// him with CharacterType.general before the fix) with a real family member: same names, script label, age, traits,
// ancillaries, kills, bodyguard type/experience/upgrades/men/name and the rest of his stack. Then he is crowned and the
// captain is removed.
// Run in game from the console, on the campaign map:   script_run mods/SS6.3/script/dev/replace_king.nut
// Results go to system.log.txt as "ss63.replace_king: ...". Run it ONCE: it replaces whoever is king.

let { abs, max } = require("math")

const CW = "commonwealth"
// reigns.nut's school bodyguards (people = the school's trait), for a king who has no unit of his own
let BODYGUARD = { Polonus = "Polish Swordsmen of Empire", Romanus = "Roman Swordsmen of Empire", Britonus = "British Swordsmen of Empire",
    Burgensis = "Swordsmen of Empire", Nativus = "European Sword Militia" }

function say(msg) {
    println($"ss63.replace_king: {msg}")
    error($"ss63.replace_king: {msg}\n")
}

function personal(rec) {
    let first = rec?.displayFirstName ?? ""
    let last = rec?.displayLastName ?? ""
    return last == "" ? first : (first == "" ? last : $"{first} {last}")
}

function same(a, b) {
    return a != null && b != null && a.index == b.index && a.generation == b.generation
}

function run() {
    let U = require("ss63.util")
    let f = U.factionNamed(CW)
    let old = f?.leader
    let oldCh = old?.character
    if (f == null || old == null) {
        say("the Commonwealth has no king - nothing done")
        return
    }
    if (oldCh == null)
        say("the king has no character on the map: the new one is raised at the capital")
    let bg = oldCh?.bodyguard
    let town = oldCh != null ? oldCh.settlement : f.capital
    let oldArmy = oldCh?.army
    // a captain has no bodyguard: in the field the unit he leads is his (the first card); in a town he has none
    let own = bg ?? ((town == null && oldArmy != null && oldArmy.unitCount > 0) ? oldArmy.unit(0) : null)
    say($"king {personal(old)} ({old.label}): type '{oldCh?.typeName}', level {old.level}, family {old.isFamilyMember}, title '{oldCh?.title}', bodyguard {bg?.type?.name}, own unit {own?.type?.name}, in town {town?.name}, army units {oldArmy?.unitCount}, at {oldCh?.x},{oldCh?.y}")

    // --- snapshot ----------------------------------------------------------------------------------------------------
    let lab = require("ss63.labels").ensureLabel(old)
    local school = null
    try { school = require("ss63.schools").pupilOf(old) } catch (_e) {}
    let people = school != null ? (require("ss63.schools").SCHOOLS?[school]?.trait ?? "") : ""
    let snap = {
        short = old.shortName ?? "", last = old.lastName ?? "", age = old.age ?? 40, kills = old.kills ?? 0,
        unit = own?.type?.name ?? BODYGUARD?[people] ?? "European Sword Militia",
        xp = own?.experience ?? 0, wl = own?.weaponLevel ?? 0, al = own?.armourLevel ?? 0,
        men = own != null ? (own.soldiers ?? -1) : -1, uname = own?.name ?? "",
        x = town?.tileX ?? oldCh?.x, y = town?.tileY ?? oldCh?.y, traits = [], ancs = []
    }
    for (local t = old.firstTrait(); t != null && t.valid; t = t.next)
        snap.traits.append([t.name, t.level])
    for (local i = 0; i < (old.ancillaryCount ?? 0); ++i) {
        let a = old.getAncillary(i)
        if (a != null)
            snap.ancs.append(a.name)
    }
    say($"snapshot: {snap.short} {snap.last}, age {snap.age}, {snap.traits.len()} traits, {snap.ancs.len()} ancillaries, bodyguard {snap.unit} xp {snap.xp} ({snap.men} men)")

    // --- spawn the new man under the same label (free it on the captain first: spawnArmy ignores a taken label) -----
    old.label = $"{lab}_captain"
    // spawnArmy directly: the running game may still hold the old spawn.nut, which always made a captain
    let unitIndex = ::units.indexOf(snap.unit)
    local army = null
    for (local r = 0; r <= 4 && army == null && unitIndex >= 0; ++r)
        for (local dx = -r; dx <= r && army == null; ++dx)
            for (local dy = -r; dy <= r && army == null; ++dy) {
                if (max(abs(dx), abs(dy)) != r)
                    continue
                let x = snap.x + dx, y = snap.y + dy
                if (!::stratMap.isInBounds(x, y) || !(::stratMap.tile(x, y)?.isLand ?? false))
                    continue
                foreach (sub in [-1, 31]) {
                    try {
                        army = f.spawnArmy(snap.short, snap.last, ::Enum.CharacterType.namedCharacter, lab, "", x, y,
                            snap.age, true, sub, unitIndex, snap.xp, snap.wl, snap.al, snap.men)
                    }
                    catch (_e) {}
                    if (army != null)
                        break
                }
            }
    if (unitIndex < 0)
        say($"no unit type '{snap.unit}'")
    if (army == null) {
        old.label = lab
        say("could not spawn the new king next to the old one - nothing changed")
        return
    }
    let rec = army.leader.record
    let ch = army.leader
    if ((rec.label ?? "") != lab)
        rec.label = lab
    rec.isFamilyMember = true
    say($"spawned {personal(rec)} at {army.tileX},{army.tileY}: type '{ch.typeName}', level {rec.level}, family {rec.isFamilyMember}, label {rec.label}")

    // --- traits: drop the random birth ones, copy his own -------------------------------------------------------------
    let fresh = []
    for (local t = rec.firstTrait(); t != null && t.valid; t = t.next)
        fresh.append(t.name)
    foreach (n in fresh)
        try { rec.removeTrait(n) } catch (_e) {}
    local tOk = 0
    foreach (t in snap.traits)
        try { if (rec.addTrait(t[0], t[1])) tOk++ } catch (_e) {}
    say($"traits: removed {fresh.len()} birth traits, copied {tOk}/{snap.traits.len()}")

    // --- ancillaries: take them off the captain (unique ones can only have one holder), then give them over --------
    for (local i = (rec.ancillaryCount ?? 0) - 1; i >= 0; --i)
        try { rec.removeAncillary(rec.getAncillary(i)) } catch (_e) {}
    for (local i = (old.ancillaryCount ?? 0) - 1; i >= 0; --i)
        try { old.removeAncillary(old.getAncillary(i)) } catch (_e) {}
    local aOk = 0
    foreach (n in snap.ancs)
        try { if (rec.addAncillary(n)) aOk++ } catch (_e) {}
    say($"ancillaries: copied {aOk}/{snap.ancs.len()}")
    try { rec.kills = snap.kills } catch (_e) {}
    try { if (snap.uname != "") ch.bodyguard.name = snap.uname } catch (_e) {}

    // --- crown him (same label as the reign, so reigns.nut does not read it as a succession) ---------------------------
    local ok = false
    try { ok = f.setLeader(rec, true) } catch (e) { say($"setLeader threw: {e}") }
    if (!ok) {
        say("setLeader refused - the new man stays as a family general, the captain is still king (labels swapped back)")
        rec.label = $"{lab}_new"
        old.label = lab
        return
    }
    try { old.status = old.status & ~1 } catch (e) { say($"clearing the captain's leader bit failed: {e}") }
    try { old.isFamilyMember = false } catch (_e) {}

    // --- the rest of his field stack goes over to him (a town garrison stays where it is) -------------------------------
    if (town == null && oldArmy != null) {
        local moved = 0, left = 0
        for (local i = oldArmy.unitCount - 1; i >= 0; --i) {
            let u = oldArmy.unit(i)
            if (u == null || same(u, own) || u.general != null)
                continue
            if (army.unitCount >= 20) {
                left++
                continue
            }
            try { u.army = army; moved++ } catch (e) { left++; say($"moving {u.type?.name} failed: {e}") }
        }
        say($"moved {moved} units over, {left} left behind (stack full or refused)")
    }

    // --- remove the captain and the unit the new bodyguard replaces (no obituary row: annals only writes men) -------
    try { old.isMale = false } catch (_e) {}
    if (own != null) {
        try { own.kill() } catch (e) { say($"old unit kill threw: {e}") }
    }
    if (oldCh == null) {
        try { old.isAlive = false } catch (_e) {}   // an off-map record: no character to kill, just retire the record
        say("the old king had no character on the map; his record is marked dead")
    }
    else {
        local gone = oldCh.markedForDeath ?? false
        if (!gone && (oldCh.valid ?? false)) {
            try { oldCh.kill(); gone = true } catch (e) { say($"character kill threw: {e}") }
        }
        say(gone || !(oldCh.valid ?? false) ? "the captain is removed" : "could NOT remove the captain")
    }

    try { require("ss63.realm_titles").applyAll() } catch (_e) {}
    try { ::game.camera.jumpTo(army.tileX, army.tileY) } catch (_e) {}
    say($"done: {personal(rec)} is king ('{ch.title}'). Save, then reload once so the engine rebuilds his name and title.")
}

try {
    run()
}
catch (e) {
    say($"failed: {e}")
}
