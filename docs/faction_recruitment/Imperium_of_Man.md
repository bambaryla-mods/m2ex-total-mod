# Imperium of Man

Faction slot: `jerusalem` | Religion: `imperial`

Source: `data/export_descr_buildings.txt` (every `recruit_pool` line naming this faction), `data/world/maps/campaign/imperial_campaign/descr_mercenaries.txt`. Escalation turns from `descr_events.txt`.

## Part 1 - Regular recruitment by escalation tier

A unit is listed once, at the **earliest** tier where any building line allows it. "Where" is `building:level`, with the extra condition (region religion share / hidden resource) after the `|` if the line has one. Later sources of the same unit are in the last column. Lines with a max stack below 1 (placeholders that never produce a unit) are ignored.

Total: **16** distinct units.

### Tier 0 - from the start (no event needed) - 7 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Imperial Outriders | cavalry/missile | equestrian:stables \| imperial ≥35% | T3, T7, T10 |
| Imperial Archers | infantry/missile | missiles:bowyer \| imperial ≥35% | T2, T7 |
| Imperial Crossbowmen | infantry/missile | missiles:bowyer \| imperial ≥35% | T2, T7 |
| Imperial Handgunners | infantry/missile | missiles:bowyer \| imperial ≥35% | T2, T7 |
| Imperial Ironsides | infantry/missile | missiles:bowyer \| imperial ≥35% | T2, T7 |
| Imperial Cannon | siege/missile | burgher_nation:burgher_school<br>cannon:gunsmith<br>castle_cannon:c_gunsmith<br>castle_siege:c_ballista_range<br>+1 more | T3, T6, T8, T9, T10, T13, T15 |
| Imperial Mortar | siege/missile | polish_nation:polish_school | T3, T8, T9, T13, T15 |

### Tier 3 - ESC_ANGMAR (turn 55, "Shadows in the East") - 3 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Imperial Mounted Swordsmen | cavalry/light | equestrian:knights_stables \| imperial ≥35% | T7, T10 |
| Imperial Pistoliers | cavalry/missile | equestrian:knights_stables \| imperial ≥35% | T7, T10 |
| Imperial Greatswords | infantry/heavy | barracks:town_guard \| imperial ≥35%<br>castle_barracks:garrison_quarters \| imperial ≥35% | T5, T8, T11 |

### Tier 5 - ESC_MORDOR (turn 85, "Fires in the North-West") - 1 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Imperial Spearmen | infantry/spearmen | barracks:city_watch \| imperial ≥35%<br>castle_barracks:drill_square \| imperial ≥35% | T8, T11 |

### Tier 8 - ESC_LEVIES (turn 130, "Levies Called Up") - 5 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Imperial Halberdiers | infantry/heavy | barracks:militia_drill_square \| imperial ≥20%<br>castle_barracks:barracks \| imperial ≥20% | T11 |
| Imperial Pikemen | infantry/heavy | barracks:militia_drill_square \| imperial ≥20%<br>castle_barracks:barracks \| imperial ≥20% | T11 |
| Imperial State Halberdiers | infantry/heavy | barracks:militia_drill_square \| imperial ≥20%<br>castle_barracks:barracks \| imperial ≥20% | T11 |
| Imperial Doublehanders | infantry/light | barracks:militia_drill_square \| imperial ≥20%<br>castle_barracks:barracks \| imperial ≥20% | T11 |
| Imperial Swordsmen | infantry/light | barracks:militia_drill_square \| imperial ≥20%<br>castle_barracks:barracks \| imperial ≥20% | T11 |

## Part 2 - Mercenaries (descr_mercenaries.txt)

Eligibility rule used: a unit line with `religions { ... }` is hireable by factions of those religions only; a line with no religions clause is open to everyone. This faction's religion is `imperial`. `crusading` = only while a crusade/jihad is active (as flagged in the file). Cost = hire cost, Max = pool cap, Init = starting pool, Exp = starting experience.

Total: **1** distinct mercenary units across **22** pools.

| Unit | Class | Cost | Max / Init | Exp | Crusade only | In EDU `ownership`? | Pools (regions) |
|---|---|---|---|---|---|---|---|
| Mercenary Galley | ship/light | 1000 | 1-2 / 1 | 0-1 |  | no | England_Wales, England_Wales_Other, France, France_Elven, Ireland, Netherlands, Netherlands_Other, Northern_Germany, Northern_Germany_Numenor, Norway, Norway_Other, Poland_EastEU, Prussia_EastEU, Prussia_Northmen_EastEU, Russia_EastEU, Russia_Northmen_EastEU, Scandinavia, Scandinavia_Dwarven, Scandinavia_Dwarven_EastEU, Scandinavia_EastEU, Scotland, Scotland_Elven |

