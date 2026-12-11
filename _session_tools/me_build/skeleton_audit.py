"""ME plan 1, Task 1.2: which planned DaC units use skeletons or mounts SS6.3 doesn't have.
usage: python skeleton_audit.py   -> docs/ME_SKELETON_REPORT.md (read-only)"""
import os, re, sys, json, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dac_import as di
import medm_import as mi

SS = os.path.abspath(os.path.join(HERE, "..", ".."))
PLAN = os.path.join(HERE, "roster_plan.json")
OUT = os.path.join(SS, "docs", "ME_SKELETON_REPORT.md")


def mounts_of(mod_data):
    t = open(os.path.join(mod_data, "descr_mount.txt"), encoding="latin-1").read()
    return {m.strip().lower() for m in re.findall(r"(?m)^type\s+([^\r\n;]+)", t)}


def planned_types(P):
    out = {}
    for fac, f in P["factions"].items():
        for k in ("replace", "top_upgrade", "new"):
            for e in f[k]:
                out.setdefault(e["dac_type"], set()).add(fac)
    return out


def audit():
    P = json.load(open(PLAN, encoding="utf-8"))
    have_skel = di.ss_skeletons()
    have_mount = mounts_of(os.path.join(SS, "data"))
    miss_skel, miss_mount = collections.defaultdict(list), collections.defaultdict(list)
    for t, facs in sorted(planned_types(P).items()):
        u = di.dac_unit(t)
        for s in u["skeletons"]:
            if s.lower() not in have_skel and s not in mi.SKEL_MAP:
                miss_skel[s].append(f"{t} ({', '.join(sorted(facs))})")
        if u["mount"] and u["mount"].lower() not in have_mount:
            miss_mount[u["mount"]].append(f"{t} ({', '.join(sorted(facs))})")
    return miss_skel, miss_mount


def main():
    ms, mm = audit()
    L = ["# DaC skeleton and mount audit (ME plan 1, Task 1.2)", "",
         "Planned DaC units whose skeleton (animations) or mount type SS6.3 does not have. Each needs DaC's animation pack / "
         "descr_mount entry merged into SS6.3, or the units dropped.", ""]
    L += [f"## Missing skeletons ({len(ms)})", ""] + [f"- **{s}**: " + "; ".join(us) for s, us in sorted(ms.items())] + [""]
    L += [f"## Missing mount types ({len(mm)})", ""] + [f"- **{m}**: " + "; ".join(us) for m, us in sorted(mm.items())] + [""]
    open(OUT, "w", encoding="utf-8").write("\n".join(L))
    print("missing skeletons", len(ms), "units", sum(map(len, ms.values())), "| missing mounts", len(mm), "units", sum(map(len, mm.values())))


if __name__ == "__main__":
    main()
