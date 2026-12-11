# Realm features: the Sejm and dark-land attrition

Implementation design for backlog ideas **2 (Sejm)** and **10 (attrition)** from `ss63-feature-backlog`.

**BUILT 2026-11-19** and tested in game by script (claude_test.sav, one real end turn): `ss63/sejm.nut` + `sejm_data.nut` +
`sejm_window.nut` (button "Sejm" at map_overlays slot 4; the Army window took slot 5), `ss63/dark_attrition.nut` +
`dark_attrition_ui.nut` (plaque above the rack for a selected army in dark land); edits in school_choice.nut (asks
`sejm.keepPledge` before its prompt), events_panel.nut (live Sejm rows), map_overlays.nut (exports btnPos), main.nut.
Verified: raise -> vote letters -> terms -> accept spawned a 9-unit Britonus levy; a queued region took the pledged
school without the prompt; the timed-boon lines (30 live capability lines on the core chains, gated on
`ss63_sejm_build` / `ss63_sejm_order`) and counters switch on; attrition took 168 Commonwealth men and 27-270 per AI
faction in one end turn, with the toll and primer letters. Not built: the vote map mode (the window lists the regions
instead), map labels over exposed armies, the Hunters' half-rate rule (the Hunters' Order is not built). Open: whether
the construction-cost and order lines show in the settlement scroll (not checked), and a small gap between the projected
and the real loss (35 vs 25 men on one army; soldier writes may round at the Massive unit scale). Early game there is
only 1 voting region (Prussia), so a motion is one roll until the realm grows. First draft 2026-11-19; **revised 2026-11-19 after user review**:

- **Sejm, reversed.** The player raises a motion (the user's "notion") from a menu of boons. The realm's regions vote on
  it, each with a chance set by how content its towns are. If it passes, the school that carried the vote names its
  price, usually a pledge that the next regions the Commonwealth conquers will be theirs. The player can accept one of
  a few sizes, or walk away at no cost.
- **Winter dropped, attrition kept.** There is no reason to march through the northern frost, so the attrition moves
  to where the player does have to go: **land held by the evil factions** (undead, hell, forest), as Total War:
  Warhammer III does in Chaos-corrupted regions.

Sources checked: the M2EX Quirrel API (`docs/m2ex_api_2026-11-18/api.d.nut`; members listed in Appendix A), the mod's
scripts in `script/main.nut` and `script/ss63/*.nut`, and the read-only map scan of the evil taint design
(`_session_tools/taint_scan.py`).

Design rules carried over: the Sejm is player-only, like the letters. Saves don't matter (`ss63-saves-dont-matter`).
Every handler is wrapped in try/catch, because a throwing plugin takes the whole VM down. Constants go at the top of
each module. Each new effect ships behind a `DRY` flag first, so it logs before it writes. **All rules live in `.nut`
files**: no EDCT, EDB or campaign_script edits, so a retune never needs a new campaign.

## At a glance

| Idea | What the player gets | Feasibility | Effort | Biggest unknown |
|---|---|---|---|---|
| 2. Sejm motions | Every 3 turns the player may put one motion (a levy, a war chest, builders' grant...) to the Sejm. Over 2 turns the regions vote, each with a chance of yes = the mean public order of its Commonwealth towns / 2. If it passes, the school with the most yes votes offers terms (2 levies for 2 pledged regions, 3 for 3...). Accept one size or reject freely | High: public order is readable, the school queue and `schools.choose(..., free)` already exist, boons use money, `spawnArmy`, live capability lines | ~3 days | the `Settlement.stats()` key for public order (P14 of the taint design); live capability lines (P7) for the timed boons |
| 10. Dark-land attrition | Armies of the living that end a turn in the field on land held by the undead, the Hell Host or the forest hordes lose men each turn: 5% (dead lands), 8% (hell), 2% (forest). Settlements and forts shelter them | High: `Region.faction` gives the holder, `Unit.soldiers` can be written; the pass is the winter pass without seasons or climates | ~1.5 days | the AI marching into dark land without understanding the cost (log it; `AI_ATTRITION` switch) |

---

## 1. The set

| Existing system | Sejm uses it for | Attrition uses it for |
|---|---|---|
| `schools.nut`: `regionSchool`, `queueHead()`, `choose(regionId, school, free)`, `nativeFamilies` | which school a region votes as; pledges claim queued regions for free | nothing |
| `realm_data.nut`: the realm regions and their provinces | the voting units | nothing |
| `letters.nut`: `send()`, 3 a turn, `urgent` | the motion, the tally, the terms | the toll letter and a once-only primer |
| `map_overlays.nut`: mode buttons `btnPos(slot)`, colour functions | the "Sejm" button (slot 5) and a vote map mode | a "Dark lands" view (folded into the evil taint design's "Taint" mode) |
| `events_panel.nut` calendar (kind `council`) | "Sejm: votes counted in N years" row | nothing |
| `spawn.nut`: `spawnNear`, `fill` | levy stacks | nothing |
| the Hunters' Order (FEATURES_evil_taint 6.1) | nothing | a general with the Order's reward trait takes half the losses |

---

## 2. Sejm motions (idea 2)

### 2.1 Player-facing design

**Lore.** The Sejm (General Sejm of the Rzeczpospolita) is where the regions of the Commonwealth answer the King. The
Sejm already appears in `letters_voice.nut` lines 544-551, but it is not in `lore.md`. **Decision for the user:** make
it canon, and rename `letters_data.nut` `COUNCIL.commonwealth` ("the European Council of Lords", line 151) to "the Sejm".

#### Raising a motion

- The player opens the Sejm (button, or the events panel row) and picks **one boon** from the catalogue below. He does
  not pick a size yet: the size is part of the terms (2.1, "Terms").
- **Cadence:** one motion every **3 turns**, counted from the turn the last one was raised. While a motion is being
  voted on, no other can be raised.
- **Resolution in 2 turns:** half of the regions vote at the start of the next Commonwealth turn, the other half at
  the start of the turn after; then the result and the terms come in.

#### The boons

| Boon | Size 1 / 2 / 3 | How (all script) |
|---|---|---|
| **Levy** (pospolite ruszenie) | 1 / 2 / 3 stacks of militia: a captain and 8 of the deciding school's levy units each | `spawnArmy` + `Spawn.fill` next to the Commonwealth towns of the deciding school, nearest the capital first; unit lists per school in `sejm_data.nut` |
| **War chest** | 5,000 / 10,000 / 15,000 gold | `Faction.money` |
| **Builders' grant** | buildings go up 40% faster for 5 / 10 / 15 turns (changed from 20% cheaper, user 2026-11-19) | live capability lines (`constructionTimeBonusStone/Wooden` 40) on the core chains, gated on `event_counter ss63_sejm_build 1`, added from script on every load |
| **Peace in the towns** | +1 order in every Commonwealth town for 5 / 10 / 15 turns | the same live-line technique, the happiness capability, counter `ss63_sejm_order` |
| **Veterans' muster** | +1 chevron for every unit in the 1 / 2 / 3 largest field armies | `Unit.experience` (max 9), per unit, saved by the engine |

The catalogue lives in `sejm_data.nut`, so boons can be added without touching the rules. The timed boons run on
event counters the script sets and clears (`campaign.setEventCounter`, saved), and their capability lines are added
live in `U.onMapReady` (the edit is not saved, api.d.nut 8330), so retuning a percentage applies on the next load.

#### The vote

- **Voters:** every realm region (`realm_data.nut`) in which the Commonwealth holds at least one settlement.
- **Chance of yes** for a region = the mean public order of the Commonwealth's settlements in it, divided by 2 (public
  order tops out at 200%):

  ```
  p(region) = mean(publicOrder% of its CW towns) / 200        clamped to 0 .. 1
  e.g. towns at 100% and 140%: mean 120% -> 60% chance of yes
  ```

- Each region is rolled once, when its turn comes (a seeded roll, so a reload shows the same result). Regions vote in
  two halves: the half with the lower `hash(region id + motion turn)` first.
- **Passed** when yes votes outnumber no votes (a tie fails). A failed motion has no cost; the next one may be raised
  3 turns after this one was.
- Each yes vote is counted for the region's school (`schools.regionSchool`). A region with no school yet votes for
  "the Crown".

#### Terms

When a motion passes, the **deciding school** is the school with the most yes votes (ties: the school with more
provinces). It agrees to the boon, at a price. The standard price is a **pledge**: the next N regions the
Commonwealth conquers will take that school, automatically and for free.

```
The Britonus deputies carried the vote (5 of 8 yes votes).
They will raise the levy, on terms:
  ( ) 3 stacks of levy   - the next 3 regions conquered go to Britonus
  ( ) 2 stacks of levy   - the next 2 regions conquered go to Britonus
  ( ) 1 stack of levy    - the next region conquered goes to Britonus
  [ Accept ]   [ Reject: the Crown will manage without ]
```

- Sizes on offer: 1 up to the number of yes votes of the deciding school, at most 3.
- **Reject** costs nothing: no standing, no unrest, no grievance.
- If no school voted yes (only "the Crown" regions carried it), size 1 is granted with no pledge.
- **The Native school** can only take a pledged region where a native people lives (`schools.nativeFamilies`); a
  region where it cannot is skipped, and the pledge waits for the next one.
- Pledges stack in order: a second accepted motion queues its pledges behind the first.

#### How a pledge is kept

A province's school can never change after it is chosen (`schools.nut` line 13, the user's rule). A pledge does not
change one: it decides the school of a region that does not have one yet. When a conquered realm region enters the
school queue (`schools.queueHead()`), and a pledge is open, the Sejm module calls
`schools.choose(regionId, pledge.school, true)` (free) and counts the pledge down, instead of opening the school
prompt. The letter: "Livonia Goes to the Britonus, as the Sejm Was Promised".

#### Example (turn 31)

- Turn 31: the player raises **Levy**. The window shows "votes counted in 2 years".
- Turn 32: 4 of 8 regions vote. Prussia (order 150% -> 75%) yes; Masovia (90% -> 45%) no; Kuyavia (130% -> 65%) yes;
  Pomerania (110% -> 55%) yes. Tally 3-1.
- Turn 33: the other 4 vote: 2 yes, 2 no. Passed, 5-3. Yes votes: Britonus 3, Polonus 1, Crown 1.
- Terms from Britonus: up to 3 stacks for 3 pledged regions. The player takes 2 stacks for 2 regions. Two Britonus
  levy stacks appear next to Gdansk.
- Turn 40: the Commonwealth completes the conquest of Livonia; no school prompt, Livonia goes to Britonus (1 pledge
  left).
- Next motion possible from turn 34.

#### Tunable numbers

| Constant | Start value |
|---|---|
| `EVERY` (turns between motions) | 3 |
| `VOTE_TURNS` | 2 |
| `MAX_SIZE` | 3 |
| levy stack | captain + 8 units |
| war chest | 5,000 per size |
| timed boons | 5 turns per size |
| order divisor | 200 (p = mean order / 200) |

### 2.2 Implementation

#### Files

| File | Kind | Content |
|---|---|---|
| `script/ss63/sejm.nut` | CORE (`CORE_MODULES` after `ss63.school_pools`, before `ss63.letters_world`) | state, the vote, terms, boons, pledges, live capability lines |
| `script/ss63/sejm_data.nut` | data | the boon catalogue, levy unit lists per school, all wording |
| `script/ss63/sejm_window.nut` | UI (`UI_MODULES` after `ss63.school_choice`) | the Sejm window (catalogue / vote / terms) |

No EDCT, EDB or text-file edits.

#### State (saved)

```
::persistent.sejm = {
  nextRaise = 0,                          // first turn a new motion may be raised
  motion = null | { boon, raised, voters = [regionId...], halves = [[...], [...]],
                    votes = { "<regionId>": { yes, p, school } }, state = "voting" | "terms" | "closed" },
  pledges = [ { school, left, boon, turn } ],
  timed = { build = -1, order = -1 },     // turn each timed boon ends
  history = [ { turn, boon, result = "passed" | "failed" | "rejected", school, size } ]   // last 20
}
```

#### Hooks

| Event | Gate | Action |
|---|---|---|
| `FactionTurnStart` | `e.faction.name == "commonwealth"` and `::game.localFaction()?.name == "commonwealth"` (not `isPlayerControlled`, which reads false during load) | `countHalf()` while voting; `expireTimed()` |
| `U.onMapReady("sejm", ...)` | | add the live capability lines once per process; log the `Enum.BuildingCapability` keys found |
| school queue | `school_choice.sync()` asks `sejm.pledgeFor(regionId)` before opening its prompt | keep a pledge (2.1) |

#### The vote (sketch)

```nut
function chance(regionId) {
    local sum = 0.0, n = 0
    foreach (prov in R.provincesOf(regionId)) {
        let s = ::stratMap.findRegion(prov)?.settlement
        if (s == null || s.owner?.name != CW) continue
        sum += (s.stats()?.publicOrder ?? 100)          // percent; key name: probe P14 of the taint design
        n++
    }
    return n == 0 ? null : clamp(sum / n / 200.0, 0.0, 1.0)
}

function countHalf() {
    let m = P().motion
    if (m == null || m.state != "voting") return
    let half = m.halves[(turnNow() - m.raised) - 1] ?? []
    foreach (rid in half) {
        let p = chance(rid)
        if (p == null) continue                          // lost the region since: no vote
        let yes = U.rand($"{m.raised}:{rid}") < p        // seeded: the same on reload
        m.votes[rid] <- { yes, p, school = S.regionSchool(rid) ?? "crown" }
    }
    if (turnNow() - m.raised >= VOTE_TURNS) resolve(m)
    letters.send($"sejm:vote:{turnNow()}", "great_council", D.TALLY_T(m), D.TALLY_B(m), { urgent = true })
}

function resolve(m) {
    local yes = 0, no = 0, bySchool = {}
    foreach (_rid, v in m.votes) {
        if (v.yes) { yes++; bySchool[v.school] <- (bySchool?[v.school] ?? 0) + 1 } else no++
    }
    if (yes <= no) { close(m, "failed"); return }
    m.decider = topSchool(bySchool)                      // most yes votes, "crown" excluded; ties: more provinces
    m.maxSize = m.decider == null ? 1 : min(MAX_SIZE, bySchool[m.decider])
    m.state = "terms"                                    // the window opens on the terms
}

function accept(size) {                                 // from the window
    let m = P().motion
    grant(m.boon, size, m.decider)                       // the boon (2.1 table)
    if (m.decider != null)
        P().pledges.append({ school = m.decider, left = size, boon = m.boon, turn = turnNow() })
    close(m, "passed", size)
}

function pledgeFor(regionId) {                          // called by school_choice before its prompt
    foreach (pl in P().pledges) {
        if (pl.left <= 0) continue
        if (pl.school == "native" && S.nativeFamilies(regionId).len() == 0) continue
        let err = S.choose(regionId, pl.school, true)
        if (err != null) continue
        pl.left--
        letters.send($"sejm:pledge:{regionId}", "great_council", D.PLEDGE_T(regionId, pl.school), D.PLEDGE_B(regionId, pl), {})
        return pl.school
    }
    return null
}
```

`U.rand(seedString)` is the seeded helper the first draft already planned to move into util.nut from the LCG in
`schools.grantSchooling`.

#### Edits in existing modules

| File | Change |
|---|---|
| `school_choice.nut` | in `sync()`: before opening the prompt for `S.queueHead()`, call `require("ss63.sejm").pledgeFor(regionId)` (try/catch); if it returns a school, skip the prompt |
| `map_overlays.nut` | a "Sejm" button at `btnPos(5)`; a `"sejm"` colour mode for the vote map (yes green, no red, pending grey, not voting parchment) |
| `events_panel.nut` | `upcoming`: "The Sejm counts its votes" (kind `council`) while voting; "A motion may be raised" when the cooldown ends |
| `letters_data.nut` | optional: `COUNCIL.commonwealth` -> "the Sejm" |
| `util.nut` | `U.rand(seed)` (moved from schools.nut) |
| `main.nut` | register `ss63.sejm` and `ss63.sejm_window` |

The first draft's edits to `school_boons.shares()` and `schools.costOf()` (standing as share offsets) are no longer
needed: the Sejm never touches the boon/penalty maths.

### 2.3 UI

One window, three faces, opened by the "Sejm" button (map_overlays slot 5). Built like `school_choice.nut`: a
`Watched` revision, an `RtPropUpdate` `sync()` every 30 frames, a `ROBJ_BOX` frame (fill 0xF21A140C, gold border
0xFFE8C66A), `ui_kit.makeTxt` / `makeBtn`.

**1. The catalogue** (no motion pending, cooldown over):

```
+------------------------------------------------------------------------------+
|  THE SEJM OF THE RZECZPOSPOLITA                                       Close  |
|  The Crown may put one motion to the regions. 8 regions will vote.           |
|  Their mood: Prussia 150%  Masovia 90%  Kuyavia 130%  Pomerania 110%  ...    |
|  Expected: about 5 of 8 for (each region's chance = its mood / 2)            |
|------------------------------------------------------------------------------|
|  [ Levy ]            stacks of militia from the school that carries it       |
|  [ War chest ]       5,000 gold per size                                     |
|  [ Builders' grant ] buildings 40% faster, 5 turns per size                  |
|  [ Peace in towns ]  +1 order everywhere, 5 turns per size                   |
|  [ Veterans' muster ] +1 chevron in the largest armies                       |
|  The deciding school sets the size and its price. You may refuse its terms.  |
+------------------------------------------------------------------------------+
```

**2. The vote** (turns +1 and +2): a tally and the vote map (the flat map from map_overlays with the `"sejm"` mode:
yes green, no red, still to vote grey).

```
+------------------------------------------------------------------------------+
|  THE SEJM VOTES: LEVY                      votes counted: 4 of 8 (2 years)   |
|  For 3  Against 1        Britonus 2, Polonus 1 for                           |
|  [ parchment map: Prussia green, Masovia red, Kuyavia green, ... grey ]       |
+------------------------------------------------------------------------------+
```

**3. The terms** (2.1 mockup). The size choice is a radio list from 1 to `maxSize`; Accept / Reject.

- The window never blocks the end turn. Unanswered terms stay open for 2 more turns, then lapse as a rejection (free).
- The "Sejm" button shows a gold dot while terms wait for an answer.

**Letters** (all `urgent`, so the 3-a-turn cap does not swallow them):

| Key | When | Picture | Title (under ~40 characters) |
|---|---|---|---|
| `sejm:raise:<turn>` | motion raised | `great_council` | "A Motion Before the Sejm" |
| `sejm:vote:<turn>` | each half counted | `great_council` | "The Sejm Has Voted: 3 For, 1 Against" |
| `sejm:end:<turn>` | passed / failed | `great_council` | "The Britonus Carry the Levy" / "The Sejm Says No" |
| `sejm:pledge:<region>` | a pledge kept | `great_council` | "Livonia Goes to the Britonus" |

### 2.4 Limits, unknowns, risks

| # | Item | Status | How to settle it |
|---|---|---|---|
| S1 | the public-order key in `Settlement.stats()` and its scale (percent, up to 200) | UNVERIFIED (taint design P14) | dump the keys once; read it next to the settlement scroll |
| S2 | live capability lines with an `event_counter` condition (Builders' grant, Peace in the towns) | UNVERIFIED (taint design P7, chronicle P7) | probe: add, set the counter, end a turn, read cost and order; reload and check the lines are back |
| S3 | `spawnArmy` for the Commonwealth next to its own town (levy) | known: spawn.nut does it for other factions | probe once with the levy list |
| S4 | the school queue order when two regions are conquered the same turn | design | pledges are kept in queue order, one per region |
| S5 | a pledge for a school that can no longer take regions (none left to conquer) | design | it simply stays open; listed in the window |
| S6 | `raiseEvent(isChoice = true)` buttons | not used | daRg buttons only |
| S7 | AI-controlled Commonwealth | handled | no motions |

### 2.5 Test plan (test loop, describe only)

Rules from `ss63-test-loop`: gate every launch on "no M2EX running" in the same command; never truncate
`system.log.txt` while the game runs; `error()` markers; poll every 2-3 s; delete `dev_hooks.nut` afterwards.

1. **Probe run:** S1 (stats keys), S2 (capability line + counter, across a reload), S3 (one levy stack).
2. **Raise from the module API:** `require("ss63.sejm").raise("levy")`; end two turns; check both tally letters, the
   vote map (screenshot) and that the result matches the logged chances and rolls.
3. **Forced chances:** a dev hook sets every p to 1.0, then 0.0: always passes / always fails.
4. **Terms:** accept size 2; check the two stacks, their units (school list), and `pledges`. Then force a region into
   the school queue (`schools` test hook): no prompt, the region gets the pledged school, `left` drops.
5. **Reject:** nothing changes but the history line.
6. **Native pledge:** a region without a native people is skipped and the pledge waits.
7. **Save/reload** mid-vote: the same votes (seeded), the same terms.
8. **Real clicks:** one motion raised and answered with the mouse.

---

## 3. Dark-land attrition (idea 10)

### 3.1 Player-facing design

The dark lands are hostile to the living. An army that ends its turn in the field on land held by the undead, the Hell
Host or the forest hordes loses men: to sickness, to night raids, to the ground itself.

| Holder of the province the army stands in | Loss per turn | Why (lore) |
|---|---|---|
| `undead` | 5% of each unit's current men | the dead lands: bad water, the restless at night |
| `hell` | 8% | the burning land |
| `forest` | 2% | the herds raid the camps; the woods are merely wild |

| Rule | Value |
|---|---|
| Where | the province of the army's tile (`stratMap.tile(x, y).regionId` -> `Region.faction`), so the border is exact and changes as land changes hands |
| When | every turn, at the end of the army's faction's turn, for armies standing where they ended it |
| Floor | a unit never drops below 25% of its full strength from attrition; the general's bodyguard never below 50% |
| Minimum | an affected unit above its floor loses at least 1 man |
| Shelter | inside a settlement or a fort (`inSettlement()`, `inFort()`); a fleet or aboard one. A besieging army is in the field: a siege in the dark lands costs men every turn |
| Hunters | a general with the Hunters' Order reward trait (FEATURES_evil_taint 6.1) halves his stack's losses |
| Exempt | the evil factions themselves (`undead`, `hell`, `forest`), `slave` (the static ambush stacks), and any faction with `isHorde` (revival raises factions as hordes for one turn) |
| AI | NOT affected: player only (user, 2026-11-19; `AI_ATTRITION = false`) |

Scale: at turn 0, 265 of 608 provinces (44%) are held by the dark (forest 162, undead 101, hell 2). The Commonwealth
starts next to forest land only (Gniezno, Palanga, Stettin, Lodz, Plock), so the first contact costs 2% a turn; the
dead lands, at 5%, are far away in the desert realms.

At `unit_size 4` a 20-unit stack loses about 100 men a turn in forest land, 250 in the dead lands and 400 in hell's.
Taking a settlement quickly stops the bleeding: once the Commonwealth holds the province, it is no longer dark land.

**Optional, decision 6:** also count Commonwealth-held provinces at the **Fallen** tier of the evil taint design
(dark faith 50%+) as dark land at half the rate, so a lost faith war is felt by the armies too.

### 3.2 Implementation

#### The attrition pass (`script/ss63/dark_attrition.nut`, CORE)

The first draft's winter pass, with seasons and climates replaced by the holder:

```nut
let U = require("ss63.util")
const FLOOR = 0.25
const GENERAL_FLOOR = 0.5
const AI_ATTRITION = true
const DRY = true                                  // log only until the probe run is signed off
let RATE = { undead = 0.05, hell = 0.08, forest = 0.02 }
let EXEMPT = { slave = true, forest = true, undead = true, hell = true }

function rateAt(x, y) {
    let t = ::stratMap.tile(x, y)
    if (t == null || !t.isLand) return 0.0
    return RATE?[::stratMap.region(t.regionId)?.faction?.name ?? ""] ?? 0.0
}

function busy(a) {                                // the battle guard from bodyguards.nut battlePending
    return a.inBattle || a.battleFinished || (a.battleOutcome ?? 0) != 0
}

function sheltered(a) {
    return a.isNavy || a.transportingNavy != null || a.tileX == null
        || a.inSettlement() != null || a.inFort() != null
}

function cutFor(u, rate) {
    let keep = ((u.general != null ? GENERAL_FLOOR : FLOOR) * u.soldiersMax).tointeger()
    let cur = u.soldiers
    if (cur <= keep) return 0
    local cut = (cur * rate + 0.5).tointeger()
    if (cut < 1) cut = 1
    return cur - cut < keep ? cur - keep : cut
}

function bleed(a, rate) {
    if (require("ss63.hunters")?.isHunter(a.leader?.record) ?? false) rate = rate * 0.5
    local lost = 0
    for (local i = 0; i < a.unitCount; ++i) {
        let u = a.unit(i)
        if (u == null || u.isDead) continue
        let cut = cutFor(u, rate)
        if (cut > 0 && !DRY) u.soldiers = u.soldiers - cut
        lost += cut
    }
    return lost
}

function pass(f) {
    let st = U.saved("darkAttrition", { done = {}, toll = {} })
    let key = $"{::game.campaign().turnNumber}:{f.name}"
    if (key in st.done) return
    st.done[key] <- true                          // trimmed to the last 2 turns elsewhere
    local total = 0
    let report = []
    for (local i = 0; i < f.armyCount; ++i) {
        let a = f.army(i)
        if (a == null || busy(a) || sheltered(a)) continue
        let rate = rateAt(a.tileX, a.tileY)
        if (rate <= 0.0) continue
        let n = bleed(a, rate)
        total += n
        if (n > 0) report.append({ who = a.leader?.record?.displayName ?? "", x = a.tileX, y = a.tileY, n, rate })
    }
    if (f.id == ::game.localFaction()?.id)
        st.toll = { turn = ::game.campaign().turnNumber, total, report }   // letter at the next turn start
    error($"ss63.dark_attrition: {f.name} lost {total} men{DRY ? " (dry run)" : ""}\n")
}

function affected(f) {
    if (f == null || (f.name in EXEMPT) || f.isHorde) return false
    return f.id == ::game.localFaction()?.id || AI_ATTRITION
}

::events.on("FactionTurnEnd", function(e) {
    let f = e?.faction
    if (!U.mapUp() || !affected(f)) return
    try { pass(f) } catch (err) { error($"ss63.dark_attrition: {f?.name} failed: {err}\n") }
})
```

Notes:
- `Faction.army(i)` includes garrisons and fleets ("garrisons included"); `sheltered()` filters them.
- A general's stack inside a city should read `inSettlement() != null` (probe A3). Fallback: the tile holds a
  settlement owned by the army's faction (`Tile.settlement.owner`) and `Army.besiegedSettlement == null`.
- Performance: about 60 armies x 20 units per faction and one tile + region read per army. No map walk.
- No generator, no zone file: the holder is read live, so the dark lands move as the map changes.

#### Turn-start companion (player only)

At the local faction's `FactionTurnStart`:
1. If `st.toll.total > 0`, send the toll letter.
2. On the first turn any Commonwealth army stands in dark land, send a once-only primer letter
   (`letters.send(..., { once = true })`) explaining the rates and shelter.

### 3.3 UI (`script/ss63/dark_attrition_ui.nut`, UI module)

All parts update from one `RtPropUpdate` `sync()` every 30 frames.

**A. Plaque over the selected army** when it stands in the field on dark land. Selected army:
`ui.cardManager().selectedCharacter.bodyguard?.army` (`Character.army` reads null for generals, memory).

```
                    +------------------------------------------------------------+
                    |  THE DARK LANDS          Hetman Jaczemir's army, near Plock  |
                    |  Forest land: 2% a turn.        At turn end: -94 men         |
                    |  Shelter: take a settlement, or raise a fort.                |
                    |  [ Raise a fort (500) ]                                      |
                    +------------------------------------------------------------+
```

The fort button calls `::ui.showFieldConstruction(army)` and shows only when
`army.fieldConstructionTest(0) == ::Enum.FieldConstruction.ok`; otherwise the plaque prints the engine's reason
(`inEnemyTerritory` is the likely one in dark land, which is the point).

**B. Map labels** over exposed player armies: `::mapText.create(null, "-94")`, re-placed every 30 frames, released on
turn change and `unloadCampaign`. At most one per army.

**C. Map view:** no separate mode. The evil taint design's "Taint" mode already paints dark-held land solid by holder;
its legend gains one line: "Armies in the field here lose 5% (dead), 8% (hell), 2% (forest) a turn."

**D. Letters**

| Key | When | Picture | Title |
|---|---|---|---|
| `dark:primer` (once) | first turn a Commonwealth army stands in dark land | `faction_troubled` | "The Dark Lands Take Their Toll" |
| `dark:toll:<turn>` | the turn after losses | `faction_troubled` | "Losses in the Dark Lands" (per army: who, where, how many) |

The toll letter is not `urgent`: the plaque and labels carry the same information.

### 3.4 Limits, unknowns, risks

| # | Item | Status | How to settle it |
|---|---|---|---|
| A1 | writing `Unit.soldiers` at an AI faction's `FactionTurnEnd` | API says it is safe; untested | run 5 rounds with `DRY = false`, then check `reports/` for crash reports |
| A2 | the AI marching into dark land and bleeding | design risk | log per-faction losses per round; `AI_ATTRITION` switch |
| A3 | a general's stack inside a city reads `inSettlement() != null` | UNVERIFIED | probe: log it for an army in Thorn and in the field |
| A4 | early game: the Commonwealth is ringed by forest land | design | 2% only; settlements stop it; decision 4 tunes it |
| A5 | evil factions' own allies (none today) | n/a | the exempt list is by faction name |
| A6 | `Unit.rations` exists, but nothing says it drives losses | not used | probe once that the engine does not already starve stacks |

### 3.5 Test plan (test loop, describe only)

1. **Probe:** A3 and A6; move a Commonwealth general into forest land next to Thorn with `Character.relocate(x, y)`.
2. **Dry run** (`DRY = true`) over 2 turns: each army's log line (tile, holder, rate, shelter reason, projected loss)
   matches: in Thorn 0; in a fort 0; forest field 2%; a test stack in undead land 5%; a Hunter general half.
3. **Live:** `soldiers` before and after an end turn; floors hold; screenshot the toll letter and the plaque.
4. **AI:** 5 rounds; log affected AI armies and losses per faction; no new `reports/report-*.txt`.
5. **Save/reload** across an end turn: no double application (the `done` key).

---

## 4. Shared infrastructure, build order, effort

**Shared:**
- `util.saved` / `onMapReady` / `onMapOpen` for state and lifecycle; `letters.send` with keys.
- `ui_kit` (`px`, `bandLeft`, `makeTxt`, `makeBtn`); the local-player gate.
- `map_overlays` gets the "Sejm" button (slot 5) and the `"sejm"` vote colours.
- `U.rand(seed)` moves into util.nut (from `schools.grantSchooling`).
- The live capability-line helper (add once per process, gated on an event counter, re-added on load) is shared with
  the chronicle verdict moods and the evil taint fallback: write it once in util.nut as `U.liveLine(chainLevelFn,
  capability, value, counter)`.

| Step | Work | Effort |
|---|---|---|
| 0 | combined probe (`dev_hooks.nut`): `stats()` keys, a live capability line + counter across a reload, `inSettlement`, a `soldiers` write, one levy spawn | 0.5 day |
| 1 | `dark_attrition.nut` dry run, then live; letters | 0.5 day |
| 2 | `dark_attrition_ui.nut` (plaque, labels) + the Taint legend line | 0.5-0.75 day |
| 3 | `sejm.nut` + `sejm_data.nut`: vote, terms, boons, pledges, timed boons | 1.25 days |
| 4 | `sejm_window.nut` (catalogue, vote map, terms) + school_choice / map_overlays / events_panel edits | 1 day |
| 5 | tuning runs with the user (rates, boon sizes) | 0.5 day |

Attrition goes first: it is self-contained and touches no tested system. Total: about 4.5 days.

**Later reuse:**
- the Sejm vote (regions x mood) can decide the war council (backlog 71); the royal election (backlog 18) uses its
  own 3-turn vote by school (FEATURES_chronicle_story 5), which can share the window code
- `sejm.history` and the attrition toll can feed the Chronicle (19)

## 5. Decisions for the user

| # | Question | Proposal |
|---|---|---|
| 1 | Make the Sejm canon, and rename `COUNCIL.commonwealth` to "the Sejm"? | yes |
| 2 | The boon catalogue: Levy, War chest, Builders' grant, Peace in the towns, Veterans' muster. Others? | start with these five |
| 3 | Pledges are the only price, or can some schools ask for something else (a tax cap in their lands, gold)? | pledges only at first |
| 4 | Attrition rates: 5% dead lands, 8% hell, 2% forest; floors 25% / 50%? | yes, tune after a playthrough |
| 5 | AI armies affected too? | **decided 2026-11-19: no, player only** |
| 6 | Also bleed in Commonwealth-held provinces whose dark faith is Fallen (50%+), at half rate? | no at first |
| 7 | Forts as shelter in dark land (if the engine lets the player build one there)? | yes |

---

## Appendix A: API checklist

Every engine member this design uses, checked in `api.d.nut`. The daRg names (`ROBJ_*`, `FLOW_*`, `Behaviors.*`,
`Watched`) are the UI framework, used as in `school_choice.nut`, `events_panel.nut` and `map_overlays.nut`.

| Member | Used for |
|---|---|
| `Campaign.turnNumber`, `setEventCounter(name, value)`, `getEventCounter(name)` | calendar, timed boons |
| `Campaign.raiseEvent(...)` (via letters.nut) | letters |
| `::buildings.addCapability(level, chain, type, value, bonus, condition)`, `::buildings.level(building, i)`, `::Enum.BuildingCapability` | timed boons (live, not saved) |
| `Faction.money`, `capital`, `status`, `isHorde`, `armyCount`, `army(i)`, `settlement(i)`, `settlementCount`, `spawnArmy(...)` | boons, attrition, levy |
| `Settlement.stats()` (`publicOrder`), `owner`, `regionId`, `displayName` | the vote |
| `Army.unitCount`, `unit(i)`, `leader`, `faction`, `tileX`, `tileY`, `isNavy`, `transportingNavy`, `inSettlement()`, `inFort()`, `inBattle`, `battleOutcome`, `battleFinished`, `besiegedSettlement`, `fieldConstructionTest(what)` | attrition, plaque |
| `Unit.soldiers` (r/w), `soldiersMax`, `general`, `isDead`, `experience` (r/w) | attrition, Veterans' muster |
| `Character.record`, `bodyguard`, `exactX`, `exactY`, `relocate(x, y)` (tests) | UI, tests |
| `Tile.isLand`, `regionId`, `settlement` | attrition |
| `Region.name`, `faction`, `settlement` | attrition, the vote |
| `::stratMap.tile`, `region`, `findRegion` | lookups |
| `::game.campaign`, `localFaction` | gates |
| `::ui.cardManager().selectedCharacter`, `::ui.showFieldConstruction(army)` | plaque |
| `ui.hud.screen()` | gates |
| `::mapText.create`, `setColour`, `setCoords`, `setSize`, `show`, `release` | map labels |
| events `FactionTurnStart`, `FactionTurnEnd`, `campaignMapLoaded`, `campaignTick`, `unloadCampaign` | hooks |
