# Empire of Adunaim

> History note (2026-12-04): this document predates the terminology rename. Old ids used here: `noldor` = the Galadhrim (now `galadhrim`), `eregion` = the Noldor (now `noldor`), `papal_states` = Mordor (removed from the map, the slot is dormant), religions `catholic` / `orthodox` / `islam` / `pagan` = now `orcish` / `elvish` / `eneidain` / `southron`. Glossary: `docs/TECHNICAL_NOTES.md`.

Faction slot: `timurids` | Religion: `islam`

Source: `data/export_descr_buildings.txt` (every `recruit_pool` line naming this faction), `data/world/maps/campaign/imperial_campaign/descr_mercenaries.txt`. Escalation turns from `descr_events.txt`.

## Part 1 - Regular recruitment by escalation tier

A unit is listed once, at the **earliest** tier where any building line allows it. "Where" is `building:level`, with the extra condition (region religion share / hidden resource) after the `|` if the line has one. Later sources of the same unit are in the last column. Lines with a max stack below 1 (placeholders that never produce a unit) are ignored.

Total: **22** distinct units.

### Tier 0 - from the start (no event needed) - 6 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Corsair Raiders | infantry/light | castle_barracks:mustering_hall \| northmen ≥20% | T3 |
| Adûnâim Corsair Archers | infantry/missile | missiles:bowyer \| northmen ≥20% | T2, T7 |
| Azrazâir Crossbowmen | infantry/missile | missiles:bowyer \| islam ≥35% | T2, T7 |
| Rôzadan Bowmen | infantry/missile | missiles:bowyer \| islam ≥35% | T2, T7 |
| Ballista | siege/missile | castle_siege:c_ballista_range<br>siege:ballista_range | T6, T10 |
| Trebuchet | siege/missile | cannon:gunsmith<br>castle_cannon:c_gunsmith | T6, T9, T10, T13 |

### Tier 2 - ESC_WATCHFIRES (turn 40, "Watchfires on the Border") - 3 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Abrazanim Nardubawîb | infantry/missile | missiles:practice_range \| islam ≥35% | T7 |
| Azrazâir Marines | infantry/missile | missiles:practice_range \| islam ≥35% | T7 |
| Berúthiel's Watch | infantry/missile | missiles:practice_range \| islam ≥35% | T7 |

### Tier 3 - ESC_ANGMAR (turn 55, "Shadows in the East") - 7 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Arulad Dragonriders | cavalry/light | equestrian:knights_stables \| northmen ≥35% | T7, T10 |
| Merchant Cavalry | cavalry/light | equestrian:knights_stables \| northmen ≥35% | T7, T10 |
| Adûnâim Armsmen | infantry/heavy | barracks:town_guard \| northmen ≥35%<br>castle_barracks:garrison_quarters \| northmen ≥35% | T5, T8, T11 |
| Ar-Pharazôn's Faithful | infantry/heavy | barracks:town_guard \| northmen ≥35%<br>castle_barracks:garrison_quarters \| northmen ≥35% | T5, T8, T11 |
| Naru n'Aru Household Guard | infantry/heavy | barracks:town_guard \| northmen ≥35%<br>castle_barracks:garrison_quarters \| northmen ≥35% | T5, T8, T11 |
| Naru n'Aru Royal Guard | infantry/heavy | barracks:town_guard \| northmen ≥35%<br>castle_barracks:garrison_quarters \| northmen ≥35% | T5, T8, T11 |
| Azrazâir Warriors | infantry/light | barracks:town_guard \| northmen ≥35%<br>castle_barracks:garrison_quarters \| northmen ≥35% | T5, T8, T11 |

### Tier 5 - ESC_MORDOR (turn 85, "Fires in the North-West") - 5 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Rôzadan Footmen | infantry/light | barracks:city_watch \| northmen ≥35%<br>castle_barracks:drill_square \| northmen ≥35% | T8, T11 |
| Rôzadan Halberdiers | infantry/light | barracks:city_watch \| northmen ≥35%<br>castle_barracks:drill_square \| northmen ≥35% | T8, T11 |
| Abrazanim Nardutârik | infantry/spearmen | barracks:city_watch \| northmen ≥35%<br>castle_barracks:drill_square \| northmen ≥35% | T8, T11 |
| Abrazanim Narduzagar | infantry/spearmen | barracks:city_watch \| northmen ≥35%<br>castle_barracks:drill_square \| northmen ≥35% | T8, T11 |
| Hasharii Blades | infantry/spearmen | barracks:city_watch \| northmen ≥35%<br>castle_barracks:drill_square \| northmen ≥35% | T8, T11 |

### Tier 6 - ESC_GARRISONS (turn 100, "Garrisons Doubled") - 1 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Catapult | siege/missile | cannon:cannon_maker<br>castle_cannon:c_cannon_maker<br>castle_siege:c_catapult_range<br>siege:catapult_range | T9, T10, T13 |

## Part 2 - Mercenaries (descr_mercenaries.txt)

Eligibility rule used: a unit line with `religions { ... }` is hireable by factions of those religions only; a line with no religions clause is open to everyone. This faction's religion is `islam`. `crusading` = only while a crusade/jihad is active (as flagged in the file). Cost = hire cost, Max = pool cap, Init = starting pool, Exp = starting experience.

Total: **9** distinct mercenary units across **62** pools.

| Unit | Class | Cost | Max / Init | Exp | Crusade only | In EDU `ownership`? | Pools (regions) |
|---|---|---|---|---|---|---|---|
| Amrothian Squires | cavalry/heavy | 795-980 | 1 / 0 | 1-2 |  | no | Burgundy, England_Wales, England_Wales_Other, France, France_Elven, Netherlands, Netherlands_Other, Northern_Germany, Northern_Germany_Numenor, Northern_Italy, Northern_Italy_Other, Norway, Norway_Other, Poland_EastEU, Prussia_EastEU, Prussia_Northmen_EastEU, Pyrenaes, Pyrenaes_Other, Russia_EastEU, Russia_Northmen_EastEU, Scandinavia, Scandinavia_Dwarven, Scandinavia_Dwarven_EastEU, Scandinavia_EastEU, Sicily, Sicily_East, Sicily_Other, Southern_Germany, Southern_Germany_Other, Spain, Spain_Elven, West Balkans, West Balkans_Dwarven_EastEU, West Balkans_East, West Balkans_EastEU |
| Gondor Cavalry | cavalry/heavy | 695-825 | 1 / 0 | 1-2 |  | no | Anatolia_East, Anatolia_Northmen_East, Arabia_East, Armenia_East, Crusaders_Path_East, East Balkans_Dwarven_EastEU, East Balkans_East, East Balkans_EastEU, Levant_East, Persia2_East, Persia_East, Steppes3_East, West Balkans, West Balkans_Dwarven_EastEU, West Balkans_East, West Balkans_EastEU |
| Gondor Infantry | infantry/heavy | 280-390 | 3-4 / 2 | 0-4 |  | no | Burgundy, East Balkans_Dwarven_EastEU, East Balkans_East, East Balkans_EastEU, Netherlands, Netherlands_Other, Sardinia, Southern_Germany, Southern_Germany_Other, West_Greece_East, West_Greece_Other_East |
| Gondor Levy Swordsmen | infantry/light | 100-185 | 4 / 2 | 1 | some | no | Anatolia_East, Anatolia_Northmen_East, Arabia_East, Crusaders_Path_East, East Balkans_Dwarven_EastEU, East Balkans_East, East Balkans_EastEU, East_Greece_Dwarven_East, East_Greece_East, Egypt_East, Levant_East, North_Africa, North_Africa_Dwarven, North_East_Africa, North_East_Africa_East, North_East_Africa_Numenor, Nubia_East, Persia2_East, Persia_East, Pyrenaes, Pyrenaes_Other, Spain, Spain_Elven, West Balkans, West Balkans_Dwarven_EastEU, West Balkans_East, West Balkans_EastEU, West_Greece_East, West_Greece_Other_East |
| Peasants | infantry/light | 60 | 4 / 2 | 1-2 | yes | no | Anatolia_East, Anatolia_Northmen_East, Arabia_East, Crusaders_Path_East, Egypt_East, Levant_East, North_Africa, North_Africa_Dwarven, North_East_Africa, North_East_Africa_East, North_East_Africa_Numenor, Nubia_East, Persia2_East, Persia_East, Pyrenaes, Pyrenaes_Other, Spain, Spain_Elven |
| Axethrowers | infantry/skirmish | 680 | 2 / 1 | 1 |  | no | Northern_Italy, Northern_Italy_Other |
| Citadel Guard | infantry/spearmen | 1210 | 1 / 0 | 1 |  | no | Burgundy, Northern_Italy, Northern_Italy_Other |
| Mercenary Galley | ship/light | 1000 | 1-2 / 1 | 0-1 |  | no | England_Wales, England_Wales_Other, France, France_Elven, Ireland, Netherlands, Netherlands_Other, Northern_Germany, Northern_Germany_Numenor, Norway, Norway_Other, Poland_EastEU, Prussia_EastEU, Prussia_Northmen_EastEU, Russia_EastEU, Russia_Northmen_EastEU, Scandinavia, Scandinavia_Dwarven, Scandinavia_Dwarven_EastEU, Scandinavia_EastEU, Scotland, Scotland_Elven |
| Ballista | siege/missile | 450 | 2 / 1 | 0 |  | yes | England_Wales, England_Wales_Other, France, France_Elven, Ireland, Netherlands, Netherlands_Other, Norway, Norway_Other, Russia_EastEU, Russia_Northmen_EastEU, Scandinavia, Scandinavia_Dwarven, Scandinavia_Dwarven_EastEU, Scandinavia_EastEU, Scotland, Scotland_Elven, Southern_Germany, Southern_Germany_Other |

