"""ME plan 1, Task 1.2b: import the DaC mount types the planned units need but SS6.3 lacks.
usage: python mount_import.py [--dry]      backup: data/_backup_me_mounts_2026-11-24
Each missing type's descr_mount block is copied from DaC with its `model` renamed me_<slug>; the model comes in through
dac_import.model_entry (FIRST definition, slave texture rows for every faction). Run AFTER anim_merge_dac.py, because the
mount models' skeletons are merged there (mount_skeletons() feeds it)."""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dac_import as di
import medm_import as mi
from ep_common import slug

SS = os.path.abspath(os.path.join(HERE, "..", ".."))
SD = os.path.join(SS, "data")
DAC_MOUNTS = os.path.join(os.path.dirname(SS), di.DAC_MOD, "data", "descr_mount.txt")
SS_MOUNTS = os.path.join(SD, "descr_mount.txt")
BACKUP = os.path.join(SD, "_backup_me_mounts_2026-11-24")
PLAN = os.path.join(HERE, "roster_plan.json")


def _blocks(path):
    out = {}
    for b in re.split(r"(?m)^(?=type\s)", open(path, encoding="latin-1", newline="").read()):
        m = re.match(r"type\s+([^\r\n;]+?)\s*(;[^\r\n]*)?\r?\n", b)
        if not m:
            continue
        lines = b.splitlines()
        while lines and (not lines[-1].strip() or lines[-1].lstrip().startswith(";")):
            lines.pop()                                   # trailing comments belong to the next section
        out.setdefault(m.group(1), "\n".join(lines))
    return out


def baseline_mounts():
    """SS6.3's descr_mount.txt as it was before this tool ran (the backup), else the live file."""
    bk = os.path.join(BACKUP, "descr_mount.txt")
    return bk if os.path.exists(bk) else SS_MOUNTS


def missing_mounts(P, ss_mounts=None):
    """{DaC mount type: its descr_mount block} for mounts of planned units that SS6.3 doesn't define (in ss_mounts)."""
    have = {t.lower() for t in _blocks(ss_mounts or SS_MOUNTS)}
    dac = {t.lower(): (t, b) for t, b in _blocks(DAC_MOUNTS).items()}
    out = {}
    for f in P["factions"].values():
        for k in ("replace", "top_upgrade", "new"):
            for e in f[k]:
                m = di.dac_unit(e["dac_type"])["mount"]
                if m and m.lower() not in have:
                    t, b = dac[m.lower()]
                    out[t] = b
    return out


def model_of(block):
    return re.search(r"(?m)^model\s+(\S+)", block).group(1)


def rewritten_blocks(M):
    """{type: (block with model -> me_<slug>, the new model name)}."""
    out = {}
    for t, b in M.items():
        new = "me_" + slug(model_of(b))
        out[t] = (re.sub(r"(?m)^(model\s+)\S+", lambda m: m.group(1) + new, b, count=1), new)
    return out


def mount_skeletons(M):
    """Skeletons the mount models animate on (for anim_merge_dac.py)."""
    s = set()
    for b in M.values():
        e = mi.first_entry(di.DAC_MOD, model_of(b))
        for q in (e or {}).get("mounts", []):
            s |= {x for x in (q["pskel"], q["sskel"]) if x}
    return s


def append_blocks(path, rb):
    t = open(path, encoding="latin-1", newline="").read()
    nl = "\r\n" if "\r\n" in t else "\n"
    add = "".join(nl + nl + "; ME import from DaC EUR (mount_import.py)" + nl + blk.replace("\r\n", "\n").replace("\n", nl)
                  for blk, _ in rb.values())
    open(path, "w", encoding="latin-1", newline="").write(t.rstrip("\r\n") + add + nl)


def factions_all():
    t = open(os.path.join(SD, "descr_sm_factions.txt"), encoding="latin-1").read()
    ids = re.findall(r"(?m)^faction\s+(\w+)", t)
    return ids + [f for f in json.load(open(PLAN, encoding="utf-8"))["new_factions"] if f not in ids] + ["merc"]


def main(dry):
    P = json.load(open(PLAN, encoding="utf-8"))
    M = missing_mounts(P)
    rb = rewritten_blocks(M)
    entries, files, warnings, seen = [], {}, [], set()
    for t, (blk, new) in rb.items():
        if new in seen:
            continue
        seen.add(new)
        entries.append(di.model_entry(model_of(M[t]), "slave", new, factions_all(), files, warnings))
    print(f"{len(M)} mount types, {len(entries)} models, {len(files)} files", "(dry)" if dry else "")
    bad = di.dds_problems(files)
    if bad:
        raise SystemExit("bad texture files:\n  " + "\n  ".join(bad))
    for w in warnings[:20]:
        print("  warn:", w)
    if dry:
        return
    os.makedirs(BACKUP, exist_ok=True)
    if not os.path.exists(os.path.join(BACKUP, "descr_mount.txt")):
        shutil.copy2(SS_MOUNTS, os.path.join(BACKUP, "descr_mount.txt"))
    mi.install(entries, files, BACKUP, False)
    append_blocks(SS_MOUNTS, rb)
    print("applied")


if __name__ == "__main__":
    main("--dry" in sys.argv)
