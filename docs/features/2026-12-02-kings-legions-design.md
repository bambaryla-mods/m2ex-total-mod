# The King's Legion (design, 2026-12-02)

Status: **BUILT 2026-12-03** (plan `docs/superpowers/plans/2026-12-03-kings-legion.md`, its "Decisions" section answers what this design left open). Not yet played through a real reign.

As built:
- `script/ss63/legion_rules.nut` (pure rules: templates, names, chevron banking, era look, shares, verdict), `script/ss63/legions.nut` (CORE: state, crowning, muster, Legati, separation, chevrons, going home, heir guard), `script/ss63/legion_window.nut` (the muster and settling windows). Hooks in reigns (startReign, usable), honours / hunters (legion units skipped), chronicle_book (THE LEGION), army_panel (Muster / Settle buttons).
- Upkeep 0: `_session_tools/legion_upkeep.py --apply` (re-run after any legion_lines / legion_school reinstall).
- Armour: createUnit's armour level is the upgrade count, so era look k = armourLevel k-1.
- Tests: `script/dev/legion_selftest_hooks.nut` (16), `script/dev/legion_live_hooks.nut` (29, throwaway save only), `_session_tools/tests/test_legion_upkeep.py`. The units already exist: the 108 Legion units (`docs/features/2026-12-02-legion-lines.md`). They are not recruitable, and that stays true. Legions come only from this feature.

## The idea

Every time a Commonwealth king is crowned, a legion of his school is raised for him. The starting king is Polonus, so he gets the Polonus Legion. The legion serves him until he dies or until 20 years (20 turns) have passed. Then the legionaries go home and settle in the school's cities. How it went down is written into the Chronicle.

## Raising

- **When:** at every crowning, whether by heir, Regent or Election (the same moment `reigns.nut` starts a reign), and once for the reign running at the start of the campaign.
- **School:** the king's school allegiance (`cw_generals.schoolOf`). A king with no school gets no legion ("shoulda thought").
- **Where:** next to the king. If the crowning made a fresh character, he is placed first and the legion joins his army. If he already has an army, the legion goes there or right next to it.
- **Size and make-up:** a template per realm rank (`realm_titles` rank 0-6, see the table below). Each template lists maniples (units) by role and tier, and how many stacks.
- **Armour:** the era decides which of the tier's three armour looks the legion arrives in. Early escalation chapters give look 1, middle chapters look 2, late chapters look 3. The exact chapter cut-offs get set while building.
- **Extra stacks:** each extra stack gets its own commander, a Legatus spawned as a family general sworn to the king's school. Legati can never become king. They leave together with their legion.
- **Upkeep:** free.
- **No reinforcement, no armour upgrades.** Legion units are not recruitable anywhere. The engine only retrains a unit (fresh men or new armour) where that unit can be recruited, so no script is needed.
- **AI factions:** no legions.

### Size and make-up by rank (user 2026-12-02)

The rank comes from `2026-12-02-realm-dominions-design.md`: the base ladder 0-6, plus 1 per dominion, up to 37 for Augustus Mundi. A stack holds 19 legion units plus its commander.

- **Duke (rank 0): 4 units**, 3 militia and 1 professional (user).
- **Nadkról (6): 2 stacks** (user, earlier: "2 or 3 full stacks").
- **Augustus Mundi (37): 5 full elite stacks**, one per continent (user).

| Rank | Ruler | Units | Stacks | Militia / Professional / Elite |
|---|---|---|---|---|
| 0 | Książę | 4 | 1 | 3 / 1 / 0 |
| 1 | Wielki Książę | 7 | 1 | 4 / 3 / 0 |
| 2 | Król Polski | 11 | 1 | 4 / 6 / 1 |
| 3 | 1 union crown | 16 | 1 | 4 / 9 / 3 |
| 4 | 2 union crowns | 22 | 2 | 4 / 12 / 6 |
| 5 | Wielka Rzeczpospolita | 29 | 2 | 3 / 16 / 10 |
| 6 | Nadkról | 38 | 2 | 2 / 20 / 16 |
| 6 + n | + n dominions | 38 + 57n/31, rounded | ceil(units / 19) | militia 0 from rank 8; the elite share climbs linearly to 100% |
| 37 | Augustus Mundi | 95 | 5 | 0 / 0 / 95 |

### The muster window (user 2026-12-02: the player builds the legion, no templates)

- **When:** at the crowning, once the king is placed, the Legion muster window opens.
- **Tabs:** one tab per stack. The king's own stack comes first, then one per Legatus.
- **Fixed tiers:** the rank fixes how many maniples of each tier there are, from the table above. The player only picks roles. There is no points trading between tiers.
- **Each tab:** a grid of the 9 roles by the tiers the rank unlocks.
  - Each cell has + and - buttons and shows the unit card and the look it will wear (the era's armour look).
  - What is left per tier is shown.
  - A stack holds at most 19 legion units.
  - Maniples can be moved between stacks freely.
- **No limit on cavalry.**
- **Muster:** confirms the choice, and it is final.
  - The legion appears next to the king, and the Legati with their stacks next to him.
  - Budget left unspent at Muster is lost.
- **No auto-fill ("you snooze you lose"):**
  - If the turn ends without Muster, this king gets no legion for his whole reign.
  - Until then the window can be reopened during the crowning turn: a button on the crowning letter, and on the king's army panel.

## Names

Each maniple is named `Legio <King> Maniple <Roman numeral>`. In the extra stacks it is `Legio <King> Maniple <Legatus> <numeral>`, using the existing regiment naming (`Unit.name`).

## Staying together

- Every legion unit is linked to a commander: the king, or its stack's Legatus.
- **Separation:** a legion unit counts as separated when it is not in the same army or garrison as its linked commander. That includes the commander leaving the army or settlement.
- **What happens:** a warning letter ("put us back within 3 years or we desert"). After 3 turns still separated, those units desert and are removed. Units that are back together reset the clock.
- Non-legion units attached to a legion army are fine and follow the normal rules.

## Chevrons instead of experience

- These rules apply to legion units only. Attached units gain experience normally.
- Any battle where legion units fought, autoresolve and sieges included:
  - a victory gives every legion unit of that commander's legion +1 chevron;
  - a defeat gives -1;
  - a draw, or a withdrawal before contact, gives nothing.
- Each stack counts on its own: the rules travel with that stack's commander, so the stacks never mix.
- **Banking:**
  - At 9 chevrons, up to 3 more wins are banked, and a defeat spends a banked win before it takes a chevron. Example: 12 wins and 2 losses still leaves 9 chevrons.
  - At 0 chevrons, up to 3 more losses are banked. A 4th banked loss **disbands the whole legion, every stack.**
- The game's own experience gain is overwritten after every battle, so only the chevron count matters.

## Going home

- **When:** the king dies, or 20 turns pass after the raising.
- **The settling window:** lists every city of the legion's school with a slider each. You share out the surviving men between them, and only that school's cities can be picked. If no city of the school exists, the men are lost, and so is the boon.
- **The boon** is the settling itself: the men are added as population to the chosen cities (`add_population`).
- **The Chronicle verdict:** a line on the legion's fate in the king's reign record, picked from its record:
  - disbanded in disgrace: "they were disgraced and disbanded due to the king's inept command";
  - average record: "they were mostly useful and returned to their fields";
  - great victories: "their majestic victories brought them an aura of sainthood when they came back to their cities".
  - The cut-offs are set while building, e.g. by net wins and chevrons at the end.

## Saved state (sketch)

`::persistent.legions` per legion:

- king label, school, rank, raised turn;
- per stack: the commander label, its units (by name), chevrons, banked wins and losses;
- per unit: the separation clock;
- won/lost tallies for the Chronicle.

## Answered (2026-12-03)

1. Templates: the table above for ranks 0-6; above that 38 + 57n/31 units, militia gone from rank 8, the elite share climbing to 100% at Augustus Mundi (rank 7 = 40 units, 3 stacks, 1/21/18).
2. Verdict: disbanded = disgraced; net wins (wins - defeats) of 8 or more = great; otherwise average.
3. The settling cities get the population only.
