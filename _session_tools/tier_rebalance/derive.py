"""Tiers derived from the tags, as a dry run (user 2026-12-08).

    python -m tier_rebalance.derive

Training decides the tier (where a unit unlocks): none = volunteer, militia = militia, professional = professional,
old guard = elite, old guard + noble = royal. Social status decides the pool (rules.SOCIAL_POOL). The level tag is
for stats only. Units without tags keep their tier mark and its pool.

Runs the normal recruit pass (edb.regate) in memory with those rows and compares it with the buildings file as it
is now. Writes stat_generator/out/derived_tiers.md and derived_tiers.csv; no game file is touched.
"""
import collections, csv, os, re

from . import edb as B, table as T

OUT = os.path.join(T.TOOLS, "stat_generator", "out")
BY_TRAINING = {"none": "volunteer", "militia": "militia", "professional": "prof", "oldguard": "elite"}
ORDER = ["volunteer", "militia", "prof", "elite", "royal"]


def derived_tier(kind, social):
    tier = BY_TRAINING.get(kind)
    if tier == "elite" and social == "noble":
        return "royal"
    return tier


def derived_rows(rows, tags):
    """copy of the live table rows: tier from training (+ noble at the top), social carried for the pool"""
    out, moved = {}, []
    for t, row in rows.items():
        tg = tags.get(t)
        new = derived_tier(tg.get("kind"), tg.get("social")) if tg else None
        if row.get("skip") or not new or row.get("tier") not in B.TIER_IDX:
            out[t] = row
            continue
        out[t] = dict(row, tier=new, social=tg.get("social"))
        moved.append(t)
    return out, moved


def lines_by_unit(text):
    """{(unit, factions, chain): [(level index, start, gain, max)]} of the recruit lines"""
    out = collections.defaultdict(list)
    for r in B.parse(text):
        if "unit" in r:
            out[(r["unit"], tuple(r["factions"]), r["chain"])].append((r["li"], r["start"], r["gain"], r["max"]))
    return out


def main():
    from stat_generator import __main__ as SG
    gen, _left, _tb, _orph = SG.build()
    tags = {g["type"]: g["tags"] for g in gen}
    names = {g["type"]: g["name"] for g in gen}
    rows = T.build_live()
    drows, moved = derived_rows(rows, tags)
    text = B._read(B.EDB_PATH)
    import json
    with open(B.STORE, encoding="utf-8") as f:
        store = json.load(f)
    stats = {}
    new = B.regate(text, drows, {r["unit"] for r in store}, stats)
    problems = B.check(new, text, drows)
    before, after = lines_by_unit(text), lines_by_unit(new)

    # per unit: old tier mark -> derived, lowest unlock level before -> after, pool at the lowest level
    per = {}
    for key in set(before) | set(after):
        unit = key[0]
        if unit not in moved:
            continue
        b, a = sorted(before.get(key, [])), sorted(after.get(key, []))
        p = per.setdefault(unit, {"moves": [], "pool_b": None, "pool_a": None})
        if b and a:
            p["moves"].append(a[0][0] - b[0][0])
        p["pool_b"] = p["pool_b"] or (b[0][1:] if b else None)
        p["pool_a"] = p["pool_a"] or (a[0][1:] if a else None)
    trans = collections.Counter((rows[t]["tier"], drows[t]["tier"]) for t in moved)
    table = []
    for t in moved:
        p = per.get(t, {"moves": []})
        mv = max(p["moves"], key=abs) if p["moves"] else 0
        table.append({"type": t, "name": names.get(t, t), "home": rows[t].get("home", ""),
                      "old_tier": rows[t]["tier"], "new_tier": drows[t]["tier"],
                      "training": tags[t].get("kind"), "social": tags[t].get("social"),
                      "unlock_move": mv, "pool_before": p.get("pool_b"), "pool_after": p.get("pool_a")})
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "derived_tiers.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(table[0]))
        w.writeheader()
        for r in sorted(table, key=lambda r: (r["home"], ORDER.index(r["new_tier"]), r["name"])):
            w.writerow(r)

    md = ["# Tiers derived from the tags (dry run)", "",
          "Training -> tier (none volunteer, militia militia, professional professional, old guard elite, old guard + "
          "noble royal); social -> pool. Nothing in the game was changed. Every unit: `derived_tiers.csv`.", "",
          "%d units derived; %d recruit lines -> %d; check: %s." % (
              len(moved), sum(len(v) for v in before.values()), sum(len(v) for v in after.values()),
              "clean" if not problems else "%d problems" % len(problems)), "",
          "## Old tier mark -> derived tier", "", "| old \\ new | " + " | ".join(T.TIER_LABEL[x] for x in ORDER) + " |",
          "|---|" + "---|" * len(ORDER)]
    for o in ORDER:
        md.append("| %s | " % T.TIER_LABEL[o] + " | ".join(str(trans.get((o, n), "")) for n in ORDER) + " |")
    ups = sorted((r for r in table if r["unlock_move"]), key=lambda r: (-abs(r["unlock_move"]), r["home"], r["name"]))
    md += ["", "## Unlock moves", "",
           "Building levels the unit's first recruit line moved (+ later / - earlier). %d units move; %d by two or more."
           % (len(ups), sum(1 for r in ups if abs(r["unlock_move"]) >= 2)), "",
           "| unit | home | old -> new tier | training / social | levels |", "|---|---|---|---|---|"]
    for r in ups[:80]:
        md.append("| %s | %s | %s -> %s | %s / %s | %+d |" % (r["name"], r["home"], T.TIER_LABEL[r["old_tier"]],
                                                         T.TIER_LABEL[r["new_tier"]], r["training"], r["social"],
                                                         r["unlock_move"]))
    md += ["", "## Recruit lines per faction", "", "| faction | before | changed | dropped | added |", "|---|---|---|---|---|"]
    for f, s in sorted(stats.items(), key=lambda kv: -kv[1]["before"]):
        md.append("| %s | %d | %d | %d | %d |" % (f, s["before"], s["changed"], s["dropped"], s["added"]))
    if problems:
        md += ["", "## Check problems", ""] + ["- " + p for p in problems[:60]]
    with open(os.path.join(OUT, "derived_tiers.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("%d units derived; transitions: %s" % (len(moved), dict(trans)))
    print("unlock moves: %d units (%d by 2+); check: %s" % (len(ups), sum(1 for r in ups if abs(r["unlock_move"]) >= 2),
                                                           "clean" if not problems else "%d problems" % len(problems)))
    print("written", os.path.join(OUT, "derived_tiers.md"))
    print("no game file was changed")


if __name__ == "__main__":
    main()
