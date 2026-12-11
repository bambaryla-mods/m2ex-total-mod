# School Early Lock-in Implementation Plan

> **For agentic workers:** Native execution (user preference). Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** a region's school is chosen when the Commonwealth takes its first province; elite school units recruit only
in a region that is fully held and fully established.

**Architecture:** a Python tool appends `and hidden_resource region_full` to the elite recruit lines of the 4 nation
schools and declares the resource. `schools.nut` queues a region on its first held province, and `applyHidden()` sets
`region_full` on every province of a complete region.

**Tech Stack:** Python 3 (`_session_tools`), Quirrel (M2EX scripts), M2TW EDB.

**Spec:** `docs/features/2026-11-20-school-early-lockin.md`

## Global Constraints
- The early sets are exactly the ones listed in the spec (by recruit_pool type name). Every other line gated on
  `hidden_resource school_polonus|britonus|romanus|burgher` (not `not hidden_resource`) is elite.
- The Native school, the renaissance nation lines, volunteers, bodyguards, boons and penalties are not touched.
- The tool backs up to `data/_backup_school_elite_2026-11-20/` before writing and does nothing on a second run.
- Do not kill or launch M2EX while the user is playing; gate the launch in the same command.

## Review Focus
- A second run of the tool: 0 lines changed, `region_full` declared once.
- A line with `not hidden_resource school_X`: never gets `region_full`.
- A region where one province is held by someone else: no `region_full` anywhere in it.
- A province of the region that was already assigned (old saves): it joins without a new prompt.
- `school_boons` after the edit: no "the last n recruit lines are not ours" in the log.

---

### Task 1: EDB elite lock tool

**Files:**
- Create: `_session_tools/school_elite_lock.py`
- Modify (by the tool): `data/export_descr_buildings.txt`
- Then run: `_session_tools/rebuild_boon_data.py --apply`, `_session_tools/gen_recruit_filter.py --apply`

- [ ] Write the tool with `EARLY = {school: set(type names)}` from the spec. Dry run by default, `--apply` to write;
  keep the file's newline style and its latin-1 bytes.
- [ ] Dry run. Expected: per school, the counts of early and elite lines (226/220/218/223 school lines in total), and
  every type the tool sees in each school listed, so any unexpected type is visible.
- [ ] `--apply`, then a second `--apply`. Expected: the second run reports 0 changes.
- [ ] Re-run `rebuild_boon_data.py --apply` and `gen_recruit_filter.py --apply`. Expected: no diff, or only
  ordering noise.

### Task 2: schools.nut + prompt

**Files:**
- Modify: `script/ss63/schools.nut` (header comment, `checkResources`, `applyHidden`, `sweep`)
- Modify: `script/ss63/school_choice.nut` (the prompt text)

- [ ] `sweep()`: queue the region when ANY of its provinces is held (the AI fallback unchanged).
- [ ] `regionFull(regionId) -> bool`: every province is held by the Commonwealth and established. Export it.
- [ ] `applyHidden()`: set `region_full` where the province's region is full, clear it everywhere else.
  `checkResources()` also requires `region_full`.
- [ ] Prompt: "My lord, we have set foot in {region}." The sub-line is "established one province a turn as we hold
  them; elite regiments once the whole land is ours". Change "fully conquered" in the log line to "first province
  taken".

### Task 3: In-game check

- [ ] If M2EX is not running: autoload `claude_test.sav`. In the log: no script errors, the `hidden resources applied`
  line, no school_boons "not ours" lines, no unknown hidden resource asserts.
- [ ] Dev hook: print `regionFull` for a few regions plus the queue after `sweep()`. Delete the hook afterwards.
- [ ] Update the memory notes (school rework + MEMORY.md).
