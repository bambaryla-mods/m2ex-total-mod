"""Check castle_data.nut's nation/site fields against docs/castle_sites_preview/sites.json (2026-11-27).
usage: python -I check_castle_data.py      -> prints OK or the first failure (exit 1)
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(HERE)
nut = open(os.path.join(MOD, "script", "ss63", "castle_data.nut"), encoding="utf-8").read()
sites = json.load(open(os.path.join(MOD, "docs", "castle_sites_preview", "sites.json")))

rows = {}
for m in re.finditer(r'^\s*"([^"]+)" : \{(.*)\}\s*$', nut, re.M):
    body = m.group(2)
    n = re.search(r"nation = (true|false)", body)
    s = re.search(r"site = (null|\[(\d+), (\d+)\])", body)
    rows[m.group(1)] = (n.group(1) if n else None, None if not s or s.group(1) == "null" else [int(s.group(2)), int(s.group(3))],
                        bool(s))


def fail(msg):
    print("FAIL", msg)
    sys.exit(1)


def row(p):
    if p not in rows:
        fail(f"{p} missing")
    return rows[p]


if row("Kassa_Province")[:2] != ("true", [885, 719]):
    fail(f"Kassa {row('Kassa_Province')}")
if row("Tbilisi_Province")[1] != [1200, 632]:
    fail(f"Tbilisi {row('Tbilisi_Province')}")
if row("London_Province")[0] != "true":
    fail(f"London {row('London_Province')}")
nat = [p for p, r in rows.items() if r[0] == "true"]
# the count follows the nations (262 on 2026-11-27, 291 with the regional batch, 256 with its recruitment removed but
# its realm restructure kept): what must hold is that the nation rows ARE the sites (2026-11-29)
if not nat or set(nat) != set(sites):
    fail(f"{len(nat)} nation rows, sites.json has {len(sites)}")
for p in nat:
    if rows[p][1] != sites[p]["site"]:
        fail(f"{p} site {rows[p][1]} != {sites[p]['site']}")
others = [p for p in rows if p not in sites]
if not others:
    fail("no non-nation province")
for p in others:
    if rows[p][0] != "false" or rows[p][1] is not None or not rows[p][2]:
        fail(f"non-nation {p} {rows[p]}")
print("OK", len(nat), "nation provinces,", len(others), "others")
