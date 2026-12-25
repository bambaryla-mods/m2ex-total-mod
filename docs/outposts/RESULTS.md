# Outposts: built 2026-12-19

Start a new campaign to get them. Select an army in the field in one of our provinces and press **Build here...**

![No walls at a village](village_battle_no_walls.jpg)

## What was tested

| Check | Result |
|---|---|
| Python tests | all 115 files pass (1217 tests) |
| In-game tests: founding, turn pay-back, retraining, menu, muster, town pickers | 0 failed |
| Older in-game tests: several castles per province, King's and Sejm's legions | 0 failed, 49/49 and 18/18 |
| Real playthrough: seven works ordered, five turns, then to turn 16 | all seven founded, none grew or revolted, no new script errors |
| Pay-back against a hand count | 5,696 = 5,616 upkeep + 80 from a farm |
| Real battle at a village | no walls, only farm fences; retaken, it kept its name and buildings |
| Save and load with works under way | kind and typed name survive |

## Calls made during the build

| Call | Cost if you disagree |
|---|---|
| The ten protectorate cannon (Rohan, Dale, Erebor...) moved from the fortress to the foundry's siege workshop | small: remove `KEEP_GUNS` in `outposts/rules.py` |
| Pay-back follows the men left in a unit, because the engine charges by the men left | none, a full refund would have been a profit |
| A general's own unit is never paid back | none, it was in the design |
| Every open outpost is held at 1,200 people: fewer and no unit can leave, more and it riots | one number in `outpost_rules.nut` |
| Village farms pay 80 a level and mines pay by the ore; the script pays it, so the settlement label shows only the upkeep | none |
| Fortresses keep the castle shrine they could build before | one line |
| The Commonwealth's lines in the royal arsenal are gone; every gun in it is in the foundry | none |
| A captured city with a higher smith gives us the first level's armour | small |
| An empty name takes the next free one of outpost_names.nut (since 2026-12-21; was "Second Village of X") | none |
| If the chosen mustering ground is lost, the only other one serves; with several left you choose again | none |
| A castle or outpost taken or sacked by the dark no longer ruins or scars the whole province | one line each in `scars.nut` |
| AI aid and revolts count main towns only, not castles or outposts | one line each |
| The horde rule still counts every holding | none |
| The Dismounted Sejmguard is tagged noble, but its numbers were left alone. The stat tool would set 65 to 47 men, defence 8 to 10, morale 9 to 12, price 1,320 to 1,100, and it would also re-price 15 trolls set by hand | say if you want the new numbers |

## Good to know

- The old castles of a running campaign stay as they are; fortresses follow the new rules.
- A place without walls is never besieged: the engine goes straight to battle.
- After any tool that rewrites the building file: `cd _session_tools`, then `python -m outposts --apply` as the last step. It refuses if another tool edited the outposts' own lines.
- `site/build_site.py` cannot run: `script/dev/tw_regional_hooks.nut` was already missing from the folder.
- Nothing was committed.

## Income, limits and lords (2026-12-24)

- Limits: one fortress per province; one foundry, monastery and mustering grounds per region. Works under way count, what already stood stays.
- Village rent 200, then 150, 100 and 50 for further villages in the province; farms, mines and logging always in full.
- The best inn of a province earns 20 / 25 / 30 / 40 / 50% of the main town's trade; the best manor 100 / 200 / 300 from every village there.
- Nothing of this comes in while an enemy or rebel army stands in the province. Upkeep is still paid back.
- A general who lives in an outpost for 3 / 8 / 15 turns gets its trait at level 1 / 2 / 3 (`outpost_lords.nut`, data by `_session_tools/outpost_lords.py`); 10 turns away or the loss of the place take it.
- Generals' pay: 100 a rank a turn (was 1,000).
- Works need an army of 10 points (chevrons + 1 a unit, as in scars): 10 = 5 turns, 15 = 4, 20 = 3, 25 = 2, 30 and up = 1; the whole army is pinned meanwhile.
- Numbers in `outpost_rules.nut`; in-game test `script/dev/outposts_income_test.nut`. Backup `data/_backup_outpost_income_2026-12-24`.
