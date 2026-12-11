"""TEMP browsing aid: hide from DaC EUR custom battles the units SS6.3 already has, so the user picks only new ones.
usage: python dac_hide_known.py apply|revert [--dry]
List = dac_hide_list.json (EDU types whose first mesh SS6.3 already uses, or whose display name SS6.3 already has).
apply: ownership -> slave, era lines removed; the original ownership + era lines go to dac_hide_known.json.
revert: puts back only those lines (no whole-file restore). Independent of dac_ownership_trim.py (revert this first)."""
import os, re, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
EDU = os.path.join(HERE, "..", "..", "Divide_and_Conquer_EUR", "data", "export_descr_unit.txt")
LIST = os.path.join(HERE, "dac_hide_list.json")
STORE = os.path.join(HERE, "dac_hide_known.json")
OWN = re.compile(r"(?m)^ownership[ \t]+[^\r\n]*")
ERA = re.compile(r"(?m)^era \d[^\r\n]*\r?\n")


def main(mode, dry):
    raw = open(EDU, encoding="latin-1", newline="").read()
    parts = re.split(r"(?=^type\s)", raw, flags=re.M)
    hide = set(json.load(open(LIST)))
    store = json.load(open(STORE)) if os.path.exists(STORE) else {}
    n = 0
    for i, b in enumerate(parts):
        m = re.match(r"type\s+(.*?)\s*$", b.split("\n")[0])
        if not m:
            continue
        ty = m.group(1)
        if mode == "apply":
            if ty not in hide or ty in store or not OWN.search(b):
                continue
            store[ty] = {"own": OWN.search(b).group(0), "era": ERA.findall(b)}
            b = OWN.sub("ownership        slave", b, count=1)
            parts[i] = ERA.sub("", b)
        else:
            if ty not in store:
                continue
            rec = store.pop(ty)
            b = OWN.sub(lambda _: rec["own"], b, count=1)
            mo = OWN.search(b)
            parts[i] = b[:mo.end()] + b[mo.end():].replace("\n", "\n" + "".join(rec["era"]), 1) if rec["era"] else b
        n += 1
    print(mode, "units:", n, "(dry)" if dry else "")
    if not dry:
        open(EDU, "w", encoding="latin-1", newline="").write("".join(parts))
        if store:
            json.dump(store, open(STORE, "w"), indent=1)
        elif os.path.exists(STORE):
            os.remove(STORE)


if __name__ == "__main__":
    main(sys.argv[1], "--dry" in sys.argv)
