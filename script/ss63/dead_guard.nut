// A dead general leaves his bodyguard behind (CORE module: event handlers only).
// When a campaign general dies, a copy of his bodyguard (same type, experience, weapon and armour levels, men and
// unit name) is created in the army he commanded - IF that army survives him.
//
// By the time `characterDied` fires the bodyguard is already detached from the general, so it cannot be read there.
// Instead a cache of every general's bodyguard is refreshed every REFRESH_TICKS ticks and after every battle
// (PostBattle - the general of a lost battle is still intact then), and the death handler looks the dead man up in it.
// The copy itself is made on a later tick: the stack is being torn down while the handler runs, and a unit cannot be
// created in a stack that is in a battle.
// Nothing is saved: a quit between the death and the copy loses the copy.

const REFRESH_TICKS = 40  // campaign ticks between cache refreshes
const MAX_TICKS = 900     // give up on an army that stays in battle
local cache = {}          // "index:generation" of the character -> snapshot
local pending = []
local sinceRefresh = 0

function say(msg) {
    println($"ss63.dead_guard: {msg}")
    error($"ss63.dead_guard: {msg}\n")
}

function keyOf(ch) {
    return $"{ch.index}:{ch.generation}"
}

function snapshot(ch) {
    let bg = ch.bodyguard
    let army = bg?.army
    let tname = bg?.type?.name
    if (bg == null || army == null || tname == null || bg.soldiers < 1)
        return null
    return {
        army = army, type = tname, xp = bg.experience, wl = bg.weaponLevel, al = bg.armourLevel,
        men = bg.soldiers, name = bg.name ?? "", who = ch.record?.fullName ?? "?"
    }
}

function refresh() {
    sinceRefresh = 0
    let next = {}
    for (local i = 0; i < ::game.factionCount(); ++i) {
        let f = ::game.faction(i)
        if (f == null)
            continue
        for (local k = 0; k < f.characterRecordCount; ++k) {
            let rec = f.characterRecord(k)
            let ch = rec?.character
            if (rec == null || !rec.isAlive || ch == null || !ch.isGeneral())
                continue
            let s = snapshot(ch)
            if (s != null)
                next[keyOf(ch)] <- s
        }
    }
    cache = next
}

::events.on("characterDied", function(ch, ...) {
    try {
        if (ch == null || !ch.isGeneral())
            return
        let live = snapshot(ch) // normally null by now; a death that leaves the bodyguard attached is read as it is
        let s = live ?? cache?[keyOf(ch)]
        if (s == null)
            return
        pending.append(s.__merge({ ticks = 0 }))
    }
    catch (e) {
        say($"death handler failed: {e}")
    }
})

// once per battle (util.onBattleEnd: PostBattle fires twice for some battles)
require("ss63.util").onBattleEnd("dead_guard", @(_b) refresh())

::events.on("campaignTick", function(...) {
    if (++sinceRefresh >= REFRESH_TICKS && pending.len() == 0) {
        try {
            refresh()
        }
        catch (e) {
            say($"refresh failed: {e}")
        }
    }
    if (pending.len() == 0)
        return
    let left = []
    foreach (p in pending) {
        if (!p.army.valid || p.army.unitCount < 1)
            continue // the stack went with him: nothing to leave the unit in
        if (p.army.inBattle && ++p.ticks < MAX_TICKS) {
            left.append(p)
            continue
        }
        try {
            let u = p.army.createUnit(p.type, p.xp, p.al, p.wl, p.men)
            if (u == null) {
                say($"{p.who}: could not leave {p.type} (stack full?)")
                continue
            }
            if (p.name != "")
                u.name = p.name
            say($"{p.who}: left {p.type} ({p.men} men, xp {p.xp}, levels {p.wl}/{p.al}, name '{p.name}') in his army")
        }
        catch (e) {
            say($"{p.who}: create failed: {e}")
        }
    }
    pending = left
})
