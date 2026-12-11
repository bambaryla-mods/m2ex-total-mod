"""ME plan 3, Task 5 (2026-11-24): identity of the new factions from the user's flags.
FLAGGED (the six with a flag in unit_models/flag_sources/factions/):
  - strat symbol: models_strat/symbol_<f>.cas (a clone of symbol_dominion.cas pointing at its own texture) with
    textures/#banner_symbol_<f>.tga(.dds) = the template's symbol cloth recoloured, the emblem on its crest
  - loading logo: loading_screen/symbols/symbol128_<f>.tga (the round faction symbol, faction_symbols.disc)
  - campaign army flag: its own standard_index (31..36) and that cell of banners/symbolsN.tga(.dds) = the emblem
BANNERED (FLAGGED + the Variags): battle banners = the template faction's atlas recoloured to the faction's colours
  (the atlas' two dominant cloth hues -> primary / secondary, brightness kept; wood and metal left alone) with the
  emblem stamped on each large banner (user, 2026-11-24); royal banner likewise; descr_banners_new.xml entries.
  The Variags have no flag: recolour only, no emblem; they keep Rhun's symbol. Dunland keeps the Dunland banners it
  already has in descr_banners_new.xml and Eriador's symbol.
usage: python faction_identity.py [--dry]      backup: data/_backup_me_plan3_2026-11-24/identity/   previews: --preview DIR"""
import os, re, sys, shutil, colorsys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "unit_models"))
import faction_symbols as FS
import texio
from build_officer_flags_lib import save_tc

SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))
BACKUP = os.path.join(SD, "_backup_me_plan3_2026-11-24", "identity")
FACS_TXT = os.path.join(SD, "descr_sm_factions.txt")
XML = os.path.join(SD, "descr_banners_new.xml")
BT = os.path.join(SD, "banners", "textures")
# faction -> (banner atlas / royal / strat symbol name of the template, new standard_index or None)
IDENT = {"lindon": ("egypt", 31), "noldor": ("denmark", 32), "scros": ("france", 33), "duergar": ("moors", 34),
         "anduin": ("scotland", 35), "rhudaur": ("teutonic_order", 36), "variags": ("venice", None)}
SYMBOL_TPL = {"lindon": "egypt", "noldor": "denmark", "scros": "france", "duergar": "moors", "anduin": "scotland",
              "rhudaur": "dominion"}
FLAGGED = [f for f in IDENT if f in FS.FLAGS]
CAS_BASE = os.path.join(SD, "models_strat", "symbol_dominion.cas")
CAS_SIZE_AT = 1226            # little-endian int: a section size that grows with the texture path (see symbol_orcmu)
# emblem spots on the vanilla 1024x512 faction-banner layout: (cx, cy, size) of the five large banners
ATLAS_SPOTS = [(72, 110, 96), (242, 110, 110), (425, 110, 110), (137, 405, 84), (330, 372, 96)]
ROYAL_SPOT = (80, 58, 62)     # 256x256 royal banner: the cloth's crest
SYMBOL_SPOT = (64, 42, 30)    # 128x128 strat symbol cloth


def rd(p):
    return open(p, "rb").read().decode("latin-1")


def colours():
    out, fac = {}, None
    for l in open(FACS_TXT, encoding="latin-1"):
        m = re.match(r"faction\s+(\w+)", l)
        fac = m.group(1) if m else fac
        m = re.match(r"(primary|secondary)_colour\s+red (\d+), green (\d+), blue (\d+)", l)
        if m and fac:
            out.setdefault(fac, {})[m.group(1)] = tuple(int(x) for x in m.group(2, 3, 4))
    return out


def _hsv(rgb):
    return colorsys.rgb_to_hsv(*(c / 255 for c in rgb))


def cloth_mask(size):
    w, h = size
    m = np.ones((h, w), bool)
    if (w, h) == (1024, 512):
        for r in range(4):
            m[r * 128 + 100:(r + 1) * 128, 512:] = False          # pennant poles
        m[460:, 280:512] = False                                   # wood strip
    elif (w, h) == (256, 256):
        m[150:, :] = False                                         # royal: poles and fittings
    return m


def recolour(img, new_pri, new_sec, mask=None):
    """Map the two dominant saturated hues of `img` to the new primary/secondary colours; brightness kept."""
    a = np.asarray(img.convert("RGBA")).astype(np.float32) / 255
    hsv = np.asarray(img.convert("RGB").convert("HSV")).astype(np.float32) / 255
    H, S, V = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    m = (S > 0.18) & (V > 0.08) & (a[..., 3] > 0.05)
    if mask is not None:
        m &= mask
    if m.sum() < 50:
        return img.copy()
    hist, _ = np.histogram(H[m], bins=36, range=(0, 1))
    peaks = []
    for b in np.argsort(hist)[::-1]:
        c = (b + 0.5) / 36
        if all(min(abs(c - p), 1 - abs(c - p)) > 0.1 for p in peaks):
            peaks.append(c)
        if len(peaks) == 2 or hist[b] < hist.max() * 0.08:
            break
    out_h, out_s = H.copy(), S.copy()
    dist = [np.minimum(np.abs(H - p), 1 - np.abs(H - p)) for p in peaks]
    nearest = np.argmin(np.stack(dist), 0)
    soft = np.clip((S - 0.08) / 0.15, 0, 1) * (mask if mask is not None else 1) * (a[..., 3] > 0.05)
    for k, p in enumerate(peaks):
        near = (nearest == k) & (soft > 0)
        nh, ns, _ = _hsv(new_pri if k == 0 else new_sec)
        core = near & m & (dist[k] < 0.1)
        ps = float(np.median(S[core])) if core.any() else 0.5
        dh = (((nh - p) + 0.5) % 1.0) - 0.5                    # hue shift, the short way round
        out_h[near] = (H[near] + dh) % 1.0
        out_s[near] = np.clip(S[near] * ns / max(ps, 0.05), 0, 1)
    # blend by saturation so near-grey pixels and edges keep their own colour (no speckle)
    out_h = np.where(soft > 0, out_h, H)
    out_s = S + (out_s - S) * soft
    hsv2 = np.stack([out_h, out_s, V], -1)
    rgb = Image.fromarray((hsv2 * 255).round().astype(np.uint8), "HSV").convert("RGB")
    res = rgb.convert("RGBA")
    res.putalpha(img.convert("RGBA").getchannel("A"))
    return res


def plate(fac, size, sec):
    """The emblem on a round field-coloured plate with a ring of the faction's secondary colour (WHOLE factions: the
    coat of arms itself, no plate - user 2026-11-25)."""
    if fac in FS.WHOLE:
        return FS.whole(fac, (size, size))
    em, field = FS._emblem(fac, (int(size * 0.78), int(size * 0.78)))
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    ring = max(2, size // 16)
    d.ellipse((0, 0, size - 1, size - 1), fill=sec + (255,))
    d.ellipse((ring, ring, size - 1 - ring, size - 1 - ring), fill=field + (255,))
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    layer.alpha_composite(em, ((size - em.width) // 2, (size - em.height) // 2))
    clip = Image.new("L", (size, size), 0)                   # the emblem's own background stays inside the ring
    ImageDraw.Draw(clip).ellipse((ring, ring, size - 1 - ring, size - 1 - ring), fill=255)
    layer.putalpha(Image.fromarray(np.minimum(np.asarray(layer.getchannel("A")), np.asarray(clip))))
    out.alpha_composite(layer)
    return out


def stamp(img, fac, spots, sec):
    out = img.copy()
    for cx, cy, s in spots:
        p = plate(fac, s, sec)
        out.alpha_composite(p, (cx - s // 2, cy - s // 2))
    return out


def trans_of(diffuse, tpl_trans):
    """Translucency = grey of the new diffuse, alpha of the template's translucency map."""
    g = diffuse.convert("L").convert("RGBA")
    g.putalpha(tpl_trans.getchannel("A"))
    return g


def banner_set(fac, cols):
    """{relative path under data: image, header} for the faction's battle banner textures."""
    tpl, _ = IDENT[fac]
    pri, sec = cols[fac]["primary"], cols[fac]["secondary"]
    out = {}
    atlas, hdr = texio.load(os.path.join(BT, f"faction_banner_{tpl}.texture"))
    new = recolour(atlas, pri, sec, cloth_mask(atlas.size))
    if fac in FLAGGED:
        new = stamp(new, fac, ATLAS_SPOTS, sec)
    tr, thdr = texio.load(os.path.join(BT, f"faction_banner_{tpl}_trans.texture"))
    out[f"banners/textures/faction_banner_{fac}.texture"] = (new, hdr)
    out[f"banners/textures/faction_banner_{fac}_trans.texture"] = (trans_of(new, tr), thdr)
    royal, rhdr = texio.load(os.path.join(BT, f"royal_banner_{tpl}.texture"))
    rnew = recolour(royal, pri, sec, cloth_mask(royal.size))
    if fac in FLAGGED:
        rnew = stamp(rnew, fac, [ROYAL_SPOT], sec)
    out[f"banners/textures/royal_banner_{fac}.texture"] = (rnew, rhdr)
    return out


def symbol_texture(fac, cols):
    src = os.path.join(SD, "models_strat", "textures", f"#banner_symbol_{SYMBOL_TPL[fac]}.tga.dds")
    img = Image.open(src).convert("RGBA")
    new = recolour(img, cols[fac]["primary"], cols[fac]["secondary"])
    return stamp(new, fac, [SYMBOL_SPOT], cols[fac]["secondary"])


def cas_clone(fac):
    b = bytearray(open(CAS_BASE, "rb").read())
    old = b"textures\\#banner_symbol_dominion.tga"
    new = f"textures\\#banner_symbol_{fac}.tga".encode()
    i = b.find(old)
    assert i > 0 and b[CAS_SIZE_AT] == 111
    size = int.from_bytes(b[CAS_SIZE_AT:CAS_SIZE_AT + 4], "little") + len(new) - len(old)
    b[CAS_SIZE_AT:CAS_SIZE_AT + 4] = size.to_bytes(4, "little")
    return bytes(b[:i] + new + b[i + len(old):])


def flag_cell(fac, cell, cols):
    return plate(fac, cell, cols[fac]["secondary"])


def sheet_path(i):
    return os.path.join(SD, "banners", "symbols%d.tga" % (i // 4 + 1))


def edit_factions(t):
    for fac in FLAGGED:
        m = re.search(r"(?ms)^faction\s+%s\b.*?(?=^;;;;)" % fac, t)
        b = m.group(0)
        b2 = re.sub(r"(?m)^(symbol\s+)\S+", lambda x: x.group(1) + f"models_strat/symbol_{fac}.cas", b, count=1)
        b2 = re.sub(r"(?m)^(loading_logo\s+)\S+", lambda x: x.group(1) + f"loading_screen/symbols/symbol128_{fac}.tga", b2, count=1)
        b2 = re.sub(r"(?m)^(standard_index\s+)\d+", lambda x: x.group(1) + str(IDENT[fac][1]), b2, count=1)
        t = t.replace(b, b2, 1)
    return t


def edit_xml(t):
    NL = "\r\n" if "\r\n" in t else "\n"
    for block in ("main_spear", "main_infantry", "main_cavalry", "main_missile"):
        m = re.search(r'<Banner Name="%s".*?</Textures>' % block, t, re.S)
        b = m.group(0)
        add = "".join(f'            <Texture Faction="{f.upper()}" DiffuseMap="banners\\textures\\faction_banner_{f}.texture" '
                      f'TranslucencyMap="banners\\textures\\faction_banner_{f}_trans.texture"/>{NL}'
                      for f in IDENT if f'Faction="{f.upper()}"' not in b)
        if add:
            k = b.rindex("</Textures>")
            k = b.rindex(NL, 0, k) + len(NL)
            t = t.replace(b, b[:k] + add + b[k:], 1)
    m = re.search(r"<RoyalBanner.*?</MeshesAndTextures>", t, re.S)
    b = m.group(0)
    add = "".join(f'         <MeshAndTexture Faction="{f.upper()}" Mesh="data\\banners\\main_royal.mesh" '
                  f'DiffuseMap="banners\\textures\\royal_banner_{f}.texture" '
                  f'TranslucencyMap="banners\\textures\\royal_banner_trans.texture"/>{NL}'
                  for f in IDENT if f'Faction="{f.upper()}"' not in b)
    if add:
        k = b.rindex("</MeshesAndTextures>")
        k = b.rindex(NL, 0, k) + len(NL)
        t = t.replace(b, b[:k] + add + b[k:], 1)
    return t


def backup(p):
    rel = os.path.relpath(p, SD).replace(os.sep, "__")
    bk = os.path.join(BACKUP, rel)
    if os.path.exists(p) and not os.path.exists(bk):
        os.makedirs(BACKUP, exist_ok=True)
        shutil.copy2(p, bk)


def apply(dry, preview=None):
    cols = colours()
    writes = []                    # (abs path, kind, payload)
    for fac in IDENT:
        for rel, (img, hdr) in banner_set(fac, cols).items():
            writes.append((os.path.join(SD, rel), "texture", (img, hdr)))
    sheets = {}
    for fac in FLAGGED:
        writes.append((os.path.join(SD, "models_strat", f"symbol_{fac}.cas"), "bytes", cas_clone(fac)))
        sym = symbol_texture(fac, cols)
        base = os.path.join(SD, "models_strat", "textures", f"#banner_symbol_{fac}.tga")
        writes.append((base, "tga", sym))
        writes.append((base + ".dds", "dds", sym))
        writes.append((os.path.join(SD, "loading_screen", "symbols", f"symbol128_{fac}.tga"), "tga",
                       FS.disc(fac).resize((128, 128), Image.LANCZOS)))
        i = IDENT[fac][1]
        sp = sheet_path(i)
        if sp not in sheets:
            sheets[sp] = Image.open(sp + ".dds").convert("RGBA")
        sh = sheets[sp]
        cw, ch = sh.width // 2, sh.height // 2
        k = i % 4
        x0, y0 = (k % 2) * cw, (k // 2) * ch
        sh.paste(Image.new("RGBA", (cw, ch), (0, 0, 0, 0)), (x0, y0))
        sh.alpha_composite(flag_cell(fac, min(cw, ch) - 4, cols), (x0 + 2, y0 + 2))
    for sp, img in sheets.items():
        writes.append((sp + ".dds", "dds", img))
        if os.path.getsize(sp) > 0:
            writes.append((sp, "tga", img))
    ft, xt = edit_factions(rd(FACS_TXT)), edit_xml(rd(XML))
    print(f"{len(writes)} files, descr_sm_factions changed {ft != rd(FACS_TXT)}, xml changed {xt != rd(XML)}",
          "(dry)" if dry else "")
    if preview:
        os.makedirs(preview, exist_ok=True)
        for p, kind, payload in writes:
            img = payload[0] if kind == "texture" else payload
            if kind != "bytes":
                img.save(os.path.join(preview, os.path.basename(p).replace("#", "") + ".png"))
    if dry:
        return
    for p, kind, payload in writes:
        backup(p)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if kind == "texture":
            save_tc(p, payload[0], payload[1])
        elif kind == "dds":
            save_tc(p, payload, b"")
        elif kind == "tga":
            payload.save(p)
        else:
            open(p, "wb").write(payload)
    for p, t in ((FACS_TXT, ft), (XML, xt)):
        backup(p)
        open(p, "wb").write(t.encode("latin-1"))


if __name__ == "__main__":
    pv = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
    apply("--dry" in sys.argv, pv)
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
