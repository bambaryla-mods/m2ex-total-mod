# Dynamic event letters: proposal (not built yet)

Status: **BUILT 2026-11-12** (script/ss63/letters.nut, letters_data.nut, letters_world.nut). Kept: A2 (original capitals only, once), A3, B1 (whole map, tied to the undead-rising battlefields), C1-C4, D1 and D4 (text by group of people), D3 (changed to undead / Hell Host / beastmen taking a city), plus new: Commonwealth loses a whole region, a school passes 50%, a school drops under 10%. Dropped: A1, A4-A6, B2-B4, D2. All wording is in letters_data.nut. Everything below is the original proposal, kept for reference.

## What it is

A letter is the normal engine event message: the icon falls down the left edge, and a click opens the parchment popup. The title and body are written by the script at the moment the event happens, so they can name the actual city, faction or general.

- Called with `campaign.raiseEvent(name, title, body, isChoice, x, y, factionIds)` (M2EX).
- `name` picks the picture from `ui/<culture>/eventpics/` (e.g. `great_comet`, `hundred_years_war`, `magna_carta`, `lateran_council1`). Vanilla pictures are free to reuse; new ones need a .tga.
- `x, y` makes the letter's button jump to a map position. I will pass the city or battle location.
- `factionIds` is set to **the local player's faction only**. No other faction ever gets a letter, and nothing is shown in AI-only hotseat views.
- No Accept/Decline buttons. They are unreliable in this M2EX build.

## Ground rules (proposed)

1. **Scope.** Events about the player's own faction, plus big events elsewhere (see the "Elsewhere" column). The "elsewhere" ones only fire if the player can see the place (fog of war respected) or the event is flagged "world-wide".
2. **Rate limit.** At most 2 letters per turn. When more qualify, the highest priority wins and the rest are dropped, not queued.
3. **Cool-downs.** Each event type has its own cool-down in turns so it cannot repeat every turn.
4. **One file defines everything.** Events live in a data table, `script/ss63/events_dynamic_data.nut` (id, trigger, condition, picture, title, body, priority, cool-down, on/off). You can edit the text or switch events off without touching code.
5. **Text is yours.** Every title/body below is a draft. I will write placeholders in the mod's voice, and you rewrite whatever you like.
6. **Saved state.** Cool-downs and "already fired" flags are stored in the save (`::persistent`), like the other ss63 modules.
7. **Off by default per event** until you confirm it. Nothing fires from this document alone.

## Candidate events

Hook = the engine trigger the script would listen to. All hooks below exist in the M2EX API (checked against its generated docs). "Cond" is my proposed filter.

### A. Conquest and politics

| # | Event | Hook | Cond | Elsewhere? | Picture idea | Draft title |
|---|---|---|---|---|---|---|
| A1 | Realm falls | `FactionDestroyed` | any faction removed | yes, always | `hundred_years_war` | "{Faction} Is No More" |
| A2 | Capital captured | `OccupySettlement` / `GeneralCaptureSettlement` | settlement is the previous owner's capital | yes, if visible | `capital_change` | "{City} Has Fallen" |
| A3 | Down to the last city | `PostBattle` / `OccupySettlement` | a faction is left with exactly 1 settlement | yes, if visible | `great_comet` | "{Faction} Clings to {City}" |
| A4 | New ruler | `BecomesFactionLeader` | leader changes (not the start of the game) | own faction only | `medici_family` | "{Name} Takes the Reins" |
| A5 | Capital moved | `FactionNewCapital` | player faction | own faction only | `capital_change` | "A New Seat of Power" |
| A6 | City sacked / population exterminated | `SackSettlement`, `ExterminatePopulation` | any | yes, if visible | `burned_stake` | "{City} Is Sacked" |

### B. Battles

| # | Event | Hook | Cond | Elsewhere? | Picture idea | Draft title |
|---|---|---|---|---|---|---|
| B1 | Decisive victory | `PostBattle` | player won, enemy lost >= 70% and had >= 8 units | own only | `battle_hattin` | "Victory at {Place}" |
| B2 | Bitter defeat | `PostBattle` | player lost with the same thresholds | own only | `battle_hattin` | "Disaster at {Place}" |
| B3 | A famous general falls | `BattleGeneralKilled` | general is a faction leader or heir, or has 5+ stars | yes, if visible | `burned_stake` | "{Name} Has Fallen" |
| B4 | The siege breaks | `PostBattle` / `OccupySettlement` | siege lasted >= 6 turns | own only | `great_tourney` | "{City} Yields at Last" |

### C. Your own systems

These depend on the modules we already built, so they need a small hook in each module rather than an engine trigger.

| # | Event | Source | Cond | Picture idea | Draft title |
|---|---|---|---|---|---|
| C1 | Region title granted | `region_titles.nut` | player faction receives a region title | `magna_carta` | "{Title} of {Region}" |
| C2 | School founded in a region | `schools.nut` | player picks a school | `bologna_university` | "A School Opens in {City}" |
| C3 | Commonwealth general promoted | `cw_generals.nut` | new rank | `medici_family` | "{Name} Raised to {Rank}" |
| C4 | Rare mercenaries appear | `merc_pools.nut` | rare unit enters a pool in a player province | `great_fair` | "Sellswords at {City}" |

### D. World

| # | Event | Hook | Cond | Picture idea | Draft title |
|---|---|---|---|---|---|
| D1 | First contact | `FactionTurnStart` + diplomacy state | two factions meet for the first time, one is the player | `hanseatic_league` | "Strangers from {Faction}" |
| D2 | Largest power | `NewTurnStart` | a faction passes everyone else in settlement count (checked every 10 turns) | `hundred_years_war` | "{Faction} Rises Above All" |
| D3 | Rebels seize a city | `CityRebels` | city goes to the rebel faction | `inquisition` | "Rebels Hold {City}" |
| D4 | War or alliance between great powers | `FactionWarDeclared`, `FactionAllianceDeclared` | both factions each have >= 10 settlements | `magna_carta` | "{A} and {B}: War" |

## Open questions for you

1. Which rows are KEEP / DROP? The table numbers are the ids.
2. "Elsewhere" visibility: only if the player can see the place, or always for A1/D2 (world-wide)? Proposed: A1 always, the rest only if visible.
3. Thresholds in B1/B2 (70% loss, 8 units) and D4 (10 settlements): fine, or different numbers?
4. Do you want a **log** of the letters (a list you can reread), or is the letter itself enough? Their text is not otherwise saved.
5. Pictures: reuse vanilla event pictures, or should I make new ones for the mod's own events?

## How I will test (once approved)

Use the existing test loop: load `claude_test.sav`, force each trigger through a dev hook in `dev_hooks.nut`, and screenshot the letter. The rate limit and the cool-down need one multi-turn run.

## Known risks

- Hook payload fields (city names, who captured what) have to be read from the live payload; I verify each one in the game before relying on it.
- A script error in the plugin would kill the whole VM including the HD UI, so the module will wrap each handler in try/catch and log failures instead of throwing.
- `raiseEvent` only exists in M2EX, so the letters will not show in a vanilla-engine launch of the mod.
