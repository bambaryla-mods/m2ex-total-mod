"""Symbols of the two realms and of ten dark factions (spec "Symbols"), from docs/factionsymbols.
usage: python -m new_realms.symbols [--apply] [--preview FILE]      run after new_realms.factions
Per faction: the shield (ui/faction_symbols, menu buttons, loading logo, its own FACTION_LOGO sprites), the emblem (campaign
army flag = own cell of banners/symbolsN, settlement cloth = own symbol_<id>.cas) and the battle banners (cloth in the shield's
field colour; the two realms carry the user's banner pictures). Re-runnable: art is always drawn from the sources."""
import os, re, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps
from . import common as C
sys.path[:0] = [os.path.join(C.ST, "unit_models"), os.path.join(C.ST, "me_build")]
import texio
from build_officer_flags_lib import save_tc

DOC = os.path.join(C.SS, "docs", "factionsymbols")
ART = os.path.join(C.HERE, "art")
BT = os.path.join(C.SD, "banners", "textures")
SMF, XML, STD = (os.path.join(C.SD, p) for p in ("descr_sm_factions.txt", "descr_banners_new.xml", "descr_standards.txt"))
EXE = os.path.join(C.ST, "esrgan", "realesrgan-ncnn-vulkan.exe")
# faction: shield file, (sheet, row, column) of its emblem, flag cell (standard_index), field colour, banner atlas it is cut from
T = {
    "numeriil":  ("stormwind", (3, 1, 0), 38, (8, 50, 150), "anduin"),
    "sudmerigo": ("centaur", (3, 0, 1), 39, (28, 28, 28), "anduin"),
    "marshkin":  ("egypt", (2, 0, 1), 40, (26, 22, 30), "kievan_rus"),
    "undead":    ("timurids", (6, 1, 0), 41, (112, 88, 48), "cumans"),
    "ironbound": ("scourge", (5, 0, 1), 42, (44, 32, 54), "cumans"),
    "deadelves": ("venice", (6, 1, 1), 43, (92, 14, 10), "cumans"),
    "cairndead": ("hungary", (5, 1, 1), 44, (26, 50, 58), "cumans"),
    "ratswarm":  ("mongols", (9, 0, 1), 45, (112, 12, 8), "kievan_rus"),
    "saurians":  ("aztecs", (2, 1, 1), 46, (14, 68, 64), "kievan_rus"),
    "lizards":   ("drakari", (5, 0, 0), 47, (120, 175, 195), "kievan_rus"),
    "drowned":   ("legion", (4, 0, 1), 48, (14, 42, 24), "cumans"),
    "duergar":   ("darkiron", (1, 0, 1), 34, (58, 16, 12), "duergar"),
}
ALIAS = {"marshknights": "Faction_banner_cumans", "ratclans": "faction_banner_kievan_rus"}      # no new art: the old banner
CULT = ("southern_european", "northern_european", "eastern_european", "greek", "middle_eastern")
# the five big banners on the 1024 x 512 atlas: emblem centre and size
SPOTS = [(72, 118, 104), (242, 118, 118), (425, 118, 118), (137, 412, 84), (330, 372, 118)]
BIG = [(0, 0, 145, 275), (145, 0, 336, 275), (336, 0, 510, 275), (30, 275, 240, 512), (208, 285, 510, 462)]


def up4(im, field):
    """4 x larger through Real-ESRGAN; transparent pixels get the field colour first, so no dark rim is drawn"""
    im = im.convert("RGBA")
    flat = Image.new("RGBA", im.size, field + (255,)); flat.alpha_composite(im)
    with tempfile.TemporaryDirectory() as td:
        a, b = os.path.join(td, "a.png"), os.path.join(td, "b.png")
        flat.convert("RGB").save(a)
        subprocess.run([EXE, "-i", a, "-o", b, "-n", "realesrgan-x4plus", "-s", "4"], cwd=os.path.dirname(EXE), capture_output=True)
        rgb = Image.open(b).convert("RGB")
    al = im.getchannel("A").resize(rgb.size, Image.BICUBIC).filter(ImageFilter.GaussianBlur(1))
    al = al.point(lambda v: max(0, min(255, int((v - 128) * 2.2 + 128))))                          # crisp edge again
    return Image.merge("RGBA", (*rgb.split(), al))


def keyed(path, box, field):
    """emblem of a flag picture: its field colour keyed out"""
    a = np.asarray(Image.open(path).convert("RGB").crop(box)).astype(np.float32)
    f = np.asarray(field, np.float32)
    al = np.clip((np.sqrt(((a - f) ** 2).sum(-1)) - 40) / 80, 0, 1)
    c = np.clip((a - (1 - al[..., None]) * f) / np.maximum(al[..., None], 1e-3), 0, 255)
    al[(a.max(-1) - a.min(-1)) < 40] = 0                              # the grey figure beside the red emblem
    return clean(Image.fromarray(np.dstack([c, al * 255]).astype(np.uint8), "RGBA"))


def art(f):
    """(shield 216 px, emblem, banner emblem)"""
    icon, (s, r, c), _, field, _ = T[f]
    os.makedirs(ART, exist_ok=True)
    out = []
    for kind in ("shield", "emblem"):
        p = os.path.join(ART, f"{f}_{kind}.png")
        if not os.path.exists(p):
            im = Image.open(os.path.join(DOC, icon + ".tga")).convert("RGBA") if kind == "shield" else \
                Image.open(os.path.join(DOC, f"symbols{s}.tga")).convert("RGBA").crop((c * 64, r * 64, c * 64 + 64, r * 64 + 64))
            up4(im, field).save(p)
        im = Image.open(p).convert("RGBA")
        if kind == "emblem":
            im = clean(im)
        out.append(im)
    flag = os.path.join(C.ST, "unit_models", "flag_sources", "factions", f + ".png")
    box = {"numeriil": (440, 70, 1190, 1010), "sudmerigo": (380, 100, 1250, 980)}.get(f)
    out.append(keyed(flag, box, Image.open(flag).convert("RGB").getpixel((20, 20))) if box else out[1])
    return out


def clean(im):
    """without loose specks (parts under 2 % of the largest), cropped"""
    from scipy import ndimage as nd
    a = np.asarray(im).copy(); lab, n = nd.label(a[..., 3] > 40, np.ones((3, 3)))
    size = nd.sum(a[..., 3] > 40, lab, range(1, n + 1))
    a[~np.isin(lab, [i + 1 for i, s in enumerate(size) if s >= size.max() * .02])] = 0
    im = Image.fromarray(a, "RGBA")
    return im.crop(im.getbbox())


def fit(im, w, h=None, pad=0):
    """im scaled into w x h, centred"""
    h = h or w
    k = min((w - 2 * pad) / im.width, (h - 2 * pad) / im.height)
    s = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    o = Image.new("RGBA", (w, h), (0, 0, 0, 0)); o.alpha_composite(s, ((w - s.width) // 2, (h - s.height) // 2))
    return o


def state(im, st):
    if st == "grey":
        g = ImageOps.grayscale(im.convert("RGB")).convert("RGBA")
    elif st:
        g = ImageEnhance.Brightness(im.convert("RGB")).enhance(1.15 if st == "roll" else 1.3).convert("RGBA")
    else:
        return im
    g.putalpha(im.getchannel("A"))
    return g


def cloth(size, field, seed):
    """plain cloth with soft folds"""
    w, h = size
    x = np.arange(w)[None, :] / w; y = np.arange(h)[:, None] / h
    v = 1 + .10 * np.sin(x * 9 + seed + y * 1.6) + .05 * np.sin(x * 23 + seed * 2 - y * 2.2) - .12 * y
    n = np.random.default_rng(int(seed * 10)).normal(0, .02, (h, w))
    return Image.fromarray(np.clip(np.asarray(field, np.float32) * (v + n)[..., None] + 6, 0, 255).astype(np.uint8)).convert("RGBA")


def lay(img, box, spot, field, em, seed, edge):
    """one big banner: the atlas' own cut of the cloth (its transparency), new cloth, dark rim, emblem"""
    x0, y0, x1, y1 = box
    part = img.crop(box); al = part.getchannel("A")
    c = cloth(part.size, field, seed)
    inner = al.point(lambda v: 255 if v > 120 else 0).filter(ImageFilter.MinFilter(9)).filter(ImageFilter.GaussianBlur(2))
    c = Image.composite(c, ImageEnhance.Brightness(c.convert("RGB")).enhance(edge).convert("RGBA"), inner)
    e = fit(em, spot[2]); c.alpha_composite(e, (spot[0] - spot[2] // 2 - x0, spot[1] - spot[2] // 2 - y0))
    c.putalpha(al)
    img.paste(c, (x0, y0))


def banners(f):
    """{name: (image, header)}: battle atlas, its translucency, royal banner"""
    _, _, _, field, tpl = T[f]
    em = art(f)[2]
    import faction_identity as FI
    load = lambda n: texio.load(next(os.path.join(BT, p) for p in (n, n[0].upper() + n[1:]) if os.path.exists(os.path.join(BT, p))))
    src = C.backup(os.path.join(BT, f"faction_banner_{tpl}.texture")) if tpl == "duergar" else None      # drawn over below
    atlas, hdr = texio.load(src) if src else load(f"faction_banner_{tpl}.texture")
    atlas = atlas.convert("RGBA")
    if tpl in ("anduin", "duergar"):                      # the small pennants: recoloured to the realm's two colours
        sec = C.FACTIONS[f]["colours"][1] if f in C.FACTIONS else (235, 130, 40)
        atlas = FI.recolour(atlas, field if f != "sudmerigo" else C.FACTIONS[f]["colours"][0], sec, FI.cloth_mask(atlas.size))
    for k, (box, spot) in enumerate(zip(BIG, SPOTS)):
        lay(atlas, box, spot, field, em, k * 1.7 + 1, .62)
    if tpl in ("anduin", "duergar"):                                  # the white wall and the wood strip are not cloth
        raw = (texio.load(src) if src else load(f"faction_banner_{tpl}.texture"))[0].convert("RGBA")
        for b in ((0, 275, 30, 512), (240, 462, 512, 512)):
            atlas.paste(raw.crop(b), b[:2])
        tri = Image.new("L", (240, 237), 255); ImageDraw.Draw(tri).polygon([(134, 0), (40, 237), (230, 237)], fill=0)
        atlas.paste(raw.crop((0, 275, 240, 512)), (0, 275), tri)
    tr, thdr = load(f"faction_banner_{tpl}_trans.texture")
    royal, rhdr = texio.load(C.backup(os.path.join(BT, "royal_banner_duergar.texture"))) if tpl == "duergar" else load(f"royal_banner_{tpl}.texture")
    royal = royal.convert("RGBA")
    lay(royal, (0, 0, 256 if tpl != "kievan_rus" else 198, 130), (112, 64, 104), field, em, 2, .62)
    return {f"faction_banner_{f}.texture": (atlas, hdr), f"faction_banner_{f}_trans.texture": (FI.trans_of(atlas, tr), thdr),
            f"royal_banner_{f}.texture": (royal, rhdr)}


def strat_cloth(f):
    """128 x 128 settlement cloth: a shield-shaped cloth in the field colour with a light rim"""
    _, _, _, field, _ = T[f]
    em = art(f)[1]
    im = Image.new("RGBA", (512, 512), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    sh = lambda i: [(142 + i, 48 + i), (374 - i, 48 + i), (374 - i, 306 - i * .4), (258, 404 - i * 1.3), (142 + i, 306 - i * .4)]
    d.polygon(sh(0), fill=(20, 18, 16, 255)); d.polygon(sh(8), fill=(200, 195, 180, 255)); d.polygon(sh(16), fill=field + (255,))
    im.alpha_composite(fit(em, 190), (163, 100))
    return im.resize((128, 128), Image.LANCZOS)


def sprites(name, big):
    """xml text of ui/<name>.sd.xml with a FACTION_LOGO sprite per faction on the lengthened shield page"""
    p = os.path.join(C.SD, "ui", name + ".sd.xml"); t = C.rd(p)
    pre, page, cols, w, h, y0, dx, dy = ("FACTION_LOGO_", 3, 7, 64, 73, 292, 64, 73) if big else ("SMALL_FACTION_LOGO_", 2, 6, 26, 31, 155, 24, 31)
    W, H = (448, 292) if big else (146, 156)
    t = t.replace(f'width="{W}" height="{H}"', f'width="{W}" height="{H + 2 * dy}"')
    at = {}
    for k, f in enumerate(T):
        x, y = (k % cols) * dx, y0 + (k // cols) * dy
        at[f] = (x, y, w, h)
        n = pre + f.upper()
        if n + '"' not in t:
            c = int(re.search(r'<sprites count="(\d+)">', t).group(1)); mx = max(int(i) for i in re.findall(r'<sprite index="(\d+)"', t))
            t = t.replace(f'<sprites count="{c}">', f'<sprites count="{c + 1}">', 1)
            last = list(re.finditer(r'[ \t]*<sprite [^>]*/>\r?\n', t))[-1]
            t = t[:last.end()] + f'\t\t\t<sprite index="{mx + 1}" name="{n}" page="{page}"\t\t\tleft="{x}" right="{x + w - 1}" top="{y}" ' \
                f'bottom="{y + h - 1}" x_offset="0" y_offset="0" alpha="1" cursor="0"/>\r\n' + t[last.end():]
    return p, t, at, (W, H + 2 * dy)


def cas(f):
    import faction_identity as FI
    return FI.cas_clone(f)


def smf_text(t):
    for f, (_, _, idx, _, _) in T.items():
        m = re.search(rf"(?ms)^faction\t+{f}\b.*?(?=^faction\t|\Z)", t); b = m.group(0)
        for k, v in (("symbol", f"models_strat/symbol_{f}.cas"), ("loading_logo", f"loading_screen/symbols/symbol128_{f}.tga"), ("standard_index", idx),
                     ("logo_index", "FACTION_LOGO_" + f.upper()), ("small_logo_index", "SMALL_FACTION_LOGO_" + f.upper())):
            b = re.sub(rf"(?m)^({k}\s+)\S+", lambda q: q.group(1) + str(v), b, count=1)
        t = t[:m.start()] + b + t[m.end():]
    return t


def xml_text(t):
    nl = "\r\n" if "\r\n" in t else "\n"
    rows = {f: f"faction_banner_{f}" for f in T} | ALIAS
    for block, tag, extra in [(b, "Texture", "") for b in ("main_spear", "main_infantry", "main_cavalry", "main_missile")] + \
                             [(None, "MeshAndTexture", ' Mesh="data\\banners\\main_royal.mesh"')]:
        end = "</Textures>" if block else "</MeshesAndTextures>"
        m = re.search(rf'<Banner Name="{block}".*?</Textures>' if block else r"<RoyalBanner.*?</MeshesAndTextures>", t, re.S); b = m.group(0)
        for f, n in rows.items():
            b = re.sub(rf'[ \t]*<{tag} Faction="{f}"[^>]*/>\r?\n', "", b, flags=re.I)
            n, tr = (n, n + "_trans") if block else (n.lower().replace("faction_", "royal_"), "royal_banner_trans")
            k = b.rindex(end); k = b.rindex("\n", 0, k) + 1
            b = b[:k] + f'            <{tag} Faction="{f.upper()}"{extra} DiffuseMap="banners\\textures\\{n}.texture" ' \
                f'TranslucencyMap="banners\\textures\\{tr}.texture"/>{nl}' + b[k:]
        t = t[:m.start()] + b + t[m.end():]
    return t


def std_text(t):
    """every sheet in the "factions" section: until 2026-12-18 sheets 9 and 10 stood under "rebels_factions", and the factions
    on them (Noldor, Scros, Anduin, Rhudaur, Dunland, Duergar) flew blank flags on the campaign map"""
    nl = "\r\n" if "\r\n" in t else "\n"
    line = lambda n: f"symbols\t\t\t\tbanners/symbols{n}.tga{nl}"
    i = re.search(r"(?m)^symbols\s", t).start()
    return t[:i] + "".join(line(n) for n in range(1, 14)) + f"rebels_factions{nl}" + line(9) + line(10)


def plan():
    """[(path, kind, payload)]"""
    out = []; S = lambda *a: os.path.join(C.SD, *a)
    sheets = {n: Image.new("RGBA", (128, 128), (0, 0, 0, 0)) for n in (11, 12, 13)}
    for f, (icon, _, idx, _, _) in T.items():
        sh, em, _ = art(f)
        out.append((S("ui", "faction_symbols", f + ".tga"), "tga", Image.open(os.path.join(DOC, icon + ".tga")).convert("RGBA")))
        out.append((S("menu", "symbols", "fe_symbols_80", f + ".tga"), "tga", fit(sh, 90)))
        for n, size in ((48, (59, 59)), (24, (32, 41))):
            for st in ("", "grey", "roll", "select"):
                out.append((S("menu", "symbols", f"fe_buttons_{n}", f"symbol{n}_{f}{'_' + st if st else ''}.tga"), "tga", state(fit(sh, *size), st)))
        out.append((S("loading_screen", "symbols", f"symbol128_{f}.tga"), "tga", fit(sh, 128)))
        for n, (im, hdr) in banners(f).items():
            out.append((os.path.join(BT, n), "texture", (im, hdr)))
        out.append((S("models_strat", f"symbol_{f}.cas"), "bytes", cas(f)))
        cl = strat_cloth(f); base = S("models_strat", "textures", f"#banner_symbol_{f}.tga")
        out += [(base, "tga", cl), (base + ".dds", "dds", cl)]
        n = idx // 4 + 1
        if n not in sheets:
            p = S("banners", f"symbols{n}.tga.dds"); sheets[n] = Image.open(p).convert("RGBA")
        s = sheets[n]; k = idx % 4; cw = s.width // 2; at = (k % 2 * cw, k // 2 * cw)
        s.paste(fit(em, cw, pad=2), at)
    for n, s in sheets.items():
        p = S("banners", f"symbols{n}.tga"); out += [(p, "tga", s), (p + ".dds", "dds", s)]
    for name, big in (("strategy", True), ("shared", False)):
        p, t, at, size = sprites(name, big)
        out.append((p, "text", t))
        for c in CULT:
            q = S("ui", c, "interface", f"shieldpage_0{0 if big else 1}.tga")
            if not os.path.exists(q):
                continue
            im = Image.new("RGBA", size, (0, 0, 0, 0)); old = Image.open(q).convert("RGBA")
            im.paste(old.crop((0, 0, old.width, min(old.height, at["numeriil"][1]))), (0, 0))
            for f, (x, y, w, h) in at.items():
                im.paste(fit(art(f)[0], w, h, 1 if big else 2), (x, y))
            out.append((q, "tga", im))
    return out + [(p, "text", fn(C.rd(p))) for p, fn in ((SMF, smf_text), (XML, xml_text), (STD, std_text))]


def preview(items, path):
    ims = [(os.path.basename(p), (x[0] if k == "texture" else x)) for p, k, x in items if k in ("texture", "dds", "tga") and "_trans" not in p
           and not re.search(r"_(grey|roll|select)\.tga$|symbol24|#.*tga$|symbols\d+\.tga$", p)
           and not ("shieldpage" in p and "middle_eastern" not in p)]
    sheet = Image.new("RGB", (2400, 2600), (96, 70, 100)); x = y = row = 0
    for n, im in sorted(ims, key=lambda q: (q[1].height, q[0])):
        im = im if im.width < 1000 else im.resize((im.width // 2, im.height // 2))
        if x + im.width > 2400:
            x, y, row = 0, y + row + 4, 0
        sheet.paste(im, (x, y), im); x += im.width + 4; row = max(row, im.height)
    sheet.crop((0, 0, 2400, y + row)).save(path)


def main(argv):
    items = plan()
    if "--preview" in argv:
        preview(items, argv[argv.index("--preview") + 1])
    print(len(items), "files")
    if "--apply" not in argv:
        return
    C.game_closed()
    for p, kind, x in items:
        if kind == "text":
            C.wr(p, x); continue
        C.backup(p) if os.path.exists(p) else None
        if kind == "tga":
            x.save(p)
        elif kind == "bytes":
            open(p, "wb").write(x)
        else:
            save_tc(p, *(x if kind == "texture" else (x, b"")))
    for n in ("strategy", "shared"):                                     # the game rebuilds the binary from the xml
        p = os.path.join(C.SD, "ui", n + ".sd")
        if os.path.exists(p):
            C.backup(p); os.remove(p)


if __name__ == "__main__":
    main(sys.argv[1:])
