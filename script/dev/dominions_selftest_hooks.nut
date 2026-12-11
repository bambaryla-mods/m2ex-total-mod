// DEV SELF-TEST (2026-12-03) for ss63/dominions.nut (plan docs/superpowers/plans/2026-12-02-realm-dominions.md, Task 2).
// To run: copy to script/ss63/dev_hooks.nut, launch with autoload_test.lua, read "DOMSELF" lines, delete the copy.
let U = require("ss63.util")
let R = require("ss63.realm_data")

function say(msg) {
    error($"DOMSELF {msg}\n")
}

function provs(ids, except = null) {
    let out = {}
    foreach (id in ids)
        foreach (p in R.dominions[id].provinces)
            if (p != except)
                out[p] <- true
    return out
}

function idsOf(cont) {
    foreach (c in R.continents)
        if (c.id == cont)
            return clone c.ids
    return []
}

function eq(a, b) {
    if (typeof a != typeof b)
        return false
    if (typeof a == "array") {
        if (a.len() != b.len())
            return false
        foreach (i, x in a)
            if (!eq(x, b[i]))
                return false
        return true
    }
    return a == b
}

function endsWith(s, tail) {
    return s.len() >= tail.len() && s.slice(s.len() - tail.len()) == tail
}

let NAD = { rank = 6, name = "Wielka Rzeczpospolita Międzymorza", title = "Nadkról %S", held = "" }
let DUKE = { rank = 0, name = "Księstwo Polskie", title = "Książę %S", held = "" }
let TIERS = [0, 10, 25, 50, 75, 100, 125]

function run() {
    local M = null
    try {
        M = require("ss63.dominions")
    }
    catch (e) {
        say($"REQUIRE FAIL {e}")
        say("DONE 0/16")
        return
    }
    local pass = 0, total = 0
    function check(name, ok, got) {
        total++
        if (ok) {
            pass++
            say($"{name} PASS")
        }
        else
            say($"{name} FAIL {got}")
    }
    function T(name, fn) {
        try {
            let r = fn()
            check(name, r[0], r[1])
        }
        catch (e) {
            check(name, false, $"error {e}")
        }
    }
    let all = []
    foreach (c in R.continents)
        foreach (id in c.ids)
            all.append(id)

    T("none", function() {
        let h = M.heldIds({ Gniezno_Province = true, Krakow_Province = true })
        let a = M.apply(NAD, [])
        return [h.len() == 0 && a.rank == 6 && a.title == NAD.title && a.name == NAD.name && a.crown == null, $"{h.len()} {a.rank} {a.title} {a.crown}"]
    })
    T("one", function() {
        let h1 = M.heldIds(provs(["francja"], "Paris_Province"))
        let h2 = M.heldIds(provs(["francja"]))
        return [h1.len() == 0 && eq(h2, ["francja"]), $"{h1.len()} {h2.len()}"]
    })
    T("shared_loss", function() {
        let h1 = M.heldIds(provs(["francja", "germania"]))
        let h2 = M.heldIds(provs(["francja", "germania"], "Paris_Province"))
        return [h1.len() == 2 && h2.len() == 0, $"{h1.len()} {h2.len()}"]
    })
    T("duke_with_france", function() {
        let a = M.apply(DUKE, ["francja"])
        return [a.rank == 1 && a.title == "Książę %S, Pan Francji" && a.crown == "dominus", $"{a.rank} {a.title} {a.crown}"]
    })
    T("culmination", function() {
        let a = M.apply(NAD, idsOf("europa"))
        return [a.rank == 14 && a.title == "Augustus Europy, Nadkról %S" && a.name == "Cesarstwo Europy" && a.crown == "caesar",
                $"{a.rank} {a.title} {a.name} {a.crown}"]
    })
    T("long_list_capped", function() {
        let a = M.apply(NAD, ["francja", "kaukaz", "turan", "lindon", "arabia"])
        return [endsWith(a.title, "Pan Francji, Kaukazu, Turanu i 2 innych ziem"), a.title]
    })
    T("purge_titles", function() {
        let a = M.apply(NAD, ["francja", "indie", "uruks"])
        return [a.title == "Nadkról %S, Pan Francji, Pogromca Goblinów, Uruków", a.title]
    })
    T("count_grammar", function() {
        let a = M.apply(NAD, ["francja", "kaukaz", "turan", "lindon"])
        return [endsWith(a.title, "i jednej innej ziemi"), a.title]
    })
    T("won_order_requeue", function() {
        let w1 = M.updateWon(["francja", "italia"], ["italia", "francja"])
        let w2 = M.updateWon(["francja", "italia"], ["italia"])
        let w3 = M.updateWon(w2, ["francja", "italia"])
        return [eq(w1, ["francja", "italia"]) && eq(w2, ["italia"]) && eq(w3, ["italia", "francja"]), $"{w1.len()} {w2.len()} {w3.len()}"]
    })
    T("mundi", function() {
        let a = M.apply(NAD, all)
        return [a.rank == 37 && a.title == "Augustus Mundi %S" && a.name == "Imperium Mundi" && a.crown == "mundi", $"{a.rank} {a.title} {a.name} {a.crown}"]
    })
    T("purse", function() {
        let p = [M.pursePct(6, TIERS), M.pursePct(7, TIERS), M.pursePct(37, TIERS), M.pursePct(80, TIERS), M.pursePct(2, TIERS)]
        return [eq(p, [125, 130, 280, 300, 25]), $"{p[0]} {p[1]} {p[2]} {p[3]} {p[4]}"]
    })
    T("missing_won_field", function() {
        let w = M.updateWon(null, ["francja"])
        return [eq(w, ["francja"]), $"{w.len()}"]
    })
    T("no_culm_below_nadkrol", function() {
        let a = M.apply(DUKE, idsOf("europa"))
        return [a.rank == 8 && a.title == "Książę %S, Pan Francji, Brytanii, Hiszpanii i 5 innych ziem" && a.name == "Księstwo Polskie" && a.crown == "dominus",
                $"{a.rank} {a.title} {a.name} {a.crown}"]
    })
    T("highest_only", function() {
        let won = idsOf("slowianszczyzna")
        won.extend(idsOf("europa"))
        let a = M.apply(NAD, won)
        local allHeld = true
        foreach (id in won)
            if (a.held.indexof(R.dominions[id].name) == null)
                allHeld = false
        return [a.title == "Augustus Europy, Nadkról %S" && a.name == "Cesarstwo Słowiańszczyzny i Europy" && a.crown == "imperator" && allHeld,
                $"{a.title} | {a.name} | {a.crown} | held ok {allHeld}"]
    })
    // review finding 6: the held text (tooltip) also names each completed continent
    T("held_lists_continents", function() {
        let a = M.apply(NAD, idsOf("europa"))
        let b = M.apply(DUKE, idsOf("europa"))
        return [endsWith(a.held, ", Europa") && !endsWith(b.held, "Europa"), $"{a.held} | {b.held}"]
    })
    // review finding 3: regiment names use the ruler's title, not the total rank (a Duke with 7 dominions is no Cesarz)
    T("ruler_genitive", function() {
        let UN = require("ss63.unit_names")
        let g = [UN.rulerGenitive({ rank = 7, baseRank = 0, crown = "dominus" }), UN.rulerGenitive({ rank = 11, baseRank = 6, crown = "caesar" }),
                 UN.rulerGenitive({ rank = 6 }), UN.rulerGenitive({ rank = 9, baseRank = 6, crown = "dominus" })]
        return [eq(g, ["Księcia", "Cesarza", "Nadkróla", "Nadkróla"]), $"{g[0]} {g[1]} {g[2]} {g[3]}"]
    })
    say($"DONE {pass}/{total}")
}

U.onMapOpen("dominions_selftest", run)
