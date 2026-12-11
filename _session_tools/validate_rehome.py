"""Static checks after the rehome pass: campaign_script + descr_strat + AI db labels. usage: python validate_rehome.py"""
import os, re, json
import numpy as np
from PIL import Image
MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(MOD, "data"); C = os.path.join(D, "world", "maps", "campaign", "imperial_campaign"); B = os.path.join(D, "world", "maps", "base")
cs = open(os.path.join(C, "campaign_script.txt"), "rb").read().decode("latin-1").replace("\r", "")
st = open(os.path.join(C, "descr_strat.txt"), "rb").read().decode("latin-1").replace("\r", "")
edu = open(os.path.join(D, "export_descr_unit.txt"), "rb").read().decode("cp1252", "replace")
own = {}
for m in re.finditer(r"(?ms)^type\s+(.+?)\s*\n(.*?)(?=^type\s|\Z)", edu):
    o = re.search(r"(?m)^ownership\s+(.*)", m.group(2)); own[m.group(1).strip()] = {x.strip() for x in o.group(1).split(",")} if o else set()
ai = open(os.path.join(D, "descr_campaign_ai_db_ex.xml"), encoding="latin-1").read()
labels = set(re.findall(r'\n\t<faction_ai_label name="([^"]+)"', ai))
setts = set()
for l in open(os.path.join(B, "descr_regions.txt"), encoding="latin-1"):
    pass
T = json.load(open(os.path.join(MOD, "_session_tools", "province_terrain.json"))); setts = {v["settlement"] for v in T.values()}
reg = np.array(Image.open(os.path.join(B, "map_regions.tga")).convert("RGB")); TH = reg.shape[0]
gro = np.array(Image.open(os.path.join(B, "map_ground_types.tga")).convert("RGB"))[1::2, 1::2][:TH]
bad = np.zeros(reg.shape[:2], bool)
for c in [(196, 128, 128), (98, 65, 65), (0, 64, 0), (64, 64, 64), (64, 0, 0), (196, 0, 0), (128, 0, 0)]:
    bad |= (gro == np.array(c)).all(-1)
bad |= (reg == np.array((41, 140, 233))).all(-1)
issues = []
code = "\n".join(l.split(";")[0] for l in cs.split("\n"))
# spawn_army blocks
for m in re.finditer(r"spawn_army\s*\n\s*faction (\w+)\s*\n\s*character\s+([^\n]*?)x (\d+), y (\d+)[^\n]*\n((?:\s*traits[^\n]*\n)?)((?:\s*unit[^\n]*\n)*)", code):
    f, x, y = m.group(1), int(m.group(3)), int(m.group(4))
    r = TH - 1 - y
    if bad[r, x]:
        issues.append(f"script spawn on bad tile {f} ({x},{y})")
    for u in re.findall(r"unit\s+(.+?)\s+exp", m.group(6)):
        u = u.strip()
        if u not in own:
            issues.append(f"script unknown unit {u}")
        elif f not in own[u]:
            issues.append(f"script {f} cannot own {u}")
for lab in re.findall(r"link_faction_ai \w+ (\w+)", code):
    if lab not in labels:
        issues.append(f"unknown ai label {lab}")
for s in re.findall(r"I_SettlementOwner (\S+) =", code) + re.findall(r"create_unit (\S+?),", code):
    if s not in setts:
        issues.append(f"unknown settlement {s}")
seg = "\n".join(l.split(";")[0] for l in cs[cs.index("rehome 2026-11-13) every faction"):].split("\n"))
for a, b in [("monitor_event", "end_monitor"), (r"\bif\b", r"\bend_if\b"), ("spawn_army", r"\bend\b(?!_)")]:
    na, nb = len(re.findall(r"(?m)^\s*" + a, seg)), len(re.findall(r"(?m)^\s*" + b, seg))
    if na != nb:
        issues.append(f"unbalanced {a}/{b}: {na}/{nb}")
# descr_strat
fac = None; pos = {}; seen_char = {}
for l in st.split("\n"):
    m = re.match(r"faction\s+(\w+),", l)
    if m:
        fac = m.group(1); continue
    if l.startswith("faction_standings"):
        fac = None
    if not fac:
        continue
    m = re.match(r"character\s+(.*?)x (\d+), y (\d+)", l)
    if m:
        seen_char[fac] = True
        x, y = int(m.group(2)), int(m.group(3))
        if (x, y) in pos:
            issues.append(f"strat: two characters on ({x},{y}): {pos[(x, y)]} / {fac}")
        pos[(x, y)] = fac
        if bad[TH - 1 - y, x]:
            issues.append(f"strat: {fac} char on bad tile ({x},{y})")
    if re.match(r"settlement", l) and seen_char.get(fac):
        issues.append(f"strat: {fac} settlement after a character")
    m = re.match(r"unit\s+(.+?)\s+exp", l)
    if m:
        u = m.group(1).strip()
        if u not in own or (fac not in own[u] and not (fac == "slave")):
            issues.append(f"strat: {fac} cannot own {u}")
    if l.strip() == "dead_until_resurrected" and fac in ("hell", "adunaim", "svart", "yrch", "uruks", "tanarukk", "dominion", "europa", "imperium"):
        issues.append(f"strat: {fac} still dead_until_resurrected")
m = re.findall(r"(?m)^ai_label\s+(\S+)", st)
for lab in m:
    if lab not in labels:
        issues.append(f"strat ai_label {lab} unknown")
for f in ["hell", "adunaim", "svart", "yrch", "uruks", "tanarukk", "dominion", "europa", "imperium", "goblins", "harad", "alpenluin", "undead"]:
    sec = re.search(r"(?ms)^faction\s+" + f + r",.*?(?=^faction\s|^faction_standings)", st).group(0)
    n_s = len(re.findall(r"(?m)^\s*region ", sec)); lead = "leader" in sec; heir = ", heir" in sec
    print(f"{f:10} settlements {n_s:3}  leader {lead}  heir {heir}")
print(f"{len(issues)} issues"); print("\n".join(sorted(set(issues))[:60]))
