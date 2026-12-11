# Confederacy of City-States of the Noldor

> History note (2026-12-04): this document predates the terminology rename. Old ids used here: `noldor` = the Galadhrim (now `galadhrim`), `eregion` = the Noldor (now `noldor`), `papal_states` = Mordor (removed from the map, the slot is dormant), religions `catholic` / `orthodox` / `islam` / `pagan` = now `orcish` / `elvish` / `eneidain` / `southron`. Glossary: `docs/TECHNICAL_NOTES.md`.

Faction slot: `denmark` | Religion: `orthodox`

Source: `data/export_descr_buildings.txt` (every `recruit_pool` line naming this faction), `data/world/maps/campaign/imperial_campaign/descr_mercenaries.txt`. Escalation turns from `descr_events.txt`.

## Part 1 - Regular recruitment by escalation tier

A unit is listed once, at the **earliest** tier where any building line allows it. "Where" is `building:level`, with the extra condition (region religion share / hidden resource) after the `|` if the line has one. Later sources of the same unit are in the last column. Lines with a max stack below 1 (placeholders that never produce a unit) are ignored.

Total: **5** distinct units.

### Tier 0 - from the start (no event needed) - 3 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Noldor Sentinels | infantry/light | barracks:town_watch \| orthodox ≥20%<br>castle_barracks:mustering_hall \| orthodox ≥20% | T3, T5, T8, T11 |
| Noldor Archers | infantry/missile | missiles:bowyer \| orthodox ≥20% | T2, T7 |
| Noldor Spearmen | infantry/spearmen | barracks:town_watch \| orthodox ≥20%<br>castle_barracks:mustering_hall \| orthodox ≥20% | T3, T5, T8, T11 |

### Tier 2 - ESC_WATCHFIRES (turn 40, "Watchfires on the Border") - 1 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Rangers of Lothlórien | infantry/missile | missiles:practice_range \| orthodox ≥20% | T7 |

### Tier 8 - ESC_LEVIES (turn 130, "Levies Called Up") - 1 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Galadhrim Swords | infantry/heavy | barracks:militia_drill_square \| orthodox ≥65%<br>castle_barracks:barracks \| orthodox ≥65% | T11, T18 |

## Part 2 - Mercenaries (descr_mercenaries.txt)

Eligibility rule used: a unit line with `religions { ... }` is hireable by factions of those religions only; a line with no religions clause is open to everyone. This faction's religion is `orthodox`. `crusading` = only while a crusade/jihad is active (as flagged in the file). Cost = hire cost, Max = pool cap, Init = starting pool, Exp = starting experience.

Total: **2** distinct mercenary units across **22** pools.

| Unit | Class | Cost | Max / Init | Exp | Crusade only | In EDU `ownership`? | Pools (regions) |
|---|---|---|---|---|---|---|---|
| Erynnor Horsearchers | cavalry/missile | 290 | 3 / 2 | 1 |  | no | France, France_Elven |
| Mercenary Galley | ship/light | 1000 | 1-2 / 1 | 0-1 |  | no | England_Wales, England_Wales_Other, France, France_Elven, Ireland, Netherlands, Netherlands_Other, Northern_Germany, Northern_Germany_Numenor, Norway, Norway_Other, Poland_EastEU, Prussia_EastEU, Prussia_Northmen_EastEU, Russia_EastEU, Russia_Northmen_EastEU, Scandinavia, Scandinavia_Dwarven, Scandinavia_Dwarven_EastEU, Scandinavia_EastEU, Scotland, Scotland_Elven |

