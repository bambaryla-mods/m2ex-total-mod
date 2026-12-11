# Clans of Uruks

> History note (2026-12-04): this document predates the terminology rename. Old ids used here: `noldor` = the Galadhrim (now `galadhrim`), `eregion` = the Noldor (now `noldor`), `papal_states` = Mordor (removed from the map, the slot is dormant), religions `catholic` / `orthodox` / `islam` / `pagan` = now `orcish` / `elvish` / `eneidain` / `southron`. Glossary: `docs/TECHNICAL_NOTES.md`.

Faction slot: `england` | Religion: `catholic`

Source: `data/export_descr_buildings.txt` (every `recruit_pool` line naming this faction), `data/world/maps/campaign/imperial_campaign/descr_mercenaries.txt`. Escalation turns from `descr_events.txt`.

## Part 1 - Regular recruitment by escalation tier

A unit is listed once, at the **earliest** tier where any building line allows it. "Where" is `building:level`, with the extra condition (region religion share / hidden resource) after the `|` if the line has one. Later sources of the same unit are in the last column. Lines with a max stack below 1 (placeholders that never produce a unit) are ignored.

Total: **16** distinct units.

### Tier 0 - from the start (no event needed) - 4 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Scouts | infantry/missile | missiles:bowyer \| catholic ≥20% | T2, T7 |
| Uruk Band | infantry/spearmen | barracks:town_watch \| catholic ≥20%<br>castle_barracks:mustering_hall \| catholic ≥20% | T3, T5, T8, T11 |
| Ballista | siege/missile | castle_siege:c_ballista_range<br>siege:ballista_range | T6, T10 |
| Troll Catapult | siege/missile | cannon:gunsmith<br>castle_cannon:c_gunsmith | T6, T9, T10, T13 |

### Tier 2 - ESC_WATCHFIRES (turn 40, "Watchfires on the Border") - 1 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Uruk Archers | infantry/missile | missiles:practice_range \| catholic ≥20% | T7 |

### Tier 3 - ESC_ANGMAR (turn 55, "Shadows in the East") - 2 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Uruk Raiders | infantry/heavy | barracks:town_guard \| catholic ≥20%<br>castle_barracks:garrison_quarters \| catholic ≥20% | T5, T8, T11 |
| Minas Morgul Guardians | infantry/spearmen | castle_barracks:garrison_quarters \| catholic ≥35% | T5 |

### Tier 5 - ESC_MORDOR (turn 85, "Fires in the North-West") - 4 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Mountain Trolls | infantry/heavy | castle_barracks:drill_square \| catholic ≥50% | T8 |
| Olog-Hai | infantry/heavy | castle_barracks:drill_square \| catholic ≥50% | T8 |
| Uruk Maulers | infantry/heavy | barracks:city_watch \| catholic ≥20%<br>castle_barracks:drill_square \| catholic ≥20% | T8, T11 |
| Morannon Guard | infantry/spearmen | barracks:city_watch \| catholic ≥20%<br>castle_barracks:drill_square \| catholic ≥20% | T8, T11 |

### Tier 7 - ESC_SVARTA (turn 115, "Old Grudges, New Wars") - 1 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Uruk Archers | infantry/missile | missiles:archery_range \| catholic ≥35% | T12 |

### Tier 8 - ESC_LEVIES (turn 130, "Levies Called Up") - 2 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Uruk Halberds | infantry/heavy | barracks:militia_drill_square \| catholic ≥20%<br>castle_barracks:barracks \| catholic ≥20% | T11 |
| Uruks | infantry/heavy | barracks:militia_drill_square \| catholic ≥35%<br>castle_barracks:barracks \| catholic ≥35% | T11 |

### Tier 11 - ESC_GOBLINS (turn 175, "Goblin March Westward") - 2 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Dismounted Black Númenóreans | infantry/heavy | castle_barracks:armoury \| catholic ≥80% | T15, T18 |
| Guldur Slayers | infantry/heavy | castle_barracks:armoury \| catholic ≥20% |  |

## Part 2 - Mercenaries (descr_mercenaries.txt)

Eligibility rule used: a unit line with `religions { ... }` is hireable by factions of those religions only; a line with no religions clause is open to everyone. This faction's religion is `catholic`. `crusading` = only while a crusade/jihad is active (as flagged in the file). Cost = hire cost, Max = pool cap, Init = starting pool, Exp = starting experience.

Total: **14** distinct mercenary units across **69** pools.

| Unit | Class | Cost | Max / Init | Exp | Crusade only | In EDU `ownership`? | Pools (regions) |
|---|---|---|---|---|---|---|---|
| Rhudaur Scouts | cavalry/light | 710-770 | 1 / 0 | 1-2 |  | no | East Balkans_Dwarven_EastEU, East Balkans_East, East Balkans_EastEU, West Balkans, West Balkans_Dwarven_EastEU, West Balkans_East, West Balkans_EastEU |
| Dunland Horsemen | cavalry/skirmish | 285-460 | 2-3 / 1-2 | 0-2 |  | no | Anatolia_East, Anatolia_Northmen_East, Arabia_East, Armenia_East, Crusaders_Path_East, East Balkans_Dwarven_EastEU, East Balkans_East, East Balkans_EastEU, East_Greece_Dwarven_East, East_Greece_East, Egypt_East, Levant_East, North_Africa, North_Africa_Dwarven, North_East_Africa, North_East_Africa_East, North_East_Africa_Numenor, Persia2_East, Persia_East, Steppes3_East, West Balkans, West Balkans_Dwarven_EastEU, West Balkans_East, West Balkans_EastEU, West_Greece_East, West_Greece_Other_East |
| Orc Looters | infantry/heavy | 320 | 3 / 2 | 0 |  | no | Anatolia_East, Anatolia_Northmen_East, Arabia_East, Armenia_East, Burgundy, Crusaders_Path_East, East Balkans_Dwarven_EastEU, East Balkans_East, East Balkans_EastEU, East_Greece_Dwarven_East, East_Greece_East, Egypt_East, England_Wales, England_Wales_Other, France, France_Elven, Ireland, Levant_East, Netherlands, Netherlands_Other, North_Africa, North_Africa_Dwarven, North_East_Africa, North_East_Africa_East, North_East_Africa_Numenor, Northern_Germany, Northern_Germany_Numenor, Northern_Italy, Northern_Italy_Other, Norway, Norway_Other, Nubia_East, Persia2_East, Persia_East, Poland_Baltic_EastEU, Poland_EastEU, Prussia_EastEU, Prussia_Northmen_EastEU, Pyrenaes, Pyrenaes_Other, Russia_EastEU, Russia_Northmen_EastEU, Sardinia, Scandinavia, Scandinavia_Dwarven, Scandinavia_Dwarven_EastEU, Scandinavia_EastEU, Scotland, Scotland_Elven, Sicily, Sicily_East, Sicily_Other, Southern_Germany, Southern_Germany_Other, Spain, Spain_Elven, Steppes2_East, Steppes2_EastEU, Steppes2_Northmen_EastEU, Steppes3_East, Steppes_EastEU, Steppes_Northmen_EastEU, Switzerland, West Balkans, West Balkans_Dwarven_EastEU, West Balkans_East, West Balkans_EastEU, West_Greece_East, West_Greece_Other_East |
| Uruk-Hai Infantry | infantry/heavy | 250 | 4 / 2 | 0-1 |  | no | Anatolia_East, Anatolia_Northmen_East, Arabia_East, Armenia_East, Burgundy, Crusaders_Path_East, East Balkans_Dwarven_EastEU, East Balkans_East, East Balkans_EastEU, East_Greece_Dwarven_East, East_Greece_East, Egypt_East, England_Wales, England_Wales_Other, France, France_Elven, Ireland, Levant_East, Netherlands, Netherlands_Other, North_Africa, North_Africa_Dwarven, North_East_Africa, North_East_Africa_East, North_East_Africa_Numenor, Northern_Germany, Northern_Germany_Numenor, Northern_Italy, Northern_Italy_Other, Norway, Norway_Other, Nubia_East, Persia2_East, Persia_East, Poland_Baltic_EastEU, Poland_EastEU, Prussia_EastEU, Prussia_Northmen_EastEU, Pyrenaes, Pyrenaes_Other, Russia_EastEU, Russia_Northmen_EastEU, Sardinia, Scandinavia, Scandinavia_Dwarven, Scandinavia_Dwarven_EastEU, Scandinavia_EastEU, Scotland, Scotland_Elven, Sicily, Sicily_East, Sicily_Other, Southern_Germany, Southern_Germany_Other, Spain, Spain_Elven, Steppes2_East, Steppes2_EastEU, Steppes2_Northmen_EastEU, Steppes3_East, Steppes_EastEU, Steppes_Northmen_EastEU, Switzerland, West Balkans, West Balkans_Dwarven_EastEU, West Balkans_East, West Balkans_EastEU, West_Greece_East, West_Greece_Other_East |
| Peasants | infantry/light | 35-90 | 4 / 2 | 0-2 | yes | no | Anatolia_East, Anatolia_Northmen_East, Armenia_East, Burgundy, Crusaders_Path_East, England_Wales, England_Wales_Other, France, France_Elven, Ireland, Levant_East, Northern_Germany, Northern_Germany_Numenor, Northern_Italy, Northern_Italy_Other, Norway, Norway_Other, Poland_EastEU, Prussia_EastEU, Prussia_Northmen_EastEU, Pyrenaes, Pyrenaes_Other, Scandinavia, Scandinavia_Dwarven, Scandinavia_Dwarven_EastEU, Scandinavia_EastEU, Scotland, Scotland_Elven, Sicily, Sicily_East, Sicily_Other, Southern_Germany, Southern_Germany_Other, Spain, Spain_Elven, West Balkans, West Balkans_Dwarven_EastEU, West Balkans_East, West Balkans_EastEU |
| Uruk Archers | infantry/missile | 490 | 3 / 2 | 4 |  | yes | Anatolia_East, Anatolia_Northmen_East, Arabia_East, Armenia_East, Burgundy, Crusaders_Path_East, East Balkans_Dwarven_EastEU, East Balkans_East, East Balkans_EastEU, East_Greece_Dwarven_East, East_Greece_East, Egypt_East, England_Wales, England_Wales_Other, France, France_Elven, Ireland, Levant_East, Netherlands, Netherlands_Other, North_Africa, North_Africa_Dwarven, North_East_Africa, North_East_Africa_East, North_East_Africa_Numenor, Northern_Germany, Northern_Germany_Numenor, Northern_Italy, Northern_Italy_Other, Norway, Norway_Other, Nubia_East, Persia2_East, Persia_East, Poland_Baltic_EastEU, Poland_EastEU, Prussia_EastEU, Prussia_Northmen_EastEU, Pyrenaes, Pyrenaes_Other, Russia_EastEU, Russia_Northmen_EastEU, Sardinia, Scandinavia, Scandinavia_Dwarven, Scandinavia_Dwarven_EastEU, Scandinavia_EastEU, Scotland, Scotland_Elven, Sicily, Sicily_East, Sicily_Other, Southern_Germany, Southern_Germany_Other, Spain, Spain_Elven, Steppes2_East, Steppes2_EastEU, Steppes2_Northmen_EastEU, Steppes3_East, Steppes_EastEU, Steppes_Northmen_EastEU, Switzerland, West Balkans, West Balkans_Dwarven_EastEU, West Balkans_East, West Balkans_EastEU, West_Greece_East, West_Greece_Other_East |
| Uruk-Hai Crossbow | infantry/skirmish | 265 | 4 / 2 | 1-2 |  | no | Anatolia_East, Anatolia_Northmen_East, Arabia_East, Armenia_East, Burgundy, Crusaders_Path_East, East Balkans_Dwarven_EastEU, East Balkans_East, East Balkans_EastEU, East_Greece_Dwarven_East, East_Greece_East, Egypt_East, England_Wales, England_Wales_Other, France, France_Elven, Ireland, Levant_East, Netherlands, Netherlands_Other, North_Africa, North_Africa_Dwarven, North_East_Africa, North_East_Africa_East, North_East_Africa_Numenor, Northern_Germany, Northern_Germany_Numenor, Northern_Italy, Northern_Italy_Other, Norway, Norway_Other, Nubia_East, Persia2_East, Persia_East, Poland_Baltic_EastEU, Poland_EastEU, Prussia_EastEU, Prussia_Northmen_EastEU, Pyrenaes, Pyrenaes_Other, Russia_EastEU, Russia_Northmen_EastEU, Sardinia, Scandinavia, Scandinavia_Dwarven, Scandinavia_Dwarven_EastEU, Scandinavia_EastEU, Scotland, Scotland_Elven, Sicily, Sicily_East, Sicily_Other, Southern_Germany, Southern_Germany_Other, Spain, Spain_Elven, Steppes2_East, Steppes2_EastEU, Steppes2_Northmen_EastEU, Steppes3_East, Steppes_EastEU, Steppes_Northmen_EastEU, Switzerland, West Balkans, West Balkans_Dwarven_EastEU, West Balkans_East, West Balkans_EastEU, West_Greece_East, West_Greece_Other_East |
| Hillmen | infantry/spearmen | 320-385 | 3 / 2 | 0-2 |  | no | Burgundy, France, France_Elven, Netherlands, Netherlands_Other, North_Africa, North_Africa_Dwarven, Northern_Germany, Northern_Germany_Numenor, Northern_Italy, Northern_Italy_Other, Poland_EastEU, Prussia_EastEU, Prussia_Northmen_EastEU, Pyrenaes, Pyrenaes_Other, Russia_EastEU, Russia_Northmen_EastEU, Scandinavia, Scandinavia_Dwarven, Scandinavia_Dwarven_EastEU, Scandinavia_EastEU, Sicily, Sicily_East, Sicily_Other, Southern_Germany, Southern_Germany_Other, Spain, Spain_Elven |
| Minas Morgul Guardians | infantry/spearmen | 720 | 2 / 1 | 2 |  | yes | Anatolia_East, Anatolia_Northmen_East, Arabia_East, Armenia_East, Burgundy, Crusaders_Path_East, East Balkans_Dwarven_EastEU, East Balkans_East, East Balkans_EastEU, East_Greece_Dwarven_East, East_Greece_East, Egypt_East, England_Wales, England_Wales_Other, France, France_Elven, Ireland, Levant_East, Netherlands, Netherlands_Other, North_Africa, North_Africa_Dwarven, North_East_Africa, North_East_Africa_East, North_East_Africa_Numenor, Northern_Germany, Northern_Germany_Numenor, Northern_Italy, Northern_Italy_Other, Norway, Norway_Other, Nubia_East, Persia2_East, Persia_East, Poland_Baltic_EastEU, Poland_EastEU, Prussia_EastEU, Prussia_Northmen_EastEU, Pyrenaes, Pyrenaes_Other, Russia_EastEU, Russia_Northmen_EastEU, Sardinia, Scandinavia, Scandinavia_Dwarven, Scandinavia_Dwarven_EastEU, Scandinavia_EastEU, Scotland, Scotland_Elven, Sicily, Sicily_East, Sicily_Other, Southern_Germany, Southern_Germany_Other, Spain, Spain_Elven, Steppes2_East, Steppes2_EastEU, Steppes2_Northmen_EastEU, Steppes3_East, Steppes_EastEU, Steppes_Northmen_EastEU, Switzerland, West Balkans, West Balkans_Dwarven_EastEU, West Balkans_East, West Balkans_EastEU, West_Greece_East, West_Greece_Other_East |
| Ondonti Band | infantry/spearmen | 470 | 3 / 2 | 1 |  | no | Anatolia_East, Anatolia_Northmen_East, Arabia_East, Armenia_East, Burgundy, Crusaders_Path_East, East Balkans_Dwarven_EastEU, East Balkans_East, East Balkans_EastEU, East_Greece_Dwarven_East, East_Greece_East, Egypt_East, England_Wales, England_Wales_Other, France, France_Elven, Ireland, Levant_East, Netherlands, Netherlands_Other, North_Africa, North_Africa_Dwarven, North_East_Africa, North_East_Africa_East, North_East_Africa_Numenor, Northern_Germany, Northern_Germany_Numenor, Northern_Italy, Northern_Italy_Other, Norway, Norway_Other, Nubia_East, Persia2_East, Persia_East, Poland_Baltic_EastEU, Poland_EastEU, Prussia_EastEU, Prussia_Northmen_EastEU, Pyrenaes, Pyrenaes_Other, Russia_EastEU, Russia_Northmen_EastEU, Sardinia, Scandinavia, Scandinavia_Dwarven, Scandinavia_Dwarven_EastEU, Scandinavia_EastEU, Scotland, Scotland_Elven, Sicily, Sicily_East, Sicily_Other, Southern_Germany, Southern_Germany_Other, Spain, Spain_Elven, Steppes2_East, Steppes2_EastEU, Steppes2_Northmen_EastEU, Steppes3_East, Steppes_EastEU, Steppes_Northmen_EastEU, Switzerland, West Balkans, West Balkans_Dwarven_EastEU, West Balkans_East, West Balkans_EastEU, West_Greece_East, West_Greece_Other_East |
| Rhudaur Pikemen | infantry/spearmen | 835-985 | 1 / 0 | 1-3 |  | no | Burgundy, Netherlands, Netherlands_Other, Northern_Germany, Northern_Germany_Numenor, Poland_EastEU, Prussia_EastEU, Prussia_Northmen_EastEU, Southern_Germany, Southern_Germany_Other, West Balkans, West Balkans_Dwarven_EastEU, West Balkans_East, West Balkans_EastEU |
| Uruk-Hai Pikemen | infantry/spearmen | 265 | 4 / 2 | 1 |  | no | Anatolia_East, Anatolia_Northmen_East, Arabia_East, Armenia_East, Burgundy, Crusaders_Path_East, East Balkans_Dwarven_EastEU, East Balkans_East, East Balkans_EastEU, East_Greece_Dwarven_East, East_Greece_East, Egypt_East, England_Wales, England_Wales_Other, France, France_Elven, Ireland, Levant_East, Netherlands, Netherlands_Other, North_Africa, North_Africa_Dwarven, North_East_Africa, North_East_Africa_East, North_East_Africa_Numenor, Northern_Germany, Northern_Germany_Numenor, Northern_Italy, Northern_Italy_Other, Norway, Norway_Other, Nubia_East, Persia2_East, Persia_East, Poland_Baltic_EastEU, Poland_EastEU, Prussia_EastEU, Prussia_Northmen_EastEU, Pyrenaes, Pyrenaes_Other, Russia_EastEU, Russia_Northmen_EastEU, Sardinia, Scandinavia, Scandinavia_Dwarven, Scandinavia_Dwarven_EastEU, Scandinavia_EastEU, Scotland, Scotland_Elven, Sicily, Sicily_East, Sicily_Other, Southern_Germany, Southern_Germany_Other, Spain, Spain_Elven, Steppes2_East, Steppes2_EastEU, Steppes2_Northmen_EastEU, Steppes3_East, Steppes_EastEU, Steppes_Northmen_EastEU, Switzerland, West Balkans, West Balkans_Dwarven_EastEU, West Balkans_East, West Balkans_EastEU, West_Greece_East, West_Greece_Other_East |
| Mercenary Galley | ship/light | 200-1000 | 1-2 / 1 | 0-1 | some | no | England_Wales, England_Wales_Other, France, France_Elven, Ireland, Netherlands, Netherlands_Other, Northern_Germany, Northern_Germany_Numenor, Norway, Norway_Other, Poland_EastEU, Prussia_EastEU, Prussia_Northmen_EastEU, Russia_EastEU, Russia_Northmen_EastEU, Scandinavia, Scandinavia_Dwarven, Scandinavia_Dwarven_EastEU, Scandinavia_EastEU, Scotland, Scotland_Elven |
| Troll Catapult | siege/missile | 875-1450 | 1 / 0 | 0-1 |  | yes | East Balkans_Dwarven_EastEU, East Balkans_East, East Balkans_EastEU, East_Greece_Dwarven_East, East_Greece_East, Northern_Italy, Northern_Italy_Other, Russia_EastEU, Russia_Northmen_EastEU, Sicily, Sicily_East, Sicily_Other, Steppes2_East, Steppes2_EastEU, Steppes2_Northmen_EastEU, Steppes3_East, Steppes_EastEU, Steppes_Northmen_EastEU, West Balkans, West Balkans_Dwarven_EastEU, West Balkans_East, West Balkans_EastEU, West_Greece_East, West_Greece_Other_East |

