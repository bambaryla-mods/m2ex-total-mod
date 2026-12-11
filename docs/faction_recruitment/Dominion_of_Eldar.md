# Dominion of Eldar

> History note (2026-12-04): this document predates the terminology rename. Old ids used here: `noldor` = the Galadhrim (now `galadhrim`), `eregion` = the Noldor (now `noldor`), `papal_states` = Mordor (removed from the map, the slot is dormant), religions `catholic` / `orthodox` / `islam` / `pagan` = now `orcish` / `elvish` / `eneidain` / `southron`. Glossary: `docs/TECHNICAL_NOTES.md`.

Faction slot: `egypt` | Religion: `orthodox`

Source: `data/export_descr_buildings.txt` (every `recruit_pool` line naming this faction), `data/world/maps/campaign/imperial_campaign/descr_mercenaries.txt`. Escalation turns from `descr_events.txt`.

## Part 1 - Regular recruitment by escalation tier

A unit is listed once, at the **earliest** tier where any building line allows it. "Where" is `building:level`, with the extra condition (region religion share / hidden resource) after the `|` if the line has one. Later sources of the same unit are in the last column. Lines with a max stack below 1 (placeholders that never produce a unit) are ignored.

Total: **17** distinct units.

### Tier 0 - from the start (no event needed) - 6 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Nórëtirno Cavalry | cavalry/heavy | equestrian:stables \| orthodox ≥80% | T3, T7, T10, T14 |
| Light Swordsmen | infantry/light | barracks:town_watch \| orthodox ≥20%<br>castle_barracks:mustering_hall \| orthodox ≥20% | T3, T5, T8, T11 |
| Light Archers | infantry/missile | missiles:bowyer \| orthodox ≥20% | T2, T7 |
| Númerrámar | ship/light | castle_port:c_port<br>port:port | T4, T12 |
| Ballista | siege/missile | castle_siege:c_ballista_range<br>siege:ballista_range | T6, T10 |
| Catapult | siege/missile | cannon:gunsmith<br>castle_cannon:c_gunsmith | T6, T9, T10, T13 |

### Tier 2 - ESC_WATCHFIRES (turn 40, "Watchfires on the Border") - 1 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Nórëtirno Warriors | infantry/missile | missiles:practice_range \| orthodox ≥80% | T7, T12 |

### Tier 3 - ESC_ANGMAR (turn 55, "Shadows in the East") - 1 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Lindon Longspears | infantry/heavy | barracks:town_guard \| orthodox ≥20%<br>castle_barracks:garrison_quarters \| orthodox ≥20% | T5, T8, T11 |

### Tier 5 - ESC_MORDOR (turn 85, "Fires in the North-West") - 1 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Smiths of Eregion | infantry/heavy | castle_barracks:drill_square \| orthodox ≥50% | T8 |

### Tier 7 - ESC_SVARTA (turn 115, "Old Grudges, New Wars") - 3 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Eldar Lancers | cavalry/heavy | equestrian:barons_stables \| orthodox ≥80% | T10, T14 |
| Imladris Riders | cavalry/missile | equestrian:barons_stables \| orthodox ≥35% | T10 |
| Eldar Archers | infantry/missile | missiles:archery_range \| orthodox ≥65% |  |

### Tier 8 - ESC_LEVIES (turn 130, "Levies Called Up") - 5 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Eldar Shieldbearers | infantry/heavy | barracks:militia_drill_square \| orthodox ≥65%<br>castle_barracks:barracks \| orthodox ≥65% | T11 |
| Eldar Swordsmen | infantry/heavy | barracks:militia_drill_square \| orthodox ≥65%<br>castle_barracks:barracks \| orthodox ≥65% | T11, T18 |
| Nobles of Mithlond | infantry/heavy | barracks:militia_drill_square \| orthodox ≥35% | T11 |
| Eldar Spearmen | infantry/spearmen | barracks:militia_drill_square \| orthodox ≥65%<br>castle_barracks:barracks \| orthodox ≥65% | T11 |
| Noldor Guardians | infantry/spearmen | barracks:militia_drill_square \| orthodox ≥50% |  |

## Part 2 - Mercenaries (descr_mercenaries.txt)

Eligibility rule used: a unit line with `religions { ... }` is hireable by factions of those religions only; a line with no religions clause is open to everyone. This faction's religion is `orthodox`. `crusading` = only while a crusade/jihad is active (as flagged in the file). Cost = hire cost, Max = pool cap, Init = starting pool, Exp = starting experience.

Total: **2** distinct mercenary units across **22** pools.

| Unit | Class | Cost | Max / Init | Exp | Crusade only | In EDU `ownership`? | Pools (regions) |
|---|---|---|---|---|---|---|---|
| Erynnor Horsearchers | cavalry/missile | 290 | 3 / 2 | 1 |  | no | France, France_Elven |
| Mercenary Galley | ship/light | 1000 | 1-2 / 1 | 0-1 |  | no | England_Wales, England_Wales_Other, France, France_Elven, Ireland, Netherlands, Netherlands_Other, Northern_Germany, Northern_Germany_Numenor, Norway, Norway_Other, Poland_EastEU, Prussia_EastEU, Prussia_Northmen_EastEU, Russia_EastEU, Russia_Northmen_EastEU, Scandinavia, Scandinavia_Dwarven, Scandinavia_Dwarven_EastEU, Scandinavia_EastEU, Scotland, Scotland_Elven |

