# School Research Implementation Plan

> **For agentic workers:** execute natively (superpowers:executing-plans), one fresh reviewer at the end. Steps use checkbox (`- [ ]`) syntax.

**Goal:** Every 10 turns, each established nation school offers one random proposal. The player accepts one. It researches for `round(5 × (1 − share))` turns while the school's provinces pay a cost, then applies a small permanent improvement.

**Architecture:**
- `research.nut` (CORE) is the state machine, using `util.saved("research")`.
- Economy/order effects and costs are live capability lines on the two core building chains. They are added once per process, one per step, each gated on its own event counter (the `sejm.nut` pattern).
- Unit effects are absolute writes, base + step × delta, to Commonwealth-only unit types. They run on every map open and are restored to base on `unloadCampaign`.
- `research_window.nut` (UI) shows the offer and the progress.

**Tech stack:** M2EX Quirrel (daRg UI); Python 3 generator.

**Spec:** [2026-11-21-school-research.md](2026-11-21-school-research.md)

## Global Constraints

- Turns: 1 turn = 1 year. Offer when `turn > 0 && turn % 10 == 0`. Duration = `round(5.0 * (1 - share))` turns, where share = `schools.stats().done[school] / stats().total`, frozen at accept. A duration of 0 means instant completion and no cost.
- Unit scope: only types whose EDU ownership ⊆ {commonwealth, slave} (273 types on 2026-11-21).
- No projectile-record edits (accuracy and damage-to-troops are shared across factions).
- No reload-time proposals.
- Costs hit provinces with `hidden_resource school_<id>`:
  - E: income ≈ 0
  - O: −30% public order
  - A: pools emptied at accept + `recruitPoolFrozen` until completion
- Counter names are lowercase: `ss63_res_<id>_<k>` (the effect step k, 1-based) and `ss63_res_cost_<school>_<E|O>`.
- Letters go through `require("ss63.letters").send(key, picture, title, body, opts)`, with titles under 40 characters.
- Quirrel: no `delete` (use `$rawdelete`), `base` is a keyword, declare functions before use, and no line may start with `(` right after a call.
- No git: no commit steps.
- Never kill or launch M2EX while the user's game runs. Gate the launch in the same command, per the [[ss63-test-loop]] memory.
- Delete `script/ss63/dev_hooks.nut` after each test run.

## Review Focus

1. **Map reopen after a battle:** unit stats must not compound. Task 3 hook: apply twice and assert the same value.
2. **Loading a different save, or a custom battle from the menu, in the same process:** unit types must be back at base. Task 3 hook: call the unload handler and assert base.
3. **A province that joins the paying school mid-research:** it must pay too. The hidden-resource gating handles E/O. For A, the freeze is reasserted each turn start (Task 3).
4. **An offer turn where no school is established, or every pool is empty:** no window and no error. Task 3 hook asserts that `offer` stays null.
5. **The player ignores the offer:** it stands until the next offer replaces it. It can never coexist with an active research, because max duration 5 < 10. Task 3 asserts that accept is refused while active.

---

### Task 1: In-game proof of the risky engine calls

**Files:**
- Create: `script/dev/research_probe_hooks.nut`

**Interfaces:**
- Produces: a written verdict in this plan's **Proof results** section (below):
  - the capability + value that zeroes income
  - the one that gives −30% order
  - the scale of the percentage capabilities (is `farmIncomeBonus 5` = +5%?)
  - whether `setAttack` and the other setters show on the card and survive a battle
  - whether `recruitPoolFrozen` survives save/load

- [ ] **Step 1: Write the probe.** Same shape as `script/dev/scars_test_hooks.nut`: a `say()` with the marker `RESPROBE:`, stepping on `campaignTick`. Steps:
  1. Pick the type "Piechota". Log `attack(0)`, `charge(0)`, `defence(0)`, `shield(0)`, `armour(0)`, `morale`, `recruitCost`, `upkeep`. `setAttack(0, a+1)` and log the read-back. Do the same for "Polonus Serpentine": `attack(3)` and `range(3)`.
  2. On Commonwealth settlement A (the capital), add a line on its core building level: `taxableIncomeBonus -100` gated `event_counter ss63_probe_e 1`. Set the counter to 1, log the settlement's income readout (the one `espionage.nut` uses), and compare it with the value before.
  3. Settlement B: `happinessBonus -6` gated `event_counter ss63_probe_o 1`. Log `publicOrder` before, and after one end turn (`ui.events.clear()` then `ui.endTurn()`).
  4. Settlement C: `recruitPoolCount = 0; recruitPoolFrozen = true`. Log both values. Save to `mods/SS6.3/saves/claude_research_probe.sav`.

- [ ] **Step 2: Run.** If M2EX isn't running, copy the probe to `script/ss63/dev_hooks.nut` and launch with `autoload_test.lua`, then poll `system.log.txt` for `RESPROBE:`. Take a screenshot of the Piechota unit card in the capital to see the +1 attack. Expected: every step logs, with no `FAILED`.

- [ ] **Step 3: Reload check.** Load `claude_research_probe.sav` (from a second hooks file, or by editing autoload's path temporarily). Log Piechota `attack(0)`, which is expected back at base (EDU reloaded), and settlement C's `recruitPoolFrozen`.

- [ ] **Step 4: Fill in the Proof results.** If −100 doesn't zero income, try `incomeBonus`, `tradingIncomeBonus`, `farmIncomeBonus`, `mineIncomeBonus` (the stack that zeroes it) and record the final set. If negative happiness is refused, use `populationUnrestBonus +6`. Delete `dev_hooks.nut`.

**Proof results (2026-11-21, claude_test.sav turn 3, probes research_probe_hooks.nut + research_probe2_hooks.nut):**
- **Unit-type setters:** `setAttack/Charge/Defence/Shield/Range` (slot 0, and slot 3 on artillery), `morale`, `moveSpeedModifier` and `recruitCost` all write and read back.
  - Everything holds across an end turn **except `recruitCost`**, which the engine re-derives at the end of the turn, so it is reapplied at every Commonwealth turn start.
  - After a save reload, every type is back at its EDU base.
  - Artillery's gun is in `stat_sec` = slot 1 (see the Task 2 ruling).
- **Capability lines:** each `addCapability` costs ~9 ms, so lines are added lazily. They take effect at the **next** turn's stats.
- **Income:** `taxableIncomeBonus`, `tradingIncomeBonus`, `farmIncomeBonus` and `mineIncomeBonus` at −100 take a town's income to ~0 (Thorn 820→7, Gdansk 1044→0).
- **Order:** `happinessBonus −6` is **clamped at 0**: it only cancels existing happiness. `populationUnrestBonus +6` gives orderUnrest 6 = −30% (Gdansk 187→159). The O cost uses unrest.
- **Scale:** `farmIncomeBonus 50` → farm income 400→600, so the *IncomeBonus capabilities are percentages. `lawBonus 1` and `populationGrowthBonus 2` show up in orderLaw and popGrowthBuildings.
- **Pools:** `recruitPoolCount = 0` + `recruitPoolFrozen = true` work. The pool stays 0 across a turn, and the freeze is **saved**.
- `eventCounter` is on `::game` (not on the campaign). `setEventCounter` is on the campaign.

---

### Task 2: Unit-group generator

**Files:**
- Create: `_session_tools/gen_research_data.py`
- Create (generated): `script/ss63/research_groups.nut`

**Interfaces:**
- Produces: `require("ss63.research_groups")` returns `{ cavalry, swordInf, swordCav, lineInf, shieldInf, heavyInf, infantry, gunpowder, artillery, basic }`. Each is a sorted array of EDU type names.

- [ ] **Step 1: Write the generator.**
  - Parse `data/export_descr_unit.txt` with latin-1 blocks split on `^type`.
  - Keep a type only if its ownership ⊆ {commonwealth, slave} and includes commonwealth.
  - Groups, using the `stat_pri` fields (index 6 = tech, attributes = the fields after index 8):
    - `cavalry` = `category cavalry`
    - `infantry` = `category infantry`
    - `swordInf` / `swordCav` = infantry/cavalry with tech `melee_blade`, none of `spear`, `light_spear`, `spear_bonus_*` in the `stat_pri` attributes, and `class` not `spearmen`
    - `lineInf` = infantry with a spear attribute or `class spearmen`
    - `shieldInf` = infantry with `stat_pri_armour` third value > 0
    - `heavyInf` = infantry with `class heavy`
    - `gunpowder` = tech `missile_gunpowder`
    - `artillery` = `category siege`
    - `basic` = the union of `EARLY` imported from `_session_tools/school_elite_lock.py`, minus names containing "Serpentine"
  - Print the group sizes.
  - `--apply` writes the `.nut` with the header comment "GENERATED by _session_tools/gen_research_data.py - re-run after EDU changes".

- [ ] **Step 2: Self-check.** Add `--check`, which asserts:
  - cavalry 73, gunpowder 24, artillery 30 (the 2026-11-21 census)
  - no type that's also owned by `europa` is in any group
  - every `basic` name exists in the EDU
  - `swordInf ∩ lineInf` is empty

  Run: `python -I _session_tools/gen_research_data.py --check`. Expected: `OK` plus the group sizes. If the census counts differ, fix the parser, not the numbers.

- [ ] **Step 3: Apply.** Run: `python -I _session_tools/gen_research_data.py --apply`. Expected: `research_groups.nut` is written, and every group is non-empty.

---

### Task 3: Catalogue + research core

**Files:**
- Create: `script/ss63/research_data.nut` (hand-written catalogue + wording)
- Create: `script/ss63/research.nut` (CORE)
- Modify: `script/main.nut` (add `"ss63.research"` to `CORE_MODULES`, after `"ss63.sejm"`)
- Create: `script/dev/research_test_hooks.nut`

**Interfaces:**
- Consumes:
  - `research_groups` (Task 2)
  - `schools.stats()` → `{ total, done = {id: n}, pend, none }`
  - `U.saved`, `U.onMapReady`, `U.onMapOpen`, `U.hash`, `U.factionNamed`
  - `::buildings.coreBuilding/levelCount/level/addCapability`
  - `C().setEventCounter`
  - Task 1's proof results
- Produces (exported by `research.nut`):
  - `view()` → `{ now, nextOffer, offer = { turn, cards = [card] } | null, active = { id, school, cost, startTurn, endTurn } | null, steps, ledger }`, where `card` = `{ school, id, name, flavour, effect, step, cap, cost, costText, years, touches }`
  - `accept(id)` → `bool`
  - `decline()` → `bool`
  - `upcoming()` → `[{ turn, turnMax, kind = "council", title }]`
  - `offerNow()` (makes this turn's offer; the hooks use it)
  - `completeNow()` (finishes the active research; the hooks use it)
  - `applyUnits()`, `restoreUnits()`

- [ ] **Step 1: Write `research_data.nut`.**
  - `proposals`: the spec's 41 rows, each `{ id, school, name, flavour, cost = "E"|"O"|"A", cap, ... }` with either:
    - `capability = { type = "<Enum.BuildingCapability name>", value = <per step> }`, or
    - `unit = { group = "<group>", stat = "<stat>", slot = <int>, delta = <num>, pct = <bool> }`
  - `stat` ∈ `attack charge defence shield armour range ammo morale moveSpeedModifier recruitCost upkeep`.
  - Artillery uses `slot = 3`. Every other unit proposal uses slot 0.
  - The "−5% corruption" row is `corruptionBonus`; −5% recruit cost and upkeep are `pct = true, delta = -0.05`.
  - Use the capability scale and sign from the Proof results.
  - Also: `costText = { E = @(school, years) ..., O = ..., A = ... }` and the letter titles/bodies.

- [ ] **Step 2: Write the test hooks first** (`script/dev/research_test_hooks.nut`, marker `RESTEST:`). Each check logs `PASS <name>` or `FAIL <name> <detail>`:
  - `offer_none`: with `::persistent.research` reset and the schools state made empty (`::persistent.schools.prov = {}`), `offerNow()` leaves `view().offer == null`. Restore the schools state afterwards.
  - `offer_cards`: with the real state, `offerNow()` gives 1 card per school with `stats().done[s] > 0` (native excluded), and calling it again on the same turn gives the same ids (seeded).
  - `accept_refused_when_active`: `accept(a)` then `accept(b)` → the second returns false.
  - `duration`: `active.endTurn - active.startTurn == round(5 * (1 - share))`.
  - `cost_A`: after accepting an A proposal, every Commonwealth settlement of that school has `recruitPoolCount == 0` and `recruitPoolFrozen == true`.
  - `cost_E_counter`: after accepting an E proposal, `eventCounter("ss63_res_cost_<s>_E") == 1`; after `completeNow()` it is 0.
  - `step_counter`: after `completeNow()` on a capability proposal, `eventCounter("ss63_res_<id>_1") == 1` and `steps[id] == 1`.
  - `unit_apply_idempotent`: set `steps.pol_szabla = 2`, call `applyUnits()` twice, and check a swordInf type's `attack(0) == base + 2`.
  - `unit_restore`: `restoreUnits()` → `attack(0) == base`.
  - `capped_leaves_pool`: set `steps[id] = cap` for every proposal of one school except one → that school's card is always the one left.

- [ ] **Step 3: Run the hooks before the core exists.** Same launch as Task 1. Expected: the hooks log `FAILED` requiring `ss63.research` (module missing).

- [ ] **Step 4: Write `research.nut`.** Model it on `sejm.nut`: `say()` via `error()`, `P()` via `U.saved("research", { steps = {}, offer = null, active = null, ledger = [] })`, and `letter()` wrapped in try.
  - `addLines()`, once per process: for every capability proposal, for k in 1..cap, on every level of both core buildings, `addCapability(lv, 0, caps[type], value, true, "factions { commonwealth, } and event_counter ss63_res_<id>_<k> 1")`. For every school × E/O, add the cost lines from the Proof results, gated `"hidden_resource school_<s> and event_counter ss63_res_cost_<s>_<E|O> 1"`. Call it from `U.onMapReady("research", ...)` unconditionally: it is cheap, and counters decide.
  - **Units:** `bases = {}` holds `typeName -> { "<stat>:<slot>" -> value }` and is filled on first touch, before any write. `applyUnits()` computes, for each type, the summed delta per stat:slot over all unit proposals × `steps[id]`, then writes `base + sum`. For pct: `round(base * (1 + sum))`. For `moveSpeedModifier`: a float. Clamp charge to 0..63 and morale to ≥ 0. Untouched stats are left alone. `restoreUnits()` writes every base back.
  - Hooks: `U.onMapOpen("research", applyUnits)`; `::events.on("unloadCampaign", ...)` → `restoreUnits()`.
  - **Offer** (`offerNow`): `established = [s for s in polonus, britonus, romanus, burgher if stats().done[s] > 0]`. Pool = proposals of s with `(steps[id] ?? 0) < cap`. Pick `pool[U.hash($"{turn}:{s}") % pool.len()]`. If there are no cards, `offer = null`. Otherwise set `offer` and send a letter. Picture: `"great_council"`, title "The Schools Propose", key `"research_offer"`.
  - **Accept:** refuse if `active != null`, `offer == null`, or the id isn't among the cards. Compute share and years.
    - If years == 0: complete at once.
    - Otherwise set `active` and start the cost: E/O → set the counter to 1; A → for each Commonwealth settlement whose region has `school_<s>`, `recruitPoolCount = 0` and `recruitPoolFrozen = true`.
    - Then `offer = null`.
  - **Decline:** `offer = null`.
  - **Complete:** `steps[id]++`, set `ss63_res_<id>_<step>` to 1 if it is a capability proposal, lift the cost (counter 0, or unfreeze that school's settlements), `active = null`, append to `ledger`, `applyUnits()`, and send a letter titled "Research Complete: <name>" (under 40 characters, so truncate the name if needed).
  - **Turn:** `::events.on("FactionTurnStart")` for the Commonwealth when it is the local faction (copy sejm's guard):
    1. if active and `now >= endTurn`, complete
    2. else if active with cost A, reassert the freeze
    3. if `now > 0 && now % 10 == 0 && offer?.turn != now`, call `offerNow()`

    Each step is in try/catch.
  - **upcoming:** the next offer is `now - now % 10 + 10`, titled "The schools will propose research". An active research ends at `endTurn` with title "<name> completes".

- [ ] **Step 5: Register in `main.nut`** after `"ss63.sejm"`.

- [ ] **Step 6: Run the hooks.** Expected: every `RESTEST: PASS ...` line, no `FAIL` and no `ss63: FAILED`. Fix and rerun until clean, then delete `dev_hooks.nut`.

---

### Task 4: Research window, button and upcoming events

**Files:**
- Create: `script/ss63/research_window.nut` (UI)
- Modify:
  - `script/main.nut` (add `"ss63.research_window"` to `UI_MODULES` after `"ss63.sejm_window"`)
  - `script/ss63/map_overlays.nut:43-47` (`SIDE_GRID`: `[6] = [0, 4]`, `[-5] = [0, 5]`)
  - `script/ss63/events_panel.nut:94` (also `extend(require("ss63.research").upcoming())`, in its own try)

**Interfaces:**
- Consumes: `research.view/accept/decline` (Task 3), `ui_kit.px/makeTxt/makeBtn`, `map_overlays.btnPos/SIDE_MODE`.
- Produces: `{ root }`.

- [ ] **Step 1: Write the window,** following `sejm_window.nut` for the sync/visible/open/rev pattern, sizes and colours.
  - Button: label "Research", plus " *" while an offer waits. `pos = mo.btnPos(mo.SIDE_MODE ? 6 : 11)`.
  - Auto-open when `view().offer?.turn` differs from the last turn seen.
  - **Offer face:** up to 4 cards side by side. Each shows school, name, flavour, effect + "step N of cap", touches ("41 unit types" / "every province"), "N years", the cost in WARN colour, and an **Accept** button. A **Decline all** button sits below.
  - **Otherwise:** the active research (name, school, years left, cost line), "Next proposals in N years", and the last 12 ledger rows.
  - The message line shows accept/decline failures.

- [ ] **Step 2: Grid and events panel edits** as listed under Files.

- [ ] **Step 3: Visual check.** Use a dev hook that calls `research.offerNow()` on the first tick. Launch, screenshot the button stack and the open window, then press Accept with a mouse click and screenshot the progress face. Expected: the Research button is in the left column at row 4 and Espionage at row 5, there is one card per established school, and nothing overflows the window. Delete `dev_hooks.nut`.

---

### Task 5: End-to-end turn run

**Files:**
- Create: `script/dev/research_e2e_hooks.nut`

- [ ] **Step 1: Write the hook.**
  1. Set `::persistent.research.offer = null`, `active = null`.
  2. Accept the first E card from `offerNow()` and record the paying school's settlement incomes.
  3. End turns with `ui.events.clear(); ui.endTurn()` (poll; AI turns take about 10 s) until `active == null`.
  4. Log the income in its province during research and afterwards. Log `steps` and the ledger.

- [ ] **Step 2: Run.** Expected:
  - The income readout is ≈ 0 during the research and back afterwards.
  - The completion letter fires.
  - `ledger.len() == 1`.
  - No new errors in `system.log.txt` beyond the benign list in the [[ss63-log-cleanup]] memory.

  Delete `dev_hooks.nut`.

- [ ] **Step 3: Memory.** Write `ss63-school-research.md` (what was built, the proof results, untested parts) and its MEMORY.md line.
