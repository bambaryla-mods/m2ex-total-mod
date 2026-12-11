// DEV TEST (2026-11-22) for Officers' Commissions (Task 3 of 2026-11-22-sejm-prices-generals-watchtowers-plan.md).
// To run: copy to script/ss63/dev_hooks.nut, launch with autoload_test.lua, delete the copy. Logs OFFTEST: lines.
function say(msg) {
    error($"OFFTEST: {msg}\n")
}

let U = require("ss63.util")
local done = false
local fails = 0

function check(name, ok, detail = "") {
    if (ok)
        say($"PASS {name}")
    else {
        fails++
        say($"FAIL {name} {detail}")
    }
}

function myTurnReady() {
    let c = ::game.campaign()
    return c != null && U.mapUp() && c.currentFaction?.id == ::game.localFaction()?.id && ::ui.canEndTurn()
}

function leaders(f) {
    let out = {}
    for (local a = 0; a < f.armyCount; ++a) {
        let ar = f.army(a)
        if (ar?.leader != null)
            out[ar.leader.record.label] <- ar
    }
    return out
}

function run() {
    let S = require("ss63.sejm")
    let D = require("ss63.sejm_data")
    let Sc = require("ss63.schools")
    let f = U.factionNamed("commonwealth")
    let sch = ::persistent.schools.prov
    let savedProv = clone sch
    // two towns: capital Burgher, second Polonus; nothing else established
    let A = f.capital
    local B = null
    for (local i = 0; i < f.settlementCount; ++i)
        if (f.settlement(i).name != A.name)
            B = f.settlement(i)
    foreach (k in sch.keys())
        sch.$rawdelete(k)
    sch[::stratMap.region(A.regionId).name] <- { s = "burgher", done = true }
    sch[::stratMap.region(B.regionId).name] <- { s = "polonus", done = true }
    Sc.applyHidden()

    check("officers_boon", S.boonOf("generals")?.title == "Officers' Commissions" && S.boonOf("generals").sizeText(3) == "6 officers")
    check("officers_traits_data", ["polonus", "britonus", "romanus", "burgher", "native"].reduce(@(ok, s) ok && (D.officerTraits?[s]?.len() ?? 0) >= 2, true))

    // size 1 / 2 / 3 with the done tiebreak: polonus and burgher have 1 province each, the others 0
    let s1 = S.officerSchools("burgher", { burgher = 3, polonus = 2, romanus = 2, britonus = 1 }, 1)
    check("officers_size1", s1.len() == 2 && s1[0] == "burgher" && s1[1] == "burgher", $"{s1}")
    let s2 = S.officerSchools("burgher", { burgher = 3, polonus = 2, romanus = 2, britonus = 1 }, 2)
    say("size 2: " + ", ".join(s2))
    // polonus is ranked 2nd (tie with romanus broken by done 1 > 0), romanus 3rd but has no province -> winner
    check("officers_schools", s2.len() == 4 && s2[0] == "burgher" && s2[1] == "burgher" && s2[2] == "polonus" && s2[3] == "burgher", $"{s2}")
    let s3 = S.officerSchools("burgher", { burgher = 3 }, 3)
    say("size 3: " + ", ".join(s3))
    check("officers_size3", s3.len() == 6 && s3.filter(@(x) x == "polonus").len() == 1 && s3.filter(@(x) x == "burgher").len() == 5, $"{s3}")
    let sf = S.officerSchools("polonus", { polonus = 2 }, 3)
    check("officers_fallback", sf.len() == 6 && sf.filter(@(x) x == "polonus").len() == 5 && sf.filter(@(x) x == "burgher").len() == 1, $"{sf}")

    // spawn two Polonus officers
    let before = leaders(f)
    let made = S.raiseOfficers(f, ["polonus", "polonus"])
    let after = leaders(f)
    let fresh = []
    foreach (lbl, ar in after)
        if (!(lbl in before))
            fresh.append(ar)
    check("officers_spawn_count", made.len() == 2 && fresh.len() == 2, $"made={made.len()} fresh={fresh.len()}")
    local traitsOk = true, ageOk = true, famOk = true, unitsOk = true, namedOk = true, distinctOk = true
    let detail = []
    foreach (ar in fresh) {
        let rec = ar.leader.record
        local have = []
        foreach (t in D.officerTraits.polonus)
            if ((rec.traitLevel(t) ?? 0) >= 1)
                have.append(t)
        if (have.len() < 2) traitsOk = false
        if (rec.age < 25 || rec.age > 35) ageOk = false
        if (rec.isFamilyMember) famOk = false
        if (ar.unitCount != 1 || ar.unit(0)?.type?.name != "Volunteer Infantry BG") unitsOk = false
        if ((rec.displayName ?? "") == "") namedOk = false
        detail.append($"{rec.displayName} age {rec.age} traits {have} school {require("ss63.cw_generals").schoolOf(rec)}")
    }
    say("officers: " + " | ".join(detail))
    check("officers_traits", traitsOk)
    check("officers_age", ageOk)
    check("officers_not_family", famOk)
    check("officers_alone", unitsOk, fresh.map(@(a) a.unit(0)?.type?.name).reduce(@(a, b) $"{a},{b}", ""))
    check("officers_named", namedOk)
    foreach (ar in fresh)
        ar.leader.kill()

    // grant() through the boon: size 1 -> 2 officers (whenSafe may defer; check on a later tick)
    foreach (k in sch.keys())
        sch.$rawdelete(k)
    foreach (k, v in savedProv)
        sch[k] <- v
    Sc.applyHidden()
    say($"=== DONE fails={fails}")
}

::events.on("campaignTick", function(...) {
    if (done || !myTurnReady())
        return
    done = true
    try {
        run()
    }
    catch (e) {
        say($"ERROR {e}")
        say($"=== DONE fails=error")
    }
})
