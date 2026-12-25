"""contact sheet of built models: python -m new_realms.sheet out.png [--live] names...   (primary over secondary)"""
import json, os, sys
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageDraw
from . import common as C, look, models as M


def one(a):
    e, root, size = a
    f = lambda rel: M.path(root, rel)
    foot = e["mounts"][0]["type"] == "None"
    out = Image.new("RGB", (size * 2, size * 2 + 16))
    for i, mode in enumerate(("primary", "secondary")):
        if mode == "secondary" and not e["mounts"][0]["sskel"]:
            continue
        out.paste(look.render(f(e["lods"][0][0]), f(e["tex"][0][1]), f(e["att"][0][1]), mode=mode, size=size, views=("front", "side"), pick=1), (0, 16 + i * size))
    ImageDraw.Draw(out).text((4, 2), e["name"] + " " + e["mounts"][0]["pskel"], fill="white")
    return out


def main(argv):
    out, names = argv[0], [a for a in argv[1:] if a != "--live"]
    root = C.SD if "--live" in argv else M.STAGE
    ents = [e for e in json.load(open(os.path.join(C.HERE if "--live" in argv else M.STAGE, "models.json"))) if not names or e["name"] in names]
    with ProcessPoolExecutor(6) as ex:
        ims = list(ex.map(one, [(e, root, 250) for e in ents]))
    cols = min(5, len(ims)); rows = (len(ims) + cols - 1) // cols
    W = Image.new("RGB", (cols * ims[0].width, rows * ims[0].height))
    for i, im in enumerate(ims):
        W.paste(im, (i % cols * im.width, i // cols * im.height))
    W.save(out)


if __name__ == "__main__":
    main(sys.argv[1:])
