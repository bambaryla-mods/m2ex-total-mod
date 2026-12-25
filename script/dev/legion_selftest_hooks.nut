// DEV SELF-TEST (2026-12-03) for ss63/legion_rules.nut (plan docs/superpowers/plans/2026-12-03-kings-legion.md, Task 1).
// To run: copy to script/ss63/dev_hooks.nut, launch with autoload_test.lua, read "LEGSELF" lines, delete the copy.
let U = require("ss63.util")

function say(msg) {
    error($"LEGSELF {msg}\n")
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
    if (typeof a == "table") {
        if (a.len() != b.len())
            return false
        foreach (k, v in a)
            if (!(k in b) || !eq(v, b[k]))
                return false
        return true
    }
    return a == b
}

function row(t) {
    return [t.units, t.stacks, t.Militia, t.Professional, t.Elite]
}

function run() {
    local M = null
    try {
        M = require("ss63.legion_rules")
    }
    catch (e) {
        say($"REQUIRE FAIL {e}")
        say("DONE 0/17")
        return
    }
    local pass = 0, total = 0
    function T(name, fn) {
        total++
        try {
            let r = fn()
            if (r[0]) {
                pass++
                say($"{name} PASS")
            }
            else
                say($"{name} FAIL {r[1]}")
        }
        catch (e) {
            say($"{name} FAIL error {e}")
        }
    }
    function seq(st, results) {
        local s = clone st
        foreach (r in results) {
            let n = M.battle(s, r)
            s = { chev = n.chev, bankW = n.bankW, bankL = n.bankL, disband = n.disband }
        }
        return s
    }
    T("table_0_6", function() {
        let want = [[4, 1, 3, 1, 0], [7, 1, 4, 3, 0], [11, 1, 4, 6, 1], [16, 1, 4, 9, 3], [22, 2, 4, 12, 6], [29, 2, 3, 16, 10], [38, 2, 2, 20, 16]]
        local bad = ""
        foreach (r, w in want)
            if (!eq(row(M.template(r)), w))
                bad += $" r{r}"
        return [bad == "", bad]
    })
    T("table_7", function() {
        let r = row(M.template(7))
        return [eq(r, [40, 3, 1, 21, 18]), $"{r[0]}/{r[1]}/{r[2]}/{r[3]}/{r[4]}"]
    })
    T("table_37", function() {
        let r = row(M.template(37))
        return [eq(r, [95, 5, 0, 0, 95]), $"{r[0]}/{r[1]}/{r[2]}/{r[3]}/{r[4]}"]
    })
    T("table_sums", function() {
        local bad = ""
        for (local r = 0; r <= 37; ++r) {
            let t = M.template(r)
            if (t.Militia + t.Professional + t.Elite != t.units || t.units > t.stacks * 19)
                bad += $" r{r}"
        }
        return [bad == "", bad]
    })
    T("sejm_template", function() {   // the Sejm Muster (2026-12-18)
        local bad = ""
        for (local r = 0; r <= 37; ++r)
            for (local s = 1; s <= 3; ++s) {
                let t = M.sejmTemplate(r, s)
                if (t.units != 19 * s || t.stacks != s || t.Militia + t.Professional + t.Elite != t.units || t.Militia < 0 || t.Professional < 0
                        || (M.template(r).Elite == 0) != (t.Elite == 0))
                    bad += $" r{r}s{s}"
            }
        let r0 = row(M.sejmTemplate(0, 1))
        return [bad == "" && eq(r0, [19, 1, 14, 5, 0]), $"{bad} r0 {r0[2]}/{r0[3]}/{r0[4]}"]
    })
    T("types_exist", function() {
        local missing = []
        foreach (line in ["Polonus", "Romanus", "Britonus", "Burgensis"])
            foreach (tier in M.TIERS)
                foreach (role in M.ROLES) {
                    let t = M.unitType(line, tier, role)
                    if (::units.indexOf(t) < 0)
                        missing.append(t)
                }
        return [missing.len() == 0, missing.len() > 0 ? $"{missing.len()} missing, e.g. {missing[0]}" : ""]
    })
    T("is_legion", function() {
        return [M.isLegionType("Polonus Elite Legion Heavy Cavalry") && !M.isLegionType("First Legion") && !M.isLegionType("Northmen Legionnaires")
            && !M.isLegionType(null), ""]
    })
    T("roman", function() {
        let got = [1, 4, 9, 14, 19, 40].map(@(n) M.roman(n))
        return [eq(got, ["I", "IV", "IX", "XIV", "XIX", "XL"]), " ".join(got)]
    })
    T("names", function() {
        let a = M.maniple("Jan Zamoyski", null, 4)
        let b = M.maniple("Jan Zamoyski", "Wiśniowiecki", 2)
        return [a == "Legio Jan Zamoyski Maniple IV" && b == "Legio Jan Zamoyski Maniple Wiśniowiecki II", $"{a} | {b}"]
    })
    T("look", function() {
        let got = [0, 3, 4, 7, 8, 12].map(@(n) M.lookOf(n))
        return [eq(got, [1, 1, 2, 2, 3, 3]), got.map(@(x) x.tostring()).reduce(@(a, b) a + " " + b)]
    })
    T("bank_wins", function() {
        let r = [2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 0, 0]
        let s = seq({ chev = 0, bankW = 0, bankL = 0 }, r)
        return [s.chev == 9 && s.bankW == 1 && !s.disband, $"{s.chev} {s.bankW}"]
    })
    T("bank_losses", function() {
        let s3 = seq({ chev = 0, bankW = 0, bankL = 0 }, [0, 0, 0])
        let s4 = seq({ chev = 0, bankW = 0, bankL = 0 }, [0, 0, 0, 0])
        return [s3.bankL == 3 && !s3.disband && s4.disband, $"{s3.bankL} {s3.disband} {s4.disband}"]
    })
    T("win_repays_loss", function() {
        let s = seq({ chev = 0, bankW = 0, bankL = 2 }, [2])
        return [s.chev == 0 && s.bankL == 1, $"{s.chev} {s.bankL}"]
    })
    T("draw_nothing", function() {
        let s = seq({ chev = 4, bankW = 0, bankL = 0 }, [1])
        return [s.chev == 4 && s.bankW == 0 && s.bankL == 0 && !s.disband, $"{s.chev}"]
    })
    T("shares", function() {
        let a = M.shares(1000, [30, 30, 40])
        let b = M.shares(1001, [33, 33, 34])
        let c = M.shares(500, [0, 100])
        return [eq(a, [300, 300, 400]) && b.reduce(@(x, y) x + y) == 1001 && eq(c, [0, 500]), $"{a.len()} {b.len()} {c.len()}"]
    })
    T("verdict", function() {
        let v = [M.verdict({ disbanded = true, wins = 0, losses = 0 }), M.verdict({ disbanded = false, wins = 9, losses = 1 }),
                 M.verdict({ disbanded = false, wins = 3, losses = 1 })]
        return [eq(v, ["disgraced", "great", "average"]), " ".join(v)]
    })
    T("expiry", function() {
        let v = [M.pendingExpired(true, 1), M.pendingExpired(false, 1), M.pendingExpired(false, 2), M.pendingExpired(true, 0)]
        return [eq(v, [true, false, true, false]), ""]
    })
    // review finding 5: a Legatus surname unique and non-empty within the legion
    T("pick_surname", function() {
        let a = M.pickSurname(["Nowak", "Nowak", "Kowal"], 0, { Nowak = true })
        let b = M.pickSurname(["", "Lis"], 0, {})
        let c = M.pickSurname(["Nowak"], 0, { Nowak = true })
        return [a == "Kowal" && b == "Lis" && c == null, $"{a} {b} {c}"]
    })
    say($"DONE {pass}/{total}")
}

U.onMapOpen("legion_selftest", run)
