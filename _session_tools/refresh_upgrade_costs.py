"""Upgrade prices follow the unit file: rewrites the `cost` table of script/ss63/unit_upgrade_data.nut from stat_cost in
data/export_descr_unit.txt (an upgrade costs 2 x the NEW unit's recruit price, unit_upgrade.nut). gen_unit_upgrades.py
wrote the table once and cannot run in full any more (its MEDM source is deleted: it would drop the protectorate chains),
so run this after every price change (python -m stat_generator --write).
  python refresh_upgrade_costs.py [--dry]"""
import os, re, sys
MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDU = os.path.join(MOD, "data", "export_descr_unit.txt")
NUT = os.path.join(MOD, "script", "ss63", "unit_upgrade_data.nut")


def prices(edu):
    """unit type -> recruit price (stat_cost field 2)"""
    out = {}
    for b in re.split(r"(?m)^(?=type[ \t])", edu)[1:]:
        c = re.search(r"(?m)^stat_cost[ \t]+[^,\r\n]+,\s*(\d+)", b)
        if c:
            out[re.sub(r"^type\s+|\s*(;.*)?$", "", b.split("\n")[0].rstrip("\r"))] = int(c.group(1))
    return out


def refresh(nut, price):
    """-> (text with the cost table's prices as in `price`, [(unit, old, new)])"""
    start = nut.index("  cost = {")
    end = nut.index("\n  }", start)
    changed = []

    def line(m):
        new = price.get(m.group(2), int(m.group(4)))
        if new != int(m.group(4)):
            changed.append((m.group(2), int(m.group(4)), new))
        return f'{m.group(1)}"{m.group(2)}"{m.group(3)}{new}'
    body = re.sub(r'(?m)^(\s*)"([^"]+)"(\s*:\s*)(\d+)', line, nut[start:end])
    return nut[:start] + body + nut[end:], changed


def main(dry):
    with open(EDU, encoding="latin-1") as f:
        price = prices(f.read())
    with open(NUT, encoding="utf-8", newline="") as f:
        nut = f.read()
    new, changed = refresh(nut, price)
    print(f"{len(changed)} prices changed", "(dry)" if dry else "")
    if changed and not dry:
        with open(NUT, "w", encoding="utf-8", newline="") as f:
            f.write(new)


if __name__ == "__main__":
    main("--dry" in sys.argv)
