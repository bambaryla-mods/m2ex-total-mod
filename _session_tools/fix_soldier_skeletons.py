"""The EDU soldier line is the unit's SKELETON source (armour_ug_models are only looks). The viewer's 'same / remove
model' marks (unitlib samefix, applied twice on 2026-12-02) moved the soldier line to the new first look, which
sometimes has another skeleton (archers onto a spear model, lancers without their sword) -> "Missing skeleton for
secondary weapon" or wrong animations. For every unit whose soldier model differs from BEFORE (the pre-marks EDU), and
whose skeleton pair (primary, secondary) changed, the soldier line goes back to the old model; if that model's modeldb
entry is gone, to any live model with the old skeleton pair.
usage: python fix_soldier_skeletons.py [--apply]     backup: _backup_soldier_skeletons_2026-12-02
"""
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "unit_models"))
from modeldb import parse  # noqa: E402

EDU = os.path.join(SS, "data", "export_descr_unit.txt")
BEFORE = os.path.join(SS, "_backup_same_2026-12-02_111708", "export_descr_unit.txt")      # first marks run today
BEFORE_MDB = os.path.join(SS, "_backup_same_2026-12-02_111708", "battle_models.modeldb")
MDB = os.path.join(SS, "data", "unit_models", "battle_models.modeldb")
BK = os.path.join(SS, "_backup_soldier_skeletons_2026-12-02")
# kept on purpose: today's deliberate skeletons, and units whose new skeleton fits their weapons as well or better
KEEP = {"Citadel Guard Archers", "Adunaim Armsmen", "me_the_red_shields_of_erkenbrand", "Corsair Archers",
        "me_galadhrim_swordsmen", "me_black_pit_berserkers", "me_heavy_falathrim_spears", "me_druedain_hunters"}
SOLD = re.compile(r"(?m)^(soldier[ \t]+)([^,\s]+)")


def rd(p):
    return open(p, "rb").read().decode("latin-1")


def soldiers(t):
    out = {}
    for m in re.finditer(r"(?ms)^type[ \t]+([^\r\n]+?)[ \t]*\r?\n(.*?)(?=^type[ \t]|\Z)", t):
        s = SOLD.search(m.group(2))
        if s:
            out[m.group(1).strip()] = s.group(2)
    return out


def skels(mdb_text):
    return {e["name"].lower(): (e["mounts"][0]["pskel"].lower(), (e["mounts"][0]["sskel"] or "").lower())
            for e in parse(mdb_text)[2] if e["mounts"]}


def main(apply):
    now_t = rd(EDU)
    old, now = soldiers(rd(BEFORE)), soldiers(now_t)
    live = skels(rd(MDB))
    oldsk = skels(rd(BEFORE_MDB)) if os.path.exists(BEFORE_MDB) else {}
    fixes = {}
    for t, m in now.items():
        o = old.get(t)
        if not o or o.lower() == m.lower() or t in KEEP:
            continue
        want = live.get(o.lower()) or oldsk.get(o.lower())
        if want is None or live.get(m.lower()) == want:
            continue
        if o.lower() in live:
            fixes[t] = (m, o, want)
        else:
            sub = next((n for n, s in sorted(live.items()) if s == want), None)
            fixes[t] = (m, sub, want)
    for t, (m, n, want) in fixes.items():
        print(f"  {t}: soldier {m} {live.get(m.lower())} -> {n} {want}")
    print(f"{len(fixes)} units")
    if not apply:
        print("dry run")
        return
    os.makedirs(BK, exist_ok=True)
    if not os.path.exists(os.path.join(BK, "export_descr_unit.txt")):
        shutil.copy2(EDU, os.path.join(BK, "export_descr_unit.txt"))
    for t, (m, n, want) in fixes.items():
        assert n, f"{t}: no live model with skeleton {want}"
        mm = re.search(r"(?ms)^type[ \t]+" + re.escape(t) + r"[ \t]*\r?\n.*?(?=^type[ \t]|\Z)", now_t)
        b = SOLD.sub(lambda x: x.group(1) + n, mm.group(0), count=1)
        now_t = now_t[:mm.start()] + b + now_t[mm.end():]
    tmp = EDU + ".tmp"
    open(tmp, "wb").write(now_t.encode("latin-1"))
    os.replace(tmp, EDU)
    print("written; backup in", BK)


if __name__ == "__main__":
    main("--apply" in sys.argv)
