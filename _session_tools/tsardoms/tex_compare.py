"""For one Tsardoms faction: every land unit it owns, and which OTHER factions wear the identical texture image
(modeldb diffuse path, compared by file hash). READ-ONLY on the mod.
usage: python -I tex_compare.py <faction> [other factions to compare against, default = all owners]"""
import os, re, sys, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "unit_models"))
from modeldb import Reader

D = os.path.join(HERE, "..", "..", "..", "Tsardoms-3.0", "data")
rd = lambda p, e="latin-1": open(p, encoding=e, errors="replace", newline="").read()
FAC = sys.argv[1]
ONLY = set(sys.argv[2:])
CULT = {"all", "greek", "northern_european", "southern_european", "mediterranean", "eastern_european",
        "middle_eastern", "slavic", "slave"}

names = {m.group(1).lower(): m.group(2).strip()
         for m in re.finditer(r"\{([^}]+)\}([^\r\n]*)", rd(os.path.join(D, "text", "export_units.txt"), "utf-16"))}
mt = rd(os.path.join(D, "unit_models", "battle_models.modeldb"))
first = {}
for m in re.finditer(r"(?<!\S)(\d+) ([A-Za-z0-9_\-]+) ?\r?\n", mt):
    n, nm = int(m.group(1)), m.group(2)
    if len(nm) == n and nm.lower() not in first:
        first[nm.lower()] = m.start(1)


def tex(model):
    p = first.get(model.lower())
    if p is None:
        return {}
    r = Reader(mt); r.p = p; r.str(); r.tok(); n = r.int()
    for _ in range(n):
        r.str(); r.int()
    n = r.int(); out = {}
    for _ in range(n):
        f, a, _b, _c = r.str(), r.str(), r.str(), r.str()
        out.setdefault(f.lower(), a)
    return out


_h = {}
def h(p):
    if p not in _h:
        fp = os.path.join(D, p.replace("\\", "/"))
        _h[p] = hashlib.md5(open(fp, "rb").read()).hexdigest() if os.path.exists(fp) else "missing:" + p
    return _h[p]


edu = "\n".join(l.split(";")[0].rstrip() for l in rd(os.path.join(D, "export_descr_unit.txt")).replace("\r", "").split("\n"))
rows = []
for b in re.split(r"(?m)^\s*(?=type\s)", edu):
    m = re.match(r"\s*type\s+(.*\S)", b)
    if not m or re.search(r"(?m)^\s*category\s+(ship|siege|handler)", b):
        continue
    own = [o.strip() for o in (re.search(r"(?m)^\s*ownership\s+(.*)", b) or [0, ""])[1].split(",") if o.strip()]
    if FAC not in own:
        continue
    sol = re.search(r"(?m)^\s*soldier\s+([^,\s]+)", b).group(1)
    dic = re.search(r"(?m)^\s*dictionary\s+(\S+)", b).group(1)
    t = tex(sol)
    mine = t.get(FAC)
    others = [o for o in own if o not in CULT and o != FAC and (not ONLY or o in ONLY)]
    if mine is None:
        verdict, same = "DEFAULT (no texture for this faction)", others
    else:
        same = [o for o in others if t.get(o) and h(t[o]) == h(mine)]
        verdict = "UNIQUE" if not same else "SAME AS"
    rows.append((verdict, names.get(dic.lower(), m.group(1)), same, others))

order = {"UNIQUE": 0, "SAME AS": 1}
for v, n, same, others in sorted(rows, key=lambda r: (order.get(r[0], 2), r[1])):
    extra = ", ".join(same) if v != "UNIQUE" else (f"(other owners: {', '.join(others)})" if others else "(only owner)")
    print(f"{v:38} {n:40} {extra}"[:200])
print(f"\n{sum(r[0] == 'UNIQUE' for r in rows)} unique of {len(rows)}")
