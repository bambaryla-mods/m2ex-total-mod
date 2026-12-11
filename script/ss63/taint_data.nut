// Tuning and wording for the evil taint (taint.nut, hunters.nut, haunt.nut, herd_marks.nut; FEATURES_evil_taint.md).
return {
    // --- corruption = the dark faiths' share in a settlement ------------------------------------------------------------
    TIERS = [0.10, 0.25, 0.50]                 // Uneasy from 10%, Tainted from 25%, Fallen from 50%
    TIER_NAMES = ["Clean", "Uneasy", "Tainted", "Fallen"]

    // --- hosts (idea 20) ------------------------------------------------------------------------------------------------
    HOST_WEIGHT = [0, 2, 6, 12]                // per town and tier, percent; summed over the realm
    HOST_CAP = 25                              // at most this chance of one host a turn
    HOST_COOLDOWN = 10                         // turns before the same town draws another host
    HOST_DUE = { undead = 8, hell = 5, forest = 8 }
    HOST_RANGE = { undead = [4, 8], hell = [6, 10], forest = [4, 8] }   // tiles from the town
    HOST_SIZE = { undead = [6, 10], hell = [5, 8], forest = [6, 10] }
    HOST_LEADER = { undead = "Undead Black Knights", hell = "Hell Marauder Horsemen", forest = "Chieftain Bodyguard" }
    HOST_POOL = {
        undead = [["Undead Skeleton Spearmen", 4], ["Undead Zombies", 3], ["Tomb Skeleton Archers", 2], ["Undead Skeleton Warriors", 2], ["Undead Crypt Ghouls", 1], ["Undead Black Knights", 1]]
        hell = [["Hell Marauders", 4], ["Hell Axe Marauders", 2], ["Hell Marauder Horsemen", 2], ["Hell Nurglings", 1], ["Hell Bloodletters", 1]]
        forest = [["Ungor Spearmen", 3], ["Ungor Herd", 3], ["Gor Herd", 3], ["Gor Shieldbearers", 2], ["Centigors", 1]]
    }
    HOST_ELITE = { forest = [["Bestigor Herd", 1]] }   // added to the pool from Tainted up
    HOST_NAME = { undead = "the Barrow Host", hell = "the Burning Host", forest = "the Warherd" }
    REWARD_KEEP = 0.5                          // the town's share of that faith after the host is destroyed
    LOCK_TURNS = 10                            // a cleansed faith cannot climb back above its new share for this long
    FAIL_UNREST = 3                            // unrest floor (Settlement.turmoil) in the town...
    FAIL_TURNS = 10                            // ...for this long after a host is left standing
    FLIGHT = 0.05                              // Warherd: share of the town's people who flee
    BURN = 30                                  // Burning Host: war damage to the province (scars.nut)

    // --- omens (letters) ------------------------------------------------------------------------------------------------
    OMEN_CHANCE = 15                           // percent a turn that one tier 1+ town sends an omen
    OMEN_COOLDOWN = 8
    // court-voice pools (2026-11-25): title(t), sign(t), folk, court; one of each is drawn per omen (taint.omen)
    OMENS = {
        dead = {
            titles = [
                @(t) $"Black Rain over {t}"
                @(t) $"The Bells of {t}"
                @(t) $"Cold Hearths in {t}"
                @(t) $"Graves Stir at {t}"
                @(t) $"{t} Keeps Vigil"
                @(t) $"Ill Omens at {t}"
            ]
            sign = [
                @(t) $"A black rain fell on {t} for a night and a day, and the old women say the graves drank it."
                @(t) $"The bells of {t} rang at midnight with no hand on the ropes."
                @(t) $"In {t} the hearth fires burn cold, and the dogs will not go past the cemetery wall."
                @(t) $"The sexton of {t} swears the earth on the new graves has been turned from below."
                @(t) $"A fog came off the graveyard at {t} and lay in the streets until noon, smelling of the tomb."
                @(t) $"Every candle in the churches of {t} gutters out at the same hour each night, and nobody can say why."
            ]
            folk = [
                "The priests have doubled the vigils."
                "Some of the townsfolk have stopped going to mass, and a few have started going somewhere else."
                "The people bar their doors at dusk and whisper about the old faith of the dead."
                "Pilgrims are leaving the town by the north road and not coming back."
                "Mothers sew charms into their children's collars, and the priests pretend not to see."
            ]
            court = [
                "The chancery knows this sickness: we watched it eat a world before the Crossing, and we will not watch it again."
                "The court is appalled, and wants the priests to watch that town closely."
                "We did not cross between worlds to have the dead walk our streets, and the Crown wants that faith watched."
                "Nobody at court is laughing at village superstition this time."
                "The Crown has seen where this road ends, and it ends in a grave that will not stay shut."
            ]
        }
        wild = {
            titles = [
                @(t) $"Horns in the Woods by {t}"
                @(t) $"Antlered Shrines near {t}"
                @(t) $"Wild Children of {t}"
                @(t) $"Horns at {t}"
                @(t) $"{t} Is Marked"
                @(t) $"The Herd Calls to {t}"
            ]
            sign = [
                @(t) $"Horns were heard in the woods by {t}, and the herders bring their flocks in before dark."
                @(t) $"Woodcutters from {t} found a shrine of skulls and antlers a mile from the walls, and offerings had been left at it."
                @(t) $"Children of {t} run off into the forest and come back speaking of the herd."
                @(t) $"Cloven tracks circle the fields of {t} every morning and lead back into the trees."
                @(t) $"Someone in {t} has been carving the herd's marks on the doorposts, and nobody will admit to it."
                @(t) $"The cattle of {t} stampede at night towards the treeline, as if something there were calling them."
            ]
            folk = [
                "Some of the young ones have gone out to the stones."
                "The priests call it a sickness, and the parents are not so sure."
                "Half the town will not go near the woods, and the other half will not say where it goes at night."
                "The charcoal burners have stopped coming home, and nobody has gone out to look for them."
                "The townsfolk leave bread at the edge of the forest, just in case, and tell the priest nothing."
            ]
            court = [
                "The court is appalled: the beasts murder for a living, and now our own people go out to pray with them."
                "The chancery wants that forest watched, and anyone who wanders into it brought home before the herd keeps them."
                "Goat worship in a Commonwealth town. The Crown is not amused."
                "The beastfolk have never needed a reason to come, and the court would rather not send them an invitation."
                "Nobody at court wants to learn what the herd does with those who answer its call."
            ]
        }
    }

    // --- the Hunters' Order (idea 21) -------------------------------------------------------------------------------
    RANKS = [[0, "Watchers"], [3, "Hunters"], [8, "the Grand Hunt"]]
    GOLD_BONUS = 1.25                           // reward gold from Hunters up
    ORDER_TRAIT = { undead = "HatesCumans", hell = "HatesCumans", forest = "HatesKievan_Rus" }   // "Hates the Undead" / vs the beastfolk
    // TESTWUP phase 3 (2026-11-27, user): a won hunt also brings ORDER_UNIT_COUNT companies, each drawn from the list
    ORDER_UNITS = {
        undead = ["ord_dawnguard_spear", "ord_dawnguard_bow", "ord_dawnguard_lcav", "ord_dawnguard_gun", "ord_dawnguard_knights", "ord_dawnguard_dism", "ord_dawnguard_xbow", "ord_dawnguard_twoh", "ord_dawnguard_halb"]
        hell = ["ord_dawnguard_spear", "ord_dawnguard_bow", "ord_dawnguard_lcav", "ord_dawnguard_gun", "ord_dawnguard_knights", "ord_dawnguard_dism", "ord_dawnguard_xbow", "ord_dawnguard_twoh", "ord_dawnguard_halb"]
        forest = ["ord_hunters_spear", "ord_hunters_bow", "ord_hunters_lcav", "ord_hunters_gun", "ord_hunters_knights", "ord_hunters_dism", "ord_hunters_xbow", "ord_hunters_twoh", "ord_hunters_halb"]
    }
    ORDER_UNIT_COUNT = 3
    ROOT_DEPTH = 2                              // a root is a dark-held settlement up to 2 provinces out
    ROOT_KEEP = 0.25                            // the town's share of that faith after the root falls
    ROOT_NEAR_KEEP = 0.5                        // other Commonwealth towns bordering the root
    ROOT_GOLD = 2000
    ROOT_TURNS = 15
    BARROW_GOLD = 3000
    BARROW_TURNS = 15
    BARROW_RANGE = 40
    BARROW_SIZE = [8, 10]
    STAND_GOLD = 5000
    STAND_TURNS = 20

    // --- haunted ground (idea 95) -------------------------------------------------------------------------------------
    HAUNT_MIN = 2500                            // losers' dead for h +1 (Massive unit size; was 1000 until 2026-12-05)
    HAUNT_BIG = 8000                            // for h +2 (was 3000: almost every Massive battle passed it)
    HAUNT_NAMES = ["", "Restless", "Haunted", "Accursed"]
    HAUNT_RISE = [0, 1, 3, 5]                   // percent a player turn (was 2/4/7 until 2026-12-05)
    HAUNT_GAP = 6
    HAUNT_BAND = [0, 4, 6, 8]
    HAUNT_FAITH = 0.005                         // evil added per level per turn
    HAUNT_CAP = [0, 0.4, 0.5, 0.6]
    HAUNT_HOLD = [0, 3, 4, 5]                   // turns a general must hold the province to lay the dead
    LAY_TURNS = 15
    LAY_KEEP = 0.25

    // --- herd-marked woods (idea 96) ----------------------------------------------------------------------------------
    MARK_MIN_WOOD = 40
    MARK_AT = [25, 60, 120]
    MARK_USE_MAX = 160
    MARK_MAX = 10
    MARK_NAMES = ["", "Herd Wood", "Herdstone Wood", "Heart of the Herds"]
    MARK_EVERY = [0, 15, 10, 6]
    MARK_BAND = [[0, 0], [4, 6], [6, 8], [8, 12]]
    MARK_FAITH = 0.0025
    MARK_CAP = [0, 0.2, 0.25, 0.3]
    MARK_IMMUNE = 30
    BREAK_TURNS = 15
    BREAK_HOLD = 2
    BREAK_KEEP = 0.5
}
