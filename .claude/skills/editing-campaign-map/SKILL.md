---
name: editing-campaign-map
description: Use when changing the SS6.3 (Medieval II / M2EX) campaign map - land bridges, filling or carving sea, reshaping coastlines, adding forest or terrain, moving ports, or adding a new region or settlement - or when the game logs "move this port ... it is in the sea", crashes on map load, or map.rwm needs rebuilding.
---

# Editing the SS6.3 campaign map

## Overview
The map is four aligned TGA layers in `data/world/maps/base/`. The game compiles them into `map.rwm` at launch.

**Core principle:** every change is a coordinated edit of the region tiles and of the hi-res heights, ground and climate pixels underneath them. After the edit you run a validator, delete `map.rwm`, and launch.

Tools are in `_session_tools/map/`: `landbridge.py` is the template for small bridges, `aland.py` fills a strait and adds a region, `aland_coast.py` makes a coast irregular, and `check_map.py` validates the result. Details are in [reference.md](reference.md).

**Whole-map rebuilds** (satellite world map, 2026-12-17, 2355x1610) go through `_session_tools/map/world_sat/run_all.sh` + `regen.sh`; see MAP_TOOLS_PROMPT.md. Towns are moved, added, dropped and renamed in `world_sat/towns.py`. Small edits below still apply; tile coordinates in old notes are from older map sizes.

## Workflow
1. **Locate.** Read region colours from `descr_regions.txt` (line 6 of each entry), find their tiles in `map_regions.tga`, and print an ASCII grid of the area (one letter per region, `~` for sea, `p` for port, `*` for settlement). Plan the work in region-tile coordinates (x, row). The game's y is `287 - row`.
2. **Check what's on the tiles.** Grep `descr_strat.txt` for `x X, y Y` near the target. No character, fleet or resource may end up on the wrong terrain.
3. **Back up.** Copy the TGAs and `map.rwm` into `base/_backup_<what>_<date>/`, plus any text files you'll touch.
4. **Paint all four layers** (patch the TGA bytes in place, as in `landbridge.py`):
   - regions: the tile colour = the owning region
   - heights: the hi-res block `[2x..2x+2, 2row..2row+2]`. Coast pixels get 1, the next ring 3, inland 6–13.
   - ground and climate: copy colours from the nearest existing land pixel. Never invent a ground colour.
5. **Repair side effects:**
   - fill sea pockets the edit cut off
   - raise old shoreline heights (value 1) that are now inland, or they show up as ditches
   - convert inland beach pixels
6. **Validate:** `python check_map.py <base> <backup>` must print `RESULT: ok`.
7. **Rebuild:** delete `map.rwm`, launch, and confirm it reappears. Then grep `system.log.txt` (in the game root) for `port`, `region` and `world_map`.

## Quick reference
| Need | Do |
|---|---|
| Land bridge | Make the tiles 3 wide. Split ownership between the two regions so they share a border. |
| Close a strait | Ships lose that route. Tell the user. |
| Port | Put it on a water tile whose hi-res block is at most ~3/9 sea (add a small jetty), with open sea beyond it. It must touch only its own region's land. |
| New region | See the checklist in reference.md (6 files). |
| Dense forest | Ground `(0,64,0)`, sparse forest `(0,128,0)`, fertile `(101,124,0)`, poor land `(0,128,128)`. |
| Irregular coast | Move the tile edge per column by −1 to +2, and roughen the hi-res edge by 1 px. |

## Common mistakes
- **Passes that only touch at the corners:** armies move side to side, never diagonally between two blocked tiles. Make passes 3 tiles wide and run `_session_tools/tests/test_map_reach.py`.
- **Unknown ground colour:** M2EX crashes.
- **Port tile mostly sea:** the engine logs "move this port … it is in the sea" and drops it.
- **Leaving `map.rwm` in place:** the edit is silently ignored.
- **Filling sea next to a port:** that region becomes landlocked. Remove its port pixel, and check `descr_strat` for port buildings.
- **Straight fill edges:** these look artificial and the user will ask for them to be broken up. Stagger the coast from the start.
- **Testing on an existing save:** start a new campaign.
