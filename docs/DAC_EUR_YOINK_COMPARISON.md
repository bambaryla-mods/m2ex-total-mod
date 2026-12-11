# What we could take from Divide and Conquer EUR (2026-11-23)

> History note (2026-12-04): this document predates the terminology rename. Old ids used here: `noldor` = the Galadhrim (now `galadhrim`), `eregion` = the Noldor (now `noldor`), `papal_states` = Mordor (removed from the map, the slot is dormant), religions `catholic` / `orthodox` / `islam` / `pagan` = now `orcish` / `elvish` / `eneidain` / `southron`. Glossary: `docs/TECHNICAL_NOTES.md`.

The comparison is data-only. I matched every DaC unit's model files (mesh and textures, by content hash) against every file in SS6.3's `unit_models`. I have looked at none of these models in game, so "replace" means "DaC has a different, usually newer, model for a unit we also have". It does not mean the model looks better. That needs side-by-side previews.

## Headline numbers

- DaC has 946 units in its EDU and SS6.3 has 1011.
- 767 DaC units use mesh files that SS6.3 does not have at all.
- 72 DaC units use models SS6.3 already uses, identical files (mostly dwarves, Thorns, and some Adunaim/Angmar).
- 53 DaC units sit on the same path as an SS6.3 model but the file differs. That points to DaC having updated a model we got from an older version (Rohan, Dale, Greenway, Lumbermen and others).
- 12 DaC models already exist in SS6.3 as files but no unit uses them. Most are Adunaim (`Aduniam/new_*`): we already have them on disk.

Where SS6.3's models come from now: Gondor is almost all NGU (old New Gondor Units). Arnor, Eriador, Dale, Harad, Goblins, Ondonti and most Uruks use old TATW `EN_Lmail_Hmail` models. Yrch use old Isengard models (`ES_Greek_Greek_Heavy`). DaC replaced nearly all of those with newer sets: GAW (Gondor), NAU (Arnor), `harad_reforged`, `_arktos` (Rhûn), `armo` (Angmar), `Isen`, `mordor`, `moria`, `eredluin`, `high_elves_dac`/`eregion`/`lindon`, and `reforged`.

Faction slots: SS6.3 uses 30 factions plus rebels, which is the default cap of 31. M2EX can raise it (`max_factions` in `data/descr_ex.txt`), so a new faction is possible without dropping one. It is still a big job (strat, banners, cultures, traits, our scripts).

---

## a) Replacing models of units we already have

Same unit name or role, different DaC model. Biggest gains first.

| SS6.3 faction | DaC source | Units that would get a new model |
|---|---|---|
| **Gondor** (all NGU now) | Gondor, GAW set | Gondor Infantry, Gondor Spearmen, Gondor Pikemen, Gondor Archers, Gondor Cavalry, Citadel Guard, Fountain Guard, Guards of Osgiliath (now an old `goog` model), Axemen of Lossarnach, Lossarnach Nobles → Household Guard, Blackroot Vale Archers, Minas Ithil Guardians (newer NGU file), Pelargir Marines → Lebennin Marines |
| **Dol Amroth** | Gondor's Dol Amroth units, GAW | Knights of the Silver Swan, Talon Knights |
| **Arnor** (old TATW + aum) | Eriador, NAU set | Arnor Knights → Arthedain Knights / Royal Guard, Dismounted Arnor Knights, Arnor Men at Arms → Fornost Men-at-Arms, Arnorian Archers → Sworn Archers, Arnor Spearmen → Sworn Spearmen, Eneidain Elite Rangers → newer Troll-slayers |
| **Eriador** (old TATW) | Eriador, NAU_ranger | Eneidain Rangers → Dúnedain Rangers, Eneidain Swords → Dúnedain Armsmen, Mounted Eneidain → Dúnedain Scouts, Greenway Guards/Sentries (updated files), Lumbermen and Sindar Hunters (updated files), Breeland Militia → Gate Keepers / Watchmen |
| **Rohan** | Rohan | Updated versions on the same paths: Éored Heavy Lancers, Riddermark Skirmishers, Eorling Swordsmen, Eorling Archers, Eorling Militia, Helmingas. New models: Eorling Axemen (reforged), Riddermark Axemen (reforged), Royal Guard → Mearas Horse Guards, Dismounted Royal Guard → Mearas Defenders, Rohan Riders → Rohirrim (upgraded model), Éored Horsearchers → Rohirrim Archers |
| **Dale** (old TATW) | Dale | Updated files: Athala Rangers, Bardian Marksmen, Dale Swordmasters, Dale Swordsmen, Rhovanion Gadrauhts, Horseguards. New: Earls → dale_paladin, Rivermen → Esgaroth javelins, Longbowmen → Dalian Longbowmen |
| **Thorns** | Dorwinion | Vintner Court Knights and Paladins (new court models), Vintner Court Axe/Bow/Spearguard (DaC moved these to its own folder; newer files), Thornland Infantry/Swordmasters/Bowmen/Levies → Elvellyn Infantry/Hammerguard/Marksmen/Vineguard. The Thorn units themselves are identical files. |
| **Rhûn** | Rhûn, `_arktos` set, about 30 units | Whole roster: Clansmen, Clan Warriors, Clan Guard, Clan Hunters, the Lôke-* Rim set (archers, pikemen, swordsmen, cavalry, bodyguard), Horse Guard, Easterling Cavalry. This is a full restyle, so check it against the lore first (Rhûn = humanoid aliens). |
| **Harad** (old TATW `zz*`) | Harad, `harad_reforged` | Southron Lancers, Archers, Pikemen and Warband, Haradrim Archers and Spearmen, Serpent Guard (cav), Mûmakil crew |
| **Adunaim** | Ar-Adunaim | Already on disk, just unused: Naru n'Aru Royal Knights (we use a merchant model), Household Guard and Royal Guard (both use a Rôzadan spearman model now), Rôzadan Footmen, Rôzadan Halberdiers (we use a *Dale* halberd model), Ar-Pharazôn's Faithful, Azrazâir Crossbowmen. New: Abrazanim Nardubawîb/Nardutârik, Adûnâim Armsmen, Azrazâir Warriors/Marines |
| **Angmar** (old `angmar` + TATW) | Angmar, `armo` set | Witch-Knights (we use a Norse swordsman model), Guardians of Carn Dûm, Angmarim Archers, Angmarim Thralls, Rhudaur Huskarls, Rhudaur Landsmenn, Warg Skirmishers |
| **Eldar** | Lindon + Imladris | Lindon Longspears, Nobles of Mithlond, Smiths of Eregion, Light Archers/Swordsmen → Bow/Sword Quendi, Eldar Lancers → Eldarinwë Roquen, Eldar Archers/Swordsmen → Ñoldor Archers/Swords |
| **Noldor** (Lórien `gld_*` models) | Lothlórien, reforged Galadhrim | Galadhrim Swords, Noldor Spearmen → Galadhrim Spearmen, Noldor Archers → Galadhrim Archers, Rangers of Lothlórien → Marchwardens, Noldor Sentinels → Lórien Sentries |
| **Sindar** (`silvan`) | Woodland Realm | Sindar Spearmen/Archers/Axemen have DaC versions under the same names (Imladris `high_elves_dac`). Knights of Erynnor, Sentries of Erynnor and Sindar Nobles have updated Mirkwood files. |
| **Altishar-Luin** (old `ered`) | Ered Luin, `eredluin` set | Same names: Firebeard Warriors, Gabilgathol Guard, Grimborn Reavers, Longbeard Crossbows, Tumunzahar Nobles, Azaghâl's Tomb Protectors, Broadbeam Marksmen (updated), Militia/Pikemen/Scouts → Ered Luin Militia/Scouts |
| **Norgebor** | Erebor | Iron Guard → `iron_soldiers` Iron Guard. The rest of Norgebor is identical files already. |
| **Uruks** (old TATW Mordor) | Mordor | Uruks, Uruk Maulers, Uruk Archers, Uruk Halberds, Uruk Bodyguard, Olog-Hai (reforged), Mountain Trolls, Minas Morgul Guardians (new morgul set), Morannon Guard (updated file) |
| **Yrch** (old Isengard models) | Isengard, `Isen` set | The cleanest 1:1 swap: Yrch Infantry → Uruk-hai Infantry, Pikemen, Crossbow, Archers (scout), Berserkers, Raiders, Bodyguards, Warg Riders, Guards of the Orthanc |
| **Goblins** (old TATW Moria) | Moria Goblins | Goblin Infantry, Goblin Archers, Snaga Archers, Snaga Skirmishers, Warg Riders, Heavy Goblin Infantry/Halberd → Black Pit Infantry/Halberd |
| **Ondonti** (old TATW orcs) | Gundabad / Moria | Ondonti Band, Marauders, Halberdiers, Snaga Stalkers. These are a judgement call: Gundabad snow-orcs suit the cold east. Snow Trolls are an updated file. |

Nothing to replace for Commonwealth, Europa, Imperium, Hell, Forest, Tanarukk, Undead or Svartálfar. Those use Warhammer, Renaissance and other non-LOTR sets that DaC doesn't have.

---

## b) New units we don't have yet

Only units with no SS6.3 equivalent. The best picks per faction are in **bold**.

- **Gondor:** **Knights of Anórien**, **Pinnath Gelin Cavalry + Footmen**, Riders of the Green Hills, **Territorial Swordsmen/Guardsmen/Watchmen/Cavalry** (a full levy tier), Anfalas Strandguard and Herdsmen, Defenders and Marksmen of Anórien, **Lamedon Clansmen + Champions**, Osgiliath Veterans, **Ringlo Pikemen + House Guards**, Steward's Guard, Captain's Bodyguard, The White Company, Ithilien Rangers (we only have them as rebels)
- **Dol Amroth:** Royal Swan-Guard
- **Arnor / Eriador:** **Cardolan Riders, Heavy Cavalry and Sentinels**, Annúminas Gateguards, Eriador Heavy Pikemen, Council's Guard, Dúnedain Axemen, Blademasters, **Steelbowmen** and Wardens, **Grey Company**, Eriador Marksmen and Protectors, Ruffians, Sons of Númenor, Sworn Defenders, Watchmen Bow/Swordguard, Tharbad Warhammers
- **Rohan:** **Red Shields of Erkenbrand**, **Guard of the Golden Hall**, King's Horseguard, Mearas Champions, Riders of the Fold (heavy horse archers), **Shieldmaidens**, Éored Footmen, Eorling Spearmen, Red Axemen of Westfold, Helm's Hammers, Guard of the Caves (dwarves), Rohan Bodyguards. Skip the two "Lego" units: going by the folder name (`_units/lego`), they look like joke models.
- **Dale:** Dalian Billmen, **Lake-town Pikemen**, Northman Militia, Hearthguard, Royal Guardsmen, Barons, Dalian Paladins
- **Thorns:** Avari/Moriquendi (we have these as mercs): Gladelords and Gladeriders (cav), Stalkers, Spearmen, Gladeguard, Protectors, Sentinels, Glademasters
- **Rhûn:** **Dragon-Wrath** set (Kataphracts, Shields, Swiftblades, Guardians, Crossbowmen), Claw/Fang/Fire-Guard, **Süri'ut Chariots**, Zaghûr Hammerlance, Kholad Emberguard, Kar's Chosen (flamethrowers), Wardens of the Golden Sun, Thûlkar Ironbound, Zarkhura Fangs, Rhâlkhûn Dragonpikes
- **Harad:** **War Beasts of Harad** (rhino riders), **Serpent Archers** (horse archers), Black Snake Guard, Serpent Bladesmen and Spearmen, Muhad Warriors, Beasttamers and Berserkers, Hasharii Shadows, Troll-man Champions and Hunters
- **Adunaim:** the **Númenórean** set (Vanguard, Cohort, Shieldguard, Marksmen, Swordmasters, Pharazim Nobles, Seafarers of Nindamos), Alcarondas Faithful, Legion and Sunderers, Abrazanim Halberdiers, Phalanx and Telemnarnarîka, Azrazâir Archers and Boarding Pikes, Belegaer Archers, Footmen and Pikemen, Balakêth Axeguard, Naru Sentinels, Royal Legion of Armenelos, Rôzadan Archers, Melkor's Executioners and Marksmen
- **Angmar:** Angmarim Pikemen and Warriors, Shadowknights, Shadowmaces and Shadowswords, **Witch-Realm Inquisitors**, **Dreadguard of Carn-Dûm**, Ettenmoors Troll-Hunters, Warlord's Chosen, Thrall-masters, Hillmen, Rhudaur Savages, Spearmen and Swordsmen. Its orc units (Gram Marauders and others) and Black Trolls don't fit, because Angmar is Men only in our lore.
- **Elves**, about 160 units across 5 DaC realms. Highlights:
  - Lindon: **chariots**, Falathrim Skirmishers, Mithlond Axeguard and Wavebreakers, Moon Guard
  - Eregion: the whole Fëanorian set (lancers, Himring, Celegorm, Maedhros, Carnil Sharpshooters)
  - Imladris: Amanyar, Barad Eithel, Mithrim and Noldorin Cundo sets
  - Lothlórien: Galadhrim Mounted Company and Mounted Archers, Hîtherbin lancers, Guardians of Caras Galadhon, Yavanna's Chosen
  - Woodland Realm: **stag riders** (Nandor Stagriders, Arthírochon), Nandor Palace, Spear, Axe, Bow and Gateguard, Elder Council

  Our Noldor have only 7 units, so they gain the most.
- **Dwarves:** **War-goat cavalry** (Spearguard, Hammerguard, Chariots) and **War Boars** (War Boars of the Blue Mountains, Durin's Warborn); our dwarves have no cavalry at all. Also Iron Crossbowmen and Pikemen, Legionaries of Erebor, Legion Crossbows, Mithril Guard, Gabilgathol Barukrâm and Pikemen, Longbeard Javelins and Spearmen, Buzra-dûm Ziraknazg.
- **Uruks:** Black Uruks (+ archers, halberds, spears, warg-riders), Morannon Gâthrak, Mauburz and Shâradûrz, Morgul Durbûrz and Krûshûrz, Desert Uruks, Troll Drummers, Armoured Olog-hai, Great Beasts
- **Yrch:** **Nazg-hai** (+ archers), Orc-Men Baneguard and Spearguard, Bloodplate Berserkers, Uruk Reavers, Trolls of the White Hand, Champions of the White-Hand (cav), Lurtz's Hunting Pack
- **Goblins:** **Black Pit** set (spears, crossbows, archers, warg-riders), **Cave Trolls** and Cave Troll Drummers, Mountain Guards, Spears and Berserkers, Uruk Overseers
- **Ondonti:** Gundabad **Snow-Orc** Raiders, Scouts and Spears, Blackshield set, Half-trolls, Wolfguard, White Wolves

---

## c) DaC factions we don't have

| DaC faction | Units | What it is | Fit for SS6.3 |
|---|---|---|---|
| **Khand** | 22 | Variag steppe nomads: horse archers, kataphracts, crossbow chariots, assassins | Strong. A steppe or Central Asian horse people. They could also become Rhûn units or rebel/merc pools. |
| **Dunlendings** | 21 | Celtic hill clans, berserkers, Wulfsworn, Drúedain | Good as a native or barbarian faction. We already have a few Dunland models as rebels. |
| **Enedwaith** | 12 | Gaelic clans: war wagons, billmen, huntsmen | Small. Better merged with Dunlendings or used as a rebel/merc pool. |
| **Anduin Vale** | 25 | Beornings, skin-changers, Woodmen, Éothéod | Good flavour. Some is already in Lacon-Um (Beorning Axemen, Éothéod Horsemen). Could be a faction or a merc pool. |
| **Dol Guldur** | 26 | Mirkwood orcs, giant spiders, forest trolls, Khamûl's easterling shadowknights | An evil forest faction. Possibly units for Forest Hordes or Undead instead. |
| **Blue-Crag Goblins** | 35 | Blue goblins, crag trolls, **Dourhand** (evil dwarves), auroch riders | The Dourhand dwarves could suit the **Svartálfar** (hostile dwarves) if we want them off Warhammer models. |
| **Gundabad** | 24 | Snow-orcs, pale uruks, half-trolls, wolf riders | Fits **Ondonti** or a new cold-north orc faction |
| **Isengard** | 23 | Uruk-hai | Not new. It's what Yrch should look like (see a). |
| **Mordor** | 30 | Black Uruks, Morgul, trolls | Not new. It feeds Uruks (see a). Our `papal_states` Mordor is only a placeholder. |
| **Moria Goblins** | 29 | Goblins, Black Pit, cave trolls | Not new. It feeds Goblins (see a). |
| **Extra elf realms** (Lindon, Imladris, Lothlórien, Woodland, Eregion) | ~160 | 5 realms against our 3 (Eldar, Noldor, Sindar) | A 4th or 5th elf faction is possible. The cheaper route is to spread the units over our three. |
| **Khazad-dûm / Erebor / Ered Luin** | 73 | | Already covered by Lacon-Um, Norgebor and Altishar-Luin, mostly with identical files |
| Reunited Kingdom, Spawning Pool | 2 + scripted | Script factions | Nothing to take |

## Suggested order

1. **Yrch → Isengard models** and **Gondor → GAW**. Both are clean 1:1 swaps of our oldest models, and the names already line up.
2. **Adunaim**: hook up the 7 models already on disk (no import needed) and fix the units that wear other factions' models.
3. **Harad, Angmar, Goblins, Uruks**: swap to the newer sets.
4. **Dwarf cavalry** (goats and boars) and **elf chariots and stag riders**: new roles we don't have.
5. **Rhûn `_arktos`** and **Khand**: only after a lore check.

Before any swap: a side-by-side preview of old against new (texpreview renders, or a custom battle). The earlier imports showed that file data alone doesn't predict the look (the DLV models were rejected).
