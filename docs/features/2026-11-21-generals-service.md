# Generals: one starting bodyguard, rank by years of service, victory honours, Generals tab (2026-11-21)

## Why
- Bodyguard tiers open by career rank, and career rank comes from battles won. Generals die before they rank up, so
  the upgrades are out of reach in practice.
- Commonwealth generals start on a mix of bodyguards. There are two recruitable `bg` general units, and a one-time
  script swap moves each general onto his school's swordsmen. The user wants one plain start for everyone.
- The HD UI has no list of generals.

## Decisions (user, 2026-11-20/21)

### 1. One bodyguard unit
- Delete the Commonwealth general units `Cuirassiers bg` and `Pretorian Guard bg` from the EDU, their 24 EDB recruit
  lines, and every script data table that names them (bodyguard_data, recruit_groups, school_boon_data, unit_upgrade_data).
  - This also settles the open question from the school lock-in: those were the two "elite" general units.
- New EDU unit **`Volunteer Infantry BG`**:
  - a copy of `carlsson inf` (the current "Volunteer Infantry"), with the same model and stats
  - attributes + `general_unit`, ownership `commonwealth`
  - its own dictionary key and display name "Volunteer Infantry BG", with unit card and info images copied from
    `carlsson inf`'s
  - not recruitable in any building
- It is the Commonwealth's only general unit, so every general the engine creates gets it.
- descr_strat: the 5 starting Commonwealth generals' first unit becomes `Volunteer Infantry BG`. This needs a new
  campaign. Editing to a general_unit-flagged unit is safe; the 2026-11-12 cannon bug came from a non-general unit.
- cw_generals.nut: remove the once-only swap to the school's swordsmen (`BODYGUARDS`, `NATIVE_BODYGUARDS`,
  `applyBodyguards`, the starters pass). It is not a volunteer company: volunteers.nut keys on other type names.

### 2. Service: the career trait now counts years
- The 6 `Military_Career_*` traits (Polonus/Romanus/Britonus/Burger/Renaissance/Native) keep their rank names and
  become the SERVICE trait. One point = one level, 6 levels, no effects at all.
- The two lowest names are dropped. Level 1..6 = old names 3..8. The text keys and `CAREER_RANKS` are rewritten:

  | School | Levels 1 to 6 |
  |---|---|
  | Polonus | Rycerz, Chorazy, Porucznik, Pulkownik, Hetman Polny, Hetman Wielki Koronny |
  | Britonus | Lieutenant, Captain, Major, Colonel, General, Field Marshal |
  | Romanus | Immunis, Signifer, Centurion, Tribune, Legate, Imperator |
  | Burger | Guardsman, Corporal, Sergeant, Watch-Captain, Garrison Commander, Lord Mayor-General |
  | Renaissance | Chevalier, Chevalier Banneret, Capitaine, Senechal, Marechal, Connetable |
  | Native | Warden, Ranger, Captain of the Marches, Warden of the Marches, Lord-Marshal, Marshal of the Free Peoples |

- **Years of service.** 1 turn = 1 year (timescale 1.00).
  - Counted from the turn a man is first seen as a Commonwealth general.
  - The 5 starters begin with 10 years.
  - The faction heir counts +10 while he is heir, which is taken off again if he loses the title.
  - The faction leader counts as at least 20.
- **Level** = min(6, floor(effective years / 5) + 1). That gives 0-4 years = 1 and 25+ = 6.
- **Upkeep:** each level above 1 costs 1000 gold per turn, so 25 years = +5000. It is charged from the treasury at
  Commonwealth turn start. Traits have no upkeep effect, so the script charges it.
- **Driven by script.** A saved ledger records the first-seen turn per general label. At each Commonwealth turn start,
  and once on map load, the script sets every general's career trait to his level and charges the upkeep.
  - The career trait is his school's (`SCHOOL_CAREER`). An unschooled general has no career trait yet. His years still
    count, and he gets the trait at the right level once schooled.
  - Delete all `Career_*_win`, `Career_*_loss` and `Career_*_heir_becomes_king` EDCT triggers.
  - Remove the `Military_Career_*` traits from descr_strat (Dargorad, Jarogniew). The script sets the levels.
- **Bodyguard tiers** open by effective years: tier 1 at 0, tier 2 at 5, tier 3 at 10, tier 4 at 20. That is service
  levels 1/2/3/5. `LEADER_RANK` and the career-rank rule go.
  - The window shows "N years of service" and, on locked tiers, "opens after N years".
  - Family rules, 1000 gold x tier and up-only all stay. Volunteer Infantry BG is below tier 1, so any first pick is
    an upgrade.

### 3. Victory honours, a new trait
- **`Battle_Honours`**, with levels **Victor** (2 wins), **Decorated Veteran** (5), **Hero** (10). It only goes up:
  NO negative points, defeats cost nothing.
- A `PostBattle` trigger: `IsGeneral`, `FactionType commonwealth`, `WonBattle`, `Affects Battle_Honours 1 Chance 100`.
  The faction leader counts too.
- It has nothing to do with bodyguards and carries no upkeep. It takes over the old career effects:

  | Level | Command | Loyalty | Troop Morale | Hit Points | Personal Security |
  |---|---|---|---|---|---|
  | Victor | +1 | +1 | | | |
  | Decorated Veteran | +1 | +1 | +1 | +1 | |
  | Hero | +2 | +2 | +1 | +1 | +1 |

- The gain message is the trait's own. Service rank-ups keep the existing promotion letters (letters_world).

### 4. Generals tab in the Army window
- A third tab, "Generals", in army_panel.nut (slot 5). It lists every living Commonwealth general:
  - name
  - location: his settlement if he is in one, else the province he stands in, "at sea" on a fleet
  - service rank and years, e.g. "Porucznik (12 years)"
  - victory status: Victor / Decorated Veteran / Hero, or a dash
  - army size: units and men
  - service upkeep (+N gold)
  - a **Show** button that moves the camera to him (`game.camera.moveTo`)
- Sorted leader, heir, then years of service, highest first. Paged like the other tabs (PAGE = 14).

### 5. Additions (user, 2026-11-21)
- The faction **heir and leader pay no service upkeep**.
- The **heir is called Kanclerz**: in expanded.txt `EMT_COMMONWEALTH_FACTION_HEIR_NAME` = "Kanclerz %S" and
  `..._FACTION_HEIR_TITLE` = "Kanclerz".
- **Regent**: while the Election Sejm sits, realm_titles already shows him as "Regent <name>". He also gets the new
  trait **`CW_Regent`** ("Regent", Loyalty +5).
- **When the new king is crowned**, reigns.unseat:
  - swaps `CW_Regent` for **`CW_Was_Regent`** ("Was Regent", Loyalty +3)
  - makes his heir +10 years permanent (service ledger `bonus`)
  - My call: if the Sejm acclaims the Regent himself, he gets Was Regent as well.
- `EMT_COMMONWEALTH_NAMED_CHARACTER_2` stays "Former Regent". The campaign model for the Regent is dropped for now.

## Approaches considered
- **Chosen: script-driven service.** One ledger gives the trait level, the upkeep and the bodyguard tiers. It is the
  only way to get "+10 while heir" exactly, and the upkeep needs a script anyway.
- EDCT-only service (a point per turn): it cannot take the heir bonus back, needs extra leader triggers, and still
  needs a script for the upkeep. That makes two systems that can drift apart.
- Deriving service from age with no storage: an adopted 38-year-old would start with 18 years.
- Generals list on its own button (slot 6): the user preferred a tab.

## Not touched
Schools and the elite lock (except the 2 deleted bg units), dead_guard (it now leaves a Volunteer Infantry BG
behind), volunteer terms, honours, schooling traits. Old saves are not a constraint.

## Builder notes / my calls
- Consumers of the career level: annals, last_wishes (`level < 3` / `>= 3`, now meaning 10 years), letters_world
  (rank-up letters, `CAREER_RANKS[trait][lvl]`), region_titles, reigns (it adds career level 4 to a crowned king;
  drop that, the ledger sets it), util.careerOf. Rewrite the arrays to `["none", 6 names]` and check each for the
  old 1..8 range.
- The career text keys and descriptions (`Career_<N>_<1-8>`) become 1-6, using the old 3-8 texts. EffectsDescription
  says "No effect: years of service".
- Re-run rebuild_boon_data.py, gen_recruit_filter.py and the bodyguard and upgrade generators after the EDU/EDB
  edits. Check that gen_bodyguard_tree.py's family rules no longer reference the bg units.
- The ledger lives in `::persistent.service = { since = { label -> turn } }`, in a new CORE module `service.nut`,
  which exports `yearsOf(rec)`, `levelOf(rec)` and `upkeepOf(rec)`.
- Test: a new campaign (descr_strat and EDU changes). Starters on Volunteer Infantry BG at service level 3, the heir
  at level 5, the leader at 5. Upkeep is charged. Generals tab lists them. Show moves the camera. Battle_Honours
  appears after a won battle.
