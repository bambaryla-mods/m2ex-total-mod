"""Make data/sounds/events.dat readable for M2EX 24/12 (2026-12-25).

That build added campaign event types. Every entry of the pack's event sound bank (record type 10, "BANK: event_sounds")
holds one yes/no byte per event type, so the old, shorter lists read as "sound pack: corrupt data record", the whole pack is
refused and the game runs silent (its own text fallback does not parse in SS6.3). This adds the missing bytes, all "no", to
the end of each list. Nothing else changes. Idempotent; --remove takes the bytes out again (for a build older than 24/12).
If a later build adds event types again: raise TYPES until the pack loads (log: "events pack loaded").

    python -I events_pad.py [--apply | --remove]       game closed
"""
import os, struct, sys
SND = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "sounds", "events")
OLD = 257                      # bytes of an entry after its samples, up to the build of 2026-12-07
ADD = 1                        # event types the current build has on top of that


def entries(b, tail):
    """[(start, end)] of every entry of the bank; raises when the bytes do not fit the layout exactly"""
    n, = struct.unpack_from("<I", b, 5); p = 9; out = []
    assert b[:5] == b"\n\0\0\0\1"
    for _ in range(n):
        s = p; has, = struct.unpack_from("<I", b, p + 5); p += 9
        assert b[s] == 1 and has in (0, 1), (s, has)
        if has:
            k, = struct.unpack_from("<I", b, p); p += 4
            for _ in range(k):
                assert b[p:p + 5] == b"data/", p
                p = b.index(b"\0", p) + 1 + 50
        p += tail
        assert struct.unpack_from("<I", b, p - 4)[0] == 7, p
        out.append((s, p))
    assert p == len(b), (p, len(b))
    return out


def pad(b, old, new):
    """the bank with `old` byte tails turned into `new` byte ones: only the end of each yes/no list, always zeros"""
    out = [b[:9]]
    for s, e in entries(b, old):
        cut = e - 5            # one more byte and a u32 follow the list
        if new >= old:
            out += [b[s:cut], bytes(new - old), b[cut:e]]
        else:
            assert not any(b[cut - (old - new):cut])
            out += [b[s:cut - (old - new)], b[cut:e]]
    return b"".join(out)


def load(base=SND):
    i = open(base + ".idx", "rb").read(); d = open(base + ".dat", "rb").read(); n, = struct.unpack_from("<I", i, 16)
    r = [list(struct.unpack_from("<4I", i, 20 + 16 * k)) for k in range(n)]
    return i[:20], r, [d[a[1]:a[1] + a[2]] for a in r]


def build(head, recs, blobs):
    o = 20; idx = b""
    for r, b in zip(recs, blobs):
        idx += struct.pack("<4I", r[0], o, len(b), r[3]); o += len(b)
    return head + idx, head + b"".join(blobs)


def bank(recs, blobs):
    k = [i for i, (r, b) in enumerate(zip(recs, blobs)) if r[3] == 4 and b[:4] == b"\n\0\0\0"]
    assert len(k) == 1, k
    return k[0]


def width(b):
    for t in range(OLD, OLD + 64):
        try:
            entries(b, t); return t
        except (AssertionError, struct.error, ValueError):
            pass
    raise SystemExit("event bank: unknown layout, nothing written")


def main():
    head, recs, blobs = load(); k = bank(recs, blobs); now = width(blobs[k]); want = OLD if "--remove" in sys.argv else OLD + ADD
    print(f"event bank: {len(entries(blobs[k], now))} entries, {now - OLD} added types, wanted {want - OLD}")
    if now != want and ("--apply" in sys.argv or "--remove" in sys.argv):
        blobs[k] = pad(blobs[k], now, want); idx, dat = build(head, recs, blobs)
        for ext, data in ((".dat", dat), (".idx", idx)):
            open(SND + ext + ".tmp", "wb").write(data)
        for ext in (".dat", ".idx"):
            os.replace(SND + ext + ".tmp", SND + ext)
        print("written")


if __name__ == "__main__":
    main()
