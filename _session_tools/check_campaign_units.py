"""offline new-campaign check: every unit named by descr_strat, campaign_script, descr_mercenaries, descr_rebel_factions and
the EDB exists in the EDU; descr_strat units are owned by the army's faction (or slave/all/merc rules)"""
import os, re, sys
SS = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3"
D = os.path.join(SS, "data")
C = os.path.join(D, "world", "maps", "campaign", "imperial_campaign")
rd = lambda p: open(p, encoding="latin-1").read()
edu = rd(os.path.join(D, "export_descr_unit.txt"))
own = {}
for m in re.finditer(r"(?ms)^type[ \t]+([^\r\n]+?)[ \t]*\r?\n(.*?)(?=^type[ \t]|\Z)", edu):
    o = re.search(r"(?m)^ownership[ \t]+([^\r\n;]*)", m.group(2))
    a = re.search(r"(?m)^attributes[ \t]+([^\r\n;]*)", m.group(2))
    own[m.group(1).strip()] = ({x.strip() for x in o.group(1).split(",")} if o else set(), a.group(1) if a else "")
low = {k.lower(): k for k in own}
bad = []
# descr_strat
fac = None
n = 0
for line in rd(os.path.join(C, "descr_strat.txt")).splitlines():
    s = line.split(";")[0]
    m = re.match(r"\s*faction\s+(\w+)\s*,", s)
    if m:
        fac = m.group(1)
    m = re.match(r"\s*unit\s+(.+?)\s+exp\s+\d", s)
    if m:
        n += 1
        u = m.group(1).strip()
        if u not in own:
            bad.append(("strat missing" + (" (case)" if u.lower() in low else ""), fac, u))
        elif fac not in own[u][0] and "all" not in own[u][0]:
            bad.append(("strat not owned", fac, u, sorted(own[u][0])[:4]))
print("descr_strat units", n)
# campaign_script
n = 0
cs = rd(os.path.join(C, "campaign_script.txt"))
for m in re.finditer(r"(?m)^[ \t]*(?:unit[ \t]+(.+?)[ \t]+exp[ \t]+\d|create_unit[ \t]+\S+[ \t]+(.+?)[ \t]+num[ \t])", cs):
    u = (m.group(1) or m.group(2)).strip(); n += 1
    if u not in own:
        bad.append(("script missing", u))
for m in re.finditer(r"(?m)^[ \t]*(?:add_unit|spawn_army)\b[^\r\n]*", cs):
    pass
print("campaign_script units", n)
# mercs / rebels
n = 0
for m in re.finditer(r"(?m)^[ \t]*unit[ \t]+(.+?),?[ \t]+exp[ \t]", rd(os.path.join(C, "descr_mercenaries.txt"))):
    n += 1
    if m.group(1).strip() not in own:
        bad.append(("merc missing", m.group(1)))
print("merc lines", n)
n = 0
for m in re.finditer(r"(?m)^[ \t]*unit[ \t]+([^\r\n;]+?)[ \t]*(?:;.*)?$", rd(os.path.join(D, "descr_rebel_factions.txt"))):
    n += 1
    if m.group(1).strip() not in own:
        bad.append(("rebel missing", m.group(1)))
print("rebel lines", n)
n = 0
for m in re.finditer(r'recruit_pool[ \t]+"([^"]+)"', rd(os.path.join(D, "export_descr_buildings.txt"))):
    n += 1
    if m.group(1) not in own:
        bad.append(("EDB missing", m.group(1)))
print("EDB lines", n)
from collections import Counter
c = Counter(b[0] for b in bad)
print("problems:", dict(c))
seen = set(); bad = [tuple(str(x) for x in b) for b in bad]
for b in bad:
    if b not in seen:
        seen.add(b); print("  ", b)
    if len(seen) > 40: break
