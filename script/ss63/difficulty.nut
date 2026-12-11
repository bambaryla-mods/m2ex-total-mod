// Campaign difficulty for the data files (2026-12-04). CORE module.
//
// M2EX has 8 campaign levels, vanilla's 4 plus 4 appended ones, numbered in that order (probed in game):
//   easy 0, medium 1, hard 2, very_hard 3, very_easy 4, extreme 5, hell 6, fair 7
// The data files cannot rely on `CampaignDifficulty = <level>` for the new ones (in a probe it answered true for any
// token, even a made-up one), so this module writes the PLAYER's level, as a rank from easiest to hardest, into the
// event counter ss63_difficulty, and the triggers test that with I_EventCounter:
//   0 fair, 1 very easy, 2 easy, 3 medium, 4 hard, 5 very hard, 6 extreme, 7 hell
// Readers: descr_faction_standing.txt (AI attitude toward the player), export_descr_character_traits.txt (Ai_Boost on
// AI generals). The AI database descr_campaign_ai_db_ex.xml reads the level itself (_session_tools/difficulty_levels.py).
// AI factions keep their own level (medium); only the local faction's is mirrored.
//
// Refreshed before every faction's turn and on every map open, so a change in the pause menu lands by the next turn.

let U = require("ss63.util")

const COUNTER = "ss63_difficulty"
// engine level -> rank
let RANK = { [0] = 2, [1] = 3, [2] = 4, [3] = 5, [4] = 1, [5] = 6, [6] = 7, [7] = 0 }
let NAMES = ["fair", "very easy", "easy", "medium", "hard", "very hard", "extreme", "hell"]

function say(msg) {
    error($"ss63.difficulty: {msg}\n") // error level: the mod's cfg hides println
}

function rank() {
    let me = ::game.localFaction()
    if (me == null)
        return null
    let lvl = ::game.campaign()?.campaignDifficultyOf(me.id)
    return lvl == null ? null : (RANK?[lvl] ?? 3) // an unknown future level counts as medium
}

function sync() {
    try {
        let r = rank()
        if (r == null)
            return
        let c = ::game.campaign()
        if ((c.getEventCounter(COUNTER) ?? -1) != r) {
            c.setEventCounter(COUNTER, r)
            say($"campaign difficulty {NAMES[r]} -> {COUNTER} = {r}")
        }
    }
    catch (e) {
        say($"sync failed: {e}")
    }
}

U.onMapOpen("difficulty", sync)
::events.on("PreFactionTurnStart", @(...) sync())

return { rank, COUNTER, NAMES }
