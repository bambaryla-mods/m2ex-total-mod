"""Rebuild the small copies (mipmaps) of unit relief maps that were written black or dark.

texio.save used to shrink RGBA images in one go; Pillow blackens pixels whose alpha is 0, and relief maps have
alpha 0. Black decodes to a backwards normal: hard dark triangles on units past a few metres, flickering bands on flags.
Takes every texture in the relief slot of battle_models.modeldb, compares its small copies with correctly made
ones, rebuilds those where that at least halves the damage. The full-size image keeps its bytes.

    python fix_mips.py            dry run
    python fix_mips.py --apply    originals go to data/_backup_mips (an existing backup is never overwritten)
    python fix_mips.py --remove   put back every file nobody has changed since
"""
import hashlib, io, json, os, re, shutil, struct, subprocess, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "unit_models"))
from texio import shrink

DATA = os.path.normpath(os.path.join(HERE, "..", "data"))
BACKUP = os.path.join(DATA, "_backup_mips")
STATE = os.path.join(BACKUP, "state.json")
DARK, SHARE = 24, .002        # a spot is bad when this much darker than it should be; a map when this share of it is


def sha(b):
    return hashlib.sha1(b).hexdigest()


def relief_maps():
    """second texture of every colour + relief pair in the modeldb"""
    db = open(os.path.join(DATA, "unit_models", "battle_models.modeldb"), "rb").read().decode("latin1")
    tex = list(re.finditer(r"unit_models/[^\r\n]*?\.texture", db, re.I)); out = {}; i = 0
    while i + 1 < len(tex):
        if re.fullmatch(r"\s*\d+\s*", db[tex[i].end():tex[i + 1].start()]):
            out[tex[i + 1][0].lower()] = tex[i + 1][0]; i += 2
        else:
            i += 1
    return [p for p in out.values() if os.path.isfile(os.path.join(DATA, p))]


class Dds:
    def __init__(self, b):
        self.b, self.o = b, b.index(b"DDS ", 0, 4096) + 128
        self.h = b[self.o - 128:self.o]
        self.H, self.W = struct.unpack_from("<II", self.h, 12)
        self.n = max(1, struct.unpack_from("<I", self.h, 28)[0]); self.cc = self.h[84:88]
        self.bl = {b"DXT1": 8, b"DXT3": 16, b"DXT5": 16}[self.cc]
        self.at = [self.o]
        for k in range(self.n): self.at.append(self.at[-1] + self.length(k))
        assert self.at[-1] <= len(b), "cut short"

    def dims(self, k):
        return max(1, self.W >> k), max(1, self.H >> k)

    def length(self, k):
        w, h = self.dims(k); return (w + 3) // 4 * ((h + 3) // 4) * self.bl

    def level(self, k):
        w, h = self.dims(k); hd = bytearray(self.h); struct.pack_into("<II", hd, 12, h, w); struct.pack_into("<I", hd, 28, 0)
        return Image.open(io.BytesIO(bytes(hd) + self.b[self.at[k]:self.at[k + 1]])).convert("RGBA")

    def encode(self, im):
        w, h = im.size; a = np.pad(np.asarray(im), ((0, -h % 4), (0, -w % 4), (0, 0)), "edge"); s = io.BytesIO()
        Image.fromarray(a).save(s, "DDS", pixel_format=self.cc.decode()); return s.getvalue()[128:]


def good(d):
    cur = d.level(0); out = []
    for k in range(1, d.n):
        cur = shrink(cur, d.dims(k), Image.BOX); out.append(cur)
    return out


def badness(d, right):
    """largest share of a small copy that is much darker than it should be (1x1 to 8x8 copies are skipped)"""
    worst = 0.
    for k, r in enumerate(right, 1):
        if min(r.size) < 16 and k > 1: break
        cell = (max(1, r.width // 4), max(1, r.height // 4))
        a, b = (np.asarray(shrink(x.convert("RGB"), cell, Image.BOX)).astype(int) for x in (d.level(k), r))
        worst = max(worst, float(((b - a).max(2) > DARK).mean()))
    return worst


def work(job):
    rel, apply = job; p = os.path.join(DATA, rel)
    try:
        b = open(p, "rb").read(); d = Dds(b)
        if d.n < 2: return rel, "one size only", 0., None
        right = good(d); bad = badness(d, right)
        if bad <= SHARE: return rel, "fine", bad, None
        new = b[:d.at[1]] + b"".join(d.encode(im) for im in right) + b[d.at[-1]:]
        assert len(new) == len(b) and new[:d.at[1]] == b[:d.at[1]]
        if badness(Dds(new), right) > bad / 2: return rel, "compression noise", bad, None    # the encoder alone does this much
        if not apply: return rel, "bad", bad, None
        q = os.path.join(BACKUP, rel)
        os.makedirs(os.path.dirname(q), exist_ok=True)
        if not os.path.exists(q): shutil.copy2(p, q)
        assert open(q, "rb").read() == b, "another backup is in the way"
        with open(p + ".tmp", "wb") as f: f.write(new)
        os.replace(p + ".tmp", p)
        return rel, "rebuilt", bad, (sha(b), sha(new))
    except Exception as e:
        return rel, "ERROR " + repr(e)[:120], 0., None


def main():
    apply, remove = "--apply" in sys.argv, "--remove" in sys.argv
    if (apply or remove) and b"M2EX.exe" in subprocess.run(["tasklist"], capture_output=True).stdout:
        sys.exit("close the game first")
    state = json.load(open(STATE)) if os.path.exists(STATE) else {}
    if remove:
        for rel, (old, new) in list(state.items()):
            p, q = os.path.join(DATA, rel), os.path.join(BACKUP, rel)
            if sha(open(p, "rb").read()) == new: shutil.copy2(q, p); del state[rel]
            else: print("changed since, left alone:", rel)
        json.dump(state, open(STATE, "w"), indent=0); print("still rebuilt:", len(state)); return
    jobs = [(r, apply) for r in sorted(relief_maps())]; res = []
    with Pool(max(2, os.cpu_count() // 2)) as pool:
        for r in pool.imap_unordered(work, jobs, 4):
            res.append(r)
            if r[3]: state[r[0]] = r[3]
    if apply: os.makedirs(BACKUP, exist_ok=True); json.dump(state, open(STATE, "w"), indent=0)
    count = {}
    for r in res: count[r[1]] = count.get(r[1], 0) + 1
    print(len(res), "relief maps:", count)
    for r in sorted(res, key=lambda r: r[2]):
        if "-v" in sys.argv and r[1] not in ("fine", "compression noise") or r[1].startswith("ERROR"): print(f"  {r[2]:.3f} {r[1]} {r[0]}")
    json.dump(res, open(os.path.join(os.environ.get("TEMP", "."), "fix_mips_report.json"), "w"))


if __name__ == "__main__":
    main()
