You're working on the campaign map of the Medieval II mod SS6.3. It runs on the M2EX engine; the mod root is `mods/SS6.3`. Below are the map tools that exist, what each one is for, and the rules they enforce. Use them; don't paint TGAs by hand. Read the editing-campaign-map skill (`.claude/skills/editing-campaign-map/`) and the memory notes ss63-map-*, ss63-new-regions and ss63-placement-scan before you start.

## The map itself
- **Layers** live in `data/world/maps/base/`. The grid is 2355x1610 tiles since the satellite world map (2026-12-17; 1728x987 before).
  - `map_regions.tga` has one pixel per tile, in the region's colour. Black (0,0,0) is a settlement, white is a port (it sits on a water tile), and sea is (41,140,233).
  - `map_heights`, `map_ground_types` and `map_climates` are vertex layers at (2W+1)x(2H+1). Tile (x,row) covers vertices [2row..2row+2, 2x..2x+2], and its centre vertex is (2row+1, 2x+1).
  - `map_features.tga` holds rivers and cliffs.
- **Game coordinates:** x = x, and y = H-1-row (1609-row). Shared helpers are in `_session_tools/map/worldlib.py`.
- **Text side of a region (6 files):**
  - `descr_regions.txt`: an entry with a colour, resources and religions.
  - `campaign/imperial_campaign/descr_strat.txt`: the settlement block, inside its owner faction's section before that faction's characters.
  - `data/text/imperial_campaign_regions_and_settlement_names.txt`: UTF-16, keys `{Sett}` and `{Sett_Province}`.
  - `descr_regions_and_settlement_name_lookup.txt`
  - `descr_mercenaries.txt`
  - `base/descr_sounds_music_types.txt`

## Engine rules (they will bite you)
- **`map.rwm` caches the map.** Delete it after any TGA edit, or the edit is silently ignored. The next launch rebuilds it.
- **Ground colours:** an unknown colour crashes M2EX. Copy colours from the nearest land; never invent one.
- **Settlement and character tiles:** the ground at the tile's centre vertex must be passable, so not dense forest (0,64,0)/(98,65,65), not impassable and not swamp.
- **Ports:**
  - The centre vertex must be land, the 3x3 block may be at most 4/9 sea, and it needs an orthogonal sea neighbour.
  - The engine assigns a port to the region found within 2 tiles of it, so never put another region inside an existing port's 5x5 apron.
  - A `port` building in descr_strat needs a port in that region.
- **Settlement levels:**
  - A town or bigger needs a core building matching its level (`core_building wooden_pallisade` and up).
  - A castle's `core_castle_building` level must EQUAL the settlement level: motte_and_bailey = village, wooden_castle = town, castle = large_town and so on.
- **Armies:** only ONE army may start inside a settlement. A second character on the same settlement tile triggers "already garrisoned settlement".
- **Names:** settlement and province display names must stay inside Latin-1. Polish diacritics only reach the screen through the script (`script/ss63/city_names.nut` + `realm_data.nut` polishNames).
- **Region limit:** M2EX loads 250+ regions. The hidden-resource cap is NOT 64 on M2EX; 84 were tested.

## Tools (`_session_tools/map/` unless noted). Dry-run first, then back up `base/` to `base/_backup_<what>_<date>/`.
- **carve_regions.py** `<spec.json> <base> [--dry] [--preview dir]`
  - Carves NEW regions and leaves every other border alone.
  - Spec `new`: `{sett, prov, disp, kind: town|castle, port, pop, centre:[x,row], rad, share}`.
  - Spec `move`: `{sett, colour:[r,g,b], centre, rad, port, replace:{sett, prov, disp, kind}}`. This moves an existing city: it keeps its id, level, buildings and characters, and its old tiles plus the old settlement pixel become the `replace` region. A short move may take back its own old tiles.
  - The tool writes colours, seeds and donors back into the spec. Look at the preview before you apply.
- **region_data.py** `<spec.json>`: the text side for a carve or move spec, writing all 6 files.
  - New regions start as rebel (`slave`) villages in the slave section. The descr_regions entry is copied from the main donor.
  - It moves characters with a moved city.
  - It is idempotent.
- **remove_regions.py** `<spec.json> [--apply]`: the inverse of region_data.py.
- **add_regions.py**: an older carve (a geodesic split of a single donor). Prefer carve_regions.py.
- **rebalance_regions.py** `<base> "<S1,S2,...>" [--dry] [--preview]`: redraws borders inside a group of provinces so each one becomes compact. Borders follow rivers and noise.
- **check_map.py** `<base> <backup>`: validates the changes against the backup. It reports enclosed sea, ports the engine will drop, regions that split into pieces, new ground colours and land/sea mismatches. You need `RESULT: ok`; a split that was there in the backup is fine.
- **validate_world.py** `<base> [ref]`: a static check of all ports, settlements, resources, rivers and passability against the engine rules.
- **placement_scan.py** + **placement_gazetteer.py**: real-geography check, read-only.
  - It fits each settlement against its neighbours (leave-one-out, robust local affine fit) and gives how far it is off in tiles (about 14 per degree), which real town lies under its tile, and how much room there is at its real spot.
  - It writes placement_scan.json. Low confidence in Arabia, the Libyan coast and the Urals edge.
- **Terrain passes (in place, `--dry`):**
  - `terrain_paint.py`: Libya, the Nile, Scandinavia.
  - `polish_east.py`, `polish_na.py`, `polish_sa.py`
  - `kazakh_detail.py`, `lake_warp.py`, `ural_gates.py`
  - `permafrost_border.py`: the ragged impassable frame.
  - `ice_edges.py` (2026-12-04): rebuilds that frame at vertex resolution (smooth edge, ice = impassable + permafrost climate, tall ~225 plateau), closes the Indian Ocean east edge, east snow-mountain range inside the ice, Norway/Urals continued to the north edge, tundra->ice fades in southern Middle-earth and Sri Lanka. Impassable + SNOW MOUNTAINS climate (unused1) renders as GRASS (coniferous_wilderness); use permafrost (unused2) for ice.
  - `smooth_coast.py` (2026-12-04): rounds blocky / ruler-straight coasts inside listed tile boxes (blurred signed distance + per-box wiggle, shore height slope, one-vertex beach). Topology guard: no water or land body merges, splits or vanishes (no new land bridges / cut straits); check_map's 'sea bodies' counts only depth>200 water, so judge topology on heights==sea. NOT idempotent.
  - `stagger_edges.py`, `smooth_north_seam.py`
  - `aland_coast.py`: the example for making a straight coast irregular.
  - `landbridge.py`: the template for small bridges, with the `Tga` byte-patcher.
  - `aland.py`: fills a strait and adds a region.
- **east_regions.py** `<spec.json> <base> [--dry] [--preview file]`: turns Wasteland into provinces (seeds by `centre` [x,row], forest/mountain passes between seeds, geodesic partition, `cand_boxes`, `seam_boxes`, `ref_tile`, `preview_box`). Latest use: far-east Siberia, `siberia_spec.py` -> `regions_siberia.json`, realms by `siberia_realms.py` (2026-12-04).
- **Whole-map growth (history; rarely needed):**
  - `extend_north.py`, `extend_east.py`, `extend_americas.py`
  - `*_radar.py`: grow the minimap.
  - `rescale2x.py`
  - `shift_coords.py`: shifts every descr_strat / campaign_script coordinate after the map grew west or south.
- **render_radar.py** `train|render`: re-renders the minimap `radar_map1/2.tga` from the layers, in the original satellite style.

## The satellite world map (2026-12-17): `_session_tools/map/world_sat/`
- The whole map is built from satellite data: `run_all.sh [--force]` = world_build (terrain) -> world_regions (rivers, towns, provinces, ports; edits the staged terrain IN PLACE, so never run it alone) -> world_ural (the Ural wall with the Ufa and Embi gorges; same rule) -> world_text (descr_strat, regions, names, mercs, events) -> install. New provinces and owners: `new_provinces.py`.
- Then `regen.sh` reruns every map-derived generator (it replaces the list below for that map). evil_marches.nut PATHS are set by hand.
- Plague (2026-12-23): `world_sat/event_towns.py` puts the event positions on towns, `world_sat/gen_plague.py` writes the order in which the 50-turn plague reaches the towns (`plague_data.nut`, read by `script/ss63/plague.nut`); both are in `regen.sh`.
- Moving, adding, dropping or renaming towns on the satellite map (2026-12-18): edit `world_sat/towns.py` (MOVED = real coordinates, RENAMED = display names, REMOVED = id -> who inherits, NEW/REALMS/JOIN), then `faction_moves.py --build`, `run_all.sh --force`, `world_towns.py --apply` (realms, Polish names, genitives, start pool, hired units), `regen.sh`. Towns are placed by INTERNAL id in `geo.py`; a town whose display name is another city needs a MOVED line or it stands in the wrong place.
- Splitting oversized provinces (2026-12-24, Siberia, Kazakh steppe, Sahara: 61 new ones): data in `world_sat/split_towns.py` (GROUPS = whose borders may move, REALMS = new provinces). `split_regions.py <out>` writes the new map_regions.tga + split.json (reads only, prints sizes), `split_text.py <out> [--apply]` installs it and fills every table, then `regen.sh`. run_all.sh repeats both at its end. Second batch the same day: Alaska + northern Canada + northern Quebec, 47 provinces, `split_towns_na.py`, both tools with `--data split_towns_na`, out dir `ws_stage/split_na`. Third: Mesopotamia/Arabia, Lapland, Patagonia, 15 provinces held by hordes (OWNER, HOLDER, GARRISON in `split_towns_3.py`), out dir `ws_stage/split_3`. For another batch copy that data file (own TAG): the tools refuse provinces that exist already.
- To retry only the provinces, put a fresh world_build output back into ws_stage first: world_regions and world_ural change ws_stage/base in place.
- Do NOT run `fix_region_creators.py` or `region_religions.py` on it: they predate the horde split and rewrite hundreds of untouched provinces. world_text sets creators and faiths for new or changed provinces only.
- Checks: `validate_world.py <base>`, `world_sat/check_chars.py` (generals on foreign land), `world_sat/check_straits.py`, `world_sat/preview.py out.png [x0 y0 x1 y1 zoom]`.

## After any change to regions (in this order, from the mod root)
1. `python _session_tools/gen_realms.py --freeze _session_tools/map/realm_freeze_renaissance_2026-11-14.nut --apply`
   - Realms (clusters of 2-4 provinces) are FROZEN: put new provinces into that freeze file by hand.
   - `SINGLE_OK` allows one-province realms; `CAPITALS` pins realm capitals; `POLISH` / `POLISH_PROVINCES` are the Polish names.
   - Diff the regions against the backup afterwards.
2. `python _session_tools/gen_realm_ancillaries.py --apply`: realm titles.
3. `python _session_tools/gen_region_map_bg.py`, then `gen_region_map_colours.py`: the in-game Map panel.
4. `python _session_tools/gen_start_garrisons.py`: one garrison unit per empty settlement. Check that no new rebel village got beastmen units.
5. `python _session_tools/gen_settlement_text.py` after ANY edit of the names text file (renames included). city_names.nut takes the English names from its output, because no script API reads that table: `game.stratText` reads strat.txt. Also run `python _session_tools/gen_unit_name_data.py` if realm or city names changed, and update its Polish adjectives (CITIES/PROVINCES) for renamed cities.
5b. `python _session_tools/fix_region_creators.py --apply` (creator faction + settlement culture = turn-0 owner, rebels = nearest faction), after `python _session_tools/province_terrain.py` if provinces were added. Then `python _session_tools/region_religions.py --apply`: starting religions (holder leads, the land's native faith from its ZONES table underneath). New realms outside ZONES take their realm's majority faith; add them to ZONES if that's wrong. Both also need rerunning after faction moves.
6. `python _session_tools/map/gen_watchtowers.py --apply` (it skips river, ford and pass tiles, which the engine refuses; the engine still refuses some other tiles as "invalid tile" for reasons the generator cannot see: after a launch, add refused spots to BLOCKED_ROUND2 - each blocks 7x7 - and rerun): border watchtowers, one at every point where 3+ provinces meet or a border reaches the sea. They go in a marked block at the end of descr_strat that each run replaces. Run it after any region, settlement, resource or starting-character change, since it avoids all of those tiles.
7. If the EDB was rewritten, run `gen_renaissance_data.py` and `gen_recruit_filter.py --apply`.
8. Delete `map.rwm`.
9. Launch: from the game root, `M2EX.exe "@mods/SS6.3/default.cfg"`. Then check the game-root `system.log.txt`:
   - Search for "port", "garrisoned", "core building", "EQUAL the settlement", "FAILED" and "ERROR:".
   - "UiHost: no script VM" and the game_gfx / aerial_map_trees / cas_assert asserts are normal noise.
   - New regions and level changes need a NEW campaign; old saves don't matter.

## Ground rules from the user
- **Their game:** never kill or launch the game while they're playing; ask first.
- **Renames:** prefer display-only renames (internal ids stay) over moving cities. When moving, the more important city must end up as the bigger settlement.
- **Crowding:** don't crowd regions. Keep about 15 tiles to the nearest settlement for a new city; 12-15 is tight.
- **Straight lines:** break up straight edges (stagger coasts and borders).
