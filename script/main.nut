// SS6.3's script entry point (M2EX Quirrel). Runs after the base game's script/main.nut.
// Each feature is its own module under script/ss63/, loaded on its own so one failing does not take the others down.
//
// UI modules are required on the first campaign map, not here: daRg's constants (ROBJ_*, FLOW_*, ...) are
// compile-time names that only exist once the GUI is up, and a module using them fails to compile at plugin load.
// A UI module returns { root } - its full-screen layer. daRg has ONE overlay root (above the native UI), so this
// file installs a single root holding every module's layer, in list order (later draws on top).

println($"ss63: plugin up - api {::scripting.apiVersion()}, engine {::scripting.engineVersion()}")

const UI_MODULES = ["ss63.map_tint", "ss63.events_panel", "ss63.recruit_filter", "ss63.fort_recruit", "ss63.field_orders_window", "ss63.map_overlays", "ss63.mission_board", "ss63.orders_window", "ss63.school_choice", "ss63.bodyguards", "ss63.unsworn_window", "ss63.unit_upgrade", "ss63.settlements_window", "ss63.army_panel", "ss63.army_strips", "ss63.build_menu", "ss63.sejm_window", "ss63.research_window", "ss63.dark_attrition_ui", "ss63.scars_ui", "ss63.espionage", "ss63.chronicle_book", "ss63.legion_window", "ss63.officers_window", "ss63.training_window"]
// Modules that only register event handlers: loaded right here at plugin load. They must not touch game state
// at the top level (DataBuild phase - it throws, and a throwing plugin takes the whole VM down).
// Realms: city_names runs before realm_titles so "Barony of {capital}" sees the Polish name; cw_generals before
// region_titles so the ", Duke of X" suffix goes onto the new name.
const CORE_MODULES = ["ss63.difficulty", "ss63.start_move", "ss63.start_shuffle", "ss63.state_of_world", "ss63.neighbours", "ss63.fort_teardown", "ss63.unit_names", "ss63.city_names", "ss63.battle_ledger", "ss63.honours", "ss63.realm_titles",
    "ss63.cw_generals", "ss63.region_titles", "ss63.chronicle", "ss63.evil_marches", "ss63.invasions", "ss63.battlefield_dead", "ss63.necromancy", "ss63.dead_guard", "ss63.evil_hosts", "ss63.missions", "ss63.taint", "ss63.hunters", "ss63.orders", "ss63.haunt", "ss63.herd_marks", "ss63.merc_pools", "ss63.legion_tags", "ss63.schools", "ss63.legion_agreements", "ss63.service", "ss63.freeze", "ss63.allegiance", "ss63.posting", "ss63.field_orders", "ss63.army_sort", "ss63.volunteers", "ss63.sejm", "ss63.officers", "ss63.prices", "ss63.research", "ss63.dark_attrition", "ss63.school_boons", "ss63.school_pools", "ss63.renaissance", "ss63.letters_world", "ss63.company_survival", "ss63.annals", "ss63.free_world", "ss63.kings_oath", "ss63.reigns", "ss63.legions", "ss63.last_wishes", "ss63.world_portrait", "ss63.start_garrisons", "ss63.ship_guard", "ss63.stewards_guard", "ss63.expansion_aid", "ss63.revival", "ss63.arrivals", "ss63.castles", "ss63.outposts", "ss63.castle_build", "ss63.outpost_lords", "ss63.outpost_turn", "ss63.outpost_retrain", "ss63.lairs", "ss63.scars", "ss63.forest_war", "ss63.hell_march", "ss63.watchtower_range", "ss63.tanarukk_fix", "ss63.undead_collapse", "ss63.monster_bane", "ss63.general_models", "ss63.culture_shift", "ss63.no_rams", "ss63.garrison_guard", "ss63.plague", "ss63.training", "ss63.war_ledger", "ss63.provoke"]

function fail(msg) {
    // error() goes to the error stream, so this shows even at SS6.3's `level=* error` logging
    error($"{msg}\n")
    println(msg)
}

// Battle-only layers, loaded on the first campaign map OR the first battle frame: a custom battle from the menu never
// opens the campaign map, so they cannot wait for loadUi.
const BATTLE_UI_MODULES = []  // ss63.battle_radar removed 2026-12-10: M2EX now draws the radar markers itself

local layers = null        // UI_MODULES' roots, once the campaign map has been up
local battleLayers = null  // BATTLE_UI_MODULES' roots
function requireLayers(names) {
    let out = []
    foreach (name in names) {
        try {
            let m = require(name)
            if (m?.root != null)
                out.append(m.root)
            println($"ss63: loaded [{name}]")
        }
        catch (e) {
            fail($"ss63: FAILED [{name}] {e}")
        }
    }
    return out
}
function installOverlay() {
    try {
        let daRg = require("daRg")
        let scene = "gui_scene" in daRg ? daRg.gui_scene : ::gui_scene
        let all = [].extend(layers ?? []).extend(battleLayers ?? [])
        // The base HD UI's own overlay (script/ui/tools.nut) first: setOverlayRoot replaces it, and its frame sync is
        // what makes ::uiTools registrations (map_tint's "under" layer) show up.
        try {
            let tools = require("ui.tools")
            if (tools?.overlay != null)
                all.insert(0, tools.overlay)
        }
        catch (_e) {
        }
        let { sw, sh } = daRg
        scene.setOverlayRoot(@() { size = [sw(100), sh(100)], children = all })
        println($"ss63: overlay installed with {all.len()} layers")
    }
    catch (e) {
        fail($"ss63: overlay NOT installed: {e}")
    }
}
function loadBattleUi() {
    if (battleLayers != null)
        return false
    battleLayers = requireLayers(BATTLE_UI_MODULES)
    return true
}
function loadUi() {
    if (layers != null)
        return
    layers = requireLayers(UI_MODULES)
    loadBattleUi()
    installOverlay()
}

foreach (name in CORE_MODULES) {
    try {
        require(name)
        println($"ss63: loaded [{name}]")
    }
    catch (e) {
        fail($"ss63: FAILED [{name}] {e}")
    }
}

// Optional dev hooks for automated test runs (script/ss63/dev_hooks.nut). The file is absent in normal play, so "not
// found" stays quiet; any other failure (a compile error in a hooks file that is there) is reported.
try {
    require("ss63.dev_hooks")
    println("ss63: dev hooks loaded")
}
catch (e) {
    let msg = $"{e}"
    if (msg.indexof("not found") == null || msg.indexof("dev_hooks") == null) // the engine: "module '%s' not found"
        fail($"ss63: dev hooks FAILED: {msg}")
}

::events.on("campaignMapLoaded", @(...) loadUi())
// After the console's script_reload on the campaign map, campaignMapLoaded does not fire again; the first tick does.
::events.on("campaignTick", @(...) loadUi())
// A battle straight from the menu: only the battle layers (the campaign ones still wait for the campaign map).
::events.on("battleTick", function(...) {
    if (loadBattleUi())
        installOverlay()
})
// NB: nothing here may touch game state (game.campaign() and friends): this runs in the DataBuild phase, where
// they throw - and a plugin whose entry fails takes the whole script VM down, base HD UI included.
