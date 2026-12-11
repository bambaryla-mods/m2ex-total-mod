"""Country flags for the Native Protectorates and the rebuilt Europa units (Task 5 of
docs/superpowers/plans/2026-11-23-europa-protectorates.md).

Every protectorate nation and Europa source country -> one flag key. Most keys are already composed in
flag_sources/officers_composed (and most already have a flag_knightfit_<key> officer model). New ones come from
flag_sources/ren_src (fetch_ren_flags.py) or flag_sources/countries (the user's own picks, USER_PICKS.md).

usage:
  python country_flags.py --sheet <out.png>   contact sheet for the user (step 1, the approval gate)
  python country_flags.py --missing           keys that still need a flag_knightfit_<key> model
"""
import os, sys, re, json
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import officer_flags_compose as compose

HERE = os.path.dirname(os.path.abspath(__file__))
FS = os.path.join(HERE, "flag_sources")
COMPOSED = os.path.join(FS, "officers_composed")
NEW_SRC = {  # key -> (path, kind)
    "almohads_dynasty": (os.path.join(FS, "ren_src", "almohads_dynasty.png"), "flag"),
    "kievan_rus": (os.path.join(FS, "ren_src", "kievan_rus.png"), "flag"),
    "kievan_rus_user": (os.path.join(FS, "countries", "kievan_rus_user.png"), "flag"),  # user pick
    "serbia_user": (os.path.join(FS, "countries", "serbia_user.png"), "flag"),  # user pick
    "hungary_user": (os.path.join(FS, "countries", "hungary_user.png"), "flag"),  # user pick
    "almohads_moroccan": (os.path.join(FS, "countries", "almohads_moroccan.png"), "flag"),          # user pick
    "jerusalem_crusader_states": (os.path.join(FS, "countries", "jerusalem_crusader_states.png"), "flag"),  # user pick
    "portugal_1185": (os.path.join(FS, "ren_src", "portugal_1185.png"), "flag"),
    "vladimir": (os.path.join(FS, "ren_src", "vladimir.png"), "arms"),
    "arpad_stripes": (os.path.join(FS, "ren_src", "arpad_stripes_square.png"), "flag"),   # tail cropped
    "khwarazm": (os.path.join(FS, "countries", "khwarazm.png"), "flag"),          # user pick
    "kipchaks": (os.path.join(FS, "countries", "kipchaks.png"), "flag"),          # user pick
    "volga_bulgharia": (os.path.join(FS, "countries", "volga_bulgharia.png"), "flag"),  # user pick
}

# protectorate nation id -> flag key (ids = ep_common.slug of the units-doc nation name)
PROTECTORATES = {
    "poland": "kingdom_poland",   # 2026-11-26 prot_poland.py: officer is flag_knight_kingdom_poland (no knightfit model)
    "almohads": "almohads_moroccan", "angevin_england": "royal_banner_england", "aragon": "senyera", "bulgaria": "bulgaria",
    "byzantium": "byzantium", "cilicia": "cilicia", "denmark": "denmark", "france": "france_royal",
    "georgia": "georgia", "hre": "hre", "hungary": "hungary_user", "jerusalem": "jerusalem_crusader_states",
    "khwarazm": "khwarazm", "kievan_rus": "kievan_rus_user", "kipchaks": "kipchaks", "leon_castile": "castile_leon",
    "lithuania": "pogon_banner", "milan": "milan", "norway": "norway", "pskov": "pskov",   # was Novgorod (user 2026-11-23: rename to Pskov, leopard-and-hand flag)
    "portugal": "portugal_1185", "scotland": "royal_banner_scotland", "serbia": "serbia_user", "sicily": "sicily",
    "toulouse": "toulouse", "venice": "venice", "vladimir_suzdal": "vladimir", "volga_bulgharia": "volga_bulgharia",
}
# regional batch 2026-11-28 (_session_tools/regional_batch): 14 new regional nations, flags sent by the user
PROTECTORATES.update({n: f"{n}_user" for n in ("bohemia", "austria", "bavaria", "romania", "vlach", "albania", "bosnia",
                                               "croatia", "genoa", "florence", "naples", "papal", "karaman", "tatars")})
# Europa roster source country -> flag key (design doc A1). User 2026-11-23: flags the user sends are for the
# PROTECTORATES only - add them as new keys and leave this table alone.
EUROPA = {
    "venice": "venice", "milan": "milan", "toulouse": "toulouse", "sicily": "sicily", "castile": "castile_leon",
    "papal_states": "papal_keys", "hre": "hre", "england": "royal_banner_england", "denmark": "denmark",
    "aragon": "senyera", "spain": "castile_leon", "france": "france_royal",
}
ALTERNATIVES = {}   # shown on the sheet next to the pick

# User-sent protectorate flags (add_protectorate_flag.py): {nation id: key}, image = flag_sources/countries/<key>.png.
# They override PROTECTORATES only (user 2026-11-23: flags sent are for the protectorates, never for EUROPA).
USER_FLAGS_JSON = os.path.join(FS, "countries", "user_flags.json")
USER_FLAGS = json.load(open(USER_FLAGS_JSON, encoding="utf-8")) if os.path.exists(USER_FLAGS_JSON) else {}
for _nid, _key in USER_FLAGS.items():
    assert _nid in PROTECTORATES, ("unknown protectorate", _nid)
    PROTECTORATES[_nid] = _key
    NEW_SRC[_key] = (os.path.join(FS, "countries", _key + ".png"), "flag")


def load_all():
    man, imgs, lith = compose.load(COMPOSED)
    for k, (p, kind) in NEW_SRC.items():
        im = Image.open(p).convert("RGBA")
        if kind == "arms":
            field = tuple(int(v * 0.88) for v in compose.field_of_arms(im))
            imgs[k], man[k] = im.crop(im.getbbox()), {"kind": "arms", "field": list(field)}
        else:
            imgs[k], man[k] = compose.trim_border(compose.rect_flag(im)), {"kind": "flag"}
    return man, imgs


def thumb(man, imgs, key, w=180, h=120):
    p = compose.render(man[key], imgs[key], w, h)
    bg = Image.new("RGBA", p.size, (90, 90, 90, 255)); bg.alpha_composite(p)
    return bg.convert("RGB")


def sheet(out):
    man, imgs = load_all()
    rows = [("Protectorates", sorted(PROTECTORATES.items())), ("Europa source countries", sorted(EUROPA.items()))]
    cols, cw, ch, w, h = 6, 200, 160, 180, 120
    n = sum((len(v) + cols - 1) // cols for _, v in rows) + len(ALTERNATIVES)
    S = Image.new("RGB", (cols * cw, n * ch + 40 * len(rows) + 40), (40, 40, 40))
    d = ImageDraw.Draw(S)
    try:
        font = ImageFont.truetype("arial.ttf", 13); big = ImageFont.truetype("arialbd.ttf", 18)
    except OSError:
        font = big = ImageFont.load_default()
    y = 8
    for title, items in rows:
        d.text((8, y), title, fill=(255, 230, 160), font=big); y += 30
        for i, (nid, key) in enumerate(items):
            x = (i % cols) * cw + 10
            if i and i % cols == 0:
                y += ch
            S.paste(thumb(man, imgs, key, w, h), (x, y))
            new = "  NEW" if key in NEW_SRC else ""
            d.text((x, y + h + 4), f"{nid}{new}", fill=(235, 235, 235), font=font)
            d.text((x, y + h + 19), key, fill=(150, 150, 150), font=font)
        y += ch + 10
    d.text((8, y), "Alternatives", fill=(255, 230, 160), font=big); y += 30
    for i, (nid, keys) in enumerate(ALTERNATIVES.items()):
        for j, key in enumerate(keys):
            x = j * cw + 10
            S.paste(thumb(man, imgs, key, w, h), (x, y))
            d.text((x, y + h + 4), f"{nid} (alt)", fill=(235, 235, 235), font=font)
            d.text((x, y + h + 19), key, fill=(150, 150, 150), font=font)
        y += ch
    S = S.crop((0, 0, S.width, y + 10))
    S.save(out)
    print("sheet ->", out, S.size)


def missing():
    t = open(os.path.join(HERE, "..", "..", "data", "unit_models", "battle_models.modeldb"), encoding="latin-1").read()
    have = {m.group(2)[len("flag_knightfit_"):] for m in re.finditer(r'(\d+) (flag_knightfit_\w+)', t)
            if int(m.group(1)) == len(m.group(2))}
    keys = sorted(set(PROTECTORATES.values()) | set(EUROPA.values()))
    return [k for k in keys if k not in have]


if __name__ == "__main__":
    if "--sheet" in sys.argv:
        sheet(sys.argv[sys.argv.index("--sheet") + 1])
    if "--missing" in sys.argv:
        print("need flag_knightfit_ models:", missing())
