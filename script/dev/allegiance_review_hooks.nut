// DEV TEST (2026-11-30): final-review fixes (Important 1-5) + every grid type through swapBodyguard.
// Copy to script/ss63/dev_hooks.nut; DELETE after testing. Logs "ss63.allgt: PASS|FAIL|SKIP ...", then "DONE".
let A = require("ss63.allegiance")
let L = require("ss63.bodyguard_lines")
let Lr = require("ss63.lairs")
let Sc = require("ss63.scars")
let SV = require("ss63.service")

function say(msg) {
    error($"ss63.allgt: {msg}\n")
}
function check(ok, name, detail = "") {
    say($"{ok ? "PASS" : "FAIL"} {name} {detail}")
}
function label(rec) {
    return require("ss63.labels").ensureLabel(rec)
}
function spawn() {
    let f = ::game.localFaction()
    let a = require("ss63.spawn").spawnNear(f, f.capital.tileX, f.capital.tileY, "Volunteer Infantry BG",
        { type = ::Enum.CharacterType.namedCharacter, family = false, age = 30, radius = 5 })
    return a?.leader
}

let T = { n = 0, step = 0 }

function part1() {
    // F4: a legacy Native_Schooling L2 general swears Apostate cleanly
    let g = spawn()
    g.record.addTrait("Native_Schooling", 2)
    let err = A.swear(g.record, "oathkeepers")
    check(err == null && A.allegianceOf(g.record) == "Apostate" && (g.record.traitLevel("Native_Schooling") ?? 0) == 0,
        "F4.legacy_swears", $"err={err} allegiance={A.allegianceOf(g.record)} native={g.record.traitLevel("Native_Schooling")}")
    // every grid type through the real swap (lock bypassed: the swap itself)
    let g2 = spawn()
    let types = {}
    foreach (k, l in L.lines)
        foreach (row in l.cells)
            foreach (t in row)
                if (t != null)
                    types[t] <- true
    local bad = []
    local n = 0
    foreach (t, _v in types) {
        n++
        let e = A.swapBodyguard(g2, t)
        if (e != null)
            bad.append($"{t}: {e}")
    }
    check(bad.len() == 0, "swap.every_grid_type", $"{n} types, {bad.len()} refused: {", ".join(bad.slice(0, bad.len() < 6 ? bad.len() : 6))}")
    // F1: a re-run of migration touches only the saved swap list
    let st = ::persistent.allegiance
    let x = spawn()
    let y = spawn()
    A.swapBodyguard(x, "bord spe")
    A.swapBodyguard(y, "bord spe")
    st.migrated = false
    st.toSwap <- { [label(x.record)] = true }
    A.migrate()
    T.x <- x
    T.y <- y
    // F2: an AI tears the lair down; we take the ruin afterwards: no re-plant
    local ruin = null
    foreach (name, p in ::persistent.scars.prov)
        if (p.ruin != null) {
            ruin = name
            break
        }
    if (ruin == null) {
        say("SKIP F2/F3 (no ruin)")
        return
    }
    let s = ::stratMap.findRegion(ruin).settlement
    local ai = null
    let camp = ::game.campaign()
    for (local i = 0; i < 60; ++i) {
        let f = camp.factionByOrder(i)
        if (f != null && f.id != ::game.localFactionId() && !Lr.isEvil(f) && f.name != "slave" && f.settlementCount > 0) {
            ai = f
            break
        }
    }
    s.changeOwner(ai, true)
    if (Lr.lairOf(s) == null)
        s.createBuilding("ossuary")
    let p = ::persistent.scars.prov[ruin]
    p.lairLevel <- Lr.lairOf(s)
    p.lairCleared <- false
    let nb = @(_n) []
    let shown = @(q) q.name
    Lr.tick(::persistent.scars, nb, shown)
    check(Lr.lairOf(s) == null && (p?.lairCleared ?? false), "F2.ai_tears_down", $"{ai?.name} lair {Lr.lairOf(s)} cleared {p?.lairCleared}")
    s.changeOwner(::game.localFaction(), true)
    Lr.tick(::persistent.scars, nb, shown)
    check(Lr.lairOf(s) == null, "F2.no_replant_after_ai", $"lair {Lr.lairOf(s)}")
    // F3: a lair still owed - demolish + resettle in the same turn is refused; the re-plant keeps the curse this tick
    s.createBuilding("ossuary")
    p.lairLevel <- "ossuary"
    p.lairCleared <- false
    s.destroyBuilding("dark_lair", false)
    let rerr = Sc.resettle(s, ::game.localFaction())
    check(rerr != null, "F3.resettle_refused", $"{rerr}")
    let held0 = p?.lairHeld ?? 0
    s.turmoil = 0
    Lr.tick(::persistent.scars, nb, shown)
    check(Lr.lairOf(s) != null && (p?.lairHeld ?? 0) == held0 + 1 && (s.turmoil ?? 0) >= 4, "F3.replant_keeps_curse",
        $"lair {Lr.lairOf(s)} held {held0}->{p?.lairHeld} turmoil {s.turmoil}")
}

function part2() {
    let st = ::persistent.allegiance
    check(T.x.bodyguard?.type?.name == A.DEFAULT_BG, "F1.listed_swapped", $"{T.x.bodyguard?.type?.name}")
    check(T.y.bodyguard?.type?.name == "bord spe", "F1.others_untouched", $"{T.y.bodyguard?.type?.name}")
    check(st.migrated == true && st.toSwap.len() == 0, "F1.migrated_after", $"{st.migrated} {st.toSwap.len()}")
    // F5: captains are not new generals
    local caps = 0
    foreach (g in SV.generals())
        if (g.ch.bodyguard == null)
            caps++
    let before = A.popupSeq()
    foreach (g in SV.generals())
        if (g.ch.bodyguard == null)
            ::persistent.allegiance.known.$rawdelete(require("ss63.labels").ensureLabel(g.rec))
    A.detect()
    if (caps > 0)
        check(A.popupSeq() == before, "F5.captain_no_popup", $"{caps} captains")
    else
        say("SKIP F5 (no captain on the map)")
}

::events.on("campaignTick", function(...) {
    if (::game.localFaction() == null || !(::persistent?.allegiance?.migrated ?? false) && T.step == 0)
        return
    T.n++
    try {
        if (T.step == 0 && T.n >= 300) {
            T.step = 1
            T.n = 0
            part1()
        }
        else if (T.step == 1 && T.n >= 200) {
            T.step = 2
            part2()
            say("DONE")
        }
    }
    catch (e) {
        say($"FAIL exception: {e}")
        say("DONE")
        T.step = 9
    }
})
