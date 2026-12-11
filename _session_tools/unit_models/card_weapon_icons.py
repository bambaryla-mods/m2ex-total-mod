"""Commonwealth small unit cards: group-coloured background + weapon badge (user 2026-11-30, replaces the 2026-11-16
card_backgrounds.py tint and the 2026-11-22 bottom-left badge, which the upgrade icons covered).

Every Commonwealth unit's card (ui/units/commonwealth/#<dict>.tga, and its ui/units/mercs/ copy: the one the game
shows for mercenary_unit units) is rebuilt from its CLEAN original as
    flat background colour at ALPHA under the card  +  weapon badge on the RIGHT edge, a little below the middle.
Background (user 2026-11-30): Polonus blueish, Romanus reddish, Britonus greenish, Burgher graphite, native troops
(protectorates/regionals recruited in castles + the lore regiments) cappuccino, knightly orders eggshell white,
everything else neutral grey. Badges: sword, spear, bow, crossbow, gun, cannon (siege), ship.

Clean originals live in _session_tools/fixtures/card_style/<folder>/ with manifest.json = the sha1 of every card this tool wrote.
A card whose bytes still match the manifest is rebuilt from its kept original; a card another tool replaced (or a copy
of one of our cards) is taken as the new original, after stripping an old tint/badge if it has one. Re-running is safe.
Knightly order cards (dictionary Ord_*) are styled by orders_build.units each time it copies them (stamp(..., "orders")).
usage: python card_weapon_icons.py [--apply] [--list]   (always writes a review sheet to _stage_card_icons/review.png)
"""
import os, re, sys, io, json, shutil, hashlib, collections
from PIL import Image, ImageDraw, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(os.path.dirname(HERE))
DATA = os.path.join(MOD, "data")
BK = os.path.join(MOD, "_session_tools", "fixtures", "card_style")
MANIFEST = os.path.join(BK, "manifest.json")
OLD_BADGE_BK = os.path.join(MOD, "_session_tools", "fixtures", "card_icons")                 # 2026-11-22 pre-badge originals (migration)
OLD_TINT_BK = os.path.join(MOD, "_session_tools", "fixtures", "card_bg_2026-11-16", "ui", "units")   # 2026-11-16 pre-tint originals
STAGE = os.path.join(HERE, "_stage_card_icons")
APPLY = "--apply" in sys.argv
S = 64            # badge drawn at this size, then scaled to the card
ALPHA = 150
COLOURS = {"polonus": (40, 72, 168), "romanus": (168, 38, 38), "british": (40, 132, 58), "burgher": (44, 46, 50),
           "native": (168, 126, 92), "orders": (240, 234, 214), "other": (165, 165, 165)}
ALPHAS = {"burgher": 205}    # graphite has to read darker than the neutral grey of "other"
KINDS = ("sword", "spear", "bow", "xbow", "gun", "cannon", "ship")
SCHOOLS = {"polonus", "romanus", "british", "burgher"}
LORE = {"dunedain", "dwarves", "elves", "northmen"}
ORDER_SETS = ("tw_dawnguard_", "tw_hunters_order_", "tw_oathkeeper")    # TESTWUP order/oath troops (rewards)


def field(b, k):
    m = re.search(rf"(?m)^{k}\s+([^\r\n;]*)", b)
    return m.group(1).strip() if m else ""


def weapon(b):
    cat = field(b, "category")
    if cat in ("siege", "handler"):
        return "cannon"
    if cat == "ship":
        return "ship"
    pri = [x.strip() for x in field(b, "stat_pri").split(",")]
    if len(pri) > 6 and pri[2] != "no" and pri[5] == "missile":
        if "gunpowder" in pri[6] or "bullet" in pri[2]:
            return "gun"
        return "xbow" if "bolt" in pri[2] else "bow"
    # melee: what the model actually holds = its modeldb skeleton (the EDU sound token is unreliable on cloned units)
    m = re.search(r"(?m)^soldier\s+([^,\s]+)", b)
    mount = SKEL.get(m.group(1).lower()) if m else None
    if mount:
        sk = mount["pskel"].lower()
        if "javelin" in sk:
            sk = (mount.get("sskel") or "").lower() or sk
        if any(x in sk for x in ("lance", "spear", "pike", "halberd")):
            return "spear"
        if any(x in sk for x in ("sword", "mace", "axe", "knife", "hammer")):
            return "sword"
    thrown = len(pri) > 5 and pri[2] != "no" and pri[5] == "thrown"
    line = [x.strip() for x in field(b, "stat_sec" if thrown else "stat_pri").split(",")]
    attr = field(b, "stat_sec_attr" if thrown else "stat_pri_attr")
    if "spear" in attr or "pike" in attr or (len(line) > 8 and line[8] == "spear"):
        return "spear"
    return "sword"


def badge(kind):
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((1, 1, S - 2, S - 2), radius=12, fill=(20, 18, 14, 215), outline=(196, 160, 90, 255), width=3)
    ink, gold, w = (236, 224, 196, 255), (196, 160, 90, 255), 5
    if kind == "sword":
        d.line((32, 8, 32, 46), fill=ink, width=7)                # upright blade
        d.polygon([(28, 10), (36, 10), (32, 3)], fill=ink)        # point
        d.line((16, 44, 48, 44), fill=ink, width=7)               # wide crossguard
        d.line((32, 46, 32, 58), fill=gold, width=6)              # grip
    elif kind == "spear":
        d.line((32, 26, 32, 60), fill=gold, width=4)              # wooden shaft
        d.polygon([(32, 3), (20, 28), (32, 23), (44, 28)], fill=ink)  # big head
    elif kind == "bow":
        d.arc((10, 8, 44, 56), start=-80, end=80, fill=ink, width=w)   # stave
        d.line((27, 9, 27, 55), fill=gold, width=2)                    # string
        d.line((14, 32, 54, 32), fill=ink, width=3)                    # arrow
        d.polygon([(56, 32), (49, 27), (49, 37)], fill=ink)
    elif kind == "xbow":
        d.arc((10, 10, 54, 34), start=180, end=360, fill=ink, width=w)  # prod
        d.line((32, 12, 32, 54), fill=ink, width=6)                    # stock
        d.line((11, 22, 53, 22), fill=gold, width=2)                   # string
        d.line((26, 50, 38, 50), fill=ink, width=4)
    elif kind == "gun":
        d.line((10, 44, 54, 20), fill=ink, width=5)               # barrel
        d.polygon([(10, 44), (8, 54), (22, 50), (20, 40)], fill=ink)   # stock
        d.line((30, 38, 33, 46), fill=gold, width=3)              # lock / trigger
    elif kind == "cannon":
        d.line((12, 36, 52, 20), fill=ink, width=10)              # barrel
        d.ellipse((50, 16, 58, 24), fill=ink)                     # muzzle
        d.ellipse((18, 34, 40, 56), outline=gold, width=4)        # wheel
        d.line((29, 45, 29, 45), fill=gold, width=4)              # hub
    elif kind == "ship":
        d.line((32, 8, 32, 44), fill=gold, width=4)               # mast
        d.polygon([(34, 10), (34, 40), (52, 40)], fill=ink)       # sail
        d.polygon([(10, 44), (54, 44), (46, 56), (18, 56)], fill=ink)  # hull
    return im


def badge_box(W, H):
    """right edge, a little below the middle (user's mark, 2026-11-30): clear of the upgrade icons bottom-left"""
    s = max(14, round(W * 0.36))
    return s, W - s - 1, round(H * 0.56 - s / 2)


def style(card, kind, colour):
    """card (RGBA, clean) -> background colour under it + badge on top (no badge on cannons)"""
    out = Image.new("RGBA", card.size, COLOURS[colour] + (ALPHAS.get(colour, ALPHA),)) if colour \
        else Image.new("RGBA", card.size)
    out.alpha_composite(card)
    if kind == "cannon":   # user 2026-12-03: artillery cards show the gun itself, no badge (background only)
        return out
    s, x, y = badge_box(*card.size)
    out.alpha_composite(badge(kind).resize((s, s), Image.LANCZOS), (x, y))
    return out


def skipped(dic):
    """knightly order units (dictionary Ord_*) are styled by orders_build.units each time it copies their cards: they
    are re-copied on every rebuild, so an original kept here would go stale and a re-run here would stamp twice"""
    return dic.lower().startswith("ord_")


def stamp(path, kind, colour=None):
    """style the (clean) card at path in place: used by tools that have just copied a fresh card"""
    save_card(style(Image.open(path).convert("RGBA"), kind, colour), path)


def clean_source(path):
    """a tool about to copy a card: when path is one this tool styled, the kept clean original instead (no stacking)"""
    if not os.path.exists(MANIFEST):
        return path
    man = json.load(open(MANIFEST))
    rel = os.path.relpath(os.path.abspath(path), os.path.join(DATA, "ui", "units")).replace("\\", "/")
    keep = os.path.join(BK, *rel.split("/"))
    if rel in man and os.path.exists(keep) and hashlib.sha1(open(path, "rb").read()).hexdigest() == man[rel]:
        return keep
    return path


def card_bytes(im):
    """like make_cards.save_card: RLE (type 10), 32-bit, bottom-left origin, no TGA 2.0 footer"""
    b = io.BytesIO(); im.save(b, "TGA", compression="tga_rle"); d = b.getvalue()
    if d.endswith(b"TRUEVISION-XFILE.\x00"):
        d = d[:-26]
    assert d[2] == 10 and d[16] == 32
    return d


def save_card(im, path):
    d = card_bytes(im)
    open(path, "wb").write(d)
    return hashlib.sha1(d).hexdigest()


def load_skeletons():
    sys.path.insert(0, HERE)
    from modeldb import parse
    t = open(os.path.join(DATA, "unit_models", "battle_models.modeldb"), encoding="latin-1", newline="").read()
    return {e["name"].lower(): e["mounts"][0] for e in parse(t)[2] if e.get("mounts")}


SKEL = {}


# ---- which colour --------------------------------------------------------------------------------------------------
def recruit_groups():
    t = open(os.path.join(MOD, "script", "ss63", "recruit_groups.nut"), encoding="utf-8").read()
    return {m.group(1).replace('\\"', '"'): set(re.findall(r'"(\w+)"', m.group(2)))
            for m in re.finditer(r'^\s*\["(.+?)"\] = \[([^\]]*)\]', t, re.M)}


def colour_of(typ, dic, gs):
    low = typ.lower()
    if dic.lower().startswith("ord_") or low.startswith(ORDER_SETS):
        return "orders"
    m = re.match(r"legion_(polonus|romanus|britonus|burgensis)_", dic.lower())     # legion lines (no recruit lines yet)
    if m:
        return {"britonus": "british", "burgensis": "burgher"}.get(m.group(1), m.group(1))
    sch = gs & SCHOOLS
    if len(sch) == 1:
        return next(iter(sch))                       # also "Armored Clergy" = other + polonus (core castle line)
    if "native" in gs or gs & LORE or dic.lower().startswith("prot_"):
        return "native"
    return "other"


# ---- clean originals -----------------------------------------------------------------------------------------------
def same(a, b):
    return a.size == b.size and ImageChops.difference(a, b).getbbox() is None


def _old_badge(im, kind):
    im = im.copy(); W, H = im.size; s = max(14, round(W * 0.40))
    im.alpha_composite(badge(kind).resize((s, s), Image.LANCZOS), (1, H - s - 1))
    return im


OLD_COL = [(0, 19, 127), (0, 127, 14), (127, 0, 0), (0, 0, 0), (127, 51, 0), (110, 110, 110)]


def tint_of(im):
    """the flat tint a card carries (most common edge pixel), or None for a clear card"""
    W, H = im.size
    edge = [im.getpixel((x, 0)) for x in range(W)] + [im.getpixel((0, y)) for y in range(H)] + \
           [im.getpixel((W - 1, y)) for y in range(H)]
    px, n = collections.Counter(edge).most_common(1)[0]
    return px if 40 < px[3] < 250 and n >= 8 else None


def untint(im, t):
    """invert 'card over flat colour t': alpha a' = a + A(1-a), rgb' = (c a + col A (1-a)) / a'"""
    import numpy as np
    p = np.asarray(im, dtype=np.float64) / 255.0
    col, A = np.array(t[:3]) / 255.0, t[3] / 255.0
    oa = p[..., 3]
    a = np.clip((oa - A) / (1 - A), 0, 1)
    c = (p[..., :3] * oa[..., None] - col * A * (1 - a[..., None])) / np.maximum(a[..., None], 1e-6)
    c = np.clip(c, 0, 1)
    out = np.dstack([c, a])
    out[a < 0.02] = 0
    return Image.fromarray((out * 255 + 0.5).astype(np.uint8), "RGBA")


def migrate(folder, f, cur):
    """the clean original of a card that was never styled by this tool: strip the 2026-11-22 badge and the
    2026-11-16 tint via their backups when those still match, else subtract a hand-made tint mathematically"""
    how = []
    b = os.path.join(OLD_BADGE_BK, folder, f)
    if os.path.exists(b):
        bi = Image.open(b).convert("RGBA")
        if any(same(_old_badge(bi, k), cur) for k in KINDS[:5]):
            cur = bi; how.append("old badge")
    t = tint_of(cur)
    if t:
        b = os.path.join(OLD_TINT_BK, folder, f)
        bi = Image.open(b).convert("RGBA") if os.path.exists(b) else None
        if bi is not None and any(same(Image.alpha_composite(Image.new("RGBA", bi.size, c + (100,)), bi), cur)
                                  for c in OLD_COL):
            cur = bi; how.append("old tint (backup)")
        else:
            cur = untint(cur, t); how.append(f"tint {t} subtracted")
    return cur, how


def main():
    SKEL.update(load_skeletons())
    groups = recruit_groups()
    edu = open(os.path.join(DATA, "export_descr_unit.txt"), encoding="latin-1").read()
    jobs = {}
    for b in re.split(r"\n(?=type\s)", edu):
        if not re.match(r"type\s", b):
            continue
        own = {x.strip() for x in field(b, "ownership").split(",")}
        if "commonwealth" not in own:
            continue
        typ = re.match(r"type\s+(.+?)\s*$", b, re.M).group(1)
        dic = field(b, "dictionary")
        if skipped(dic):
            continue
        merc = "mercenary_unit" in field(b, "attributes")
        dirs = ["commonwealth"] + (["mercs"] if merc or own <= {"commonwealth", "slave"} else [])
        for d in dirs:
            folder = os.path.join(DATA, "ui", "units", d)
            want = f"#{dic}.tga".lower()
            hit = next((f for f in LISTING.setdefault(d, os.listdir(folder)) if f.lower() == want), None)
            if hit:
                jobs[(d, hit)] = (typ, weapon(b), colour_of(typ, dic, groups.get(typ, set())))
    man = json.load(open(MANIFEST)) if os.path.exists(MANIFEST) else {}
    by_sha = {v: k for k, v in man.items()}
    out, how_n, new_man = [], collections.Counter(), dict(man)
    for (d, f), (typ, kind, colour) in sorted(jobs.items()):
        rel = f"{d}/{f}"
        cur_p = os.path.join(DATA, "ui", "units", d, f)
        raw = open(cur_p, "rb").read()
        sha = hashlib.sha1(raw).hexdigest()
        cur = Image.open(io.BytesIO(raw)).convert("RGBA")
        keep = os.path.join(BK, d, f)
        if man.get(rel) == sha and os.path.exists(keep):
            clean, how = Image.open(keep).convert("RGBA"), ["kept original"]
        elif sha in by_sha and os.path.exists(os.path.join(BK, *by_sha[sha].split("/"))):
            clean, how = Image.open(os.path.join(BK, *by_sha[sha].split("/"))).convert("RGBA"), ["copy of " + by_sha[sha]]
        else:
            clean, how = migrate(d, f, cur)
            how = how or ["clear original"]
        how_n[how[0].split(" (")[0] if not how[0].startswith("tint") else "tint subtracted"] += 1
        card = style(clean, kind, colour)
        out.append((typ, kind, colour, card, how))
        if APPLY:
            os.makedirs(os.path.dirname(keep), exist_ok=True)
            clean.save(keep)                                  # plain TGA, read back by this tool only
            new_man[rel] = save_card(card, cur_p)
    if APPLY:
        os.makedirs(BK, exist_ok=True)
        json.dump(new_man, open(MANIFEST, "w"), indent=0, sort_keys=True)
    # review sheet: grouped by colour, on the in-game parchment the cards sit on
    cols, cw, ch = 32, 48, 64
    out.sort(key=lambda r: (list(COLOURS).index(r[2]), r[1], r[0]))
    sheet = Image.new("RGBA", (cols * cw, ((len(out) + cols - 1) // cols) * ch), (218, 210, 200, 255))
    for i, (_t, _k, _c, c, _h) in enumerate(out):
        sheet.alpha_composite(c.resize((cw, ch)), ((i % cols) * cw, (i // cols) * ch))
    os.makedirs(STAGE, exist_ok=True)
    sheet.save(os.path.join(STAGE, "review.png"))
    print(len(out), "cards", dict(collections.Counter(r[1] for r in out)))
    print("colours", dict(collections.Counter(r[2] for r in out)))
    print("source", dict(how_n), "applied" if APPLY else "(dry run)")
    return out


LISTING = {}

if __name__ == "__main__":
    res = main()
    if "--list" in sys.argv:
        for t, k, c, _, h in res:
            print(f"{c:8} {k:6} {t:45} {'; '.join(h)}")
