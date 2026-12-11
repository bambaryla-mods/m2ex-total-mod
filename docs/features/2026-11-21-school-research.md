# School Research — design

Status: draft for the user's approval, 2026-11-21.

## Intent

Over centuries of campaign, the Commonwealth's schools slowly improve the realm. Every 10 years each established school puts forward one proposal. The player accepts one (or none). A school's proposals follow its character: farms and the sabre for Polonus, law and the shield wall for Romanus, order and gunpowder for Britonus, trade and the common soldier for Burghers.

Research is never free. While it runs, the proposing school's own provinces pay for it. How long it runs depends on the school's size: a big school researches fast, but the cost lands on many provinces. **The user intends this trade-off.**

## Rules (decided by the user)

1. **Timing.** Proposals come every 10 years. The campaign runs 1 turn per year (timescale 1.00), so that is every 10 turns.
2. **Who proposes.** Each **established** nation school (Polonus, Britonus, Romanus, Burgher) shows **one** random proposal. Native never proposes. That makes at most 4 cards.
3. **Choice.** The player accepts **one**; the other proposals lapse.
4. **Catalogue.** There must be **a lot** to choose from, so the same few proposals don't keep reappearing.
5. **Themes:**
   - Polonus: farms, swords, cavalry charges.
   - Romanus: law, "hold the line", shields, architecture.
   - Britonus: public order, firearms, cannons.
   - Burgher: trade, and "the common man" (basic units).
6. **Unit scope.** Unit improvements apply to every **Commonwealth-only** unit type that matches, whatever its school: the 273 types owned only by commonwealth (+slave/rebels). Shared types are excluded: the 29 European bodyguard-only units and the 2 universal ones.
7. **Small steps.** Improvements are small, because they pile up over centuries.
8. **Cost while researching**, applied to the proposing school's provinces:
   - **Economy** (farms, trade, architecture): those provinces give **no income**.
   - **Order** (law, public order): public order is **30% lower** there.
   - **Army** (any unit proposal): recruitment pools are **cleared**.
9. **Research time:** `5 × (1 − school share)` years, where school share = the school's established provinces ÷ the provinces the Commonwealth holds now.

## Approach (chosen by the user: A)

| | Approach | Verdict |
|---|---|---|
| **A** | State is kept in the save; effects are **re-applied on every load**. Unit proposals edit the live unit types (`UnitType.setAttack`, `setCharge`, `setDefence`, `setShield`, `setArmour`, `morale`, `setRange`, `setAmmo`, `recruitCost`, `upkeep`, ...). Economy/order proposals and the costs use live building capability lines (`::buildings.addCapability`) gated on event counters, as `sejm.nut` and `reigns.nut` already do. Pool costs use the per-settlement switches. | **Chosen.** Existing units change at once and the unit card shows it. The mechanisms are proven in the mod; the one exception is the unit-type setters, so step 1 is a proof. |
| B | Bake effects into the EDU/EDB files. | Out: files can't change mid-campaign. |
| C | Clone tiered unit copies (`_t1`, `_t2`) and retype. | Out: hundreds of extra unit entries for small steps. |
| (A-fallback) | Per-faction weapon/armour upgrade capabilities (`weaponMeleeBlade`, `armour`). | Reserve only: they reach units on retrain only and cover only attack/armour. |

## Proposal catalogue (Claude's draft — the user may cut, add or re-tune)

Each proposal can be taken several times, one **step** per acceptance, up to its **cap**. A capped proposal leaves the pool. Unit values are per step. `[E]` = economy cost, `[O]` = order cost, `[A]` = army cost.

### Polonus — farms, swords, cavalry charges
| id | Name | Effect per step | Cap | Cost |
|---|---|---|---|---|
| pol_rotation | Three-Field Rotation | +1 farming level | 3 | E |
| pol_drainage | Draining the Marshes | +0.5% population growth | 4 | E |
| pol_granary | Manor Granaries | +5% farm income | 4 | E |
| pol_healers | Village Barber-Surgeons | +1 population health (less squalor) | 3 | E |
| pol_szabla | Szabla Fencing | +1 attack, sword infantry | 3 | A |
| pol_sabre_horse | Sabre from the Saddle | +1 attack, sword cavalry | 3 | A |
| pol_couched | Couched Lance | +2 charge, cavalry | 3 | A |
| pol_stud | Royal Studs | +3% battle move speed, cavalry | 3 | A |
| pol_wings | Hussar Pride | +1 morale, cavalry | 3 | A |
| pol_footcharge | The Rush | +1 charge, sword infantry | 3 | A |

### Romanus — law, hold the line, shields, architecture
| id | Name | Effect per step | Cap | Cost |
|---|---|---|---|---|
| rom_codex | The Codex | +1 law (+5% order, less corruption) | 4 | O |
| rom_magistrates | Magistrates | −5% corruption | 3 | O |
| rom_watch | Lictors and Watchmen | +1 public security (vs. enemy agents) | 3 | O |
| rom_masons | Masons' Collegia | −5% construction time, stone | 4 | E |
| rom_carpenters | Carpenters' Collegia | −5% construction time, wooden | 4 | E |
| rom_plans | Standard Plans | −5% construction cost, military | 3 | E |
| rom_aqueducts | Aqueducts | +1 population health | 3 | E |
| rom_testudo | Testudo Drill | +1 shield, infantry with shields | 3 | A |
| rom_line | Hold the Line | +1 defence skill, spear/line infantry | 3 | A |
| rom_discipline | Roman Discipline | +1 morale, infantry | 3 | A |
| rom_mail | Forged Mail | +1 armour, heavy infantry | 2 | A |

### Britonus — public order, firearms, cannons
| id | Name | Effect per step | Cap | Cost |
|---|---|---|---|---|
| bri_criers | Town Criers | +1 happiness (+5% order) | 4 | O |
| bri_alehouses | Licensed Alehouses | −1 unrest | 3 | O |
| bri_constables | Parish Constables | +1 law | 3 | O |
| bri_corned | Corned Powder | +1 attack, gunpowder infantry and cavalry | 3 | A |
| bri_proved | Proved Barrels | +10 m range, gunpowder units | 3 | A |
| bri_bandoliers | Bandoliers | +2 ammunition, gunpowder units | 3 | A |
| bri_firedrill | Fire Drill | +1 morale, gunpowder units | 3 | A |
| bri_foundry | Royal Foundry | +1 attack, artillery engine | 3 | A |
| bri_gunners | Gunners' Tables | +15 m range, artillery engine | 3 | A |
| bri_limbers | Limbers | +3% battle move speed, artillery | 2 | A |

### Burgher — trade, the common man
"Basic units" = the early sets fixed on 2026-11-20: Pospolite ×5, Support ×5, Auxilia ×5, Burgher Town Watch, City Handguns, Wall/City/Keep/Hold Guard, Mounted Hold Guard, plus the per-school early extras.
| id | Name | Effect per step | Cap | Cost |
|---|---|---|---|---|
| bur_charters | Hanseatic Charters | +1 trade level | 3 | E |
| bur_fleets | Merchant Fleets | +1 sea trade route (ports) | 2 | E |
| bur_markets | Guild Markets | +5% trade income | 4 | E |
| bur_mint | Town Mint | +5% tax income | 4 | E |
| bur_tolls | Toll Roads | +1 trade base income | 3 | E |
| bur_drill | Sunday Drill | +1 morale, basic units | 3 | A |
| bur_jacks | Padded Jacks | +1 armour, basic units | 2 | A |
| bur_muster | Cheap Muster | −5% recruit cost, basic units | 3 | A |
| bur_quarters | Billeting | −5% upkeep, basic units | 3 | A |
| bur_pikes | Burgher Pikes | +1 defence skill, basic units | 3 | A |

That makes 41 proposals and about 120 steps, enough for many decades before the pools thin out.

## Behaviour

- **Offer.** On the Commonwealth's turn start, when `turn > 0 and turn % 10 == 0`, roll one proposal per established school. Skip any school with an empty pool. The roll is seeded from (turn, school) via `util.hash`, so a reload shows the same cards. A school counts as **established** when it has at least one established province that the Commonwealth holds.
- **Window.** A new "Research" button goes in the left column of the button stack, and the window opens by itself when an offer is made. It shows one card per school:
  - name and flavour
  - the effect (with the current step, e.g. "step 2 of 3")
  - how many unit types or provinces it touches
  - its duration in years
  - its cost spelled out ("Polonus provinces give no income for 3 years")

  Buttons: **Accept** on each card, plus **Decline all**. The window can be closed and reopened; the offer stands until the player decides or the next offer replaces it. Between offers it shows the research in progress (years left) and a ledger of what's been completed.
- **Duration.** `turns = round(5 × (1 − share))`, frozen at acceptance. At 0 turns the research completes instantly at no cost.
- **Completion.** At the Commonwealth turn start once the end turn is reached: the step counter for that proposal rises, the cost lifts, the effect is applied and a letter announces it. Research can't still be running at the next offer, because the maximum is 5 years and offers come every 10.
- **Costs, on the paying school's provinces.** These are provinces holding `hidden_resource school_<id>`, so provinces that join mid-research pay too.
  - **E:** capability lines gated on `hidden_resource school_<id> and event_counter SS63_RES_COST_<id> 1`. They bring the settlement's net income to roughly 0, using `taxableIncomeBonus` / `tradingIncomeBonus` / `farmIncomeBonus` / `mineIncomeBonus` at −100, or whatever the engine accepts. The builder must verify in game that income really drops.
  - **O:** the same gating, with −30% public order (`happinessBonus −6`, or `populationUnrestBonus +6` if negative happiness is refused).
  - **A:** at acceptance, empty the recruitment pools of those settlements (`recruitmentPoolCount = 0`) and set their no-replenish switch. Reassert the switch each Commonwealth turn start, then clear it at completion.
- **Effects.**
  - Economy and order proposals: capability lines on every level of `buildings.coreBuilding(false/true)`, gated `factions { commonwealth, } and event_counter SS63_RES_<id> <step>`. Add one line per step, so step N needs counter ≥ N.
  - Unit proposals: on each map open, set every matching unit type to **base + step × delta**.
- **Idempotence (important).** `campaignMapLoaded` fires on every map open, including the return from battle. The script VM and the live database survive loading another save, so:
  - unit bases are captured once per process, before any edit
  - every apply writes absolute values, never `+=`
  - on `unloadCampaign`, all touched types are restored to base and the added capability lines are dropped (or their counters reset), so a different save or a custom battle never inherits them
- **AI.** None. The Commonwealth is the only playable faction, and the AI never researches.

## Unit groups (generated)

A generator, `_session_tools/gen_research_data.py`, reads the EDU and writes `script/ss63/research_data.nut` with the type-name lists for each group, Commonwealth-only types only:

| group | how the generator finds it |
|---|---|
| cavalry | `category cavalry` |
| sword infantry / sword cavalry | primary tech `melee_blade` and not a spear (no `spear`, `light_spear` or `spear_bonus_*` in the primary weapon's attributes) |
| spear/line infantry | infantry with a spear attribute or the `spearmen` class |
| shielded infantry | infantry with shield > 0 |
| heavy infantry | infantry with the `heavy` class |
| gunpowder | primary tech `missile_gunpowder` |
| artillery | `category siege` (the engine slot) |
| basic | the early-set names from `school_elite_lock.py` |

A census on 2026-11-21 found 73 cavalry, 92 blade infantry, 24 gunpowder, 30 artillery and 205 shielded types. Re-run the generator after any EDU change.

## Constraints

- **Reload time can't be researched.** M2EX has no setter for it, because it comes from the animations. Firearms get damage, range, ammo and morale instead.
- `UnitType.setAttack` and the other unit-type setters are untested in game. **Step 1 of the build is a proof:**
  - edit one unit type
  - check the campaign card and a battle
  - save and reload: the value should be back at base, then reapplied by the script
- Projectile records (accuracy, damage to troops) are shared with every unit that fires them, including other factions' units, so **no projectile edits**. Range and ammo are per unit type and safe.
- Hidden resources set by script aren't saved; `schools.applyHidden()` already reapplies them, and the cost gating relies on that.
- Quirrel gotchas: in [[m2ex-scripting-docs]] memory.

## State (saved, `util.saved("research", ...)`)

```
{ steps = { "<proposal id>": n },
  offer = { turn, cards = [{ school, id }] } | null,
  active = { id, school, cost = "E"|"O"|"A", startTurn, endTurn } | null,
  ledger = [{ id, step, school, turn }] }
```

## Left to the builder

- The exact capability values and signs the engine accepts for "no income" and "−30% order", verified in game.
- Wording and flavour text, and the letter texts (titles under ~40 characters).
- The window's look, following the Sejm and Army windows.
- An "Research proposals in N years" entry in `events_panel.upcoming()`.
- Moving the button grid's slot map ([map_overlays.nut:41-53](../../script/ss63/map_overlays.nut)) to add the new button in the left column.

## Calls made by Claude (for the user to check)

1. The whole catalogue: names, step sizes and caps.
2. "Established school" = at least one established, held province.
3. Architecture counts as an **economy** cost (no income); law counts as **order**.
4. Unit proposals' pool cost is cleared at the start **and frozen for the whole research**, so duration matters for army proposals too.
5. Duration is rounded to whole turns; at 0 the research is instant and free.
6. Offers stand until answered (they can be reopened from the button); there's a "Decline all".
7. Proposals repeat in steps up to a cap, and a capped proposal leaves its school's pool.
