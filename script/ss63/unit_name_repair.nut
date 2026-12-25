// One time per campaign (2026-12-21): regiments named before polish_decl learnt "z Olesnicy" and names in -o carry wrong
// endings in the save: "Batalion z Olesnicych" -> "Batalion Panów z Olesnicy", "Króla Catoa" -> "Króla Catona".
// A regiment's name is also its key in the saved records (honours, last wishes, the annals), so the old name is replaced
// there too. Called by unit_names when a campaign's map is first up, before any other module reads those keys.
//
//   run()                      repairs everything once; the number of names changed
//   fixed(name, pairs)         one name with its endings put right; pairs() = [old form, new form] of every lord and ruler

let U = require("ss63.util")
let decl = require("ss63.polish_decl")

function ends(s, suffix) {
    return s.len() >= suffix.len() && s.slice(s.len() - suffix.len()) == suffix
}

function cut(s, k) {
    return s.slice(0, s.len() - k)
}

// the endings as polish_decl gave them before, for the surnames it got wrong ("z X" and -o)
function oldGenitive(s) {
    if (ends(s, "y") && !ends(s, "ky") && !ends(s, "gy"))
        return cut(s, 1) + "ego"
    if (ends(s, "ek"))
        return cut(s, 2) + "ka"
    if (ends(s, "a"))
        return cut(s, 1) + (ends(s, "ka") || ends(s, "ga") ? "i" : "y")
    if (ends(s, "ko") || ends(s, "go"))
        return cut(s, 1) + "i"
    return ends(s, "e") ? s : s + "a"
}

function oldPlural(s) {
    if (ends(s, "y") && !ends(s, "ky") && !ends(s, "gy"))
        return s + "ch"
    if (ends(s, "ek"))
        return cut(s, 2) + "ków"
    return (ends(s, "a") || ends(s, "o") ? cut(s, 1) : s) + "ów"
}

function pairs() {
    let lasts = {}
    let ch = require("ss63.chronicle")
    foreach (r in ch.rulers())
        lasts[r.last] <- true
    foreach (list in ::persistent?.chronicle.lords ?? {})
        foreach (l in list)
            lasts[l.last] <- true
    let out = []
    foreach (l, _ in lasts) {
        if (!decl.seated(l) && !ends(l, "o"))
            continue
        foreach (p in [[oldPlural(l), decl.pluralGenitive(l)], [oldGenitive(l), decl.genitiveLast(l)]])
            if (p[0] != p[1])
                out.append(p)
    }
    out.sort(@(a, b) b[0].len() <=> a[0].len())    // "z Dabrowy" must not eat the start of a longer one
    return out
}

// `from` replaced by `to` where it stands as whole words
function swapWords(text, from, to) {
    local out = ""
    local rest = text
    local at = rest.indexof(from)
    while (at != null) {
        let end = at + from.len()
        let whole = (at == 0 || rest[at - 1] == ' ') && (end == rest.len() || rest[end] == ' ')
        out += rest.slice(0, at) + (whole ? to : from)
        rest = rest.slice(end)
        at = rest.indexof(from)
    }
    return out + rest
}

function fixed(name, ps) {
    local out = name
    foreach (p in ps) {
        let next = swapWords(out, p[0], p[1])
        if (next != out) {
            out = next
            break      // a regiment is named after one lord or ruler
        }
    }
    // "Catoa", "Marcoa": first names had an a put behind their o
    return " ".join(out.split(" ").map(@(w) ends(w, "oa") ? decl.genitiveFirst(cut(w, 1)) : w))
}

// every string and key below `node` with the old names replaced; tables and arrays are changed in place
function walk(node, names) {
    let swap = function(s) {
        local out = s
        foreach (n in names)
            if (out.indexof(n[0]) != null)
                out = out.replace(n[0], n[1])
        return out
    }
    if (typeof node == "array") {
        foreach (i, v in node) {
            if (typeof v == "string")
                node[i] = swap(v)
            else if (typeof v == "table" || typeof v == "array")
                walk(v, names)
        }
        return
    }
    foreach (k in node.keys()) {
        let v = node[k]
        if (typeof v == "table" || typeof v == "array")
            walk(v, names)
        let nv = typeof v == "string" ? swap(v) : v
        let nk = typeof k == "string" ? swap(k) : k
        if (nk != k && !(nk in node)) {
            node.$rawdelete(k)
            node[nk] <- nv
        }
        else if (nv != v)
            node[k] = nv
    }
}

function run() {
    let st = U.saved("unitNames", { next = {} })
    if (st?.endingsFixed)
        return 0
    let f = U.factionNamed("commonwealth")
    if (f == null)
        return 0
    let ps = pairs()
    let stemOf = require("ss63.battle_ledger").stemOf
    let names = {}      // old stem -> new stem
    let note = function(stem) {
        let want = fixed(stem, ps)
        if (want != stem)
            names[stem] <- want
        return want != stem
    }
    local n = 0
    for (local a = 0; a < f.armyCount; ++a) {
        let army = f.army(a)
        for (local u = 0; u < (army?.unitCount ?? 0); ++u) {
            let unit = army.unit(u)
            let name = unit?.name ?? ""
            let stem = stemOf(name)
            if (stem != null && stem != "" && note(stem)) {
                unit.name = name.replace(stem, names[stem])
                ++n
            }
        }
    }
    foreach (_, e in ::persistent?.honours.units ?? {})     // regiments that are gone keep their page
        if ((e?.stem ?? "") != "")
            note(e.stem)
    if (names.len() > 0) {
        let list = []
        foreach (k, v in names)
            list.append([k, v])
        foreach (key in ::persistent.keys())
            if (typeof ::persistent[key] == "table" || typeof ::persistent[key] == "array")
                walk(::persistent[key], list)
        println($"ss63 unit_names: {n} regiments renamed, {names.len()} names repaired")
    }
    st.endingsFixed <- true
    return n
}

return { run, fixed, pairs, walk }
