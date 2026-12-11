# Sejm prices, Officers' Commissions, watchtower research: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans (the user's standing choice is Native execution) to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give Sejm motions a random price, add the "Officers' Commissions" motion, and add two research proposals that raise the global watchtower range.

**Architecture:** A new CORE module, `ss63/prices.nut`, owns every price that hits a school's provinces: capability lines gated on `hidden_resource school_<s>` plus an event counter, or a per-settlement pools or construction freeze. Research's E/O/A costs move onto it. The Sejm draws one of six prices when a motion passes and charges it on Accept. The new boon spawns non-family named generals. The watchtower proposals use a new research effect kind, `tower`, which `watchtower_range.nut` reads.

**Tech Stack:** M2EX Quirrel, CORE and UI modules under `script/ss63/`, and in-game dev hooks (`script/dev/*_hooks.nut`, copied to `script/ss63/dev_hooks.nut`).

**Spec:** `docs/features/2026-11-22-sejm-prices-generals-watchtowers.md`

## Global Constraints

- **Game launches.** Never close the user's game. Gate every launch in the same command: `if powershell -NoProfile -c "if (Get-Process M2EX -ea 0) {exit 1} else {exit 0}"; then ...launch...; else echo running; fi`. Never truncate `system.log.txt` while the game runs.
- **Launch command:** from the game root, `M2EX.exe "@mods/SS6.3/default.cfg" --script.run mods/SS6.3/script/dev/autoload_test.lua`. Results are `error()` marker lines in `<game root>/system.log.txt`. Delete `script/ss63/dev_hooks.nut` after every run.
- **Quirrel rules:**
  - no `delete` (use `$rawdelete`)
  - `base`, `freeze` and `persist` are not names you can use
  - declare top-level functions before you call them
  - check every `"\n"` after an edit
  - a CORE module must not touch game state at its top level
- **Research must behave exactly as before.** `script/dev/research_test_hooks.nut` must log only `RESTEST: PASS` lines.
- **Pools never go below 0.**
- **Price durations:** Tax breaks, Restless towns and Closed markets last 2n years; Drained ranks and Idle masons last n years. Pledged regions last until n regions are kept.
- **Officers:** 2, 4 or 6 generals, non-family, `CharacterType.namedCharacter`, aged 25 to 35, each with 2 traits at level 2.
- **Watchtower range:** `20 + 3 × (rom_beacons steps + bri_lookouts steps)`, 32 at most.
- **Saves:** old saves don't matter, so there is no migration.

## Review Focus

1. **Income and tax prices on the same school at once** (research E plus Sejm tax). Expected: income is about 0, never negative. The rule: tax and trade lines are switched off while `income` is on for that school (Task 1, test `price_no_double`).
2. **Same school and kind charged twice** (research A plus Sejm Drained ranks). Expected: one price that ends at the later end turn. Lifting one owner doesn't thaw pools while the other owner still runs (Task 1, `price_two_owners`).
3. **A Sejm motion reloaded between the pass and Accept.** Expected: the same price is shown (Task 2, `sejm_price_seeded`).
4. **An officer's school holds no established province** (size 3 early in a campaign). Expected: the spot goes to the winner and the count stays 2, 4 or 6 (Task 3, `officers_fallback`).
5. **Native officers.** cw_generals leaves the engine's name, so an empty name passed to spawnArmy may stay empty. Expected: every officer has a non-empty name (Task 3, probe step and `officers_named`).

---

### Task 1: The price module, with research moved onto it

**Files:**
- Create: `script/ss63/prices.nut`
- Modify: `script/ss63/research.nut`:
  - remove `COST_LINES`, `costCounter`, `ensureCostLines`, `freezePools`
  - `ensureLines` keeps the step lines only
  - `complete`, `accept` and `turnStart` call prices
  - the export list drops `costCounter`
- Modify: `script/main.nut`, CORE_MODULES: insert `"ss63.prices"` before `"ss63.research"`.
- Modify: `script/ss63/research_window.nut`, only if it calls any removed export.
- Create: `script/dev/prices_test_hooks.nut` (marker `PRICETEST:`)

**Interfaces:**
- Produces (prices.nut):
  - `KINDS`: `{ income, tax, trade, order, pools, masons }`. Each entry is `{ lines = [[capName, value], ...] }` or `{ scripted = true }`.
    - income: `[["taxableIncomeBonus",-100],["tradingIncomeBonus",-100],["farmIncomeBonus",-100],["mineIncomeBonus",-100]]`
    - tax: `[["taxableIncomeBonus",-100]]`
    - trade: `[["tradingIncomeBonus",-100]]`
    - order: `[["populationUnrestBonus",6]]`
    - pools, masons: scripted
  - `charge(owner: string, school: string, kind: string, years: int) -> bool`. It starts the price or extends it, with until = max(old, now + years). `pools` empties the school's settlements' `recruitPoolCount` to 0 on every charge, then freezes them. `masons` freezes every queued item (`setQueuedConstruction(k, 10, 1)`). It returns false for an unknown kind or for years <= 0.
  - `lift(owner, school, kind) -> bool`
  - `active() -> array` of `{ owner, school, kind, until }`
  - `isOn(school, kind) -> bool`. This is the effective state: tax and trade read false while income is on for that school.
  - `counterName(school, kind) -> string`, which is `"ss63_price_<school>_<kind>"`
  - `settlementsOf(school) -> array`. These are Commonwealth settlements whose region has `school_<school>` (moved from research.schoolSettlements).
  - `text(kind, schoolName, years) -> string`. For E/O/A the wording is exactly research's current `costText` (no income / public order −30% / recruitment pools emptied and frozen). The new kinds:
    - tax: `"{school} provinces pay no tax for {years} year(s)"`
    - trade: `"{school} provinces get no trade income for {years} year(s)"`
    - masons: `"no building work in {school} provinces for {years} year(s)"`
  - `turnStart()`. It expires prices with until <= now, re-syncs the counters, re-asserts the pools freeze (no emptying) and re-freezes masons items. It thaws pools and masons only when no owner's price of that kind remains on that school.
  - State is `U.saved("prices", { list = [] })`. Lines are added lazily, once per process for each counter, as in `research.addLines`. On map ready they are added for the active prices.
  - It registers its own CW `FactionTurnStart` handler (player = CW only, like research) that calls `turnStart()`.
- Research mapping: E→`income`, O→`order`, A→`pools`, with owner `"research"`.
  - `accept` calls `charge("research", school, kind, years)`.
  - `complete` calls `lift("research", school, kind)`.
  - The `turnStart` pool re-assert is removed, because prices does it.
  - `D.costText` stays for the window.

- [ ] **Step 1: Write the test hooks** in `script/dev/prices_test_hooks.nut`, in the style of `research_test_hooks.nut`: wait for `myTurnReady`, establish the capital's province Polonus via `::persistent.schools.prov` + `S.applyHidden()`, and reset `::persistent.prices`. Checks:
  - `price_charge`: `charge("t","polonus","tax",2)` → true; `isOn("polonus","tax")`; `::game.eventCounter(counterName("polonus","tax")) == 1`
  - `price_extend`: `charge("t","polonus","tax",5)` → one entry in `active()` with until == now+5
  - `price_no_double`: `charge("t2","polonus","income",1)` → `isOn("polonus","tax") == false` and the tax counter reads 0; after `lift("t2","polonus","income")` the tax counter reads 1 again
  - `price_pools_floor`: set a capital pool to 0.5 (`recruitPool(j)`); `charge("t","polonus","pools",1)` → every pool >= 0 and == 0; `recruitPoolFrozen == true`
  - `price_two_owners`: `charge("a","polonus","pools",1)`, `charge("b","polonus","pools",3)`, `lift("a",...)` → still frozen; `lift("b",...)` → `recruitPoolFrozen == false`
  - `price_masons`: queue one building in the capital (or skip with a logged SKIP if none can be queued), `charge("t","polonus","masons",1)` → the item reads frozen; `lift` → not frozen
  - `price_expire`: set an entry's until to now and call `turnStart()` → gone from `active()`, counter 0
  - `price_bad`: `charge("t","polonus","nope",1) == false` and `charge("t","polonus","tax",0) == false`

  The last line logs `=== DONE fails=N`.
- [ ] **Step 2: Run it before the module exists.** Expected: `require("ss63.prices")` fails ("module not found"). That confirms the harness runs.
- [ ] **Step 3: Implement `prices.nut`** per the Interfaces block, and register it in main.nut.
- [ ] **Step 4: Run the prices hooks.** Expected: only `PRICETEST: PASS` lines, `fails=0`, and no `ss63: FAILED`.
- [ ] **Step 5: Move research onto prices** per the mapping above.
- [ ] **Step 6: Run `research_test_hooks.nut`.** Expected: every `RESTEST: PASS`, the same set as on 2026-11-21. Then run `research_e2e_hooks.nut`. Expected: income is 0 while researching and comes back after. Delete `dev_hooks.nut`.

### Task 2: Random Sejm prices

**Files:**
- Modify: `script/ss63/sejm_data.nut`:
  - add `prices`
  - PASS_B takes a price sentence
  - add PRICE_DONE wording
- Modify: `script/ss63/sejm.nut`:
  - `resolve`, `accept`, `view`
  - new `drawPrice`, `priceText`
  - exports
- Modify: `script/ss63/sejm_window.nut`:
  - `termsFace` (lines 140-168): each size line ends in its price text instead of "the next N regions conquered go to the X"
  - the footer (lines 170-183): lists running Sejm prices next to the pledges
- Create: `script/dev/sejm_price_test_hooks.nut` (marker `SEJMTEST:`)

**Interfaces:**
- Consumes: `prices.charge`, `prices.active`, `prices.text` (Task 1)
- Produces:
  - `sejm_data.prices`, an array in draw order:

    | id | kind | years |
    |---|---|---|
    | pledge | null | @(n) n |
    | tax | tax | @(n) 2 * n |
    | pools | pools | @(n) n |
    | order | order | @(n) 2 * n |
    | masons | masons | @(n) n |
    | trade | trade | @(n) 2 * n |

    Titles: "Pledged regions", "Tax breaks", "Drained ranks", "Restless towns", "Idle masons", "Closed markets".
  - `sejm.drawPrice(m) -> string` (a price id) = `D.prices[U.hash($"{m.raised}:{m.boon}:price") % D.prices.len()].id`. It is set as `m.price` in `resolve` when there is a decider.
  - `sejm.priceText(priceId, school, size) -> string`
    - pledge: `"the next {size == 1 ? "region" : $"{size} regions"} conquered go to the {School}"`
    - everything else: `"{title}: " + prices.text(kind, School, years(size))`
  - `sejm.accept(size)`: grant, then either a pledge (when `m.price == "pledge"` or `m?.price == null`) or `prices.charge("sejm", m.decider, kind, years(size))`. The decider is the price's school.
  - `view()` adds `prices = prices.active().filter(@(p) p.owner == "sejm")`.

- [ ] **Step 1: Write the test hooks.** Establish Polonus on the capital, build a fake motion `{ boon = "order", raised = now, halves = [[...]], votes = { <regionId> = { yes = true, p = 1.0, school = "polonus" } }, state = "voting" }` in `::persistent.sejm.motion`, then call `sejm.resolve(m)`. Checks:
  - `sejm_price_drawn`: `m.state == "terms"` and `m.price` is one of the 6 ids
  - `sejm_price_seeded`: `drawPrice(m)` returns the same id twice, and for a second motion with `raised = now+1` the id may differ; log both
  - `sejm_price_each`: for every price id, set `m.price = id`, `m.state = "terms"`, `m.maxSize = 1`, and call `accept(1)`:
    - pledge → `::persistent.sejm.pledges` gained `{ school = "polonus", left = 1 }`
    - the others → `prices.isOn("polonus", kind)` (tax and trade checked with income off), with until == now + years(1)
    - clean `::persistent.prices` between ids
  - `sejm_crown_free`: a motion whose only yes vote is `school = "crown"` → resolve grants size 1, `m.price` is unset, and no price is added
  - `sejm_reject_free`: terms with a price, then `reject()` → no price added
- [ ] **Step 2: Run it.** Expected: FAIL on `sejm_price_drawn` (`m.price` is missing).
- [ ] **Step 3: Implement** the data, `drawPrice`, `priceText` and `accept`. PASS_B becomes `@(boon, school, yes, no, price) $"The Sejm passed '{boon}', {yes} to {no}. The {school} deputies carried it, and they name their price: {price}. Open the Sejm to accept or refuse."`, where `price` is the size-1 priceText plus "(more for a bigger grant)" when maxSize > 1.
- [ ] **Step 4: Run it.** Expected: only `SEJMTEST: PASS` lines and `fails=0`.
- [ ] **Step 5: Update the window.**
  - `termsFace`: each size row reads `b.sizeText(size) + "  -  " + S.priceText(m.price ?? "pledge", m.decider, size)`. The single-size branch uses the same text.
  - The footer adds `"{title} ({School}), {until - now} year(s) left"` for each `v.prices` entry.
- [ ] **Step 6: Visual check.** Use a dev hook that sets a terms motion on the first tick and opens the Sejm window (`require("ss63.sejm_window")` open function or button). Take a screenshot. Expected: the price is on each size row, nothing overflows, and a running price shows in the footer. Delete `dev_hooks.nut`.

### Task 3: Officers' Commissions

**Files:**
- Modify: `script/ss63/sejm_data.nut`: add the boon entry and `officerTraits`, plus the OFFICERS_T/B letter.
- Modify: `script/ss63/sejm.nut`:
  - `grant(boonId, size, school, by = null)`, with `accept` passing `tally(m).by`
  - new `officerSchools` and `raiseOfficers`
  - exports
- Create: `script/dev/officers_test_hooks.nut` (marker `OFFTEST:`)

**Interfaces:**
- Consumes: `spawn.spawnNear(f, x, y, unit, o)`; `levyTile(f, school)` (already in sejm.nut); `schools.stats().done` (established province count per school); `CharacterRecord.addTrait(name, level) -> bool`, which clamps the level and returns false for an unknown trait.
- Produces:
  - The boon: `{ id = "generals", title = "Officers' Commissions", line = "named generals from the schools, no armies", sizeText = @(n) $"{n * 2} officers" }`, placed after "veterans" in `boons`.
  - `officerTraits`:
    - polonus: `["GoodCavalryGeneral","HorseRacer","Brave","InspiringSpeaker"]`
    - britonus: `["GoodInfantryGeneral","LogisticalSkill","Disciplinarian","Pragmatic"]`
    - romanus: `["GoodCommander","GoodEngineer","GoodInfantryGeneral","Intelligent"]`
    - burgher: `["LogisticalSkill","GoodBuilder","GoodInfantryGeneral","Pragmatic"]`
    - native: `["Scout","Energetic","Brave","NaturalMilitarySkill"]`
  - `sejm.officerSchools(winner: string, by: table, size: int) -> array` of school ids, with length 2/4/6.
    - Index 0 and 1 are always the winner.
    - Size 2 adds the 2 best other schools from `["polonus","britonus","romanus","burgher","native"]`, ranked by `by[s]` descending, with ties broken by `stats().done[s]` descending.
    - Size 3 adds all 4 others.
    - Any added school with `(done?[s] ?? 0) == 0` is replaced by the winner.
  - `sejm.raiseOfficers(f, schools: array) -> int` (how many were spawned). For each index i:
    - Spawn `spawnNear(f, town.tileX, town.tileY, "Volunteer Infantry BG", { type = ::Enum.CharacterType.namedCharacter, family = false, age = 25 + U.hash($"{now}:{i}:age") % 11, radius = 4 })`, where `town = levyTile(f, s)`.
    - Give 2 distinct traits from `officerTraits[s]`: picked at `U.hash($"{now}:{s}:{i}") % len` and the next index, both at level 2.
    - Then call `require("ss63.cw_generals").scan()`, so he is schooled and named now.
  - `grant("generals", size, school, by)` → `U.whenSafe("sejm", ...)` runs `raiseOfficers(f, officerSchools(school ?? <the school with the most done provinces>, by ?? {}, size))`, then sends one letter that lists the names and schools.

- [ ] **Step 1: Probe the name.** In a dev hook, spawn one officer with `name = ""` next to a Native and a Polonus town (or only Polonus if no Native province exists) and log `army.leader.record.shortName`, `displayName`, and whether cw_generals named him after `scan()`. Record the result here. If a native officer stays unnamed, pass `name` from a seeded pick of `require("ss63.cw_generals")`'s native pool. If that pool is null, use the first names of the Commonwealth's existing generals as the pool. Then kill the probe army (`army.kill()` or equivalent) and delete `dev_hooks.nut`.
- [ ] **Step 2: Write the test hooks.**
  - `officers_schools`: `officerSchools("burgher", {burgher=3, polonus=2, romanus=2, britonus=1}, 2)` == `["burgher","burgher","polonus","romanus"]` or `["burgher","burgher","romanus","polonus"]`, by the done tiebreak (log which)
  - `officers_size3`: length 6, the first two are the winner, and the rest are the other four, or the winner where `done` is 0
  - `officers_fallback`: with only Polonus established, `officerSchools("polonus", {polonus=2}, 3)` is all `"polonus"`
  - `officers_spawn`: `raiseOfficers(f, ["polonus","polonus"]) == 2`; the 2 new leaders are not family members (`record.isFamilyMember == false`), each has 2 of the Polonus traits (`record.getTrait` scan), age 25 to 35, and an army with `unitCount == 1`
  - `officers_named`: every spawned officer's displayName is not empty
  - Clean up the spawned armies at the end.
- [ ] **Step 3: Run it.** Expected: FAIL on `officers_schools` (the function doesn't exist).
- [ ] **Step 4: Implement** the data, `officerSchools`, `raiseOfficers` and the grant branch.
- [ ] **Step 5: Run it.** Expected: only `OFFTEST: PASS` lines and `fails=0`. Then take a screenshot of one officer's character panel, to show his traits and the Volunteer Infantry BG. Delete `dev_hooks.nut`.

### Task 4: Watchtower research

**Files:**
- Modify: `script/ss63/research_data.nut`: add two proposals after their school's other entries.
- Modify: `script/ss63/research.nut`:
  - `complete()`: after the step count rises, when `p?.tower != null`, call `require("ss63.watchtower_range").apply()`
  - `cardOf`: `touches` = `"every watchtower in the world"` for tower proposals
  - export `steps(id) -> int`
- Modify: `script/ss63/watchtower_range.nut`: add `apply() -> int` (the range applied), used by its map-open hook, and export it.
- Create: `script/dev/tower_test_hooks.nut` (marker `TOWERTEST:`)

**Interfaces:**
- Consumes: `research.steps(id)`, which reads `P().steps?[id] ?? 0`.
- Produces:
  - The proposals:
    - `{ id = "rom_beacons", school = "romanus", name = "Beacon Chain", cost = "E", cap = 2, tower = 3, flavour = "Hilltop beacons pass the alarm from tower to tower faster than any rider.", effect = "+3 watchtower sight range (every tower in the world, the AI's too)" }`
    - `{ id = "bri_lookouts", school = "britonus", name = "Lookouts' Spyglasses", cost = "A", cap = 2, tower = 3, flavour = "Every watch post gets a Dutch glass and a man trained to use it.", effect = "+3 watchtower sight range (every tower in the world, the AI's too)" }`
  - `watchtower_range.apply()` computes `20 + 3 × (steps("rom_beacons") + steps("bri_lookouts"))`, capped at 32, calls `::game.setWatchtowerRange`, and returns the range. Research is required inside the function, never at the top level, so there is no require cycle.

- [ ] **Step 1: Write the test hooks.** With `::persistent.research.steps = {}`:
  - `tower_base`: `apply() == 20`
  - `tower_one`: steps `{ rom_beacons = 1 }` → 23
  - `tower_max`: `{ rom_beacons = 2, bri_lookouts = 2 }` → 32
  - `tower_complete`: set `active` to a running rom_beacons with endTurn == now, call `research.complete()` → `steps("rom_beacons") == 1` and the last applied range is 23 (watchtower_range keeps `lastApplied` readable)
  - Restore the steps at the end.
- [ ] **Step 2: Run it.** Expected: FAIL (`apply` doesn't exist).
- [ ] **Step 3: Implement** it per Interfaces.
- [ ] **Step 4: Run it.** Expected: only `TOWERTEST: PASS` lines. Then run `research_test_hooks.nut` again. Expected: all PASS, with the catalogue count up from 41 to 43 if a check counts it (update that expected number). Delete `dev_hooks.nut`.
- [ ] **Step 5: Fog check.** In a dev hook, call `::game.setWatchtowerRange(32)` on the first tick and pan the camera to a Commonwealth border tower (`::game.camera.moveTo`). Take a screenshot before and after with fog on. Expected: visibly wider vision around the tower. Delete `dev_hooks.nut`.

### Task 5: Wrap-up

**Files:**
- Modify: memory `ss63-realm-features.md`, `ss63-school-research.md`, `ss63-watchtowers.md`, plus the MEMORY.md lines.
- Modify: the spec's status line → "built 2026-11-22", plus a short "Proof results" note (Task 3 step 1, Task 2 and 4 screenshots).

- [ ] **Step 1: Run a clean launch** with no dev hooks. Expected: `system.log.txt` has no new `ss63: FAILED` or compile errors next to the benign list in [[ss63-log-cleanup]].
- [ ] **Step 2: Update the memory files and the spec status.**
- [ ] **Step 3: Have a fresh reviewer check the whole change** (`superpowers:requesting-code-review`), then fix what holds up.
