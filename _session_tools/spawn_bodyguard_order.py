"""Fix for the army.cpp(2702) 'general' assert (Fable investigation 2026-11-25, reproduced on demand).
A named character's spawn_army block in campaign_script.txt whose FIRST unit is mercenary cavalry (EDU category cavalry +
attribute mercenary_unit) makes the engine skip that unit as the bodyguard: the general lands on the first unit it does
not skip, leaving plain units in front of him; merging another general into such a stack asserts.
reorder() lists that real bodyguard first (today's bodyguard is kept; only the order changes). Single-unit blocks are
left alone (nothing can sit in front of the general). Needs a NEW campaign for the turn-0 spawns.
usage: python spawn_bodyguard_order.py [--dry | --revert]     backup + manifest: data/_backup_spawn_order_2026-11-25/"""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.dirname(HERE)
SCRIPT = os.path.join(SS, "data", "world", "maps", "campaign", "imperial_campaign", "campaign_script.txt")
EDU = os.path.join(SS, "data", "export_descr_unit.txt")
BACKUP = os.path.join(SS, "data", "_backup_spawn_order_2026-11-25")
MANIFEST = os.path.join(BACKUP, "manifest.json")
UNIT = re.compile(r"^\s*unit\s+(.*?)\s+exp\s")
CHAR = re.compile(r"^\s*character\s+(?:sub_faction \w+,\s*)?([^,]+),\s*named character")


def rd(p):
    return open(p, encoding="latin-1", newline="").read()


def edu_units():
    out = {}
    for b in re.split(r"(?m)(?=^type\s)", rd(EDU)):
        m = re.match(r"type[ \t]+(.*?)\s*(;.*)?\r?\n", b)
        if not m:
            continue
        g = lambda k: (re.search(r"(?m)^%s[ \t]+([^;\r\n]*)" % k, b) or [None, ""])[1].strip()
        out[m.group(1).strip()] = {"cat": g("category"), "attr": [x.strip() for x in g("attributes").split(",")]}
    return out


def skipped(units, name):
    u = units.get(name)
    return bool(u) and u["cat"] == "cavalry" and "mercenary_unit" in u["attr"]


def blocks(t):
    """[{line (1-based, character line), name, units, idx (line indexes of the unit lines)}] inside spawn_army blocks"""
    L = t.split("\n")
    out, cur, in_spawn = [], None, False
    for i, l in enumerate(L):
        s = l.split(";")[0].strip()
        if s == "spawn_army":
            in_spawn, cur = True, None
            continue
        if not in_spawn:
            continue
        if s == "end":
            if cur and cur["units"]:
                out.append(cur)
            in_spawn, cur = False, None
            continue
        m = CHAR.match(l)
        if m:
            cur = {"line": i + 1, "name": m.group(1).strip(), "units": [], "idx": []}
            continue
        m = UNIT.match(l)
        if m and cur is not None:
            cur["units"].append(m.group(1).strip())
            cur["idx"].append(i)
    return out


def reorder(t, units):
    """-> (text, manifest [{idx, old}]): the first non-skipped unit line moves in front of the skipped ones"""
    L = t.split("\n")
    man = []
    for b in blocks(t):
        if len(b["units"]) < 2 or not skipped(units, b["units"][0]):
            continue
        k = next((j for j, u in enumerate(b["units"]) if not skipped(units, u)), None)
        if k is None:
            continue
        old = [L[i] for i in b["idx"]]
        texts = [old[k]] + old[:k] + old[k + 1:]
        for i, x in zip(b["idx"], texts):
            L[i] = x
        man.append({"idx": b["idx"], "old": old, "name": b["name"]})
    return "\n".join(L), man


def unreorder(t, man):
    L = t.split("\n")
    for m in man:
        for i, x in zip(m["idx"], m["old"]):
            L[i] = x
    return "\n".join(L)


def main():
    t = rd(SCRIPT)
    if "--revert" in sys.argv:
        man = json.load(open(MANIFEST, encoding="utf-8"))
        open(SCRIPT, "w", encoding="latin-1", newline="").write(unreorder(t, man))
        os.remove(MANIFEST)
        print("reverted", len(man), "blocks")
        return
    if os.path.exists(MANIFEST):
        raise SystemExit("already applied; --revert first")
    new, man = reorder(t, edu_units())
    for m in man:
        print(f"{m['name']}: bodyguard now {UNIT.match(m['old'][0]) and new.split(chr(10))[m['idx'][0]].split(chr(9))}")
    print(len(man), "blocks", "(dry)" if "--dry" in sys.argv else "")
    if "--dry" in sys.argv:
        return
    os.makedirs(BACKUP, exist_ok=True)
    bk = os.path.join(BACKUP, "campaign_script.txt")
    if not os.path.exists(bk):
        shutil.copy2(SCRIPT, bk)
    open(SCRIPT, "w", encoding="latin-1", newline="").write(new)
    json.dump(man, open(MANIFEST, "w", encoding="utf-8"), indent=1)


if __name__ == "__main__":
    main()
