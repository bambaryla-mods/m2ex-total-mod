"""SS6.3's skeletons.idx has names that differ only by case and are DIFFERENT skeletons (MTW2_Dwarf_Halberd_Primary =
soldier, MTW2_Dwarf_Halberd_primary = attachment; same for Goblin). The import's case respelling (dac_import) mapped
DaC's exact names onto the other one -> invisible halberd units (look-check 2026-11-24). dac_import.respell() now keeps an
exact match; this tool repairs the installed me_ entries from their DaC source entries.
- wrong(): [(entry, field, now, dac)] where DaC's spelling exists exactly in SS6.3 but the entry has another one;
- apply(): writes DaC's spelling back.
usage: python skeleton_spelling.py [--dry]      backup: data/_backup_me_lookcheck_2026-11-24"""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, ".."), os.path.join(HERE, "..", "unit_models")]
from modeldb import parse, emit
import dac_import as di
from ep_common import slug

SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))
DB = os.path.join(SD, "unit_models", "battle_models.modeldb")
DAC_DB = os.path.join(os.path.dirname(os.path.dirname(SD)), di.DAC_MOD, "data", "unit_models", "battle_models.modeldb")
BACKUP = os.path.join(SD, "_backup_me_lookcheck_2026-11-24")
rd = lambda p: open(p, encoding="latin-1", newline="").read()
FIELDS = ("pskel", "sskel")


def _exact():
    from animdb import SkelIdx
    idx = SkelIdx(os.path.join(SD, "animations", "skeletons.idx"))
    return {r["name"].rstrip(b"\x00").decode("latin-1") for r in idx.recs}


def _dac_by_slug():
    out = {}
    for e in parse(rd(DAC_DB))[2]:
        out.setdefault("me_" + slug(e["name"]), e)
    return out


def _diffs(e, d, exact):
    out = []
    for i, (q, dq) in enumerate(zip(e["mounts"], d["mounts"])):
        for k in FIELDS:
            if dq[k] and dq[k] in exact and q[k] != dq[k] and q[k].lower() == dq[k].lower():
                out.append((i, k, q[k], dq[k]))
        for k in ("pri", "sec"):
            for j, (s, ds) in enumerate(zip(q[k], dq[k])):
                if ds in exact and s != ds and s.lower() == ds.lower():
                    out.append((i, (k, j), s, ds))
    return out


def wrong():
    exact, dac = _exact(), _dac_by_slug()
    out = []
    for e in parse(rd(DB))[2]:
        d = dac.get(e["name"].lower()) if e["name"].startswith("me_") else None
        if d:
            out += [(e["name"],) + x for x in _diffs(e, d, exact)]
    return out


def apply(dry):
    exact, dac = _exact(), _dac_by_slug()
    t = rd(DB)
    E = [e for e in parse(t)[2] if e["name"].startswith("me_") and dac.get(e["name"].lower())]
    n = 0
    for e in sorted(E, key=lambda e: -e["span"][0]):
        ds = _diffs(e, dac[e["name"].lower()], exact)
        if not ds:
            continue
        for i, k, now, want in ds:
            print(f"  {e['name']}: {now} -> {want}")
            if isinstance(k, tuple):
                e["mounts"][i][k[0]][k[1]] = want
            else:
                e["mounts"][i][k] = want
        s, end = e["span"]
        t = t[:s] + emit(e) + t[end:]
        n += 1
    print(f"{n} entries respelled", "(dry)" if dry else "")
    if dry or not n:
        return
    os.makedirs(BACKUP, exist_ok=True)
    dst = os.path.join(BACKUP, "battle_models.before_skeleton_spelling.modeldb")
    if not os.path.exists(dst):
        shutil.copy2(DB, dst)
    open(DB, "w", encoding="latin-1", newline="").write(t)


if __name__ == "__main__":
    apply("--dry" in sys.argv)
