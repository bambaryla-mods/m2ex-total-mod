# Renaissance School Implementation Plan

> Executed natively in this session (the user said "ok build it"). Checkboxes track progress.

**Goal:** a fifth Commonwealth school that unlocks national units per held historical nation, with Europa recruiting the same European units normally.
**Architecture:** the map and realm data are fixed first. Then a Python build script imports the units from the source mods and writes EDU, modeldb, text, EDB and `renaissance_data.nut`. A CORE Quirrel module sets the per-nation event counters and refresh rates.
**Tech stack:** Python 3 tools in `_session_tools/`, Quirrel (M2EX), M2 text data.
**Spec:** `_session_tools/renaissance_design.md`

## Global constraints
- Hidden resource `school_renaissance` is the 64th and last. Add no other hidden resources.
- Event counters are named `SS63_REN_<NATION>`, with the nation id in upper snake case.
- Rate = `base x min(1 + 0.25 x (held - 1), 2)`.
- Renaissance EDB lines are inserted BEFORE each level's school_boons block, so the last n lines still match `school_boon_data.nut`.
- Do NOT run gen_school_migration.py or gen_merc_pools.py.
- Do NOT launch or kill M2EX while the user may be playing. Ask first. This includes `--generate-script-docs`.
- Back up every touched data file to `data/_backup_renaissance_2026-11-14/` before writing.
- Import from the FIRST modeldb definition. Texture rows for commonwealth, europa, merc and slave. No officers. +3 armour levels per upgrade, 4 tiers.

## Review focus
1. A unit present in two source mods: take the source named in the design table.
2. A source unit whose model is shared with a vanilla model name that SS6.3 already has: rename it, never overwrite.
3. A one-province realm region (Bosnia/Albania/Switzerland) must survive gen_realms' singleton merger.
4. A Commonwealth settlement with Renaissance but no held nation must show nothing new, and no error.
5. A dropdown list longer than the screen strip: it must scroll or wrap, not run off-screen.

---

### Task 1: Italy map (Florence, renames)
- [ ] Carve Florence from Pisa and Bologna at about (719,547) with the editing-campaign-map playbook (carve_regions + region_data tools).
- [ ] Change the display names Rimini -> L'Aquila and Messina -> Reggio in the region/settlement names text and in city_names (Polish).
- [ ] Verify: the map tools' own checks pass, and Florence's pixel is in map_regions.

### Task 2: Realm fixes
- [ ] gen_realms.py:
  - MOVES: Sopron -> Esztergom, Regensburg -> Munich.
  - Pin Bulgaria [Sofia, Vidin].
  - Allow singletons Bobovac / Durazzo / Bern, named Bosnia / Albania / Switzerland.
  - Florence joins Genoa.
- [ ] Dry run, then diff the regions against the current realm_data. Only the intended regions may change. Then apply, and run the title/overlay regenerators.

### Task 3: Unit resolver (`renaissance_build.py`, part 1)
- [ ] Map each table entry to its source EDU block, modeldb entry (first def), textures and card files.
- [ ] Write a resolution report. Find substitutes for any missing entries, from the same nation in unique_nation_units.md.

### Task 4: Import (part 2)
- [ ] EDU blocks with the paired European stats rule, ownership, no officers and the armour spread.
- [ ] Modeldb entries, files copied to `unit_models/_Units/ren_<src>`, cards, and export_units text.
- [ ] Verify the modeldb parse and that every referenced file exists (reuse check_assets.py).

### Task 5: EDB plus data
- [ ] Add `school_renaissance` to hidden_resources.
- [ ] Commonwealth and Europa lines on the paired unit's levels, before the boon block.
- [ ] Write `script/ss63/renaissance_data.nut`.
- [ ] Verify the boon/EDB last-n consistency check, and that `gen_recruit_filter.py` runs.

### Task 6: Scripts
- [ ] Add `renaissance` to schools.nut SCHOOLS/ORDER and school_choice.nut. Exclude it from the penalty and boons.
- [ ] `renaissance.nut` CORE: counters and rates on map load and on Commonwealth PreFactionTurnStart. Register it in main.nut.

### Task 7: Filter
- [ ] Extend gen_recruit_filter.py with the nation groups, then `--apply`.
- [ ] Turn the recruit_filter.nut column into a dropdown.

### Task 8: Checks
- [ ] Run a static Quirrel check if available, and a launch compile test only when the user says the game is closed.
- [ ] Update memory.
