# Sejm prices, the Generals motion, and watchtower research

Date: 2026-11-22. Status: BUILT 2026-11-22 (dev-hook tests green; see the plan). Proof: spawnArmy("") gets an engine name; the engine advances construction BEFORE FactionTurnEnd, so Idle masons re-freezes on AddedToBuildingQueue.

## Intent

The Sejm's only price today is "pledged regions": the school that carried the vote takes your next n conquered regions. The user finds it boring and wants prices that change from vote to vote, as though nobody knows what the lords will ask for. The user also wants a new motion that gives the player generals, and school research that makes watchtowers see further. That research became possible today, when the range moved to a script setting.

Three pieces, built in this order:

1. **Random Sejm prices** on a shared price module that research also uses.
2. **The Generals motion**, which uses the new prices like every other motion.
3. **Watchtower research proposals.**

## Goals

- Every passed motion carries one price, drawn at random. The terms show it before the player accepts or refuses.
- The price gets heavier with the size the player accepts.
- A new motion gives 2, 4 or 6 generals with no armies, mostly from the school that carried the vote.
- Two research proposals raise the global watchtower range.

## Non-goals

- Prices don't lean toward the motion or the school. The user chose a fully open draw ("who knows what the lords want").
- No gold tribute price. The user says money is no issue.
- The watchtower range isn't per faction. The engine setting is global and the AI gets it too. The user is fine with that ("they cheat anyway").

## Anti-goals

- Research must behave exactly as it does now. It was tested on 2026-11-21, and moving its costs into the shared module must not change what the player sees or pays.
- A price must never take a recruitment pool below 0.

## Constraints and engine facts

- **Price lines.** Prices that act on provinces use live capability lines on every core-building level. Each line is gated on `hidden_resource school_<s>` and an event counter, the pattern `research.nut` uses now. The lines aren't saved and cost about 9 ms each, so they are added lazily, once per process. The counters are saved by the engine.
- **Income lines.** −100 on taxableIncomeBonus, tradingIncomeBonus, farmIncomeBonus or mineIncomeBonus takes that kind of income to about 0.
- **Order.** A negative happinessBonus is clamped at 0, so the order price uses `populationUnrestBonus +6`, which is −30% public order.
- **Pools.** `recruitPoolCount = 0` plus `recruitPoolFrozen` drains and freezes them. The engine saves recruitPoolFrozen. Research re-asserts it at every Commonwealth turn start.
- **Construction.** A queued item can be frozen with `Settlement.setQueuedConstruction(k, 10, 1)`. The Builders' grant already does this.
- **Upkeep.** `Army.upkeepModifier` goes from 0 to 100% only, so upkeep can't be raised. That is why "Billeted troops" was replaced with "Closed markets".
- **Watchtowers.** `game.setWatchtowerRange(tiles)` takes 0 to 64 and isn't saved. `script/ss63/watchtower_range.nut` re-applies 20 on every map open.
- **Spawning generals.** `Faction.spawnArmy(..., family, ...)` with `CharacterType.namedCharacter`. `reigns.nut` already spawns named characters this way, and `spawn.nut` has `spawnAt` and `spawnNear`. `cw_generals.nut` schools and names a general who first appears in an established school's province.
- **Saves.** Old saves don't matter. No migration is needed, for example for research's old `ss63_res_cost_*` counters.

## Approaches (picked: A)

- **A. A shared price module, `ss63/prices.nut` (picked).** Research's E/O/A cost machinery moves into it, and the new kinds are added there. Research and the Sejm both call it. The cost is touching tested research code, so the research checks are re-run to prove nothing changed.
- **B. A separate copy inside the Sejm.** Research stays untouched, but the same machinery then exists twice. The user rejected this.
- **C. Prices that lean toward the motion's theme.** The user rejected this in favour of a fully random draw.

## Design

### 1. The price module (`script/ss63/prices.nut`, CORE)

The module owns every price that hits a school's provinces. A price is `{ kind, school, untilTurn, owner }`. Its saved state, `::persistent.prices`, is a list of active prices.

| Kind | Effect on the school's provinces | Mechanism |
|---|---|---|
| `income` | no income of any kind | 4 lines at −100: tax, trade, farm, mine (research E) |
| `tax` | no tax income | taxableIncomeBonus −100 |
| `trade` | no trade income | tradingIncomeBonus −100 |
| `order` | −30% public order | populationUnrestBonus +6 (research O) |
| `pools` | recruitment pools emptied once (never below 0) and frozen | recruitPoolCount 0 + recruitPoolFrozen, re-asserted each Commonwealth turn start (research A) |
| `masons` | construction stops | every queued item in the school's Commonwealth settlements frozen at each Commonwealth turn start; thawed when the price ends |

API:
- `charge(owner, school, kind, years)` starts or extends a price. If a price of the same kind is already running on the same school, the end turn becomes the later of the two. Prices don't stack.
- `lift(owner, school, kind)` ends one price early.
- `active()` lists the running prices.
- `text(kind, schoolName, years)` gives the sentence the UI shows.

Each kind's counter is `ss63_price_<school>_<kind>`, and its condition line is shared by research and the Sejm. A counter stays on while at least one owner's price of that kind is running on that school.

- The module expires prices at the Commonwealth's FactionTurnStart, where it also re-asserts pools and masons.
- On map ready it adds the lines for the prices that are active.

**Research** calls `charge("research", school, E→income | O→order | A→pools, years)` on acceptance and `lift` on completion. Its letters, wording and durations don't change.

### 2. Random Sejm prices (`sejm.nut`, `sejm_data.nut`)

The price is drawn when a motion passes with a deciding school, the moment it moves to the terms. The draw is uniform over the six prices below, seeded with `U.hash("<raised turn>:<boon>:price")`, so a reload shows the same price. It is stored as `motion.price`.

n is the size the player accepts, from 1 to 3. The school is the one that carried the vote.

| Price | Effect | Duration |
|---|---|---|
| Pledged regions | your next n conquered regions take the school (today's rule, unchanged) | until kept |
| Tax breaks | `tax` | 2n years |
| Drained ranks | `pools` | n years |
| Restless towns | `order` | 2n years |
| Idle masons | `masons` | n years |
| Closed markets | `trade` | 2n years |

- **The terms panel.** Each size button names its price, for example "Size 2: Tax breaks: Burgher provinces pay no tax for 4 years". The PASS_B letter names the price instead of always saying "the regions the Commonwealth conquers next will be theirs".
- **Accepting.** The boon is granted, then the price is charged through `prices.charge("sejm", ...)`, or appended to the pledges when the price is Pledged regions.
- **Refusing.** Refusing still costs nothing.
- **Lapsed terms.** Terms left unanswered still lapse after TERMS_TURNS.
- **Crown-carried motions.** A motion carried with no school is still granted at size 1 with no price.
- **The Sejm window.** It lists the running Sejm prices next to the pledges, with the school, the kind and the years left.

### 3. The Generals motion (a new boon, `generals`)

`sejm_data.boons` gets `{ id = "generals", title = "Officers' Commissions", line = "named generals from the schools, no armies", ... }`.

| Size | Generals | From |
|---|---|---|
| 1 | 2 | the school that carried the vote |
| 2 | 4 | 2 from the winner, plus 1 from each of the next two schools by yes votes in this motion |
| 3 | 6 | 2 from the winner, plus 1 from each of the other 4 schools (polonus, britonus, romanus, burgher, native) |

- **Ties.** Runner-ups are ranked by yes votes, and ties go to the school with more established provinces, like `decider`. At size 2, a school with 0 yes votes can still be a runner-up when there are fewer than two others.
- **Spot given back.** A school that holds no established Commonwealth province can't school a general, so its spot goes to the winner. The count is always 2, 4 or 6.
- **The generals themselves.** Each one is a named character (`CharacterType.namedCharacter`), **not a family member**: no succession or marriage. He is aged 25 to 35 and spawned alone with the engine's default general unit, the Volunteer Infantry BG. He stands next to the school's Commonwealth settlement nearest the capital (`levyTile`). `cw_generals` then schools and names him because he appears in that school's province. The service ledger starts him at 0 years, which is level 1 with cheap upkeep.
- **Traits.** Each general gets 2 traits at level 2 from his school's list in `sejm_data.officerTraits`. The pick is seeded by hash (turn, school, index), so two generals from one school differ when the list allows it. Starting lists:
  - polonus: GoodCavalryGeneral, HorseRacer, Brave, InspiringSpeaker
  - britonus: GoodInfantryGeneral, LogisticalSkill, Disciplinarian, Pragmatic
  - romanus: GoodCommander, GoodEngineer, GoodInfantryGeneral, Intelligent
  - burgher: LogisticalSkill, GoodBuilder, GoodInfantryGeneral, Pragmatic
  - native: Scout, Energetic, Brave, NaturalMilitarySkill
  Trait levels are checked against each EDCT trait's real level count. A trait missing from EDCT is skipped and logged.
- **Spawning.** It runs through `U.whenSafe`, as the levy does. A general with no free tile is logged and skipped.
- **The letter.** One letter lists the officers and their schools, then the price.

### 4. Watchtower research

There are two new proposals in `research_data.proposals`, each with a new effect kind, `tower = <tiles per step>`:

| id | School | Name | Cost | Cap | Effect per step |
|---|---|---|---|---|---|
| rom_beacons | romanus | Beacon Chain | E | 2 | +3 watchtower sight range (all towers) |
| bri_lookouts | britonus | Lookouts' Spyglasses | A | 2 | +3 watchtower sight range (all towers) |

- **The range.** `watchtower_range.nut` applies `20 + 3 × (rom_beacons steps + bri_lookouts steps)`, which is 32 at most. It does this on every map open and right after one of these research steps completes. Research exposes the step count through `research.steps(id)`.
- **Wording.** Proposal text says plainly that every tower in the world sees further, the AI's included.

## Calls I made (the user can override any of them)

- Prices hit only the provinces of the school that carried the vote. The user said "looks good" without answering whether it should be the whole Commonwealth.
- "Billeted troops" was replaced with "Closed markets", because the engine can't raise upkeep.
- The price durations: 2n years for tax, order and trade; n years for pools and masons.
- The generals are non-family named characters with 0 years of service. The trait lists above are mine.
- The watchtower steps are +3 tiles, cap 2 per proposal, 32 tiles at most. Beacon Chain costs E and Lookouts' Spyglasses costs A.
- The motion is named "Officers' Commissions".

## Left to the builder

- The exact wording of letters and buttons, in the existing tone.
- How the Sejm window lays out the running prices.
- Whether `masons` also needs a FactionTurnEnd re-freeze, to catch buildings queued during the player's turn. Test it, and add the re-freeze if items queued mid-turn still progress.
- Dev hooks and checks in the style of `script/dev/research_*_hooks.nut`. The research's 26 checks must pass again after the move to `prices.nut`.

## Testing

- **Script checks on a test save:**
  - each price kind charges, extends, expires and lifts
  - the pools price never goes below 0
  - research E/O/A behave as before
  - the price draw is the same after a reload
  - the Generals motion gives 2, 4 and 6 generals with schools, names and traits
  - the watchtower range reads 26 and 32 after steps
- **In game:**
  - the terms panel shows the price
  - a frozen construction queue stays frozen over a turn
  - tower fog visibly grows after a step
