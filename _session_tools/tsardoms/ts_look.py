"""Build the Tsardoms look sheet data: ts_sheet.json + 'all'-ownership units named for a nation, unit-info pictures
packed into one JPEG sprite per nation, look.json for the page. usage: python -I ts_look.py <Tsardoms data dir>"""
import os, re, sys, json
from PIL import Image

D = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "ts_look")
os.makedirs(OUT, exist_ok=True)
rd = lambda p, enc="latin-1": open(p, encoding=enc, errors="replace", newline="").read()

NATIONS = [  # (key, title, tsardoms factions, name hints for 'all'-owned regional units)
    ("bohemia", "Bohemia", ["bohemia"], r"bohemian|hussite|czech|moravian"),
    ("austria", "Austria", ["austria"], r"austrian|styrian|tyrol|kosezi"),
    ("bavaria", "Bavaria", ["bavaria"], r"bavarian"),
    ("hungary", "Hungary", ["hungary"], r"hungarian|magyar|szekely|sz.kely|slovak"),
    ("croatia", "Croatia", ["croatia"], r"croatian|uskok"),
    ("bosnia", "Bosnia", ["bosnia"], r"bosnian"),
    ("serbia", "Serbia", ["serbia"], r"serbian"),
    ("albania", "Albania", ["albania"], r"albanian|tosk"),
    ("ragusa", "Ragusa", ["ragusa"], r"ragusan|dalmatian"),
    ("bulgaria", "Bulgaria", ["bulgaria"], r"bulgarian"),
    ("romania", "Wallachia + Moldova", ["wallachia", "moldova"], r"wallachian|moldavian|romanian"),
    ("switzerland", "Switzerland", ["switzerland"], r"swiss|waldstaaten|landwehr"),
    ("byzantium", "Byzantium", ["byzantium"], r"byzantine"),
    ("venice", "Venice", ["venice"], r"venetian"),
    ("genoa", "Genoa", ["genoa"], r"genoese"),
    ("milan", "Milan", ["milan"], r"milanese"),
    ("florence", "Florence", ["florence"], r"florentine|pisan|tuscan"),
    ("naples", "Naples", ["naples"], r"neapolitan"),
    ("trinacria", "Aragon-Sicily", ["trinacria"], r"aragonese|catalan|sicilian"),
    ("tatars", "Tatars", ["tatars"], r"tatar"),
    ("timurids", "Timurids", ["timurids"], r"timurid"),
]
CULT = {"all", "greek", "northern_european", "southern_european", "mediterranean", "eastern_european",
        "middle_eastern", "slavic", "slave"}
SKIP = re.compile(r"(?i)\b(cog|holk|chaika|caravel|dromon|galley|galiot|carrack|crew|trebuchet|ribault|mortar|basilisk|"
                  r"bombard|cannon|rocket|catapult|ballista|culverin|serpentine|organ|peasants?)\b|^NE |bodyguards$")

U = {u["type"]: u for u in json.load(open(os.path.join(HERE, "ts_sheet.json"), encoding="utf-8"))}

# re-read EDU for 'all'-owned units (the survey skipped them)
names = {}
for m in re.finditer(r"\{([^}]+)\}([^\r\n]*)", rd(os.path.join(D, "text", "export_units.txt"), "utf-16")):
    names[m.group(1).lower()] = m.group(2).strip()
t = "\n".join(l.split(";")[0].rstrip() for l in rd(os.path.join(D, "export_descr_unit.txt")).replace("\r", "").split("\n"))
extra = {}
for b in re.split(r"(?m)^\s*(?=type\s)", t):
    if not b.lstrip().startswith("type"):
        continue
    f = {}
    for l in b.split("\n"):
        m = re.match(r"\s*(\w+)\s+(.*)", l)
        if m:
            f.setdefault(m.group(1), []).append(m.group(2).strip())
    own = [o.strip() for o in f.get("ownership", [""])[0].split(",") if o.strip()]
    if "all" not in own or SKIP.search(f["type"][0]):
        continue
    dic = f.get("dictionary", [""])[0].split()[0]
    sol = [x.strip() for x in f.get("soldier", [""])[0].split(",")]
    v = lambda k, n: [x.strip() for x in f.get(k, [""])[0].split(",")][:n]
    pri, arm = v("stat_pri", 2), v("stat_pri_armour", 3) + ["", "", ""]
    extra[f["type"][0]] = {"type": f["type"][0], "name": names.get(dic.lower(), f["type"][0]), "dict": dic,
                           "owners": [o for o in own if o not in CULT], "cat": f.get("category", ["?"])[0],
                           "class": f.get("class", ["?"])[0], "men": sol[1] if len(sol) > 1 else "?",
                           "mount": f.get("mount", [None])[0], "atk": pri[0], "armour": arm[0], "skill": arm[1],
                           "shield": arm[2], "regional": True, "tex": {}, "distinct": {}}


def info_pic(dic, facs):
    for fac in facs + sorted(os.listdir(os.path.join(D, "ui", "unit_info"))):
        for nm in (dic + "_info.tga", dic.lower() + "_info.tga"):
            p = os.path.join(D, "ui", "unit_info", fac, nm)
            if os.path.exists(p):
                return p, fac
    for fac in facs + sorted(os.listdir(os.path.join(D, "ui", "units"))):
        p = os.path.join(D, "ui", "units", fac, "#%s.tga" % dic)
        if os.path.exists(p):
            return p, fac
    return None, None


CW, CH = 300, 150
look = []
for key, title, facs, hint in NATIONS:
    rows = []
    for u in U.values():
        hit = [x for x in facs if x in u["owners"]]
        if not hit:
            continue
        fac = hit[0]
        look_kind = "own" if u["distinct"].get(fac) else ("shared" if u["tex"].get(fac) else "default")
        rows.append(dict(u, fac=fac, look=look_kind, regional=False))
    for u in extra.values():
        if re.search(hint, u["name"] + " " + u["type"], re.I) and any(x in u["owners"] for x in facs):
            rows.append(dict(u, fac=next(x for x in facs if x in u["owners"]), look="regional"))
    rows.sort(key=lambda r: (r["cat"] != "infantry", r["class"], r["name"]))
    sprite = Image.new("RGB", (CW, CH * max(1, len(rows))), (24, 24, 24))
    for i, r in enumerate(rows):
        p, pf = info_pic(r["dict"], [r["fac"]] + r["owners"])
        r["pic_from"] = pf
        if p:
            im = Image.open(p).convert("RGBA")
            im.thumbnail((CW, CH), Image.LANCZOS)
            bg = Image.new("RGBA", im.size, (24, 24, 24, 255)); bg.alpha_composite(im)
            sprite.paste(bg.convert("RGB"), ((CW - im.width) // 2, i * CH + (CH - im.height) // 2))
    fn = f"{key}.jpg"
    sprite.save(os.path.join(OUT, fn), quality=78, optimize=True)
    others = lambda r: [o for o in r["owners"] if o not in facs]
    look.append({"key": key, "title": title, "sprite": fn, "units": [
        {k: r.get(k) for k in ("name", "type", "cat", "class", "men", "mount", "atk", "armour", "skill", "shield",
                                "look", "pic_from")} | {"also": others(r)} for r in rows]})
    print(f"{title:22} {len(rows):3} units  own {sum(r['look']=='own' for r in rows):3}  regional "
          f"{sum(r['look']=='regional' for r in rows):2}")
json.dump(look, open(os.path.join(OUT, "look.json"), "w", encoding="utf-8"), ensure_ascii=False)
print("sprites MB", round(sum(os.path.getsize(os.path.join(OUT, x)) for x in os.listdir(OUT)) / 1e6, 1))
