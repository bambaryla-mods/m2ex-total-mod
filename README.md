# M2EX Total Mod: scripts and tools

The scripts, tools and launch setup behind SS6.3, a *Medieval II: Total War* total conversion that runs on the [M2EX](https://github.com/Pannoniae/rex) engine. They are shared so that other M2EX modders can read them, copy them and adapt them.

**Website:** https://bambaryla-mods.github.io/m2ex-total-mod/ has guides for setting up and reusing everything here: the plugin and its features, the unit viewer, the stat generator, map and model editing, plus searchable catalogues of every module and tool.

| Path | Contents |
|---|---|
| `script/` | The M2EX Quirrel plugin: `manifest.nut`, `main.nut`, feature modules in `ss63/`, test hooks in `dev/` |
| `youneuoy_data/plugins/lua/` | The Lua plugin (EOP-compatible loader) and a front-end ImGui panel |
| `_session_tools/` | Python tools: EDU / modeldb / .mesh / .texture / animation DB readers and writers, map editing, the generators that write the plugin's data modules, the stat generator, tests |
| `army_sort/` | A standalone script for any M2EX mod: sorts an army's units by role when you select it. Installed by one command ([guide](https://bambaryla-mods.github.io/m2ex-total-mod/army-sort.html)) |
| `_session_tools/settlement_stretch/` | Makes every town, castle and fort up to 1.6 times wider for large unit sizes, built from your own copy of the game. Works on other mods in principle, tested only on SS6.3 ([how to use it](_session_tools/settlement_stretch/README.md)) |
| `unit_viewer/` | The unit viewer: browse every unit of your mod and the base game in 3D, compare armour levels, play animations, tag units for the stat generator. Copy it to `mods/Medieval2-GUI-Toolkit/` (GPLv3, see below) |
| `.claude/skills/` | Step-by-step guides with format references: editing the campaign map, editing unit models |
| `docs/` | Design notes and catalogues |
| `default.cfg`, `Stainless Steel 6.3.bat` | The M2EX launch setup |
| `site/` | The website: guides in `site/pages/`, screenshots in `site/shots/`, built by `site/build_site.py` and deployed by `.github/workflows/pages.yml` |

**Code only.** Models, textures, sounds, pictures, saves and the mod's data files are not included. They come from other mods (Stainless Steel, Third Age: Total War, Divide and Conquer, BOTET and others) and belong to their authors. `.gitignore` admits only the code and text files listed above.

**Before running a tool:** paths are hard-coded at the top of most scripts, so change them to point at your mod. Tools that change game files only report what they would do until you pass `--apply` (or `--write`). Back up your mod first.

**License:** [MIT](LICENSE), for the code and writing in this repository, except `unit_viewer/`: that is a modified version of Medieval 2 GUI Toolkit by ProJ-Yeet and contributors and stays under the [GNU GPL version 3](unit_viewer/LICENSE) (see [its NOTICE](unit_viewer/NOTICE)). The MIT license does not cover what the generated data modules and some JSON files copy from *Medieval II* and other mods, such as unit, settlement and character names. That material belongs to its authors. `_session_tools/map/data/ne_50m_lakes.geojson` is [Natural Earth](https://www.naturalearthdata.com/) data, which is in the public domain.

The rest of this file describes the mod itself.

---

# SS6.3 — what this mod actually does

> History note (2026-12-04): this document predates the terminology rename. Old ids used here: `noldor` = the Galadhrim (now `galadhrim`), `eregion` = the Noldor (now `noldor`), `papal_states` = Mordor (removed from the map, the slot is dormant), religions `catholic` / `orthodox` / `islam` / `pagan` = now `orcish` / `elvish` / `eneidain` / `southron`. Glossary: `docs/TECHNICAL_NOTES.md`.

A total conversion of *Medieval II: Total War* that turns Europe, North Africa and the Middle East into a Third Age / Warhammer-flavoured world. You play the **Commonwealth** (the only playable faction) and survive **900 turns** of escalating invasions.

It builds on **Stainless Steel 6** (base game rules, the original "European" units), **Third Age: Total War** (Middle-earth factions and art), **Divide & Conquer** (Thorns, Adunaim, Angmar, dwarf factions) and a Warhammer donor pack, **BOTETv3** (Imperium of Man, Forest Hordes, Undead, Hell Host, Svartalfar). It runs on the **M2EX** engine patch (`Stainless Steel 6.3.bat`), which allows more religions, mixed-model regiments (`soldiers` blocks) and more than the stock caps.

> All numbers below were counted from the live data files on **2026-11-06** (not copied from older notes). Counting rules are in [How the numbers were counted](#how-the-numbers-were-counted). Design notes, catalogs and handoff logs are in [`docs/`](docs/).

---

## At a glance

| | |
|---|---|
| Campaign | `imperial_campaign`, **1100 summer → 2000 winter**, `timescale 1.00`: **1 turn = 1 year, 900 turns**, date shown as turn number |
| Map | **248 regions** (209 before this mod's extension: 39 new regions were added) plus one impassable `Wasteland` region; 248 settlements, one per region |
| Factions | **30 factions + Rebels = 31 slots** (the engine maximum); **1 playable** (Commonwealth) |
| Alive at turn 1 | 19 factions hold land; **11 factions are dead until a script brings them in** (turns 50 – 550) |
| Unit records | **772** in `export_descr_unit.txt` (552 infantry, 156 cavalry, 51 siege/engines, 13 ships) |
| Recruitable units | **619** distinct units appear in a building recruit line; **5,357** recruit lines in total |
| Mixed-model regiments | **85** units with a `soldiers {}` block (several body/armour/weapon models in one regiment) |
| Mercenaries | **69** regional pools, **4,171** mercenary lines, **110** distinct units |
| Buildings | **100** building types, **280** levels |
| Religions | **13** (stock game: 5) |
| Traits / ancillaries | **410** traits, **628** ancillaries |
| Campaign events | **38** scheduled events (28 historic, 5 plagues, 4 earthquakes, 1 flood) plus **23** popup messages |
| Campaign script | **27,600 lines**, 775 monitors, 376 `spawn_army`, 459 `create_unit` |
| Unit models | ~14,000 entries in `battle_models.modeldb`, 267 skeletons, 77 mounts, 82 siege engines, 221 projectiles |

---

## The world

### Map
- Strategy map texture 510 × 288 (regions), 1021 × 577 (heights/climate). The base map comes from Stainless Steel; this mod added **39 regions** carved out of `map_regions.tga` and a `Wasteland` region (colour 1,1,1, ground 64,64,64) for impassable land.
- Regions are grouped into **53 "legions"** (geographic groupings used by the engine).
- Hidden "lore range" resources mark where each people may recruit special troops: `lore_dunedain` (**36** regions), `lore_elven` (**33**), `lore_dwarven` (**16**), `lore_northmen` (**11**).

### Who owns the map at turn 1

| Holder | Settlements |
|---|---|
| Commonwealth + 17 other factions with a home | 57 |
| Forest Hordes (wild goatmen land held as a faction) | 79 |
| Rebels | 112 |
| **Total** | **248** |

Settlement sizes at start: 161 towns, 59 large towns, 15 cities, 2 large cities, 11 villages.

### Rebels are themed, not generic
Instead of one rebel type, regions use **29 rebel types**, five of them new and lore-based:

| New rebel type | Regions |
|---|---|
| Goatmen_Rebels | 79 (these became the Forest Hordes' land) |
| Numenor_Rebels | 38 |
| Elven_Rebels | 33 |
| Dwarven_Rebels | 16 |
| Northmen_Rebels | 11 |

Every rebel settlement has a pre-placed garrison army matching its lore (mixes of 4 / 6 / 10 units; goatmen 8 / 10 / 14; villages smaller), so a "free" city is already defended by the right people.

---

## The factions

Slot names are the engine's internal faction keys (renamed on 2026-10-25 from the vanilla names; the vanilla faction that originally occupied the slot is in the last column). Older documents in `docs/` still use the old slot names.

**Owned** = units listing the faction in `ownership`. **Recruit** = distinct units its buildings can train (infantry / cavalry / siege / ships).

### Alive at turn 1 (19)

| In-game name | Slot | Folk | Religion | Engine culture | Start (towns) | Owned | Recruit (inf/cav/siege/ship) | Replaced / earlier name |
|---|---|---|---|---|---|---|---|---|
| **Commonwealth** (playable) | `commonwealth` | Poland + Europeans | polish | northern_european | Olsztyn, Gdansk | 132 | 128 (90/33/5/0) | vanilla Poland; was a Warhammer Empire placeholder "Rzeczpospolita" |
| Stewardship of Gondor | `gondor` | Dúnedain | islam | greek | Magdeburg, Nuremburg, Frankfurt, Cologne, Groningen | 52 | 33 (23/4/3/3) | vanilla Sicily |
| Kingdom of Arnor | `arnor` | Dúnedain | islam | greek | Rome, Ancona, Bologna, Pisa | 28 | 18 (11/4/3/0) | vanilla Byzantium |
| Principality of Dol Amroth | `amroth` | Dúnedain | islam | greek | Constantinople, Adrianople, Canakkale, Nicaea | 26 | 23 (11/6/3/3) | vanilla Aragon |
| Kingdom of Rohan | `rohan` | Northmen | northmen | eastern_european | Kiev, Bryansk, Pereyaslav | 28 | 21 (9/8/2/2) | vanilla Milan |
| Republic of Dale | `dale` | Northmen | northmen | eastern_european | Sofia, Targoviste, Brasov | 25 | 18 (12/4/2/0) | vanilla Scotland |
| Grand Duchy of Eriador | `eriador` | Northmen | northmen | eastern_european | Tbilisi, Kutaisi, Yerevan, Trebizond | 23 | 13 (8/3/2/0) | vanilla Turks ("Eriador") |
| Tsardom of Thorns | `thorns` | Northmen (D&C) | northmen | eastern_european | Novgorod, Pskov, Reval, Turku | 27 | 26 (18/5/2/1) | vanilla Russia; Divide & Conquer faction |
| Rhûn Khanate | `rhun` | Easterlings | rhun | middle_eastern | Baku, Tabriz, Alamut, Kermanshah | 26 | 21 (15/4/2/0) | vanilla Venice |
| Tribes of Harad | `harad` | Haradrim | pagan | middle_eastern | Basra, Baghdad, Ahvaz | 24 | 20 (11/5/2/2) | vanilla Spain |
| Dominion of Eldar | `eldar` | High Elves | orthodox | middle_eastern | Paris, Caen, Rennes, Angers | 24 | 17 (11/3/2/1) | vanilla Egypt ("High Elves") |
| Kingdom of Sindar | `silvan` | Wood Elves | orthodox | middle_eastern | Nottingham, York | 21 | 14 (11/1/2/0) | vanilla Mongols ("Woodland") |
| Confederacy of City-States of the Noldor | `noldor` | Elves | orthodox | middle_eastern | Cordoba, Toledo, Salamanca, Seville | 9 | 7 (7/0/0/0) | vanilla Denmark ("Lothlórien") |
| Dawi of Alpen Luin | `alpenluin` | Dwarves (D&C) | dwarves | southern_european | Bern, Staufen, Innsbruck | 20 | 18 (18/0/0/0) | vanilla Hungary ("Ered Luin") |
| Kingdom of Norgebor | `norgebor` | Dwarves (D&C) | dwarves | southern_european | Bergen, Eikundarsund | 18 | 15 (13/0/2/0) | vanilla Moors ("Erebor") |
| Clans of Lacon-Um | `laconum` | Dwarves (D&C) | dwarves | southern_european | Thessalonica, Scopia, Durazzo | 17 | 16 (14/1/0/1) | vanilla Norway ("Khazad-dûm") |
| The Undead Scourge | `undead` | Undead (BOTET) | evil | eastern_european | Galway, Dublin | 34 | 30 (21/5/4/0) | vanilla Cumans ("Dunland" / "Evil") |
| Dark Lord of Mordor | `papal_states` | Orcs | catholic | middle_eastern | Syracuse | 4 | 3 (1/1/0/1) | vanilla Papal States; thin roster by design |
| Forest Hordes | `forest` | Beastmen (BOTET) | beastmen | middle_eastern | **79 wild settlements** | 12 | 10 (8/2/0/0) | vanilla Kievan Rus slot (new faction) |

### Dead at turn 1, arrive by script (11)

Each arrives as a pack of named armies (a leader and heir with family labels, a bodyguard unit first) on free tiles, and is handed a capital with `give_settlement`. Garrison units are created inside the capital.

| Turn | In-game name | Slot | Folk | Religion | Arrives at / capital | Armies | Owned | Recruit (inf/cav/siege/ship) | Replaced / earlier name |
|---|---|---|---|---|---|---|---|---|---|
| 50 | Federation of Ondonti | `ondonti` | Orcs (Angmar) | catholic | Khlynov | 8 | 20 | 9 (8/0/0/1) | vanilla Portugal ("Angmar") |
| 80 | Clans of Uruks | `uruks` | Orcs | catholic | Inverness | 6 | 44 | 20 (16/2/2/0) | vanilla England ("Mordor") |
| 115 | Svartalfar | `svart` | Dark dwarves (BOTET) | dwarves | Astrakhan / Sarkel / Jaiksk | 6 | 25 | 24 (19/0/5/0) | **new slot**, cloned from Norway |
| 140 | Legions of Yrch | `yrch` | Orcs | catholic | Lisbon | 6 | 26 | 17 | vanilla France ("Isengard") |
| 170 | Goblins | `goblins` | Goblins | catholic | Kerman | 6 | 26 | 12 (8/1/2/1) | vanilla HRE ("Misty Mountains") |
| 200 | Tanarukk Realms | `tanarukk` | Orc-mutants | catholic | Kalmar | 15 | 15 | 13 (9/2/2/0) | vanilla Khwarezm ("Ork Mutates") |
| 235 | Angmar | `dominion` | Northmen (D&C) | northmen | Sinop | 8 | 22 | 19 (11/5/2/1) | vanilla Teutonic Order |
| 275 | Empire of Adunaim | `adunaim` | Númenórean (D&C) | islam | Marrakesh | 10 | 25 | 23 (17/3/3/0) | vanilla Timurids |
| 345 | Europa Individa | `europa` | Old-world Europeans | european | Antwerp | 12 | 34 | 30 (19/8/3/0) | vanilla Lithuania; **original Stainless Steel HRE art** |
| 445 | Imperium of Man | `imperium` | Warhammer Empire (BOTET) | imperial | Bordeaux | 20 | 24 | 20 (11/7/2/0) | vanilla Jerusalem |
| 550 | Hell Host | `hell` | Chaos (BOTET) | evil | Jerusalem | 40 | 22 | 20 (14/6/0/0) | **new slot** (was `daemon`) |

Rebels (`slave`) own 134 units (shared mercenary/bandit-pool units) and can train 18.

### Religions

13 religion tokens. The internal key does not always match its meaning: `catholic` is the **orc** religion.

| Token | Means | Used by |
|---|---|---|
| catholic | Orcs / Goblins | Uruks, Yrch, Goblins, Ondonti, Tanarukk, Dark Lord |
| orthodox | Elves | Eldar, Sindar, Noldor |
| islam | Dúnedain / Númenor | Gondor, Arnor, Dol Amroth, Adunaim |
| pagan | Haradrim | Harad |
| dwarves | Dwarves | Alpen Luin, Norgebor, Lacon-Um, Svartalfar |
| polish | Commonwealth faith | Commonwealth |
| northmen | Men of the North | Rohan, Dale, Grand Duchy of Eriador, Thorns, Angmar |
| rhun | Easterlings | Rhûn |
| european | Old-world Europe (new) | Europa Individa |
| beastmen | Beastmen (new) | Forest Hordes |
| imperial | Warhammer Empire (new) | Imperium of Man |
| evil | Undead and Chaos | Undead Scourge, Hell Host |
| heretic | Rebels | Rebels |

Five engine cultures (`southern_european`, `northern_european`, `greek`, `eastern_european`, `middle_eastern`) are used only to pick building art sets; they say nothing about the folk.

---

## The units

### All 772 unit records, by category and class

| Category | Records | | Class | Records |
|---|---|---|---|---|
| Infantry | 552 | | Heavy infantry | 200 |
| Cavalry | 156 | | Missile infantry | 147 |
| Siege / engines | 51 | | Spearmen | 101 |
| Ships | 13 | | Light infantry | 83 |
| | | | Skirmish infantry | 21 |
| | | | Heavy / light / missile / skirmish cavalry | 97 / 30 / 22 / 7 |
| | | | Siege (all "missile") / ships | 51 / 13 |

### The 619 recruitable units, by role

| Role | Recruitable |
|---|---|
| Heavy infantry | 153 |
| Missile infantry | 124 |
| Spearmen | 77 |
| Light infantry | 73 |
| Skirmish infantry | 16 |
| **Infantry total** | **443** |
| Heavy cavalry | 64 |
| Light cavalry | 28 |
| Missile cavalry | 19 |
| Skirmish cavalry | 7 |
| **Cavalry total** | **118** |
| Siege / engines | 48 |
| Ships | 10 |

144 further unit records are neither recruitable nor mercenary: generals' bodyguards, rebel-only garrison units, arrival-only troops and retired entries.

### Notable unit systems
- **85 mixed-model regiments** (`soldiers {}` blocks): 27 European regiments (Europa Individa, also reachable by the Commonwealth), 18 Imperium regiments, lore mixes for Dúnedain / Elven / Dwarven / Northmen, and Commonwealth variants. Each regiment shows several bodies, helmets and weapons in one formation, with `armour N` model tiers for upgrades.
- **Commonwealth is the deep roster** (132 owned): its four sub-nation schools (Polonus, Romanus, Britonus, Burger) plus the **Auxilia school**, which unlocks the 27 European regiments and the lore mixes by region.
- **Forest Hordes** have goatmen, centigors, minotaurs and a chieftain's bodyguard, no siege engines (on purpose). **Undead** have 25 units + 4 engines. **Hell Host** has 22 units (no hounds or furies: they crash battles).

### Escalation gating
Every recruit line above building level 1 is gated by one of **18 `ESC_*` event counters**, so stronger troops appear as the war escalates:

| Tier | Turn | Event | | Tier | Turn | Event |
|---|---|---|---|---|---|---|
| 1 | 25 | Rumours on the Wind | | 10 | 160 | Stockpiles of War |
| 2 | 40 | Watchfires on the Border | | 11 | 175 | Goblin March Westward |
| 3 | 55 | Shadows in the East | | 12 | 190 | Machines of Destruction |
| 4 | 70 | Scouts Return With Grim News | | 13 | 205 | Monsters From Icy Waters |
| 5 | 85 | Fires in the North-West | | 14 | 215 | Every Forge Burns |
| 6 | 100 | Garrisons Doubled | | 15 | 240 | Black Armors in the Night |
| 7 | 115 | Old Grudges, New Wars | | 16 | 255 | The Realms Mobilise |
| 8 | 130 | Levies Called Up | | 17 | 280 | Black Tide |
| 9 | 145 | Slaughter of Iberia | | 18 | 315 | Standing Armies |

Per-faction recruitment by tier: [`docs/faction_recruitment/`](docs/faction_recruitment/README.md).

### Mercenaries
- **69 regional pools** (e.g. `England_Wales`, `Persia_East`, `North_Africa_Dwarven`), split by lore so each region hires its own peoples: 110 distinct units in 4,171 pool lines, 99 of them also recruitable by buildings.
- No event gating on mercenaries; cheap troops refill fast, elites are rare, cavalry and siege are one tier scarcer.

---

## The campaign over time

**Turn 1 → 900.** Nineteen realms squabble over a map where 79 provinces are wild goatmen country. Then the world gets worse on a fixed schedule:

| Turn | What happens |
|---|---|
| 25 – 315 | The 18 escalation events (above) unlock higher-tier troops |
| 50 | Federation of Ondonti arrives |
| 60 – 466 | **15 Undead waves** (turns 60, 89, 124, 149, 180, 215, 241, 270, 293, 317, 346, 383, 407, 430, 466), growing from 1 city × 1 stack to 3 cities × 4 stacks |
| 80 | Clans of Uruks arrive |
| 115 | Svartalfar arrive |
| 140 / 170 / 200 | Legions of Yrch / Goblins / Tanarukk Realms arrive |
| 235 / 275 | Angmar / Empire of Adunaim arrive |
| 345 | Europa Individa arrives |
| 445 | Imperium of Man arrives |
| **500** | **The Flood**: 30 major cities each get 2 Undead stacks |
| 550 | Hell Host arrives (40 stacks) |
| up to 900 | End of the campaign (year 2000) |

Also scheduled: **5 plagues, 4 earthquakes, 1 flood** and **5 church councils** (the stock Lateran-style events, retimed to turns), plus 23 popup messages for the escalation and arrival beats. The old stock technology events (80 of them) were removed.

### Starting diplomacy
Starting relations are written in `descr_strat.txt` (full matrix: [`docs/FACTION_RELATIONS_START.md`](docs/FACTION_RELATIONS_START.md)). Highlights: Forest Hordes and Goatmen are at war with everyone, Thorns / Adunaim / Dominion are hostile to all but each other, Europa Individa hates the Elves and Dúnedain and likes the Commonwealth, Rohan, Dale and Eriador.

### Victory
Each faction has a hand-built list of factions it must outlast (`descr_win_conditions.txt`, 42 missions in `descr_missions.txt`). The planning matrix is [`docs/VICTORY_MATRIX.md`](docs/VICTORY_MATRIX.md).

---

## What changed in the rules

- **Only the Commonwealth is playable.** The other 30 slots are AI-only.
- **Poland school buildings exist in both castles and cities** (`X` + `X_city` / `X_castle` twins) and a new **Auxilia school** sits beside them.
- **City sizes** were re-levelled by lore (Númenórean cities by depth from Hannover, elven by geography, northmen small), with matching core buildings.
- **Traits and ancillaries** were re-themed for the new religions and regions, grouped by logic family: catholic-logic = polish/imperial/european; islam-logic = islam/orcs/rhun; orthodox-logic = orthodox/northmen/dwarves; pagan-logic = pagan/beastmen/evil. Catalogs: [`docs/TRAITS_CATALOG.md`](docs/TRAITS_CATALOG.md), [`docs/ANCILLARIES_CATALOG.md`](docs/ANCILLARIES_CATALOG.md).
- **Water** from Third Age 3 (textures, waves) with SS6.3 colours (`BETTER_WATER`).
- **Faction art**: every new faction has its own banner cell, shield, strategy-map flag, captain cards, small diplomacy icon and loading logo (sheet layout in [`docs/symbols_reference.md`](docs/symbols_reference.md)).
- **Runtime** (`default.cfg`): unlimited men on battlefield, settlement labels on, micromanage-all-settlements, logging at `error` level to `system.log.txt`.

---

## Folder map

| Folder / file | Contents |
|---|---|
| `data/` | The mod itself: EDU, EDB, descr files, text, models, textures, sounds, UI |
| `data/world/maps/campaign/imperial_campaign/` | `descr_strat.txt`, `campaign_script.txt`, `descr_events.txt`, `descr_mercenaries.txt`, `descr_win_conditions.txt` |
| `data/world/maps/base/` | Map images and `descr_regions.txt` |
| `_session_tools/` | ~450 Python generators/auditors used to build everything (dry run by default, `--apply`, `--restore`; `snap_*` backups) |
| `docs/` | Every design document (below) |
| `Stainless Steel 6.3.bat`, `default.cfg` | Launcher (must start with working directory `mods\SS6.3`) |

---

## Documentation (`docs/`)

| File | What it is |
|---|---|
| [`HANDOFF_2026-10-21.md`](docs/HANDOFF_2026-10-21.md) | Chronological build log with decisions, engine rules learned, what was done when. **Start here when resuming work.** |
| [`TECHNICAL_NOTES.md`](docs/TECHNICAL_NOTES.md) | How things are done: adding a faction slot, EDU rules, models and animations, campaign script, mercenary run order, slot-rename map |
| [`SESSION_TOOLS_INDEX.md`](docs/SESSION_TOOLS_INDEX.md) | One-line purpose of every script in `_session_tools/` |
| [`faction_recruitment/`](docs/faction_recruitment/README.md) | One file per faction: recruitment by escalation tier plus mercenaries (generated 2026-10-22; predates the Auxilia school and the slot rename) |
| [`FACTION_RELATIONS_START.md`](docs/FACTION_RELATIONS_START.md) | War / alliance matrix at turn 1 |
| [`VICTORY_MATRIX.md`](docs/VICTORY_MATRIX.md) | Which factions each faction must defeat to win |
| [`TRAITS_CATALOG.md`](docs/TRAITS_CATALOG.md), [`ANCILLARIES_CATALOG.md`](docs/ANCILLARIES_CATALOG.md) | Every trait and ancillary with triggers and effects |
| [`POLAND_SUBNATION_SCHOOLS.md`](docs/POLAND_SUBNATION_SCHOOLS.md) | The four Commonwealth schools and what each recruits |
| [`multi_faction_units.md`](docs/multi_faction_units.md) | Units that belong to more than one faction |
| [`NOTES_mixed_units_soldiers_block.md`](docs/NOTES_mixed_units_soldiers_block.md) | How to build mixed-model regiments |
| [`vcond.txt`](docs/vcond.txt) | Raw victory-condition draft (faction, folk, enemy, target cities, points) |
| [`symbols_reference.md`](docs/symbols_reference.md) | Which banner sheet cell belongs to which faction |
| [`faction_placement.txt`](docs/faction_placement.txt) | Early plan: which vanilla slot became which lore faction, and where each starts |

---

## How the numbers were counted

- **Regions / settlements**: `descr_regions.txt` blocks (248 plus `Wasteland`); settlements per holder from the faction blocks in `descr_strat.txt`. "209 before" = 248 minus the 39 regions the handoff log records as added.
- **Unit records**: every `type` block in `export_descr_unit.txt`. **Owned**: factions named on the `ownership` line.
- **Recruitable**: distinct unit names in `recruit_pool` lines of `export_descr_buildings.txt`; per faction, those lines whose `requires factions { … }` names it. Lines are counted regardless of tier, religion or hidden-resource conditions, so "recruitable" means "can be trained at some point, somewhere".
- **Mercenaries**: `pool` and `unit … exp` lines in `descr_mercenaries.txt`.
- **Turns**: events in `descr_events.txt` use turn numbers; with `timescale 1.00` one turn is one year (the Lateran council events sit at turns 24 / 40 / 78 / 116, i.e. 1123 / 1139 / 1179 / 1215 counted from 1100).
- Folk, previous names and source mods come from the handoff log and the slot-rename notes in `docs/`, not from the data files, so they are only as accurate as those notes.
