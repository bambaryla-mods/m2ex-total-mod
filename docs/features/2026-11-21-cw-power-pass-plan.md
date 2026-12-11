# Commonwealth Power Pass Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: use superpowers:executing-plans (Native execution: one implementer in-session, one fresh reviewer at the end). Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rebuild Commonwealth unit tiers and buff Hell:
- volunteers become the bottom tier;
- militia rises to Gondor-professional level;
- elites become the best humans in the game;
- Renaissance units go to Dale/Rohan level and mixed native units to their source level;
- Hell becomes Tanarukk +10% and moves at half speed.

**Architecture:**
- One dry-run-first Python generator, `_session_tools/cw_power_pass.py`, rewrites EDU stats from rules plus a reviewed report.
- `renaissance_rebalance.py` is retargeted for the Renaissance units.
- A small data and text pass handles volunteers, rebels and names.
- One new CORE Squirrel module, `hell_march.nut`, caps Hell movement.

**Tech Stack:** Python 3.12 (no pytest: tests are plain `assert` scripts run with `python`); M2EX Squirrel (API docs in `docs/m2ex_api_2026-11-18/`).

**Spec:** `docs/features/2026-11-21-cw-power-pass.md`. Read it first. This plan does not repeat its reasons.

## Global Constraints

- **Tiers come from gating, never from price.**
  - Volunteers = the 7 `volunteer_data.nut` types + `Outlaw Infantry`.
  - Middle = school lines without `region_full`.
  - Elite = school lines with `region_full`.
- **Never change** hit points (`stat_health`), men per unit, attributes, projectiles or models. Never change the prices of middle or elite units.
- **Out of scope:**
  - units shared with any non-Commonwealth faction except `slave` (the 29 European units);
  - category `siege` / `handler`;
  - general units (`general_unit` attribute), except the Volunteer Infantry BG rename.
- **Combined score** = attack + charge + armour + defence skill + morale. Shield is set separately. For a missile unit, attack/charge = its melee (`stat_sec`).
- **Backup** before any write: `data/_backup_cw_power_2026-11-21/` (EDU, EDB, `text/export_units.txt`, `descr_rebel_factions.txt`, `campaign_script.txt`, `script/ss63/volunteer_data.nut`, `script/main.nut`).
- **File encodings:**
  - EDU and EDB: latin-1, keep CRLF (`newline=""`).
  - `export_units.txt`: UTF-16LE with BOM.
- **After any EDB edit, re-run in this order:** `cw_recruit_rules.py` (school_elite_lock.py is RETIRED), `rebuild_boon_data.py`, `gen_recruit_filter.py`, `gen_renaissance_data.py`, `gen_volunteer_data.py`.
- **Exact names:**
  - Volunteer Infantry BG shown name → `Commonwealth Bodyguards`.
  - Freelancers shown name → `Wolentarze`.
- **Ask the user before launching the game** ([[ss63-test-loop]]).
- **Not a git repo:** the "Commit" step is replaced by "check the backup exists".

## Review Focus

1. **A unit's stat is 0 today** (charge 0, shield 0, missile `stat_pri` charge 0).
   - It stays 0 and its share goes to the other stats, so no shield appears on two-handers.
   - Test: `test_zero_stays_zero` (Task 2).
2. **Two units share one block shape** (several types reuse the same stat lines).
   - The generator must replace by type block, not by text search, or one edit hits two units.
   - Test: `test_block_replace_unique` (Task 1).
3. **An elite ends up below its own school's middle unit of the same role** (for example a weak elite like Piechota scaled by the elite factor).
   - Every elite must end at or above the best middle unit of its school and role, +10%.
   - Test: `test_elite_above_mid` (Task 3).
4. **The volunteer pass makes volunteers weaker than Freelancers, or Freelancers stronger than militia.**
   - The order must be: Freelancers < volunteers ≤ old militia < new middle, per role.
   - Test: `test_tier_order` (Task 3).
5. **The game spawns Hell armies on an event** (`spawned_on_event`). There is no Hell army at map open, and a newly spawned one moves at full speed on its first turn.
   - The cap must hit every Hell stack at every Hell `FactionTurnStart`, including ones that appeared since the last turn.
   - In-game check: Task 9, step 4.

---

### Task 1: Tier and role classifier

**Files:**
- Create: `_session_tools/cw_power_pass.py` (library + CLI; dry run by default, `--apply` writes)
- Test: `_session_tools/test_cw_power_pass.py`

**Interfaces:**
- Produces:
  - `load(edu_path) -> dict[str, Unit]`. `Unit` is a dataclass with: `name`, `block`, `own: set[str]`, `cat`, `cls`, `dictionary`, `atk`, `chg`, `arm`, `dfs`, `shd`, `mor`, `missile: bool`, `matk`, `mrange`, `gen: bool`.
  - `tiers(units, edb_text, volunteer_types: set[str]) -> dict[str, tuple[str, str|None]]`. It maps a type name to `(tier, school)`:
    - `tier` is one of `"volunteer"`, `"mid"`, `"elite"`, `"ren"`, `"mixed"`, `"hell"`;
    - `school` is one of `polonus` / `britonus` / `romanus` / `burgher` / `None`;
    - types out of scope are absent.
  - `role(u: Unit) -> str`, one of: `"sword"`, `"spear"`, `"halberd"`, `"bow"`, `"gun"`, `"cav"`, `"cav_missile"`.
  - `replace_block(text, name, new_block) -> str`. It asserts exactly one `type <name>` block.
  - `score(stats: dict) -> int`.

- [ ] **Step 1: Write the failing test** `test_tiers`:
  - `Support Infantry` is the type `British Swordsmen of Empire`, which must give `("mid","britonus")`.
  - `Roman Swordsmen of Empire` → `("mid","romanus")`; `Veteran Legions` → `("elite","romanus")`.
  - `Piechota` and `Noble Pikemen` → `("elite","polonus")`.
  - `carlsson inf` and `Outlaw Infantry` → `("volunteer",None)`.
  - `Dunedain Arquebusier Company` → `("mixed",None)`; any `ren_*`-dictionary type → `"ren"`; `Hell Bloodletters` → `("hell",None)`.
  - `European Axemen`, `Volunteer Infantry BG` and `Polonus Serpentine` are absent.
  - Also `test_role`: `British Halberdmen` → `"halberd"`, `Polish Handgunners` → `"gun"`, `British Empire archers` → `"bow"`, `Merc Cuirassiers` → `"cav_missile"`.
  - Also `test_block_replace_unique`: replacing `British Swordsmen of Empire` changes only that block. Assert that the text of `Roman Swordsmen of Empire` is byte-identical before and after.
- [ ] **Step 2:** Run `python _session_tools/test_cw_power_pass.py`. Expected: `NameError`/`ImportError`.
- [ ] **Step 3:** Implement the classifier.
  - A school's tier comes from the EDB `hidden_resource school_<s>` lines: `region_full` on any line → elite, else mid.
  - `ren` = dictionary `ren_*`. `mixed` = Commonwealth-only, and its name contains `Mix`/`Company`/`Bandolets`, or it is a `Dunedain*`/`Elven*`/`Northmen*` type.
  - Check `mixed` BEFORE the school rule. The 3 gun companies also sit on Britonus early lines, but they are mixed, not middle.
  - Reuse `blocks`/`field`/`nums` from `renaissance_rebalance.py` by import, or copy them. Do not invent a third EDU parser.
- [ ] **Step 4:** Run the tests. Expected: `all passed`.
- [ ] **Step 5:** Create the backup folder and copy the files listed under Global Constraints. Check that all 7 files exist.

### Task 2: Shape-preserving scaler with school profiles

**Files:** Modify `_session_tools/cw_power_pass.py`; Test: same test file.

**Interfaces:**
- Consumes: `Unit`, `role`, `score` (Task 1).
- Produces:
  - `school_profile(units, tiers, school, role) -> dict[str, float]`: shares over `atk, chg, arm, dfs, mor`, plus `shd_ratio` = shield / score. It is the average over that school's ELITE units of that role; if none, all of the school's units of that role.
  - `shape(u, target_score, profile) -> dict`. Each stat share = 0.5 × the unit's own share + 0.5 × the profile share. A stat that is 0 on the unit stays 0, and its share is renormalised away. The output totals `target_score` ±1, and shield = round(target_score × `shd_ratio`), or 0 if the unit's shield is 0.
  - Rounding: integers, and every stat that was raised gets at least +1.

- [ ] **Step 1: Write the failing tests:**
  - `test_shape_hits_target`: Support Infantry shaped to 84 scores 83–85.
  - `test_zero_stays_zero`: a unit with charge 0 and shield 0 keeps both at 0.
  - `test_identity`: shape Support Infantry and Infantry Auxilia to the same 84. Auxilia must have a higher armour+shield sum, and Support a higher attack.
  - `test_profile_shares`: Romanus melee-infantry profile has `arm` + `shd_ratio` > Polonus's; Polonus `atk` > Romanus `atk`; Britonus `shd_ratio` is the lowest of the four.
- [ ] **Step 2:** Run the tests. Expected: FAIL.
- [ ] **Step 3:** Implement `school_profile` and `shape`.
- [ ] **Step 4:** Run the tests. Expected: `all passed`.

### Task 3: Tier targets and the report

**Files:** Modify `_session_tools/cw_power_pass.py`; Test: same; Output: `_session_tools/cw_power_pass.md`.

**Interfaces:**
- Consumes: Tasks 1–2.
- Produces: `plan_changes(units, tiers) -> dict[str, NewStats]` and `write_report(changes, path)`. The CLI calls both; `--apply` also writes the EDU.

Targets (values from the spec):

- **Middle tier:** the combined score of the same-role anchor:

  | Role | Anchor | Score |
  |---|---|---|
  | sword | Pelswords | 84 |
  | spear | Pelspears | 76 |
  | halberd | average of the two | 80 |
  | bow | Gondor Archers (melee 17/1, armour 12/11, morale 17) | 58 |
  | gun | same body as bow | 58 |
  | cav | Rohirrim | 76 |

  - Bows get missile attack 9 and range 190.
  - Guns get missile attack 14 and keep their range. The value 14 is the plan's call: it sits between Gondor Arquebusiers (8) and the Commonwealth's elite guns (18). It is listed in the report for the user to veto.
  - A unit already above its anchor keeps its own score.
  - Romanus melee middle units get `stat_mental` discipline `disciplined`.
- **Elite tier**, per role:
  - `H` = best score among non-Commonwealth human units of that role, generals excluded. The human factions are `REF_FACTIONS` minus `europa` and `commonwealth`.
  - `T` = Tanarukk's best of that role, or `H × 1.15` if Tanarukk has none.
  - The school's best elite of that role → `min(round(H × 1.05), round(T × 0.95))`. Every other elite of the school/role is scaled by the same factor, which keeps their order.
  - Floor: at least 1.10 × the school's best new middle unit of that role.
  - Missile attack is scaled by the same factor; range is unchanged.
- **Volunteer tier:**
  - Target = the average ORIGINAL score (read from the backup EDU) of all middle units of that role across the 4 schools.
  - Freelancers = that average × 0.8. Reiters use the cav average.
  - No school profile: the profile is the unit's own shape.
  - Price: `stat_cost[1]` = 200 for infantry and bows, 400 for cavalry, 150 for Freelancers. `stat_cost[2]` (upkeep) and `[5]` (custom cost) scale by the same ratio. `stat_cost[0]` (turns) = 1.

- [ ] **Step 1: Write the failing tests:**
  - `test_mid_on_par`: Support Infantry, Infantry Auxilia, Pospolite with Swords (`Polish Swordsmen of Empire`) and City Guard (`Halberdmen`) all score within ±4 of their anchor.
  - `test_elite_band`: the best elite melee-infantry score is 116–122, and no elite is ≥ `T` of its role.
  - `test_elite_above_mid`: every elite ≥ 1.10 × the best middle unit of the same school and role.
  - `test_tier_order`: per role, Freelancers < every volunteer ≤ old militia average + 2 < every new middle unit.
  - `test_volunteer_cost`: `carlsson inf` cost 200 and 1 turn; `Merc Cuirassiers` cost 400 and 1 turn; `Outlaw Infantry` cost 150.
- [ ] **Step 2:** Run the tests. Expected: FAIL.
- [ ] **Step 3:** Implement `plan_changes` and `write_report`.
  - The report has one table per tier: unit | shown name | school | role | anchor | before (atk/chg, arm/def/shd, mor, score) | after.
  - Put the gun-attack-14 note and the elite `H`/`T` values per role at the top.
- [ ] **Step 4:** Run the tests, then `python _session_tools/cw_power_pass.py`. Expected: `all passed`, and the report written with no EDU change (check the EDU modified time is unchanged).

### Task 4: Hell → Tanarukk + 10%

**Files:** Modify `_session_tools/cw_power_pass.py` (add the `hell` tier to `plan_changes`); Test: same.

- Rank the 22 Hell units by score, and the 15 Tanarukk units (generals excluded) by score.
- Hell unit at rank `p` ∈ [0,1] → Tanarukk score at quantile `p` (linear interpolation) × 1.10.
- Shape uses the Hell unit's own shape (no school profile).
- `stat_mental`'s morale number is shaped, but its `lock_morale` and discipline words are kept. Attributes are untouched.

- [ ] **Step 1: Write the failing tests:**
  - `test_hell_top`: mean of Hell's top 5 is 133–141.
  - `test_hell_order`: rank order is unchanged.
  - `test_hell_keeps_locks`: `Hell Bloodletters` `stat_mental` still contains `lock_morale`.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run. Expected: `all passed`, and the Hell table appears in `cw_power_pass.md`.

### Task 5: Renaissance → Dale/Rohan, mixed native audit

**Files:**
- Modify `_session_tools/renaissance_rebalance.py`:
  - `REF_FACTIONS = {"dale","rohan"}`;
  - `GAMMA = 1.0`; `P_HI = 1.0`; `P_HI_STAT = {}`;
  - backup dir → `data/_backup_cw_power_2026-11-21/ren/`;
  - drop the price rewrite (keep `stat_cost` as is), per the spec's non-goal;
  - update the docstring to say why.
- Modify `cw_power_pass.py`: the `mixed` tier.

**Mixed rule:**
- The source units are the display names listed after the colon in the unit's `_descr_short` text ("Mixed company of ...: A, B, C"), resolved to EDU types through `export_units.txt`. The 3 gun companies' sources: see `MIXED_GUNS` in `gen_school_migration.py`.
- Target = the average score of the sources, in the unit's own shape.
- Change a unit only if it is off by more than 10%. The report lists every mix with its sources, its score against the source average, and "kept" or "fixed".

- [ ] **Step 1: Write the failing tests:**
  - `test_mixed_swordguard_kept`: `Dwarven Swordguard Mix` is reported "kept".
  - `test_mixed_all_resolved`: every mixed unit resolves at least 1 source; unresolved names are listed and fail the test.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Implement. Then run `python _session_tools/renaissance_rebalance.py` (dry run).
  - Expected: `140 units mapped, 0 missing`.
  - In `renaissance_rebalance.md`, the median Renaissance infantry score is within ±10% of the Dale+Rohan infantry median. Compute it with `score` from Task 1 and print it.
- [ ] **Step 4:** Run the tests. Expected: `all passed`.

### Task 6: Volunteers, rebels and names

**Files:**
- Modify: EDU, EDB, `data/descr_rebel_factions.txt`, `data/world/maps/campaign/imperial_campaign/campaign_script.txt`, `data/text/export_units.txt`, `_session_tools/gen_volunteer_data.py`.
- Create: `_session_tools/cw_power_rebels.py` (dry run by default).

**Scope:**
- Types: `Outlaw Infantry`, `Crusader Sergeants`, `bord spe`, `LuchnikiC`, `Merc Cuirassiers`.
- Remove `slave` from their `ownership`.
- Delete every EDB `recruit_pool` line for them that has `factions { slave, }`.
- In `descr_rebel_factions.txt`, delete their `unit` lines; keep each rebel type with at least 1 unit, and assert that.
- In `campaign_script.txt`, list every use. Delete only uses in a `slave` spawn; print the rest for the user.
- Text:
  - `{Outlaw_Infantry}` → `Wolentarze`;
  - `{volunteer_infantry_bg}` → `Commonwealth Bodyguards`;
  - `{volunteer_infantry_bg_descr_short}` → `Bodyguard unit. The general's own company.`
- `gen_volunteer_data.py`:
  - add `EXTRA = {"Outlaw Infantry"}`, included regardless of the "Volunteer " prefix;
  - skip types with `general_unit`.

- [ ] **Step 1: Write the failing test** `test_rebels_gone`:
  - none of the 5 types has `slave` in its ownership;
  - no EDB line `recruit_pool "<type>" ... factions { slave, }`;
  - none of them in `descr_rebel_factions.txt`;
  - the `{Outlaw_Infantry}` text equals `Wolentarze`.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Implement `cw_power_rebels.py`. Run it dry, read its list, then run it with `--apply`.
- [ ] **Step 4:** Run the tests, then `python _session_tools/gen_volunteer_data.py`.
  - Expected: `all passed`, and `8 volunteer types` with `Outlaw Infantry : Wolentarze` in the list.

### Task 7: User review, apply and regenerate

- [ ] **Step 1:** Send `_session_tools/cw_power_pass.md` and `renaissance_rebalance.md` to the user (SendUserFile). STOP until the user approves or asks for changes. Changes loop back to Tasks 2–5.
- [ ] **Step 2:** Run `python _session_tools/renaissance_rebalance.py --apply`, then `python _session_tools/cw_power_pass.py --apply`.
  - Expected: "applied" from both, and the EDU still has the same number of `type` blocks as the backup (print both counts).
- [ ] **Step 3:** Run the regeneration chain from Global Constraints.
  - Expected: each one exits 0.
  - `rebuild_boon_data.py` reports no "not ours" lines.
  - `gen_renaissance_data.py` reports 140 units.
- [ ] **Step 4:** Run all tests again. Expected: `all passed`.

### Task 8: Hell movement cap

**Files:**
- Create: `script/ss63/hell_march.nut` (CORE, event handlers only, in the style of `forest_war.nut`).
- Modify: `script/main.nut` line 17, appending `"ss63.hell_march"` after `"ss63.forest_war"`.

**Interfaces:** Consumes the M2EX API:
- `::events.on("FactionTurnStart", fn(e))`, with `e.faction`;
- `Faction.armyCount` / `Faction.army(i)`;
- `Army.isNavy`, `Army.leader`, `Army.unitCount` / `Army.unit(i)`;
- `Unit.movePoints` (read/write);
- `Character.movementPoints`.

Check each one in `docs/m2ex_api_2026-11-18/squirrel/` before use.

**Behaviour:**
- On every `hell` `FactionTurnStart`, for every non-navy Hell army that has units (garrisons included, since it is harmless):
  - set each unit's `movePoints` to `movePoints × 0.5`;
  - set the leader's `movementPoints` to `× 0.5` if a leader exists.
- Log one line per turn, `ss63.hell_march: halved N stacks`, through the module's `say()`.
- Wrap everything in try/catch, as `forest_war.safeApply` does.

- [ ] **Step 1:** Write the module and register it.
- [ ] **Step 2:** Ask the user, then launch with `claude_test.sav` ([[ss63-test-loop]]).
  - Expected in the log: no `FAILED` script lines.
  - After one end turn with a Hell faction alive: the `halved` line. If Hell is not spawned in that save, use a dev hook (copy the pattern from `script/dev/army_test_hooks.nut` into `ss63/dev_hooks.nut`) to spawn one Hell stack.
- [ ] **Step 3:** In the dev hook, read a Hell stack's leader `movementPointsWithArmy`:
  - right after the turn starts;
  - after one `moveToTile` step.

  Expected: the start-of-turn value is about 50% of `movementPointsPerTurnWithArmy`, and after the step it is still at or below the halved budget minus the step cost.
  - If the engine refills it after the step, switch to also writing `Unit.movePoints` for every unit after each `CharacterTurnEnd`/move event, and report this to the user before going further.
- [ ] **Step 4:** Remove the dev hook again. Restore `dev_hooks.nut` to its previous content.

### Task 9: In-game check and memory

- [ ] **Step 1:** Ask the user, then do a clean launch with `claude_test.sav`. Expected: no new EDU/EDB/text errors in the log compared with the last clean log ([[ss63-log-cleanup]] benign list).
- [ ] **Step 2:** Ask the user to fight one custom battle, Support Infantry against Pelswords (or let Claude drive it if the user prefers). Expected: a close fight. A rout of either side in under a minute means a value needs revisiting.
- [ ] **Step 3:** Update memory:
  - a new `ss63-cw-power-pass.md` (what changed, script names, backup path, the re-run warning: `renaissance_rebalance.py` now targets Dale/Rohan; re-running it is safe);
  - fix [[ss63-eu-ren-merge]] (the x0.8 armour is superseded) and [[ss63-renaissance-school]] (new rule);
  - add the Uruk Chaos Warriors bug (campaign_script around line 18184) to [[ss63-feature-backlog]] as an open item;
  - add the index lines in `MEMORY.md`.
