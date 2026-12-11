// DEV one-off (2026-11-20): unseat a Regent who handed over the crown before the fix (Anselm): every living
// Commonwealth man who is not the king but still has the leader bit, the was-leader bit or a leader trait loses the
// leader traits and the leader bit and keeps was-leader (named "Former Regent"); the realm regalia go to the king.
// Run in game from the console, on the campaign map:   script_run mods/SS6.3/script/dev/fix_regent.nut
// Results go to system.log.txt as "ss63.fix_regent: ...". Safe to run again.

const CW = "commonwealth"

function say(msg) {
    println($"ss63.fix_regent: {msg}")
    error($"ss63.fix_regent: {msg}\n")
}

function traitsOf(rec) {
    let out = []
    for (local t = rec.firstTrait(); t != null && t.valid; t = t.next)
        out.append(t.name)
    return out
}

// copies of reigns.LEADER_TRAITS / reigns.unseat: the running game may still hold the modules from before the fix
let LEADER_TRAITS = ["Factionleader", "FactionleaderTO", "FactionRegent", "FactionFutureRegent"]

function isRegalia(name) {
    return name.indexof("realm_rank_") == 0 || name.indexof("cw_crown_") == 0
}

function run() {
    let R = {
        LEADER_TRAITS,
        unseat = function(rec) {
            foreach (t in LEADER_TRAITS)
                try { rec.removeTrait(t) } catch (_e) {}
            rec.status = (rec.status & ~1) | 4
            let drop = []
            for (local k = 0; k < rec.ancillaryCount; ++k) {
                let a = rec.getAncillary(k)
                if (a != null && isRegalia(a.name ?? ""))
                    drop.append(a)
            }
            foreach (a in drop)
                rec.removeAncillary(a)
        }
    }
    let f = require("ss63.util").factionNamed(CW)
    if (f == null) {
        say("no Commonwealth")
        return
    }
    let king = f.leader
    say($"king: {king?.displayName} ({king?.label})")
    local fixed = 0
    for (local i = 0; i < f.characterRecordCount; ++i) {
        let rec = f.characterRecord(i)
        if (rec == null || !rec.isAlive || (king != null && rec.index == king.index && rec.generation == king.generation))
            continue
        let st = rec.status ?? 0
        local has = ""
        foreach (n in traitsOf(rec))
            if (R.LEADER_TRAITS.indexof(n) != null)
                has = has == "" ? n : $"{has} {n}"
        local regalia = ""
        for (local k = 0; k < rec.ancillaryCount; ++k) {
            let a = rec.getAncillary(k)?.name ?? ""
            if (isRegalia(a))
                regalia = regalia == "" ? a : $"{regalia} {a}"
        }
        if ((st & 5) == 0 && has == "" && regalia == "")
            continue
        R.unseat(rec)
        say($"{rec.label}: status {st} -> {rec.status}, removed traits [{has}], regalia [{regalia}], now '{rec.displayName}', title '{rec.character?.title}'")
        fixed++
    }
    // the king's own regalia: the new realm_titles gives them at once; an older loaded copy does it at turn start
    local taken = 0
    let RT = require("ss63.realm_titles")
    if ("settleRegalia" in RT) {
        try { taken = RT.settleRegalia(f) } catch (e) { say($"regalia failed: {e}") }
    }
    else
        say("the king gets his regalia at the next turn start (restart the game to load the new realm_titles)")
    local kingHas = ""
    for (local k = 0; k < (king?.ancillaryCount ?? 0); ++k) {
        let a = king.getAncillary(k)?.name ?? ""
        if (isRegalia(a))
            kingHas = kingHas == "" ? a : $"{kingHas} {a}"
    }
    say($"king's regalia now: [{kingHas}]")
    try { require("ss63.region_titles").reapplyNames() } catch (e) { say($"region titles failed: {e}") }
    try { require("ss63.realm_titles").applyAll() } catch (e) { say($"realm titles failed: {e}") }
    say($"done: {fixed} unseated, {taken} regalia taken back. Save and reload once to see the rebuilt names.")
}

try {
    run()
}
catch (e) {
    say($"failed: {e}")
}
