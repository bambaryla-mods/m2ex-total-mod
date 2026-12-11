# Banner symbol sheets: which cell is which faction

> History note (2026-12-04): this document predates the terminology rename. Old ids used here: `noldor` = the Galadhrim (now `galadhrim`), `eregion` = the Noldor (now `noldor`), `papal_states` = Mordor (removed from the map, the slot is dormant), religions `catholic` / `orthodox` / `islam` / `pagan` = now `orcish` / `elvish` / `eneidain` / `southron`. Glossary: `docs/TECHNICAL_NOTES.md`.

Each `symbolsN.tga` (and its `.tga.dds` twin) is a 2x2 grid. A faction's `standard_index` in `data\descr_sm_factions.txt`
picks the sheet and the cell:

- sheet = index / 4 + 1 (rounded down)
- cell order: top-left, top-right, bottom-left, bottom-right

A labelled picture of all the sheets is next to this file: [symbols_reference.png](../data/banners/symbols_reference.png).
State as of 2026-10-14 (after the Divide_and_Conquer dwarf factions were added).

| Sheet | top-left | top-right | bottom-left | bottom-right |
|---|---|---|---|---|
| `symbols1` | #0 venice (Rhun) | #1 sicily (Gondor) | #2 milan (Rohan) | #3 papal_states (Dark Lord) |
| `symbols2` (256 px) | #4 unused | #5 egypt (High Elves) | #6 scotland (Dale) | #7 unused |
| `symbols3` | #8 denmark (Lorien) and mongols (Woodland Realm), shared | #9 turks (Grand Duchy of Arnor) | #10 france (Isengard) | #11 hre (Misty Mountains orcs) |
| `symbols4` | #12 england (Mordor) | #13 portugal (Angmar) | #14 poland | #15 byzantium (Kingdom of Arnor) |
| `symbols5` | #16 moors (Erebor) | #17 cumans (Dunlendings) and russia (Novgorod), shared | #18 spain (Harad) | #19 hungary (Ered Luin) |
| `symbols6` | #20 aragon | #21 lithuania | #22 kievan_rus | #23 teutonic_order |
| `symbols7` | #24 timurids | #25 norway (Khazad-dum) | #26 jerusalem | #27 kwarezm |
| `symbols8` | #28 slave (rebels) | #29 unused | #30 unused | #31 unused |

`symbols9` and `symbols10` are empty files; indexes 32 and up have nothing to show.

## Notes
- The faction names are the in-game names; the first word in each cell is the internal slot name used in the data files.
- Sheets 6 to 8 still hold the generic wolf filler (except #22, a ring). #15 is a plain yellow square.
- `symbols2` is 256x256 (cells are 128 px) and its art is a pair of images repeated, so #4 looks like #6 and #5 like #7.
- Keep `symbolsN.tga` and `symbolsN.tga.dds` in sync; it is not confirmed which of the two the game reads.
- To give a faction its own cell, change its `standard_index` in `descr_sm_factions.txt` to an unused index (#4, #7, #29-#31).
- The strat-map flag textures are a different set of files: `data\models_strat\textures\#banner_symbol_*.tga.dds`.
