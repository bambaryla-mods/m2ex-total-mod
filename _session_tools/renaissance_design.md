# Renaissance school: design (2026-11-14)

Part 4 of the user's 5-part request. The user decided everything below except the items marked **[my call]**.

## What it is
A fifth Commonwealth school. Where it is established, the Commonwealth can recruit national units of the historical
European and Arab nations whose realm regions it holds. Hold Bohemia and Bohemian units can be recruited in every
Renaissance province. Each nation has at most 3 units. Each extra region of the same nation raises those units'
refresh rate. Europa (`europa`) recruits all the European nations' units normally, without any school or region
condition. Old saves don't matter.

Goals: many units, each one adding something the generic European roster lacks (a weapon, a role, a famous guard,
fire, grenades, camels...).
Non-goals: steppe, Mongol and Volga nations; the Polish duchy and Pomeranian rosters; the Wagon Fort.

## Approaches considered
1. **Script-set event counters (chosen; the user framed it this way).** One counter per nation, `SS63_REN_<NATION>`.
   The script sets it to 1 when the Commonwealth holds at least one of that nation's regions. EDB lines need
   `hidden_resource school_renaissance and event_counter SS63_REN_<NATION> 1`.
2. One hidden resource per nation: rejected, because hidden resources are at 63 of 64.
3. Script-only recruitment (no EDB gating): rejected. Pools are only re-read at turn start, and the native recruit
   list would show the units anyway.

## Map and realm changes
- **Realm region fixes** (pins in `gen_realms.py`, then `--apply`):
  - Sopron moves to Hungary.
  - Regensburg moves to Swabia.
  - New **Bulgaria** region: Sofia and Vidin.
  - New one-province regions **Bosnia** (Bobovac), **Albania** (Durazzo) and **Switzerland** (Bern).
  - The generator's 2-4 province rule is relaxed for these regions.
  - Check that each moved province borders its new region.
  - New realm titles, region titles and overlay colours for the new regions.
- **Italy:**
  - Add **Florence** as a new settlement and province at about tile (719,547), carved from Pisa and Bologna. It joins
    the Liguria realm region. Done with the editing-campaign-map playbook (carve_regions/region_data, 5x5 port rule).
  - Rename the display names only: **Rimini -> L'Aquila** and **Messina -> Reggio**, where they stand. Internal ids
    stay. Polish names in city_names are updated too.

## School flow
Exactly like the other schools: a fifth option in the conquest prompt (`schools.nut` SCHOOLS/ORDER,
`school_choice.nut`), the same price formula, established one province per turn, hidden resource `school_renaissance`
(the 64th and last slot).
- **[my call]** Renaissance has no cluster boon and is left out of the under-representation penalty. Those rules are
  about nation schools sharing the map, and Renaissance has no "own" lands.

## Nation gating and rate (`renaissance.nut`, CORE, plus `renaissance_data.nut`)
- **Nation table:** nation -> realm region ids -> units.
- **Holding a region** means holding every province of it, the same rule that queues a region for a school choice
  **[my call]**.
- **When it runs:** at Commonwealth PreFactionTurnStart (before the pool update) and on map load.
  - It counts the regions held per nation.
  - It sets `SS63_REN_<NATION>` to 1 or 0.
  - It sets the replenishment of each Renaissance line to `base x min(1 + 0.25 x (held - 1), 2)`.
  - Replenishment uses `buildings.capability(level, chain, i)` + `setCapabilityReplenishment`, the school_boons
    pattern, verified by unit name.
- **Counters are global.** Only Commonwealth lines read them, so that is fine.
- **Line order:** Renaissance lines are inserted BEFORE each level's school_boons block, so school_boons' "last n
  lines" check still holds. The boon/EDB consistency check is re-run.

## Units (EDU, models, EDB)
- **Source:** each unit is imported from its source mod (CRPFR / MEDM_1185 / Tsardoms-3.0), following the
  polonus_rework.py / britonus_rework.py way:
  - the FIRST modeldb definition;
  - texture rows for commonwealth, **europa**, merc and slave;
  - cards and unit text;
  - no officers;
  - +3 armour level per upgrade, all 4 tiers written out.
- **Ownership:** `commonwealth, europa, slave` (Arab and Ottoman units: `commonwealth, slave`). Not in merc pools.
- **Stats [my call, following the 2026-11-11 rescale rule]:**
  - Each unit is paired with the closest `European *` unit by role. Every stat = max(source, pair).
  - Squad size is the pair's size. Price and upkeep are the pair's.
  - The pairs are listed in the build script for review.
- **EDB [my call]:** each unit goes on the same building levels as its paired European unit, at that line's rate and
  max.
  - Commonwealth line: `factions { commonwealth, } and hidden_resource school_renaissance and event_counter
    SS63_REN_<NATION> 1`.
  - Europa line: europa's own requirement copied from the paired line (e.g. `event_counter ESC_MORDOR 1`). European
    nations only.
- **Missing models:** a unit whose model or textures can't be imported is swapped for the next-best unit of the same
  nation, and every substitution is reported.
- **Tool:** `_session_tools/renaissance_build.py` (dry run by default). Backup in
  `data/_backup_renaissance_2026-11-14/`. After the EDB changes, run `gen_recruit_filter.py --apply`.
  - Do NOT use gen_school_migration.py or gen_merc_pools.py.

## Recruitment filter
- `gen_recruit_filter.py` maps lines with `event_counter SS63_REN_<NATION>` to group `<nation>` (labels = nation
  names, after the schools and auxilia, before Other).
- **[user]** `recruit_filter.nut`: the button column becomes a **dropdown**. One button shows the current group
  ("Hungary ▾"). Clicking it opens a list of only the groups this settlement offers.

## Nations (48) and units (≤3)
C = CRPFR, M = MEDM_1185, T = Tsardoms-3.0. Regions are realm regions after the fixes.

| Nation | Regions | Units |
|---|---|---|
| Bohemia | Bohemia | Hussites C, Hussite Pavise Gunners T, Hussite Pavise Crossbowmen T |
| Hungary | Hungary, Transylvania | Hussar Lancers T, Vitezi Heavy Horse Archers T, Hajduks T |
| Romania | Moldova, Transylvania | Calarasi Horse Archers T, Boieri Noble Cavalry T, Plaiesi Archers T |
| Poland | Greater Poland, Lesser Poland, Prussia, Ruthenia | Greater Poland Guard C, Silesian Mailed Swordsmen C, Czersk Guard C |
| Lithuania | Lithuania, Belarus | Bajorija C, Giltine's Chosen M, Samogitian Archers C |
| Ukraine | Ukraine, Ruthenia, Wild Fields | Cossack Musketeers C, Cossack Cavalry C, Kievan Palace Guard M |
| Russia | Muscovy, Novgorod, Pomorie, Vyatka | Russian Vityaz Cavalry T, Novgorod Berdiche Axemen C, Dvortsova Strazha Halberdiers T |
| Teutonic Order | Prussia, Livonia | Teutonic Knights C, Order Halberdiers C, Sword Brethren C |
| Old Prussians | Prussia | Prussian Horse Archers C, Prussian Heavy Axemen C, Sudovian Javelinmen C |
| Livonia | Livonia | Livonian Auxiliaries C, Latvian Crossbowmen C, Estonian Rebels C |
| Finland | Finland | Finnish Archers C, Chude Militia M, Sami Axemen C |
| Denmark | Denmark, Skane | Danish Knights C, Zealand Swordsmen C, Skjoldborgs Crossbowmen M |
| Sweden | Sweden | Swedish Lancers C, Gotland Footmen C, Swedish Knights C |
| Norway | Norway, Uplands | Norwegian Knights C, Norwegian Archers C, Atgeirmenn M |
| HRE / Germany | Franconia, Lower Saxony, Westphalia, Swabia, Pomerania, Austria | Gothic Knights C, Knights With Hammers C, Reiters C |
| Switzerland | Switzerland | Reisläufer Pikemen T, Reisläufer Halberdiers T, Swiss Pavise Hookgunners T |
| Low Countries | Low Countries | Flemish Pikemen T, Brabançons M, Burgundian Archers T |
| England | Wessex, Dumnonia, Northumbria | Billmen M, Hobilars M, White Company Men-at-Arms T |
| Wales | Northumbria | Welsh Longbowmen M |
| Scotland | Scotland, Argyll | Scots Pikemen M, Noble Highland Archers M, Clansmen M |
| Ireland | Ireland, Munster | Galloglaich M, Irish Kerns M |
| France | Champagne, Burgundy, Brittany, Occitania | Gendarmes T, French Mounted Archers C, Huissiers d'Armes Voulgiers T |
| Occitania | Occitania | Chevaliers de Toulouse M, Toulousain Crossbowmen M, Provencal Voulgier Serjeants T |
| Castile | Leon, New Castile, Portugal | Jinetes M, Rodeleros Swordsmen T, Knights of Santiago M |
| Aragon | Aragon, Valencia | Almogavar Skirmishers T, Catalan Crossbowmen T, Catalan Knights T |
| Al-Andalus | Andalusia | Andalusian Noble Lancers M, Moorish Nobles M, Moorish Light Archers M |
| Milan | Lombardy | Sforzeschi Knights T, Ronconieri Milanesi T, Carroccio Standard M |
| Venice | Lombardy | Venetian Heavy Infantry M, Arsenalotti Arbalestiers T, Fanti da Mar T |
| Genoa | Liguria, Corsica | Genoese Pavise Arbalestiers T, Genoese Marines T, Banner of Saint George T |
| Florence | Liguria | Florentine Citizen Pikemen T, Pisan Archers T, Sienese Handgunners T |
| Papal States | Lazio | Papal Guard M, Cohorta Pontifica Guard T, Pontifical Swiss Guard T |
| Naples-Sicily | Southern Italy, Sicily, Sardinia | Sicilio-Norman Knights M, Sicilio-Norman Foot Knights M, Sicilian Javelineers T |
| Croatia | Dalmatia | Uskok Arquebusiers T, Croatian Cuirassiers T, Oklopnici Halberdiers T |
| Bosnia | Bosnia | Bosnian Royal Guard T, Krajisnici Axemen T, Bosnian Crossbowmen T |
| Serbia | Serbia, Morava | Vlastela M, Serbian Gusars T, Puskari Arquebusiers T |
| Bulgaria | Bulgaria | Bolyars Noble Cavalry T, Zhelezoodezhdnitsi Heavy Macemen T, Samostreltsi Heavy Crossbowmen T |
| Albania | Albania | Stradiots T, Arvanite Heavy Lancers T, Tosk Heavy Macemen T |
| Byzantium | Thrace, Macedonia, Peloponnese, Bithynia, Ionia, Paphlagonia | Varangian Guard M, Cretan Archers T, Siphonatores T |
| Ottomans | Thrace, Bithynia, Ionia, Lycaonia, Cappadocia, Paphlagonia | Janissary Arquebusiers T, Kapikulu Sipahis T, Humbaraji Grenadiers T |
| Georgia | Georgia | Monaspa Lancers M, Khevsur Heavy Swordsmen M, Svanian Hunters M |
| Armenia | Armenia, Cappadocia | Nakharar Lancers M, Royal Asbeds M, Heavy Cilician Swordsmen M |
| Hospitallers | Ionia | Knights Hospitaller M, Hospitaller Foot Knights M |
| Egypt | Egypt | Royal Mamluks M, Naffatun M, Tabardariyya M |
| Levant | Syria, Judea, Nabataea, Jazira | Hashashim Mercenaries M, Faris Lancers T, Fityan Swordsmen T |
| Iraq | Mesopotamia | Hashem al-Calipha Guard M, Abna Heavy Spearmen M, Askari Horse Archers T |
| Arabia | Hejaz, Yemen, Hadramaut, Al-Hasa, Dhofar | Bedouin Camel Riders M, Bedouin Cavalry M, Desert Archers M |
| Maghreb | Morocco, Maghreb, Ifriqiya, Tripolitania | Abid al-Makhzen M, Veiled Tuareg Camel Riders M, Urma Regular Cavalry M |
| Crusader States | Judea, Syria, Cappadocia | Knights of Jerusalem M, Turcopoles Horse Archers T, Knights Templar M |

## Build order
1. Map: Florence plus the renames, then the realm fixes (gen_realms and the title/overlay regenerators).
2. Unit import: EDU, models, cards and text, with a pairing report.
3. EDB lines, the hidden resource, `renaissance_data.nut`, `renaissance.nut`, and the school entries.
4. Recruit filter regen plus the dropdown.
5. Checks: boon/EDB consistency, script compile on a launch. The in-game test happens only when the user says the
   game is closed (a new campaign is needed).

## Left to the builder
Exact template pairs, building levels per unit, the Florence carve shape, the realm titles for the new regions, and
dropdown styling.
