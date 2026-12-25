"""Put every `position` of descr_events.txt (plague, earthquake, flood) on a town tile of the installed map.

The map remaps move the coordinates but not always onto the town, so events landed beside it. A position that is not on
a town goes to the town of the province it stands in; one that would repeat a town of the same event type is dropped.
Re-runnable; part of regen.sh.      usage: python event_towns.py [--apply]     (dry run by default)
"""
import os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
BASE = os.path.join(ROOT, "data", "world", "maps", "base")
EVENTS = os.path.join(ROOT, "data", "world", "maps", "campaign", "imperial_campaign", "descr_events.txt")
NAMED = {"earthquake_in_alexandria": "Alexandria", "earthquake_in_alexandria_2": "Alexandria"}  # the old tile is in Cairo's province now
POS = re.compile(r"(\s*position\s+)(\d+)\s*,\s*(\d+)")


def load_map():
    """-> (town tile -> settlement, function tile -> settlement of its province)"""
    raw = open(os.path.join(BASE, "map_regions.tga"), "rb").read()
    w, h, b = int.from_bytes(raw[12:14], "little"), int.from_bytes(raw[14:16], "little"), raw[16] // 8
    assert raw[2] == 2 and not raw[17] & 0x20, "expected an uncompressed bottom-up tga"
    px = raw[18 + raw[0]:]
    at = lambda x, y: px[(y * w + x) * b:(y * w + x) * b + 3][::-1]
    lines = [l.split(";")[0].strip() for l in open(os.path.join(BASE, "descr_regions.txt"), encoding="latin-1")]
    lines = [l for l in lines if l]
    sett = {}
    for i, l in enumerate(lines):
        m = re.fullmatch(r"(\d+)\s+(\d+)\s+(\d+)", l)
        if m:
            sett[bytes(map(int, m.groups()))] = lines[i - 3]     # settlement, faction, rebels, colour
    towns = {}
    for i in range(w * h):
        if px[i * b:i * b + 3] == b"\0\0\0":
            x, y = i % w, i // w
            near = [at(x + dx, y + dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
            near = [c for c in near if c in sett]
            towns[x, y] = sett[max(set(near), key=near.count)]
    return towns, lambda x, y: sett.get(at(x, y))


def fix(text, towns, province_town):
    """-> (new text, log lines)"""
    tile = {n: t for t, n in towns.items()}
    lines = text.split("\n")
    kind = name = None
    where = []                                                   # (line, kind, name, tile)
    for i, l in enumerate(lines):
        m = re.match(r"event\s+(\S+)\s+(\S+)", l)
        if m:
            kind, name = m.groups()
        m = POS.match(l)
        if m:
            where.append((i, kind, name, (int(m[2]), int(m[3]))))
    taken = {(k, p) for _, k, _, p in where if p in towns}
    log, drop = [], set()
    for i, k, n, p in where:
        if p in towns:
            continue
        s = NAMED.get(n) or province_town(*p)
        assert s in tile, f"{n} {p}: no town for this tile"
        q = tile[s]
        if k == "plague" and (k, q) in taken:
            drop.add(i); log.append(f"{n} {p}: dropped, {s} is already hit")
            continue
        taken.add((k, q))
        lines[i] = POS.sub(lambda m: f"{m[1]}{q[0]}, {q[1]}", lines[i], count=1)
        log.append(f"{n} {p} -> {s} {q}")
    return "\n".join(l for i, l in enumerate(lines) if i not in drop), log


if __name__ == "__main__":
    text = open(EVENTS, "rb").read().decode("latin-1")
    new, log = fix(text, *load_map())
    print("\n".join(log))
    if "--apply" in sys.argv and new != text:
        open(EVENTS, "wb").write(new.encode("latin-1"))
    print(f"{len(log)} positions fixed" + ("" if "--apply" in sys.argv else " (dry run)"))
