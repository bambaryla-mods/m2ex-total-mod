# Army features: regiment honours, volunteer terms

Status: **BUILT 2026-11-19** (honours + volunteer terms + Army window + unit-card strip), tested in game with the scripted test `script/dev/army_test_hooks.nut`. Not built: the rack badges (`army_badges.nut`), the optional battle-time attack bonus (P10). Not yet seen: an honour from a REAL battle (the ledger needs a battle the user fights; probes P1/P2 open). Probe results: P5 a 55-character honoured name wraps onto 2 lines on the unit card (fine, MAX_NAME 64); P5b quotes in `Unit.name` show correctly (save/reload not checked); P11 `runConsoleCommand("add_population", "Thorn 500")` works (reply empty, population +500). Files: `ss63/battle_ledger.nut`, `honours.nut`, `volunteers.nut`, `army_panel.nut`, `army_strips.nut`, `city_genitive_data.nut` (hand-written, 29 towns), `volunteer_data.nut` (`_session_tools/gen_volunteer_data.py`); edits in util (battlePending, whenSafe, hash), unit_names (Hufiec kind, honoured company names), unit_upgrade (onRetyped), map_overlays (exports btnPos), main.nut. The strip sits RIGHT of the unit card (the card fills the top-left, so there is no room above it). Design date: 2026-11-19. Backlog ids 1 and 12 (memory `ss63-feature-backlog`). Idea 13 (wounded generals) was dropped on 2026-11-19. Commonwealth (the player) only; AI factions are untouched.

Based on: M2EX docs (`api.d.nut` + `squirrel/*.md`, generated 2026-11-15), `script/main.nut`, `script/ss63/` (util, ui_kit, unit_names, bodyguards, unit_upgrade, dead_guard, cw_generals, merc_pools, merc_pool_data, school_pools, letters, letters_world, chronicle, battlefield_dead, necromancy, ship_guard, spawn, labels, city_names, polish_decl), the base HD UI (`<game>/script/ui/rack.nut`, `art.nut`, `campaign_hud.nut`), `data/export_descr_character_traits.txt`, `data/export_descr_ancillaries.txt`, `docs/TECHNICAL_NOTES.md`, `docs/DYNAMIC_EVENTS_PROPOSAL.md`, and the project memory.

Tags used on every engine claim:

- **[ok]**: the name and its behaviour are in the M2EX docs, and/or an SS6.3 module already uses it (file cited).
- **[probe Pn]**: the call exists, but how it behaves in this use is unknown. Probe Pn (section 5) decides.
- **[missing]**: there is no API for it. The workaround is given next to it.

---

## 0. The set at a glance

| # | Idea | What the player sees | Engine core | Feasibility | Main risk |
|---|---|---|---|---|---|
| 1 | Regiment honours | After a hard win, the 1-3 regiments that did the most get "spod Grodna" in their name, +1 chevron and a chevron floor. There is an honours roll. | battle record at PostBattle, `Unit.name`, `Unit.experience` | **High** | Per-unit battle stats at PostBattle are unproven (a fallback exists) |
| 12 | Volunteer terms | The 7 barracks "Volunteer ..." units (renamed from "Mercenary ...") are named `1. Hufiec "Gdańsk"` after the town that raised them. Once the realm has a school, after 4 turns they ask to go home: pay 50% of their cost, hold them by force (30-60% desert), or let them go (their men join their home town's population) | sweep by unit type, `Faction.money`, `Unit.soldiers`, `Unit.kill`, `Settlement.population`, unit_names | **High** | none beyond the shared kill guard (1.4) |

Both are "lasting consequences of war", the kind of feature the user has picked from every batch. They share one way of keying units (1.3) and one UI host (1.5); honours also owns the battle record (1.2):

- An honoured volunteer company carries its honour in its name: `3. Hufiec "Gdańsk" spod Grodna`.
- Every honour is data that the later Chronicle (19) and Realm portrait (98) can use.

---

## 1. Shared infrastructure

### 1.1 Engine facts the two features stand on

| Fact | Status |
|---|---|
| `PostBattle` fires for every battle, including AI-vs-AI autoresolves, and sometimes twice. `util.onBattleEnd(name, fn(b))` hands each battle out once. | [ok] util.nut, tested 2026-11-15 |
| `battle.recent()` is readable at PostBattle and with the prebattle panel up. `b.side(s).result` and `b.side(s).armySlot(a).army` read fine at PostBattle. `battle.sideStrength(i)` gives `{deployed, remaining, enemyDeployed, enemyRemaining}`. | [ok] necromancy.nut, battlefield_dead.nut |
| Per-unit battle records exist: `BattleSide.armyStats(a)` -> `BattleArmy.unitStats(k)` -> `BattleUnit {soldiersStart, soldiersEnd, soldiersKilled, soldiersLost, soldiersRouted, hasRouted, experienceGained, isGeneralUnit, unit}`. `BattleArmy {general, generalHpRatioLost, battleOdds, initialStrength}`. All are tagged "Battle only", and a BattleUnit "dies with the unit". | names [ok]; readable at PostBattle and after autoresolve: [probe P1] |
| `Unit.battleStats()` returns `{soldiersStart, killed, prisoners}` in battle, and zeros outside one. | [ok] doc |
| letters_world.recordBattleContact does not trust a battle's side lists unless the battle tile is near the player (2026-11-18). | [ok] letters_world.nut. **Every consumer below checks that a CW army really stood there.** |
| **Per-unit campaign stats do not exist.** A `UnitType` write changes every unit of that type and is not saved. | [missing] -> use the per-unit, engine-saved levers: `Unit.experience` (0-9), `armourLevel` / `weaponLevel` (raise-only), `name` [ok] |
| Per-unit battle writes: `Unit.attackInBattle`, `armourInBattle`, `chargeBonus` (battle only). `Unit.morale` can only be locked, not raised. | names [ok]; does a write hold: [probe P10] |
| `Unit.exp` does not exist. The field is `Unit.experience`, and `Unit.setParams(experience, armourLevel, weaponLevel)` sets all three. | [ok] api.d.nut |
| Deaths: the `characterDied(ch)` hook gives a reference that is live inside the handler and dead after it. The bodyguard is already detached by then. **No call cancels a death.** | [ok] doc + dead_guard.nut; cancel [missing] |
| Volunteer terms key on unit **type** (the 7 "Volunteer ..." barracks units, 3.1), not on `Unit.isMercenary` or the `mercenary_unit` attribute (316 EDU units carry it). `UnitTrained` (CW) already drives unit_names. | [ok] unit_names.nut, EDB |
| `raiseEvent(..., isChoice = true)` Accept/Decline is "unreliable in this M2EX build" (DYNAMIC_EVENTS_PROPOSAL.md). `ui.events.accept` failed on the bride offer (memory). | **Decisions go through our own daRg windows, never through choice letters.** |
| Removing a unit while a battle is pending crashed the game: fatal `unit.cpp(1194)` "removing a unit before battle end". It came from `Character::bodyguardSwap` deleting the old bodyguard with the prebattle scroll up (bodyguards.nut, 2026-11-15); `Unit.kill` is expected to hit the same assert. | [ok]. Every kill, split, swap or create below goes through the guard in 1.4. |
| `Faction.spawnArmy` for the rebel (slave) faction crashes the engine. Spawn under another faction, then set `army.faction`. | [ok] evil_marches.nut, spawn.nut |

### 1.2 `battle_ledger.nut` (new CORE module)

This module turns each finished battle into one plain table, so honours (and later the Chronicle and Realm portrait) do not each parse the battle. It registers ONE `U.onBattleEnd` job, and the consumers subscribe with `L.onBattle(name, fn(rec))`. That gives them a fixed order.

**Captures:**

1. **Before the battle.** On `PreBattlePanelOpen` (player battles, autoresolve included), call `unit_names.sweep()` first so every CW unit has its key. Then, for each CW army in `battle.recent()`, record unit key -> `{men = u.soldiers, xp = u.experience, type}`. `PreBattleWithdrawal` drops the snapshot.
2. **During a battle that is fought out.**
   - Every 60 ticks of `battleTick`, and again on `BattleFinished`, copy the CW rows of `battle.current().side(s).armyStats(a).unitStats(k)`. These are certainly readable in battle.
   - Also copy `u.battleStats()` and the routing bit `u.battleStatus & Enum.BattleStatus.routing`.
   - Copy the CW generals' `BattleArmy.generalHpRatioLost`.
   - Whether `BattleFinished` still sees live objects is [probe P2]. The throttled `battleTick` copy covers it if not.
3. **After the battle (PostBattle).** Build the record:

```
rec = {
  key, turn, year, x = b.strategyX, y = b.strategyY,
  kind = b.conflictType,            // 0 ambush ok, 1 ambush failed, 2 open, 3 siege, 4 sally, 5 naval, 6 withdrawal, 7 meet
  auto = b.wasAutoResolved,
  place = { internal, shown, gen }, // siege/sally: b.residence()?.settlement; else the nearest settlement
  enemies = [faction names],
  cw = { side, result, success, D, R, E, ER, odds = E / D, cost = (D - R) / D,
         armies = [ { army, destroyed, general = label|null, hpLost, battleOdds,
                      bodyguard = { type, xp, wl, al, men, name },
                      units = [ { unit, key, start, end, killed, lost, routed, xpGained, source } ] } ] }
}
```

**Unit rows** come from the first source that works, recorded in `source`:

1. BattleUnit at PostBattle [probe P1].
2. The in-battle copy (fought battles only).
3. Snapshot versus now: men lost and chevrons gained are known, kills and routing are not.

**Guards:**

- The record is dropped unless a CW army from the snapshot or record stands within 2 tiles (Chebyshev, `army.tileX/tileY`) of `(x, y)`, or a snapshotted unit's men changed.
- It is de-duplicated on a key without the turn number (tile plus the four side strengths), kept in `::persistent.ledger.seen` (the last 32). util's own key includes the turn, and a stale `recent()` record replayed in a later turn would pass that one.

**Nearest settlement.** For kinds 3 and 4, use the residence. Otherwise use the smallest Chebyshev distance over `campaign.settlement(i)`; that is about 600 settlements, once per battle. The shown name is `city_names.baseOf(s)` [ok], which is Polish while the Commonwealth holds the town.

**State:** the snapshot and the in-battle copies are module-level and cleared on `unloadCampaign` (the VM outlives a campaign; memory gotcha). `::persistent.ledger = { seen = [] }`.

**Exports:** `onBattle`, `unitKey(u)`, `findUnit(key)`, `generalsOf(rec)`.

### 1.3 Unit keys

- unit_names.nut gives every CW unit a unique name, such as "3. Brygada Toruńska". The number per kind is never handed out twice (`persistent.unitNames.next`), and the engine saves `Unit.name` [ok] (memory ss63-unit-names). **Key = the name's stem**, i.e. the name without an honours suffix.
- Bodyguards are renamed on every sweep from the general's name ("Kompania Jana Zamoyskiego"), and cw_generals renames generals when they are schooled. **Their key is `"bg:" + labels.ensureLabel(general.record)`** [ok] labels.nut.
- `Unit.id` is documented as a "stable id", but nothing says it survives save/load. Use it only as a cache within a session.
- Lookup: scan `f.army(i).unit(j)` for the CW, a few hundred units once per turn. unit_names.sweep already does the same scan.

### 1.4 Battle-pending guard (util.nut)

Move `battlePending` out of bodyguards.nut into util as `U.battlePending(army)`. It is true when any of these holds:

- the PreBattlePanelOpen flag is set (cleared on PostBattle, PreBattleWithdrawal and FactionTurnStart);
- `battle.current() != null`;
- `army.inBattle`;
- `army.battleOutcome != 0`;
- `army.battleFinished`.

Every `Unit.kill`, `Faction.splitArmy`, `Character.swapBodyguard`, `Army.createUnit`, rename or chevron write below waits on it. Writes are queued and applied on the first `campaignTick` that passes, as dead_guard already does.

### 1.5 UI host

There are three UI modules in `UI_MODULES`, so each can fail on its own. They are built like bodyguards.nut:

- a `Behaviors.RtPropUpdate` `sync` that returns `{}`, plus `Watched` state;
- components rebuilt only on change;
- image, pos and size set in the description, never through RtPropUpdate (the HD UI rule, memory hd-ui-rack-fix).

| Module | What it draws |
|---|---|
| `army_panel.nut` | An "Army" launcher in map_overlays' button stack at **slot 5** (map_overlays uses 0-3 with the same `btnPos` formula, BTN 86x24; on ultrawide it sits left of the bottom-left panel). It opens a window top-left at (8, 8), like bodyguards and unit_upgrade, with the tabs **Honours / Volunteers**. |
| `army_strips.nut` | Info strips stuck to native scrolls: the unit info scroll (honours, volunteer term). |
| `army_badges.nut` | Small badges on the HD rack cards. They have no behaviour, so clicks pass through. They hide while `cardManager().cardDragging` [ok]. |

**Anchors:**

| Anchor | Element / API | Status |
|---|---|---|
| unit info scroll | `unit_info_scroll`, `disband_unit_button`; `ui.unitScroll().unit` / `.unitType` (a type in a recruitment list) | [ok] unit_upgrade.nut, doc |
| post-battle results | `post_battle_scroll` | [probe P8]: exe string |
| HD rack cards | `<game>/script/ui/art.nut`, `campaign.rack {x 10, y 44, w 63, h 84}`: 20 per row, two rows, inside the 1280-wide middle panel (h 213) centred in the 1920 band | [ok] file. It is coupled to M2EX's HD UI, and an M2EX update can move it. |
| HD rack cards (API) | `ui.cardManager().unitCardRectFor(unit)` (physical px) | [probe P8]: may report the hidden native card instead |

Rack math, if `unitCardRectFor` does not match:

- Card `i` is counted in `rackUnit(i)` order, skipping nulls exactly as rack.nut does.
- `x = bandLeft + px(320 + 10 + (i % 20) * 63)` and `y = sh(100) - px(213) + px(44 + (i / 20) * 84)`; the size is `px(63) x px(84)`.
- Draw only while `ui.hud.campaignTab()` is 0 or 3 (rack.nut hides the rack on tabs 1 and 2).

### 1.6 Letters

Everything is announced through `require("ss63.letters").send(key, picture, title, body, opts)` [ok]. The wording goes in letters_data.nut, the same as all letters.

- There are at most 3 letters per turn (`MAX_PER_TURN`). So each feature sends **one aggregated letter** per battle or per turn.
- Titles must stay under about 40 characters; the engine truncates them (memory).
- Use pictures that are already installed:

| Letter | Picture |
|---|---|
| honours | `battle_of_crecy` |
| volunteers | `landsknechts` |

### 1.7 Data edits and load order

- **No EDCT, EDU or EDB edits.** The only new data file is the generated `script/ss63/volunteer_data.nut` (3.1). The display-name rename in `export_units.txt` is already done (3.1).
- **main.nut `CORE_MODULES`:**
  - `battle_ledger` after `unit_names` and `city_names`, which it calls;
  - `honours` after `battle_ledger`;
  - `volunteers` after `unit_names` (it needs the `Hufiec` name as its key) and after `schools`.
- **`UI_MODULES`:** add `army_panel`, `army_strips` and `army_badges`.

---

## 2. Regiment honours (idea 1)

### 2.1 Player-facing design

- After a **hard victory** (2.2), the 1-3 regiments that did the most (2.3) earn a battle honour named after the nearest settlement. In a siege it is the besieged town.
- The **first** honour goes into the name, Polish style: **"3. Brygada Toruńska spod Grodna"** ("from near Grodno", as in "szwoleżerowie spod Somosierry"). Later honours go only into the roll, which keeps the names short.
- **Bonus.** Only the first three honours count. Each one gives **+1 chevron at once**, and the regiment's chevrons **never fall below its honour count**. Retraining and merging can average chevrons down; an honoured regiment keeps its core. The bonus is small, permanent, saved by the engine and visible on the card, and it also works in autoresolve.
- **Companies.** A general's company carries its honours with the general (key `bg:label`). If he dies, they pass to the unit dead_guard leaves behind.
- **Volunteer companies** can earn honours too: `3. Hufiec "Gdańsk" spod Grodna`.
- **Announcement:** one letter per battle, "Honours of Grodno", listing the regiments. The unit card shows the roll, and the rack card gets a laurel badge with the count.
- **Optional Phase 2**, only if P10 passes: in battles that are fought out (not autoresolve), +1 attack per honour, at most +2.

### 2.2 "Hard battle": the measurable definition

Everything comes from the CW side of the ledger record.

| Term | Source |
|---|---|
| win | `BattleSide.result == 2` [ok] |
| D, R, E, ER | `battle.sideStrength(cwSide)` deployed / remaining / enemyDeployed / enemyRemaining [ok] |
| odds | `E / D`, enemy men per own man |
| cost | `(D - R) / D`, the share of own men lost |
| close | `BattleSide.success == 0` (`Enum.BattleSuccess.close`) [ok] |
| kind | `Battle.conflictType`; 5 (naval) and 6 (withdrawal) are excluded |

```
HARD   = win and kind != 5 and kind != 6 and odds >= 0.6
         and (odds >= 1.25 or cost >= 0.25 or close)
HEROIC = HARD and (odds >= 2.0 or (odds >= 1.0 and cost >= 0.40))
```

These are ratios, so the user's Massive unit size does not skew them. All the numbers are constants at the top of honours.nut, and P1 logs the real values of the first battles for tuning. `BattleArmy.battleOdds` is logged next to `E/D`: the EDCT uses `BattleOdds < 0.6` for its outnumbered-win trigger (Disciplinarian, around line 20420), but what the field means is not documented, so it is not used until P1 shows it matches.

| Battle | odds | cost | Result |
|---|---|---|---|
| 1200 CW vs 1900 | 1.58 | any | hard |
| 2000 vs 1400, lost 600 | 0.70 | 0.30 | hard |
| 1500 vs 1500, lost 20%, "clear" win | 1.00 | 0.20 | not hard |
| 2000 vs 900 | 0.45 | any | never hard (mopping up) |
| 900 vs 2000, lost 45% | 2.22 | 0.45 | heroic |

### 2.3 Who earns it

Candidates are the CW units on the winning side that are still alive (`unit.valid`, `soldiers > 0`) and did not rout.

```
k = killed / start          b = lost / start
eligible = not routed and (k >= 0.5 or b >= 0.35 or xpGained >= 2)
score    = k + 0.75 * b + (bodyguard ? 0.25 : 0)
top 2 by score (HEROIC: top 3); one honour per unit per battle
```

- **Fallback rows** (source 3: an autoresolve if P1 fails, so no kill counts): `eligible = xpGained >= 1 or b >= 0.35`, `score = xpGained + b`.
- A regiment that was wiped out in that battle is written into the roll as **fallen**, with no bonus.

### 2.4 The honour: name and bonus

**Suffix.** "spod" + genitive, from a new generated table `script/ss63/city_genitive_data.nut`.

- It is generated by `_session_tools/gen_city_genitive.py` from the roughly 280 values of `realm_data.polishNames`, using rules plus an OVERRIDES dict and a review file, like region_genitive.nut.
- Examples: Toruń -> Torunia, Kraków -> Krakowa, Warszawa -> Warszawy, Wilno -> Wilna, Lwów -> Lwowa, Królewiec -> Królewca, Suwałki -> Suwałk, Brześć -> Brześcia.
- A town with no entry (one held by a foreigner shows its original name) falls back to `" (Kalisz)"`. ASCII brackets are used because the Polish quote marks „ ” may not be in the game fonts (unverified; the fonts do have the Polish letters, memory).
- A constant `STYLE = "spod" | "of"` switches to English ("... of Grodno").

**Length.** "67. Chorągiew Króla Andrzeja Sapiehy spod Częstochowy" is 53 characters. Where the card tooltip or the unit scroll cuts names off is not known [probe P5]. `MAX_NAME` comes from P5: when the suffix would push a name past it, the name stays as it is and the honour lives only in the roll.

**Chevrons.** Each of the first three honours sets `u.experience = min(9, xp + 1)`, and `floor = min(3, honour count)`. At every CW `FactionTurnStart`, `if (u.experience < floor) u.experience = floor` [ok: `Unit.experience` read/write, "written down to every soldier ... the only way it sticks"].

Armour and weapon levels are not used. They only go up, they are capped by the type's tiers (`UnitType.armourTierCount()`), and they do nothing for unarmoured units or weapons without upgrades.

### 2.5 Engine implementation

State, `::persistent.honours`. Never a field named `base`: it is a Quirrel keyword and it broke the Realms system on 2026-11-10.

```
units = {
  "<key>" = { stem = "3. Brygada Toruńska", type = "Luchniki", floor = 2,
              gone = null,                       // or { turn, how = "fell" | "disbanded" | "merged" }
              roll = [ { turn = 12, year = 2149, place = "Hrodna", shown = "Grodno", gen = "Grodna",
                         enemy = "venice", odds = 1.8, cost = 0.31, heroic = false } ] }
}
queue = []   // awards waiting for a safe tick (1.4)
```

Hooks:

| Hook | Does |
|---|---|
| `L.onBattle("honours", fn)` | queues the awards |
| `campaignTick` | drains the queue when `!U.battlePending(army)` |
| `FactionTurnStart` (CW) | re-applies the chevron floors and re-asserts the decorated names |
| `characterDied` | re-keys `bg:label` to the company's stem (dead_guard keeps the name) |
| `UnitDisbanded` | marks the entry gone. The payload is unverified, so units also count as gone when absent for 2 turn sweeps. |

```
let U = require("ss63.util")
let L = require("ss63.battle_ledger")
let { min } = require("math")
const MAX_FLOOR = 3
function S() { return U.saved("honours", { units = {}, queue = [] }) }

function hardness(cw, kind) {          // null, or { heroic }
    if (cw.result != 2 || kind == 5 || kind == 6 || cw.odds < 0.6) return null
    if (!(cw.odds >= 1.25 || cw.cost >= 0.25 || cw.success == 0)) return null
    return { heroic = cw.odds >= 2.0 || (cw.odds >= 1.0 && cw.cost >= 0.40) }
}

L.onBattle("honours", function(rec) {
    let h = rec.cw == null ? null : hardness(rec.cw, rec.kind)
    if (h == null) return
    let picks = pick(rec.cw.armies, h.heroic ? 3 : 2)  // 2.3, rows with routed / dead units skipped
    foreach (p in picks)
        S().queue.append({ key = p.key, rec = summary(rec, h) })
})

function award(u, key, s) {           // runs on a safe tick, with u = L.findUnit(key)
    let st = S().units
    if (!(key in st))
        st[key] <- { stem = stemOf(u.name), type = u.type?.name, floor = 0, gone = null, roll = [] }
    let e = st[key]
    e.roll.append(s)
    if (e.floor < MAX_FLOOR) {
        e.floor++
        u.experience = min(9, (u.experience ?? 0) + 1)
    }
    if (e.roll.len() == 1 && u.general == null)  // a bodyguard's name is unit_names' job, see 2.6
        u.name = decorate(e)
}
```

### 2.6 Interaction with existing modules

| Module | Interaction |
|---|---|
| unit_names.nut | It rewrites a bodyguard's name on every sweep (`want = bodyguardName(unit)`), which would wipe the suffix. `bodyguardName` must return `honours.decorate("bg:" + label, plain)`. Named regular units are never renamed, so their decorated names stick. |
| unit_upgrade.nut | Retyping keeps the name, but the upgrade's XP cost (-2) would be undone by the floor. `upgrade()` calls `honours.onRetyped(key, newXp)`, which lowers the stored floor to the new XP. |
| bodyguards.nut | `swapBodyguard` carries the name over. No change needed. |
| dead_guard.nut | The rebuilt company keeps the full name, and honours re-keys `bg:label` to the stem. |
| volunteers | Shares the unit key (1.3); nothing else (section 3). |
| letters | One letter per battle, key `honours:<ledger key>`. |
| (future) Chronicle 19 / Realm portrait 98 | The roll is their "best regiment" data. |

### 2.7 UI

Honours tab of the Army window. Names are shown in ASCII here; the game keeps the diacritics.

```
+- Army ----------------------------------------------------------- [ Close ] -+
| [ Honours ]   Volunteers (2)                                                  |
+------------------------------------------------------------------------------+
| Regiment                               Honours                       Floor    |
| 3. Brygada Torunska spod Grodna        Grodno 2149  1:1.8  -31%      II       |
|                                        Wilno  2153  1:1.3  -26%               |
| Kompania Jana Zamoyskiego spod Lwowa   Lwow   2151  1:2.1  -40%  H   I        |
| 12. Pulk Mazowiecki          (fell)    Krakow 2147  1:1.4  -55%               |
+------------------------------------------------------------------------------+
| 3 regiments, 4 honours.  H = heroic.  Click a row: select that regiment's army |
+------------------------------------------------------------------------------+
```

The row click uses `army.leader?.select()` [ok]: `Character.select` works on the player's own characters.

Strip under the native unit info scroll. It is placed below the scroll's rect (`ui.element("unit_info_scroll")`), or above it when it would overlap the HD middle panel, which is `px(213)` tall:

```
+-------------------------------------------+ [Up]   <- unit_upgrade's button
| (native unit info scroll)                 |
|                      [zoom] [disband]     |
+-------------------------------------------+
| HONOURS  Grodno 2149 (1:1.8)  Wilno 2153  |   <- army_strips
| chevrons never below II                   |
+-------------------------------------------+
```

Rack badge: a laurel or Roman numeral in the card's bottom-right corner, `px(14)`, drawn with a box and text so no new art is needed.

### 2.8 Limits, unknowns, risks

| Item | Status | Handling / test |
|---|---|---|
| Per-unit kills and routing at PostBattle | [probe P1] | Fallback order: in-battle copy, then snapshot. Autoresolves may only get the fallback picks. |
| `BattleFinished` timing | [probe P2] | the throttled battleTick copy |
| Stale `battle.recent()` | known risk (letters_world) | position check plus a key without the turn (1.2) |
| How long a name can be | [probe P5] | `MAX_NAME`; the honour stays in the roll |
| The suffix survives a bodyguard sweep | needs the unit_names edit | test: award to a company, run `sweep()`, read the name |
| Battle-time attack bonus | [probe P10] | optional, Phase 2 |
| Floor versus retraining | design | the floor only re-applies at turn start, so a retrained unit is fixed by next turn |
| Many honours flood the letters | design | one letter per battle, at most 3 regiments |

---

## 3. Volunteer terms (idea 12, was "mercenary contracts")

Revised twice on 2026-11-19 (user):
1. The terms follow the Commonwealth's own barracks companies, not hired merc-pool units (`Unit.isMercenary`).
2. They are **volunteers**, not mercenaries. When their term runs out they do not ask for gold, they ask to **go home**. The player can pay them to stay, force them to stay (part of the company deserts), or let them go (their men go back to the town that raised them).

The idea number stays 12; the module is `volunteers.nut`.

### 3.1 Which units are volunteers

These are the 7 Commonwealth units in `building barracks` that used to be named "Mercenary ..." (EDB lines 2004-2010 and the same block at 2221-2227, 2579-2585 and so on, 12 entries each). All of them `requires factions { commonwealth, }`, and none is gated by a hidden resource. EDU ownership is `commonwealth` (plus `slave` for four of them).

| EDU type | Shown as (since 2026-11-19) | Class | Extra requirement |
|---|---|---|---|
| `bord spe` | Volunteer Spearmen | infantry spearmen | `region_religion polish 50` |
| `carlsson inf` | Volunteer Infantry | infantry light | `region_religion polish 50` |
| `Crusader Sergeants` | Volunteer Watchmen | infantry spearmen | `region_religion polish 50` |
| `LuchnikiC` | Volunteer Archers | infantry missile | `region_religion polish 50` |
| `carlsson cav` | Volunteer Cavalry | cavalry light | none |
| `Wolosi` | Volunteer Horse Archers | cavalry missile | none |
| `Merc Cuirassiers` | Volunteer Reiters | cavalry missile (guns) | none |

**The rename is done** (2026-11-19, `_session_tools/volunteer_rename.py`; backup `data/_backup_volunteer_text_2026-11-19/`). In `data/text/export_units.txt` the 7 display names now read "Volunteer ...". Their descriptions now describe town volunteers who serve a term, instead of sell-swords. The unit-specific middle paragraph is kept. The key `Crusader_Sergeants` appears twice in that file (lines 76 and 2151); both copies were changed. EDU type names are untouched, so the EDB, `recruit_groups.nut` and saves keep working.

Left out: the merc ships (`merc galley`, `merc cog`) and every merc-pool unit. The `mercenary_unit` EDU attribute cannot pick the set (316 units carry it), and `Unit.isMercenary` is not used.

`script/ss63/volunteer_data.nut` lists the 7 types: `{ types = { "bord spe" = "Volunteer Spearmen", ... } }`. It is written by `_session_tools/gen_volunteer_data.py`, which picks every Commonwealth-recruitable unit whose display name starts with "Volunteer ". Re-run it after any EDU, EDB or text change that adds or removes one.

### 3.2 Names: `1. Hufiec "Gdańsk"`

A volunteer company gets a name kind of its own, so it never reads like a regiment of the line:

```
{n}. Hufiec "{city}"          1. Hufiec "Gdańsk"   7. Hufiec "Toruń"   12. Hufiec "Wilno"
```

- **{city}** is the settlement the company was raised in, under its shown name: `city_names.baseOf(s)` [ok], which is the Polish name while the Commonwealth holds the town. It is the plain nominative in quotes, so no declension is needed.
- That town is also where the men go home to (3.3). It is stored as the settlement's internal name in the company's record, not read back from the unit name.
- A company found unnamed outside a settlement (a starting army, a save) takes its province's settlement instead (`stratMap.region(army.regionId).settlement`). With no province either, it falls back to "Ochotniczy" like the other kinds, and its home is the capital.
- **{n}** is a counter of its own (`persistent.unitNames.next.volunteer`) and is never handed out twice.
- Straight quotes `"` are used. Polish „ ” may be missing from the campaign font; probe P5b checks the straight ones.

**Change in unit_names.nut:**

- `kindOf(t)` checks `volunteer_data.types` **first**, before the category checks, and returns `"volunteer"`.
- `NOUNS.volunteer = "Hufiec"`.
- `secondWord("volunteer", place)` returns `"\"" + shownCity + "\""`.
- The header comment gets a sixth line: `volunteer   1. Hufiec "Gdańsk"   {n} Hufiec "{city raised in}"`.

Units that already carry another name keep it; old saves do not matter (memory ss63-saves-dont-matter). **Honours** decorate the stem as for any regiment: `3. Hufiec "Gdańsk" spod Grodna`. The stem is the company's key (1.3).

### 3.3 Player-facing design

**Only once there is a school.** Nothing happens until the Commonwealth has at least one established school province: `schools.stats().done` summed over the schools is 1 or more. Before that, the player is still sorting out the realm, and the prompt would only be noise. On the first turn the condition holds, every volunteer company already in service starts its term.

**The term.** A company serves **TERM = 4 turns** (4 years: `timescale 1.00` in descr_strat), counted from the turn it was raised, or from the first school turn for older companies.

**They want to go home.** When the term runs out, at the start of the CW turn, the company asks to be sent home. The letter: *"The men of 3. Hufiec "Gdańsk" have served their four years. Their harvests are waiting and their wives are writing. They ask leave to go home."* The player has until the **next CW turn** to choose one of three answers:

| Answer | Effect |
|---|---|
| **Pay them to stay** | costs **50% of the unit's recruitment cost** (`UnitType.recruitCost` [ok]); the company serves another 4 turns |
| **Hold them by force** | free, but **30-60% of the company's current men desert** (random, rolled once); the rest serve another 4 turns. The deserters are lost, they do not reach home |
| **Let them go** | the unit is disbanded and its **men are added to the population of the town they came from** (the engine's own `add_population <settlement> <n>` console verb through `::game.runConsoleCommand` [ok], so a 240-man company gives +240). If the Commonwealth no longer holds that town, they settle in the nearest Commonwealth town instead |

- **No answer** by the deadline counts as **Let them go**.
- A company cannot be sent home early: the question only comes when its term ends.
- The player may still **disband** a company with the native button at any time. That is an ordinary disband: the engine does what it always does, the term simply ends, and the town gets nothing from us. This also holds while the company is asking to go home.
- A company that is **at sea** (`army.transportingNavy != null`) or that has a **battle pending** waits until it is ashore and clear, then goes.
- If paying is not affordable (`f.money` is below the cost), that button is greyed out.
- Holding a company by force never takes it below 1 man.

### 3.4 Engine implementation

State, `::persistent.volunteers`:

```
v = { started = false,                  // the first school exists: terms are running
      c = { "<key>" = { type, home, raised, ends, state = "serving" | "asking", deadline = 0, missing = 0 } },
      gone = [] }                       // [name, home, men] of companies sent home, for the next letter
```

**Finding companies.** No hire event is involved.

1. `UnitTrained` (CW) already triggers a unit_names sweep a few ticks later. volunteers.nut runs its own sweep right after that one, so a new company already has its `Hufiec` name and therefore its key.
2. The same sweep runs at every CW `FactionTurnStart` and once per campaign (`U.onMapReady`).
3. Every CW unit whose `unit.type.name` is in `volunteer_data.types` and whose key is not yet in `c` is registered. `home` is the settlement it stands in, else its province's settlement, else the capital. `raised = turn`.
4. A record whose unit is missing for 2 sweeps is dropped: it died, was merged or was disbanded. **Disbanding gets no special logic**: no `UnitDisbanded` handler, no population gift, no letter. The engine's own disband runs as it always does, and the record goes the same way as a company that fell in battle.
5. A unit retyped by unit_upgrade into a type outside the set drops its record at the next sweep.

**Turn start (CW), `age()`:**

```nut
::events.on("FactionTurnStart", function(e) {
    if (e?.faction?.name != FACTION) return
    try {
        sweep()
        let v = P()
        if (!v.started) {
            if (schoolCount() == 0) return                 // no school yet: stay quiet
            v.started = true
            foreach (_k, ct in v.c) ct.ends = turn() + TERM // everyone already serving starts now
        }
        age()
    } catch (err) { error($"ss63 volunteers: turn start failed: {err}\n") }
})

function schoolCount() {
    local n = 0
    foreach (_id, k in require("ss63.schools").stats().done) n += k
    return n
}

function age() {
    foreach (key, ct in P().c) {
        if (ct.state == "serving" && ct.ends <= turn()) {
            ct.state = "asking"; ct.deadline = turn() + 1
            asked.append(key)                              // one aggregated letter this turn
        }
        else if (ct.state == "asking" && ct.deadline <= turn())
            sendHome(key, ct)                              // no answer = let them go
    }
}
```

**The three answers** (each one goes through the 1.4 battle-pending guard):

```nut
function pay(key) {
    let ct = P().c[key], u = L.findUnit(key), f = cwFaction()
    if (u == null) return drop(key)                             // disbanded or dead since it asked: nothing to pay
    let cost = (u.type.recruitCost * PAY_SHARE).tointeger()     // PAY_SHARE = 0.5
    if (f.money < cost) return "the treasury cannot pay"
    f.money -= cost
    ct.state = "serving"; ct.ends = turn() + TERM
}

function force(key) {
    let ct = P().c[key], u = L.findUnit(key)
    if (u == null) return drop(key)
    let share = FORCE_MIN + U.rnd(FORCE_SPAN + 1) / 100.0       // 0.30 .. 0.60
    let lose = min(u.soldiers - 1, (u.soldiers * share + 0.5).tointeger())
    U.queueWrite(@() u.soldiers = u.soldiers - lose)            // "shrinking removes soldiers properly"
    ct.state = "serving"; ct.ends = turn() + TERM
    note(u.name, $"{lose} men deserted")
}

function sendHome(key, ct) {
    let u = L.findUnit(key)
    if (u == null) return drop(key)
    let army = u.army
    if (U.battlePending(army) || army.transportingNavy != null) return  // try again next turn
    let men = u.soldiers
    let town = homeOrNearest(ct.home)                           // settlementByName; else the nearest CW settlement
    U.queueWrite(function() {
        u.kill()                                                // [ok, ship_guard.nut]
        if (town != null)
            say(::game.runConsoleCommand("add_population", $"{town.name} {men}"))   // logs the console's reply
    })
    P().gone.append([u.name, town?.name ?? "", men])
    drop(key)
}
```

- Population goes through the engine's `add_population` verb (`::game.runConsoleCommand(verb, args)` [ok], already used by `script/dev/revival_test_hooks.nut` for `kill_faction`), so the engine's own path updates the settlement. The argument is the settlement's internal name; P11 checks names with spaces.
- `U.queueWrite` is the 1.4 write queue: applied on the first safe `campaignTick`.
- Nothing goes back to any recruit pool: the barracks pool refills on its own.

**Interaction with existing modules:**

- unit_names gains the `volunteer` kind (3.2). volunteers.nut depends on it for keys and loads after it.
- schools.nut: `stats()` is read only.
- honours.nut: none beyond the name suffix; an honoured company is asked like any other.
- merc_pools.nut, school_pools.nut and recruit_groups.nut are not touched.
- The refugees idea (34, FEATURES_scarred_land) also moves population; both just add population, so they do not conflict.

### 3.5 UI

Strip under the unit info scroll, for a volunteer company (`ui.unitScroll().unit.type.name` in the set):

```
+-------------------------------------------+
| VOLUNTEERS  raised in Gdansk, 2147        |
| serve to 2151 (2 turns left)              |
+-------------------------------------------+

  when they ask to go home:
+-------------------------------------------+
| THEY WANT TO GO HOME   answer by 2152     |
| [ Pay to stay: 310 ]                      |
| [ Hold by force: 30-60% desert ]          |
| [ Let them go: +240 people in Gdansk ]    |
+-------------------------------------------+
```

When the unit info scroll shows a volunteer type in a recruitment list (`ui.unitScroll().unitType` in the set), the strip reads: "Volunteers: serve 4 years, then ask to go home". Before the first school it adds "(terms start with your first school)".

Volunteers tab of the Army window:

```
| Company                     Type                     Home      Ends   Status                          |
| 5. Hufiec "Kalisz"          Volunteer Spearmen       Kalisz    2151   serving                        |
| 9. Hufiec "Gdansk"          Volunteer Horse Archers  Gdansk    2150   WANTS TO GO HOME               |
|                                                               [Pay 310] [Force] [Let go]           |
| 2. Hufiec "Wilno"           Volunteer Reiters        Wilno     2153   serving                        |
```

Rack badge: a small house with the number of turns left; amber while the company is asking.

Letters: one per CW turn, "The Volunteers Want to Go Home", listing every company that is asking (key `volunteers:<turn>`). Companies that went home are named in the same letter on the next turn: "3. Hufiec "Gdańsk" went home; Gdańsk welcomes 240 of its sons back."

### 3.6 Limits, unknowns, risks

| Item | Status | Handling / test |
|---|---|---|
| unit_names names the company before volunteers.nut looks for it | order | volunteers' sweep runs after unit_names' in the same tick (CORE order) |
| Unit removal or a soldiers write mid-battle crashes | known (1.1) | the 1.4 guard and write queue on every change |
| `add_population` from script: argument form and settlement names with spaces | [probe P11] | run it on Thorn and on a two-word town, read `Settlement.population` before and after |
| The quoted name fits the rack tooltip and unit scroll | [probe P5] | `Hufiec "Konstantynopol"` is about 25 characters |
| `"` in `Unit.name` saves and shows | [probe P5b] | set one name with quotes, save, reload, screenshot |
| A battle-reduced company sent home brings fewer men | by design | the gift is the current `soldiers`, not the full size |
| The player merges two companies | engine | the absorbed one's record drops when it goes missing |
| The player disbands a company (also while it is asking) | engine | no special logic: the record drops at the next sweeps; every answer and `sendHome` first checks `findUnit` and drops a missing record, so a disbanded company is never paid for, never shrunk and never sent home |
| Upkeep is per type (`UnitType.upkeep`, shared) | [missing] per unit | the "pay" is a lump sum from `Faction.money`; upkeep is untouched |
| AI factions | by design | AI units never get a term |

---

## 4. Build order and effort

| Phase | Work | Needs | Rough effort |
|---|---|---|---|
| 0 | Probes P1, P2, P5, P5b, P8, P10, P11 (section 5) as one `dev_hooks.nut`, plus 2 battles started by the user | none | 0.5 day + user time |
| 1 | `battle_ledger.nut`, `U.battlePending`, unit keys, `army_panel` shell and launcher | P1, P2 | 0.5-1 day |
| 2 | `honours.nut`, `gen_city_genitive.py` + review file, unit_names / unit_upgrade hooks, strip, badge, tab | 1, P5 | 1-1.5 days |
| 3 | `gen_volunteer_data.py`, the `volunteer` kind in unit_names, `volunteers.nut`, strip and tab, letter | 1, P5b, P11 | 1 day |
| 4 | Tune thresholds from the logs, letter wording (letters_data.nut) | all | 0.5 day |

Honours goes first: it proves the ledger. Volunteers need no battle data, so they can also be built first if wanted.

---

## 5. Probes (Phase 0)

Every probe logs with `error()`, so the lines show at the cfg's `* error` level. The markers are prefixed `ARMYPROBE`. Nothing here changes game data.

| Probe | Question | How |
|---|---|---|
| P1 | Do `armyStats` / `unitStats` / `BattleArmy.general` / `generalHpRatioLost` still read at PostBattle, (a) after a battle fought out and (b) after an autoresolve? How do `battleOdds` and `E/D` compare? | In `U.onBattleEnd`, dump every CW row. (a) needs the user to fight. (b): `Army.attackArmy` [ok] on an adjacent stack, then press the prebattle autoresolve button through `ui.element(<name>).press()` (name from `ui.dump()`); if it cannot be pressed, the user clicks it. |
| P2 | Are the battle objects still alive at `BattleFinished`? | Log `battle.current()` and one `unitStats` row at `BattleFinished`. |
| P5 | How long can a name be in the rack tooltip (`rackTooltip`) and on the unit info scroll? | Set a 70-character `Unit.name` and take screenshots. |
| P5b | Does a `Unit.name` with straight quotes (`2. Hufiec "Gdańsk"`) show, save and reload intact? | Set it on one unit, `game.save`, reload, screenshot the card and scroll. |
| P8 | Is the name `post_battle_scroll` right? Does `unitCardRectFor` match the HD rack? | `ui.dump()` with each open; draw both rects as debug frames and take a screenshot. |
| P10 | Does `attackInBattle += 1` hold through a battle? | Write it at `BattleConflictPhaseCommenced`; read it back every 10 s. |
| P11 | Does `::game.runConsoleCommand("add_population", "<settlement> <n>")` work from script, and which name form does it take (internal name, two-word names)? | Run it on Thorn with 500 and on a two-word town; log the reply and `Settlement.population` before and after, then after an end turn. |

---

## 6. Test plan (using the mod's test loop)

This section only describes the tests; nothing is run here. The rules come from memory ss63-test-loop:

- Launch `M2EX.exe @mods\SS6.3\default.cfg --script.run mods/SS6.3/script/dev/autoload_test.lua`, which loads `saves/claude_test.sav`.
- **Gate every launch in the same command** on "no M2EX running", and never close the user's game.
- Never truncate `system.log.txt` while the game runs.
- Poll the log for markers every 2-3 s.
- Take screenshots with `CopyFromScreen`, DPI-aware.
- Delete `dev_hooks.nut` afterwards.
- The user starts every battle; the game never enters one by itself.

1. **Compile.** CORE modules compile at plugin load and UI modules after the auto-load. Check for `ss63: loaded [ss63.battle_ledger]` and the other new modules, and for no `FAILED`. Judge UI compiles only on a clean launch, because `script_reload` gives false "Unknown variable ROBJ_*" errors (memory).
2. **Ledger on AI battles.** End 2 turns. The 13 or so AI-vs-AI PostBattles per AI turn must all be dropped by the CW position check, with one `ledger: skip (no CW)` line each.
3. **Honours, scripted.** A dev hook calls `honours.award` with a fake record for 1 regular unit and 1 company. Check:
   - the name and suffix; `sweep()` must not undo the company's suffix;
   - chevrons +1;
   - floor: set `experience = 0`, end a turn, read it back;
   - the strip, badge and tab (screenshots);
   - save with `game.save`, reload, and the state is still there.
4. **Honours, real.** The user fights one hard battle and one easy one. The log must show the ledger record, the hard/heroic verdict and the picks. The easy battle must give nothing.
5. **Volunteers.**
   - No school yet: recruit one Volunteer Spearmen in a CW town. It is named `N. Hufiec "<town>"` and registered, but `started` stays false and no letter ever comes.
   - Establish a school (`schools.choose(..., true)` from dev hooks): next turn `started` is true and every company gets `ends = turn + 4`.
   - A dev hook sets `ends = turn`. End a turn: the "want to go home" letter, strip and tab appear.
   - Pay: money goes down by 50% of `recruitCost` and `ends` grows by 4.
   - Force: `soldiers` drops by 30-60% (logged roll), never to 0; `ends` grows by 4.
   - Let go, and separately no answer by the deadline: the unit is gone and the home town's `population` rose by its men through `add_population` (P11). With the home town lost, the nearest CW town gets them.
   - A company on a ship at the deadline waits until it lands.
   - Disband one serving company and one asking company with the native button: no population gift, no letter about them, both records gone after the sweeps, and the asking one's buttons disappear from the strip and tab.
6. **Names.** A regular unit raised in the same town still gets its Pułk/Brygada name; the Hufiec counter is separate.
7. **Regression.** Re-run the bodyguard window purchase and the unit_upgrade "Up" button (names and chevrons kept), a dead_guard copy for a death, letters capped at 3 a turn, and battlefield_dead / necromancy unchanged in the log.

---

## 7. Decisions for the user

| # | Question | Proposal |
|---|---|---|
| D1 | Honour style: "spod Grodna" (Polish) or "of Grodno" | Polish; first honour only in the name |
| D2 | Honour bonus: chevron floor only, or also +attack in battle (P10) | the floor first; the battle bonus later, if P10 passes |
| D3 | Hard-battle thresholds (2.2) | as written; tune after 5-10 logged battles |
| D4 | Which units get a term | **decided 2026-11-19:** the 7 barracks volunteer units only (renamed from "Mercenary ..."); merc pool hires have none |
| D5 | Term 4 turns; pay 50% of recruit cost; force = 30-60% desert; let go = men to the home town | **decided 2026-11-19** |
| D6 | When terms start | **decided 2026-11-19:** only once the realm has an established school province |
| D6b | Do the 30-60% who desert under force also reach home (population) | no: deserters are lost; only "let them go" gives people |
| D7 | Hufiec numbering: one counter for all companies, or one per town (`1. Hufiec "Gdańsk"`, `2. Hufiec "Gdańsk"`) | one counter, like every other kind |
| D8 | One noun for all 7 types, or Hufiec for foot and Rota for horse | Hufiec for all, as asked |

---

## Appendix: every engine call used

All are in `api.d.nut` (2026-11-15 docs). The Status column gives the doubt, if any.

| Call / field / event | Used for | Status |
|---|---|---|
| events `PostBattle`, `PreBattlePanelOpen`, `PreBattleWithdrawal`, `BattleFinished`, `BattleConflictPhaseCommenced`, `UnitTrained`, `UnitDisbanded`, `FactionTurnStart` | triggers | names [ok]; payloads beyond `faction` are unverified |
| hooks `characterDied(ch)`, `campaignTick`, `battleTick`, `unloadCampaign` | lifecycle | [ok] |
| `battle.recent()`, `battle.current()`, `battle.sideStrength(i)` | battle record | [ok] |
| `Battle.sideCount / side(i) / strategyX / strategyY / conflictType / wasAutoResolved / residence() / phase` | battle record | [ok] |
| `BattleSide.result / success / hasFaction(id) / armyCount / armySlot(i) / armyStats(i) / factionCount / faction(i)` | battle record | [ok]; `armyStats` at PostBattle [P1] |
| `BattleArmy.unitStats(i) / unitCount / general / generalHpRatioLost / battleOdds`; all `BattleUnit` fields | per-unit stats | [ok] in battle; at PostBattle [P1] |
| `BattleResidence.settlement` | siege place | [ok] |
| `Unit.name / experience / soldiers (r/w) / soldiersMax / general / army / type / valid / id / battleStats() / battleStatus / kill() / attackInBattle` | both | [ok]; `attackInBattle` holding [P10] |
| `Army.unit(i) / unitCount / tileX / tileY / regionId / faction / inBattle / battleOutcome / battleFinished / transportingNavy / inSettlement() / leader` | both | [ok] |
| `Faction.army(i) / armyCount / money / id / name`; `::game.runConsoleCommand("add_population", args)`; `Settlement.population` (read) | volunteers | [ok]; argument form [P11] |
| `Campaign.settlement(i) / settlementCount / turnNumber / year` | place | [ok] |
| `stratMap.region(id)`; `Region.settlement / name` | place | [ok] |
| `Enum.BattleStatus.routing`, `Enum.BattleSuccess.close` | constants | [ok] |
| `UnitType.recruitCost / armourTierCount()` | price, bonus | [ok] |
| `ui.unitScroll().unit / .unitType`, `Settlement.tileX / tileY / displayName`, `ui.element(n).screenX/Y/Width/Height`, `ui.dump()`, `ui.hud.tooltip / campaignTab()`, `ui.cardManager().rackUnit(i) / rackCount / cardDragging / unitCardRectFor(u)` | UI | [ok]; `unitCardRectFor` on the HD rack [P8] |
| SS6.3 helpers: `U.saved / onBattleEnd / onMapReady / factionNamed`, `labels.ensureLabel`, `unit_names.sweep`, `city_names.baseOf`, `letters.send` | glue | [ok] (files cited) |
