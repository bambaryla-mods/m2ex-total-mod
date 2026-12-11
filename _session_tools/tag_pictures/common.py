import json, collections, sys
TK = "C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Medieval2-GUI-Toolkit/"
sys.path.insert(0, TK)
from unitlib import tags as TG
facts = json.load(open("facts.json", encoding="utf-8"))
models = json.load(open("models.json"))
pre = json.load(open(TK + "config/tag_prefill.json", encoding="utf-8"))
east = set()
raw = json.load(open(TK + "config/tags.json", encoding="utf-8"))["tags"]
picks = collections.defaultdict(dict)
for t in raw:
    picks[t["type"].lower()][t["group"]] = t["value"]
DONE_HOMES = {h for h in {f["home"] for f in facts.values()}
              if h and sum(1 for k, f in facts.items() if f["home"] == h and k in picks) >= 0.6 * sum(1 for f in facts.values() if f["home"] == h)}
def eff(k):
    base = dict(pre["units"].get(k) or {})
    runs = [{"idx": r["idx"], "level": r["level"], "model": r["model"]} for r in models[k]["runs"]]
    return TG.effective(runs, picks.get(k, {}), base)
reviewed = {k for k in facts if k in picks or facts[k]["home"] in DONE_HOMES}
