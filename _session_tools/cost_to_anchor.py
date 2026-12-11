"""Set recruit cost / upkeep / custom-battle cost of the `European *` and `Imperial *` units from
their anchors (same pairings as rescale_eu_imperium.py).

Rules (agreed with the user 2026-11-11, "option 1"):
  * recruit cost  = anchor's recruit cost, capped at CAP (anchors in the flat 3000/6000 elite tiers -> CAP)
  * upkeep        = new recruit cost * (anchor upkeep / anchor recruit cost), rounded to 5
  * custom battle cost = old custom * (new recruit / old recruit), rounded to 5
  * turns-to-train, weapon/armour upgrade costs and the custom-battle penalty/limit are untouched

Usage: python -I cost_to_anchor.py [--apply]   (dry run by default; backup in data/_backup_costs_<date>/)
"""
import datetime, importlib.util, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("rs", os.path.join(HERE, "rescale_eu_imperium.py"))
rs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rs)

CAP = 1800


def cost(lines, blk):
    i = rs.find(lines, blk, "stat_cost")
    return [int(float(x)) for x in rs.nums(lines[i], "stat_cost")]


def r5(x):
    return int(round(x / 5.0) * 5)


def main():
    do_apply = "--apply" in sys.argv
    lines = rs.read_lines(rs.EDU)
    blocks = rs.split_blocks(lines)
    pairs = {**rs.EURO, **rs.IMPERIAL}
    print(f"{'unit':32}{'anchor':28}  recruit      upkeep     custom")
    tot_old = tot_new = 0
    for name, anc in pairs.items():
        c, a = cost(lines, blocks[name]), cost(lines, blocks[anc])
        rec = min(a[1], CAP)
        ratio = a[2] / a[1]
        clamped = ratio < 0.1 or ratio > 1.0
        upk = r5(rec * min(max(ratio, 0.1), 1.0))  # guard: odd anchors (0 upkeep, or upkeep > price)
        cus = r5(c[5] * rec / c[1])
        tot_old += c[1]; tot_new += rec
        print(f"{name:32}{anc:28}  {c[1]:5}>{rec:<5}  {c[2]:4}>{upk:<4}  {c[5]:4}>{cus:<4}" + ("   <- upkeep ratio clamped" if clamped else ""))
        i = rs.find(lines, blocks[name], "stat_cost")
        lines[i] = rs.set_fields(lines[i], "stat_cost", {1: rec, 2: upk, 5: cus})
    print(f"\ntotal recruit cost of the 49 units: {tot_old} -> {tot_new}")
    if not do_apply:
        print("dry run - pass --apply to write")
        return
    bak = os.path.join(rs.DATA, f"_backup_costs_{datetime.date.today():%Y-%m-%d}")
    os.makedirs(bak, exist_ok=True)
    dst = os.path.join(bak, "export_descr_unit.txt")
    if not os.path.exists(dst):
        shutil.copy2(rs.EDU, dst)
    with open(rs.EDU, "w", encoding="latin-1", newline="") as f:
        f.write("".join(lines))
    print(f"written; backup in {bak}")


if __name__ == "__main__":
    main()
