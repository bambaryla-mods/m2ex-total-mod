# Commonwealth power pass: calls Claude made overnight (2026-11-22)

The user was away ("take the calls if unsure and record them"). Each line is a decision to check. Most are easy to change.

## New unit models

1. **One model per new unit, every armour level.**
   - The new infantry use ONE built model for all their armour levels.
   - Why: each weapon transplant is a separate build, and the base units' upgrade models differ in shape.
2. **Britonus Mounted Knights = the existing `english_knights` / `english_knights_ug1` models** (vanilla English Knights). They already have Commonwealth textures, so no mesh work is needed.
3. **Scottish Crossbowmen are built on `eu_noble_swordsmen_scotland`** (the Scottish Noble Swordsmen, plate), not on the Noble Pikemen model.
   - Why: the Noble Pikemen mesh exists only inside the game's packs. Only MEDM has it loose, and MEDM's copy may not match SS6.3's textures.
4. **No quivers on the new bow and crossbow units.** A mesh cannot gain new groups, so only the weapon itself is moved over.
5. **Donor weapons:**

   | New unit | Weapon taken from |
   |---|---|
   | Polonus bows (Noble Archers, Foot Knight Archers) | Luchniki bow |
   | Hastati Bowmen | Roman cilibinari composite bow |
   | Knight Halberdiers | CRPFR Order Halberdiers halberd (primary + secondary) |
   | Scottish and Order Crossbowmen | MEDM English militia crossbow |
   | Order Spearmen | Triarii short spear; the shield is kept |
   | Triarii and Order Handgunners | Ostland musket, the same as the other Commonwealth gunmen |

6. **Sidearms:**
   - Triarii Handgunners keep their spear as the sidearm, swung with sword animations; Triarii have no sword.
   - Order Handgunners and Order Crossbowmen keep their axe.
   - Polonus bow units keep their sword (Foot Knights) or axe (Nobles).

## Review fixes, step 1 (new units)

- **The 9 new models were registered with a single LOD at distance 121.** They would vanish beyond close range. The distance is now 6400, in the modeldb and in the script.
- **Britonus Mounted Knights fight with lance and sword now.** Their weapon lines and formation come from Polish Knights (lance primary, sword secondary), so they match the `english_knights` skeletons. Their mount is `barded horse`, to match the "barded horses" in the description. This was patched in the EDU directly; `build_cw_power_units.py` still clones the Cuirassiers lines.
- **Shield armour goes to 0 on every new unit whose shield was hidden.** That is all of them except Order Spearmen, plus Noble Archers. The stats pass does this.
- **Not fixed:** the new EDU blocks use CRLF in a file that is mostly LF. The game reads both.

## Review fixes and calls, steps 2-3 (recruitment rules, upgrades)

- **`school_elite_lock.py` refuses to run when started directly.** Its `EARLY` set can still be imported, because `gen_research_data.py` imports it.
- **Pending provinces now carry `school_<id>`.** That gate is what lets militia recruit while a school is being established. Side effects, accepted:
  - the school's happiness, law and religion building bonuses also start while it is pending;
  - the four Serpentine units become recruitable then too.
- **The region capital still offers school artillery** (mortars, ribaults, rockets) next to its elites. These units are not in the tier table, and "the capital recruits nothing else" was read as "nothing else from the infantry and cavalry tiers".
- **When a school has no professional unit of the role, upgrades skip to elite**, at 7 chevrons. This is why Support Infantry can reach Britonus Foot Knights, Support Spearmen Noble Pikemen, and Support Archers Scottish Crossbowmen. "A militia unit can be upgraded all the way to elite."
- **Romanus melee units become `disciplined`** at every tier.

## Stats pass calls (cw_power_pass.py; see cw_power_pass.md for every number)

- **Elites are capped below Tanarukk's best unit** of the same category: about 125 for cavalry, about 134 for infantry. The user said "below Tanarukk", so **Late Hussars (152) and Husaria (135) come DOWN to about 125.** The other elites go up.
- **Elite crossbows land at about 134 on the combined score**, because the best "human" crossbow unit is very strong (the Gondor-owned dwarf Iron Crossbowmen).
- **Riflemen get missile attack 34.** The best other gun in the game is 31, and the rule was "best handgunners in the world".
- **Thunderers and the Elven Rifle Company drop to the professional gun level** (missile attack 20).
- **Volunteer archers shoot weakly** (missile attack about 4), because that is today's militia bow level. Militia bows go up to 9.
- **Hell lands at a top-five average of about 145.** It maps rank for rank onto Tanarukk's roster, times 1.10. Its best unit is about 10% above Black Orc Destroyers.
- **The Renaissance units' median is a little above Dale/Rohan's** (infantry 58 against 49, cavalry 73 against 67). Their source rosters have more top-end units.

## Review fixes, steps 4-6 (stats, rebels, Hell)

- **`hell_march.nut` halves the leader's pool first, then every unit except bodyguards.** Halving the units first would have left led stacks at 25%. Tested on a live Hell stack: 231 -> 115.5.
- **Units with locked morale keep their morale** (Bloodletters, Daemonettes, Horrors, Plaguebearers, Nurglings). Their Hell buff goes into attack and defence instead; otherwise most of it landed in morale, which does nothing when morale is locked.
- **13 European upgrade chains were dropped.** Since 2026-11-18 those units have no price or family in the upgrade data, so the upgrade would have been free and unchecked. The Commonwealth only gets them as bodyguards.

## Load check (2026-11-22, about 01:30)

- **claude_test.sav loads clean.** The only new log lines are known-benign: Balrog, Cave Trolls and vlt from the old save, plus `default.cfg` launcher options.
- **The gate markers are set** on that turn-1 save: 609 provinces offer volunteers, 0 militia (no school yet), 201 are region capitals and 407 are non-capitals.
- **All 9 new units, Noble Archers, Wolentarze, Ancestor Guard and Commonwealth Bodyguards resolve with their new names.**

## Final review fixes (about 02:00)

- **Hell keeps its OWN morale on every unit** (22-40; Hell's character). The buff goes into attack, charge, armour and defence, capped at Tanarukk's ceilings: attack 42, charge 36, armour 36, defence 22. Shields are at most doubled. The first version gave morale up to 66 and defence up to 43.
- **Side effect: Hell Axe Marauders hit the attack cap** (42/19, morale 10). They have no armour, so the whole gain lands in attack and defence. They still break easily.
- **`hell_march.nut` now reads every character's pool first, halves every unit, then SETS each character to half of what it read.** This covers secondary generals, and a captain cannot be halved twice. Re-tested: 231 -> 115.5.
- **The elite floor got +1 for rounding** (Knights of origo had missed it by 0.2).
- **Final load: clean**, with no new errors beyond the known-benign list. The test hook was deleted and the game closed.

## Change 2026-11-22 (user, option C)

The user found Gniezno, the capital of the fully schooled region Greater Poland, recruiting only artillery: no militia, and no elites yet.
- **Region capitals keep their militia.** `cw_mil` is now any schooled province.
- **Elite pools start at 1** (they were 0, filling by 0.1 per turn, so the first elite took about 10 turns).
- **Unchanged:** elites still need the older escalation events and Polish-religion thresholds on their lines. The user has not decided on those yet.
