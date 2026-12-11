# Europa Individa

Faction slot: `lithuania` | Religion: `european`

Source: `data/export_descr_buildings.txt` (every `recruit_pool` line naming this faction), `data/world/maps/campaign/imperial_campaign/descr_mercenaries.txt`. Escalation turns from `descr_events.txt`.

## Part 1 - Regular recruitment by escalation tier

A unit is listed once, at the **earliest** tier where any building line allows it. "Where" is `building:level`, with the extra condition (region religion share / hidden resource) after the `|` if the line has one. Later sources of the same unit are in the last column. Lines with a max stack below 1 (placeholders that never produce a unit) are ignored.

Total: **27** distinct units.

### Tier 0 - from the start (no event needed) - 7 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| European Mailed Knights | cavalry/heavy | equestrian:stables \| european ≥50% | T3, T7, T10 |
| European Arquebusiers | infantry/skirmish | missiles:bowyer \| european ≥35% | T2, T7 |
| European Crossbowmen | infantry/skirmish | missiles:bowyer \| european ≥20% | T2, T7 |
| European Levy Archers | infantry/skirmish | missiles:bowyer \| european ≥20% | T2, T7 |
| European Pavise Crossbowmen | infantry/skirmish | missiles:bowyer \| european ≥35% | T2, T7 |
| Ballista | siege/missile | castle_siege:c_ballista_range<br>siege:ballista_range | T6, T10 |
| Trebuchet | siege/missile | cannon:gunsmith<br>castle_cannon:c_gunsmith | T6, T9, T10, T13 |

### Tier 2 - ESC_WATCHFIRES (turn 40, "Watchfires on the Border") - 3 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| European Archers | infantry/missile | missiles:practice_range \| european ≥35% | T7 |
| European Longbowmen | infantry/missile | missiles:practice_range \| european ≥35% | T7 |
| European Late Arquebusiers | infantry/skirmish | missiles:practice_range \| european ≥35% | T7 |

### Tier 3 - ESC_ANGMAR (turn 55, "Shadows in the East") - 9 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| European Cavalry Retainers | cavalry/heavy | equestrian:knights_stables \| european ≥35% | T7, T10 |
| European Mounted Sergeants | cavalry/light | equestrian:knights_stables \| european ≥35% | T7, T10 |
| European Horse Archers | cavalry/missile | equestrian:knights_stables \| european ≥35% | T7, T10 |
| European Mounted Arquebusiers | cavalry/skirmish | equestrian:knights_stables \| european ≥35% | T7, T10 |
| European Mounted Crossbowmen | cavalry/skirmish | equestrian:knights_stables \| european ≥35% | T7, T10 |
| European Axemen | infantry/heavy | barracks:town_guard \| european ≥35%<br>castle_barracks:garrison_quarters \| european ≥35% | T5, T8, T11 |
| European Halberdiers | infantry/heavy | barracks:town_guard \| european ≥35%<br>castle_barracks:garrison_quarters \| european ≥35% | T5, T8, T11 |
| European Men-at-Arms | infantry/heavy | barracks:town_guard \| european ≥35%<br>castle_barracks:garrison_quarters \| european ≥35% | T5, T8, T11 |
| European Two-Handed Swordsmen | infantry/heavy | barracks:town_guard \| european ≥35%<br>castle_barracks:garrison_quarters \| european ≥35% | T5, T8, T11 |

### Tier 5 - ESC_MORDOR (turn 85, "Fires in the North-West") - 6 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| European Dismounted Knights | infantry/heavy | barracks:city_watch \| european ≥50%<br>castle_barracks:drill_square \| european ≥50% | T8, T11 |
| European Foot Knights | infantry/heavy | barracks:city_watch \| european ≥50%<br>castle_barracks:drill_square \| european ≥50% | T8, T11 |
| European Sword Militia | infantry/light | barracks:city_watch \| european ≥35%<br>castle_barracks:drill_square \| european ≥35% | T8, T11 |
| European Pikemen | infantry/spearmen | barracks:city_watch \| european ≥35%<br>castle_barracks:drill_square \| european ≥35% | T8, T11 |
| European Spear Militia | infantry/spearmen | barracks:city_watch \| european ≥20%<br>castle_barracks:drill_square \| european ≥20% | T8, T11 |
| European Spearmen | infantry/spearmen | barracks:city_watch \| european ≥35%<br>castle_barracks:drill_square \| european ≥35% | T8, T11 |

### Tier 6 - ESC_GARRISONS (turn 100, "Garrisons Doubled") - 1 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Catapult | siege/missile | cannon:cannon_maker<br>castle_cannon:c_cannon_maker<br>castle_siege:c_catapult_range<br>siege:catapult_range | T9, T10, T13 |

### Tier 8 - ESC_LEVIES (turn 130, "Levies Called Up") - 1 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| European Landsknecht Pikemen | infantry/spearmen | barracks:militia_drill_square \| european ≥50% | T11 |

## Part 2 - Mercenaries (descr_mercenaries.txt)

Eligibility rule used: a unit line with `religions { ... }` is hireable by factions of those religions only; a line with no religions clause is open to everyone. This faction's religion is `european`. `crusading` = only while a crusade/jihad is active (as flagged in the file). Cost = hire cost, Max = pool cap, Init = starting pool, Exp = starting experience.

Total: **2** distinct mercenary units across **24** pools.

| Unit | Class | Cost | Max / Init | Exp | Crusade only | In EDU `ownership`? | Pools (regions) |
|---|---|---|---|---|---|---|---|
| Mercenary Galley | ship/light | 1000 | 1-2 / 1 | 0-1 |  | no | England_Wales, England_Wales_Other, France, France_Elven, Ireland, Netherlands, Netherlands_Other, Northern_Germany, Northern_Germany_Numenor, Norway, Norway_Other, Poland_EastEU, Prussia_EastEU, Prussia_Northmen_EastEU, Russia_EastEU, Russia_Northmen_EastEU, Scandinavia, Scandinavia_Dwarven, Scandinavia_Dwarven_EastEU, Scandinavia_EastEU, Scotland, Scotland_Elven |
| Ballista | siege/missile | 450 | 2 / 1 | 0 |  | yes | England_Wales, England_Wales_Other, France, France_Elven, Ireland, Netherlands, Netherlands_Other, Norway, Norway_Other, Russia_EastEU, Russia_Northmen_EastEU, Scandinavia, Scandinavia_Dwarven, Scandinavia_Dwarven_EastEU, Scandinavia_EastEU, Scotland, Scotland_Elven, Southern_Germany, Southern_Germany_Other |

