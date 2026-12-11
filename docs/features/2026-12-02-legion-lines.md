# Legion lines (2026-12-02)

The user's request was to build four new Commonwealth "Legionnaries" lines from the Roman units of europe_ancient, and not make them recruitable for now. The user was away and said "take decisions yourself and record them". Each decision below is marked **D**.

## Source

Everything comes from `UnitLibrary/europe_ancient`. All nine looks and the cavalry share one attachment sheet per colour.

| Tier (base) | Look 1 | Look 2 (upgrade) | Look 3 (upgrade) |
|---|---|---|---|
| Militia | roman_town_watch | roman_auxilia_spearmen | roman_triarii |
| Professional | roman_hastati | roman_principes | roman_early_legion |
| Elite | roman_legion | roman_praetorian_guard | roman_urban_cohort |

Colours (europe_ancient faction rows):

| Line | Colour | europe_ancient row | Shield art |
|---|---|---|---|
| Romanus Legion | red | france (julii) | kept: winged thunderbolt (**D**: this is what "the laurels" means; the design has no laurel wreath) |
| Britonus Legion | green | hre (brutii) | Welsh dragon (Wikimedia Wiki15_Welsh_Dragon) instead of the thunderbolt |
| Polonus Legion | blue | spain (scipii) | only the eagle of the Polish Land Forces flag, in black and white |
| Burgensis Legion | grey-brown | slave (rebel) | Hospitaller cross |

- **D:** the user's "grey" shields and "brown-ish" line are the same thing, the rebel colour, which is grey-brown.
- **D:** six looks have no rebel body texture. Their grey body is the red one with the red cloth turned grey-brown (hue/saturation shift of the strongly red pixels only).

## Units

- **D:** each line has the 9 roles at each of the 3 tiers, so 27 units per line and 108 in all. A unit's three armour looks are its tier's upgrade path, as the user wrote it ("Base 1 - Militia (upgrade path)").
- **D:** names follow "<Line> <Tier> Legion <Role>", for example "Polonus Militia Legion Spearmen" or "Romanus Elite Legion Heavy Cavalry".
- Shield: every infantry unit carries the big rectangular legion scutum (roman_legion's `Shield`). Looks that came with the oval or hexagonal auxilia shield get it swapped. Cavalry carry the Legionary Cavalry's own shield (roman_legion_cavalry `Shield`).

| Role | Primary | Sidearm | Shield |
|---|---|---|---|
| Spearmen | short spear (triarii's) | none | held |
| Halberds | halberd (CRPFR Order halberdiers) | none | back; attribute for the pike wall |
| Archers | bow + quiver (roman_archers) | gladius | back |
| Crossbows | crossbow (MEDM crossbow militia) | axe | back |
| Infantry | fast pilum | gladius | held |
| Handgunners | arquebus (build_gunmen 'musket') | axe | back |
| Mounted Skirmishers | fast pilum | spear (stab) | held (cavalry shield) |
| Light Cavalry | spear | none | held (cavalry shield) |
| Heavy Cavalry | sword | none | held (cavalry shield) |

- **D:** riders are the same infantry look meshes. roman_legion_cavalry itself is the legion mesh on a horse, so infantry meshes work as riders.
- **D:** mounts. Militia: fast pony. Professional: fast pony, or heavy horse for Heavy Cavalry. Elite: heavy horse, or armoured horse for Heavy Cavalry.
- "Shield on the back, taken up with the sidearm": DONE (2026-12-02) for Archers, Crossbowmen and Handgunners, using Dale Elite Longbowmen's trick (user: "dale elite longbowmen do it"). The engine shows only the active weapon group. So primaryactive = weapon in hand + shield on the back, and secondaryactive = sidearm + shield on the arm + the primary weapon slung across the back. Those three roles now count their shield. Halberdiers have no sidearm, so theirs stays on the back.
- **D:** where a look has no sidearm group (the spear looks), one of its head variants becomes the sidearm group. Groups are never added (Boost object IDs), and the soldier then picks from one fewer head variant.
- **D:** stats come from the Commonwealth's own units of the same role: militia = lower quarter, professional = median, elite = top sixth (the regional_batch rule, with the Commonwealth as the pool instead of Gondor).
- **D:** officers are each line's school officers, taken from an existing school unit.
- Not recruitable: no EDB lines. Ownership is commonwealth, so the units show up in the viewer and in custom battles.
- **D:** cards for now are the europe_ancient card of the unit's first look, copied. They can be re-rendered later with the unit_cards pipeline.

Tool: `_session_tools/legion_lines.py`, with a dry run by default and a backup.

## Built (2026-12-02)

- `_session_tools/legion_assets.py` stages the assets: 4 attachment sheets at 2048 plus one shared normal map; the external weapon islands (halberd, crossbow, arquebus, axe, quiver) are packed at the same spot on every sheet; 36 bodies (6 grey bodies generated); 81 meshes.
- `_session_tools/legion_lines.py --apply` installs: 324 modeldb entries `leg_<look>_<role>_<colour>` and 108 EDU units (dictionary `legion_<line>_<tier>_<role>`), with names, descriptions and placeholder cards. Backup: `_backup_legion_lines_2026-12-02`.
- Shields on the back stand on their long axis (`to_back(..., long_up=True)`); arm-shield art "up" does not follow the long side on these Roman shields.
- Officers come from the line's school swordsmen: Roman / British / Polish Swordsmen of Empire, and Swordsmen of Empire for Burgensis.
- Templates for stat lines and formations: Bohemian Light Spears, Polish Knight Halberdiers (phalanx + pike), Hastati Bowmen, Scottish Crossbowmen, Roman legion, Triarii Handgunners, Roman Medieval Praetorian Cavalry, Bohemian Light Horse, Polish Heavy Horse.
- research_groups.nut is deliberately NOT regenerated: the research proposals would otherwise offer the new units, and they are not recruitable yet.
- Not seen in battle yet. To check: riders on the infantry meshes, the head-variant sidearm group on the spear looks (watch, auxilia, triarii, praetorians), the halberd pike wall.
- Look battle `LEG_Battle_01`, "Legions: Polonus vs Romanus" (2026-12-02, `_session_tools/legion_battle.py`, `--remove` takes it out). Polonus fight as the Commonwealth, Romanus as rebels; the 27 Romanus units got slave ownership for this. 20 units a side, every role, all tiers, a mix of armour looks. Checked: it loads and fights.
- Attachment sheets are saved at 1024, the body size. The engine resampled the 2048 sheets anyway and logged a warning per model.
- Cards (2026-12-02): rendered from the battle models (unit_cards pipeline: find_doubles, then build_cards export --only / render / stage / install), then badges by card_weapon_icons.py. Its colour_of now maps the dictionary prefix legion_<line>_ to that line's school colour, because the lines have no recruit groups yet.
- School specificity (2026-12-02, `_session_tools/legion_school.py`): each line uses its school's approved profile from the CW power pass (Romanus heavy armour and shield, Polonus attack/charge/morale, Britonus most attack, Burgher best defence). Every unit keeps its tier's combined score, with the points split 50/50 between its own shape and the profile (`cw_power_pass.shape`). Romanus Spearmen/Halberdiers/Infantry are disciplined. Men per unit = the school's median (foot: Britonus/Romanus 65, Polonus/Burgher 60; horse: 51/46/38/45). LEG_Battle_01 was rewritten for the new head counts.
- Fixes (2026-12-02, user: "cards for crossbowmen and arquebusiers are kinda stupid; arquebuses too far off body when stored"):
  - The slung weapon is now only the weapon's own hand/weapon-bound parts. The arquebus group's pelvis-bound powder pouches had been moving with it and held it about 15 cm off the back. Its gap to the back is now 1 cm.
  - Cards: `unit_cards/export_posed.drop_slung` runs for missile portraits. It drops torso-bound slung kit from primary groups and the arm-borne shield from the kept sidearm group, because the aiming pose swung those shields in front of the face.
  - The render and glb caches are keyed by name, not mesh content: delete the job's PNG and glb files before re-rendering changed meshes.
- Gold rim (2026-12-02, user): paint_face keeps the original pixels on a thin band along the face's edge, plus the gold within an edge zone (60 px on the scutum, 18 px on the narrow cavalry shield, at 2048). All 108 cards re-rendered.

- **Free upkeep (King's Legion, 2026-12-03):** `_session_tools/legion_upkeep.py --apply` sets stat_cost upkeep to 0 for the 108 legion units. Re-run it after any `legion_lines.py` / `legion_school.py` reinstall.
