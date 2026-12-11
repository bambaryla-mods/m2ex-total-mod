# Svartalfar

Faction slot: `svarta` | Religion: `dwarves`

Source: `data/export_descr_buildings.txt` (every `recruit_pool` line naming this faction), `data/world/maps/campaign/imperial_campaign/descr_mercenaries.txt`. Escalation turns from `descr_events.txt`.

## Part 1 - Regular recruitment by escalation tier

A unit is listed once, at the **earliest** tier where any building line allows it. "Where" is `building:level`, with the extra condition (region religion share / hidden resource) after the `|` if the line has one. Later sources of the same unit are in the last column. Lines with a max stack below 1 (placeholders that never produce a unit) are ignored.

Total: **24** distinct units.

### Tier 0 - from the start (no event needed) - 19 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Svartalf Axe Rangers | infantry/heavy | missiles:bowyer \| dwarves ≥35% | T2, T7 |
| Svartalf Axemen | infantry/heavy | barracks:town_watch \| dwarves ≥20%<br>castle_barracks:mustering_hall \| dwarves ≥20% | T3, T5, T8, T11 |
| Svartalf Ironbreakers | infantry/heavy | missiles:bowyer \| dwarves ≥35% | T2, T7 |
| Svartalf Miners | infantry/heavy | missiles:bowyer \| dwarves ≥35% | T2, T7 |
| Svartalf Norse Warriors | infantry/heavy | barracks:town_watch \| dwarves ≥20%<br>castle_barracks:mustering_hall \| dwarves ≥20% | T3, T5, T8, T11 |
| Svartalf Warriors | infantry/heavy | barracks:town_watch \| dwarves ≥20%<br>castle_barracks:mustering_hall \| dwarves ≥20% | T3, T5, T8, T11 |
| Svartalf Slayer Pirates | infantry/light | missiles:bowyer \| dwarves ≥35% | T2, T7 |
| Svartalf Troll Slayers | infantry/light | barracks:town_watch \| dwarves ≥20%<br>castle_barracks:mustering_hall \| dwarves ≥20% | T3, T5, T8, T11 |
| Svartalf Irondrakes | infantry/missile | missiles:bowyer \| dwarves ≥35% | T2, T7 |
| Svartalf Norse Quarrellers | infantry/missile | missiles:bowyer \| dwarves ≥35% | T2, T7 |
| Svartalf Quarrellers | infantry/missile | missiles:bowyer \| dwarves ≥35% | T2, T7 |
| Svartalf Rangers | infantry/missile | missiles:bowyer \| dwarves ≥35% | T2, T7 |
| Svartalf Thunderers | infantry/missile | missiles:bowyer \| dwarves ≥35% | T2, T7 |
| Svartalf Torpedoes | infantry/missile | missiles:bowyer \| dwarves ≥35% | T2, T7 |
| Svartalf Bolt Thrower | siege/missile | castle_siege:c_ballista_range<br>siege:ballista_range | T6, T10 |
| Svartalf Cannon | siege/missile | burgher_nation:burgher_school<br>cannon:gunsmith<br>castle_cannon:c_gunsmith<br>castle_siege:c_ballista_range<br>+1 more | T3, T6, T8, T9, T10, T13, T15 |
| Svartalf Flame Cannon | siege/missile | polish_nation:polish_school | T3, T8, T9, T13, T15 |
| Svartalf Grudge Thrower | siege/missile | cannon:gunsmith<br>castle_cannon:c_gunsmith | T6, T9, T10, T13 |
| Svartalf Organ Gun | siege/missile | polish_nation:polish_school | T3, T8, T9, T13, T15 |

### Tier 5 - ESC_MORDOR (turn 85, "Fires in the North-West") - 5 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Svartalf Hammerers | infantry/heavy | barracks:city_watch \| dwarves ≥35%<br>castle_barracks:drill_square \| dwarves ≥35% | T8, T11 |
| Svartalf Longbeard Axemen | infantry/heavy | barracks:city_watch \| dwarves ≥35%<br>castle_barracks:drill_square \| dwarves ≥35% | T8, T11 |
| Svartalf Longbeards | infantry/heavy | barracks:city_watch \| dwarves ≥35%<br>castle_barracks:drill_square \| dwarves ≥35% | T8, T11 |
| Svartalf Dragon Slayers | infantry/light | barracks:city_watch \| dwarves ≥35%<br>castle_barracks:drill_square \| dwarves ≥35% | T8, T11 |
| Svartalf Giant Slayers | infantry/light | barracks:city_watch \| dwarves ≥35%<br>castle_barracks:drill_square \| dwarves ≥35% | T8, T11 |

## Part 2 - Mercenaries (descr_mercenaries.txt)

Eligibility rule used: a unit line with `religions { ... }` is hireable by factions of those religions only; a line with no religions clause is open to everyone. This faction's religion is `dwarves`. `crusading` = only while a crusade/jihad is active (as flagged in the file). Cost = hire cost, Max = pool cap, Init = starting pool, Exp = starting experience.

Total: **2** distinct mercenary units across **31** pools.

| Unit | Class | Cost | Max / Init | Exp | Crusade only | In EDU `ownership`? | Pools (regions) |
|---|---|---|---|---|---|---|---|
| Dale Cavalry | cavalry/light | 655 | 1 / 0 | 1 |  | no | Anatolia_East, Anatolia_Northmen_East, Armenia_East, Steppes2_East, Steppes2_EastEU, Steppes2_Northmen_EastEU, Steppes3_East, Steppes_EastEU, Steppes_Northmen_EastEU |
| Mercenary Galley | ship/light | 1000 | 1-2 / 1 | 0-1 |  | no | England_Wales, England_Wales_Other, France, France_Elven, Ireland, Netherlands, Netherlands_Other, Northern_Germany, Northern_Germany_Numenor, Norway, Norway_Other, Poland_EastEU, Prussia_EastEU, Prussia_Northmen_EastEU, Russia_EastEU, Russia_Northmen_EastEU, Scandinavia, Scandinavia_Dwarven, Scandinavia_Dwarven_EastEU, Scandinavia_EastEU, Scotland, Scotland_Elven |

