"""Build script/ss63/schedule.nut: every scheduled campaign beat, for the date-widget events panel.

Sources (all under the mod's data folder):
  - descr_events.txt         historic / plague / earthquake / flood events and their `date`
  - campaign_script.txt      faction arrivals, Undead waves and The Flood, found by the
                             `;---- ... turn N` headers the generators (gen_undead.py etc.) write
  - text/historic_events.txt event titles ({ID_TITLE})
  - text/expanded.txt        faction display names ({SLOT})

Turns: descr_events `date` and the script's `I_TurnNumber = N` are both the campaign's
turn counter (campaign.turnNumber). With timescale 1.00 a turn is a year.

usage: python gen_event_schedule.py [--apply]     (dry run by default)
"""
import os, re, sys

MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(MOD, "data")
CAMP = os.path.join(DATA, "world", "maps", "campaign", "imperial_campaign")
OUT = os.path.join(MOD, "script", "ss63", "schedule.nut")


def read_text_table(path):
    """{KEY}value lines of a UTF-16 strings file -> {KEY: value} (keys upper-cased)."""
    table = {}
    with open(path, encoding="utf-16") as f:
        for line in f:
            m = re.match(r"\s*\{([^}]+)\}(.*)", line)
            if m:
                table[m.group(1).upper()] = m.group(2).strip()
    return table


def descr_events(titles):
    rows, cur = [], None
    with open(os.path.join(CAMP, "descr_events.txt"), encoding="utf-8", errors="replace") as f:
        for raw in f:
            line = raw.split(";", 1)[0].strip()
            if not line:
                continue
            parts = line.split()
            if parts[0] == "event" and len(parts) >= 3:
                cur = {"kind": parts[1], "id": parts[2]}
                rows.append(cur)
            elif parts[0] == "date" and cur is not None:
                nums = [int(p) for p in parts[1:3]]
                cur["turn"], cur["turnMax"] = nums[0], nums[-1]
    out = []
    for r in rows:
        if "turn" not in r:
            print("  ! no date, skipped:", r["id"])
            continue
        title = titles.get(f"{r['id'].upper()}_TITLE")
        kind = r["kind"]
        if kind == "historic":
            kind = "escalation" if r["id"].upper().startswith("ESC_") else (
                "plague" if r["id"].startswith("black_death") else
                "council" if "council" in r["id"] else "historic")
        if title is None:
            title = r["id"].replace("_", " ").capitalize()
            print(f"  ! no title for {r['id']}, using '{title}'")
        out.append({"turn": r["turn"], "turnMax": r["turnMax"], "kind": kind, "title": title})
    return out


def script_beats(names):
    out = []
    head = re.compile(r"^;---- (.*?)\s*$")
    with open(os.path.join(CAMP, "campaign_script.txt"), encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    for i, raw in enumerate(lines):
        m = head.match(raw)
        if not m or "turn" not in m.group(1):
            continue
        text = m.group(1)
        turn = re.search(r"turn (\d+)", text)
        if not turn:
            continue
        turn = int(turn.group(1))
        # the block's own trigger must agree with its header, or the header is stale
        block = "".join(lines[i + 1:i + 6])
        trig = re.search(r"I_TurnNumber = (\d+)", block)
        if not trig or int(trig.group(1)) != turn:
            print(f"  ! header/trigger mismatch at line {i + 1}: {text}")
            continue
        if text.startswith("wave:"):
            cities, stacks = re.search(r"(\d+) (?:undead )?cities, (\d+) stacks", text).groups()
            title = f"Undead rise from {cities} {'city' if cities == '1' else 'cities'} ({stacks} {'stack' if stacks == '1' else 'stacks'} each)"
            out.append({"turn": turn, "turnMax": turn, "kind": "undead", "title": title})
        elif text.startswith("the flood"):
            out.append({"turn": turn, "turnMax": turn, "kind": "flood_undead",
                        "title": "The Flood: the dead rise in every undead city"})
        elif "surge" in text:   # rehome 2026-11-13: "<title> (ESC_KEY), turn N: the <faction> surge ..."
            # "the faction's surge" does not name it: the block's own condition does
            f = re.search(r"the ([a-z_]+) surge", text) or re.search(r"I_NumberOfSettlements ([a-z_]+) >", block)
            nm = names.get(f.group(1).upper()) if f else None
            out.append({"turn": turn, "turnMax": turn, "kind": "surge", "title": (nm + ": the surge") if nm else text.split(" (")[0]})
        else:
            slot = re.search(r"\(([a-z_]+)\)", text)
            name = names.get(slot.group(1).upper()) if slot else None
            name = name or text.split(" (")[0]
            out.append({"turn": turn, "turnMax": turn, "kind": "invasion", "title": name})
    return out


def nut_string(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def main():
    apply = "--apply" in sys.argv
    titles = read_text_table(os.path.join(DATA, "text", "historic_events.txt"))
    names = read_text_table(os.path.join(DATA, "text", "expanded.txt"))
    rows = descr_events(titles) + script_beats(names)
    rows.sort(key=lambda r: (r["turn"], r["kind"]))

    body = [
        "// GENERATED by _session_tools/gen_event_schedule.py from descr_events.txt, campaign_script.txt",
        "// and the text files. Do not edit by hand: re-run the generator with --apply.",
        "// turn / turnMax: the campaign turn counter (campaign.turnNumber); equal unless the event has a date range.",
        "return [",
    ]
    for r in rows:
        body.append(f"  {{ turn = {r['turn']}, turnMax = {r['turnMax']}, kind = \"{r['kind']}\", title = {nut_string(r['title'])} }}")
    body.append("]")
    text = "\n".join(body) + "\n"

    kinds = {}
    for r in rows:
        kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
    print(f"{len(rows)} beats: " + ", ".join(f"{k} {v}" for k, v in sorted(kinds.items())))
    for r in rows[:6]:
        print(f"  turn {r['turn']:>3}  {r['kind']:<12} {r['title']}")
    print("  ...")
    if apply:
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        with open(OUT, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        print("wrote", OUT)
    else:
        print("dry run; pass --apply to write", OUT)


if __name__ == "__main__":
    main()
