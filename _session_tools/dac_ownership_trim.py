"""TEMP browsing aid for DaC EUR custom battles: each unit owned only by its home faction(s) (+ slave).
usage: python dac_ownership_trim.py apply|revert [--dry]
Home = the factions on the unit's era lines (minus slave); units with no such faction are left alone.
apply saves the original ownership line of every changed unit to dac_ownership_trim.json; revert writes back only
those lines (no whole-file restore). DaC's campaign may complain while applied (starting armies of borrowed units)."""
import os, re, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
EDU = os.path.join(HERE, "..", "..", "Divide_and_Conquer_EUR", "data", "export_descr_unit.txt")
STORE = os.path.join(HERE, "dac_ownership_trim.json")
facs = lambda s: [x.strip() for x in s.split(";")[0].split(",") if x.strip()]


def main(mode, dry):
    raw = open(EDU, encoding="latin-1", newline="").read()
    parts = re.split(r"(?=^type\s)", raw, flags=re.M)
    store = json.load(open(STORE)) if os.path.exists(STORE) else {}
    changed = 0
    for i, b in enumerate(parts):
        m = re.match(r"type\s+(.*?)\s*$", b.split("\n")[0])
        own = re.search(r"(?m)^ownership[ \t]+([^\r\n]*)", b)
        if not m or not own:
            continue
        ty = m.group(1)
        if mode == "apply":
            if ty in store:
                continue
            home = []
            for e in re.findall(r"(?m)^era \d[ \t]+([^\r\n]*)", b):
                home += [f for f in facs(e) if f != "slave" and f not in home]
            if not home:
                continue
            old = facs(own.group(1))
            new = home + (["slave"] if "slave" in old else [])
            if set(new) == set(old):
                continue
            store[ty] = own.group(1)
            parts[i] = b[:own.start(1)] + ", ".join(new) + b[own.end(1):]
        else:
            if ty not in store:
                continue
            parts[i] = b[:own.start(1)] + store.pop(ty) + b[own.end(1):]
        changed += 1
    print(mode, "units changed:", changed, "(dry)" if dry else "")
    if not dry:
        open(EDU, "w", encoding="latin-1", newline="").write("".join(parts))
        if store:
            json.dump(store, open(STORE, "w"), indent=1)
        elif os.path.exists(STORE):
            os.remove(STORE)


if __name__ == "__main__":
    main(sys.argv[1], "--dry" in sys.argv)
