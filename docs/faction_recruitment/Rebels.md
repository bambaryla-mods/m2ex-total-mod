# Rebels

Faction slot: `slave` | Religion: `heretic`

Source: `data/export_descr_buildings.txt` (every `recruit_pool` line naming this faction), `data/world/maps/campaign/imperial_campaign/descr_mercenaries.txt`. Escalation turns from `descr_events.txt`.

## Part 1 - Regular recruitment by escalation tier

A unit is listed once, at the **earliest** tier where any building line allows it. "Where" is `building:level`, with the extra condition (region religion share / hidden resource) after the `|` if the line has one. Later sources of the same unit are in the last column. Lines with a max stack below 1 (placeholders that never produce a unit) are ignored.

Total: **18** distinct units.

### Tier 0 - from the start (no event needed) - 3 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Rhudaur Scouts | cavalry/light | equestrian:stables \| hungary | T3, T7, T10, T14 |
| The Dead Mounted Axes of the Great Evil | cavalry/light | equestrian:stables \| aragon<br>equestrian:stables \| denmark<br>equestrian:stables \| egypt<br>equestrian:stables \| england<br>+2 more | T3, T7, T10, T12, T14 |
| Mounted Maniple | cavalry/missile | equestrian:stables \| kievan_rus<br>equestrian:stables \| prussia<br>equestrian:stables \| russia | T3, T7, T10, T14 |

### Tier 2 - ESC_WATCHFIRES (turn 40, "Watchfires on the Border") - 5 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Ithilien Rangers | infantry/missile | missiles:practice_range \| england | T7, T12 |
| Ranger Volunteers | infantry/missile | missiles:practice_range \| byzantium | T7, T12 |
| Balchoth Tribesmen | infantry/skirmish | missiles:practice_range \| denmark<br>missiles:practice_range \| hungary<br>missiles:practice_range \| lithuania<br>missiles:practice_range \| norway<br>+1 more | T3, T5, T7, T8, T11, T12 |
| Rhovanion Hunters | infantry/skirmish | missiles:practice_range \| moors<br>missiles:practice_range \| sicily | T7, T12 |
| Snaga Skirmishers | infantry/skirmish | missiles:practice_range \| moors<br>missiles:practice_range \| scotland | T3, T5, T7, T8, T11, T12 |

### Tier 3 - ESC_ANGMAR (turn 55, "Shadows in the East") - 6 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Beornings | infantry/heavy | castle_barracks:garrison_quarters \| prussia | T5, T8, T11 |
| Corsairs | infantry/light | castle_barracks:garrison_quarters \| denmark<br>castle_barracks:garrison_quarters \| egypt<br>castle_barracks:garrison_quarters \| moors<br>castle_barracks:garrison_quarters \| norway | T5, T8, T11 |
| Dunlending Veterans | infantry/light | castle_barracks:garrison_quarters \| hungary<br>castle_barracks:garrison_quarters \| lithuania | T5, T8, T11 |
| Freelancers | infantry/light | castle_barracks:garrison_quarters \| scotland | T5, T8, T11 |
| The Dead Swords of the Great Evil | infantry/light | castle_barracks:garrison_quarters \| poland<br>castle_barracks:garrison_quarters \| russia | T5, T8, T11 |
| The Dead Spears of the Great Evil | infantry/spearmen | castle_barracks:garrison_quarters \| poland<br>castle_barracks:garrison_quarters \| russia | T5, T8, T11 |

### Tier 4 - ESC_SCOUTS (turn 70, "Scouts Return With Grim News") - 1 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Palarran | ship/light | castle_port:c_shipwright<br>port:shipwright | T12, T17 |

### Tier 5 - ESC_MORDOR (turn 85, "Fires in the North-West") - 2 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Peasants | infantry/light | taverns:tavern \| hungary | T11, T15 |
| Southron Warband | infantry/spearmen | castle_barracks:drill_square \| scotland | T8, T11 |

### Tier 7 - ESC_SVARTA (turn 115, "Old Grudges, New Wars") - 1 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Rhovanion Rider | cavalry/light | equestrian:barons_stables \| moors | T10, T14 |

## Part 2 - Mercenaries (descr_mercenaries.txt)

Eligibility rule used: a unit line with `religions { ... }` is hireable by factions of those religions only; a line with no religions clause is open to everyone. This faction's religion is `heretic`. `crusading` = only while a crusade/jihad is active (as flagged in the file). Cost = hire cost, Max = pool cap, Init = starting pool, Exp = starting experience.

Total: **1** distinct mercenary units across **22** pools.

| Unit | Class | Cost | Max / Init | Exp | Crusade only | In EDU `ownership`? | Pools (regions) |
|---|---|---|---|---|---|---|---|
| Mercenary Galley | ship/light | 1000 | 1-2 / 1 | 0-1 |  | yes | England_Wales, England_Wales_Other, France, France_Elven, Ireland, Netherlands, Netherlands_Other, Northern_Germany, Northern_Germany_Numenor, Norway, Norway_Other, Poland_EastEU, Prussia_EastEU, Prussia_Northmen_EastEU, Russia_EastEU, Russia_Northmen_EastEU, Scandinavia, Scandinavia_Dwarven, Scandinavia_Dwarven_EastEU, Scandinavia_EastEU, Scotland, Scotland_Elven |

