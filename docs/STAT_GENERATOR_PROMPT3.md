# Stat generator, session 4: handoff (written 2026-12-09)

Paste this as the first message of the next session.

---

We are building the SS6.3 stat generator: it recalculates every unit's battle numbers on the vanilla Medieval II scale
from the unit's viewer tags. It is still a DRY RUN: nothing writes `data/export_descr_unit.txt` yet. Read memory
`ss63-stat-generator`, `feedback-tiers-from-tags`, `feedback-factions-not-balanced`, `ss63-faction-audit` first.

Run it: `cd _session_tools; python -m stat_generator` -> `stat_generator/out/sheet.csv` + `analysis.md`
(77 tests: `python -m unittest tests.test_stat_generator`). Tables are CSV/JSON in `stat_generator/tables/`.

## Done last session (2026-12-09)

- **Nation stories BUILT.** The user wrote a story per species-faction-nation (`docs/stories.txt`); the numbers and
  every decision are in `docs/STAT_STORIES_NUMBERS.md`. New mechanics:
  - `nation.csv` columns `like` (copies another row's leans only; can name an override row; `school` = refugee units
    take their recruit school's row: black Burgher, red Roman, blue Polish, green British), `discipline` (blank =
    today's; impetuous = aggressive, not "more disciplined"), `speed` (x today's move_speed_mod), `hp`.
  - `faction.csv` renamed **`override.csv`**, key `who` = home faction id OR nation. Men per nation live ONLY here.
  - `speciality.csv` class lines: cav, light_cav, heavy_cav, inf, light_inf, heavy_inf, shooters (light = armour tag
    none/leather; shooters = bows, crossbows, guns, slings: not javelins, throwing axes, bombs, pistols).
  - Orc ladder: Snaga = beastmen level, normal orcs (Goblins, Gundabad, Scros) = northmen level (the orc species row),
    Uruks / Pale / Snow / Rath / Black Uruks = eneidain level, Yrch = Commonwealth level (eneidain stats, northmen
    numbers), Tanarukk = hell level. CW species = eneidain stats, men 1.2. Undead morale +13 (lock_morale is NOT
    allowed: it clashes with the fleeing-undead-die script).
- Fresh review of the code: 3 findings, all fixed.
- Game files: Ranged Orc Looters and Anfalas Herdsmen (`Axethrowers`) deleted (backups `data/_backup_del_invasion_2026-12-09`,
  `_backup_del_axethrowers_2026-12-09`); Dol Amroth Squires owned by amroth. Retags via `unitlib.marks.set_tag`
  (backup `Medieval2-GUI-Toolkit/config/tags.before_stories_2026-12-09.json`): Umbar -> Harad, Pelargir -> Lebennin,
  Mordor Orcs -> Orsimer, the 3 Duergar elf thralls -> Elven Thralls.

## Waiting on the user (ask first, in this order)

1. **Yrch must come out above the Uruks.** The user called today's result unacceptable. The tables give both the same
   leans; the gap is the TAGS: all kind/level tags of these 71 units are guesses, and 17 Uruk-group units are guessed
   noble + oldguard + elite (old "royal" tier marks). Proposed (medians atk / def / mor / men):
   - today: Yrch 11 / 10 / 6 / 65, Uruk group 14 / 15 / 10 / 39
   - **A** Yrch rank and file level professional -> veteran: Yrch 11 / 12 / 7 / 65 (not enough alone)
   - **B** (recommended) A + the Uruk group's guessed noble/royal tags -> soldier / professional / veteran (keep the
     user's 6 picked social tags; offer to keep real leaders like Uruk Black Captains, Warlord's / Chieftain's Guard
     noble if named): Uruk group 11 / 14 / 7 / 54, so Yrch lead by numbers
   - **C** tables only: Yrch row +1 atk / +1 skill above Uruks (the Uruk royals still top the list)
   The user asked "training change maybe?"; they have to pick B, B + C, or other. Apply tags through
   `unitlib.marks.set_tag` with a backup of `config/tags.json`, and list every unit touched.
2. **The Imperfect (3 men, 8 hp) and Akhulahan (2 men, 20 hp)**: as plain Automatons they become 29 / 19 men with 2 hp.
   Proposed: tag them nation Big Beast. Ask.

## Next, in order (after the above)

1. Review **homeland, mounts, beasts** (`homeland.csv` with its `fits` rule, `mount.csv` charge/skill/morale,
   `beast.csv`). Vanilla reference for mounted skill: Feudal Knights skill 5 vs dismounted 8 (-3); ours is -2.
2. Then the write step, proposed but NOT agreed: `stat_mental` training from the training tag (none/militia
   untrained, professional trained, old guard highly_trained), discipline = sheet `new_disc`, keep every existing
   lock_morale flag; move_speed_mod = sheet `new_speed`; prices from generated strength x men fitted to vanilla
   (~200 / ~400 / ~800 for the anchors); attributes untouched; armour levels re-spaced (`new_armour_per_level`); a
   `--write` mode with backup that skips ships, siege and left-out units. Ask before building any of it.

## Still open from earlier

- Delete European Guard (no longer handed out anywhere)? Also "Mordor Orcs Super" sits in the same rebel bands the
  deleted looters were in: ask whether it goes too.
- Tags to fix in the viewer: Dale Elite Earls base model (plate is a guess), Frekkalingir Hill-Riders base helmet,
  Eldar Riders third model, 24 "Heavy" units guessed into leather/no armour (audit list). Sejm Levy Veterans tagged
  peasant / professional / veteran (check).
- The unit viewer (port 8757) is not running; start it only when the user asks, never restart it unasked.
