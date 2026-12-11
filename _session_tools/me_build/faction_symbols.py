"""Faction symbols from the user's flags (2026-11-24): Anduin Vale (bear coat of arms) and Rhudaur ('Angmari' white
snowflake roundel). new_factions.py had cloned the template's symbol files (Dale / Angmar); this redraws them in the
template's own frames: the round faction symbol (ui/faction_symbols) and the shield buttons (menu/symbols 80/48/24 with
their grey / roll / select states). Source flags: _session_tools/unit_models/flag_sources/factions/<faction>.png.
usage: python faction_symbols.py [--dry]      originals: data/_backup_me_lookcheck_2026-11-24/symbols/"""
import os, sys, shutil

from PIL import Image, ImageEnhance, ImageOps, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))
FLAG_DIR = os.path.join(HERE, "..", "unit_models", "flag_sources", "factions")
BACKUP = os.path.join(SD, "_backup_me_lookcheck_2026-11-24", "symbols")
# faction -> (template faction, emblem box in the flag image, field colour behind the emblem)
FLAGS = {"anduin": ("dale", (428, 150, 785, 600), (245, 245, 245)),     # the shield only, no crown (user 2026-11-25)
         "rhudaur": ("dominion", (280, 100, 800, 620), (200, 0, 0)),
         "duergar": ("norgebor", (436, 232, 648, 482), (233, 153, 0)),      # Dourhands: hammer and flame on gold
         "scros": ("yrch", (25, 205, 290, 515), (238, 34, 41)),             # Scros: the black emblem on red
         "noldor": ("galadhrim", (296, 40, 784, 527), (20, 20, 20)),         # Noldor: the thunderbird diamond on black
         "lindon": ("eldar", (176, 51, 512, 387), (62, 110, 167))}         # Lindon: the silver tree roundel on blue
DIAMOND = {"noldor"}                                    # emblems cut to a diamond (Noldor)
CIRCLE = {"lindon"}                                      # emblems cut to a circle (Lindon)
WHOLE = {"anduin"}           # the coat of arms IS the symbol: no template shield around it (user 2026-11-25)


def _cut_outside(em):
    """Transparent outside the coat of arms: flood the near-white ground from the crop's corners (the shield's dark
    outline stops the flood)."""
    rgb = em.convert("RGB")
    key = (255, 0, 255)
    w, h = rgb.size
    for p in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        if rgb.getpixel(p) != key:
            ImageDraw.floodfill(rgb, p, key, thresh=60)
    a = Image.eval(Image.merge("RGB", [c.point(lambda v, t=t: 255 if v == t else 0)
                                       for c, t in zip(rgb.split(), key)]).convert("L"), lambda v: 0 if v == 255 else 255)
    out = em.convert("RGBA")
    out.putalpha(Image.fromarray(__import__("numpy").minimum(__import__("numpy").asarray(out.getchannel("A")),
                                                             __import__("numpy").asarray(a))))
    return out


def whole(fac, size):
    """The coat of arms alone on a transparent ground, fitted to size (WHOLE factions)."""
    tpl, box, _ = FLAGS[fac]
    em = _cut_outside(Image.open(os.path.join(FLAG_DIR, fac + ".png")).convert("RGBA").crop(box))
    em.thumbnail((int(size[0] * 0.94), int(size[1] * 0.94)), Image.LANCZOS)
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    out.alpha_composite(em, ((size[0] - em.width) // 2, (size[1] - em.height) // 2))
    return out
SHIELDS = ["menu/symbols/fe_symbols_80/%s.tga"] + [f"menu/symbols/fe_buttons_{n}/symbol{n}_%s{s}.tga"
                                                   for n in (48, 24) for s in ("", "_grey", "_roll", "_select")]
DISC = "ui/faction_symbols/%s.tga"


def targets(fac):
    return [DISC] + SHIELDS


INSET = 0.87       # the field = the symbol's own outline shrunk to 87% about its centre (inside the silver frame)


def _field_mask(im):
    """The inner field of a shield symbol: its opaque outline, shrunk about its centre so the frame stays. (A colour
    flood fill failed on dark templates such as Angmar's.)"""
    a = im.getchannel("A").point(lambda v: 255 if v > 200 else 0)
    bb = a.getbbox()
    shape = a.crop(bb)
    sw, sh = max(1, round(shape.width * INSET)), max(1, round(shape.height * INSET))
    m = Image.new("L", im.size, 0)
    m.paste(shape.resize((sw, sh), Image.LANCZOS), ((bb[0] + bb[2] - sw) // 2, (bb[1] + bb[3] - sh) // 2))
    return m


def _emblem(fac, size):
    tpl, box, field = FLAGS[fac]
    em = Image.open(os.path.join(FLAG_DIR, fac + ".png")).convert("RGBA").crop(box)
    if fac in DIAMOND:                                   # keep only the diamond, not the stripes in the box's corners
        w, h = em.size
        m = Image.new("L", em.size, 0)
        ImageDraw.Draw(m).polygon([(w / 2, 0), (w - 1, h / 2), (w / 2, h - 1), (0, h / 2)], fill=255)
        em.putalpha(m)
    if fac in CIRCLE:                                    # keep only the roundel, not the bands in the box's corners
        m = Image.new("L", em.size, 0)
        ImageDraw.Draw(m).ellipse((0, 0, em.size[0] - 1, em.size[1] - 1), fill=255)
        em.putalpha(m)
    em.thumbnail(size, Image.LANCZOS)
    return em, field


def shield(fac, rel):
    tpl = FLAGS[fac][0]
    base = Image.open(os.path.join(SD, rel % tpl)).convert("RGBA")
    state = rel.rsplit("_", 1)[-1][:-4] if rel.endswith(("_grey.tga", "_roll.tga", "_select.tga")) else ""
    if state:                                        # draw on the normal button, then apply the state's look
        base = Image.open(os.path.join(SD, rel.replace("_" + state, "") % tpl)).convert("RGBA")
    if fac in WHOLE:
        out = whole(fac, base.size)
    else:
        mask = _field_mask(base)
        bb = mask.getbbox()
        out = base.copy()
        em, field = _emblem(fac, (int((bb[2] - bb[0]) * 0.86), int((bb[3] - bb[1]) * 0.86)))
        layer = Image.new("RGBA", base.size, field + (255,))
        layer.alpha_composite(em, ((bb[0] + bb[2] - em.width) // 2, (bb[1] + bb[3] - em.height) // 2))
        out.paste(layer, (0, 0), mask)
    if state == "grey":
        g = ImageOps.grayscale(out.convert("RGB")).convert("RGBA")
        g.putalpha(out.getchannel("A"))
        out = g
    elif state in ("roll", "select"):
        rgb = ImageEnhance.Brightness(out.convert("RGB")).enhance(1.15 if state == "roll" else 1.3).convert("RGBA")
        rgb.putalpha(out.getchannel("A"))
        out = rgb
    return out


def disc(fac):
    tpl = FLAGS[fac][0]
    base = Image.open(os.path.join(SD, DISC % tpl)).convert("RGBA")
    if fac in WHOLE:
        return whole(fac, base.size)
    w, h = base.size
    em, field = _emblem(fac, (int(w * 0.72), int(h * 0.72)))
    out = Image.new("RGBA", base.size, (0, 0, 0, 0))
    circle = Image.new("L", base.size, 0)
    ImageDraw.Draw(circle).ellipse((1, 1, w - 2, h - 2), fill=255)
    fieldimg = Image.new("RGBA", base.size, field + (255,))
    fieldimg.alpha_composite(em, ((w - em.width) // 2, (h - em.height) // 2))
    ImageDraw.Draw(fieldimg).ellipse((1, 1, w - 2, h - 2), outline=(60, 60, 60, 255), width=2)
    out.paste(fieldimg, (0, 0), circle)
    return out


def apply(dry):
    for fac in FLAGS:
        for rel in targets(fac):
            dst = os.path.join(SD, rel % fac)
            img = disc(fac) if rel == DISC else shield(fac, rel)
            print(rel % fac, img.size, "(dry)" if dry else "")
            if dry:
                continue
            bk = os.path.join(BACKUP, (rel % fac).replace("/", "__"))
            os.makedirs(BACKUP, exist_ok=True)
            if os.path.exists(dst) and not os.path.exists(bk):
                shutil.copy2(dst, bk)
            img.save(dst)


if __name__ == "__main__":
    apply("--dry" in sys.argv)
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
