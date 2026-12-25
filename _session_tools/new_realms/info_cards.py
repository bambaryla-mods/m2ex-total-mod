"""Large info pictures (unit_info, 423x172) of the new units from their rendered figures (unit_cards/_work), three men in a row
over the donor picture blurred out of recognition. Run after unit_cards build_cards.py render/stage.
usage: python -m new_realms.info_cards [--apply]   (without --apply: a contact sheet in unit_cards/_work/info_sheet.png)"""
import json, os, sys
from PIL import Image, ImageEnhance, ImageFilter
from . import common as C
W, H = 423, 172
UC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "unit_cards", "_work")


def compose(render, back):
    bg = ImageEnhance.Brightness(back.convert("RGB").resize((W, H)).filter(ImageFilter.GaussianBlur(14))).enhance(.75).convert("RGBA")
    im = Image.open(render).convert("RGBA"); im = im.crop(im.getbbox())
    for h, cx, flip, dim in ((150, 78, False, .72), (150, W - 78, True, .72), (H, W // 2, False, 1.0)):   # the flanks first
        f = im.resize((max(1, im.width * h // im.height), h), Image.LANCZOS)
        if flip:
            f = f.transpose(Image.FLIP_LEFT_RIGHT)
        a = f.getchannel("A"); f = ImageEnhance.Brightness(f.convert("RGB")).enhance(dim * 1.15).convert("RGBA"); f.putalpha(a)
        bg.alpha_composite(f, (cx - f.width // 2, H - h))
    return bg


def main():
    cards = json.load(open(UC + "/cards.json", encoding="utf-8")); out = {}
    for c in cards:
        d = os.path.basename(c["card"].replace("\\", "/"))[1:-4]
        if d.startswith(("num_", "sud_")):
            out[d] = c["render"]
    sheet = Image.new("RGB", (W * 4, H * ((len(out) + 3) // 4)))
    for i, (d, r) in enumerate(sorted(out.items())):
        fac = "numeriil" if d.startswith("num_") else "sudmerigo"
        ps = [p for f in (fac, "merc") if os.path.exists(p := f"{C.SD}/ui/unit_info/{f}/{d}_info.tga")]
        cache = f"{UC}/info_back_{d}.png"                      # the donor picture, kept so a second run gives the same result
        if not os.path.exists(cache):
            Image.open(ps[0]).convert("RGB").save(cache)
        im = compose(r, Image.open(cache)); sheet.paste(im.convert("RGB"), ((i % 4) * W, (i // 4) * H))
        if "--apply" in sys.argv:
            for p in ps:
                im.save(p)
    sheet.save(UC + "/info_sheet.png"); print(len(out), "info pictures", "written" if "--apply" in sys.argv else "(dry)")


if __name__ == "__main__":
    main()
