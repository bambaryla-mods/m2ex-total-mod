# War cycle: implementation design (ideas 56, 58, 63, 69, 70, 71, 72)

> History note (2026-12-04): this document predates the terminology rename. Old ids used here: `noldor` = the Galadhrim (now `galadhrim`), `eregion` = the Noldor (now `noldor`), `papal_states` = Mordor (removed from the map, the slot is dormant), religions `catholic` / `orthodox` / `islam` / `pagan` = now `orcish` / `elvish` / `eneidain` / `southron`. Glossary: `docs/TECHNICAL_NOTES.md`.

Ideas from the feature backlog, batches 6 and 7, which the user saved on 2026-11-18:

| # | Idea (backlog wording) |
|---|---|
| 56 | **War weariness**: long wars slowly lower order across the realm, worst in the provinces that gave the most men. Peace lets it recover. |
| 58 | **Peace terms**: ending a war can demand reparations, border provinces or hostages. A harsh peace gives the loser a grudge, which leads to a later revenge war. |
| 63 | **War aims**: when declaring war, pick a goal (a province, a realm, a ransom). Achieving it gives prestige and eases weariness; failing worsens it. |
| 69 | **Demobilisation**: disbanding armies after a war sends the men home, with a population and rebuilding boost in their home provinces. |
| 70 | **Border disputes**: provinces claimed by two realms or schools flare up. Holding one adds weariness until a treaty settles it. |
| 71 | **War council**: before a big war the schools vote on backing it. Backed wars start with lower weariness and bonus levies; unpopular ones start tired. |
| 72 | **Homecoming**: victorious armies returning home give their realm a short order and growth bonus. The chronicle records it. |

**Status:** design only. Nothing here is built. It was written on 2026-11-19 against the M2EX API docs generated on 2026-11-18 (`m2docs/m2/api.d.nut`) and the SS6.3 scripts as of 2026-11-18. Every API name below was checked against `api.d.nut`.

**Marks used throughout:**
- **[V]** An SS6.3 module already uses this and it has been seen working in game (per project memory).
- **[D]** Documented in `api.d.nut` but not yet used by SS6.3.
- **[?]** Behaviour unknown, or the docs leave it open. Each one names a probe (P1-P14, section 10).

---

## 0. Verdict at a glance

| # | Idea | Feasibility | Main lever | What could still break it |
|---|---|---|---|---|
| 56 | War weariness | works with a workaround | Script-held realm weariness and per-province burden. Order penalties come from capability lines on the core building, gated by hidden resources the script sets. | Whether a negative order line gated on a NEW hidden resource (#66 and up) really lowers order (P1, P2) |
| 58 | Peace terms | works with a workaround | Our own "dictated peace" window. The script enforces money, land and hostages. Grudges work through standing and AI attitudes, with a forced war as the fallback. | `setStance(peace)` (P4); the assert on `changeOwner` of a garrisoned town (P9); `sendOffMap` (P8) |
| 63 | War aims | works | The aim is picked in the council window, or right after a native declaration. Turn-start owner scans check it. | nothing blocking |
| 69 | Demobilisation | works with a workaround | Our own "Home" button on the unit card, plus a muster list. Each unit's home province is recorded under its regiment name. | The native-disband hook (P6) only matters for the optional native path |
| 70 | Border disputes | works | Claims come from `realm_data.nut` cores and coreSets. Effects use the same layer as 56. A treaty, a purchase or time settles a dispute. | What the flare-up lever (`Settlement.turmoil`) actually does (P3) |
| 71 | War council | works with a workaround | A daRg modal in which the schools vote by their share of the land. It runs before the war only through our button; a native declaration gets an after-the-fact council. | nothing blocking |
| 72 | Homecoming | works | Generals earn laurels in battle. A turn-start scan finds them at home, and the realm boon uses the effect layer. A small `chronicle.record()` API is added. | the effect layer (as 56) |

Nothing is blocked. **The biggest risk is the effect layer** (section 2.5). It carries 56, 70 and 72 and part of 69, and nothing has yet shown that a script-set hidden resource can drive a public-order line. That is probe P1, the first thing to run.

---

## 1. The cycle as the player lives it

1. **Council (71).** The player opens the War Ledger (a new "War" button beside the map buttons) and chooses *Council of war*. He picks a target and an aim (63). The lords of the five schools vote, weighted by how much of the realm each school holds, and the window shows the verdict and what it means before he commits. *Declare war* starts the war. If he declares through the native diplomacy screen instead, or attacks someone outright, the council meets after the fact at half strength and the aim is chosen then. When someone declares war on us, all the schools rally behind the defence.
2. **War (56, 63, 70).** Realm weariness rises every turn of an active war, and losses, defeats and lost provinces add more. Victories and a reached aim take it down. Each province also builds up a *burden*: the men it gave (levies and retraining) and the men of its regiments who died. Weariness times burden puts each province in an order band from 0 to 4, so the provinces that bled most turn restless first. Holding a disputed province adds to both (70).
3. **Peace (58).** A clear lead in the war score lets the player dictate terms: reparations, border provinces, hostages and renounced claims. A heavy lead means the enemy sues for peace. A heavy deficit means they dictate to us. A ceasefire agreed in the native diplomacy screen is still recorded and judged. Harsh terms leave a grudge, which ripens into a revenge war.
4. **After the war (69, 72).** For a few turns after the peace, sending a veteran regiment home puts its men back into their home province and lifts that province's burden. A general whose army won battles and then enters a settlement of its home realm brings a short order and growth boon to that realm and earns a chronicle line.
5. At peace, weariness decays. Grudges ripen in the meantime, and sooner or later the next council sits.

```
        +--------------------+   native declaration / AI attack
        |  COUNCIL OF WAR    |<---------------------------------------+
        |  (71) votes, zeal  |   (after-the-fact council, half effect) |
        |  (63) aim chosen   |                                        |
        +---------+----------+                                        |
                  | Declare war  (Campaign.setStance war)  [V]        |
                  v                                                   |
   +--------------------------------------------+   disputes (70)     |
   |  WAR RECORD (one per enemy)                |<--- +W, +burden     |
   |  W rises per turn, losses, lost provinces  |                     |
   |  burden per province (levy, retrain, dead) |                     |
   |  battles -> war score, generals' laurels   |                     |
   |  aim reached -> Fama, W relief (63)        |                     |
   +------+---------------------------+---------+                     |
          | score >= 30: we dictate    | score <= -40: they dictate   |
          v                            v                              |
   +--------------+             +--------------+                      |
   | PEACE (58)   |             | PEACE (58)   |                      |
   | terms, Fama, |             | we pay, cede |                      |
   | their grudge |             | our revanche |                      |
   +------+-------+             +------+-------+                      |
          | demob window (8 turns)     |                              |
          v                            v                              |
   DEMOBILISATION (69)          HOMECOMING (72)                       |
   men home: pop up, burden     laurelled army home: realm boon,      |
   down, devastation repaired   chronicle entry                       |
          |                                                           |
          +-- W decays at peace ... the grudge ripens -> revenge war -+
```

---

## 2. Shared infrastructure

The seven ideas lean on a small set of shared pieces (S1-S11). Each piece is built once and used by several ideas.

### 2.1 Module map

All files live in `script/ss63/`. CORE modules are added to `CORE_MODULES` in `main.nut`, after `ss63.revival` and before `ss63.forest_war`. UI modules are added to `UI_MODULES`, because daRg names exist only once the campaign map is up (memory: m2ex-scripting-docs).

| File | Kind | Role | Serves | Size (est.) |
|---|---|---|---|---|
| `war.nut` | CORE | S1 war registry and stance scanner; S4 battle digest; S5 war score; S6 Fama | all | ~500 lines |
| `war_effects.nut` | CORE | S2 effect layer: injects the capability lines once per process, sets the hidden-resource flags | 56, 69, 70, 72 | ~200 |
| `manpower.nut` | CORE | S3 unit homes, levy, census, fallen | 56, 69, 72 | ~250 |
| `war_weariness.nut` | CORE | 56: realm W, province burden, bands | 56 | ~250 |
| `war_aims.nut` | CORE | 63: candidates, checks, rewards | 63, 71 | ~250 |
| `school_voice.nut` | CORE | S7 vote weights, stances, moods; 71's verdict logic | 71 (later the Sejm, #2) | ~250 |
| `treaty.nut` | CORE | S11 terms, payments, transfers, hostages, grudges, revenge | 58, 70 | ~500 |
| `claims.nut` | CORE | S8 claims index; 70's dispute logic | 70, 63, 71 | ~250 |
| `demob.nut` | CORE | 69: send-home rules | 69 | ~200 |
| `homecoming.nut` | CORE | 72: laurels and returns | 72 | ~150 |
| `war_text.nut` | data | all wording (letters, council quotes, window labels) | all | ~400 |
| `war_ledger.nut` | UI | War button, Ledger window (tabs), Home button on the unit card, settlement badge | all | ~700 |
| `war_council.nut` | UI | council modal | 71, 63 | ~300 |
| `peace_terms.nut` | UI | terms modal | 58, 70 | ~350 |

Edits to existing files:

| File | Edit |
|---|---|
| `main.nut` | Register the new modules. |
| `util.nut` | Add a shared `battlePending(army)` guard, moved out of `bodyguards.nut` (see S10). |
| `ui_kit.nut` | Add `modalFrame()` and `anchorRow()` (a button row beside a native button). |
| `chronicle.nut` | Add `record(kind, text, opts)` and an `entries` list (S9). |
| `map_overlays.nut` | Add a `war` colour mode and export `btnPos`. |
| `unit_upgrade.nut` | Place its "Up" button through `anchorRow`, so it shares the row with "Home". |
| `school_choice.nut` | Phase 5 only: show school claims. |
| `data/export_descr_buildings.txt` | Header line only: append 7 hidden resources (S2). |
| EDCT and text | Phase 6 only: an optional `SS63_Fama` leader trait. |

### 2.2 Persistent state

Everything goes in one saved table, `::persistent.war`, made with `util.saved()`. Only plain data is stored: names, labels, province ids and numbers, never engine references. Following the Quirrel gotchas, no field is called `base` or `from`, and keys are removed with `$rawdelete`, never `delete`.

```squirrel
::persistent.war = {
  v = 1, init = false, nextId = 1,
  atWar   = { "<faction>": bool },                       // last stance scan (S1)
  wars    = { "<id>": {
      id, enemy, start, ends = null,                      // ends: turn the war closed
      attacker = "cw" | "them", forever = bool, big = bool,
      state = "active" | "peace" | "conquered" | "imposed",
      council = { verdict, support, votes = { "<school>": "for"|"against"|"abstain" }, after = bool } | null,
      aim = { kind = "province"|"realm"|"ransom"|"defend"|"none", target, amount, set, done = null, failed = false, revised = false },
      zeal,                                               // weariness this war may still absorb (71)
      startOwners = { ours = ["<prov>"], theirs = ["<prov>"] },
      capitals = { ours = "<prov>", theirs = "<prov>" },  // original capitals (revival / letters_world records)
      tally = { won, lost, crushWon, crushLost, menLost, menKilled, places = ["<realm region>"] },
      score, weary                                        // last war score; weariness this war has added
  } },
  W = 0.0, pendingW = 0.0, fama = 0,
  burden = { "<prov>": 0..100 }, levy = { "<prov>": men }, fallen = { "<prov>": men },
  bands  = { "<prov>": 0..4 }, flares = { "<prov>": untilTurn },
  homeBoon = { "<realm region id>": untilTurn }, folk = { "<prov>": untilTurn },
  home   = { "<unit name>": "<prov>" }, census = { "<unit name>": soldiers },   // S3
  laurels = { "<general label>": { wins, crush, places = [], war, homeRealm, until } },
  served  = { "<unit name>": "<war id>" }, lastPeace = { "<faction>": turn },
  treaties = [ { id, war, enemy, turn, kind = "dictated"|"negotiated"|"imposed", terms, harshness, grudge } ],
  grudges  = { "<faction>": { level, since, ripe, force, treaty, ours = bool } },  // ours = the Commonwealth's revanche
  payments = [ { payer, payee, perTurn, left, missed } ],
  hostages = { "<label>": { faction, first, last, age, until, state = "held"|"returned"|"kept" } },
  disputes = { "<prov>": { claimants = ["<faction>"], settled = { "<faction>": turn }, heldSince } },
  moods    = { "<school>": -100..100 },                   // S7 (could move to its own table for the Sejm idea)
  log      = [ { turn, text } ]                           // last 40 war events, shown in the Ledger
}
```

### 2.3 Event wiring

| Event or hook | Fires | Handler | Notes |
|---|---|---|---|
| `U.onMapReady` | once per campaign map | `war_effects.inject()` (it guards itself once per process), `applyFlags()`, `war.baseline()` | hidden resources are not saved [V] |
| `PreFactionTurnStart` with `e.faction` = CW | CW turn | weariness tick, then bands, then flags | payload `.faction` [V] (schools test) |
| `FactionTurnStart` with `e.faction` = CW | CW turn | stance scan; aims; score; payments; grudges; disputes; homecoming; demob window; letters | [V] |
| `FactionTurnEnd` with `e.faction` = CW | CW turn end | census snapshot before retraining; resolve unit homes | [V] |
| `FactionWarDeclared`, `FactionAllianceDeclared` | any | re-scan the CW's stances (the payload is ignored) | payload fields are unverified (letters memory), so they are not used |
| `UnitTrained` with `e.faction` = CW | recruit done | levy; pending home | fields `unit`, `faction`, `settlement` [V] (school_boons, fort_recruit) |
| `U.onBattleEnd(b)` | each battle, deduped | battle digest: tallies, losses, laurels, `pendingW` | [V] (necromancy, letters contact) |
| `PreBattlePanelOpen` / `PreBattleWithdrawal` / `PostBattle` | battle | shared battle-pending flag (S10) | [V] (bodyguards) |
| `calculateLtgd` | each AI turn | truce and grudge steering on `FactionAttitude` | lifecycle hook, arguments undocumented [?] P11 |
| `OccupySettlement`, `SackSettlement`, `GiveSettlement` | capture | quick re-scan for aims and disputes | payloads guessed [?]; not needed (turn scan is the truth) |
| `UnitDisbanded` | native disband | optional credit for native disbands | payload unknown [?] P6 |
| `unloadCampaign` | world torn down | reset session caches (`pending`), but NOT the injection flag | [V] util pattern |
| `DiplomacyPanelOpen` / `ScrollClosed` | diplomacy UI | optional hint button; re-scan on close | [D] events listed; payload unknown |

### 2.4 S1: war registry and stance scanner (`war.nut`)

A war is detected by diffing stances, not from event payloads. This is the method `letters_world.nut` already uses for everything it announces.

```squirrel
let U = require("ss63.util")
const CW = "commonwealth"
let SKIP = { slave = true, papal_states = true }         // rebels; the Mordor pope placeholder

function scanStances(why) {
    let c = ::game.campaign()
    let cw = U.factionNamed(CW)
    if (c == null || !c.isOpen || cw == null || !U.mapUp())
        return
    let st = P()
    let now = c.turnNumber
    let ourTurn = c.currentFaction?.id == cw.id            // a war that appears on OUR turn was declared by us
    for (local i = 0; i < ::game.factionCount(); ++i) {
        let f = ::game.faction(i)
        if (f == null || f.id == cw.id || f.name in SKIP)
            continue
        let war = f.status == 0 && c.checkStance(::Enum.DiplomaticRelation.war, cw, f)   // [V] letters_world
        let was = st.atWar?[f.name] ?? false
        if (st.init && war && !was)
            openWar(st, cw, f, ourTurn ? "cw" : "them", now)
        else if (st.init && !war && was)
            closeWar(st, cw, f, now, f.status != 0 ? "conquered" : "peace")
        st.atWar[f.name] <- war
    }
    st.init = true                                          // the first scan only records (like letters_world)
}
```

- **`openWar`.** It snapshots `startOwners`: the provinces each side holds, via `U.ownedProvinces()` [V]. It fills `capitals` from `::persistent.revival.home[f].province` and `::persistent.lettersWorld.caps` [V]. It sets `forever = c.isForeverWar(cw, f)` [D], which covers forest, hell and undead (`forest_war.nut`), and `big = f.settlementCount >= 5`, the threshold the letters' D4 rule uses. A war of ours with no council behind it opens the after-the-fact council (71). A war of theirs is defensive, so the schools rally (71).
- **`closeWar`.** It evaluates the aim (63) and records the treaty (58, the negotiated path when our window did not make it). It sets `lastPeace[f]` for the demob window (69) and starts laurel expiry (72).
- **The engine's own counters are a cross-check.** `Campaign.diplomacyWith(cw.id, f.id)` [D] returns the directed `FactionDiplomacy` record. Its `state` reads 600 at war, `turnsAtCurrentStance` gives the age of the war and `turnsAtWar` the running total. The Ledger can show the engine's age even for wars that started before the baseline.

### 2.5 S2: the effect layer (`war_effects.nut`). Read this first; it is the main risk.

**What it needs to do.** It must apply a per-province public-order penalty (weariness bands, dispute flare-ups) and a short realm or province boon (homecoming, returning men), and the effect must survive save, load and battles.

**How.** Some new hidden resources act as per-region flags. Capability lines that read those flags are added to the core building (the walls chain, which every town or larger has), city and castle chains, every level.

1. **Declare the flags in the EDB header.** This is the only data edit. Append `ss63_ww1 ss63_ww2 ss63_ww3 ss63_ww4 ss63_flare ss63_home ss63_folk` to the end of the `hidden_resources` line of `data/export_descr_buildings.txt`, so the existing indices do not move. That makes 65 + 7 = 72. The project memory notes that 84 declared resources were tested with script set/has, but EDB gating past #64 was not tested. [?] P2
2. **Add the lines at runtime** with `buildings.addCapability(level, chain, capabilityType, value, bonus, condition)` [D]. The docs say the line "takes effect immediately - the settlement and faction capability caches are recomputed before this returns". The condition is EDB condition text without `requires`, the same form the existing school lines use (`law_bonus bonus 8 requires factions { commonwealth, } and hidden_resource school_polonus`, EDB core_building).
3. **Set the flags per region** with `Region.setHiddenResource(name, enable)` / `hasHiddenResource(name)` [V], every CW `PreFactionTurnStart` and on map ready. Script-set hidden resources are NOT saved (schools.nut, [V]).

```squirrel
// The lines read the flags. They are added to the live buildings DB once per PROCESS: the DB outlives unloadCampaign
// and save loads (api: "edits the LIVE database ... NOT saved"), so adding them once per campaign would stack copies.
let FLAGS = [
    // hidden resource, Enum.BuildingCapability member, value (tunables, 2.14)
    ["ss63_ww1",   "orderBonusFine", -5],
    ["ss63_ww2",   "orderBonusFine", -10],
    ["ss63_ww3",   "orderBonusFine", -20],
    ["ss63_ww4",   "orderBonusFine", -30],
    ["ss63_flare", "orderBonusFine", -15],
    ["ss63_home",  "orderBonusFine", 10],
    ["ss63_home",  "populationGrowthBonus", 1],
    ["ss63_folk",  "populationGrowthBonus", 1]
]
local injected = false   // module level on purpose: NOT reset on unloadCampaign

// After a console script_reload the VM is new but the DB still holds the first copy. The SS6.3 EDB has no
// order-bonus-fine line (checked 2026-11-19), so any such line on a core level is ours.
function ours(lvl) {
    let ORDER = ::Enum.BuildingCapability.orderBonusFine
    for (local k = 0; k < ::buildings.capabilityCount(lvl, 0); ++k)
        if (::buildings.capabilityPayload(::buildings.capability(lvl, 0, k)) == ORDER)
            return true
    return false
}

function inject() {
    if (injected)
        return
    injected = true
    foreach (castle in [false, true]) {
        let chain = ::buildings.coreBuilding(castle)                          // [D]
        for (local i = 0; i < ::buildings.levelCount(chain); ++i) {
            let lvl = ::buildings.level(chain, i)
            if (lvl == null || ours(lvl))
                continue
            foreach (f in FLAGS) {
                let cond = "factions { commonwealth, } and hidden_resource " + f[0]   // plain string: the braces are literal
                let node = ::buildings.addCapability(lvl, 0, ::Enum.BuildingCapability[f[1]], f[2], true, cond)
                if (node == null)
                    error($"ss63.war_effects: refused {f[0]} on {::buildings.levelName(lvl)}\n")
            }
        }
    }
}
```

Rules and notes:
- **List 0 is the value-capability list.** List 1 is the recruit list, which `school_boons.nut` and `renaissance.nut` index by position ("the LAST n recruit lines", `capability(level, 1, idx)`). Never append to list 1. Appending to list 0 shifts nothing those modules read. Confirm the list meaning in P1 by comparing `capabilityCount(lvl, 0)` with the EDB block.
- **The lever is unverified.** `Enum.BuildingCapability.orderBonusFine` is documented as "+N% public order (positive = better order)" [D], and nothing yet shows the engine's order calculation reads it [?] P1. No line in the SS6.3 EDB uses it (all capability tokens listed 2026-11-19). The fallback lever is `happinessBonus`, a flat public-order bonus [D]. A negative value already ships in SS6.3: `castle_gallows` has `happiness_bonus bonus -1` (EDB line 12482). So the parser takes negatives and SS relies on them, though nothing in this mod has measured the effect. In happiness points, -1/-2/-4/-6 matches -5/-10/-20/-30 %. If P1 shows `orderBonusFine` does nothing, this becomes the primary lever.
- **Hiding the lines.** `buildings.setCapabilityDisplayRef(node, -2)` [D] hides a line from the building browser. Whether to hide or show them is a decision for the user (section 13). The Ledger and the settlement badge explain the penalty either way.
- **Villages may get no effect.** They may have no core building [?] P14. If not, villages use `Settlement.turmoil` instead [?] P3, or are left alone.
- **Fallback if P1 fails:** a generator (`_session_tools/gen_war_effect_lines.py`, in the style of `gen_school_migration.py`) writes the same lines into the EDB file. Value lines do not touch recruit lines, so `gen_renaissance_data.py` does not need a re-run (memory: log-cleanup rule). If hidden resources past #64 do not gate at all (P2), the province bands collapse to realm-wide bands: lines gated on `event_counter SS63_WW_<n> 1`, with `Campaign.setEventCounter` [D], one 0/1 counter per band to avoid the open question of whether `event_counter X n` means "equal to" or "at least". Per-province weighting then moves to `Settlement.turmoil`.

```squirrel
// Declared first: Quirrel rejects a call to a function declared further down (top-level functions are locals).
function flag(r, res, want) {
    if (r.hasHiddenResource(res) != want)
        r.setHiddenResource(res, want)
}

function applyFlags(st, now) {   // CW PreFactionTurnStart + onMapReady
    let n = ::stratMap.regionCount()
    for (local i = 0; i < n; ++i) {
        let r = ::stratMap.region(i)
        if (r == null || r.isSea)
            continue
        let mine = r.faction?.name == CW
        let band = mine ? (st.bands?[r.name] ?? 0) : 0
        for (local b = 1; b <= 4; ++b)
            flag(r, $"ss63_ww{b}", b == band)
        flag(r, "ss63_flare", mine && (st.flares?[r.name] ?? -1) >= now)
        flag(r, "ss63_folk", mine && (st.folk?[r.name] ?? -1) >= now)
        let realm = U.realms().byProvince?[r.name]
        flag(r, "ss63_home", mine && realm != null && (st.homeBoon?[realm.id] ?? -1) >= now)
    }
}
```

**Verification read-back.** `Settlement.capability(Enum.BuildingCapability.orderBonusFine)` [D] returns `{value, bonus}`. `Settlement.stats()` [D] returns the 58-number breakdown, including `publicOrder`. `Settlement.publicOrderLastTurn` [D] is the turn-boundary snapshot.

### 2.6 S3: the manpower ledger (`manpower.nut`)

The engine does not record where a unit was raised: `Unit` has `id`, `name`, `soldiers` and `isMercenary`, but no home field. The mod already gives every Commonwealth unit a **unique regiment name**, which the save keeps (`unit_names.nut`: "{n} counts up per kind for the whole campaign", stored in `Unit.name` [V]). That name is therefore the stable key, and `Unit.id` is used only inside a session.

- **Levy.** `UnitTrained` [V] adds `levy[prov] += unit.soldiers` and `burden[prov] += 100 * men / settlement.population`, and puts `{unit, prov}` in a session-only `pending` list.
- **Home.** `unit_names` names a new unit about 5 ticks after `UnitTrained` (`SWEEP_DELAY`). At the next CW `FactionTurnEnd` or `FactionTurnStart`, every pending unit that now has a name gets `home[name] = prov`. Units the census finds with a name but no home take the province they stand in if it is ours (starting armies, captured units). Mercenaries (`Unit.isMercenary` [D]) get no home, except school-pool hires (`school_pools.nut`), whose home is the province they were hired in.
- **Census and retraining.** At CW `FactionTurnEnd`, store `census[name] = soldiers`. At the next CW `FactionTurnStart`, a unit inside a settlement that has gained men was retrained: `levy[prov]` and `burden` go up by the gain.
- **Fallen (Burden v2, phase 6).** In the battle digest, for each CW army on the battle's sides (`side.armySlot(a)?.army` [V]), losses per unit are `census[name] - unit.soldiers`, credited to `fallen[home[name]]`. A unit listed for that battle tile that has vanished counts as wiped out. The census is refreshed after every battle, so several battles in one turn do not double-count. For exact per-battle snapshots, use `battle.recent()` while `PreBattlePanelOpen` is up (documented as readable "with the prebattle panel up") [?] P10.
- **Pruning.** At turn start, drop `home`, `census` and `served` entries whose unit name no longer exists in any CW army.

```squirrel
let { min, max } = require("math")
let pending = []   // session only: [{ unit, prov }]
::events.on("UnitTrained", function(e) {
    try {
        let s = e?.settlement
        if (e?.faction?.name != CW || e?.unit == null || s == null)
            return
        let prov = ::stratMap.region(s.regionId)?.name
        if (prov == null)
            return
        let st = P()
        let men = e.unit.soldiers ?? 0
        st.levy[prov] <- (st.levy?[prov] ?? 0) + men
        st.burden[prov] <- min(100.0, (st.burden?[prov] ?? 0.0) + 100.0 * men / max(1, s.population ?? 1))
        pending.append({ unit = e.unit, prov })
    }
    catch (err) {
        error($"ss63.manpower: UnitTrained failed: {err}\n")
    }
})
```

### 2.7 S4: the battle digest (in `war.nut`)

The digest runs through `U.onBattleEnd(name, fn)`, which already removes the duplicate PostBattle the engine fires for some battles [V].

```squirrel
U.onBattleEnd("war", function(b) {
    let cw = U.factionNamed(CW)
    let mySide = cw == null ? -1 : b.factionSide(cw.id)                  // [D] Battle.factionSide
    if (mySide < 0)
        return
    let me = b.side(mySide)                                            // [V] BattleSide
    let str = ::battle.sideStrength(mySide)                            // [V] { deployed, remaining, enemyDeployed, enemyRemaining }
    let lost = max(0, (str?.deployed ?? 0) - (str?.remaining ?? 0))
    let killed = max(0, (str?.enemyDeployed ?? 0) - (str?.enemyRemaining ?? 0))
    let won = me.result == 2                                            // [V] -1 undecided, 0 lose, 1 draw, 2 win
    let crushing = me.success == 3                                     // [D] 0 close .. 3 crushing; [?] P12
    foreach (w in wars against any faction on the other sides) {      // b.side(i).faction(j) [V]
        w.tally.won += won ? 1 : 0; w.tally.lost += me.result == 0 ? 1 : 0
        w.tally.menLost += lost; w.tally.menKilled += killed
        w.tally.places.append(placeOf(b.strategyX, b.strategyY))       // realm region name, as letters_world.battlefield
    }
    weariness.onBattle(lost, won, crushing, forever)                   // into pendingW (56)
    homecoming.onBattle(me, won, crushing, b)                          // laurels (72)
    manpower.onBattle(me)                                              // census diff (phase 6)
})
```

### 2.8 S5: the war score (in `war.nut`)

The score runs from -100 to +100, from the Commonwealth's side, and is recomputed at every CW turn start.

```
score = 5 * (won - lost) + 5 * (crushWon - crushLost)
      + 12 * |enemy start-provinces the CW holds now|
      - 12 * |CW start-provinces the enemy holds now|
      + 15 if the CW holds the enemy's original capital
      - 20 if the enemy holds the CW's original capital
clamped to [-100, 100]
```

The engine's own counters can stand in when our tally misses a battle (for example a war that started before the baseline). They are cumulative for the whole campaign, so the war uses the difference from its start: `Faction.battleStatsVs(targetFactionId)` [D] gives `{battlesWon, battlesLost, lastResult}`, and `FactionDiplomacy.winsInBattle` [D] counts per direction.

| Score | What it allows |
|---|---|
| >= 30 | **Dictate peace** (58). The terms budget equals the score. |
| >= 60, two turns running | The enemy **sues for peace**: a letter, and the terms window opens with a budget of score + 10. |
| <= -40, two turns running | The enemy **dictates** to us (58, the imposed path). |

### 2.9 S6: Fama, the prestige store (in `war.nut`)

The ideas ask for "prestige", and the mod has no such stat. It becomes **Fama**: a number from 0 to 100, kept by the realm, saved, and shown in the Ledger header.

| Gain or loss | Fama |
|---|---|
| Province aim reached | +10 |
| Realm aim reached | +20 |
| Ransom aim reached | +5 |
| Defend aim held | +5 |
| Fair peace (harshness <= 0.2 with a score of 50 or more) | +5 |
| Crushing victory | +1 (at most +3 a turn) |
| Aim failed | -10 |
| Province lost | -2 |
| Accepting imposed terms | -10 |
| Each turn while above 50 | -1 ("glory fades") |

What Fama does:
- It damps weariness gains by up to 40% (`gain *= 1 - min(0.4, fama / 250)`).
- It adds `fama / 10` to every school's council score.
- *(Phase 6, optional.)* At 25, 50 and 75 the faction leader gets levels of a new EDCT trait `SS63_Fama` through `CharacterRecord.addTrait(traitName, level)` [D]. Its effect is `Effect Authority 1..3`; `Effect Authority` is used 138 times in the SS6.3 EDCT, so the attribute exists. The trait follows the format of `Military_Career_*` (`Characters family`, Level, Threshold, Effect). Text goes in the trait text file; delete the `.strings.bin` cache after editing it.

### 2.10 S7: school voices (`school_voice.nut`), shared with the Sejm idea (#2)

**Vote weight.** A school's weight is the number of provinces where it is established, from `schools.stats().done[school]` [V], plus half the number of living CW generals bound to it (`schools.pupilOf(rec)` [V] over the CW characters). A school with neither has no vote.

**Moods.** `moods[school]` runs from -100 to +100. Being overruled lowers it, and a vindicated warning raises it. Mood adds `mood / 5` to the school's council score. The Sejm idea (#2, not in this set) is expected to own moods later. Keep them behind `school_voice.mood(school)` / `addMood(school, n)` so that the storage can move.

**Group ids.** `recruit_groups.nut` calls the Britonus group `british`. Map `britonus` to `british` when picking levy units (71).

### 2.11 S8: the claims index (`claims.nut`)

A faction claims a province when it is in that faction's **cores** or any of its **coreSets** in `realm_data.nut` [V]. A province is **contested** when two or more factions claim it. Examples from the current data:
- Kiev, Halych and Zhytomyr are Rohan cores and also in the Commonwealth's `ruthenia` set.
- Oleshe is a Rohan core and also in `intermare`.
- Paris is claimed by both the Eldar and Europa.
- Rome is claimed by both Gondor and Europa.
- The twelve Iberian provinces are claimed by both Arnor and the Noldor.

**Do not use `realm_data.provinces[p].hidden`.** Those tags are stale faction hidden resources left over from the old SS layout (for example, Paris is tagged `yrch` and Leon `harad`). They are not lore claims.

### 2.12 S9: narration (letters, `war_text.nut`, the chronicle)

**Letters.** Every letter goes through `letters.send(key, picture, title, body, opts)` [V]. That function caps letters at 3 per turn (only `urgent` bypasses the cap), applies cooldowns and `once` keys, truncates titles at about 40 characters, and sends to the player only. No letter offers a choice: the dynamic-events proposal recorded that Accept/Decline buttons on `raiseEvent(isChoice=true)` are unreliable in this M2EX build. Every decision is a daRg window instead. The pictures below all exist in four cultures' `eventpics` (checked 2026-11-19).

| Key | When | Picture | Opts |
|---|---|---|---|
| `war:start:<id>` | someone declares war on us | `diplomacy_war_declared` | once, urgent |
| `war:council:<id>` | after-the-fact council verdict | `great_council` | once |
| `war:aim:<id>` | aim reached or failed | `welcome_regional_titles` / `faction_troubled` | once |
| `war:weary:<band>` | realm W crosses 40, 60 or 80, up or down | `faction_troubled` | cooldown 5 |
| `war:sue:<f>` / `war:demand:<f>` | the enemy sues / the enemy dictates | `messenger` | cooldown 5 |
| `war:peace:<id>` | peace signed, with a summary of the terms | `worms_concordat` | once, urgent |
| `war:pay:<f>` | reparations missed | `faction_troubled` | cooldown 5 |
| `war:grudge:<f>` / `war:revenge:<f>` | a grudge ripens / a revenge war | `hundred_years_war` / `diplomacy_war_declared` | once (revenge: urgent) |
| `war:hostage:<label>` | a hostage returns or is kept | `messenger` | once |
| `war:flare:<prov>` / `war:settled:<prov>` | dispute flare-up / dispute settled | `settlement_taken` / `worms_concordat` | cooldown 10 / once |
| `war:home:<label>:<turn>` | homecoming | `great_tourney` | once |
| `war:demob:<turn>` | summary of the men sent home this turn | `doomsday_book` | once |

**Chronicle.** The book page (idea 19) is planned but not built. Today's `chronicle.nut` only stores names (rulers and lords) for `unit_names`. Add a small append-only API now, so that the book (19), the realm portrait (98) and the reign verdict (99) all read the same entries later.

```squirrel
// chronicle.nut addition
function record(kind, text, opts = null) {   // kind: "war" | "battle" | "peace" | "homecoming" | "demob" | ...
    let e = P()
    if (!("entries" in e))
        e.entries <- []
    e.entries.append({ turn = ::game.campaign()?.turnNumber ?? 0, year = ::game.campaign()?.year ?? 0,
        kind = kind, text = text, x = opts?.x ?? -1, y = opts?.y ?? -1 })
    if (e.entries.len() > 500)
        e.entries.remove(0)
}
```

### 2.13 S10: the UI shell

- **War button.** It is slot 4 of the `map_overlays` button stack (`btnPos(slot)`; slots 0-3 are Schools, Diplomatic, Regions and Core). `map_overlays.nut` exports `btnPos`. The button reads `War 48`, coloured by band, and opens the **War Ledger**.
- **Modal frame.** Add `ui_kit.modalFrame(width, children, opts)`: the gold-bordered parchment box of `school_choice.nut` / `unit_upgrade.nut`, with `stopMouse = true`, placed in the screen half away from the map focus.
- **Button row on the unit card.** Add `ui_kit.anchorRow(anchorElement, slot)`, which places the Nth script button right of a native element. `unit_upgrade` already puts "Up" right of `disband_unit_button`. "Home" (69) takes slot 0 and "Up" moves to slot 1, both through this helper.
- **Battle guard.** Move `battlePending` out of `bodyguards.nut` into `util.nut`. The guard is the `PreBattlePanelOpen` flag, or `::battle.current()`, or `army.inBattle`, `battleOutcome` or `battleFinished`. Swapping a unit while a battle was pending once crashed the game (`unit.cpp(1194)`, memory: bodyguards). The Home button kills units, so it needs the same guard.
- **Native element ids.** The ids in use are `unit_info_scroll`, `disband_unit_button`, `own_settlement_info_scroll`, `show_bodygaurd_unit_button` and `available_training_options` [V]. The diplomacy scroll's ids are not known. Find them live with `ui.dump()` [D], which prints the open named elements as "name [x,y wxh]". The full list is `scripting/m2docs/available_ui_element_ids_strat.txt` in the REX repo; it is not on disk.

### 2.14 Tunables (Claude's starting values, for the user to change)

| Constant | Value | Used in |
|---|---|---|
| `RATE_OFFENSIVE` / `RATE_DEFENSIVE` | +2.0 / +1.0 W per turn per war | 56 |
| `LONG_WAR` | x1.5 after 10 turns, x2 after 20 | 56 |
| `MULTI_FRONT` | +1.0 per extra active war | 56 |
| `LOSS_K` | +20 x (CW men lost / CW men under arms) | 56 |
| defeat / crushing defeat / win / crushing win | +2 / +4 / -1 / -2 | 56 |
| province lost | +3 once, then +1 per turn while the enemy holds it | 56 |
| `PEACE_DECAY` | -4 W per turn with no active war (monster wars excluded) | 56 |
| burden decay | -10% a turn at peace, -3% at war | 56 |
| bands | E = W x (0.5 + B/50), thresholds 20/40/60/80 | 56 |
| band order | -5 / -10 / -20 / -30 % | 56 |
| aim reached | W -15 (province), -25 (realm), -10 (ransom); burden -10 in the levying provinces | 63 |
| aim failed | W +10, Fama -10 | 63 |
| zeal | Backed 15, just war 20, defensive 10, Opposed: W +10 at once and the war's rate x1.25 | 71 |
| council | For if the school's score >= +10, Against if <= -10; Backed if support >= 0.65, Opposed if <= 0.35 | 71 |
| dictate / sue / demand | score >= 30 / >= 60 / <= -40 | 58 |
| demob window | 8 turns after a peace | 69 |
| homecoming | 2 wins or 1 crushing win; boon 3 turns; order +10 %; W -3; burden -10 | 72 |
| dispute | burden +2 per turn, W +0.5 per turn, 8% flare chance per turn, prescription after 40 turns | 70 |

---

## 3. Idea 56: War weariness

### 3.1 Player-facing design

**Realm weariness.** A single number, W, runs from 0 to 100. Its band is named: Eager (under 20), Steady (20-39), Weary (40-59), Exhausted (60-79) and Broken (80 and over). The War button and the Ledger header show it.

**Burden.** Each province carries a burden, B, from 0 to 100. Burden measures how many men the province gave relative to its population: units raised and retrained there, and later also men from its regiments who died. Burden alone does nothing. It multiplies weariness: a province's effective strain is E = W x (0.5 + B/50), which sets its order band from 0 to 4.

| Province | Becomes band 1 at | Band 2 | Band 3 | Band 4 |
|---|---|---|---|---|
| Gave no men (B = 0) | W 40 | W 80 | - | - |
| Gave a typical levy (B = 25) | W 20 | W 40 | W 60 | W 80 |
| Bled heavily (B = 50) | W 13 | W 27 | W 40 | W 53 |

**What moves W:**
- Every turn of an active war adds weariness: offensive wars more than defensive ones, long wars more still, and each extra front more again.
- Losses, defeats and provinces lost to the enemy add weariness.
- Victories take some away, and a reached aim takes away a lot (63).
- Wars against the forest hordes, the Hell Host and the undead are permanent (`forest_war.nut`). Their length adds nothing. Their losses count at half weight, and the provinces they occupy count in full: the realm knows what it is fighting for, but blood is blood.
- At peace, W falls by 4 a turn and burden fades.

**Letters** go out when the realm moves between Steady, Weary, Exhausted and Broken. While W is 80 or more, the most burdened province may riot: 10% a turn, and Phase 1 only adds turmoil. Whether stronger unrest is wanted is a decision for the user (section 13).

### 3.2 How it is achieved

**State:** `W`, `pendingW`, `burden`, `levy`, `fallen` and `bands` in `::persistent.war`.

**The tick** (`war_weariness.nut`, on CW `PreFactionTurnStart`, so that the flags are set before the order is computed at the end of the round):

```squirrel
function tick(st, now) {
    local gain = st.pendingW            // battles, occupation and disputes since the last tick
    st.pendingW = 0.0
    local active = 0
    foreach (_id, w in st.wars) {
        if (w.state != "active" || w.forever)
            continue
        active++
        local r = w.attacker == "cw" ? RATE_OFFENSIVE : RATE_DEFENSIVE
        let age = now - w.start
        r *= age >= 20 ? 2.0 : age >= 10 ? 1.5 : 1.0
        if (w?.council?.verdict == "opposed")
            r *= 1.25
        let absorbed = min(w.zeal, r)    // a backed war starts with zeal (71)
        w.zeal -= absorbed
        w.weary += r - absorbed
        gain += r - absorbed
    }
    if (active > 1)
        gain += MULTI_FRONT * (active - 1)
    foreach (prov, _d in heldDisputes(st))
        gain += 0.5                      // 70
    if (gain > 0)
        gain *= 1.0 - min(0.4, st.fama / 250.0)   // Fama damps gains (S6)
    st.W = clamp(st.W + gain - (active == 0 ? PEACE_DECAY : 0.0), 0.0, 100.0)
    decayBurden(st, active > 0)
    st.bands = bandsFor(st)              // E = W * (0.5 + B/50) -> 0..4, CW provinces only
}
```

**Inputs:**
- **Battles** (S4) add `LOSS_K * lost / menUnderArms` to `pendingW`, where `menUnderArms` is the sum of `Unit.soldiers` [V] over CW armies at turn start. A defeat adds +2 (+4 if crushing) and a win -1 (-2 if crushing). A loss to a monster faction counts at half.
- **Occupation.** A CW start-province now held by the enemy adds +3 once (owner diff in the turn scan) and +1 a turn while held. Also, `Settlement.siegeCount > 0` [D] on a CW settlement adds +5 to that province's burden each turn.
- **Burden** comes from the manpower ledger (S3). It decays at -10% a turn at peace and -3% at war.
- **Effects** are the flags `ss63_ww1`..`ss63_ww4` through the effect layer (S2).
- **Riot (optional).** While W >= 80, the band-4 province with the highest burden has a 10% chance each turn of `Settlement.turmoil += 2` [D] [?] P3, plus a letter. Stronger options, which need the user's approval: `Campaign.fireDisaster("", "riot", x, y, 1, "")` [D], or `Settlement.scriptRebel = 1` [D], a scripted rebellion.

**Data files:** the EDB header line (S2). Nothing else for 56.

**Interactions:**
- `forest_war.nut`: forever wars are flagged through `isForeverWar` and excluded from the base rate.
- `revival.nut`: a revived faction's war on the capital holder is a defensive war.
- `evil_marches.nut`: incursion hosts count through losses and occupation.
- `school_boons.nut` / `renaissance.nut`: their recruit-list indices are untouched (S2, list 0 versus list 1).
- `expansion_aid.nut`: no interaction.

### 3.3 UI

War Ledger, **Wars** tab:

```
+------------------------------------------------------------------------------------------+
|  THE WAR LEDGER OF THE RZECZPOSPOLITA                                     2163 PDI   [X] |
|  Weariness [##########----------] 48  WEARY  -10% order where the burden is heavy        |
|  Fama 22 (weariness gains -9%)      At war with 2       Treasury 84 200                  |
|  [ Wars ]  [ Provinces ]  [ Treaties ]  [ Disputes ]  [ Muster ]          [ Map ]        |
|------------------------------------------------------------------------------------------|
|  ROHAN            since 2151 (12 years)  we declared  council BACKED 67%   +3.1 W/turn   |
|     Aim: realm Ruthenia - 3 of 5 provinces held                       [ Revise aim ]     |
|     Score +34   battles 7-2 (2 crushing)   taken 3   lost 0   our dead 4 120             |
|     [ Dictate peace ]  (score 34, budget 34)                                             |
|  UNDEAD SCOURGE   the long defence (no peace)      losses only        +0.4 W/turn        |
|     Campaign: purge Podolia - 1 of 3 provinces                                           |
|------------------------------------------------------------------------------------------|
|  [ Council of war: declare a new war ... ]                                               |
+------------------------------------------------------------------------------------------+
```

**Provinces** tab, sorted by E:

```
|  Province            School    Levied   Fallen   Burden   Band   Order    Note          |
|  Krakow              Polonus    2 140      610     41      2     -10%                   |
|  Lviv                Polonus    1 380      420     38      2     -10%     besieged 2t   |
|  Halych              Romanus      600       90     55      3     -20%     disputed:Rohan|
|  Torun               Burgher      240        0      6      0       -                    |
```

- **Settlement badge** (phase 6). A small parchment tag at the top right of `own_settlement_info_scroll` [V] reads "War-weary II: -10% order (levied 2 140, fallen 610)", with a tooltip through `ui.hud.tooltip(text)` [V].
- **War map mode.** `map_overlays.openMap("war")` colours CW provinces by band (parchment, then ochre, orange, red and dark red). Provinces of active enemies are dimmed in the enemy's colour, the aim target is gold, and disputed provinces are striped in our colour and the claimant's. It reuses `tintCommands` and `mergeStrips`, and stripes add rectangles, so mind the per-frame draw budget (memory: realms, MERGE_TOL).

### 3.4 Limits, unknowns and risks

| Risk | Status | How to test |
|---|---|---|
| Order lever: `orderBonusFine` may be a capability the order calculation ignores. The fallback, negative `happinessBonus`, already ships in SS (`castle_gallows`, -1) but its effect has not been measured here. | [?] | P1: inject, set `ss63_ww4` on Krakow, read `capability(orderBonusFine)` and `stats().publicOrder` at once and after an end turn |
| Hidden resources #66 and up gating a condition | [?] | P2 (inside P1: `ss63_ww4` is #69) |
| Capability cache not refreshed after `setHiddenResource` | [?] | P1: read straight after the set, then again after the turn; if it lags, the bands take effect a turn later, which is acceptable |
| Villages have no core building, so no band | [?] | P14: `s.buildingOfChain("core_building")` on a village; fallback `turmoil` |
| Retraining counted twice if the census and the battle diff overlap | design | census refreshed after each battle; covered by T1 in the test plan |
| `menUnderArms` swings as armies are raised | design | use the turn-start value |
| The shown penalty is "Buildings -X" in the native order tooltip, which is not self-explanatory | UX | the badge and the Ledger explain it; decide whether to hide the lines |

**Feasibility: works with a workaround.** The workaround is the runtime capability lines plus script-set hidden resources. If P2 fails, the per-province weighting degrades to realm-wide bands plus turmoil.

---

## 4. Idea 58: Peace terms

### 4.1 Player-facing design

There are four ways a war can end:

| Path | Trigger | Who sets the terms | Grudge |
|---|---|---|---|
| **Dictated** | Ledger *Dictate peace*, war score >= 30 | the player, in our terms window, within a budget = score | the loser's, by harshness |
| **They sue** | score >= 60 two turns running | the player, budget = score + 10 (letter + window) | as dictated |
| **Imposed on us** | score <= -40 two turns running | the enemy: reparations or one CW border province they occupy or besiege | **our** revanche (a casus belli) |
| **Negotiated** | a native ceasefire in the diplomacy screen | the native screen | judged from what changed hands in the last turn |

**Terms and their cost in score points:**

| Term | Cost (score points) | What it does |
|---|---|---|
| Reparations, light | 10 | 1 500 gold a turn for 10 turns |
| Reparations, heavy | 20 | 4 000 gold a turn for 10 turns |
| Reparations, crushing | 35 | 8 000 gold a turn for 10 turns |
| Cede a province | 15 (+10 if it is their core) | an enemy-held province next to CW land changes hands. Their capital is never offered. |
| Recognise a conquest | 0 | they accept that we hold a province we took from them; it still counts toward harshness |
| Renounce a claim | 5 | settles a dispute (70) |
| Hostage | 10 | a prince of their house lives at our court for 20 turns |

**Harshness and the grudge.** Harshness is the points spent divided by 100, plus 0.1 for each recognised conquest. It sets the grudge:

| Harshness | Grudge | Ripens after | Notes |
|---|---|---|---|
| <= 0.2 | none | - | A **fair peace** (score >= 50): Fama +5 and their standing +0.3. The lore calls the Commonwealth "conquerors but the most honourable people". |
| <= 0.45 | I | 35-50 turns | |
| <= 0.7 | II | 20-30 turns | |
| above 0.7 | III | 12-20 turns | |

**While a grudge lasts:**
- Their standing toward the Commonwealth is held at -0.5 or lower.
- For the first 10 turns there is a **truce**: they will not attack.
- Once the grudge is ripe, their AI is pushed toward us.
- Ten turns after it ripens, if they have recovered (70% of their settlement count at the peace, or half our field strength), they declare the **revenge war** themselves.

**Hostages.** If the peace holds for the full term, the hostage goes home and their standing rises by 0.2. If they break the peace first, we keep him, and our defence becomes a just war (zeal 20, every school For). *Release early* in the Treaties tab gives Fama +3 and their standing +0.2.

**Imposed peace.** If the player refuses the enemy's demand, W rises by 5 and the demand comes back in 5 turns. If he accepts, the peace comes at once with W -10 and Fama -10, and the Commonwealth gets a **revanche**: a later war on that faction is backed by every school, starts with zeal 20, and gets "reclaim the lost province" as a ready aim.

### 4.2 How it is achieved

**State:** `treaties`, `payments`, `grudges`, `hostages` and `disputes[*].settled`.

**Signing** (`treaty.nut`):

```squirrel
function sign(war, terms) {
    let c = ::game.campaign()
    let cw = U.factionNamed(CW)
    let foe = U.factionNamed(war.enemy)
    if (c == null || cw == null || foe == null)
        return "The enemy is gone"
    if (!c.setStance(::Enum.DiplomaticRelation.peace, cw, foe))       // [D] [?] P4
        return "The engine refused the peace"
    foreach (prov in terms.cede) {
        let err = transfer(prov, foe, cw)                              // [?] P9, see below
        if (err != null)
            note($"{prov} was not handed over: {err}")
    }
    if (terms.repPerTurn > 0)
        P().payments.append({ payer = war.enemy, payee = CW, perTurn = terms.repPerTurn, left = terms.repTurns, missed = 0 })
    foreach (label in terms.hostages)
        takeHostage(foe, label)                                        // [?] P8
    foreach (prov in terms.renounce)
        require("ss63.claims").settle(prov, war.enemy, "treaty")
    let h = harshness(terms)
    let g = grudgeFor(h, war.score)
    P().treaties.append({ id = war.id, war = war.id, enemy = war.enemy, turn = c.turnNumber, kind = terms.kind,
        terms = terms, harshness = h, grudge = g })
    if (g > 0)
        P().grudges[war.enemy] <- { level = g, since = c.turnNumber, ripe = c.turnNumber + ripeTurns(g),
            force = c.turnNumber + ripeTurns(g) + 10, treaty = war.id, ours = false }
    war.state = "peace"
    return null
}
```

**Payments.** Reparations are moved by the script at each CW `FactionTurnStart`: `payer.money -= x; payee.money += x` with `Faction.money` [V]. An AI payer usually has cash from `expansion_aid.nut`. A missed payment adds 1 to `missed`. Three missed payments send a letter and add one grudge level the other way, giving the Commonwealth a casus belli. The engine does have tribute fields, `FactionDiplomacy.tributePerTurn` / `tributeTurnsLeft` / `balance` [D], but their direction and whether the engine pays them are unknown [?] P7. Use the script transfer unless P7 shows the engine pays reliably; then the native diplomacy screen would show the tribute too.

**Province transfer.** `Settlement.changeOwner(faction, convertGarrison)` [V] does work, but the revival tests hit an `army.cpp(2702)` assert when they handed over garrisoned towns. The safe procedure:
1. March the loser's characters out with `Character.relocate(x, y)` [D] to a tile next to their nearest own settlement.
2. Move the remaining garrison units into that settlement's garrison: `target.army ?? target.createGarrisonArmy()` [D], then `Unit.army = targetArmy` [D] (the docs: "Writing TRANSFERS it").
3. Call `changeOwner(cw, false)`.
4. Check `system.log.txt` and `reports/` for asserts [?] P9.

If P9 fails, the window greys out "Cede" for garrisoned provinces with the reason. Recognition and money still work.

**Hostages.**
- **Choosing one.** Pick from the loser's `characterRecord(i)` [D] a record with `isFamilyMember`, `isAlive`, not `isChild`, not `isLeader()`, not `isHeir()` [D], and `character != null`. Prefer a general in a settlement. Give him a label with `labels.ensureLabel(rec)` [V], then call `Character.sendOffMap()` [D] [?] P8.
- **The return.** There is no documented call that brings an off-map record back. The return spawns a new general with the same `shortName` / `lastName` [D] at their capital, through `spawn.spawnNear(f, x, y, units.generalUnit(f.id, false).name, { name, lastName, age, family = true })` [V] (`Faction.spawnArmy` underneath). P8 also tests whether clearing bit 8 of `CharacterRecord.status` [D] returns the real record, which would be better.
- **Never** take a leader or heir: `CharacterRecord.faction` writes are refused for them, and the heir logic may break.

**Grudge steering** (`calculateLtgd` [D]: "Writing during the calculateLtgd hook is the intended way to steer the campaign AI"):

```squirrel
::events.on("calculateLtgd", function(...) {       // arguments undocumented [?] P11: read the faction off the campaign
    try {
        let c = ::game.campaign()
        let f = c?.currentFaction
        let g = f == null ? null : P().grudges?[f.name]
        let cw = U.factionNamed(CW)
        if (g == null || cw == null || g.ours)
            return
        let att = f.ai?.ltgd?.attitudeTowards(cw.id)                 // [D] FactionAi -> FactionLtgd -> FactionAttitude
        if (att == null)
            return
        let now = c.turnNumber
        if (now < g.since + TRUCE_TURNS) {
            att.invasionType = 5                                     // "5 do not invade"
            att.invadePriority = 0
            att.wantsPeace = true
        }
        else if (now >= g.ripe) {
            att.desirePoints = att.desirePoints + 200 * g.level
            att.invadePriority = max(att.invadePriority, 500 + 100 * g.level)  // organic band ~250-800 per docs
        }
    }
    catch (e) {
        error($"ss63.treaty: calculateLtgd failed: {e}\n")
    }
})
```

The **forced fallback** runs at CW `FactionTurnStart` when `now >= g.force` and the loser is ready. Readiness compares settlements with the count at the peace, or sums `Army.strength` [D] over field armies (`Army.inSettlement() == null`, not `isNavy`). The CW is human, and `Faction.aiStats()` is "recomputed at the start of that faction's AI turn", so it may read zeros for the player. The fallback then calls `setStance(war, loser, cw)` [V] (revival declares war this way) and sends the urgent letter `war:revenge`. Standing is kept down every turn with `Faction.setStandingTowards(target, standing)` [D], held at -0.5 or lower.

**The negotiated path.** When the stance scan sees war become peace and our window did not sign it, `closeWar` diffs owners between the two factions since the last turn. Provinces they gave us (native `GiveSettlement`) count as cessions, at 15 points each. Money paid in the native screen cannot be seen cheaply, so it is ignored, or estimated from treasury jumps in the turn (phase 6). The result is harshness and a grudge, as above.

**The imposed path.** When the score is -40 or lower for two turns, the enemy's demand is either reparations of 2 000 gold a turn for 10 turns, or the CW province they hold or besiege that is cheapest to us. A letter goes out and the terms window opens in "their demands" mode. Accepting signs with `kind = "imposed"`, and `grudges[enemy] = { ours = true }` becomes our revanche.

**Data files:** none (phase 6 Fama trait aside).

**Interactions:**
- `claims.nut`: "renounce claim" terms.
- `war_aims.nut`: a ransom aim checks the total reparations.
- `revival.nut`: when a faction we destroyed revives, its war on us is marked as revenge, and any grudge is used up.
- `letters_world.nut` D4 skips the player's own wars, so there are no duplicate letters.
- `expansion_aid.nut`: AI payers can pay.

### 4.3 UI

Terms window (`peace_terms.nut`, modal; opened from the Ledger or by the "sue" or "demand" triggers):

```
+-------------------------------------------------------------------------------+
|  TERMS OF PEACE WITH ROHAN                          war score +46   budget 46 |
|-------------------------------------------------------------------------------|
|  Reparations   ( ) none  ( ) light 1 500 x10  (o) heavy 4 000 x10  ( ) crush |  20
|  [x] Cede Kiev              their core: the grudge runs deeper             |  25
|  [ ] Cede Chernigov                                                          |  15
|  [-] Cede Pereyaslav        garrisoned: cannot be handed over (see P9)       |  --
|  [x] Recognise our hold on Halych, Zhytomyr (taken in this war)              |   0
|  [ ] Renounce their claim to Halych (dispute)                                |   5
|  [ ] Hostage: Theodred, nephew of the king - 20 years at our court           |  10
|-------------------------------------------------------------------------------|
|  Spent 45 of 46    Harshness 0.65   ->  GRUDGE II: revenge expected around 2188 |
|  A fair peace (harshness 0.2 or less) would win Fama +5 and their goodwill.     |
|  [ Sign the peace ]     [ Fight on ]                                            |
+-------------------------------------------------------------------------------+
```

In "their demands" mode the window shows the enemy's demand, with *Accept* and *Refuse* buttons.

The **Treaties** tab of the Ledger:

```
|  2158  Peace of Torun with Dale     dictated   harshness 0.62  grudge II, ripe 2180     |
|        reparations 4 000 x10 (6 left), Pskov ceded, hostage Bard (returns 2178)        |
|        [ Release the hostage early ]                                                   |
|  2149  Ceasefire with Eriador       negotiated harshness 0.10  no grudge               |
```

### 4.4 Limits, unknowns and risks

| Risk | Status | Test |
|---|---|---|
| `setStance(peace)` refused, or the AI re-declares at once | [?] | P4, with and without the truce writes from P11 |
| `calculateLtgd` arguments; whether `attitudeTowards` writes stick | [?] | P11: log `currentFaction` inside the hook; watch a truce faction for 10 turns |
| `changeOwner` assert on a garrisoned town | [?] seen in revival tests | P9 |
| `sendOffMap` with an army, the family tree, saves | [?] | P8 |
| Engine tribute direction | [?] | P7 (otherwise the script transfer, which works [V]) |
| The native diplomacy screen cannot be extended (unknown element ids) | limit | the terms live in our window; `ui.dump()` with the diplomacy scroll open, for a hint button only |
| Native money terms invisible | limit | ignored in harshness (phase 6 estimate) |
| An imposed province transfer away from the player could strand his armies | design | only provinces the enemy already holds or besieges are demanded; our garrison is moved first, as in the transfer procedure |

**Feasibility: works with a workaround.** The workarounds are our own terms window, script-run payments, and hostages as off-map records that are respawned on return. Every engine piece that could fail (P4, P8, P9, P11) has a fallback: native peace only, no hostage term, recognition only, or a forced war.

---

## 5. Idea 63: War aims

### 5.1 Player-facing design

The aim is chosen in the council window (71) when declaring war, or in the after-the-fact council when the war came through native diplomacy or an attack.

| Aim | Target | Reached when | Reward | Failed when |
|---|---|---|---|---|
| **Province** | an enemy-held province next to CW land, or any enemy-held province the CW claims (S8, "reclaim") | the CW holds it at a CW turn start | Fama +10, W -15, burden -10 in the levying provinces | peace, or the enemy's end, without it |
| **Realm** | a realm region (`realm_data.regions`, 85 of them) with at least one enemy-held province and a border with us | the CW holds every province of it. This also fires the existing school choice (`schools.sweep` [V]). | Fama +20, W -25, burden -15 | as above |
| **Ransom** | a sum: 1 000 x their settlements x {2, 5, 10} | the peace brings at least that much (reparations total) | Fama +5, W -10, plus the gold | peace without it |
| **Defend** | defensive wars only (the default) | peace with no start-province lost (or all retaken) | Fama +5, W -10 | a start-province is still lost at the peace |

- **Revising.** Once per war, *Revise aim* in the Ledger changes the aim for Fama -5 and W +3.
- **Voided aims.** If a third party takes the target, the aim is voided. There is no penalty, and the free revise comes back.
- **Faltering.** After 15 turns (province) or 25 turns (realm) without success, a letter says "the aim falters", and the war's rate rises by 0.5 a turn until the aim is reached or the war ends.
- **Campaigns against the Shadow** (optional extension). Against forest, hell and undead there is no peace, but the Ledger allows a **campaign** aim (province or realm). It is never failed: after 25 turns it simply lapses, with Fama -5.

### 5.2 How it is achieved

- **State:** `war.aim` on each war record.
- **Candidates** (`war_aims.nut`):
  - *Province:* enemy-held regions with any `Region.neighbour(i).regionId` [D] held by the CW, plus enemy-held provinces in `claims.of(CW)`.
  - *Realm:* `U.realms().byId` [V] entries with any province where `Region.faction?.name == enemy` [V] and at least one province adjacent to CW land.
  - *Ransom:* the presets, from `f.settlementCount` [V].
- **Checks** run at CW `FactionTurnStart`, after the stance scan. A province check is one `::stratMap.findRegion(p)?.faction?.name == CW` [V] lookup; a realm check loops over its provinces. A ransom is checked at the peace, against `terms.repPerTurn * terms.repTurns` (58).
- **Rewards and penalties** go through `war.fama(n)` and `weariness.relieve(n, provinces)`. Mood effects (S7): the schools that backed a failed aim lose 10 mood; the schools that opposed it gain 5 ("we told you so").
- **Voided aim:** the target's owner is neither the enemy nor the CW.
- **The council uses aims** (71). A province or realm aim next to a school's established regions earns that school's support. A reclaim aim earns everyone's.

```squirrel
function checkAim(w, now) {
    let a = w.aim
    if (a == null || a.done != null || a.failed)
        return
    if (a.kind == "province") {
        let owner = ::stratMap.findRegion(a.target)?.faction?.name
        if (owner == CW)
            reach(w, now)
        else if (owner != w.enemy)
            voidAim(w)                  // a third party took it
    }
    else if (a.kind == "realm") {
        let r = U.realms().byId?[a.target]
        local all = r != null
        foreach (p in r?.provinces ?? [])
            if (::stratMap.findRegion(p)?.faction?.name != CW)
                all = false
        if (all)
            reach(w, now)
    }
}
```

**Data files:** none. **Interactions:** `schools.nut` (a realm aim leads to the school choice), `claims.nut`, `school_voice.nut`, `war_weariness.nut` and the chronicle (an aim reached is recorded).

### 5.3 UI

The aim block of the council window (71), with `recruit_filter`-style dropdowns:

```
|  Aim:  (o) Province [ Halych          v ]   ours by right (Ruthenia): every school +20 |
|        ( ) Realm    [ Ruthenia (2/5)  v ]   would open the school choice for Ruthenia  |
|        ( ) Ransom   [ 28 000 gold     v ]   the Burghers like this                     |
```

The Ledger's Wars tab shows the aim and its progress (section 3.3). On the War map the target is drawn in gold.

### 5.4 Limits and risks

The aim logic is pure script on verified reads. Remaining risks:
- **Native declarations.** The aim can only be chosen after the fact. The after-the-fact council opens on the player's own turn, so that is acceptable.
- **No-choice wars.** If the player closes the window, the default is "none" for offensive wars, which still accrue weariness, and "defend" for defensive wars.

**Feasibility: works.**

---

## 6. Idea 69: Demobilisation

### 6.1 Player-facing design

- **Sending a regiment home.** The unit card (the `unit_info_scroll`) gets a **Home** button beside *Disband*. It sends the regiment back to its **home province**, where it was raised. A confirm window explains the effect first.
- **Inside the demob window** (8 turns after a peace with an enemy the unit fought or was raised against), the regiment counts as having served:
  - Its men are added to the home settlement's population.
  - The province's burden falls by `100 x men / population x 0.5`.
  - The province gets the `ss63_folk` growth boon for 3 turns.
  - One devastated tile is repaired per 200 men.
  - W falls by 0.5 per regiment, at most 5 a turn.
- **Outside the window**, only half the men return as population, with no other effect. This stops a recruit-and-disband population pump.
- **Mercenaries** have no home and cannot be sent home ("paid off" is the native disband). School-pool hires are the exception: their home is the province they were hired in.
- **Excluded:** generals' bodyguards. Units are also refused while a battle is pending, and in hostile territory, since the men cannot walk home through enemy lines.
- **Muster tab.** The Ledger has a Muster tab listing armies and the eligible units in each, with *Send all home* (bodyguards excepted).
- **Letter.** One summary letter per turn: "1 840 men returned to Masovia and Prussia".

### 6.2 How it is achieved

**State:** `home` and `served` (S3); `lastPeace[faction]`; `folk[prov]`.

**Served.** A unit has served in a war when it fought in one of its battles (the digest marks every unit on the CW side with `served[name] = warId`), or was raised during it (`UnitTrained` while the war was active).

```squirrel
function sendHome(u) {                                   // demob.nut, called from the Home button
    if (u == null || !u.valid)
        return "No unit"
    if (u.general != null || u.isGeneralUnit)             // [V] unit_upgrade uses the same test
        return "A general's guard does not go home"
    if (U.battlePending(u.army))                          // S10 shared guard (unit.cpp(1194) crash, memory: bodyguards)
        return "Not while a battle is pending"
    let here = ::stratMap.region(u.army?.regionId ?? -1)
    if (here?.faction?.name != CW && !allied(here?.faction))
        return "They cannot march home through foreign land"
    let st = P()
    let prov = st.home?[u.name ?? ""]
    if (prov == null)
        return u.isMercenary ? "Mercenaries have no home here" : "Nobody knows where these men came from"
    local reg = ::stratMap.findRegion(prov)
    if (reg?.faction?.name != CW)
        reg = nearestHeldInRealm(prov)                   // home lost: the nearest CW province of the same realm region
    if (reg == null)
        return "Their home is in enemy hands"
    let s = reg.settlement
    let men = u.soldiers ?? 0
    let full = inWindow(st, u.name)                      // served in a war that ended in the last 8 turns
    let credit = full ? men : men / 2
    s.population = s.population + credit                 // [D] writes clamp to the level minimum
    if (full) {
        st.burden[reg.name] <- max(0.0, (st.burden?[reg.name] ?? 0.0) - 50.0 * men / max(1, s.population))
        st.folk[reg.name] <- turnNow() + 3
        reg.devastatedTileCount = max(0, reg.devastatedTileCount - men / 200)   // [D] "shrinking un-scorches"
        weariness.relieve(0.5)
    }
    let name = u.name
    u.kill()                                             // [D] removes the unit; bodyguards were refused above
    log($"{name}: {credit} men home to {s.displayName}")
    return null
}
```

**Optional native path.** If P6 shows that `UnitDisbanded` carries the unit (live inside the handler, as `characterDied` does), the native *Disband* button can credit the half rate too. P6 also checks whether the engine already puts disbanded men into the settlement's population. If it does, the native path must not add them again, and the Home button (which kills the unit rather than disbanding it) stays the only full-credit path.

**Shared with other sets.** Idea 48 (rebuilding), idea 34 (refugees) and idea 35 (veteran land grants) are designed elsewhere. If one of them builds a damage or rebuilding module, demob calls its repair API instead of shrinking `devastatedTileCount`. Veteran land grants (35) use the same "send men to a province" primitive with a border province as the target, so put that primitive in `manpower.nut` as `settle(prov, men, why)`.

**Data files:** none (`ss63_folk` comes from S2). **Interactions:** `unit_upgrade.nut` (the shared button row), `bodyguards.nut` (the guard moves to util), `unit_names.nut` (names are the keys), `school_pools.nut` (homes for hires).

### 6.3 UI

```
   unit_info_scroll (native)
   +-----------------------------------------------+
   |  12. Pulk Pruski                     ...       |
   |   ...                                          |
   |  [zoom]  [disband] [Home] [Up]                 |   Home = ours (slot 0), Up = unit_upgrade (slot 1)
   +-----------------------------------------------+

   +------------------------------------------------------+
   |  Send the 12. Pulk Pruski home to Torun?              |
   |  240 men return (+240 people), burden 18 -> 14,        |
   |  1 devastated field restored, growth boon 3 turns.     |
   |  They served against Rohan (peace in 2163, 5 turns ago).|
   |  [ Send home ]   [ Keep them ]                         |
   +------------------------------------------------------+
```

The **Muster** tab:

```
|  Army of Hetman Zamoyski (Kiev)      12 units   9 eligible   3 040 men  [ Send all home ] |
|  Garrison of Lviv                     6 units    6 eligible   1 120 men  [ Send all home ] |
```

### 6.4 Limits and risks

| Risk | Status | Test |
|---|---|---|
| `Unit.kill()` from a UI click during a pending battle | guarded | S10 guard; a dev test kills a unit with the prebattle flag faked |
| Population write clamps; the soft cap `populationMax` (the turn update clamps to 3x it) | [D] | T5 reads `population` before and after |
| `devastatedTileCount` write | [D] | T5 |
| Native disband payload and its population effect | [?] | P6 (needs one user click, or a scripted click per the test-loop memory) |
| A unit with no name yet (killed before the unit_names sweep) | design | pending homes are also read by unit handle in the same session |

**Feasibility: works with a workaround** (our own button instead of hooking the native disband).

---

## 7. Idea 70: Border disputes

### 7.1 Player-facing design

**What makes a dispute.** A province held by the Commonwealth and also claimed by a living rival is **disputed**. The claims come from the realm cores (S8): for example Kiev, Halych and Zhytomyr against Rohan, or Paris against the Eldar and Europa. While a dispute is unsettled:
- The province gains burden (+2 a turn) and the realm gains weariness (+0.5 a turn).
- There is an 8% chance each turn of a **flare-up**: the province's order drops by 15% for 3 turns, and a letter names the rival's partisans.
- The rival's standing toward us drifts down.
- The Commonwealth's own claims on land the rival holds count in reverse: they are casus belli, and the council supports reclaim aims (63, 71).

**How a dispute is settled:**
- A treaty term, *Renounce claim* (58).
- *Buy the claim* in the Disputes tab, only at peace: we pay 5 000 x the settlement level, their standing rises by 0.2, and the dispute is settled.
- **Prescription:** 40 turns held without a war with the claimant.
- The claimant's final death (revival `gone`).

**School claims** (an optional internal variant, phase 5). A newly conquered realm region next to established regions of two different schools is claimed by both. When the player gives it to one school (`school_choice`), the others resent it: the region is contested for 10 turns (burden +10, losers' mood -10) unless he pays them **compensation**, shown in the school choice window.

### 7.2 How it is achieved

**State:** `disputes[prov] = { claimants, settled, heldSince }`.

**The scan** (`claims.nut`, at CW `FactionTurnStart`):

```squirrel
function scan(st, now) {
    foreach (prov, claimants in index()) {                 // { prov -> [faction] } from cores + coreSets (S8)
        let reg = ::stratMap.findRegion(prov)
        if (reg?.faction?.name != CW) {
            if (prov in st.disputes)
                st.disputes.$rawdelete(prov)                   // no longer ours: nothing to dispute
            continue
        }
        let live = claimants.filter(@(f) f != CW && (U.factionNamed(f)?.status ?? 2) == 0)
        if (live.len() == 0)
            continue
        let d = st.disputes?[prov] ?? { claimants = live, settled = {}, heldSince = now }
        d.claimants = live
        st.disputes[prov] <- d
        foreach (f in live) {
            if (f in d.settled)
                continue
            if (now - d.heldSince >= 40 && !atWarWith(f)) {
                d.settled[f] <- now                            // prescription
                continue
            }
            st.burden[prov] <- min(100.0, (st.burden?[prov] ?? 0.0) + 2.0)
            st.pendingW += 0.5
            if (roll(prov, now) < 0.08)
                flare(st, prov, f, now)                        // flares[prov] = now + 3; letter; optional turmoil
            let foe = U.factionNamed(f)
            foe.setStandingTowards(U.factionNamed(CW), max(-1.0, (foe.standingTowards(U.factionNamed(CW)) ?? 0.0) - 0.02))  // [D]
        }
    }
}
```

**Notes:**
- **The flare effect** is the `ss63_flare` hidden resource (S2). P3 decides whether `Settlement.turmoil += 2` [D] [?] is used as well or instead.
- **Partisans (optional).** A flare could also raise a rebel stack. The `evil_marches` technique applies: spawn under another faction, then set `army.faction = slave` [V], because `spawnArmy` for the rebels crashes. It is off by default.
- **`Region.loyaltyFactionId`** [D] (the faction rebels here are stamped with) could be pointed at the claimant, so a revolt there defects to the rival. That is a strong effect, and the user should decide.
- **School claims** (phase 5): `school_choice.nut` gains a line "Romanus and Burgher also claim this land", and `schools.choose()` records the losers in `disputes[...].schoolLosers`.

**Data files:** none. **Interactions:** `realm_data.nut` (cores and coreSets), `treaty.nut` (renounce), `war_weariness.nut`, `school_voice.nut`, `revival.nut` (`gone` ends claims), `map_overlays.nut` (stripes).

### 7.3 UI

The **Disputes** tab:

```
|  Halych      held 12 years   claimed by ROHAN        at war      flare-up! (order -15%, 2t) |
|  Zhytomyr    held 12 years   claimed by ROHAN        at war                               |
|  Paris       held 3 years    claimed by ELDAR        at peace    [ Buy the claim: 20 000 ] |
|                              claimed by EUROPA       settled 2160 (Peace of Groningen)     |
|  Our claims held by others:  Kiev (Rohan)   -> a reclaim aim earns every school's backing   |
```

On the War map, disputed provinces are striped in our colour and the claimant's.

### 7.4 Limits and risks

| Risk | Status | Test |
|---|---|---|
| Flare lever (hidden resource or turmoil) | [?] | P1/P3 |
| `setStandingTowards` drift fighting the AI's own standing updates | [D] | T7: watch the standing over 5 turns |
| Many contested provinces in Iberia, Italy and France: AI-vs-AI disputes are out of scope (player only), so their number does not matter | design | - |
| School claims need a `school_choice` edit | design | phase 5, optional |

**Feasibility: works** (claims are data the mod already has; effects through S2).

---

## 8. Idea 71: War council

### 8.1 Player-facing design

**When the council sits:**
- **Before a big war.** The target has 5 or more settlements; for smaller wars, "the lords do not trouble themselves" and there are no council effects. The player opens *Council of war* in the Ledger, picks the target and the aim (63), and sees each school's vote, its weight, a quote, the verdict and the effects. He can then *Declare war* or *Not now*.
- **After the fact.** A war started from the native diplomacy screen, or by attacking, brings the council to sit on the player's own turn. The verdict's effects apply at half strength, plus W +5 because "the lords were not consulted". The aim is picked in the same window.
- **Defensive wars** do not go to the council. The realm rallies: every school is For, and the war starts with zeal 10, or zeal 20 if the aggressor broke a treaty, executed or held our hostages, or is acting on a revanche.

**How the schools vote.** Each school scores the proposed war; the vote is For, Abstain or Against. Claude's proposal, to be confirmed:

| School | Base | Likes | Dislikes |
|---|---|---|---|
| Polonus (the nobles of Polonia) | +5 | land next to its regions (+15); wars on the Shadow (+20) | ransom aims (-5: "trade is beneath us") |
| Romanus (the Senate) | +10 | province and realm aims (+15); the Shadow (+20) | - |
| Britonus (the aristocracy of Britania) | 0 | coastal targets (+10 if the target province `hasPort`); ransom (+5); the Shadow (+20) | - |
| Burgher (the towns folk) | -10 | ransom (+20); the Shadow (+15) | wars on trade partners (-25, `FactionDiplomacy.hasTradeRights` [D]) |
| Native | -5 | defence (+20); freeing lore kin from the Shadow (+25) | wars on their own kin (-30 x share of native provinces whose lore people is kin to the target: lore_dunedain to Gondor, Arnor and Dol Amroth; lore_elven to the Eldar, Noldor and Sindar; lore_dwarven to Norgebor, Altishar-Luin and Lacon-Um; lore_northmen to Eriador, Rohan, Dale and Thorns) |

Modifiers that apply to every school:

| Modifier | Effect on the score |
|---|---|
| Defensive war | +30 |
| Revanche or grudge against the target | +20 |
| Reclaim aim | +20 |
| Weariness | -W/3 |
| Fama | +Fama/10 |
| Each other active war | -10 |
| The target is 1.5x stronger than us | -15 |
| The school's mood | +mood/5 |

**The verdict.** Support is the For weight divided by the For and Against weight together; abstentions do not count.
- **Backed** (support >= 0.65): zeal 15, bonus levies, and Fama +2 at the declaration.
- **Divided:** no effect.
- **Opposed** (support <= 0.35): W +10 at once, the war's base rate x1.25, and the Against schools' mood -10 once the player overrules them. A war that the council opposed and that fails costs nothing extra, beyond aim failure and the opposing schools' "told you so" mood +5.

**Bonus levies.** Each For school sends 1 unit per 3 of its established provinces, at most 3. They arrive in the garrison of its largest established city that we still hold, at experience 1. The unit is the cheapest current recruitment option of that school's group in that city (`recruit_groups.units[name]` contains the group), so it is always a unit the city could raise anyway.

### 8.2 How it is achieved

**State:** `war.council`, `moods`. **Logic** (`school_voice.nut`):

```squirrel
function vote(school, ctx) {
    local s = BASE[school]
    if (ctx.defensive)  s += 30
    if (ctx.dark)       s += DARK[school]                 // letters_data DARK groups: orcs, mordor, angmar, ... [V]
    if (ctx.claim)      s += 20
    if (ctx.revanche)   s += 20
    if (ctx.aim == "ransom") s += RANSOM[school]
    else if (ctx.near?[school] ?? false) s += 15         // the target land touches this school's established regions
    if (school == "burgher" && ctx.trade) s -= 25
    if (school == "britonus" && ctx.coastal) s += 10
    if (school == "native") s -= (30 * ctx.kinShare).tointeger()
    s += (ctx.fama / 10) - (ctx.W / 3).tointeger() - 10 * ctx.otherWars + mood(school) / 5
    if (ctx.ratio > 1.5) s -= 15
    return s >= 10 ? "for" : s <= -10 ? "against" : "abstain"
}

function verdict(votes, weights) {
    local yes = 0.0, no = 0.0
    foreach (school, v in votes) {
        if (v == "for") yes += weights[school]
        else if (v == "against") no += weights[school]
    }
    let support = yes + no > 0 ? yes / (yes + no) : 0.5
    return { support, verdict = support >= 0.65 ? "backed" : support <= 0.35 ? "opposed" : "divided" }
}
```

**Context inputs**, all verified reads:
- **Schools:** `schools.stats()` [V], `schools.schoolOf(prov)` [V], `schools.pupilOf(rec)` [V].
- **Kin share:** `Region.hasHiddenResource("lore_*")` [V].
- **Trade rights:** `Campaign.diplomacyWith(cw.id, f.id).hasTradeRights` [D].
- **The target's group:** `letters_data.FAC[f].grp` [V].
- **Coast:** `Settlement.hasPort` [D].
- **Strength ratio:** sums of `Army.strength` [D].

**Declaring** uses `Campaign.setStance(::Enum.DiplomaticRelation.war, cw, target)` [V]. A script `setStance` does not fire `FactionWarDeclared` (letters memory), which is fine: the registry opens the war itself with `attacker = "cw"` and attaches the council and the aim.

**Target list:** factions the player has met (`::persistent.lettersWorld.met` [V]) that are alive. Excluded: slave, papal_states, the forever-war monsters, allies (`checkStance(alliance)` [V]; `setStance(war)` may be refused for an ally per the docs), and factions already at war with us.

**Levies:**

```squirrel
function levy(school, n) {
    let city = bestCity(school)                        // largest held settlement where schools.schoolOf(prov) == school
    if (city == null) return 0
    let group = school == "britonus" ? "british" : school
    local pick = null, cost = 1 << 30
    for (local i = 0; i < 300; ++i) {                  // Settlement.recruitmentOption(i) until null [V] (recruit_filter)
        let o = city.recruitmentOption(i)
        if (o == null) break
        let name = o?.unitType?.name
        if (name != null && (G.units?[name] ?? []).indexof(group) != null && (o?.cost ?? cost) < cost) {
            pick = name
            cost = o.cost
        }
    }
    if (pick == null) return 0
    let army = city.army ?? city.createGarrisonArmy()  // [D]
    return require("ss63.spawn").fill(army, array(n, pick), 1)   // Army.createUnit [V]
}
```

The levied units are named at the next CW turn-start sweep by `unit_names`. They count as a levy from their province, so the "bonus" carries its own burden, which is fitting.

**Data files:** none. **Interactions:**
- `schools.nut`, `school_boons.nut` (`status()` could add "a school in boon tier 2 votes with +10 confidence").
- `cw_generals.nut`, `letters_data.nut`, `letters_world.nut` (`met`), `recruit_groups.nut`, `spawn.nut`.
- The Sejm idea (#2) is expected to reuse `vote()` and `moods`.

### 8.3 UI

`war_council.nut` uses `school_choice.nut` as its pattern: a modal that opens itself when `war.nut` has a council pending (the after-the-fact case) and closes on a choice.

```
+------------------------------------------------------------------------------------+
|  COUNCIL OF WAR                                                                     |
|  The lords of the five schools gather at Krakow.   War on: [ Rohan              v ] |
|  (aim block, section 5.3)                                                           |
|-------------------------------------------------------------------------------------|
|  Polonus   38%   FOR       "Ruthenia was ours before it was theirs."               |
|  Romanus   21%   FOR       "The legions are ready."                                |
|  Britonus  12%   abstain   "We see little to gain at sea."                         |
|  Burgher   17%   AGAINST   "Rohan buys our cloth. War empties our purses."         |
|  Native    12%   AGAINST   "They are Northmen, as we are."                         |
|-------------------------------------------------------------------------------------|
|  Verdict: BACKED (67% of the votes cast)   zeal 15   levies: 2 Polonus, 1 Romanus   |
|  Weariness 12.  Rohan: 14 settlements, field army 1.3x ours, our trade partner.     |
|  [ Declare war ]                [ Not now ]                                         |
+------------------------------------------------------------------------------------+
```

In the after-the-fact case the title reads "The council meets: war on Rohan is already declared", the buttons are *Set the aim* / *Later (no aim)*, and the effects line says "(half strength: not consulted, weariness +5)".

The diplomacy-screen hint (optional) is a small "Council of war" button shown while the diplomacy scroll is up (`DiplomacyPanelOpen` [D] until `ScrollClosed` [D]), anchored to an element id found with `ui.dump()`.

### 8.4 Limits and risks

| Risk | Status | Test |
|---|---|---|
| "Before the war" only holds when the player uses our button | limit | after-the-fact council for native wars (design) |
| `setStance(war)` refused for allies or vassals | [D] | the target list excludes allies |
| Vote tables are Claude's invention, as is calling the council a "Sejm" (lore memory: the Sejm is Claude-invented and not confirmed) | lore | user review (section 13) |
| Levy unit choice may pick a siege or odd unit that is cheapest | design | filter by `UnitType.category` infantry or cavalry, as `unit_names.kindOf` does |

**Feasibility: works with a workaround.** The workaround is that "before the war" means our own declaration path. Native wars get an after-the-fact council.

---

## 9. Idea 72: Homecoming

### 9.1 Player-facing design

**Laurels.** A general's army earns laurels in battle: every win it fights in counts, and a crushing win counts double. Laurels last until 10 turns after the war ends.

**Coming home.** When a general with 2 or more laurels, and at least 4 units in his army, stands in a CW settlement of his army's **home realm region**, the homecoming happens:
- Every CW province of that realm region gets order +10% and a growth bonus for 3 turns.
- W falls by 3, and burden falls by 10 in those provinces.
- A letter goes out, and the chronicle records the homecoming with the battles named: "The army of Hetman Jan Zamoyski came home to Krakow from the war against Rohan, bearing the honours of Kiev and Zhytomyr."
- The laurels are used up.
- The same realm region can have one homecoming every 5 turns.

**The home realm region** is the realm region where most of the army's men (counted by unit) were raised (S3). If that is unknown, it is the general's birth region (`chronicle.nut` lords and born).

### 9.2 How it is achieved

**State:** `laurels`, `homeBoon`. **Wiring:**
- **Battle digest (S4).** For each CW army on the winning side with a leader (`Army.leader?.record` [D]), `labels.ensureLabel(rec)` [V] gives the key, and the digest adds to `laurels[label].wins` and `.places`. The digest also sets `homeRealm` from the army's units: the majority of `home[unit.name]`, by men, mapped to a realm region through `U.realms().byProvince` [V].
- **Turn scan** at CW `FactionTurnStart`:

```squirrel
function scan(st, now) {
    let cw = U.factionNamed(CW)
    for (local i = 0; i < cw.characterCount; ++i) {
        let ch = cw.character(i)
        if (ch == null || !ch.isGeneral() || ch.settlement == null)           // [V] schools.grantSchooling reads ch.settlement
            continue
        let label = require("ss63.labels").ensureLabel(ch.record)
        let l = st.laurels?[label]
        if (l == null || (l.wins + l.crush) < 2 || now > l.until)
            continue
        let army = ch.bodyguard?.army                                        // memory: Character.army is null for generals
        if (army == null || army.unitCount < 4)
            continue
        let realm = U.realms().byProvince?[::stratMap.region(ch.settlement.regionId)?.name]
        if (realm == null || realm.id != l.homeRealm || (st.homeBoon?[realm.id] ?? -99) > now - 5)
            continue
        st.homeBoon[realm.id] <- now + 3                                    // ss63_home flag (S2) on its CW provinces
        weariness.relieve(3.0, realm.provinces, 10.0)
        tell(ch, realm, l)                                                   // letter + chronicle.record("homecoming", ...)
        st.laurels.$rawdelete(label)
    }
}
```

**Extras and edge cases:**
- **Region title holders.** A general who holds the region title of that realm region (`::persistent.regionTitles.holders` [V], region_titles) gets a 50% bigger boon: "the Duke of Prussia returns to Prussia".
- **Dead generals.** A general who dies loses his laurels. `dead_guard.nut` recreates his bodyguard in the surviving army, but laurels are personal.

**Data files:** none (`ss63_home` comes from S2). **Interactions:** `chronicle.nut` (`record()`), `region_titles.nut`, `cw_generals.nut` (names), `labels.nut`, `letters.nut`.

### 9.3 UI

- **Letter** with the `great_tourney` picture.
- **Ledger.** The Wars tab lists "laurelled generals" under each war: "Zamoyski - 3 laurels - home: Lesser Poland".
- **Province rows** show a "homecoming 2t" note.
- **War map.** A realm region with a boon has a gold outline label.

### 9.4 Limits and risks

| Risk | Status | Test |
|---|---|---|
| The growth bonus unit: what +1 means for `stats().populationGrowth` | [?] | P13 |
| `BattleSide.success` meaning, for crushing wins | [?] | P12 |
| A general garrisoned with a large stack gets the boon while sitting still | design | laurels are only gained in battle and expire; acceptable |
| The chronicle book does not exist yet | design | `record()` stores entries now; the Ledger shows the last 40 |

**Feasibility: works** (it depends on the effect layer for the boon itself).

---

## 10. Engine unknowns: the probe list

Run them as one spike in a dev hook before building (phase 0). Each probe logs `error("ss63.warprobe: ...")` markers, because the cfg level is `* error`.

| Probe | Question | Method | Pass, and the fallback |
|---|---|---|---|
| **P1** | Do runtime capability lines with a hidden-resource condition change order, and do negative values work? | Count the order-bonus-fine lines on the core levels (expect 0). Call `inject()`. Set `ss63_ww4` on Krakow's region, read `s.capability(::Enum.BuildingCapability.orderBonusFine)` and `s.stats().publicOrder`, end one turn, read `publicOrderLastTurn`. Repeat with `happinessBonus` -6 on `ss63_ww3`. Confirm list 0 versus list 1 with `capabilityCount(lvl, 0/1)`. | Order falls by about 30 points. Fallback: the `happinessBonus` lever, then EDB-file lines. |
| **P2** | Do hidden resources past #64 gate a condition? | Covered by P1 (`ss63_ww4` is #69). Also `buildings.hiddenResourceCount()` returns 72. | As P1. Fallback: realm-wide event-counter bands plus turmoil. |
| **P3** | What does `Settlement.turmoil` do? | Write 3 on a test town, read order and turmoil over 3 turns. Also try `game.runScriptCommand("add_settlement_turmoil", "<name> 3")` [D]. | Order drops and decays. Fallback: the `ss63_flare` flag only. |
| **P4** | Does `setStance(peace)` end a war, and does the AI re-declare? | `setStance(war)` on a minor neighbour [V], then `setStance(peace)`. Check `checkStance(war)` and `diplomacyWith(cw, f).state` (200). Watch 3 turns, with and without P11's truce writes. | Peace holds 3 turns. Fallback: native ceasefire only; terms applied without a forced peace. |
| **P5** | `FactionWarDeclared` payload names (optional) | Log the non-null candidates (`faction`, `targetFaction`, `declaringFaction`, ...) for AI declarations over several AI turns. | Nice to have; the design does not need it. |
| **P6** | `UnitDisbanded` payload; does a native disband add population? | Needs a user click on *Disband* (or a scripted mouse click per the test-loop memory). Log the payload fields and the settlement population before and after. | Optional native credit path. |
| **P7** | Engine tribute | Write `diplomacyWith(a, b).tributePerTurn = 500`, `tributeTurnsLeft = 3`, end a turn, compare both treasuries. | Learn the direction; otherwise script transfers (already work). |
| **P8** | `Character.sendOffMap()` | On an AI family general (a) in a settlement, (b) leading an army: what happens to his units, `rec.isOffMap()`, the family tree, save and reload. Then try clearing `CharacterRecord.status` bit 8. | A clean off-map record. Fallback: drop the hostage term. |
| **P9** | Province transfer without the assert | AI town: relocate its characters, move units with `Unit.army = otherGarrison`, then `changeOwner`. Check `system.log.txt` and `reports/`. | No assert. Fallback: cede only empty towns. |
| **P10** | `battle.recent()` while the prebattle panel is up | Needs a user-started battle: log its sides' armies at `PreBattlePanelOpen`. | Exact per-unit losses. Fallback: census diffs. |
| **P11** | `calculateLtgd` arguments and attitude writes | Log `vargv` length and `currentFaction?.name` inside the hook. Set `invasionType = 5` toward the CW for one faction at war and watch for 10 turns. | The writes stick. Fallback: forced truce through `setStance(peace)` again on any re-declaration during the truce. |
| **P12** | `BattleSide.success` per side | Log `success` for both sides over a dozen AI battles (PostBattle fires for AI-vs-AI [V]). | Learn which side carries the margin. |
| **P13** | Growth-bonus units | Inject `populationGrowthBonus` +1 on `ss63_folk`, compare `stats().populationGrowth` before and after. | Pick the right value. |
| **P14** | Do villages have a core building? | `s.buildingOfChain("core_building")` on a village. | If not, villages use turmoil or nothing. |

Known engine limits, so that nobody probes them again:
- The game console cannot evaluate Quirrel: use `script_run` files.
- `ui.endTurn()` is refused while a message waits: call `ui.events.clear()` first.
- `Faction.isPlayerControlled` reads false during map load: use `game.localFaction()`.
- `BecomesFactionLeader` fires during DataBuild: gate on `U.mapUp()`.
- `spawnArmy` for the rebel faction crashes.
- A throw at plugin entry kills the whole VM.
- `events.on` throws on an unknown name.
- Quirrel rejects names used before they are declared.

---

## 11. Build order and effort

One "session" here means one Claude working session of about 2-4 hours, including the test-loop runs. Sizes are rough estimates of Quirrel lines.

| Phase | Content | Depends on | Size | Effort |
|---|---|---|---|---|
| **0. Spikes** | P1-P4, P7-P9, P11-P14 in one `dev_hooks.nut` on a new campaign; P6 and P10 with the user | - | ~250 (dev only) | 0.5 session |
| **1. Foundation + 56** | EDB header line; `war.nut` (S1, S4, S5, Fama store); `manpower.nut` (levy, homes); `war_effects.nut`; `war_weariness.nut`; `war_text.nut` start; War button, Ledger (Wars and Provinces tabs); weariness and war letters; `util.battlePending` | P1/P2 outcome | ~1 500 | 2 sessions |
| **2. 63 + 71** | `war_aims.nut`; `school_voice.nut`; `war_council.nut` (before and after the fact); levies; aim rows, revise; Fama effects | 1 | ~1 000 | 1.5 sessions |
| **3. 58** | `treaty.nut`; `peace_terms.nut`; payments; transfers; hostages; grudges and revenge (`calculateLtgd` plus fallback); imposed peace; Treaties tab | 1, 2 (score, aims) | ~1 100 | 2 sessions |
| **4. 69 + 72** | `demob.nut`; Home button + `anchorRow` (and moving unit_upgrade onto it); Muster tab; `homecoming.nut`; `chronicle.record()` | 1 (S3), 3 (lastPeace) | ~600 | 1 session |
| **5. 70** | `claims.nut`; Disputes tab; renounce and buy-out terms; War map mode in `map_overlays`; optional school claims in `school_choice` | 1, 3 | ~500 | 1 session |
| **6. Polish (optional)** | Burden v2 (fallen per province from census and P10); settlement badge; `SS63_Fama` EDCT trait; AI weariness-lite (`wantsPeace` toward the CW when the AI's war is long and losing); native money estimate | 1-5 | ~500 | 1 session |

The total is about 5 000 lines over 8-9 sessions. Phases 1 and 2 already give a playable loop: wars tire the realm, the council and aims shape them, and peace (native) lets it recover.

---

## 12. Test plan (the project test loop; described only, not run)

**Ground rules** (memory: ss63-test-loop):
- Never kill or launch the game while the user is playing. The launch check goes in the SAME command: `if powershell -NoProfile -c "if (Get-Process M2EX -ea 0) {exit 1} else {exit 0}"; then ...launch...; else echo running; fi`. Never truncate `system.log.txt` while the game runs.
- Launch with `M2EX.exe "@mods/SS6.3/default.cfg" --script.run mods/SS6.3/script/dev/autoload_test.lua`. `claude_test.sav` is stale, and saves do not matter, so start a fresh campaign with the click sequence from memory and save it as the new test save (`game.save("claude_war_test")` [D]).
- Each scenario is a temporary `script/ss63/dev_hooks.nut`, which main.nut loads only if it exists. Delete it after the test. The hook drives the steps from `::events.on("campaignTick", ...)` and logs with `error("ss63.wartest: ...")`.
- End turns with `::ui.events.clear(); ::ui.canEndTurn() && ::ui.endTurn()`, retried every 30 ticks. AI turns take about 10 s, so poll the log and the autosave mtime every 2-3 s rather than sleeping.
- Take screenshots with PowerShell `CopyFromScreen` (the display is 3440x1440 at 150% DPI, so use the DPI-aware `shotfull.ps1` from the scratchpad). Take none while the user may be at the PC.
- Judge UI compile only on a clean launch. After a console `script_reload`, UI modules log "Unknown variable [ROBJ_TEXT]", which is a reload artefact.

**Scenarios:**

| Id | Phase | Steps (in the dev hook) | Pass |
|---|---|---|---|
| T0 | 0 | The probe hook P1-P14 | a markers table in the log; decisions recorded in memory |
| T1 | 1 | Baseline scan, then `setStance(war, cw, rohan)` on our turn. Create 6 units in the Krakow garrison and call `manpower.noteLevy(unit, "Krakow_Province")` (createUnit does not fire `UnitTrained`). End 5 turns. Log W, `burden.Krakow_Province`, `bands`, `hasHiddenResource("ss63_ww*")`, `capability(orderBonusFine)`, `publicOrderLastTurn`. Then `setStance(peace)` and end 5 more turns. | The war opens with `attacker = "cw"`; W rises about 2 a turn, then decays 4 a turn; Krakow's band is above an unburdened province's; the flags match the bands; after `game.save` and `game.load`, `::persistent.war` is intact, the flags are re-applied, and the line count per core level is still 8 |
| T2 | 2 | `require("ss63.war_council").openFor("rohan")`; screenshot; call the exported `declare("province", "Halych_Province")` | verdict and votes logged; zeal stored; levy units in the Polonus city garrison, named after the next turn start |
| T3 | 2 | Dev `changeOwner` of the target province to the CW, end a turn | `war:aim` letter; Fama +10; W -15; one revise left |
| T4 | 3 | Write `tally` to force score 46, open the terms window, sign heavy reparations, Kiev ceded (after P9's procedure), a hostage | stance is peace; payments arrive 3 turns running; Kiev is ours with no assert; the hostage `isOffMap()`; a grudge II record; force `ripe`/`force` to now and the revenge war is declared with the urgent letter |
| T5 | 4 | Within the demob window, `u.showInfoScroll()` [D] on a served unit, screenshot the Home button, call `demob.sendHome(u)` | population +men at home; burden down; `devastatedTileCount` down; the unit is gone; one summary letter; refused for a bodyguard and while `battlePending` is faked |
| T6 | 4 | Write laurels for a general standing in his home realm's settlement, end a turn | `ss63_home` on that realm region's CW provinces for 3 turns; letter; `chronicle.entries` has the line |
| T7 | 5 | Dev `changeOwner` of Halych to the CW (Rohan alive), set the flare chance to 1.0, end 2 turns, buy out the claim at peace | dispute recorded; flare flag set and expiring; Rohan's standing drifts; buy-out settles it and charges the treasury |
| T8 | all | Regression: on load, the logs show no `school_boons` "not ours" lines and no `renaissance` "X is not Y" lines (list 0 versus list 1); `letters` per turn stays at 3 or fewer apart from urgent ones | clean |
| T9 | 1-4 | **User-played**: one real battle in a council-backed war (the user starts battles; probes must not need clicks) | the tally, laurels, losses in `pendingW` and the census diff look plausible in the log |

**Pure-logic checks.** A `script/dev/war_logic_check.nut`, loaded by the hook on map ready, calls `score()`, `harshness()`, `bandsFor()` and `vote()` / `verdict()` with hand-made tables and logs expected against actual. This catches arithmetic slips without playing turns.

---

## 13. Decisions for the user

1. **The numbers.** Are the tunables (2.14) and the school stance table (8.1) acceptable as a starting point? Both are Claude's proposals.
2. **Name and lore.** "Council of War" or "the Sejm"? The lore memory flags the Sejm as Claude-invented and unconfirmed.
3. **Visibility.** Should the order penalty show in the building browser, or be hidden (`setCapabilityDisplayRef -2`) and explained only by our badge and the Ledger?
4. **Hard unrest.** At W 80 or more, is turmoil enough, or should riots (`fireDisaster riot`) or a scripted rebellion (`scriptRebel`) be allowed?
5. **Hostages.** Is sending an enemy prince off the map (respawned on return) acceptable?
6. **Revenge wars.** Is a forced revenge war acceptable (a script `setStance(war)` after the grudge ripens and the loser recovers), or should it stay AI-steered only?
7. **AI weariness.** Should AI factions get weariness-lite, so they accept ceasefires more readily (phase 6), or should weariness stay player-only?
8. **Disbanding.** Should demobilisation also hook the native *Disband* (if P6 allows), or keep only the explicit Home button?
9. **School claims.** Is the internal school-claims variant of 70 wanted, or only claims between realms?
10. **Fama and the king.** When the king dies, should Fama halve (the glory was his), feeding the planned end-of-reign verdict (99)?

---

## Appendix A. API names used (checked against `api.d.nut`, 2026-11-18 build)

| Class or namespace | Members used |
|---|---|
| `Campaign` | `diplomacyWith(firstFactionId, secondFactionId)`, `checkStance(relation, first, second)`, `setStance(relation, first, second)`, `isForeverWar(first, second)`, `raiseEvent(...)` (through letters.nut), `getEventCounter` / `setEventCounter`, `fireDisaster(name, eventType, x, y, scale, movie)`, `turnNumber`, `currentFaction`, `year`, `isOpen` |
| `FactionDiplomacy` | `state`, `turnsAtCurrentStance`, `turnsAtWar`, `hasTradeRights`, `tributePerTurn`, `tributeTurnsLeft`, `balance`, `winsInBattle`, `treatiesBroken`, `standing` |
| `Faction` | `money`, `status`, `settlementCount`, `settlement(i)`, `characterCount`, `character(i)`, `characterRecordCount`, `characterRecord(i)`, `armyCount`, `army(i)`, `capital`, `ai` -> `FactionAi.ltgd` -> `FactionLtgd.attitudeTowards(targetFactionId)`, `standingTowards(target)`, `setStandingTowards(target, standing)`, `battleStatsVs(targetFactionId)`, `isNeighbourFaction(other)`, `spawnArmy(...)` (through spawn.nut), `aiStats()` |
| `FactionAttitude` | `invasionType`, `invadePriority`, `desirePoints`, `wantsPeace` |
| `Settlement` | `population`, `populationMax`, `populationMin`, `publicOrderLastTurn`, `stats()`, `capability(capabilityType)`, `turmoil`, `scriptRebel`, `siegeCount`, `hasPort`, `level`, `owner`, `changeOwner(faction, convertGarrison)`, `army`, `createGarrisonArmy()`, `recruitmentOption(i)`, `regionId`, `tileX`, `tileY`, `displayName`, `buildingOfChain(chainName)` |
| `Region` | `name`, `faction`, `settlement`, `isSea`, `neighbourCount`, `neighbour(i)` -> `NeighbourRegion.regionId`, `setHiddenResource(name, enable)`, `hasHiddenResource(name)`, `devastatedTileCount`, `loyaltyFactionId` |
| `Army` | `leader`, `unitCount`, `unit(i)`, `createUnit(typeName, experience, armourLevel, weaponLevel, soldiers)`, `inSettlement()`, `isNavy`, `strength`, `regionId`, `inBattle`, `battleOutcome`, `battleFinished` |
| `Unit` | `name`, `soldiers`, `isMercenary`, `isGeneralUnit`, `general`, `army` (write transfers), `type`, `valid`, `kill()`, `showInfoScroll()` |
| `Character` / `CharacterRecord` | `record`, `isGeneral()`, `settlement`, `bodyguard`, `relocate(x, y)`, `sendOffMap()`; `label`, `isLeader()`, `isHeir()`, `isFamilyMember`, `isChild`, `isAlive`, `character`, `shortName`, `lastName`, `age`, `status`, `isOffMap()`, `addTrait(traitName, level)` |
| `Battle` / `BattleSide` / `battle` | `factionSide(factionId)`, `side(i)`, `sideCount`, `strategyX/Y`; `result`, `success`, `factionCount`, `faction(i)`, `armyCount`, `armySlot(i).army`; `battle.recent()`, `battle.current()`, `battle.sideStrength(index)` |
| `buildings` | `coreBuilding(forCastle)`, `levelCount(building)`, `level(building, index)`, `levelName(level)`, `addCapability(level, chain, capabilityType, value, bonus, condition)`, `capabilityCount(level, chain)`, `capability(level, chain, index)`, `capabilityPayload(node)`, `setCapabilityDisplayRef(node, ref)`, `hiddenResourceCount()` |
| `Enum` | `DiplomaticRelation.{war, peace, alliance}`, `BuildingCapability.{orderBonusFine, happinessBonus, populationGrowthBonus}`, `CharacterType.general` |
| `units` / `stratMap` / `game` | `units.generalUnit(factionId, upgraded)`, `units.get(name)`; `stratMap.region(id)`, `regionCount()`, `findRegion(name)`; `game.campaign()`, `localFaction()`, `factionCount()`, `faction(i)`, `runScriptCommand(command, args)`, `save(path)`, `load(path)` |
| `ui` | `element(name)` (`screenX/Y/Width/Height`), `unitScroll()?.unit`, `settlementScroll()`, `dump()`, `canEndTurn()`, `endTurn()`, `events.clear()`, `hud.screen()`, `hud.tooltip(text)` |
| `events` | `FactionTurnStart`, `PreFactionTurnStart`, `FactionTurnEnd`, `FactionWarDeclared`, `FactionAllianceDeclared`, `UnitTrained`, `UnitDisbanded`, `PostBattle` (through `util.onBattleEnd`), `PreBattlePanelOpen`, `PreBattleWithdrawal`, `OccupySettlement`, `SackSettlement`, `GiveSettlement`, `DiplomacyPanelOpen`, `ScrollClosed`, `calculateLtgd`, `campaignTick`, `campaignMapLoaded`, `unloadCampaign` |

SS6.3 modules reused: `util.nut` (`saved`, `factionNamed`, `ownedProvinces`, `realms`, `mapUp`, `onMapReady`, `onMapOpen`, `onBattleEnd`), `ui_kit.nut`, `spawn.nut`, `letters.nut`, `letters_data.nut`, `letters_world.nut` (`met`, `caps`), `schools.nut`, `school_boons.nut`, `school_choice.nut`, `recruit_groups.nut`, `realm_data.nut`, `revival.nut` (`home`, `gone`), `forest_war.nut`, `chronicle.nut`, `labels.nut`, `unit_names.nut`, `unit_upgrade.nut`, `bodyguards.nut`, `map_overlays.nut`, `region_titles.nut`, `cw_generals.nut`, `school_pools.nut`, `evil_marches.nut`, `expansion_aid.nut`.
