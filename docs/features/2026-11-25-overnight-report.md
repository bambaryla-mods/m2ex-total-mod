# Overnight report, 24–25 November 2026

> History note (2026-12-04): this document predates the terminology rename. Old ids used here: `noldor` = the Galadhrim (now `galadhrim`), `eregion` = the Noldor (now `noldor`), `papal_states` = Mordor (removed from the map, the slot is dormant), religions `catholic` / `orthodox` / `islam` / `pagan` = now `orcish` / `elvish` / `eneidain` / `southron`. Glossary: `docs/TECHNICAL_NOTES.md`.

Everything you ticked last night is done, and it all checks out: 284 tests pass and two new campaigns ran in game. My test instance of the game is closed and the dev hook is deleted. The PC shuts down after this report.

## 1. Plan 3 (arrivals and new-faction identity): built and tested in game

**Arrivals.** `script/ss63/arrivals.nut` brings the five absent factions in. On its turn a faction rises as a horde next to its homes, with its armies, money, wars and surge AI label. On the next turn it takes its homes.

| Faction | Turn | Armies | Homes on the next turn |
|---|---|---|---|
| Tanarukk | 205 | 4 | Kalmar, Visby, Curland |
| Europa | 350 | 4 | Groningen, Münster, Hamburg |
| Imperium | 450 | 6, with 1M | Jerusalem, Acre, Gaza |
| Rhudaur | 450 | 4, at war with everyone | Hamar, Elverum |
| Hell Host | 555 | 4, with 2M | The Maw (capital), Cinderhold, Hollowfire |

- The old fixed-turn surge monitors are commented out.
- At turn 0 Tanarukk, Europa and the Imperium are dormant: no land and no characters. Their homes start rebel, and Cuba is rebel too.
- The Hell pit now works on The Maw.
- Expansion aid, revival, the Tanarukk port fix, letters and espionage now ignore a faction until it has arrived.

**The game test found two bugs, both now fixed and re-tested:**
1. A home was handed over empty. All three Tanarukk towns revolted the next turn and the faction died. Now 4 of the faction's top units go into every home it takes. In the re-test Tanarukk still held its towns 3 turns later.
2. The game crashed in its diplomacy code (`DIPLOMACY_MANAGER::received_proposition`) in the round after the Hell Host rose. The permanent war lock on Hell, the undead and the beastmen used to apply only at the start of one of their turns. It now applies the moment a faction arrives. In the re-test Hell was at war with all 37 factions and nothing crashed through turn 558.
   - The cause is my reading of the crash stack and its timing, not proven. If it comes back, it will be around turn 555.

**Identity of the new factions.** Lindon, Noldor (eregion), Scros, Dourhands (duergar), Anduin Vale and Rhudaur now have, all made from your flags:
- their own campaign symbol
- a loading-screen logo
- their own campaign army flag
- recoloured battle and royal banners with their emblem

The Variags have no flag, so they get Rhûn's banners recoloured to their colours. Dunland keeps the Dunland banners it already had. Previews are in `docs/features/previews/2026-11-24-faction-identity/`.

**Decisions I made that you may want to change:**
- **Smaller arrivals than the old surges.** Your spec said "4 armies plus the existing surge"; the plan said the surge stacks go *into* those armies. I followed the plan. The old surges were bigger (Tanarukk 12 stacks, Europa 9, Imperium 14, Hell 24), so the extra stacks are gone. To change it, edit one line in `_session_tools/me_build/gen_me_arrivals.py`.
- **Top-up units.** Armies are topped up with the faction's 8 strongest units by stats, not by price.
- **Rhudaur's AI label.** It keeps its own `rhudaur` label, which already never allies with anyone.
- **Starting garrisons.** In Kalmar, Visby, Curland and the Cuba towns the old hand-set garrisons were Tanarukk or Imperium units, which the rebels can't field. They now get a rebel unit instead.
- **Banners.**
  - Rhudaur's battle banners are built on the Teutonic-slot banner, because Angmar has no banner of its own.
  - Recolouring maps the banner's two main cloth colours to the faction's colours.
  - Emblems sit on a round plate.
- **Untested limit.** The six new campaign flags use flag numbers 31–36. The game loaded them without complaint, but numbers above 30 had not been used before.
- **Arrival letter titles.** They use the faction's display name when there is no short name ("rhudaur Arrive" before).
- **Chronicle.** `chronicle.nut` is unchanged: it only tracks the Commonwealth.

## 2. Fable review of plan 4 (the map): nothing critical, two important findings fixed

1. **Morocco had lost its realm id**, so the Almohad protectorate was broken. Two leftover Americas provinces (Veracruz, San Juan) had been glued onto Morocco and Tripolitania across the sea. They are now one-province realms, "Huasteca" and "Borinquen". Morocco is back with Marrakesh, Fes and Melilla.
2. **Middle-earth was nearly undefended.** Each rebel town had one unit from the wrong people (Elven Archers, Dwarven Militia).
   - Now 165 Middle-earth towns held by rebels, undead or beastmen start with 3 units of their own land's people, or of the occupier. Examples: Gondor fiefs get Lamedon/Pinnath Gelin men, Rhovanion gets Northmen, Angmar gets Rhudaur's men.
   - The Variags' capital Codo is now a large town, and 6 of their realm capitals are towns with buildings.
   - The realm-to-people table is my call; it is `PEOPLE` in `_session_tools/map/me_garrisons.py`.

**Smaller points from the review, left for later:**
- Mordor, Isengard and Gundabad have the evil faith as their native religion, so the taint system treats them as fallen ground if the Commonwealth takes them. Is that what you want?
- Noldor (eregion) and the Galadhrim share the title stem "Noldor".
- Mordor's realm capital is a village, because of an old bug in how realm capitals are picked.
- Middle-earth hires mercenaries from the Persian pool, and its new provinces have goatmen rebels.
- West Osgiliath is missing from the regions-map panel.
- Most Middle-earth realms have no ruler titles of their own yet and fall back to "Lord".
- Some stage populations are odd, for example Bree is a huge city with 735 people.

## 3. Plan 2 (gun units): written and staged, waiting for your answers

The plan is `docs/superpowers/plans/2026-11-24-me-plan2-gun-units.md`. Models, unit data, recruitment and placeholder cards for 56 units are staged in `_session_tools/me_build/guns_stage/`; nothing is installed. Its open questions:
1. **Short arquebus.** Is it the Arquebusiers' gun (about 1.64 m)? The alternatives are the bandolet (about 1.0 m) and the rifle (about 1.9 m).
2. **Old gun units.** The 14 existing gun units get the new models instead of being deleted, and the 5 bandolet units are renamed "… Arquebusiers". Is that OK? Should "Goblin Arquebusiers" be called "Moria Arquebusiers"?
3. **Cannon crews.** Several crews are SS6.3 models: Lebennin Spearmen, Gondor Militia for Dol Amroth, Arnor Militia and Dale Watchmen. Imladris' crew is Lindon Longspears, which uses a DaC Dúnedain model.
4. **Gondor's buildings.** Should they recruit all three Gondor peoples' gun units (3 cannons, 3 arquebusiers, 3 riflemen), or should the Lebennin and Lamedon units stay in their own regions?
5. **Gundabad Arquebusiers** come out very weak (attack 4, morale 5). Keep them, or raise them to the orc average?
6. **Bayonets.** Nine rifle models lose one head or helmet variant to hold the bayonet.
7. **Goblin models.** The goblin gunners and crews use human skeletons and need a look battle.

## 4. Plan 4b (Middle-earth protectorates): written, waiting for your answers

The plan is `docs/superpowers/plans/2026-11-24-me-plan4b-protectorates.md`: 17 peoples and 329 shared units. Its open questions (the plan builds the default unless you say otherwise):
1. **Enedwaith.** Only DaC's 17 Enedwaith units (default), or all 37 Dunland units?
2. **Cardolan and Lamedon.** Cardolan has no militia-tier unit, so the plan counts Cardolan Sharpshooters as militia; is that OK? Lamedon & Anfalas has no professional-tier unit; is that OK?
3. **Banners.** Should Commonwealth protectorate units carry the people's banner? The default is a plain bearer.
4. **Left out.** Is leaving out ships, non-gunpowder siege engines and the 7 bodyguard units OK?
5. **Arthedain.** Offer both each Arnor original and its DaC-look clone, or only one of each pair?
6. **Erebor.** It recruits in the Iron Hills realm, although the Erebor province itself is in Dale & Erebor. Keep that?
7. **Labels.** "Establish Gondor Protectorate" (people names) or "Gondorian" (demonyms, as in Europe)?
8. **Order.** Build 4b now and re-run it after plan 2 (default), or wait for the gun units?

Plan 2 keeps the old gun units instead of deleting them, so one check in 4b no longer applies. Plan 2's last task already tells 4b about it.

## 5. Still open from before
- 15 units still have no DaC look and need re-pairing.
- Farrhun Mercenaries: axe or spear?
- The temporary edits in DaC EUR still need reverting.
- The two known AI-battle asserts.
- The Fable review of plan 3 is up to you: you said reviews can wait.
- Plan 5 (lore and the final campaign test) is not written yet.
