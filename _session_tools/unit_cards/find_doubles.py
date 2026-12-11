"""Find units whose unit card is pixel-identical to another unit's card.

Card lookup per unit: data/ui/units/<faction>/#<dictionary>.tga for each owning
faction, then mercs. Writes doubles.json next to this script:
[{hash, units:[{type, dict, soldier, category, class, factions, files}]}]
"""
import hashlib, json, re, sys
from pathlib import Path
from PIL import Image

MOD = Path(__file__).resolve().parents[2]
DATA = MOD / "data"


def units():
    t = (DATA / "export_descr_unit.txt").read_text(encoding="utf-8", errors="replace")
    for b in re.split(r"\n(?=type\s)", t):
        g = lambda k: (re.search(rf"^{k}\s+(.*)$", b, re.M) or [None, ""])[1].split(";")[0].strip()
        if not g("type"):
            continue
        soldier = g("soldier").split(",")[0].strip()
        if not soldier:
            # M2EX mixed unit: soldiers { skeleton ..; default { model model .. } ... }
            m = re.search(r"^soldiers\b.*?\bdefault\s*\{\s*([^\s}]+)", b, re.M | re.S)
            soldier = m.group(1) if m else ""
        yield {"type": g("type"), "dict": g("dictionary"), "soldier": soldier,
               "category": g("category"), "class": g("class"),
               "factions": [f.strip() for f in g("ownership").split(",") if f.strip()],
               "pri": g("stat_pri"), "sec": g("stat_sec"), "attr": g("attributes"),
               "mount": g("mount"), "engine": g("engine"), "officer": g("officer").split(",")[0].strip()}


_cache = {}
def pixhash(p):
    if p not in _cache:
        try:
            im = Image.open(p).convert("RGBA")
            _cache[p] = hashlib.md5(im.tobytes() + bytes(str(im.size), "ascii")).hexdigest()
        except Exception:
            _cache[p] = None
    return _cache[p]


STYLE_KEEP = MOD / "_session_tools" / "fixtures" / "card_style"                   # card_weapon_icons' clean originals (no bg/badge)
PRE = MOD / "_session_tools" / "fixtures" / "rendered_cards_2026-12-01"             # what render install replaced


CURRENT = "--current" in __import__("sys").argv          # compare what is installed now (renders count as fixed)
_man = None


def current_art(p):
    """Installed art without the CW background/badge: the kept clean original while the file is still the
    styler's output, else the file itself."""
    global _man
    if _man is None:
        mf = STYLE_KEEP / "manifest.json"
        _man = json.loads(mf.read_text(encoding="utf-8")) if mf.is_file() else {}
    key = f"{p.parent.name}/{p.name}"
    if key in _man and (STYLE_KEEP / key).is_file():
        if hashlib.sha1(p.read_bytes()).hexdigest() == _man[key]:
            return STYLE_KEEP / key
    return p


def art_of(p):
    if CURRENT:
        return current_art(p)
    """The card's ART as it was before the 2026-12-01 renders, without the Commonwealth
    background + weapon badge: two CW cards with the same picture but different badges
    are still doubled (Polish Light Spears/Halberds/Pikes were missed by comparing styled files)."""
    rel = p.relative_to(MOD)
    for c in (PRE / "_backup_card_style" / p.parent.name / p.name, PRE / rel,
              STYLE_KEEP / p.parent.name / p.name, p):
        if c.is_file():
            return c
    return p


def card_files(u):
    out = []
    for f in u["factions"] + ["mercs"]:
        p = DATA / "ui" / "units" / f / f"#{u['dict']}.tga"
        if p.is_file():
            out.append(p)
    return out


VISUAL = "--visual" in sys.argv        # same picture under different badges/tints (visual_art.py)
RMS_SAME = 0.02                           # calibrated 2026-12-05: same art ~0.0, different Lazarite cards >= 0.08 (L1)


def visual_groups(us):
    """union units whose card files show the same art (any pair of their files within RMS_SAME)"""
    import numpy as np
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from visual_art import fingerprint
    files, owner = [], []
    for i, u in enumerate(us):
        for f in u.get("files", []):
            files.append(f)
            owner.append(i)
    X = np.stack([fingerprint(MOD / f) for f in files]).astype(np.float32)
    n2 = (X * X).sum(1)
    parent = list(range(len(us)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    lim = RMS_SAME ** 2 * X.shape[1]
    for s0 in range(0, len(X), 512):
        d = n2[s0:s0 + 512, None] + n2[None, :] - 2 * X[s0:s0 + 512] @ X.T
        for a, b in zip(*np.nonzero(d < lim)):
            ua, ub = owner[s0 + a], owner[b]
            if ua != ub:
                parent[find(ua)] = find(ub)
    comp = {}
    for i, u in enumerate(us):
        if u.get("files"):
            comp.setdefault(find(i), {})[u["dict"].lower()] = u
    return [{"hash": f"v{k}", "units": list(d.values())} for k, d in comp.items() if len(d) > 1]


def main():
    by_hash = {}
    us = list(units())
    nocard = 0
    for u in us:
        files = card_files(u)
        if not files:
            nocard += 1
            continue
        u["files"] = [str(p.relative_to(MOD)) for p in files]
        hs = {pixhash(art_of(p)) for p in files} - {None}
        for h in hs:
            by_hash.setdefault(h, {})[u["dict"].lower()] = u
    groups = [{"hash": h, "units": list(d.values())} for h, d in by_hash.items() if len(d) > 1]
    if VISUAL:
        groups = visual_groups([u for u in us if u.get("files")])
    groups.sort(key=lambda g: -len(g["units"]))
    (Path(__file__).parent / "doubles.json").write_text(json.dumps(groups, indent=1), encoding="utf-8")
    n = len({u["dict"].lower() for g in groups for u in g["units"]})
    print(f"{len(us)} units, {nocard} without a card file, {len(groups)} doubled cards shared by {n} units")
    nums = [a for a in sys.argv[1:] if a.isdigit()]
    for g in groups[: int(nums[0]) if nums else 15]:
        print(len(g["units"]), [u["type"] for u in g["units"]][:8])


if __name__ == "__main__":
    main()
