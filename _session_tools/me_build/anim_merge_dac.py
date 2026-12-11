"""ME plan 1, Task 1.2c: merge the DaC skeletons the planned units and mounts need (+ every clip they reference) into
SS6.3's compiled animation DB. Same method as anim_merge_1648.py: append clips to pack.dat/idx and skeleton blobs to
skeletons.dat/idx, fix the record counts in the .dat headers, delete aninterp.cache (the game rebuilds it).
usage: python anim_merge_dac.py [--dry] | --revert
Revert: the .dat files are cut back to their recorded sizes, the two .idx files and the header counts restored from
data/_backup_me_anim_2026-11-24 (small files only; the 250 MB pack.dat is not copied)."""
import os, re, sys, json, shutil, struct, collections
HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("..", os.path.join("..", "unit_models")):
    sys.path.insert(0, os.path.join(HERE, p))
from animdb import PackIdx, SkelIdx
import dac_import as di
import mount_import as mt
import medm_import as mi

SS = os.path.abspath(os.path.join(HERE, "..", ".."))
SSA = os.path.join(SS, "data", "animations")
DA = os.path.join(os.path.dirname(SS), di.DAC_MOD, "data", "animations")
BACKUP = os.path.join(SS, "data", "_backup_me_anim_2026-11-24")
PLAN = os.path.join(HERE, "roster_plan.json")
_c = {}


def _db(base):
    if base not in _c:
        _c[base] = (SkelIdx(os.path.join(base, "skeletons.idx")), PackIdx(os.path.join(base, "pack.idx")))
    return _c[base]


key = lambda r: r["name"].rstrip(b"\x00").decode("latin-1").lower()


def required_skeletons(P):
    """Every skeleton the planned DaC units and their (missing) mounts animate on."""
    req = set()
    for f in P["factions"].values():
        for k in ("replace", "top_upgrade", "new"):
            for e in f[k]:
                req |= di.dac_unit(e["dac_type"])["skeletons"]
    return req | mt.mount_skeletons(mt.missing_mounts(P, mt.baseline_mounts()))


def missing_in_ss(names):
    have = di.ss_skeletons()
    return sorted(n for n in names if n.lower() not in have and n not in mi.SKEL_MAP)


def merge_plan(names):
    """{skeletons: to add, already: in SS6.3, clips: new clip names, missing_clips: referenced but nowhere, bytes}."""
    ds, dp = _db(DA)
    ss, sp = _db(SSA)
    d_by = {key(r): r for r in ds.recs}
    s_names = {key(r) for r in ss.recs}
    dp_by = {r["name"].decode("latin-1").lower(): r for r in dp.recs}
    sp_names = {r["name"].decode("latin-1").lower() for r in sp.recs}
    add, already, refs = [], [], collections.OrderedDict()
    dat = open(os.path.join(DA, "skeletons.dat"), "rb")
    for n in names:
        if n.lower() in s_names:
            already.append(n)
            continue
        r = d_by[n.lower()]                                  # KeyError: DaC doesn't have it either
        dat.seek(r["off"])
        for p in re.findall(rb"mods/[\x21-\x7e]+", dat.read(r["size"])):
            refs.setdefault(p.decode("latin-1"), None)
        add.append(n)
    dat.close()
    clips = [p for p in refs if p.lower() not in sp_names and p.lower() in dp_by]
    missing = [p for p in refs if p.lower() not in sp_names and p.lower() not in dp_by]
    return {"skeletons": add, "already": already, "clips": clips, "missing_clips": missing,
            "bytes": sum(dp_by[p.lower()]["size"] for p in clips)}


def apply(names):
    mp = merge_plan(names)
    assert not mp["missing_clips"], mp["missing_clips"][:5]
    if not mp["skeletons"]:
        print("nothing to merge"); return
    os.makedirs(BACKUP, exist_ok=True)
    state = os.path.join(BACKUP, "state.json")
    if not os.path.exists(state):
        st = {}
        for f in ("pack.dat", "skeletons.dat"):
            p = os.path.join(SSA, f)
            st[f] = {"size": os.path.getsize(p), "count": open(p, "rb").read(20)[16:20].hex()}
        for f in ("pack.idx", "skeletons.idx"):
            shutil.copy2(os.path.join(SSA, f), os.path.join(BACKUP, f))
        json.dump(st, open(state, "w"))
    ds, dp = _db(DA)
    ss, sp = SkelIdx(os.path.join(SSA, "skeletons.idx")), PackIdx(os.path.join(SSA, "pack.idx"))
    dp_by = {r["name"].decode("latin-1").lower(): r for r in dp.recs}
    d_by = {key(r): r for r in ds.recs}
    with open(os.path.join(DA, "pack.dat"), "rb") as src, open(os.path.join(SSA, "pack.dat"), "ab") as out:
        pos = out.tell()
        for p in mp["clips"]:
            r = dp_by[p.lower()]
            src.seek(r["off"]); chunk = src.read(r["size"]); assert len(chunk) == r["size"]
            out.write(chunk)
            sp.recs.append(dict(A=r["A"], off=pos, size=r["size"], flt=r["flt"], five=r["five"], name=r["name"]))
            pos += r["size"]
    open(os.path.join(SSA, "pack.idx"), "wb").write(sp.dump())
    with open(os.path.join(DA, "skeletons.dat"), "rb") as src, open(os.path.join(SSA, "skeletons.dat"), "ab") as out:
        pos = out.tell()
        for n in mp["skeletons"]:
            r = d_by[n.lower()]
            src.seek(r["off"]); blob = src.read(r["size"])
            out.write(blob)
            ss.recs.append(dict(off=pos, size=len(blob), name=r["name"]))
            pos += len(blob)
    ss.recs.sort(key=lambda r: r["name"].rstrip(b"\x00"))
    open(os.path.join(SSA, "skeletons.idx"), "wb").write(ss.dump())
    for f, n in (("pack.dat", len(sp.recs)), ("skeletons.dat", len(ss.recs))):
        with open(os.path.join(SSA, f), "r+b") as fh:
            fh.seek(16); fh.write(struct.pack("<I", n))
    if os.path.exists(os.path.join(SSA, "aninterp.cache")):
        os.remove(os.path.join(SSA, "aninterp.cache"))
    print(f"APPLIED: +{len(mp['clips'])} clips ({mp['bytes'] // 1024} KB), +{len(mp['skeletons'])} skeletons")


def revert():
    st = json.load(open(os.path.join(BACKUP, "state.json")))
    for f, v in st.items():
        p = os.path.join(SSA, f)
        with open(p, "r+b") as fh:
            fh.truncate(v["size"]); fh.seek(16); fh.write(bytes.fromhex(v["count"]))
    for f in ("pack.idx", "skeletons.idx"):
        shutil.copy2(os.path.join(BACKUP, f), os.path.join(SSA, f))
    if os.path.exists(os.path.join(SSA, "aninterp.cache")):
        os.remove(os.path.join(SSA, "aninterp.cache"))
    os.remove(os.path.join(BACKUP, "state.json"))
    print("reverted")


if __name__ == "__main__":
    if "--revert" in sys.argv:
        revert(); sys.exit()
    P = json.load(open(PLAN, encoding="utf-8"))
    names = missing_in_ss(required_skeletons(P))
    mp = merge_plan(names)
    print(f"{len(names)} skeletons to merge, {len(mp['clips'])} clips ({mp['bytes'] // 1024} KB), missing clips {len(mp['missing_clips'])}")
    if "--dry" not in sys.argv:
        apply(names)
