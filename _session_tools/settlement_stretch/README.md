# Settlement stretch

Makes every town, city, castle and fort of a Medieval II mod up to 1.6 times wider, so that units of 200 to 350 men fit
in the streets and on the walls. Heights do not change. The tool builds the new layouts from your own copy of the game;
no game files are included here.

Built for and tested on SS6.3 with the [M2EX](https://github.com/Pannoniae/rex) engine, in custom battles. Not tested:
other mods, the original game executable, campaign sieges and the forts.

## Install

You need Python 3.8 or newer with numpy (`pip install numpy`), the game's `packs` folder (it is there unless you deleted
it) and about 2 GB of free space.

1. Copy this folder to `mods/<Your_Mod>/_session_tools/settlement_stretch/`. The tool finds the mod and the game from
   that position.
2. Back up `data/settlements`, `data/descr_walls.txt` and `data/config_ai_battle.xml` if your mod has them.
3. From the folder:

```
python install.py --apply
```

Restart the game. To undo everything:

```
python install.py --remove
```

`--apply north_european_fortress` builds only the layouts whose path contains that text.

Do not delete the `originals/` folder while the stretch is installed. It holds the copies of your own files and the
record of what was installed, and `--remove` needs both.

## What changes

- **Layouts:** the Northern, Southern and Middle Eastern towns and castles of every size, and up to seven forts. The battle map
  cannot grow, so the largest layouts get a smaller factor (1.44 to 1.59).
- **Gate animations:** the hinges move out with the wider gates.
- **Three settings**, because CPU attackers measure their gathering points from the gate. With the old values those points
  fall off the map or between buildings, and the game stalls for 0.1 to 0.3 seconds every few seconds:
  - `descr_walls.txt`: cannon tower range 290 -> 210
  - `config_ai_battle.xml`: reform `offset` 100 -> 160, so that the reserve gathers at the same spot as before;
    reform `advance-timer` 2.0 -> 0.0, so that CPU reserves push on at once instead of lining up behind a broken gate

If your mod does not have those exact values, the tool prints `NOT CHANGED` and leaves the file alone. Then set them
yourself: the distance from the middle of the map to the gate + 1.1 x the longest tower range + 40 must stay below 864.

## Known side effects

- Men walk as fast as before but have further to go: gate to square takes up to 1.6 times as long.
- Cannon towers reach 80 m less far.
- Short stalls still happen in the larger cities, about 5 in the first two minutes of a siege with 40 units a side.
- Houses, towers and wall textures look wider. Buildings added by construction keep their size and have open ground
  around them.
- Wall and tower collapse animations are not scaled.
- Frame rate in a large melee is limited by drawing the men, which this does not change. The unit detail setting does.

| File | What it is |
|---|---|
| `install.py` | Entry point: builds, installs, removes |
| `stretch.py` | Scales one layout and adds standing positions on the walls |
| `walk.py` | Rebuilds the walkable ground |
| `swing.py` | Moves the hinges in the gate animations |
| `worldfile.py` | Reader for the compiled layout files |
| `packs.py`, `lzo.py` | Reader for the game's `.pack` archives |
| `test_install.py` | Installs and removes on a throwaway mod folder: `python -m unittest test_install` |
