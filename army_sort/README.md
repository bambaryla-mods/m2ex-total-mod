# Army sort

Keeps every army in the same order. Select one of your armies or settlements on the campaign map and its units are
sorted by role, then by name. Works in any mod that runs on [M2EX](https://github.com/Pannoniae/rex).

Full guide: https://bambaryla-mods.github.io/m2ex-total-mod/army-sort.html

## Install

You need Python 3.8 or newer. From this folder:

```
python make_army_sort.py "C:\path\to\Medieval II Total War\mods\My_Mod" --list
python make_army_sort.py "C:\path\to\Medieval II Total War\mods\My_Mod" --apply
```

The first command shows where each unit goes and writes nothing. The second puts `main.nut` and a generated `data.nut`
into `<mod>/script/modules/army_sort/`. M2EX loads that folder by itself, so no other file changes. Restart the game.

Run the second command again whenever the mod's units change. To remove the feature, delete the `army_sort` folder.

## Change the result

Write `<mod>/script/modules/army_sort/overrides.txt` and run the tool again with `--apply`:

```
; all twelve categories, in the order you want
order: spear, spearwall, halberd, sword1h, twohand, archer, crossbow, gun, heavy_cav, light_cav, missile_cav, artillery
; a unit's type name from export_descr_unit.txt = its category
Highland Nobles = sword1h
```

| File | What it is |
|---|---|
| `main.nut` | The game script |
| `make_army_sort.py` | Classifies the mod's units, writes `data.nut` and installs both |
| `test_make_army_sort.py` | Tests for the tool: `python -m unittest test_make_army_sort` |
