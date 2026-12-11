# Schools: early lock-in, elite units need the full region (2026-11-20)

## Why
On the bigger map a realm region (2-5 provinces) is only offered a school once the Commonwealth holds EVERY
province of it, which can take decades. Until then the held provinces recruit only the 7 volunteer types, so most
battles are fought with volunteers.

## What changes
1. **The choice comes with the first province.** `schools.sweep()` queues a region as soon as the Commonwealth holds
   ANY of its provinces (not all). Price and prompt are unchanged: 10000 x (1 - share), at least 1000.
   `choose()` already writes the school onto every province of the region; `progress()` already establishes only held
   provinces (one per region per turn, capital first) and waits on the rest. Provinces taken later join the same
   school without a new prompt. (The existing AI-Commonwealth fallback in `sweep()` stays as it is; the Commonwealth
   is the only playable faction, so it never runs in real play.)
2. **Early units:** any established province recruits these:
   - Polonus: the Pospolite Ruszenie units (`Polish Empire archers`, `Polish Halberdmen`, `Polish Handgunners`,
     `Polish Swordsmen of Empire`, `Polish Swordsmen of Empire mounted`), `Noble Spearmen` (Papal Guard with Spears),
     `Dismounted Polish Nobles` (Polonus Nobles), `Polish Nobles` (Polonus Mounted Nobles), `Polonus Serpentine`.
     `Piechota` (Polish Bandolet Infantry) and `Noble Pikemen` (Scottish Royal Pikemen) are ELITE (user, 2026-11-20).
   - Britonus: the 5 Support units (`British Empire archers`, `British Halberdmen`, `British Handgunners`,
     `British Swordsmen of Empire`, `British Swordsmen of Empire mounted`), `Arnor Serpentine`,
     `Dunedain Arquebusier Company`, `Elven Rifle Company`, `Northmen Bandolets`
   - Romanus: the 5 Auxilia (`Roman Empire archers`, `Roman Halberdmen`, `Roman Handgunners`,
     `Roman Swordsmen of Empire`, `Roman Swordsmen of Empire mounted`), `Romanus Serpentine`
   - Burgher: `Burgher Town Watch`, `Burgher City Handguns`, `Empire archers` (Wall Guard), `Halberdmen` (City Guard),
     `Handgunners` (Keep Guard), `Swordsmen of Empire` (Hold Guard), `Swordsmen of Empire mounted` (Mounted Hold
     Guard), `Army Serpentines`
3. **Elite units:** every other recruit line gated on `school_polonus|britonus|romanus|burgher`, including cannon,
   mortar, ribault and rocket launcher, also needs `hidden_resource region_full`.
4. **`region_full`** is a new hidden resource (67 declared; 84 is known to work). `schools.applyHidden()` sets it on
   every province of a region whose provinces are ALL held by the Commonwealth AND established, and clears it
   everywhere else. It already runs on load and at Commonwealth turn start, so the following is handled with no
   extra state: if one province is lost, the whole region loses elites; when it is retaken it keeps its school
   (already done) and elites return at the next turn start. Elite units already in the pools stay; they just stop
   refilling.

## Approaches considered
- **Chosen: one shared `region_full` resource** appended to the elite lines. It costs 1 resource, line counts and order
  are unchanged (school_boons patches the LAST n lines per level by unit name), and it is re-applied each turn.
- Per-school elite resources (`school_<id>_elite`): the same job with 4 resources and no gain.
- Script-only capability toggling: fragile, not saved, and clashes with school_boons on the same lines.

## Not touched
The Native school (and its renaissance nation lines), volunteers, bodyguards, cluster boons, the 1/3 penalty, careers.
Old saves are not a constraint: no migration.

## Builder notes
- New tool `_session_tools/school_elite_lock.py`: backs up EDB to `data/_backup_school_elite_2026-11-20/`, declares
  `region_full`, appends the condition to elite lines (classified by recruit_pool type name, for the 4 schools
  only), and prints counts per school. It must be idempotent (skip lines that already carry `region_full`).
- Then re-run `_session_tools/rebuild_boon_data.py` and `gen_recruit_filter.py`.
- `checkResources()` should also check `region_full`.
- The prompt and log text that say "fully conquered" need new wording.
- Test on claude_test.sav: load clean (no unknown-resource asserts), take a province in an unschooled region and get
  the prompt, check early units appear after establishing and elites only on a full region.
