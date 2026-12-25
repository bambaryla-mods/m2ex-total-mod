---
name: warcraft-cleanup
description: Use when touching the Warcraft (WTW) units of SS6.3 or their tools - running or re-running a Warcraft installer (wtw_orders/install.py, order_footmen.py, lazarus_footmen.py, order_sidearms.py or a per-batch Warcraft importer), any wtw_*.py script (wtw_polish, wtw_light, wtw_fixes, wtw_grips, wtw_capes, wtw_fit, wtw_refit), polishing sheets or shading, light patches or facets in battle, skeleton refits, or deciding the cleanup order and what can still be rebuilt.
---

# Warcraft (WTW) unit cleanup

## Overview
The Warcraft units in SS6.3 came from the Warcraft Total War library (`<game>/UnitLibrary/WTW`). They were cleaned up in two places:
- **In the library (2026-12-13):** sharper sheets, smooth shading, skeleton fits, weapons into the hands, capes. That library is now **deleted**, so these tools cannot run until the library is unpacked again (see Backups).
- **In SS6.3 (2026-12-14):** the orders installer, then a light pass over every installed Warcraft mesh.

Commands below run from `_session_tools/`. Library tools use the toolkit's Python, `../../Medieval2-GUI-Toolkit/runtime/python.exe` (it has numpy). `lazarus_footmen.py` and `order_footmen.py` use the system `python` because they need scipy. Close the game before any `--apply`.

## Scripts
| Script | Works on | What it does |
|---|---|---|
| `wtw_polish.py` | library | Smooths shading on parts that are 25 % flat, packs and ESRGAN-sharpens each cluster's sheets, fits the skeleton (`wtw_fit`), then grips (`wtw_grips`). Always builds from the originals: meshes `*.before_polish`, modeldb `battle_models.modeldb.before_polish`. Skips Knights of Tyr. Flags: `--plan`, `--stage [names]`, `--meshes`, `--install`, `--remove`. |
| `unit_models/wtw_fit.py` | library | Fits a badly bound body to its rig: joints onto pivots, two-bone weights. Per-model options are in `wtw_fit_rigs.json`. Called by wtw_polish. |
| `unit_models/wtw_grips.py` + `.json` | library | Moves weapons and shields into the hands, closes fists, slims arms, hangs capes. Called by wtw_polish after the fit. |
| `unit_models/wtw_capes.py` | library | Cape step `{"cape": "rider"\|"foot"}` of wtw_grips. Rider = Arnor Knights shape, foot = Eriador general at half strength. |
| `unit_models/wtw_refit.py` | library | Refits the footman_base / upg_2..4 body to the medieval rig (LOOKS `warcraft` / `medieval`). |
| `wtw_refit_install.py` | library | Adds the refitted footmen as library units. **Cannot rebuild:** its source "Footmen" is gone. |
| `wtw_knights_of_tyr.py` | library | Smooth normals plus his own ESRGAN body sheet. Keeps `*.before_smooth`. |
| `wtw_ogre_bonecrushers.py` | library | Orc-rig fit, smoothing, own sheets. **Cannot run:** the ogre source is gone. |
| `wtw_fixes.py`, `wtw_fixes2.py` | library | One-off edits of the sources (deleted units, single skins, arquebus/axe swaps, shields moved off arms). Already applied. **Do not run again** (see Common mistakes). |
| `lazarus_footmen.py` | library | "Footmen Lazarus" (Stormwind look, green). `--remove` undoes it. |
| `order_footmen.py` | library | Footmen Teutonic / Montesa / Tau / Eagle Watch. `--remove` undoes them. |
| `wtw_orders/install.py` | SS6.3 | Puts the orders into SS6.3 from `wtw_orders/_stage/`. Dry run by default, `--apply` writes. Re-runnable: a second run rebuilds the same result. |
| `wtw_light.py` | SS6.3 | Rebuilds normals, tangents and binormals: binormal sign on mirrored art, per-sheet normal-map axes, facets, the black orc weapon map. The M2EX shader formula is in its docstring. Targets every modeldb mesh whose path holds `_wtw/` or `/wtw_`. **Runs LAST.** |

## Run order
1. **Library stage (only if the library is unpacked):** `wtw_polish.py --stage`, then `--install`. After a change to a blue Stormwind body, re-run `lazarus_units.py` and `marines_green.py` (they copy those meshes), then `lazarus_footmen.py` / `order_footmen.py` if needed.
2. **Rebuild `wtw_orders/_stage/`** only if the library changed. `meshes`, `paint`, `knights` and `specials` read `UnitLibrary/WTW`.
3. **Install into SS6.3:** `python wtw_orders/install.py` (dry), then `python wtw_orders/install.py --apply`.
4. `python order_sidearms.py --apply`. It rebuilds Montesa's three shooters, which install.py overwrites.
5. **Unit data, no meshes:** `python -m orders_build.apply script_data` FIRST (otherwise the stat generator skips units no script hands out), then `python -m stat_generator --write --force`, the generators with `--apply` (gen_army_sort, gen_research_data, gen_battle_rosters), `python -m orders_build.apply battles`, cards.
6. **Light pass, LAST after any tool that writes a Warcraft mesh:** `python wtw_light.py` (dry), then `python wtw_light.py --apply`.

Why light goes last: the toolkit's mesh writer (`meshwrite._tangents`) writes binormal = tangent x normal with no mirror sign. Every mesh it writes has the light fault again. wtw_light treats a file rewritten since its last run as a new original and relights it.

A tool that edits an **installed** Warcraft mesh in place (not a fresh write from source) must come after `wtw_light.py --remove`. Otherwise the relit mesh becomes the "original".

## Backups
- `data/_backup_wtw_light_2026-12-14/`: the pre-light state, 179 meshes, 2 normal-map textures and `state.json` (sha1 old/new per file). `wtw_light.py --remove` puts back only the files still unchanged since the pass. It **deletes this folder** when everything went back.
- `data/_backup_wtw_orders_2026-12-14/` (214 MB): every model, entry, unit block, text line and tag that install.py replaced.
- `data/_backup_order_sidearms_2026-12-14/`.
- **No `*.before_polish` files remain on disk.** The WTW library and the refit/fixes/orcs/militia backup zips were deleted 2026-12-14. Originals cannot be restored from the repo. The only Warcraft copy left is `<game>/WTW_library_backup_2026-12-14.zip` (582 MB, outside the repo). It holds the 28 human units as polished, with their `*.before_polish` / `*.before_smooth` files, but no animations or siege engines. The orc, undead, dwarf, Tuskarr, Pit Lord and Colossus sources are gone for good. Those units exist only in SS6.3 data, so never run `--remove` in their importers (tanarukk, barrow_batch, undead_batch2, plated_skeletons, orc_skeletons, doomforge_dwarves, dwarven_refugees, pit_lords, tuskarr_longtusks, mire_colossus).
- **Before any destructive pass, make your own backup** of every file it writes (meshes, sheets, modeldb, EDU, text). For anything big, also copy to the external drive.

## Verify
1. Dry run first: `wtw_light.py` without flags prints "N files, M would change". After `--apply`, a second dry run must print "nothing to change".
2. Count before and after: modeldb entries and EDU `type` blocks. The orders install must not drop unrelated units.
3. `python -m orders_build.apply check` shows what is installed or missing.
4. Launch, grep `system.log.txt` for the model names, then the look battles `ORD_Look_01..08` (01, 03, 08 for the sidearms: order a melee attack).
5. Ask the user for an in-game screenshot. None of the newest passes (polish, grips, capes, light, orders, sidearms) has been verified in battle yet.

## Rules
- The user prefers the **Warcraft look**. The medieval-proportion refit was rejected. Wait for a go before doing more refit work.
- Militia and militia-based order sergeants were **trashed** 2026-12-14 ("they dont look very good"). Do not propose them again. Their painted shields are kept in `<game>/UnitLibrary/Shields/wtw_militia`.
- Lazarus footmen stay as they are ("It is perfect").
- The model faults in SS6.3's older order units were **offered, not fixed**. Don't fix them without a go: oc_livonian_sword (no shield, leftover ramrod), Templar sergeant maces, blue speckle on Lazarus knights, zero-weight points on Red Cross / om_teutonic_dism_1.
- Fix a generated file's SOURCE, not its output, or the next run undoes it.

## Common mistakes
| Symptom or trap | Cause / fix |
|---|---|
| Light patches, upside-down relief on half a body | Binormal sign not per vertex. Run `wtw_light.py --apply` again after the last mesh writer. |
| Whole-file diffs on .nut / text files | Python text-mode read plus `newline=""` write turns CRLF into LF. Read bytes, remember `b"\r\n" in raw`, write CRLF back. Check with `raw.count(b"\r\n")`, not grep. |
| Model shows the wrong animation or crashes | modeldb skeleton names are case-sensitive. Copy the exact spelling (SS6.3 uses lower-case `warhammer_swordmaster`, `warhammer_halberd_primary`). |
| New mount breaks | `descr_mount.txt` needs tabs, not spaces. |
| Lost work after an "undo" | Never restore a whole-file backup (EDU, modeldb, text) once later tools wrote the file. A temporary change removes only its own entries. |
| Entry not found | The modeldb parser lowercases names. Search the text ignoring case. |
| `wtw_fixes.py` / `wtw_fixes2.py` run again | Their "already applied" guard looks for backup zips that were deleted, so the guard no longer fires. The zip state already contains both rounds. |
| Weapon always visible | The game draws every group not named `primaryactive*` / `secondaryactive*` / `shield*`. WTW human bodies carry one shield per kingdom (unused ones transparent): move them together (`wtw_fit.is_arm`). |
| New library entry unreadable | The WTW modeldb has 4 uncounted entries at the end. Insert after the last counted one. |

## Known gaps
- Not yet verified in battle: polish, grips, capes, light pass, Warcraft orders, order sidearms.
- Skeleton fits are still imperfect on the colossus, molten giant, bear, pit lord body and orc skeletons. Paladins have short arms (not decided).
- About 1750 other SS6.3 meshes (DaC, Warhammer, bearers) have the same mixed or flipped binormals. They were not touched: offered only.
- `orders_build` models/convert/units cannot run (MEDM_1185 is gone). Work from installed models.
- The user has not judged several order picks yet: sergeant crossbows for Montesa, the specials' names, tags/stats, Teutonic and Tau trim colours.
- Small leftovers: a knee fleck through the footman tabard at the end of lunges, boots poke through capes while running.
