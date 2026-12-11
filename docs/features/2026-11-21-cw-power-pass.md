# Commonwealth power pass (design, 2026-11-21)

## Why

The user plays the Commonwealth, the only playable faction, and keeps losing real battles.
The last one was Gondor's Pelswords and Gondor Archers beating Support and Auxilia militia.

The cause is the gating, not the stat scale:
- For decades the Commonwealth fields only volunteers and the school's early set (militia).
- Its real units are locked behind `region_full`: the whole region held and established.
- Gondor fields professionals from the start.

The Commonwealth's job is to conquer and free the world, so it should have the tools for that.
The user calls it "a power fantasy, a bit".

## Goals

Three Commonwealth tiers, each defined by how a unit is unlocked, never by price:

| Tier | Which units | Target |
|---|---|---|
| Bottom | Volunteers (the 7 `volunteer_data` types) plus Freelancers | About today's militia level |
| Middle | Each nation school's EARLY set (school lines without `region_full`) | On par with Gondor's same-role professionals |
| Elite | Nation-school units locked behind `region_full` | Clearly the best humans in the game, below Tanarukk |

Also in scope:
- Native school: the Renaissance nations go to Dale/Rohan level; mixed native companies go to the level of their source units.
- Hell: 10% stronger than Tanarukk, tier for tier.
- Hell armies move at most half their normal distance per turn.

## Non-goals

- Recruit prices of the middle and elite tiers. The user has plenty of cash, and prices are old script output that say nothing about strength.
- Units shared with other factions. The 29 European units stay as they are, since they are shared with `europa` and bodyguard-only for the Commonwealth.
- Hit points and men per unit. These stay as they are everywhere.
- Siege engines and artillery (serpentines, cannons, ribaults, rockets, mortars). This is the builder's call; the user never raised them.
- Other factions' units, except Hell.
- Chaos Warriors in Uruk armies spawned by `campaign_script.txt` (around line 18184). This is a separate bug that the user wants gone; it is logged, not fixed here.

## Anti-goals

These would count as failures even if the numbers technically work:
- Sub-nations coming out as copies of each other. Support Infantry must not equal Infantry Auxilia.
- Middle units clearly BETTER than Gondor's professionals. The user said "on par, not better".
- Commonwealth elites reaching Tanarukk or Hell level.
- Volunteers at or above the middle tier. This is part of today's problem: Volunteer Infantry out-stats Support Infantry.
- Using price as evidence of strength anywhere.

## Constraints and facts

- `export_descr_unit.txt` (EDU) holds all stats. Only units whose ownership is `commonwealth` alone (or `commonwealth, slave` before this pass) are Commonwealth-native.
- The early and elite sets come from `export_descr_buildings.txt` (EDB). A line under `hidden_resource school_<polonus|britonus|romanus|burgher>` belongs to the elite set if it has `region_full`, and to the early set if not. The early set today:
  - **Polonus:** Pospolite x5 (Swords, Halberds, Bows, Bandolety, Mounted), Polonus Nobles foot + mounted, Papal Guard with Spears (`Noble Spearmen`).
  - **Britonus:** Support x5 (Infantry, Spearmen, Archers, Handgunners, Cavalry), plus the Eneidain/Elven/Northmen gun companies.
  - **Romanus:** Auxilia x5 (Infantry, Spear, Archer, Handgun, Cavalry).
  - **Burgher:** Town Watch, City Handguns, Hold/City/Wall/Keep Guard, Mounted Hold Guard.
  - Piechota and Noble Pikemen are locked as elite by the user's choice, and stay elite.
- The gun companies in the Britonus early set are MIXED native units (see [mixed native]). They follow the mixed rule, not the middle-tier rule.
- `_session_tools/renaissance_rebalance.py` rewrites Renaissance stats when it runs. It must be retargeted to Dale/Rohan (see below) or retired, or a later run will undo this pass.
- Removing EDB recruit lines changes recruit-line positions. After any EDB edit, re-run in this order: `cw_recruit_rules.py` (school_elite_lock.py is RETIRED), `rebuild_boon_data.py`, `gen_recruit_filter.py`, `gen_renaissance_data.py`.
- Old saves do not matter, and no migration is needed. Merc pools live in the save.
- Back up everything first to `data/_backup_cw_power_2026-11-21/`.

## Approaches considered

- **A. One generator script with a review table (PICKED).**
  - The script derives each unit's tier and target and shapes its stats by a school profile.
  - It writes a before/after table. The user reviews it before anything is applied.
  - It is re-runnable.
- **B. Hand-made pairs.** Every unit is paired with a named target by hand, as in the 2026-11-11 European rescale. It gives the most control, but the user would have to check about 300 pairs. Rejected for the user's effort.
- **C. Flat multipliers per tier.** This is the fastest, but weak units stay weak inside their tier, which is today's problem. It also kills sub-nation identity. Rejected.

The user picked A. They then raised sub-nation identity, which led to the school profiles below. The user approved those as described.

## The design

### Strength measure

The **combined score** is attack + charge + armour + defence skill + morale. This is the measure used in every comparison with the user so far.
- Shield is not in the score. The school profile sets it.
- For missile units, compare missile attack and range separately; the melee part (`stat_sec`) follows the melee rules.

### School profiles (user-approved)

Each nation school gets a fixed profile: how a unit's points are split between attack, charge, armour, defence, shield and morale. Every Commonwealth unit of that school, middle and elite, is shaped by it. The target decides how many points a unit gets; the profile decides where they go.

| School | Character | Derived from |
|---|---|---|
| Romanus | Heavy armour and shield, lower attack, disciplined. Holds the line. | melee-infantry shares today: attack 19%, armour 20%, shield 20%, morale 28% |
| Polonus | Attack, charge and morale. The aggressors. | attack 28%, morale 27% |
| Britonus | The most attack-heavy, weakest shields, the biggest units (65 men). | attack 31%, shield 10% |
| Burgher | Balanced, with the best defence skill. City guards. | defence 16%, balanced otherwise |

Within the profile, each unit keeps its role's shape: spears stay spears, cavalry keep their charge, halberds keep their armour-piercing role. The builder sets the exact per-school split from the school's current elite roster. This is the builder's call, shown in the review table.

Discipline: Romanus melee units become `disciplined`. The others keep their current labels. This is the builder's call (it fits "holds the line"); the user may veto it in review.

### Bottom tier: volunteers

- **Types:** the 7 in `script/ss63/volunteer_data.nut` (Watchmen, Archers, Reiters, Horse Archers, Spearmen, Cavalry, Infantry) plus Freelancers (`Outlaw Infantry`).
- **Stats:** each type comes down to about today's militia average for its role. Volunteer Infantry, for example, lands near the average of today's Support Infantry / Infantry Auxilia / Pospolite with Swords. Each keeps its weapon identity: Reiters keep pistols, archers stay archers. Freelancers sit at the bottom of the bottom: cheap and numerous.
- **Price:** about 200 for infantry and archers, about 400 for cavalry (Cavalry, Horse Archers, Reiters), and about 150 for Freelancers. Upkeep drops by the same ratio. Custom-battle cost scales with price.
- **Recruit time:** 1 turn for all of them. Today Reiters take 4 and Watchmen 3.
- **Recruitment rules** are unchanged: no school needed, 50% Polish for volunteers and 20% for Freelancers.
- **Rebels lose all of these units.** Remove `slave` from the ownership of Freelancers, Watchmen, Archers, Spearmen and Reiters. Remove their `factions { slave, }` EDB lines. Grep for other rebel uses and remove them: descr_strat rebel armies, `descr_mercenaries.txt`, `merc_pools.nut`, evil-march and ambush spawn sets, and campaign_script.
- **Freelancers become volunteers:**
  - Add `Outlaw Infantry` to `gen_volunteer_data.py` and regenerate `volunteer_data.nut`, so they get `N. Hufiec` names and service terms.
  - Rename their shown name to **"Wolentarze"** in `text/export_units.txt` (`{Outlaw_Infantry}`), and use the same name in `volunteer_data`.
- **Side effect, accepted:** at the end of a term, a volunteer asks for 50% of its recruit price to stay. That becomes about 75–200.

### Middle tier: militia

Each early-set unit gets the combined score of Gondor's unit of the same role, shaped by its school profile:

| Role | Gondor match | Its stats (attack/charge, armour/defence, morale, men) |
|---|---|---|
| Swords | Pelswords | 24/10, 13/17, 20, 55 |
| Spears | Pelspears | 16/10, 13/17, 20, 55 |
| Halberds | midway between Pelswords and Pelspears | |
| Bows | Gondor Archers | missile 9, range 190, 12/11, 17 |
| Handguns | Gondor Archers' strength in gun form; gun range unchanged | |
| Cavalry (all militia cavalry is light sword riders) | Rohirrim (Rohan); Gondor has no light cavalry, and Lossarnach Nobles are heavy (user, 2026-11-21) | 14/11, 9/15 (shield 27), 27, 35 |

- Bow range goes to Gondor Archers' class (about 190); today Support Archers have 110. This is the builder's call: "on par" is impossible at 110 range.
- Units already above their match keep their surplus, but stay in the middle tier. Polonus Nobles foot and mounted, and Papal Guard with Spears, land at the top of the middle.
- Hold Guard (5 attack, 9 morale today) gets the biggest jump.
- The aim is "on par, not better": at equal men, a duel should be close to even. The review table shows each unit next to its Gondor match.

### Elite tier

- **Units:** every nation-school unit behind `region_full`, Piechota and Noble Pikemen included. Siege engines are out.
- **Target:** clearly above the best non-Commonwealth human unit of the same role, and below Tanarukk's best of that role.
  - For top melee and cavalry, that means a combined score of about 118–120.
  - Today's best humans are Rhun at about 112 (top-five average) and Arnor at 111. The Yrch are at 110 and Tanarukk at 125.
- **Order inside a school** is kept: the school's strongest elite stays its strongest.
- **Shaped** by the school profile.

### Native school

- **Renaissance units** (140, dictionary `ren_*`):
  - Re-rank each unit inside its own source mod, as `renaissance_rebalance.py` does today.
  - Map it to the stats at the same rank in the combined **Dale + Rohan** roster (57 units), per category and role.
  - Keep each unit's own shape. No school profile applies, since they are Native.
  - The simplest route is to retarget `renaissance_rebalance.py` itself, which also fixes the overwrite risk. The 2026-11-18 armour cut (x0.8) is superseded by this.
- **Mixed native companies** (dwarf, elf, Northmen and Eneidain mixes, including the 3 gun companies):
  - Each should sit at about the level of the units it is mixed from. A spot check found Dwarven Swordguard Mix equal to the dwarf faction's Grimborn Reavers.
  - The builder lists every mix with its source units (`mixed_single.py` and the mixed-unit generators know them), fixes the ones that drifted, and reports the rest as already matching.

### Hell

- **Stats:** rank every Hell unit (22, including the 2 general units) by combined score, and give it the Tanarukk unit at the same rank (15 units; interpolate) plus 10%.
  - Marauders match Tanarukk's weakest. Champions and Daemons match Black Orc Destroyers.
  - Hell keeps its identity: locked morale, `hardy`/`very_hardy`, `frighten_*`, `power_charge`, and its high-morale shapes.
  - Hell's best should land at about 137 combined.
- **Movement cap:** every Hell army, whether led by a family general or a captain, moves at most 50% of its normal campaign distance per turn.
  - Use a new CORE script (for example `script/ss63/hell_march.nut`).
  - At the start of each Hell turn, halve each Hell army's movement.
  - API note (`docs/m2ex_api_2026-11-18`): the character's `movementPointsWithArmy` override is recomputed after every step. The stack's real limit is the minimum over its units' `Unit.movePoints`, so halving every unit's `movePoints` (and the character's own pool) is the likely route.
  - This must be verified in game: one Hell stack should cover half the tiles it did before, and still do so after its first step.
- **Side effect, accepted implicitly:** Hell is locked at forever-war with everyone (`forest_war.nut`), so a stronger Hell also hurts the AI factions.

### Output and review

- The script runs dry by default. It writes `_session_tools/cw_power_pass.md`: one row per unit with tier, role, match, before → after stats, and combined score.
- The user reviews that table before `--apply`.
- After applying:
  - Run the regeneration chain (see Constraints).
  - Do a clean launch that loads `claude_test.sav` with no new errors in the log.
  - Fight one custom battle, Support Infantry against Pelswords, as a sanity check.

## Left to the builder

- The exact per-school profile numbers, within the characters above.
- How to scale stats that are 0 today, such as charge 0 or shield 0. Keep them at 0 unless the role clearly needs them.
- Rounding: round to integers, and give every raised stat at least +1.
- Interpolation for the Hell→Tanarukk and Renaissance→Dale/Rohan rank maps.
- The script's name and structure.

## User answers (2026-11-21)

1. **Volunteer Infantry BG** (the Commonwealth's only general bodyguard unit) keeps its current stats.
   - Rename its shown name to **"Commonwealth Bodyguards"** so it is never confused with the volunteers. That means `{volunteer_infantry_bg}` and `_descr_short` in `text/export_units.txt`.
   - The EDU type name stays the same. Grep the scripts for the old shown name before changing it.
2. **Freelancers' new shown name: "Wolentarze".**

---

# Revision 2 (2026-11-22): four tiers, new units, recruitment rules

This revision SUPERSEDES the tier sections above wherever they disagree. The user chose "everything at once": stats, rules and new units in one pass, a review on the Fable model at low effort after each step, then a load check.

## Tiers

| Tier | Target (combined score) | Level |
|---|---|---|
| Volunteers | about 50 | today's militia |
| Militia | about 84 | Pelswords; Rohirrim for cavalry |
| Professional | about 100 | Gondor's best (Fountain Guard, Lossarnach Axeguards) |
| Elite | about 118-120 | best humans in the game, below Tanarukk |

## Units per school

| School | Role | Militia | Professional | Elite |
|---|---|---|---|---|
| Polonus | melee | Pospolite Swords, Pospolite Halberds | Polonus Nobles | Polonus Foot Knights, Norse Armoured Foot Clergy, Knight Halberdiers (NEW: Foot Knights models + halberds from an elite halberd unit, e.g. Gothic) |
| Polonus | spear | | Ancestor Guard (renamed from Papal Guard with Spears = `Noble Spearmen`) | |
| Polonus | bow | Pospolite Bows | Noble Archers (`Luchniki` renamed; Polonus Nobles models with bows; nobles' banner) | Foot Knight Archers (NEW: Foot Knights models + bows) |
| Polonus | gun | Pospolite Bandolety | Piechota | (none, by the user's choice) |
| Polonus | cavalry | Pospolite Mounted | Polonus Mounted Nobles | Polonus Knights, Husaria, Late Hussars, Norse Armoured Clergy |
| Britonus | melee | Support Infantry | | Britonus Foot Knights (`Greystokes Cuirassers`) |
| Britonus | spear | Support Spearmen | | Noble Pikemen (moved from Polonus: they look Scottish) |
| Britonus | crossbow | | | Scottish Crossbowmen (NEW: Noble Pikemen / Scottish models + crossbows) |
| Britonus | bow | Support Archers | (none, by the user's choice) | |
| Britonus | gun | Support Handgunners, Eneidain Arquebusier Company, Northmen Bandolets | Thunderers, Elven Rifle Company ("they only picked up guns") | Riflemen (`Greystokes Rifles`): the best handgunners in the world |
| Britonus | cavalry | Support Cavalry | Uhlans, Mounted Cuirassiers | Mounted Knights (NEW; rarer, more expensive, train longer) |
| Romanus | melee | Infantry Auxilia | Hastati Maniple, Northmen Legionnaires, Legio Polonica, Eneidain Legionnaires | Praetorian Maniple, Princeps Maniple |
| Romanus | spear | Spear Auxilia | Triarii Maniple | |
| Romanus | bow | Archer Auxilia | Hastati Bowmen (NEW: Hastati models + bows) | Archer Maniple |
| Romanus | gun | Handgun Auxilia | Triarii Handgunners (NEW: Triarii models + guns) | Arquebus Maniple |
| Romanus | cavalry | Cavalry Auxilia | Equites | Mounted Maniple |
| Burgher | melee | Hold Guard | Army Swords, Professional Polonus Infantry | Foot Knights of the Order, Dismounted Sejmguard |
| Burgher | spear | City Guard | Army Spears | Order Spearmen (NEW: Order foot models + spears) |
| Burgher | crossbow/bow | Wall Guard, Keep Guard | Army Crossbows, Professional Polonus Archers | Order Crossbowmen (NEW) |
| Burgher | gun | Town Watch | City Handguns | Order Handgunners (NEW) |
| Burgher | cavalry | Mounted Hold Guard | Army Horses, Professional Polonus Heavy Cavalry | Knights of the Order, Sejmguard Cavalry |

**Volunteers** (all schools): Wolentarze (`Outlaw Infantry`), plus Volunteer Infantry, Spearmen, Watchmen, Archers, Cavalry, Horse Archers and Reiters.

Mixed native units follow their source level. The exceptions are the Thunderers and the Elven Rifle Company, which sit at professional on the user's call.

## Recruitment rules

| Tier | Where | Pool (start / per turn / max) | Price | Train |
|---|---|---|---|---|
| Volunteers | Provinces whose school is not yet established (no school, or pending; any school, Native included). Once the province is established, volunteers are gone (user 2026-11-25: with the early lock-in every held province is pending at once, so the old no-school-only rule meant no volunteers ever). Polish 50% (Wolentarze 20%) as today | 3 / 1 / 6 | 200 infantry, 400 cavalry, 150 Wolentarze | 1 turn |
| Militia | Any province whose school is being established or is established, EXCEPT a full region's capital | 2 / 0.5 / 4 | about 300, as today | as today |
| Professional | Whole region schooled (`region_full`), every province EXCEPT the region capital | 1 / 0.25 / 2 | about 1200 | as today |
| Elite | Whole region schooled, ONLY the region capital, which then recruits nothing else from the school | 0 / 0.1 / 1 | about 3000; Britonus Mounted Knights about 4500 and 3 turns | as today |

The volunteers' go-home event stays.

New hidden resources, all set by `schools.nut`:
- `cw_noschool`: the province is not established (no school or pending). Changed 2026-11-25 from "no school, pending or done".
- `cw_mil`: has a school (pending or done) and is not a full region's capital.
- `region_cap` / `region_noncap`: the province is, or is not, its region's capital.

`school_<id>` is now set on PENDING provinces as well as established ones, because militia is available while the school is being established.

`school_elite_lock.py` is RETIRED. The tier table now decides, and re-running the old script would re-lock everything outside its early set.

## Upgrades

- Militia → professional at 4 chevrons; professional → elite at 7 chevrons.
- Kept from today: the cost is 2× the new unit's price, and the unit loses 2 chevrons.
- Upgrades work anywhere: there is no unlock check any more.
- The chains stay inside one school and follow the role columns above.

## Extra

- Middle-tier handgunners: missile attack 14 (the plan's call).
- Hell movement cap at 50%, as above.
