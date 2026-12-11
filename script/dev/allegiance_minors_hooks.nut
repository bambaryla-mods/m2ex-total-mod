// DEV TEST (2026-11-30): the review's minor findings, one case each. Copy to script/ss63/dev_hooks.nut; DELETE after.
// Logs "ss63.allgt: PASS|FAIL|SKIP <case> <detail>", then "DONE".
let A = require("ss63.allegiance")
let F = require("ss63.freeze")
let Lr = require("ss63.lairs")
let AS = require("ss63.army_sort")
let SV = require("ss63.service")

function say(msg) {
    error($"ss63.allgt: {msg}\n")
}
function check(ok, name, detail = "") {
    say($"{ok ? "PASS" : "FAIL"} {name} {detail}")
}
function guard(name, fn) {
    try { fn() } catch (e) { say($"FAIL {name} exception: {e}") }
}
function cw() {
    return ::game.localFaction()
}
function spawn() {
    let f = cw()
    return require("ss63.spawn").spawnNear(f, f.capital.tileX, f.capital.tileY, "Volunteer Infantry BG",
        { type = ::Enum.CharacterType.namedCharacter, family = false, age = 30, radius = 5 })?.leader
}
function aiFaction() {
    let camp = ::game.campaign()
    for (local i = 0; i < 60; ++i) {
        let f = camp.factionByOrder(i)
        if (f != null && f.id != ::game.localFactionId() && !Lr.isEvil(f) && f.name != "slave" && f.settlementCount > 0)
            return f
    }
    return null
}
function aRuin() {
    foreach (name, p in ::persistent.scars.prov)
        if (p.ruin != null)
            return name
    return null
}
let nb = @(_n) []
let shown = @(q) q.name

function run() {
    let f = cw()
    // M1: an heir sworn Apostate may not hold a lordship
    guard("M1", function() {
        let g = spawn()
        A.swear(g.record, "santiago")
        g.record.isFamilyMember = true
        let old = f.heir
        f.heir = g.record
        check(require("ss63.region_titles").mayHold(g.record) == false, "M1.royal_apostate_no_lordship", $"heir={g.record.isHeir()}")
        f.heir = old
    })
    // M2: a general's hold in a fort freezes only his own pool (fort built by script for the test)
    guard("M2", function() {
        let g = spawn()
        g.bodyguard.army.createUnit("bord spe", 0, 0, 0, -1)
        g.bodyguard.army.createUnit("bord spe", 0, 0, 0, -1)
        let fo = g.createFort()
        let army = g.bodyguard?.army
        if (fo == null || army?.inFort() == null) {
            say($"SKIP M2 (fort {fo != null}, army in fort {army?.inFort() != null})")
            return
        }
        local other = null
        for (local k = 0; k < army.unitCount; ++k)
            if (army.unit(k)?.general == null)
                other = army.unit(k)
        let mp0 = other.movePoints
        F.hold($"char:{require("ss63.labels").ensureLabel(g.record)}", 1)
        check(other.movePoints == mp0 && g.movementPoints == 0, "M2.fort_only_his_pool", $"unit {mp0} -> {other.movePoints}, general {g.movementPoints}")
    })
    // M4a: a sett: hold ends when the town changes hands
    guard("M4a", function() {
        local s = null
        for (local i = 0; i < f.settlementCount; ++i) {
            let x = f.settlement(i)
            if (x != null && x != f.capital && x.army?.leader == null)
                s = x
        }
        if (s == null) {
            say("SKIP M4a (no empty town)")
            return
        }
        let prov = ::stratMap.region(s.regionId).name
        F.hold($"sett:{prov}", 3)
        s.changeOwner(aiFaction(), true)
        F.tick()
        check(F.left($"sett:{prov}") == 0, "M4a.hold_ends_on_capture", $"{F.left($"sett:{prov}")}")
    })
    // M4b + M6: a rebel-held ruin records its lair; an AI capture resets a running clearing
    guard("M4b_M6", function() {
        let ruin = aRuin()
        if (ruin == null) {
            say("SKIP M4b/M6 (no ruin)")
            return
        }
        let s = ::stratMap.findRegion(ruin).settlement
        let p = ::persistent.scars.prov[ruin]
        let slave = ::game.campaign().factionByName("slave")
        s.changeOwner(slave, true)
        if (Lr.lairOf(s) == null)
            s.createBuilding("ossuary")
        p.lairLevel <- null
        Lr.tick(::persistent.scars, nb, shown)
        check(p?.lairLevel == Lr.lairOf(s) && p?.lairLevel != null, "M6.rebel_lair_recorded", $"{p?.lairLevel}")
        p.lairClear <- { started = 0, done = 1 }
        s.changeOwner(aiFaction(), true)
        Lr.tick(::persistent.scars, nb, shown)
        check(p?.lairClear == null, "M4b.clearing_reset_on_capture", $"{p?.lairClear}")
    })
    // M5: a multi-school record keeps its HIGHEST school through the migration
    guard("M5", function() {
        let g = spawn()
        g.record.addTrait("Burger_Schooling", 3)
        g.record.addTrait("Polonus_Schooling", 1)
        let st = ::persistent.allegiance
        st.migrated = false
        if ("toSwap" in st)
            st.$rawdelete("toSwap")
        A.migrate()
        check(A.allegianceOf(g.record) == "Burgensis" && (g.record.traitLevel("Polonus_Schooling") ?? 0) == 0
            && (g.record.traitLevel("Burger_Schooling") ?? 0) == 1, "M5.highest_school_wins",
            $"{A.allegianceOf(g.record)} pol={g.record.traitLevel("Polonus_Schooling")} bur={g.record.traitLevel("Burger_Schooling")}")
    })
    // M7: prune drops dead labels from 'known'
    guard("M7", function() {
        ::persistent.allegiance.known["ss63_no_such_label"] <- true
        A.prune()
        check(!("ss63_no_such_label" in ::persistent.allegiance.known), "M7.known_pruned")
    })
    // M8: unknown types go to the end of the melee block; fleets are not sorted
    guard("M8a", function() {
        let D = require("ss63.army_sort_data")
        let r = AS.rankOf({ type = { name = "__no_such_type__" } })
        check(r > D.cats.indexof("twohand") && r < D.cats.indexof("archer"), "M8a.unknown_end_of_melee", $"{r}")
    })
    guard("M8b", function() {
        local navy = null
        for (local i = 0; i < f.armyCount; ++i)
            if (f.army(i)?.isNavy == true)
                navy = f.army(i)
        if (navy == null) {
            say("SKIP M8b (no fleet)")
            return
        }
        check(AS.sortArmy(navy) == false, "M8b.fleet_not_sorted")
    })
}

local n = 0
::events.on("campaignTick", function(...) {
    if (::game.localFaction() == null || !(::persistent?.allegiance?.migrated ?? false) && n == 0)
        return
    n++
    if (n == 300) {
        run()
        say("DONE")
    }
})
