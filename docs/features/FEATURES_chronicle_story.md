# Chronicle and story: implementation design (ideas 19, 81, 98, 99, 18)

Revised 2026-11-19 after user review: the verdict lives entirely in `.nut` scripts (no data or campaign_script
edits), the election is a 3-turn Sejm under a Regent that crowns a generated king from abroad, and the portrait is a
snapshot of the diplomacy view.

Status: **BUILT 2026-11-19** (all five ideas), tested in game by script. What was built, the probe results and the
changes from this design are in section 11; the open decisions of section 10 were taken at their proposed defaults.

| # | Feature | What the player gets | Feasible? | Effort | Biggest risk |
|---|---|---|---|---|---|
| 19 | Chronicle | A "Chronicle" button opens a two-page book: annals by year, the kings, realm portraits, oaths | Yes. Every capture point exists, the book is plain daRg | 3 sessions | Save budget (100 000 entries per `persistent` namespace); `ROBJ_TEXTAREA` untested |
| 99 | End-of-reign verdict | When the king dies: a verdict letter and a page in the book. The verdict sets the successor's mood for 10 years | Yes | 1 session | All in script: order lines added live with `buildings.addCapability` (not saved, re-added on load), Authority written directly; a negative happiness line is unproven |
| 18 | Royal election | The heir rules as "Regent" while the provinces vote over 3 turns; the Sejm crowns a generated foreign prince, his school's chance = its share of the votes; his school gets a crown boon | Mostly | 2 sessions | Spawning the elected man and `setLeader` on him (only tested on a revived horde) |
| 81 | Last wishes | A great general's last letter asks for one concrete thing. Keeping it pays the realm | Yes | 1.5 sessions | When `characterDied` fires and whether `deathType` is set by then (probe) |
| 98 | World portrait | Every 10 years (and on great events) a snapshot of the diplomacy view; the book's World tab steps through them | Yes | 1 session | none: the book redraws map_overlays' Diplomatic mode from stored province owners |

---

## 1. Ground rules for this set

- **Player only, Commonwealth first.** Everything is written for the local player (`::game.localFaction()`), and the
  Commonwealth-specific parts (schools, careers, election) are skipped when the player is someone else. Letters go out
  only through `ss63/letters.nut` `send()` (player-only, 3 per turn, `urgent` bypass).
- **One voice.** All prose reuses `ss63/letters_voice.nut` (per-faction lines `V[f].take/lose/slay/fall/rise/war/...`, the
  stable `hash`/`pick`, `people`/`short`, `sentences`) and `ss63/letters_data.nut` (`FAC`, `CAREER_RANKS`, `COUNCIL`, `cap`).
  New lines go into one new data file (`annals_voice.nut`). Lore rules: past tense for the annals, no em dashes (the
  letters_voice header rule), no metalore (nobody in the world knows why the dead rise, lore.md "The restless dead").
- **The name clash.** `ss63/chronicle.nut` already exists and owns `::persistent.chronicle`. It is not a chronicle: it is
  the rulers/lords name registry that `unit_names.nut` uses for regiment names. Keep its data contract (one line
  changes, see 2.5). The new store is `annals.nut` (`::persistent.annals`); the in-game name stays "Chronicle".
- **CORE / UI split** as in `script/main.nut`: data and rules in CORE modules (event handlers only, no game access at load,
  every handler in try/catch, since a throwing plugin entry kills the VM). Windows in UI modules, required on the first
  campaign map. UI modules never hold state that must survive a save.
- **State** through `U.saved(key, defaults)` (`ss63/util.nut`), one top-level key per module, keyed by character
  `label` strings (`ss63/labels.nut` `ensureLabel`) and internal names. Never game references as keys or values.
- **Cost.** World scans run at most once per player turn (the `letters_world` pattern). UI polls with an `RtPropUpdate`
  element every 30 frames (the `school_choice` pattern), never per frame.
- **Saves do not matter** (memory `ss63-saves-dont-matter`): no migrations. A save without `annals` simply starts the
  book in the year the module first ran.

### 1.1 Verification legend and API table

`V` = declared in `api.d.nut` with this exact name. `U` = already used by a working SS6.3 module. `B` = only found as a
string inside `M2EX.exe` (exists, behaviour untested). `?` = behaviour or payload field unverified: there is a probe in
section 9.

| API | Declared in | Status | Used by |
|---|---|---|---|
| `campaign.raiseEvent(name, title, body, isChoice, x, y, factionIds)` | `Campaign` | V U (`letters.nut`) | all letters |
| `campaign.turnNumber`, `.year`, `.startYear`, `.timescale`, `.isOpen`, `.currentFaction` | `Campaign` | V U | dates |
| `campaign.findCharacterByLabel(label)` ("including in dead factions") | `Campaign` | V | dead kings, nemeses |
| `campaign.settlementByName(name)`, `.settlement(i)`, `.settlementCount` | `Campaign` | V U (`revival.nut`) | wish targets |
| `campaign.setEventCounter(name, v)`, `.getEventCounter(name)` | `Campaign` | V U (`school_boons`, `letters_world`) | moods, honour |
| `campaign.checkStance(::Enum.DiplomaticRelation.war, a, b)` | `Campaign` | V U | war diff, targets |
| `::battle.recent()`, `::battle.sideStrength(i)` -> `{deployed, remaining, ...}` | `battle` | V U (`util`, `battlefield_dead`) | battle digest |
| `Battle.sideCount`, `side(i)`, `strategyX/Y`, `wasAutoResolved`, `conflictType`, `attackingSide` | `Battle` | V | digest |
| `BattleSide.factionCount`, `faction(j)`, `result` (0 lose, 1 draw, 2 win), `success` (0 close .. 3 crushing), `armyCount`, `armyStats(k)` | `BattleSide` | V | digest |
| `BattleArmy.general`, `generalKills`, `generalsKilled`, `unitCount`, `unitStats(u)` | `BattleArmy` | V | fame, avenge |
| `BattleUnit.unit`, `soldiersKilled`, `soldiersLost`, `isGeneralUnit` | `BattleUnit` | V, readable after PostBattle `?` | best regiment |
| `events.on("characterDied", fn(ch))` (lifecycle; ref live inside the handler only) | `events` | V U (`dead_guard.nut`) | deaths |
| `PostBattle` via `U.onBattleEnd` (deduped, fires for AI battles too) | `util.nut` | U | battles |
| `FactionTurnStart` / `FactionTurnEnd` / `PreFactionTurnStart` payload `.faction` | `events` | U | scans |
| `BecomesFactionLeader` payload `.faction`; `.characterRecord` | `events` | U; `?` | reigns |
| `CeasedFactionLeader`, `BecomesFactionHeir`, `CeasedFactionHeir`, `BattleGeneralKilled`, `EscPressed` | `events` | V (names only, payload `?`) | optional hints |
| `OccupySettlement`, `SackSettlement`, `ExterminatePopulation` payload `.settlement` | `events` | V; `?` (`evil_hosts` reads it defensively) | capture hints |
| `UnitTrained` payload `.unit`, `.faction`, `.settlement` | `events` | U (`school_boons`, `unit_names`) | men raised |
| `Character.record`, `x`, `y`, `regionId`, `settlement`, `army`, `faction`, `isGeneral()`, `kill()`, `markedForDeath` | `Character` | V (U most) | deaths, tests |
| `Army.besiegedSettlement`, `unit(i)`, `unitCount`, `leader` | `Army` | V | "take" wish |
| `CharacterRecord.label`, `displayName`, `displayFirstName`, `displayLastName`, `age`, `isAlive`, `deathType`, `deathYear`, `isMale`, `isChild`, `isFamilyMember`, `children()`, `parent`, `isLeader()`, `isHeir()`, `setAsHeir(onlyHeir)` (argument ignored: one heir slot), `status`, `wasLeader`, `authority`, `command`, `traitLevel()`, `addAncillary()`, `removeAncillary()`, `hasAncillary()`, `character` | `CharacterRecord` | V (U most) | everywhere |
| `Faction.leader` (read/write, "runs the full promotion"), `heir` (read/write), `setLeader(rec, replaceExisting)` | `Faction` | V; `setLeader` U (`revival.nut`, horde case only) | election |
| `Faction.battlesWon`, `battlesLost`, `regionsCaptured`, `regionsLost`, `unitsLost`, `unitsRecruited` | `Faction` | V | verdict |
| `Faction.settlementCount`, `settlement(i)`, `money`, `characterRecordCount`, `characterRecord(i)`, `findCharacterByLabel`, `battleStatsVs(id)`, `lastOpponentId`, `id`, `name` | `Faction` | V (U most) | all |
| `Settlement.population`, `stats()` (`publicOrder`, `netIncome`, `populationGrowth`), `buildingCount`, `plagueDeaths`, `turmoil`, `displayName`, `tileX/Y`, `owner`, `army`, `character(i)`, `characterCount`, `createBuilding(level)` | `Settlement` | V | portrait, moods |
| `Region.devastatedTileCount`, `settlement`, `faction`, `name`, `isSea`, `setHiddenResource`, `hasHiddenResource` | `Region` | V (U some) | portrait |
| `::stratMap.region(i)`, `regionCount()`, `findRegion(name)`, `tile(x, y)`; `Tile.regionId` | `stratMap`, `Tile` | V U | places |
| `::game.camera.jumpTo(x, y)` | `game.camera` | V | "map" buttons |
| `::game.save(path)`, `::game.load(path)`, `::game.runConsoleCommand(cmd, args)` | `game` | V (runConsoleCommand U) | tests |
| `::ui.canEndTurn()`, `::ui.showCharacter(ch)`, `::ui.element(name)`, `::ui.dump()` | `ui` | V (U `canEndTurn`, `element`) | modals |
| `require("game.ui").hud.screen()`, `hud.tooltip(text)` | `ui.hud` | U | UI gates |
| `::vnv.ancillary(name).description` / `.effectsDescription` (writable, not saved) | `vnv`, `Ancillary` | V U (`realm_titles`) | (no longer used: the verdict has no ancillary) |
| daRg `ROBJ_TEXT/BOX/SOLID/IMAGE`, `Picture("ui/...png")`, `Behaviors.Button/RtPropUpdate` | daRg | U | all UI |
| daRg `ROBJ_TEXTAREA` + `Behaviors.TextArea`, `ROBJ_9RECT`, `Behaviors.WheelScroll` | daRg | B | paragraphs |

**Not available, checked:** no event or setting vetoes the engine's own succession (the heir is crowned the moment the
king dies; we can only replace him afterwards). `displayEpithet` can only be cleared, so a free-text epithet cannot be
written onto a character. There is no file-write API (only `game.copyFile`), so the `createSaveFile`/`loadSaveFile` hooks
cannot be used to carry the annals as a file. Trigger-event payload fields are not documented anywhere.

**Choosing the heir and custom succession do exist** (the brief assumed not): `Faction.heir` is writable,
`CharacterRecord.setAsHeir(onlyHeir)` exists, `Faction.leader` is writable ("runs the full promotion"), and
`Faction.setLeader(rec, replaceExisting)` does the same as a call. What is missing is a way to hold the crown empty
while the Sejm meets. Workarounds are in 5.4.

### 1.2 Persistence facts and the budget

The engine documents nothing about `persistent` limits. These strings are in `M2EX.exe` (status B):

| Limit | Message in the binary |
|---|---|
| 100 000 entries per namespace | "more than 100000 entries in one `persistent` namespace; the rest were dropped" |
| 64 nesting levels | "table nesting is deeper than 64 levels; that value was dropped" |
| no `null` values | "a nil value cannot be written to `persistent`; that entry was dropped" |
| no functions | "functions cannot be persisted ... keep only data in `persistent`" |
| no references as keys | "a reference used as a table key is dropped on save" |
| string keys at the top | "`persistent` may only have string keys at its top level - one per plugin or subsystem" |
| unknown size caps | "String too large / Array too large / Table too large during deserialization" |

Two consequences for the design:

1. **A `null` inside an array is dropped, which shifts every later element.** Every row writer maps `null` to `""` or `-1`.
2. **It is unknown whether "namespace" means one top-level key (`annals`) or the whole plugin (`ss63`).** The design
   budgets for the worse case: all five features together stay under about 40 000 entries (table below), and probe P1
   measures the real rule. SS6.3 already keeps two full province-owner snapshots (`lettersWorld.owners`,
   `revival.owners`, ~608 each), per-province school records and several per-general label tables, probably a few
   thousand to ~10 000 entries; P1 counts them.

| Namespace | Content | Worst case |
|---|---|---|
| `annals` | rows (cap 2 500 x ~12), `own` snapshot 608, `fame` (cap 400 x 8) | ~34 000 |
| `reigns` | current reign, past reigns (x ~20 fields), election, mood | ~1 000 |
| `wishes` | open (max 3) and done (cap 60) | ~600 |
| `portraits` | per portrait: one packed owner string + factions, colours, stances (~10 + 3 x factions); 50 portraits | ~2 500 |

---

## 2. Shared infrastructure

### 2.1 `ss63/annals.nut` (CORE): the store

One flat row per entry, so a row costs few save slots:

```
::persistent.annals = {
  seq  = 0,          // last entry number, never reused (the book's "new" badge compares it with `read`)
  read = 0,
  rows = [ [seq, turn, year, kind, x, y, a1, a2, ...], ... ],   // chronological
  own  = { "<province>": "<faction>" },   // owner snapshot for the capture diff
  hint = { "<settlement>": "sack" | "occupy" | "exterminate" },  // capture hints from events, cleared by each diff
  fame = { "<label>": [name, school, battles, wins, crushing, losses, lastTurn, mentions] }
}
```

```nut
// ss63/annals.nut - the Chronicle's store and capture (CORE module: event handlers only).
let U = require("ss63.util")
const MAX_ROWS = 2500

// kind -> filter group and importance (3 = never folded away, 1 = folded first)
let KINDS = {
    prologue = { grp = "crown", imp = 3 }, battle = { grp = "war", imp = 2 }, capture = { grp = "land", imp = 2 },
    loss = { grp = "land", imp = 2 }, world = { grp = "world", imp = 1 }, capital = { grp = "world", imp = 3 },
    shadow = { grp = "world", imp = 2 }, realmLost = { grp = "land", imp = 3 }, war = { grp = "war", imp = 2 },
    peace = { grp = "war", imp = 1 }, death = { grp = "deaths", imp = 3 }, fall = { grp = "world", imp = 3 },
    rise = { grp = "world", imp = 3 }, restored = { grp = "world", imp = 2 }, rank = { grp = "crown", imp = 3 },
    title = { grp = "crown", imp = 2 }, school = { grp = "crown", imp = 2 }, meet = { grp = "world", imp = 1 },
    reign = { grp = "crown", imp = 3 }, wish = { grp = "deaths", imp = 3 }, portrait = { grp = "realm", imp = 1 }
}

function S() {
    return U.saved("annals", { seq = 0, read = 0, rows = [], own = {}, hint = {}, fame = {} })
}

local version = 0 // bumped on every add; the book polls it (not saved: the book rebuilds after a load anyway)

// the oldest row of the lowest importance goes first; importance 3 rows are kept for the whole campaign
function fold(st) {
    foreach (imp in [1, 2]) {
        foreach (i, row in st.rows) {
            if ((KINDS?[row[3]]?.imp ?? 1) == imp) {
                st.rows.remove(i)
                return
            }
        }
    }
}

// args: strings or integers only. persistent DROPS a null inside an array, which would shift every later argument.
function add(kind, args, x = -1, y = -1) {
    let c = ::game.campaign()
    if (c == null || !c.isOpen || !U.mapUp())
        return -1
    let st = S()
    st.seq++
    let row = [st.seq, c.turnNumber, c.year.tointeger(), kind, x ?? -1, y ?? -1]
    foreach (a in args)
        row.append(a ?? "")
    st.rows.append(row)
    if (st.rows.len() > MAX_ROWS)
        fold(st)
    version++
    return st.seq
}
```

Read API: `rows()`, `count()`, `seq()`, `version()`, `markRead()`, `unread()`, `KINDS`, `fameOf(label)`, `recentBattles()`.

### 2.2 `ss63/annals_voice.nut`: text built from letters_voice

Rows store facts, not prose. The text is composed when a page is shown, through the same hash-picked openers and
per-faction lines the letters use. Three reasons: saves stay small, the wording can be revised later and old entries
re-render in the new voice (the letter voice was rewritten on 2026-11-16), and the same event always reads the same
because `VO.pick` is a stable hash.

```nut
// ss63/annals_voice.nut - text for the annals (data plus small composers, no game access).
let VO = require("ss63.letters_voice")   // needs `sentences` added to its return table (see below)
let T = require("ss63.letters_data")

function thousands(n) {      // 3200 -> "3,200"
    local s = $"{n}"
    local out = ""
    while (s.len() > 3) {
        out = "," + s.slice(s.len() - 3) + out
        s = s.slice(0, s.len() - 3)
    }
    return s + out
}

// row: [seq, turn, year, "capture", x, y, province, city, was, now, taker, how]
let TAKE_T = [@(c) $"{c} Taken", @(c) $"The Taking of {c}", @(c) $"{c} Under the White Eagle"]
let TAKE_OPEN = [
    @(c, who, was) $"{c} opened its gates to {who}."
    @(c, who, was) $"{who} took {c} from {VO.people(was)}."
    @(c, who, was) $"{T.cap(VO.people(was))} lost {c} to {who}."
]
function capture(row) {
    let c = row[7]
    let k = [c, row[8], row[2]]
    let who = row[10] != "" ? row[10] : "the army of the Commonwealth"
    return { title = VO.pick(TAKE_T, k)(c), body = VO.sentences([
        VO.pick(TAKE_OPEN, k)(c, who, row[8]),
        row[11] == "sack" ? $"The city was sacked, and the chroniclers have left the rest unwritten." : "",
        VO.voice(row[9]).take(c)]) }          // "The Commonwealth took {c} and, as is its custom, offered ..."
}

// letters_world's composers return { title, body } already; the annals only add the year in front
function capital(row) {
    return VO.capitalFell(row[7], row[8], row[9])
}

let COMPOSERS = { capture, capital /* , battle, loss, death, fall, rise, rank, reign, wish, portrait ... */ }

function compose(row) {
    let f = COMPOSERS?[row[3]]
    return f == null ? { title = row[3], body = "" } : f(row)
}

return { compose, thousands }
```

Reused as-is (all in the module's `return` table today): `VO.capitalFell`, `VO.shadowTook`, `VO.regionLost`,
`VO.lastCity`, `VO.meet`, `VO.defeated`, `VO.finalDefeat`, `VO.slaughtered`, `VO.rise`, `VO.restored`, `VO.pick`,
`VO.hash`, `VO.people`, `VO.short`, `VO.voice(f).take/lose/slay/fall/war/warOn`, and from letters_data `T.cap`,
`T.RANK_UP.own`, `T.CAREER_RANKS`, `T.REGION_TITLE_B`, `T.SCHOOL_OPENS_B`.

Not exported today, so `letters_voice.nut` must add them to its `return`: `sentences`, `NUMBER`, `FIELD_TITLES` and
`FIELD_OPEN`. `VO.field()` itself cannot be used for ordinary battles: it always appends a "the dead will rise" or "the
ground stays still" sentence, which belongs only to the famous battlefields (B1). The annals use its titles and openers
(already past tense) with `VO.people(faction)` for the names, since the annals know the faction ids.

New data in `annals_voice.nut`, one table per school (people keys from `cw_generals.schoolOf`: Polonus, Romanus,
Britonus, Burgensis, Renaissance, Nativus). These are the Commonwealth's own lines, which `letters_voice` lacks
(its Commonwealth voice is a single bland line per slot):

| Slot | Example (Polonus) | Used by |
|---|---|---|
| `take(c)` | "The hussars of the Polonus banners rode into {c} with their wings rattling." | captures |
| `field` | "The hussars rode the survivors into the river." | battles |
| `obit(name)` | "The hussars rode past his grave with their lances lowered." | deaths |
| `wish(clause)` | "Sire, if this reaches you, the hussars have carried me home on my shield. One thing I ask: {clause}." | 81 |
| `report(region)` | "The starosta of {region} writes:" | 98 |
| `crown` | "The szlachta threw their caps in the air." | 18 |

Romanus answers with eagles and the Senate, Britonus with guns and a viceroy, Burgensis with ledgers and guildhalls,
Native with elders. This text needs one wording pass with the user (lore is co-written; flag anything invented).

### 2.3 The battle digest

`U.onBattleEnd(name, fn)` already hands each battle out once (PostBattle fires twice for some). Four consumers need the
same facts (annals, fame, portraits, wishes), so `annals.nut` builds one digest and keeps the last few in a module-level
list (not saved):

```nut
local recent = []   // the last 8 digests, for characterDied and the wishes (not saved)

function digest(b) {
    let me = ::game.localFaction()?.name ?? ""
    let d = { turn = ::game.campaign().turnNumber, x = b.strategyX, y = b.strategyY, auto = b.wasAutoResolved,
        kind = b.conflictType, mine = -1, sides = [] }
    for (local i = 0; i < b.sideCount; ++i) {
        let s = b.side(i)
        let str = ::battle.sideStrength(i)
        let facs = []
        for (local j = 0; j < s.factionCount; ++j)
            facs.append(s.faction(j)?.name ?? "slave")
        if (facs.indexof(me) != null)
            d.mine = i
        d.sides.append({ facs, result = s.result, success = s.success, men = str.deployed, left = str.remaining, gens = [] })
    }
    let LW = require("ss63.letters_world")      // playerEyes / nearEyes: the 15-tile guard, exported (2.5)
    if (d.mine < 0 || !LW.nearEyes(LW.playerEyes(::game.localFaction()), d.x, d.y))
        return d                                 // not the player's battle: no labels
    foreach (i, side in d.sides) {
        let s = b.side(i)
        for (local k = 0; k < s.armyCount; ++k) {   // [label, name, faction]: labelled now so a nemesis can be found later
            let g = s.armyStats(k)?.general?.record
            if (g != null)
                side.gens.append([require("ss63.labels").ensureLabel(g), g.displayName ?? "", g.faction?.name ?? ""])
        }
    }
    d.player <- true
    return d
}
```

The player-side test also checks the battle tile is within 15 tiles of one of the player's characters or settlements:
`letters_world` learnt on 2026-11-18 that the side lists alone are not trustworthy. Export its `playerEyes`/`nearEyes`
rather than copying them. Labels are only assigned for battles the player fought, so the label counter does not run
up on the dozen AI autoresolves of every round.

### 2.4 Fame

`annals.fame[label]` is updated from each player digest: battles, wins (`result == 2`), crushing wins (`success == 3`),
losses, and `mentions` (every row that names him). It answers three questions: is this dead general "great" (81), who
is the most famous man of a region (98), and how much military merit an election candidate has (18). The cap is 400:
when it is full, the entries of the longest-dead generals with fewer than 3 mentions go first.

### 2.5 Small changes to existing modules

| File | Change | For |
|---|---|---|
| `script/main.nut` | CORE: `ss63.annals`, `ss63.reigns`, `ss63.last_wishes`, then `ss63.world_portrait` AFTER `ss63.letters_world` (handlers run in registration order, so the portrait sees the letters already sent this turn). UI: `ss63.chronicle_book` after `ss63.map_overlays`, `ss63.election` after `ss63.school_choice` | all |
| `ss63/letters.nut` | `room()` = `MAX_PER_TURN - count` this turn; option `low = true`: send only if `room() >= 2` (the optional decade portrait letter) | 98 |
| `ss63/map_overlays.nut` | export `mapView(colourFn, labels)` (the flat map body) and the Diplomatic `colourFnFor`, so the book can draw a portrait | 98 |
| `ss63/realm_titles.nut` | `applyAll()`: while `reigns.pending()` is set, the leader is shown as "Regent <name>" | 18 |
| `ss63/cw_generals.nut` | export `markNamed(label)`: a generated king keeps the name he was given | 18 |
| `ss63/letters_voice.nut` | add `sentences`, `NUMBER`, `FIELD_TITLES`, `FIELD_OPEN` to the `return` table (no behaviour change) | 19 |
| `ss63/chronicle.nut` | `p.born[label] <- true` becomes `p.born[label] <- realmRegionAt(c.regionId) ?? ""` (still truthy for the `in` test; `unit_names` never reads `born`), so a general's home realm region is known | 81 |
| `ss63/letters_world.nut` | `annals.add(...)` next to the letters for: own rank change (`scanRanks`), region title (`regionTitle`, C1), school established (C2), first contact (D1), original capital (A2), Shadow capture (D3), region lost (E1). Export `playerEyes`/`nearEyes` | 19 |
| `ss63/revival.nut` | `annals.add` in `sendNews` (only news that is actually sent: the faction is still dead), `rise()`, `endRevolt()` | 19 |
| `ss63/school_boons.nut` | in `apply()`: the crown boon (+1 tier for the king's school, its penalty lifted); one extra `status()` line for the map legend | 18 |
| `ss63/school_choice.nut` | `sync()` waits while the election window is open (two modals never stack) | 18 |
| `ss63/ui_kit.nut` | `sideSlotPos(slot)` (the button geometry from `map_overlays.btnPos`, moved here), `wrap(text, chars)`, a `modal` Watched both modals check | 19, 18 |
| `ss63/events_panel.nut` | a "Chronicle" link in the panel header (past next to upcoming) | 19 |
| `ss63/dead_guard.nut` | after it re-creates a dead general's bodyguard, call `last_wishes.guardLeft(label, unitName, army)` | 81 |

### 2.6 Effects stay in script (no data edits for rules)

**Rule (user, 2026-11-19):** every rule of this set lives in `.nut` files, so a fix or a retune never needs a new
campaign. `campaign_script.txt` is baked into the save when a campaign starts and does not reload, so nothing here goes
into it. The order effects are not EDB text either: they are added live from script.

| Effect | How, from script | Status |
|---|---|---|
| +2 / +1 order for 10 years (verdict moods, kept wishes) | `buildings.addCapability(level, chain, <happiness entry of Enum.BuildingCapability>, n, true, "factions { commonwealth, } and event_counter ss63_mood_golden 1")` on every level of `core_building` and `core_castle_building`, run from a `U.onMapReady` handler every time a campaign is loaded. The edit is live and **not saved** (api.d.nut 8330), so the script owns it; `campaign.setEventCounter` switches it on and off and IS saved | V; the enum key name and a negative value: probe P7 |
| Authority +1 / -1 / -2 on the new king | `CharacterRecord.authority` is read/write (api.d.nut 1761): add on, take off at expiry, both from `::persistent.reigns.mood` | V |
| Turmoil in the worst provinces | `Settlement.turmoil += 2` | V |
| Epithet and verdict text | `displayName` / the realm title, re-applied on load by `realm_titles.applyAll` (not saved) | V |

So the verdict needs **no** EDB, EDA or text-file edit and no legacy ancillary. The only file outside `script/` is
art:

| File | Edit | For |
|---|---|---|
| `data/ui/ss63/chronicle_book.png` | parchment two-page spread, from `_session_tools/gen_chronicle_art.py` (PIL, like `gen_region_map_bg.py`) | 19 |
| optional: a script-only `ss63_memorial` building chain | for per-city memorials (81). See 6.4 | 81 |

---

## 3. Idea 19: the Chronicle

### 3.1 What the player sees

A **Chronicle** button sits in the button stack next to Schools / Diplomatic / Regions / Core (slot 4). It opens a
leather-and-parchment book over the map with four bookmarks:

- **Annals:** the campaign year by year, two pages per spread. Each entry has the year ("2143 PDI"), a short title and two
  to four sentences in the letters' voice, past tense. Filter chips: All, War, Land, Deaths, Crown, World, Great events
  only. A strip of decade buttons and the current reign's name run along the bottom. Entries with a place have a small
  [map] button (`game.camera.jumpTo`).
- **Reigns:** every king with his years, epithet and verdict stars; the open page is the verdict of the selected reign
  (idea 99) and the elections (idea 18).
- **World:** the diplomacy-view portraits, one map per portrait year (idea 98).
- **Oaths:** the last wishes, open, kept and broken (idea 81).

The button shows a gold dot while there are unread entries. The first page is a prologue built from lore.md: "Here
begins the Chronicle of the Rzeczpospolita, kept from the year 2137 PDI. The Commonwealth was pulled into this world
from an Earth that was dying, and came to rest on the Baltic coast around Thorn and Gdańsk..."

### 3.2 What gets written

| Kind | Source (file: function) | When | Importance | Example |
|---|---|---|---|---|
| `battle` | `annals` digest (`U.onBattleEnd`) | a player battle with 600+ men deployed in all, or any siege/sally, or a general killed | 2 (3 if crushing either way) | "The Battle of Toruń. Near Toruń the Tanarukk met Porucznik Jan Grabowski and were cut to pieces. Of 3,200 men the Commonwealth lost 640; the Tanarukk left 2,100 on the field." |
| `capture` / `loss` | `annals` owner diff | the player took or lost a settlement | 2 | "Elbing Taken. Elbing opened its gates to Porucznik Jan Grabowski. The Commonwealth took Elbing and, as is its custom, offered its people a place in the Sejm." |
| `capital` | `letters_world.onCaptured` (A2) | an original capital fell anywhere | 3 | `VO.capitalFell` text |
| `shadow` | `letters_world.onCaptured` (D3) | undead / Hell Host / beastmen took a city | 2 | `VO.shadowTook` text |
| `realmLost` | `letters_world.scanOwners` (E1) | the player lost a whole realm region | 3 | `VO.regionLost` text |
| `war` / `peace` | `annals` stance diff | the player went to war or made peace with a met faction | 2 / 1 | "War with the Tanarukk. " + `VO.voice("tanarukk").warOn` |
| `death` | `annals` (`characterDied`, confirmed next tick) | a great Commonwealth general died (6.2 test) | 3 | "Hetman Polny Stanisław Grabowski fell at the Battle of Kowno, at the head of his company. He had won 14 battles." |
| `fall` / `rise` / `restored` | `revival.nut` | defeats, final defeats, slaughters, revivals | 3 / 3 / 2 | `VO.defeated`, `VO.rise`, ... |
| `rank` | `letters_world.scanRanks` (own faction) | the Commonwealth rose or fell a realm rank | 3 | `T.RANK_UP.own` text |
| `title`, `school` | `letters_world` C1, C2 | region title granted, school established | 2 | `T.REGION_TITLE_B`, `T.SCHOOL_OPENS_B` |
| `meet` | `letters_world` D1 | first contact | 1 | `VO.meet` text |
| `reign` | `reigns.nut` | coronation, verdict, election | 3 | 4.1 / 5.1 |
| `wish` | `last_wishes.nut` | made, kept, broken | 3 | 6.1 |
| `portrait` | `world_portrait.nut` | each portrait taken (one line: "The world as it stood in 2160") | 1 | 7.1 |

Nothing is written for battles between two AI factions unless they made a famous battlefield near the player
(`letters_world.battlefield`, B1). The book is the Commonwealth's chronicle, not a world log.

### 3.3 Capture: why each path

- **Captures** come from an owner diff that `annals` runs at the player's `FactionTurnEnd` and again at their
  `FactionTurnStart` (the `revival.snapshot` technique; two passes over ~608 regions per round). The end-of-turn pass
  dates the player's own captures in the right year; the start pass catches what the AI took during the round. The
  `OccupySettlement`/`SackSettlement`/`ExterminatePopulation` events are only used as hints (sack or occupy), read
  defensively (`p?.settlement ?? p?.region?.settlement`, the `evil_hosts.nut` pattern), because their payload fields
  are unverified. The taker's name is the first character standing in the settlement (`Settlement.character(0)`,
  `letters_world.occupierName`).
- **Battles** come from `U.onBattleEnd`, which is tested (`battlefield_dead`, `dead_guard`). One digest per battle (2.3).
- **Deaths** come from `characterDied(ch)`: inside the handler the reference is still live, so the name, career level,
  title, school and tile are copied out at once. Whether `deathType` is already set there is unknown, and the event
  fires "for any reason", so the row is written on a later `campaignTick`, after re-reading the record through
  `campaign.findCharacterByLabel(label)`. Only real deaths count (`::Enum.DeathType.diedInBattle`, `diedNatural`,
  `assassinated`, `executed`, `executedPrisoner`, `plague`, `poisoned`, `starvation`, `sunk`, `diedInDisaster`); not
  `retired`, `disbanded`, `bribed`... If the record is already gone, a battle death is inferred from a digest on the
  same turn within 2 tiles.
- **Letters world / revival**: one `annals.add` beside each existing `L.send`, with the same arguments the composer gets.
  The row is written even when the letter itself is dropped by the 3-per-turn cap, so the book misses nothing.
- **Wars**: a stance diff at the player's turn start (`checkStance(war, me, f)` for every met faction, ~30 checks),
  because the `FactionWarDeclared` payload is unverified and does not cover the player's own wars anyway.

### 3.4 Row arguments per kind

| Kind | `a1 ...` after `[seq, turn, year, kind, x, y]` |
|---|---|
| `battle` | place, winnerFaction, loserFaction, menWinner, lostWinner, menLoser, lostLoser, success, cwGeneral, enemyGeneral, conflictType, cwWon (0/1) |
| `capture` / `loss` / `world` | province, city, wasFaction, nowFaction, takerName, how |
| `death` | label, name, rankName, school, deathType, place, age, wins, killerFaction |
| `fall` | victim, killer, kind (`defeat`/`final`/`slaughter`), holder |
| `reign` | sub (`crowned`/`verdict`/`election`), label, name, epithet, tier, score, school, votes |
| `wish` | sub (`made`/`kept`/`broken`), wishId, who, name, wishKind, targetName |

### 3.5 Paging

- The filter decides which rows are in play. Height is estimated per row without composing it: 2 lines for the date
  and title plus a per-kind body estimate (battle 4, capture 3, death 4, reign 5...). Pages are filled to
  `LINES_PER_PAGE`, two pages per spread.
- Only the visible spread is composed, and composed text is cached by `seq` in a module-level table that
  `unloadCampaign` clears. Opening a 2 500-row chronicle therefore composes about 12 entries, not 2 500.
- Page geometry, at 1080p units: book 1440 x 880, pages 620 wide, body font 15 (`makeTxt(15)`). That gives about 70
  characters a line and 30 lines a page.
- Wrapping: `ROBJ_TEXTAREA` with `behavior = Behaviors.TextArea` exists in the binary but has never been used in this
  mod (probe P2). The fallback is `ui_kit.wrap(text, 70)`, a word wrapper using `indexof`/`slice`, with one `ROBJ_TEXT`
  per line. UTF-8 letters count as two, which only makes lines a little short.

### 3.6 The book: attach point and look

Attach: our own button at `sideSlotPos(4)`. On ultrawide that is the vertical stack left of the bottom-left panel,
y = 48 + 4 x 30 = 168 inside the 240-high panel. On 16:9 it is the row above the frieze. This is the same geometry as
`map_overlays.modeBtn`, and no native element is needed. Opening the book closes the map panel
(`require("ss63.map_overlays").mapOn.set(false)`) and the reverse. A dim full-screen layer (`ROBJ_SOLID`, `0x90000000`,
`stopMouse`) closes the book when clicked; `hud.screen() != "campaign"` closes it too (the `map_overlays.sync` rule).
Esc through the `EscPressed` trigger is optional (unverified; it may also open the game menu).

```
+================================================================================================+
| (ANNALS) (REIGNS) (WORLD) (OATHS)        THE CHRONICLE OF THE COMMONWEALTH              [Close] |
+-----------------------------------------------+------------------------------------------------+
| [All] [War] [Land] [Deaths] [Crown] [World]   |                                                |
| [ ] Great events only                         |  2143 PDI                                      |
|                                               |  ELBING TAKEN                                  |
|  2141 PDI                                     |  Elbing opened its gates to Porucznik Jan       |
|  THE BATTLE OF TORUN                          |  Grabowski. The Commonwealth took Elbing and,   |
|  Near Torun the Tanarukk met Porucznik Jan    |  as is its custom, offered its people a place   |
|  Grabowski and were cut to pieces. Of 3,200   |  in the Sejm.                           [map]   |
|  men the Commonwealth lost 640; the Tanarukk  |                                                |
|  left 2,100 on the field. The hussars rode    |  2143 PDI                                      |
|  the survivors into the river.         [map]  |  THE LAST LETTER OF GRABOWSKI                  |
|                                               |  "Sire, if this reaches you, the hussars have  |
|  2142 PDI                                     |  carried me home on my shield. One thing I     |
|  WAR WITH THE TANARUKK                        |  ask: take Kowno."                      [map]   |
|  ...                                          |                                                |
+-----------------------------------------------+------------------------------------------------+
| [<< 2137] [< Prev]       folios 7-8 of 64       [Next >] [2160 >>]   Reign of Wladyslaw (2137-) |
+================================================================================================+
```

Colours: parchment art or a fill of `0xFFE6D7B0`; ink `0xFF2A2018` (the base HUD's `INK`); faded ink `0xFF6A5E52`;
red rubric `0xFF8E2A1E` for year headers; gold `0xFFB89A5A` borders. Opaque fills only (`map_overlays`: daRg colours
are premultiplied, so translucent fills wash out). A spread draws about 60 items, far below the panel item budget that
hurt the map (`ITEM_BUDGET = 5000`).

Module skeleton (`ss63/chronicle_book.nut`, UI), in the shape of `map_overlays.nut` and `school_choice.nut`:

```nut
let { sw, sh, flex, Picture } = require("daRg")
let Behaviors = require("daRg.behaviors")
let { Watched } = require("frp")
let { hud } = require("game.ui")
let A = require("ss63.annals")
let AV = require("ss63.annals_voice")
let { px, makeTxt, makeBtn, sideSlotPos, wrap } = require("ss63.ui_kit")

let visible = Watched(false)
let bookOn = Watched(false)
let tab = Watched("annals")        // annals | reigns | world | oaths
let filter = Watched("all")
let spread = Watched(0)
let pages = Watched([])            // [[row index ...] per page], rebuilt on open / filter / new rows
let unread = Watched(false)
let bg = Picture("ui/ss63/chronicle_book.png")
local frame = 0
local seenVersion = -1
let cache = {}                     // seq -> { title, body lines }; cleared on unloadCampaign

function sync() {                  // RtPropUpdate: campaign screen, new rows, unread dot
    let show = hud.screen() == "campaign"
    if (show != visible.get()) {
        visible.set(show)
        if (!show)
            bookOn.set(false)
    }
    if (show && ++frame % 30 == 0 && A.version() != seenVersion) {
        seenVersion = A.version()
        unread.set(A.unread() > 0)
        if (bookOn.get())
            pages.set(paginate(filter.get()))
    }
    return {}
}
// ... paginate(), entryView(row), spreadView(), tabs, the slot-4 button ...
function openBook(which = "annals") {
    tab.set(which)
    pages.set(paginate(filter.get()))
    spread.set(pages.get().len() > 0 ? (pages.get().len() - 1) / 2 : 0) // open at the latest spread
    bookOn.set(true)
    A.markRead()
}
return { root, openBook, bookOn }
```

### 3.7 Limits and risks (19)

| Risk | Handling |
|---|---|
| Save budget (1.2) | caps, flat rows, folding; probe P1 decides `MAX_ROWS` (2 500, or 1 200 if the limit is per plugin) |
| `ROBJ_TEXTAREA` untested (B) | manual wrap fallback; probe P2 |
| Polish letters in daRg text (Toruń): never tested in a daRg panel (map labels use ASCII names) | probe P2; fallback ASCII fold (ą->a ...) for the book only |
| `battle.recent()` side lists unreliable far from the player (`letters_world`, 2026-11-18) | the 15-tile guard (2.3) |
| One extra owner snapshot (608 entries) | acceptable; it could later share `lettersWorld.owners` |
| A capture that changes hands twice between diffs is missed | accepted; the book is not a ledger |

---

## 4. Idea 99: the end-of-reign verdict

### 4.1 What the player sees

When the king dies, the Chronicle judges his reign. A letter (picture `the_book_of_sentences`, `urgent`) reaches the
player on their next turn, before the election:

> **The Judgement of the Chronicle**
> Here ends the reign of Władysław Grabowski, King of Poland, 2137 to 2158 PDI. In twenty-one years he won 34 battles and
> lost 9, took 12 provinces and lost 2, and saw the Duchy become a Kingdom. 18,400 of his men did not come home.
> The chroniclers call him Władysław the Conqueror. His successor inherits a hopeful realm.

The Reigns page shows the full breakdown. The verdict gives the late king an epithet and stars, and sets the
**successor's starting mood** for 10 turns (10 years):

| Score | Tier | Successor's mood (10 turns) | Typical epithets (strongest part decides) |
|---|---|---|---|
| 45+ | Glorious | Golden: +2 order in every Commonwealth settlement; the new king +1 Authority | the Great, the Conqueror |
| 15 to 44 | Good | Hopeful: +1 order | the Builder, the Victorious, the Just |
| -14 to 14 | Middling | Steady: nothing | the Steady (or no epithet) |
| -44 to -15 | Troubled | Doubted: the new king -1 Authority, lifted early after 3 victories | the Unlucky, the Hesitant |
| -45 or less | Disastrous | Bitter: Authority -2; +2 turmoil in the three lowest-order provinces; -1 order if P7 allows a negative line | the Lackland, the Last |

**With the election (18):** the mood starts when the elected king is crowned, 3 turns after the death. If his
school is the late king's school, the mood applies in full ("the crown stays with his school; so do the people's hopes
and grudges"). If another school's man wins, every mood is halved, good or bad ("the Sejm chose a new broom"). The
player's backing in the Sejm (5.2) is how he leans on that after a bad reign.

**All of it is script** (2.6): the score, the tiers, the durations and the effects are constants and code in
`reigns.nut`, so a retune applies to a running campaign on the next load.

### 4.2 How it works

State (`::persistent.reigns`, module `ss63/reigns.nut`, CORE). No field may be called `base` or `from` (memory: Quirrel
keywords).

```
::persistent.reigns = {
  cur  = { label, name, school, t0, y0, snap = { bw, bl, rc, rl, ul, ur, prov, pop, rank, seq } },
  past = [ { label, name, school, t0, t1, y0, y1, score, tier, epithet, parts = [land, crown, war, blood, realm, honour] } ],
  pending = null,          // the interregnum: { stage = "verdict" | "election", dead, regent, turn0, session, cands, votes, voted, backs }
  mood = { tier = "", until = -1, half = false, auth = 0 },
  king = { label = "", school = "" },   // the elected king's school: the crown boon (18)
  applying = false         // our own setLeader is running: its BecomesFactionLeader is not a new reign
}
```

- **Reign start:** on the first map ready (`U.onMapReady`) and on each new reign, `cur.snap` is taken:

```nut
function snapshot(f) {
    local pop = 0
    for (local i = 0; i < f.settlementCount; ++i)
        pop += f.settlement(i)?.population ?? 0
    return { bw = f.battlesWon, bl = f.battlesLost, rc = f.regionsCaptured, rl = f.regionsLost, ul = f.unitsLost,
        ur = f.unitsRecruited, prov = f.settlementCount, pop, rank = ::persistent?.realms?.commonwealth?.rank ?? 0,
        seq = require("ss63.annals").seq() }
}
```

- **Reign end:** `BecomesFactionLeader` for the Commonwealth, gated on `U.mapUp()` because the event also fires during
  DataBuild (memory `ss63-realms`). Fallback: at each Commonwealth `FactionTurnStart`, `f.leader.label != cur.label`.
  Skipped while `applying` is true.
- **The dead king:** `campaign.findCharacterByLabel(cur.label)` gives `deathType`, `deathYear` and `age`. A record that
  is gone counts as died naturally; a living one means the crown changed hands some other way (title "abdicated").
- **Score:** the deltas of the faction counters (all V on `Faction`), plus the annals rows since `snap.seq`:

| Part | Measure | Points (capped) |
|---|---|---|
| Land | `regionsCaptured` - `regionsLost` deltas | +3 per province gained, -4 per province lost, cap +-40 |
| Crown | realm rank delta (`::persistent.realms.commonwealth.rank`, `realm_titles.nut`) | +12 a rank, -15 a rank lost |
| War | `battlesWon` - `battlesLost` deltas; crushing wins and defeats from annals `battle` rows | +1 a net win, +3 a crushing win, -3 a crushing defeat, cap +-30 |
| Blood | men lost per year of reign: the Commonwealth's losses summed from the annals `battle` rows (`unitsLost` delta as the fallback, it counts units, not men) | 0 to -20 |
| Realm | population change (sum of `Settlement.population`) | +-1 per 2 %, cap +-20 |
| Disgrace | annals: original capital lost, `realmLost` rows | -25 / -8 each |
| Honour | wishes kept / broken during the reign (81) | +4 / -4 |
| Length | reign of under 3 years | whole score x 0.5 ("a brief reign") |

- **Mood:** `campaign.setEventCounter("ss63_mood_golden", 1)` (or `_hopeful`) switches the order lines that
  `reigns.nut` adds live on every load (2.6), and the counter is cleared at `mood.until`. Authority: `rec.authority += n`
  on the new king, recorded in `mood.auth` so exactly that much is taken off at expiry (or if he dies first). Turmoil:
  `Settlement.turmoil += 2` (V; "the add_settlement_turmoil counter").
- **Epithet:** stored on the reign record and used by the annals, the Reigns page and `chronicle.rulers` (the
  cavalry-name source in `unit_names.nut` may say "Chorągiew Króla Władysława" as now; adding the epithet there is
  optional).
- **AI Commonwealth:** verdicts are still written (cheap) but no mood is applied.

### 4.3 The Reigns page

```
+-----------------------------------------------+------------------------------------------------+
| THE KINGS OF THE COMMONWEALTH                 |  THE JUDGEMENT OF THE CHRONICLE                |
|                                               |  Wladyslaw Grabowski, called the Conqueror      |
|  Wladyslaw the Conqueror  2137-2158   *****   |  King of Poland, 2137 to 2158 PDI (21 years)    |
|  Kazimierz the Steady     2158-2171   ***     |                                                |
|  Marcus the Unlucky       2171-2174   **      |  Land    +12 provinces, -2              +28    |
|  > Edward (reigning)      2174-               |  Crown   Duchy -> Kingdom               +12    |
|                                               |  War     34 won, 9 lost, 5 crushing     +30    |
|  ELECTIONS                                    |  Blood   18,400 men (876 a year)         -9    |
|  2158  Henryk of Thornwald, 45% (Polonus)    |  Realm   people +38%                    +19    |
|  2171  Marcus Valerius, 36% (Romanus)        |  Honour  2 wishes kept, 1 broken         +4    |
|  2174  Edward Percy, by acclamation          |  ---------------------------------------------  |
|                                               |  GLORIOUS (84). His heir inherited a golden     |
|                                               |  realm: +2 order for 10 years, +1 Authority.    |
+-----------------------------------------------+------------------------------------------------+
```

### 4.4 Limits and risks (99)

| Risk | Handling |
|---|---|
| Do the Faction counters count autoresolves and sieges? | probe P5 logs them across a few battles; the annals' own counts are the fallback |
| A negative happiness capability may be refused | probe P7; fallback: law capability lines plus script turmoil |
| When a live capability line with an `event_counter` condition is re-evaluated | probe P7; the SS policy lines show the counter path works, expect the next turn |
| The capability lines are gone after a load until the script re-adds them | added in `U.onMapReady`, before the first turn can end |
| The dead king's record may be purged | fall back to the data copied at reign start |
| A setLeader by the election looks like a new reign | the `applying` flag, and the label check |
| The Regent's accession looks like a new reign | it is: the verdict runs on the dead king; the Regent's own "reign" is not judged (stage `election`) |

---

## 5. Idea 18: the royal election

Revised 2026-11-19 (user design): the engine crowns its heir as usual, but he only holds the crown as **Regent**. The
Sejm then votes over **3 turns**, and the king it elects is a **new, generated man from abroad**, as the
Commonwealth's elected kings historically were (Henri de Valois, Stefan Batory, Zygmunt Waza, August of Saxony). The
more of the realm a school holds, the more votes it has, and the likelier its candidate wins. The player watches and
can nudge; he does not pick.

### 5.1 What the player sees

**Turn 0, the king dies.** The engine crowns its heir at once (nothing can stop that). From the next tick he is shown
as **"Regent"** everywhere the realm title would stand: `Regent Kazimierz Grabowski` instead of `Król Polski Kazimierz
Grabowski`. The verdict letter (section 4) goes out on the player's next turn, followed by the summons:

> **The Sejm Is Summoned**
> The throne is empty. Kazimierz Grabowski holds the realm as Regent until the Sejm has chosen. Envoys have gone abroad:
> four princes will stand. The provinces vote over the next three years.

**Turns 1 to 3, the vote.** The **Election Sejm** window opens on turn 1 (like the school prompt) and is reachable from
the Reigns bookmark afterwards. Each turn one third of the provinces cast their votes, so the bars grow over three
turns:

```
+==========================================================================================+
| THE ELECTION SEJM OF 2158 PDI                     second session of three                |
| Regent: Kazimierz Grabowski. 212 of 318 provinces have voted.                            |
+------------------------------------------------------------------------------------------+
|     Candidate                         School    Age   Voices so far          Chance      |
|     Henryk of Thornwald               Polonus   38    ##############   96    45%        |
|       a younger son of the Thornwald princes; the Polonus provinces stand behind him     |
|     Marcus Valerius Corvus            Romanus   44    #######          51    24%        |
|       a patrician of the Legions' houses                                                 |
|     Edward Percy                      Britonus  29    #####            38    18%        |
|     Johann von Meissen                Burgher   51    ###              27    13%        |
+------------------------------------------------------------------------------------------+
| Treasury 48,200.   Back a candidate: [5,000 for +5% of the votes] (0 of 3 used)           |
| The Sejm's choice is announced after the third session.                       [ Close ]  |
+==========================================================================================+
```

**End of turn 3, the crowning.** One candidate is drawn with probability equal to his share of the votes (the
Chance column). He appears beside the capital with his bodyguard, is made king, and gets the realm title; the Regent
goes back to his own name and stays in the family as an ordinary general. One letter announces it ("The Sejm Has
Chosen"), and an annals `reign/election` row closes the interregnum. The new king's school gets the **crown boon**
(5.2) for as long as he reigns.

### 5.2 How it works

**State** (in `::persistent.reigns`, section 4.2): `pending = { stage = "election", dead, regent, turn0, session = 0,
cands = [...], votes = { school: n }, voted = [province...], backs = { school: n } }`.

**Candidates.** One per school that holds at least one established province (`schools.stats()`), at most 4 (the four
biggest). An AI Commonwealth, or one with no schools, skips the election: the engine's heir is simply crowned.

Each candidate is **generated**, not taken from the family:

| Field | Source |
|---|---|
| School | the school he stands for; given as its trait (`schools.SCHOOLS[s].trait`, e.g. `Polonus`) so `pupilOf`, careers, titles and the bodyguard window treat him as that school |
| Name | the school's pool in `cw_name_pools.nut` (first name + surname), never a name already used by a living Commonwealth character |
| Origin line | `election_data.nut`, per school: where he comes from ("a younger son of the Thornwald princes", "a patrician of the Legions' houses"). If a living faction is listed as the school's donor, the line uses its name and its leader's surname instead ("a nephew of the King of Albion"). Draft wording by Claude, edited by the user (decision 10) |
| Age | 28-55, random |
| Bodyguard | the school's first bodyguard unit from `bodyguard_data.nut` |
| Career | level 4 of his school's career ladder (`ss63-career-traits`), so he is not a page on the throne |

Candidates are generated as **data** when the Sejm is summoned. Only the winner becomes a character.

**Votes.** Every Commonwealth province that has an established school casts one vote for that school's candidate.
Provinces vote in three batches, sorted by province name hash so the batches are stable across reloads; batch `k`
votes at the start of the player's turn `turn0 + k`. Provinces lost in the meantime do not vote; provinces gained
vote in the last session. Provinces without a school abstain.

**Chance.** `chance(c) = (votes(c) + backs(c)) / total`. Backing: the player may pay 5 000, 10 000, 15 000 gold
(`Faction.money`) to add **+5 % of the votes cast so far** to one candidate, three times per election in all.

**Crowning** (`reigns.crown`), at the start of the player's turn after the third session, and only when
`U.battlePending` is false for the capital's army (crash rule, `bodyguards.nut`):

```nut
function crown(c) {                                   // c = the drawn candidate (data)
    let f = U.factionNamed("commonwealth")
    let cap = f.capital
    let t = ::stratMap.findValidTileNear(cap.tileX, cap.tileY, ::Enum.CharacterType.general)
    let army = f.spawnArmy(c.name, c.lastName, "named character", c.label, "", t.x, t.y, c.age,
                           true /* family */, -1, c.unitIndex /* EDU index of his bodyguard */, 0, 0, 0, -1)   // probe P5
    if (army == null)
        return false                                  // tile taken: retry next tick
    let rec = army.leader.record
    rec.addTrait(require("ss63.schools").SCHOOLS[c.school].trait, 1)
    require("ss63.cw_generals").markNamed(rec.label)  // his name is final: cw_generals must not rename him
    S().applying = true
    local ok = false
    try { ok = f.setLeader(rec, true) } catch (e) { say($"setLeader failed: {e}") }
    S().applying = false
    if (!ok)
        return false
    endRegency()                                      // the regent's own name and titles come back
    S().king = { label = c.label, school = c.school }
    require("ss63.school_boons").apply()              // the crown boon now
    require("ss63.realm_titles").applyAll()           // "Król Polski <name>" on the new man
    return true
}
```

`spawnArmy` with `family = true` hangs the new man under an available father in the tree, or makes him family head
when he leads the faction (api.d.nut 4380). Spawned before `setLeader`, he would hang under some father. Probe P5
decides between two orders:

1. `family = false`, then `setLeader(rec, true)`, then `rec.isFamilyHead = true` / `isFamilyMember = true`
   (both read/write). Cleanest tree: the foreign king heads the family.
2. `family = true` as above: he appears as an adopted son of the house, which is acceptable in the story.

**The Regent.** `realm_titles.applyAll()` gains one rule: while `reigns.pending()` is set, the leader's display name is
`"Regent " + rec.shortName + " " + rec.lastName` instead of the realm title. `CharacterRecord.displayName` is not
saved (api.d.nut 1815), so the rule runs from the same load handler that already re-applies the titles. If the Regent
himself dies during the 3 turns, the engine crowns the next heir, who becomes Regent in turn; the election goes on.

**The crown boon**, inside `school_boons.apply()`, after the penalty loop and before `penalised = pen` /
`active = t` (unchanged from the first draft):

```nut
let king = require("ss63.reigns").kingSchool()          // "polonus" .. "native", or null
if (king != null && king in t) {
    let own = tiers(lastCluster)[king]
    if (king in pen)
        pen.$rawdelete(king)                            // the king's school is never neglected
    t[king] = own >= 2 ? 2 : own + 1                    // one tier up
}
```

`kingSchool()` returns null during the interregnum, so the Regent gives no boon. `letters_world.scanSchoolRules`
would announce the boon change a second time; re-baseline its `boonTier` on the crowning turn (like `rebaseRank`).

### 5.3 Attach

`ss63/election.nut` (UI) copies `school_choice.sync`: every 30 frames, if `hud.screen() == "campaign"`, the local
faction is the Commonwealth, `reigns.pending()` is at the `election` stage, the window has not been shown this
session yet and `ui.canEndTurn()` is true, it opens. `ui_kit.modal` keeps `school_choice` away while it is open. The
Reigns bookmark has a "The Sejm is sitting" button that reopens it during all 3 turns.

### 5.4 What the engine cannot do, and the workaround

- **No interregnum.** The engine crowns its heir the moment the king dies (`BecomesFactionLeader`). He is shown as
  Regent; the real swap happens when `setLeader` crowns the elected man. The demoted Regent keeps the "was leader"
  status bit (`status & 4`), which fits the story.
- **No "create a family member from nothing" call.** `spawnArmy(..., family, ...)` is the only path, so the new king
  arrives on the map with a bodyguard, which is also how a foreign prince would arrive.

### 5.5 Limits and risks (18)

| Risk | Handling |
|---|---|
| `setLeader` on a freshly spawned man (title text, crown ancillary, family tree, the Regent's status) | probe P5; `revival.nut` already crowns with `setLeader(leader, true)` (tested on a revived horde) |
| The spawn tile next to the capital is taken | `findValidTileNear`; retry on the next tick |
| cw_generals renames a schooled general with a pool name | `markNamed(label)` export, checked before it renames |
| Region titles: the Regent may hold one | nothing to do: he keeps it; the new king holds none |
| The verdict's mood (section 4) | full mood if the new king's school is the late king's school, else halved ("a new broom") |
| Very small realms (1 school) | one candidate, 100 %: the Sejm "acclaims" him, still after 3 turns |
| The Sejm is not canon in lore.md yet | decision 5 |

---

## 6. Idea 81: last wishes

### 6.1 What the player sees

When a great general dies, a letter arrives in his school's voice: "found among his papers", which works for every kind
of death. It names one concrete thing, with a deadline. Keeping the wish pays the realm. The Oaths page lists them all.

> **The Last Letter of Grabowski** (picture `messenger`, x/y on the target, `urgent`)
> Sire, if this reaches you, the hussars have carried me home on my shield. One thing I ask: take Kowno. I saw its
> towers from my tent every night of the siege, and I would like to know they fly the white eagle.
> (Hetman Polny Stanisław Grabowski, fell before Kowno, 2152 PDI. The Chronicle will wait 15 years for the answer.)

| Kind | Chosen when (first match wins) | Target | Kept when | Deadline |
|---|---|---|---|---|
| `avenge` | died in battle against an army with a general | that general's label (digest 2.3) | he is dead (any cause), or the Commonwealth beat his faction 3 times since (`Faction.battleStatsVs(id).battlesWon` delta) | 20 turns |
| `take` | his army was besieging (`Army.besiegedSettlement`, from the cache) | that settlement | `settlementByName(t).owner.name == "commonwealth"` | 15 turns |
| `home` | died outside his home realm region, and `dead_guard` re-created his bodyguard | the unit name ("Kompania ..." from `unit_names`) and his home region's capital | a unit of that name stands in that settlement (garrison `Settlement.army` or an army whose character is inside) | 8 turns |
| `hold` | he held a region title | the realm region | the Commonwealth still holds all of it at the deadline, and never lost it in between | 10 turns |
| `son` | he leaves a living adult son (`children()`) | the son's label | the son reaches career level 3 or a region title | 20 turns |
| `take` (fallback) | always | the nearest settlement within 25 tiles that is rebel or at war with the Commonwealth (`checkStance(war, ...)`) | as above | 15 turns |

"Great" means: career level 4+ (`U.careerOf`; on the 1/2/4/6/9/12/16/20 ladder that is 6 victories), or a region-title
holder, or the heir, or 3+ annals mentions. The king himself gets the verdict (99), not a wish. At most 3 wishes are
open at once and 1 new wish a turn; a great death beyond that gets only its obituary.

**Rewards when kept** (to the realm, as the idea asks):
- Gold: 1 500 x his career level, at least 3 000 (`Faction.money`).
- Honour: `ss63_honour` = 1 for 10 turns, +1 order in every Commonwealth settlement (a live capability line added by script, 2.6). Another kept wish
  extends the time; it does not stack.
- His school's goodwill: +5 voices at the next Sejm (18).
- A row in the Chronicle ("The wish of Stanisław Grabowski was kept: Kowno flies the white eagle"), and +4 on the
  reigning king's verdict.

**Broken**: a row in the Chronicle, -5 goodwill for his school, -4 on the king's verdict. No other penalty: a wish is an
invitation, not a quest log with a stick.

```
| OATHS AND LAST WISHES                                                                          |
|  OPEN    Hetman Polny Stanislaw Grabowski (fell 2152)  "Take Kowno."               4 years [map] |
|  OPEN    Centurion Marcus Valerius (died 2153)         "Bring my cohort home to Torun." 6 [map] |
|  KEPT    Captain Thomas Percy (fell 2146)              "Do not let Warboss Grishnak grow old."  |
|  BROKEN  Rycerz Jan Zamoyski (died 2141)               "Keep Prussia whole."                    |
|  A kept wish: 3,000-12,000 gold, +1 order across the realm for 10 years, and his school's      |
|  goodwill at the next Sejm.                                                                     |
```

### 6.2 How it works

```
::persistent.wishes = {
  open = [ { id, who, name, school, lvl, kind, target, tname, x, y, t0, due, extra } ],
  done = [ { id, who, name, kind, tname, result, turn } ],     // cap 60
  goodwill = { "<school id>": n },                             // read by reigns.tally
  seq = 0
}
```

- **Before death:** a small cache of the great generals only (at most ~20) is refreshed at the Commonwealth turn start
  and after each battle (the `dead_guard` refresh idea): label, x, y, `army?.besiegedSettlement?.name`, home realm region
  (`chronicle.born[label]` once the 2.5 one-line change stores the region where he first appeared; today it stores
  `true`), region title, son label. It is module-level and not saved; a quit between a death and the next tick loses one
  wish, which is acceptable.
- **At death:** `annals` confirms the death on a later tick (3.3) and calls `last_wishes.onGreatDeath(d)`. `chooseWish`
  walks the table above. The letter is composed from `annals_voice` `SCHOOL_V[school].wish(clause)`, with clauses per
  kind ("take {city}", "do not let {enemy} grow old", "bring my company home to {city}", "keep {region} whole",
  "make a soldier of my son {son}").
- **Each Commonwealth turn start:** each open wish is checked; kept / broken / expired are moved to `done`, with their
  letter (`militarypromotion` for kept, `faction_troubled` for broken), an annals row and the reward.
- **`home` needs `dead_guard`:** it re-creates the bodyguard a few ticks later on `campaignTick` and does not save that.
  One callback (`last_wishes.guardLeft(label, unit.name)`) passes the unit name over. If the stack died with him there
  is no unit, and `home` is not chosen.
- **Optional, unverified: swearing an oath.** `raiseEvent(..., isChoice = true, ...)` "adds accept/decline buttons that
  bump `<name>_accepted` / `_declined`" (V, Medieval II only). The counter is named after the PICTURE, so this needs a
  dedicated picture (`last_wish.tga`) and one open choice at a time. The bride-offer probe showed this build's
  accept/decline path is unreliable (memory `m2ex-scripting-docs`), so it stays off unless probe P9 passes.

### 6.3 Limits and risks (81)

| Risk | Handling |
|---|---|
| `characterDied` fires for removals that are not deaths; `deathType` timing unknown | deferred confirmation through `findCharacterByLabel` (probe P4) |
| A non-family general's record may be purged right after death | everything needed is copied inside the handler |
| An enemy nemesis who dies off-screen counts as avenged | accepted (the letter asks that he "not grow old"); the battle-count alternative is in the table |
| Rewards via live capability lines | same mechanism as the moods (P7) |
| Per-city memorials (a statue in Kowno) | optional. Hidden resources set by script are not saved and EDB gating past 64 resources is "not separately tested" (memory `ss63-renaissance-school`; 65 are declared now). A script-only building chain made with `Settlement.createBuilding(level)` (V) is saved by the engine itself; the EDB has 90 chains, and the engine's chain limit is unknown (probe P8) |

---

## 7. Idea 98: world portraits

Revised 2026-11-19 (user design): the portrait is no longer a text report per realm region. It is **a shot of the
diplomacy view**: the whole map, every province in its holder's colour, as the world stood that year.

### 7.1 What the player sees

- The book's **World** bookmark (it replaces "Realm") shows one map per portrait year: the flat map from
  `map_overlays`' **Diplomatic** mode, every province tinted with its holder's faction colour, the realm-region labels,
  and a legend of the factions on it. Below the map: "2160 PDI. The Commonwealth holds 41 provinces; at war with the
  Tanarukk and the Goblins; allied with Albion."
- **Prev / Next** steps through the years, so the player can watch the borders move. A "Now" button shows the live
  map.
- **Cadence:** a portrait is taken every **10 turns** (10 years), plus on the events that change the world most:
  the player's coronation (election, section 5), a faction destroyed or revived (`revival.nut`), and the player
  taking or losing an original capital (letters_world A2). At most one per turn.
- **No letter by default.** Optionally (decision 9), the decade portrait sends one `low` letter, "The World in 2160",
  whose button opens the book at that page.

### 7.2 How it works

A real screenshot cannot be stored: the engine's political overlay (`campaign.radarOverlayTexture`, api.d.nut 1237)
is a live texture handle that daRg cannot draw (map_overlays header, 2026-11-15), and nothing writes a texture to
a file. So the portrait stores **what the diplomacy view shows**, and the book redraws it with map_overlays' own code.

```
::persistent.portraits = {
  list = [ { year, turn, why,                         // why: "decade" | "crown" | "fall" | "rise" | "capital"
             owner = "<one char per province>",      // index into fac, in region_map_rects' sorted province order
             fac = ["commonwealth", "tanarukk", ...], // the factions on this map
             col = [0xFF8E2A1E, ...],                 // their colours AT THAT TIME (argb)
             war = [i...], ally = [i...] } ]          // stances towards the Commonwealth
}
```

- **owner** packs the ~608 provinces into one string, one character per province (`fac` index + 33, printable). One
  portrait costs about 10 + 3 x (factions on the map) persistent entries, instead of 608: 50 portraits stay under
  ~2 500 entries (1.2 budget).
- **col** is copied, not looked up later, because faction colours can change (the colour spread below, a revived
  faction, `Faction.setColour`).
- Taken at the player's `FactionTurnStart`, after `letters_world`: `stratMap.region(i).faction` for every land
  province (`Region.faction`, V), the stance from `campaign.checkStance` (U, letters_world).

**Drawing.** `map_overlays.nut` already draws the Diplomatic mode from a colour function
`(provinceName, Region) -> argb` (`colourFnFor("diplomatic")`). Two small changes let the book reuse it:

1. Export the map body as `mapView(colourFn, labels)`, so the book can embed it in its right-hand page at a smaller
   scale (the parchment background, province strips with the `MERGE_TOL` join, and the region labels; item budget
   unchanged).
2. A portrait colour function: `@(prov, _r) portrait.col[portrait.owner[idx[prov]] - 33]`.

The live "Now" page is the same call with the current Diplomatic colour function.

### 7.3 Limits and risks (98)

| Risk | Handling |
|---|---|
| Province order changes if a region is added later | each portrait stores `n` (province count); a portrait with a different count is drawn from a name list kept in `region_map_rects.nut`'s order at the time, or skipped with "the map has changed since" |
| The map panel's draw budget (~5 600 rectangles) at a smaller scale | the same merged strips as the panel; no new items |
| Fog: the live diplomacy view hides unknown factions | the portrait shows every holder (the chronicler knows the world); decision 9 can switch it to "only factions the Commonwealth has met" (`letters_world` first-contact data) |
| Faction colours that look alike | fixed separately by the 2026-11-19 colour spread in `descr_sm_factions.txt` |

---

## 8. Build order and effort

| Phase | Content | Depends on | Effort |
|---|---|---|---|
| 0 | Probes P1-P5, P7-P9 (section 9): one dev-hooks session on `claude_test.sav` | - | 1 session |
| 1 | `annals.nut` (store, owner and stance diffs, digest, deaths, fame, prologue) + `annals_voice.nut` + the one-line hooks in `letters_world`, `revival`, `letters` | P1, P4 | 1.5 sessions (~700 lines) |
| 2 | `chronicle_book.nut` (Annals, simple Reigns list), `ui_kit` additions, `gen_chronicle_art.py`, the slot-4 button | phase 1, P2 | 1.5 sessions (~600 lines) |
| 3 | `reigns.nut` verdict + moods (live capability lines, Authority, turmoil); the Reigns verdict page | phase 1, P7 | 1 session (~400 lines) |
| 4 | election: Regent display, 3-session vote, candidate generator + `election_data.nut`, crowning, `election.nut` window, `school_boons` crown boon | phase 3, P5 | 2 sessions (~600 lines) |
| 5 | `last_wishes.nut` + Oaths page + the `dead_guard` callback | phases 1-3, P4 | 1.5 sessions (~450 lines) |
| 6 | `world_portrait.nut` + World page + `map_overlays.mapView` export | phases 1-2 | 0.5-1 session (~250 lines) |
| 7 | Wording pass with the user (annals_voice school tables, wish letters, verdict and Sejm text) | 1-6 | 0.5-1 session |

About 9 sessions in all. Phases 1-2 are worth shipping alone (the book is useful without the rest). Phase 4 depends
on P5.

---

## 9. Test plan (the mod's test loop)

Rules from memory `ss63-test-loop`: never close the user's game. Check for a running `M2EX` IN THE SAME COMMAND as the
launch (the 2026-11-18 incident). Launch `M2EX.exe @mods/SS6.3/default.cfg --script.run mods/SS6.3/script/dev/autoload_test.lua`
from the game root. Forced steps go in `script/ss63/dev_hooks.nut` (deleted afterwards). Markers use `error()`, because
the cfg logs at `* error`; poll `system.log.txt` every 2-3 s. Screenshots via PowerShell `CopyFromScreen`. UI modules
compile only on a clean launch with the map up, not after `script_reload`. Before `ui.endTurn()`, call
`ui.events.clear()` and retry every ~100 ticks. `claude_test.sav` may be stale: start a new campaign with the click
script if needed.

**Phase 0 probes** (each one is a dev-hooks script that logs, then exits):

| # | Question | How | Pass |
|---|---|---|---|
| P1 | Is the 100 000 limit per top-level key or per plugin? | count entries recursively per `::persistent` key; add `annalsProbe` with 60 000 then 120 000 small entries; `game.save("claude_probe")`, `game.load("claude_probe")`; recount; grep the log for "more than 100000 entries" | counts back intact; tells which limit applies |
| P2 | `ROBJ_TEXTAREA` + `Behaviors.TextArea`; Polish letters in daRg text | a test panel with a 300-character paragraph containing "Toruń, Gdańsk, Łódź" | wrapped and readable on a screenshot |
| P3 | Battle statistics after a battle | in `U.onBattleEnd` log `armyStats(k).unitStats(u)` `soldiersKilled`, `unit.name`, and `Settlement.stats()` keys; once fought, once autoresolved | non-zero kills with names |
| P4 | `characterDied` timing | `ch.kill()` (V) on a Commonwealth non-family general and on a family general; log `rec.isAlive`, `deathType`, `ch.x/y`, `ch.army` inside the handler, then `findCharacterByLabel(label)` and its `deathType` one tick later | `deathType` readable on the next tick; record found or not |
| P5 | Crowning a generated man | kill the Commonwealth king; log the `BecomesFactionLeader` payload keys and `f.leader`; set the Regent display name; then `spawnArmy(..., family = false, ...)` next to the capital, `f.setLeader(rec, true)`, `rec.isFamilyHead = true`; check `f.leader`, both men's `status`, the realm title text, `cw_crown_*` holder, the family tree; save, reload, check again. P5b: the same with `family = true` | the swap holds after reload, the tree shows the new king |
| P7 | Live order lines | `buildings.addCapability` on `core_building` level 0: happiness +3 gated `event_counter ss63_probe 1`, and -2 gated `ss63_probe2 1` (log the `Enum.BuildingCapability` keys first); `setEventCounter`; end turn; compare `Settlement.stats().publicOrder`; save, reload without re-adding, compare again | +3 shows next turn and is gone after a reload until re-added; the -2 works or is refused |
| P8 | Script-only building (optional memorial) | `createBuilding("ss63_memorial_1")` on an unbuildable chain | built, saved, and not offered to the player or the AI |
| P9 | Choice letters (optional oath) | `raiseEvent("last_wish", ..., true, ...)`; click Accept; read `getEventCounter("last_wish_accepted")` | the counter moves |

**Per phase:**
- **Phase 1:** load the save, end 5 turns (AI battles and captures happen), and log the annals row count and kinds.
  Force a capture (`settlementByName(...).changeOwner(cw, false)`, used in the revival test), a great death
  (`ch.kill()` on a general with career 4+, or with `GREAT_LEVEL` lowered for the test) and a revival (the
  `revival_test_hooks.nut` pattern). Check each row and its composed text in the log. Save, reload, compare row counts
  and the `seq`.
- **Phase 2:** on `campaignTick`, open the book with `require("ss63.chronicle_book").openBook("annals")`; screenshot
  each tab, the filters, the first and last spread, and a 1 000-row synthetic chronicle (paging speed: log the time
  from open to first draw). Check that the map panel and the book close each other, and that leaving the campaign
  screen closes the book.
- **Phase 3:** kill the king on the player's turn. Expect the verdict letter on the next turn (screenshot), the
  `reign/verdict` row, and, once the election crowns a king (or straight away with the election module off),
  `getEventCounter("ss63_mood_*")`, the Authority change, and order +2 / +1 on the settlement scroll next turn.
  Save and reload: the order bonus is still there (the lines were re-added on load). Advance 10 turns: the counter is
  cleared and the Authority taken back.
- **Phase 4:** the same death. Check the Regent name on the character scroll and family tree (screenshot), the
  summons letter, the window on turn 1 with one third of the provinces counted, two thirds on turn 2, all on turn 3.
  Back a candidate from dev hooks (`election.back(school)`). After turn 3: the new king stands next to the capital with
  his school trait and bodyguard, `f.leader` is him, the Regent has his own name back, `school_boons.active()` shows
  +1 tier for his school, the realm title text is right, and exactly one result letter went out. Run 20 elections
  with a dev hook that only draws (no crowning) and log the winners: the counts follow the vote shares. Save and reload
  in the middle of the interregnum: the Regent name and the window come back.
- **Phase 5:** kill a great general in each situation (in battle with an enemy general, while besieging, away from home
  with his bodyguard left behind, holding a title, with a son). Check the chosen kind, the letter, the Oaths page, then
  force each "kept" (changeOwner the target, kill the nemesis with `ch.kill()`, move the unit) and one expiry. Check
  rewards: money delta, `ss63_honour`, goodwill in the next tally.
- **Phase 6:** force a portrait (dev hook), screenshot the World page next to the live Diplomatic map mode: the
  colours and borders match. Capture a province, take another portrait, step Prev/Next: the change shows. Count the
  persistent entries per portrait (P1 script).
- **Full run:** a new campaign, 30 turns with the user's normal settings (Massive units, fog on). Read the log for
  `ss63.annals`/`reigns`/`wishes`/`portrait` errors, then count the `::persistent` entries again (P1 script) to check
  the budget estimate.

---

## 10. Decisions for the user

1. **Name and feel of the book:** "The Chronicle of the Commonwealth" (English), "Kronika Rzeczypospolitej", or both
   (Polish title, English text)?
2. **What counts as a battle worth writing down:** 600+ men in all and every siege (proposed), or only the player's
   larger battles?
3. **Election (decided 2026-11-19):** the heir rules as Regent, the provinces vote over 3 turns, a generated
   foreign prince of the drawn school is crowned. Open: should the draw favour the leader more than his plain share
   (for example share squared), or stay proportional (proposed)?
4. **Candidates' origins:** which living faction, if any, is each school's "abroad" (`election_data.nut` donors), or
   only invented houses?
5. **Is the Election Sejm canon?** The Sejm is a Claude-invented detail so far, not in lore.md.
6. **Crown boon size:** +1 boon tier and immunity from the under-representation penalty (proposed), or a fixed separate
   boon?
7. **Verdict effects:** are +2 / +1 / 0 / Authority -1 / Authority -2 plus turmoil for 10 years the right strength? Should
   a new broom halve both good and bad moods (proposed)? (Decided 2026-11-19: all of it stays in script.)
8. **Last wishes:** rewards as proposed (gold, realm order for 10 years, school goodwill)? Should a broken wish cost
   anything beyond goodwill? Should per-city memorials come in (needs a new building chain)?
9. **World portraits:** every 10 years plus great events, book only (proposed), or also a short letter each decade?
   Show every faction, or only the ones the Commonwealth has met?
10. **Wording:** who writes the school voice tables (the Polonus starosta, the Romanus praefectus...)? Claude drafts,
    the user edits, as with lore.md?


---

## 11. Build notes (2026-11-19)

**Files.** CORE (after `ss63.letters_world` in `script/main.nut`): `ss63/annals.nut` (store and capture),
`ss63/reigns.nut` (reigns, verdict, moods, election, crowning), `ss63/last_wishes.nut`, `ss63/world_portrait.nut`.
UI (last in `UI_MODULES`, so it draws over the other panels): `ss63/chronicle_book.nut`. Text and every tunable:
`ss63/chronicle_data.nut`. No data files changed, no `campaign_script.txt` edit: a retune never needs a new campaign.

**Small changes elsewhere.** `letters.nut`: `opts.annal = kind` writes the letter into the Chronicle too (even when the
3-a-turn limit drops it; once per key). Tagged: `letters_world` (capitals, the Shadow's conquests, realm lost, last
city, first contact, ranks, schools, region titles, great-power wars and alliances, famous battlefields; it also exports
`playerEyes` / `nearEyes`), `revival.nut` (every revival letter), `taint.nut` and `evil_marches.nut` (hosts, incursions).
`missions.nut`: an accepted mission or a host that ends writes a row. `letters_voice.nut` exports `sentences` and
`NUMBER`. `realm_titles.applyText`: the leader shows as "Regent <name>" while the Sejm sits. `school_boons.apply`: the
crown boon. `map_overlays.nut`: `tintWith(colourFn)` split out of `tintCommands`, exported with the map pictures.

**Probes (2026-11-19, `claude_test.sav`).**
- `characterDied`: `deathType` is already set inside the handler (`kill()` gave `diedNatural`). A dead family member's
  record is still found by label afterwards. `BecomesFactionLeader` fires BEFORE the old king's `characterDied`; its
  payload's `.faction` and `.characterRecord` work.
- Crowning a spawned man: `setLeader(rec, true)` is REFUSED for a man spawned with `family = false` until
  `rec.isFamilyMember = true` is set; then it works and survives a save and reload. The old leader keeps his leader bit
  (`status` 1, `isLeader()` true) until it is cleared by hand (`status = (status & ~1) | 4`).
- The engine rebuilds the new leader's name just after a succession, over a name set in the same tick: the Regent name
  is put back 60 ticks later and at every Commonwealth turn start.
- `Battle.conflictType`: 3 siege, 4 sally, 2 open field (only 3 and 4 count as sieges in the book).
- `ui.events.clear()` before opening a window in a test: an engine message scroll on screen hides the overlay.

**Changes from the design.**
- Rows store finished text (title and body) written when the event happens, plus a small number table for the verdict,
  instead of facts composed on display. Simpler, and the letters already compose the text; the cost is that old rows do
  not re-render if the voice is rewritten later.
- The election window is a page of the book ("Election Sejm"), which opens by itself once per session.
- The king is crowned at the start of the turn of the third session, not one turn later (3 turns of regency in all).
- The `home` wish ("bring my company home") is not built: it needs the bodyguard cache in `dead_guard`. The others are.
- No negative order line: a bitter realm is Authority -2 and +2 turmoil in the 3 most restless towns.
- A battle is written with 1 000 men on the field in all (Massive unit size), sieges and sallies always.
- The Land part uses the net change in cities; Blood uses the book's own battle losses.
- An election needs the local player to be the Commonwealth and one school established; otherwise the heir is crowned
  with the mood at once. The mood is halved only when the late king had a school and the elected man's differs.
- Candidates' names come from the school pools and show in ASCII in the Sejm page (`Slawomir Krol`); once spawned the
  names file gives the real spelling (`Sławomir Król`), which the letter and the book use.
- Portraits show every holder (the chronicler knows the world), without the realm-region labels.

**Decisions taken at their defaults (section 10):** the English title; a proportional draw; invented houses only (no
donor factions); the Election Sejm as a Claude-invented detail, not yet in lore.md; the crown boon = +1 tier and no
under-representation penalty; verdict effects as proposed; wish rewards as proposed, no memorials; portraits in the
book only; all wording drafted by Claude for the user to edit (`chronicle_data.nut`).

**Tested in game:** the prologue and first reign rows; captures and losses; a war; field battles and sieges with the
numbers; a great general's death with its last wish (take a town); the king's death, the verdict, the summons with the
Regent shown, three sessions of voting, the crowning of a generated Polonus king (his school, career, bodyguard), the
Regent's status cleared, the crown boon on; the first world portrait and the live World page; all five pages.

**Review fixes (fresh reviewer, 2026-11-19).** A kept wish's +1 order now ends after 10 years even with no mood
active; the dead king is no longer also written as a great general with a last wish (BecomesFactionLeader comes first,
so `isKing` also matches the last judged king); reign rows, verdicts and coronation portraits only go into the book
when the player is the Commonwealth; draws are neither wins nor losses (battle rows `w` = 1 / 0 / -1); wish goodwill is
spent at the Sejm it helps; a crowning that fails after the man is spawned reuses him next turn instead of spawning a
second, and an interregnum with no regent and no leader ends; no backing once the Sejm has drawn; the verdict sentence
leaves out zero counts; the Reigns page shows a halved mood's real effect; the World page cache is keyed by the
portrait's turn; the turn-start owner diff runs in PreFactionTurnStart, before letters_world replaces its snapshot.
