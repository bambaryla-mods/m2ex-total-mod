# Stories -> numbers (BUILT 2026-12-09, dry run)

Applied to `_session_tools/stat_generator/tables/` (nation.csv, override.csv, speciality.csv, species.csv, men.json)
with the user's answers of 2026-12-09. Men per nation or faction live in **override.csv** only ("we have the override
for this"). Discipline: disciplined = "very disciplined"; impetuous = aggressive, not a step above disciplined.

Numbers are leans on top of species, social, training and level. Scale: ±1 = flavour, ±2-3 = noticeable,
±4-5 = a different class of fighter. Columns: atk / chg / arm / skill / mor / miss. Extra columns where a story asks:
**men** (multiplier), **disc** (discipline), **speed** (x today's move speed), **hp**.
"cav", "light cav", "heavy inf", "light inf", "shooters" = the lean only reaches units of that class (new).
"like X" = copies X's row (new); own numbers add on top.

## New mechanics the stories need

| # | mechanic | who asks for it |
|---|---|---|
| A | `like` column in nation.csv (copy another row) | the European nations, Cascadian, Harad, Eothéod, Rhudaur, Moriquendi |
| B | men per nation: done through override.csv (who = home faction OR nation) | Adunaim, Anduin Vale, Beornings, Angmar, Rhudaur, Duergar, Automatons, Silvan, the orc ladder; Commonwealth species men 1.2 in men.json |
| C | discipline column (low / normal / disciplined / impetuous); blank = today's value | Roman, Rhun, Lacon-Um, Lebennin, Lossarnach, Lamedon, Duergar thralls, Orsimer, Dunland |
| D | speed column (x today's `move_speed_mod`) | Goblins, Altishar, Norgebor, Svartalfar, Pinnath Gelin |
| E | hit points for Automatons (so far only Big Beasts get >1) | Automatons |
| F | class-limited leans: `speciality.csv` learns classes (cav, light cav, heavy inf, light inf, shooters) and the armour / skill / morale columns | Hungarian, Lithuanian, Outremer, Dol Amroth, Arnor, Gondor, Dale, Angmar, Rohan |
| G | elf refugees take their recruit school's row (black = Burgher, red = Roman, blue = Polish, green = British) | Elves |

## Commonwealth

| line | proposal |
|---|---|
| species commonwealth | stats = eneidain (+1 atk, +1 skill, **+1 mor** (was +2), +1 miss); **men 1.0 -> 1.2** (northmen numbers) |
| Bohemian | specialities: xbow +1, musket +1 (replaces polearm +1; no Bohemian unit carries an arquebus) |
| British | keep +1 mor, +1 miss (musket speciality stays) |
| Burgher | zero; **drop** the polearm speciality ("no specialty") |
| Cascadian | like Roman |
| Commonwealth (volunteers, levies) | -1 mor |
| Hungarian | cav +1 atk, +1 chg (bow speciality stays) |
| Kievan, Pskovian, Vladimir | bow +1 miss (Pskovian loses its axe speciality) |
| Knightly Orders | keep +1 atk, +1 skill, +2 mor |
| Lithuanian | light cav + light inf: +1 atk, +1 skill |
| Outremer | heavy inf: +1 arm, +1 skill |
| Polish | +1 chg, **+1 mor** |
| Republican | zero |
| Roman | +1 skill, +1 mor, disc disciplined |
| Yrch Stomper | +1 arm |

## Daemons

| line | proposal |
|---|---|
| Cursed Followers | +1 atk, +1 chg, +1 mor (half a Daemon) |
| Cursed Lords, Daemon, Devils | keep |

## Dwarves

| line | proposal |
|---|---|
| Altishar | -1 arm, +1 chg, speed x1.1 |
| Automatons | men x0.5, +1 atk, +3 skill, hp 2, keep lock_morale (all 6 already have it) |
| Duergar (dwarves) | men x0.75, +1 atk, +1 arm (the 3 elf thralls were retagged to nation Elven Thralls) |
| Dwarves (CW dwarves) | zero |
| Lacon-Um | +1 arm, +2 mor, disc disciplined |
| Norgebor | +1 atk, +1 chg, speed x1.05 |
| Svartalfar | +2 atk, +2 mor, speed x0.95 |

## Easterlings

| line | proposal |
|---|---|
| Harad | like Rohan |
| Variags | +1 miss, speed x1.05 (mounted + bow specialities stay) |
| Balchoth | -1 atk, -1 mor ("trash", generic tribesmen) |
| Umbar | retagged to Harad (Corsairs) |
| Rhun | +1 arm, +2 mor, disc disciplined |
| Big Dudes | keep |

## Elves

| line | proposal |
|---|---|
| Elven Thralls (was Duergar) | -3 atk, -3 skill (cancels the elf lean: militia level), +3 mor, disc disciplined |
| Elves | natives zero; the 16 refugees take their school's row (mechanic G) |
| Galadhrim | -1 atk, -2 mor, +1 miss |
| Lindon | faction lean +1 atk/skill/mor **plus +1 arm** (gear) |
| Noldor | nation row deleted (same as other elves man for man); home faction men x1.5 stays (override.csv) |
| Silvan | zero stats (old -1/-1/+1 dropped); men x0.75: supremacists, an unpopular view, so few; noble-focused (that is their social tags) |
| Moriquendi | like Lindon: +1 atk, +1 skill, +1 mor, +1 arm |
| Eldar | keep |

## Eneidain

| line | proposal |
|---|---|
| Adunaim | men x1.5 |
| Dol Amroth | +1 atk, +1 mor; cav +2 chg (lance speciality stays) |
| Arnor | +1 miss, men x1.1; cav +1 atk, +1 chg (flankers) |
| Gondor | heavy inf: +1 arm, +1 skill |
| Eneidain | zero |
| Anfalas | unit Anfalas Herdsmen (`Axethrowers`) DELETED 2026-12-09 |
| Blackroot Vale, Ithilien | +2 skill, -1 arm |
| Lamedon | +2 atk, -1 skill, disc impetuous |
| Lebennin | +1 arm, disc disciplined |
| Pelargir | Pelargir Marines retagged to Lebennin |
| Lossarnach | +1 arm, disc low |
| Pinnath Gelin | -1 arm, speed x1.1 |
| Rhudaur | like Lamedon, men x1.2 (northmen numbers) |

## Europeans (like = the CW row it names; their gear specialities stay)

- polish-like: Albanian, Almohadi, Bosnian, Bulgarian, Cilician, Croatian, French, Georgian, Karamanid, Romanian, Serbian, Toulousian, Vlach, Volga Bulgar
- roman-like: Byzantine, Castilian, Florentine, Genoese, Khwarazmian, Milanese, Neapolitan, Papal, Portuguese, Sicilian, Venetian
- burgher-like (zero): Aragonese, Austrian, Bavarian, Kipchak
- british-like: Danish, English, Norse, Scottish
- roman + british: Imperial, Imperium (+1 skill, +1 mor, +1 miss, disc disciplined)
- vanilla (zero): Europa
- Tatar: the elves' lean, stats stay human: speciality sword +1 (their bow +1 and mounted +1 stay)

## Northmen

| line | proposal |
|---|---|
| Anduin Vale | men x1.2 |
| Beornings | eneidain level: +1 atk, -1 chg, +2 skill, +1 mor, +1 miss, men x0.83 (= eneidain minus northmen; replaces +2/+1/+2) |
| Woodmen, Ondonti Remnant, Eriador, Northmen, Thornland | zero |
| Eothéod | like Rohan |
| Dale | +1 miss; light cav +1 chg |
| Angmar | men x1.3; heavy inf +1 arm |
| Dunland | keep +1 atk, -1 skill; disc impetuous (the reckless charge) |
| Enedwaith | +2 skill, disc normal (the ones who know how to fight) |
| Cardolan | +1 atk, +2 mor (nobles) |
| Rohan | +2 chg, +1 mor; cav +1 atk (mounted + lance specialities stay) |

## Orcs (the user's ladder, 2026-12-09)

The orc species row is now northmen level (0 / +1 / 0 / -1 / 0 / 0, men 1.2) = the normal orcs. Nation rows are the
difference to the named level; men differences sit in override.csv.

| level | who | nation lean | men |
|---|---|---|---|
| beastmen level (numerous, weak through the slave tag) | Snaga | +2 atk, +1 chg, -1 skill, -1 miss | x1.17 |
| northmen level (normal) | Gundabad Orcs, Scros, Mountain Orcs | zero | species 1.2 |
| normal but weaker and faster | Goblins | -1 atk, -1 mor, speed x1.1 | species |
| eneidain level (bigger and badder) | Uruks, Pale Orcs, Snow Orcs, Rath, Black Uruks | +1 atk, -1 chg, +2 skill, +1 mor, +1 miss | x0.83 |
| Commonwealth level (eneidain stats, northmen numbers; few nobles/elites in their tags) | Yrch | same as Uruks | species 1.2 |
| disciplined Yrch | Orsimer (was Mordor Orcs: the 5 CW orc refugees) | like Yrch, disc disciplined | species |
| hell level (monster orcs) | Tanarukk | +2 atk, +1 arm, +2 skill, +3 mor | x1.33 |
| trash peasants | Orc-Men | -1 atk, -1 mor | species |

## Undead

| line | proposal |
|---|---|
| species undead | morale +3 -> **+13**: undead should not break (lock_morale is out: the fleeing-undead-die script); militia land at 14-17 |
| Draugr | +2 atk (great weapons; armour is in the tags) |
| Tomb | +1 atk |
| Undead | -1 atk |
| Wreck | -1 atk; speed today's (already slow) |
