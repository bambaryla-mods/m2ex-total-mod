"""Copies ws_stage (world_build -> world_regions -> world_text) over the live map and campaign files.
usage: python install.py            (refuses when the live files are neither the frozen old ones nor an earlier install)
       python install.py --restore  (puts the frozen old map back; the generated script data must then be regenerated)"""
import os, sys, hashlib, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(os.path.join(HERE, "..", "..", ".."))
ST = os.path.join(HERE, "ws_stage"); B = "data/world/maps/base/"; C = "data/world/maps/campaign/imperial_campaign/"; T = "data/text/imperial_campaign_regions_and_settlement_names.txt"
h = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest(); rec = os.path.join(ST, "installed.json")
if not os.path.exists(ST + "/old_names.txt"):
    shutil.copy2(T, ST + "/old_names.txt")
new = {B + f: f"{ST}/base/{f}" for f in os.listdir(ST + "/base")}; new |= {C + f: f"{ST}/camp/{f}" for f in os.listdir(ST + "/camp")}; new[T] = ST + "/names.txt"
old = lambda p: ST + "/old_names.txt" if p == T else (ST + "/old_base/" if p.startswith(B) else ST + "/old_camp/") + os.path.basename(p)
last = json.load(open(rec)) if os.path.exists(rec) else {}
if "--restore" in sys.argv:
    for p in new: shutil.copy2(old(p), p)
    os.path.exists(rec) and os.remove(rec)
else:
    bad = [p for p in new if h(p) not in (h(old(p)), last.get(p)) and "--force" not in sys.argv]
    assert not bad, f"changed since the freeze: {bad}  (--force to overwrite)"
    for p, s in new.items(): shutil.copy2(s, p)
    json.dump({p: h(p) for p in new}, open(rec, "w"), indent=1)
if os.path.exists(B + "map.rwm"): os.remove(B + "map.rwm")
print("restored" if "--restore" in sys.argv else "installed", len(new), "files")
