// Border invasions: the tunables (user decisions 2026-12-06, spec docs/superpowers/specs/2026-12-06-border-invasions-design.md).
// Hand-edited. The rosters themselves are generated: invasion_rosters.nut (_session_tools/gen_invasion_data.py).
// Indexes by difficulty rank (difficulty.nut): 0 fair, 1 very easy, 2 easy, 3 medium, 4 hard, 5 very hard, 6 extreme, 7 hell.

return {
    // who invades the Commonwealth on first bordering it
    HOSTILE = {
        yrch = true, uruks = true, goblins = true, ondonti = true, tanarukk = true, scros = true,   // the orcs
        adunaim = true, noldor = true, imperium = true,
        rhun = true,                     // not evil, but expansionist
        duergar = true, laconum = true   // the "dawi": Dourhands and Lacon-Um
    }
    COUNTDOWN_MIN = 25   // war comes COUNTDOWN_MIN..COUNTDOWN_MAX turns after the first border (was 1..20 until 2026-12-09)
    COUNTDOWN_MAX = 50
    // stacks = round((Commonwealth full regions + invader full regions) x MULT[rank]), at least 1, no cap
    MULT = [1, 0.5, 0.75, 1, 1.25, 1.5, 1.75, 2]
    // percent militia / professional / elite in a stack
    // 2026-12-10 "fewer elites": every rank moved one difficulty step toward militia (was
    // [[45,40,15],[70,25,5],[60,30,10],[45,40,15],[35,45,20],[25,45,30],[15,45,40],[5,40,55]])
    RATIO = [[60, 30, 10], [80, 20, 0], [70, 25, 5], [60, 30, 10], [45, 40, 15], [35, 45, 20], [25, 45, 30], [15, 45, 40]]
    // percent infantry / missile / cavalry inside a tier
    KIND_MIX = { inf = 55, missile = 25, cav = 20 }
    STACK = 20               // units per stack, the general's own unit included
    // gunpowder units (g = true in the rosters) stay out of the stacks until this escalation stage has fired: the stage
    // that unlocks every Middle-earth cannon, turn 315 (user 2026-12-06: "gunpowder units should wait")
    GUN_STAGE = "ESC_STANDING"
    INVADE_PRIORITY = 1000   // the AI's invadePriority toward the Commonwealth (organic band about 250-800)
}
