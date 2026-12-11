"""A native protectorate region recruits ONLY its nation's units (plan Task 12, 2026-11-24).
usage: python prot_exclusive.py [--dry]     backup: data/_backup_prot_exclusive_2026-11-24 (rebuilt from it)

The native school now exists only in protectorate regions, so every Commonwealth line gated on school_native that is
not a protectorate line (prot_<nation>) could fire only inside a protectorate:
- lore-people lines (Dunedain/Elven/Dwarven/Northmen mixes; they stay hireable as mercenaries) and the Native artillery
  set are REMOVED;
- Renaissance lines (SS63_REN_<NATION>) are left for Task 14, which retires those units.
Commonwealth lines with no school / protectorate / volunteer gate (ESC-only placeholders) get
`and not hidden_resource school_native` (the EDB already uses `not hidden_resource` 81 times)."""
import os, re, sys, shutil
SD = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data"))
EDB = os.path.join(SD, "export_descr_buildings.txt")
BK = os.path.join(SD, "_backup_prot_exclusive_2026-11-24")
LINE = re.compile(r'(?m)^[ \t]*recruit_pool[^\r\n]*factions \{ commonwealth, \}[^\r\n]*(\r?\n)')
NATIVE = re.compile(r"(?<!not )hidden_resource school_native\b")
GATE = re.compile(r"(?<!not )hidden_resource (school_\w+|prot_\w+|cw_noschool)")


def transform(edb):
    rep = {"removed": 0, "excluded": 0}

    def one(m):
        l = m.group(0)
        if NATIVE.search(l) and "hidden_resource prot_" not in l and "SS63_REN_" not in l:
            rep["removed"] += 1
            return ""
        if not GATE.search(l) and "not hidden_resource school_native" not in l:
            rep["excluded"] += 1
            body = l.rstrip("\r\n")
            return body + " and not hidden_resource school_native" + m.group(1)
        return l
    return LINE.sub(one, edb), rep


def main(dry):
    os.makedirs(BK, exist_ok=True)
    b = os.path.join(BK, "export_descr_buildings.txt")
    if not os.path.exists(b):
        shutil.copy2(EDB, b)
    new, rep = transform(open(b, encoding="latin-1", newline="").read())
    print(rep)
    if dry:
        print("DRY RUN"); return
    open(EDB, "w", encoding="latin-1", newline="").write(new)
    print("written; backup", BK)


if __name__ == "__main__":
    main("--dry" in sys.argv)
