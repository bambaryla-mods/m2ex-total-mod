#!/bin/bash
# Everything that is generated FROM the installed map. Run after install.py (run_all.sh). ~5 min (castle_sites.py runs in 6 parts).
# Afterwards the live descr_regions/descr_strat differ from the staged ones: the next run_all.sh needs --force.
# Faction moves (2026-12-18): map/world_sat/faction_moves.py --build, then run_all.sh --force, then this.
# Never run fix_region_creators.py / region_religions.py here: they do not know the split horde factions.
set -e -o pipefail; export PYTHONIOENCODING=utf-8; cd "$(dirname "$0")/../../.."; T=_session_tools; W=$T/map/world_sat
# a crash between Start and the built world can leave a SHUFFLED descr_strat/campaign_script (start_shuffle.lua writes the
# defaults back at the next launch): never derive tables from one
for f in descr_strat campaign_script; do
  if head -c 18 data/world/maps/campaign/imperial_campaign/$f.txt | grep -q "^;;; SHUFFLED START"; then
    echo "$f.txt is a shuffled copy: copy youneuoy_data/plugins/lua/start_shuffle/${f}_default.txt over it first"; exit 1; fi
done
python $T/gen_realms.py --freeze $T/map/realm_freeze_world_2026-12-17.nut --apply | tail -2
python $T/province_terrain.py | tail -1 & a=$!                  # side by side: they only read the map
(cd $T && python province_terrain.py castle_terrain.json | tail -1); wait $a
python $W/world_titles.py | tail -1
python $T/map/custom_locations.py --apply | tail -1      # custom battle locations + the historical battles' tile
python $W/world_tags.py
python $W/event_towns.py --apply | tail -1               # plague / earthquake / flood positions onto the towns
python $W/gen_plague.py --apply | tail -1; python $T/gen_event_schedule.py --apply | tail -1     # the 50-turn plague
python $T/gen_region_outlines.py | tail -1 & a=$!; python $T/gen_herd_forest_data.py | tail -1 & b=$!     # these two only read the map
for g in gen_settlement_text gen_unit_name_data gen_region_map_bg gen_region_map_colours; do echo "== $g"; python $T/$g.py | tail -1; done; wait $a; wait $b
python $W/world_garrisons.py; python $T/gen_start_garrisons.py | tail -1
python $T/gen_start_pool.py --apply | tail -1
python $T/gen_evil_sets.py . --sets-only | tail -1          # evil_marches.nut PATHS are set by hand
(cd $T/map && python gen_watchtowers.py --apply | tail -1)
python $W/world_radar.py "${TMPDIR:-/tmp}/radar_preview.png" | tail -1
python $T/gen_start_map.py "${TMPDIR:-/tmp}/radar_preview.png" | tail -1   # start panel's world map + faction picture
python $T/castle_sites.py docs/castle_sites_preview --nations | tail -1
python $T/gen_castle_data.py --apply | tail -1
python $T/check_castle_data.py | tail -3
python $T/gen_start_shuffle.py | tail -2                  # LAST of the descr_strat writers: the randomized AI starts
rm -f data/world/maps/base/map.rwm
echo "regen done"
