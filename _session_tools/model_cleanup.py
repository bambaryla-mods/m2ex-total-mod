"""Drop battle models nothing uses, then delete model files no remaining model names (2026-12-05).

A model is USED when something names it: an EDU unit (soldier, officer, armour_ug_models, mixed `soldiers` block),
descr_mount (model / models block), descr_animals, descr_character battle_model, a quoted name in a .nut/.lua script,
or campaign_script. Every modeldb entry with an unused name is removed (all copies of a duplicated name) and the
header count drops by the same number. Then every .mesh/.texture/.spr/.dds under data/unit_models and
data/unit_sprites that no REMAINING entry names (sprite pages X_000.texture follow their X.spr) is deleted, and empty
folders go. Files a kept entry names are never touched, so the kept models load exactly as before.

usage: python model_cleanup.py [--apply]      (dry run by default; refuses while M2EX runs)
Writes data/_backup_model_cleanup_<date>/: the old battle_models.modeldb, removed_models.txt, deleted_files.txt."""
import datetime, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.dirname(HERE)
D = os.path.join(SS, "data")
DB = os.path.join(D, "unit_models", "battle_models.modeldb")
sys.path.insert(0, os.path.join(HERE, "unit_models"))
import modeldb as mdb  # noqa: E402

FILE_DIRS = ("unit_models", "unit_sprites")
EXTS = (".mesh", ".texture", ".spr", ".dds")
PAGE = re.compile(r"^(.*)_\d{3}\.texture$")          # X_sprite_000.texture = a page of X_sprite.spr


def rd(p):
    with open(p, "rb") as f:
        return f.read().decode("latin-1")


def nocom(t):
    return re.sub(r";[^\n]*", "", t)


def used_names(names):
    """Lower-case model names something references (only names that exist in the modeldb)."""
    used = set()

    def mark(n):
        n = n.strip().lower()
        if n in names:
            used.add(n)

    edu = nocom(rd(os.path.join(D, "export_descr_unit.txt")))
    for m in re.finditer(r"(?m)^\s*soldier\s+([^,\s]+)", edu):
        mark(m.group(1))
    for m in re.finditer(r"(?m)^\s*officer\s+(\S+)", edu):
        mark(m.group(1))
    for m in re.finditer(r"(?m)^\s*armour_ug_models\s+([^\n]+)", edu):
        for n in m.group(1).split(","):
            mark(n)
    for m in re.finditer(r"(?m)^\s*soldiers\s+[^\n]*\n\s*\{", edu):       # mixed-unit block, balanced braces
        i, depth = m.end(), 1
        while depth:
            depth += {"{": 1, "}": -1}.get(edu[i], 0)
            i += 1
        for tok in re.findall(r"[\w\-]+", edu[m.end():i]):
            mark(tok)
    mount = nocom(rd(os.path.join(D, "descr_mount.txt")))
    for m in re.finditer(r"(?m)^\s*model\s+(\S+)", mount):
        mark(m.group(1))
    for m in re.finditer(r"(?m)^\s*models\s*\{([^}]*)\}", mount):
        for tok in re.findall(r"[\w\-]+", m.group(1)):
            mark(tok)
    for m in re.finditer(r"(?m)^\s*model\s+(\S+)", nocom(rd(os.path.join(D, "descr_animals.txt")))):
        mark(m.group(1))
    for m in re.finditer(r"(?m)^\s*battle_model\s+(\S+)", nocom(rd(os.path.join(D, "descr_character.txt")))):
        mark(m.group(1))
    for root in (os.path.join(SS, "script"), os.path.join(D, "script")):
        for dp, _, fs in os.walk(root):
            for f in fs:
                if f.endswith((".nut", ".lua")):
                    for s in re.findall(r'"([\w\-]+)"', rd(os.path.join(dp, f))):
                        mark(s)
    for s in re.findall(r"[\w\-]+", rd(os.path.join(D, "world", "maps", "campaign", "imperial_campaign",
                                                    "campaign_script.txt"))):
        mark(s)
    return used


def entry_files(e):
    out = {p for p, _ in e["lods"]}
    for _, a, b, c in e["tex"]:
        out.update(x for x in (a, b, c) if x)
    for _, a, b, _z in e["att"]:
        out.update(x for x in (a, b) if x)
    return {os.path.normpath(os.path.join(D, x.replace("/", os.sep))).lower() for x in out}


def disk_files():
    out = {}
    for sub in FILE_DIRS:
        for dp, _, fs in os.walk(os.path.join(D, sub)):
            for f in fs:
                if f.lower().endswith(EXTS):
                    p = os.path.join(dp, f)
                    out[os.path.normpath(p).lower()] = p
    return out


def referenced(entries, disk):
    ref = set()
    for e in entries:
        ref |= entry_files(e)
    for p in disk:                                        # sprite pages follow their .spr
        m = PAGE.match(p)
        if m and m.group(1) + ".spr" in ref:
            ref.add(p)
    return ref


def game_running():
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq M2EX.exe"], capture_output=True, text=True)
    return "M2EX.exe" in r.stdout


def main():
    apply = "--apply" in sys.argv
    t = rd(DB)
    count, (c0, c1), entries = mdb.parse(t)
    assert count == len(entries) + 1, (count, len(entries))
    names = {e["name"].lower() for e in entries}
    used = used_names(names)
    keep = [e for e in entries if e["name"].lower() in used]
    drop = [e for e in entries if e["name"].lower() not in used]

    disk = disk_files()
    ref = referenced(keep, disk)
    doomed = sorted(p for p in disk if p not in ref)
    size = sum(os.path.getsize(disk[p]) for p in doomed)
    print(f"modeldb: {len(entries)} entries, keep {len(keep)}, remove {len(drop)} "
          f"({len({e['name'].lower() for e in drop})} names)")
    print(f"model files: {len(disk)} on disk, delete {len(doomed)} = {size / 1024 ** 3:.2f} GB")
    if not apply:
        print("dry run; --apply to write")
        return
    if game_running():
        sys.exit("M2EX is running; close it first")

    # 1. new modeldb: kept entries in their original order, each with the whitespace that followed it
    starts = [e["span"][0] for e in entries] + [len(t)]
    body = [t[:c0], str(count - len(drop)), t[c1:starts[0]]]
    body += [t[starts[i]:starts[i + 1]] for i, e in enumerate(entries) if e["name"].lower() in used]
    new = "".join(body)
    c2, _, e2 = mdb.parse(new)
    assert c2 == len(e2) + 1 == len(keep) + 1, (c2, len(e2), len(keep))
    assert [e["name"] for e in e2] == [e["name"] for e in keep]
    assert used_names({e["name"].lower() for e in e2}) == used          # every reference still resolves

    bk = os.path.join(D, f"_backup_model_cleanup_{datetime.date.today():%Y-%m-%d}")
    os.makedirs(bk, exist_ok=True)
    shutil.copy2(DB, os.path.join(bk, "battle_models.modeldb"))
    with open(os.path.join(bk, "removed_models.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(sorted({e["name"] for e in drop})) + "\n")
    with open(os.path.join(bk, "deleted_files.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(os.path.relpath(disk[p], SS) for p in doomed) + "\n")
    with open(DB, "wb") as f:
        f.write(new.encode("latin-1"))
    print(f"modeldb written: {c2} (was {count})")

    # 2. files no remaining entry names, then empty folders
    for p in doomed:
        os.remove(disk[p])
    gone = 0
    for sub in FILE_DIRS:
        for dp, ds, fs in os.walk(os.path.join(D, sub), topdown=False):
            if not os.listdir(dp) and dp != os.path.join(D, sub):
                os.rmdir(dp)
                gone += 1
    print(f"deleted {len(doomed)} files, {gone} empty folders; lists in {os.path.relpath(bk, SS)}")


if __name__ == "__main__":
    main()
