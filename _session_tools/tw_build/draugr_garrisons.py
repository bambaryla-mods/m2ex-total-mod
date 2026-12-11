"""Draugr hold the undead's cold and mountain lands at the start (user 2026-11-27: "draugr should be the default for
mountain/cold regions in the starting garrisons").
For every settlement the undead own in descr_strat, the province is measured on the map:
  mountain = share of mountain ground (low + high mountains) inside the province,
  cold     = share of permafrost (unused2) or alpine climate inside the province.
A province with mountain >= MOUNTAIN_MIN or cold >= COLD_MIN gets the Draugr kit in start_garrison_overrides.json, sized
like rehome_garrisons.undead_garrison (settlement level + 1). Deserts keep their Tomb Kings (DESERT rule first, as in
rehome_garrisons.undead_kind). Then gen_start_garrisons.py regenerates start_garrison_data.nut.
usage: python draugr_garrisons.py [--apply]      backup: data/_backup_tw_phase3_2026-11-27/draugr_garrisons/"""
import os, re, sys, json, shutil, subprocess
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
MOD = os.path.dirname(TOOLS)
BASE = os.path.join(MOD, "data", "world", "maps", "base")
STRAT = os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign", "descr_strat.txt")
OVR = os.path.join(TOOLS, "start_garrison_overrides.json")
BK = os.path.join(MOD, "data", "_backup_tw_phase3_2026-11-27", "draugr_garrisons")
MOUNTAIN_MIN = 0.30
COLD_MIN = 0.30
KIT = ["tw_draugr_spearmen", "tw_draugr", "tw_draugr_archers", "tw_draugr", "tw_draugr_spearmen", "tw_draugr_archers",
       "tw_draugr", "tw_draugr_spearmen", "tw_draugr_archers"]


def measures():
    """province -> {settlement, mountain, cold}."""
    reg = np.array(Image.open(os.path.join(BASE, "map_regions.tga")).convert("RGB"))
    TH, TW = reg.shape[:2]
    gro = np.array(Image.open(os.path.join(BASE, "map_ground_types.tga")).convert("RGB"))[1::2, 1::2][:TH, :TW]
    cli = np.array(Image.open(os.path.join(BASE, "map_climates.tga")).convert("RGB"))[1::2, 1::2][:TH, :TW]
    eq = lambda a, c: (a == np.array(c, dtype=a.dtype)).all(-1)
    mountain = eq(gro, (98, 65, 65)) | eq(gro, (196, 128, 128))          # low + high mountains (black = wilderness)
    cold = eq(cli, (255, 242, 0)) | eq(cli, (57, 181, 74))
    T = json.load(open(os.path.join(TOOLS, "province_terrain.json")))
    col = {}
    cur = None
    for l in open(os.path.join(BASE, "descr_regions.txt"), encoding="latin-1"):
        s = l.rstrip("\r\n")
        if not s.strip() or s.lstrip().startswith(";"):
            continue
        if not s[0].isspace():
            cur = [s.strip()]; continue
        if cur is None:
            continue
        cur.append(s.strip().split(";")[0].strip())
        body = [x for x in cur[1:] if not x.startswith("legion")]
        if len(body) == 4 and re.fullmatch(r"\d+\s+\d+\s+\d+", body[3]):
            col[cur[0]] = (tuple(map(int, body[3].split())), body[0])
    out = {}
    for p, (c, sett) in col.items():
        mask = eq(reg, c)
        if mask.any():
            out[p] = dict(settlement=sett, mountain=round(float(mountain[mask].mean()), 3), cold=round(float(cold[mask].mean()), 3),
                          desert=T.get(p, {}).get("desert", 0.0), realm=T.get(p, {}).get("realm", ""))
    return out


def undead_settlements():
    level, owner, fac, lvl = {}, {}, None, None
    for l in open(STRAT, encoding="latin-1"):
        m = re.match(r"faction\s+(\w+),", l)
        if m:
            fac = m.group(1)
        m = re.match(r"\s*level\s+(\w+)", l)
        if m:
            lvl = m.group(1)
        m = re.match(r"\s+region\s+(\S+_Province)", l)
        if m:
            level[m.group(1)] = lvl; owner[m.group(1)] = fac
    return {p: level[p] for p, f in owner.items() if f == "undead"}


def plan():
    import rehome_garrisons as rg
    M = measures()
    ovr = json.load(open(OVR, encoding="utf-8"))
    changes = []
    for prov, lvl in sorted(undead_settlements().items()):
        m = M.get(prov)
        if m is None:
            continue
        desert = m["realm"] in rg.DESERT_REALMS or m["desert"] >= 0.15
        if desert or (m["mountain"] < MOUNTAIN_MIN and m["cold"] < COLD_MIN):
            continue
        n = rg.SIZE.get(lvl, 3) + 1
        new = KIT[:n]
        if ovr.get(m["settlement"]) != new:
            changes.append((m["settlement"], prov, m["mountain"], m["cold"], ovr.get(m["settlement"]), new))
            ovr[m["settlement"]] = new
    return ovr, changes


def main():
    ovr, changes = plan()
    for sett, prov, mo, co, old, new in changes:
        print(f"  {sett:18} mountain {mo:.2f} cold {co:.2f}: {old} -> {len(new)} Draugr")
    print(f"{len(changes)} undead start garrisons become Draugr", "" if "--apply" in sys.argv else "(dry)")
    if "--apply" in sys.argv and changes:
        os.makedirs(BK, exist_ok=True)
        if not os.path.exists(os.path.join(BK, "start_garrison_overrides.json")):
            shutil.copy2(OVR, BK)
            shutil.copy2(os.path.join(MOD, "script", "ss63", "start_garrison_data.nut"), BK)
        json.dump(ovr, open(OVR, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        subprocess.run([sys.executable, os.path.join(TOOLS, "gen_start_garrisons.py")], check=True, cwd=TOOLS)


if __name__ == "__main__":
    main()
