// Tuning for the scarred land (ss63/scars.nut; FEATURES_scarred_land.md). Every number of the design lives here.
return {
    // --- damage (0..100) and its tiers --------------------------------------------------------------------------
    TIERS = [20, 50, 80]                  // Scarred from 20, Ravaged from 50, Ruined from 80
    TIER_NAMES = ["Sound", "Scarred", "Ravaged", "Ruined"]
    GROWTH_KEPT = [1.0, 0.667, 0.333, 0.0] // share of each turn's growth a province keeps, by tier
    BURNT = [0.0, 0.25, 0.5, 1.0]         // share of the fertile tiles scorched, by tier
    MAX_SCORCH = 255                      // engine cap: the save stores Region.devastatedTileCount in a byte, so more than this wraps on load
    TURMOIL = [0, 1, 2, 3]                // unrest floor by tier (Settlement.turmoil decays 1 a turn; re-stamped each turn)
    LEAVE = [0.0, 0.0, 0.02, 0.04]        // share of the people above the floor who leave each turn, by tier

    // sources (per world tick)
    SIEGE = 4
    ENEMY_NEAR = 2
    HORDE_NEAR = 4
    NEAR_TILES = 8
    CAPTURE = 10
    SACK = 30
    EXTERMINATE = 50
    PLAGUE = 1
    LEAVE_SIEGE = 0.02
    LEAVE_ENEMY = 0.01
    LEAVE_HORDE = 0.03
    LEAVE_CAPTURE = 0.03
    LEAVE_SACK = 0.08
    LEAVE_PLAGUE = 0.01
    // battle: damage min(25, 2 + sqrt(dead) / 2), leave min(10%, 1% + sqrt(dead) / 500)

    // recovery per quiet tick
    HEAL = 2
    HEAL_AI = 1                            // extra for a non-horde AI holder (it never pays)
    HEAL_GOVERNOR = 1
    HEAL_FUND = 3
    HEAL_VETS = 2

    // --- refugees -----------------------------------------------------------------------------------------------
    SURVIVE = 0.75                         // share of the leavers who reach safety
    MAX_ARRIVAL = 0.25                     // a receiver takes at most this share of its own people per tick
    SPIKE_SMALL = 0.03                     // arrivals of 3% of the town: +1 unrest; 8%: +2
    SPIKE_BIG = 0.08

    // --- ruins --------------------------------------------------------------------------------------------------
    RAZERS = require("ss63.evil_kin").darkSet()   // horde split 2026-12-11: all twelve and Hell
    RAZE_FLEE = 0.7                        // share of the people above the floor who flee a razing (the rest die)
    KEEP_CHAINS = { hinterland_roads = true, hinterland_castle_roads = true, port = true, castle_port = true }
    PREFIX = "Ruins of "
    RESETTLE_COST = [800, 1500, 2500, 4000, 6000, 8000]    // by settlement level
    RESETTLE_POP = [800, 1200, 2000, 3000, 4500, 6000]
    RESETTLE_DMG = 60
    AI_RESETTLE_PAID = 5                   // turns an AI waits before paying to resettle
    AI_RESETTLE_FREE = 15
    LETTER_SIGHT = 15                      // tiles from a Commonwealth settlement for a razing letter

    // founding charter: a one-off gift when the first school is established in a resettled ruin
    CHARTER = {
        polonus = { unit = "Polish Swordsmen of Empire mounted", text = "a company of Mounted Pospolite joins the garrison" }
        britonus = { building = "corn_exchange", chain = "market", text = "a market is raised" }
        romanus = { building = "roads", chain = "hinterland_roads", text = "roads are laid" }
        burgher = { building = "town_hall", chain = "city_hall", unit = "Halberdmen", text = "a town hall is raised (Halberdmen in a castle)" }
        native = { people = 0.5, text = "the people come home: half as many settlers again" }
    }

    // --- gold ---------------------------------------------------------------------------------------------------
    FUND_BASE = 1000
    FUND_PER_POINT = 20
    FUND_TURNS = 10
    RUSH_PER_POINT = 120                   // AI rush price only (the Commonwealth rushes with its garrison, 2026-11-29)
    UPKEEP_PER_POINT = 50                  // Commonwealth: gold a turn per damage point (user 2026-11-29; income untouched)
    ARMY_POINTS_MIN = 20                   // garrison points needed to rush or clear a lair: sum of (chevrons + 1), max 10 a unit
    RUSH_TURNS = 2                         // the garrison cannot move while it rebuilds; the damage clears after
    RUSH_LOSS_MAX = 0.10                   // each unit loses 0..10% of its men
    RUSH_CHEVRON_ONE_IN = 4                // and 1 unit in 4 loses a chevron
    CLEAR_TURNS = 3                        // a lair clearing: the garrison frozen, losing (15 - command)% of its men each turn
    CLEAR_COMMAND = 15
    AI_RUSH_MIN = 50                       // an AI rushes only Ravaged-or-worse land...
    AI_RUSH_RICH = 4                       // ...and only with 5x the price in the treasury (4x left after paying)

    // --- veteran land grants -----------------------------------------------------------------------------------------
    VET_XP = 3
    VET_MIN_MEN = 20
    VET_POP_PER_MAN = 2
    VET_HEAL_NOW = 20
    VET_HEAL_TURNS = 10
    VET_ORDER_TURNS = 15                   // unrest cleared every turn for this long
    VET_COOLDOWN = 3
    MILITIA_MAX = 3
    MILITIA_PRICE = 0.5
}
