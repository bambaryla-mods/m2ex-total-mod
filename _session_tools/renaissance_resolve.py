"""Resolve the renaissance nation table to source-mod data (READ-ONLY). Writes renaissance_resolve.md + .json.
For each unit: display name -> text key -> EDU block (prefers a non-merc block owned by a real faction), its soldier
model, the FIRST modeldb definition, skeletons present in SS6.3, mount type present in SS6.3, card files.
usage: python renaissance_resolve.py"""
import os, re, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "unit_models"))
from modeldb import Reader
from renaissance_units import NATIONS, SRC, SKEL_MAP

SS = os.path.dirname(HERE)
MODS = os.path.dirname(SS)
rd = lambda p, enc="latin-1": open(p, encoding=enc, errors="replace", newline="").read()


def text_keys(mod):
    t = rd(os.path.join(MODS, mod, "data", "text", "export_units.txt"), "utf-16")
    out = {}
    for m in re.finditer(r"\{([^}]+)\}([^\r\n]*)", t):
        k, v = m.group(1), m.group(2).strip()
        if k.lower().endswith(("_descr", "_descr_short")):
            continue
        out.setdefault(v.lower(), []).append(k)
    return out


def edu_blocks(mod):
    t = rd(os.path.join(MODS, mod, "data", "export_descr_unit.txt"))
    t = "\n".join(l.split(";")[0].rstrip() for l in t.replace("\r", "").split("\n"))
    blocks = {}
    for b in re.split(r"(?m)^(?=type\s)", t):
        if not b.startswith("type"):
            continue
        f = {}
        for l in b.split("\n"):
            m = re.match(r"(\w+)\s+(.*)", l)
            if m:
                f.setdefault(m.group(1), []).append(m.group(2).strip())
        f["_raw"] = b
        blocks[f["type"][0]] = f
    return blocks


def modeldb_first(mod):
    mt = rd(os.path.join(MODS, mod, "data", "unit_models", "battle_models.modeldb"))
    first = {}
    for m in re.finditer(r"(?<!\S)(\d+) ([A-Za-z0-9_\-]+) ?\r?\n", mt):
        n, name = int(m.group(1)), m.group(2)
        if len(name) == n and name.lower() not in first:
            first[name.lower()] = m.start(1)
    return mt, first


def entry(mt, pos):
    r = Reader(mt); r.p = pos
    e = {"name": r.str(), "flag": r.tok()}; n = r.int()
    e["lods"] = [(r.str(), r.int()) for _ in range(n)]
    n = r.int(); e["tex"] = [(r.str(), r.str(), r.str(), r.str()) for _ in range(n)]
    n = r.int(); e["att"] = [(r.str(), r.str(), r.str(), r.int()) for _ in range(n)]
    n = r.int(); e["mounts"] = []
    for _ in range(n):
        q = {"type": r.str(), "pskel": r.str(), "sskel": r.str()}
        q["pri"] = [r.str() for _ in range(r.int())]; q["sec"] = [r.str() for _ in range(r.int())]
        e["mounts"].append(q)
    return e


ss_skel = rd(os.path.join(SS, "data", "animations", "skeletons.idx")).lower()
def _names(path, kw):
    out = set()
    for l in rd(path).replace("\r", "").split("\n"):
        l = l.split(";")[0]
        if re.match(kw + r"\s", l) and len(l.split(None, 1)) == 2:
            out.add(l.split(None, 1)[1].strip())
    return out
ss_mounts = _names(os.path.join(SS, "data", "descr_mount.txt"), "type")
ss_proj = _names(os.path.join(SS, "data", "descr_projectile.txt"), "projectile")
ss_types = set(re.findall(r"(?m)^type\s+(.+?)\s*$", rd(os.path.join(SS, "data", "export_descr_unit.txt")).replace("\r", "")))

cache = {}
def mod_data(tag):
    if tag not in cache:
        mod = SRC[tag]
        mt, first = modeldb_first(mod)
        cache[tag] = (mod, text_keys(mod), edu_blocks(mod), mt, first)
    return cache[tag]


def pick_block(blocks, keys):
    cands = [b for b in blocks.values() if b.get("dictionary", [""])[0].split()[0] in keys]
    def score(b):
        own = b.get("ownership", [""])[0]
        merc = "merc" in b["type"][0].lower() or "mercenary_unit" in " ".join(b.get("attributes", []))
        only_slave = own.replace(" ", "") in ("slave", "")
        return (merc, only_slave, len(b["type"][0]))
    return sorted(cands, key=score)[0] if cands else None


res, problems = [], []
for nid, label, realms, eu, units in NATIONS:
    for disp, tag in units:
        mod, keys, blocks, mt, first = mod_data(tag)
        r = {"nation": nid, "disp": disp, "src": tag, "mod": mod, "issues": []}
        ks = keys.get(disp.lower(), [])
        b = pick_block(blocks, set(ks))
        if not b:
            r["issues"].append("no EDU block for display name")
            res.append(r); problems.append(r); continue
        r["type"], r["dict"] = b["type"][0], b["dictionary"][0].split()[0]
        r["category"], r["class"] = b.get("category", ["?"])[0], b.get("class", ["?"])[0]
        sol = b.get("soldier", [""])[0].split(",")
        r["model"], r["men"] = sol[0].strip(), sol[1].strip() if len(sol) > 1 else "?"
        r["officers"] = b.get("officer", [])
        r["mount"] = b.get("mount", [None])[0]
        r["ownership"] = b.get("ownership", [""])[0]
        r["ug_models"] = b.get("armour_ug_models", [""])[0]
        r["engine"] = b.get("engine", [None])[0]
        if r["type"] in ss_types:
            r["issues"].append("type name already in SS6.3 EDU")
        models = [r["model"]] + [m.strip() for m in r["ug_models"].split(",") if m.strip() and m.strip() != r["model"]]
        r["models"] = []
        for mn in models:
            pos = first.get(mn.lower())
            if pos is None:
                r["issues"].append(f"model {mn} not in source modeldb"); continue
            e = entry(mt, pos)
            miss = []
            for q in e["mounts"]:
                for k in ("pskel", "sskel"):
                    if q[k] and q[k].lower() not in ss_skel and SKEL_MAP.get(q[k], "").lower() not in ss_skel:
                        miss.append(q[k])
            files_missing = [p for p in [l[0] for l in e["lods"]] + [x for t in e["tex"] for x in t[1:]]
                             if p and not os.path.exists(os.path.join(MODS, mod, "data", p.replace("\\", "/")))]
            r["models"].append({"name": mn, "texfacs": [t[0] for t in e["tex"]], "skel_missing": sorted(set(miss)),
                                "files_not_in_mod": len(files_missing)})
            if miss:
                r["issues"].append(f"{mn}: skeletons not in SS6.3: {', '.join(sorted(set(miss)))}")
        if r["mount"] and r["mount"] not in ss_mounts:
            r["issues"].append(f"mount '{r['mount']}' not in SS6.3 descr_mount")
        for k in ("stat_pri", "stat_sec"):
            v = [x.strip() for x in b.get(k, [""])[0].split(",")]
            if len(v) > 3 and v[2] not in ("no", "") and v[2] not in ss_proj:
                r["issues"].append(f"projectile {v[2]} not in SS6.3")
        if r["engine"]:
            r["issues"].append(f"engine unit ({r['engine']})")
        # cards
        cards = []
        for sub, pat in (("units", "#%s.tga"), ("unit_info", "%s_info.tga")):
            base = os.path.join(MODS, mod, "data", "ui", sub)
            hit = None
            if os.path.isdir(base):
                for fac in sorted(os.listdir(base)):
                    fp = os.path.join(base, fac, pat % r["dict"])
                    if os.path.exists(fp):
                        hit = os.path.relpath(fp, os.path.join(MODS, mod, "data")); break
            cards.append(hit)
            if not hit:
                r["issues"].append(f"no {sub} card")
        r["cards"] = cards
        res.append(r)
        if r["issues"]:
            problems.append(r)

json.dump(res, open(os.path.join(HERE, "renaissance_resolve.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
with open(os.path.join(HERE, "renaissance_resolve.md"), "w", encoding="utf-8") as f:
    f.write("| nation | unit | src | type | cat/class | men | mount | models | issues |\n|---|---|---|---|---|---|---|---|---|\n")
    for r in res:
        f.write(f"| {r['nation']} | {r['disp']} | {r['src']} | {r.get('type','')} | {r.get('category','')}/{r.get('class','')} | "
                f"{r.get('men','')} | {r.get('mount') or ''} | {len(r.get('models', []))} | {'; '.join(r['issues'])} |\n")
print(f"units {len(res)}, with issues {len(problems)}")
for r in problems:
    print(f"  {r['nation']:12s} {r['disp']:34s} {r['src']}  " + " | ".join(r["issues"]))
