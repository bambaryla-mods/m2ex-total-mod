#!/bin/bash
# whole map: terrain -> provinces -> Ural wall -> relief -> text -> install  (from the mod root); after regen.sh has run, pass --force, then run regen.sh again
set -e; D=_session_tools/map/world_sat; export PYTHONIOENCODING=utf-8
python $D/world_build.py > $D/ws_stage/build.log; python $D/world_regions.py > $D/ws_stage/regions.log; python $D/world_ural.py > $D/ws_stage/ural.log; python $D/world_relief.py > $D/ws_stage/relief.log; python $D/world_text.py > $D/ws_stage/text.log; python $D/install.py "$@"
python $D/split_regions.py $D/ws_stage/split; python $D/split_text.py $D/ws_stage/split --apply     # the oversized provinces cut up (2026-12-24)
python $D/split_regions.py $D/ws_stage/split_na --data split_towns_na; python $D/split_text.py $D/ws_stage/split_na --data split_towns_na --apply     # second batch: Alaska, Canada
python $D/split_regions.py $D/ws_stage/split_3 --data split_towns_3; python $D/split_text.py $D/ws_stage/split_3 --data split_towns_3 --apply     # third batch: Arabia, Lapland, Patagonia (horde towns)
