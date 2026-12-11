import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json, re, hashlib
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
def rid(entry):
    return re.sub(r"[^a-z0-9_-]+", "_", entry.lower())[:70] + "_" + hashlib.sha1(entry.lower().encode()).hexdigest()[:6]
def cell(entry, w, h, bg=(96, 104, 112)):
    p = os.path.join(HERE, "renders", rid(entry) + ".png")
    im = Image.new("RGB", (w, h), bg)
    if os.path.isfile(p):
        r = Image.open(p).convert("RGBA").resize((w, h), Image.LANCZOS)
        im.paste(r, (0, 0), r)
    else:
        ImageDraw.Draw(im).text((4, h // 2), "no render", fill=(255, 80, 80))
    return im
def sheet(cells, path, cols=10, w=150, h=200):
    """cells = [(entry, line1, line2)]"""
    rows = (len(cells) + cols - 1) // cols
    im = Image.new("RGB", (cols * w, rows * (h + 22)), (20, 20, 20)); d = ImageDraw.Draw(im)
    for i, (entry, l1, l2) in enumerate(cells):
        x, y = (i % cols) * w, (i // cols) * (h + 22)
        im.paste(cell(entry, w, h), (x, y))
        d.text((x + 2, y + h), l1[:25], fill=(255, 255, 255))
        d.text((x + 2, y + h + 10), l2[:25], fill=(170, 170, 170))
    im.save(path)
if __name__ == "__main__":
    from common import *
    ent = [e for e, f in json.load(open("calib_list.json"))]
    byent = {}
    for k in facts:
        if k in picks and models[k]["runs"]: byent.setdefault(models[k]["runs"][0]["model"].lower(), k)
    A = {"none":"none","leather":"leath","chainmail":"mail","scaled":"scale","lamellar":"lamel","halfplate":"halfpl","plate":"plate","advplate":"advpl"}
    lab = lambda k: A[eff(k)["armour"]] + " / " + eff(k)["helmet"]
    sheet([(e, "%d %s" % (i + 1, lab(byent[e])), facts[byent[e]]["name"]) for i, e in enumerate(ent[:40])], "calibA.png")
    sheet([(e, "%d" % (i + 41), facts[byent[e]]["name"]) for i, e in enumerate(ent[40:80])], "calibB.png")
    json.dump([(i + 41, facts[byent[e]]["name"], eff(byent[e])["armour"], eff(byent[e])["helmet"]) for i, e in enumerate(ent[40:80])], open("calibB_key.json", "w"))
    sheet([(e, "%d" % (i + 81), facts[byent[e]]["name"]) for i, e in enumerate(ent[80:118])], "calibC.png")
    json.dump([(i + 81, facts[byent[e]]["name"], eff(byent[e])["armour"], eff(byent[e])["helmet"]) for i, e in enumerate(ent[80:118])], open("calibC_key.json", "w"))
