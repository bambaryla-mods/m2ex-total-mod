"""Empire-style ship flags (M2EX descr_ex `etw_ship_flags`): build the per-faction flag pictures and the
strength-ladder pictures in data/banners/etw_flags/.

Each flag is a HANGING banner: the pole model is SS6.3's army banner (banners/strat_flag.cas), whose cloth
rectangle ('banner' geometry) is 2.28 x 5.71 - it hangs from a crossbar. The engine stretches the picture over
that rectangle, so the art is drawn at the cloth's own shape and then resized to a 256x512 texture. Design: the
faction's primary colour, a secondary-colour band across the top (under the crossbar) and the faction's banner emblem - its cell of banners/symbolsN.tga (cell = standard_index,
sheet = index // 4 + 1, cells TL TR BL BR; an empty .tga falls back to its .dds, as banner_cells.py does).

The ladder: strength_back.tga (the frame) and strength_cells.tga (ten white cells, tinted by the engine with
etw_flag_navy_colour), 32x160 each.

The descr_ex.txt lines that turn this on live in data/descr_ex.txt (etw_* block); this script prints the
etw_flag_strat_model lines to use (the engine takes at most 16).

usage: python gen_etw_flags.py [--apply]     (dry run by default; always writes the preview)
"""
import collections, os, re, sys
from PIL import Image, ImageDraw

MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(MOD, "data")
OUT = os.path.join(D, "banners", "etw_flags")
PREVIEW = os.path.join(MOD, "_session_tools", "etw_flags_preview.png")
TEX_W, TEX_H = 256, 512              # the texture written
CLOTH_ASPECT = 2.28 / 5.71           # width / height of strat_flag.cas's 'banner' rectangle
H = 512
W = round(H * CLOTH_ASPECT)          # the art is drawn at the cloth's true shape, then stretched to TEX_W
TOP_BAND = 0.12                      # share of the height in the secondary colour, under the crossbar
EMBLEM_W = 0.84                      # emblem width as a share of the cloth width
SKIP = {"slave"}      # rebels keep the M2 sail banner
MAX_MODELS = 16
# when there are more admiral models than the 16 the engine takes, these give up their model's slot first
# (landlocked folk who hardly ever put to sea)
LOW_PRIORITY = {"goblins", "ondonti", "alpenluin"}


def factions():
    txt = open(os.path.join(D, "descr_sm_factions.txt"), "rb").read().decode("latin-1")
    out = []
    rgb = r"red\s*(\d+),\s*green\s*(\d+),\s*blue\s*(\d+)"
    for blk in re.split(r"(?m)^(?=faction\s)", txt):
        m = re.match(r"faction\s+(\w+)", blk)
        s = re.search(r"(?m)^standard_index\s+(\d+)", blk)
        p = re.search(r"(?m)^primary_colour\s+" + rgb, blk)
        q = re.search(r"(?m)^secondary_colour\s+" + rgb, blk)
        if m and s and p and q:
            out.append((m.group(1), int(s.group(1)), tuple(map(int, p.groups())), tuple(map(int, q.groups()))))
    return out


def admiral_models():
    """faction -> its admiral strat_model, from the admiral block of descr_character.txt."""
    adm, inblk, fac = {}, False, []
    for l in open(os.path.join(D, "descr_character.txt"), encoding="utf-8", errors="replace"):
        s = l.split(";")[0].strip()
        if not s:
            continue
        t = s.split(None, 1)
        if t[0] == "type":
            inblk = len(t) > 1 and t[1].strip() == "admiral"
        elif inblk and t[0] == "faction":
            fac = [f.strip() for f in t[1].split(",") if f.strip()]
        elif inblk and t[0] == "strat_model":
            for f in fac:
                adm.setdefault(f, t[1].split(",")[0].strip())
            fac = []
    return adm


_sheets = {}
def emblem(idx):
    n = idx // 4 + 1
    if n not in _sheets:
        p = os.path.join(D, "banners", f"symbols{n}.tga")
        if not os.path.exists(p) or os.path.getsize(p) == 0:
            p += ".dds"
        _sheets[n] = Image.open(p).convert("RGBA")
    sh = _sheets[n]
    cw, ch = sh.size[0] // 2, sh.size[1] // 2
    k = idx % 4
    c = sh.crop(((k % 2) * cw, (k // 2) * ch, (k % 2) * cw + cw, (k // 2) * ch + ch))
    box = c.getbbox()  # trim the transparent margin so every emblem fills the same height
    return c.crop(box) if box else c


def flag(idx, primary, secondary):
    """The banner at the cloth's true shape (W x H)."""
    im = Image.new("RGBA", (W, H), primary + (255,))
    band = int(H * TOP_BAND)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W - 1, band - 1], fill=secondary + (255,))
    d.rectangle([0, H - max(4, band // 4), W - 1, H - 1], fill=secondary + (255,))  # a thin hem at the foot
    e = emblem(idx)
    scale = min(W * EMBLEM_W / e.size[0], (H - band) * 0.7 / e.size[1])
    e = e.resize((max(1, int(e.size[0] * scale)), max(1, int(e.size[1] * scale))), Image.LANCZOS)
    x = (W - e.size[0]) // 2
    y = band + (H - band - e.size[1]) * 2 // 5   # a little above the middle, as a hanging banner reads
    im.alpha_composite(e, (x, y))
    return im


def texture(im):
    """Stretch the true-shape art to the texture; the engine stretches it back over the cloth."""
    return im.resize((TEX_W, TEX_H), Image.LANCZOS)


def ladder():
    cw, chh, n, gap, pad = 32, 160, 10, 2, 3
    back = Image.new("RGBA", (cw, chh), (0, 0, 0, 0))
    d = ImageDraw.Draw(back)
    d.rectangle([0, 0, cw - 1, chh - 1], fill=(20, 16, 12, 170), outline=(184, 154, 90, 230))
    cells = Image.new("RGBA", (cw, chh), (0, 0, 0, 0))
    d = ImageDraw.Draw(cells)
    step = (chh - 2 * pad) / n
    for i in range(n):  # bottom cell = first 10%
        y1 = chh - pad - i * step
        d.rectangle([pad, int(y1 - step + gap), cw - 1 - pad, int(y1) - 1], fill=(255, 255, 255, 255))
    return back, cells


def main():
    apply = "--apply" in sys.argv
    facs = [f for f in factions() if f[0] not in SKIP]
    adm = admiral_models()

    # the 16 admiral models that cover the most factions; ties: the player's faction first, LOW_PRIORITY
    # factions last, then file order
    order = {f[0]: i for i, f in enumerate(facs)}
    count = collections.Counter(adm[f[0]] for f in facs if f[0] in adm)
    rank = lambda f: (0 if f == "commonwealth" else 2 if f in LOW_PRIORITY else 1, order[f])
    first = {}
    for f in facs:
        if f[0] in adm:
            m = adm[f[0]]
            first[m] = min(first.get(m, (9, 0)), rank(f[0]))
    models = sorted(count, key=lambda m: (-count[m], first[m]))[:MAX_MODELS]
    left_out = sorted(f[0] for f in facs if adm.get(f[0]) not in models)

    flags = {f: flag(i, p, s) for f, i, p, s in facs}
    back, cells = ladder()

    # preview: every banner at its true shape, 8 across
    tw, th, cols = 104, 256, 8
    rows = (len(flags) + cols - 1) // cols
    pv = Image.new("RGBA", (cols * tw, rows * (th + 14)), (50, 50, 50, 255))
    d = ImageDraw.Draw(pv)
    for i, (f, im) in enumerate(flags.items()):
        x, y = (i % cols) * tw, (i // cols) * (th + 14)
        pv.alpha_composite(im.resize((tw - 6, th - 2)), (x + 3, y))
        d.text((x + 3, y + th), f + ("" if adm.get(f) in models else " (sail)"), fill=(255, 255, 255))
    pv.save(PREVIEW)

    print(f"{len(flags)} banners ({W}x{H} art -> {TEX_W}x{TEX_H} texture), ladder 32x160; preview: {PREVIEW}")
    print("etw_flag_strat_model lines (descr_ex.txt):")
    for m in models:
        print(f"  etw_flag_strat_model {m}    ; {', '.join(f for f in adm if adm[f] == m and f in flags)}")
    print("factions whose admiral model is over the cap (keep the M2 sail banner):", ", ".join(left_out) or "none")
    if apply:
        os.makedirs(OUT, exist_ok=True)
        for f, im in flags.items():
            texture(im).save(os.path.join(OUT, f + ".tga"))
        back.save(os.path.join(OUT, "strength_back.tga"))
        cells.save(os.path.join(OUT, "strength_cells.tga"))
        print("wrote", OUT)
    else:
        print("dry run; pass --apply to write", OUT)


if __name__ == "__main__":
    main()
