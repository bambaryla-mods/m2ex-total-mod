"""cls/*.txt (my readings, "n:AH" or "n:AH?") + cells.json -> tag_visual.json in _session_tools"""
import json, glob, re, sys, datetime
A = {"n": "none", "l": "leather", "c": "chainmail", "s": "scaled", "m": "lamellar", "h": "halfplate", "p": "plate", "a": "advplate"}
H = {"n": "none", "c": "cap", "h": "half", "f": "full", "a": "advanced"}
cells = {c["n"]: c for c in json.load(open("cells.json"))["cells"]}
read = {}
for path in sorted(glob.glob("cls/*.txt")):
    for tok in open(path).read().split():
        m = re.fullmatch(r"(\d+):([nlcsmhpa])([nchfa])(\??)", tok)
        assert m, (path, tok)
        n = int(m.group(1))
        assert n in cells and n not in read, (path, tok)
        read[n] = {"armour": A[m.group(2)], "helmet": H[m.group(3)]}
        if m.group(4): read[n]["unsure"] = True
models = {}
for n, tags in read.items():
    for e in [cells[n]["entry"]] + cells[n]["dups"]:
        models[e] = tags
missing = sorted(set(cells) - set(read))
print(len(read), "cells read of", len(cells), "->", len(models), "models;", sum(1 for t in read.values() if t.get("unsure")), "unsure")
if missing: print("not read:", missing[:30], "..." if len(missing) > 30 else "")
if "--write" in sys.argv:
    out = "C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/SS6.3/_session_tools/tag_visual.json"
    json.dump({"about": "armour and helmet read off a bust render of each model entry by Claude, %s; see tag_prefill.py" % datetime.date.today(),
               "models": dict(sorted(models.items()))}, open(out, "w", encoding="utf-8"), indent=0, sort_keys=False)
    print("written", out)
