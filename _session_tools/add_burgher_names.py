"""Adds the burgher regional name pools (burgher_name_pools.py) to data/text/names.txt and writes
_session_tools/burgher_keys.json {pool: {first: [keys], last: [keys]}} for gen_cw_name_pools.py."""
import os, sys, json, shutil, unicodedata
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "_session_tools"))
from burgher_name_pools import POOLS

def fold(s):
    s = s.replace("ł", "l").replace("Ł", "L").replace("đ", "d").replace("Đ", "D").replace("'", "")
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))

p = os.path.join(ROOT, "data", "text", "names.txt")
lines = open(p, encoding="utf-16", newline="").read().split("\r\n")
keys = {}
for l in lines:
    if l.startswith("{") and "}" in l:
        k, v = l[1:].split("}", 1); keys[k] = v
bk = os.path.join(ROOT, "data", "_backup_realms_2026-11-10", "names_before_burgher_pools.txt")
if not os.path.exists(bk):
    shutil.copy(p, bk)
add, out = [], {}
for pool, (fs, ls) in POOLS.items():
    if pool == "polish":
        continue  # burghers in Polonia use the lineage "polish" pool
    out[pool] = {"first": [], "last": []}
    for kind, lst in (("first", fs), ("last", ls)):
        for n in lst:
            disp = n.replace("_", " ")
            k = fold(n)
            if k in keys and keys[k] != disp:
                k = "BG_" + k
            if k not in keys:
                keys[k] = disp; add.append("{%s}%s" % (k, disp))
            out[pool][kind].append(k)
if lines[-1] == "": lines = lines[:-1] + add + [""]
else: lines += add
open(p, "w", encoding="utf-16", newline="").write("\r\n".join(lines))
json.dump(out, open(os.path.join(ROOT, "_session_tools", "burgher_keys.json"), "w"), indent=0)
print(len(add), "names.txt entries added")
