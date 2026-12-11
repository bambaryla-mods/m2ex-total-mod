# Generals Service Implementation Plan

> Native execution (user preference). Final review: one fresh reviewer on Fable (user, 2026-11-21).

**Goal:** one starting bodyguard (Volunteer Infantry BG); career trait = years of service, which drives the bodyguard
tiers and the upkeep; a Battle_Honours trait for victories; the heir shown as Kanclerz with Regent / Was Regent
traits; a Generals tab.

**Architecture:** `_session_tools/generals_service.py` makes every data edit, with backups. The new CORE module
`script/ss63/service.nut` holds the ledger and sets the career levels and the upkeep. bodyguards, reigns, cw_generals,
letters_data and army_panel consume it.

**Spec:** `docs/features/2026-11-21-generals-service.md`

## Global Constraints
- Back up to `data/_backup_generals_service_2026-11-21/` before writing. The tool refuses to run twice (it checks
  whether `Volunteer Infantry BG` already exists).
- Keep each file's encoding: export_vnvs, export_units and expanded are UTF-16 LE with a BOM; EDU, EDB, EDCT and
  descr_strat are latin-1 with CRLF.
- Service: level = min(6, years/5 + 1); upkeep = (level - 1) x 1000 per turn, except for the heir and the leader;
  bodyguard tiers open at 0 / 5 / 10 / 20 years; starters begin at 10 years; the heir gets +10 while heir; the
  leader is at least 20.
- Do not kill or launch M2EX if the user is in it.

## Review Focus
- Upkeep must be charged only once per turn: on a reload mid-turn and across several FactionTurnStart events.
- A general first seen later must not get the starters' 10 years.
- The heir losing the title: his years drop back, unless he was the Regent.
- The regent dies mid-election (the `regent changed` path): the new man gets CW_Regent.
- Nothing may still name the deleted bg units: grep all of data/ and script/ for them.

---

### Task 1: data tool
- [ ] Write `generals_service.py`, which edits:
  - EDU: delete 2 blocks, add the Volunteer Infantry BG block
  - EDB: delete the bg recruit lines
  - descr_strat: the starters' bodyguard and their Military_Career traits
  - EDCT: 6 career traits rewritten (6 levels, threshold = level, no effects, level names Career_X_3..8); the 18
    career triggers deleted; traits Battle_Honours, CW_Regent and CW_Was_Regent plus a Battle_Honours trigger added
  - export_vnvs: the career effects text and the 3 new traits
  - export_units: the new unit
  - expanded: Kanclerz
  - unit cards copied
- [ ] Dry run prints counts. `--apply`. A second run refuses.
- [ ] Re-run rebuild_boon_data.py, gen_recruit_filter.py and school_elite_lock.py. Take the bg names out of
  bodyguard_data.nut and school_boon_data.nut. Grep shows no bg names left in the live files.

### Task 2: service.nut (CORE) + consumers
- [ ] service.nut exports `yearsOf(rec)`, `levelOf(rec)`, `upkeepOf(rec)`, `addBonus(rec, n)` and `refresh()`. It
  charges on Commonwealth FactionTurnStart once per turn (`lastCharged`) and refreshes on map ready. It is registered
  in main.nut after ss63.schools.
- [ ] cw_generals: applyBodyguards and its tables removed.
- [ ] letters_data: CAREER_RANKS and CAREER_TEXT drop entries 1-2.
- [ ] reigns: crown() no longer adds a career level; Regent / Was Regent hooks in beginElection, the regent change,
  unseat and acclaim.
- [ ] bodyguards: tiers by years, and the window text.

### Task 3: Generals tab
- [ ] army_panel: a `generals` tab showing name, location, rank (years), honours, army, upkeep and a Show button
  (`game.camera.moveTo`).

### Task 4: in-game check
- [ ] Start a new campaign: the 5 starters are on Volunteer Infantry BG; the service levels are 3, heir 5, leader 5;
  the upkeep is right; the Generals tab draws; the log is clean. Then delete the dev hooks.
- [ ] Fable review of the whole change, fix its findings, update the memory notes, shut the PC down.
