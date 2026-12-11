"""Tsardoms look-sheet survey (READ-ONLY on the mod). Per candidate faction: every land unit it owns (no ships/artillery/
generic 'all' units), display name, stats, men, mount, who else owns it, and whether the unit's modeldb entry has a texture
for THIS faction (own look) or only a shared/default one. Writes ts_sheet.json next to this script.
usage: python -I ts_sheet.py <mods dir> <ss63 _session_tools dir>"""
import os, re, sys, json
MODS, TOOLS = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.join(TOOLS, "unit_models"))
from modeldb import Reader

MOD = os.path.join(MODS, "Tsardoms-3.0", "data")
rd = lambda p, enc="latin-1": open(p, encoding=enc, errors="replace", newline="").read()

FACS = ["bohemia", "austria", "bavaria", "hungary", "croatia", "ragusa", "bosnia", "serbia", "albania", "bulgaria",
        "wallachia", "moldova", "switzerland", "byzantium", "venice", "genoa", "milan", "florence", "naples",
        "trinacria", "tatars", "timurids", "achaia"]
CULT = {"all", "greek", "northern_european", "southern_european", "mediterranean", "eastern_european",
        "middle_eastern", "slavic", "slave"}
SKIP = re.compile(r"(?i)\b(cog|holk|chaika|caravel|dromon|galley|galiot|carrack|crew|trebuchet|ribault|mortar|basilisk|"
                  r"bombard|cannon|rocket|catapult|ballista|culverin|serpentine|organ)\b|^NE ")

# display names
names = {}
for m in re.finditer(r"\{([^}]+)\}([^\r\n]*)", rd(os.path.join(MOD, "text", "export_units.txt"), "utf-16")):
    k = m.group(1)
    if not k.lower().endswith(("_descr", "_descr_short")):
        names[k.lower()] = m.group(2).strip()

# EDU
t = rd(os.path.join(MOD, "export_descr_unit.txt"))
t = "\n".join(l.split(";")[0].rstrip() for l in t.replace("\r", "").split("\n"))
blocks = []
for b in re.split(r"(?m)^\s*(?=type\s)", t):
    if not b.lstrip().startswith("type"):
        continue
    f = {}
    for l in b.split("\n"):
        m = re.match(r"\s*(\w+)\s+(.*)", l)
        if m:
            f.setdefault(m.group(1), []).append(m.group(2).strip())
    blocks.append(f)

# modeldb: first definition of each model
mt = rd(os.path.join(MOD, "unit_models", "battle_models.modeldb"))
first = {}
for m in re.finditer(r"(?<!\S)(\d+) ([A-Za-z0-9_\-]+) ?\r?\n", mt):
    n, nm = int(m.group(1)), m.group(2)
    if len(nm) == n and nm.lower() not in first:
        first[nm.lower()] = m.start(1)


def texfacs(model):
    pos = first.get(model.lower())
    if pos is None:
        return None
    r = Reader(mt); r.p = pos
    r.str(); r.tok(); n = r.int()
    for _ in range(n):
        r.str(); r.int()
    n = r.int()
    return [(r.str(), r.str()) for _ in range(n)]  # (faction, diffuse path)


def ints(s, k):
    v = [x.strip() for x in (s or "").split(",")]
    return [int(x) if re.fullmatch(r"-?\d+", x) else x for x in v[:k]]


out = []
for f in blocks:
    typ = f["type"][0]
    own = [o.strip() for o in f.get("ownership", [""])[0].split(",") if o.strip()]
    if "all" in own or SKIP.search(typ) or f.get("category", [""])[0] in ("ship", "siege", "handler"):
        continue
    real = [o for o in own if o not in CULT]
    hit = [o for o in real if o in FACS]
    if not hit or len(real) > 8:
        continue
    dic = f.get("dictionary", [""])[0].split()[0]
    sol = [x.strip() for x in f.get("soldier", [""])[0].split(",")]
    model = sol[0]
    tf = texfacs(model) or []
    tex_by_fac = {a.lower(): b.replace("\\", "/").split("/")[-1].lower() for a, b in tf}
    pri, arm = ints(f.get("stat_pri", [""])[0], 2), ints(f.get("stat_pri_armour", [""])[0], 3)
    sec = ints(f.get("stat_sec", [""])[0], 2)
    card = None
    for fac in hit + ["mercs"] + sorted(os.listdir(os.path.join(MOD, "ui", "units"))):
        p = os.path.join(MOD, "ui", "units", fac, "#%s.tga" % dic)
        if os.path.exists(p):
            card = os.path.relpath(p, MOD).replace("\\", "/"); break
    out.append({
        "type": typ, "name": names.get(dic.lower(), typ), "dict": dic, "owners": real, "cat": f.get("category", ["?"])[0],
        "class": f.get("class", ["?"])[0], "men": sol[1] if len(sol) > 1 else "?", "mount": f.get("mount", [None])[0],
        "atk": pri[0], "chg": pri[1] if len(pri) > 1 else "", "sec_atk": sec[0] if sec else "",
        "armour": arm[0] if arm else "", "skill": arm[1] if len(arm) > 1 else "", "shield": arm[2] if len(arm) > 2 else "",
        "missile": ints(f.get("stat_pri", [""])[0], 6)[2:6] if f.get("stat_pri") else [],
        "attrs": f.get("attributes", [""])[0], "model": model, "model_found": bool(tf),
        "tex": {fac: tex_by_fac.get(fac) for fac in hit}, "tex_count": len(set(tex_by_fac.values())), "card": card,
    })

json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ts_sheet.json"), "w", encoding="utf-8"),
          indent=1, ensure_ascii=False)
print(len(out), "units")
for fac in FACS:
    us = [u for u in out if fac in u["owners"]]
    own_tex = sum(1 for u in us if u["tex"].get(fac))
    print(f"{fac:12} {len(us):3} units, {own_tex:3} with a texture of their own")
