// Polish declension helpers for unit names. Pure functions, no game state; safe to require anywhere.
//   feminine("Pruski")            -> "Pruska"
//   genitive("Andrzej Sapieha")   -> "Andrzeja Sapiehy"      (first name and surname, singular)
//   pluralGenitive("Sapieha")     -> "Sapiehów"              (possessive plural: "Batalion Sapiehów")
// Rules cover Slavic names; foreign names (Smith, Orwell) fall through to the "+a" / "+ów" defaults.
// Only the ENDING bytes are inspected, so UTF-8 diacritics in the stem are harmless.

let FIRST_GEN = { // exceptions to the first-name rules
    "Paweł" : "Pawła", "Jerzy" : "Jerzego", "Michał" : "Michała", "Mikołaj" : "Mikołaja", "Józef" : "Józefa",
    "Kuba" : "Kuby", "Bogdan" : "Bogdana"
}
let LAST_GEN = { "Wróbel" : "Wróbla", "Kozioł" : "Kozła", "Pies" : "Psa" }
let LAST_PL = { "Wróbel" : "Wróbli", "Kozioł" : "Kozłów" }

function ends(s, suffix) {
    let n = s.len()
    let k = suffix.len()
    return n >= k && s.slice(n - k) == suffix
}

function cut(s, k) {
    return s.slice(0, s.len() - k)
}

function adjectival(s) { // Potocki, Kowalski, Dąbrowski, Zbaraski
    return ends(s, "ski") || ends(s, "cki") || ends(s, "zki")
}

function feminine(adj) {
    return ends(adj, "i") ? cut(adj, 1) + "a" : adj
}

function genitiveFirst(s) {
    if (s in FIRST_GEN)
        return FIRST_GEN[s]
    if (ends(s, "ek"))
        return cut(s, 2) + "ka"
    if (ends(s, "y"))
        return cut(s, 1) + "ego"
    if (ends(s, "i"))
        return s + "ego"
    if (ends(s, "a"))
        return cut(s, 1) + "y"
    return s + "a"
}

function genitiveLast(s) {
    if (s in LAST_GEN)
        return LAST_GEN[s]
    if (adjectival(s))
        return s + "ego" // Zamoyski -> Zamoyskiego
    if (ends(s, "y") && !ends(s, "ky") && !ends(s, "gy"))
        return cut(s, 1) + "ego" // Czarny -> Czarnego
    if (ends(s, "ek"))
        return cut(s, 2) + "ka"
    if (ends(s, "a")) {
        let stem = cut(s, 1)
        return stem + ((ends(stem, "k") || ends(stem, "g")) ? "i" : "y")
    }
    if (ends(s, "ko") || ends(s, "go"))
        return cut(s, 1) + "i"
    if (ends(s, "e"))
        return s // foreign surnames in -e do not decline (Mandeville)
    return s + "a"
}

// "Andrzej Sapieha" -> "Andrzeja Sapiehy"; a single word is treated as a first name.
function genitive(full) {
    let sp = full.indexof(" ")
    if (sp == null)
        return genitiveFirst(full)
    return $"{genitiveFirst(full.slice(0, sp))} {genitiveLast(full.slice(sp + 1))}"
}

function pluralGenitive(s) {
    if (s in LAST_PL)
        return LAST_PL[s]
    if (adjectival(s))
        return cut(s, 1) + "ich"
    if (ends(s, "y") && !ends(s, "ky") && !ends(s, "gy"))
        return s + "ch"
    if (ends(s, "ek"))
        return cut(s, 2) + "ków"
    if (ends(s, "a") || ends(s, "o"))
        return cut(s, 1) + "ów"
    return s + "ów"
}

return { feminine, genitive, genitiveFirst, genitiveLast, pluralGenitive }
