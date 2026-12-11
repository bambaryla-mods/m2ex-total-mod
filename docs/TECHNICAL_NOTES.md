# SS6.3 technical notes (how things are done here) - consolidated 2026-10-21

The realized plans and proposals are in `_archive_plans\`. Active docs: `HANDOFF_2026-10-21.md` (state + updates), `PLAN_NOVEMBER.md` (wish list), `PROPOSAL_traits_ancillaries_2026-10-21.md`, `DESIGN_escalation_tiers_2026-10-14.md` (approved, not implemented). Tool index: `_session_tools\README.md`.

## Working rules
- Every generator: dry run by default, `--apply` writes, most have `--restore` (snapshot dir `snap_*` next to the script). **Never `--restore` over a file that later scripts also edited** (descr_strat lost two factions once); diff snapshot vs live first or patch in place.
- Never edit data while the game runs (`tasklist | grep -i m2ex`); launch via `Start-Process 'Stainless Steel 6.3.bat'` with working dir `mods\SS6.3`.
- Log: `Medieval II Total War\system.log.txt`; crash reports in `reports\*.txt` (stack names the failing function). `accent_types: wrong number of factions` is harmless.
- Files edited by MSYS `sed -i` lose their CRs (LF only). The game accepts LF; scripts detect the newline (`'\r\n' in text`).
- Python in this shell: heredocs mangle backslashes - use the Write/Edit tools or forward slashes / `chr(92)`; regex with `(?ms)` and `.*` can run across units, use `(?m)`.

## Adding a faction slot (engine limit 31)
1. `add_faction*.py`: descr_sm_factions, descr_strat (faction block + `nonplayable` + diplomacy via `diplomacy.py`), descr_names + text names, descr_character, descr_model_strat, standing, sound/music/movies/lbc/offmap lists, win conditions, banner/menu-symbol/captain-card/strat-flag files.
2. Units: `gen_<x>.py` (1:1 ports from BOTET with their armour tiers, officers, cards, mounts) -> `audit_fac.py <slot>` (texture groups for every model incl. descr_character general/captain) -> `dc_recruit.py <key>` (recruit lines cloned from comparable units) -> art scripts (banner cell in `banners\symbolsN.tga`, 4 cells per sheet, logo sprites in `ui\*.sd.xml`).
3. Campaign: arrival via `gen_arrivals.py` PLAN (spawn_army with a named leader/heir for a dead faction, `give_settlement`, garrison via `create_unit`, bodyguard unit first), start towns to rebels via `gen_emerge.py`.
4. Mercenaries: pools in `descr_mercenaries.txt` (see below). Traits/ancillaries: `gen_traits_rel.py`.

## EDU / unit rules learned
- Faction units must not have `mercenary_unit`; pool units are normal faction-owned units (pool lines are NOT limited by ownership - use `religions { x }`).
- Field order: stat_heat, stat_ground, stat_mental, stat_charge_dist, stat_fire_delay, stat_food, stat_cost, [stat_stl], armour_ug_levels, armour_ug_models, ownership. Mixed-model (`soldiers {}`) units have no officers and no armour_ug lines.
- Missile range must be <= the projectile's own maximum (clamp to the SS6.3 observed max); a missing projectile/engine/skeleton name kills the load - the generators print them in the dry run.
- Units with a `null` rider model + mount (BOTET hounds) crash battles; flying mounts and the harpy skeleton are unreliable. Skip them.
- A general attaches to the FIRST unit of an army (bodyguard with `general_unit`).

## Models / animations
- `battle_models.modeldb` blocks need a texture group per faction slot used by the owning units (`audit_fac.py` adds them; also covers descr_character `battle_model`). Missing group = "no texture for model X and faction Y" load crash.
- Missing BOTET skeletons are merged into the compiled animation DB with `anim_merge_*.py` (appends clips to pack.dat; keeps a backup; deletes aninterp.cache).
- Mounts: copy the descr_mount block (renamed) + import the mount model block.
- A `.spr` sprite and its `_000.texture` companions must be copied together (renamed `bt_` when the name collides).

## Campaign script
- Arrival/wave blocks are generated: `gen_arrivals.py` (restores from `snap_arrivals`), `gen_undead.py` (own marked block, re-runnable, run AFTER gen_arrivals). `spawn_army` on a settlement tile fails; use free tiles >= 4 from settlements and `create_unit <town>, <unit>, num N, exp E, arm A, wep W` for garrisons.
- Dead factions: `dead_until_resurrected` after `ai_label`; the engine shows a "faction destroyed" popup for each at turn 1 (cannot be suppressed from data).
- Events: `descr_events.txt` (date order!) + `text\historic_events.txt` (`{NAME_TITLE}`/`{NAME_BODY}`; delete the `.strings.bin` cache after editing) - `gen_events.py`.
- `link_faction_ai` lines exist per faction in each of the four difficulty blocks (new factions must be added: `ai_links.py`).

## Mercenaries (run in this order)
`gen_merc_rework.py` (lore-split pools from the original snapshot, no gating, orc mercs for `orcish`, the id that was `catholic` until 2026-12-04) -> `gen_merc_undead.py` (`religions { evil }`) -> `gen_merc_costs.py` (special mix prices + tiers) -> `gen_merc_tier_all.py` (tiers for the rest). Tiers: cheap = many + fast refill, elites = 1 + slow, cavalry/siege one tier scarcer.

## Religions / traits
- Religion ids were renamed 2026-12-04 (see the terminology section at the end): `orcish` = the ORCS (was `catholic`), `elvish` (was orthodox), `eneidain` (was islam), `southron` (was pagan). Trait/ancillary logic groups, named after the ORIGINAL Stainless Steel tokens: catholic-logic = polish, imperial, european; islam-logic = eneidain, orcish, rhun; orthodox-logic = elvish, northmen, dwarves; pagan-logic = southron, beastmen, evil. `gen_traits_rel.py` (from `snap_traitsrel`). Catalogs: `ANCILLARIES_CATALOG.md`, `TRAITS_CATALOG.md`.

## Slot map (internal -> lore; written 2026-10, names of that time: "denmark Noldor" is today's `galadhrim`, Mordor / Isengard / Dark Lord are gone, see the terminology section at the end)
gondor Gondor (was slot sicily until 2026-10-25, rename_slot.py), byzantium Arnor, turks Eriador, scotland Dale, milan Rohan, venice Rhun, spain Harad, egypt Eldar, mongols Sindar, denmark Noldor, aragon Dol Amroth, hungary Ered Luin dwarves, moors Erebor, norway Khazad-dum dwarves, england Mordor (Clans of Uruks), france Isengard (Yrch), hre Goblins, portugal Ondonti, kwarezm Tanarukk, cumans Undead, poland Commonwealth (only playable), lithuania Europa Individa, russia Thorns, timurids Adunaim, teutonic_order Dominion, kievan_rus Forest Hordes, jerusalem Imperium of Man, papal_states Dark Lord, svarta Svartalfar, daemon Hell Host, slave rebels.

## Poland schools: castle/city twins, Auxilia, lore resources (2026-10-23)
EDB level lines accept only `city` or `castle`, so a school in both settlement types = two buildings (`X` + `X_city`/`X_castle`). Hidden resources `lore_*` are in the EDB header line and in the 7th line of each descr_regions block. See HANDOFF UPDATE 9, `gen_auxilia.py`.

## Slot rename 2026-10-25
`_session_tools/rename_slot.py` renamed slot `sicily` -> `gondor` (same position 2, so events.dat accent table untouched). Renames the key and engine-derived names only (EDU/EDB/strat/script/text keys `{GONDOR}`, `EMT_GONDOR_*`, modeldb+attsetdb texture-group keys, ui/units|unit_info folders, menu symbols, captain cards, eventpics, vc_ pics); explicit paths (sprites, unit/strat/banner textures, FACTION_LOGO_SICILY, Sicily_Intro/Initial_Advice keys, trait names like RulerOfSicily) keep their old names. Snapshot + `--restore`: `snap_gondor`. Old saves incompatible.

## Slot rename 2026-10-25 (all factions)
`_session_tools/rename_slot2.py <old> <new> [--apply|--restore]` (snapshot `snap_rename_<old>`, ~600 MB total, delete when happy). Slot keys are now: rhun(venice) gondor(sicily) rohan(milan) noldor(denmark) eldar(egypt) dale(scotland) undead(cumans) hell(daemon) silvan(mongols) eriador(turks) yrch(france) uruks(england) ondonti(portugal) commonwealth(poland) arnor(byzantium) norgebor(moors) thorns(russia) harad(spain) alpenluin(hungary) amroth(aragon) europa(lithuania) dominion(teutonic_order) adunaim(timurids) laconum(norway) imperium(jerusalem) tanarukk(kwarezm). Also hre->goblins, kievan_rus->forest, svarta->svart. Unchanged (user: special rules): papal_states, slave. Position order untouched (events.dat accent table). Also renamed: `Combat_V_Faction_<X>` effects, `blockset/textures/faction_variations/<x>`, `models_strat/residences/faction_variants/<x>`, `ui/unit_models/<x>`. Old saves are incompatible.

## Terminology: ids and shown names (2026-12-04)
Result of `docs/TERMINOLOGY_MIGRATION_PLAN.md` (record: `_session_tools/terminology/LEDGER.md`). Table built from the live `descr_sm_factions.txt` and `text/expanded.txt` by `terminology/step8_docs.py`.

**The two words that were confused.** `galadhrim` is the good elven realm shown as "Galadhrim" (engine slot denmark; its id was `noldor` until 2026-12-04). `noldor` is the supremacist elven state shown as "Noldor" (its id was `eregion`). In any file, tool or doc dated before 2026-12-04 the id `noldor` means the Galadhrim and `eregion` means the Noldor. Eregion is now only a PLACE (Eregion_Province, the settlement, "Lordship of Eregion").

**Religion ids** (`descr_religions.txt`): `orcish` (was catholic; shown "Orcs"), `elvish` (was orthodox; "Elves"), `eneidain` (was islam; "Eneidain"), `southron` (was pagan; "Southmen"), `heretic` (kept: the engine binds the name; "Others"), then dwarves, polish, evil, northmen, rhun, european, beastmen, imperial, angmari (unchanged). The engine derives trait attribute names from the id (`Combat_V_Religion_<id>`), so a religion rename must rename those too. The SavageAI label for the orc factions is `orcish` as well. Ids that only CONTAIN an old word (building chains `temple_catholic`, `temple_orthodox`, `temple_muslim`, traits, triggers, XML attributes such as `is_protectorate_of_catholic`) were NOT renamed.

**The papal slot.** `papal_states` still exists in `descr_sm_factions.txt` (the engine needs the slot) but owns nothing, is not in `descr_strat.txt`, and is shown as "Unused Realm". The hidden resource `papal_states` in `descr_regions.txt` is unrelated to the faction and stays.

**Banished from displayed names and unit descriptions:** Sauron, the Dark Lord, Nazgul, Witch-king, Khamul, Saruman, Isengard, the White Hand, Tolkien deities (Melkor, Valar, Elbereth, Eru, Mahal, Orome), and real religion names (church, mosque, Islam ...). Mordor, Eregion, Lothlorien and Isengard remain as PLACES on the map (the settlement Isengard, "Lordship of Isengard"); Isengard is banished only from unit names and unit descriptions. Gate for unit names: `python _session_tools/terminology/unit_names.py` must report `flagged 0`.

**Unit name rule.** A unit name carries its people (or one of the roster's own sub-people words) and never another faction's people; Middle-earth place names only on rosters that live in Middle-earth (adunaim, lindon, noldor, dunland, variags, anduin, duergar, scros). List of the 389 renames: `docs/UNIT_RENAMES_2026-12-04.md`.

**Cultures** are vanilla engine ids and were not renamed: orcs / elves / harad / rhun / variags / forest = `middle_eastern`; Eneidain, dwarves, slave = `southern_european`; Northmen, undead, hell, angmar, rhudaur = `eastern_european`; commonwealth, europa, imperium = `northern_european`. Building level text keys are `<level>_<culture>`.

**Culture follows the conqueror** (`script/ss63/culture_shift.nut`, 2026-12-04): a settlement that changes hands converts to its new owner's culture (town plan, walls, card art) once that owner has held it `HOLD` = 5 turns. It applies to every faction and to secondaries too. The engine call is `Settlement.planFactionId = owner.id`. Settlements already on a foreign plan when the module first ran keep it.

| Id | Shown as | Religion id | Culture | Id before 2026-12 | Lore origin (`lore.md`) |
|---|---|---|---|---|---|
| rhun | Rhûn | rhun | middle_eastern |  | Another Earth; Central Asia |
| gondor | Gondor | eneidain | southern_european |  | Eneidain; Italy |
| rohan | Rohan | northmen | eastern_european |  | Northmen; eastern Europe |
| papal_states | Unused Realm | orcish | middle_eastern |  | dormant engine slot: owns nothing, never appears (was Mordor until 2026-12-04) |
| galadhrim | Galadhrim | elvish | middle_eastern | noldor | Another Earth by way of Numerica; Portugal |
| eldar | Eldar | elvish | middle_eastern |  | Elves of Europe; France |
| dale | Dale | northmen | eastern_european |  | Northmen |
| undead | Undead | evil | eastern_european |  | rise with no known cause |
| hell | Hell Host | evil | eastern_european |  | beneath the far south of Harad |
| silvan | Sindar | elvish | middle_eastern |  | Elves of Europe; Britain |
| eriador | Eriador | northmen | eastern_european |  | Northmen; Georgia |
| yrch | Yrch | orcish | middle_eastern |  | Another Earth; central Numerica |
| goblins | Goblins | orcish | middle_eastern |  | Another Earth; India |
| uruks | Uruks | orcish | middle_eastern |  | Another Earth; northeastern Numerica |
| ondonti | Ondonti | orcish | middle_eastern |  | Another Earth; east of the Urals |
| commonwealth | Poland | polish | northern_european |  | a dying Earth; Prussia and Pomerania |
| arnor | Arnor | eneidain | southern_european |  | Eneidain; Iberia |
| norgebor | Norgebor | dwarves | southern_european |  | Another Earth; Norway |
| thorns | Thorns | northmen | eastern_european |  | Northmen |
| harad | Harad | southron | middle_eastern |  | southern Arabia |
| alpenluin | Altishar-Luin | dwarves | southern_european |  | Another Earth; Tarim Basin |
| amroth | Dol Amroth | eneidain | southern_european |  | Eneidain |
| europa | Europa | european | northern_european |  | an Earth much like ours |
| forest | Forest Hordes | beastmen | middle_eastern |  | native |
| dominion | Angmar | angmari | eastern_european |  | Another Earth; far west of Numerica |
| adunaim | Adunaim | eneidain | southern_european |  | Middle-earth; Belfalas |
| laconum | Lacon-Um | dwarves | southern_european |  | Another Earth; Greece |
| svart | Svartálfar | dwarves | southern_european |  | Another Earth; Numerica |
| imperium | Imperium | imperial | northern_european |  | Another Earth; Judea |
| tanarukk | Tanarukk | orcish | middle_eastern |  | Another Earth; Kalmar, Gotland, Livonia |
| lindon | Lindon | elvish | middle_eastern |  | Middle-earth; holds Mordor (the land) |
| noldor | Noldor | elvish | middle_eastern | eregion | Middle-earth; Arthedain, Bree, Evendim |
| scros | Scros | orcish | middle_eastern |  | Middle-earth; Blue Crags of Ered Luin |
| duergar | Duergar | dwarves | southern_european |  | Middle-earth; north of the Sea of Rhûn |
| dunland | Dunland | northmen | eastern_european |  | Middle-earth |
| variags | Variags | rhun | middle_eastern |  | Middle-earth; Khand |
| anduin | Anduin Vale | northmen | eastern_european |  | Middle-earth |
| rhudaur | Rhudaur | angmari | eastern_european |  | Another Earth; Northmen stock |
| slave | Rebels | heretic | southern_european |  | - |
