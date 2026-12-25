---
name: editing-unit-models
description: Use when changing SS6.3 (Medieval II / M2EX) battle unit models or creating units from existing ones - removing equipment (lance, shield), swapping or transplanting weapons between models, changing weapon animations/skeletons, adding EDU units - or when a unit shows wrong textures in battle (faces on weapons, black or garbled parts) or editing .mesh, .texture or battle_models.modeldb.
---

# Editing SS6.3 unit models

## Overview
Units are `.mesh` files (Boost binary), `.texture` files (a 48-byte header plus DXT5 DDS) and entries in `battle_models.modeldb`. Proven tools are in `_session_tools/unit_models/`, and formats are in [reference.md](reference.md).

**Donor units from other mods** live in `Medieval II Total War/UnitLibrary/<Mod>/data/...` (same layout as the old `mods/<Mod>`; the source mods were slimmed to units on 2026-12-01). Old tools that read `mods/<Mod>/...` work after swapping in `UnitLibrary/<Mod>`. Browse every unit (cards + 3D model) with `mods/Medieval2-GUI-Toolkit/Launch-Unit-Viewer.bat`; add a new mod with `Gather.bat`.

**THE TEXTURE RULE:** a vertex with **u < 0.5 samples the BODY texture at (2u, v)**. A vertex with **u ≥ 0.5 samples the ATTACHMENT texture at (2u−1, v)**. Nothing else chooses the sheet: not group names, not the trailer, not the group itself.

## Workflow
1. **Find the visible model.** The EDU `armour_ug_models` decides what the player sees, not the `soldier` line. Read its modeldb entry: LODs, textures, skeletons.
2. **Load and verify.** `Mesh(path).tobytes()` must equal the file before you edit anything.
3. **Edit with group operations only.** Never add or remove groups, because their trailers carry Boost object IDs.
   - **Drop equipment:** set the category to an unused name (`nolance`, `noshieldbelts`) and the triangles to one degenerate triangle.
   - **Promote the secondary weapon:** rename `secondaryactiveN` to `primaryactiveN` and set the modeldb mount to a single skeleton (e.g. `MTW2_HR_Sword`, secondary `''`).
   - **Infantry → gunman:** this is solved generically.
     1. Add a line to `TARGETS` (and a gun to `GUNS` if new) in `build_gunmen.py`, or put them in a `--recipes` JSON file. `--list` says what can be built and why not; `--groups <mesh>` lists a donor's groups. Run it, then check the `texpreview` renders.
     2. Add the unit to `UNITS` in `install_gunmen.py`. Run it with `--dry` first.
     - **Guns:** `musket`, `bandolet`, `rifle` (Greystokes, bayonet secondary) and `thunderer` (axe secondary). The last two bring their own secondary group.
     - **Slots:** the gun replaces every primary group. The sidearm goes into the shield groups, or into the target's own `secondaryactive` groups.
     - **Target options:** `cats` for non-standard categories (Yrch: `Sword`/`Shield`) and `hide` for leftovers (crossbow quiver).
     - **Texture packing:** islands that don't fit are packed smaller, at 75%, 60% or 50%.
   - **Skeleton families must match.** Check bone centroids (rhand, head) of the target against the gun source. LOTR dwarves (`MTW2_Dwarf_*`) are about 25% smaller than Warhammer dwarves (`warhammer_dwarf_*`, which the Thunderers use). Elves, orcs and men all share the human skeleton.
   - **Mixed units:** an EDU `soldiers { skeleton X / default { A  B } }` block puts several models in one unit (Ondonti hosts, Polish Handgunners). **No `officer` lines are allowed after it**, otherwise "Missing attributes field" crashes the game at startup.
   - **Transplant a weapon:** append the source vertices (shift hand-bound ones by the difference between the two hand centroids). Pack the weapon's texture islands 1:1 into free texels of a *copy of the target's attachment sheet*. Write `u = 0.5 + x/(2W)`, `v = y/H`. Put the weapon into an ORIGINAL weapon group (`primary_1`, or `shield_1` for a secondary). `build_meshes.py` is the worked example.
4. **Preview with the rule:** `python texpreview.py <mesh> <body.tex> <att.tex> out.png primary|secondary`. It matched the in-game look. A flat render is not enough.
5. **Register.** Use `modeldb.py`: `parse` and `emit` add or replace entries and update the count. Then:
   - EDU: copy the unit block and change the stats.
   - EDB: duplicate the source unit's `recruit_pool` lines.
   - `text/export_units.txt` (UTF-16): name, `_descr`, `_descr_short`.
   - UI cards: copy into `ui/units/<faction>/#Dict.tga` and `ui/unit_info/<faction>/Dict_info.tga`.
   - Back up all of these first. `install.py` is the template.
6. **Launch.** Grep `system.log.txt` for the model name. Then **ask the user for an in-game screenshot.** It's the only real test.

## Quick reference
| Task | Animation (modeldb mount) |
|---|---|
| Sword-only cavalry | `Horse`, `MTW2_HR_Sword`, `''`, pri [`MTW2_Sword_Primary`,`fs_test_shield`], sec [] |
| Gunner with sword | `None`, `MTW2_Musket`, `MTW2_Non_Shield`, pri [`MTW2_Musket_Primary`], sec [`MTW2_Sword_Primary`] |
| No shield | hide `shield0` and `shieldbelts` and use a `Non_Shield` skeleton. Set the EDU shield armour value to 0. |

## Common mistakes
| Symptom in battle | Cause |
|---|---|
| Faces or other garbage on a weapon | UVs were moved across u = 0.5, so the part reads the other sheet. Never rescale existing UVs. |
| Transplanted weapon black or dull | Its art was read at u·W instead of (2u−1)·W, or the UVs were packed 1:1 without the rule. |
| Invisible weapon for some soldiers | A degenerate group still sits in a weapon category. Rename it out of `primaryactive*`/`secondaryactive*`. |
| Crash or missing model | The modeldb count or a string length is wrong. Only emit entries through `modeldb.py`. |
| Units turn into blurry sprites a few metres away | The modeldb entry lists only the first LOD distance (121 = 11 m, squared metres). Keep every distance of the source entry, at least up to 6400. |
| Bow hangs at the right hip, string stretched | Vertex bone numbers are positions in the mesh's OWN bone list: 20 is `bowoffset` in 29-bone bow meshes, `weapon01` in 26-bone bodies. `build_gunmen.py` maps bones by name since 2026-12-12 (bow -> left hand, rigid). |
| Officers crash or look wrong | The officer model's modeldb entry has no texture for this faction. |
| Stray scabbard or pouch from the gun's donor model | The gun group also holds parts bound to the pelvis (bone 0). Set the target option `{"gun_hip": False}` in `build_gunmen.py` to drop them. This matters only when the target has no scabbard of its own. |
| Gun or arms vibrate while aiming | The old 3-frame `attack_missile_hold` clip. Since 2026-11-17 SS6.3 uses 1648's 21-frame clip plus 6 other musket clips (`_session_tools/anim_musket_1648.py`). If the vibration is back, check that the clip swap is still applied. |
| Garbled body on a model imported from another mod | The source modeldb defines that name TWICE and you took the wrong one. The game uses the FIRST definition; the later one may pair a mesh with a texture its UVs don't match (MEDM `light_men_at_armn`). Always import the first match, and texpreview both if there are duplicates. |

Six builds were lost to guessing about textures. When stuck, use solid-colour diagnostic textures (body red, attachment blue) and a screenshot, not theory.
