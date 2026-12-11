"""Review sheets: original | rendered per unit type, at 3x, labelled. Writes _stage/review_NN.png."""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
MOD = HERE.parents[1]
cards = json.loads((HERE / "_work" / "cards.json").read_text(encoding="utf-8"))
only = set(sys.argv[1].split(",")) if len(sys.argv) > 1 and sys.argv[1] else None
# prefer the faction-folder copy (not commonwealth/mercs) to show, else first
pick = {}
for c in cards:
    if only and c["type"] not in only:
        continue
    folder = Path(c["card"]).parent.name.lower()
    if c["type"] not in pick or (folder not in ("commonwealth", "mercs") and
                                 Path(pick[c["type"]]["card"]).parent.name.lower() in ("commonwealth", "mercs")):
        pick[c["type"]] = c
tiles = [c for c in pick.values() if (HERE / "_stage" / c["card"]).with_suffix(".png").is_file()]
S, cols, per = 3, 8, 40
tw, th = 48 * S * 2 + 10, 64 * S + 18
for n, i0 in enumerate(range(0, len(tiles), per)):
    sub = tiles[i0:i0 + per]
    rows = (len(sub) + cols - 1) // cols
    sheet = Image.new("RGBA", (cols * (tw + 8), rows * th), (34, 30, 26, 255))
    d = ImageDraw.Draw(sheet)
    for i, c in enumerate(sub):
        x, y = (i % cols) * (tw + 8), (i // cols) * th
        o = Image.open(MOD / c["card"]).convert("RGBA").resize((48 * S, 64 * S), Image.NEAREST)
        nw = Image.open((HERE / "_stage" / c["card"]).with_suffix(".png")).convert("RGBA").resize((48 * S, 64 * S), Image.NEAREST)
        sheet.alpha_composite(o, (x, y))
        sheet.alpha_composite(nw, (x + 48 * S + 10, y))
        d.text((x, y + 64 * S + 2), f"{i0 + i}: {c['type']}"[:44], fill=(220, 210, 190, 255))
    sheet.save(HERE / "_stage" / f"review_{n:02d}.png")
    print("wrote", HERE / "_stage" / f"review_{n:02d}.png", len(sub))
