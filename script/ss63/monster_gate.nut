// Monster gate (user 2026-12-18: "the various armoured trolls, ologhai and similar should not be available to hordes from
// the start. they're pretty much undefeatable by militia or even professionals").
// Recruitment is gated in the EDB (event counter ESC_MORDOR, turn 85: _session_tools/monster_gate.py). This module does the
// same for every unit a SCRIPT puts on the map: garrisons, castles, beast hosts, lairs, risings. Before OPEN_TURN each
// monster is swapped for an ordinary unit of the same faction. The Commonwealth's elite units open on turn 55.
// spawn.nut, castles.nut, start_garrisons.nut and start_move.nut call it. A pure helper: no handlers.

const OPEN_TURN = 85

let STAND_IN = {
    // Uruks, Yrch, Goblins, Ondonti, Angmar, Duergar
    ["Battle Trolls"] = "2handed Orcs",
    ["Mountain Trolls"] = "2handed Orcs",
    me_olog_hai = "me_orc_host",
    me_troll_drummers = "me_orc_host",
    me_great_beasts = "me_orc_host",
    me_isengard_half_trolls = "Uruk Cleavers",
    me_trolls_of_the_white_hand = "Uruk Cleavers",
    me_trolls = "me_goblin_band",
    me_cave_trolls = "me_goblin_band",
    me_armoured_half_trolls = "me_blackshield_warriors",
    me_savage_half_trolls = "me_blackshield_warriors",
    me_troll_avengers = "me_blackshield_warriors",
    me_cave_troll_drummers = "me_blackshield_warriors",
    me_snow_trolls = "me_blackshield_warriors",
    ["Snow Trolls"] = "Angmarim Infantry",
    me_crag_trolls = "me_dourhand_axemen",
    me_armoured_crag_trolls = "me_dourhand_axemen",
    me_blue_crag_troll_hurlers = "me_dourhand_axemen",
    tw_akhulahan = "me_dourhand_axemen",
    tw_imperfect = "me_dourhand_axemen",
    // the beast hordes
    Minotaurs = "Gor Shieldbearers",
    pit_lords = "Gor Shieldbearers",
    bt_tree_kin = "Gor Shieldbearers",
    tw_armored_trolls = "bt_skavenslaves",
    bt_rat_ogres = "bt_clanrats",
    tw_daedroths = "hs_marsh_sword_axes",
    bt_kroxigors = "bt_skink_cohort",
    bt_carnosaur = "bt_saurus",
    bt_stegadon = "bt_saurus",
    // the dead
    iron_golems = "hs_barrow_axes",
    dark_iron_golems = "hs_barrow_axes",
    frost_giants = "hs_barrow_axes",
    barrow_trolls = "hs_barrow_axes",
    bt_crypt_horrors = "bt_har_ganeth_executioners",
    mire_colossus = "Grave guard",
    ["Tomb Ushabti"] = "Tomb Guard",
    ["Tomb Ushabti Great Bows"] = "Tomb Skeleton Archers",
}

function closed() {
    return (::game.campaign()?.turnNumber ?? 0) < OPEN_TURN
}

function swap(name) {
    return name in STAND_IN && closed() ? STAND_IN[name] : name
}

function swapAll(names) {
    return closed() ? names.map(@(n) n in STAND_IN ? STAND_IN[n] : n) : names
}

return { swap, swapAll, OPEN_TURN }
