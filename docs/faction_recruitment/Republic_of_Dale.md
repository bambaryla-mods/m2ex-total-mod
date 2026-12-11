# Republic of Dale

Faction slot: `scotland` | Religion: `northmen`

Source: `data/export_descr_buildings.txt` (every `recruit_pool` line naming this faction), `data/world/maps/campaign/imperial_campaign/descr_mercenaries.txt`. Escalation turns from `descr_events.txt`.

## Part 1 - Regular recruitment by escalation tier

A unit is listed once, at the **earliest** tier where any building line allows it. "Where" is `building:level`, with the extra condition (region religion share / hidden resource) after the `|` if the line has one. Later sources of the same unit are in the last column. Lines with a max stack below 1 (placeholders that never produce a unit) are ignored.

Total: **18** distinct units.

### Tier 0 - from the start (no event needed) - 6 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Yeomen | cavalry/light | equestrian:stables \| northmen ≥20% | T3, T7, T10 |
| Woodsmen | infantry/missile | missiles:bowyer \| northmen ≥20% | T2, T7 |
| Rivermen | infantry/skirmish | missiles:bowyer \| northmen ≥20% |  |
| Hearth Watchmen | infantry/spearmen | barracks:town_watch \| northmen ≥20%<br>castle_barracks:mustering_hall \| northmen ≥20% | T3, T5, T8, T11 |
| Ballista | siege/missile | castle_siege:c_ballista_range<br>siege:ballista_range | T6, T10 |
| Catapult | siege/missile | cannon:gunsmith<br>castle_cannon:c_gunsmith | T6, T9, T10, T13 |

### Tier 2 - ESC_WATCHFIRES (turn 40, "Watchfires on the Border") - 1 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Longbowmen | infantry/missile | missiles:practice_range \| northmen ≥20% | T7 |

### Tier 3 - ESC_ANGMAR (turn 55, "Shadows in the East") - 2 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Dale Cavalry | cavalry/light | equestrian:knights_stables \| northmen ≥35% | T7, T10 |
| Dalesmen | infantry/light | barracks:town_guard \| northmen ≥20%<br>castle_barracks:garrison_quarters \| northmen ≥20% | T5, T8, T11 |

### Tier 5 - ESC_MORDOR (turn 85, "Fires in the North-West") - 2 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Dale Swordsmen | infantry/light | barracks:city_watch \| northmen ≥50%<br>castle_barracks:drill_square \| northmen ≥50% | T8, T11 |
| Rhovanion Gadrauhts | infantry/spearmen | barracks:city_watch \| northmen ≥50%<br>castle_barracks:drill_square \| northmen ≥50% | T8, T11 |

### Tier 7 - ESC_SVARTA (turn 115, "Old Grudges, New Wars") - 4 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Aihwothiuda Horseguards | cavalry/heavy | equestrian:barons_stables \| northmen ≥50% | T10 |
| Earls | cavalry/heavy | equestrian:barons_stables \| northmen ≥65% | T10, T14 |
| Athala Rangers | infantry/missile | missiles:archery_range \| northmen ≥35% |  |
| Bardian Marksmen | infantry/missile | missiles:archery_range \| northmen ≥65% | T12 |

### Tier 8 - ESC_LEVIES (turn 130, "Levies Called Up") - 3 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Barding Hird | infantry/heavy | barracks:militia_drill_square \| northmen ≥65%<br>castle_barracks:barracks \| northmen ≥65% | T11, T18 |
| Dale Swordmasters | infantry/heavy | barracks:militia_drill_square \| northmen ≥35%<br>castle_barracks:barracks \| northmen ≥35% | T11 |
| Dismounted Earls | infantry/heavy | barracks:militia_drill_square \| northmen ≥65%<br>castle_barracks:barracks \| northmen ≥65% | T11, T18 |

## Part 2 - Mercenaries (descr_mercenaries.txt)

Eligibility rule used: a unit line with `religions { ... }` is hireable by factions of those religions only; a line with no religions clause is open to everyone. This faction's religion is `northmen`. `crusading` = only while a crusade/jihad is active (as flagged in the file). Cost = hire cost, Max = pool cap, Init = starting pool, Exp = starting experience.

Total: **5** distinct mercenary units across **52** pools.

| Unit | Class | Cost | Max / Init | Exp | Crusade only | In EDU `ownership`? | Pools (regions) |
|---|---|---|---|---|---|---|---|
| Earls | cavalry/heavy | 1600 | 1 / 0 | 1 |  | yes | Arabia_East, Persia2_East, Persia_East |
| Dale Cavalry | cavalry/light | 655 | 1 / 0 | 1 |  | yes | Anatolia_East, Anatolia_Northmen_East, Armenia_East, Steppes2_East, Steppes2_EastEU, Steppes2_Northmen_EastEU, Steppes3_East, Steppes_EastEU, Steppes_Northmen_EastEU |
| Hillmen | infantry/spearmen | 320-385 | 3 / 2 | 0-2 |  | no | Burgundy, France, France_Elven, Netherlands, Netherlands_Other, North_Africa, North_Africa_Dwarven, Northern_Germany, Northern_Germany_Numenor, Northern_Italy, Northern_Italy_Other, Poland_EastEU, Prussia_EastEU, Prussia_Northmen_EastEU, Pyrenaes, Pyrenaes_Other, Russia_EastEU, Russia_Northmen_EastEU, Scandinavia, Scandinavia_Dwarven, Scandinavia_Dwarven_EastEU, Scandinavia_EastEU, Sicily, Sicily_East, Sicily_Other, Southern_Germany, Southern_Germany_Other, Spain, Spain_Elven |
| Rhudaur Pikemen | infantry/spearmen | 835-985 | 1 / 0 | 1-3 |  | no | Burgundy, Netherlands, Netherlands_Other, Northern_Germany, Northern_Germany_Numenor, Poland_EastEU, Prussia_EastEU, Prussia_Northmen_EastEU, Southern_Germany, Southern_Germany_Other, West Balkans, West Balkans_Dwarven_EastEU, West Balkans_East, West Balkans_EastEU |
| Mercenary Galley | ship/light | 1000 | 1-2 / 1 | 0-1 |  | no | England_Wales, England_Wales_Other, France, France_Elven, Ireland, Netherlands, Netherlands_Other, Northern_Germany, Northern_Germany_Numenor, Norway, Norway_Other, Poland_EastEU, Prussia_EastEU, Prussia_Northmen_EastEU, Russia_EastEU, Russia_Northmen_EastEU, Scandinavia, Scandinavia_Dwarven, Scandinavia_Dwarven_EastEU, Scandinavia_EastEU, Scotland, Scotland_Elven |

