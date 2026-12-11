# Stat generator, session 3: handoff (written 2026-12-09)

Paste this as the first message of the next session.

---

We are building the SS6.3 stat generator: it recalculates every unit's battle numbers on the vanilla Medieval II scale
from the unit's viewer tags. It is still a DRY RUN: nothing writes `data/export_descr_unit.txt` yet. Read memory
`ss63-stat-generator`, `feedback-tiers-from-tags`, `ss63-faction-audit`, `feedback-factions-not-balanced` first.

Run it: `cd _session_tools; python -m stat_generator` -> `stat_generator/out/sheet.csv` + `analysis.md`
(61 tests: `python -m unittest tests.test_stat_generator`). Tables are CSV/JSON in `stat_generator/tables/`.

## Where we stopped

We are reviewing the number tables group by group with the user. Done and agreed:

1. **Who the men are** (social / training / level): kept, except sellsword = +2 atk, 0 skill, -1 morale, +1 missile
   (must not beat a soldier in everything). Noble keeps its big +5 attack ("nobles outclass others but are hardly
   available"); noble skill went 3 -> 2 so the sword anchor stays exact.
2. **Weapons**: sword +1 defence skill, pike -1 skill; polearm is ONE line for halberd/bill/voulge (+3 atk / +2 chg /
   -1 skill); two-hander +5 / +3 / 0; axe and mace 0 / +1 (the unit file's armour-piercing flag does the work);
   lance 0 / +2. Missiles: bow 5, javelin 6, crossbow 9, pistol 11 (stays low), arquebus 13 (was "gun"),
   musket 15. Unit-file weapon flags (ap, spear bonus, long pike) are never touched.
3. **Armour**: ladder kept (matches vanilla knights: chainmail+full 5, lamellar+full 7, half plate+full 8,
   plate+advanced 10, adv plate+advanced 11); shields small 3, large 6 foot / 4 mounted. Horses, wargs, boars,
   camels, goats add NO armour to the rider; beast mounts keep theirs as the animal's own armour (sheet column
   `new_mount_armour`). Armour upgrades: the writer will place each model at first level + armour it gains
   (each armourer level = +1 armour; SS6.3 armourers go to level 18).

The three anchors (Town Militia, Armored Sergeants, Dismounted Chivalric Knights) still land exactly.

## Next, in order

1. Review **species and nations** (`species.csv`, `nation.csv`): the biggest group, each people's character.
2. Review **homeland, mounts, beasts** (`homeland.csv` with its `fits` rule, `mount.csv` charge/skill/morale,
   `beast.csv`). Vanilla reference for mounted skill: Feudal Knights skill 5 vs dismounted 8 (-3); ours is -2.
3. Then the write step, proposed but NOT agreed yet: `stat_mental` training from the training tag (none/militia
   untrained, professional trained, old guard highly_trained), keep today's discipline; prices from generated
   strength x men fitted to vanilla (~200 / ~400 / ~800 for the anchors); attributes untouched; a
   `--write` mode with backup that skips ships, siege and left-out units. Ask before building any of it.

## Also built this session (all dry run unless said)

- Men per unit: `tables/men.json` = base 60 x species x social (x cavalry 0.65); nation plays NO part. Species by
  the user's ranking: undead/hell 1.6, beastmen 1.4, orcs 1.3, northmen/southrons 1.2, CW/eneidain/europeans 1.0,
  dwarves 0.75, elves 0.6. At Massive (x4) that is e.g. undead slaves 500, CW soldiers 216, elf soldiers 128.
- Gear specialities: `tables/speciality.csv` (species or nation + weapon kind -> +1), user-approved; British =
  musket, Silvan = axe.
- Faction overrides: `tables/faction.csv` by home faction (Noldor men x1.5, Lindon +1 atk/skill/morale). OPEN:
  the Noldor row in `nation.csv` still gives them +1 atk/skill/morale/missile on top: ask whether to delete it so
  Lindon is the quality side.
- Faction tag audit: `python -m stat_generator.audit` -> `out/faction_audit.md` (tags-only checks, no tiers).
- Derived tiers (user rule: training decides where a unit unlocks, old guard + noble = royal; social decides the
  pool): `python -m tier_rebalance.derive` dry run. NOT applied: 1781 of 1940 training tags are guesses seeded from
  the old tier marks, so the user said "adjust the tags later". Level tag is for stats only.
- Game files changed this session: Sindar Axemen weapon line -> axe; Europa bodyguard = Europa Knights copy,
  Anduin bodyguard = new Framsguard copy `me_framsguard_bg` (bg_swaps.py); Anduin Vale Axemen levy lines settled.

## Open questions for the user

- Delete European Guard (no longer handed out anywhere)?
- Noble row for the Noldor in nation.csv (see above).
- Tags to fix in the viewer: Dale Elite Earls base model (plate is a guess), Frekkalingir Hill-Riders base helmet
  (guess), Eldar Riders third model (chainmail copied from Eldar Archers' body vs the user's picks), 24 "Heavy"
  units guessed into leather/no armour (audit list).
- The unit viewer needs a re-gather to show `me_framsguard_bg`; do not restart it unasked.
