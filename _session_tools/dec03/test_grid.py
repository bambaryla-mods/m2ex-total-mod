"""Burgensis bodyguard grid: every cell's unit fits its column (by the army sort category, gen_army_sort).
usage: python -m dec03.test_grid"""
import sys, re, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bodyguard_lines as BL
import gen_army_sort as GS

COLS = {0: {"sword1h"}, 1: {"halberd", "twohand"}, 2: {"spear", "spearwall"}, 3: {"archer", "crossbow"},
        4: {"crossbow", "gun"}, 5: {"light_cav"}, 6: {"heavy_cav"}, 7: {"missile_cav"}}


def fails():
    nut = open(os.path.join(os.path.dirname(BL.OUT), "army_sort_data.nut"), encoding="utf-8").read()
    cats = re.search(r"cats\s*=\s*\[([^\]]*)\]", nut).group(1)
    cats = [c.strip().strip('"') for c in cats.split(",") if c.strip()]
    rank = {m.group(1): cats[int(m.group(2))] for m in re.finditer(r'\["([^"]+)"\]\s*=\s*(\d+)', nut)}
    out = []
    for tier, row in enumerate(BL.SCHOOL_LINES["burgensis"][1], start=2):
        for col, u in enumerate(row):
            if u and rank.get(u) not in COLS[col]:
                out.append(f"T{tier} {BL.ROWS[col]}: {u} sorts as {rank.get(u)}")
    return out


if __name__ == "__main__":
    f = fails()
    print("\n".join(f) or "test_grid: OK")
    sys.exit(1 if f else 0)
