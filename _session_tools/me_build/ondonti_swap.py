"""ME plan 1, Task 2.3: replace the Ondonti roster with DaC's Gundabad orcs, in one step.
usage: python ondonti_swap.py [--dry]        backup: data/_backup_me_ondonti_2026-11-24
1. snapshot the old Ondonti stats (median per role|tier) -> ondonti_snapshot.json (me_stats STRENGTH['ondonti'] reads it)
2. import the planned Gundabad units (build_new_units --factions ondonti)
3. the strongest new warg-cavalry unit becomes the Ondonti general unit (their only one, Angmar Bodyguards, is human)
4. every Ondonti-context reference to an old unit (start armies, scripted spawns, start-garrison overrides) -> the new
   unit of the same role and nearest strength; mercenary lines and recruit lines of Ondonti-only units removed
5. Ondonti-only types deleted; shared units (Snow Trolls, Angmar Bodyguards, the three merc units) lose 'ondonti'."""
import os, re, sys, json, shutil, statistics
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import me_stats as ms
import build_new_units as bn
import remap_refs as rr

SS = os.path.abspath(os.path.join(HERE, "..", ".."))
SD = os.path.join(SS, "data")
SNAP = os.path.join(HERE, "ondonti_snapshot.json")
BACKUP = os.path.join(SD, "_backup_me_ondonti_2026-11-24")
FAC = "ondonti"
rd = rr.rd


def old_types(edu):
    """(Ondonti-only types, shared types) among Ondonti's own units (generic everyone-units excluded)."""
    only, shared = [], []
    for t, b in rr.edu_blocks(edu).items():
        own = [x.strip() for x in (re.search(r"(?m)^ownership[ \t]+([^;\r\n]*)", b) or [0, ""])[1].split(",") if x.strip()]
        if FAC in own and len(own) <= 6 and not t.startswith("me_"):
            (only if own == [FAC] else shared).append(t)
    return only, shared


def snapshot():
    groups = {}
    for t, u in ms.ss_units().items():
        if FAC in u["own"]:
            groups.setdefault(f"{u['role']}|{u['tier'][FAC]}", []).append(u)
    snap = {k: dict({key: round(statistics.median(u["stats"][key] for u in us)) for key in ms.KEYS},
                    men=round(statistics.median(u["men"] for u in us)), cost=round(statistics.median(u["cost"] for u in us)))
            for k, us in groups.items()}
    json.dump(snap, open(SNAP, "w", encoding="utf-8"), indent=1)
    return snap


def live_index():
    from me_roster_tables import units
    from me_roster_proposal import role
    from ep_common import edu_stats, _edu_cache
    _edu_cache.clear()                                   # the EDU just changed (new units imported)
    st = edu_stats()
    return {u["type"]: {"own": u["own"], "role": role(u), "cat": u["cat"], "recruit": u["recruit"],
                        "score": ms.score(st[u["type"]]) if u["type"] in st else 0} for u in units(SS)}


def apply(dry):
    edu0 = rd(rr.FILES["edu"])
    only, shared = old_types(edu0)
    print("old Ondonti units:", len(only), "own,", len(shared), "shared")
    if not only and not shared:
        print("already swapped"); return
    if dry:
        return
    os.makedirs(BACKUP, exist_ok=True)
    for p in list(rr.FILES.values()):
        dst = os.path.join(BACKUP, os.path.basename(p))
        if not os.path.exists(dst):
            shutil.copy2(p, dst)
    # 1-2
    if not os.path.exists(SNAP):
        snapshot()
    bn.apply(FAC, False)
    # 3 general unit
    edu = rd(rr.FILES["edu"])
    blocks = rr.edu_blocks(edu)
    idx = live_index()
    new = [t for t, u in idx.items() if t.startswith("me_") and u["own"][:1] == [FAC]]
    cav = [t for t in new if idx[t]["cat"] == "cavalry"] or new
    riders = [t for t in cav if "warg" in t] or cav          # a warg-rider unit, not a wolf pack
    gen = max(riders, key=lambda t: (idx[t]["score"], t))
    old_generals = [t for t, ob in rr.edu_blocks(edu0).items()
                    if t in set(only) | set(shared) and "general_unit" in (re.search(r"(?m)^attributes[ \t]+([^;\r\n]*)", ob) or [0, ""])[1]]
    b = blocks[gen]
    if "general_unit" not in b:
        nb = re.sub(r"(?m)^(attributes[ \t]+)([^\r\n]*)", lambda m: m.group(1) + m.group(2).rstrip() + ", general_unit", b, count=1)
        edu = edu.replace(b, nb, 1)
    # 4 references in Ondonti contexts
    gone = set(only) | set(shared)
    rr._c["u"] = idx                                    # remap_for picks among the NEW Ondonti units
    table = {}

    def rep(name):
        if name not in table:                            # a general's bodyguard goes to the new general unit
            table[name] = gen if name in old_generals else rr.remap_for(FAC, name, exclude=gone | {t for t in idx if not t.startswith("me_")})
        return table[name]
    for key, head in (("strat", rr.STRAT_HEAD), ("script", rr.SCRIPT_HEAD)):
        t = rd(rr.FILES[key])
        owners = rr._owners_by_line(t, head)
        t = rr.rename_unit_lines(t, lambda name, i: (rep(name) or rr.REMOVE) if owners[i] == FAC and name in gone else None)
        open(rr.FILES[key], "w", encoding="latin-1", newline="").write(t)
    so = rr._settlement_owners(rd(rr.FILES["strat"]))
    ov = json.load(open(rr.FILES["overrides"], encoding="utf-8"))
    for label, v in ov.items():
        if so.get(label) == FAC:
            fix = lambda n: rep(n) if n in gone else n
            ov[label] = [x for x in (fix(n) for n in v) if x] if isinstance(v, list) else fix(v)
    json.dump(ov, open(rr.FILES["overrides"], "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    t = rd(rr.FILES["mercs"])
    t = "\n".join(l for l in t.split("\n") if not (rr.UNIT_LINE.match(l) and rr.UNIT_LINE.match(l).group(2).strip() in only))
    open(rr.FILES["mercs"], "w", encoding="latin-1", newline="").write(t)
    # 5 EDU + EDB
    blocks = rr.edu_blocks(edu)
    for typ in only:
        edu = edu.replace(blocks[typ], "", 1)
    for typ in shared:
        edu = edu.replace(blocks[typ], rr.drop_owner(blocks[typ], FAC), 1)
    open(rr.FILES["edu"], "w", encoding="latin-1", newline="").write(edu)
    out = []
    for l in rd(rr.FILES["edb"]).split("\n"):
        m = re.match(r'\s*recruit_pool\s+"([^"]+)"', l)
        if m and m.group(1) in only:
            continue
        if m and m.group(1) in shared:
            l = re.sub(rf"(factions\s*\{{[^}}]*?)\b{FAC},\s*", r"\1", l)
            if re.search(r"factions\s*\{\s*\}", l):
                continue
        out.append(l)
    open(rr.FILES["edb"], "w", encoding="latin-1", newline="").write("\n".join(out))
    json.dump({"general_unit": gen, "remap": table}, open(os.path.join(BACKUP, "swap_result.json"), "w"), indent=1)
    print("general unit:", gen, "| remaps:", table)


if __name__ == "__main__":
    apply("--dry" in sys.argv)
