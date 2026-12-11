# Castle placement rework - design (2026-11-27)

**BUILT 2026-11-27** (plan `docs/superpowers/plans/2026-11-27-castle-placement-rework.md`, ledger
`.superpowers/sdd/2026-11-27-castle-placement-rework/progress.md` with every ruling). Modules: `castles.nut` (nation scope +
sites), `castle_build.nut` (player builds), `castle_build_ui.nut` (the bar), `army_panel.nut` (Castles tab), `hunters.nut`
(Cut the Root camp). Probe facts that shaped it:
- `Character.createFort()` costs the culture's 500 and puts the stack INTO the fort (`ch.army` reads null; the stack is
  `fort.army`). Only a NAMED general can raise a fort (captains get `notNamedCharacter`); not right next to a town.
- `fort.army.moveTo(...)` empties a fort; `fort_teardown` (or `deleteFort`, refused while anyone is inside) removes it;
  a castle can then be founded on the freed tile. Founding while the stack is still stepping off crashed the game:
  the swap waits 60 ticks.
- `movementPoints = 0` makes `moveTo` refuse; the swap gives the builders their points back first.
- A fort's `fortificationLevel = -1` sticks (no wall).

Reworks the secondary castles built on 2026-11-26 (`docs/features/2026-11-26-secondary-castles-design.md`,
`script/ss63/castles.nut`). Decisions below are the user's unless marked **[Claude's call]**.

## 1. Why

- **The map is too busy.** Every province the Commonwealth takes grows a castle: up to 746 of them.
- **Castles hug their towns.** `findSite` takes the first legal tile on rings 3-7 around the main town, starting at
  offset (-3,-3). Almost every castle stands 3 tiles south-west of its town, whatever the land looks like. Example:
  the Kassa castle is at (857,714), south-west of the town. The obvious site is the Carpathian valley to the north-east
  on the road to Halych.

## 2. Goals

1. Automatic castles only where they matter: provinces of realm regions with a **regional nation** (the 29 nations in
   `protectorate_data.nut` `regionNation`: 70 regions, 262 provinces). There the castle gates the region's own troops.
   One castle per province.
2. Automatic castles stand **where a castle makes sense**: beside a pass, valley or ford on a route into the province,
   away from the town, worked out from the map.
3. Everywhere else the **player builds castles**: an army raises one on the tile it stands on.
4. Cut the Root missions no longer need castles: they use a dark host in a **fort**.

## 3. Non-goals

- No castles for AI factions on their own initiative. Automatic castles still rise only after a Commonwealth conquest.
- No migration for running saves (user 2026-11-14: old saves don't matter). The rework is played on a new campaign.
- Existing castle mechanics stay as they are: holder rules, letters, the Keep chain and its recruit lines, growth,
  upkeep, culture conversion and names.

## 4. Anti-goals (a failure even if it works)

- **A castle sealing a route.** An enemy army cannot walk through a settlement tile. A castle on the only tile of a
  pass would cut the way, and the AI's armies would get stuck. No site may disconnect anything.
- A castle on a road or ford tile.
- The map filling up again.

## 5. Approaches

### 5.1 Where automatic sites come from

- **A. Score tiles live in `castles.nut`.** Small change. But the Squirrel side has no route search, so it cannot tell
  a pass from a bump. Rejected.
- **B. Work out the sites offline from the map files (chosen, user 2026-11-27).** `_session_tools/castle_sites.py`
  finds routes, passes and checks passage. It can be reviewed in a gallery before playing. Sites go stale if the map
  changes, so re-run the tool after map edits.

### 5.2 How the player's castle is built over 5 turns

- **A. Locked army, no map object; the castle appears on turn 5.** Nothing shows on the map while it's being built.
- **B. A fort as the building site.** A fort stands on the army's tile while it builds. On turn 5 the fort is deleted
  (`Faction.deleteFort`, as `fort_teardown` does; refused while anyone is inside, so the army steps out first) and the
  castle is founded on the freed tile. An abandoned build leaves nothing behind, since forts can be deleted and
  secondary settlements cannot. **Chosen (user 2026-11-27, switched from C).**
- **C. Found the castle at once with no walls; walls come on turn 5.** Walls of a founded castle follow
  `Settlement.level` (probe 2026-11-26: there is no core wall building, and `fortificationLevel` is read-only), so it
  would be founded at level 0 and raised on turn 5. Dropped: an abandoned build would leave a wall-less castle on the
  map for good.

## 6. Design

### 6.1 Automatic castles: scope

- `castles.nut` arms a countdown only for provinces whose realm region has a regional nation. Data: a `nation` field per
  province in `castle_data.nut`, generated. This covers the live capture path (`GeneralCaptureSettlement`,
  `snapshotOwners`) and `migrate()`.
- Holder rules (`holderFor`), countdowns (1-6 turns), level (3 in a realm-capital province, else 1), garrison, the forced
  `castle_root` mission for dark holders and "Last bastion" letters are all unchanged. Hell, the forest hordes and the
  undead therefore get castles only in nation provinces.

### 6.2 Automatic castles: sites (`_session_tools/castle_sites.py`, built 2026-11-27)

Inputs: `map_regions`, `map_heights`, `map_ground_types`, `map_features` (blue river, white source, cyan ford, yellow
cliff), and watchtower lines from `descr_strat`.

1. Movement cost per tile from ground type (hills/sparse forest 1.6, dense forest/swamp 2.5, low mountains 4, high
   mountains 7) plus slope. Sea, impassable ground, cliffs and river tiles are blocked, except at fords.
2. A least-cost route from every neighbouring town to the province's town, kept inside the province and its neighbours.
3. Candidates are tiles **beside** a route (within 2 tiles, never on a route tile), where a settlement may stand: not
   mountains, dense forest, swamp or river, and not next to a settlement, port or watchtower. They must be at least 6
   tiles from the town and 2 inside the border.
4. Score: how much rough ground hems the route in (the pass), how high the ground rises around it (relief), how much
   the tile stands above its surroundings, distance from the town (saturating at 20), hills, closeness to the route.
5. Passage check, best candidate first:
   - **local:** the walkable neighbours of the tile must stay connected moving side to side, with no diagonal step past
     its corner;
   - **no split:** with the tile blocked, no two towns of the province and its neighbours may be cut apart;
   - **no detour:** no route from the province's town to a neighbouring town may get more than 5% longer.
6. **Fallback:** when no route candidate exists (islands, tiny provinces), take the highest buildable ground at least
   4 tiles from the town, with the same passage check.

Result 2026-11-27 (`docs/castle_sites_preview/`, `index.html` gallery + `sites.json`):
- 262/262 provinces have a site. 260 add 0% to any route, 1 adds 1.5% and 1 adds 3.8%.
- 10 provinces use the fallback. 4 huge eastern provinces pick 40-70 tiles from the town (Urgench, Khiva, Yelabuga,
  Kurgan). No cap: the user wants them far (2026-11-27).

**Delivery:** `gen_castle_data.py` reads `sites.json` and writes `site = [x, y]` (engine coordinates, y up) and `nation`
per province into `castle_data.nut`. In `rise()`:
1. Try `site`.
2. Then the tiles around it, rings 1-3, with the live tile checks of today's `findSite`.
3. Only then today's ring search around the town.
4. Log which of the three was used.

### 6.3 Player castles

**Who and where.** The player selects a Commonwealth army led by a general (`ui.hud.selectedArmy`). It must stand in a
province whose main town the Commonwealth holds. The province must not be a nation province (one secondary settlement
per province, user 2026-11-27) and must not already have a castle or a build in progress. The army must not be inside a
settlement or fort, and must not be at sea.

**Button.** A "Raise a castle (2,500)" button while such an army is selected, or 5,000 in a realm-capital province
(`castle_data` `capital`, the same rule as the automatic level 3). When it can't be used, the button is greyed with the
reason: nation province, has a castle, building already, not our province, too poor, or the engine refused the tile.
**[Claude's call]** It sits in the overlay root near the selected army's panel; exact placement is left to the builder.
It never covers a native button.

**Before paying,** the tile is pre-checked with the live `Tile` fields, so a build is not paid for on a tile the
castle can never take. The tile must be land, not impassable, and not a river. It must not be next to a settlement,
port, watchtower or another fort. **[Claude's call]** The ground-type rule (no dense forest or mountains) is checked
when the probe shows which ground the engine refuses.

**On click** (the castle goes on the army's own tile, user 2026-11-27: "like a fort"):
1. Pay the price.
2. `Character.createFort()` under the army's general: the building site. The engine charges its culture fort cost on
   top, so **[Claude's call]** that amount is credited back and the total stays 2,500 / 5,000. The fort keeps the
   engine's default wall.

**Building, 5 turns** (user 2026-11-27):
- The army sits in the fort and **cannot move**: `movementPoints = 0` at every Commonwealth turn start and right after
  the click, the same trick `evil_marches` uses.
- The Army window lists the build with turns left. **[Claude's call]** a new "Castles" tab.
- **[Claude's call]** The count runs only while the Commonwealth holds the main town. It pauses while the main town is
  lost and resumes when it is retaken.
- The build is **abandoned** if the fort is gone or no longer the Commonwealth's: the army beaten, or the fort taken.
  `fort_teardown` already deletes a fort the moment it is left empty. No refund; nothing stays on the map.

**Turn 5:**
1. The army steps one tile off (`Character.relocate`).
2. The fort is deleted (`Faction.deleteFort`).
3. `foundSettlement(x, y, "<Main>_Castle", 1 or 3, castle = true, secondary = true)` on the freed tile.
4. The Keep goes to the matching keep level, and the army goes back in as the garrison. The army is free from then on.
5. If the engine refuses the tile, try the nearest legal tile within 2. If that fails too, put the fort back under the
   army, refund the price and send a letter saying why.

Name and display name are as for automatic castles.

**After that** it is an ordinary castle:
- It grows with its main town (`growPass`).
- Same upkeep as automatic castles (user 2026-11-27): the Keep's `-200 .. -800` and no income.
- It recruits volunteers (the Keep's lines). No regional troops, since it is not in a nation region.
- AI factions may besiege it like any settlement.

The Keep, and with it upkeep and volunteer recruiting, starts when the castle is founded on turn 5. This replaces the
earlier "Keep from day one" call, since under B no castle exists before then.

**State:** `::persistent.castles.prov[prov]` gets `built = true` when founded. A new
`::persistent.castles.building[prov] = { name, left, level, cost, x, y }` holds builds in progress. The builder is
the general in the fort at (x, y).

### 6.4 Cut the Root with forts

- `offerCutRoot` (`hunters.nut`) no longer raises a castle in the root province. On accept it spawns a dark host
  (`T.spawnHost`, as Burn the Barrow does) on a free tile near the root town, labelled `ss63_root_<turn>_<id>`.
- `Character.createFort()` is called under the host's general. Give the faction the culture's fort cost first, since
  the engine charges for it. Set the fort's `fortificationLevel` to -1, no wall at all (user 2026-11-27: fort walls
  don't fit the dark hosts). The engine's scale is -1 (none) to 4. Probe 3 checks that -1 sticks and what battle map a
  wall-less fort gives.
- The mission check becomes `stackCheck`: beaten in battle = done, as for every stack mission since 2026-11-22.
- The forced `castle_root` (a dark castle rising in a conquered nation province) is unchanged, since dark castles still
  rise there.
- **[Claude's call]** Cut the Root offers use a fort **everywhere**, nation provinces included, so the mission works
  the same wherever the root is.

### 6.5 Other code touching castles

- `schools.nut:137` `castlesIn(region)` for `region_full`: unchanged. Player castles are Commonwealth-held by
  construction. Note: a lost player castle in a non-nation region blocks nothing, since those regions have no
  regional troops.
- `scars.nut:468` (`castleOf`): unchanged.
- `hunters.nut:379`: replaced by 6.4.

## 7. Constraints

- Engine (probes 2026-11-26):
  - a settlement can't be destroyed and its level only goes up;
  - founded castles have no core wall building, and walls follow `Settlement.level`;
  - a tile bordering a settlement, fort, port or watchtower is refused;
  - `secondarySettlements` income multipliers are not saved and are re-applied on map open;
  - a negative capability in the EDB needs the `bonus` form.
- Forts vanish when left empty: a dark host marching out leaves nothing behind. Accepted, since the mission is about
  the host.
- Map edits make `sites.json` stale: re-run `castle_sites.py --nations`, then `gen_castle_data.py`.
- Test rules: never close the user's game while they play, and restore `Autosave.sav` after a test end turn.

## 8. What the builder decides

- Exact button placement and look, and the Army window row or tab for builds.
- Message wording: button reasons, the "castle finished" letter if any, refusal texts.
- Whether `castle_sites.py` gains `--apply` or `gen_castle_data.py` reads its JSON. One of the two; keep the generated
  file the only thing the game reads.

## 9. Probes first (Task 0; stop and come back to the user if 1, 2 or 3 fails)

1. `Character.createFort()` from script for a Commonwealth general's army on the player's turn: does it work, how much
   does it charge, and is the army inside?
2. The swap on that fort's tile:
   - `relocate` the army one tile off: does `fort_teardown` delete the fort on its own, or does the script?
   - `deleteFort`, then `foundSettlement` at level 1 and 3 on the freed tile: accepted, with walls?
   - `relocate` / `moveTo` the army onto the castle: is it inside as the garrison?
   - does it all survive save/load?
3. `Character.createFort()` for a dark faction's spawned host from script, on the player's turn: does it work, what
   does it charge, does `fortificationLevel` write stick, and does the AI keep the host inside for a few turns?
4. `movementPoints = 0` on the player's own army holds through the player's turn (the UI move order fails cleanly).

## 10. Reviewed calls

The user accepted calls 1-3 in 6.3/6.4 (pause rule, Keep from day one, forts for every Cut the Root offer) on
2026-11-27. Mission forts have no wall, tier -1 (6.4), and the far eastern sites stay (6.2).

Building approach switched from C to B (fort as the building site) by the user on 2026-11-27. Under B, the earlier
"Keep from day one" call becomes "Keep on turn 5".
