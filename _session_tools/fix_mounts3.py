"""Looks whose modeldb mount is the wrong weapon family (2026-12-02, viewer marks): Bows of Rath carry a bow + quiver
but were on MTW2_Mace; the Teraig halberd/sword looks (goblins) were on slinger skeletons. Each gets the mount of
its unit's first look (same weapon). usage: python fix_mounts3.py [--apply]   backup: _backup_mounts3_2026-12-02"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "unit_models"))
from modeldb import parse, emit  # noqa: E402

MDB = os.path.join(SS, "data", "unit_models", "battle_models.modeldb")
BK = os.path.join(SS, "_backup_mounts3_2026-12-02")
FIX = {"me_bows_rath": "me_morannen_archer_upg0", "me_bows_rath_upg": "me_morannen_archer_upg0",
       "me_teraig_halberd": "me_moria_halberd0", "me_teraig_halberd_upg1": "me_moria_halberd0",
       "me_teraig_halberd_upg2": "me_moria_halberd0",
       "me_teraig_sword": "me_moria_orcs_upg2", "me_teraig_sword_upg1": "me_moria_orcs_upg2",
       "me_teraig_sword_upg2": "me_moria_orcs_upg2"}


def main(apply):
    t = open(MDB, "rb").read().decode("latin-1")
    count, _c, entries = parse(t)
    E = {e["name"].lower(): e for e in entries}
    touched = set()
    for n, src in FIX.items():
        e, s = E[n], E[src]
        old = [(m["pskel"], m["sskel"]) for m in e["mounts"]]
        e["mounts"] = [dict(m, pri=list(m["pri"]), sec=list(m["sec"])) for m in s["mounts"]]
        print(f"{n}: {old} -> {[(m['pskel'], m['sskel']) for m in e['mounts']]}")
        touched.add(n)
    parts, pos = [], 0
    for e in sorted((x for x in entries if x["name"].lower() in touched), key=lambda x: x["span"][0]):
        parts += [t[pos:e["span"][0]], emit(e).rstrip("\r\n") + " "]
        pos = e["span"][1]
    body = "".join(parts) + t[pos:]
    c2, _, E2 = parse(body)
    assert c2 == count and len(E2) == len(entries)
    if not apply:
        print("dry run")
        return
    os.makedirs(BK, exist_ok=True)
    if not os.path.exists(os.path.join(BK, "battle_models.modeldb")):
        shutil.copy2(MDB, os.path.join(BK, "battle_models.modeldb"))
    open(MDB + ".tmp", "wb").write(body.encode("latin-1"))
    os.replace(MDB + ".tmp", MDB)
    print("written; backup in", BK)


if __name__ == "__main__":
    main("--apply" in sys.argv)
