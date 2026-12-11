// DEV LIVE TEST (2026-12-03) for the dominion ranks wired into realm_titles.nut (plan
// docs/superpowers/plans/2026-12-02-realm-dominions.md, Task 4). THROWAWAY SAVE ONLY: provinces really change hands.
// To run: copy to script/ss63/dev_hooks.nut, launch with autoload_test.lua, read "DOMLIVE" lines, delete the copy.
//   A  one simulated turn start, then: rank = base ladder + fully held dominions, a `won` field, the leader's crown
//   B  grant every Francja province: promoted on the 5th simulated turn start (not the 4th), dominus crown, purse, letter
//   C  hand one Francja province back: demoted on the 15th (not the 14th), base crown again
//   D  grant the Nadkrol lands + all of Slowianszczyzna: Cesarz title, caesar crown, Cesarstwo name, culmination letter
//      (sent even when the turn's letter limit is full)
//   E  lose an Intermare-only province and win Kaukaz the same turn (same rank): the old title stays 15 turns (review #1)
//   F  win Hellada, 4 turns later Dunland: promoted to +2 on the 5th turn, the count is not restarted (review #2)
let U = require("ss63.util")
let R = require("ss63.realm_data")
let RT = require("ss63.realm_titles")
let DOM = require("ss63.dominions")

let CW_CROWNS = ["duke", "grandduke", "king", "union", "union2", "grand", "intermare"]

function say(msg) {
    error($"DOMLIVE {msg}\n")
}

function J(arr) {
    local out = ""
    foreach (i, x in arr)
        out += (i > 0 ? ", " : "") + x
    return out
}

function E() {
    return ::persistent?.realms?.commonwealth
}

function count(t) {
    local n = 0
    foreach (k, v in t)
        n++
    return n
}

function allIn(owned, ids) {
    if (ids == null || ids.len() == 0)
        return false
    foreach (p in ids)
        if (!(p in owned))
            return false
    return true
}

// the base ladder, re-derived here from realm_data (realm_titles.commonwealth before the dominions)
function baseRank(owned) {
    let cs = R.coreSets.commonwealth
    if (!allIn(owned, R.cores.commonwealth))
        return count(owned) >= 10 ? 1 : 0
    local sets = 0
    foreach (s in ["lithuania", "ruthenia", "hungary"])
        if (allIn(owned, cs[s]))
            sets++
    if (sets == 0)
        return 2
    if (sets == 3)
        return allIn(owned, cs.intermare) ? 6 : 5
    return sets == 1 ? 3 : 4
}

function heldDominions(owned) {
    local n = 0
    foreach (id, d in R.dominions)
        if (allIn(owned, d.provinces))
            n++
    return n
}

function wantRank(f) {
    let owned = U.ownedProvinces(f)
    return baseRank(owned) + heldDominions(owned)
}

function crownName(e) {
    return "cw_crown_" + (e?.crown ?? CW_CROWNS[e.rank > 6 ? 6 : e.rank])
}

function leaderHas(f, name) {
    let l = f.leader
    return l != null && l.hasAncillary(name)
}

function show(tag) {
    let e = E()
    say($"{tag}: rank {e?.rank} won [{J(e?.won ?? [])}] crown {e?.crown} culm [{J(e?.culm ?? [])}] pending {e?.pending} x{e?.turns}")
    say($"{tag}: title '{e?.title}' name '{e?.name}' purse +{e?.appliedBonus} of {e?.basePurse}")
}

local pass = 0, fail = 0
function check(name, ok, got = "") {
    if (ok) {
        pass++
        say($"{name} PASS")
    }
    else {
        fail++
        say($"{name} FAIL {got}")
    }
}

// review #3: the chronicle keeps the base rank and crown; regiment names use the ruler's title in the genitive
function rulerCheck(name, want) {
    try {
        let CH = require("ss63.chronicle")
        CH.update()
        let rl = CH.rulers()
        let ru = rl.len() > 0 ? rl[rl.len() - 1] : null
        let got = ru != null ? require("ss63.unit_names").rulerGenitive(ru) : null
        check(name, got == want, $"{got} (rank {ru?.rank} base {ru?.baseRank} crown {ru?.crown})")
    }
    catch (err) {
        check(name, false, $"error {err}")
    }
}

function letterSeen(key) {
    return ::persistent?.letters?.annaled?[key] != null
}

// give every listed province to `to`; returns { province = previous owner name }
function grant(provs, to) {
    let prev = {}
    foreach (p in provs) {
        let r = ::stratMap.findRegion(p)
        if (r == null || r.settlement == null) {
            say($"no region {p}")
            continue
        }
        let owner = r.faction?.name
        if (owner == to.name)
            continue
        prev[p] <- owner
        r.settlement.changeOwner(to, true)
    }
    return prev
}

function turns(f, n) {
    for (local i = 0; i < n; ++i)
        RT.onTurnStart(f)
}

function phaseA(f) {
    RT.onTurnStart(f)
    show("A")
    let e = E()
    if (e == null)
        return "no realms entry"
    if (!("won" in e))
        return "no won field"
    let want = wantRank(f)
    let t = RT.evaluate(f)
    if (t.rank != want)
        return $"evaluate rank {t.rank} != base+dominions {want}"
    if (e.pending == -1 && e.rank != want)
        return $"stored rank {e.rank} != {want}"
    if (!leaderHas(f, crownName(e)))
        return $"leader lacks {crownName(e)}"
    return null
}

function phaseB(f) {
    let LW = require("ss63.letters_world")
    LW.scan()                       // baseline the rank scan at the current rank
    let r0 = E().rank
    let prev = grant(R.dominions.francja.provinces, f)
    let want = wantRank(f)
    say($"B: granted {count(prev)} Francja provinces, rank {r0} -> target {want}")
    turns(f, 4)
    check("B_not_yet_after_4", E().rank == r0, $"rank {E().rank}")
    turns(f, 1)
    show("B")
    let e = E()
    check("B_promoted_on_5", e.rank == want && want > r0, $"rank {e.rank} want {want}")
    check("B_won_francja", (e?.won ?? []).indexof("francja") != null, J(e?.won ?? []))
    check("B_crown_dominus", e.crown == "dominus" && leaderHas(f, "cw_crown_dominus"), $"{e.crown}")
    check("B_title_pan", e.title.indexof("Pan Francji") != null, e.title)
    check("B_held_text", e.held.indexof(R.dominions.francja.name) != null, e.held)
    let pct = DOM.pursePct(e.rank, R.purseTiers)
    check("B_purse", e.appliedBonus == e.basePurse * pct / 100, $"{e.appliedBonus} vs {e.basePurse}*{pct}%")
    LW.scan()
    check("B_rank_letter", letterSeen($"rank:commonwealth:{e.rank}"), "no annal row")
    try {
        // review #4: the letter's crowns name Francja once, as "Pan Francji", and not again as "<word> of <eldar stem>"
        let sov = LW.sovereignTitles(f, "commonwealth", e, "commonwealth")
        let list = sov?.list ?? ""
        let stem = R.rulesets?.eldar?.stem ?? "Eldar"
        check("B_sovereign_once", list.indexof("Pan Francji") != null && list.indexof($" of {stem}") == null, list)
    }
    catch (err) {
        check("B_sovereign_once", false, $"error {err}")
    }
    rulerCheck("B_ruler_genitive", "Wielkiego Księcia")
    return prev
}

function phaseC(f, prev) {
    local back = null
    foreach (p, owner in prev)
        if (owner != null && U.factionNamed(owner) != null) {
            back = p
            break
        }
    if (back == null) {
        check("C_found_province_to_return", false, "no previous owner alive")
        return
    }
    let r1 = E().rank
    grant([back], U.factionNamed(prev[back]))
    let want = wantRank(f)
    say($"C: gave {back} back to {prev[back]}, rank {r1} -> target {want}")
    turns(f, 14)
    check("C_not_yet_after_14", E().rank == r1, $"rank {E().rank}")
    turns(f, 1)
    show("C")
    let e = E()
    check("C_demoted_on_15", e.rank == want && want < r1, $"rank {e.rank} want {want}")
    check("C_won_dropped", (e?.won ?? []).indexof("francja") == null, J(e?.won ?? []))
    check("C_base_crown", e.crown == null && leaderHas(f, crownName(e)) && !leaderHas(f, "cw_crown_dominus"), $"{e.crown} {crownName(e)}")
}

function phaseD(f) {
    let cs = R.coreSets.commonwealth
    let provs = []
    provs.extend(R.cores.commonwealth)
    foreach (s in ["lithuania", "ruthenia", "hungary", "intermare"])
        provs.extend(cs[s])
    foreach (c in R.continents)
        if (c.id == "slowianszczyzna")
            foreach (id in c.ids)
                provs.extend(R.dominions[id].provinces)
    let prev = grant(provs, f)
    let want = wantRank(f)
    say($"D: granted {count(prev)} provinces, target rank {want} (base {baseRank(U.ownedProvinces(f))})")
    let st = ::persistent?.letters
    if (st != null) {   // review #5: the turn's letter limit is already used up
        st.turn = require("ss63.letters").turnNow()
        st.count = 99
    }
    turns(f, 5)
    show("D")
    let e = E()
    check("D_rank", e.rank == want, $"rank {e.rank} want {want}")
    check("D_culm", (e?.culm ?? []).indexof("slowianszczyzna") != null, J(e?.culm ?? []))
    check("D_title", e.title.indexof("Cesarz Słowiańszczyzny, Nadkról") == 0, e.title)
    check("D_name", e.name.indexof("Cesarstwo Słowiańszczyzny") == 0, e.name)
    check("D_crown", e.crown == "caesar" && leaderHas(f, "cw_crown_caesar"), $"{e.crown}")
    check("D_letter", ::persistent?.letters?.last?["culmination:slowianszczyzna"] != null, "dropped (turn limit)")
    if (st != null)
        st.count = 0
    rulerCheck("D_ruler_genitive", "Cesarza")
    return prev
}

function phaseE(f, prevD) {
    let cs = R.coreSets.commonwealth
    let other = {}
    foreach (p in R.cores.commonwealth)
        other[p] <- true
    foreach (s in ["lithuania", "ruthenia", "hungary"])
        foreach (p in cs[s])
            other[p] <- true
    foreach (id, d in R.dominions)
        foreach (p in d.provinces)
            other[p] <- true
    local lose = null
    foreach (p in cs.intermare)
        if (!(p in other) && prevD?[p] != null && U.factionNamed(prevD[p]) != null) {
            lose = p
            break
        }
    if (lose == null) {
        check("E_setup", false, "no Intermare-only province to lose")
        return
    }
    let r = E().rank
    let title0 = E().title
    grant([lose], U.factionNamed(prevD[lose]))
    grant(R.dominions.kaukaz.provinces, f)
    let want = wantRank(f)
    say($"E: gave {lose} back to {prevD[lose]} and took Kaukaz: rank {r} -> target {want}")
    check("E_setup_same_rank", want == r, $"{want} vs {r}")
    turns(f, 1)
    check("E_kept_after_1", E().title == title0 && E().crown == "caesar", $"{E().title} {E().crown}")
    turns(f, 13)
    check("E_kept_after_14", E().title == title0 && E().crown == "caesar", $"{E().title} {E().crown}")
    turns(f, 1)
    show("E")
    let e = E()
    check("E_changed_on_15", e.rank == want && e.crown == "dominus" && e.title.indexof("Cesarz") == null && leaderHas(f, "cw_crown_dominus")
        && (e?.won ?? []).indexof("kaukaz") != null, $"{e.rank} {e.crown} {e.title}")
}

function phaseF(f) {
    let r = E().rank
    grant(R.dominions.hellada.provinces, f)
    let w1 = wantRank(f)
    turns(f, 4)
    grant(R.dominions.dunland.provinces, f)
    let w2 = wantRank(f)
    say($"F: Hellada then Dunland: rank {r} -> {w1} -> {w2}")
    check("F_setup", w1 == r + 1 && w2 == r + 2, $"{w1} {w2}")
    check("F_not_after_4", E().rank == r, $"{E().rank}")
    turns(f, 1)
    show("F")
    check("F_promoted_on_5", E().rank == w2, $"rank {E().rank} pending {E().pending} x{E().turns}")
}

function run() {
    let f = U.factionNamed("commonwealth")
    if (f == null) {
        say("FAIL no commonwealth")
        return
    }
    local why = null
    try {
        why = phaseA(f)
    }
    catch (err) {
        why = $"error {err}"
    }
    say(why == null ? "PASS" : $"FAIL {why}")
    if (why == null) {
        try {
            let prev = phaseB(f)
            phaseC(f, prev)
            let prevD = phaseD(f)
            phaseE(f, prevD)
            phaseF(f)
        }
        catch (err) {
            check("probe_error", false, $"{err}")
        }
        say($"PROBE {pass}/{pass + fail}")
    }
    say("DONE")
}

local ticks = 0
local done = false
::events.on("campaignTick", function(...) {
    if (done || !U.mapUp())
        return
    if (++ticks < 250)
        return
    done = true
    run()
})
