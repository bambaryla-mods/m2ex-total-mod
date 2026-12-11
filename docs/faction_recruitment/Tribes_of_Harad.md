# Tribes of Harad

> History note (2026-12-04): this document predates the terminology rename. Old ids used here: `noldor` = the Galadhrim (now `galadhrim`), `eregion` = the Noldor (now `noldor`), `papal_states` = Mordor (removed from the map, the slot is dormant), religions `catholic` / `orthodox` / `islam` / `pagan` = now `orcish` / `elvish` / `eneidain` / `southron`. Glossary: `docs/TECHNICAL_NOTES.md`.

Faction slot: `spain` | Religion: `pagan`

Source: `data/export_descr_buildings.txt` (every `recruit_pool` line naming this faction), `data/world/maps/campaign/imperial_campaign/descr_mercenaries.txt`. Escalation turns from `descr_events.txt`.

## Part 1 - Regular recruitment by escalation tier

A unit is listed once, at the **earliest** tier where any building line allows it. "Where" is `building:level`, with the extra condition (region religion share / hidden resource) after the `|` if the line has one. Later sources of the same unit are in the last column. Lines with a max stack below 1 (placeholders that never produce a unit) are ignored.

Total: **20** distinct units.

### Tier 0 - from the start (no event needed) - 7 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Southron Lancers | cavalry/heavy | equestrian:stables \| pagan ≥35% | T3, T7, T10 |
| Haradrim Archers | infantry/missile | missiles:bowyer \| pagan ≥20% | T2, T7 |
| Southron Archers | infantry/missile | castle_barracks:mustering_hall \| pagan ≥20% | T3 |
| Haradrim Spearmen | infantry/spearmen | barracks:town_watch \| pagan ≥20%<br>castle_barracks:mustering_hall \| pagan ≥20% | T3, T5, T8, T11 |
| Warboat | ship/light | castle_port:c_port<br>port:port | T4, T12 |
| Ballista | siege/missile | castle_siege:c_ballista_range<br>siege:ballista_range | T6, T10 |
| Catapult | siege/missile | cannon:gunsmith<br>castle_cannon:c_gunsmith | T6, T9, T10, T13 |

### Tier 2 - ESC_WATCHFIRES (turn 40, "Watchfires on the Border") - 1 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Corsair Archers | infantry/missile | missiles:practice_range \| pagan ≥20% | T7 |

### Tier 3 - ESC_ANGMAR (turn 55, "Shadows in the East") - 3 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Haradrim Raiders | cavalry/missile | equestrian:knights_stables \| pagan ≥35% | T7, T10 |
| Corsairs | infantry/light | barracks:town_guard \| pagan ≥20%<br>castle_barracks:garrison_quarters \| pagan ≥20% | T5, T8, T11 |
| Southron Warband | infantry/spearmen | barracks:town_guard \| pagan ≥35%<br>castle_barracks:garrison_quarters \| pagan ≥35% | T5, T8, T11 |

### Tier 4 - ESC_SCOUTS (turn 70, "Scouts Return With Grim News") - 1 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Corsair Ship | ship/light | castle_port:c_shipwright<br>port:shipwright | T12 |

### Tier 5 - ESC_MORDOR (turn 85, "Fires in the North-West") - 1 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Troll-men of Harad | infantry/light | barracks:city_watch \| pagan ≥50%<br>castle_barracks:drill_square \| pagan ≥50% | T8, T11 |

### Tier 7 - ESC_SVARTA (turn 115, "Old Grudges, New Wars") - 2 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Serpent Guard | cavalry/heavy | equestrian:barons_stables \| pagan ≥80% | T10, T14 |
| Muhad Beastmasters | cavalry/skirmish | equestrian:barons_stables \| pagan ≥80% | T10, T14 |

### Tier 8 - ESC_LEVIES (turn 130, "Levies Called Up") - 3 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Dismounted Serpent Guard | infantry/heavy | barracks:militia_drill_square \| pagan ≥80%<br>castle_barracks:barracks \| pagan ≥80% | T11, T18 |
| Hasharii | infantry/light | barracks:militia_drill_square \| pagan ≥50%<br>castle_barracks:barracks \| pagan ≥50% | T11 |
| Southron Pikemen | infantry/spearmen | barracks:militia_drill_square \| pagan ≥35%<br>castle_barracks:barracks \| pagan ≥35% | T11 |

### Tier 12 - ESC_MACHINES (turn 190, "Machines of Destruction") - 1 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Muhad Tribesmen | infantry/skirmish | missiles:marksmans_range \| pagan ≥80% |  |

### Tier 14 - ESC_FORGES (turn 215, "Every Forge Burns") - 1 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Mûmakil | cavalry/heavy | equestrian:kings_stables \| pagan ≥80% |  |

## Part 2 - Mercenaries (descr_mercenaries.txt)

Eligibility rule used: a unit line with `religions { ... }` is hireable by factions of those religions only; a line with no religions clause is open to everyone. This faction's religion is `pagan`. `crusading` = only while a crusade/jihad is active (as flagged in the file). Cost = hire cost, Max = pool cap, Init = starting pool, Exp = starting experience.

Total: **2** distinct mercenary units across **50** pools.

| Unit | Class | Cost | Max / Init | Exp | Crusade only | In EDU `ownership`? | Pools (regions) |
|---|---|---|---|---|---|---|---|
| Corsair Ship | ship/light | 1040 | 1-2 / 0-1 | 0-1 |  | yes | Anatolia_East, Anatolia_Northmen_East, East Balkans_East, East_Greece_Dwarven_East, East_Greece_East, Egypt_East, Levant_East, North_Africa, North_Africa_Dwarven, North_East_Africa, North_East_Africa_East, North_East_Africa_Numenor, Northern_Italy, Northern_Italy_Other, Nubia_East, Persia_East, Pyrenaes, Pyrenaes_Other, Sardinia, Sicily, Sicily_East, Sicily_Other, Spain, Spain_Elven, West Balkans, West Balkans_East, West_Greece_East, West_Greece_Other_East |
| Mercenary Galley | ship/light | 1000 | 1-2 / 1 | 0-1 |  | no | England_Wales, England_Wales_Other, France, France_Elven, Ireland, Netherlands, Netherlands_Other, Northern_Germany, Northern_Germany_Numenor, Norway, Norway_Other, Poland_EastEU, Prussia_EastEU, Prussia_Northmen_EastEU, Russia_EastEU, Russia_Northmen_EastEU, Scandinavia, Scandinavia_Dwarven, Scandinavia_Dwarven_EastEU, Scandinavia_EastEU, Scotland, Scotland_Elven |

