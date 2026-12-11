"""Faction-by-faction tag audit: python -m stat_generator.audit  (after python -m stat_generator)

Reads out/sheet.csv and writes out/faction_audit.md. Changes nothing. Each finding names where the tag came from:
pick (set in the viewer), body (copied from a unit on the same body) or guess (tag_prefill).
"""
import collections, csv, os, re

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")

# who may field slaves (user 2026-12-08: CW never has slaves; Rhudaur and Duergar are evil and may; undead are
# slaves by definition). Tier marks are NOT checked: tiers are to be derived from the unit, not the other way round.
SLAVE_PEOPLES = {"orcs", "undead", "daemons", "beastmen"}
SLAVE_FACTIONS = {"rhudaur", "duergar"}
LOW_ARMOUR = {"none", "leather"}
HIGH_ARMOUR = {"plate", "advplate"}
HEAVY_WORDS = re.compile(r"\b(heavy|armou?red|iron|plate)\b", re.I)
LIGHT_WORDS = re.compile(r"\b(light|levy|levies|peasants?|militia|skirmish\w*)\b", re.I)


def sources(text):
    out = {}
    for part in (text or "").split(";"):
        if "=" in part:
            k, v = part.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def src(r, col):
    s = r["_src"].get(col, "")
    if s.startswith("body"):
        return "from " + s.split(":", 1)[1].strip() if ":" in s else "body"
    return s or "?"


def first_armour(r):
    return (r["armour_levels"].split("|")[0].strip().split("/") + [""])[0]


def checks(r, fac, fac_species):
    """[(severity, text)] for one unit, from its tags and name only (never its tier mark); severity 1 = surely
    wrong, 2 = likely, 3 = look at it"""
    out = []
    if r["_beast"]:
        return out          # Big Beasts take the beast row; their social / training / level tags do nothing
    so, kind, lvl, arm = r["social"], r["kind"], r["level"], first_armour(r)
    if so == "slave" and fac_species not in SLAVE_PEOPLES and fac not in SLAVE_FACTIONS:
        out.append((1, "slave in a %s faction (social %s)" % (fac_species, src(r, "social"))))
    if HEAVY_WORDS.search(r["name"]) and arm in LOW_ARMOUR:
        out.append((2, "named heavy but armour %s (%s)" % (arm, src(r, "armour"))))
    if LIGHT_WORDS.search(r["name"]) and arm in HIGH_ARMOUR:
        out.append((3, "named light/levy but armour %s (%s)" % (arm, src(r, "armour"))))
    if kind == "militia" and lvl == "elite":
        out.append((2, "training militia but level elite"))
    if kind == "oldguard" and lvl == "recruit":
        out.append((2, "training oldguard but level recruit"))
    if so == "noble" and lvl == "recruit":
        out.append((3, "noble but level recruit (%s)" % src(r, "level")))
    if kind == "none" or lvl == "none":
        out.append((3, "training/level 'none' (costs a point everywhere)"))
    return out


def main():
    rows = list(csv.DictReader(open(os.path.join(OUT, "sheet.csv"), encoding="utf-8-sig")))
    for r in rows:
        r["_src"] = sources(r.get("tag_sources"))
        r["_beast"] = r["nation"] == "Big Beast"
    by_fac = collections.defaultdict(list)
    for r in rows:
        by_fac[r["home"]].append(r)
    lines = ["# Faction tag audit", "",
             "From `out/sheet.csv` (run `python -m stat_generator` first). Nothing was changed. Severity: "
             "**1** surely wrong, **2** likely wrong, **3** worth a look. In brackets: where the tag came from "
             "(pick = yours in the viewer, from X = copied from same-body unit X, guess = prefill).", ""]
    totals = collections.Counter()
    for fac in sorted(by_fac, key=lambda f: -len(by_fac[f])):
        rs = by_fac[fac]
        sp = collections.Counter(r["species"] for r in rs if not r["_beast"])
        na = collections.Counter(r["nation"] for r in rs if not r["_beast"])
        main_sp = sp.most_common(1)[0][0] if sp else ""
        found = []
        for r in rs:
            for sev, text in checks(r, fac, main_sp):
                found.append((sev, r["name"], r["tier"], text))
            # outsiders: a species or nation few units of the faction share
            if not r["_beast"] and r["species"] != main_sp and sp[r["species"]] <= max(2, len(rs) // 10):
                found.append((3, r["name"], r["tier"], "species %s in a %s faction (%s)"
                              % (r["species"], main_sp, src(r, "species"))))
            elif not r["_beast"] and na[r["nation"]] == 1 and len(na) > 1:
                found.append((3, r["name"], r["tier"], "only %s unit here (nation %s)" % (r["nation"], src(r, "nation"))))
        social = collections.Counter(r["social"] for r in rs)
        lines += ["## %s (%d units, %s)" % (fac, len(rs), ", ".join("%s %d" % kv for kv in sp.most_common())), "",
                  "Social: " + ", ".join("%s %d" % kv for kv in social.most_common()) + ".", ""]
        if not found:
            lines += ["Nothing found.", ""]
            continue
        for sev, name, tier, text in sorted(found, key=lambda x: (x[0], x[1])):
            totals[sev] += 1
            lines.append("- **%d** %s [%s]: %s" % (sev, name, tier, text))
        lines.append("")
    lines[3:3] = ["Totals: %d surely wrong, %d likely wrong, %d worth a look." % (totals[1], totals[2], totals[3]), ""]
    with open(os.path.join(OUT, "faction_audit.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("written", os.path.join(OUT, "faction_audit.md"))
    print("surely %d, likely %d, look %d" % (totals[1], totals[2], totals[3]))


if __name__ == "__main__":
    main()
