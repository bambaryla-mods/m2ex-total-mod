// The Sejm's boon catalogue, levy units and wording (data for ss63/sejm.nut; FEATURES_realm.md section 2).
// Add a boon here; the rules in sejm.nut only need a new `grant` branch for a new `kind`.

let CO = require("ss63.court")

// --- the letters' words (court voice, 2026-11-25): the Sejm and the szlachta are ours, so warm, proud and a little wry.
// Titles stay under 40 characters with the longest boon ("Officers' Commissions"), region (17) and school (8) names.
let RAISE_T = [
    @(b) $"Before the Sejm: {b}"
    @(b) $"A Motion: {b}"
    @(b) $"The Crown Moves: {b}"
    @(b) $"Motion Tabled: {b}"
    @(b) $"Put to the Sejm: {b}"
]
let RAISE_MOVE = [
    @(b) $"The Crown has put a motion to the Sejm: {b}."
    @(b) $"The Crown asks the Sejm for '{b}', and the deputies are already sharpening their speeches."
    @(b) $"A motion is read out in the Sejm in the Crown's name: '{b}'."
    @(b) $"The Crown wants '{b}', and has asked the Sejm nicely, as the law requires."
    @(b) $"The marshal of the Sejm has the Crown's motion on the table: '{b}'."
]
// r = "12 regions" / "one region"
let RAISE_VOTE = [
    @(r) $"The deputies of {r} will vote over the next two years."
    @(r) $"Deputies come from {r}, and they will vote over the next two years."
    @(r) $"Over the next two years the deputies of {r} will have their say, and then their vote."
    @(r) $"The deputies of {r} will vote, half this year and half the next."
]
let RAISE_LEAN = [
    "Each region leans the way its towns feel: a contented land says yes, a restless one says no."
    "A region votes the way its towns feel: content means yes, restless means no."
    "The deputies vote their towns' mood, as deputies always do: happy towns say yes, restless ones say no."
    "Contented towns make for agreeable deputies; restless ones make for long speeches and a no."
    "As ever, the Sejm will vote with its stomach: a contented region says yes, a restless one says no."
]
let TALLY_T = [
    @(y, n) $"The Sejm Has Voted: {y} For, {n} Against"
    @(y, n) $"The Count So Far: {y} For, {n} Against"
    @(y, n) $"The Deputies Vote: {y} to {n}"
    @(y, n) $"{y} For, {n} Against in the Sejm"
    @(y, n) $"News From the Sejm: {y} to {n}"
]
// l = "Mazovia for (63%), Ruthenia against (40%)"
let TALLY_LEAD = [
    @(b, l) $"On the motion '{b}': {l}."
    @(b, l) $"The regions have spoken on '{b}': {l}."
    @(b, l) $"The marshal reads out the votes on '{b}': {l}."
    @(b, l) $"How the regions voted on '{b}': {l}."
    @(b, l) $"On '{b}' the deputies have voted, mostly sober: {l}."
]
// r = "3 regions" / "one region"
let TALLY_LEFT = [
    @(r) $"That leaves {r} still to vote."
    @(r) $"Still to vote next year: {r}."
    @(r) $"The rest, {r}, vote next year."
    @(r) $"The count resumes next year, with {r} to come."
]
let TALLY_ALL = [
    "Every region has voted, and the count is in."
    "That is the last of the votes."
    "The voting is done, and the marshal has his tally."
    "Every deputy has had his say, some of them twice."
]
let PASS_T = [
    @(s) $"The {s} Carry the Motion"
    @(s) $"The {s} Name Their Price"
    @(s) $"Passed, and the {s} Want Paying"
    @(s) $"The Motion Passes, the {s} Bargain"
    @(s) $"A Yes From the Sejm, at a Price"
]
let CROWN_T = [
    "The Sejm Passes the Motion"
    "The Sejm Says Yes"
    "Passed, and Nobody Wants Paying"
    "A Motion Passed Free of Charge"
    "The Sejm Grants It Freely"
]
let PASSED = [
    @(b, y, n) $"The Sejm passed '{b}', {y} to {n}."
    @(b, y, n) $"'{b}' has passed the Sejm, {y} to {n}."
    @(b, y, n) $"The motion '{b}' is carried, {y} to {n}."
    @(b, y, n) $"By {y} votes to {n}, the Sejm has said yes to '{b}'."
    @(b, y, n) $"The Sejm has voted '{b}' through, {y} to {n}, with only moderate shouting."
]
let PRICE = [
    @(s, p) $"The {s} deputies carried it, and they name their price: {p}."
    @(s, p) $"The {s} deputies carried the day, and nothing in the Sejm is free: {p}."
    @(s, p) $"It was the {s} votes that did it, and the {s} lords want this in return: {p}."
    @(s, p) $"The {s} carried it and send their bill, with a bow: {p}."
    @(s, p) $"Golden freedom has its price, and the {s} deputies have named it: {p}."
]
let ANSWER = [
    "Open the Sejm to accept or refuse."
    "The Crown may accept their terms or refuse them in the Sejm window."
    "Open the Sejm to take their terms or turn them down; refusing costs nothing but the grant."
    "The answer goes through the Sejm window: accept a size, or refuse and keep the purse shut."
    "Answer in the Sejm within two years, or the terms lapse."
]
let CROWN_FREE = [
    "No school asked anything in return."
    "No school asked anything in return, which the chancery has noted as a historic first."
    "Nobody named a price, and the treasurer is still checking the small print."
    "The Crown gets it whole and free, with no school asking anything in return."
]
let OFFICERS_T = [
    "Officers Commissioned"
    "New Officers for the Crown"
    "The Commissions Are Signed"
    "Officers Report for Duty"
    "Fresh Officers, No Regiments"
]
let SIGNED = [
    "The Sejm's commissions are signed."
    "The commissions the Sejm voted are signed and sealed."
    "The chancery has sealed the Sejm's commissions, and the ink is dry."
    "The Sejm voted the commissions, and the Crown has signed them."
]
let REPORT = [
    @(l) $"Reporting for duty, each without a regiment: {l}."
    @(l) $"These officers report to the Crown, and each is still looking for a regiment: {l}."
    @(l) $"Fresh from the schools and very keen, without a single soldier between them: {l}."
    @(l) $"New officers at the Crown's disposal, with not one regiment between them: {l}."
]
let REPORT_NONE = [
    "No officer could be brought to the colours this time."
    "The commissions are written, but no officer could reach the muster."
    "Not one officer reached the muster, which the chancery is looking into."
    "The muster found no room for them, and no officer reported."
]
let PAID = [
    @(p) $"The price: {p}."
    @(p) $"The bill, as agreed: {p}."
    @(p) $"As the lords asked: {p}."
    @(p) $"Paid for, as the Sejm agreed: {p}."
]
let FAIL_T = [
    "The Sejm Says No"
    "The Motion Falls"
    "Voted Down in the Sejm"
    "The Deputies Refuse"
    "No From the Sejm"
]
let FAILED = [
    @(b, y, n) $"The Sejm voted down '{b}', {y} to {n}."
    @(b, y, n) $"'{b}' fell in the Sejm, {y} to {n}."
    @(b, y, n) $"The deputies said no to '{b}', {y} to {n}, and said it at length."
    @(b, y, n) $"By {n} votes to {y}, the Sejm has refused '{b}'."
    @(b, y, n) $"The Sejm would not have '{b}': {y} for, {n} against."
]
let AGAIN = [
    "A new motion may be raised in a year or two."
    "The Crown may try again in a year or two, with happier towns."
    "Free men may say no; the Crown will ask again in a year or two."
    "That is the golden freedom of the szlachta; the Crown may raise another motion in a year or two."
    "Contented towns vote yes, the chancery reminds the Crown; a new motion may follow in a year or two."
]
let PLEDGE_T = [
    @(r, s) $"{r} Goes to the {s}"
    @(r, s) $"A Pledge Kept: {r}"
    @(r, s) $"The {s} Get {r}"
    @(r, s) $"{r}, as Promised"
]
let PLEDGE_KEPT = [
    @(r, s) $"As the Sejm was promised, {r} takes the {s} school."
    @(r, s) $"A promise to the Sejm is a promise: {r} takes the {s} school."
    @(r, s) $"{r} goes to the {s} school, as the Crown pledged."
    @(r, s) $"The Crown pays its debt to the {s}: {r} takes their school."
    @(r, s) $"True to its word, the Crown gives {r} to the {s} school."
]
// r = "2 more regions" / "one more region"
let PLEDGE_LEFT = [
    @(r) $"The Crown still owes them {r}."
    @(r) $"That leaves {r} pledged to them."
    @(r) $"Still owed: {r}."
    @(r) $"The pledge is not done yet: {r} to go."
]
let PLEDGE_FULL = [
    "The pledge is kept in full."
    "That settles the pledge in full."
    "The debt is paid, and the chancery has torn up the note."
    "The pledge is kept to the last region."
]

function regions(n, more) {
    return n == 1 ? $"one {more}region" : $"{n} {more}regions"
}

// each returns { title, body }; seed = court.seedOf(<send key>, turn)
function raiseLetter(boon, n, seed) {
    return {
        title = CO.draw(RAISE_T, [seed, "title"])(boon)
        body = " ".join([CO.draw(RAISE_MOVE, [seed, "move"])(boon), CO.draw(RAISE_VOTE, [seed, "vote"])(regions(n, "")),
            CO.draw(RAISE_LEAN, [seed, "lean"])])
    }
}

// lines = "Mazovia for (63%), ..." (no full stop); left = regions still to vote (0 = the count is complete)
function tallyLetter(boon, yes, no, lines, left, seed) {
    let rest = left > 0 ? CO.draw(TALLY_LEFT, [seed, "left"])(regions(left, "")) : CO.draw(TALLY_ALL, [seed, "all"])
    return { title = CO.draw(TALLY_T, [seed, "title"])(yes, no), body = CO.draw(TALLY_LEAD, [seed, "lead"])(boon, lines) + " " + rest }
}

// school = the deciding school's name, or null when no school asked anything
function passLetter(boon, school, yes, no, price, seed) {
    if (school == null)
        return { title = CO.draw(CROWN_T, [seed, "title"]), body = CO.draw(PASSED, [seed, "passed"])(boon, yes, no) + " " + CO.draw(CROWN_FREE, [seed, "free"]) }
    return {
        title = CO.draw(PASS_T, [seed, "title"])(school)
        body = " ".join([CO.draw(PASSED, [seed, "passed"])(boon, yes, no), CO.draw(PRICE, [seed, "price"])(school, price),
            CO.draw(ANSWER, [seed, "answer"])])
    }
}

// lines = "Name (School), ..." ("" when nobody could be raised); price = the text or null
function officersLetter(lines, price, seed) {
    let parts = [CO.draw(SIGNED, [seed, "signed"]), lines != "" ? CO.draw(REPORT, [seed, "report"])(lines) : CO.draw(REPORT_NONE, [seed, "none"])]
    if (price != null)
        parts.append(CO.draw(PAID, [seed, "paid"])(price))
    return { title = CO.draw(OFFICERS_T, [seed, "title"]), body = " ".join(parts) }
}

function failLetter(boon, yes, no, seed) {
    return { title = CO.draw(FAIL_T, [seed, "title"]), body = CO.draw(FAILED, [seed, "failed"])(boon, yes, no) + " " + CO.draw(AGAIN, [seed, "again"]) }
}

function pledgeLetter(region, school, left, seed) {
    let rest = left > 0 ? CO.draw(PLEDGE_LEFT, [seed, "left"])(regions(left, "more ")) : CO.draw(PLEDGE_FULL, [seed, "full"])
    return { title = CO.draw(PLEDGE_T, [seed, "title"])(region, school), body = CO.draw(PLEDGE_KEPT, [seed, "kept"])(region, school) + " " + rest }
}

return {
    // the catalogue, in window order. size = 1..3 (the deciding school's terms)
    boons = [
        { id = "levy", title = "Levy", line = "stacks of the Sejm Levy, mustered at the town of the school that carries the vote; they serve 12 turns",
          sizeText = @(n) n == 1 ? "1 stack of levy" : $"{n} stacks of levy" }
        { id = "pools", title = "Full ranks", line = "every town's recruitment queue trained at once, once per size",
          sizeText = @(n) n == 1 ? "every town's recruitment queue trained at once" : $"every town's recruitment queue trained at once, now and for the next {n - 1} year(s)" }
        { id = "build", title = "Builders' grant", line = "the first buildings in every town's queue are finished at once",
          sizeText = @(n) n == 1 ? "the first building in every town's queue finished" : $"the first {n} buildings in every town's queue finished" }
        { id = "order", title = "Peace in the towns", line = "+10% public order everywhere, 5 years per size",
          sizeText = @(n) $"+10% public order for {n * 5} years" }
        { id = "veterans", title = "Veterans' muster", line = "+3 chevrons in the largest field armies",
          sizeText = @(n) n == 1 ? "+3 chevrons in the largest field army" : $"+3 chevrons in the {n} largest field armies" }
        { id = "generals", title = "Officers' Commissions", line = "named generals from the schools, no armies",
          sizeText = @(n) $"{n * 2} officers" }
    ]

    // Officers' Commissions (2026-11-22): each officer gets 2 of his school's traits at level 2 (addTrait clamps the level)
    officerTraits = {
        polonus = ["GoodCavalryGeneral", "HorseRacer", "Brave", "InspiringSpeaker"]
        britonus = ["GoodInfantryGeneral", "LogisticalSkill", "Disciplinarian", "Pragmatic"]
        romanus = ["GoodCommander", "GoodEngineer", "GoodInfantryGeneral", "Intelligent"]
        burgher = ["LogisticalSkill", "GoodBuilder", "GoodInfantryGeneral", "Pragmatic"]
        native = ["Scout", "Energetic", "Brave", "NaturalMilitarySkill"]
    }

    // the lords' price, drawn at random when a motion passes (2026-11-22, user: "who knows what the lords want").
    // Charged on the deciding school's provinces through ss63/prices.nut; n = the size accepted.
    prices = [
        { id = "pledge", kind = null, title = "Pledged regions", years = @(n) n }
        { id = "tax", kind = "tax", title = "Tax breaks", years = @(n) 2 * n }
        { id = "pools", kind = "pools", title = "Drained ranks", years = @(n) n }
        { id = "order", kind = "order", title = "Restless towns", years = @(n) 2 * n }
        { id = "masons", kind = "masons", title = "Idle masons", years = @(n) n }
        { id = "trade", kind = "trade", title = "Closed markets", years = @(n) 2 * n }
    ]

    // a levy stack: captain (his bodyguard) + units. Missing unit types are skipped at runtime.
    // TESTWUP phase 3 (2026-11-27, user: "Sejm levy now uses levy units exclusively"): one set for every school; each
    // company (not the captain's bodyguard) is a volunteer that asks to go home after `term` turns.
    levy = { captain = "tw_sejm_levy_patrolmen", term = 12,
             units = ["tw_sejm_levy_infantry", "tw_sejm_levy_infantry", "tw_sejm_levy_infantry", "tw_sejm_levy_archers",
                      "tw_sejm_levy_archers", "tw_sejm_levy_veterans", "tw_sejm_levy_veterans", "tw_sejm_levy_patrolmen"] }

    schoolNames = { polonus = "Polonus", britonus = "Britonus", romanus = "Romanus", burgher = "Burgher", native = "Native", crown = "the Crown" }

    // letters: the pools and composers above (titles stay under 40 characters: the engine cuts them)
    raiseLetter = raiseLetter
    tallyLetter = tallyLetter
    passLetter = passLetter
    officersLetter = officersLetter
    failLetter = failLetter
    pledgeLetter = pledgeLetter
}
