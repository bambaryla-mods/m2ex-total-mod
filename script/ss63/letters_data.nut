// Text and tables for the dynamic event letters (ss63/letters_world.nut, ss63/letters_voice.nut). Edit the wording here;
// no logic.
//
// FAC      per faction (engine name): grp = which kind of people they are, people = how a letter names them.
// KIN      groups whose members count as brothers in the war / alliance letters.
// DARK     groups that count as the Shadow (used by other modules).
// Court voice (2026-11-25, docs/superpowers/specs/2026-11-25-court-voice-letters-design.md): every letter is news
// reaching the Commonwealth court. Almost every text is a POOL (an array); the composer draws one entry per slot with
// court.draw(pool, [seed, slot]), the seed being the letter's send key plus the turn. Entries are functions so they can
// use $"..." interpolation: @(P) $"...{P}..." where P is "the Eneidain of Gondor".
// Pools keyed by band (self / liked / disliked / appalled / neutral) follow court.band(): the court's stance.
// People and groups follow lore.md. No em or en dashes. British spelling.

// First letter upper-case: "the Rohirrim" -> "The Rohirrim" (for a name that starts a sentence).
function cap(s) {
    return s.len() == 0 ? s : s.slice(0, 1).toupper() + s.slice(1)
}

// "the Rohirrim" -> "Rohirrim" (for titles)
function bare(s) {
    return (s.len() > 4 && s.slice(0, 4) == "the ") ? s.slice(4) : s
}

let FAC = {
    gondor      = { grp = "dunedain", people = "the Eneidain of Gondor", short = "Gondor" }
    arnor       = { grp = "dunedain", people = "the Eneidain of Arnor", short = "Arnor" }
    amroth      = { grp = "dunedain", people = "the Eneidain of Dol Amroth", short = "Dol Amroth" }
    eriador     = { grp = "men",      people = "the Grand Duchy of Eriador", short = "Eriador" }   // Northmen
    galadhrim   = { grp = "elves",    people = "the Galadhrim", short = "Galadhrim" }   // user 2026-11-25: Galadhrim
    // Middle-earth factions (2026-11-25; their own letter voices come with plan 5, until then the plain wording)
    lindon      = { grp = "elves",    people = "the Elves of Lindon", short = "Lindon" }
    noldor      = { grp = "noldor",   people = "the Noldor", short = "Noldor" }   // ME plan 5: their own DARK group, not elven kin
    scros       = { grp = "orcs",     people = "the Scros of the Blue Crags", short = "Scros" }
    duergar     = { grp = "dwarves",  people = "the Dourhands", short = "Dourhands" }
    dunland     = { grp = "men",      people = "the Dunlendings", short = "Dunland" }
    variags     = { grp = "southmen", people = "the Variags of Khand", short = "Variags" }
    anduin      = { grp = "men",      people = "the Folk of the Anduin Vale", short = "Anduin Vale" }
    numeriil    = { grp = "men",      people = "the Republic of Numeriil", short = "Numeriil" }
    sudmerigo   = { grp = "men",      people = "the Crown of Sudmerigo", short = "Sudmerigo" }
    rhudaur     = { grp = "angmar",   people = "the Hillmen of Rhudaur", short = "Rhudaur" }
    eldar       = { grp = "elves",    people = "the Eldar", short = "Eldar" }
    silvan      = { grp = "elves",    people = "the Sindar", short = "Sindar" }
    norgebor    = { grp = "dwarves",  people = "the Dwarves of Norgebor", short = "Norgebor" }
    alpenluin   = { grp = "dwarves",  people = "the Dwarves of Altishar-Luin", short = "Altishar-Luin" }
    svart       = { grp = "svart",    people = "the Svartalfar", short = "Svartalfar" }
    rohan       = { grp = "men",      people = "the Rohirrim", short = "Rohan" }
    dale        = { grp = "men",      people = "the Republic of Dale", short = "Dale" }
    thorns      = { grp = "men",      people = "the Tsardom of Thorns", short = "Thorns" }
    europa      = { grp = "men",      people = "Europa Individa", short = "Europa" }
    rhun        = { grp = "rhun",     people = "the people of Rhun", short = "Rhun" }   // humanoid, not Men
    harad       = { grp = "southmen", people = "the fiefdoms of Harad", short = "Harad" }   // Men, own culture: not counted as Northmen kin
    laconum     = { grp = "dwarves",  people = "the Dwarves of Lacon-Um", short = "Lacon-Um" }
    commonwealth = { grp = "men",     people = "the Rzeczpospolita", short = "Poland" }
    imperium    = { grp = "men",      people = "the Imperium of Man", short = "Imperium" }
    adunaim     = { grp = "adunaim",  people = "the Empire of Adunaim", short = "Adunaim" }
    dominion    = { grp = "angmar",   people = "Angmar", short = "Angmar" }
    yrch        = { grp = "orcs",     people = "the Legions of Yrch", short = "Yrch" }
    uruks       = { grp = "orcs",     people = "the Clans of Uruks", short = "Uruks" }
    goblins     = { grp = "orcs",     people = "the Goblins", short = "Goblins" }
    ondonti     = { grp = "orcs",     people = "the Federation of Ondonti", short = "Ondonti" }
    tanarukk    = { grp = "orcs",     people = "the Tanarukk Realms", short = "Tanarukk" }
    undead      = { grp = "undead",   people = "the Dead Kings of the Sands", short = "Dead Kings" }   // horde split 2026-12-11
    ironbound   = { grp = "undead",   people = "the Armoured Dead", short = "Armoured Dead" }
    marshknights = { grp = "undead",  people = "the Knights of the Marshes", short = "Marsh Knights" }
    drowned     = { grp = "undead",   people = "the Drowned Fleet", short = "Drowned Fleet" }
    cairndead   = { grp = "undead",   people = "the Barrow Dead", short = "Barrow Dead" }
    deadelves   = { grp = "undead",   people = "the Undead Elves", short = "Undead Elves" }
    hell        = { grp = "hell",     people = "the Hell Host", short = "Hell Host" }
    forest      = { grp = "beasts",   people = "the Forest Herds", short = "Forest Herds" }
    ratswarm    = { grp = "beasts",   people = "the Gnawing Swarm", short = "Gnawing Swarm" }
    ratclans    = { grp = "beasts",   people = "the Rat Clans", short = "Rat Clans" }
    marshkin    = { grp = "beasts",   people = "the Marsh Kin", short = "Marsh Kin" }
    lizards     = { grp = "beasts",   people = "the Lizard Hordes", short = "Lizard Hordes" }
    saurians    = { grp = "beasts",   people = "the Scaled Host", short = "Scaled Host" }
}

let KIN = { dunedain = true, elves = true, dwarves = true, orcs = true, men = true }
let DARK = { noldor = true, orcs = true, angmar = true, adunaim = true, undead = true, hell = true, beasts = true, svart = true }

// Never announced as a "people" (rebels have no name worth a letter)
let SILENT = { slave = true }

// ---- D4: war and alliance between great powers: the opening sentence. A = the one who declares, B = the other -------
// (people phrases). kin = both in the same KIN group. The court's opinion of the pair comes from court.reaction (war)
// and letters_voice ALLY_PAIR (alliance), the live relation from court.relLead.
let WAR = {
    kin = [
        @(A, B) $"{cap(A)} went to war with their own kin, {B}."
        @(A, B) $"Brother against brother: {A} declared war on {B}."
        @(A, B) $"War broke out between {A} and their own kin of {B}, as the old songs warned it would."
        @(A, B) $"{cap(A)} turned on their kin, {B}, and the family quarrel is now a war."
        @(A, B) $"Blood is thicker than water but not thicker than ambition: {A} declared war on their kin of {B}."
    ]
    plain = [
        @(A, B) $"{cap(A)} declared war on {B}."
        @(A, B) $"Word reached the chancery that {A} marched on {B}."
        @(A, B) $"{cap(A)} sent {B} a declaration of war, and armies after it."
        @(A, B) $"The envoys of {A} left the court of {B}, and the armies took to the roads."
        @(A, B) $"{cap(A)} and {B} are at war, and it was {A} who started it."
        @(A, B) $"Merchants on both sides raised their prices the day {A} declared war on {B}."
    ]
}
let ALLY = {
    kin = [
        @(A, B) $"{cap(A)} and their kin of {B} buried their quarrels and swore an alliance."
        @(A, B) $"Blood called to blood: {A} and {B} swore an alliance."
        @(A, B) $"{cap(A)} and {B}, who share their blood, now share a treaty as well."
        @(A, B) $"Kin stood by kin: {A} swore an alliance with {B}."
    ]
    plain = [
        @(A, B) $"{cap(A)} and {B} swore an alliance."
        @(A, B) $"{cap(A)} and {B} signed a pact, and every neighbour started counting its spears."
        @(A, B) $"An alliance was sworn between {A} and {B}."
        @(A, B) $"The envoys of {A} and {B} sealed an alliance."
        @(A, B) $"{cap(A)} and {B} swore to stand together, and the chancery has added a page to its maps."
    ]
}

// ---- A2: the original capital falls ----------------------------------------------------------------------------------
// titles (city, by = short name of the taker); openers (city, old, by = people phrases)
let CAPITAL_TITLE = [
    @(city, by) $"{cap(city)} Has Fallen"
    @(city, by) $"The Fall of {city}"
    @(city, by) $"{cap(city)} Taken by {by}"
    @(city, by) $"{cap(city)} Lost to {by}"
    @(city, by) $"{cap(city)} Under New Banners"
    @(city, by) $"A Capital Falls: {city}"
]
let CAPITAL_FELL = [
    @(city, old, by) $"{cap(city)}, the seat of {old}, fell to {by}."
    @(city, old, by) $"The capital of {old} is lost: {city} now flies the colours of {by}."
    @(city, old, by) $"Word reached the chancery that {by} took {city}, the heart of {old}."
    @(city, old, by) $"{cap(old)} no longer rule from {city}; {by} do."
    @(city, old, by) $"{cap(city)} fell, and with it the heart of {old}: {by} hold it now."
    @(city, old, by) $"The banners of {old} came down over {city}, and those of {by} went up."
]

// ---- A3: down to the last city: the opening sentence (P = people phrase) ---------------------------------------------
let LAST_CITY = [
    @(P, city) $"{cap(P)} withdrew on every front."
    @(P, city) $"{cap(P)} lost everything but one city."
    @(P, city) $"Town after town, {P} were driven back."
    @(P, city) $"The realm of {P} shrank to a single city."
    @(P, city) $"Of all the lands of {P}, only {city} remains."
    @(P, city) $"{cap(P)} are down to their last walls."
]

// ---- B1: a great battlefield. The pools field() uses are FIELD_* in letters_voice.nut; FIELD_TITLE is its title pool.
let FIELD_TITLE = [
    @(p) $"Blood on the Fields of {p}"
    @(p) $"The Battle of {p}"
    @(p) $"Slaughter at {p}"
    @(p) $"The Red Field of {p}"
    @(p) $"The Dead of {p}"
    @(p) $"After the Battle of {p}"
    @(p) $"Carrion Fields of {p}"
    @(p) $"The Field of {p}"
]
// legacy single texts (no caller in the mod; kept for the export)
let FIELD_BODY = @(winner, loser, place) $"{cap(winner)} broke {loser} near {place}, and the field is red as far as the eye can see. Our priests warn that the dead did not all find peace, and that they will rise from this stained ground."
let FIELD_BODY_EVIL = @(winner, loser, place) $"A grand battle was fought near {place}: {winner} broke {loser}, and the field is heaped with the slain. The fallen were creatures of the dark already, and no dark power can raise that evil twice."

// B1 wording (2026-11-25): how a battlefield letter names a faith (religion internal name -> words) and a dark power.
let FAITH = {
    orcish = "the Orcs", elvish = "the Elves", eneidain = "the Eneidain", southron = "the Southmen", heretic = "the rebels",
    dwarves = "the Dwarves", polish = "the Polish", evil = "the Undead", northmen = "the Northmen", rhun = "the Rhun",
    european = "the Europeans", beastmen = "the Beasts", imperial = "the Imperials", angmari = "the Angmari"
}
let DARK_HOST = { undead = "the Undead", hell = "the demons of Hell", forest = "the beasts" }

// ---- D3: the Shadow takes a city -------------------------------------------------------------------------------------
// titles (city, by = short name); openers by group (city, region, old = people phrase of the loser, name = the
// occupier's name). hell_anon: the Hell Host with no named demon. beasts: name is "its warlord" when there is none.
let SHADOW_TITLE = [
    @(city, by) $"{cap(city)} Has Been Taken"
    @(city, by) $"Darkness Over {city}"
    @(city, by) $"{cap(city)} Lost to the {by}"
    @(city, by) $"The Ruin of {city}"
    @(city, by) $"{cap(city)} Overrun"
    @(city, by) $"Mourning for {city}"
]
let SHADOW = {
    undead = [
        @(city, region, old, name) $"The Undead stormed {city} in {region}, and hardly anyone survived."
        @(city, region, old, name) $"{cap(city)} in {region} fell to the Undead; {old} lost it, and the dead are now taking the roll."
        @(city, region, old, name) $"The dead came over the walls of {city} in {region}, and {old} could not stop them."
        @(city, region, old, name) $"{cap(city)}, a city of {old} in {region}, now belongs to the walking dead."
        @(city, region, old, name) $"The Undead took {city} in {region}, and those who died defending it are already back on the walls."
    ]
    hell = [
        @(city, region, old, name) $"The Greater Demon {name} of the Hell Host massacred the city of {city} in {region}, and the people of {old} with it."
        @(city, region, old, name) $"{name}, a Greater Demon of the Hell Host, burned {city} in {region} and slaughtered the folk of {old}."
        @(city, region, old, name) $"The Hell Host under {name} broke into {city} in {region}, and of the people of {old} there, nobody is left to count."
        @(city, region, old, name) $"{cap(city)} in {region} fell to the Greater Demon {name}, and the smoke can be seen for miles."
    ]
    hell_anon = [
        @(city, region, old, name) $"The Hell Host massacred the city of {city} in {region}, killing the people of {old}."
        @(city, region, old, name) $"The Hell Host burned {city} in {region}, and the folk of {old} burned with it."
        @(city, region, old, name) $"Demons broke into {city} in {region}, and of the people of {old} there, nobody is left to count."
        @(city, region, old, name) $"{cap(city)} in {region} fell to the Hell Host, and the smoke can be seen for miles."
    ]
    beasts = [
        @(city, region, old, name) $"A beast warherd under {name} tore through {city} in {region}, and {old} lost it in a night."
        @(city, region, old, name) $"The beasts under {name} overran {city} in {region}, and the survivors say the beasts ate well."
        @(city, region, old, name) $"{cap(city)} in {region} fell to the herds of {name}, and {old} have lost it to the forest."
        @(city, region, old, name) $"The war drums of the beasts beat over {city} in {region}: the herds of {name} took it from {old} in a single night."
    ]
}

// ---- C1..C4, E1..E3 ---------------------------------------------------------------------------------------------------
// C1: a general is given a region title (word = "Duke", "Knyaz" ...)
let REGION_TITLE_T = [
    @(word, region) $"{word} of {region}"
    @(word, region) $"A New {word} of {region}"
    @(word, region) $"{region} Has a {word}"
    @(word, region) $"The {word} of {region}"
    @(word, region) $"A New {word}"
]
let REGION_TITLE_B = [
    @(name, word, region) $"{name} has been named {word} of {region}. The people of the region are said to bow lower than they used to."
    @(name, word, region) $"The Crown has made {name} {word} of {region}. The local nobles sent their congratulations and a list of complaints."
    @(name, word, region) $"{name} is {word} of {region} now, by the grace of the Crown. He has already been asked to settle three feuds."
    @(name, word, region) $"By the Crown's decree, {name} is named {word} of {region}. The chancery has ordered a new seal, and he a new hat."
    @(name, word, region) $"{region} has a {word} again: the Crown has given the title to {name}. The Sejm approved it without a single speech, which is a record."
]

// C2: a school finished establishing in a realm region
let SCHOOL_OPENS_T = [
    @(city) $"A School Opens in {city}"
    @(city) $"New Masters in {city}"
    @(city) $"{cap(city)} Opens Its Doors"
    @(city) $"A New School at {city}"
    @(city) $"Lessons Begin in {city}"
    @(city) "A New School Opens"
]
let SCHOOL_OPENS_B = [
    @(school, region, city) $"The {school} school opened its doors in {city}, the first of {region}. The teachers are already complaining about the pay."
    @(school, region, city) $"{region} has its first {school} school, in {city}. The masters have unpacked their books and their grievances."
    @(school, region, city) $"The {school} masters have settled in {city}, and {region} is theirs to teach. They have asked the Sejm for a bigger budget already."
    @(school, region, city) $"A {school} school stands in {city} now, the first in {region}. Its pupils are learning the {school} way, and their masters' jokes."
    @(school, region, city) $"In {city}, the first {school} school of {region} rang its bell this morning. The local nobles are deciding whether to be proud or worried."
]

// ---- faction rank changes (realm_titles ranks: Duchy -> Kingdom ...). By the ruleset of the faction that changed ----------
let COUNCIL = {
    dunedain = "the Council of the Eneidain Houses"
    northmen = "the Moot of the Northern Lords"
    southmen = "the Council of the Serpent Lords"
    angmari = "the Iron Crown of Angmar"
    orcs = "the Black Conclave"
    elves = "the High Council of the Eldar"
    dwarves = "the Assembly of the Holds"
    europa = "the European Council of Lords"
    imperium = "the European Council of Lords"
    commonwealth = "the European Council of Lords"
}
// Pools by band (self = the player's own faction; else court.band of the faction that changed). Arguments: P = the
// faction's short name, nm = the new realm name, co = the council, sov = null or { ruler, list }: the ruler styled
// ("King Denethor") and his crowns ("King of Gondor, King of Arnor and Duke of Bohemia"), see
// letters_world.sovereignTitles. SOV_OWN / SOV_WHY say it in place of "vast holdings"; SOV_ADD adds a sentence.
let SOV_OWN = @(s) s == null ? "Due to our vast holdings and power" : $"As our liege, {s.ruler}, is a sovereign of many, being {s.list}"
let SOV_WHY = @(s) s == null ? "on account of their vast holdings and power" : $"since their leader, {s.ruler}, is a sovereign of many, being {s.list}"
let SOV_ADD = @(s) s == null ? "" : $" Their leader, {s.ruler}, is now a sovereign of many, being {s.list}."
let RANK_UP = {
    self = [
        @(P, nm, co, sov) $"Grand news, sire! {cap(co)} has accepted our request. {SOV_OWN(sov)}, we are recognised as the {nm}."
        @(P, nm, co, sov) $"Let the bells ring: {co} has named us the {nm}. {SOV_OWN(sov)}, nobody could argue."
        @(P, nm, co, sov) $"{SOV_OWN(sov)}, {co} has recognised us as the {nm}, and the Sejm has voted itself a feast."
        @(P, nm, co, sov) $"The Crown has a new style, sire. {SOV_OWN(sov)}, {co} recognises us as the {nm}."
    ]
    liked = [
        @(P, nm, co, sov) $"Good news from our friends: {co} has recognised {P} as the {nm}.{SOV_ADD(sov)}"
        @(P, nm, co, sov) $"{cap(co)} has named {P} the {nm}, and the court is glad of it.{SOV_ADD(sov)}"
        @(P, nm, co, sov) $"By the word of {co}, {P} is raised to the {nm}, and no people deserved it more.{SOV_ADD(sov)}"
        @(P, nm, co, sov) $"{cap(co)} has raised {P} to the {nm}. The court sends its warmest congratulations.{SOV_ADD(sov)}"
    ]
    disliked = [
        @(P, nm, co, sov) $"{cap(co)} has recognised {P} as the {nm}, {SOV_WHY(sov)}."
        @(P, nm, co, sov) $"{cap(co)} has raised {P} to the {nm}. The court will use the new style when it has to.{SOV_ADD(sov)}"
        @(P, nm, co, sov) $"{cap(co)} has raised {P} to the {nm}, and the court sees no reason to applaud.{SOV_ADD(sov)}"
        @(P, nm, co, sov) $"The court is told that {co} has named {P} the {nm}, {SOV_WHY(sov)}. It may even be true."
        @(P, nm, co, sov) $"By the word of {co}, {P} is now the {nm}.{SOV_ADD(sov)} Their manners, at least, are unchanged."
    ]
    appalled = [
        @(P, nm, co, sov) $"Some rabble calling itself {co} has dubbed {P} the {nm}.{SOV_ADD(sov)} The court washed its hands after reading the report."
        @(P, nm, co, sov) $"The filth of {P} has been styled the {nm} by {co}.{SOV_ADD(sov)} The court would rather it had been a hanging."
        @(P, nm, co, sov) $"{cap(co)} has raised {P} to the {nm}, whatever that is worth among their kind.{SOV_ADD(sov)}"
        @(P, nm, co, sov) $"A crown has been put on the head of {P}: {co} names them the {nm}.{SOV_ADD(sov)} God help their neighbours."
    ]
    neutral = [
        @(P, nm, co, sov) $"{cap(co)} has recognised {P} as the {nm}, {SOV_WHY(sov)}."
        @(P, nm, co, sov) $"{cap(co)} has raised {P} to the {nm}.{SOV_ADD(sov)}"
        @(P, nm, co, sov) $"By the word of {co}, {P} is now to be styled the {nm}.{SOV_ADD(sov)}"
        @(P, nm, co, sov) $"The chancery has updated its forms: {co} has named {P} the {nm}.{SOV_ADD(sov)}"
    ]
}
let RANK_DOWN = {
    self = [
        @(P, nm, co) $"Dire news, sire! Our holdings have dwindled, and {co} has withdrawn our title. We are now merely the {nm}."
        @(P, nm, co) $"{cap(co)} has taken back our title, and we are the {nm} again until we earn it back."
        @(P, nm, co) $"Our lands have shrunk, and {co} has noticed: we are styled the {nm} once more."
        @(P, nm, co) $"The Sejm is furious and the hetmans are hiding: {co} has reduced us to the {nm}."
    ]
    liked = [
        @(P, nm, co) $"Sad news: {P} lost rank as their lands shrank, and {co} now calls them the {nm}."
        @(P, nm, co) $"{cap(co)} has reduced {P} to the {nm}. The court asks that nobody mention it to their envoys."
        @(P, nm, co) $"Our friends of {P} have come down in the world: {co} now styles them the {nm}."
        @(P, nm, co) $"{cap(co)} has stripped {P} of their higher title, and the court is sorry to hear it. They are the {nm} now."
    ]
    disliked = [
        @(P, nm, co) $"{cap(co)} has stripped {P} of their lofty title. They are now the {nm}."
        @(P, nm, co) $"{cap(co)} has reduced {P} to the {nm}, and the court has not sent condolences."
        @(P, nm, co) $"{cap(co)} has taken {P} down a peg, to the {nm}. The court is not grieving."
        @(P, nm, co) $"The chancery is pleased to amend its forms: {co} has reduced {P} to the {nm}."
    ]
    appalled = [
        @(P, nm, co) $"The filth of {P} has dwindled to the {nm}. Nobody will miss the old name."
        @(P, nm, co) $"{cap(co)} has cut {P} down to the {nm}, and the rest of us can breathe a little easier."
        @(P, nm, co) $"{cap(co)} has reduced {P} to the {nm}. The court hopes it is the first step to nothing at all."
        @(P, nm, co) $"Good news, for once: {co} has reduced {P} to the {nm}."
    ]
    neutral = [
        @(P, nm, co) $"{cap(co)} has stripped {P} of their lofty title. They are now the {nm}."
        @(P, nm, co) $"{cap(co)} has reduced {P} to the {nm}."
        @(P, nm, co) $"{cap(co)} now styles {P} merely the {nm}."
        @(P, nm, co) $"The chancery has updated its forms: {P} is the {nm} again."
    ]
}
// the closing line about the ruler (2026-11-15): ruler = his personal name, title = "King" / "King, Grand Duke of ..."
let RANK_RULER_UP = [
    @(ruler, title, short) $"{ruler} of {short} ascends to the title of {title}."
    @(ruler, title, short) $"{ruler} of {short} now bears the title of {title}."
    @(ruler, title, short) $"{ruler} of {short} is to be addressed as {title} from now on."
    @(ruler, title, short) $"{ruler} of {short} takes the style of {title}."
]
let RANK_RULER_DOWN = [
    @(ruler, title, short) $"{ruler} of {short} must now make do with the title of {title}."
    @(ruler, title, short) $"{ruler} of {short} is merely {title} now."
    @(ruler, title, short) $"{ruler} of {short} has had to settle for the title of {title}."
    @(ruler, title, short) $"{ruler} of {short} will be addressed as {title}, and will not enjoy it."
]
let RANK_UP_TITLE = [
    @(nm, short) $"{nm}"
    @(nm, short) $"A New Crown for {short}"
    @(nm, short) $"{short} Rises in Rank"
    @(nm, short) $"Proclaimed: {nm}"
    @(nm, short) $"{short} Raised Up"
]
let RANK_DOWN_TITLE = [
    @(short) $"{short} Is Diminished"
    @(short) $"{short} Loses Rank"
    @(short) $"{short} Comes Down in the World"
    @(short) $"A Lesser Crown for {short}"
    @(short) $"{short} Brought Low"
]

// ---- C3: a Commonwealth general climbs his sub-nation's career ladder (traits Military_Career_*, see bodyguards.nut) ----
// rank names per career trait (index = trait level; the names match export_vnvs.txt Career_<nation>_<n>)
let CAREER_RANKS = {
    Military_Career_Polonus = ["none", "Rycerz", "Chorazy", "Porucznik", "Pulkownik", "Hetman Polny", "Hetman Wielki Koronny"]
    Military_Career_Romanus = ["none", "Immunis", "Signifer", "Centurion", "Tribune", "Legate", "Imperator"]
    Military_Career_Britonus = ["none", "Lieutenant", "Captain", "Major", "Colonel", "General", "Field Marshal"]
    Military_Career_Burger = ["none", "Guardsman", "Corporal", "Sergeant", "Watch-Captain", "Garrison Commander", "Lord Mayor-General"]
    Military_Career_Renaissance = ["none", "Chevalier", "Chevalier Banneret", "Capitaine", "Senechal", "Marechal", "Connetable"]
    Military_Career_Native = ["none", "Warden", "Ranger", "Captain of the Marches", "Warden of the Marches", "Lord-Marshal", "Marshal of the Free Peoples"]
}
// index = career level (0 unused); each level a pool of @(name, rank). Keep 7 entries: letters_world checks the length.
let CAREER_TEXT = [
    null,
    [
        @(n, r) $"{n} has been made {r}. A new title, and a vow he will break only in minor ways."
        @(n, r) $"{n} is now {r}, sworn before the court. He took the oath seriously, and the dinner afterwards more so."
        @(n, r) $"{n} knelt a squire and rose a {r}. His mother wept, and his creditors cheered."
        @(n, r) $"{n} was made {r}, with the usual oath and the usual hangover."
    ],
    [
        @(n, r) $"{n} is now {r}. Whoever carries the colours first dies, and he volunteered."
        @(n, r) $"{n} has been raised to {r}. The colours are his to carry, and the arrows his to collect."
        @(n, r) $"{n} is made {r}, and the colours are in his keeping. He sleeps beside them."
        @(n, r) $"{n} has risen to {r}. The men follow the colours he carries, so he had better know where he is going."
    ],
    [
        @(n, r) $"{n} is made {r}. Soldiers now salute him, and he still checks whether they mean it."
        @(n, r) $"{n} has been raised to {r}, with men of his own to lose. He has promised to lose as few as possible."
        @(n, r) $"{n} is {r} now, and the junior officers have learned his name, mostly to complain about it."
        @(n, r) $"{n} has risen to {r}. His first order was sensible, which the men found suspicious."
    ],
    [
        @(n, r) $"{n} has risen to {r}. The men under him have opinions about this."
        @(n, r) $"{n} is now {r}, with a regiment to his name. He has stopped sleeping well, which the court takes as a good sign."
        @(n, r) $"{n} has been made {r}. The regiment has a new master, and the quartermaster a new enemy."
        @(n, r) $"{n} is raised to {r}. The veterans say he will do, which from them is high praise."
    ],
    [
        @(n, r) $"{n} is named {r}, commander of the host in the field. The older officers are counting their grievances."
        @(n, r) $"{n} has been raised to {r}, and the host in the field is his. The Sejm is already arguing about his budget."
        @(n, r) $"{n} is {r} now, with a whole host under his command. He asked the court for better maps, and the court was impressed."
        @(n, r) $"{n} has been named {r}. The army is his to lead, and the blame, should it come, is his to carry."
    ],
    [
        @(n, r) $"{n} has been raised to {r}, the highest command there is. There is nobody left to promote him over."
        @(n, r) $"{n} is now {r}, first soldier of the Commonwealth. The Sejm applauded, and then checked its own powers."
        @(n, r) $"{n} has reached {r}, the summit of his career. From here, the only way is into the history books."
        @(n, r) $"{n} is named {r}. Every army of the Crown now answers to him, and he answers to the Crown."
    ]
]
let CAREER_TITLE = [
    @(rank, who) $"{rank} {who}"
    @(rank, who) $"{who} Made {rank}"
    @(rank, who) $"{who}, {rank}"
    @(rank, who) $"Promotion: {who}"
    @(rank, who) $"A New {rank}"
]

// ---- school rules (school_boons.nut): a cluster boon is gained / improved / lost, or a school is under-represented --------
// label = "Britonus", n = regions in the cluster, text = what the boon does (from school_boons), pct = the school's share.
// gone gets n = 0 and text = ""; penEnd gets pct = 0 and text = "", so neither may use them.
let BOON_T = {
    up1 = [
        @(label) $"The {label} Schools Prosper"
        @(label) $"{label} Masters Join Hands"
        @(label) $"A {label} Chain Forms"
        @(label) $"The {label} Way Spreads"
    ]
    up2 = [
        @(label) $"{label} Schools at Their Height"
        @(label) $"The {label} Way in Full Flower"
        @(label) $"{label} Masters at Their Best"
        @(label) $"The Height of the {label} Way"
    ]
    down = [
        @(label) $"The {label} Schools Falter"
        @(label) $"The {label} Chain Shrinks"
        @(label) $"Hard Times for the {label} Way"
        @(label) $"{label} Masters Lose Ground"
    ]
    gone = [
        @(label) $"The {label} Boon Is Lost"
        @(label) $"The {label} Chain Is Broken"
        @(label) $"{label} Schools Stand Alone"
        @(label) $"The {label} Masters Scatter"
    ]
    pen = [
        @(label) $"{label} Schools Neglected"
        @(label) $"The {label} Way Forgotten"
        @(label) $"{label} Masters Go Unheard"
        @(label) $"Too Few {label} Schools"
    ]
    penEnd = [
        @(label) $"{label} Schools Recover"
        @(label) $"The {label} Way Returns"
        @(label) $"{label} Masters Heard Again"
        @(label) $"The {label} Schools Rally"
    ]
}
let BOON_B = {
    up1 = [
        @(label, n, text) $"Now {n} neighbouring regions teach the {label} way, and the masters have started to cooperate. Boon: {text}."
        @(label, n, text) $"The {label} masters of {n} neighbouring regions have begun sharing pupils and recipes. Boon: {text}."
        @(label, n, text) $"There are {n} regions side by side teaching the {label} way now, and the realm feels it. Boon: {text}."
        @(label, n, text) $"The {label} schools of {n} neighbouring regions form a chain, and for once the masters agree on something. Boon: {text}."
    ]
    up2 = [
        @(label, n, text) $"The {n} regions of the {label} way stand shoulder to shoulder, and their graduates are the envy of the realm. Boon: {text}."
        @(label, n, text) $"The {label} chain has grown to {n} regions, and its masters walk about as if they owned the Sejm. Boon: {text}."
        @(label, n, text) $"With {n} regions in one chain, the {label} way is at its height. Boon: {text}."
        @(label, n, text) $"The {label} masters now teach across {n} neighbouring regions, and the results are hard to argue with. Boon: {text}."
    ]
    down = [
        @(label, n, text) $"The {label} chain has shrunk to {n} regions, and the masters are blaming each other. The boon weakens: {text}."
        @(label, n, text) $"Only {n} neighbouring regions still teach the {label} way, and the masters feel the draught. The boon weakens: {text}."
        @(label, n, text) $"The {label} schools have lost ground, down to {n} regions in a chain. What is left of the boon: {text}."
        @(label, n, text) $"The {label} masters have fewer neighbours, {n} regions now, and less to show for it. The boon weakens: {text}."
    ]
    gone = [
        @(label, n, text) $"The {label} regions no longer form a chain, and the boon is gone. The masters blame the frontier, the frontier blames the masters."
        @(label, n, text) $"The {label} chain is broken, and the boon with it. The masters are writing angry letters to each other again."
        @(label, n, text) $"Without a chain of neighbouring regions, the {label} schools have lost their boon. Each master is back to teaching alone."
        @(label, n, text) $"The {label} boon is gone: too few neighbouring regions still teach the way. The court expects a petition within the week."
    ]
    pen = [
        @(label, pct, text) $"Only {pct}% of the qualifying regions still follow the {label} way. The school is under-represented, and its boon is gone. Malus: {text}."
        @(label, pct, text) $"The {label} way is taught in just {pct}% of the qualifying regions, and the realm is paying for the neglect. Malus: {text}."
        @(label, pct, text) $"With only {pct}% of the qualifying regions, the {label} school has too few voices in the realm. Malus: {text}."
        @(label, pct, text) $"The {label} masters complain that only {pct}% of the qualifying regions still listen to them, and they are right. Malus: {text}."
    ]
    penEnd = [
        @(label, pct, text) $"The {label} school has won back its place in the realm. The penalty is lifted, and the masters are cautiously smug."
        @(label, pct, text) $"Enough regions follow the {label} way again, and the penalty is lifted. The masters have stopped writing to the Sejm, for now."
        @(label, pct, text) $"The {label} school is properly represented once more, and the penalty is gone. Its masters have sent the Sejm a very long letter of thanks."
        @(label, pct, text) $"The {label} masters are heard again in enough regions, and the penalty is lifted. They are being gracious about it, which is worse."
    ]
}

// C4: an ethnic mercenary tier switched on. who = "Elven, Dwarven and Northmen hosts" (long: titles do not use it)
let MERC_T = [
    @(who) "Swords for Hire"
    @(who) "Mercenaries at the Halls"
    @(who) "New Hosts Offer Their Swords"
    @(who) "Sell-Swords for the Crown"
    @(who) "The Auxilia Halls Fill Up"
]
let MERC_B = [
    @(who) $"{cap(who)} are ready to serve the Rzeczpospolita for pay. Their captains are waiting in the auxilia halls."
    @(who) $"The auxilia halls are full of {who}, all of them ready to fight for the Crown. The price, they insist, is fair."
    @(who) $"{cap(who)} have come to sell their swords to the Rzeczpospolita. The treasurer has been warned."
    @(who) $"Captains of {who} are waiting in the auxilia halls. Every one of them has a price, and a story about why it is fair."
]

// E1: the Commonwealth lost a whole realm region. titles (region, by = short name); openers (region, by = people phrase)
let REGION_LOST_T = [
    @(region, by) $"{region} Is Lost"
    @(region, by) $"The Loss of {region}"
    @(region, by) $"{region} Taken by {by}"
    @(region, by) $"{region} Falls to {by}"
    @(region, by) $"We Have Lost {region}"
    @(region, by) $"Mourning for {region}"
]
let REGION_LOST_B = [
    @(region, by) $"The last of our holdings in {region} fell to {by}."
    @(region, by) $"{region} is gone: {by} hold every province of it now."
    @(region, by) $"Our flag came down over the last town of {region}, and {by} raised theirs."
    @(region, by) $"We no longer hold a single province of {region}; {by} took the last of it."
    @(region, by) $"The chancery has struck {region} from the list of our lands, because {by} took the last of it."
]

// E2: a school passed half of the schooled provinces
let SCHOOL_TOP_T = [
    @(school) $"The {school} Schools Dominate"
    @(school) $"The {school} Way Prevails"
    @(school) $"{school} Masters on Top"
    @(school) $"The Realm Learns the {school} Way"
]
let SCHOOL_TOP_B = [
    @(school, pct) $"More than half of the schooled provinces ({pct}%) now teach the {school} way. The other schools are muttering about favouritism."
    @(school, pct) $"Of our schooled provinces, {pct}% follow the {school} way now. The other masters have written to the Sejm, at length."
    @(school, pct) $"The {school} way is taught in {pct}% of the schooled provinces, more than all the others together. Its masters have started dressing better."
    @(school, pct) $"The {school} schools hold {pct}% of the schooled provinces. The rival masters call it a monopoly; the {school} masters call it merit."
]

// ---- border invasions (invasions.nut, 2026-12-06): one letter when the armies appear, in hindsight ("we should have
// seen this coming"). s = short name; P = the people phrase; prov = the front province; A = "an army" / "eleven armies".
let INVASION_T = [
    @(s) $"We Should Have Seen {s} Coming"
    @(s) "The Signs Were All There"
    @(s) $"{s} Over the Border"
    @(s) "Too Late to Listen"
    @(s) $"{s} at the Gates"
]
let INVASION_B = [
    @(P, prov, A) $"The signs were all there. Our scouts wrote of campfires beyond the border, the merchants stopped coming, and the envoys of {P} stopped answering our letters. The court read every report and filed it. Now {P} have brought {A} to {prov}, and there will be no peace with them, not this year and not ever."
    @(P, prov, A) $"Every report from the frontier said the same thing, and nobody at court wanted to hear it. {cap(P)} marched {A} to {prov} while the Sejm argued about the price of salt. They have not come to talk, and they will not stop until one of us is gone."
    @(P, prov, A) $"In hindsight, the smoke on the horizon was a warning. {cap(P)} sent {A} to {prov}. The chancellor says we should have seen this coming. The Hetman says we did, and that nobody listened. It is war now, and it will not end in a treaty."
    @(P, prov, A) $"We let ourselves believe that {P} were content behind their border. They were not. They are at {prov} with {A}, and our envoys are turned away at the first gate. This is a war without end."
    @(P, prov, A) $"The border was quiet for a while, and the court took the quiet for peace. It was only {P} gathering their strength. Now they are at {prov} with {A}, and the Sejm is learning a word it never wanted to hear: forever."
    @(P, prov, A) $"Grain bought up, roads mended that nobody used, scouts who never came back: the court had every clue and solved none of them. {cap(P)} are at {prov} with {A}. There will be no peace with them."
]
// Rhun: not evil, expansionist (user, 2026-12-06): conquest and ambition rather than darkness
let INVASION_RHUN_B = [
    @(P, prov, A) $"The khans of the east told our envoys they wanted only trade. We believed them because it was cheaper than not believing them. {cap(P)} sent {A} to {prov}, and they mean to keep every field they take. There will be no peace while they want more land, and they always want more land."
    @(P, prov, A) $"{cap(P)} were always going to come west. Every map at their court ends at our border, and every one of their nobles wants an estate on the far side of it. They are at {prov} with {A}. This is a war for land, and it will not end in a treaty."
    @(P, prov, A) $"Our merchants came back from the east with stories of new roads, new forts and new horses. The court thought {P} were growing rich. They were growing ready. Now they are at {prov} with {A}, and they have come to stay."
    @(P, prov, A) $"The court mistook ambition for appetite: we thought {P} would grow fat on their own lands and stop. They did not stop. They are at {prov} with {A}, and no envoy of ours will turn them back."
]
// picture by people group (FAC[name].grp); anything else: the dark-host warning
let INVASION_PIC = { orcs = "horde_nearby", men = "diplomacy_war_declared", rhun = "diplomacy_war_declared", default = "timurids_invasion_warn" }

return {
    cap, bare, FAC, KIN, DARK, SILENT, WAR, ALLY, CAPITAL_FELL, CAPITAL_TITLE, LAST_CITY, FIELD_TITLE, FIELD_BODY, FIELD_BODY_EVIL, FAITH, DARK_HOST,
    SHADOW_TITLE, SHADOW, REGION_TITLE_T, REGION_TITLE_B, SCHOOL_OPENS_T, SCHOOL_OPENS_B, BOON_T, BOON_B, CAREER_RANKS, CAREER_TEXT, CAREER_TITLE, COUNCIL, RANK_UP, RANK_DOWN, RANK_RULER_UP, RANK_RULER_DOWN, RANK_UP_TITLE, RANK_DOWN_TITLE, MERC_T, MERC_B,
    REGION_LOST_T, REGION_LOST_B, SCHOOL_TOP_T, SCHOOL_TOP_B, INVASION_T, INVASION_B, INVASION_RHUN_B, INVASION_PIC
}
