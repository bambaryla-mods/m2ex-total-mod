"""Check castle_data.nut's sites against docs/castle_sites_preview/sites.json (2026-11-27; region capitals 2026-12-14).
usage: python -I check_castle_data.py      -> prints OK or the first failure (exit 1)
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(HERE)
SS = os.path.join(MOD, "script", "ss63")
nut = open(os.path.join(SS, "castle_data.nut"), encoding="utf-8").read()
sites = json.load(open(os.path.join(MOD, "docs", "castle_sites_preview", "sites.json")))
caps = set(re.findall(r'capital = "([^"]+)"', open(os.path.join(SS, "realm_data.nut"), encoding="utf-8").read()))

rows = {}   # province -> [x, y] or None
for m in re.finditer(r'^\s*"([^"]+)" : \{(.*)\}\s*$', nut, re.M):
    s = re.search(r"site = (null|\[(\d+), (\d+)\])", m.group(2))
    if not s:
        print("FAIL", m.group(1), "has no site field")
        sys.exit(1)
    rows[m.group(1)] = None if s.group(1) == "null" else [int(s.group(2)), int(s.group(3))]


def fail(msg):
    print("FAIL", msg)
    sys.exit(1)


# a legion headquarters stands in its region's capital province: every capital must have been searched for a site
if len(caps) < 200 or caps - set(sites):
    fail(f"{len(caps)} capitals, {len(caps - set(sites))} without a sites.json row")
if "nation = " in nut:
    fail("the nation field is still written")
for p in rows:
    want = sites.get(p, {}).get("site")
    if rows[p] != want:
        fail(f"{p} site {rows[p]} != {want}")
print("OK", len(rows), "provinces,", sum(1 for s in rows.values() if s), "sites,",
      sum(1 for p in caps if rows.get(p) is None), "capitals without one (ring search)")
