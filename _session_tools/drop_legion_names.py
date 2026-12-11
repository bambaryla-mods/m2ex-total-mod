"""Drop the `legionary_name` attribute ("Legio N <legion>" unit names) from every EDU unit
that none of the KEEP factions owns. A unit shared with a KEEP faction keeps it.

Usage: python -I drop_legion_names.py [--apply]
Without --apply it only reports. With --apply it backs up export_descr_unit.txt to
data/_backup_legion_names_<date>/ and rewrites it in place (bytes outside the attribute
lines are untouched).
"""
import datetime, os, re, shutil, sys

KEEP = {"gondor", "arnor", "amroth", "adunaim", "thorns", "dominion", "imperium"}

MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDU = os.path.join(MOD, "data", "export_descr_unit.txt")


def main():
    apply = "--apply" in sys.argv
    with open(EDU, encoding="latin-1", newline="") as f:
        lines = f.read().splitlines(keepends=True)

    unit, owners = None, []
    attr_idx = None
    dropped, kept = [], []

    def close():
        if unit is None or attr_idx is None:
            return
        line = lines[attr_idx]
        if not re.search(r"\blegionary_name\b", line):
            return
        if set(owners) & KEEP:
            kept.append(unit)
            return
        body = line.rstrip("\r\n")
        eol = line[len(body):]
        new = re.sub(r",\s*legionary_name\b", "", body)
        new = re.sub(r"\blegionary_name\s*,\s*", "", new)  # first in the list
        lines[attr_idx] = new + eol
        dropped.append(unit)

    for i, line in enumerate(lines):
        m = re.match(r"type\s+(.+?)\s*$", line)
        if m:
            close()
            unit, owners, attr_idx = m.group(1), [], None
            continue
        if re.match(r"attributes\s", line):
            attr_idx = i
        m = re.match(r"ownership\s+(.+?)\s*$", line)
        if m:
            owners = [o.strip() for o in m.group(1).split(",")]
    close()

    print(f"legionary_name: dropped from {len(dropped)} units, kept on {len(kept)}")
    if not apply:
        print("dry run - pass --apply to write")
        return
    bak = os.path.join(MOD, "data", f"_backup_legion_names_{datetime.date.today():%Y-%m-%d}")
    os.makedirs(bak, exist_ok=True)
    if not os.path.exists(os.path.join(bak, "export_descr_unit.txt")):
        shutil.copy2(EDU, bak)
    with open(EDU, "w", encoding="latin-1", newline="") as f:
        f.write("".join(lines))
    print(f"written; backup in {bak}")


if __name__ == "__main__":
    main()
