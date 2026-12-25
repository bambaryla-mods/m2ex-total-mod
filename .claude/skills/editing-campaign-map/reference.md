# Campaign map reference (SS6.3 on M2EX)

## Layers (`data/world/maps/base/`)
| File | Size | Sea value | Notes |
|---|---|---|---|
| map_regions.tga | 510x288 | (41,140,233) | One pixel per tile = region colour. Black (0,0,0) = settlement, white (255,255,255) = port, which sits on a water tile. |
| map_heights.tga | 1021x577 | (0,0,~240-255) | Land is grey (v,v,v). Nearby land is 6-11, coast 1-3. |
| map_ground_types.tga | 1021x577 | (196,0,0) shallow, (64,0,0)/(128,0,0) deeper | Unknown colours are fatal on M2EX. |
| map_climates.tga | 1021x577 | (0,0,249)/(0,0,252) | Copy the nearest land climate. |
| map_features.tga | 510x288 | black = nothing | Rivers and cliffs. Check it's black before filling. |
| map_roughness, map_fog, map_trade_routes | | | Left untouched so far, with no problems. |

- Tile (x,row) covers hi-res pixels `[2x..2x+2] x [2row..2row+2]`. Neighbouring blocks share an edge.
- Game coords: `x = x`, `y = 287 - row`.
- PIL loads the TGAs top-down. Patch bytes in place to keep the header (the `Tga` class in `landbridge.py` handles orientation).
- Coastal tiles legitimately mix land and sea pixels. A port tile needs at most ~3/9 sea pixels.
- Ground colours (the engine's own table): (0,0,0) wilderness, (0,128,128) low fertility, (96,160,64) medium, (101,124,0) high fertility, (0,64,0) dense forest (impassable), (0,128,0) sparse forest (passable, also draws trees). Older tools had low/high fertility and sparse forest mixed up, (0,255,128) swamp, (64,64,64) impassable, (255,255,255) beach.

## New region checklist
1. `descr_regions.txt`: append an entry after the last one. Copying a neighbour's 10 lines works. The trailing `Wasteland_Province` (a 3-line `wasteland` entry) can stay before it. Fields: name, `legion:`, settlement, creator faction, rebels, colour `R G B` (must be unused), resources, triumph, farm level, `religions {...}`.
2. `descr_strat.txt`: add a `settlement` block inside the owning faction's section, before its characters (rebels = `faction slave`). Copy a neighbour's block and change `region` and `population`. Add a garrison `character sub_faction X, Name, general, ... x X, y Y` + `army` + `unit` lines. The name must exist for that culture in `descr_names.txt`.
3. `data/text/imperial_campaign_regions_and_settlement_names.txt`: this file is **UTF-16**. Add `{Name_Province}Display` and `{Settlement}Display`.
4. `world/maps/campaign/imperial_campaign/descr_regions_and_settlement_name_lookup.txt` (CRLF): append both keys.
5. `descr_mercenaries.txt`: add the region to the pool used by its neighbour.
6. `base/descr_sounds_music_types.txt`: add it to the neighbour's `regions` line.

Paint the region in `map_regions.tga` with a settlement pixel inside (all 8 neighbours its own colour) and an optional port pixel. M2EX loads 250 regions fine.

## Proven scripts (`_session_tools/map/`)
- `landbridge.py <base> <bridgename> [--dry]`: bridges are defined in the `BRIDGES` dict (tiles, west/east colour, split x). The `Tga` byte-patcher and `nearest_fill` are reused by the others via exec.
- `aland.py <maps_dir> [--dry]`: flood-fills a strait in a window, assigns tiles near existing regions to them (within 2 tiles), creates the new region, places the settlement and port, then paints heights with noise, forest ground, climates and pocket fill.
- `aland_coast.py <base> [--dry]`: per-column coast profile `B = {x: last land row}` plus 1-px jitter, then re-tapers the heights.
- `check_map.py <base> <backup>`: compares against a backup. It catches enclosed sea, ports the engine will drop, regions split into pieces, new ground colours and land/sea mismatches. It was proven against the real port bug (it reports the same coordinates as the engine).

## Edits made so far (2026-11-09)
These are all in `base/_backup_*_2026-11-09/`:
- the London–Bruges bridge
- the Dublin–Argyll bridge
- the Uppsala–Turku strait filled with forest, plus Aland_Province / Kastelholm with its port jetty
- the irregular Åland coast

## Adding many regions (2026-11-13, on the 2x map)
- **From screenshots:** fit screen to tiles with a homography, using labelled settlements as anchors (icon centre to tile centre). Accuracy is about 1-2 tiles; then pick a valid tile inside the circle.
- **`carve_regions.py <spec.json> <base> [--dry] [--preview dir]`** carves new regions, or moves one (spec "move" + "replace"), from the regions inside each circle.
  - It grows by geodesic distance against the donor settlement's own distance, sized to a fair share. Seeds are picked first, and a carve stays on its own side of the other new seeds.
  - Step costs come from noise plus rivers, so borders wander and follow rivers.
- **`region_data.py <spec.json>`** writes the text side (6 files), copying the main donor's entry and stripping unique resources (wonders, chapter houses).
- **Then:** `gen_realms.py --freeze <old realm_data.nut> --apply`, `gen_start_garrisons.py`, `gen_region_map_bg.py`, `gen_region_map_colours.py`.
- **Engine rules:**
  - A tile is judged by the ground at its CENTRE vertex. Dense forest (0,64,0) or (98,65,65) there makes a settlement or character tile invalid.
  - A port needs an ORTHOGONAL sea neighbour whose centre vertex is sea.
  - The engine assigns a port to a region by looking 2 tiles around it, so new land must stay out of every existing port's 5x5 apron.
  - A `port` building in descr_strat needs a port in that region.
- **Testing:** the main menu opens a real turn-0 world once the window has focus, so a launch plus a `dev_hooks.nut` probe tests new-campaign state without clicking.
