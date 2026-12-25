"""No monsters before turn 85 (user 2026-12-18: "the various armoured trolls, ologhai and similar should not be available to
hordes from the start. they're pretty much undefeatable by militia or even professionals").

The list of monsters and their stand-ins lives in script/ss63/monster_gate.nut, which gates everything the scripts spawn.
This tool does the files the engine reads itself:
  EDB                 every monster recruit line needs an ESC_* event of turn 85 or later (ESC_MORDOR is added)
  descr_strat         starting armies: the stand-in instead of the monster (live file and the map-rebuild sources)
  campaign_script     armies spawned before turn 85: the same
  descr_mercenaries   monsters for hire are taken out (a pool cannot wait for an event)

    python monster_gate.py            check: lists what is still open, exit 1 if anything is
    python monster_gate.py --apply    fix (backup in data/_backup_monster_gate_2026-12-18), then run gen_start_shuffle.py
                                      and gen_invasion_data.py
Safe to re-run; run it after anything that adds recruit lines, starting armies or surges.
"""
import os
import re
import shutil
import sys

T = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(T)
CAMP = "data/world/maps/campaign/imperial_campaign/"
STAGE = "_session_tools/map/world_sat/ws_stage/"
EDB = "data/export_descr_buildings.txt"
STRATS = [CAMP + "descr_strat.txt", STAGE + "camp/descr_strat.txt", STAGE + "old_camp/descr_strat.txt",
          STAGE + "pre_moves_descr_strat.txt"]
SCRIPTS = [CAMP + "campaign_script.txt", STAGE + "camp/campaign_script.txt", STAGE + "old_camp/campaign_script.txt"]
MERCS = [CAMP + "descr_mercenaries.txt", STAGE + "camp/descr_mercenaries.txt", STAGE + "old_camp/descr_mercenaries.txt"]
BACKUP = os.path.join(MOD, "data", "_backup_monster_gate_2026-12-18")
OPEN_EVENT = "ESC_MORDOR"


def read(rel):
    return open(os.path.join(MOD, rel), encoding="latin-1", newline="").read()


def stand_ins():
    src = read("script/ss63/monster_gate.nut")
    return {a or b: c for a, b, c in re.findall(r'^\s+(?:\["([^"]+)"\]|(\w+)) = "([^"]+)",', src, re.M)}


def open_turn():
    return int(re.search(r"const OPEN_TURN = (\d+)", read("script/ss63/monster_gate.nut"))[1])


def event_turns():
    out = {}
    for m in re.finditer(r"event\s+historic\s+(ESC_\w+)\s+date\s+(\d+)", read(CAMP + "descr_events.txt")):
        out[m[1]] = int(m[2])
    return out


def edb(text, S, turns, first):
    """-> (new text, notes). Placeholder lines (gain 0.000001, max 0.1) never recruit and are left alone."""
    late = {e for e, t in turns.items() if t >= first}
    notes, out = [], []
    for n, line in enumerate(text.splitlines(True), 1):
        m = re.match(r'\s*recruit_pool\s+"([^"]+)"\s+(\S+)\s+(\S+)\s+(\S+)\s+\S+\s+requires', line)
        if m and m[1] in S and float(m[4]) >= 0.5:
            gates = set(re.findall(r"(?<!not )event_counter (ESC_\w+) 1", line))
            if not gates & late:
                body = line.rstrip("\r\n")
                end = line[len(body):]
                if gates:
                    body = re.sub(r"event_counter ESC_\w+ 1", f"event_counter {OPEN_EVENT} 1", body, count=1)
                else:
                    body = body.rstrip() + f" and event_counter {OPEN_EVENT} 1"
                notes.append(f"{n}: {m[1]} ({', '.join(sorted(gates)) or 'no event'} -> {OPEN_EVENT})")
                line = body + end
        out.append(line)
    return "".join(out), notes


UNIT = re.compile(r"^(\s*unit\s+)([^\t\r\n;]+?)(\t*\s*exp\b.*)$")


def swap_unit(line, S):
    body = line.rstrip("\r\n")
    m = UNIT.match(body)
    if m and m[2].strip() in S:
        return m[2].strip(), m[1] + S[m[2].strip()] + m[3] + line[len(body):]
    return None, line


def strat(text, S):
    notes, out = [], []
    for n, line in enumerate(text.splitlines(True), 1):
        was, line = swap_unit(line, S)
        if was:
            notes.append(f"{n}: {was} -> {S[was]}")
        out.append(line)
    return "".join(out), notes


def script(text, S, first):
    """Only the monitors that fire before turn `first`; their turn is the last I_TurnNumber test read."""
    notes, out, turn = [], [], None
    for n, line in enumerate(text.splitlines(True), 1):
        if re.match(r"\s*(end_monitor|monitor_event|monitor_conditions)", line):
            turn = None
        m = re.search(r"I_TurnNumber\s*(=|>=|>)\s*(\d+)", line)
        if m:
            turn = int(m[2])
        if turn is not None and turn < first:
            was, line = swap_unit(line, S)
            if was:
                notes.append(f"{n}: turn {turn}: {was} -> {S[was]}")
        elif turn is None and swap_unit(line, S)[0]:
            notes.append(f"{n}: ? {line.strip()} spawns at a turn this tool cannot read")
        out.append(line)
    return "".join(out), notes


def mercs(text, S):
    notes, out = [], []
    for n, line in enumerate(text.splitlines(True), 1):
        was, _ = swap_unit(line, S)
        if was:
            notes.append(f"{n}: {was} taken out")
            continue
        out.append(line)
    return "".join(out), notes


def work():
    S, first, turns = stand_ins(), open_turn(), event_turns()
    assert turns[OPEN_EVENT] == first, (turns[OPEN_EVENT], first)
    jobs = [(EDB, lambda t: edb(t, S, turns, first))]
    jobs += [(p, lambda t: strat(t, S)) for p in STRATS]
    jobs += [(p, lambda t: script(t, S, first)) for p in SCRIPTS]
    jobs += [(p, lambda t: mercs(t, S)) for p in MERCS]
    for rel, fn in jobs:
        if os.path.isfile(os.path.join(MOD, rel)):
            old = read(rel)
            new, notes = fn(old)
            yield rel, old, new, notes


def main(apply):
    left = 0
    for rel, old, new, notes in work():
        print(f"{rel}: {len(notes)}")
        for x in notes:
            print("   ", x)
        left += len(notes)
        if apply and new != old:
            if rel.endswith(("descr_strat.txt", "campaign_script.txt")):
                assert not old.startswith(";;; SHUFFLED START"), f"{rel} is a shuffled copy: restore the default first"
            bak = os.path.join(BACKUP, rel.replace("/", "__"))
            os.makedirs(BACKUP, exist_ok=True)
            if not os.path.exists(bak):
                shutil.copy2(os.path.join(MOD, rel), bak)
            open(os.path.join(MOD, rel), "w", encoding="latin-1", newline="").write(new)
    if apply:
        print("applied; now run gen_start_shuffle.py and gen_invasion_data.py")
        return 0
    return 1 if left else 0


if __name__ == "__main__":
    sys.exit(main("--apply" in sys.argv))
