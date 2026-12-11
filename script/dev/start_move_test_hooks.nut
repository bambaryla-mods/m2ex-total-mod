// DEV TEST (2026-12-04, start randomizer plan Task 3). Copy to script/ss63/dev_hooks.nut, launch, start a NEW campaign.
// Sets a Pick choice before the move and checks the result once the map is ready. Logs "SMT PASS|FAIL <name> ..." and
// "SMT DONE" at error level. Pick the variant here:
//   (none)                     move to REGION, check everything
//   "stale_region_falls_back"  hand one of REGION's provinces to Rhun first: the move must refuse, Poland intact
//   "occupied_tile_uses_next"  a rebel army stands on the capital's first free tile: the leader takes another tile
//   "reload_does_not_rerun"    basic, then save + load: nothing moves again
let VARIANTS = []   // any of the names above; [] = basic
function has(v) { return VARIANTS.indexof(v) != null }
const REGION = "Esztergom"      // Hungary: beastmen land, two towns Esztergom (capital) + Sopron
const STALE_PROVINCE = "Munkacs_Province"
const SAVE = "claude_start_move"

let { abs } = require("math")
let U = require("ss63.util")
let SM = require("ss63.start_move")
let POOL = require("ss63.start_pool_data")

function P(msg) { error($"SMT {msg}\n") }
function check(name, ok, detail = "") { P($"{ok ? "PASS" : "FAIL"} {name} {detail}") }

local entry = null
foreach (r in POOL.regions)
    if (r.id == REGION)
        entry = r

function beforeMove(e) {
    let c = ::game.campaign()
    if (has("stale_region_falls_back")) {
        let s = ::stratMap.findRegion(STALE_PROVINCE)?.settlement
        P($"setup: {STALE_PROVINCE} -> rhun: {s?.changeOwner(U.factionNamed("rhun"), false)}")
    }
    if (has("occupied_tile_uses_next")) {
        let t = e.home[0].tiles[0]
        // Faction.armySpawn crashes at newGameLoaded (FACTION_FAMILY father slot) and rebel generals have no army there
        // yet (2026-12-04): park one of the Commonwealth's own other generals on the tile instead (moved later himself)
        let cw = U.factionNamed("commonwealth")
        let skip = [cw.leader?.character?.index, cw.heir?.character?.index]
        local g = null
        for (local i = 0; i < cw.characterCount && g == null; ++i) {
            let ch = cw.character(i)
            if (ch != null && ch.x >= 0 && ch.army != null && skip.indexof(ch.index) == null)
                g = ch
        }
        let ok = g?.relocate(t[0], t[1])
        P($"setup: {g?.record?.shortName} to {t[0]},{t[1]}: {ok} now {g?.x},{g?.y}")
    }
}

// the choice is set again at every newGameStart: unloadCampaign clears it
::events.on("newGameStart", @(...) SM.setChoice({ mode = "pick", region = REGION, seed = 1, beforeMove }))

function near(ch, x, y, r) {
    return ch != null && abs(ch.x - x) <= r && abs(ch.y - y) <= r
}

// a non-Commonwealth army on any tile within 1 of (x, y), the town tile itself excluded
function hostileBeside(x, y) {
    let found = []
    for (local dx = -1; dx <= 1; ++dx)
        for (local dy = -1; dy <= 1; ++dy) {
            if (dx == 0 && dy == 0)
                continue
            let t = ::stratMap.tile(x + dx, y + dy)
            let ch = t?.character
            if (t != null && t.hasArmy && ch != null && ch.faction?.name != "commonwealth")
                found.append($"{ch.faction?.name}@{x + dx},{y + dy}")
        }
    return found
}

function moved() {
    let c = ::game.campaign()
    let cw = U.factionNamed("commonwealth")
    let s0 = c.settlementByName(entry.home[0].settlement), s1 = c.settlementByName(entry.home[1].settlement)
    let thorn = c.settlementByName("Thorn"), gdansk = c.settlementByName("Gdansk")
    let st = SM.state()
    check("owners", s0?.owner?.name == "commonwealth" && s1?.owner?.name == "commonwealth" && thorn?.owner?.name == "slave"
        && gdansk?.owner?.name == "slave", $"{s0?.owner?.name} {s1?.owner?.name} Thorn={thorn?.owner?.name} Gdansk={gdansk?.owner?.name}")
    check("capital", cw?.capital?.name == entry.capital, $"{cw?.capital?.name}")
    let leader = cw?.leader?.character, heir = cw?.heir?.character
    check("leader_at_capital", near(leader, s0.tileX, s0.tileY, 5), $"leader {leader?.x},{leader?.y} capital {s0.tileX},{s0.tileY}")
    check("heir_at_second_town", near(heir, s1.tileX, s1.tileY, 5), $"heir {heir?.x},{heir?.y} town {s1.tileX},{s1.tileY}")
    local away = []
    for (local i = 0; i < (cw?.characterCount ?? 0); ++i) {
        let ch = cw.character(i)
        if (ch != null && ch.x >= 0 && !near(ch, s0.tileX, s0.tileY, 6) && !near(ch, s1.tileX, s1.tileY, 6))
            away.append($"{ch.record?.shortName}@{ch.x},{ch.y}")
    }
    check("everyone_home", away.len() == 0, ", ".join(away))
    // every general still leads his starting stack (descr_strat: leader 15 units, heir 15, Dargorad 7, Albert, Jarogniew)
    local thin = []
    local sizes = []
    for (local i = 0; i < (cw?.characterCount ?? 0); ++i) {
        let ch = cw.character(i)
        if (ch == null || ch.x < 0 || !ch.isGeneral())
            continue
        let n = ch.army?.unitCount ?? 0
        sizes.append($"{ch.record?.shortName}={n}")
        if (n < 2)
            thin.append($"{ch.record?.shortName}={n}")
    }
    check("stacks_came_along", thin.len() == 0, $"{", ".join(sizes)}")
    foreach (s in [thorn, gdansk]) {
        let a = s?.army
        local names = []
        for (local i = 0; i < (a?.unitCount ?? 0); ++i)
            names.append(a.unit(i)?.type?.name ?? "?")
        check($"old_town_rebel_garrison_{s?.name}", names.len() == POOL.thorn.rebels.len(), ", ".join(names))
        // nothing of the Commonwealth's stayed behind (a governor's bodyguard or an uncarried unit)
        local cwLeft = []
        for (local i = 0; i < (a?.unitCount ?? 0); ++i) {
            let u = a.unit(i)
            if (u?.general != null || u?.army?.faction?.name == "commonwealth")
                cwLeft.append(u?.type?.name ?? "?")
        }
        check($"old_town_nothing_left_{s?.name}", cwLeft.len() == 0, ", ".join(cwLeft))
    }
    P($"info: partial = {st?.partial}")
    let hostile = hostileBeside(s0.tileX, s0.tileY).extend(hostileBeside(s1.tileX, s1.tileY))
    // the occupied variant parks a rebel beside the capital on purpose
    check("no_hostile_beside_home", hostile.len() == 0 || has("occupied_tile_uses_next"), ", ".join(hostile))
    let g = [s0, s1, thorn, gdansk].map(@(s) s?.army?.unitCount ?? 0)
    check("garrisons", g.reduce(@(a, b) a < b ? a : b) > 0, ", ".join(g.map(@(n) $"{n}")))
    let bm = ::game.religionId("beastmen"), pl = ::game.religionId("polish")
    let tb = thorn?.religion(bm) ?? -1, hp = s0?.religion(pl) ?? -1
    check("faith", tb >= 0.45 && tb <= 0.55 && hp >= 0.45 && hp <= 0.55, $"Thorn beastmen {tb} home polish {hp}")
    // a town start_move could not garrison is filled later by start_garrisons: with the Commonwealth's unit at the new home
    // and the rebels' beasts at the old one, never the old holder's
    let SG = require("ss63.start_garrisons")
    let GD = require("ss63.start_garrison_data")
    let beast = require("ss63.beast_terrain")
    let want0 = beast.remapAll(type(GD.Thorn) == "array" ? GD.Thorn : [GD.Thorn], null, s0.name)
    let got0 = SG.unitsFor(s0.name), gotT = SG.unitsFor("Thorn")
    check("start_garrisons_follow_the_move", got0 != null && ", ".join(got0) == ", ".join(want0) && gotT != null
        && gotT.len() == POOL.thorn.rebels.len(), $"{s0.name}: {", ".join(got0 ?? [])} (want {", ".join(want0)}); Thorn: {", ".join(gotT ?? [])}")
    check("state_saved", st.done && st.region == REGION && st.mode == "pick", $"{st.done} {st.mode} {st.region} turn {st.turn}")
}

function refused() {
    let c = ::game.campaign()
    let cw = U.factionNamed("commonwealth")
    let st = SM.state()
    let thorn = c.settlementByName("Thorn"), s0 = c.settlementByName(entry.home[0].settlement)
    check("stale_refused", st.done && st.region == null && st.mode == "poland", $"{st.done} {st.mode} {st.region} {st?.refused}")
    check("poland_intact", thorn?.owner?.name == "commonwealth" && cw?.capital?.name == "Thorn" && s0?.owner?.name != "commonwealth",
        $"Thorn={thorn?.owner?.name} capital={cw?.capital?.name} {s0?.name}={s0?.owner?.name}")
}

local phase = 0      // 0 waiting, 1 checked, 2 reloaded and checked
local firstTurn = -1
local ticks = 0
::events.on("campaignTick", function(...) {
    if (phase >= 2 || !U.mapUp() || entry == null || ++ticks < 60)
        return
    ticks = 0
    if (phase == 0) {
        phase = 1
        if (has("stale_region_falls_back"))
            refused()
        else
            moved()
        if (has("occupied_tile_uses_next")) {
            let t = entry.home[0].tiles[0]
            let leader = U.factionNamed("commonwealth")?.leader?.character
            check("leader_not_on_occupied_tile", leader != null && !(leader.x == t[0] && leader.y == t[1]), $"{leader?.x},{leader?.y}")
        }
        if (has("reload_does_not_rerun")) {
            firstTurn = SM.state().turn
            P($"save {::game.save(SAVE)} load {::game.load(SAVE)}")
            return
        }
        phase = 2
        P("DONE")
        return
    }
    // phase 1 after the reload
    phase = 2
    let thorn = ::game.campaign().settlementByName("Thorn")
    check("reload_does_not_rerun", SM.state().turn == firstTurn && SM.state().done && thorn?.owner?.name == "slave",
        $"turn {SM.state().turn} vs {firstTurn}, Thorn={thorn?.owner?.name}")
    moved()
    P("DONE")
})
::events.on("unloadCampaign", function(...) {
    if (phase == 1 && has("reload_does_not_rerun"))
        ticks = 0
})
