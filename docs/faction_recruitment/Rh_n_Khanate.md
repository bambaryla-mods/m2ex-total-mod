# Rhûn Khanate

Faction slot: `venice` | Religion: `rhun`

Source: `data/export_descr_buildings.txt` (every `recruit_pool` line naming this faction), `data/world/maps/campaign/imperial_campaign/descr_mercenaries.txt`. Escalation turns from `descr_events.txt`.

## Part 1 - Regular recruitment by escalation tier

A unit is listed once, at the **earliest** tier where any building line allows it. "Where" is `building:level`, with the extra condition (region religion share / hidden resource) after the `|` if the line has one. Later sources of the same unit are in the last column. Lines with a max stack below 1 (placeholders that never produce a unit) are ignored.

Total: **21** distinct units.

### Tier 0 - from the start (no event needed) - 6 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Variag Raiders | cavalry/missile | equestrian:stables \| rhun ≥35% | T3, T7, T10 |
| Balchoth Tribesmen | infantry/missile | barracks:town_watch \| rhun ≥20%<br>castle_barracks:mustering_hall \| rhun ≥20% | T3, T5, T8, T11 |
| Clan Hunters | infantry/missile | missiles:bowyer \| rhun ≥20% | T2, T7 |
| Lôke-Thûl Rim | infantry/missile | castle_siege:c_ballista_range \| rhun ≥65%<br>siege:ballista_range \| rhun ≥65% | T6, T10 |
| Ballista | siege/missile | castle_siege:c_ballista_range<br>siege:ballista_range | T6, T10 |
| Catapult | siege/missile | cannon:gunsmith<br>castle_cannon:c_gunsmith | T6, T9, T10, T13 |

### Tier 2 - ESC_WATCHFIRES (turn 40, "Watchfires on the Border") - 3 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Dismounted Variags | infantry/missile | missiles:practice_range \| rhun ≥35% | T7 |
| Lôke-Tudnas Rim | infantry/missile | missiles:practice_range \| rhun ≥65% | T7, T12 |
| Clan Crossbowmen | infantry/skirmish | missiles:practice_range \| rhun ≥20% | T7 |

### Tier 3 - ESC_ANGMAR (turn 55, "Shadows in the East") - 3 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Easterling Cavalry | cavalry/heavy | equestrian:knights_stables \| rhun ≥65% | T7, T10, T14 |
| Horse Guard | cavalry/heavy | equestrian:knights_stables \| rhun ≥35% | T7, T10 |
| Clansmen | infantry/light | barracks:town_guard \| rhun ≥20%<br>castle_barracks:garrison_quarters \| rhun ≥20% | T5, T8, T11 |

### Tier 5 - ESC_MORDOR (turn 85, "Fires in the North-West") - 3 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Clan Guard | infantry/heavy | barracks:city_watch \| rhun ≥35%<br>castle_barracks:drill_square \| rhun ≥35% | T8, T11 |
| Clan Warriors | infantry/heavy | barracks:city_watch \| rhun ≥35%<br>castle_barracks:drill_square \| rhun ≥35% | T8, T11 |
| Lôke-Hash Rim | infantry/heavy | barracks:city_watch \| rhun ≥65%<br>castle_barracks:drill_square \| rhun ≥65% | T8, T11, T18 |

### Tier 7 - ESC_SVARTA (turn 115, "Old Grudges, New Wars") - 2 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Lôke-Innas Rim | cavalry/heavy | equestrian:barons_stables \| rhun ≥65% | T10, T14 |
| Lôke-Nar Rim | infantry/missile | missiles:archery_range \| rhun ≥50% |  |

### Tier 8 - ESC_LEVIES (turn 130, "Levies Called Up") - 4 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Lôke-Flag Rim | infantry/heavy | barracks:militia_drill_square \| rhun ≥65%<br>castle_barracks:barracks \| rhun ≥65% | T11, T18 |
| Lôke-Lar Rim | infantry/heavy | barracks:militia_drill_square \| rhun ≥65%<br>castle_barracks:barracks \| rhun ≥65% | T11, T18 |
| Lôke-Shah Rim | infantry/heavy | barracks:militia_drill_square \| rhun ≥65%<br>castle_barracks:barracks \| rhun ≥65% | T11, T18 |
| Lôke-Gamp Rim | infantry/spearmen | barracks:militia_drill_square \| rhun ≥65%<br>castle_barracks:barracks \| rhun ≥65% | T11, T18 |

## Part 2 - Mercenaries (descr_mercenaries.txt)

Eligibility rule used: a unit line with `religions { ... }` is hireable by factions of those religions only; a line with no religions clause is open to everyone. This faction's religion is `rhun`. `crusading` = only while a crusade/jihad is active (as flagged in the file). Cost = hire cost, Max = pool cap, Init = starting pool, Exp = starting experience.

Total: **4** distinct mercenary units across **48** pools.

| Unit | Class | Cost | Max / Init | Exp | Crusade only | In EDU `ownership`? | Pools (regions) |
|---|---|---|---|---|---|---|---|
| Clan Guard | infantry/heavy | 420-530 | 2-3 / 1-2 | 0-2 |  | yes | Anatolia_East, Anatolia_Northmen_East, Arabia_East, Armenia_East, Burgundy, Egypt_East, France, France_Elven, Northern_Italy, Northern_Italy_Other, Southern_Germany, Southern_Germany_Other, Switzerland |
| Clan Warriors | infantry/heavy | 550 | 2 / 1 | 0 |  | yes | Northern_Germany, Northern_Germany_Numenor, Southern_Germany, Southern_Germany_Other, West Balkans, West Balkans_East |
| Clan Crossbowmen | infantry/skirmish | 175-245 | 4 / 2 | 0-2 |  | yes | East Balkans_East, East_Greece_Dwarven_East, East_Greece_East, England_Wales, England_Wales_Other, France, France_Elven, Ireland, Netherlands, Netherlands_Other, Northern_Germany, Northern_Germany_Numenor, Northern_Italy, Northern_Italy_Other, Norway, Norway_Other, Pyrenaes, Pyrenaes_Other, Sardinia, Scandinavia, Scandinavia_Dwarven, Scotland, Scotland_Elven, Sicily, Sicily_East, Sicily_Other, Southern_Germany, Southern_Germany_Other, Spain, Spain_Elven, West Balkans, West Balkans_East, West_Greece_East, West_Greece_Other_East |
| Mercenary Galley | ship/light | 1000 | 1-2 / 1 | 0-1 |  | no | England_Wales, England_Wales_Other, France, France_Elven, Ireland, Netherlands, Netherlands_Other, Northern_Germany, Northern_Germany_Numenor, Norway, Norway_Other, Poland_EastEU, Prussia_EastEU, Prussia_Northmen_EastEU, Russia_EastEU, Russia_Northmen_EastEU, Scandinavia, Scandinavia_Dwarven, Scandinavia_Dwarven_EastEU, Scandinavia_EastEU, Scotland, Scotland_Elven |

