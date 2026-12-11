"""Move a unit between sound lists in the COMPILED pack data/sounds/events.dat (+ events.idx) - 2026-11-20.
usage: python events_move.py <SS6.3/data> [--apply]

events_patch.py can only ADD names. This removes UNIT from every list that also holds one of GUN_MARKERS (the musket
weapon-sound and fire/reload lists) and adds it to every list holding TO_ANCHOR (the crossbow fire/reload list), with
the anchor's qualifier. First use: "Handgunners" is the Keep Guard, a crossbow unit that kept the vanilla gunner name
and so the arquebus sounds. Format notes: see events_patch.py. Idempotent."""
import sys, os, struct, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from events_patch import find_lists

UNIT = "Handgunners"
GUN_MARKERS = ["Polish Handgunners", "Roman Arquebusiers", "Arquebusiers", "Musketeers"]
TO_ANCHOR = "Iron Crossbowmen"
TO_ALSO = "Rhunnic Crossbowmen"   # a target list must hold this too


def entry_len(fmt, name):
    return len(name) + 1 + (4 if fmt == "q" else 0)


def main():
    DATA = sys.argv[1]; APPLY = "--apply" in sys.argv
    S = os.path.join(DATA, "sounds")
    dat = open(os.path.join(S, "events.dat"), "rb").read(); idx = open(os.path.join(S, "events.idx"), "rb").read()
    assert dat[:20] == idx[:20]
    n = struct.unpack_from("<I", idx, 16)[0]
    E = [list(struct.unpack_from("<4I", idx, 20 + 16 * i)) for i in range(n)]
    u = UNIT.encode("latin-1")
    markers = {m.encode("latin-1") for m in GUN_MARKERS}

    edits = []   # (count_pos, new_count, pos, delete_len, insert_bytes)
    for j, (_, fmt, (entries, end)) in sorted(find_lists(dat, UNIT).items()):
        names = [nm for nm, q, s in entries]
        gun = any(nm in markers for nm in names)
        print(f"list @{j} ({'weapon' if fmt == 'q' else 'fire/reload'}, {len(entries)} names, gun={gun}): "
              f"{', '.join(x.decode('latin-1') for x in names[:6])}{' ...' if len(names) > 6 else ''}")
        if not gun:
            continue
        s = next(s for nm, q, s in entries if nm == u)
        edits.append((j, len(entries) - 1, s, entry_len(fmt, u), b""))
    for j, (_, fmt, (entries, end)) in sorted(find_lists(dat, TO_ANCHOR).items()):
        names = [nm for nm, q, s in entries]
        print(f"target list @{j} ({'weapon' if fmt == 'q' else 'fire/reload'}): {', '.join(x.decode('latin-1') for x in names)}")
        if u in names or TO_ALSO.encode("latin-1") not in names:
            continue   # a one-unit list elsewhere in the pack (voices etc.) is not the crossbow fire list
        aq = next(q for nm, q, s in entries if nm == TO_ANCHOR.encode("latin-1"))
        blob = u + b"\x00" + (struct.pack("<I", aq) if fmt == "q" else b"")
        edits.append((j, len(entries) + 1, end, 0, blob))
    if not edits:
        print("nothing to do"); return

    grow = [0] * n
    out = bytearray(dat)
    for cpos, ncnt, pos, dlen, blob in sorted(edits, key=lambda e: -e[2]):
        b = next(i for i, e in enumerate(E) if e[1] <= pos <= e[1] + e[2] and e[1] <= cpos < e[1] + e[2])
        out[pos:pos + dlen] = blob
        struct.pack_into("<I", out, cpos, ncnt)
        grow[b] += len(blob) - dlen
    shift = 0
    for i in range(n):
        E[i][1] += shift; E[i][2] += grow[i]; shift += grow[i]
    new_idx = bytearray(idx[:20]) + b"".join(struct.pack("<4I", *e) for e in E)
    assert E[-1][1] + E[-1][2] == len(out) and len(new_idx) == len(idx)

    # verify on the result: UNIT is in no gun list and in every target list
    o = bytes(out)
    for j, (_, fmt, (entries, end)) in find_lists(o, UNIT).items():
        names = {nm for nm, q, s in entries}
        assert not (names & markers), f"still in a gun list @{j}"
    for j, (_, fmt, (entries, end)) in find_lists(o, TO_ANCHOR).items():
        names = {nm for nm, q, s in entries}
        if TO_ALSO.encode("latin-1") in names:
            assert u in names, f"not added @{j}"
    print(f"events.dat {len(dat)} -> {len(out)} bytes, {len(edits)} list edits, blocks changed: {[i for i in range(n) if grow[i]]}")
    if APPLY:
        BK = os.path.join(DATA, "_backup_keepguard_sound_2026-11-20", "sounds")
        os.makedirs(BK, exist_ok=True)
        for f in ("events.dat", "events.idx"):
            if not os.path.exists(os.path.join(BK, f)):
                shutil.copy2(os.path.join(S, f), os.path.join(BK, f))
        open(os.path.join(S, "events.dat"), "wb").write(o)
        open(os.path.join(S, "events.idx"), "wb").write(bytes(new_idx))
        print("written (backup in _backup_keepguard_sound_2026-11-20/sounds)")
    else:
        print("[DRY RUN]")


if __name__ == "__main__":
    main()
