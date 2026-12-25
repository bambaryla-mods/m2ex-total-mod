// Letter test harness (court voice plan, 2026-11-25). Dev only: called from a temporary script/ss63/dev_hooks.nut.
// run() renders every module's letterSamples() and checks them, plus the faction voices and the court core.
// Log lines: "LTEST FAIL <family>: <reason>: <text>", "LTEST WARN ...", "LTEST SAMPLE ..." (first 2 per family),
// and the last line "LTEST DONE pass=N fail=M warn=K".

const STRICT_POOLS = true // Task 8 turns this on: a voice slot with fewer than 3 entries is a FAIL, not a WARN

let MODULES = ["letters_voice", "letters_world", "revival", "volunteers", "honours", "last_wishes", "reigns", "free_world", "kings_oath_rules", "sejm", "research",
    "missions", "taint", "lairs", "hunters", "evil_marches", "arrivals", "dark_attrition", "scars", "invasions"]
let SLOTS_FN = ["take", "lose", "last", "rise"]
let SLOTS_STR = ["war", "warOn", "ally", "up", "down", "slay", "fall", "end", "restored", "atWar", "allied"]
let ALL_SLOTS = [].extend(SLOTS_FN).extend(SLOTS_STR)
let BAD = ["{", "}", "null", "—", "–"]

function run() {
    let n = { pass = 0, fail = 0, warn = 0 }
    let out = []
    let log = function(s) {
        out.append(s)
        error($"{s}\n")
    }
    let bad = function(fam, why, text) {
        n.fail++
        log($"LTEST FAIL {fam}: {why}: {text}")
    }
    let checkText = function(fam, what, s, maxLen) {
        if (typeof s != "string" || s == "") {
            bad(fam, $"{what} empty", $"{s}")
            return false
        }
        if (maxLen > 0 && s.len() > maxLen) {
            bad(fam, $"{what} over {maxLen} chars ({s.len()})", s)
            return false
        }
        foreach (b in BAD)
            if (s.indexof(b) != null) {
                bad(fam, $"{what} contains '{b}'", s)
                return false
            }
        return true
    }

    // ---- the court core --------------------------------------------------------------------------------------------
    try {
        let C = require("ss63.court")
        let checks = [
            // (2026-12-04: the papal slot is off the map and court.nut no longer has a silence rule for it)
            ["silent(gondor, rohan) false", C.silent("gondor", "rohan") == false],
            ["stance(nosuchfaction)", C.stance("nosuchfaction") == "indifferent"],
            ["stance(slave)", C.stance("slave") == "indifferent"],
            ["relationOf(null)", C.relationOf(null, "gondor") == "other"],
            ["band(gondor)", C.band("gondor") == "liked"],
            ["band(yrch)", C.band("yrch") == "appalled"],
            ["band(europa)", C.band("europa") == "disliked"],
            ["band(commonwealth)", C.band("commonwealth") == "self"],
            ["draw([]) empty", C.draw([], "x") == ""],
            ["draw stable", C.draw(["a", "b", "c", "d", "e"], "k|1") == C.draw(["a", "b", "c", "d", "e"], "k|1")]
        ]
        foreach (c in checks) {
            if (c[1])
                n.pass++
            else
                bad("court", "check failed", c[0])
        }
        // a pool of 6 drawn with 40 seeds must give at least 4 different entries
        let seen = {}
        for (local i = 0; i < 40; ++i)
            seen[C.draw(["a", "b", "c", "d", "e", "f"], C.seedOf("field", i, 100 + i, 7))] <- true
        if (seen.len() >= 4)
            n.pass++
        else
            bad("court", "draw spreads badly", $"{seen.len()} of 6")
    }
    catch (e) {
        bad("court", "threw", $"{e}")
    }

    // ---- faction voices --------------------------------------------------------------------------------------------
    try {
        let VO = require("ss63.letters_voice")
        foreach (name, v in VO.V) {
            if (name == "papal_states") // Mordor: never shown (C.silent), keeps 1-line placeholders
                continue
            foreach (slot in ALL_SLOTS) {
                let pool = v?[slot]
                if (typeof pool != "array") {
                    bad("voice", $"{name}.{slot} not an array", typeof pool)
                    continue
                }
                let want = SLOTS_FN.indexof(slot) != null ? "function" : "string"
                local ok = true
                foreach (i, e in pool)
                    if (typeof e != want) {
                        bad("voice", $"{name}.{slot}[{i}] is {typeof e}, want {want}", "")
                        ok = false
                    }
                if (!ok)
                    continue
                if (pool.len() < 3) {
                    if (STRICT_POOLS)
                        bad("voice", $"{name}.{slot} has {pool.len()} entries", "")
                    else {
                        n.warn++
                        if (n.warn <= 5)
                            log($"LTEST WARN voice: {name}.{slot} has {pool.len()} entries")
                    }
                }
                foreach (i, e in pool) {
                    let s = want == "function" ? e("the Ruins of Constantinople") : e
                    if (checkText("voice", $"{name}.{slot}[{i}]", s, 0))
                        n.pass++
                }
            }
            // the materialised voice keeps the old shape
            let m = VO.voice(name, "harness")
            if (typeof m?.take != "function" || typeof m?.warOn != "string")
                bad("voice", $"voice({name}) materialised wrong", $"{typeof m?.take} {typeof m?.warOn}")
            else
                n.pass++
        }
    }
    catch (e) {
        bad("voice", "threw", $"{e}")
    }

    // ---- every module's samples ------------------------------------------------------------------------------------
    foreach (mod in MODULES) {
        local samples = null
        try {
            let M = require($"ss63.{mod}")
            if (!("letterSamples" in M)) {
                log($"LTEST SKIP {mod}: no letterSamples()")
                continue
            }
            samples = M.letterSamples()
        }
        catch (e) {
            bad(mod, "letterSamples threw", $"{e}")
            continue
        }
        let shown = {}
        foreach (s in samples) {
            let fam = $"{mod}/{s?.family ?? "?"}"
            let t = checkText(fam, "title", s?.title, 40)
            let b = checkText(fam, "body", s?.body, 0)
            if (t && b) {
                n.pass++
                if ((shown?[fam] ?? 0) < 2) {
                    shown[fam] <- (shown?[fam] ?? 0) + 1
                    log($"LTEST SAMPLE {fam}: [{s.title}] {s.body}")
                }
            }
        }
        log($"LTEST MODULE {mod}: {samples.len()} samples")
    }

    log($"LTEST DONE pass={n.pass} fail={n.fail} warn={n.warn}")
    return { pass = n.pass, fail = n.fail, lines = out }
}

return { run }
