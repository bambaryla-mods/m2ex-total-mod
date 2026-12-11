# Stat generator, session 5 handoff (written 2026-12-09)

Continue the SS6.3 stat generator (`_session_tools/stat_generator`, run from `_session_tools`). Read memory
`ss63-stat-generator.md` first, then this file. Execution is native (no subagents except the one final reviewer).

## Where it stands

- The WRITE STEP is built (spec `docs/superpowers/specs/2026-12-09-stat-generator-write-design.md`, plan
  `docs/superpowers/plans/2026-12-09-stat-generator-write.md`, ledger
  `.superpowers/sdd/2026-12-09-stat-generator-write/progress.md`, Tasks 1-7 complete, Task 8 in progress).
  Commands: `python -m stat_generator` (dry run: out/sheet.csv, analysis.md, spot_checks.md),
  `--write`, `--write --force`, `--undo`. 137 tests:
  `python -m unittest tests.test_stat_generator tests.test_stat_writer tests.test_tier_rebalance_edu`.
- **Nothing has been written.** The user said "we're not ready to write". Do not run `--write` until they say so.
- Since the plan: prices fitted without vanilla's elephants (they broke the horse-archer fit); CW militia (125) +
  Tanarukk line (7) retagged (`cw_tanarukk_retag.py`, guessed rows only); ladder checks use power x men and tiers
  from tags; training word = spectrum `tables/training.csv` (kind + level points, 0-1 untrained / 2-4 trained /
  5+ highly_trained; the user asked for a spectrum, the numbers are mine); reader fix for a comment after a word;
  `me_build/look_battles._men` fixed for M2EX `soldiers` lines.

## Test battles INSTALLED (temporary unit-file values!)

`_session_tools/stat_battle.py --apply` installed STAT_Test_01..07 (one unit vs one, generated numbers) and wrote
the 13 battle units' generated fields into `data/export_descr_unit.txt` TEMPORARILY, plus one test edit:
Bohemian Medium Spears `stat_health 1, 1 -> 1, 2`. Manifest `stat_generator/battle_manifest.json`.
`python stat_battle.py --remove` restores every field byte for byte (verified). `--write` refuses while the
manifest exists. The user asked earlier to remove all historical battles and keep only these; ask before removing
them (feedback-keep-test-battles), but they MUST be removed before any real write.

Results (user, straight 1v1, no tactics):
- elves 32 better vs Eneidain 54 worse (old STAT_Test_01): elves won clearly -> the Lanchester estimate and power x
  men undervalue quality; don't trust them for quality-vs-numbers
- 01 Polonus Knights beat Yrch Champions; 03 Tanarukk beat Teutonic Sergeant Spearmen; 04 Yrch Raiders beat Uruk
  Raiders; 06 Mountain Trolls demolished Gondor Citadel Guard; 05 Polonus Foot Knights lost to 500 Hell Marauders
  but killed 2x (close)
- 02 CW militia (Lithuanian Light Spears) demolished by Liadan Spearmen: the Lithuanians carry vanilla's `spear`
  flag (long spear: penalties vs infantry; vanilla gives it to Spear Militia / Armored Sergeants with the same
  numbers as light_spear units - it is a role). The generator ignores weapon flags.
- 07 fair rematch (Bohemian Light Spears, light_spear only, 344 men vs Liadan 260): CW militia still lose, not
  demolished. Ruled out: attack delay (45 -> 25 on the Bohemians, no difference), skeleton (both MTW2_Spear),
  training/discipline/morale (identical in battle). Formation: Bohemians 1.0, 0 close spacing, 5 ranks, shield_wall;
  Liadan 1.2, 1.2, 7 ranks, schiltrom (user: clumped units should deal MORE damage, so it does not fit).
  The user says the stat_health second number is the unit's mass (vanilla's header calls it mount hit points);
  the Bohemians now carry 1, 2 like the Liadan for a test. Unexplained so far; the user lost interest in chasing it
  ("ok i dont give a shit").

## Facts found (not acted on)

- stat_pri min attack delay: vanilla 25 for every unit; SS6.3 generated foot units -30..135 (Europa median 45,
  227/422 above 40). The writer does not own it. User tested one unit only.
- 165 SS6.3 infantry have close spacing depth 0 (vanilla always 1.2, 1.2).
- 900+ SS6.3 foot units have stat_health second number 1-6 (vanilla foot 0).

## Next steps (ask the user which)

1. Ask whether they are ready to write. If yes: `python stat_battle.py --remove` (or keep battles by asking),
   `python -m stat_generator --write`, rerun = "nothing to change", game load check by the test loop (only if the
   user is not playing; ask), spot checks on the written file, memory update.
2. One fresh reviewer (most capable model) over the whole write-step change; fix every finding incl. minors; rerun
   tests.
3. Open design questions to put to the user, not to decide alone: whether the writer should own attack delay,
   weapon flags (spear vs light_spear) or other non-stat fields; whether undead prices (median 405 -> 1260, from
   125 men and morale 14-17) should leave morale out of the price for lock_morale units.

Rules: no AI attribution in commits; never close the user's game; never restart the unit viewer; no whole-file
restores; don't rerun rescale_eu_imperium.py, cost_to_anchor.py, rebalance_beastmen.py, cw_tiers.py or
`tier_rebalance.apply stats|calib|all`; answer before digging; write regex code with the Edit tool, not heredocs.
