// Realm titles: faction display name, ruler title, ruler ancillary and king's purse follow how much a faction holds.
// See the "Realms" plan, Phase B. Ladders per ruleset (dunedain, northmen, southmen, orcs, elves, dwarves, europa, imperium,
// commonwealth) are built in evaluate(); the data (cores, coreSets, rulesets, purseTiers) is script/ss63/realm_data.nut.
//
// State (saved): ::persistent.realms[factionName] = { rank, name, title, held, pending, turns, basePurse, appliedBonus }
//   the Commonwealth's entry also has won (dominion ids, in the order won), crown (null or a dominion crown) and culm
//   (completed continent ids): the dominion ranks above the Nadkrol, ss63/dominions.nut (2026-12-03). Its rank is 0-37.
//   mixKey: a same-rank change of base / continents that is still waiting out its delay (mixDelay).
// Text overrides (displayName is saved, the leader-title text is not) are re-applied on every map open (util.onMapOpen).
// Not a UI module: only registers event handlers; touches no game state at the top level.

let D = require("ss63.realm_data")
let U = require("ss63.util")
let DOM = require("ss63.dominions")

const PROMOTE_TURNS = 5
const DEMOTE_TURNS = 15

let DUNEDAIN = ["gondor", "arnor", "amroth"]
let ELVES = ["eldar", "silvan", "galadhrim", "lindon"]   // lindon: ME plan 5 (2026-11-25); the evil Noldor (noldor) are not
let DWARVES = ["norgebor", "alpenluin", "laconum", "svart"]
let CW_SETS = [["lithuania", "Litwa"], ["ruthenia", "Ruś"], ["hungary", "Węgry"]]
// adjective of each nation inside a "Rzeczpospolita Polsko-..." name: [form before another one, last form]
let CW_ADJ = { lithuania = ["Litewsko", "Litewska"], ruthenia = ["Rusko", "Ruska"], hungary = ["Węgiersko", "Węgierska"] }
let CW_CROWNS = ["duke", "grandduke", "king", "union", "union2", "grand", "intermare"]
let IMMEDIATE = { europa = true, imperium = true }

function clamp(v, lo, hi) {
    return v < lo ? lo : (v > hi ? hi : v)
}

function join(sep, arr) {
    local out = ""
    foreach (i, x in arr)
        out += (i > 0 ? sep : "") + x
    return out
}

function say(msg) {
    println($"ss63 realms: {msg}")
}

function P() {
    return U.saved("realms", {})
}

function held(owned, ids) {
    if (ids == null || ids.len() == 0)
        return false
    foreach (id in ids) {
        if (!(id in owned))
            return false
    }
    return true
}

function baseOf(fname) {
    return D.rulesets?[fname]?.stem ?? fname
}

function coreHeld(owned, fname) {
    return held(owned, D.cores?[fname])
}

function heldNames(owned, list) { // faction names in list whose own core is held
    let out = []
    foreach (n in list) {
        if (coreHeld(owned, n))
            out.append(n)
    }
    return out
}

function res(rank, name, title, heldText = "") {
    return { rank = rank, name = name, title = title, held = heldText }
}

function dunedain(c) {
    let ownIsDun = DUNEDAIN.indexof(c.fname) != null
    let heldCores = heldNames(c.owned, DUNEDAIN)
    if (heldCores.len() >= 3)
        return res(6, "Eneidain Empire", "Emperor %S")
    if (c.n >= 30) {
        if (c.fname == "adunaim")
            return res(5, "Dominion of Adunaim", "Emperor %S")
        return res(5, $"Empire of {c.stem}", "Emperor %S")
    }
    local others = []
    foreach (x in heldCores) {
        if (x != c.fname)
            others.append(x)
    }
    if (others.len() >= 1 && (!ownIsDun || heldCores.indexof(c.fname) != null))
        return res(4, $"High Kingdom of {c.stem} and {baseOf(others[0])}", "High King %S")
    if (ownIsDun && heldCores.indexof(c.fname) != null)
        return res(3, $"Kingdom of {c.stem}", "King %S")
    if (c.fname == "adunaim" && coreHeld(c.owned, c.fname))   // ME plan 5: Dol Amroth's lands are their kingdom
        return res(3, $"Kingdom of {c.stem}", "King %S")
    if (c.n >= 10)
        return res(2, "Grand Duchy of " + c.stem, "Grand Duke %S")
    if (c.n >= 5)
        return res(1, $"Duchy of {c.stem}", "Duke %S")
    return res(0, $"Barony of {c.capital}", "Baron %S")
}

function northmen(c) {
    if (c.n >= 30)
        return res(4, $"Hegemony of {c.stem}", "Hegemon %S")
    if (D.cores?[c.fname] != null && coreHeld(c.owned, c.fname)) {
        if (c.fname == "thorns") // lore.md: the Tsardom of Thorns (2026-11-16)
            return res(3, "Tsardom of Thorns", "Tsar %S")
        return res(3, $"Dominion of {c.stem}", "King %S")
    }
    if (c.n >= 10)
        return res(2, $"Grand Principality of {c.stem}", "Grand Prince %S")
    if (c.n >= 5)
        return res(1, $"Principality of {c.stem}", "Prince %S")
    return res(0, $"County of {c.stem}", "Count %S")
}

function orcs(c) {
    if (c.n >= 30)
        return res(3, $"Legions of {c.stem}", "Dread Lord %S")
    if (c.n >= 10)
        return res(2, $"Host of {c.stem}", "Overlord %S")
    if (c.n >= 5)
        return res(1, $"Hordes of {c.stem}", "Warlord %S")
    return res(0, $"Warband of {c.stem}", "Warboss %S")
}

// Angmar (Dominion of the North): its own Angmari faith and crown, not a Northmen realm (2026-11-14)
function angmari(c) {
    if (c.n >= 30)
        return res(4, $"Dominion of {c.stem}", "Sorcerer-King %S")
    if (D.cores?[c.fname] != null && coreHeld(c.owned, c.fname))
        return res(3, $"Kingdom of {c.stem}", "Sorcerer-King %S")
    if (c.n >= 10)
        return res(2, $"Realm of the Iron Crown", "Iron Lord %S")
    if (c.n >= 5)
        return res(1, $"Marches of {c.stem}", "Warden %S")
    return res(0, $"Hold of {c.capital}", "Thane %S")
}

// Harad: the Southmen (not Northmen). Tribe -> Tribes -> Confederacy -> Kingdom (their core) -> Empire
function southmen(c) {
    if (c.n >= 30)
        return res(4, $"Empire of {c.stem}", "Emperor %S")
    if (D.cores?[c.fname] != null && coreHeld(c.owned, c.fname))
        return res(3, $"Kingdom of {c.stem}", "King %S")
    if (c.n >= 10)
        return res(2, $"Serpent Confederacy of {c.stem}", "Serpent Lord %S")
    if (c.n >= 5)
        return res(1, $"Tribes of {c.stem}", "High Chieftain %S")
    return res(0, $"Tribe of {c.capital}", "Chieftain %S")
}

function elves(c) {
    if (c.n >= 30)
        return res(6, $"Alliance of {c.stem}", "High King %S")
    let heldCores = heldNames(c.owned, ELVES)
    let ownHeld = heldCores.indexof(c.fname) != null
    if (heldCores.len() >= 3)
        return res(5, "Elven Grand Confederation", "High King %S")
    if (ownHeld && heldCores.len() >= 2) {
        local other = ""
        foreach (x in heldCores) {
            if (x != c.fname)
                other = x
        }
        return res(4, $"Elven Confederation of {c.stem} and {baseOf(other)}", "High King %S")
    }
    if (ownHeld)
        return res(3, $"Union of {c.stem}", "High King %S")
    if (c.n >= 10)
        return res(2, $"Federation of {c.stem}", "High Archon %S")
    if (c.n >= 5)
        return res(1, $"Republic of {c.stem}", "Archon %S")
    return res(0, $"City State of {c.capital}", "Lord %S")
}

// The Noldor (faction id noldor, formerly eregion): a supremacist state on its own lands, never in an Elven union (user 2026-11-25: fascist naming)
function noldor(c) {
    if (c.n >= 30)
        return res(4, $"Thousand-Year Realm of the {c.stem}", "Eternal Leader %S")
    if (coreHeld(c.owned, c.fname))
        return res(3, $"Greater {c.stem} Realm", "Supreme Leader %S")
    if (c.n >= 10)
        return res(2, $"{c.stem} State", "Leader %S")
    if (c.n >= 5)
        return res(1, $"{c.stem} Front", "Commandant %S")
    return res(0, $"Vanguard of {c.capital}", "Commissioner %S")
}

// Dunland: hill clans that league and confederate (user 2026-11-25: tribes, confederation style)
function tribes(c) {
    if (c.n >= 30)
        return res(4, "Great Confederation of the Hill Tribes", "High Chief of All Clans %S")
    if (coreHeld(c.owned, c.fname))
        return res(3, $"Confederation of {c.stem}", "Chief of Chiefs %S")
    if (c.n >= 10)
        return res(2, $"Tribal League of {c.stem}", "High Chieftain %S")
    if (c.n >= 5)
        return res(1, $"Clans of {c.stem}", "Clan Chief %S")
    return res(0, $"Clan of {c.capital}", "Chieftain %S")
}

// Khand (variags): a steppe horde (user 2026-11-25: Golden Horde style)
function horde(c) {
    if (c.n >= 30)
        return res(4, $"Great Khaganate of {c.stem}", "Khagan %S")
    if (coreHeld(c.owned, c.fname))
        return res(3, $"Golden Horde of {c.stem}", "Khan of the Golden Horde %S")
    if (c.n >= 10)
        return res(2, $"Khanate of {c.stem}", "Great Khan %S")
    if (c.n >= 5)
        return res(1, $"Horde of {c.stem}", "Khan %S")
    return res(0, $"Ulus of {c.capital}", "Bey %S")
}

// Rhudaur: a Northmen clan, Hudson Bay since the faction moves 2026-12-18 (user 2026-11-25: a Norse ladder)
function norse(c) {
    if (c.n >= 30)
        return res(4, $"High Kingdom of {c.stem}", "Overking %S")
    if (coreHeld(c.owned, c.fname))
        return res(3, $"Kingdom of {c.stem}", "Konung %S")
    if (c.n >= 10)
        return res(2, $"Great Jarldom of {c.stem}", "High Jarl %S")
    if (c.n >= 5)
        return res(1, $"Jarldom of {c.stem}", "Jarl %S")
    return res(0, $"Hold of {c.capital}", "Hersir %S")
}

// the two realms of the Americas (2026-12-18): a republic of Consuls, and a crown over four peoples
function republic(c) {
    if (c.n >= 30)
        return res(4, $"Great Republic of {c.stem}", "Lord Protector %S")
    if (coreHeld(c.owned, c.fname))
        return res(3, $"Commonweal of {c.stem}", "First Consul %S")
    if (c.n >= 10)
        return res(2, $"United Provinces of {c.stem}", "First Consul %S")
    return res(c.n >= 5 ? 1 : 0, $"Republic of {c.stem}", "First Consul %S")
}

function crown(c) {
    if (c.n >= 30)
        return res(4, $"Empire of {c.stem}", "Emperor %S")
    if (coreHeld(c.owned, c.fname))
        return res(3, $"High Crown of {c.stem}", "High King %S")
    if (c.n >= 10)
        return res(2, $"United Crowns of {c.stem}", "King %S")
    return res(c.n >= 5 ? 1 : 0, $"Crown of {c.stem}", "King %S")
}

function dwarves(c) {
    if (heldNames(c.owned, DWARVES).len() >= 3)
        return res(5, "All-Federation of the Dwarves", "High King %S")
    if (c.n >= 30)
        return res(4, $"Supremacy of {c.stem}", "High King %S")
    if (coreHeld(c.owned, c.fname))
        return res(3, $"Grand Halls of {c.stem}", "King %S")
    if (c.n >= 10)
        return res(2, $"Mighty Holds of {c.stem}", "High Lord %S")
    if (c.n >= 5)
        return res(1, $"Strongholds of {c.stem}", "Lord %S")
    return res(0, $"Mines of {c.capital}", "Thane %S")
}

function europa(c) {
    local rank = 0
    if (held(c.owned, D.coreSets?.europa?.magna))
        rank = 2
    else if (held(c.owned, D.coreSets?.europa?.individa))
        rank = 1
    let old = P()?[c.fname]
    if (old != null && old.rank > rank)
        rank = old.rank // ratchet: never reverts
    if (rank >= 2)
        return res(2, "Magna Europa", "Chancellor %S")
    if (rank == 1)
        return res(1, "Europa Individa", "Chancellor %S")
    return res(0, "Paneuropean Revolution", "Revolutionary Head %S")
}

// the base ladder 0-6 (Ksiaze .. Nadkrol); commonwealth() adds the dominions on top
function cwBase(c) {
    local sets = []
    local labels = []
    foreach (s in CW_SETS) {
        if (held(c.owned, D.coreSets?.commonwealth?[s[0]])) {
            sets.append(s[0])
            labels.append(s[1])
        }
    }
    local inter = held(c.owned, D.coreSets?.commonwealth?.intermare)
    if (inter)
        labels.append("Międzymorze")
    let heldText = labels.len() > 0 ? join(", ", labels) : ""
    if (!coreHeld(c.owned, c.fname)) {
        if (c.n >= 10)
            return res(1, "Wielkie Księstwo Polskie", "Wielki Książę %S", heldText)
        return res(0, "Księstwo Polskie", "Książę %S", heldText)
    }
    if (sets.len() == 0)
        return res(2, "Królestwo Polskie", "Król Polski %S", heldText)
    local parts = []
    local nameParts = []
    let last = sets[sets.len() - 1]
    foreach (s in sets) {
        if (s == "lithuania") {
            parts.append("Wielki Książę Litewski")
            nameParts.append(CW_ADJ.lithuania[sets.len() == 1 || last == "lithuania" ? 1 : 0])
        }
        else if (s == "ruthenia") {
            parts.append("Kniaź Rusi")
            nameParts.append(CW_ADJ.ruthenia[sets.len() == 1 || last == "ruthenia" ? 1 : 0])
        }
        else {
            parts.append("Król Węgier")
            nameParts.append(CW_ADJ.hungary[sets.len() == 1 || last == "hungary" ? 1 : 0])
        }
    }
    if (sets.len() == 3) {
        if (inter)
            return res(6, "Wielka Rzeczpospolita Międzymorza", "Nadkról %S", heldText)
        return res(5, "Wielka Rzeczpospolita", "Król Polski %S, " + join(", ", parts), heldText)
    }
    let nm = "Rzeczpospolita Polsko-" + join("-", nameParts)
    return res(sets.len() == 1 ? 3 : 4, nm, "Król Polski %S, " + join(", ", parts), heldText)
}

// rank = base + fully held dominions; the won order is the saved one, newly held dominions go to its end
function commonwealth(c) {
    return DOM.apply(cwBase(c), DOM.updateWon(P()?[c.fname]?.won, DOM.heldIds(c.owned)))
}

// The title the faction qualifies for right now. Returns null for factions outside the rulesets.
function evaluate(faction) {
    if (faction == null)
        return null
    let fname = faction.name
    let rs = D.rulesets?[fname]
    if (rs == null)
        return null
    if (rs.ruleset == "imperium")
        return res(0, "Imperium of Man", "Emperor of Mankind %S")
    let owned = U.ownedProvinces(faction)
    local n = 0
    foreach (k, v in owned)
        n++
    local cap = null
    try {
        // the city part only: city_names shows "Gdańsk, Prussia" on the map
        cap = require("ss63.city_names").baseOf(faction.capital)
    }
    catch (e) {}
    let c = { fname = fname, stem = rs.stem, n = n, owned = owned, capital = (cap != null && cap != "") ? cap : rs.stem }
    // Quirrel has no switch statement
    let ladders = { dunedain, northmen, southmen, angmari, orcs, elves, dwarves, europa, commonwealth, noldor, tribes, horde, norse, republic, crown }
    let ladder = ladders?[rs.ruleset]
    return ladder == null ? null : ladder(c)
}

// --- applying -----------------------------------------------------------------------------------------------

local warned = {}
function warnOnce(key, msg) {
    if (key in warned)
        return
    warned[key] <- true
    say(msg)
}

// "King %S, Grand Duke of Lithuania" + "Jan" -> "King Jan, Grand Duke of Lithuania"
function fmtTitle(title, name) {
    let at = title.indexof("%S")
    return at == null ? title : title.slice(0, at) + name + title.slice(at + 2)
}

// "King %S, Grand Duke of Lithuania" -> "King, Grand Duke of Lithuania" (the tooltip has no name to put in)
function bareTitle(title) {
    let at = title.indexof(" %S")
    return at == null ? title : title.slice(0, at) + title.slice(at + 3)
}

function personalName(rec) {
    let first = rec.displayFirstName ?? ""
    let last = rec.displayLastName ?? ""
    return last == "" ? first : (first == "" ? last : $"{first} {last}")
}

// A Regent who handed the crown over keeps the was-leader bit 4 (reigns.unseat). When the engine makes him heir again,
// it names a man with heir + was-leader (status 6) from the LEADER key - "Senior Duke Jerzy", or the full king title
// once setText has rewritten it. The heir is the Kanclerz: drop bit 4 and name him the way the engine names an heir
// (EMT_COMMONWEALTH_FACTION_HEIR_NAME = "Kanclerz %S", first name only). 2026-11-26
// The same goes for an ex-Regent who is NOT heir (user 2026-11-28: "he is still called a king"): bit 4 alone also
// names him from the leader key, so a plain ex-Regent general was shown with the king's title. Drop bit 4, give him
// his own name back and let region_titles put his rank and region title in front again.
function fixHeir(f, e) {
    try {
        let leader = f.leader
        local renamed = false
        for (local i = 0; i < f.characterRecordCount; ++i) {
            let rec = f.characterRecord(i)
            if (rec == null || !rec.isAlive)
                continue
            if (leader != null && rec.index == leader.index && rec.generation == leader.generation)
                continue
            let cur = rec.displayName ?? ""
            let at = (e?.title ?? "").indexof("%S")
            let kingPre = at != null && at > 0 ? e.title.slice(0, at) : null
            let wasLeader = (rec.status & 4) != 0
            let kingly = cur.indexof("Senior Duke ") == 0 || cur.indexof("Regent ") == 0 || (kingPre != null && cur.indexof(kingPre) == 0)
            if (!wasLeader && !kingly)
                continue
            if (wasLeader)
                rec.status = rec.status & ~4
            let first = rec.displayFirstName ?? ""
            let want = rec.isHeir() ? $"Kanclerz {first != "" ? first : personalName(rec)}" : personalName(rec)
            if (want != "" && cur != want)
                rec.displayName = want
            if (!rec.isHeir())
                renamed = true
            say($"{rec.isHeir() ? "heir" : "ex-leader"} {rec.label}: '{cur}' -> '{want}' (status {rec.status})")
        }
        if (renamed)
            try { require("ss63.region_titles").reapplyNames() } catch (err) { say($"region names failed: {err}") }
    }
    catch (err) {
        warnOnce("heir_" + f.name, $"could not fix the heir of {f.name}: {err}")
    }
}

function applyText(f, e) {
    f.displayName = e.name
    let key = "EMT_" + f.name.toupper() + "_FACTION_LEADER_NAME"
    local ok = false
    try {
        ok = ::game.setText(key, e.title)
    }
    catch (err) {
        ok = false
    }
    if (!ok) {
        try {
            ok = ::scripting.setTextTable(key, e.title, ::Enum.StringTable.expanded)
        }
        catch (err) {
            ok = false
        }
        if (!ok)
            warnOnce("text_" + key, $"could not set text {key}")
    }
    // The engine builds the leader's name from that text only when the leader changes (the Phase 0 probe: the text
    // became "Baron %S" but the leader still read "Steward Denethor"), so the current leader is re-titled here.
    try {
        let l = f.leader
        if (l != null) {
            // while the Sejm sits (reigns.nut) the engine's heir only holds the crown as Regent
            let regent = f.name == "commonwealth" ? (::persistent?.reigns?.pending?.regent ?? "") : ""
            let want = regent != "" && (l.label ?? "") == regent ? $"Regent {personalName(l)}" : fmtTitle(e.title, personalName(l))
            if (want != "" && l.displayName != want)
                l.displayName = want
        }
    }
    catch (err) {
        warnOnce("leader_" + f.name, $"could not re-title the leader of {f.name}: {err}")
    }
    if (f.name == "commonwealth")
        fixHeir(f, e)
}

// crown: the Commonwealth's dominion crown (dominus / caesar / imperator / augustus / mundi) or null for the base ones
function ancillaryName(ruleset, rank, crown = null) {
    if (ruleset == "commonwealth")
        return "cw_crown_" + (crown ?? CW_CROWNS[clamp(rank, 0, CW_CROWNS.len() - 1)])
    return $"realm_rank_{rank + 1}"
}

function setCwDescription(e) {
    try {
        let a = ::vnv.ancillary(ancillaryName("commonwealth", e.rank, e?.crown))
        if (a == null)
            return
        let h = e.held != "" ? e.held : "brak"
        a.description = $"{e.name}. Władca państwa, tytułowany: {bareTitle(e.title)}. Ziemie: {h}."
    }
    catch (err) {
        warnOnce("cwdesc", $"cw description failed: {err}")
    }
}

function isRealmAncillary(name) {
    if (name == null)
        return false
    return (name.len() >= 11 && name.slice(0, 11) == "realm_rank_") || (name.len() >= 9 && name.slice(0, 9) == "cw_crown_")
}

function swapAncillary(f, e, leader) {
    if (leader == null)
        leader = f.leader
    if (leader == null)
        return
    let ruleset = D.rulesets[f.name].ruleset
    let want = ancillaryName(ruleset, e.rank, e?.crown)
    if (ruleset == "commonwealth")
        setCwDescription(e)
    if (::vnv.ancillary(want) == null) {
        warnOnce("anc_" + want, $"ancillary {want} not in the data files yet, skipping")
        return
    }
    if (leader.hasAncillary(want))
        return
    let old = []
    for (local i = 0; i < leader.ancillaryCount; ++i) {
        let a = leader.getAncillary(i)
        if (a != null && isRealmAncillary(a.name))
            old.append(a)
    }
    foreach (a in old)
        leader.removeAncillary(a)
    leader.addAncillary(want)
}

function applyPurse(f, e) {
    let tiers = D.purseTiers
    // the Commonwealth: +5% per dominion above the Nadkrol, capped at 300% (dominions.pursePct)
    let pct = D.rulesets?[f.name]?.ruleset == "commonwealth" ? DOM.pursePct(e.rank, tiers) : tiers[clamp(e.rank, 0, tiers.len() - 1)]
    let bonus = e.basePurse * pct / 100
    f.kingsPurse += bonus - e.appliedBonus
    e.appliedBonus = bonus
}

// Rank changed (or first sight): purse and ruler ancillary.
function onRankChanged(f, e) {
    try {
        applyPurse(f, e)
    }
    catch (err) {
        error($"ss63 realms: purse failed for {f.name}: {err}")
    }
    try {
        swapAncillary(f, e, null)
    }
    catch (err) {
        error($"ss63 realms: ancillary failed for {f.name}: {err}")
    }
}

// the dominion fields (Commonwealth only): `<-` because entries saved before 2026-12-03 have none of them
function copyDominions(e, t) {
    if (!("won" in t))
        return
    e.won <- t.won
    e.crown <- t.crown
    e.culm <- t.culm
}

function dominionKey(x) {
    return join(",", x?.won ?? []) + "|" + (x?.crown ?? "") + "|" + join(",", x?.culm ?? [])
}

function setEntry(e, t) {
    e.rank = t.rank
    e.name = t.name
    e.title = t.title
    e.held = t.held
    copyDominions(e, t)
}

// a letter for each continent that the saved culm gained (and one for Augustus Mundi); the player's Commonwealth only
function culminationLetters(f, e, oldCulm, oldCrown) {
    if (f.name != "commonwealth")
        return
    try {
        let L = require("ss63.letters")
        if (L.playerName() != f.name)
            return
        let l = f.leader
        let who = l != null ? personalName(l) : ""
        function send(id, titleText, what) {
            let title = who != "" ? fmtTitle(titleText + " %S", who) : titleText
            // urgent: the rank letter of the same turn must not crowd it out, and it is never retried (review 2026-12-03)
            L.send($"culmination:{id}", "hungarian_king_coronation", title, $"{what} now bows to the Commonwealth: every crown of it is ours.",
                { annal = "rank", urgent = true, cooldown = 10 })
        }
        foreach (id in e?.culm ?? []) {
            if (oldCulm.indexof(id) != null)
                continue
            foreach (c in D.continents)
                if (c.id == id)
                    send(id, c.culm, c?.name ?? c.gen)
        }
        if (e?.crown == "mundi" && oldCrown != "mundi")
            send("mundi", "Augustus Mundi", "The whole world")
    }
    catch (err) {
        warnOnce("culm", $"culmination letter failed: {err}")
    }
}

// A same-rank change that still has to wait (review 2026-12-03): new dominions can keep the rank level while a union
// crown is lost (lower base) or a continent falls apart. Returns the turns to wait: 0 = at once (only other dominions),
// DEMOTE_TURNS for a lower base or a lost continent, PROMOTE_TURNS for a higher base.
function mixDelay(e, t) {
    if (!("won" in t))
        return 0
    let tBase = t.rank - t.won.len()
    let eBase = e.rank - (e?.won ?? []).len()
    if (tBase < eBase)
        return DEMOTE_TURNS
    foreach (id in e?.culm ?? [])
        if (t.culm.indexof(id) == null)
            return DEMOTE_TURNS
    return tBase > eBase ? PROMOTE_TURNS : 0
}

// a revived faction in revolt (ss63/revival.nut) carries its revolt name until it holds a realm again; revival.nut
// applies that name itself, so the ladder leaves it alone meanwhile (2026-11-16)
function inRevolt(fname) {
    return ::persistent?.revival?.revolt?[fname] != null
}

function onTurnStart(f) {
    if (f == null || D.rulesets?[f.name] == null || inRevolt(f.name))
        return
    let t = evaluate(f)
    if (t == null)
        return
    let all = P()
    let fname = f.name
    local e = all?[fname]
    if (e == null) {
        e = { rank = t.rank, name = t.name, title = t.title, held = t.held, pending = -1, turns = 0,
              basePurse = f.kingsPurse, appliedBonus = 0 }
        copyDominions(e, t)
        all[fname] <- e
        applyText(f, e)
        onRankChanged(f, e)
        say($"{fname}: {e.name} / {e.title} (rank {e.rank})")
        return
    }
    if (t.rank == e.rank) {
        e.pending = -1
        let wait = mixDelay(e, t)
        if (wait > 0) {
            let key = dominionKey(t) + "#" + (t.rank - t.won.len())
            if ((e?.mixKey ?? "") == key)
                e.turns++
            else {
                e.mixKey <- key
                e.turns = 1
            }
            if (e.turns < wait)
                return
        }
        e.turns = 0
        if ("mixKey" in e)
            e.mixKey = ""
        // the same count of dominions can still be other dominions, another crown or another completed continent
        let oldCulm = e?.culm ?? []
        let oldCrown = e?.crown
        let domChanged = dominionKey(t) != dominionKey(e)
        copyDominions(e, t)   // also gives an entry saved before the dominions its fields
        if (t.name != e.name || t.title != e.title || t.held != e.held || domChanged) {
            e.name = t.name
            e.title = t.title
            e.held = t.held
            applyText(f, e)
            if (D.rulesets[fname].ruleset == "commonwealth") {
                if (e?.crown != oldCrown) {
                    try {
                        swapAncillary(f, e, null)
                    }
                    catch (err) {
                        error($"ss63 realms: ancillary failed for {fname}: {err}")
                    }
                }
                setCwDescription(e)
                culminationLetters(f, e, oldCulm, oldCrown)
            }
            say($"{fname}: now {e.name} / {e.title}")
        }
        return
    }
    if ("mixKey" in e)
        e.mixKey = ""
    if (e.pending == t.rank)
        e.turns++
    else if (e.pending != -1 && (e.pending > e.rank) == (t.rank > e.rank)) {
        e.pending = t.rank   // the target moved further the same way (another dominion won / lost): keep counting (review 2026-12-03)
        e.turns++
    }
    else {
        e.pending = t.rank
        e.turns = 1
    }
    let up = t.rank > e.rank
    let need = (fname in IMMEDIATE || D.rulesets[fname].ruleset in IMMEDIATE) ? 1 : (up ? PROMOTE_TURNS : DEMOTE_TURNS)
    if (e.turns < need)
        return
    let prevRank = e.rank
    let oldCulm = e?.culm ?? []
    let oldCrown = e?.crown
    setEntry(e, t)
    e.pending = -1
    e.turns = 0
    applyText(f, e)
    onRankChanged(f, e)
    culminationLetters(f, e, oldCulm, oldCrown)
    let verb = up ? "promoted" : "demoted"
    say($"{fname}: {verb} {prevRank} -> {e.rank}: {e.name} / {e.title}")
}

// Re-apply every stored entry (names and leader titles are not saved).
// the regalia belong to the leader alone: take every realm ancillary off the faction's other living men (a Regent who
// handed over the crown keeps them otherwise - swapAncillary only ever adds), then give the leader his (2026-11-20)
function settleRegalia(f) {
    if (f == null)
        return 0
    let leader = f.leader
    local taken = 0
    for (local i = 0; i < f.characterRecordCount; ++i) {
        let rec = f.characterRecord(i)
        if (rec == null || !rec.isAlive || (leader != null && rec.index == leader.index && rec.generation == leader.generation))
            continue
        let drop = []
        for (local k = 0; k < rec.ancillaryCount; ++k) {
            let a = rec.getAncillary(k)
            if (a != null && isRealmAncillary(a.name))
                drop.append(a)
        }
        foreach (a in drop)
            if (rec.removeAncillary(a))
                taken++
    }
    let e = P()?[f.name]
    if (e != null && leader != null)
        swapAncillary(f, e, leader)
    return taken
}

function applyAll() {
    foreach (fname, e in P()) {
        try {
            let f = U.factionNamed(fname)
            if (f == null || inRevolt(fname))
                continue
            applyText(f, e)
            if (D.rulesets?[fname]?.ruleset == "commonwealth")
                setCwDescription(e)
        }
        catch (err) {
            error($"ss63 realms: applyAll {fname} failed: {err}")
        }
    }
}

// --- events -------------------------------------------------------------------------------------------------

::events.on("FactionTurnStart", function(e) {
    try {
        onTurnStart(e?.faction)
        if (e?.faction?.name == "commonwealth")
            fixHeir(e.faction, P()?.commonwealth)
    }
    catch (err) {
        error($"ss63 realms: turn start failed: {err}")
    }
})

::events.on("BecomesFactionLeader", function(e) {
    // also fires while the campaign is being built (DataBuild phase), where game state and ::persistent throw
    if (!U.mapUp())
        return
    try {
        let f = e?.faction
        let ent = f != null ? P()?[f.name] : null
        if (ent == null)
            return
        swapAncillary(f, ent, e?.characterRecord ?? f.leader)
    }
    catch (err) {
        error($"ss63 realms: new leader failed: {err}")
    }
})

// every map open, the return from a battle included (the leader-title texts are not saved)
U.onMapOpen("realm_titles", applyAll)

// revival.nut: the revolt is over. Seat the faction on its ladder at once, without the promote / demote delay (the rank it
// held before it died means nothing now). Returns the new realm name, or null for a faction with no ladder.
function endRevolt(f) {
    let t = evaluate(f)
    if (t == null)
        return null
    let all = P()
    local e = all?[f.name]
    if (e == null) {
        e = { rank = t.rank, name = t.name, title = t.title, held = t.held, pending = -1, turns = 0,
              basePurse = f.kingsPurse, appliedBonus = 0 }
        copyDominions(e, t)
        all[f.name] <- e
    }
    else {
        setEntry(e, t)
        e.pending = -1
        e.turns = 0
    }
    applyText(f, e)
    onRankChanged(f, e)
    say($"{f.name}: revolt over, now {e.name} / {e.title} (rank {e.rank})")
    return e.name
}

// revival.nut: show a name and ruler title ("First Citizen %S") the way the ladder does
function applyNames(f, name, title) {
    applyText(f, { name = name, title = title })
}

return { evaluate = evaluate, applyAll = applyAll, onTurnStart = onTurnStart, endRevolt = endRevolt, applyNames = applyNames,
    settleRegalia = settleRegalia, personalName = personalName }
