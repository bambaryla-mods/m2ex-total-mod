"""Turn a render into a unit card.

fit()        full figure: crop to the figure, fit WxH feet-down (the yrch test card)
fit_frame()  the render IS the card's frame (portrait renders): scale to W, keep the top
"""
import sys
from PIL import Image, ImageEnhance, ImageFilter


def _finish(sm):
    rgb = ImageEnhance.Contrast(sm.convert("RGB")).enhance(1.15)
    rgb = rgb.filter(ImageFilter.UnsharpMask(radius=0.6, percent=60, threshold=0))
    return Image.merge("RGBA", (*rgb.split(), sm.getchannel("A")))


def fit(src, W=48, H=64, pad=1):
    im = Image.open(src).convert("RGBA")
    im = im.crop(im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox())
    s = min((W - 2 * pad) / im.width, (H - pad) / im.height)
    sm = _finish(im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.alpha_composite(sm, ((W - sm.width) // 2, H - sm.height))
    return out


def fit_frame(src, W=48, H=64):
    im = Image.open(src).convert("RGBA")
    h = round(im.height * W / im.width)
    sm = _finish(im.resize((W, h), Image.LANCZOS))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.alpha_composite(sm.crop((0, 0, W, min(h, H))), (0, 0))
    return out


if __name__ == "__main__":
    fit(sys.argv[1]).save(sys.argv[2])
