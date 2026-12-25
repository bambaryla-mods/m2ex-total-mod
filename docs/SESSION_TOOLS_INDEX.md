# Session tools index (regenerated 2026-10-21 night)

> **2026-12-01:** the other mods (1648_2, CRPFR, DBM, Divide_and_Conquer_EUR, MEDM_1185, TESTWUP_Enhanced, Tsardoms-3.0) were reduced to their unit files in `Medieval II Total War/UnitLibrary/<Mod>/` (same `data/` layout). Tools here that read `mods/<Mod>/...` need that path swapped to `UnitLibrary/<Mod>/...`; campaign/map/settlement files from those mods are gone. The Kingdoms campaigns were dropped. See `docs/superpowers/specs/2026-12-01-unit-library-design.md`.

Copies of every Python tool written for SS6.3. Originals: S2 = the session files folder e9dbdf01-5d6e-413e-9787-7b8576caf9a8/files, S1 = d916d803-d063-49f1-9418-8a60d54271da/files (helper libs edu.py, mdb.py, animdb.py ...), both in the old Copilot session-state folder; their paths now point here. Each generator has a dry run (default) and --apply; read TECHNICAL_NOTES.md first.

| src | file | purpose |
|---|---|---|
| SS6.3 | outposts/ (`python -m outposts [--apply | --remove]`) | The player's secondary settlements (2026-12-18): building chains, texts, pictures and unit classes. Run it LAST after any tool that rewrites export_descr_buildings.txt. |
| S2 | accents_fix.py |  |
| S2 | add_faction.py | Add a NEW (30th) faction slot to SS6.3, cloned from a donor faction's records everywhere the data enumerates factions (Svartalfar = slot `svarta`, don |
| S2 | add_faction_daemon.py | Add a NEW (30th) faction slot to SS6.3, cloned from a donor faction's records everywhere the data enumerates factions (Svartalfar = slot `svarta`, don |
| S2 | ai_links.py | A6: the four difficulty blocks of campaign_script.txt link every faction to an AI personality (`link_faction_ai <faction> <label>`); svarta and daemon |
| S2 | angmar_art.py | Europa Individa art (B8.2): the ORIGINAL SS6bkp HRE art onto slot lithuania. Generalised from dc_art.py (B8.1): banner symbol cell, menu shields, dipl |
| S2 | angmar_drop.py | Drop the Rhudaur units from Angmar (portugal): remove portugal from their ownership (units stay for mercenary pools) and swap EDB recruit lines. |
| S2 | angmar_nomerc.py | Strip mercenary_unit from the 5 Angmar mixed units (the engine then uses the portugal texture groups instead of 'merc'). |
| S2 | angmar_ug_fix.py | Remove armour_ug_levels from the 5 Angmar mixed units (a unit with a soldiers block must not have it: 'Expected formations'). |
| S2 | angspecs.py |  |
| S2 | anim_backup.py | Backup (and verify) SS6.3's compiled animation DB before the gors/ungors merge. |
| S2 | anim_backup_mut.py | Backup (and verify) SS6.3's compiled animation DB before the gors/ungors merge. |
| S2 | anim_backup_mut2.py | Backup (and verify) SS6.3's compiled animation DB before the gors/ungors merge. |
| S2 | anim_merge_beast2.py | Merge BOTET skeletons (+ the animation clips they reference) into SS6.3's compiled animation DB. |
| S2 | anim_merge_gors.py | Merge BOTET skeletons (+ the animation clips they reference) into SS6.3's compiled animation DB. |
| S2 | anim_merge_gors2.py | Merge BOTET skeletons (+ the animation clips they reference) into SS6.3's compiled animation DB. |
| S2 | anim_merge_hell.py | Merge BOTET skeletons (+ the animation clips they reference) into SS6.3's compiled animation DB. |
| S2 | anim_merge_hell2.py | Merge BOTET skeletons (+ the animation clips they reference) into SS6.3's compiled animation DB. |
| S2 | anim_merge_mut.py | Merge BOTET skeletons (+ the animation clips they reference) into SS6.3's compiled animation DB. |
| S2 | anim_merge_mut2.py | Merge BOTET skeletons (+ the animation clips they reference) into SS6.3's compiled animation DB. |
| S2 | anim_merge_strat3.py | Merge BOTET skeletons (+ the animation clips they reference) into SS6.3's compiled animation DB. |
| S2 | anim_merge_undead.py | Merge BOTET skeletons (+ the animation clips they reference) into SS6.3's compiled animation DB. |
| S2 | audit_fac.py | Generic audit for a faction slot after a pull: (1) every battle model used by a unit owned by <slot> has a <slot> texture group (clone of the first |
| S2 | banner_cells.py | Banner symbol sheets (banners\\symbolsN.tga + .tga.dds): give every changed faction its own correct cell, from D&C's banner art. |
| S2 | bt_orc_assets.py |  |
| S2 | chaos_rows.py | Survey of the BOTET Empire units: role, skeleton(s), models per armour tier, provincial texture groups, anim availability in SS6.3 -> imp_rows.json |
| S2 | chk2.py |  |
| S2 | chk3.py |  |
| S2 | chk_cards.py |  |
| S2 | chk_gen.py |  |
| S2 | chk_hell.py |  |
| S2 | chk_hound.py |  |
| S2 | chk_mount.py |  |
| S2 | chk_paths.py |  |
| S2 | chk_sk.py |  |
| S2 | chk_spr.py |  |
| S2 | chk_tex.py |  |
| S2 | da_banners.py | Dol Amroth (slot aragon) banner set from D&C denmark + Woodland Realm (mongols) banner-cell fix. |
| S2 | da_campaign.py | Stage 2a: make Dol Amroth (slot aragon) a real campaign faction in SS6.3 (adapted from dwarf_campaign.py). |
| S2 | da_cards.py | Copy missing unit cards into the aragon folders (ui\\units\\aragon\\#<dict>.tga and ui\\unit_info\\aragon\\<dict>_info.tga) for aragon-owned units. |
| S2 | da_flag.py | Dol Amroth (slot aragon) strat-map flag (the banner over settlements/armies): D&C's symbol_denmark.cas under a new name + its own texture. |
| S2 | da_gaps.py | Dol Amroth recruit gaps: siege/cannon/port/core_building chains (Gondor had lines there, aragon had none). |
| S2 | da_general.py | Dol Amroth battle general models for aragon: import D&C officer models and point the aragon character blocks at them. |
| S2 | da_logos.py | Dol Amroth (slot aragon) faction logos for the diplomacy/campaign UI, from D&C denmark (same method as the d916 logos_dc.py). |
| S2 | da_mounts_fix.py | Give the existing SS6.3 mount models used by the new aragon cavalry an `aragon` texture group (clone of the first group). |
| S2 | da_recruit.py | Dol Amroth stage 3 (plan step 9): recruit lines for aragon, and take the Third Age Dol Amroth units away from Gondor (sicily). |
| S2 | da_royal.py | Custom Dol Amroth royal banner (royal_banner_aragon.texture): cloth of royal_banner_sicily recoloured to Dol Amroth blue, tree removed, |
| S2 | da_squire_fix.py | Hand patch for dol_amroth_squire_officer: add ONE aragon group to each of its two texture sets (the generic ensure() mistakes the empty |
| S2 | da_textures.py | Audit + fix: every battle model used by an aragon-owned unit must have an `aragon` texture group (else invisible units). |
| S2 | daemon_art.py | Europa Individa art (B8.2): the ORIGINAL SS6bkp HRE art onto slot lithuania. Generalised from dc_art.py (B8.1): banner symbol cell, menu shields, dipl |
| S2 | daemon_sprites.py | Hell Host logo sprites: FACTION_LOGO_DAEMON on stratpage_02 at 244,0-307,72 (free); SMALL_FACTION_LOGO_DAEMON on shieldpage_01 which is extended from  |
| S2 | dc_art.py | Faction art for a pulled D&C faction (B8.1): banner symbol cell, menu shields, diplomacy logos, battle banners, captain cards, strat flag. From D&C <d |
| S2 | dc_campaign.py | Faction setup for a pulled D&C faction (B8.1), generalised from mu_campaign.py. |
| S2 | dc_dolamroth_assets.py |  |
| S2 | dc_dolamroth_survey.py |  |
| S2 | dc_recruit.py | Recruit lines for a pulled D&C faction (B8.1): each new unit clones the recruit_pool lines of one comparable SS6.3 unit of the family factions |
| S2 | dcfac_config.py | Config for the three D&C faction pulls (B8.1). Rosters are D&C display names (resolved to D&C unit types by the generator). |
| S2 | diplomacy.py | B4: starting diplomacy (PLAN_NOVEMBER) -> `faction_relationships` + `faction_standings` section appended to descr_strat.txt. |
| S2 | dm_extend_pages.py |  |
| S2 | edu_rows.py |  |
| S2 | euro_art.py | Europa Individa art (B8.2): the ORIGINAL SS6bkp HRE art onto slot lithuania. Generalised from dc_art.py (B8.1): banner symbol cell, menu shields, dipl |
| S2 | euro_clusters.py | Cluster SS6bkp European land units by role and skeleton (mixed regiments must share a skeleton family). |
| S2 | euro_faction.py | Europa Individa faction setup (B8.2, slot lithuania; no land - it stays dead until the arrival script, like Adunaim/Dominion). Generalised from dc_cam |
| S2 | euro_levels.py | armour_ug_levels (+ armour_ug_models) for the `soldiers` units whose `armour N` pools must switch models. |
| S2 | euro_proj.py | Copy the projectiles the Europa Individa regiments need from SS6bkp descr_projectile (append; backup snap_euro\projectile). usage: [--restore] |
| S2 | event_survey.py |  |
| S2 | fix_battle_models.py | In-battle captain / general models (base data\\descr_model_battle.txt): northern_captain / northern_general / eastern_captain / eastern_general have a |
| S2 | fix_bg_order.py | Hypothesis: the engine picks the general's bodyguard as the FIRST `general_unit` unit of the faction in EDU order; `tdp_ferry` (a ship with general_un |
| S2 | fix_halberd_tex.py | Halberdmen_mid (Pospolite Ruszenie with Halberds, BOTET Middenheim): the normal-map slot of both texture groups held midden_capitan.texture (the capta |
| S2 | fix_mental_order.py | One-off repair: in the units a pull added, move `stat_mental` to directly after `stat_ground` (EDU field order). usage: python fix_mental_order.py <ke |
| S2 | fix_nomerc.py | One-off repair: drop the `mercenary_unit` attribute from units a pull added. usage: python fix_nomerc.py <key> [--apply] |
| S2 | fix_strat_models.py | Strategy-map general / captain / king / princess models (descr_model_strat.txt) had no texture line for the northern-culture arrival factions -> invis |
| S2 | fix_wardog_meshes.py | Used modeldb blocks whose three lod mesh lines (and unit sprites) were replaced by the wardog placeholder (armored clergy, peasants, noble pikemen, .. |
| S2 | forest_art.py | Europa Individa art (B8.2): the ORIGINAL SS6bkp HRE art onto slot lithuania. Generalised from dc_art.py (B8.1): banner symbol cell, menu shields, dipl |
| S2 | forest_faction.py | Forest Hordes faction setup (B8.3, slot kievan_rus). BOTET Beastmen (BOTET slot `milan`) -> SS6.3 slot kievan_rus. |
| S2 | gen_angmar.py | Create mixed-model mercenary units (soldiers block) in SS6.3. |
| S2 | gen_angmar_ug.py | Add armour-upgrade tiers to the 26 mixed units + give every model they use a poland texture group. |
| S2 | gen_arrivals.py | A4/B9: arrival scripts for the three dead factions (they have no land at the start and wake up when their first army is spawned). |
| S2 | gen_beast.py | Port BOTET gors/ungors/bestigors into SS6.3 as test units owned by lithuania (custom battle). |
| S2 | gen_beast2.py | Forest Hordes roster part 2 (B8.3): port BOTET Chieftain's Bodyguard (bestigor bg), Minotaurs, Centigors, Centigor Raiders into SS6.3 (units, models,  |
| S2 | gen_bodyguards.py | General bodyguards (`general_unit`): the in-battle general figure comes from the faction's bodyguard unit; Imperium (jerusalem), Europa Individa (lith |
| S2 | gen_catalog.py | Markdown catalogs of the ancillaries and traits (ANCILLARIES_CATALOG.md / TRAITS_CATALOG.md in the SS6.3 root). |
| S2 | gen_dcfac.py | Port a Divide_and_Conquer faction roster into SS6.3 (B8.1). Derived from gen_dolamroth.py / gen_dwarves.py. |
| S2 | gen_dolamroth.py | Port the Divide_and_Conquer Dol Amroth roster into SS6.3 (owner: aragon). Derived from gen_dwarves.py. |
| S2 | gen_emerge.py | Emerging ork factions: they stop starting on the map and arrive later (PLAN_NOVEMBER 'Arrival directions'). |
| S2 | gen_euro.py | Europa Individa mixed-model roster (B8.2): ~24 `soldiers`-block regiments built from SS6bkp European units that share a skeleton. |
| S2 | gen_events.py | Escalation / arrival popup messages (PLAN_NOVEMBER 'Event names for escalations / arrivals', message only: the building gates of DESIGN_escalation_tie |
| S2 | gen_garrison_pools.py | B5b: rebel garrison units must be RECRUITABLE by the rebels ('slave') - the engine fills a rebel garrison from recruit_pool lines `requires factions { |
| S2 | gen_garrisons.py | B5 rebel garrisons by lore range (approved 2026-10-21). Rebel-held regions get one of five NEW rebel types, which fill the garrison of the settlement  |
| S2 | gen_hell.py | Hell Host roster (slot `daemon`): mortals (marauders, chaos warriors, chosen, knights, horsemen, hounds) + lesser daemons from BOTET's Chaos Undivided |
| S2 | gen_imp.py | Imperium of Man roster, stage 1 (infantry): mixed-model `soldiers`-block regiments built from BOTET Empire units (Reikland, Stirland, Middenland, Aver |
| S2 | gen_imp_extra.py | Imperium extras (run after gen_imp.py + dc_recruit.py imp): |
| S2 | gen_merc_costs.py | Cost + availability pass for the special mercenaries (Dunedain / Elven / Dwarven / Northmen mixes, Thunderers, ork mercs). |
| S2 | gen_merc_pools.py | B6: the 27 European regiments as mercenaries across the European mainland (no event / religion / year gating). |
| S2 | gen_merc_rework.py | Mercenary pools rework (PLAN_NOVEMBER 'Mercenary pools'): |
| S2 | gen_merc_tier_all.py | Availability pass for ALL the other mercenary lines (Europa regiments + the old generic lines), same tiers as gen_merc_costs.py: |
| S2 | gen_merc_undead.py | Mercenary pools for the Undead units (PLAN_NOVEMBER: basic undead in all regions, elite undead in European regions, Vampire Coast units in coast regio |
| S2 | gen_mutates.py | Ork Mutates stage 1 (plan step 8): BOTET orc units -> SS6.3, owner kwarezm. Adapted from gen_beast.py. |
| S2 | gen_poland_armies.py | Poland's starting armies (user spec): four armies of 10 units, one per sub-nation school: bodyguard first, then 2 mounted swordsmen, 2 handgunners, 4  |
| S2 | gen_polswap.py | Poland model comparison units (B8.2): for each Warhammer-derived Poland unit, a NEW unit 'Orig <type>' = exact clone (stats, men, costs, attributes, r |
| S2 | gen_rebel_armies.py | B5c: rebel garrisons the way descr_strat defines them: one `character sub_faction <creator>, <name>, general ...` with an `army` standing on every reb |
| S2 | gen_svarta.py | Svartalfar roster (slot `svarta`): every BOTET dwarf unit (BOTET slot `poland` = Dwarfs) except the Anvil of Doom, gyrocopters and the Thorgrim campai |
| S2 | gen_svarta_siege.py | Svartalfar siege recruit lines: clones of existing lines for the new Svartalf siege units. |
| S2 | gen_traits_rel.py | Traits / ancillaries revision, steps 1+2 (PROPOSAL_traits_ancillaries_2026-10-21.md; user decisions): |
| S2 | gen_undead.py | Undead waves (slot cumans = The Undead Scourge): user design 2026-10-21. |
| S2 | gen_undead_siege.py | Undead siege recruit lines: clones of existing lines for the new Svartalf siege units. |
| S2 | gen_undead_units.py | Undead roster (slot `cumans`): 30 units + 4 engines from BOTET Vampire Counts / Tomb Kings / Vampire Coast, no monsters, no flyers (see PROPOSAL_undea |
| S2 | gt.py |  |
| S2 | icon_survey.py |  |
| S2 | imp_art.py | Europa Individa art (B8.2): the ORIGINAL SS6bkp HRE art onto slot lithuania. Generalised from dc_art.py (B8.1): banner symbol cell, menu shields, dipl |
| S2 | imp_faction.py | Imperium of Man faction setup (slot jerusalem; BOTET Reikland (`hre`) as the source). Generalised from euro_faction.py + forest_faction.py. |
| S2 | imp_rows.py | Survey of the BOTET Empire units: role, skeleton(s), models per armour tier, provincial texture groups, anim availability in SS6.3 -> imp_rows.json |
| S2 | imp_survey.py |  |
| S2 | lint_script.py |  |
| S2 | make_gen_dolamroth.py | Build gen_dolamroth.py from the d916 gen_dwarves.py (adapted: Dol Amroth roster from D&C, owner aragon, TA Dol Amroth templates, mounts). |
| S2 | make_mu_campaign.py | Build mu_campaign.py (Ork Mutates faction setup, slot kwarezm) from da_campaign.py with explicit replacements. |
| S2 | markers_fix.py | B3 fix: the engine rejected settlement markers that sit on sea (196,0,0) or on ground types no original settlement uses, or that have no valid tile. |
| S2 | md_euro_rosters.py | Writes SS6.3\\EUROPEAN_ROSTER_BY_SUBFACTION.md: the 27 European regiments, per sub-faction (Roman / Polonus / Burger / British), with the school (buil |
| S2 | md_nation_schools.py | Writes SS6.3\\POLAND_SUBNATION_SCHOOLS.md: for each Poland sub-nation school (polish_nation, roman_nation, british_nation, burgher_nation building cha |
| S2 | menu_symbols.py | Update data\\menu\\symbols for the factions we changed (NOT banners\\symbolsN): |
| S2 | merc_survey.py |  |
| S2 | mk_hell.py |  |
| S2 | mk_tools_index.py |  |
| S2 | mk_undead.py |  |
| S2 | move_goats.py | B8.3: the Goatmen_Rebels settlements (descr_regions rebel type) and their garrison armies move from `slave` to the Forest Hordes (kievan_rus). |
| S2 | mu_banners.py | Ork Mutates (slot kwarezm) battle banner set + strat-map flag from BOTET Orcs & Goblins (slot turks). |
| S2 | mu_campaign.py | Ork Mutates faction setup (slot kwarezm), adapted from da_campaign.py (Dol Amroth). |
| S2 | mu_cards.py | Copy missing unit cards into the aragon folders (ui\\units\\aragon\\#<dict>.tga and ui\\unit_info\\aragon\\<dict>_info.tga) for aragon-owned units. |
| S2 | mu_chars.py | Ork Mutates general/captain: use Mordor's orc general and captain (battle + strat map) for kwarezm. |
| S2 | mu_chars2.py | Ork Mutates general/captain, take 2: BOTET's Warhammer-size orc models instead of Mordor's small ones. |
| S2 | mu_recruit.py | Ork Mutates recruit lines (kwarezm): clone existing orc recruit lines + move the Black Orcs lines from Mordor (england) to kwarezm. |
| S2 | mu_siege.py | Ork Mutates siege: share Mordor's Ballista/Catapult with kwarezm. |
| S2 | mu_symbols.py | Ork Mutates (slot kwarezm) faction art from BOTET Orcs & Goblins (slot turks): banner symbol cell, menu shields, diplomacy logos, loading logo. |
| S2 | mu_textures.py | Audit + fix: every battle model used by an aragon-owned unit must have an `aragon` texture group (else invisible units). |
| S2 | nb.py |  |
| S2 | newregions_lib.py | Analysis of map_regions_.tga (user edit 2026-10-16) against the live map_regions.tga / descr_regions.txt. Shared by the B3 scripts. |
| S2 | newregions_names.py | Names for the 39 regions added in map_regions_.tga (key = region RGB). value = (Region name, settlement name). Region key = <name>_Province. |
| S2 | only_poland.py | B7: only Poland playable. Moves every other faction from `playable` to `nonplayable` in descr_strat.txt. |
| S2 | patch_bg2.py |  |
| S2 | patch_garrison.py |  |
| S2 | patch_garrison2.py |  |
| S2 | patch_garrison3.py |  |
| S2 | patch_imp_art.py |  |
| S2 | patch_imp_cav.py |  |
| S2 | patch_imp_tiers.py |  |
| S2 | patch_officers.py |  |
| S2 | ports_fix.py | B3 fix 2: four port markers were on sea tiles (engine: 'manually move this port ... in the sea'): Saraychik (442,104), Derbent (419,130), Rodosto (278 |
| S2 | rebel_round.py |  |
| S2 | rebels_beast.py | Move the 6 beast units to the slave (rebel) faction and swap them into descr_rebel_factions.txt. |
| S2 | recover_strat.py |  |
| S2 | regions_build.py | B3: build the map regions painted in map_regions_.tga (39 new regions + colour 1,1,1 wasteland). |
| S2 | religion_add.py | Add a new religion (descr_religions, lookup, text/religions.txt, `<name> 0` in every `religions {}` of descr_regions) and/or rename the display name o |
| S2 | rename_apply.py | B2 renames (text only; no slot/unit type/dictionary key changes). |
| S2 | rename_lib.py | Shared helpers for B2 renames (faction/unit display text). Text files are UTF-16 LE with BOM; delete the matching .strings.bin after writing. |
| S2 | rename_lublin.py | Rename the new region Lublin -> Lodz (descr_regions, descr_strat, region name text, campaign lookup, newregions_names.py). |
| S2 | rename_report.py | B2 dry run: report which unit display names would change, per owning faction. Writes rename_units_report.md in this folder. |
| S2 | retire_dunland.py | Undead roster step: the old Dunland-based units leave the Undead (slot cumans): ownership / era lines lose `cumans` (a unit left with no owner goes to |
| S2 | scan_free.py |  |
| S2 | script_delete.py |  |
| S2 | small_logo_fix.py | Diplomacy-screen small faction icons: SMALL_FACTION_LOGO_<FACTION> sprites (ui\shared.sd.xml pages, all culture folders + _mouseover) are replaced by  |
| S2 | snd_fix.py | Sound pass (A7) from the refreshed SOUND_AUDIT: (1) the new gun / siege / elephant units are added to the matching `unit` lists of descr_sounds_weapon |
| S2 | sound_audit.py |  |
| S2 | sound_probe.py |  |
| S2 | strat_beast.py | Campaign-map characters for the Forest Hordes / rebels: Forest Hordes (kievan_rus) general+heir -> BOTET `bestigor` strat model, captain -> BOTET `gor |
| S2 | strat_check.py |  |
| S2 | strat_orc_anim.py | Add BOTET's orc strat-map general skeleton (descr_skeleton block + 38 pack clips) to SS6.3. |
| S2 | svarta_art.py | Europa Individa art (B8.2): the ORIGINAL SS6bkp HRE art onto slot lithuania. Generalised from dc_art.py (B8.1): banner symbol cell, menu shields, dipl |
| S2 | svarta_sprites.py | Adds the Svartalfar logo sprites (FACTION_LOGO_SVARTA on stratpage_02 at 64,439-127,511; SMALL_FACTION_LOGO_SVARTA on shieldpage_01 at 120,124-145,154 |
| S2 | symbol_pad.py | Banner symbol sheets (banners\\symbolsN.tga + .tga.dds, 2x2 cells): keep every emblem inside its own cell so mip-mapping / filtering does not bleed in |
| S2 | undead_art.py | Europa Individa art (B8.2): the ORIGINAL SS6bkp HRE art onto slot lithuania. Generalised from dc_art.py (B8.1): banner symbol cell, menu shields, dipl |
| S2 | undead_rows.py |  |
| S2 | undead_trim.py | Undead roster trim (user 2026-10-21): drop Undead Banshees / Blood Knights / Cairn Wraiths / Necrarchs / Tomb Liche Priests units + the Chieftain; the |
| S2 | viewarea.py |  |
| S2 | viewarea2.py |  |
| S2 | viewarea3.py |  |
| S2 | waste_settlement.py | Test/fix: M2EX crashed in AI_GLOBAL_PRODUCTION_CONTROLLER::pr_region_production_type_get_new at the papal faction init after B3. |
| S1 | an_char.py |  |
| S1 | an_cur.py |  |
| S1 | an_dw.py |  |
| S1 | an_dw2.py |  |
| S1 | an_strat.py |  |
| S1 | anim_fix_headers.py |  |
| S1 | anim_formats.py |  |
| S1 | anim_headers.py |  |
| S1 | anim_merge.py | Merge BOTET skeletons (+ the animation clips they reference) into SS6.3's compiled animation DB. |
| S1 | animdb.py | Parser/writer for M2TW(M2EX) compiled animation DB: pack.idx/pack.dat and skeletons.idx/skeletons.dat |
| S1 | audit_tex.py |  |
| S1 | banner_hash.py |  |
| S1 | banner_preview.py |  |
| S1 | bkp_knights.py |  |
| S1 | bkpmodels.py |  |
| S1 | bkpspecs.py |  |
| S1 | bot_assets.py |  |
| S1 | botet_blocks.py |  |
| S1 | botet_raw.py |  |
| S1 | botet_research.py |  |
| S1 | bt_case_fix.py |  |
| S1 | bt_officers.py |  |
| S1 | char_check.py |  |
| S1 | check_assets.py |  |
| S1 | chk_anim.py |  |
| S1 | chk_bm.py |  |
| S1 | chk_nc.py |  |
| S1 | chk_nc2.py |  |
| S1 | chk_nc3.py |  |
| S1 | chk_nc4.py |  |
| S1 | chk_sk.py |  |
| S1 | chk_sk2.py |  |
| S1 | chk_sk3.py |  |
| S1 | chk_ug.py |  |
| S1 | chk_ug2.py |  |
| S1 | dbg.py |  |
| S1 | dc_chars.py |  |
| S1 | dn_check.py |  |
| S1 | dw_camp_inspect.py |  |
| S1 | dw_fix_moors_rec.py |  |
| S1 | dw_header_revert.py |  |
| S1 | dw_mixsurvey.py |  |
| S1 | dw_shields.py |  |
| S1 | dw_strat_fix.py |  |
| S1 | dw_strat_fix2.py |  |
| S1 | dw_validate.py |  |
| S1 | dwarf_assets.py |  |
| S1 | dwarf_campaign.py | Section 4b: make Erebor (moors), Khazad-dum (norway) and Ered Luin (hungary) real campaign factions in SS6.3. |
| S1 | dwarf_chars.py | Add extra characters (generals + a diplomat) to Erebor, Khazad-dum and Ered Luin. usage: python dwarf_chars.py [--apply] [--restore] |
| S1 | dwarf_check2.py |  |
| S1 | dwarf_edb.py | Section 4c: recruit slots for the dwarf factions in export_descr_buildings.txt. |
| S1 | dwarf_models.py |  |
| S1 | dwarf_ownership.py | Make ownership of moors/norway/hungary dwarf-only. usage: python dwarf_ownership.py [--apply] [--restore] |
| S1 | dwarf_stats.py |  |
| S1 | dwarf_units.py |  |
| S1 | edb_clean.py |  |
| S1 | edb_mismatch.py |  |
| S1 | edu.py |  |
| S1 | exe_strings.py |  |
| S1 | fac_table.py |  |
| S1 | facnames.py |  |
| S1 | fe_buttons_dc.py | Replace SS6.3 faction-select shield buttons (menu\\symbols\\fe_buttons_24/48) with D&C art, fitted to the SS6.3 size (no stretching). |
| S1 | fe_inspect.py |  |
| S1 | final_edits.py |  |
| S1 | findunits.py |  |
| S1 | fix_generals.py |  |
| S1 | fix_hraxe.py |  |
| S1 | fix_hu.py |  |
| S1 | fix_offtex.py |  |
| S1 | fix_offtex2.py |  |
| S1 | fix_offtex3.py |  |
| S1 | fix_title.py |  |
| S1 | fix_ug_counts.py |  |
| S1 | flag_inspect.py |  |
| S1 | flag_tex.py |  |
| S1 | flags_dc.py | Replace SS6.3 strat-map flag textures (models_strat\\textures\\#banner_symbol_*) with Divide_and_Conquer art, mapped by faction name. |
| S1 | gen_bkp.py | Backport SS6bkp knight models and create mixed European knight mercenary units in SS6.3. |
| S1 | gen_botet.py | Section 5: port BOTET 'Thunderers' (dwarf gunners) and 'Black Orcs' into SS6.3 (units, models, assets, text, cards, recruit lines). |
| S1 | gen_dwarves.py | Port Divide_and_Conquer dwarf units (Erebor/moors, Khazad-dum/norway, Ered Luin/hungary) into SS6.3. |
| S1 | gen_dwmix.py | Mixed dwarven mercenary units (Poland only), with armour-upgrade tiers. |
| S1 | gen_mixed.py | Create mixed-model mercenary units (soldiers block) in SS6.3. |
| S1 | gen_ug.py | Add armour-upgrade tiers to the 26 mixed units + give every model they use a poland texture group. |
| S1 | import_dcgen.py |  |
| S1 | log_factions.py |  |
| S1 | log_factions2.py |  |
| S1 | log_strat_errors.py |  |
| S1 | log_summary.py |  |
| S1 | log_u1406.py |  |
| S1 | log_u1617.py |  |
| S1 | log_unit1404.py |  |
| S1 | log_unit_fatal.py |  |
| S1 | logo_preview.py |  |
| S1 | logo_sprites.py |  |
| S1 | logos_dc.py | Replace SS6.3 faction logos (diplomacy/campaign UI) with Divide_and_Conquer art, mapped by faction *name*. |
| S1 | mdb.py |  |
| S1 | mdb_tails.py |  |
| S1 | mixreport.py |  |
| S1 | mixspecs.py |  |
| S1 | move_units.py |  |
| S1 | packidx_probe.py |  |
| S1 | packidx_probe2.py |  |
| S1 | packidx_probe3.py |  |
| S1 | poland_only.py | Restrict the 26 new mixed mercs to Poland: ownership=poland, pools only in a new Gdansk pool + Poland pool, religions { polish }. |
| S1 | pools_by_faction.py |  |
| S1 | rebel_own.py |  |
| S1 | scan_packs.py |  |
| S1 | skel_blob.py |  |
| S1 | skel_check.py |  |
| S1 | smf_diff.py |  |
| S1 | spain_block.py |  |
| S1 | strat_blank.py |  |
| S1 | strat_bytes.py |  |
| S1 | strat_cmp.py |  |
| S1 | strat_dead_cmp.py |  |
| S1 | strat_experiment.py |  |
| S1 | strat_fix_dead_order.py |  |
| S1 | strat_offsets.py |  |
| S1 | strat_owners.py |  |
| S1 | strat_port.py |  |
| S1 | strat_ssbkp.py |  |
| S1 | symbols_map.py |  |
| S1 | texhelp.py |  |
| S1 | tga_fix.py |  |
| S1 | tga_fix2.py |  |
| S1 | thund_poland.py |  |
| S1 | tile_probe.py |  |
| S1 | ug_add_models.py |  |
| S1 | ug_fix_order.py |  |
| S1 | ug_models_check.py |  |
| S1 | ug_remove_lines.py |  |
| S1 | ug_survey.py |  |
| S1 | unitmodels.py |  |
| S1 | who_holds.py |  |
| S2 | gen_lucium.py | Lucium_Europe pull (2026-10-23): 45 units owned by poland/england -> SS6.3, owner poland; --restore. Then luc_recruit.py (recruit lines in the 4 school buildings, --restore) and audit_fac.py poland. Two models' skeleton MTW2_Fast_Rifle was patched to MTW2_Fast_Musket by hand in the modeldb (not scripted). |
| S2 | luc_recruit.py | Recruit lines (no gating, marked `; LUCIUM`) for the Lucium units in polish/roman/british/burgher_nation, all levels. |

## Terminology migration 2026-12-04 (`_session_tools/terminology/`)

Plan `docs/TERMINOLOGY_MIGRATION_PLAN.md`; glossary in `docs/TECHNICAL_NOTES.md`. The step scripts are one-shot (dry run by default, `--apply` writes); the gates and `unit_names.py` are for reuse.

| file | purpose |
|---|---|
| common.py | Shared helpers: paths, `load` / `save` (encoding aware, never translates newlines, one-time backup into `data/_backup_terminology_2026-12-04/`, deletes the `.strings.bin` cache), `text_entries`, `scope_files`. |
| gate.py | READ-ONLY gate: counts a regex per scope (text data modeldb strat script tools docs) with an allow-list; exit code 1 when hits remain. `python gate.py "papal_states" -s strat,script -l 3`. |
| unit_names.py | READ-ONLY unit display-name loader + classifier (A other people, B banished power, C Middle-earth place on a roster outside Middle-earth, E broken / duplicate, P no people). Must report `flagged 0`. `python unit_names.py [faction] [--roster f] [--people]`. |
| textgrep.py | READ-ONLY search of a UTF-16 text file by key and / or value regex (run with PYTHONIOENCODING=utf-8). |
| textedit.py | Library: `set_values` / `sub_values` change only the VALUE of `{key}` lines in a UTF-16 text file; each line keeps its ending; duplicate keys are all set. |
| logdiff.py | Compares the game log with `baseline_log.txt` (new error kinds) and keeps `log_<name>.txt`. |
| shapes.py | Inventory helper used while planning: the forms in which an id occurs per file. |
| step0_prep.py | Step 0: backups and baseline. |
| step2_pope.py / step2_scripts.py / step2_triggers.py | Item 2: the papal (Mordor) faction leaves descr_strat / win conditions / campaign_script / scripts; trait and ancillary triggers with a positive papal condition removed. |
| step3a_hidden.py / step3_ids.py | Item 3: hidden resource `noldor` -> `slot_denmark`, then the ids that `rename_slot2.py noldor galadhrim` does not cover (Blood_Galadhrim, crown_galadhrim, script files). |
| step4_assets_scripts.py / step4c_tools.py / step4c_data.py | Item 4: after `rename_slot2.py eregion noldor`: symbol / banner files, scripts, 44 tool .py files and 12 tool input files (`converted_data_files.txt`) converted with ONE simultaneous mapping. Converted tools carry a marker line: never convert twice. |
| step5_religions.py / step5_tools.py | Item 1 ids: catholic -> orcish, orthodox -> elvish, islam -> eneidain, pagan -> southron in 13 data files, religions.txt keys, `Combat_V_Religion_<id>` attributes; 20 tool files. `--only <id>`, `--reverse`. |
| step6a_buildings.py | Display text: temple chains (one name per level for all five culture variants), guilds, wonders, prose fixes in export_buildings.txt. The name tables are at the top: edit and rerun to rename. |
| step6b_expanded.py / step6c_menu.py | Display text: expanded.txt (battle / victory strings, priest titles, agent prefixes, named-general titles) and the faction names / descriptions of the menu. |
| step6d_traits_anc.py | Display text of traits, ancillaries (renamed IN PLACE: ancillaries are saved by position) and the character names that were Nazgul / Sauron / Saruman. |
| step6f_units.py | Item 5: unit names per roster (tables `roster(...)`), people prefix for single-owner units; rebuilds `docs/UNIT_RENAMES_2026-12-04.md` from backup-vs-current. Idempotent. |
| step6g_descriptions.py | Item 5c: unit descriptions: roster word fixes, sentences naming a banished power removed, "Middle-earth" -> "the known world" outside Middle-earth. Idempotent. |
| step8_docs.py | This documentation pass (history notes, glossary, this section). |
| step7_standing.py | Soak fix: removes the pope triggers of descr_faction_standing.txt whose condition names the papal faction (they logged `TargetFactionType: faction not found`). |
| fix1_tool_data.py | Review fix: tool data that stores modeldb text (head_swap.json, me_protectorates_manifest.json, me_build/guns_stage) converted LENGTH-AWARE (`6 noldor` -> `9 galadhrim`). |
| fix2_text.py | Review fix: small literal repairs (ruler title, unused text keys, dev hooks, tool comments, doc ids). Each must match exactly; a second run changes nothing. |
| check_text_integrity.py | READ-ONLY: every edited file in data/text against its backup: BOM, line ends, lost / duplicated keys, control characters, leading blanks, emptied values. |
| LEDGER.md | Record of every step, gate result and ruling of the migration. |
| difficulty_levels.py | 2026-12-04: SavageAI db (descr_campaign_ai_db_ex.xml) for M2EX's 8 campaign levels: every decision with a difficulty bound is split so very_easy follows easy, extreme+hell follow very_hard, fair follows medium (M2EX numbers easy 0, medium 1, hard 2, very_hard 3, very_easy 4, extreme 5, hell 6, fair 7). NOT re-runnable (marker). Pairs with script/ss63/difficulty.nut (counter ss63_difficulty for descr_faction_standing + Ai_Boost traits). Backup data/_backup_difficulty_2026-12-04. |
