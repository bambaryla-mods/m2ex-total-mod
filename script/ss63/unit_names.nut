// Named regiments for the Commonwealth. Every Commonwealth unit without a name gets one, written to the unit's
// custom-name slot (Unit.name, which the save keeps). The second word comes from WHERE the unit was raised or
// from the realm's history, never from a random list:
//
//   infantry      "1. Pułk Pruski"                   {n} Pułk {realm region, masculine}     (Prussia)
//   archers       "56. Brygada Toruńska"             {n} Brygada {city, feminine}           (Toruń)
//   artillery     "11. Bateria Mazowiecka"           {n} Bateria {province, feminine}       (Masovia)
//   cavalry       "67. Chorągiew Króla Andrzeja Sapiehy"   {n} Chorągiew {title} {ruler, genitive}
//   handgunners   "13. Batalion Sapiehów"            {n} Batalion {surname of a lord of the region, plural}
//   volunteer     "1. Hufiec "Gdańsk""               {n} Hufiec "{town raised in}"   (the 7 volunteer_data types)
//
// Where: the army the unit stands in when it is named. In a settlement -> that city; otherwise its province and the
// realm region the province belongs to. No adjective on record -> the next level up (city -> province -> region) ->
// "Ochotniczy/Ochotnicza" (volunteer). Adjectives: unit_name_data.nut (gen_unit_name_data.py); the feminine form is
// the masculine with the final "i" turned into "a".
// Cavalry rulers and handgunner lords come from the chronicle module (rulers with the rank they held, lords born in
// or holding each realm region); one is picked at random. The title follows the rank: Duke "Księcia", Grand Duke
// "Wielkiego Księcia", King "Króla", High King "Nadkróla" (Baron "Barona" and Emperor "Cesarza" are in the table).
// Declension: polish_decl.nut.
//
// {n} counts up per kind for the whole campaign (persistent.unitNames.next), so a number is never handed out twice.
// A unit carrying a general (a lord's bodyguard) is named "Kompania Franciszka Zamoyskiego" instead: no number, the
// general's own name in the genitive, never his rank or title. It follows him if he is renamed.
// Ships are left alone. Other units that already have a name keep it.
//
// Honours (honours.nut): a company's name gets its first battle honour from honours.decorate on every sweep.
// Kind, from the unit's EDU record (a volunteer_data type first): siege -> artillery, cavalry -> cavalry; infantry whose primary weapon fires a
// bullet -> handgunners, fires anything else from 80 m or more -> archers (javelins and throwing axes fall short),
// otherwise infantry.
//
// When: a few ticks after any Commonwealth UnitTrained (so fort_recruit's escort copy is named, not the original
// it removes), at every Commonwealth turn start (mercenaries, spawned and captured units), and when the campaign
// map opens (the starting armies).
// Not a UI module: it only registers event handlers, so it is loaded at plugin load.

let U = require("ss63.util")
let math = require("math")
local seq = 0 // fallback when the math module has no rand(): walk the list instead
let rand = math?.rand ?? function() { return seq++ }

const FACTION = "commonwealth"
const SWEEP_DELAY = 5 // ticks after UnitTrained

let NOUNS = { infantry = "Pułk", archers = "Brygada", handgunners = "Batalion", cavalry = "Chorągiew", artillery = "Bateria",
    volunteer = "Hufiec" }
// Commonwealth rank (realm_titles: 0 Duke, 1 Grand Duke, 2-5 King / unions, 6 High King) -> genitive title
let TITLES = ["Księcia", "Wielkiego Księcia", "Króla", "Króla", "Króla", "Króla", "Nadkróla"]
const BARON = "Barona"      // not a Commonwealth rank; kept for rulers recorded with rank -1
const EMPEROR = "Cesarza"   // a continent crown (rulerGenitive); legacy records with rank 7
const VOLUNTEER = "Ochotniczy"
const COMPANY = "Kompania"

function say(msg) {
    println($"ss63.unit_names: {msg}")
}

function P() {
    return U.saved("unitNames", { next = {} })
}

function ordinal(n) {
    return $"{n}." // Polish style: "1. Pułk Mazowiecki"
}

// Names handed out before the switch to Polish numbering ("12th Pułk ..."): returns "12. Pułk ...", or null when
// the name is not one of those.
function polishNumber(name) {
    local i = 0
    while (i < name.len() && name[i] >= '0' && name[i] <= '9')
        ++i
    if (i == 0 || name.len() < i + 3 || name[i + 2] != ' ')
        return null
    let suffix = name.slice(i, i + 2)
    if (suffix != "st" && suffix != "nd" && suffix != "rd" && suffix != "th")
        return null
    return $"{name.slice(0, i)}.{name.slice(i + 2)}"
}

function kindOf(t) {
    if (t == null)
        return null
    if ((t.name ?? "") in require("ss63.volunteer_data").types)
        return "volunteer"
    let cat = t.category
    if (cat == ::Enum.UnitCategory.siege)
        return "artillery"
    if (cat == ::Enum.UnitCategory.cavalry)
        return "cavalry"
    if (cat != ::Enum.UnitCategory.infantry)
        return null // ships, handlers, monsters, non-combatants
    if (t.isMissile(0)) {
        let proj = t.projectileName(0) ?? ""
        if (proj.indexof("bullet") != null)
            return "handgunners"
        if ((t.range(0) ?? 0) >= 80)
            return "archers"
    }
    return "infantry"
}

function pick(list) {
    return list[rand() % list.len()]
}

function titleFor(rank) {
    if (rank < 0)
        return BARON
    if (rank >= TITLES.len())
        return rank == TITLES.len() ? EMPEROR : TITLES[TITLES.len() - 1]
    return TITLES[rank]
}

// the ruler's title in the genitive from a chronicle ruler record: a continent crown (caesar and up) makes a Cesarz,
// otherwise the base ladder; records written before the dominions (2026-12-03) have no baseRank, their rank was the base
function rulerGenitive(ru) {
    let crown = ru?.crown
    if (crown != null && crown != "dominus")
        return EMPEROR
    return titleFor(ru?.baseRank ?? ru.rank)
}

// Where the army stands: { city = settlement internal name | null, province = "Thorn_Province" | null, region = "Prussia" | null }
function placeOf(army) {
    let chron = require("ss63.chronicle")
    let r = army.regionId != null ? ::stratMap.region(army.regionId) : null
    if (r == null)
        return { city = null, province = null, region = null, settlement = null }
    local city = null
    let s = r.settlement
    if (s != null && army.tileX != null && s.tileX == army.tileX && s.tileY == army.tileY)
        city = s.name
    return { city = city, province = r.name, region = chron.realmRegionOf(r.name), settlement = s }
}

// masculine adjective for the first level that has one, feminine form when asked
function adjective(place, levels, feminine) {
    let d = require("ss63.unit_name_data")
    foreach (lv in levels) {
        local adj = null
        if (lv == "city" && place.city != null)
            adj = d.cities?[place.city]
        else if (lv == "province" && place.province != null)
            adj = d.provinces?[place.province]
        else if (lv == "region" && place.region != null)
            adj = d.regions?[place.region]
        if (adj != null)
            return feminine ? require("ss63.polish_decl").feminine(adj) : adj
    }
    return null
}

function secondWord(kind, place) {
    let decl = require("ss63.polish_decl")
    local w = null
    if (kind == "infantry")
        w = adjective(place, ["region", "province"], false)
    else if (kind == "archers")
        w = adjective(place, ["city", "province", "region"], true)
    else if (kind == "artillery")
        w = adjective(place, ["province", "region"], true)
    else if (kind == "handgunners") {
        let lords = place.region != null ? require("ss63.chronicle").lordsOf(place.region) : []
        if (lords.len() > 0)
            w = decl.pluralGenitive(pick(lords).last)
    }
    else if (kind == "volunteer") {
        // the town that raised the company, as shown (Polish while the Commonwealth holds it); its province's town
        // when it is named in the field
        let shown = place.settlement != null ? require("ss63.city_names").baseOf(place.settlement) : null
        if (shown != null && shown != "")
            return $"\"{shown}\""
    }
    else if (kind == "cavalry") {
        let rulers = require("ss63.chronicle").rulers()
        if (rulers.len() > 0) {
            let ru = pick(rulers)
            let full = ru.last == "" ? ru.first : $"{ru.first} {ru.last}"
            w = $"{rulerGenitive(ru)} {decl.genitive(full)}"
        }
    }
    if (w != null)
        return w
    return kind == "infantry" || kind == "handgunners" || kind == "cavalry" || kind == "volunteer" ? VOLUNTEER : decl.feminine(VOLUNTEER)
}

// "Franciszek Zamoyski" -> "Franciszka Zamoyskiego"; "Jan z Bedkowic" -> "Jana z Bedkowic" (a lowercase particle starts
// the part that stays as it is)
function genitiveName(full) {
    let decl = require("ss63.polish_decl")
    local rest = full
    local out = ""
    local frozen = false
    local first = true
    while (rest.len() > 0) {
        local w = rest
        let sp = rest.indexof(" ")
        if (sp != null) {
            w = rest.slice(0, sp)
            rest = rest.slice(sp + 1)
        }
        else
            rest = ""
        if (w == "")
            continue
        local piece = w
        if (first)
            piece = decl.genitiveFirst(w)
        else if (frozen || (w[0] >= 'a' && w[0] <= 'z'))
            frozen = true
        else
            piece = decl.genitiveLast(w)
        out = first ? piece : $"{out} {piece}"
        first = false
    }
    return out
}

// A lord's bodyguard is "Kompania Franciszka Zamoyskiego": the general's name (no rank, no title, no number).
function bodyguardName(unit) {
    let rec = unit.general?.record
    if (rec == null)
        return null
    let nm = require("ss63.region_titles").baseName(rec)
    if (nm == "")
        return null
    let plain = $"{COMPANY} {genitiveName(nm)}"
    try {
        let l = require("ss63.labels").ensureLabel(rec)
        if (l != "")
            return require("ss63.honours").decorate($"bg:{l}", plain)
    }
    catch (_e) {}
    return plain
}

function nameFor(kind, place) {
    let next = P().next
    let n = next?[kind] ?? 1
    next[kind] <- n + 1
    return $"{ordinal(n)} {NOUNS[kind]} {secondWord(kind, place)}"
}

function sweep() {
    let f = U.factionNamed(FACTION)
    if (f == null)
        return
    require("ss63.chronicle").update() // rulers and lords must be current (the first sweep runs before chronicle's own)
    local named = 0
    for (local a = 0; a < f.armyCount; ++a) {
        let army = f.army(a)
        if (army == null)
            continue
        local place = null // worked out once per army, and only if a unit needs a name
        for (local u = 0; u < army.unitCount; ++u) {
            let unit = army.unit(u)
            if (unit == null)
                continue
            if (unit.isGeneralUnit || unit.general != null) { // isGeneralUnit reads false for some bodyguards; general is set
                let want = bodyguardName(unit) // re-checked every sweep: the general may have been renamed
                if (want != null && unit.name != want) {
                    unit.name = want
                    named++
                }
                continue
            }
            let old = unit.name ?? ""
            if (old != "") {
                let fixed = polishNumber(old)
                if (fixed != null)
                    unit.name = fixed
                continue
            }
            let kind = kindOf(unit.type)
            if (kind == null)
                continue
            if (place == null)
                place = placeOf(army)
            unit.name = nameFor(kind, place)
            named++
        }
    }
    if (named > 0)
        say($"named {named} unit(s)")
}

local countdown = -1 // ticks until the next sweep; -1 = none due

::events.on("UnitTrained", function(e) {
    if (e?.faction?.name == FACTION && countdown < 0)
        countdown = SWEEP_DELAY
})

::events.on("FactionTurnStart", function(e) {
    if (e?.faction?.name == FACTION)
        countdown = 0
})

// the starting armies (and anything a save carries unnamed): one sweep per campaign once its map is up
U.onMapReady("unit_names", function() {
    try { require("ss63.unit_name_repair").run() } catch (err) { error($"ss63 unit_names: repair failed: {err}\n") }
    countdown = 0
})

::events.on("campaignTick", function(...) {
    if (countdown < 0)
        return
    if (countdown-- > 0)
        return
    try {
        sweep()
    }
    catch (err) {
        say($"sweep failed: {err}")
    }
})

return { sweep, rulerGenitive }
