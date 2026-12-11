// PARKED test (2026-11-19) for the scarred land. To rerun: copy to script/ss63/dev_hooks.nut, launch with autoload_test.lua, delete the copy.
// DEV TEST (2026-11-19) for the scarred land (scars.nut). DELETE after testing.
function say(msg) {
    error($"SCARTEST: {msg}\n")
}

let U = require("ss63.util")
local tick = 0
local step = 0
local wait = 0
let T = {}

function C() {
    return ::game.campaign()
}

function cw() {
    return U.factionNamed("commonwealth")
}

function Sc() {
    return require("ss63.scars")
}

function retick() {
    ::persistent.scars.lastTick = -1
    Sc().tick()
}

// the nearest settlement to Thorn held by a non-horde, non-Commonwealth faction
function victim() {
    let cap = cw().capital
    local best = null
    local bestD = 1 << 30
    for (local i = 0; i < C().settlementCount; ++i) {
        let s = C().settlement(i)
        let o = s?.owner?.name
        if (s == null || o == null || o == "commonwealth" || o == "undead" || o == "forest" || o == "hell" || s.buildingCount < 3)
            continue
        let dx = s.tileX - cap.tileX
        let dy = s.tileY - cap.tileY
        let d = dx * dx + dy * dy
        if (d < bestD) {
            bestD = d
            best = s
        }
    }
    return best
}

function stepOne() {
    retick()      // baseline
    say($"baseline init={::persistent.scars.init}")
    let gd = C().settlementByName("Gdansk")
    T.gd <- gd
    let reg = ::stratMap.region(gd.regionId)
    T.gdProv <- reg.name
    Sc().addDamage(reg.name, 60)
    retick()
    say($"Gdansk damage {Sc().damageOf(reg.name)} tier {Sc().tierOf(reg.name)}; devastated {reg.devastatedTileCount}/{reg.fertileTileCount}; turmoil {gd.turmoil}; pop {gd.population}")
    // raze
    let v = victim()
    T.v <- v
    say($"victim {v.name} ({v.owner.name}) lvl {v.level} pop {v.population} buildings {v.buildingCount} name '{v.displayName}'")
    let ok = Sc().raze(v, U.factionNamed("undead"), v.owner.name)
    let vr = ::stratMap.region(v.regionId)
    T.vProv <- vr.name
    say($"raze {ok}: pop {v.population} buildings {v.buildingCount} frozen {v.recruitPoolFrozen} name '{v.displayName}' dmg {Sc().damageOf(vr.name)} ruin {Sc().ruinOf(vr.name) != null}")
    foreach (fl in Sc().flowsLastTurn())
        say($"  refugees {fl.from} -> {fl.to}: {fl.n}")
    // hand the ruin to the Commonwealth and open its scroll
    v.changeOwner(cw(), false)
    require("ss63.city_names").refresh()
    say($"ruin now {v.owner.name}, name '{v.displayName}'")
    ::ui.showSettlement(v)
    // a second town razed and left to the undead: it must stay a ruin through the end turn
    let saved = T.v
    T.v2 <- null
    for (local i = 0; i < C().settlementCount; ++i) {
        let s = C().settlement(i)
        let o = s?.owner?.name
        if (s != null && s != saved && o != null && o != "commonwealth" && o != "undead" && o != "forest" && o != "hell" && s.population > 1500) {
            T.v2 = s
            break
        }
    }
    if (T.v2 != null) {
        let was = T.v2.owner.name
        Sc().raze(T.v2, U.factionNamed("undead"), was)
        T.v2.changeOwner(U.factionNamed("undead"), false)
        require("ss63.city_names").refresh()
        say($"second ruin {T.v2.name} (from {was}) pop {T.v2.population} name '{T.v2.displayName}'")
    }
}

function stepTwo() {
    let v = T.v
    let m0 = cw().money
    say($"resettle: {Sc().resettle(v, cw())}; money {m0} -> {cw().money}; pop {v.population}; name '{v.displayName}'; dmg {Sc().damageOf(T.vProv)} found {::persistent.scars.prov?[T.vProv]?.found}")
    ::ui.showSettlement(T.gd)
}

function stepThree() {
    // a veteran unit in Thorn's garrison
    let army = cw().capital.army
    local u = null
    for (local i = 0; i < (army?.unitCount ?? 0); ++i) {
        let x = army.unit(i)
        if (x != null && x.general == null && x.soldiers >= 20) {
            u = x
            break
        }
    }
    if (u == null)
        return say("no unit for the grant")
    u.experience = 3
    T.u <- u
    T.pop0 <- cw().capital.population
    say($"vet unit '{u.name}' xp {u.experience} men {u.soldiers}; settleCheck: {Sc().settleCheck(u)}; militia {Sc().militiaOf(u.type.name)}")
    u.showInfoScroll()
}

function stepFour() {
    T.u.showInfoScroll()
    let cap = cw().capital
    let men = T.u.soldiers
    let err = Sc().grantLand(T.u)
    say($"grantLand: {err}; pop {T.pop0} -> {cap.population} (+{men * 2} expected); turmoil {cap.turmoil}")
    let pool = ::stratMap.region(cap.regionId).mercenaryPool
    say($"militia records {::persistent.scars.militia.len()}; pool units {pool?.unitCount}")
    require("ss63.map_overlays").openMap("scars")
}

::events.on("campaignTick", function(...) {
    tick++
    if (!U.mapUp() || tick < 150)
        return
    if (wait > 0) {
        wait--
        return
    }
    try {
        if (step == 0) { stepOne(); say("MARK step1 ruin card"); wait = 150 }
        else if (step == 1) { stepTwo(); say("MARK step2 damage card"); wait = 150 }
        else if (step == 2) { stepThree(); say("MARK step3 settle button"); wait = 150 }
        else if (step == 3) { stepFour(); say("MARK step4 scars map"); wait = 150 }
        else if (step == 4) {
            require("ss63.map_overlays").mapOn.set(false)
            T.turn0 <- C().turnNumber
            wait = 10
        }
        else if (step == 5) {
            ::ui.events.clear()
            if (C().turnNumber == T.turn0) {
                if (::ui.canEndTurn())
                    ::ui.endTurn()
                wait = 60
                return
            }
            say($"T+1: Gdansk dmg {Sc().damageOf(T.gdProv)} turmoil {T.gd.turmoil} pop {T.gd.population}; resettled dmg {Sc().damageOf(T.vProv)}")
            if (T.v2 != null)
                say($"T+1: ruin {T.v2.name} owner {T.v2.owner?.name} pop {T.v2.population} frozen {T.v2.recruitPoolFrozen} name '{T.v2.displayName}' buildings {T.v2.buildingCount}")
            say("MARK done")
        }
        else return
    }
    catch (e) {
        say($"FAILED at step {step}: {e}")
    }
    step++
})
