// "State of the world CF 5": the court's report on the first turn of a campaign (user, 2026-12-18). It says who holds
// which home after the randomized AI starts (start_shuffle.nut); a campaign with fixed homes gets the same letter with
// the default holders. One paragraph per group of start_shuffle_data.nut, so every faction that can move is named.
// CORE module: event handlers only. It must come after start_shuffle (its newGameLoaded reads the draw).

let SH = require("ss63.start_shuffle")
let U = require("ss63.util")

const KEY = "state_of_the_world"
const PICTURE = "new_era_begins"

// how the letter names them; every verb below is in the past tense, so a people and a realm both fit
let NAME = {
    gondor = "Gondor", arnor = "Arnor", amroth = "Dol Amroth", adunaim = "the Adunaim"
    noldor = "the Noldor", lindon = "Lindon", silvan = "the Sindar", eldar = "the Eldar", galadhrim = "the Galadhrim"
    rohan = "Rohan", dale = "Dale", eriador = "Eriador", anduin = "the Folk of the Vale", dominion = "Angmar"
    yrch = "the Yrch", goblins = "the Goblins", uruks = "the Uruks", ondonti = "the Ondonti", scros = "the Scros"
    duergar = "the Duergar", norgebor = "Norgebor", alpenluin = "Altishar-Luin", laconum = "Lacon-Um", svart = "the Svartalfar"
}

// who holds the default home of `home`; At() opens a sentence
let at = @(home) NAME[SH.holderOf(home)]
function At(home) {
    let n = at(home)
    return n.slice(0, 1).toupper() + n.slice(1)
}

// -> [paragraph]
function paragraphs() {
    return [
        "My Lord, the agents are back."

        $"The Eneidain civil war has concluded. {At("adunaim")} won control of Anfalas, and the remaining three factions of the Eneidain have scattered. "
            + $"The Hellespont now belongs to {at("gondor")}. {At("arnor")} took to the sea and landed in North America, while {at("amroth")} turned south to settle in South America."

        $"The Elves have decided to pursue their separate destinies. {At("noldor")} occupied Eregion and {at("lindon")} went to keep watch over Mordor. "
            + $"{At("silvan")} settled in France and {at("galadhrim")} in Judea, while {at("eldar")} crossed the ocean to Mexico."

        $"The Northmen and Angmar are no longer neighbours, which suits them all. {At("anduin")} claimed the Vale of Anduin, {at("rohan")} rode into the south of Spain, and {at("dale")} settled in the mountains of Armenia. "
            + $"{At("eriador")} and {at("dominion")} went over the ocean, the first to the coast of Caracas and the second to Chile."

        $"The orcs have divided the wild lands between them. {At("scros")} dug in under Gundabad and the Misty Mountains, {at("ondonti")} pitched camp in Siberia, beyond the Urals, and {at("goblins")} overran the south of India. "
            + $"In the Americas {at("yrch")} took California and {at("uruks")} took the plains of the Rio de la Plata."

        $"The Dwarves have sealed their gates and started digging. {At("norgebor")} took the fjords of Norway, {at("laconum")} the mountains of Macedonia, and {at("alpenluin")} the oases of the Tarim Basin. "
            + $"{At("duergar")} dug in north of the Sea of Rhun, and {at("svart")} under the western mountains of North America."

        "Two realms of the Americas sent us greetings of their own. The Republic of Numeriil holds three towns on the Ohio, with lizards on every side. "
            + "The Crown of Sudmerigo keeps the coast of Pernambuco, and takes in elves, orcs and dwarves nobody else would have."

        "That is the world as our agents left it. The court awaits your orders."
    ]
}

function title() {
    return $"State of the world CF {(::game.campaign()?.year ?? 5).tointeger()}"
}

// other letters of the first turn can be raised earlier, and the first one raised opens by itself: open this one
local openTries = 0
::events.on("campaignTick", function(...) {
    if (openTries <= 0)
        return
    --openTries
    try {
        let t = title()
        foreach (m in ::ui.events.list())
            if (m.title == t) {
                if (!m.open)
                    ::ui.events.open(m.id)
                openTries = 0
                return
            }
    }
    catch (err) {
        openTries = 0
        error($"ss63.state_of_world: open: {err}\n")
    }
})

// on the player's first turn start of a new campaign; a try that fails is made again on the next turn
::events.on("FactionTurnStart", function(e) {
    try {
        if (e?.faction?.id != ::game.localFactionId())
            return
        let st = U.saved("stateOfWorld", { due = false })
        if (!st.due)
            return
        let L = require("ss63.letters")
        if (L.send(KEY, PICTURE, title(), "\n\n".join(paragraphs()), { urgent = true, once = true, annal = "realm" }) || L.fired(KEY))
            st.due = false
        openTries = 60
    }
    catch (err) {
        error($"ss63.state_of_world: {err}\n")
    }
})
::events.on("newGameLoaded", function(...) {
    U.saved("stateOfWorld", { due = false }).due = true
})

return { paragraphs, title }
