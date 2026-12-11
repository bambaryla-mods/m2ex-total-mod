# Terminology migration plan

> Status (2026-12-04): EXECUTED, all five items. Owner's answers: Q1 the Mordor faction leaves the map; Q2 yes (Nazgul, Witch-king, Khamul, Saruman, Isengard too); Q3 Papal protectorate and knightly orders stay; Q4 no Tolkien deity in displayed names; Q5 religion ids renamed; Q6 the Eregion dominion is shown as Noldor; Q7 unit names in full (5a + 5b + 5c). Record of every step and ruling: `_session_tools/terminology/LEDGER.md`. Renamed units: `docs/UNIT_RENAMES_2026-12-04.md`. The ids in sections 2 to 6 below are the ones BEFORE the rename; the current glossary is in `docs/TECHNICAL_NOTES.md`.

**Owner's answers, 2026-12-04 (execution started the same day; ledger: `_session_tools/terminology/LEDGER.md`):**

1. The Mordor / papal faction goes away (option 2B).
2. "Sauron" includes the Nazgûl, Witch-king, Khamûl and Saruman / Isengard in unit names: yes.
3. The Papal protectorate and the ten knightly orders do not count as real religion names: agreed.
4. Tolkien deities are NOT fine as the faiths (they are not used in ids, so only display text is affected).
5. Religion ids are renamed too.
6. The "Eregion" dominion becomes "Noldor".
7. Unit-name cleanup: full (5a, 5b and 5c).

Date: 2026-12-04. Status: PLAN ONLY. Nothing in the mod was changed while writing this; no tool in `_session_tools/` was run and the game was not started. Every count below comes from read-only greps and parses on that date, so treat them as sizes, not exact totals.

The owner's five items:

1. Get rid of real religion names.
2. Get rid of the pope / Sauron.
3. Rename Noldor to Galadhrim.
4. Rename Eregion to Noldor.
5. Clean up the unit names so they actually reference their lore.

Old saves are not a constraint. Everything here assumes a new campaign after each data step.

## 1. Summary

**What I found that changes the shape of the job**

- **Items 3 and 4 are already done on screen.** Since 2026-11-25 the faction with the internal id `noldor` is shown as "Galadhrim" (Portugal, Celeborn), and the faction with the id `eregion` is shown as "Noldor" (Arthedain, Bree, Evendim). What is left is the internal ids, which still say the opposite of what the player sees, plus a few dozen leftover strings.
- **The word `noldor` currently has three meanings inside the mod**: the Galadhrim faction (the faction id and everything keyed on it), the Eldar faction (two ancillaries, two unit types, several models) and the new Noldor (realm ruleset, letter group, some unit types). This is the collision the owner asked about, and it is handled in section 5.
- **The pope is a faction called `papal_states`, shown as "Mordor" and led by "The Dark Lord" (Sauron).** It holds one town (Syracuse), is not playable and is not in `lore.md`. Crusades, jihads, inquisitors, heretics and priests are already switched off, so the papal machinery that still runs is small: the faction itself, and papal standing and missions among the AI orc factions.
- **Religion names shown to the player are already fictional** (Orcs, Elves, Eneidain, Southmen and so on). The real names survive in the internal ids (`catholic`, `orthodox`, `islam`, `pagan`, `heretic`), in the building chains, and in a lot of unedited vanilla text (churches, masjids, bishops, cardinals).
- **Item 5**: 2,184 unit types exist. The Commonwealth and protectorate rosters already follow naming rules the owner set. The problems sit in the Middle-earth rosters imported from other mods: about 124 units flagged by a strict check, about 160 with a broad one.

**Recommended decisions (each is an owner question in section 10)**

| Item | Recommendation |
|---|---|
| 1 | Finish the display text for every culture variant. Rename the four real-named religion ids to `orcish`, `elvish`, `eneidain`, `southron` only after an in-game probe passes; keep `heretic`. Leave building level ids alone. |
| 2 | Take `papal_states` out of the campaign and drop its papal role, keep the slot dormant, and purge Sauron / Dark Lord / pope text. Gated by a probe, because a campaign with `catholic` factions and no pope is supported by the engine but unproven in this mod. |
| 3 | Rename the id `noldor` to `galadhrim` everywhere, then resolve every surviving "noldor" identifier to its true owner. |
| 4 | Only after 3 is verified and the game has been launched once with no `noldor` faction: rename the id `eregion` to `noldor`. The place Eregion (province, settlement, realm) keeps its name. |
| 5 | A written naming rule, applied in three stages: certain errors first, Middle-earth place names second, full convention sweep last. |

**Size of the job**

| Item | Size |
|---|---|
| 1, display | about 320 building text keys, 117 agent titles, a decision on about 1,900 vanilla religious words in 20 text files |
| 1, ids | about 6,600 token occurrences in 10 data files, almost all in three files; about 30 tools to update |
| 2 | about 200 hand-checked lines in campaign files, 22 script lines in 12 files, about 120 text keys; the bulk (modeldb, EDB faction lists) stays untouched under the recommended option |
| 3 | about 7,600 occurrences in data (6,600 of them in the model database, tool-handled), 650 unit card files in two folders, 114 script hits in 13 files, 190 tool hits in 45 files |
| 4 | about 12,900 occurrences in data (11,900 in the model database), 68 unit card files, 72 script hits, 92 tool hits |
| 5 | 124 units in stage 5a and 5b, up to about 1,100 names to review in 5c |

## 2. Glossary: internal id to display name

This table is the reference for everything below. "Id" is what the data files say; "shown as" is what the player reads.

| Id | Shown as | Religion id | Lore origin (`lore.md`) |
|---|---|---|---|
| rhun | Rhûn | rhun | Another Earth; Central Asia |
| gondor | Gondor | islam | Eneidain; Italy |
| rohan | Rohan | northmen | Northmen; eastern Europe |
| papal_states | Mordor | catholic | not in lore (engine placeholder) |
| **noldor** | **Galadhrim** | orthodox | Another Earth by way of Numerica; Portugal |
| eldar | Eldar | orthodox | Elves of Europe; France |
| dale | Dale | northmen | Northmen |
| undead | Undead | evil | rise with no known cause |
| hell | Hell Host | evil | beneath the far south of Harad |
| silvan | Sindar | orthodox | Elves of Europe; Britain |
| eriador | Eriador | northmen | Northmen; Georgia |
| yrch | Yrch | catholic | Another Earth; central Numerica |
| goblins | Goblins | catholic | Another Earth; India |
| uruks | Uruks | catholic | Another Earth; northeastern Numerica |
| ondonti | Ondonti | catholic | Another Earth; east of the Urals |
| commonwealth | Poland | polish | a dying Earth; Prussia and Pomerania |
| arnor | Arnor | islam | Eneidain; Iberia |
| norgebor | Norgebor | dwarves | Another Earth; Norway |
| thorns | Thorns | northmen | Northmen |
| harad | Harad | pagan | southern Arabia |
| alpenluin | Altishar-Luin | dwarves | Another Earth; Tarim Basin |
| amroth | Dol Amroth | islam | Eneidain |
| europa | Europa | european | an Earth much like ours |
| forest | Forest Hordes | beastmen | native |
| dominion | Angmar | angmari | Another Earth; far west of Numerica |
| adunaim | Adunaim | islam | Middle-earth; Belfalas |
| laconum | Lacon-Um | dwarves | Another Earth; Greece |
| svart | Svartálfar | dwarves | Another Earth; Numerica |
| imperium | Imperium | imperial | Another Earth; Judea |
| tanarukk | Tanarukk | catholic | Another Earth; Kalmar, Gotland, Livonia |
| lindon | Lindon | orthodox | Middle-earth; holds Mordor (the land) |
| **eregion** | **Noldor** | orthodox | Middle-earth; Arthedain, Bree, Evendim |
| scros | Scros | catholic | Middle-earth; Blue Crags of Ered Luin |
| duergar | Duergar | dwarves | Middle-earth; north of the Sea of Rhûn |
| dunland | Dunland | northmen | Middle-earth |
| variags | Variags | rhun | Middle-earth; Khand |
| anduin | Anduin Vale | northmen | Middle-earth |
| rhudaur | Rhudaur | angmari | Another Earth; Northmen stock |
| slave | Rebels | heretic | - |

All elf factions use the culture `middle_eastern`. Cultures are vanilla engine ids and are not renamed by this plan.

## 3. Item 1: real religion names

### 3.1 How it exists now

**Religion ids** (`data/descr_religions.txt`, in order): catholic, orthodox, islam, pagan, heretic, dwarves, polish, evil, northmen, rhun, european, beastmen, imperial, angmari. Five are real-world names.

**Display names** (`data/text/religions.txt`) are already fictional.

The engine looks four of them up by name. `docs/m2ex_api_2026-11-18` documents `Crusade.catholicReligionId` ("religion index of 'catholic', or -1"), `hereticReligionId`, `orthodoxReligionId` ("or -1 when the mod has no such religion") and `Jihad.muslimReligionId` (for "islam"). After a rename those lookups return -1. Whether the game then runs cleanly is not determined, and it is the main risk of this item.

What is already off: `crusade_called_start_turn 9999`, `jihad_called_start_turn 9999`, maximum heretics, witches and inquisitors all 0 (`data/descr_campaign_db.xml`), and no building recruits priests (66 `agent_limit priest` lines but no `agent priest` line in `data/export_descr_buildings.txt`).

### 3.2 Mapping table

| Current id | Shown as | What it represents | Held by | Engine binds the name | Proposed id | Proposed display |
|---|---|---|---|---|---|---|
| catholic | Orcs | the orc faith ("Shrines of Melkor") | papal_states, yrch, goblins, uruks, ondonti, tanarukk, scros | yes (crusades, pope) | `orcish` | Orcs (keep) |
| orthodox | Elves | the elven faith ("Groves of Song") | noldor, eldar, silvan, lindon, eregion | yes, but absence is documented as allowed | `elvish` | Elves (keep) |
| islam | Eneidain | the faith of the Men of the West ("Temples of the Faithful") | gondor, arnor, amroth, adunaim | yes (jihad) | `eneidain` | Eneidain (keep) |
| pagan | Southmen | the Haradrim faith ("Sun Shrines") | harad | no | `southron` | Southmen (keep) |
| heretic | Others | rebels and the unconverted | slave | yes | keep `heretic` | Others (keep) |
| dwarves, polish, evil, northmen, rhun, european, beastmen, imperial, angmari | Dwarves, Polish, Undead, Northmen, Rhun, European, Beastmen, Imperial Creed, Angmari | already fictional | - | no | no change | no change |

The proposed ids follow the existing people-noun convention and were checked for collisions: `orcish`, `elvish`, `eneidain`, `southron` have zero existing word hits in the main data files. `elves` is not usable (96 existing hits), `orcs` and `southmen` are free but clash with script ruleset names ("orcs", "elves" in `script/ss63/realm_data.nut`), so the adjective forms are safer.

### 3.3 Inventory

**(a) Player-visible text**

| Where | What | Count |
|---|---|---|
| `data/text/export_buildings.txt` | building names with real religious words | 112 keys |
| same | building descriptions with real religious words | 212 keys |
| `data/text/expanded.txt` | agent titles `EMT_<FACTION>_PRIEST`, `_PRIEST_1`, `_PRIEST_2` ("Galadhrim Bishop", "Noldor Cardinal") | 117 keys (39 factions x 3) |
| 20 files in `data/text/` | words such as church, cathedral, mosque, pope, crusade, bishop, saint, God | about 1,900 hits: export_buildings 700, export_units 303, missions 181, historic_events 178, strat 158, expanded 130, factionintrosubtitles 46, tooltips 43, diplomacy 31, names 27, quotes 27, export_vnvs 20, building_battle 17, export_ancillaries 12 |
| `script/ss63/*.nut` | the same words | 225 hits in 34 files, mostly knightly-order and "Papal" unit names (`orders_data.nut` 43, `court_voice_dark.nut` 21, `research_groups.nut` 21) |
| `script/ss63/letters_data.nut:248` | the only script table keyed on the real ids (`catholic = "the Orcs"`, ...) | 1 line |

State of the building names: the chain names are already fictional (`temple_catholic_name` = "Shrines of Melkor", orthodox "Groves of Song", muslim "Temples of the Faithful", dievas "Hearth Shrines", perkunas "Shrines of the East", giltine "Dark Altars", tengir "Halls of the Ancestors", southmen "Sun Shrines", polish "Village Shrines"). The level names are only partly done, because each level has one text key per culture and only some cultures were rewritten:

| Chain | Rewritten variants | Variants still real |
|---|---|---|
| orc line (`temple_catholic`) | none | all three: "Small Church, Church, Abbey, Cathedral, Huge Cathedral, Small Chapel, Chapel" |
| elf line (`temple_orthodox`) | `_middle_eastern`, `_northern_european` (Starlit Glade ... Sanctuary of Elbereth) | `_eastern_european`, `_greek`: "Orthodox Church / Abbey / Cathedral / Chapel" |
| Eneidain line (`temple_muslim`) | `_southern_european`, `_greek` (Wayside Shrine ... Temple of the Star) | `_middle_eastern`: "Small Masjid, Masjid, Minareted Masjid, Jama, Great Jama" |
| Northmen (`temple_dievas`) | most | `_eastern_european`: "Altar / Sanctuary / Temple of Dievas" |
| Rhûn (`temple_perkunas`) | most | `_eastern_european`: "Altar / Temple of Perkunas" |
| Dwarves (`temple_tengir`) | most | one variant: "Altar / Temple of Tengir" |
| Southmen (`temple_southmen`) | most | `_eastern_european`: "Altar / Temple of Perkunas" (also simply wrong) |

Dievas, Perkunas and Giltine are real Baltic gods and Tengir is Tengri, so those count as real religion names too. Also real: Theologians' Guild, the Montesa, Santiago, Templar, Hospitaller and Teutonic chapter houses, the Cordoba Mosque wonder and the Bimaristan hospital level.

**(b) Internal identifiers**

| Identifier | Where and how many | Recommendation | Reason |
|---|---|---|---|
| religion ids catholic, orthodox, islam, pagan | `export_descr_buildings.txt` `region_religion` 2,148; `descr_regions.txt` 746 `religions { }` lines; `descr_mercenaries.txt` 3,278 (catholic 2,361, islam 602, pagan 226, orthodox 89); `export_descr_character_traits.txt` 102; `export_descr_ancillaries.txt` 61; `descr_faction_standing.txt` 55; `descr_missions.txt` 24; `descr_campaign_ai_db_ex.xml` about 50; `descr_sm_factions.txt` 18; `campaign_script.txt` 1 (line 316) | **Rename, after the probe passes** | The owner asked for the names to go, and every tool author keeps tripping on "islam means Gondor". Mechanical word swap, low volume of distinct contexts. |
| religion id heretic | `descr_mercenaries.txt` 81, plus the above files | **Leave** | Engine-bound, present in every official campaign, never shown under that name (display is "Others"), and it is a generic word, not a religion's name. |
| chain ids temple_catholic, temple_orthodox, temple_muslim, temple_dievas, temple_perkunas, temple_giltine, temple_tengir | EDB 125, descr_faction_standing 103, EDCT 41, export_descr_guilds 37, descr_missions 13, EDA 6, descr_strat 134 | **Leave in the first pass; optional later** | Never shown. Renaming touches seven files plus the text keys derived from them, for no visible gain. A glossary line covers it. |
| level ids small_church, masjid, cathedral, ... | same files, plus icon files `data/ui/<culture>/buildings/#<culture>_<level>.tga`, some inside packs | **Leave** | Icon file names are derived from the level id; some icons are in vanilla packs and cannot be renamed, so a rename silently drops pictures. |
| pip texture names pip_evil (orcs), pip_uruk (Rhûn), pip_rohirrim (Southmen), pip_numenorian, pip_elvish | `descr_religions.txt` | **Leave** | Texture names only; mismatched but invisible. |
| trait names StrictlyReligious, Pagan_Edu, Visit_Jerusalem_islamic, ReligionStarter, ... | EDCT | **Leave ids, review display text** | Trait ids are referenced by triggers and may be saved by index. Only the shown names and descriptions matter. |
| legacy AI labels `catholic`, `islam`, `pagan`, `papal_faction` | `descr_campaign_ai_db_ex.xml` (generated) | **Follow the generator** | Change `_session_tools/gen_ai_db_ex.py`, never the 120k-line output. |

**(c) Tooling that would re-introduce the old ids**

`_session_tools/region_religions.py` (rewrites every `religions { }` line from a zone table), `gen_merc_rework.py`, `gen_merc_pools.py`, `gen_merc_nopoland.py`, `gen_merc_undead.py`, `europa_merc_spread.py`, `thorns_elves_to_mercs.py`, `gen_traits_rel.py`, `mixspecs.py`, `s1_mixspecs.py`, `comments_batch2.py`, `comments_batch3.py`, `add_angmari.py`, `adunaim_batch.py` (`region_religion islam`), `gen_ai_db_ex.py`, `gen_realms.py`, `religion_add.py`, `tanarukk_recruit.py`, `waste_settlement.py`, the campaign builders (`make_mu_campaign.py`, `dc_campaign.py`, `da_campaign.py`, `dwarf_campaign.py`, `mu_campaign.py`, `poland_only.py`), `map/landless_arrivers.py`, `map/hell_tip_names.py`. This list came from a token search; re-run the search at execution time, because the folder holds about 600 scripts.

**(d) Documentation**

`docs/TECHNICAL_NOTES.md`, `docs/SESSION_TOOLS_INDEX.md`, `docs/TRAITS_CATALOG.md`, `docs/ANCILLARIES_CATALOG.md`, `docs/features/`, and the memory note on religions. Add the glossary from section 2 and the table from 3.2 to `docs/TECHNICAL_NOTES.md` whichever option is chosen.

### 3.4 Options

| Option | What changes | Cost | Breakage risk |
|---|---|---|---|
| **1A. Display only** | Finish level names for every culture variant, agent titles, the most visible vanilla prose. Ids stay; a glossary documents them. | 320 building keys, 117 titles | None |
| **1B. Display plus the four ids (recommended)** | 1A, then `catholic`, `orthodox`, `islam`, `pagan` become `orcish`, `elvish`, `eneidain`, `southron`. | 1A plus about 6,600 token swaps and 30 tools | Engine lookups return -1. `pagan` is unbound and safe. `orthodox` is documented as optional. `islam` and `catholic` are unproven. Needs the probe in 7.1. |
| **1C. Everything, including chain and level ids** | 1B plus building ids. | Seven more files, text keys, icons | Lost building pictures where icons live in packs. Not recommended. |

If the probe fails for one id, that id falls back to 1A and the rest proceed. My expectation, from memory of the official campaigns and not verified here: `catholic` and `heretic` exist in every official campaign, `orthodox` and `islam` do not, so `catholic` is the one most likely to fail.

## 4. Item 2: the pope / Sauron

### 4.1 How it exists now

- `data/descr_sm_factions.txt`, block `faction papal_states`: culture `middle_eastern`, religion `catholic`, `special_faction_type papal_faction`, `has_family_tree no`, `custom_battle_availability yes`. The papal role comes from the `special_faction_type` line, not from the id. It is the fourth faction block of 39.
- Display (`data/text/expanded.txt`): `PAPAL_STATES` = "Mordor", leader title "Sauron", leader name "The Dark Lord", settlement titles "Sauron's Capital / Castle / ...", victory "The Dark Lord of Mordor is Victorious", unit "Mouth of Sauron". `data/text/menu_english.txt` still says "THE PAPAL STATES"; `campaign_descriptions.txt` still says "The Papal States".
- Campaign (`descr_strat.txt`): non-playable, `ai_label papal_states`, 10,000 treasury, one town (Syracuse_Province), leader `The_Dark_Lord` with "SE Bodyguard" and "Mordor Orcs Mercs". Also `faction_creator papal_states` on Messina, one rebel character with `sub_faction papal_states`, about 50 `faction_standings` lines and 9 `faction_relationships` lines. `descr_regions.txt` has creator `papal_states` on Syracuse and Messina. `descr_win_conditions.txt` has a block for it.
- `campaign_script.txt`: 67 references (line 58 `link_faction_ai`, 164 `increment_kings_purse`, monitors 911-1095, 6193-6194, 6453, 6504-6509, 6759-6768).
- Live papal mechanics: papal standing and excommunication among the AI `catholic` factions, and pope missions to them (`descr_missions.txt`, about 130 lines; `descr_faction_standing.txt` triggers such as `0031_P_Faction_Excommunicated`; 9 `pope_approval` / `pope_disapproval` lines in EDB around 12057-12194). The player is the Commonwealth (`polish`) and never sees these.
- `lore.md` has no Sauron and no pope. In lore "Mordor" is a land in Middle-earth, held by Lindon.

"Mordor" as a word is mostly something else: it is the internal stem of the Uruks roster (types "Mordor Orcs", "Mordor Archers", shown as "Orc Raiders", "Uruk Archers"), with 2,039 hits in EDB, 328 in mercenary pools and 10,404 in the model database. Those are unit type ids and are covered by item 5's rule (leave ids, fix display). `ESC_MORDOR` in `campaign_script.txt` is the Uruks' turn-85 surge and has nothing to do with the papal faction.

### 4.2 Inventory

**(a) Player-visible text**

| Where | What | Count |
|---|---|---|
| `data/text/expanded.txt` | `PAPAL_STATES*`, `EMT_PAPAL_STATES_*`, `EMT_*_PAPAL_STATES`, `POPE_MISSION_*`, `*_PAPAL_STANDING_*` | about 60 faction keys plus the mission strings |
| `data/text/menu_english.txt`, `campaign_descriptions.txt` | "THE PAPAL STATES", "The Papal States" | 4 keys |
| `data/text/strat.txt` | pope UI strings (`SMT_PAPAL_ELECTION`, `SMT_THE_POPE`, ...) | 111 hits; file has a `.strings.bin` |
| `data/text/missions.txt` | pope missions | 108 hits; file has a `.strings.bin` |
| `data/text/diplomacy.txt` 24, `historic_events.txt` 27, `quotes.txt` 6, `tooltips.txt` 3, `factionintrosubtitles.txt` 3 | vanilla pope text | - |
| `data/text/export_vnvs.txt` | `Despises / Fears / Hates / Loathes / Terrified_of / Vendetta / Nervous_Near_Papal_States`: "servants of the Dark Lord" | 7 traits |
| `data/text/export_ancillaries.txt` | `ta_sauron` "Sauron, the Dark Lord" | 1 ancillary |
| `data/text/export_units.txt` | live unit descriptions that mention Sauron | 51 keys, 64 hits (uruks 16, eldar 5, ondonti 5, gondor 4, silvan 4, lindon 3, eregion 3) |
| same | "Dark Lord" 16 keys; "Mordor" in 33 live descriptions; Nazgûl / Witch-king / Khamûl 39 | - |
| `script/ss63/*.nut` | 22 hits in 12 files: `letters_data.nut:55` (`papal_states = { grp = "mordor", people = "the Dark Lord of Mordor" }`), `court_voice_dark.nut` (15, including "Shadow Remnant of Mordor", "Dark Lord %S"), `last_wishes.nut:441` ("the Mouth of Sauron"), `court.nut`, `revival.nut`, `honours.nut`, `letters_voice.nut`, `realm_data.nut`, `castle_data.nut`, `region_map_colours.nut`, `dev/letter_matrix.nut` | - |

**(b) Internal identifiers**

| Identifier | Where and how many | Recommendation | Reason |
|---|---|---|---|
| faction id `papal_states` | EDB 430 (faction lists plus 41 `hidden_resource papal_states`), ai_db_ex 209, faction_standing 206, EDCT 97, EDU 42, descr_model_strat 32, prebattle sounds 28, banners 20, descr_character 10, EDA 8, descr_mount 4, model database 3,260 rows, 248 + 233 unit card files | **Leave as a dormant slot** (option B) | Removing a faction block shifts the ordinal positions the AI database is generated against and the 35 blocks after it; no benefit unless the slot is wanted. Optional: rename the dormant id to `reserved_slot` with `rename_slot2.py` so no data file says "papal" any more. |
| `special_faction_type papal_faction` | `descr_sm_factions.txt`, 1 line | **Remove** | This line is the pope. |
| campaign presence | `descr_strat.txt`, `descr_regions.txt` creators, `descr_win_conditions.txt`, `campaign_script.txt` 67 refs | **Remove** | Takes the faction off the map. |
| character name `The_Dark_Lord`, names `Sauron` | `descr_names.txt` (line 2183 and two more), `data/text/names.txt` 3 | **Remove with the faction's name block, or leave unused** | Unused once the characters are gone. Removing is cleaner; check no other faction's name list uses them. |
| strat model `sauron`, mount `sauron`, soldier `me_sauron_bg` | descr_character:278, descr_model_strat:2238, descr_mount:391, model database 122 | **Leave** | Asset names. Used by the Uruks and rebels as a look; never shown as text. |
| ancillary `ta_sauron` | EDA, trigger on the papal_states leader | **Keep the entry in place, neutralise it** | Ancillaries are saved by position; deleting one shifts the others. Change its trigger so it can never fire and blank its text, or re-purpose the slot. |
| traits `*_Papal_States` | EDCT 97 hits | **Leave ids, rewrite the seven display texts** | Same position rule; they cannot fire once the faction is absent. |
| hidden resource `papal_states` | declared in EDB, 41 uses | **Leave** | Only gates recruitment for the absent faction and rebels. |
| pope triggers and missions | `descr_faction_standing.txt`, `descr_missions.txt`, EDB `pope_approval` | **Leave in the first pass** | With no papal faction they cannot fire. Removing them is a separate cleanup; note it in the open questions. |

Not part of the pope faction, but the owner may mean it too (question Q4): the protectorate nation `prot_papal` (17 EDB uses) with units `Rg_Papal_*` and `ren_Papal_Guard` ("Papal Medium Poleaxes", "Papal Guard", ...), and the ten knightly orders (Templar, Hospitaller, Teutonic, Santiago, Montesa, Lazarite, Livonian, ...) built on 2026-11-29 to the owner's own design.

**(c) Tooling**

`_session_tools/attitudes.py` (single source for standings; names `papal_states`), `gen_ai_db_ex.py`, `apply_attitudes.py`, `fix_region_creators.py`, `gen_realms.py`, `gen_region_map_colours.py`, `gen_start_garrisons.py`, `gen_castle_data.py`, `rename_lib.py` (maps `'england': Mordor -> Uruk` and similar), `regional_batch/rules.py`, `country_flags.py`, `europa_roster.py` (the last three for the Papal protectorate).

**(d) Documentation**

`docs/faction_recruitment/Dark_Lord_of_Mordor.md` (file name and content), `docs/FACTION_RELATIONS_START.md`, `docs/VICTORY_MATRIX.md`, `docs/TRAITS_CATALOG.md`, `docs/ANCILLARIES_CATALOG.md`, `docs/multi_faction_units.md`, `docs/ME_ROSTERS_SS63_VS_DAC.md`.

### 4.3 Options

| Option | What it means | Cost | Breakage risk |
|---|---|---|---|
| **2A. Text only** | The faction stays on the map as the engine's pope; rename "Mordor / Sauron / Dark Lord" to something lore-neutral. | about 120 text keys, 12 scripts | None. But the pope is still there, just renamed, and still not in lore. |
| **2B. Remove from the campaign, keep a dormant slot (recommended)** | Delete the `papal_faction` line; remove the faction from `descr_strat.txt`, standings, relationships, region creators, win conditions and `campaign_script.txt`; give Syracuse and Messina to their neighbours or rebels; purge the text. The id stays defined, like `saxons` and `normans` in vanilla. | about 200 lines by hand, attitudes plus AI db regeneration, text purge | A campaign with `catholic` factions and no pope is a supported engine path (`Campaign.college` is documented as null until "a campaign with a papal faction has opened"; Kingdoms Britannia ran that way). In this mod it is unproven. Needs probe 7.1 and a 30-turn soak. |
| **2C. Delete the faction id entirely** | 2B, then strip `papal_states` from every data file. | 3,260 model rows, 480 card files, 430 EDB hits, plus regenerating the AI database with shifted ordinals | Highest. Only worth it if the owner wants the faction slot (40 is the proven maximum, 39 are used). |
| **2D. Re-purpose as an ordinary faction** | Drop the papal role but keep a real faction on the map under a new lore identity. | New design work | Not requested. |

Under 2B, what happens to the unit descriptions that mention Sauron (51 keys) belongs to item 5: those are imported lore blurbs, and the rule in section 6 decides them.

## 5. Items 3 and 4: Noldor to Galadhrim, Eregion to Noldor

### 5.1 Mapping

| | Faction A | Faction B |
|---|---|---|
| Who they are | Elves of Portugal, pact with Arnor; Celeborn, Haldir | Elves of Middle-earth in Arthedain, Bree, Evendim; "hate every other people" |
| Internal id now | `noldor` | `eregion` |
| Shown now | Galadhrim | Noldor |
| Internal id after | `galadhrim` | `noldor` |
| Shown after | Galadhrim | Noldor |
| Culture / religion | `middle_eastern` / orthodox | `middle_eastern` / orthodox |

Names that must **not** change: the province `Eregion_Province`, its settlement "Eregion" (owned by the Forest Hordes at the start), and the realm shown as "Eregion" (realm id "Ettenmoors", ancillary `region_Ettenmoors` "Lordship of Eregion"). Those are the place. The tools match lower-case `eregion` as a whole word, so capitalised and underscore-joined forms are left alone, but this is a gate in step 4.

### 5.2 The collision: three meanings of "noldor" today

| Meaning | Identifiers that carry it today | After the migration |
|---|---|---|
| **1. Galadhrim** (faction A) | the faction id in every data file; text keys `NOLDOR*`, `EMT_*NOLDOR*`, `UI_FACTION_NOLDOR`, `IMPERIAL_CAMPAIGN_NOLDOR_*`, `NOLDOR_KING/REGENT_EVENT_*`; trait `Blood_Noldor` with triggers `Blood_Noldor_CharacterComesOfAge_Father`, `Blood_Noldor_FactionHeir`, `authority_addup_Blood_Noldor` (also 2 lines in `campaign_script.txt`); `Combat_V_Faction_NOLDOR`; ancillary `crown_noldor`; hidden resource `noldor` (a stale tag from the old Denmark slot on about seven Scandinavian provinces, used by 24 EDB lines for papal_states and rebels); AI label `noldor`; asset names (`ui/units/noldor` 337 files, `ui/unit_info/noldor` 313, menu symbols, captain cards, event pictures, `vc_noldor.tga`); script tables keyed on the faction id | all become `galadhrim` / `Galadhrim` |
| **2. Eldar** | ancillaries `noldor_blade` ("Eldar Dagger"), `noldor_armour` ("Eldar Armour"); unit types `me_noldorin_veterans` ("Eldar Veterans"), `me_noldorin_archers` ("Eldar Elite Archers"); models `me_noldor_defenders`, `elf_archer_noldor`, `me_noldor_swords`, `me_noldor_veterans`, `me_noldor_archers`; image `ZNoldorBlade.tga` | ancillaries become `eldar_blade`, `eldar_armour`; the rest stays and goes in the glossary |
| **3. New Noldor** (faction B) | realm ruleset `"noldor"` and `function noldor(c)` in `script/ss63/realm_titles.nut:182`; letter group `grp = "noldor"` and `DARK = { noldor = true }` in `letters_data.nut`; unit types `me_noldorinwe_spearmen`, `me_noldorinwe_guardians`, `me_noldor_honourguard`, `gun_noldor_cannon`, `gun_noldor_arq`, `gun_noldor_rifle` | already right; unchanged |

The rule that keeps the two apart: **a `noldor` token is never renamed "in place" from one meaning to the other.** Step 3 removes meaning 1 completely. Then the game is launched once in a state where no faction is called `noldor`, so anything that was missed fails loudly (an unknown-faction error in the log) instead of silently pointing at the wrong elves. Only then does step 4 bring the id back with its new meaning.

### 5.3 Inventory

**(a) Player-visible text**

Display is mostly done. The leftovers:

| Where | Problem | Fix |
|---|---|---|
| `expanded.txt`: `EMT_EREGION_ADMIRAL / ASSASSIN / DIPLOMAT / GENERAL / NAMED_GENERAL / SPY` | say "Lothlórien ..." (copied from the Galadhrim template), so the Noldor's agents are shown as Lothlórien's | "Noldor ..." |
| `expanded.txt`: `EMT_EREGION_NAMED_CHARACTER(_1)`, `EMT_VICTORY_EREGION`, `EMT_YOUR_FORCES_*_EREGION` | "Lothórien Family Member", "Marchwarden of Lothórien", "The elves of Lórien are Victorious", "... army of Lórien" | Noldor wording |
| `expanded.txt`: the same keys for `NOLDOR` | say Lothlórien / Lórien; correct people, but lore puts the Galadhrim in Portugal | "Galadhrim ..." (question Q9) |
| `menu_english.txt`: `UI_FACTION_NOLDOR` | "DENMARK", description "Danes / Hoplites and pike phalanxes..." | Galadhrim text |
| `campaign_descriptions.txt`: `DENMARK_DESCR` | "Elves of Lórien" (stale key) | remove or rewrite |
| `export_units.txt`, Eldar roster: `Elf_Spear_descr`, `Elf_Archer3_descr`, `Eldar_Cavalry_descr`, `Homeguard_Cavalry_descr`, `aum_Eldar_Shieldsword_descr`, `rivendell_spearmen_descr` | call Eldar troops "Noldor" (about 12 hits); on screen that now reads as the hostile Noldor | "Eldar" |
| `export_units.txt`, Galadhrim roster | 21 descriptions full of Lothlórien, Celeborn, Galadriel | item 5 rule (question Q9) |
| `export_units.txt`, Noldor roster | "Ñoldor of Eregion", "Eregionian" in 10 descriptions | "Noldor of Arthedain" or plain "Noldor" |
| `export_units.txt`: "Smiths of Eregion" (Eldar unit, description says "REQUIRES EREGION"), "Lindon Elite Blademasters" (type `me_eregion_warriors`, "The Ñoldor of Eregion") | place name on a faction that does not hold the place | item 5 |
| `script/ss63/realm_data.nut` (generated by `_session_tools/gen_realms.py:396`) | the dominion earned by destroying the Noldor is called "Eregion" (Polish "Eregion", genitive "Eregionu"), but the Noldor hold Arthedain, not Eregion | rename the dominion (question Q8) |
| `_session_tools/lore_text_data.py:203-333` | campaign and event texts still say "the Noldor hold Portugal"; `me_build/me_lore_texts.py` patches them to Galadhrim afterwards | fix at the source |

Good news: "Noldor" appears in no other displayed text value in the old sense. The event bodies, `crown_noldor` ("High King of the Galadhrim") and `Blood_Noldor` ("Of Galadhrim Blood") already read correctly.

**(b) Internal identifiers**

Counts are case-insensitive substring hits.

| Scope | `noldor` | `eregion` |
|---|---|---|
| `data/text/` | 169 (expanded 77, export_units 72, export_ancillaries 9, historic_events 4, export_vnvs 3, campaign_descriptions 2, menu_english 2) | 120 (export_units 64, expanded 51, settlement names 3, export_ancillaries 2) |
| `data/` | 7,416 (model database 6,626, EDB 254, ai_db_ex 181, faction_standing 110, EDU 79, EDCT 47, descr_model_strat 33, EDA 29, prebattle sounds 28, banners 11, descr_character 9, others 9) | 12,788 (model database 11,937, EDB 337, ai_db_ex 247, faction_standing 106, EDU 84, descr_model_strat 33, banners 14, descr_character 9, descr_mount 4, sm_factions 3, others 14; EDCT's 6 are false hits on "RomeRegion") |
| campaign and map files | 143 (campaign_script 69, descr_strat 51, win_conditions 11, descr_regions 11, music types 1) | 65 (descr_strat 50, descr_regions 9, regions lookup 2, music types 2, mercenaries 1, win_conditions 1) |
| `script/ss63/` | 114 in 13 files (court_voice_far 62, realm_data 12, army_sort_data 8, castle_data 7, unit_upgrade_data 7, letters_data 5, realm_titles 5, recruit_groups 2, start_garrison_data 2, court 1, refugees 1, region_map_colours 1, dev/realm_ladders_hooks 1) | 72 in 27 files (realm_data 10, region_outlines 10, castle_data 9, army_sort_data 5, letters_voice 2, letters_world 1, court_voice_far, region_map_colours, herd_forest_data [the province], annals 4 false hits on "titleRegion") |
| asset names | 2 folders with 650 files, about 40 named files | 2 folders with 68 files, about 25 named files |

| Identifier | Recommendation | Reason |
|---|---|---|
| faction id `noldor` | **Rename to `galadhrim`** | Required before the id can be reused; otherwise it is wrong forever. |
| faction id `eregion` | **Rename to `noldor`** | The owner's request, and it ends the "eregion means Noldor, Eregion means a province owned by someone else" confusion. |
| text keys derived from the id | **Follow the id** | The engine builds these keys from the faction id; they must match. |
| `Combat_V_Faction_NOLDOR` | **Follow the id** | Same; `rename_slot2.py` already handles it. |
| trait `Blood_Noldor` and its 3 triggers | **Rename to `Blood_Galadhrim`** | After step 4 it would read as a trait of the new Noldor. Renamed in place, so its position in the file does not change. |
| ancillary `crown_noldor` | **Rename to `crown_galadhrim`, in place** | Same reason; position unchanged. |
| ancillaries `noldor_blade`, `noldor_armour` | **Rename to `eldar_blade`, `eldar_armour`, in place** | They are Eldar items; after step 4 the name would claim them for the wrong faction. |
| hidden resource `noldor` | **Rename to a neutral name (`slot_denmark`) or delete with its 24 EDB lines** | It never meant either elf faction. Left alone, the tool turns it into `galadhrim` on Scandinavian provinces. Do this before step 3. |
| EDU unit `type` ids (`me_noldorin_*`, `me_noldorinwe_*`, `me_noldor_honourguard`, `gun_noldor_*`, `me_eregion_*`, `Lorien_*`, `Galadhrim Heavy Swordsmen` [a Sindar unit], `Silvan Heavy Swordsmen` [a Galadhrim unit]) | **Leave; document** | A unit type is referenced from EDB, descr_strat, campaign_script, mercenary pools, rebel factions, the model database, card file names, six generated script data files and tool manifests. The player never sees it. A glossary table costs an hour; renaming costs days and gains nothing visible. |
| model names in the model database (`me_noldor_*`, `elf_archer_noldor`) | **Leave** | Asset names. |
| realm ruleset `"noldor"`, `function noldor(c)`, letter group `"noldor"` | **Leave** | Already means the new Noldor. Must be on the allow-list of the step 3 gate. |
| realm dominion id `eregion` | **Rename to `noldor` in `gen_realms.py`, regenerate** | It is keyed to the faction, not the place. Its display name is question Q8. |
| script tables keyed on faction ids | **Follow the id, by hand** | `rename_slot2.py` does not touch `.nut` files. |
| asset files `*_noldor*`, folders `ui/units/noldor`, `ui/unit_info/noldor` | **Follow the id** | The engine finds cards and symbols by faction id. The tool moves them and refuses to run if the target exists, which is the built-in guard against step 4 running before step 3. |
| explicit asset paths `symbol_eregion.cas`, `symbol128_eregion.tga`, `faction_banner_eregion*.texture`, `royal_banner_eregion.texture`, `#banner_symbol_eregion.tga` | **Rename files and the lines that name them** (in `descr_sm_factions.txt`, `descr_banners_new.xml`) | Not strictly needed (they are explicit paths), but they are the last place a data file would say "eregion" for the faction. |
| `symbol_denmark.CAS`, `symbol128_denmark.tga`, `FACTION_LOGO_DENMARK`, `Faction_banner_denmark.texture` on the Galadhrim block | **Leave** | Logo index names are engine constants; the files are shared vanilla assets. |
| AI labels in `descr_campaign_ai_db_ex.xml` | **Follow the generator** | Update `attitudes.py` / `gen_ai_db_ex.py`; the tool also edits the XML directly so both agree. |

**(c) Tooling that would re-introduce old names**

- **`_session_tools/rename_lib.py:43`** maps the old Denmark slot to "Confederacy of City-States of the Noldor" with word swaps `Lórien -> Noldor`, `Elves -> Noldors`. `rename_apply.py` applies it. Re-running it writes "Noldor" over Galadhrim text. Remove the entry or replace the target with Galadhrim before anything else.
- `_session_tools/lore_text_data.py` (13 hits) writes "Noldor" for the Portugal elves; `me_build/me_lore_texts.py` (12) then replaces it. Fold the fix into the first and delete the patch from the second.
- `_session_tools/me_build/new_factions.py` (`NEW = ["lindon", "eregion", ...]`, `GALADHRIM = ("noldor", "Noldor", "Galadhrim")`), `me_build/elf_names.py` (38 + 8), `gen_realms.py` (10 + 9), `attitudes.py` (8 + 7; `ELVES = ["noldor", ...]`, `START_ALLIANCES = [..., ("silvan", "noldor")]`, `s("eregion", ELVES, "rival")`), `me_roster_proposal.py`, `comments_batch2.py` (`REMOVE_OWNER = {"Beorning": ["dale", "noldor"]}`), and tests in `_session_tools/tests/` (`test_me_lore_texts.py` 18, `test_me_letter_voices.py` 8).
- In total `noldor` appears in 45 tool files and `eregion` in 35. Tools are the one place where an in-place swap is unavoidable, because the same file often names both factions. Do them with a single simultaneous mapping (see step 4c), never as two passes.
- `rename_slot2.py --restore` restores whole files from its snapshot. Never use it once any later tool has written those files.
- Snapshots `_session_tools/snap_rename_*/` and `data/_backup*` folders still carry the old ids. Leave them; never restore from them after this migration.

**(d) Documentation**

`noldor`: 251 hits in 31 files (`ME_ROSTERS_SS63_VS_DAC.md` 35, `ME_ROSTER_PROPOSAL.md` and its frozen copy 31 each, `superpowers/plans/2026-11-25-me-plan5` 30, `features/2026-11-24-middle-earth-integration-design` 13, `ANCILLARIES_CATALOG.md` 9, `TRAITS_CATALOG.md` 9, `FACTION_RELATIONS_START.md` 8, `ME_PROTECTORATE_FIEFS.md` 8, `lore.md` 6, `faction_recruitment/Confederacy_of_City_States_of_the_Noldor.md` 4). `eregion`: 166 hits in 24 files.

Recommendation: regenerate the catalogs and `faction_recruitment/` from data, rename `Confederacy_of_City_States_of_the_Noldor.md`, update live reference docs, and leave dated plans, specs and the frozen proposal as history with one line at the top: "ids in this document predate the 2026-12 rename: noldor = Galadhrim, eregion = Noldor".

## 6. Item 5: unit names

### 6.1 The rule

A unit's displayed name must say who fields it, in the words `lore.md` uses for that people, and nothing else.

1. **Own people only.** The name carries the owning faction's displayed name or people (section 2), or no people at all. Never another faction's.
2. **No powers that are not in lore.** No Sauron, Mordor as a master, Nazgûl, Witch-king, Khamûl, Saruman, Isengard, the White Hand, or named characters from the books.
3. **No Middle-earth places for peoples who do not live there.** Per `lore.md` only the Adunaim, Lindon, Noldor, Dunland, Variags, Anduin Vale, Duergar and Scros are in Middle-earth. A faction from "Another Earth" does not name a regiment after Osgiliath or Erebor.
4. **No broken or technical text.** No "(DaC)", no "?", no typos, and no two different unit types of one roster with the same name.
5. **Format.** `<People> [<Tier>] <Noun>`, following what the owner already set on 2026-12-02: tiered factions (Lindon, Adunaim, Dale, Galadhrim) use Militia / Professional / Elite; the Noldor use plain "Noldor <Noun>"; Thorns use Thornland / Thorn / Vintner Court; protectorates use "<demonym> <weight> <weapon>". Artillery and general's units take the people prefix only.

Internal `type` ids and `dictionary` keys are not renamed (see 5.3). Only `data/text/export_units.txt` changes, plus `descr_names`-style side files where a tool needs them.

### 6.2 Stages

| Stage | Scope | Size | Certainty |
|---|---|---|---|
| **5a** | Rules 1, 2 and 4: wrong people, Sauron's order, broken text | about 80 units | High; mostly mechanical |
| **5b** | Rule 3: Middle-earth places and characters on non-Middle-earth rosters | 58 strict, about 160 broad | Needs owner rulings per group (Q11 to Q13) |
| **5c** | Rule 5 on every remaining roster, plus the 51 descriptions that mention Sauron and the 108 that mention "Middle-earth" | up to about 1,100 names | Owner review in the unit viewer, as in the earlier comment batches |

### 6.3 Roster sizes and flagged counts

2,184 unit types in `data/export_descr_unit.txt`; 1,081 are Commonwealth-only and already follow their own conventions. 7,129 unit text entries; 201 name keys have no unit; 46 displayed names are used by more than one type.

| Roster (id) | Units | Flagged strict (5a + 5b) | Broad Middle-earth place count |
|---|---|---|---|
| uruks | 48 | 18 | 4 |
| yrch | 35 | 14 | 9 |
| rhudaur | 19 | 11 | 10 |
| alpenluin | 25 | 10 | 17 |
| laconum | 18 | 9 | 9 |
| undead + hell | 44 + 24 | 9 + 1 | 0 |
| ondonti | 37 | 8 | 4 |
| goblins | 34 | 6 | 7 |
| gondor | 65 | 6 | 35 |
| rhun | 48 | 6 | 1 |
| eldar | 28 | 5 | 5 |
| rohan | 38 | 5 | 10 |
| arnor | 35 | 4 | 3 |
| norgebor | 24 | 4 | 7 |
| silvan | 28 | 4 | 4 |
| eriador | 37 | 0 strict | 12 |
| amroth | 29 | 1 | 3 |
| thorns | 43 | 2 | 2 |
| anduin, harad, dominion, svart | 20, 30, 16, 25 | 1, 1, 0, 0 | 0, 3, 13, 2 |
| adunaim, lindon, eregion, dunland, variags, duergar, scros, dale, noldor, imperium, europa, tanarukk, forest | - | 0 | not applicable or already conventional |

### 6.4 Flagged units and proposed names

Proposals are drafts for the owner to accept or strike. Square brackets give the internal type where the shown name hides it.

**Uruks**

| Now | Proposed | Reason |
|---|---|---|
| Haradrim Archers [Harad Archers Mercs2] | Uruk Auxiliary Archers | another people (Harad is a faction) |
| Southron Warband [Southron Spearmen Mercs2] | Uruk Auxiliary Spearmen | same |
| Black Númenóreans, Dismounted Black Númenóreans | Black Guard Riders, Black Guard | Númenóreans are the Adunaim |
| Corsairs | Uruk Sea Raiders | Corsairs belong to Harad's story |
| The Chosen of the Great Evil, The Brushed of the Great Evil | Uruk Chosen, Uruk Marked | no unnamed master (Q12) |
| Guldur Slayers | Uruk Slayers | Sauron's fortress |
| Morannon Guard | Uruk Gate Guard | Mordor place; Lindon holds Mordor |
| Mordor Cannon | Uruk Cannon | same |
| Minas Morgul Guardians [Morgul Uruks] | Uruk Tower Guardians | same |
| Nazgûl [Dismounted Nazgul], Mounted Nazgûl | Black Captains, Mounted Black Captains | Sauron's servants (Q2) |
| Názgul regiment [Black Numenorians2], Witch kings regiment [Black Numenorians1] | Uruk Warlord's Guard, Uruk Chieftain's Guard | same; also a spelling error |
| Melkor's Chosen | keep, or Uruk Black Chosen | depends on Q5 (is Melkor the orc god) |
| Temple Knights, Temple Wards, Temple Marksmen | Shrine Knights, Shrine Wards, Shrine Marksmen | match the "Shrines of Melkor" chain; depends on Q5 |

**Yrch**

| Now | Proposed | Reason |
|---|---|---|
| Dunlending Clansmen (two types: Dunlendings, Dunlendings Mercs) | Wildmen Clansmen, Wildmen Raiders | Dunland is a faction; also a duplicate name |
| Uruk-hai Spearguard, Uruk-hai Crossbow | Yrch Spearguard, Yrch Crossbows | Uruks is another faction |
| Nazg-hai [Uruk-Hai Bodyguards] | Yrch Warlord's Guard | Sauron's order |
| Isengard Cannon, Isengard Mortar, Isengard Arquebusiers | Yrch Cannon, Yrch Mortar, Yrch Arquebusiers | Isengard is not in lore; Yrch live in Numerica |
| Lurtz's Hunting Pack | Yrch Hunting Pack | book character |
| Orthanc Axe Guard [Dunlending Axemen], Orthanc Guard | Yrch Axe Guard, Yrch Tower Guard | Saruman's tower |
| Champions, Trolls, Half-Trolls of the White-Hand | Yrch Champions, Yrch Trolls, Yrch Half-Trolls | Saruman's badge |

**Rhudaur** (the roster is the source mod's Angmar; in this mod Angmar is the faction `dominion`)

| Now | Proposed | Reason |
|---|---|---|
| Angmarim Warriors, Pikemen, Archers | Rhudaur Warriors, Pikemen, Archers | another faction's people |
| Black Hammerguard of Angmar, Black Pikeguard of Angmar | Rhudaur Black Hammerguard, Rhudaur Black Pikeguard | same |
| Angmar Shadowmaces, Shadowswords, "Shadowkights" | Rhudaur Shadowmaces, Shadowswords, Shadowknights | same; fixes a typo |
| Guardians of Carn Dûm, Dreadguard Of Carn-Dûm | Rhudaur Hold Guardians, Rhudaur Dreadguard | Angmar's capital |
| Witch-Realm Inquisitors | Rhudaur Dread Wardens | Witch-king's realm; "Inquisitor" is also an item 1 word |

If the owner sees Rhudaur as fielding Angmar's own troops, this block is left alone (Q13).

**Ondonti** (the owner ruled: pure orcs, no human references)

| Now | Proposed | Reason |
|---|---|---|
| Angmarim Mount Gram Marauders, Angmarim Mount Gram Raiders | Ondonti Mountain Marauders, Ondonti Mountain Raiders | another people and a Middle-earth place |
| Pale Uruk Glaives, Spears, Archers; Pale Uruks | Pale Orc Glaives, Spears, Archers; Pale Orcs | Uruks is another faction |
| Gundabad Cannon, Gundabad Arquebusiers | Ondonti Cannon, Ondonti Arquebusiers | Middle-earth place |

**Goblins**

| Now | Proposed | Reason |
|---|---|---|
| Ondonti Marauders [Heavy Orcs Mercs], Ondonti Band [Goblin Spears Mercs] | Goblin Marauders, Goblin Spear Band | another faction |
| Uruk Overseers | Goblin Overseers | another faction |
| Azog's Defilers | Goblin Defilers | book character |
| Moria Arquebusiers [Goblin Bandolet Infantry], Moria Cannon | Goblin Arquebusiers, Goblin Cannon | Middle-earth place; Goblins live in India |
| Black Pit (4 units) | leave, or "Deep Pit" | "Black Pit" translates Moria; low priority |

**Undead and Hell Host**

| Now | Proposed | Reason |
|---|---|---|
| The Dead Swords / Spears / Bows / Longswords / Lances / Mounted Axes of the Great Evil; The Warriors / Unchosen / Untouched of the Great Evil; Hell: The Touched of the Great Evil | the same names without "of the Great Evil" | lore says the dead rise with no known cause and no master (Q12) |

**Rhûn**

| Now | Proposed | Reason |
|---|---|---|
| Dismounted Variags, Variag Raiders | Rhûn Dismounted Raiders, Rhûn Steppe Raiders | Variags are now their own faction |
| Variag Lancers (shared by harad and rhun) | Steppe Lancers | same; one neutral name serves both owners |
| Khamûl's Shadowguard, Shadow Rangers, Shadowknights | Rhûn Shadowguard, Rhûn Shadow Rangers, Rhûn Shadowknights | a Nazgûl |
| "?" [Scythed Chariot] | Rhûn Scythed Chariots | no text entry exists at all |

**Eldar**

| Now | Proposed | Reason |
|---|---|---|
| Nobles of Mithlond [Elf Nobel] | Eldar Nobles | Mithlond is Lindon's |
| Smiths of Eregion [Elven Smiths] | Eldar Smiths | place they do not hold; description says "REQUIRES EREGION" |
| Imladris Riders, Imladris Cannon, Imladris Arquebusiers | Eldar Riders, Eldar Cannon, Eldar Arquebusiers | Middle-earth place; Eldar live in France |
| Light Archers, Light Swordsmen | Eldar Light Archers, Eldar Light Swordsmen | no people at all (rule 5) |

**Sindar (id silvan)**

| Now | Proposed | Reason |
|---|---|---|
| Hunters of Oromë | Sindar Hunters | depends on Q5 |
| Woodland Arquebusiers, Cannon, Serpentine | Sindar Arquebusiers, Cannon, Serpentine | Woodland Realm is a Middle-earth place |
| Sindar Archers on two types (Silvan Archer, Elf Bodyguard) | bodyguard becomes Sindar Lord's Guard | duplicate name |

**Gondor**

| Now | Proposed | Reason |
|---|---|---|
| Númenórean Marksmen | Gondor Marksmen | Númenóreans are the Adunaim |
| Pharazim Swordmasters | return to the Adunaim, or Gondor Swordmasters | Adunaim lore; parked on Gondor "for now" |
| Boromir's Company | Gondor Captain's Company | book character |
| Minas Ithil Guardians | Gondor Citadel Guardians | Middle-earth city; Gondor is in Italy |
| Guards of Osgiliath, Osgiliath Veterans | Gondor City Guards, Gondor Veterans | same |
| 29 more with fief names (Lossarnach, Lebennin, Lamedon, Pinnath Gelin, Ithilien, Pelargir, Blackroot, Anfalas, Ringlo) | leave | the fiefs exist in the mod as protectorates and `fief_` resources (Q11) |

**Arnor**

| Now | Proposed | Reason |
|---|---|---|
| Knights of Annúminas [Dunedain Knights2] | Arnor Knights | Annúminas is held by the Noldor |
| Arthedain Cannon, Arthedain Riflemen | Arnor Cannon, Arnor Riflemen | Arthedain is the Noldor's land |
| Dismounted Arnor Knights (DaC) | Arnor Foot Knights | technical suffix; check it does not collide with the existing dismounted unit |

**Rohan**

| Now | Proposed | Reason |
|---|---|---|
| Dwarven Warriors | Dwarf Auxiliaries, or remove from Rohan | another people; confirm the ownership is intended |
| The Red Shields of Erkenbrand | Rohan Red Shields | book character |
| Guard of the Golden Hall | Rohan Hall Guard | Meduseld |
| Helmingas [rohirrim archers] | Rohan Archers | Helm's Deep |
| Theoden's regiment [Royal Guard BG] | Rohan King's Guard | book character |
| Riddermark (3), Riders of the Westfold, Guard of the Caves, Mearas Horse Guards | owner ruling (Q11) | Middle-earth regions of Rohan |

**Dwarves**

| Roster | Now | Proposed | Reason |
|---|---|---|---|
| Altishar-Luin | Azaghâl's Tomb Protectors; Beleriand Honour Guard; War Boars of the Blue Mountains; Durin's Warborn; Dragonslayers of Ered-Mithrin; Ered Luin Mortar; Gabilgathol Guard; Gabilgathol Pikemen; Tumunzahar Nobles; Buzra-dûm Ziraknazg | Altishar Tomb Guard; Altishar Honour Guard; Altishar War Boars; Altishar Warborn; Altishar Dragonslayers; Altishar Mortar; Altishar Hold Guard; Altishar Pikemen; Altishar Nobles; Altishar Hold Champions (noun to match the model) | Blue Mountains names; this people lives in the Tarim Basin |
| Lacon-Um | Balin's Guard; Hammers of Gundabad; Hithaeglir Beast Hunters; Khazad-dûm Guardians; Khazad-dûm Reclaimers; Khazad Volunteers; Khazad Sentries; Khazad-dum Mortar; Khazad War-Goat Spearguard | Lacon-Um Guard; Lacon-Um Hammers; Lacon-Um Beast Hunters; Lacon-Um Guardians; Lacon-Um Reclaimers; Lacon-Um Volunteers; Lacon-Um Sentries; Lacon-Um Mortar; Lacon-Um War-Goat Spearguard | Moria names; this people lives in Greece |
| Norgebor | Durin's Guard; Erebor Mortar; Legionaries of Erebor; Iron Hills Mattocks | Norgebor Guard; Norgebor Mortar; Norgebor Legionaries; Norgebor Mattocks | Erebor names; Iron Hills is a Duergar province |
| all three | clan names: Longbeard (4), Firebeard, Broadbeam, Blacklock, Stiffbeard, Stonefoot | owner ruling (Q11) | the seven houses are not in `lore.md` |

**Others**

| Roster | Now | Proposed | Reason |
|---|---|---|---|
| Thorns | Dorwinion Arquebusiers, Dorwinion Cannon | Thorn Arquebusiers, Thorn Cannon | the owner ruled Dorwinion is "only an internal name, not lore" |
| Thorns + Dale | Dale Professional Rangers (shared) | drop the Thorns ownership, or clone as Thorn Rangers | another faction's name |
| Dol Amroth | Gondor Militia | Dol Amroth Militia | another faction |
| Dol Amroth | Knights of the Tirith Aear, Tirith Aear Wardens, Nimrodel Mariners | 5b, owner ruling | Middle-earth places |
| Anduin Vale | Woodland Realm Axemen | Anduin Vale Axemen | another people's realm |
| Eriador | Breeland Militia; Cardolan Arquebusiers, Cannon, Men-at-Arms, Sharpshooters, Spearmen; Greenway Guards, Sentries; Mounted Tharbad; Tharbad Hammerguard, Warhammers | "Eriador ..." with the same nouns (Greenway becomes Road) | Eriador lives in Georgia; Bree is held by the Noldor (5b, Q11) |
| Harad | Muhad (3), Troll-man (3) | owner ruling | Far Harad tribes not in lore |
| Eriador + Thorns | Lumbermen on two types | add the people prefix | duplicate |
| Mordor (papal_states) | Uruk Volunteers | moot under option 2B | - |

Not flagged on purpose: Imperium's "Sigmarite Temple ..." (its own fictional faith), the uniform generic artillery and ship names (Ballista on 15 types, Catapult on 14), and the four "Elven Refugee ..." colour variants that share names by design.

### 6.5 How to produce the full list

The classifier used here lived in a temporary folder and is not kept. To rebuild it (about 70 lines of Python, read-only):

1. Parse `data/export_descr_unit.txt`: for each `type` block take `dictionary`, `ownership`, `category`, `class`, `attributes`.
2. Read `data/text/export_units.txt` as UTF-16 and join `{<dictionary>}` case-insensitively to get the shown name.
3. Ignore the owners `commonwealth` and `slave` when deciding whose unit it is.
4. Flag **A** when the name matches a people pattern whose allowed owners do not include any real owner. People patterns: Gondor; Arnor; Amroth; Rohan / Rohirrim / Riddermark; Dale; Eriador / Bree / Cardolan / Tharbad; Thorn / Dorwinion; Rhûn / Easterling; Variag / Khand; Harad / Southron; Dunland / Dunlending; Anduin / Beorning / Woodmen; Angmar / Carn Dûm; Rhudaur; Adunaim / Númenórean; Eldar / Imladris; Sindar / Woodland; Galadhrim / Lórien; Noldor; Lindon / Mithlond; Yrch; Goblin; Uruk; Ondonti; Tanarukk; Norgebor; Altishar; Svartalf; Duergar; Imperial.
5. Flag **B** on: Sauron, Mordor, Morgul, Morannon, Guldur, Nazg, Witch-king, Witch-Realm, Khamûl, Melkor, Morgoth, Great Evil, Dark Lord.
6. Flag **C** on a Middle-earth place or character token when the owners are not all in the Middle-earth set {adunaim, lindon, eregion, dunland, variags, anduin, duergar, scros}.
7. Flag **E** on "?", "(DaC)", "Mercs" followed by a digit, "BG", and on names shared by two types of one roster.
8. Print per roster: shown name, type, dictionary key, flags. After items 3 and 4 the ids in steps 4 and 6 change (`noldor` then means the new Noldor).

Keep the script under `_session_tools/` this time and add it to `docs/SESSION_TOOLS_INDEX.md`, because it doubles as the verification gate for item 5.

## 7. Order of operations

Every data step ends the same way: start the game, start a **new campaign**, end one turn, then read `mods/SS6.3/system.log.txt` against the baseline taken in step 0. "Clean" below means no error lines that the baseline does not have and no new file in `<game root>/reports/`.

Greps on `data/text/*.txt` must go through a UTF-16-aware reader (Python), not plain grep.

### Step 0. Preparation

- Confirm with the owner that no other agent or tool is writing the mod, and the game is closed.
- Copy the files each step will touch into `data/_backup_terminology_<date>/` (per file; never restore a whole file later).
- Take a baseline: new campaign, one turn, save a copy of `system.log.txt` outside the mod.
- Write a small gate script (read-only): counts a regex per scope (text, data, campaign files, scripts, tools, docs), UTF-16 aware, with an allow-list file. All "gate" lines below use it.
- Neutralise the Denmark entry in `_session_tools/rename_lib.py` so `rename_apply.py` cannot write "Noldor" again.
- Record the owner's answers to section 10 at the top of this file.

Verification: backup folder exists; baseline log saved; gate script reproduces the counts in this plan.

### Step 1. Probes (throwaway; each is undone by reverting its own edit)

1. **No-pope probe.** Remove the `special_faction_type papal_faction` line and the `papal_states` entries from `descr_strat.txt` on a copy of the campaign folder or with the edits noted for reversal. New campaign, 30 turns of AI play. Pass: no crash, clean log, orc factions still make war and peace.
2. **Religion-id probe.** With the pope gone, rename `pagan`, then `orthodox`, then `islam`, then `catholic`, one at a time, each followed by a new campaign and a few turns. Record which pass. (`descr_regions.txt` changes need `map.rwm` deleted so the engine rebuilds it.)
3. **Strings cache probe.** Change one string in `data/text/strat.txt` while `strat.txt.strings.bin` exists and see which the game shows. If the result is unclear, the rule is simply: delete the `.strings.bin` of every text file edited.

Depends on: step 0. Decides: option 2B versus 2A, and which religion ids are renamed.

### Step 2. Item 2 (pope), data

In this order: `descr_sm_factions.txt` (remove the papal line) -> `descr_strat.txt` (faction entry, standings, relationships, the rebel `sub_faction` character, settlement owners for Syracuse and Messina) -> `descr_regions.txt` creators (then delete `map.rwm`) -> `descr_win_conditions.txt` -> `campaign_script.txt` (67 references; remove whole monitors, do not leave half an `if` block) -> `_session_tools/attitudes.py` and regenerate the AI database with `gen_ai_db_ex.py` -> scripts (12 files).

Verification:
- Gate: `papal_states` has zero hits in `descr_strat.txt`, `descr_regions.txt`, `descr_win_conditions.txt`, `campaign_script.txt`; `papal_faction` has zero hits in `descr_sm_factions.txt`.
- Log clean. New campaign shows: no Mordor on the faction list or diplomacy scroll, Syracuse and Messina owned as decided, no pope button or papal standing shown for any faction, orc AI factions behaving normally over 30 turns.

Depends on: probe 1 passing. If it fails, do option 2A in step 6 instead and skip this step.

### Step 3. Item 3 (the id `noldor` becomes `galadhrim`)

3a. Rename or delete the stale hidden resource `noldor` (declaration line, 24 EDB lines, the region lines in `descr_regions.txt`).

3b. Dry-run `python _session_tools/rename_slot2.py noldor galadhrim` (no `--apply`) and read its report. Every hit must be a faction list, a faction key or an asset path. Any hit inside a unit name or a religion block means the pattern is wrong; stop.

3c. Apply. The tool edits data files, the model database, text keys, moves `ui/units/noldor` and the other asset folders and files, and deletes `map.rwm`.

3d. By hand, in place: `Blood_Noldor` and its three triggers (EDCT, `campaign_script.txt` twice, `export_vnvs.txt` keys) -> `Blood_Galadhrim`; `crown_noldor` -> `crown_galadhrim`; `noldor_blade` / `noldor_armour` -> `eldar_blade` / `eldar_armour` (EDA and `export_ancillaries.txt` keys). Do not move any entry.

3e. Scripts, faction-id meaning only: `realm_titles.nut:20`, `letters_data.nut:29`, `court.nut:21`, `refugees.nut:11`, `court_voice_far.nut:704`, and the generators behind `realm_data.nut`, `region_map_colours.nut`, `castle_data.nut`, `army_sort_data.nut`, `unit_upgrade_data.nut`, `start_garrison_data.nut`, `recruit_groups.nut`. Patch `.nut` files in binary mode (they are CRLF).

3f. **Gate.** Lower-case word `noldor` in data, campaign files and scripts returns only the allow-list: unit types and model names (`me_noldor*`, `gun_noldor_*`, `elf_archer_noldor*`), the realm ruleset `"noldor"`, `function noldor`, letter group `"noldor"` and `DARK.noldor`. Upper-case `NOLDOR` in text keys: zero. No file or folder named `*noldor*` except unit cards carrying a unit type and `ZNoldorBlade.tga`.

3g. **Launch with no `noldor` faction.** New campaign, clean log. The Galadhrim show their name, cards, banners, symbols, leader, family tree and the Galadhrim blood trait; their alliance with the Sindar and pact with Arnor still stand. Any "unknown faction noldor" in the log is a missed reference: fix it now.

Depends on: step 0. Independent of steps 1 and 2.

### Step 4. Item 4 (the id `eregion` becomes `noldor`)

Only after 3f and 3g pass.

4a. Dry-run `python _session_tools/rename_slot2.py eregion noldor`. The tool refuses if any target path still exists, which is the second guard. Check the report leaves `Eregion_Province`, the settlement "Eregion" and the realm alone, and look at the two hits in the music types file and the one in the regions lookup.

4b. Apply. Then by hand: asset files with explicit paths (`symbol_eregion.cas`, `symbol128_eregion.tga`, `faction_banner_eregion*.texture`, `royal_banner_eregion.texture`, `#banner_symbol_eregion.tga`) and the lines naming them in `descr_sm_factions.txt` and `descr_banners_new.xml`.

4c. Scripts and tools. Scripts: `letters_data.nut`, `letters_voice.nut:896/950`, `letters_world.nut:914`, `court_voice_far.nut:1100`, the dominion id in `gen_realms.py`, and regenerate. Tools (45 + 35 files): apply both renames as **one simultaneous mapping** (`noldor -> galadhrim`, `eregion -> noldor`) on quoted faction-id strings only, review each diff, and never run it twice. Add a marker line to each converted tool so a second pass can be refused.

4d. **Gate.** Lower-case word `eregion` in data, campaign files and scripts: zero except `me_eregion_*` unit types, `me_mount_eregion_horse`, and comments. `Eregion_Province` count unchanged from before the step. Every `noldor` hit is either on the step 3 allow-list or sits where an `eregion` hit sat before.

4e. New campaign, clean log. The Noldor show their own agent titles (no "Lothlórien"), cards, banners and symbol; they are hostile to everyone; the Galadhrim are untouched; the Eregion province is still called Eregion and still starts under the Forest Hordes.

### Step 5. Item 1, religion ids

For each id that passed probe 2: word-swap in `descr_religions.txt`, the religions lookup, `data/text/religions.txt` keys, `descr_sm_factions.txt`, EDB, `descr_regions.txt`, `descr_mercenaries.txt`, EDCT, EDA, `descr_faction_standing.txt`, `descr_missions.txt`, `campaign_script.txt:316`, `letters_data.nut:248`. Delete `map.rwm`. Update the generators in 3.3 (c) and regenerate the AI database.

Verification: gate shows zero whole-word hits of each renamed id in data and campaign files; the 746 `religions { }` lines still each list 14 ids; log clean; new campaign shows the religion pie in a settlement with the same percentages as before, temples buildable for each people, mercenaries available in a province of each faith.

Depends on: step 2 (the pope needs `catholic`) and probe 2.

### Step 6. Display text

One pass per file, deleting that file's `.strings.bin` if it has one:

- `export_buildings.txt`: level names and descriptions for every culture variant (item 1).
- `expanded.txt`: Priest / Bishop / Cardinal titles (item 1); Mordor, Sauron and Dark Lord strings (item 2); Lothlórien leftovers on the Noldor (item 4).
- `menu_english.txt`, `campaign_descriptions.txt`: "DENMARK", "THE PAPAL STATES".
- `export_vnvs.txt`, `export_ancillaries.txt`: the Papal States traits, `ta_sauron`.
- `export_units.txt`: item 5 stage 5a, then 5b after the owner's rulings; Eldar descriptions that say "Noldor"; "Ñoldor of Eregion".
- Scripts with displayed strings: `court_voice_dark.nut`, `last_wishes.nut`, `letters_data.nut`.

Run `gen_settlement_text.py` afterwards if the names text file was touched. Where a changed name is also a character or settlement name, add it to `descr_names.txt` too.

Verification: the item 5 classifier reports zero in classes A, B and E; gate for the words Sauron, Dark Lord, Papal, Pope, Church, Masjid, Cathedral, Bishop, Cardinal in name keys returns only what the owner chose to keep; spot-check in game: an orc temple, an elf temple in a captured Eastern-European-culture town, the unit cards of five renamed units, a Noldor diplomat.

Depends on: steps 3 and 4 for the unit text (the classifier uses faction ids); otherwise independent and can be done early for items 1 and 2 under options 1A and 2A.

### Step 7. Regenerate and re-verify

Only if EDU or EDB changed beyond faction lists: the usual chain (`gen_start_garrisons`, `gen_castle_data --apply`, `castle_keep --apply` then `late_line` recruit, `rebuild_boon_data --apply`, `gen_recruit_filter --apply`, `gen_renaissance_data`, `gen_volunteer_data`, `gen_unit_upgrades`, `gen_research_data --apply`, `gen_army_sort --apply`, `check_castle_data`). Run the tests in `_session_tools/tests/` after updating their expected ids. Re-gather the Unit Library and tell the owner the unit viewer needs a restart (do not restart it).

Verification: the gates of steps 2 to 5 still pass after regeneration (this is what catches a generator that still writes an old id). Then a 30-turn soak.

### Step 8. Documentation and memory

Regenerate catalogs and `docs/faction_recruitment/`; add the glossary to `docs/TECHNICAL_NOTES.md`; add the history line to dated docs; update the memory notes that name the ids (Middle-earth plan, comment batches 2 and 3, religions, Realms).

## 8. Risks

| Risk | Where it bites | Mitigation |
|---|---|---|
| A stale `noldor` silently changes meaning | any tool, doc, backup or generated file not updated before step 4 | steps 3f and 3g; simultaneous mapping for tools; never restore pre-migration backups |
| Generated files overwritten by tools | `realm_data.nut`, `castle_data.nut`, `region_map_colours.nut`, the AI database, mercenary pools, `descr_regions.txt` religions | change the generator first, then regenerate; re-run the gates after step 7 |
| `rename_lib.py` / `rename_apply.py` word maps | would write "Noldor" over Galadhrim text and "Mordor" maps over orc text | neutralise in step 0 |
| `rename_slot2.py --restore` is a whole-file restore | wipes later work | do not use it; undo by running the reverse rename |
| Engine binds religion names | `catholic`, `islam`, `orthodox`, `heretic` | probe 2; per-id fallback to display-only |
| No papal faction with `catholic` factions present | unproven in this mod | probe 1 and a soak; fallback 2A |
| Ancillaries (and possibly traits) are stored by position | deleting `ta_sauron` or moving entries | rename or neutralise in place; never delete or insert mid-file. Old saves do not matter, but running test saves do |
| Text keys also needed in `descr_names.txt` | any renamed character or settlement name | add to both; `descr_names.txt` is Latin-1 with CRLF |
| CRLF `.nut` files | Python text-mode writes turn them into LF | patch in binary; check with Python, not grep |
| Truncate-before-read | `open(p, 'w').write(f(read(p)))` empties the file | read fully, then write; this emptied EDU once |
| Regex `\b` typed through a shell heredoc becomes a backspace | every word-boundary swap in this plan | write patch scripts as files; check for `chr(8)` |
| Scripts look names up by string | `::game.religionId("polish" / "evil" / "beastmen")`, `DARK_FAITHS` in `allegiance.nut:31`, `orders.nut:340`, `taint.nut:38`, `revival.nut:164`, `scars.nut:945`; faction-keyed tables in 13 + 27 scripts | none of the looked-up religion ids is renamed; faction tables are in steps 3e and 4c |
| AI database ranges are ordinal | deleting or moving a block in `descr_sm_factions.txt` | option 2B keeps the block; renames do not move blocks |
| `descr_sm_factions.txt` `horde_unit` lines name units | only if unit types were renamed | they are not |
| Stale `.strings.bin` | `strat`, `missions`, `diplomacy`, `quotes`, `building_battle`, `climates`, `export_advice` | delete the cache when the text file is edited |
| `map.rwm` cache | after any `descr_regions.txt` edit | delete it; first launch rebuilds |
| `export_units.txt` has LF-only blocks | whole-file newline normalisation | edit values only, keep each line's ending |
| Building icons live in packs | renaming level ids | level ids are not renamed |
| Lower-case match misses mixed-case ids | `Faction="NOLDOR"`, `Combat_V_Faction_NOLDOR`, logo constants | the tool handles the first two; the gates check upper-case forms separately |

## 9. What could not be determined

- Whether the game runs cleanly with no papal faction while `catholic` factions exist (probe 1).
- Whether `catholic`, `islam`, `orthodox` can be renamed without errors (probe 2). `heretic` was not considered for renaming.
- Whether M2EX prefers a present but stale `.strings.bin` over the `.txt` (probe 3).
- Which culture variant of a building name the player sees in a captured settlement (the builder's culture or the settlement's); it decides how visible the unfinished variants are. All variants are fixed anyway.
- Whether traits are stored by position like ancillaries. The plan assumes yes.
- Whether the custom-battle menu shows `UI_FACTION_*` strings ("DENMARK", "THE PAPAL STATES"). They are fixed anyway.
- Whether the unit viewer or its comment store keys anything on faction ids or folder names.
- The complete list of tools naming the old ids: only token counts and the top files were gathered. Re-run the search at execution time.
- Whether `Sauron` and `The_Dark_Lord` in `descr_names.txt` are used by any faction other than `papal_states`.
- Nothing here was tested in game.

## 10. Open questions for the owner

| # | Question | Recommended answer |
|---|---|---|
| Q1 | Item 2: should the "Mordor" faction disappear from the map, or only lose the names Sauron and pope? | Disappear (option 2B): remove it from the campaign and drop its papal role, keep the slot dormant. If the probe fails, fall back to renaming only. |
| Q2 | Does "get rid of Sauron" include his servants in unit names and descriptions (Nazgûl, Witch-king, Khamûl, Mouth of Sauron, Minas Morgul, Morannon), and Saruman's (Isengard, Orthanc, White Hand)? | Yes for names (stage 5a). Descriptions in stage 5c. |
| Q3 | Who gets Syracuse and Messina when the faction goes? | Rebels, like other unowned provinces. |
| Q4 | Item 1: do the Papal protectorate nation ("Papal Guard", "Papal Medium Poleaxes", `prot_papal`) and the ten knightly orders (Templar, Hospitaller, Teutonic, ...) count as real religion names to remove? | No. They are real-history European content the owner designed on purpose for the Commonwealth and Europa, like the other protectorate nations. Say so explicitly, because a blind search for "Papal" would hit them. |
| Q5 | Are the Tolkien deities acceptable as the fictional faiths (Shrines of Melkor, House of the Valar, Sanctuary of Elbereth, Great Temple of Eru, Great Halls of Mahal, Hunters of Oromë)? None is in `lore.md`. | Yes, keep them: they are not real religions, and they are already the rewritten names. Add one line to `lore.md`. |
| Q6 | Item 1: rename the religion ids too, or only what the player sees? | Ids too for `pagan`, `orthodox`, `islam`, `catholic` where the probe passes; keep `heretic`. |
| Q7 | Item 1: how far into vanilla prose? About 1,900 religious words remain in building descriptions, missions, historic events and quotes. | Names and titles everywhere; descriptions for the temple chains and guilds; leave historic events, quotes and pope mission text that can no longer appear. |
| Q8 | Items 3 and 4: where do you still see the old names? On screen they are already swapped; the leftovers I found are in section 5.3. Is the request about the internal ids (as seen in tools, docs and the unit viewer)? | Assume both: fix the leftovers and rename the ids. And rename the "Eregion" dominion (earned by destroying the Noldor) to "Arthedain", since that is the land they hold. |
| Q9 | Should Galadhrim text still say Lothlórien, Lórien, Celeborn, Galadriel? Lore puts them in Portugal, arrived from another Earth. | Faction strings become "Galadhrim ..."; leaders keep their names; descriptions in stage 5c. |
| Q10 | Should internal unit type ids be renamed as well (`me_eregion_*`, `Mordor Orcs`, `Galadhrim Heavy Swordsmen` which is a Sindar unit)? | No. Display only, plus a glossary. |
| Q11 | Item 5: may peoples from "Another Earth" keep Middle-earth place and clan names where the mod itself has that place as a protectorate or fief (Gondor's fiefs, Cardolan, Rohan's Westfold, the dwarf houses)? | Keep where the mod has a matching protectorate or `fief_` resource (Gondor's fiefs, Cardolan); rename the rest. Dwarf house names: keep, add one line to `lore.md`. |
| Q12 | Undead and Hell units are "... of the Great Evil". Lore says the dead rise with no master. Drop the suffix? | Yes. |
| Q13 | Rhudaur fields Angmar-named units (Angmarim, Carn Dûm). Rename to Rhudaur, or is Rhudaur meant to field Angmar's troops? | Rename to Rhudaur; Angmar is its own faction with its own "Angmarim" roster. |
| Q14 | How much of item 5 now? | 5a now, 5b after Q11 to Q13, 5c as a unit viewer comment round. |
| Q15 | Should the dormant `papal_states` id also be renamed (to `reserved_slot`) so no data file says "papal"? | Optional; do it only if the leftover id bothers you. It is one more run of the rename tool. |
