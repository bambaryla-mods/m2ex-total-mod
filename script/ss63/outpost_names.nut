// What a new outpost is called (2026-12-21, user's rules). No events, no state: safe to require anywhere.
//   fortress  "Twierdza", "Forteca", "Zamek" or "Kamieniec Gniew"      village  "Gniew"
//   foundry   "Huta" or "Odlewnia Gniew"      monastery  "Monastyr" or "Klasztor Gniew"      muster  "Obóz" or "Fort Gniew"
//   inn       "Karczma u Zamoyskiego", "Gościniec u Zamoyskiego"   the general whose army builds it
//   manor     "Dwór Sapiehów", "Pałac Panów z Olesnicy"            the houses of the realm region (chronicle.lordsOf, as
//                                                                  the handgunners' "Batalion Sapiehów")
// Gniew = a small place of the province's realm region (village_names.nut, edited by hand). A place is used once, by any
// kind; when a region has none left they come round again with "II".
//
//   proposals(kindId, prov, ch)   free names, best first, never empty; ch = the building general or null

let U = require("ss63.util")
let decl = require("ss63.polish_decl")

let WORDS = { fortress = ["Twierdza ", "Forteca ", "Zamek ", "Kamieniec "], foundry = ["Huta ", "Odlewnia "],
    monastery = ["Monastyr ", "Klasztor "], muster = ["Obóz ", "Fort "], village = [""] }
let ROMAN = ["", " II", " III", " IV", " V", " VI", " VII", " VIII", " IX", " X"]

// is `word` in `text` with nothing but a space, a comma or the end around it? ("Mir" is not in "Mirów")
function hasWord(text, word) {
    local at = text.indexof(word)
    while (at != null) {
        let end = at + word.len()
        if ((at == 0 || text[at - 1] == ' ') && (end == text.len() || text[end] == ' ' || text[end] == ','))
            return true
        at = text.indexof(word, at + 1)
    }
    return false
}

// the names of every outpost that stands and of every one being built
function taken() {
    let out = (::persistent?.outposts?.sites ?? {}).values().map(@(e) e.shown)
    foreach (_, b in require("ss63.castles").S()?.building ?? {})
        if (b?.shown != null)
            out.append(b.shown)
    return out
}

function regionOf(prov) {
    return U.realms().byProvince?[prov]?.name
}

function places(prov) {
    let line = require("ss63.village_names")?[regionOf(prov)]
    let out = line == null ? [] : line.split(",").map(@(n) n.strip()).filter(@(n) n != "")
    return out.len() > 0 ? out : [require("ss63.castle_data").prov?[prov]?.name ?? " ".join(prov.split("_").filter(@(w) w != "Province"))]
}

function hash(text) {
    local h = 0
    foreach (c in text)
        h = (h * 31 + c) % 10007
    return h
}

// each province starts somewhere else in its region's list, so neighbours do not all begin with the same place
function turned(list, prov) {
    let k = hash(prov) % list.len()
    return list.slice(k).extend(list.slice(0, k))
}

// "Zamoyski", "Wittgenstein" of "von Wittgenstein", "" for one known only by his seat ("z Olesnicy")
function surname(last) {
    let sp = last.indexof(" ")
    if (last == "" || last[0] < 'a' || last[0] > 'z' || sp == null)
        return last
    return decl.seated(last) ? "" : last.slice(sp + 1)
}

// "Zamoyskiego", or "Prosimira" for a general without a surname; null without a general
function innkeeper(ch) {
    let last = surname(ch?.record?.displayLastName ?? "")
    if (last != "")
        return decl.genitiveLast(last)
    let first = ch?.record?.displayFirstName ?? ""
    return first == "" ? null : decl.genitiveFirst(first)
}

// "Sapiehów", "Zamoyskich", "Panów z Olesnicy": the houses of the region, else the builder's own
function houses(prov, ch) {
    let region = regionOf(prov)
    let lasts = region == null ? [] : require("ss63.chronicle").lordsOf(region).map(@(l) l.last)
    lasts.append(ch?.record?.displayLastName ?? "")
    let out = []
    foreach (l in lasts) {
        let h = l == "" ? null : decl.pluralGenitive(decl.seated(l) ? l : surname(l))
        if (h != null && out.indexof(h) == null)
            out.append(h)
    }
    return out
}

// the first round in which any of `names` is free: "Karczma u Zamoyskiego", then "Karczma u Zamoyskiego II"
function rounds(names, used) {
    foreach (r in ROMAN) {
        let free = names.map(@(n) $"{n}{r}").filter(@(n) used.indexof(n) == null)
        if (free.len() > 0)
            return free
    }
    return names
}

function proposals(kindId, prov, ch = null) {
    let used = taken()
    if (kindId == "inn") {
        let who = innkeeper(ch)
        if (who != null)
            return rounds([$"Karczma u {who}", $"Gościniec u {who}"], used)
    }
    if (kindId == "manor") {
        let hs = houses(prov, ch)
        if (hs.len() > 0)
            return rounds(hs.map(@(h) $"Dwór {h}").extend(hs.map(@(h) $"Pałac {h}")), used)
    }
    // an inn or manor nobody can be named after takes a place too
    let words = WORDS?[kindId] ?? (kindId == "inn" ? ["Karczma ", "Gościniec "] : ["Dwór ", "Pałac "])
    let all = turned(places(prov), prov)
    let h = hash(prov)
    // every place once, the kind's words taking turns ("Huta Gniew", "Odlewnia Puck"...), then again with the next word
    let named = function(free) {
        let out = []
        for (local r = 0; r < words.len(); ++r)
            foreach (i, p in all)
                if (free(p))
                    out.append($"{words[(h + i + r) % words.len()]}{p}")
        return out
    }
    let fresh = named(@(p) used.findindex(@(u) hasWord(u, p)) == null)
    return fresh.len() > 0 ? fresh : rounds(named(@(_p) true), used)
}

return { proposals, hasWord, places, regionOf }
