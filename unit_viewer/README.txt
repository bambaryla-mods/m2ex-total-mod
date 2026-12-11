Unit Viewer + Unit Library gatherer
===================================

This folder used to be the Medieval 2 GUI Toolkit (GPL, see LICENSE/NOTICE).
It has been cut down to two things: a viewer for every unit we have, and a
gatherer that pulls a mod's units into the unit library.

The library
-----------
  Medieval II Total War\UnitLibrary\<Mod>\data\...

One folder per source mod, laid out like the mod itself, holding only what a
unit needs: export_descr_unit.txt, battle_models.modeldb, unit text, unit and
info cards, every mesh/texture the model database names, unit sprites,
animations and skeletons, mount/projectile/engine files. Files a mod borrows
from the base game are not copied - the game's own packs supply them.
library.json in each folder says when it was gathered and that it verified.

Viewing units
-------------
Double-click Launch-Unit-Viewer.bat. Your browser opens the list of every
unit: all UnitLibrary sources, SS6.3 (read live from mods\SS6.3) and the base
game ("Vanilla"). Search by name, type or faction; pick a source; click a
unit for its card, info card, description, raw unit entry and 3D model
(drag to turn, wheel to zoom, pick LOD and faction skin). Pick an
animation (every slot the model's skeletons fill, e.g. walk, charge_attack,
die_backward_1) to play it in place; play/pause, speed and a scrub bar sit
next to it. Weapons and shields ride the hands. "Models without a
unit" lists, per source, model entries no unit uses.
SS6.3 filters (source = SS6.3): Faction (owners). With commonwealth picked, two more:
school / people (Polonus, Romanus, Burgher, British, Dunedain, Dwarves, Elves, Northmen,
Protectorate, Other, or no Commonwealth recruit line) and subregion (the protectorate
nation whose recruit lines offer the unit). Read from SS6.3's recruit_groups.nut,
export_descr_buildings.txt and protectorate_data.nut. Deep link: ?source=SS6.3&fac=commonwealth&group=polonus&sub=rohan

Comment box (next to the unit name): free text per unit, saved as you type to
config\comments.json; units with a comment show a pencil tag in the list.
Unit page order: name / to delete / comment, then the models, then cards + text.

"Merge identical models" (on by default) shows units whose visible model is
the same mesh - by file content, across mods - as one row ("x13"); the panel
lists every member, click one for its own card, text, skin and stats. Ships
and artillery are never merged. Untick it to see every unit separately.
Models side by side: a unit opens with ALL its armour upgrade levels in one
view, earliest left (captions L0, L1 ...); clicking any officer shows all its
officers side by side, clicking a level goes back; the mount shows alone. LOD,
skin (by faction), animation, play/pause, speed and scrub apply to every model.
"= previous" (under each SS6.3 upgrade level after the first) marks that level as
looking the same as the one before it; saved to config\same_models.json.
"remove model from unit" (under every upgrade model) marks the model to come off
the unit: the model before it takes its levels (for the first model, the next one,
and the soldier line follows); a unit keeps at least one model. Same file, same command:
  runtime\python.exe gather.py --apply-same
makes each marked level reuse the previous level's model (levels kept: M2TW armour rules; --dry-run previews)
and drops the copy when nothing else uses it (files to SS6.3\_backup_same_*).
Keys: Delete = mark/unmark the unit on screen ("to delete") and move to the
next row; Up/Down = previous/next row; Left/Right = the members of a merged
row. They do nothing while you type in the search box.
"To delete" (next to the unit's name) marks a unit; a merged row also has
"Mark all N to delete". Marks are saved on every click to
config	o_delete.json - nothing is deleted by the viewer. "Marked to delete"
in the second dropdown lists them. To act on them:
  runtime\python.exe gather.py --yeet
Library units lose their unit entry, cards, and the model entries/files only
they used (shared ones stay); base-game and SS6.3 units are only hidden
(config\hidden.json). The marks are cleared afterwards.
Close the black window to stop it.

Adding a new mod
----------------
1. Unzip the mod into Medieval II Total War\mods\ (or anywhere).
2. Double-click Gather.bat and pick it from the list (or drag the mod folder
   onto Gather.bat). It copies, verifies, and only then swaps the result into
   UnitLibrary\<Mod>. The mod itself is not changed.
3. When happy, delete the original:  Gather.bat --remove-source <Mod>
   (refuses unless the last gather verified, and asks first).

Command line (from this folder):
  runtime\python.exe gather.py <mod folder>
  runtime\python.exe gather.py --all
  runtime\python.exe gather.py --remove-source <Mod>
  runtime\python.exe viewer.py [--port 8757] [--no-browser] [--mod NAME ...]
    (--mod: which folders under mods\ to list live; default SS6.3)
  runtime\python.exe -m unittest tests.test_plan tests.test_lenient tests.test_gather tests.test_index tests.test_server tests.test_gamepack_race tests.test_cache_prune tests.test_yeet
