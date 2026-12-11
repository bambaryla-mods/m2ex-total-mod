# Forest Hordes

Faction slot: `kievan_rus` | Religion: `beastmen`

Source: `data/export_descr_buildings.txt` (every `recruit_pool` line naming this faction), `data/world/maps/campaign/imperial_campaign/descr_mercenaries.txt`. Escalation turns from `descr_events.txt`.

## Part 1 - Regular recruitment by escalation tier

A unit is listed once, at the **earliest** tier where any building line allows it. "Where" is `building:level`, with the extra condition (region religion share / hidden resource) after the `|` if the line has one. Later sources of the same unit are in the last column. Lines with a max stack below 1 (placeholders that never produce a unit) are ignored.

Total: **8** distinct units.

### Tier 0 - from the start (no event needed) - 2 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Centigors | cavalry/light | equestrian:stables \| northmen ≥20% | T3, T7, T10 |
| Goatmen Spearmen Herd | infantry/spearmen | barracks:town_watch \| northmen ≥20%<br>castle_barracks:mustering_hall \| northmen ≥20% | T3, T5, T8, T11 |

### Tier 2 - ESC_WATCHFIRES (turn 40, "Watchfires on the Border") - 1 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Goatmen Raiders | infantry/missile | missiles:practice_range \| northmen ≥20% | T7 |

### Tier 3 - ESC_ANGMAR (turn 55, "Shadows in the East") - 4 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Goat Berserker Herd | infantry/heavy | barracks:town_guard \| northmen ≥20%<br>castle_barracks:garrison_quarters \| northmen ≥20% | T5, T8, T11 |
| Goat Raider Herd | infantry/light | barracks:town_guard \| northmen ≥20%<br>castle_barracks:garrison_quarters \| northmen ≥20% | T5, T8, T11 |
| Goat Raider Herd with Shields | infantry/light | barracks:town_guard \| northmen ≥20%<br>castle_barracks:garrison_quarters \| northmen ≥20% | T5, T8, T11 |
| Goatmen Herd | infantry/light | barracks:town_guard \| northmen ≥20%<br>castle_barracks:garrison_quarters \| northmen ≥20% | T5, T8, T11 |

### Tier 7 - ESC_SVARTA (turn 115, "Old Grudges, New Wars") - 1 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Centigor Raiders | cavalry/skirmish | equestrian:barons_stables \| northmen ≥50% | T10 |

## Part 2 - Mercenaries (descr_mercenaries.txt)

Eligibility rule used: a unit line with `religions { ... }` is hireable by factions of those religions only; a line with no religions clause is open to everyone. This faction's religion is `beastmen`. `crusading` = only while a crusade/jihad is active (as flagged in the file). Cost = hire cost, Max = pool cap, Init = starting pool, Exp = starting experience.

Total: **1** distinct mercenary units across **22** pools.

| Unit | Class | Cost | Max / Init | Exp | Crusade only | In EDU `ownership`? | Pools (regions) |
|---|---|---|---|---|---|---|---|
| Mercenary Galley | ship/light | 1000 | 1-2 / 1 | 0-1 |  | no | England_Wales, England_Wales_Other, France, France_Elven, Ireland, Netherlands, Netherlands_Other, Northern_Germany, Northern_Germany_Numenor, Norway, Norway_Other, Poland_EastEU, Prussia_EastEU, Prussia_Northmen_EastEU, Russia_EastEU, Russia_Northmen_EastEU, Scandinavia, Scandinavia_Dwarven, Scandinavia_Dwarven_EastEU, Scandinavia_EastEU, Scotland, Scotland_Elven |

