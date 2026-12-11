# Mixed-model units (`soldiers` block) - how to create them in SS6.3

Feature doc: "soldier variation". Applies to `data/export_descr_unit.txt` (M2EX.exe build of 2026-08-17).

## Recipe
1. Copy the stats of an existing unit as the base.
2. Replace the `soldier` line with a `soldiers` block. Numbers are count, extras, mass (optional radius, height).
3. Leave out the `armour_ug_levels` and `armour_ug_models` lines. The doc says not to combine them with the block.
4. Every model name must exist in `data/unit_models/battle_models.modeldb`.
5. Every mesh should be rigged to the same skeleton as the `skeleton` model. Otherwise animations come out garbled.
6. Add a `dictionary` key. For proper names, add entries to `data/text/export_units.txt`. That file is UTF-16 LE, so edit it with a UTF-16-aware editor.
7. Add `ownership`, and put the unit in `export_descr_buildings.txt` (or spawn it by script or custom battle) to use it.

```
type             My Mixed Unit
dictionary       My_Mixed_Unit
category         infantry
class            heavy
voice_type       Heavy
banner faction   main_infantry
banner holy      crusade
soldiers         60, 0, 2
{
    skeleton  <model that drives pacing/anims>
    default
    {
        <model_1>
        <model_2>
        <model_3>
    }
    ; optional per-armour-upgrade pools (independent counts)
    ; armour 1 { <model_a> <model_b> }
}
attributes       sea_faring, can_withdraw, mercenary_unit, legionary_name
formation        ...
stat_*           ...
ownership        poland
recruit_priority_offset   40
```

## Known limitation (this exe)
Do **not** add `officer` lines to a unit with a `soldiers` block.
- Officers after the block give a fatal "Missing attributes field for unit type ..." error.
- Officers before the block give a fatal "Must declare a soldier type for unit type ..." error.
- Without officers it loads and the game starts, but the unit has no captain or officer models.

## Models used in the two tested debug units (both loaded with no errors)
- **Swordsmen of Empire mix** (60 men, mass 2, skeleton `Swordsmen_of_Empire_ost_hv`):
  `Swordsmen_of_Empire_ost_hv`, `Swordsmen_of_Empire_ost`, `Swordsmen_of_Empire_mid`, `Swordsmen_of_Empire_pap`, `Swordsmen_of_Empire_stir`.
  Stats were copied from "Swordsmen of Empire Hv".
- **Polish/Gondor/Swordsmen mix** (60 men, mass 2.5, skeleton `Dismounted_Polish_Knight`):
  `Dismounted_Polish_Knight`, `gondor_infantry`, `swordsmen`.
  Stats were copied from "Dismounted Polish Knights". Whether the Gondor and Swordsmen meshes animate correctly on that skeleton was not tested in battle. If they look wrong, try `gondor_infantry` as the skeleton.

## Launching and checking
- Launch with `Stainless Steel 6.3.bat`, which runs `M2EX.exe @mods\SS6.3\default.cfg`.
- Check the `system.log.txt` file in the game root for `[error]` / `export_descr_unit` lines.
- The `armour_ug_levels / armour_ug_models count mismatch` errors for existing units, and the animDB skeleton asserts, were already there and are harmless.
