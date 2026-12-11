# SS6.3 feature designs (2026-11-19)

These are implementation designs for the backlog ideas, one file per idea set. As of 2026-11-19 the army, realm, evil taint, chronicle/story and scarred land sets are built (colonists excepted and dropped); war cycle is kept as a design only. Four files were revised on 2026-11-19 after the user's review (army, chronicle, evil taint, realm); idea 13 (wounded generals) was dropped. Each file covers the player-facing design, how this engine can do it (every API name checked against the generated M2EX docs), custom UI mockups, risks and in-game probes, build order and effort, a test plan, and open decisions for you.

| File | Ideas | Feasibility | Effort |
|---|---|---|---|
| [FEATURES_army.md](FEATURES_army.md) | 1 regiment honours, 12 volunteer terms (the 7 barracks units renamed "Volunteer ...", named `1. Hufiec "Gdańsk"`; from the first school on, after 4 turns they ask to go home: pay, force, or let them go to their town) | BUILT 2026-11-19 | done |
| [FEATURES_scarred_land.md](FEATURES_scarred_land.md) | 16 ruins, 31 colonists, 34 refugees, 35 veteran grants, 48 rebuilding | BUILT 2026-11-19 except 31 colonists (ruins = name only, rules all in script) | 31 left |
| [FEATURES_realm.md](FEATURES_realm.md) | 2 Sejm (the player raises a motion, regions vote by mood, the carrying school names its terms), 10 attrition in evil-held lands (replaces winter) | BUILT 2026-11-19 | done |
| [FEATURES_war_cycle.md](FEATURES_war_cycle.md) | 56 weariness, 58 peace terms, 63 war aims, 69 demobilisation, 70 border disputes, 71 war council, 72 homecoming | none blocked; 4 depend on the order lever (below). **KEPT, NOT TO BE BUILT (user 2026-11-19): the AI would struggle badly with weariness/aims/terms** | ~8-9 sessions |
| [FEATURES_chronicle_story.md](FEATURES_chronicle_story.md) | 19 chronicle, 18 election (Regent + 3-turn vote, generated king from abroad), 81 last wishes, 98 world portrait (diplomacy-view snapshots), 99 reign verdict (script only) | BUILT 2026-11-19 (all five; the `home` wish left out) | done |
| [FEATURES_evil_taint.md](FEATURES_evil_taint.md) | 20 corruption (= dark faiths; hosts as forced missions), 21 hunters' order (a mission giver: cut the root, hunts), 95 haunted ground, 96 marked forests; a shared script mission system; no units or buildings | BUILT 2026-11-19 | done |

## Shared risks (probe these first, in one test session)
1. **Lowering public order from script.** War weariness, border disputes, homecoming, corruption, refugees and rebuilding all rely on it. The candidates are `Settlement.turmoil` (undocumented: is it a size or a duration, and does it decay?), and `buildings.addCapability` lines added live from script (not saved, re-added on load; preferred over EDB text so rules stay in `.nut` files).
2. **Hidden resources past #64 used as EDB conditions.** They work from script (84 tested) but have never been used in EDB requirements. The revised army, chronicle, evil taint and realm designs add none (evil taint needs one only if `turmoil` fails).
3. **Per-unit battle stats after PostBattle.** Regiment honours and last wishes would use them.
4. **Shared names to settle before building:** "Sejm" (realm, war council and election all use it; memory says it's not canon in lore.md yet), `chronicle.record()` / `annals` (the new chronicle store; the existing `chronicle.nut` is the name registry), one effect layer for order and growth bonuses that every set uses, and the mission system (`missions.nut`, evil taint 2.2) that other sets can register mission kinds with.
5. **Rules stay in scripts.** `campaign_script.txt` is baked into a campaign when it starts and does not reload; EDB/EDCT edits are avoided where a live script edit can do the job, so a retune never needs a new campaign.

## Supporting files
- `docs/m2ex_api_2026-11-18/`: a copy of the generated API docs the designs cite (`api.d.nut` line numbers).
- `_session_tools/winter_scan.py`: the climate and watchtower coverage scan (from the dropped winter design; kept for reference).
- `_session_tools/taint_scan.py`: the evil-land and border map scan (evil taint design).
