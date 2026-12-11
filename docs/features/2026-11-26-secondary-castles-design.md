# Secondary castles — design (2026-11-26)

Status: BUILT 2026-11-26 (plan docs/superpowers/plans/2026-11-26-secondary-castles.md; rulings in .superpowers/sdd/2026-11-26-secondary-castles/progress.md). Brainstormed with the user 2026-11-26; approach A chosen.
Probe background: memory `ss63-found-settlement` (M2EX `Faction.foundSettlement(x, y, name, level, castle, secondary)`).

## 1. Intent

Every province the Commonwealth conquers grows a second settlement: a **castle** that the player must take separately
from the main town. It is the province's last stronghold - a dark nest in the deserts and forests, or the old holder's
last bastion elsewhere. Taking it is the gate to the region's own troops (the old protectorate units, now "regional
troops"). This replaces the native school: the Commonwealth goes back to the 4 schools (Polonus, Britonus, Romanus,
Burgher), and regional troops come from castles instead.

Why (user): conquest should not end at the main town; regional units should be earned by holding the land, not picked
as a school; the castles give the Hunters' Order a physical target.

## 2. Goals

1. A castle rises in a province 1-6 turns after the player conquers its main town.
2. Who holds it when it rises:
   - Hell, once Hell has risen (arrivals.nut `done.hell`), everywhere; with a forced Cut the Root mission.
   - Otherwise undead in desert provinces, beastmen (forest) in forest provinces - the same thresholds as the rehome
     rule (desert >= 0.20 / ring >= 0.25 outside the old-world north, plus the named undead realms; forest >= 0.15);
     with a forced Cut the Root mission.
   - Otherwise the faction the province was taken from (see 6.1), with no mission and a letter
     "Last bastion of {faction} in {province}". Previous holder dead, unknown or the Commonwealth -> rebels.
   - Hell never gets a castle before it has risen, except where it was the previous holder.
3. Level: Castle (castle core level 3) in a realm region's CAPITAL province, Motte and Bailey (level 1) elsewhere,
   whatever the main town is. The castle then GROWS with its main town (6.4); it never shrinks.
4. A castle can build only temples (any temple chain). Every other chain, core walls included, is unbuildable there.
5. A castle gives no income (farm/trade/mining scaled to 0 by the engine; taxes cancelled by script).
6. Recruitment (all on a new castle-only building, the Keep):
   - Volunteers always.
   - Regional troops only when the WHOLE region is the Commonwealth's: every main town AND every castle held, every
     province established (`region_full`). Quality follows the castle's level:

     | Castle level     | Regional troops unlocked                       |
     |------------------|------------------------------------------------|
     | Motte and Bailey | militia                                        |
     | Wooden Castle    | militia, bigger pools                          |
     | Castle           | + professionals                                |
     | Fortress         | + professionals, bigger pools                  |
     | Citadel          | + elites                                       |

     Tiers = the protectorate units' existing militia / prof / elite tags (protectorate_build.py, from cw_tiers).
   - Regions without a regional nation: volunteers only; bigger walls = bigger volunteer pools.
7. Regional nations = the 28 protectorate nations (protectorate_data.nut) plus **Poland** (29th): the 10 parked MEDM
   Polish units (Polish Foot Knights, Samogitia Heavy Infantry, Polish Heavy Spearmen, Baltic Hunters, Light
   Infantry, Polish Retainers, Polish Guard, Polish Knights, Piast Nobles, Strzelcy - names per the 2026-11-23 MEDM doc,
   renamed "Polish <weight> <weapon>" like the rest) in every realm region containing a `legion = "Polonia"` province
   (Thorn, Krakow, Wroclaw, Plock, Gdansk, Gniezno, Lviv, Lodz). Same build rules as the other protectorates (stats =
   CW 4-school average per role/tier, cards in both merc folders, country flag + Polish small bearer).
8. Castles never vanish (the engine has no destroy call). Losing the province does not hand over its castle; whoever
   takes the province must take the castle too.
9. A castle shares its province's war damage (scars): growth clamp, burnt-field income loss (moot: no income), unrest
   floor. The "Ruins of X" raze, resettle and rush act on the MAIN town only.
10. Name: the castle shows the main town's English name (settlement_text_data.nut), never the Polish one: Kassa stays
    "Kassa" while the main town shows "Koszyce".
11. Cut the Root:
    - The castle missions above are forced (always active, outside the cap of 3).
    - The existing faith-driven offer keeps its trigger, but its target is the CASTLE of the root province; if that
      province has none, the offer spawns one (held by the root province's dark holder, level by goal 3).
    - Rewards / penalty as today: faith cleansed, gold, Order favour / favour lost. A failed forced mission leaves the
      castle standing and dark.
12. The native school is removed. A migration script re-asks the school for every region that chose native.
13. The player's current save: every province the Commonwealth holds when the migration runs gets a countdown, spread
    over 1-12 turns so castles and missions do not all land at once.

## 3. Non-goals

- AI conquests do not spawn castles (player only).
- No second castle per province, ever (a province that has one never gets another).
- No new main settlements; no settlement removal.
- No castle for provinces the player never conquers, except the ones Cut the Root spawns.

## 4. Anti-goals

- Castles appearing in a burst that buries the mission board or the letters (letters: MAX_PER_TURN = 3).
- Main towns losing anything they can build or recruit today, beyond the protectorate lines that move to castles.
- Waking Hell early.
- Breaking the user's current save (the migration must run on it).

## 5. Approaches (decided)

- **A. Keep building in the EDB (CHOSEN).** A new castle-only chain carries every castle recruit line; every non-temple
  chain gets `and not building_present <keep>`. Native build list, recruit panel, pools, AI and saving all just work.
  Risks: a new chain and a script-created Keep are untested on M2EX; the gating tool must run last in the EDB re-run
  order.
- B. Script-only (strip forbidden queue items, own recruit panel / spawned units). Rejected: queued buildings vanish
  for the player, the AI can never recruit in castles (dark castles never refill), a second recruitment system.
- Ruled out: hidden resources (per province, so they cannot tell a castle from its main town).

## 6. How (decided parts and the builder's calls)

### 6.1 Rising

- Trigger: the player gains a province's MAIN town (OccupySettlement / GeneralCaptureSettlement / the turn-start
  sweep as a safety net) and the province has no castle and no pending countdown. Countdown = random 1-6 turns, saved.
- When it fires: skip if the Commonwealth no longer holds the main town (the countdown is re-armed by the next
  conquest). [Claude's call]
- Previous holder (user 2026-11-26) = the faction the province was taken FROM. Live: the capture event's
  `targetFaction`, backed by the module's own saved owner snapshot per province (diffed at the player's turn start,
  like letters_world's `owners`), stored on the countdown. Provinces already held at migration: the save does not
  record who they were taken from (the Chronicle keeps the loser only for capitals), so [Claude's call] the descr_strat
  starting owner is used (generated table). The Commonwealth itself, a dead faction, Hell before it has risen
  (unless it was the holder), or an unknown holder -> rebels. The Commonwealth's starting provinces therefore get
  rebel castles (user 2026-11-26).
- Site: a free land tile of the province 3-7 tiles from the main town, not bordering a settlement / fort / port /
  watchtower (engine refusal rule), spiral search outwards; none -> log and retry next turn, give up after 3 tries.
- Founding: `foundSettlement(x, y, name, level, castle = true, secondary = true)`, then `createBuilding(<keep level>)`,
  then a garrison (6.6). Internal name `<Main>_Castle` (unique), display name per goal 10.
- State (saved, `::persistent.castles`): `{ prov -> { name, risen, holder, countdown } }`, plus a migration flag.

### 6.2 The Keep chain and EDB gating (new tool `_session_tools/castle_keep.py`, idempotent)

- New chain `castle_keep`, 5 levels (keep_motte ... keep_citadel) with names, descriptions and the castle core's
  icons. No upgrade from the build panel: script advances it in step with the castle's level (6.4).
- Recruit lines on the keep levels:
  - volunteers (the 8 volunteer types, today's `cw_noschool` lines moved/copied; pool size rises with keep level);
  - every protectorate line (moved OFF barracks / castle_barracks / equestrian / missiles / siege) gated on
    `prot_<nation>` + `region_full`, the tier deciding the lowest keep level that offers it (goal 6 table).
- Every other chain's levels get `and not building_present castle_keep` (temples excepted). Main towns never have a
  Keep, so they are untouched.
- `prot_exclusive.py` effect is undone: protectorate regions' main towns recruit their school units again.
- Re-run order after any EDB edit gains a last step: cw_recruit_rules, protectorate_build, castle_keep, rebuild_boon_data
  --apply, gen_recruit_filter --apply, gen_renaissance_data, gen_volunteer_data, gen_unit_upgrades.

### 6.3 Hidden resources

- `prot_<nation>` is set on every province of that nation's regions regardless of school (no native school any more).
- `region_full` additionally requires every castle in the region held by the Commonwealth (castles that have not risen
  yet do not block it). This also gates main-town elites/professionals, as agreed.

### 6.4 Growth

At the local player's turn start, for each castle whose owner also holds the main town: raise the castle's level to
the main town's (village/town -> 1, large town 2, city 3, large city 4, huge city 5) via `Settlement.level` / `upgrade()`,
and the Keep with it. Never down. A castle whose owner lost the main town stops growing.

### 6.5 Income

`stratMap.secondarySettlements` income multipliers -> 0 (re-applied on every load, they are not saved). Taxes: each
owner's treasury is debited the castle's tax income each turn (from the settlement's economy table). [Claude's call]

### 6.6 Garrisons

Generated `castle_garrison_data.nut` [Claude's call]: per faction a unit list - undead / forest / hell from their
evil sets; other factions from their descr_strat starting armies (the people tables in gen_start_garrisons). Size:
4 units at Motte and Bailey, 8 at Castle. AI refill [Claude's call]: the Keep also carries recruit lines for each
non-Commonwealth faction's garrison units (factions { <f>, }, their existing ESC gates kept), so dark and foreign
castles recruit like any town; the Commonwealth's lines are the volunteer / regional ones only.

Forced castle missions use Cut the Root's deadline (`D.ROOT_TURNS`) and its reward/penalty [Claude's call].

### 6.7 Other modules

- missions.nut / hunters.nut: forced kind for the rising castles; cut_root targets castles (rootOf scans castles of dark
  provinces; spawns one when missing).
- letters: "Last bastion" letters batched into one letter per turn when several rise.
- scars.nut: damage effects applied to castles too; raze/resettle/rush main town only.
- city_names.nut: castles keep their English name, never Polish.
- schools.nut / school_choice.nut / map_overlays.nut / school_boons / prices / sejm / merc_pools / recruit_groups /
  last_wishes / letters_world: drop `native` (11 files reference it).

### 6.8 Migration script (`script/dev/` or a one-shot in schools.nut, guarded by a saved flag)

1. For every region whose school is native: delete `assigned[rid]`, the native `prov` entries and any `later` entry;
   the sweep re-queues it next turn with a FREE choice. Already-recruited protectorate units are kept.
2. Start countdowns (1-12 turns) for every province the Commonwealth holds.
3. Log a summary.

## 7. Constraints

- Engine: no settlement destroy; a settlement's level cannot go down; a tile bordering anything is refused;
  `secondarySettlements` multipliers are not saved; hidden resources set by script are not saved (re-applied).
- Commonwealth is the only playable faction.
- EDB tool rules: idempotent, own backup, never restore a whole-file backup after other tools wrote the file.
- Don't close the user's game while they play; restore Autosave.sav if a test end-turn overwrites it.

## 8. Unknowns to probe first (Task 0 of the plan)

1. A castle founded with `castle = true` at level 1 and level 3: which core level it gets.
2. A new EDB chain loads; `createBuilding("keep_motte")` works on a castle and survives save/load.
3. `and not building_present castle_keep` hides buildings in the castle's build list but not in the main town's.
4. `Settlement.level` / `upgrade()` raises a castle (population low) and the Keep can follow.
5. Keep recruit lines fill pools at turn start.

If 2 or 3 fails, stop and come back to the user (fallback B is worse; do not switch silently).

## 9. Questions for the user (to settle before the plan)

Answered 2026-11-26:
1. The Commonwealth's own starting provinces: their castles go to the REBELS (taken like everywhere else).
2. Previous holder = the faction the province was taken FROM.

