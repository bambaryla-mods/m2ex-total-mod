// plague.nut (CORE) - the Black Death walks the world for 50 years and leaves the dead behind (user 2026-12-23).
//   1. The plague event of turn 246 (descr_events.txt: movie, letter, the first 15 towns, on the eastern edge of the map)
//      starts it. From then on this script infects the towns of plague_data.nut from east to west, a batch a turn for
//      TURNS turns. The engine does the dying, the unrest and the end of the sickness.
//   2. Where the plague dies out, the dead rise beside the town, once per town: the dead that belong to that land
//      (evil_kin.holderAt), RISE_MIN + the town's level companies strong, with orc or elven dead among them where an orc
//      or elven faction holds the town (risen_kin.nut). No orders: the AI leads the dead (user, 2026-12-06).
//   Towns the dead or Hell hold do not catch it from the script.
// A save already past START when this was added starts its own TURNS turns when loaded, unless START + TURNS is
// already behind it.
// State (saved): ::persistent.plague = { start (turn or null), sick = {town -> true}, done = {town -> true} }
// Event handlers only, no game access at the top level.

let D = require("ss63.plague_data")
let U = require("ss63.util")
let K = require("ss63.evil_kin")
let R = require("ss63.risen_kin")
let Spawn = require("ss63.spawn")
let T = require("ss63.taint")
let TD = require("ss63.taint_data")

const RISE_MIN = 3          // companies; + the town's level (0 village .. 5 huge city)
const LIST_MAX = 8          // towns named in a letter

function say(msg) {
    error($"ss63 plague: {msg}\n")
}

function S() {
    return U.saved("plague", { start = null, sick = {}, done = {} })
}

function names(list) {
    let out = list.slice(0, list.len() > LIST_MAX ? LIST_MAX : list.len())
    let more = list.len() - out.len()
    return ", ".join(out) + (more > 0 ? $" and {more} more" : "")
}

function letter(key, picture, title, body, s) {
    try {
        require("ss63.letters").send(key, picture, title, body, { x = s.tileX, y = s.tileY, annal = "dark", urgent = true })
    } catch (e) { say($"letter failed: {e}") }
}

// the dead of this land beside the town; returns the army or null
function rise(s) {
    let f = K.holderAt(s.tileX, s.tileY, "dead")
    if (f == null)
        return null
    let n = RISE_MIN + (s.level ?? 0)
    let kin = R.unitsFor(n, R.sidesNamed(s.owner?.name, null))
    let label = $"ss63_plague_{::game.campaign().turnNumber}_{s.name}"
    let army = T.spawnHost(f, s.tileX, s.tileY, n - kin.len(), TD.HOST_POOL.undead, "Undead Skeleton Warriors", label)
    if (army != null)
        Spawn.fill(army, kin, 1)
    return army
}

function update() {
    let st = S()
    let now = ::game.campaign().turnNumber
    if (st.start == null) {
        if (now < D.START || now >= D.START + D.TURNS)
            return
        st.start = now
        say($"the plague begins on turn {now}")
    }
    let offset = now - st.start
    if (offset >= D.TURNS && st.sick.len() == 0)
        return
    let me = ::game.localFaction()?.name
    let c = ::game.campaign()
    let caught = [], risen = []
    local infected = 0, ended = 0, hosts = 0
    for (local i = 0; i < c.settlementCount; ++i) {
        let s = c.settlement(i)
        if (s == null || !s.valid || s.isMinorSettlement || (s.name in st.done))
            continue
        if (s.name in st.sick) {
            if (s.plagued)
                continue
            st.sick.$rawdelete(s.name)
            st.done[s.name] <- true
            ended++
            let army = rise(s)
            if (army == null) {
                say($"no room for the dead at {s.name}")
                continue
            }
            hosts++
            if (s.owner?.name == me)
                risen.append(s)
            continue
        }
        if (!s.plagued) {
            if (offset >= D.TURNS || !(s.name in D.towns) || D.towns[s.name] > offset || K.isDead(s.owner) || s.owner?.name == "hell")
                continue
            s.plagued = true
            infected++
        }
        else if (offset >= D.TURNS)
            continue          // a later sickness of its own, not this one
        st.sick[s.name] <- true
        if (s.owner?.name == me)
            caught.append(s)
    }
    say($"turn {now}: {infected} towns infected, {ended} recovered, {hosts} hosts of the dead, {st.sick.len()} still sick")
    if (caught.len() > 0)
        letter($"plague:{now}", "disaster_plague", "The Black Death at Our Gates",
            $"The Black Death has reached {names(caught.map(T.shown))}. The gates are shut and the pits are being dug. Keep a garrison there after the last bell: where this sickness ends, the dead do not stay buried.", caught[0])
    if (risen.len() > 0)
        letter($"plaguedead:{now}", "disaster_plague", "The Plague Pits Open",
            $"The sickness is over in {names(risen.map(T.shown))}. The dead have climbed out of the pits and stand outside the walls.", risen[0])
}

::events.on("FactionTurnStart", function(e) {
    let f = e?.faction
    if (f == null || !U.mapUp() || f.id != ::game.localFactionId())
        return
    try { update() } catch (err) { say($"update failed: {err}") }
})

return { update, rise, state = S }
