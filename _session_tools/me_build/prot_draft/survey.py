"""Scratch survey for plan 4b (READ-ONLY on live files): each ME protectorate faction's recruitable units, roles, tiers.
usage: python survey.py  -> prints a table + writes survey.json next to this file."""
import os, re, sys, json, collections
HERE = os.path.dirname(os.path.abspath(__file__))
ST = os.path.abspath(os.path.join(HERE, "..", ".."))
SS = os.path.abspath(os.path.join(ST, ".."))
sys.path[:0] = [ST, os.path.join(ST, "me_build")]
from me_roster_tables import units
from me_roster_proposal import role
from ep_common import edu_stats
from me_stats import tier_of

FACS = ["gondor", "amroth", "rohan", "arnor", "eriador", "dale", "norgebor", "laconum", "thorns", "dunland",
        "eldar", "galadhrim", "silvan", "anduin"]
edb = open(os.path.join(SS, "data", "export_descr_buildings.txt"), encoding="latin-1").read()
rec = collections.defaultdict(set)
cwprot = collections.defaultdict(set)
for m in re.finditer(r'(?m)^\s*recruit_pool\s+"([^"]+)"[^\r\n]*?factions\s*\{([^}]*)\}([^\r\n]*)', edb):
    for f in [x.strip() for x in m.group(2).split(",") if x.strip()]:
        rec[m.group(1)].add(f)
edu = open(os.path.join(SS, "data", "export_descr_unit.txt"), encoding="latin-1").read()
blocks = {re.match(r"type\s+(.*?)\s*$", b.split("\n")[0]).group(1): b for b in re.split(r"\r?\n(?=type\s)", edu) if b.startswith("type")}
st = edu_stats()
U = {u["type"]: u for u in units(SS)}
def lenient(b):
    """stats from blocks edu_stats skips (2026-11-24: 'Arnor Militia' has 'stat_pri 2, 3 no, ...', a missing comma)."""
    n = lambda k: [int(x) for x in re.findall(r"\d+", (re.search(r"(?m)^%s\s+([^;\r\n]*)" % k, b) or [0, ""])[1])]
    p, a, m = n("stat_pri"), n("stat_pri_armour"), n("stat_mental")
    return {"atk": p[0], "chg": p[1], "arm": a[0], "dfn": a[1], "mor": m[0]} if len(p) > 1 and len(a) > 1 and m else None


out = {}
for f in FACS:
    rows = []
    for t, u in U.items():
        if f not in u["own"] or f not in rec.get(t, ()):
            continue
        b = blocks[t]
        attrs = (re.search(r"(?m)^attributes\s+([^;\r\n]*)", b) or [0, ""])[1]
        rows.append({"type": t, "name": u["name"], "role": role(u), "cat": u["cat"], "cls": u["cls"],
                     "general_unit": "general_unit" in attrs, "own": u["own"], "stats": st.get(t) or lenient(b),
                     "cw_owned": "commonwealth" in u["own"], "dic": (re.search(r"(?m)^dictionary\s+(\S+)", b) or [0, ""])[1]})
    peers = [r["stats"] for r in rows if r["stats"] and r["role"] not in ("siege", "gun") and r["cat"] != "ship"]
    for r in rows:
        r["tier"] = tier_of(r["stats"], peers) if r["stats"] else "?"
    out[f] = rows
    c = collections.Counter(r["cat"] for r in rows)
    print(f, len(rows), dict(c), "general_unit", sum(r["general_unit"] for r in rows), "cw_owned", sum(r["cw_owned"] for r in rows),
          "tiers", dict(collections.Counter(r["tier"] for r in rows)))
json.dump(out, open(os.path.join(HERE, "survey.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
