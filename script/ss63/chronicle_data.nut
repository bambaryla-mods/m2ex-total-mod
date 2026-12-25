// Tuning and wording for the Chronicle set (annals, reigns, last_wishes, world_portrait, chronicle_book;
// FEATURES_chronicle_story.md). Data only, no game access. Lore: lore.md. Past tense in the annals, no em dashes.
return {
    // --- the annals -------------------------------------------------------------------------------------------------
    MAX_ROWS = 1500                 // the oldest unimportant rows are folded away past this
    BATTLE_MIN_MEN = 1000           // a battle goes in the book with this many men on the field in all (sieges always)
    // kind -> filter group and importance (3 = kept for the whole campaign, 1 = folded first)
    KINDS = {
        prologue = { grp = "crown", imp = 3 }, battle = { grp = "war", imp = 2 }, capture = { grp = "land", imp = 2 },
        loss = { grp = "land", imp = 2 }, capital = { grp = "world", imp = 3 }, shadow = { grp = "world", imp = 2 },
        realmLost = { grp = "land", imp = 3 }, war = { grp = "war", imp = 2 }, peace = { grp = "war", imp = 1 },
        death = { grp = "deaths", imp = 3 }, world = { grp = "world", imp = 1 }, fall = { grp = "world", imp = 3 },
        rank = { grp = "crown", imp = 3 }, title = { grp = "crown", imp = 2 }, school = { grp = "crown", imp = 2 },
        reign = { grp = "crown", imp = 3 }, wish = { grp = "deaths", imp = 3 },
        oath = { grp = "crown", imp = 3 }, free = { grp = "land", imp = 3 },
        portrait = { grp = "world", imp = 1 }, dark = { grp = "war", imp = 2 },
        legion = { grp = "crown", imp = 3 }, invasion = { grp = "war", imp = 3 },
        realm = { grp = "land", imp = 2 }   // castles, last bastions, the start (was unlisted: All tab only)
    }
    FILTERS = [["all", "All"], ["war", "War"], ["land", "Land"], ["deaths", "Deaths"], ["crown", "Crown"], ["world", "World"]]

    PROLOGUE_T = "Here Begins the Chronicle"
    PROLOGUE = "Here begins the Chronicle of the Rzeczpospolita. The Commonwealth was pulled into this world from an Earth that was dying, and came to rest on the Baltic coast around Olsztyn and Gdańsk. Its three nations, the Polonus, the Romanus and the Britonus, found strange peoples on every border, and the Tanarukk at their door. What follows is what they made of it."

    // --- battles ------------------------------------------------------------------------------------------------------
    BATTLE_T = [@(p) $"The Battle of {p}", @(p) $"The Field of {p}", @(p) $"Battle Near {p}"]
    SIEGE_T = [@(p) $"The Siege of {p}", @(p) $"The Walls of {p}"]
    WON = [
        @(g, e, p) $"Near {p}, {g} met {e} and broke them."
        @(g, e, p) $"{e} stood against {g} near {p} and were driven from the field."
        @(g, e, p) $"{g} gave battle to {e} near {p} and held the field at nightfall."
    ]
    CRUSHED = [
        @(g, e, p) $"Near {p}, {g} met {e} and cut them to pieces."
        @(g, e, p) $"{e} were destroyed near {p} by {g}; few of them saw home again."
    ]
    LOST = [
        @(g, e, p) $"Near {p}, {e} met {g} and drove our army from the field."
        @(g, e, p) $"{g} gave battle to {e} near {p} and was beaten."
    ]
    ROUTED = [
        @(g, e, p) $"Near {p}, {e} fell on {g} and destroyed his army."
        @(g, e, p) $"It was a black day near {p}: {e} broke {g}, and the army did not stop running until dark."
    ]

    // --- the schools' own voices (people keys from cw_generals.schoolOf) ---------------------------------------------
    VOICE = {
        Polonus = {
            field = "The hussars rode the survivors into the river."
            obit = "The hussars rode past his grave with their lances lowered."
            wish = @(cl) $"Sire, if this reaches you, I have ridden my last. One thing I ask: {cl}."
            crown = "The szlachta threw their caps in the air."
        }
        Romanus = {
            field = "The eagles were carried back to camp with new ribbons."
            obit = "The legion beat its shields once for every year he served."
            wish = @(cl) $"To the King, from a soldier of the Legions. My time is done. One thing I ask of the Commonwealth: {cl}."
            crown = "The legions saluted him with drawn swords, as their fathers saluted consuls."
        }
        Britonus = {
            field = "The guns were still firing at the last of them when the bugles sounded."
            obit = "The regiment fired three volleys over him and drank to his memory in the mess."
            wish = @(cl) $"Your Majesty, if this letter reaches you, I shall have been unavoidably detained. One request, if I may: {cl}."
            crown = "The regiments of the Britonus drank the King's health in every mess from Gdańsk to the frontier."
        }
        Burgensis = {
            field = "The guilds paid the wounded out of their own chests before the clerks had finished counting."
            obit = "The guildhalls hung black cloth from their windows for a month."
            wish = @(cl) $"To the King. I leave my accounts in order and one debt unpaid, which I hand to you: {cl}."
            crown = "The guildhalls rang their bells and opened their cellars."
        }
        Renaissance = {
            field = "The old nations' banners were dipped in salute to the victors."
            obit = "They buried him in the old way of his people, with his sword across his chest."
            wish = @(cl) $"Majesty, my people do not write long letters. One thing I ask: {cl}."
            crown = "The old nations sent their elders to kneel before him."
        }
        Nativus = {
            field = "The elders of the land came out to count the enemy dead."
            obit = "The elders of his people buried him in their own way, with his sword across his chest."
            wish = @(cl) $"Majesty, my people do not write long letters. One thing I ask: {cl}."
            crown = "The elders of every people under the Commonwealth came to kneel before him."
        }
    }

    // --- deaths -------------------------------------------------------------------------------------------------------
    GREAT_LEVEL = 5                 // service level that makes a general "great" (20 years; 2026-11-21 careers count years)
    GREAT_WINS = 3                  // ...or this many wins in the book's own count
    DEATH_T = {
        battle = @(n) $"The Death of {n}", natural = @(n) $"{n} Is Dead", plague = @(n) $"Plague Takes {n}",
        murder = @(n) $"The Murder of {n}", other = @(n) $"The Passing of {n}"
    }
    DEATH_B = {
        battle = @(n, p) $"{n} fell in battle near {p}, at the head of his men."
        natural = @(n, p) $"{n} died in his bed at {p}, an old soldier among old soldiers."
        plague = @(n, p) $"{n} was taken by the plague at {p}. The doctors could do nothing."
        murder = @(n, p) $"{n} was murdered at {p}. The killers were not all found."
        other = @(n, p) $"{n} died at {p}."
    }

    // --- reigns and the verdict (idea 99) ------------------------------------------------------------------------------
    MOOD_TURNS = 10
    TIERS = [[45, "glorious", "Glorious"], [15, "good", "Good"], [-14, "middling", "Middling"], [-44, "troubled", "Troubled"], [-9999, "disastrous", "Disastrous"]]
    MOOD_NAME = { glorious = "golden", good = "hopeful", middling = "steady", troubled = "doubtful", disastrous = "bitter" }
    MOOD_TEXT = {
        glorious = "+2 order in every town for 10 years, and the new king +1 Authority"
        good = "+1 order in every town for 10 years"
        middling = "nothing either way"
        troubled = "the new king -1 Authority until he wins 3 battles (at most 10 years)"
        disastrous = "the new king -2 Authority for 10 years, and unrest in the three most restless towns"
    }
    // epithet by tier and the part of the score that decided it
    EPITHETS = {
        glorious = { land = "the Conqueror", crown = "the Great", war = "the Victorious", realm = "the Great", honour = "the Great", other = "the Great" }
        good = { land = "the Bold", crown = "the Builder", war = "the Victorious", realm = "the Builder", honour = "the Just", other = "the Just" }
        middling = { other = "the Steady" }
        troubled = { land = "the Unlucky", crown = "the Hesitant", war = "the Unlucky", blood = "the Bloody", realm = "the Hesitant", disgrace = "the Unlucky", honour = "the Faithless", other = "the Hesitant" }
        disastrous = { land = "Lackland", crown = "the Lost", war = "the Defeated", blood = "the Butcher", realm = "the Ruinous", disgrace = "the Lost", honour = "the Faithless", other = "the Ruinous" }
    }
    MOOD_HALF = {
        glorious = "+1 order in every town for 5 years"
        good = "+1 order in every town for 5 years"
        middling = "nothing either way"
        troubled = "nothing: a new broom"
        disastrous = "the new king -1 Authority for 5 years, and some unrest in the three most restless towns"
    }
    PARTS = [["land", "Land"], ["crown", "Crown"], ["war", "War"], ["blood", "Blood"], ["realm", "Realm"], ["disgrace", "Disgrace"], ["honour", "Honour"]]
    VERDICT_T = "The Judgement of the Chronicle"
    VERDICT_HALF = "The Sejm chose a new broom, and the realm's hopes and grudges came to him only by half."

    // --- the election (idea 18) ------------------------------------------------------------------------------------
    SESSIONS = 3
    BACK_COST = [5000, 10000, 15000]
    BACK_SHARE = 0.05               // a backing adds this share of the votes cast so far
    GOODWILL = 5                    // votes a kept (broken) last wish adds to (takes from) its school at the next Sejm
    CANDIDATES = 4
    POOL = { Polonus = "polish", Romanus = "latin", Britonus = "english", Burgensis = "german", Nativus = "french" }
    ORIGIN = {
        Polonus = ["a younger son of the Thornwald princes", "a magnate of the Vistula marches", "a hetman's grandson from the eastern banners"]
        Romanus = ["a patrician of the Legions' houses", "a tribune's son raised in the camps", "a senator of the old consular families"]
        Britonus = ["a colonel of the old regiments", "a baronet's heir from the gun-foundries", "a viceroy's son from the frontier"]
        Burgensis = ["the guild-master of a free city", "a banker's son who bought his spurs", "a burgomaster's heir from the Hanse towns"]
        Nativus = ["a prince of the old nations", "an elder's son of the frontier peoples", "a chief of the conquered lands, sworn to the Commonwealth"]
    }
    // a man of the realm standing for his school (user 2026-11-30): the Regent, and the general with the most Authority
    ORIGIN_MAN = { regent = "the Regent of the realm", general = "the realm's most respected general" }
    SUMMONS_T = "The Sejm Is Summoned"
    CHOSEN_T = "The Sejm Has Chosen"

    // --- last wishes (idea 81) ---------------------------------------------------------------------------------------
    WISH_OPEN = 3
    WISH_TURNS = { avenge = 20, take = 15, hold = 10, son = 20, company = 20 }
    WISH_GOLD = 1500                // x his career level, at least 3000
    WISH_GOLD_MIN = 3000
    OATH_SCORE = 15                 // the King's Oath kept (broken): points on his verdict
    HONOUR_TURNS = 10               // a kept wish: +1 order in every town for this long
    // TESTWUP phase 3 (2026-11-27, user): a kept wish also brings 1 Oathkeeper company (wishes get a redesign later)
    WISH_UNITS = ["ord_oathkeepers_spear", "ord_oathkeepers_bow", "ord_oathkeepers_lcav", "ord_oathkeepers_gun", "ord_oathkeepers_knights", "ord_oathkeepers_dism", "ord_oathkeepers_xbow", "ord_oathkeepers_twoh", "ord_oathkeepers_halb"]
    WISH_CLAUSE = {
        avenge = @(t) $"do not let {t} grow old"
        take = @(t) $"take {t}"
        hold = @(t) $"keep {t} whole"
        son = @(t) $"make a soldier of my son {t}"          // retired 2026-11-27 (old saves only)
        company = @(t) $"keep my company, {t}, alive"
    }
    WISH_LINE = {
        avenge = "We meet him tomorrow. If he has the better of me, I would sleep easier knowing he followed me."
        take = "I have looked at its walls for long enough, and I would like to know they fly the white eagle."
        hold = "I held it for you. Do not let it be said that it fell the day I did."
        son = "He has my name and none of my luck yet. Give him a company and the chance I had."
        company = "They carried me for twenty years. See that they are still standing in twenty more."
    }

    // --- world portraits (idea 98) -----------------------------------------------------------------------------------
    PORTRAIT_EVERY = 10
    PORTRAIT_MAX = 60
}
