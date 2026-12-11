import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
ST = "C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/SS6.3/_session_tools"
sys.path.insert(0, ST)
import tag_prefill as P
from rsheet import sheet
filled = [(models[k]["runs"], eff(k), set(picks[k])) for k in picks if k in facts]
tagged = P.learn_models(filled)
TIER = {"militia": 0, "volunteer": 0, "prof": 1, "elite": 2, "royal": 3, None: 4}
HOME_ORDER = ["rohan", "northmen", "thorns", "eneidain", "rhudaur", "rhun", "variags", "silvan", "elves", "dwarves", "svart",
              "uruks", "yrch", "scros", "tanarukk", "ondonti", "undead", "europa", "commonwealth", None]
def hkey(h): return HOME_ORDER.index(h) if h in HOME_ORDER else len(HOME_ORDER) - 1.5
todo = sorted((k for k in facts if k not in picks),
              key=lambda k: (hkey(facts[k]["home"]), str(facts[k]["home"]), pre["units"].get(k, {}).get("nation", ""), TIER.get(facts[k]["tier"], 4), facts[k]["name"]))
cells, rep, dups = [], {}, {}
for k in todo:
    for r in models[k]["runs"]:
        e = r["model"].lower()
        if e in tagged or e in dups or any(c["entry"] == e for c in cells[-400:] if False): continue
        key = r.get("mesh") or e
        if key in rep:
            if e != rep[key]: dups[e] = rep[key]
            continue
        if e in rep.values(): continue
        rep[key] = e
        cells.append({"n": len(cells) + 1, "entry": e, "unit": facts[k]["name"], "home": facts[k]["home"], "level": r["level"],
                      "nation": pre["units"].get(k, {}).get("nation", ""), "tier": facts[k]["tier"]})
for c in cells: c["dups"] = [e for e, r in dups.items() if r == c["entry"]]
json.dump({"cells": cells, "tagged": {k: list(v) for k, v in tagged.items()}}, open("cells.json", "w"), indent=0)
print(len(cells), "cells,", len(dups), "copies,", len(tagged), "models tagged by the user")
PER = 36
if "sheets" in sys.argv:
    for s in range(0, len(cells), PER):
        part = cells[s:s + PER]
        sheet([(c["entry"], "%d L%s %s" % (c["n"], c["level"], (c["nation"] or "")[:12]), c["unit"]) for c in part],
              "sheets/s%03d.png" % (s // PER + 1), cols=9, w=170, h=227)
    print((len(cells) + PER - 1) // PER, "sheets")
    hs = collections.OrderedDict()
    for c in cells: hs.setdefault(str(c["home"]), [c["n"], c["n"]])[1] = c["n"]
    print({h: (a, b, "sheets %d-%d" % ((a - 1) // PER + 1, (b - 1) // PER + 1)) for h, (a, b) in hs.items()})
