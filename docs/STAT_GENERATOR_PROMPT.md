We are building the stat generator for SS6.3: a tool that recalculates every unit's battle stats on the original Medieval II scale from the unit's tags, replacing today's inflated numbers. We discussed it on 2026-12-07 and 2026-12-08; nothing is built yet. This session: build it as a DRY RUN with an analysis. Do not write the unit file (data/export_descr_unit.txt) or any other game file.

Read first (do not re-ask what they answer):
- Memory: ss63-stat-generator, ss63-unit-tags, ss63-old-stat-calculator, ss63-tier-rebalance, feedback-no-cost-as-tier, feedback-skip-delete-marks, feedback-our-map-not-tolkien.
- `_session_tools/old_stat_calculator_2017/` (my 2017 script: StatCalculator.py, Modifiers.csv, Multipliers.csv). It is the method I want, on a wrong scale.
- `_session_tools/vanilla_reference/export_descr_unit.txt` (unmodded game, 413 units): the target scale.
- `docs/superpowers/specs/2026-12-07-tier-rebalance-design.md`, sections "The strength ladder" and "Size classes": the faction ladder I approved. The stat model of that design was shelved after two bad test battles; the ladder itself still stands.
- `mods/Medieval2-GUI-Toolkit/unitlib/tags.py` and how `unitlib/server.py` (`_shared`, `State.runs`, `_unit_tags`) calls it.

What is decided:
1. Method: every unit starts from one plain base man on the vanilla scale and gets a small bonus or penalty per tag. Tags: armour and helmet (per armour-upgrade level), social class, training kind, training level, homeland, species, nation. Weapon, shield and mount are not tags: read them from the unit file.
2. Nation counts as well as species. Species carries the broad differences; nation adds its own line on top, and for orcs that line is large (Snaga far below, Rath and Uruk-hai far above).
3. A unit's tag = my pick, else the same-body shared pick, else your guess. Read tags only through `tags.effective(runs, picks, base, shared)`. I will keep changing tags, so one command must recalculate everything from the tags as they are at that moment; no output is ever hand-edited.
4. Units marked for deletion, unobtainable units and ships are left out.
5. Trolls and other "Big Beast" units must come out clearly different from high-end soldiers (your proposal: their own rule with hit points and few men).
6. Never use a unit's price as a sign of its strength.

Your proposals I have not confirmed; put them in the design as your calls:
- Number tables in editable CSV files like my 2017 ones, sized so a plain militia, professional and noble land on vanilla Town Militia (5 attack / 7 defence / 3 morale), Armored Sergeants (7 / 14 / 5) and Dismounted Chivalric Knights (13 / 22 / 9).
- Small additive bonuses per people instead of the old x2 to x6 faction multipliers.
- Mount bonus goes into charge and a little armour, never into shield. Most of a unit's defence sits in armour: shield and skill do not count from behind, which is what broke the shelved model.
- My tier marks (militia / professional / elite / royal) decide availability only; stats come from the tags.

Open, ask me once with a recommendation:
- Should the generator also set men per unit (fewer for elves and nobles, more for orcs and militia), or only the fighting numbers? For the dry run, calculate fighting numbers and show today's head-counts next to them, so I can decide from the analysis.
- Should peoples keep gear specialities (dwarves with axes and armour, elves with bows, Polish lancers), as my old Multipliers table had, and if so how strong?
- What to do with stats that were hand-tuned and that no tag explains (Minotaurs with 5 hit points, the Beastmen "menace" units).

What I want from the dry run:
- One sheet with every unit: tags used (and which ones are still unsure guesses), stats today, stats generated, each armour-upgrade level's armour.
- An analysis: do the anchors land on the vanilla units; attack against defence against morale per species and per tier; does the ladder hold (Commonwealth militia can handle Northmen, the Commonwealth needs elites against Tanarukk and Hell, Elves above Eneidain above Northmen); the biggest winners and losers against today; units that come out identical; units whose result looks wrong and which tag causes it.
- A short list of where the number tables need my decision.

How to work: follow my CLAUDE.md (Native execution, tests first, no subagents unless I ask). Lay out the approaches in one short message, write a short design, get my OK, then plan and build. Put the tool in `_session_tools/`. Do not restart the unit viewer or launch the game. Keep me posted with short progress lines.
