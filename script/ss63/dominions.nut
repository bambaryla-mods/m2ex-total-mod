// Dominion ranks (docs/features/2026-12-02-realm-dominions-design.md): the Commonwealth's ladder above the base ranks.
// Pure logic over realm_data.dominions / .continents; realm_titles.nut calls it from its commonwealth() ladder.
//   rank  = base rank (0-6, Nadkrol = 6) + dominions held (31 on 5 continents; Augustus Mundi = 37)
//   title = below a completed continent: base title + "Pan <lands>" + "Pogromca <peoples>" (3 names each, Polish count);
//           Nadkrol with a completed continent: the highest continent title + base title only (user 2026-12-03)
// Not a UI module: no game state touched; every function takes plain values.

let R = require("ss63.realm_data")

const MUNDI = 37
const NADKROL = 6
const LIST_CAP = 3

function join(sep, arr) {
    local out = ""
    foreach (i, x in arr)
        out += (i > 0 ? sep : "") + x
    return out
}

// "a", "a i b", "a, b i c"
function joinAnd(arr) {
    if (arr.len() <= 1)
        return join("", arr)
    return join(", ", arr.slice(0, arr.len() - 1)) + " i " + arr[arr.len() - 1]
}

// the rest of a capped list, in Polish: "i jednej innej ziemi", "i 2 innych ziem" / "i jednego innego ludu", "i 2 innych ludów"
function countPhrase(k, purge) {
    if (k == 1)
        return purge ? "i jednego innego ludu" : "i jednej innej ziemi"
    return purge ? $"i {k} innych ludów" : $"i {k} innych ziem"
}

function listPart(prefix, words, purge) {
    if (words.len() == 0)
        return ""
    local s = $", {prefix} " + join(", ", words.slice(0, words.len() < LIST_CAP ? words.len() : LIST_CAP))
    if (words.len() > LIST_CAP)
        s += " " + countPhrase(words.len() - LIST_CAP, purge)
    return s
}

// ids of every fully held dominion, in data order; owned = { "<Region>_Province": true }
function heldIds(owned) {
    let out = []
    foreach (c in R.continents)
        foreach (id in c.ids) {
            local all = true
            foreach (p in R.dominions[id].provinces)
                if (!(p in owned)) {
                    all = false
                    break
                }
            if (all)
                out.append(id)
        }
    return out
}

// the won order: ids still held keep their place, newly held ones go to the end (data order), lost ones drop out
function updateWon(won, held) {
    let h = {}
    foreach (id in held)
        h[id] <- true
    let out = []
    let seen = {}
    foreach (id in (won ?? []))
        if (id in h && !(id in seen)) {
            out.append(id)
            seen[id] <- true
        }
    foreach (id in held)
        if (!(id in seen)) {
            out.append(id)
            seen[id] <- true
        }
    return out
}

// continents completed (only for a Nadkrol), ordered by when their last dominion was won
function completed(bt, won) {
    if (bt.rank != NADKROL)
        return []
    let pos = {}
    foreach (i, id in won)
        pos[id] <- i
    let done = []
    foreach (c in R.continents) {
        local last = -1
        local all = true
        foreach (id in c.ids) {
            if (!(id in pos)) {
                all = false
                break
            }
            if (pos[id] > last)
                last = pos[id]
        }
        if (all)
            done.append({ c, last })
    }
    done.sort(@(a, b) a.last <=> b.last)
    return done.map(@(x) x.c)
}

function apply(bt, won) {
    won = won ?? []
    let rank = bt.rank + won.len()
    let culm = completed(bt, won)
    local title = bt.title
    local name = bt.name
    if (rank == MUNDI && culm.len() == R.continents.len()) {
        title = "Augustus Mundi %S"
        name = "Imperium Mundi"
    }
    else if (culm.len() > 0) {
        local top = culm[0]
        foreach (c in culm)
            if (c.ids.len() > top.ids.len())
                top = c            // bigger continent wins; ties stay with the one completed first
        title = top.culm + ", " + bt.title
        name = "Cesarstwo " + joinAnd(culm.map(@(c) c.gen))
    }
    else {
        let rule = [], purge = []
        foreach (id in won) {
            let d = R.dominions[id]
            if (d.kind == "purge")
                purge.append(d.people)
            else
                rule.append(d.gen)
        }
        title = bt.title + listPart("Pan", rule, false) + listPart("Pogromca", purge, true)
    }
    let heldParts = []
    if ((bt?.held ?? "") != "")
        heldParts.append(bt.held)
    foreach (id in won)
        heldParts.append(R.dominions[id].name)
    foreach (c in culm)                 // the tooltip names each completed continent too (review 2026-12-03)
        heldParts.append(c.name)
    local crown = null
    if (won.len() > 0) {
        let n = culm.len()
        crown = rank == MUNDI ? "mundi" : n == 0 ? "dominus" : n == 1 ? "caesar" : n <= 3 ? "imperator" : "augustus"
    }
    return { rank, name, title, held = join(", ", heldParts), crown, culm = culm.map(@(c) c.id), won }
}

// king's purse bonus percent: the base tiers up to the Nadkrol, then +5 per dominion, capped at 300
function pursePct(rank, tiers) {
    if (rank <= NADKROL)
        return tiers[rank < 0 ? 0 : rank]
    let v = 125 + 5 * (rank - NADKROL)
    return v > 300 ? 300 : v
}

return { heldIds, updateWon, apply, pursePct }
