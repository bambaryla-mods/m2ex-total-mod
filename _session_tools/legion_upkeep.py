"""King's Legion (docs/features/2026-12-02-kings-legions-design.md): legion units cost no upkeep. Sets stat_cost field 3
(upkeep) to 0 for the 108 '<Line> <Tier> Legion <Role>' units in data/export_descr_unit.txt. Idempotent.
Re-run after any legion_lines.py / legion_school.py reinstall (they rewrite stat_cost).
  python legion_upkeep.py          dry run
  python legion_upkeep.py --apply  write
"""
import os, re, sys

MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDU = os.path.join(MOD, "data", "export_descr_unit.txt")
LEGION = re.compile(r"^(Polonus|Romanus|Britonus|Burgensis) (Militia|Professional|Elite) Legion "
                    r"(Spearmen|Halberdiers|Archers|Crossbowmen|Infantry|Handgunners|Mounted Skirmishers|Light Cavalry|Heavy Cavalry)$")
STAT = re.compile(r"(?m)^(stat_cost\s+)([^\r\n;]*)")


def fix_block(b):
    def sub(m):
        parts = m.group(2).split(",")
        lead = parts[2][:len(parts[2]) - len(parts[2].lstrip())]
        parts[2] = lead + "0"
        return m.group(1) + ",".join(parts)
    return STAT.sub(sub, b, count=1)


def main():
    raw = open(EDU, "rb").read().decode("utf-8", errors="surrogateescape")   # read fully BEFORE any write
    parts = re.split(r"(?m)^(?=type\s)", raw)
    changed = 0
    for i, b in enumerate(parts):
        m = re.match(r"type\s+(.+?)\s*$", b.split("\n", 1)[0])
        if m and LEGION.match(m.group(1)):
            nb = fix_block(b)
            if nb != b:
                parts[i] = nb
                changed += 1
    print(f"legion units changed: {changed}")
    if "--apply" in sys.argv and changed:
        out = "".join(parts).encode("utf-8", errors="surrogateescape")
        assert len(out) > len(raw) // 2
        open(EDU, "wb").write(out)
        print("applied")


if __name__ == "__main__":
    main()
