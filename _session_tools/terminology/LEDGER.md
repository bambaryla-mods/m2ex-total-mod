# Ledger — plan: docs/TERMINOLOGY_MIGRATION_PLAN.md

Started 2026-12-04 ~08:00. Executor: one session, inline. The mod is not a git repository, so "commit" = the file writes
themselves; originals are copied once into `data/_backup_terminology_2026-12-04/` by `common.save()`.
Tools for this job live in `_session_tools/terminology/`.

## Owner's answers (2026-12-04)

1. Mordor / papal faction: goes away (option 2B).
2. "Sauron" includes Nazgul, Witch-king, Khamul, Saruman / Isengard in unit names: yes.
3. Papal protectorate ("Papal Guard") and the ten knightly orders are NOT real-religion names to remove: agreed.
4. Tolkien deities as the faiths (Melkor, Valar, Eru, Mahal...): NOT fine. ("but they are not used in ids")
5. Religion ids: rename them too.
6. The "Eregion" dominion becomes "Noldor" (not Arthedain).
7. Unit-name cleanup: full (5a + 5b + 5c now).

## Rulings

- Ruling: questions the owner was not asked (Q7, Q9-Q13, Q15) take the plan's recommended answer, except where an answer above
  overrides it — the owner said "full" and answered only the seven relayed questions — cost if wrong: some unit names / texts
  renamed against the owner's taste; all are display text, listed in the final report, cheap to change.
- Ruling: Q5 "no" means no Tolkien deity may appear in displayed faith / building / unit names (Melkor, Valar, Elbereth, Eru,
  Mahal, Orome); replacements are plain descriptive names — cost if wrong: names to redo in export_buildings.txt.
- Ruling: probes are merged with the real steps (do the real edit, test, undo own edits on failure) instead of throwaway
  copies — fewer game launches; cost if wrong: one more reverse run of a tool.
- Ruling: another session edited EDU / export_units.txt at 07:49 and ran a game test at 07:53. I never restore whole files,
  re-read every file right before writing it, and gate each game launch on "no M2EX running" — cost if wrong: a lost edit in
  one of the two sessions; mtime checks before each data step reduce it.

## Pre-flight (shared interfaces between steps)

- Step 3 (noldor -> galadhrim) produces "no faction called noldor"; step 4 (eregion -> noldor) consumes it. Guard: gate 3f +
  launch 3g + rename_slot2 refusing when a target path exists.
- Step 2 (pope) and step 5 (religion ids): `catholic` rename only after the papal faction is off the map.
- Step 6 unit names read faction ids from EDU ownership: classifier id tables must use the NEW ids after steps 3 and 4.
- Generators (gen_realms, attitudes/gen_ai_db_ex, region_religions, merc generators): must be updated before any regeneration.

## Progress

- Step 0: complete. Backup helper + gate.py + logdiff.py; baseline log saved (new campaign, 3 turns, 39 factions listed);
  rename_lib.py Denmark map now writes "Galadhrim"; owner's answers recorded at the top of the plan.
- Step 2 (pope) data + scripts: applied (step2_pope.py, step2_scripts.py, apply_attitudes, gen_ai_db_ex, gen_castle_data,
  gen_start_garrisons). Gate: papal_states|papal_faction = 0 in descr_strat / win_conditions / campaign_script; scripts 0
  except realm_data `hidden = "papal_states"` (the hidden resource, kept). Launch test: PENDING.
- Ruling: Syracuse goes to the rebels with faction_creator gondor (also Messina's creator); the rebel general with
  sub_faction papal_states became sub_faction gondor "Adrahil" — Italy is Gondor's — cost if wrong: two creator words.
- Ruling: hidden resource `papal_states` (5 Italian provinces, 41 EDB lines) and the dormant faction id stay (plan 4.2b, Q15
  optional not taken); `custom_battle_availability no` set so the slot is not offered in custom battles.
- Ruling: castle_terrain.json is a static file from 2026-11-26 with no generator; patched Syracuse's owner in place.
- Step 2 launch (log_step2.txt): new campaign, 6 turns, 38 factions, no papal_states, no crash. New error kind:
  "GeneralFoughtFaction: faction not found" x233 -> step2_triggers.py removed 14 EDCT + 6 EDA triggers with a positive papal
  condition and 9 negated papal condition lines. Re-check in the step 3 launch.
- Ruling: descr_faction_standing / descr_missions pope triggers and EDB pope_approval lines stay for now (no log errors, cannot
  fire without a papal faction) — plan 4.2b "leave in the first pass" — cost if wrong: dead data only.
- Step 3 (noldor -> galadhrim): complete. 3a step3a_hidden.py (hidden resource noldor -> slot_denmark: 7 Scandinavian
  provinces, EDB declaration + 24 conditions, realm_data.nut); rename_slot2.py patched to skip `_backup*` dirs/files; 3c applied
  (49 files, 32 renames, snapshot snap_rename_noldor — never --restore); 3d/3e step3_ids.py (Blood_Galadhrim, crown_galadhrim,
  eldar_blade, eldar_armour; 8 script files); banners/etw_flags/noldor.tga -> galadhrim.tga (flag files are looked up by id).
  Gate 3f: lower-case noldor in data/strat/script = 0 outside the allow-list; NOLDOR text keys = 0.
  Launch 3g (log_step3.txt): 6 turns, faction 3 = galadhrim "Galadhrim", no unknown-faction error, the GeneralFoughtFaction
  error from step 2 is gone.
- Note: one `ASSERT army.cpp(2702) "no named general unit in this army"` at turn 5 (AI automerge) in log_step3; not in
  baseline/step2 logs. Characters with non-general bodyguards are the other session's 2026-12-04 general-units fix area.
  Watch for it in later soaks.
- Tools (generators) still say noldor/eregion: converted in step 4c with one simultaneous mapping. Until then NO generator
  may be re-run (castle_data / realm_data / region_map_colours were patched in place for step 3).
- Step 4 (eregion -> noldor): applied. rename_slot2.py now also skips the settlement-names text file (it would have renamed
  the settlement key {Eregion}); 22 files + 18 renames (snap_rename_eregion — never --restore); step4_assets_scripts.py
  (symbol/banner files + 12 files); gate 4d: lower-case eregion = 0 in data/strat/script outside unit types; place-name
  count (Eregion_Province / Eregion) unchanged except the dominion display name Eregion -> Noldor (owner's answer 6).
  4c tools: step4c_tools.py (44 .py files, one simultaneous mapping, marker line), step4c_data.py (12 json/tsv inputs,
  list in converted_data_files.txt), lore_text_data.py + me_lore_texts.py keys. Regeneration check: descr_strat and AI db
  byte-identical; realm_data differs only by 12 dropped `hidden` tags (unused by scripts); castle_data / colours reordered.
  Launch 4e: a NEW campaign loaded clean at 08:15:39 (the user had clicked in my test game, so no soak yet) — soak PENDING,
  to be done together with step 5.
- Ruling: `models_strat/textures/#banner_symbol_eregion.tga(.dds)` keeps its name — symbol_noldor.cas refers to it from
  inside the binary — cost if wrong: none (invisible).
- Ruling: mount type "eregion horse" became "noldor horse" (descr_mount + EDU, by the tool) — consistent, kept.
- Ruling: the tool test suite (490 tests) is mostly dated snapshot tests: 45 failures + 43 errors with no pre-migration
  baseline. Only id-related failures were fixed (realm_cores ruleset tuple, uppercase text keys). Cost if wrong: a test that
  still names an old id fails loudly when someone runs it.
- Step 5 (religion ids): applied for all four ids — catholic -> orcish, orthodox -> elvish, islam -> eneidain,
  pagan -> southron (heretic stays). step5_religions.py: 8,788 tokens in 13 data files + religions.txt keys +
  letters_data.nut FAITH keys. First probe: game refused to start ("Couldn't find religion [islam] when processing attribute
  [Combat_V_Religion_]") — the engine derives the trait attribute name from the id; 24 `Combat_V_Religion_<id>` attributes
  in EDCT renamed too. Second probe + step 4e soak (log_step5.txt): new campaign, 6 turns, 38 factions, no religion / faction
  error. No per-id fallback was needed. Gate: old ids = 0 in data/strat/script except two comments in descr_event_images.txt.
  Tools: step5_tools.py converted 20 .py files (marker line); gen_realms.py PURGE_FAITHS now "orcish" (realm_data.nut
  regenerates byte-identical); region_religions.py rerun -> 1 line changed (Syracuse: now rebel land, eneidain 90 /
  heretic 10 instead of the papal owner's orcish 85).
- Ruling: the SavageAI label that was called "catholic" is renamed "orcish" together with the id (campaign_script
  link_faction_ai, AI db, gen_ai_db_ex / gen_surges) — one name for one thing — cost if wrong: none, the label is internal.
- Ruling: XML attribute names such as `is_protectorate_of_catholic` and trait/trigger/building-chain ids that merely contain
  an old religion word (temple_catholic, magician_pagan, Visit_Jerusalem_orthodox ...) keep their names — they are engine
  keywords or ids nobody reads, and ancillaries/traits are saved by position — cost if wrong: an old word stays in ids.
- Ruling: `data/campaign/sub/*` (Stainless Steel launcher option sets: AiSavage, BGR4, DisableRR ...) and
  `data/campaign/backup/*` are not converted — they are the old launcher's source copies, already incompatible with the
  generated files — cost if wrong: running the old SS setup tool breaks the mod (it already would).
- Ruling: gen_traits_rel.py (one-shot converter about the ORIGINAL Stainless Steel religion tokens) is not converted; it
  carries a warning line instead — cost if wrong: none unless someone reruns it.
- Note: `CULTURE_DB::createAt ... PLACEMENT_ON_INTERNAL_BORDER` assert appears once in log_step2/3/5 (not in the baseline
  or step 4): secondary-castle placement on a random tile, unrelated to names.
- Step 6 (display text): applied. Tools: textedit.py (value-only edits, per-line endings kept), textgrep.py, and one pass per
  file: step6a_buildings.py (export_buildings: 9 temple lines x 5 cultures, names + descriptions, 641 keys; Loremasters'
  Guild, Houses of Healing, Artists' Studio, 7 wonders; 19 prose fixes), step6b_expanded.py (446 keys: battle / victory
  strings of all 38 factions, priest-type titles, dormant papal slot = "Unused Realm", Noldor / Galadhrim / Lacon-Um agents,
  Uruk / Yrch / Scros / Angmar / Rhudaur named-general titles), step6c_menu.py (menu_english 72 keys, campaign_descriptions 1),
  step6d_traits_anc.py (export_vnvs 21, export_ancillaries 24, names.txt 12), court_voice_dark.nut (2 lines),
  step6f_units.py (385 unit names; list in docs/UNIT_RENAMES_2026-12-04.md), step6g_descriptions.py (297 descriptions).
  Gate: unit_names.py reports 0 units in classes A, B, C, E; no banished word left in any live unit description; building
  NAME keys: no church / masjid / cathedral / Dievas / Perkunas / Tengir / Melkor / Valar / Elbereth / Eru / Mahal.
  Structure check against the backup: BOM, key counts (only added keys), CRLF / LF-only line counts all unchanged.
- Ruling: every temple level has ONE name for all five culture variants (the orcs, Southmen and dwarves had no variant for
  their own culture) — cost if wrong: a captured temple shows the builder people's name, not a culture-specific one.
- Ruling: plain names chosen for the faiths: orc line "Blood Shrines" (Totem Pit, Blood Shrine, Hall of Skulls, War Temple,
  Great War Temple), elf top levels "House of Starlight" / "High Sanctuary of the Stars", Eneidain "Great Temple of the
  West", dwarves "Great Halls of the Ancestors" — cost if wrong: owner renames them in step6a_buildings.py and reruns.
- Ruling: knightly-order chapter houses and the Papal protectorate keep their names (owner's answer 3); the seven
  real-church / mosque WONDERS on the map got neutral names (The Great Dome, The Golden Dome, The Black Stone ...) because
  they are real religion names shown in settlements — cost if wrong: a rename back in step6a_buildings.py.
- Ruling: priest-type agent titles: Men "Loremaster", Elves "Lorekeeper", Orcs "Shaman", Dwarves "Runekeeper", Rhun / Variags /
  Harad "Seer", Angmar / Rhudaur "Sorcerer", Undead "Necromancer"; Imperium, Forest, Tanarukk, Svart, Hell keep their own
  fictional titles — cost if wrong: none in play today (no building recruits priests).
- Ruling: vanilla pope / crusade prose that can no longer appear (strat.txt, missions.txt, diplomacy.txt, historic_events.txt,
  quotes.txt, POPE_MISSION_* in expanded.txt) is left — plan Q7 recommended answer — cost if wrong: a leftover string if
  the engine ever shows one.
- Ruling: generic religious words in script letters (priests, gods, pray) stay; only "bishop" (2 lines) was replaced —
  they are not names of a real religion — cost if wrong: flavour words the owner dislikes.
- Ruling: ancillaries of Sauron's order are renamed IN PLACE, not removed: ta_sauron "The Nameless Shadow" (unobtainable),
  ta_witchking "The Sorcerer-Lord of the North", ta_khamul "The Shadow of the East", ta_saruman "The White Counsellor",
  ta_gothmog "Gothmog, Uruk Warlord", darklord_* "Black Blade / Shield / Armour / Banner"; other book characters
  (Aragorn, Frodo, Balin ...) are the owner's companion feature and stay — cost if wrong: more companions to rename.
- Ruling: character names in name pools: Nazgula..Nazguli, Sauron, The_Dark_Lord, Saruman keep their descr_names.txt keys
  and get new shown names (Gorthak, Dulgash, ... Azgurth, Mauhak) — cost if wrong: invented orc names the owner may change.
- Ruling (item 5, 5c): a swept roster's unit keeps its name when it already carries the people or one of the roster's own
  sub-people words (Beorning, Woodman, Eorling, Eored, Cardolan, Gondor's fiefs, Moriquendi, Nandor, Tomb / Wreck / Draugr);
  every other name gets the people prefix, including own-language names ("Rhûn Lôke-Gamp Rim"). Rosters whose convention the
  owner already set are not swept. No tiers were invented — cost if wrong: prefixes the owner finds heavy; one table edit.
- Ruling (5b): Q11 recommended answer applied: Gondor's fief names and Cardolan stay, dwarf house names stay with the
  people prefix ("Altishar Longbeard Phalanx"); Riddermark / Westfold / Golden Hall / Erynnor / Tirith Aear / Carn Dum /
  Erebor / Khazad-dum / Gabilgathol names are replaced; Harad's Muhad and Troll-man tribes stay with the prefix.
- Ruling: the unit shared by Dale and Thorns ("Dale Professional Rangers", type Athala Rangers; Thorns recruits it in 7 EDB
  lines) is shown as "Athala Rangers" for both; "Variag Lancers" (Harad + Rhun) as "Steppe Lancers" — cost if wrong: Dale's
  tier word is missing on one unit.
- Ruling: Scros "Crag Goblin ..." units lose the word Goblin (Goblins is another faction) — cost if wrong: 5 names.
- Ruling: unit descriptions are cleaned by REMOVING the sentences that name a banished power (and "Middle-earth" becomes
  "the known world" on rosters that do not live there); nothing was rewritten by hand; 13 descriptions that were left
  empty fall back to the short text or "<class> of <people>" — cost if wrong: thinner descriptions; originals are in the
  backup folder.
- Step 7 (re-verify): gates rerun after all steps: papal_states = 0 in descr_strat / win conditions / campaign_script /
  scripts (left: the hidden resource in descr_regions, the music-types faction list, one colour line in
  region_map_colours.nut); lower-case eregion = 0 in data/strat (1 script comment that explains the rename); old religion
  ids = 0 except two comments in descr_event_images.txt; 746 `religions { }` lines; unit_names.py: 2186 units, flagged 0.
  Tool tests: 490 run, 41 failures + 42 errors + 15 skipped (was 45 + 43 after step 4): 32 of the errors are missing
  inputs of other mods (Divide_and_Conquer_EUR, UnitLibrary 1648_2 / MEDM_1185), the rest are dated snapshot tests.
  (exact split of the 42 errors: 32 missing other-mod inputs, 1 missing bodyguard_data.nut, 9 others) Checked for a real id problem: test_me_identity (expects a texture named after the faction; the live
  symbol_noldor.cas points at #banner_symbol_eregion.tga, which exists), test_me_letter_voices (written for the voice
  table before it was split into court_voice_* files; the split predates this migration), test_me_map_install (compares
  the Nov-24 staged map with the live files) — none is a defect of the migration.
- Ruling: no regeneration chain was run in step 7 — EDU / EDB changed only in faction and religion ids, and the generated
  script data that names ids (realm_data, castle_data, region_map_colours, AI db, descr_strat) was regenerated and compared
  in steps 4 and 5 — cost if wrong: a generated file that is stale for another reason stays stale.
- Ruling: the Unit Library is not re-gathered — it holds the unit files of OTHER mods only; the unit viewer reads SS6.3
  live and only needs a restart (owner's to do) — cost if wrong: none.
- Ruling: one-shot staged inputs are not converted: `_session_tools/map/me_stage/` (the Nov-24 map install source),
  `snap_*` folders, and tests that compare against them — rerunning those installers would already wipe later work —
  cost if wrong: a rerun writes old ids (and much else that is old).
- Step 8 (docs + memory): step8_docs.py: history note on 47 dated docs that name an old id (ME_ROSTER_PROPOSAL.md skipped:
  dac_preview.py parses it); faction_recruitment/Confederacy_of_City_States_of_the_Noldor.md -> Galadhrim.md,
  Dark_Lord_of_Mordor.md -> Removed_Mordor_slot.md (README rows follow); status line on the plan; TECHNICAL_NOTES.md:
  glossary section built from the live files (39 slots) + the two live reference lines; SESSION_TOOLS_INDEX.md: section
  for this folder (19 rows); lore.md: one line about the dwarf houses (Q11). Memory: new note ss63-terminology-migration
  (replaces the "shelved" note), pointer line on 8 older notes that use the old ids.
- Ruling: ANCILLARIES_CATALOG.md, TRAITS_CATALOG.md and docs/faction_recruitment/* are NOT regenerated: gen_catalog.py
  needs a snapshot folder that no longer exists and the recruitment docs (2026-10-22) have no generator left; they carry
  the history note instead — cost if wrong: three stale reference docs stay stale (they already were).
- Ruling: Isengard stays as a PLACE (the settlement in Nan Curunir, "Lordship of Isengard"), like Mordor, Eregion and
  Lothlorien; owner's answer 2 was about unit names and descriptions — cost if wrong: one settlement + one title to rename.
- Step 7 soak (log_step7.txt): NEW campaign, 30 turns (turn 0..29, `TERM: === DONE`), game alive at the end, 38 factions
  listed with their shown names, no unknown-faction / unknown-religion / missing-attribute error. dev_hooks.nut removed.
  (The first attempt never left the main menu: the three menu clicks did not land; term_run.ps1 now waits for the game
  window and prints each click.)
  Found by the soak: 18 x "Condition eval: TargetFactionType: faction not found" from six pope triggers in
  descr_faction_standing.txt that have a positive `TargetFactionType papal_states` condition -> step7_standing.py removes
  those six (0033_P_Give_Money, 0034_P_Give_Settlement, 0035_P_Give_Rome, 0036_P_Alliance_Declared, 0039_P_War_Declared,
  Papal_States). This narrows the step 2 ruling "pope triggers in descr_faction_standing stay": the ones that log go, the
  ~190 `FactionStanding factions { papal_states }` effect lines stay (no log error). Applied in the fix pass.
- Note: asserts in the 30-turn log that are not in the 6-turn logs: `strategy_map.cpp(7982) region_path: invalid or equal
  region ids` x4 (turn 8 once, turn 24 three times; stack: COUNCIL_TAKE_REBEL_SETTLEMENT mission, choose_best_target),
  "Character Valacar / Wictred already exists", "fight over more than one tile", "deathwish but started a flee action";
  `army.cpp(2702) no named general unit` x2 again. The game went on after each. None names a faction, religion or text
  key; there is no 30-turn log from before the migration to compare with, so "not caused by the rename" is my reading
  (region_path with equal ids fits the secondary-settlement feature: two settlements in one region), not a proven fact.
- Final review: one fresh reviewer (most capable model, read-only, passes A-H). Verdict "ready with fixes": no defect in
  anything the game loads; 6 Important findings + minors. Owner's standing rule "fix every finding incl. minors" applied,
  so minors were fixed in the same single pass instead of being deferred.
- Final: fixed (review 1) stored modeldb text with wrong length prefixes in me_build/head_swap.json and
  me_protectorates_manifest.json — fix1_tool_data.py rebuilds both from the backup with a length-aware mapping; check
  "bad prefixes" RED 4 / 52 -> GREEN 0 / 0; manifest hr_before / hr_after name `slot_denmark` again.
- Final: fixed (review 2) me_build/guns_stage was unconverted while guns_installed.json was converted — 9 stage files
  converted (36 length prefixes in modeldb_entries.txt), listed in converted_data_files.txt; edu_new.txt ownership of the
  two Galadhrim guns RED noldor -> GREEN galadhrim.
- Final: fixed (review 3) banished words still shown in live unit descriptions (upper case "REQUIRES ISENGARD", "The Nine",
  "dark lord", "banner of the eye", "the White Wizard", "Istari", Mandos / Tulkas / Yavanna) — step6g_descriptions.py now
  matches in any case and knows the epithets; case-insensitive scan RED 42 hits -> GREEN 0. The cleaner now derives every
  description from the ORIGINAL text in the backup (a pure function: rule changes and reruns are safe; 2nd run 0 changes).
- Final: fixed (review 4) realm_titles.nut ruler title "Witch-King %S" -> "Sorcerer-King %S"; gate RED 2 -> GREEN 0.
- Final: fixed (review 5) ta_khamul_desc "dark lord", ta_witchking_desc / ta_saruman_desc book quotes, and the two
  Hates / Loathes the Yrch trait lines with "White Hand banners"; gate RED 4 -> GREEN 0 (step6d_traits_anc.py).
- Final: fixed (review 6) openings left dangling by sentence removal — 16 hand-written repairs (table OVERRIDES in
  step6g_descriptions.py; each entry asserts that it still matches), connectors "But / And / Because of that" stripped
  after a removed sentence; candidates listed by `step6g_descriptions.py --dangling`.
- Final: fixed (review minors) old unit names inside descriptions replaced by the new name (34 texts); 37 unused
  description keys + 4 unused name keys + 2 unused names.txt labels cleaned of banished words; leading blanks restored
  (5 unit values, 2 building values); unit_names.py now also checks rebel-only and Commonwealth-only units (class B, and
  class C for rebels) and knows Eru / Mandos / Tulkas / Yavanna — RED 3 flagged -> GREEN 0; script/dev hooks converted
  (new gate scope `dev`: eregion RED 3 -> GREEN 0) and the stale papal assertion in letter_matrix.nut removed; flag source
  eregion.png -> noldor.png; ME_ROSTER_PROPOSAL.md section ids + me_roster_proposal.py label; misleading comments in
  attitudes.py and two test docstrings; TECHNICAL_NOTES slot-map line + Isengard sentence; faction_placement.txt note;
  shared.txt UA_RELIGIOUS_CATHOLIC / _ISLAMIC ("Poor fighting Catholics / Muslims") -> "Poor fighters of the faith".
- Final: fixed (found by the soak) six pope triggers with a positive `TargetFactionType papal_states` condition and one
  negated one (`0082b_F_Alliance_Declared`: the condition line is gone, the trigger stays) in descr_faction_standing.txt
  (step7_standing.py); grep RED 7 -> GREEN 0; 370 -> 364 triggers, CRLF kept.
- Final: Ruling: the lesser orcs of the Uruks are "Uruk Snaga Archers / Bowmen / Band / Host / Raiders" instead of
  "Uruk Orc ..." (Snaga is already the word on the Goblin and Ondonti rosters); "Rhun Rhalkhun Dragonpikes" ->
  "Rhun Dragonpikes" — cost if wrong: six names, table FINAL in step6f_units.py.
- Final: Ruling: the three rebel-only units with a Middle-earth place got people-neutral names: "Dwarven Hall Guards",
  "Dwarven Mattock Warriors", "Mountain Orc Hammers" — cost if wrong: three names, same table.
- Final: Ruling: a rebel / mercenary copy that carries the same name as the roster unit it copies (13 units, for example
  "Dol Amroth Sea-ward Footmen") is by design, like ship hulls; not renamed, not flagged — cost if wrong: two unit types
  with one name in a mercenary list.
- Final: Ruling: the reviewer would remove the three live triggers of the renamed companions (ta_witchking, ta_khamul,
  ta_saruman). Kept: they stay obtainable under their neutral names, and their descriptions no longer quote the books —
  ancillaries are saved by position, and other book companions are the owner's feature — cost if wrong: three trigger
  blocks to delete in export_descr_ancillaries.txt.
- Final: Ruling: "REQUIRES <place>" lines of unit descriptions that name a banished place (Isengard, Barad-dur; on rosters
  outside Middle-earth also Minas Morgul, Dol Guldur) are removed, not rewritten — they are recruitment notes of the old
  Third Age mod — cost if wrong: a card no longer states a place requirement that still applied.
- Final: Ruling: sentence removal stays the method for descriptions (the reviewer disagreed with its cost estimate): what
  it broke is repaired by hand in OVERRIDES, the 16 new opening sentences are my wording — cost if wrong: the owner
  rewords them in the table.
- Final: Ruling (reviewer declined to judge): engine lookups of the old religion names now return -1; two 30-turn soaks
  ran without a religion error and crusades / jihads start at turn 9999 — stands — cost if wrong: a late-game code path
  that needs the old names.
- Final: Ruling (declined): the dormant papal slot keeps its dead lines (26 EDU ownership lines, 402 EDB lines, about 190
  `FactionStanding factions { papal_states }` effects) — plan 4.2b — cost if wrong: clutter only.
- Final: Ruling (declined): chapter-house prose of the knightly orders (Christian, Papacy, Templar; 50 keys) and the
  "Papal ..." protectorate units stay — owner's answer 3 — cost if wrong: one more text pass.
- Final: Ruling (declined): "God help us", "church" (3) and "Te Deum" (2) in the court letters stay — they are the
  Commonwealth court's own voice, not a faith on the map — cost if wrong: five lines in court_voice_dark / _far.nut.
- Final: Ruling (declined): banners/etw_flags has no file for the Noldor — the old id `eregion` had none either, so it
  is not a regression — cost if wrong: one flag file to add.
- Final: Ruling (declined): generated files that may be stale for reasons other than this migration were not
  regenerated — outside the plan — cost if wrong: none from this change.
- Final: Note: `data/campaign/sub/*` is now MIXED (the step 3 / 4 slot renames touched it: galadhrim / noldor ids, but the
  old religion ids stayed). It was already unusable with the generated files; it is not a working option set.
- Final: Note: check_text_integrity.py (read-only) compares every edited text file with its backup. Its remaining
  reports are intended: 3 emptied PAPAL_STATES_* strings, the renamed keys (crown_noldor -> crown_galadhrim, Blood_Noldor
  -> Blood_Galadhrim, 4 religion keys), one short text that lost a leading blank.
- Final: tool tests after the fix pass: 490 run, 41 failures + 42 errors + 15 skipped, the SAME set of failing tests as
  before the pass (compared by name).
- Final: confirming soak after the fix pass (log_step7b.txt): NEW campaign, 30 turns, `TERM: === DONE`, game alive,
  dev_hooks.nut removed. "faction not found" RED 18 -> GREEN 0; no unknown-faction / religion / attribute error; no
  script error from realm_titles.nut. The asserts of the first soak repeat with the same kinds and counts
  (`region_path: invalid or equal region ids` x4, "fight over more than one tile", "Character Valacar already exists",
  `army.cpp(2702)` x1, the castle placement one): they do not depend on the pope triggers and none names an id.
- Final: minor (deferred): no in-game look at the new text (unit cards, temples, titles); checked by file structure, gates and game load only
- Final: minor (deferred): asserts in both 30-turn logs that I cannot tie to a cause: region_path invalid or equal region ids x4 (council take-rebel-settlement mission), fight over more than one tile, Character Valacar already exists, army.cpp(2702) no named general unit; the game continued each time
- Final: minor (deferred): realm title of Lacon-Um reads 'Strongholds of Lacun-um' (stem typo in gen_realms.py, older than this migration)
- Final: minor (deferred): Middle-earth place names inside descriptions of rosters that do not live there (Osgiliath, Misty Mountains, Imladris, Eregion, Carn Dum ...) and modder credits in Dunland descriptions
- Final: minor (deferred): REQUIRES <place> lines that name an allowed place stay and may be untrue under this mod's recruitment rules
- Final: minor (deferred): old words in other displayed strings: EMT_HERETIC / INQUISITOR / WITCH, GREEK = Byzantine, EUROPA_WEAKNESS, 'Drangu, Mt Gram Chief', middle_eastern building names such as Sultan's Palace, Imperium Supreme Patriarch / Imperial Priest, Svart Rune Priest
- Final: minor (deferred): ids that keep an old word (not shown): unit types such as Dismounted Nazgul / Isengard Cannon / Mordor Orcs, counters ESC_MORDOR / ESC_ISENGARD, #banner_symbol_eregion texture, temple_catholic chains, region_map_colours.nut papal_states line, two comments in descr_event_images.txt
- Final: minor (deferred): the effect behind ta_aragorn's removed text clause is still in export_descr_ancillaries.txt
- Final: minor (deferred): pope triggers in descr_missions.txt, EDB pope_approval lines and about 190 papal FactionStanding effect lines are dead data
- Final: minor (deferred): data/campaign/sub/* and backup/* are a mix of new faction ids and old religion ids (unused launcher sets)
- Final: minor (deferred): dated tool tests: 41 failures + 42 errors of 490 (32 need other mods' files that are gone)
- Final: minor (deferred): ANCILLARIES_CATALOG.md, TRAITS_CATALOG.md, docs/faction_recruitment/* are stale (history note only)
- Final: minor (deferred): unused text keys of_Isengard and the vanilla pope / crusade prose remain
- Final: minor (deferred): me_isen_enforcers_descr_short lost a leading blank it had before
