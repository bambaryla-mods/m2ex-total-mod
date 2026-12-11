# Clans of Lacon-Um

Faction slot: `norway` | Religion: `dwarves`

Source: `data/export_descr_buildings.txt` (every `recruit_pool` line naming this faction), `data/world/maps/campaign/imperial_campaign/descr_mercenaries.txt`. Escalation turns from `descr_events.txt`.

## Part 1 - Regular recruitment by escalation tier

A unit is listed once, at the **earliest** tier where any building line allows it. "Where" is `building:level`, with the extra condition (region religion share / hidden resource) after the `|` if the line has one. Later sources of the same unit are in the last column. Lines with a max stack below 1 (placeholders that never produce a unit) are ignored.

Total: **16** distinct units.

### Tier 0 - from the start (no event needed) - 5 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Beorning Axemen | infantry/light | barracks:town_watch \| dwarves ≥20%<br>castle_barracks:mustering_hall \| dwarves ≥20% | T3, T5, T8, T11 |
| Khazad Sentries | infantry/light | barracks:town_watch \| dwarves ≥20%<br>castle_barracks:mustering_hall \| dwarves ≥20% | T3, T5, T8, T11 |
| Khazad Volunteers | infantry/light | barracks:town_watch \| dwarves ≥20%<br>castle_barracks:mustering_hall \| dwarves ≥20% | T3, T5, T8, T11 |
| Hithaeglir Beast Hunters | infantry/missile | missiles:bowyer \| dwarves ≥35% | T2, T7 |
| Ferry | ship/light | castle_port:c_port<br>port:port | T4, T12, T17 |

### Tier 2 - ESC_WATCHFIRES (turn 40, "Watchfires on the Border") - 2 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Khazad-dûm Reclaimers | infantry/heavy | missiles:practice_range \| dwarves ≥65% | T7, T12 |
| Sindar Sentinels | infantry/missile | missiles:practice_range \| dwarves ≥65% | T7, T12 |

### Tier 3 - ESC_ANGMAR (turn 55, "Shadows in the East") - 1 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Éothéod Horsemen | cavalry/missile | equestrian:knights_stables \| northmen ≥35% | T7, T10 |

### Tier 5 - ESC_MORDOR (turn 85, "Fires in the North-West") - 6 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| First Legion | infantry/heavy | barracks:city_watch \| dwarves ≥65%<br>castle_barracks:drill_square \| dwarves ≥65% | T8, T11 |
| Hammers of Gundabad | infantry/heavy | barracks:city_watch \| dwarves ≥80%<br>castle_barracks:drill_square \| dwarves ≥80% | T8, T11, T18 |
| Khazad-dûm Guardians | infantry/heavy | barracks:city_watch \| dwarves ≥65%<br>castle_barracks:drill_square \| dwarves ≥65% | T8, T11 |
| Legion Deeping Guard | infantry/spearmen | barracks:city_watch \| dwarves ≥35%<br>castle_barracks:drill_square \| dwarves ≥35% | T8, T11 |
| Legion Hammerguard | infantry/spearmen | barracks:city_watch \| dwarves ≥35%<br>castle_barracks:drill_square \| dwarves ≥35% | T8, T11 |
| Legion Shieldguard | infantry/spearmen | barracks:city_watch \| dwarves ≥35%<br>castle_barracks:drill_square \| dwarves ≥35% | T8, T11 |

### Tier 11 - ESC_GOBLINS (turn 175, "Goblin March Westward") - 2 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Balin's Guard | infantry/heavy | barracks:militia_barracks \| dwarves ≥80% | T18 |
| Zenith Guard | infantry/heavy | barracks:militia_barracks \| dwarves ≥80% | T18 |

## Part 2 - Mercenaries (descr_mercenaries.txt)

Eligibility rule used: a unit line with `religions { ... }` is hireable by factions of those religions only; a line with no religions clause is open to everyone. This faction's religion is `dwarves`. `crusading` = only while a crusade/jihad is active (as flagged in the file). Cost = hire cost, Max = pool cap, Init = starting pool, Exp = starting experience.

Total: **2** distinct mercenary units across **31** pools.

| Unit | Class | Cost | Max / Init | Exp | Crusade only | In EDU `ownership`? | Pools (regions) |
|---|---|---|---|---|---|---|---|
| Dale Cavalry | cavalry/light | 655 | 1 / 0 | 1 |  | no | Anatolia_East, Anatolia_Northmen_East, Armenia_East, Steppes2_East, Steppes2_EastEU, Steppes2_Northmen_EastEU, Steppes3_East, Steppes_EastEU, Steppes_Northmen_EastEU |
| Mercenary Galley | ship/light | 1000 | 1-2 / 1 | 0-1 |  | no | England_Wales, England_Wales_Other, France, France_Elven, Ireland, Netherlands, Netherlands_Other, Northern_Germany, Northern_Germany_Numenor, Norway, Norway_Other, Poland_EastEU, Prussia_EastEU, Prussia_Northmen_EastEU, Russia_EastEU, Russia_Northmen_EastEU, Scandinavia, Scandinavia_Dwarven, Scandinavia_Dwarven_EastEU, Scandinavia_EastEU, Scotland, Scotland_Elven |

