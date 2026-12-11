# Evil taint: implementation design (ideas 20, 21, 95, 96)

Status: **BUILT 2026-11-19** (all of 20, 21, 95, 96 and the mission system), tested in game by script on
`claude_test.sav`; see "Build notes" at the end. First draft 2026-11-19; revised 2026-11-19 after user review: no new
units and no new buildings. Corruption is the dark faiths in the player's settlements, it shows itself as **missions**,
and the Hunters' Order is the body that hands most of them out. Backlog: memory `ss63-feature-backlog` (20, 21 from
batch 2; 95, 96 from batch 8).

Sources:
- API names: M2EX generated docs, 2026-11-18 build (`docs/m2ex_api_2026-11-18/api.d.nut`, `squirrel/*.md`). Every member or call named below was found there.
- Mod facts: `script/ss63/` (evil_marches, evil_hosts, battlefield_dead, necromancy, spawn, revival, letters, map_overlays, schools, util), `data/descr_religions.txt`, `data/descr_sm_factions.txt`, read 2026-11-19.
- Map numbers: a read-only scan of `map_regions.tga` + `descr_strat.txt` (`_session_tools/taint_scan.py`; 4-neighbour pixel adjacency, which only approximates the engine's `Region.neighbour`).

Legend: **API** = name checked in `api.d.nut`. **Pn** = behaviour not proven in game; the probe is in section 8. "Player" = the local faction, `commonwealth`.

---

## 0. At a glance

| # | Idea | What the player gets | Core levers (API) | New data | Effort |
|---|---|---|---|---|---|
| M | Mission system (shared) | A board of missions with deadlines, rewards and penalties; letters; reusable by other sets | `::persistent`, `FactionTurnStart`, daRg | none | M |
| 20 | Corruption spread | The dark faiths (`evil`, `beastmen`) creep into frontier settlements. When they take hold, the dark sends a **host** at the settlement: kill it in time or the town suffers (order maluses, plus one harm per kind of evil) | `Settlement.religion`, `Region.religionHistory`, `setReligion`, `Spawn.spawnNear`, `Settlement.turmoil` | none | M |
| 21 | Hunters' Order | The Order is a mission giver, not a building: it offers hunts and **"cut the root"** missions (take the dark settlement that feeds a town's dark faith, and that faith is cut back at once) | the mission system, `setReligion`, owner checks, existing EDCT traits as rewards | none | M |
| 95 | Haunted ground | Where the undead win big battles the province is haunted: the dead rise there and the dark faith grows, until a "Lay the dead to rest" mission is done | `util.onBattleEnd`, `battlefield_dead.raise` | none | S |
| 96 | Beastmen-marked forests | Woods the herds use for years become marked: herds come out of them and the beastmen faith grows, until a "Break the herd-mark" mission is done | forest `FactionTurnEnd` army scan, `Tile.groundType`, `Spawn.spawnNear` | 1 generated script data file | M |

Shared work: the corruption reading (2.1) and the mission system (2.2). 20 produces the forced missions, 21 the
offered ones, 95 and 96 add sources and their own cleansing missions.

**What was dropped from the first draft:** the 5 Order units, the chapter-house EDB chain, the `Order_Hunter` trait,
the Woodcutters unit and forest clearing (`Tile.setDeforested`), the 6 hidden resources, the parallel 0-100
corruption number, the in-battle attack bonus. None of these needs a probe any more.

---

## 1. The set: what the player experiences

The dark lands bleed into their neighbours, and the measure of it is faith: people on the frontier start to follow the
dead (`evil`) or the herds (`beastmen`). The engine already knows what that costs: religious unrest, and Commonwealth
recruit lines that need `region_religion polish` 20-80 start to fail. When the dark faith takes hold of a town, the
dark sends a host at it. The player gets a mission: destroy the host before the deadline, or the town pays. The
Hunters' Order, veterans of the war on the dying Earth, watches all of this and offers missions of its own: hunt this
barrow, break this herd-mark, and above all **cut the root**: take the dark settlement that feeds a town's dark faith,
and the faith there is broken at once.

Lore fit (`lore.md`):
- The dead rise "from old battlefields" because of the phase-shifts, and "nobody knows" why. That is haunted ground.
- The beastfolk are "evil" in one sense only: they are violent by nature. So the beastmen faith is the weaker, capped
  pressure, and only herd-marked woods are strong sources.
- The Commonwealth fled "an Earth that was dying, overrun by an infestation of something close to the undead and the
  Hell Host". The Hunters' Order is the veterans of that war.

Turn-0 facts that set the tuning (scan):

| Fact | Value |
|---|---|
| Provinces | 608 |
| Evil-held at turn 0 | 265 (forest 162, undead 101, hell 2) = 44% |
| Non-evil provinces bordering evil land | 221 (136 of them rebel). 62 border undead/hell, 176 border forest |
| Commonwealth | 2 provinces (Gdansk, Thorn), BOTH bordering forest land (Gniezno, Palanga, Stettin, Lodz, Plock) |
| Within two frontiers of the Commonwealth | 15 forest provinces, 1 Tanarukk, 1 rebel |
| Faiths | undead and hell follow `evil`, forest follows `beastmen` (`descr_sm_factions.txt`); both are in `descr_religions.txt` |

Consequence: the player starts surrounded by beastfolk land. That is why the beastmen pressure is weak and capped.
Undead land is far from the start (desert realms), so the dead come later and harder.

---

## 2. Shared infrastructure

### 2.1 Corruption is faith

There is no separate corruption number. A province's corruption is the share of the dark faiths in it:

```
dark(s) = s.religion(EVIL) + s.religion(BEAST)            // 0.0 .. 1.0, API Settlement.religion(id)
kind(s) = s.religion(EVIL) >= s.religion(BEAST) ? "dead" : "wild"
EVIL = ::game.religionId("evil"), BEAST = ::game.religionId("beastmen")
```

| Tier | dark share | Name | What it means |
|---|---|---|---|
| 0 | under 10% | Clean | nothing |
| 1 | 10-24% | Uneasy | omens (letters); a host may come (3.1), rarely |
| 2 | 25-49% | Tainted | hosts come more often; the engine's own religious unrest bites |
| 3 | 50%+ | Fallen | hosts come often; Polish recruit lines are mostly gone |

The tier needs no effect layer of its own: the engine's religious unrest and the `region_religion polish` recruit
requirements are the cost, and the missions (3.1) are the drama.

**Spread.** The engine spreads religion by itself (population, neighbours, temples of the holder). Whether the dark
faiths actually reach Commonwealth towns that way is **P15**: log `Region.religionHistory(EVIL/BEAST, 0..19)` (API,
20 turns of history) on frontier provinces over 10 turns.

- If they do: nothing more to build. The engine is the spread model.
- If they do not, or too slowly: a script **pressure pass** at the player's `PreFactionTurnStart` adds, per non-dark
  settlement, `+0.5%` evil per undead/hell-held neighbour and `+0.25%` beastmen per forest-held neighbour (a quarter
  across a frontier with `crossingCount == 0`), plus the haunted (95) and marked (96) sources, capped at 30% evil and
  15% beastmen from pressure alone. Written with `Settlement.setReligion(id, value)`, which rescales the other faiths
  so the total stays 1 (API). `revival.nut` already uses `setReligion(evil, 1.0)`.

Effects on AI and rebel provinces: the engine's own, nothing scripted (decision D2).

### 2.2 The mission system (`missions.nut` CORE, `mission_board.nut` UI)

The engine's own mission system cannot be used: M2EX exposes only `Faction.missionCount`, the `MissionFinished`
event and `ui.showMissions()`; nothing creates a mission from script, and `descr_missions.txt` missions are fixed
council/guild types. So SS6.3 gets a small mission layer of its own, written to be reused by other sets (the war
council and war aims in FEATURES_war_cycle, the Sejm in FEATURES_realm).

**A mission kind** is registered by the module that owns it:

```nut
M.kind("host", {
    giver = "dark",                       // "dark" (forced), "order" (Hunters' Order), later "council", "sejm"
    forced = true,                        // forced: no Accept/Decline, it simply happens
    check = function(m) { ... },          // -> "done" | "failed" | null (still open); called at player turn start
    reward = function(m) { ... },         // on done
    penalty = function(m) { ... },        // on failed (deadline passed)
    text = function(m) { ... }            // { title, body, target, reward, penalty } for the board and letters
})
```

**A mission** is plain data in `::persistent.missions`:

```
::persistent.missions = {
  seq = 0,
  open = [ { id, kind, giver, since, due, target = { settlement | label | prov | x, y }, data = {...}, state = "offered" | "active" } ],
  done = [ { id, kind, turn, result = "done" | "failed" | "declined", title } ],   // last 40, for the board and the chronicle (19)
  next = { order = 0 }                                                              // next offer turn per giver
}
```

Rules:
- At most **3 active missions**, plus at most 1 open offer per giver. Forced missions always fit (they push out
  nothing; a fourth forced one simply waits a turn).
- Offers expire after 4 turns. After a decline, that giver waits 6 turns; after a mission ends, 3.
- `check()` runs at the player's `FactionTurnStart`, in mission-id order, before new missions are made.
- **Letters:** one aggregated letter per turn ("The Hunters Write", "A Host at the Gates of Thorn") through
  `ss63/letters.nut` `send()`; a forced host uses `urgent` so it is never dropped by the 3-a-turn cap.
- **Shared checks** in `missions.nut`, so kinds stay short:
  - `labelGone(label)`: `campaign.findCharacterByLabel(label)` is null or dead;
  - `wonNear(x, y, since, r)`: a player win within r tiles since a turn (from a small `wins` list fed by
    `U.onBattleEnd`, last 16);
  - `owns(settlementName)`: `settlementByName(n).owner.name == "commonwealth"`;
  - `heldFor(prov, turns)`: a Commonwealth general's army stood in the province N consecutive player turns (own
    counter, so a border crossing resets it).
- **Chronicle hook:** every done/failed mission is one `annals.add(...)` row if the Chronicle (19) is built.

**Board** (`mission_board.nut`, UI): a `[Missions]` button in the map_overlays button stack, a red count while a
forced mission is open. Built like `school_choice.nut` (modal window, `ui_kit.makeTxt` / `makeBtn`, synced every 30
frames on the campaign screen).

```
+------------------------------------------------------------------+
| MISSIONS                                                    [X]  |
|------------------------------------------------------------------|
| THE DARK                                                         |
|  A Host at the Gates of Thorn (the Warherd)      5 turns left    |
|  Scatter it, or Thorn loses order for 10 years and 5% of its     |
|  people flee.                       [Show on map]                |
|------------------------------------------------------------------|
| THE HUNTERS' ORDER        Standing: Hunters (favour 4)           |
|  Active: Cut the root at Plock                   11 turns left   |
|   Take Plock, and the dead's hold on Thorn and Gdansk breaks.    |
|   Reward: dark faith in Thorn and Gdansk cut to a quarter,       |
|   2000 gold, favour +1                    [Show on map] [Abandon]|
|  Offered: Burn the barrow near Lodz              expires in 3    |
|   [Accept]  [Decline]                                            |
|------------------------------------------------------------------|
| DONE                                                             |
|  2141 PDI  The Warherd at Gniezno scattered (done)               |
|  2139 PDI  The Barrow Host of Stettin (failed)                   |
+------------------------------------------------------------------+
```

`[Show on map]` calls `::stratMap.jumpCamera(x, y)` and closes the board. Accept/Decline are daRg buttons, never
`raiseEvent(..., isChoice = true)` (unreliable on this build, memory).

### 2.3 Hooks and timing (all event names are in `events.md`)

| When | Hook | Work |
|---|---|---|
| Player turn start, before the pool update | `PreFactionTurnStart`, faction `commonwealth` (the `schools.nut` pattern) | The pressure pass, if P15 says it is needed. Recruit pools re-read requirements here (memory: pools are evaluated only at the turn-start update), so a faith change counts the same turn |
| Player turn | `FactionTurnStart`, commonwealth | Mission checks, then new hosts (20), new offers (21), haunt risings (95), letters |
| Forest turn end | `FactionTurnEnd`, faction `forest` | Herd-mark use from beastfolk armies (96) |
| Every battle, AI ones included | `util.onBattleEnd` (deduped PostBattle, `::battle.recent()`) | Haunting (95), the `wins` list for mission checks |
| Map open | `util.onMapReady` / `util.onMapOpen` | Re-pin host stacks (evil_marches ambush list) and re-apply any live capability lines. `campaignMapLoaded` fires on every return from a battle, so every re-apply must be idempotent |
| Campaign unload | `unloadCampaign` | Clear module caches. The VM outlives the campaign |

### 2.4 Engine levers (verified names, behaviour notes)

| Need | API | Notes |
|---|---|---|
| Faith reading | `Settlement.religion(id)` (0.0-1.0, reads the region's histogram), `Region.religionHistory(id, turnsAgo)` (0-19 turns back), `::game.religionId(name)` | API |
| Faith write | `Settlement.setReligion(id, value)`: sets one share and rescales the rest; lands on the region histogram, the durable state | API; used by `revival.nut`. **P16**: does the next turn-start pool update see it, and does the engine's own spread then pull it back? |
| Neighbours | `Region.neighbourCount`, `Region.neighbour(i)` -> `NeighbourRegion.region`, `.crossingCount` | `crossingCount` 0 = an impassable frontier |
| Lower order (mission penalty) | `Settlement.turmoil` (r/w, "extra turns of unrest - the add_settlement_turmoil counter") | **P1**: duration or size, order cost per point, decay |
| Lower order, fallback | `buildings.addCapability(level, 0, <unrest entry of Enum.BuildingCapability>, n, true, "hidden_resource ss63_unrest")` on the core chains, added once per process; the resource set per settlement by script | Needs ONE generic hidden resource declared in the EDB `hidden_resources` line (the only data edit of this set, and only if P1 fails). **P7**: re-evaluated when the resource flips? |
| Order write that does NOT work | `Settlement.publicOrderLastTurn` | "a write holds until the next end of round overwrites it" |
| Order readback | `Settlement.stats()` -> `publicOrder` | **P14**: dump all keys once |
| Kind-specific harm | `Settlement.plagued` (r/w), `Settlement.population` (r/w, clamps to `populationMin`), `Tile.setDevastationLevel(l)` | P13 for devastation's look and decay |
| Spawning the dark | `spawn.nut`: `spawnNear(f, x, y, unit, o)`, `fill(army, units, exp)` | NEVER for `slave` (crash). Check `f.status == 0` first |
| Pinning a stack | `Character.movementPoints = 0.0` on the owner's turn start | `evil_marches.pinAmbushes` does this for `::persistent.evilMarches.ambush` labels; needs a new export `addAmbush(label)` |
| Releasing a stack to hunt | `evil_marches.addHunter(label, mode)` | exported today |
| Letters | `require("ss63.letters").send(key, picture, title, body, opts)` | Max 3 a turn, titles cut at about 40 chars |
| Debug dump | `::mapImages.create()` -> `MapImage.fillRegion(id, r, g, b, a)`, `exportBmp(name)` | Whole-map checks without screenshots |

### 2.5 Module layout and edits to existing files

New (CORE modules in `main.nut` CORE_MODULES after `ss63.evil_hosts`; UI modules in UI_MODULES after `ss63.map_overlays`):

| File | Kind | Content |
|---|---|---|
| `script/ss63/missions.nut` | CORE | The mission store, kinds registry, turn-start checks, shared checks, letters (2.2) |
| `script/ss63/mission_board.nut` | UI | The board and its button (2.2) |
| `script/ss63/taint.nut` | CORE | Faith readings, the optional pressure pass, the host missions (20) |
| `script/ss63/taint_data.nut` | data | Tunables and all wording, like `letters_data.nut` |
| `script/ss63/hunters.nut` | CORE | The Order: favour, ranks, offered missions, rewards (21) |
| `script/ss63/haunt.nut` | CORE | 95 |
| `script/ss63/herd_marks.nut` | CORE | 96 |
| `script/ss63/herd_forest_data.nut` | generated | Per-province woodland tile counts and seed hearts (`_session_tools/gen_herd_forest_data.py`, from `map_ground_types.tga` (0,128,0) + `map_regions.tga`) |

Small edits:

| File | Edit | Why |
|---|---|---|
| `evil_marches.nut` | export `addAmbush(label)` (append to `S().ambush`) and `release(label, mode)` (drop from `ambush`, `addHunter`); turn `INCURSION_EVERY` into `incursionEvery()`, which reads `herd_marks.strongMarks()` | Pin hosts with the existing code; release them when a mission fails; incursions come faster while strong marks exist (96) |
| `battlefield_dead.nut` | `raise(job)` honours an optional `job.units` and `job.label` | Haunted-ground risings reuse its pools and hunter registration |
| `map_overlays.nut` | new mode `"taint"` (dark faith per province); export `btnPos` | Overlay (3.3); the board button |
| `main.nut` | the module lists | |

Interactions that need NO edit: `evil_hosts.nut`, `revival.nut` (slaughtered provinces are already 100% evil),
`necromancy.nut`, `forest_war.nut`, `schools.nut`, `legion_tags.nut`.

### 2.6 Data edits

**None.** No EDU, EDB, EDCT or text-file edits, no new art. The rules live in `.nut` files, so retuning never needs a
new campaign. The single exception is conditional: if P1 shows `Settlement.turmoil` cannot carry the order penalty,
one generic hidden resource `ss63_unrest` is appended to the EDB `hidden_resources` line for the capability fallback.

---

## 3. Idea 20: Corruption spread, and the hosts it draws

### 3.1 Player-facing design

**Hosts.** At each player turn start, one roll for the whole realm: every Commonwealth settlement at tier 1+ that has
no open host mission and no host in the last 10 turns adds its weight (Uneasy 2, Tainted 6, Fallen 12; percent). The
total, capped at 25%, is the chance that one host comes this turn; the town is drawn by weight. The host's type comes
from the faith and from who holds the nearest dark settlement:

| Dark faith, nearest dark holder | Host | Where it appears | Mission (forced) | Deadline | If it still stands at the deadline | When destroyed |
|---|---|---|---|---|---|---|
| `evil`, undead | **The Barrow Host**: 6-10 undead units (`evil_marches` undead pool) | pinned 4-8 tiles from the town, on the side facing the dark land | "Lay the Barrow Host of Thorn" | 8 turns | order malus in the town for 10 turns; **plague** in the town (`plagued = true`); the host is released to hunt | the town's evil share x 0.5; favour +1 with the Order |
| `evil`, hell | **The Burning Host**: 5-8 hell units | spawned 6-10 tiles out and released at once, marching on the town | "Stop the Burning Host" | 5 turns (it comes to you) | order malus for 10 turns; **burned land**: `setDevastationLevel` on 6-10 farm tiles of the province (P13) | evil share x 0.5; favour +1 |
| `beastmen`, forest | **The Warherd**: 6-10 Gor/Ungor units, Bestigors from Tainted up | pinned in the nearest woodland tile group, "gathering" | "Scatter the Warherd" | 8 turns | order malus for 10 turns; **flight**: 5% of the town's people leave (`population`, never below `populationMin`); the herd is released to hunt | beastmen share x 0.5; favour +1 |

- **Done** = the host's label is gone and the player won a battle within 3 tiles of its last tile since it appeared
  (`labelGone` + `wonNear`), the same credit rule the first draft used for quests.
- **The order malus** is the same for all three: `Settlement.turmoil` +3 (P1 sets the real size), applied once at the
  deadline and topped up each turn for 10 turns. A second failure in the same town does not stack, it restarts the 10.
- Hosts are spawned under `undead`, `hell` or `forest`, never `slave`. If that faction is dead (`status != 0`), the
  next dark faction alive sends it; if none is alive, no hosts come (the dark is beaten).
- A host never spawns inside a settlement's 2-tile ring or on a tile with an army; `Spawn.spawnNear` picks the tile.

**Omens** (tier 1+, letters only, at most one a turn, 8-turn cooldown per town): "Black Rain over Plock", "The Bells of
Thorn Rang at Midnight". Pictures `great_comet`, `timurids_invasion_warn`, `horde_nearby`, `faction_troubled`.

### 3.2 Engine implementation (pseudo-Quirrel, `taint.nut`; small helpers like `U.rnd`, `U.weighted`, `U.settlementNamed` stand for the local ones each module already has)

```nut
let U = require("ss63.util")
let M = require("ss63.missions")
let D = require("ss63.taint_data")
const CW = "commonwealth"

function darkOf(s) {
    let ev = s.religion(EVIL) ?? 0.0, bm = s.religion(BEAST) ?? 0.0
    return { share = ev + bm, kind = ev >= bm ? "dead" : "wild" }
}

function hostRoll(cw, turn) {                       // player FactionTurnStart, after M.checkAll()
    local total = 0, pool = []
    for (local i = 0; i < cw.settlementCount; ++i) {
        let s = cw.settlement(i)
        let d = darkOf(s)
        let w = D.HOST_WEIGHT[tierOf(d.share)]      // [0, 2, 6, 12]
        if (w == 0 || M.openFor("host", s.name) || turn - (S().lastHost?[s.name] ?? -99) < D.HOST_COOLDOWN) continue
        total += w; pool.append([s, d, w])
    }
    if (pool.len() == 0 || U.rnd(100) >= min(total, D.HOST_CAP)) return
    let [s, d, _w] = U.weighted(pool)
    let holder = d.kind == "wild" ? "forest" : nearestDarkHolder(s)   // "undead" | "hell"
    let f = aliveOr(holder)                          // status == 0, else the next dark faction alive, else null
    if (f == null) return
    let t = hostTile(s, d.kind)                      // facing the dark land; woodland for a Warherd
    let label = $"ss63_host_{turn}_{s.name}"
    let army = spawnHost(f, t, D.HOST_UNITS[d.kind], label)   // Spawn.spawnNear + Spawn.fill
    if (army == null) return
    if (d.kind == "hell") require("ss63.evil_marches").addHunter(label, "city")
    else require("ss63.evil_marches").addAmbush(label)
    S().lastHost[s.name] <- turn
    M.start("host", { target = { settlement = s.name, label, x = t.x, y = t.y }, due = turn + D.HOST_DUE[holder],
                      data = { faction = f.name, faith = d.kind } })
}

M.kind("host", {
    giver = "dark", forced = true,
    check = @(m) M.labelGone(m.target.label) && M.wonNear(m.target.x, m.target.y, m.since, 3) ? "done"
               : M.turn() >= m.due ? "failed" : null,
    reward = function(m) {
        let s = U.settlementNamed(m.target.settlement)
        if (s == null || s.owner?.name != CW) return
        let id = m.data.faith == "wild" ? BEAST : EVIL
        s.setReligion(id, (s.religion(id) ?? 0.0) * 0.5)
        require("ss63.hunters").favour(+1, "host")
    },
    penalty = function(m) {
        unrest(m.target.settlement, D.FAIL_UNREST, D.FAIL_TURNS)          // turmoil (P1) or the fallback
        harm(m.target.settlement, m.data.faction)                       // plague / burned land / flight
        require("ss63.evil_marches").release(m.target.label, "city")
    },
    text = @(m) D.hostText(m)
})
```

### 3.3 Custom UI

**Map panel, new mode "Taint"** in `map_overlays.nut`: each province tinted by its dark share and kind (violet for
the dead, dark green for the herds, four steps by tier), dark-held land solid, haunted provinces ghost-blue striped,
marked woods red striped. Uses the existing machinery: `colourFnFor("taint")`, opaque fills (daRg premultiplies
alpha). The summary line: "Our 23 provinces: clean 14, Uneasy 6, Tainted 2, Fallen 1. Hosts at the gates: 1."

```nut
function taintColourFn() {
    return function(name, reg) {
        let o = reg.faction?.name
        if (o == "undead" || o == "hell") return DEAD_LAND
        if (o == "forest") return WILD_LAND
        let s = reg.settlement
        if (s == null) return null
        let d = darkOf(s)
        let fill = (d.kind == "dead" ? DEAD_FILL : WILD_FILL)[tierOf(d.share)]    // null for clean
        let stripe = haunt.level(name) > 0 ? HAUNT_FILL : marks.level(name) > 0 ? MARK_FILL : null
        return stripe == null ? fill : [fill ?? LAND, stripe]
    }
}
```

Letters: host arrival (`urgent`), host destroyed, host failed, omens. All through the missions module's aggregated
letter where they belong to a mission.

### 3.4 Limits, unknowns, risks

| Item | Status | Workaround / test |
|---|---|---|
| Does the engine spread the dark faiths into CW towns at all | P15 | the script pressure pass (2.1) |
| `setReligion` and the engine spread fighting each other | P16 | measure with `religionHistory`; if the engine pulls a cleansed town straight back, the reward is a lock (`cleansedUntil`: the pressure pass skips the town for 10 turns) rather than a single write |
| Faith cuts recruitment (Polish lines need `region_religion polish` 20-80) | by design now | caps on script pressure (30% / 15%); the missions and cut-the-root cleanse it. Decision D3 |
| Order lever | P1 | fallback capability line on one hidden resource (P7) |
| Hosts inside the realm feel unfair | design | tier 1+ only, a realm-wide cap of 25% a turn, a 10-turn cooldown per town, an `urgent` letter and a board entry for each |
| A host pinned where the player cannot reach it | design | `hostTile` only picks tiles with a land path from the town (`stratMap.findValidTileNear` + the ring search in spawn.nut); the mission still fails cleanly if it is never reached |
| AI provinces | design | engine faith effects only; no hosts at AI towns (D2) |

---

## 4. Idea 95: Haunted ground

### 4.1 Player-facing design

Where the undead win a big battle, the province becomes haunted: Restless (I), Haunted (II), Accursed (III).

| Rule | Value |
|---|---|
| Trigger | A side holding the undead faction wins (`result == 2`) and the losers lost at least 1000 men (the user plays Massive unit size): h +1. At least 3000 lost: h +2. Max 3 |
| Site | The battle tile (`b.strategyX/Y`) is remembered; risings come out there |
| Faith | A haunted province is a dark source: it adds h x 0.5% evil to itself each turn (pressure pass, cap 30 + 10h %) |
| Rising dead | Per player turn: 2% / 4% / 7% (h = 1/2/3), at least 6 turns between risings. A band of 4 / 6 / 8 undead units at the site, a registered hunter |
| Who suffers | Any holder except undead/hell. In undead-held land the haunting just waits, so a player who conquers it inherits it |
| No natural decay | It stays until the mission below is done |
| Cleansing mission (Order) | **"Lay the dead of Stettin to rest"**: offered by the Order when the player holds a haunted province. Hold the province with a general's army for 3 / 4 / 5 consecutive turns (`heldFor`), then win one battle against the rising it provokes (one band spawns at the site on accepting). Deadline 15 turns. Reward: h = 0, the evil share x 0.25, favour +1 |

**Conflict with an existing rule.** On 2026-11-15 the user ruled that `battlefield_dead` raises nothing where undead,
hell or forest fought. Idea 95 asks for "occasional rising dead" on ground the undead won. Proposal: keep the
one-off battlefield rising exempt as it is, and make haunted ground the slow, province-level exception (decision D4).

### 4.2 Engine implementation (`haunt.nut`)

```nut
U.onBattleEnd("haunt", function(b) {
    let und = U.factionNamed("undead")
    if (und == null) return
    local won = false, dead = 0
    for (local s = 0; s < b.sideCount; ++s) {
        let side = b.side(s)
        let ss = ::battle.sideStrength(s)
        if (side?.result == 2 && side.hasFaction(und.id)) won = true
        else if (side?.result == 0) dead += max(0, ss.deployed - ss.remaining)
    }
    if (!won || dead < D.HAUNT_MIN) return
    let rid = ::game.tileRegionId(b.strategyX, b.strategyY)
    let reg = rid == null ? null : ::stratMap.region(rid)
    if (reg == null || reg.isSea || reg.settlement == null) return
    let e = rec(reg.name)                                    // ::persistent.haunt[prov] = { h, x, y, t, ev }
    e.h = min(3, e.h + (dead >= D.HAUNT_BIG ? 2 : 1))
    e.x = b.strategyX; e.y = b.strategyY; e.t = ::game.campaign().turnNumber
})
```

Risings: player `FactionTurnStart`, `battlefield_dead.raise({ x, y, dead = 0, units = D.RISE_UNITS[h] })` (the
`units` override is the one edit to battlefield_dead). The cleansing mission registers as kind `"lay_rest"` with
`giver = "order"`.

### 4.3 Limits, unknowns, risks

| Item | Status | Workaround / test |
|---|---|---|
| Who won | `BattleSide.result`, `hasFaction`, `sideStrength`: the pattern `necromancy.nut` and `battlefield_dead.nut` already use | - |
| Battle-site markers | The mod saw 0 markers in test turns (memory) | Not used. The trigger is the battle record |
| Naval battles | The tile is sea | Skipped via `reg.isSea` |
| Haunting piling up in undead lands | Harmless while undead hold it | Conquest inherits it; the Order then has a mission to give |

---

## 5. Idea 96: Beastmen-marked forests

### 5.1 Player-facing design

- Woods the beastfolk use for many turns become herd-marked: Herd Wood (I), Herdstone Wood (II), Heart of the Herds
  (III). Lore: "separate herds have been seen to move as one".
- Marked woods spawn herds, push the beastmen faith into their province and its neighbours, and speed up the great
  incursions.
- They are broken by a mission, not by settlers.

| Rule | Value |
|---|---|
| Eligible province | At least 40 forest tiles (`herd_forest_data.nut`) and a frontier: forest-held and bordering a non-evil province, or held by anyone else |
| Use | At each forest turn end: +1 per forest army on a woodland tile of the province (not in a settlement or fort); +3 if that army sat 2+ turns (`Character.sedentaryTurns`). -1 per turn with no beastfolk there |
| Marks | m1 at use 25, m2 at 60, m3 at 120 (use capped at 160). At most 10 marked provinces; the lowest lapses when an 11th qualifies |
| Herds | Every 15 / 10 / 6 turns: 4-6 / 6-8 / 8-12 units at the heart tile (most-used tile). Pool like `evil_marches.INC_POOL`. Hunter mode "city" |
| Incursions faster | `evil_marches.incursionEvery()` = max(30, 50 - 5 x number of m3 marks) |
| Faith | m x 0.25% beastmen into the province and its neighbours per turn (pressure pass, cap 15 + 5m %) |
| Breaking mission (Order) | **"Break the herd-mark in the woods of Lodz"**: offered when a marked wood lies in or next to Commonwealth land. On accepting, a herdstone host (m x 3 + 3 units) is pinned at the heart. Destroy it, then hold the heart's province 2 turns. Deadline 15 turns. Reward: m -1 (m = 0 gives 30 turns of immunity), the beastmen share in the province and its Commonwealth neighbours x 0.5, favour +1 |

### 5.2 Engine implementation (`herd_marks.nut`)

The use scan is unchanged from the first draft:

```nut
::events.on("FactionTurnEnd", function(p) {
    if (p?.faction?.name != "forest") return
    try {
        let f = p.faction
        let hit = {}
        for (local i = 0; i < f.armyCount; ++i) {
            let a = f.army(i)
            if (a == null || !a.valid || a.isNavy || a.inSettlement() != null || a.inFort() != null) continue
            let t = ::stratMap.tile(a.tileX, a.tileY)
            if (t == null || t.groundType != ::Enum.StrategyGroundType.woodland) continue
            let reg = ::stratMap.region(t.regionId)
            if (reg == null || !(reg.name in FOREST.prov) || !frontier(reg)) continue
            hit[reg.name] <- (hit?[reg.name] ?? 0) + (((a.leader?.sedentaryTurns ?? 0) >= 2) ? 3 : 1)
            rec(reg.name).heart = [a.tileX, a.tileY]
        }
        foreach (name, e in state().prov) {
            if (name in hit) e.use = min(160, e.use + hit[name])
            else if (e.use > 0) e.use--
        }
        relevel()
    } catch (err) { error($"ss63 herd_marks: use scan failed: {err}\n") }
})
```

- Herds: forest `FactionTurnStart`, `Spawn.spawnNear(forest, heart...)`, `Spawn.fill`, `evil_marches.addHunter(label, "city")`.
- The breaking mission registers as kind `"herd_mark"` with `giver = "order"`; its host is pinned with `addAmbush`.
- **Dense forest is never touched.** Nothing in this set writes tiles any more.

### 5.3 Limits, unknowns, risks

| Item | Status | Workaround / test |
|---|---|---|
| Payload of `FactionTurnEnd` | `.faction` read the same way `schools.nut` does | - |
| Mark explosion (162 forest provinces) | design risk | the frontier rule plus the cap of 10 |
| Herds feeding forest expansion against rebels | hunters go for the nearest enemy city | herds aim only at cities of real factions (a hunter mode "realm") |
| Faction dead | `spawnNear` on a dead faction | skip unless `forest.status == 0` |

---

## 6. Idea 21: The Hunters' Order (the mission giver)

### 6.1 Player-facing design

The Order has no house, no units and no recruit pool. It is a voice: letters signed by the Grand Huntsman, a column
on the mission board, and a standing that grows with what the Commonwealth does against the dark.

**Appearance.** The Order writes its first letter when the first host comes (3.1) or the first evil host is
destroyed by the player, whichever is first: "We crossed with you. We know what this is."

**Standing:**

| Rank | Favour | What changes |
|---|---|---|
| Watchers | 0-2 | offers: barrow hunts, lay the dead to rest |
| Hunters | 3-7 | + cut the root, break the herd-mark; rewards +25% gold |
| The Grand Hunt | 8+ | + stand against the herds (incursion hosts); the winning general's reward trait (below) gains 2 points instead of 1 |

Favour: mission done +1 (incursion host +2), host destroyed +1 (3.1), offered mission failed or abandoned -1. It never
falls below 0.

**Offered missions** (one open offer at a time; 4 turns to accept; 6 turns' silence after a decline):

| Mission | Target (how it is made) | Done when | Deadline | Reward |
|---|---|---|---|---|
| **Cut the root** (Hunters+) | A Commonwealth town at tier 1+, and its **root**: the dark-held settlement among its neighbours (or within 2 provinces) whose own dark share is highest, the nearest on a tie | the root settlement is Commonwealth-held (`owns`) | 15 turns | the town's dark faith of that kind cut to a quarter at once (`setReligion`), the other Commonwealth towns bordering the root x 0.5; 2000 gold; favour +1 |
| **Burn the barrow** | an undead stack pinned on a tile: a live ambush stack (`::persistent.evilMarches.ambush`, kind undead) within 40 tiles of a player settlement, else a new barrow host of 8-10 undead units in the dark land next to player land | `labelGone` + `wonNear` | 15 turns | 3000 gold; the evil share of the nearest Commonwealth town x 0.5; favour +1 |
| **Lay the dead to rest** (95) | a haunted Commonwealth province | 4.1 | 15 turns | 4.1 |
| **Break the herd-mark** (96, Hunters+) | a marked wood in or next to Commonwealth land | 5.1 | 15 turns | 5.1 |
| **Stand against the herds** (Grand Hunt) | a live incursion host (`evil_marches` hunter labels `ss63_incursion_*`) | destroyed by the player | 20 turns | 5000 gold; favour +2 |

"Cut the root" is the user's "get this settlement to decrease <religion> in your settlement": the player gets a
head start on clearing the dark faith instead of waiting on temples. Its root is picked when the mission is made and
stored by settlement name, so the target does not move.

**The general's reward.** The general who wins a mission battle (the winning army's leader in the `wins` entry) gets
points in an existing trait with effects against the dark: the mod already has `VendettaCumans`, `FearsCumans` and
`HatesCumans` in `export_descr_character_traits.txt`, which carry the 7 `Combat_V_Faction_UNDEAD` lines (and FOREST
and HELL lines). `CharacterRecord.addTraitPoints(name, n)` (API) uses them as they are; no EDCT edit. Which trait and
its in-game name are decision D5. The units that fought get +1 chevron (`Unit.experience`, max 9; per unit and saved
by the engine).

**Never offered:** a mission the player cannot reach (no land path), or a second mission on the same target.

### 6.2 Engine implementation (`hunters.nut`)

State:

```
::persistent.hunters = {
  known = false,                        // the Order has written its first letter
  favour = 0, rank = 0,
  hosts = 0, slain = 0,                 // evil hosts destroyed / evil men killed in player victories
  deeds = []                            // { turn, text }: the board's DONE list draws from missions.done
}
```

Counting hosts (unchanged from the first draft; `evilSide` = an evil faction on the side, or undead/hell/forest unit
types for rebel-held ambush stacks):

```nut
U.onBattleEnd("hunters", function(b) {
    let cw = U.factionNamed(CW)
    if (cw == null) return
    local mine = -1
    for (local s = 0; s < b.sideCount; ++s)
        if (b.side(s)?.hasFaction(cw.id)) mine = s
    if (mine < 0 || b.side(mine).result != 2) return
    for (local s = 0; s < b.sideCount; ++s) {
        if (s == mine || !evilSide(b.side(s))) continue
        let side = b.side(s)
        local gone = 0
        for (local a = 0; a < side.armyCount; ++a) {
            let army = side.armySlot(a)?.army              // P5: does a destroyed army read null here?
            if (army == null || !army.valid || army.unitCount == 0) gone++
        }
        if (gone == 0 && ::battle.sideStrength(s).remaining == 0) gone = side.armyCount
        H().hosts += gone
        H().slain += max(0, ::battle.sideStrength(s).deployed - ::battle.sideStrength(s).remaining)
    }
    M.recordWin(b, mine)                                  // tile, turn, winning general's label
    if (!H().known) introduce()
})
```

The "cut the root" kind:

```nut
M.kind("cut_root", {
    giver = "order", forced = false,
    check = @(m) M.owns(m.target.settlement) ? "done" : M.turn() >= m.due ? "failed" : null,
    reward = function(m) {
        let town = U.settlementNamed(m.data.town)
        let id = m.data.faith == "wild" ? BEAST : EVIL
        if (town?.owner?.name == CW)
            town.setReligion(id, (town.religion(id) ?? 0.0) * 0.25)
        foreach (n in cwNeighboursOf(m.target.settlement))
            n.setReligion(id, (n.religion(id) ?? 0.0) * 0.5)
        U.factionNamed(CW).money += payout(2000)
        favour(+1, "cut_root")
    },
    penalty = @(m) favour(-1, "cut_root"),
    text = @(m) D.cutRootText(m)
})

function offerCutRoot(cw) {                           // when the Order's next offer is due
    local best = null
    for (local i = 0; i < cw.settlementCount; ++i) {
        let s = cw.settlement(i)
        let d = darkOf(s)
        if (tierOf(d.share) == 0 || M.openFor("cut_root", s.name)) continue
        let root = rootOf(s, d.kind)                  // dark-held neighbour (or 2 provinces out) with the highest dark share
        if (root != null && (best == null || d.share > best.share))
            best = { town = s.name, root = root.name, share = d.share, kind = d.kind, x = root.tileX, y = root.tileY }
    }
    if (best != null)
        M.offer("cut_root", { target = { settlement = best.root, x = best.x, y = best.y },
                              due = M.turn() + 15, data = { town = best.town, faith = best.kind } })
}
```

### 6.3 Limits, unknowns, risks

| Item | Status | Workaround / test |
|---|---|---|
| Counting destroyed hosts | P5 | fallback: a side with 0 men remaining counts all its armies |
| Rebel-held ambush stacks fight as `slave` | known | `evilSide` by unit ownership |
| The root changes hands to a third party before the player takes it | design | the mission stays open on the settlement; only the Commonwealth taking it counts |
| Reward trait names (`...Cumans`) show in game | data | D5: use them as they are, or rename their text lines only (UTF-16 text file, not rules) |
| A cleansed town drifting back | P16 | the `cleansedUntil` lock (3.4) |

---

## 7. Build order and effort

| Step | Content | Size | Depends on |
|---|---|---|---|
| 0 | Probes P1, P5, P7, P13, P14, P15, P16 (one dev-hooks session) | 0.5 session | - |
| 1 | `missions.nut` + `mission_board.nut` (store, kinds, checks, board, letters) | ~350 + ~300 lines; 1 session | - |
| 2 | `taint.nut` + `taint_data.nut`: faith readings, the pressure pass if P15 needs it, the three host missions, Taint overlay | ~400 lines; 1 session | 1; P1, P15 |
| 3 | `hunters.nut`: favour, ranks, cut the root, burn the barrow, rewards | ~300 lines; 1 session | 1, 2; P5, P16 |
| 4 | `haunt.nut` + the `battlefield_dead.raise` override + "lay the dead to rest" (95) | ~200 lines; 0.5 session | 1, 3 |
| 5 | `herd_marks.nut` + `gen_herd_forest_data.py` + "break the herd-mark" (96) | ~300 + ~150; 1 session | 1, 3 |

Total: about 5 sessions. The mission system goes first because everything else is missions; it can be built and
tested with a dummy kind.

---

## 8. Probes (unknowns to settle first)

Each probe runs from `script/ss63/dev_hooks.nut` on `claude_test.sav` or a fresh campaign, and reports with `error()`
markers (the cfg logs at `* error`).

| Id | Question | How |
|---|---|---|
| P1 | `Settlement.turmoil`: duration or size; order cost per point; decay | Set 1 / 3 / 6 on three player towns; read `stats().publicOrder` now, after one end turn and after three; read `turmoil` back each turn |
| P5 | `BattleSide.armySlot(i).army` for a destroyed army at PostBattle | Log each slot after a win that wipes an undead stack |
| P7 | (only if P1 fails) `addCapability(<unrest>, n, "hidden_resource ss63_unrest")`: works, re-evaluates when the resource flips | Add to a core level, flip the resource on Thorn, compare `stats().publicOrder` over 2 turns |
| P13 | `Tile.setDevastationLevel(4)`: look, engine decay, money | 3 tiles, 3 turns |
| P14 | `Settlement.stats()` key list | `foreach (k, v in s.stats()) error($"{k}={v}\n")` |
| P15 | Do `evil` / `beastmen` spread into Commonwealth towns by themselves? | Log `religionHistory(EVIL/BEAST, 0)` for Thorn, Gdansk and 5 frontier rebel provinces over 10 end turns |
| P16 | `setReligion` on a Commonwealth town: shown on the settlement scroll, seen by the next turn-start pool update, pulled back by the engine? | Set evil 0.4 on Thorn, end a turn, read it and the Polish recruit options (`recruitmentOptions()`); then set it to 0.1 and watch 5 turns |

---

## 9. Test plan (the mod's test loop; described only)

Ground rules (memory `ss63-test-loop`):
- Never close the user's game. Gate the launch in the SAME command on "no M2EX running".
- Launch from the game root: `M2EX.exe "@mods/SS6.3/default.cfg" --script.run mods/SS6.3/script/dev/autoload_test.lua` (auto-loads `saves/claude_test.sav`).
- Drive everything from `script/ss63/dev_hooks.nut`. End turns with `::ui.events.clear()` then `::ui.canEndTurn() && ::ui.endTurn()`, retried every ~30-100 ticks.
- Poll `<game root>/system.log.txt` every 2-3 s. Never truncate the log while a game runs.
- Screenshots: PowerShell `CopyFromScreen`. Judge UI compiles only on a clean launch. Delete `dev_hooks.nut` afterwards.

| Test | Steps | Pass |
|---|---|---|
| TM.1 missions | Register a dummy kind from dev hooks; offer, accept, end turn (check runs), force done; then a forced one, force failed | board screenshots for each state; one letter per turn; save/load keeps `::persistent.missions` |
| T20.1 compile | Clean launch | `ss63 taint: watching N towns` marker; no FAILED lines |
| T20.2 reading | Set evil 0.3 on Thorn (`setReligion`) | tier Tainted on the overlay (screenshot) and in the log |
| T20.3 hosts | Force the roll to 100% for each kind (undead, hell, forest nearest holder) | a pinned Barrow Host / a marching Burning Host / a pinned Warherd near Thorn; one `urgent` letter; a board entry |
| T20.4 done | Win against the host (the user fights, or autoresolve via the prebattle panel) | mission done; Thorn's dark share halved; favour +1 |
| T20.5 failed | Let a host stand to the deadline | turmoil applied (P1 readback), the kind's harm (plague / devastation / population), host released (hunter list) |
| T21.1 introduce | First host or first evil host destroyed | the Order's first letter; the board column appears |
| T21.2 cut the root | Thorn at tier 1 next to a forest-held town; let the offer come; accept; `changeOwner` the root to the CW | done; Thorn's beastmen share x 0.25, other bordering CW towns x 0.5; gold paid |
| T21.3 rank | Favour 3 and 8 by dev hook | the offers widen as in 6.1 |
| T95.1 haunt | A dev-spawned undead stack beats a weak army in a CW province (or a stub battle table) | h = 1 or 2; the Order offers "lay the dead to rest" |
| T96.1 marks | `debugSet(<frontier wood>, { use = 130 })`, end turn | m = 3, a herd next forest turn, the Order offers "break the herd-mark" |

---

## 10. Decisions for the user

| Id | Question | Proposal |
|---|---|---|
| D1 | Missions plug into the mission system; no units or buildings | **decided 2026-11-19** |
| D2 | Hosts and penalties at AI towns | off: the engine's faith effects only |
| D3 | Dark faith costs Polish recruit lines (it is the corruption now) | yes, with the 30% / 15% caps on script pressure; revisit after P15 |
| D4 | Haunted-ground risings vs the 2026-11-15 "nothing rises where the dark fought" rule | haunted ground is the deliberate exception |
| D5 | The general's reward: points in `HatesCumans` (combat bonus vs the dark), renamed in its text line to something like "Hunter of the Dark"? | yes, text-only rename |
| D6 | Host penalty size: turmoil 3 for 10 turns plus one harm per kind | as written, tune after P1 |
| D7 | Should failing a forced host also cost Order favour | no: favour only moves on the Order's own missions and on hosts destroyed |
| D8 | Should the mission board also carry missions from other sets (war aims, Sejm motions) | yes, the store is generic; each set registers its own kinds |

---

## 11. Build notes (2026-11-19)

**Probes settled:** P15: the engine spreads both dark faiths into Commonwealth towns by itself (Gdansk beastmen 9% ->
16% in 3 turns), so there is no general pressure pass, only haunted/marked sources. P16: `setReligion` sticks and is
pulled back about 6 points a turn (Thorn evil 40 -> 35 -> 27 -> 21), so every cleanse sets a lock (`LOCK_TURNS` 10:
the share is clamped at PreFactionTurnStart). P1: `Settlement.turmoil` (already used by scars). P14: `stats().publicOrder`
is 0-200 percent. P5 not needed: hosts are credited by `labelGone` + a player win within 3 tiles (`wonNear`).

**Modules:** `missions.nut`, `mission_board.nut` (UI; button above Taint/Scars on ultrawide, slot 8 on 16:9), `taint.nut`
+ `taint_data.nut` (every number and the omen texts), `hunters.nut`, `haunt.nut`, `herd_marks.nut` +
`herd_forest_data.nut` (`_session_tools/gen_herd_forest_data.py`: forest + woodland tiles per province from the map
images). evil_marches gained `addAmbush`, `release`, `incursionEvery`; map_overlays the Taint mode and button.
No data files changed (battlefield_dead was not edited: haunt.nut spawns its own bands).

**Changes from the spec:**
- The 3-mission cap counts only the Order's missions; the dark's hosts always come and are not counted.
- The Burning Host's burnt land is scarred-land war damage (+30, `scars.addDamage`) instead of `setDevastationLevel`,
  which the scars tick overwrites; the Warherd's flight goes through `scars.flee` (refugees).
- Mission results add `"void"`: a target that vanished without the player closes with no reward or harm.
- Reward traits: `HatesCumans` ("Hates the Undead", undead and hell) and `HatesKievan_Rus` (bonus vs the forest); no
  text rename was needed. Lay the dead to rest pays 1,500 gold and breaking a herd-mark 2,500 (the spec gave none).

**Tested (script, in game):** hosts of each kind spawned (forest Warherd pinned in woods, undead Barrow Host); a host
destroyed with a win halved Thorn's herd faith and the lock held it through an end turn; a host left standing gave
plague + unrest 3 and was released to hunt; the Order's first letter; offers of all five kinds; cut the root (Thorn
herd faith 11% -> 2%, +2,500 gold at Hunters rank); break the herd-mark (Gniezno mark 2 -> 1 after the 2-turn hold,
neighbours cleansed); lay the dead to rest (done after 3 turns held, haunting gone); herds out of a marked wood; an AI
battle haunted Cairo by itself. The board and the Taint map render. **Not tested:** a real battle against a host
(credit and the general's trait/chevron reward use the live army of the win), hell's burnt land, the Warherd's flight,
stand against the herds, save/reload of open missions.

**Review fixes (fresh reviewer, 2026-11-19, all applied and smoke-tested):** wins record the beaten leaders' labels and
missions credit by label first (hunting targets move between checks); unique host labels; the Warherd's flight now
takes people out of the town (2493 -> 2394 in test); cleanse locks keyed by town AND faith; no duplicate or empty
hunter/ambush labels; a mission whose stack never spawned closes as void; the herd-mark hold counts from the turn
after the stone falls; a host whose town is lost closes as void; new barrows rise outside our provinces (dark land
first); the board button reads the store directly.

