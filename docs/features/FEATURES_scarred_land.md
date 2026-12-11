# Scarred Land: implementation design

SS6.3 backlog ideas **16 Ruins to reclaim, 31 Frontier colonists, 34 Refugees, 35 Veteran land grants, 48 Rebuilding**.
Written 2026-11-19. **BUILT 2026-11-19 (16, 34, 35, 48; NOT 31 colonists)**, tested in game by script
(`script/dev/scars_test_hooks.nut`): `ss63/scars.nut` + `scars_data.nut` (CORE), `scars_ui.nut` (card left/right of the
own settlement scroll, ruin card with Resettle, Settle button + land-grant window), Scars mode in map_overlays (button
above the stack on ultrawide), hooks in city_names ("Ruins of " prefix), evil_hosts (raze instead of halving), schools
(founding charter on establishment), revival (free resettle). **Changes from this design, decided 2026-11-19:** no
ruins model (user: name only, "Ruins of Warsaw"); NO EDB generator and no hidden resources: order effects are a
`Settlement.turmoil` floor re-stamped every tick (probe: turmoil 3 cost ~34 order points and decays 1 a turn), the
veterans' "+order" is unrest cleared for 15 turns, funding only speeds healing, and founding charters are one-off gifts
only; refugee spikes need no take-back (turmoil decays by itself); no Scars-map flow lines. Probe results: burnt fields
(`devastatedTileCount`) persist and cost income at once; `destroyBuilding`, `recruitPoolCount = 0` + `recruitPoolFrozen`
work; a ruin's population creeps back (re-pinned each tick); `MercenaryPool.addUnit` works with `crusading` as an
integer (0). Original text follows. Every API name below was checked
against the M2EX generated `api.d.nut` (generated 2026-11-18) and against the SS6.3 modules that already use it.

Markers:

- **[API]** the name exists in `api.d.nut` with this signature and access.
- **[USED]** an SS6.3 module already calls it and it worked in game (module named).
- **[UNTESTED]** it exists in the API, but nothing in SS6.3 has exercised it. The behaviour shown is what the docs say. Probe id in brackets, see section 13.
- **[GUESS]** not documented (event payload fields, engine side effects). The design has a fallback.
- **MISSING** there is no API for it. The workaround is given.

---

## 1. At a glance

| # | Idea | Feasibility | What carries it | Build phase |
|---|---|---|---|---|
| 48 | Rebuilding | works | damage model in script; growth clamp through `Settlement.population` [USED]; burnt fields through `Region.devastatedTileCount` [UNTESTED]; order malus through EDB lines gated by hidden resources | 1 |
| 34 | Refugees | works | `Settlement.population` [USED]; land frontiers `Region.neighbour(i)` [USED]; arrival unrest `Settlement.turmoil` [UNTESTED] | 1 |
| 16 | Ruins to reclaim | works with workaround | the engine cannot raze (MISSING), so a ruin is a STATE: buildings destroyed, population pinned at 500, pools emptied and frozen, renamed, model swapped (`game.models.setOnTile` [UNTESTED] plus a ruins `.cas` that does not exist yet) | 2 |
| 35 | Veteran land grants | works with workaround | no hook into the native Disband (MISSING), so the mod adds its own "Settle" button beside `disband_unit_button` [USED by unit_upgrade.nut]; `Unit.kill()`; militia = an appended merc entry `MercenaryPool.addUnit` [UNTESTED] | 3 |
| 31 | Frontier colonists | works | population moved between provinces; `Settlement.setReligion` [USED by revival.nut]; a new `schools.colonise()`; unrest from EDB lines; uprisings through `Settlement.scriptRebel` [UNTESTED] | 4 |

---

## 2. The set as one loop (what the player sees)

Every province carries one number, its **damage** (0-100), shown as one of four steps: **Sound, Scarred, Ravaged, Ruined**.

1. Battles, sieges, enemy armies near the town, sacks and captures raise it. Quiet years lower it.
2. Damage cuts growth, burns fields and costs order. The burnt fields show as scorched tiles on the campaign map.
3. Ravaged land loses people every turn (34). They walk to the nearest safe province, which grows and is restless for two turns.
4. When the undead, the beastmen or the Hell Host take a town, it is **razed** (16).
   - Its buildings burn and its people flee.
   - It shows as "Ruins of X" with a ruined model.
   - Whoever takes it back must pay gold to resettle it.
   - The first school established in a resettled ruin gets a founding charter there.
5. The Commonwealth has three ways to heal its border:
   - **gold** (48): fund the rebuilding or rush it
   - **veterans** (35): disband a veteran regiment in a border province. This gives people, order, a local militia and faster healing.
   - **colonists** (31): a steady flow from the school heartlands. It turns an unschooled border province toward the colonists' school, and the natives grow angrier.
6. A fifth mode on the Map panel, **Scars**, shows all of it. A card next to the player's settlement scroll explains it for one province.

Time scale: 1 turn = 1 year (timescale 1.00). Dates use the mod's "PDI" years (start 2137).

---

## 3. Engine facts this design rests on

### 3.1 Verified levers

| Need | API | Status |
|---|---|---|
| Read and write population | `Settlement.population` (r/w: "Writing clamps to the level minimum"), `populationMin` (r) | [USED] evil_hosts.nut halves it |
| Population floor | `descr_settlement_mechanics.xml`: every level has `min="500"`, castles included | data |
| Delete buildings | `Settlement.buildingCount`, `building(i)`, `Building.chainName`, `Building.type`, `Settlement.destroyBuilding(chainName, refundMoney)`; tests `buildings.isCore / isPort / isNoDestroy / isFarm / isHinterland(BuildingType)` | [UNTESTED] (P7) |
| Give a building | `Settlement.createBuilding(levelName)` ("Refused when the settlement already has one of that chain"); guard `Settlement.canConstruct(buildingType, level)`; `buildings.byName(name)`; `Settlement.buildingOfChain(chainName)` | [UNTESTED] |
| Building damage | `Building.health` 0-100 r/w ("keeps the defences' battle-damage table in step") | [UNTESTED] (P10, optional) |
| Recruit pools | `Settlement.recruitPoolCount` (writable to 0 only: "empties the pools the way a capture does"), `recruitPoolFrozen` (r/w) | [UNTESTED] (P8); `recruitPool(j)` [USED] recruit_filter.nut |
| Unrest counter | `Settlement.turmoil` (r/w: "the add_settlement_turmoil counter"), which feeds `SOF_TURMOIL` (pip_max 16, castle x0.5 in descr_settlement_mechanics) | [UNTESTED] (P2) |
| Order and growth readouts | `Settlement.publicOrderLastTurn` (r/w snapshot), `Settlement.stats()` (`populationGrowth`, `publicOrder`, `netIncome`, ...) | [API] |
| Revolt | `Settlement.scriptRebel` ("Non-zero schedules a scripted rebellion") | [UNTESTED] (P9); only read by dev/revive_probe_hooks.nut |
| Burnt fields | `Region.devastatedTileCount` (r/w: "growing scorches fertile tiles in map order... Capped at the region's fertile tile count"), `Region.fertileTileCount` | [UNTESTED] (P3). `SIF_DEVASTATION` pip 1.5 is in descr_settlement_mechanics. descr_campaign_db has `army_devastation_modifier 0.0`, so the engine itself never devastates in SS6.3 |
| Per-province flags | `Region.setHiddenResource(name, enable)` ("Not saved - rebuilt from descr_regions"), `hasHiddenResource(name)` | [USED] schools.nut |
| EDB effects gated per province | capability lines `... requires hidden_resource X` | [USED] (the school law/happiness lines in core_building). Negative values parse: `castle_gallows` has `happiness_bonus bonus -1` |
| Land frontiers | `Region.neighbourCount`, `Region.neighbour(i).region / .regionId` | [USED] school_boons.nut |
| Armies near a town | `Region.armyCount`, `Region.army(i)`, `Region.hostileArmiesStrength(factionId)`, `Army.isEnemyToFaction(f)`, `Army.tileX/tileY`, `Army.faction` | [API] |
| Sieges, plague | `Settlement.siegeCount`, `Settlement.plagued` | [API] |
| Battles | `::battle.recent()` (`strategyX/Y`, `sideCount`), `::battle.sideStrength(i)` (`deployed`, `remaining`) through `util.onBattleEnd` | [USED] battlefield_dead.nut |
| Tile to province | `::game.tileRegionId(x, y)` | [API] |
| Religion | `Settlement.religion(id)`, `Settlement.setReligion(id, value)` (rescales the rest), `::game.religionId(name)` | [USED] revival.nut purgeFaith |
| Mercenary pools | `Region.mercenaryPool`; `MercenaryPool.addUnit(unitTypeIndex, experience, cost, replenishMin, replenishMax, maxUnits, startPool, startYear, endYear, crusading)`, `unit(i)`, `unitCount`; `MercenaryPoolUnit.available / maxUnits / replenishMin / replenishMax / cost / entryIndex / unitType`, `setReligion(id, required)` | entry edits [USED] merc_pools.nut, school_pools.nut; `addUnit` [UNTESTED] (P12) |
| Units | `Unit.kill()`, `experience`, `soldiers`, `type`, `name`, `general`, `isGeneralUnit`, `isMercenary`, `army`; `Army.regionId`, `Army.inSettlement()`; `::units.get(name)`, `::units.indexOf(name)`, `UnitType.index / name / displayName / recruitCost` | retype [USED] unit_upgrade.nut; `kill` on the campaign map [UNTESTED] (P13) |
| Free unit in a town | `Settlement.createGarrisonArmy()`, `Army.createUnit(typeName, exp, armour, weapon, soldiers)` | [USED] start_garrisons.nut |
| Strategy model swap | `::game.models.add(path, modelId, isSettlement)`, `setOnTile(x, y, modelId, secondModelId)`, `clearOnTile(x, y)`, `addLayerOnTile(x, y, modelId)` (all "not saved: re-apply after loading") | [UNTESTED] (P6) |
| Names | `Settlement.displayName` (r/w) | [USED] city_names.nut |
| Stop AI building | `Settlement.aiProductionController` gives a `RegionProductionAi`; its `mayBuild` is r/w | [UNTESTED] (P8) |
| Construction queue | `Settlement.constructionQueueCount`, `removeQueuedConstruction(index)` | [API] |
| Diplomacy test | `Campaign.checkStance(::Enum.DiplomaticRelation.war, a, b)` | [USED] evil_marches.nut |
| Letters | `require("ss63.letters").send(key, picture, title, body, opts)`, which wraps `Campaign.raiseEvent` | [USED] |
| UI anchors | `ui.settlementScroll()?.settlement`, `ui.element("own_settlement_info_scroll")`, `ui.unitScroll()?.unit`, `ui.element("disband_unit_button")`, `UiElement.screenX / screenY / screenWidth / screenHeight`, `ui.hud.tooltip(text)`, `hud.screen()` | [USED] recruit_filter.nut, unit_upgrade.nut, school_choice.nut |
| Events | `OccupySettlement`, `SackSettlement`, `GiveSettlement`, `ExterminatePopulation`, `CityRebels`, `FactionTurnStart` (`.faction` [USED]), `PreFactionTurnStart`, `UnitTrained` (`.settlement`, `.unit` [USED]), `UnitDisbanded`, `PreBattlePanelOpen`, `setProductionControllers`, `campaignMapLoaded`, `unloadCampaign`, lifecycle `startSiege` / `endSiege` (args = the besieged place's coordinates) | names [API]; capture payload fields [GUESS] (P1) |

### 3.2 What does not exist, and the workaround

| Missing | Workaround in this design |
|---|---|
| Raze or remove a settlement. `Settlement.level` says "downwards is refused"; there is no destroy call; `Faction.foundSettlement(..., secondary=false)` "needs the slot free", which never happens | A **ruin state** on the existing settlement (section 5). An experimental level drop is described in 5.6 |
| Create a new main settlement | Not needed. Secondary settlements (`Faction.foundSettlement(x, y, name, level, castle, true)`) are an experimental colonist option (6.6) |
| Choose occupy, sack or exterminate for an AI | Raze on every horde capture, whatever the AI chose (evil_hosts.nut documents the same gap) |
| A hook inside the native Disband button | A separate "Settle" button next to it on the unit card (section 8) |
| Documented event payload fields | Every capture is also caught by an owner snapshot diff at the world tick. This is the letters_world.nut pattern ("no dependence on event payloads") |
| A per-province growth modifier | Script clamp: growth since the last tick is scaled down (4.7). An EDB negative `population_growth_bonus` is an option (P4) |
| Removing a mercenary entry | The entry this module appended is reused: its cap is raised, or it is switched off with `replenishMax = 0` like merc_pools.nut does. Entries are never removed |
| A way to read the engine's default conversion levels | Needed only for the experimental true raze (5.6) |

---

## 4. Shared infrastructure: the scar model

All five ideas sit on one module, so it is designed once.

### 4.1 Files

| File | Kind | Content |
|---|---|---|
| `script/ss63/scars.nut` | CORE (in `CORE_MODULES` after `"ss63.revival"`) | state, world tick, damage, refugees, ruins, grants, colonists, public API |
| `script/ss63/scars_data.nut` | data | every tuning number in this document, the keep-list of building chains, the founding charter table |
| `script/ss63/scars_ui.nut` | UI (in `UI_MODULES` after `"ss63.unit_upgrade"`) | province card, ruin card, Settle button and window, colonist buttons |
| `script/ss63/map_overlays.nut` | edit | `Scars` mode |
| `script/ss63/letters_data.nut` | edit | `SCARS` wording (convention: all letter wording lives there) |
| `_session_tools/gen_scar_capabilities.py` | generator | EDB hidden resources and core building lines (4.8) |
| `data/models_strat/ss63/ruins_city.cas`, `ruins_castle.cas` | asset | ruins model (5.2). Does not exist yet |
| `script/dev/scars_probe_hooks.nut` | dev, parked | probes and tests (sections 12 and 13) |

### 4.2 State (saved)

`util.saved("scars", ...)`, i.e. `::persistent.scars`, keyed by descr_regions province name like schools.nut.

```quirrel
{
  v = 1,
  prov = {                    // only provinces that have something to remember; pruned at damage 0 with nothing else
    "Lublin_Province": {
      dmg = 62,               // 0..100
      quiet = 3,              // ticks since the last damage source
      ruin = null,            // or { turn, by, year, reclaimed = -1, aiWait = 0 }       section 5
      found = null,           // null | "pending" | school id (charter given)           5.4
      fund = null,            // or { until }                                          section 9
      vets = [],              // [{ turn, unit, name, men }]                           section 8
      vetUntil = -1, vetHealUntil = -1, vetLast = -1,
      col = null,             // or { s, from, share, grief, mode, haltUntil }         section 6
      spike = null            // or { add, until }: refugee turmoil to take back       section 7
    }
  },
  snap = {},                  // province -> population after the last tick (growth clamp, refugee "before")
  owners = {},                // province -> owner name after the last tick or the last capture event
  battles = [],               // [{ x, y, dead }] since the last tick, from util.onBattleEnd
  hits = {},                  // province -> "sack" | "exterminate", from events since the last tick
  flows = [],                 // the last tick's refugee moves [{ from, to, n }] for the map and the card
  militia = [],               // [{ pool, idx, unit, prov }]: merc entries THIS module appended
  lastTick = -1, init = false // init false = the first tick only records a baseline
}
```

Quirrel rules that apply: `t.$rawdelete(k)` instead of `delete`; no field named `base`; `.indexof` on strings; `let` cannot be reassigned; a function must be declared above its first caller.

### 4.3 The world tick

The tick runs **once per campaign turn, at the start of the local player's turn**, the same way battlefield_dead.nut and letters_world.nut do. One pass covers every province of every faction, the AI's included. The guards are `U.mapUp()`, `f.id == ::game.localFactionId()` and `st.lastTick != turnNumber`.

```quirrel
::events.on("FactionTurnStart", function(e) {
    let f = e?.faction
    if (!U.mapUp() || f == null || f.id != ::game.localFactionId())
        return
    safe("tick", tick)
})

function tick() {
    let st = S()
    let turn = ::game.campaign().turnNumber
    if (st.lastTick == turn)
        return
    st.lastTick = turn
    let t0 = now()                   // ::clock() inside a try (see below), or -1
    let idx = regionIndex()          // name -> Region, built once per tick
    if (st.init) {
        clampGrowth(st, idx)         // 1. FIRST: compares with the previous tick's snapshot
        let src = collect(st, idx)   // 2. battles, sieges, armies near towns, captures, sacks, plague
        damage(st, idx, src)         // 3. damage per source; razes captures the events missed
        outflow(st, idx, src)        // 4. people leave hit and ravaged provinces -> refugees (section 7)
        heal(st, idx, src)           // 5. quiet provinces heal (4.6)
        ruinsTick(st, idx)           // 6. pin ruins, AI resettle countdown (section 5)
        coloniesTick(st, idx)        // 7. colonists (section 6)
    }
    effects(st, idx)                 // 8. hidden resources (only on change), burnt fields, turmoil
    snapshot(st, idx)                // 9. population and owner of every province
    st.init = true
    st.battles = []
    st.hits = {}
    if (t0 >= 0)
        say($"tick {turn}: {((now() - t0) * 1000).tointeger()} ms")
}
```

`now()` wraps `::clock()` in a try. That is the Squirrel system library, not an M2EX API: it is not in `api.d.nut`, and evil_marches.nut also only calls it inside a try. If it is missing, the tick logs counts of provinces and moves instead of milliseconds.

Outside the tick:

- **Capture events** raze at once (5.2).
- **`util.onBattleEnd`** queues `{x, y, dead}`.
- **UI actions** (resettle, fund, rush, grant, colonist mode) take effect at once. Whatever they add is also added to `snap`, so the growth clamp does not cut it.

Old saves: on any save the first tick only records the baseline (`init`). It razes nothing and moves nobody, the same way letters_world.nut starts.

### 4.4 Damage sources (per tick, per province)

| Source | How it is detected | Damage | People who leave |
|---|---|---|---|
| Battle in the province | `util.onBattleEnd`: `dead = sum(max(0, deployed - remaining))`, then `game.tileRegionId(b.strategyX, b.strategyY)` | `min(25, 2 + sqrt(dead) / 2)`: 100 dead give 7, 400 give 12, 2 500 give 25 | `min(10%, 1% + sqrt(dead) / 500)` |
| Siege | `Settlement.siegeCount > 0` | +4 | 2% |
| Enemy army within 8 tiles of the town | `Region.army(i)`, `Army.isEnemyToFaction(owner)`, Chebyshev distance from `tileX/tileY` | +2 | 1% |
| Horde army (`undead`, `forest`, `hell`) within 8 tiles | as above, `Army.faction.name` | +4 instead of +2 | 3% |
| Captured by a non-horde faction | owner differs from `owners[p]` | +10 | 3% |
| Sacked | `SackSettlement` event for this settlement [GUESS payload] | +30 | 8% |
| Exterminated | `ExterminatePopulation` event [GUESS payload] | +50 | 0 (they are dead) |
| Razed by a horde | section 5 | set to 100 | 70% of everyone above 500 |
| Plague | `Settlement.plagued` | +1 | 1% |

The 8-tile radius is there so the static ambush stacks of evil_marches.nut, which stand in the wilderness for the whole campaign, do not scar a province forever. They count only if they stand near the town.

### 4.5 Damage tiers and their effects

| Tier | Damage | Growth kept | Fields burnt (share of `fertileTileCount`) | Order: towns and castles (EDB, 4.8) | Order: villages (no core building) | People leaving per turn |
|---|---|---|---|---|---|---|
| Sound | 0-19 | 100% | 0 | none | none | 0 |
| Scarred | 20-49 | 2/3 | 25% | `ss63_scar1`: `happiness_bonus bonus -1` | none | 0 |
| Ravaged | 50-79 | 1/3 | 50% | `ss63_scar2`: `happiness_bonus bonus -2` | turmoil at least 1 | 2% |
| Ruined | 80-100 | 0 | 100% | `ss63_scar3`: `happiness_bonus bonus -3` | turmoil at least 2 | 4% |

A ruin (section 5) is always tier Ruined. It is pinned at 500 people and does not heal until it is resettled.

### 4.6 Recovery (per quiet tick, i.e. a tick with no source)

| Who | Damage per tick | How long |
|---|---|---|
| any province | -2 | always |
| held by an AI faction that is not a horde | -1 more | always (stands in for the AI never paying) |
| a general governs it (`Settlement.governor != null`) | -1 | while he governs |
| funded with gold (section 9) | -3 | 10 turns |
| veterans settled (section 8) | -2 | 10 turns |
| colonists arriving (section 6) | -1 | while they arrive |
| unresettled ruin | 0 | until resettled |

So a Ravaged province (60) with no help is Scarred after about 6 turns and Sound after about 20.

### 4.7 How each effect is applied

- **Growth.** A script clamp, written once per tick: `pop = snap + (pop - snap) * kept[tier]`, applied only when the province grew. It uses a verified write, works the same for villages and towns, and keeps "growth returns" exact.
  - The native growth figure on the settlement scroll does not show the cut, so the scars card states it.
  - Option: EDB `population_growth_bonus bonus -N requires hidden_resource ss63_scarK` would show in the native breakdown. Negative growth bonuses are unproven (P4), and villages would still need the clamp.
- **Burnt fields.** `reg.devastatedTileCount = round(reg.fertileTileCount * burnt[tier])`, re-stamped every tick in case the engine heals tiles (P3). It is visible on the map, and the engine books it as devastation expense.
- **Order.** EDB lines in all 10 core building levels (5 `core_building` levels, 5 `core_castle_building` levels), switched per province by hidden resources that the script sets.
  - Villages have no core building, so they get a turmoil floor instead (P2). This is [GUESS]: it is the vanilla rule that the palisade is what makes a town. Check it with `Settlement.buildingOfChain("core_building")` on a village (P5).
  - Hidden resources are not saved. They are re-applied in `U.onMapReady` and after every tick, but only where they change, like `schools.applyHidden`.
- **Short spikes** (refugees). `s.turmoil = s.turmoil + n`, with `{add, until}` remembered. After 2 turns the module takes back what it added, if the engine has not already decayed it (P2).

### 4.8 EDB generator and hidden resources

`_session_tools/gen_scar_capabilities.py [--apply]` follows the mod's generator conventions:

- It is a dry run by default.
- It backs up to `data/_backup_scars_<date>/export_descr_buildings.txt`.
- It is idempotent: its lines sit between `; ss63 scars` and `; ss63 scars end` comments. The EDB already has `;` comments inside blocks (line 708).

It does two things:

1. It adds 12 names to the `hidden_resources` header line, which takes it from 65 names to 77: `ss63_scar1 ss63_scar2 ss63_scar3 ss63_rebuild ss63_veterans ss63_grief1 ss63_grief2 ss63_founded_polonus ss63_founded_britonus ss63_founded_romanus ss63_founded_burgher ss63_founded_native`.
2. It appends these lines to each of the 10 core level capability blocks:

```
        ; ss63 scars (gen_scar_capabilities.py)
        happiness_bonus bonus -1 requires hidden_resource ss63_scar1
        happiness_bonus bonus -2 requires hidden_resource ss63_scar2
        happiness_bonus bonus -3 requires hidden_resource ss63_scar3
        happiness_bonus bonus -1 requires hidden_resource ss63_grief1
        happiness_bonus bonus -3 requires hidden_resource ss63_grief2
        law_bonus bonus 2 requires hidden_resource ss63_veterans
        construction_cost_bonus_stone bonus 25 requires hidden_resource ss63_rebuild
        construction_cost_bonus_wooden bonus 25 requires hidden_resource ss63_rebuild
        construction_time_bonus_defensive bonus 25 requires hidden_resource ss63_rebuild
        law_bonus bonus 1 requires factions { commonwealth, } and hidden_resource ss63_founded_polonus
        happiness_bonus bonus 1 requires factions { commonwealth, } and hidden_resource ss63_founded_polonus
        trade_base_income_bonus bonus 2 requires factions { commonwealth, } and hidden_resource ss63_founded_britonus
        population_growth_bonus bonus 2 requires factions { commonwealth, } and hidden_resource ss63_founded_romanus
        taxable_income_bonus 10 requires factions { commonwealth, } and hidden_resource ss63_founded_burgher
        law_bonus bonus 2 requires factions { commonwealth, } and hidden_resource ss63_founded_native
        ; ss63 scars end
```

Every keyword and its form is already used somewhere in SS6.3's EDB. `taxable_income_bonus` takes no `bonus` word, as at line 12432.

After `--apply`:

- Re-run `gen_renaissance_data.py` and `gen_recruit_filter.py --apply`. This is the ss63-log-cleanup rule after any EDB rewrite. The new lines are value capabilities, so the recruit-line indices should not move, but the renaissance log check confirms it.
- Do a clean launch and check for EDB parse errors.

Risk: M2EX was tested with 84 declared hidden resources for script set and has, but EDB gating past #64 has not been seen in game (P5). If it fails, the EDB lines are dropped and the design falls back to:

- order through turmoil floors in every settlement
- founding charters as one-off gifts only
- no veterans' law bonus beyond turmoil relief

### 4.9 Public API of `scars.nut`

```
damageOf(prov) -> 0..100          tierOf(prov) -> 0..3          ruinOf(prov) -> table|null
addDamage(prov, n, why)           raze(settlement, faction) -> bool
resettle(settlement, payer, free) -> null | reason
costs(settlement) -> { resettle, fund, rush }
fund(prov) -> null | reason       rush(prov) -> null | reason
isBorder(regionId, factionName) -> bool
settleCheck(unit) -> null | reason      grantLand(unit) -> null | reason
colonyOf(prov) -> table|null            setColonyMode(prov, "auto" | "halt" | "spur") -> null | reason
onEvilTaken(settlement, faction)  (from evil_hosts.nut)
onEstablished(prov, school)       (from schools.nut)
namePrefix(settlementName) -> "" | "Ruins of "   (from city_names.nut)
flowsLastTurn() -> [{ from, to, n }]      rev() -> integer, bumped on every change (UI polls it)
```

### 4.10 Changes to existing modules

| Module | Change | Why |
|---|---|---|
| `main.nut` | `"ss63.scars"` in `CORE_MODULES` after `"ss63.revival"`; `"ss63.scars_ui"` in `UI_MODULES` after `"ss63.unit_upgrade"` | loading |
| `evil_hosts.nut` | `onTaken` calls `require("ss63.scars").onEvilTaken(s, f)` when that module loads, else keeps its halving | one path for razing; the population halving is replaced by the raze |
| `schools.nut` | new `colonise(prov, school)` (6.2). Call `scars.onEstablished(p, e.s)` where `progress()` sets `done = true`, and for the instant native choice. `sweep()`: a region whose provinces all already have a done school is assigned the majority colony school for free, with no prompt | founding charter, colonies |
| `city_names.nut` | `let want = Sc.namePrefix(internal) + ...`; `bases` stays unprefixed | "Ruins of X" survives the name refresh; `realm_titles` reads `baseOf()` and stays clean |
| `map_overlays.nut` | 5th mode button `Scars` (slot 4), `scarsColourFn`, legend, title, flow lines | map |
| `revival.nut` | in `settle()`, after `s.changeOwner(f, false)` succeeds: `scars.resettle(s, f, true)` | a revived faction rebuilds its ruined capital |
| `letters_data.nut` | `SCARS` table of titles and bodies | wording convention |
| `unit_upgrade.nut` | none. The Settle button uses slot 2 to the right of Disband, and Up keeps slot 1 | no overlap |
| `merc_pools.nut`, `school_pools.nut` | none. Appended entries sit after their fixed entry indices, and those modules check unit names first | safe |
| `letters_world.nut` | none. D3 ("the Shadow took a city") stays. Scars letters go only to the player and only for player-relevant ruins | no double letters |

---

## 5. Idea 16: Ruins to reclaim

### 5.1 Player-facing design

- **Razing.** When `undead`, `forest` (beastmen) or `hell` takes a town from a faction that is not one of these three, the town is razed.
  - Every building burns except the walls (core chain), the port, the roads, wonders and `no_destroy` chains.
  - 70% of the people above 500 flee and become refugees (section 7). The rest die.
  - The town is renamed "Ruins of Lublin, Lesser Poland", its model becomes a ruin, and its damage is 100.
  - Hordes taking from hordes do not raze (decision D2). The towns the hordes hold at the start are their lairs, not ruins (D3). At turn 0 of the rehome campaign that was forest 160 and undead 101, plus the Hell Host's.
- **A ruin.**
  - It is pinned at 500 people and grows nothing.
  - Its pools are emptied and frozen, so it recruits nothing.
  - It does not heal.
  - Its walls stand.
  - Building there is allowed, and the card warns that nobody lives there to use it (D4).
- **Reclaiming.** Taking a ruin back gives the player a ruin. The ruin card next to the settlement scroll offers **Resettle** (table below). Resettling:
  - brings settlers
  - unfreezes the pools
  - restores the name and model
  - sets damage to 60 (Ravaged), from where it heals (section 9)
  - It is refused while the town is besieged.
- **Founding charter.** The first school established in a resettled ruin gets a permanent charter in that province plus a one-off gift (table below). This happens once per province, ever.
  - If the province already had its school when it fell, the charter is granted at resettlement.
  - Otherwise it waits for the school. The school comes from the region choice (schools.nut) or from colonists (section 6), which pairs ideas 16 and 31.
- **AI factions** (not the hordes) resettle their ruins by themselves after 5 turns. They pay the same price, and after 15 turns of waiting it is free. The hordes never resettle. The AI gets no charter, because schools are Commonwealth-only.
- **Letters**:
  - the razing of a Commonwealth town, or of a town next to Commonwealth land or within 15 tiles of it (the letters_world SIGHT)
  - your resettlement
  - your charter

| Level (city / castle) | Resettle price | Settlers |
|---|---|---|
| village / motte and bailey | 800 | 800 |
| town / wooden castle | 1 500 | 1 200 |
| large town / castle | 2 500 | 2 000 |
| city / fortress | 4 000 | 3 000 |
| large city / citadel | 6 000 | 4 500 |
| huge city | 8 000 | 6 000 |

| School | Charter (permanent, EDB, Commonwealth only) | One-off gift at founding |
|---|---|---|
| Polonus | law +1, happiness +1 | "Polish Swordsmen of Empire mounted" at experience 2 in the garrison |
| Britonus | `trade_base_income_bonus` +2 | `corn_exchange` (market level 1) if the town has no market |
| Romanus | `population_growth_bonus` +2 | `roads` (`hinterland_roads` level 1) if missing |
| Burgher | `taxable_income_bonus` 10 | `town_hall` (`city_hall` level 1) in a city, or "Halberdmen" at experience 2 in a castle |
| Native | law +2 | 50% more settlers ("the people come home") |

The level names come from the live EDB: `market` levels `corn_exchange market fairground ...`, `hinterland_roads` levels `roads paved_roads highways`, `city_hall` levels `town_hall council_chambers ...`. Each gift is guarded by `canConstruct` or `buildingOfChain`. The unit names are in unit_upgrade_data.nut.

### 5.2 How it is achieved

**Detection.**

1. **Instant.** `evil_hosts.nut` already handles `OccupySettlement` and `SackSettlement`. It finds the settlement as `p?.settlement ?? p?.region?.settlement` and the faction as `p?.faction ?? s?.owner ?? p?.character?.faction` [GUESS]. It now delegates to `scars.onEvilTaken(s, f)`. The old owner comes from `owners[prov]`, not from the payload.
2. **Safety net.** The tick's owner diff razes any horde capture the events missed. At worst that is one round late, which is still before the player moves.

**Raze.**

```quirrel
function raze(s, by) {
    let reg = ::stratMap.region(s.regionId)
    let p = P(reg.name)
    if (p.ruin != null)
        return false
    let before = max(s.population, S().snap?[reg.name] ?? 0)
    for (local i = s.constructionQueueCount - 1; i >= 0; --i)
        s.removeQueuedConstruction(i)
    for (local i = s.buildingCount - 1; i >= 0; --i) {      // backwards: the list may compact
        let b = s.building(i)
        let t = b?.type
        if (t == null || (b.chainName in D.KEEP_CHAINS) || ::buildings.isCore(t) || ::buildings.isPort(t)
                || ::buildings.isNoDestroy(t))
            continue
        s.destroyBuilding(b.chainName, false)
    }
    s.population = s.populationMin              // 500 for every level in SS6.3
    s.recruitPoolCount = 0                      // "empties the pools the way a capture does"
    s.recruitPoolFrozen = true
    p.ruin = { turn = turnNow(), by = by.name, year = (::game.campaign().year ?? 0).tointeger(), reclaimed = -1, aiWait = 0 }
    p.dmg = 100
    flee(reg, ((before - s.populationMin) * D.RAZE_FLEE).tointeger())   // section 7
    look(s, true)                               // model + name
    S().owners[reg.name] <- by.name
    return true
}
```

`D.KEEP_CHAINS` = `hinterland_roads`, `hinterland_castle_roads`, `port`, `castle_port`, `wonders1` .. `wonders8`. Farms, mines, temples and guild buildings burn.

**Keeping a ruin a ruin** (every tick, idempotent, because persistence is unknown for these flags, P8):

- `s.population = s.populationMin` when it is above that.
- `s.recruitPoolFrozen = true`.
- For an AI owner: `let ai = s.aiProductionController` and, if it is not null, `ai.mayBuild = false`. Quirrel has no null-safe assignment. This is also re-applied in `setProductionControllers` for that faction, because `RegionProductionAi.setBuildBias`'s doc names that hook as the place for production edits.

**Look.**

- **Name.** city_names.nut builds "{prefix}{city}, {region}" with `prefix = scars.namePrefix(s.name)`. scars calls `require("ss63.city_names").refresh()` after a raze or a resettle.
- **Model.** Once per process: `::game.models.add("data/models_strat/ss63/ruins_city.cas", 6301, true)` and `... ruins_castle.cas, 6302, true`. Per ruin: `::game.models.setOnTile(s.tileX, s.tileY, id, id)`. Overrides are not saved, so `U.onMapOpen("scars", ...)` re-stamps every ruin; campaignMapLoaded fires after every battle too. `clearOnTile` runs on resettle.
- **Asset.** SS6.3 has no ruins strategy model (searched `data/models_strat`). Two candidates:
  1. The vanilla `data/models_strat/residences/faction_variants/poland/*.cas` reference `zcamp_gondor_ruins.tga` and `dwarf_ruins` textures. Copy one into the mod and look at it in game (P6).
  2. Otherwise, copy a town `.cas` and point it at a charred texture.
- **Without the asset**, a ruin still reads through its name, the scorched fields (100%) and the Scars map.
- **Optional walls.** `core.health = 30` gives damaged walls that carry into siege battles, per the `Building.health` doc [UNTESTED] (P10).

**Resettle.**

```quirrel
function resettle(s, payer, free = false) {
    let reg = ::stratMap.region(s.regionId)
    let p = P(reg.name)
    if (p.ruin == null)
        return "not a ruin"
    if ((s.siegeCount ?? 0) > 0)
        return "the town is under siege"
    let lvl = s.level ?? 0
    let cost = free ? 0 : D.RESETTLE_COST[lvl]
    if (payer.money < cost)
        return $"not enough gold ({cost} needed)"
    payer.money = payer.money - cost
    let add = D.RESETTLE_POP[lvl] - s.population
    if (add > 0) {
        s.population = s.population + add
        bumpSnap(reg.name, add)
    }
    s.recruitPoolFrozen = false
    p.ruin = null
    p.dmg = D.RESETTLE_DMG                         // 60: Ravaged, heals from here
    if (p.found == null)
        p.found = "pending"
    look(s, false)
    let school = require("ss63.schools").schoolOf(reg.name)
    if (school != null)
        onEstablished(reg.name, school)            // it was schooled before it fell
    return null
}
```

**Founding charter.**

```quirrel
function onEstablished(prov, school) {
    let p = S().prov?[prov]
    if (p?.found != "pending")
        return
    p.found = school
    gift(prov, school)                     // createBuilding / createGarrisonArmy + createUnit / population
    applyHidden()                          // ss63_founded_<school>, permanently while the Commonwealth holds it
    letter($"scars:charter:{prov}", ...)
}
```

**AI resettle.** In `ruinsTick`, for an owner that is neither a horde nor the player, `aiWait++`. At 5 the AI pays if `money >= cost`; at 15 it is free.

**Revival.** `revival.settle()` calls `scars.resettle(s, f, true)` after its `changeOwner` succeeds.

### 5.3 Custom UI

The ruin card replaces the province card (section 10) when the open own settlement is a ruin:

```
+-[ Ruins of Lublin ]----------------------------------+
| Razed by the Undead in 2214 PDI. Retaken 2229.       |
| 500 souls in the rubble: no growth, no recruits.     |
| Fields: all burnt.  Walls: standing.                 |
|                                                      |
| Resettle: 4 000 gold          Treasury: 12 340       |
|   -> 3 000 settlers, damage 60 (Ravaged, heals)      |
| Founding charter for the first school here:          |
|   Polonus (pending in this region): +1 law,          |
|   +1 happiness, a noble banner for the garrison      |
|                                                      |
| [ Resettle - 4 000 ]                                 |
| Buildings can be raised, but nobody uses them yet.   |
+------------------------------------------------------+
```

- The button is disabled with a reason ("under siege", "not enough gold").
- A click calls `scars.resettle(s, ::game.localFaction())`, shows the result line, and bumps `rev`.

### 5.4 Limits, unknowns, risks

- **The settlement keeps its level and walls (MISSING raze).** A razed huge city is a huge city with 500 people, a ruined model and no buildings. 5.6 describes the experimental level drop.
- **Horde AIs lose their recruitment buildings in every town they raze.** They keep recruiting in their start lairs and through the scripted waves. That is a real balance shift, to watch in the soak test (T10). Knobs in scars_data:
  - `RAZE_CHANCE` (100)
  - `RAZE_MAX_LEVEL` (5)
  - `KEEP_FOR_RAZER`: chains the razer keeps, e.g. its barracks
- **Payload fields [GUESS] (P1).** If they are wrong, only the instant path is lost and the tick diff still razes.
- **What `destroyBuilding` does to guilds, temples and wonders (P7).** The keep-list covers wonders. A refused chain is logged and left.
- **Persistence of `recruitPoolFrozen` and `mayBuild` (P8).** Both are re-applied every tick.
- **The model override needs an asset and a working `setOnTile` (P6).** Without them the look is name plus fields.
- **The `ss63_founded_*` charter needs EDB gating past hidden resource #64 (P5).** The gift does not.

### 5.5 Interplay

- **revival.nut "slaughtered".** A home realm held entirely by hordes is then a realm of ruins. That fits the lore and changes nothing in its code.
- **battlefield_dead.nut.** Unchanged.
- **Backlog ideas 95 (haunted ground) and 20 (corruption).** They can key off `ruinOf(prov)`.

### 5.6 Experimental: a true raze that drops the level

`::game.setCityConversionLevel(cityLevel, castleLevel)` and `setCastleConversionLevel(castleLevel, cityLevel)` set where a conversion lands. Writing `Settlement.isCastle` "runs the real city/castle conversion". In principle, converting a city to a castle at level 0 and back to a city at level 0 leaves a **village**.

Not recommended without a spike (P11):

- the conversion re-maps and drops buildings
- it runs twice in one turn
- the engine's default conversion tables cannot be read back to restore them (there are setters only, and they are "Not saved")

---

### 5.7 Dark lairs in the ruins (BUILT 2026-11-19, tested)

User request: the evil factions could no longer recruit in anything they razed, so a ruin in their hands now carries
their own building, which is a curse to anyone else who holds it.

- **One EDB chain, `dark_lair`, three levels:** `beast_lair` (forest), `ossuary` (undead), `hell_portal` (hell).
  Written by `_session_tools/gen_dark_lairs.py` (EDB block at the end of the file, text in export_buildings.txt,
  tinted card images for all 5 cultures; backup `data/_backup_dark_lairs_2026-11-19/`). Nobody can build it (guard
  `event_counter ss63_lair_never 1`). `city castle` on a level line is a parse error; no settlement type = both.
- **Recruits:** base units at once (skeleton spearmen/archers, ungors/centigors, marauders/marauder horsemen), the rest
  behind the faction's own ESC_* escalation counters (ESC_ANGMAR, ESC_MORDOR, ESC_LEVIES). Plus free upkeep 2.
- **Planted** by `script/ss63/lairs.nut` with `createBuilding` when an evil faction razes a town (scars.raze), takes a
  ruin (scars.onEvilTaken), or holds one at a tick (it swaps to its own kind). Unfreeze first, then write
  `building.level` to seed the pools (a frozen settlement takes none). Evil-held ruins are never frozen.
- **Held by the player:** unrest floor 4 in the town, 1 in our neighbouring provinces, Resettle refused, and every 3
  turns the lair's faction (if alive) raises a 4-6 unit band next to it that hunts the nearest city (evil_marches
  hunters; hell now hunts too). Letters when it is found, when a band rises and when it is gone. Tear it down from
  the building's info scroll (demolish).
- **AI holders** tear it down at the first tick; resettling by an AI or a revived faction clears it too. Rebels leave it.
- **Test:** Kalmar razed by the undead seeded 2 of each base unit at once; after one end turn the undead had recruited
  2 skeleton units there. Under the player: unrest 4, "tear down the Ossuary first", a 6-unit rising on turn 3 of
  holding, torn down -> resettled for 1,500. An AI holder (Tanarukk, Visby) tore it down at once.

## 6. Idea 31: Frontier colonists

### 6.1 Player-facing design

- **Who gets colonists.** A Commonwealth province that:
  - borders land not held by the Commonwealth
  - has no school (none chosen, none pending)
  - is not a ruin
  - is at most Scarred
  - is not in a region assigned to the native school, which keeps the "Keep it native" choice
- **The flow.** Settlers come by themselves, steadily. That is the default; decision D5 is an alternative.
  - The source is the nearest Commonwealth province, at most 4 land frontiers away, whose school is established (not native) and which has at least 3 000 people. The colonists are of that province's school.
  - Each turn about 1% of the source's people move (50-300). The frontier grows and its Polish faith rises.
  - The frontier's **settler share** climbs. At 60% the province is established in the colonists' school at once, without waiting for the whole realm region.
  - The school is then permanent, as all schools are. A later region choice leaves this province alone.
- **The natives grow angrier.**
  - Each wave adds grievance. It adds more where a native people lives (a `lore_*` tag) or where the majority faith is not Polish.
  - Grievance 30 costs -5% order and 60 costs -15%.
  - At 90, with public order under 60%, there is a 15% chance per turn of an **uprising**: the town revolts.
- **The player's levers**, on the province card:
  - **Auto** (the default)
  - **Halt**: no flow, and grievance cools by 3 a turn
  - **Spur**: double flow and double grievance, for 200 gold a turn
- **Synergies.**
  - Settled veterans count as colonists of their school: +15 share (section 8).
  - Colonists heal damage by 1 a turn (section 9).
  - A resettled ruin that becomes a colony gives its charter to that school (section 5).
- **Letters**:
  - "{City} speaks {school}" when a colony is established
  - "The natives of {region} rise" for an uprising

### 6.2 How it is achieved

- **State.** `prov[p].col = { s, from, share, grief, mode = "auto", haltUntil = -1 }`.
- **Eligibility.**
  - `isBorder(regionId, "commonwealth")`: the province is held by the Commonwealth and some `Region.neighbour(i).region` that is not sea is held by someone else.
  - `schools.schoolOf(p) == null && schools.pendingOf(p) == null`.
  - The region is not assigned "native": `schools.regionSchool(schools.regionIdOf(p)) != "native"`.
- **Source.** A breadth-first search over `Region.neighbour` through Commonwealth provinces only, at most 4 steps. It takes the most populous province with `schoolOf(x)` not null and not native, and `pop >= 3000`.

```quirrel
function colonyStep(st, idx, name, p) {
    let dst = idx[name].settlement
    let src = idx[p.col.from].settlement
    local n = max(50, min(300, (src.population * 0.01).tointeger())) * (p.col.mode == "spur" ? 2 : 1)
    n = min(n, src.population - max(3000, src.populationMin))
    if (n <= 0)
        return
    src.population = src.population - n
    dst.population = dst.population + n
    bumpSnap(p.col.from, -n)
    bumpSnap(name, n)
    let frac = n.tofloat() / max(1, dst.population)
    p.col.share = min(100.0, p.col.share + 100.0 * frac * D.DRIFT_K)                  // DRIFT_K 0.6
    let pid = ::game.religionId("polish")
    dst.setReligion(pid, min(1.0, (dst.religion(pid) ?? 0.0) + frac * D.REL_K))       // REL_K 0.5
    let native = nativePeople(idx[name]) || majority(dst) != pid
    p.col.grief += (D.GRIEF_BASE + D.GRIEF_K * frac) * (native ? 1.5 : 1.0)          // 2 + 50 x share moved
    if (p.col.share >= D.COLONY_AT) {
        let why = require("ss63.schools").colonise(name, p.col.s)
        if (why != null)
            p.col.share = D.COLONY_AT - 1                    // promised to another school: the card says so
    }
}
```

`nativePeople(reg)` is `hasHiddenResource` of `lore_dunedain`, `lore_elven`, `lore_dwarven` or `lore_northmen`, the same tags schools.nut uses.

**The new `schools.colonise`** respects the permanent-school rule:

```quirrel
// schools.nut
function colonise(prov, school) {
    let st = P()
    let e = st.prov?[prov]
    if (e != null) {
        if (e.s != school)
            return $"promised to {e.s}"
        if (!e.done)
            e.done = true                   // same school pending: colonists finish it
    }
    else
        st.prov[prov] <- { s = school, done = true }
    say($"{prov} established as {school} by colonists")
    applyHidden()
    notifyChanged()                         // school_pools, school_boons re-run
    try { require("ss63.scars").onEstablished(prov, school) } catch (_e) {}
    return null
}
```

**Grievance.**

- It decays by 3 a tick when there is no flow.
- Hidden resource `ss63_grief1` at 30 or more, `ss63_grief2` at 60 or more. Villages get turmoil 1 instead.
- An uprising at 90 or more needs public order below 60. `stats().publicOrder` and `publicOrderLastTurn` are both logged to learn their units (P2). Then 15% per tick:
  - `s.scriptRebel = 1` [UNTESTED] (P9)
  - a letter
  - `col.mode = "halt"`, `haltUntil = turn + 10`, `grief = 50`

**Region choice.** `schools.sweep()` gets one extra rule: a fully held region whose provinces all have a done school is assigned the majority colony school for free, with no prompt. Without it, a region colonised province by province would ask the player to choose a school that no longer applies anywhere.

### 6.3 Custom UI

This is a section of the province card (section 10):

```
| Frontier   Polonus settlers 35%   (from Lublin, 210 a turn)
|            native anger [####......] 41  (Eneidain live here)
|            [Auto] [Halt] [Spur +200/turn]
|            at 60% Ziemia chelmska becomes Polonus
```

- When the province is promised to another school, the last line reads "promised to Romanus: settlers add people, not a school".
- The Scars map draws colony provinces in stripes of the school colour (`SCHOOL_FILL` in map_overlays.nut) and the damage colour.

### 6.4 Limits, unknowns, risks

- **What `scriptRebel` actually does (P9).**
  - The engine revolt may give the town to the rebels, or to the region's creator faction. The memory "Region creator rule" says a revolting settlement defects to its creator if that faction is alive.
  - If that is too harsh, a native rebel stack can be spawned instead. It is raised by a living faction and then `army.faction = slave`, the evil_marches technique. Never call `spawnArmy` for slave: that crashes.
- **Drain on the heartland.** The source never goes below 3 000 or its level floor. With many frontiers on one source the flow is shared out, `n / activeCount`.
- **`setReligion` rescales the other faiths.** That is fine, and it is how revival.nut uses it.
- **Unit of `stats().publicOrder` (percent or pips) is not documented.** It is logged before the threshold is fixed.

### 6.5 Interplay

- **schools.nut.** It gains `colonise`, the region-choice skip, and the `onEstablished` call.
- **school_boons.nut.** It is unchanged. Colonised provinces count as established, and the cluster boon still needs the region to be assigned.
- **The school prompt** ("established over N turns") counts all provinces. That is cosmetic: an already colonised province is simply not touched.

### 6.6 Experimental: colony villages

M2EX can found **secondary settlements**:

- `Faction.foundSettlement(x, y, name, level, castle, secondary=true)` ("a secondary may belong to a different faction from the region without changing who owns it")
- `Region.settlementCount` and `Region.settlementAt(i)`
- the economy scale in `::stratMap.secondarySettlements.*`, which is "NOT SAVED - re-apply from a load handler"

A colony could appear as a real village, "Nowa Wola", near the border.

This is not part of the plan. Nothing in SS6.3 has used secondaries, and several modules assume one settlement per region: `Campaign.settlement(i)` loops in start_garrisons, evil_marches and letters_world would start to see them. It would be a separate spike.

---

## 7. Idea 34: Refugees

### 7.1 Player-facing design

- **Who leaves.** A province that was hit this turn loses part of its people (the "People who leave" column in 4.4). So does a Ravaged or Ruined province, every turn (4.5). The town never drops below 500.
- **Razing.** The biggest wave: 70% of the town flees.
- **Where they go.** Survivors (75%) walk to safe land frontiers. A province is safe when it:
  - is not held by a horde
  - is at most Scarred
  - is not besieged
  - has no enemy army near the town
  - is not at war with the province they flee
  - Provinces of the same owner count double. If no frontier is safe, they try one province further. If that fails too, they are lost.
- **What it does to the receivers.** They grow at once. If the newcomers are at least 3% of the town, unrest goes up by 1 for 2 turns; at 8% or more, by 2.
- **AI provinces too.** Wars between AI factions push refugees into the player's border towns.
- **The player sees it**:
  - a line on the province card ("+1 240 from Sandomierz, restless 2 turns")
  - thin lines on the Scars map for last turn's moves of 500 people or more
  - at most one letter per turn, only for the player's own provinces, as source or receiver

### 7.2 How it is achieved

```quirrel
function flee(reg, n) {
    if (n <= 0)
        return
    let alive = (n * D.SURVIVE).tointeger()             // 0.75
    let targets = safeTargets(reg)                      // [{ reg, w }], ring 1, then ring 2
    local total = 0.0
    foreach (t in targets)
        total += t.w
    if (total <= 0.0)
        return                                          // nowhere safe: they are lost
    foreach (t in targets) {
        let k = (alive * t.w / total).tointeger()
        if (k <= 0)
            continue
        let s = t.reg.settlement
        s.population = s.population + k
        bumpSnap(t.reg.name, k)
        spike(t.reg.name, s, k)                          // +1 or +2 turmoil for SPIKE_TURNS = 2
        S().flows.append({ from = reg.name, to = t.reg.name, n = k })
    }
}
```

- **Weights.** `w = settlement.population`, because towns attract people, times 2 for the same owner.
- **Neighbours.** The neighbour graph is static. It is cached once per campaign from `Region.neighbour(i).regionId` (the school_boons.nut `buildGraph` pattern).
- **Outflow from the source.** `s.population = max(s.populationMin, s.population - out)`, then `bumpSnap`.
- **Spike take-back.** `prov[p].spike = { add, until }`. When `until` passes, `s.turmoil = max(0, s.turmoil - add)` takes back only what was added. If P2 shows that the engine decays turmoil by itself, the take-back is skipped.
- **Order inside the tick.** All outflows are computed first, then distributed. Receivers must be safe, so a province never sends and receives in the same tick.

### 7.3 Custom UI

- A card line.
- Scars map flow lines: `[VECTOR_LINE, x1, y1, x2, y2]` in percent of the map, from settlement tiles (`fx = x / tilesW`, `fy = (tilesH - 1 - y) / tilesH`, as map_overlays.nut flips y). VECTOR_LINE is standard daRg but only `VECTOR_RECTANGLE` has been used in REX (P14). The fallback is a short chain of 2x2 rectangles.
- Letter `scars:refugees` with `cooldown = 1`, so at most one a turn.

### 7.4 Limits, unknowns, risks

- **What `turmoil` means and whether it decays (P2).** If one point is weak, the spike numbers are scaled. If it does not decay, the take-back handles it.
- **Balance.** Big waves (a razed city of 20 000 sends about 10 000 survivors) can push a neighbour past its upgrade threshold. That is intended. The cap is `MAX_ARRIVAL = 25%` of the receiver per tick, and the rest is lost.
- **AI unrest.** Large arrivals in a poorly kept AI town can tip it into riot. That is texture, not a bug, but the soak test watches it.
- **Cost.** About 600 provinces, with neighbour lists cached. Target under 30 ms per tick (P15).

---

## 8. Idea 35: Veteran land grants

### 8.1 Player-facing design

- **The button.** On the unit card (`unit_info_scroll`) of a Commonwealth unit, a **Settle** button stands beside Disband. It is enabled when all of these hold:
  - the unit has experience 3 or more ("veterans") and at least 20 men
  - it is not a general's bodyguard, and not hired mercenaries (D8)
  - its army stands in a Commonwealth **border** province (the same test as 6.2)
  - no battle is pending (the bodyguards.nut guard)
  - the province had no grant in the last 3 turns
- **When it is disabled**, its tooltip says why ("needs 3 chevrons", "not a border province").
- **Settling** disbands the regiment for good and gives the province:
  - **people:** 2 per man, i.e. the veterans and their families, so 118 men give +236
  - **order:** +10% for 15 turns (`ss63_veterans`, law +2). Villages lose 2 points of turmoil instead
  - **a militia pool:** the first unit of the regiment's upgrade family, hireable as mercenaries in that province by the Commonwealth only, 1 ready now, up to 3 with more grants, about one every 10 turns, at experience 1, for half its recruit cost (D7). Husaria veterans give Mounted Pospolite ("Polish Swordsmen of Empire mounted"); halberdmen give Polish Halberdmen.
  - **rebuilding:** -20 damage now and -2 a turn for 10 turns (section 9)
  - **colonists:** +15 settler share toward the regiment's school, if the province has no school (section 6)
- **Record.** The regiment's name (`Unit.name`, the legion name unit_names.nut gives) is kept in the province's record and shown on the card: "the Halberdmen of Weteranów settled here in 2214".
- **AI.** The AI does not use it. Backlog idea 69 (demobilisation) could reuse `grantLand` later.

### 8.2 How it is achieved

```quirrel
function settleCheck(u) {
    if (u == null || !u.valid || u.army?.faction?.name != FACTION)
        return "not ours"
    if (u.isGeneralUnit || u.general != null)
        return "a general's bodyguard"
    if (u.isMercenary && !D.VET_MERCS)
        return "mercenaries take gold, not land"
    if ((u.experience ?? 0) < D.VET_XP)
        return $"needs {D.VET_XP} chevrons"
    if ((u.soldiers ?? 0) < D.VET_MIN_MEN)
        return "too few men left"
    if (battlePending(u.army))
        return "a battle is pending"
    let reg = ::stratMap.region(u.army.regionId)
    if (reg == null || !isBorder(reg.id, FACTION))
        return "not a border province"
    if (turnNow() - (S().prov?[reg.name]?.vetLast ?? -99) < D.VET_COOLDOWN)
        return "land was granted here lately"
    return null
}

function grantLand(u) {
    let why = settleCheck(u)
    if (why != null)
        return why
    let reg = ::stratMap.region(u.army.regionId)
    let s = reg.settlement
    let typeName = u.type.name          // read everything BEFORE kill: the reference dies with the unit
    let men = u.soldiers
    let xp = u.experience
    let uname = u.name
    if (!u.kill())
        return "the engine refused"
    let add = men * D.VET_POP_PER_MAN
    s.population = s.population + add
    bumpSnap(reg.name, add)
    let p = P(reg.name)
    p.dmg = max(0, p.dmg - D.VET_HEAL_NOW)
    p.vetUntil = turnNow() + D.VET_ORDER_TURNS
    p.vetHealUntil = turnNow() + D.VET_HEAL_TURNS
    p.vetLast = turnNow()
    p.vets.append({ turn = turnNow(), unit = typeName, name = uname, men })
    addMilitia(reg, typeName, xp)
    let school = schoolOfUnit(typeName)    // recruit_groups.nut units -> "polonus" | "romanus" | "burgher" | "british"
    if (school != null)
        colonistShare(reg.name, school, D.VET_DRIFT)
    applyHidden()
    return null
}
```

- **The battle guard** copies bodyguards.nut: a `PreBattlePanelOpen` flag cleared on `PostBattle`, `PreBattleWithdrawal` and `FactionTurnStart`, plus `::battle.current() != null`, plus `army.inBattle`, `battleOutcome` and `battleFinished`. Removing a unit while a battle is set up crashed the game once (`unit.cpp(1194)`).
- **School of a unit.** The first school group in `recruit_groups.nut` `units[typeName]`, with `british` mapped to `britonus`.
- **Militia unit.** The root of the unit's chain in `unit_upgrade_data.nut` `next`, inverted into a `prev` map with depth at most 6. If that root is gated by escalation counters (`unit_upgrade_data.gate`, checked with `Campaign.getEventCounter`, the logic of `unit_upgrade.unlocked`, re-implemented because unit_upgrade.nut is a UI module), the veteran's own type is used.

```quirrel
function addMilitia(reg, typeName, xp) {
    let pool = reg.mercenaryPool
    let ut = ::units.get(militiaOf(typeName))
    if (pool == null || ut == null)
        return
    foreach (m in S().militia) {                 // reuse OUR entry; never touch the file's entries
        if (m.pool == pool.name && m.unit == ut.name) {
            let e = pool.unit(m.idx)
            if (e?.unitType?.name == ut.name) {
                e.maxUnits = min(D.MILITIA_MAX, e.maxUnits + 1)
                e.available = e.available + 1.0
                return
            }
        }
    }
    let e = pool.addUnit(ut.index, min(2, xp / 3), (ut.recruitCost * D.MILITIA_PRICE).tointeger(),
        0.08, 0.12, 1, 1.0, 0, 0, 0)
    if (e == null)
        return
    e.setReligion(::game.religionId("polish"), true)      // the hiring faction's religion: Commonwealth only
    S().militia.append({ pool = pool.name, idx = e.entryIndex, unit = ut.name, prov = reg.name })
}
```

- **Mercenary pools.** They live in the save, which was verified 2026-11-11 for file-defined pools. Whether appended entries are saved too is P12. If they are not, `U.onMapReady` re-adds every recorded entry whose `pool.unit(idx)` no longer names the unit.
- **The `UnitDisbanded` event.** It exists, but its payload is [GUESS] and the unit is gone by then. A native Disband therefore gives nothing. An option is a small population bonus when the payload names a settlement, after P1.

### 8.3 Custom UI

The Settle button follows the unit_upgrade.nut pattern:

- `ui.unitScroll()?.unit`
- the rect from `ui.element("disband_unit_button")`
- `x = disband.screenX + 2 * (w + gap)`, where `gap = w * 0.1`. That is slot 2; Up stays in slot 1.
- `ui.hud.tooltip(reason)` on hover

The window sits top-left at (8, 8) like the Up and bodyguard windows:

```
unit card:   ...  [Disband] [Up] [Settle]

+-[ Land grant ]--------------------------------------+
| Polish Halberdmen "of Weteranow"  xp 4  118 men     |
| Settle them in Ziemia chelmska (a border province)  |
|   + 236 people in Chelm                             |
|   + order +10% for 15 turns                         |
|   + militia: Polish Halberdmen, 1 now, up to 3      |
|   - damage 20 now, heals 2 more a turn (10 turns)   |
|   + Polonus settlers +15%                           |
| The regiment leaves the army for good.              |
|                                                     |
| [ Grant the land ]   [ Close ]                      |
+-----------------------------------------------------+
```

The slot-2 position is decided from a screenshot (P16). If slot 2 leaves the scroll, the button goes left of Disband.

A rejected alternative is a cover button over the native Disband that asks "grant land or just disband". It would call `UiElement.press()` for a plain disband. It was dropped because it intercepts a native button that the player uses constantly.

### 8.4 Limits, unknowns, risks

- **`Unit.kill()` on the campaign map** for a non-general unit, in a field army and in a garrison (P13). The last unit of a general-less army takes its stack with it, which is expected.
- **Appended merc entries**: whether they show on the hire screen, are gated by religion, replenish, and are saved (P12).
- **Exploit check.** Any experience-3 unit can be turned into people. The cooldown and the 20-men floor limit it. The numbers are in scars_data.

---

## 9. Idea 48: Rebuilding

### 9.1 Player-facing design

- **Damage.** Every province has damage, its tier (4.5) and slow recovery (4.6). It applies world-wide, AI provinces included (D11).
- **Gold**, on the province card:
  - **Fund the rebuilding**: `1 000 + 20 x damage` gold. For 10 turns it heals 3 more a turn and sets `ss63_rebuild`, which gives -25% cost on stone and wooden buildings and -25% time on walls while the town is rebuilt. One fund at a time.
  - **Rush**: 120 gold per damage point, down to 0 at once. Not for unresettled ruins.
- **Veterans** (section 8) and **colonists** (section 6) speed it up. So does a general governing the town.
- **Growth returns** step by step as the tier drops. The card shows the multiplier.
- **Letter** "{City} rebuilt" when one of your provinces that fell to 50 or more is Sound again. Once per fall.
- **Optional building damage** (phase 5, P10). Raising a province a tier also sets `Building.health` 40-70 on 1-2 random non-core buildings. The player then repairs them in the native construction panel and pays the engine's repair price.

### 9.2 How it is achieved

- The damage parts are in 4.3-4.7. The gold actions:

```quirrel
function fund(prov) {
    let p = P(prov)
    let f = ::game.localFaction()
    if (p.ruin != null)
        return "resettle it first"
    if (p.fund != null && p.fund.until >= turnNow())
        return "already funded"
    let cost = D.FUND_BASE + D.FUND_PER_POINT * p.dmg
    if (f.money < cost)
        return $"not enough gold ({cost} needed)"
    f.money = f.money - cost
    p.fund = { until = turnNow() + D.FUND_TURNS }
    applyHidden()                        // ss63_rebuild on for this province
    return null
}
```

- **Rush** is `p.dmg = 0` for `D.RUSH_PER_POINT * p.dmg` gold, followed by `effects()` for that province: hidden resources off and fields un-burnt (`devastatedTileCount` lowered, which "un-scorches the most recent ones").
- **Hidden resources** `ss63_scar1/2/3` and `ss63_rebuild` are set in `effects()` only where they change. scar1-3 are exclusive.

### 9.3 Custom UI

The province card is attached to the player's own settlement scroll, right of `own_settlement_info_scroll`. If it does not fit, it goes under the scroll.

```
+-[ Scars of Chelm ]-----------------------------------+
| War damage  [######....]  62  RAVAGED                |
|   growth cut to 1/3  -  half the fields burnt        |
|   order -10%  -  2% of the people leave each turn    |
|   heals 2 a turn (+3 funded, 4 turns left) -> ~6 t.  |
| Refugees   +1 240 from Sandomierz  (restless 2 t.)   |
| Veterans   Halberdmen of Weteranow, 2214             |
|            militia: Polish Halberdmen 1/2            |
| Frontier   Polonus settlers 35%  anger [####...] 41  |
|            [Auto] [Halt] [Spur +200/turn]            |
|                                                      |
| [ Fund rebuilding - 2 240 ]   [ Rush - 7 440 ]       |
+------------------------------------------------------+
```

### 9.4 Limits, unknowns, risks

- **`devastatedTileCount` (P3).** Its persistence through end turn and save, the engine's own healing of tiles, and its real income effect while SS6.3 has `army_devastation_modifier 0.0`. If it has no economic effect, it stays as a visual and the order and growth levers carry the penalty.
- **The growth clamp is invisible in the native growth figure.** The card explains it (4.7).
- **`construction_*_bonus` lines need hidden resource #66 and up (P5).**
- **AI recovery is free (-3 a quiet tick in total).** The AI never sees the buttons.
- **AI rush when very rich (added 2026-11-19, tested).** `aiRushTick`: once a tick, each non-horde AI rushes its worst province at damage 50+ if its treasury holds 5x the rush price (`AI_RUSH_MIN`, `AI_RUSH_RICH`).

---

## 10. Custom UI summary

| Element | Attach point (native id, verified in mod code) | Built like |
|---|---|---|
| Province card / ruin card | right of `own_settlement_info_scroll` (recruit_filter.nut); settlement from `ui.settlementScroll()?.settlement`; only the player's own settlements | school_choice.nut window: `ROBJ_BOX`, `ui_kit.px / makeTxt / makeBtn`, `Behaviors.RtPropUpdate` `sync()` polling, `stopMouse` |
| Settle button and window | slot 2 right of `disband_unit_button` on `unit_info_scroll` (unit_upgrade.nut) | unit_upgrade.nut cover button and window |
| Charter and colonist buttons | inside the province card | `makeBtn` |
| Scars map mode | 5th mode button `btnPos(4)` in map_overlays.nut (bottom-left panel; vertical stack on ultrawide, row on 16:9) | `colourFnFor("scars")`, legend, `MODE_TITLES.scars = "Scarred Land"` |
| Letters | `letters.send` (max 3 a turn, shared with every other letter) | letters_world.nut |

The Scars map:

```
[Schools] [Diplomatic] [Regions] [Core] [Scars]

                     Scarred Land
  +------------------------------------------------------+
  |  parchment   = Sound                                 |
  |  amber       = Scarred      red      = Ravaged       |
  |  dark red    = Ruined       black/red stripes = ruin |
  |  school colour stripes = colony in progress          |
  |  thin lines  = last turn's refugees (>= 500 people)  |
  +------------------------------------------------------+
  Ruins 7 (yours 2) - worst: Chelm 62, Lublin 100 (ruin)
  Refugees last turn: 12 400 people moved, 3 400 lost
```

```quirrel
// map_overlays.nut
function scarsColourFn() {
    let Sc = require("ss63.scars")
    let TIER = [null, 0xFFD9A441, 0xFFC0502E, 0xFF6E1E1A]   // Sound = parchment shows through
    let fillOf = {}
    foreach (f in SCHOOL_FILL)
        fillOf[f.id] <- f.color
    let LAND = 0xFF000000 | (LAND_R << 16) | (LAND_G << 8) | LAND_B
    return function(name, _reg) {
        if (Sc.ruinOf(name) != null)
            return [0xFF1A1A1A, 0xFF6E1E1A]
        let t = TIER[Sc.tierOf(name)]
        let c = Sc.colonyOf(name)
        if (c != null && c.share > 0)
            return [fillOf?[c.s] ?? LAND, t ?? LAND]
        return t
    }
}
```

Card placement in `scars_ui.nut`:

```quirrel
const SCROLL = "own_settlement_info_scroll"
const DISBAND = "disband_unit_button"
function sync() {
    let sett = ui.settlementScroll()?.settlement
    let el = sett?.owner?.name == FACTION ? ui.element(SCROLL) : null
    local card = null
    if (el != null) {
        let right = el.screenX + el.screenWidth + px(8)
        card = right + px(CARD_W) <= sw(100) ? [right, el.screenY] : [el.screenX, el.screenY + el.screenHeight + px(6)]
    }
    if (!same(card, cardPos.get()))
        cardPos.set(card)
    let u = ui.unitScroll()?.unit
    let d = (u != null && u.valid && u.army?.faction?.name == FACTION && !u.isGeneralUnit) ? ui.element(DISBAND) : null
    local btn = null
    if (d != null) {
        let gap = (d.screenWidth * 0.1).tointeger()
        btn = [d.screenX + 2 * (d.screenWidth + gap), d.screenY, d.screenWidth, d.screenHeight]
    }
    if (!same(btn, settleRect.get()))
        settleRect.set(btn)
    return {}
}
```

UI rules from earlier work:

- The module is required on `campaignMapLoaded`, never at plugin load (the daRg constants).
- It returns `{ root }`.
- It judges compile errors only on a clean launch, not after `script_reload`.

---

## 11. Build order and effort

| Phase | Content | Code | Effort |
|---|---|---|---|
| 0 | Probes P1-P16 (section 13). They decide the levers before any feature code | `script/dev/scars_probe_hooks.nut` about 250 lines | 1 session |
| 1 | The shared scar model, refugees (34), rebuilding with gold (48), the Scars map mode, the EDB generator, the province card | scars.nut about 550, scars_data about 120, scars_ui about 250, map_overlays +90, generator about 150 Python, letters_data +40 | 2-3 sessions |
| 2 | Ruins (16): raze, ruin upkeep, resettle, founding charter, AI resettle, hooks in evil_hosts, city_names, revival and schools, the ruins model | scars +250, scars_ui +120, 4 small hooks, 1 asset | 2 sessions + asset |
| 3 | Veteran land grants (35): Settle button and window, militia merc entries | scars +150, scars_ui +180 | 1 session |
| 4 | Frontier colonists (31): flow, drift, faith, grievance, uprising, `schools.colonise`, sweep rule | scars +200, schools +40, scars_ui +100 | 2 sessions |
| 5 (optional) | Building health, true raze (5.6), colony villages (6.6) | spikes | 1 session each |

Total for phases 0-4: about 9 sessions.

Why this order:

- 48 and 34 are the model the other three write into. They need no asset and no hook into another module.
- 16 needs damage and refugees.
- 35 is small and reuses damage and the colonist share.
- 31 couples most tightly to schools.nut, so it comes last.

---

## 12. Test plan (the SS6.3 test loop; described, not run)

**Ground rules** (memory ss63-test-loop):

- Never launch while the user is playing. Ask first.
- The process check and the launch go in ONE command:
  `if powershell -NoProfile -c "if (Get-Process M2EX -ea 0) {exit 1} else {exit 0}"; then ...; else echo running; fi`
- Never truncate `system.log.txt` while a game runs.
- Do not take screenshots while the user may be at the PC.

**Loop:**

- **Launch** from the game root: `M2EX.exe "@mods/SS6.3/default.cfg" --script.run mods/SS6.3/script/dev/autoload_test.lua`. It auto-loads `claude_test.sav`.
  - The EDB edits apply to old saves, and descr_strat is not touched.
  - A fresh copy of a recent autosave is better, because claude_test.sav is turn 1 of the rehome campaign.
  - Phase 2-4 soak tests use a NEW campaign started with the menu clicks in the memory.
- **Drive** with `script/ss63/dev_hooks.nut`, a copy of the parked `script/dev/scars_probe_hooks.nut`. It is driven by campaignTick counters like revival_test_hooks.nut and writes `error("SCARS ...")` markers. The log level is `* error`.
- **Wait** with a bash until-loop on `system.log.txt`, polling every 2-3 s. AI rounds take about 10 s.
- **End turns**: `::ui.events.clear()`, then `::ui.canEndTurn() && ::ui.endTurn()`, retried every 30-100 ticks.
- **Screenshots**: PowerShell CopyFromScreen with the DPI-aware `shotfull.ps1`. Open UI with:
  - `::ui.showSettlement(s)`
  - `unit.showInfoScroll()`
  - `require("ss63.map_overlays").openMap("scars")`
  - `::game.camera.jumpTo(x, y)`
- **Save and reload**: `::game.save("claude_scars_test")`, then `::game.load("claude_scars_test.sav")`.
- **Clean up**: delete `dev_hooks.nut` and park the hooks file in `script/dev/`.

| Test | What is forced | What to see |
|---|---|---|
| T0 compile | clean launch | `ss63: loaded [ss63.scars]`, and `[ss63.scars_ui]` once the map is up; no `FAILED`; no EDB parse error; renaissance log clean |
| T1 damage | `scars.addDamage("<prov>", 60)` on a Commonwealth province, then 2 end turns | tick log; `devastatedTileCount` = 50% of fertile; `ss63_scar2` set; growth clamp lines; `stats().publicOrder` about 10 lower; damage 60 -> 58 -> 56; card and Scars map screenshots |
| T2 refugees | `scars.addDamage` 85 on a border province plus `flee(reg, 3000)` | per-receiver lines; receivers' population up; turmoil +1/+2, then taken back after 2 turns; one letter; map flow lines |
| T3 battle source | let an AI-vs-AI battle happen (13 a turn in earlier tests) | `battle -> region` lines; damage added where it was fought |
| T4 raze | `scars.raze(settlementByName("<rebel town near a CW army>"), factionByName("undead"))` | buildings gone except the keep-list (log each `destroyBuilding` result); population 500; pools 0 and frozen; "Ruins of X"; ruins model (screenshot); refugee wave; letter |
| T5 reclaim | hand the ruin to the Commonwealth (`changeOwner` via the hook, or march in), open its scroll, `scars.resettle` | ruin card; gold charged; settlers; damage 60; name and model back; `found = "pending"`; then `schools.choose(regionId, "burgher", true)` plus progress gives the charter (`ss63_founded_burgher`, a `town_hall`, a letter) |
| T6 AI resettle | give a ruin to a non-horde AI | resettled on the 5th tick and paid; `mayBuild` false until then |
| T7 veterans | a Commonwealth unit with xp 3+ in a border province, open its card | Settle button screenshot (slot vs Up); `grantLand`; unit gone; population +2/man; `ss63_veterans`; damage -20; merc entry appended and visible on the hire screen; save/reload keeps it |
| T8 colonists | a border province with no school next to an established one; 5 end turns; then force `share = 59` and one more turn | flow lines; share and faith up; grievance and `ss63_grief*`; `schools.schoolOf(prov)` = the school; `school_<id>` hidden resource; letter |
| T9 uprising | force grievance 95 and order low | `scriptRebel` set; `CityRebels` fires; who gets the town (P9); colonists halted |
| T10 soak | new campaign, 20 scripted end turns | no script errors; ruin count, horde holdings and AI recruitment over time; total population drift; tick time (P15) |
| T11 save/reload | save at turn N with ruins, a fund, a grant and a colony, then reload | state intact; hidden resources, models and merc entries re-applied; city names prefixed |

---

## 13. Unknowns register (phase 0 probes)

| Id | Question | Probe | Fallback |
|---|---|---|---|
| P1 | Payload fields of `OccupySettlement`, `SackSettlement`, `ExterminatePopulation`, `GiveSettlement`, `UnitDisbanded` | read a candidate list (`settlement`, `region`, `faction`, `character`, `targetFaction`, `unit`) off each payload and log the non-null ones; is `s.owner` already the new owner? | tick owner diff (already in the design) |
| P2 | `Settlement.turmoil`: order per point, decay per turn, castle x0.5 | set 3 on a test town, log `stats().publicOrder` and `publicOrderLastTurn` over 3 turns | scale the numbers, or use EDB happiness only |
| P3 | `Region.devastatedTileCount`: scorch visible? healed by the engine? saved? income effect? | write half, screenshot, log `stats().netIncome` and the count over 2 turns and a save/load | re-stamp every tick (already planned); visual only if there is no income effect |
| P4 | Negative `population_growth_bonus` in the EDB | one test line, compare `stats().populationGrowth` | script clamp (the default) |
| P5 | EDB gating by hidden resources #66-77; does a village carry a core building? | set `ss63_scar2`, compare order; `buildingOfChain("core_building")` on a village and a town | script levers only (4.8 fallback); villages: turmoil |
| P6 | `game.models.add` + `setOnTile` with a candidate ruins `.cas`; path base (mod-relative); survives the return from battle | stamp a rebel town, screenshot, fight a battle, reload | name and fields only |
| P7 | `destroyBuilding` on every chain kind: temples, guilds, farms, mines, wonders | sweep a test town and log each bool | widen `KEEP_CHAINS` |
| P8 | `recruitPoolFrozen`, `recruitPoolCount = 0`, `RegionProductionAi.mayBuild` through end turn and save | set, end turn, reload, read back | re-apply every tick (already planned) |
| P9 | `scriptRebel = 1`: when it fires, and to whom the town goes | a throwaway CW town | rebel stack spawned by a living faction and handed to slave |
| P10 | `Building.health`: does a damaged building still work; native repair option; walls in battle | damage a market and the walls | drop the optional layer |
| P11 | Conversion trick for a true raze | one town, both conversions | keep the level (the default) |
| P12 | `MercenaryPool.addUnit`: hire screen, `setReligion` gate, replenish, saved | append in a CW province, hire, save/reload | re-add from `militia` records on load |
| P13 | `Unit.kill()` on the campaign map (field army and garrison) | kill a test unit | `Army.unitCount` lowering ("destroys units from the tail through the same path Unit.kill uses") after `moveUnit` to the end |
| P14 | `VECTOR_LINE` in REX daRg | draw one line on the map panel | 2x2 rectangle chain |
| P15 | Tick cost on 608 settlements | `::clock()` around `tick()` (Squirrel system library, inside a try) | spread work: sources every tick, refugees and colonies every other tick |
| P16 | Settle button slot and card placement on 3440x1440 and 16:9 | screenshot the unit card with Up visible and the settlement scroll; `ui.dump()` for better anchors and the foreign scroll's name | left of Disband; card under the scroll |

---

## 14. Decisions for the user

| Id | Question | Default in this design |
|---|---|---|
| D1 | Who razes: undead and beastmen only (the idea's wording), or the Hell Host too? | all three: `undead`, `forest`, `hell` |
| D2 | Do hordes raze each other's towns? | no |
| D3 | The towns the hordes hold at the start: lairs, or old ruins? | lairs |
| D4 | Building in an unresettled ruin: allowed with a warning, or blocked? | allowed |
| D5 | Colonists: automatic with Halt/Spur, or only when the player charters them? | automatic |
| D6 | Uprising: engine revolt (`scriptRebel`) or a native rebel stack? | engine revolt at grievance 90 and order under 60% |
| D7 | Militia hire price | 50% of the unit's recruit cost |
| D8 | May mercenary regiments be settled? | no |
| D9 | AI resettles its ruins after how many turns? | 5 (paid), 15 (free) |
| D10 | The founding charter table (5.1) | as written |
| D11 | Damage world-wide, or Commonwealth only? | world-wide |
| D12 | Raze every horde capture, or cap by settlement level? | every capture (`RAZE_CHANCE` 100, `RAZE_MAX_LEVEL` 5) |
