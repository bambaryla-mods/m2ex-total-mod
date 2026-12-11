"""Scratch draft for plan 4b (READ-ONLY on live files): the per-fief unit lists from survey.json, using the draft
PEOPLES rules that plan 4b's me_protectorates.py will own. Writes fief_lists.md next to this file.
usage: python survey.py && python fief_draft.py"""
import os, re, json, collections
HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(HERE, "survey.json"), encoding="utf-8"))

# id, label, faction, realm names, keyword regex (None = the faction's units no sibling fief claims)
PEOPLES = [
    ("gondor", "Gondor", "gondor", ["Anorien", "Ithilien"], None),
    ("lebennin", "Lebennin", "gondor", ["Lebennin"], r"lebennin|pelargir|lossarnach|^pel(spears|swords)$"),
    ("lamedon", "Lamedon & Anfalas", "gondor", ["Lamedon & Anfalas"], r"lamedon|anfalas|pinnath|blackroot|ringl|ethring"),
    ("amroth", "Dol Amroth", "amroth", ["Dol Amroth"], None),
    ("rohan", "Rohan", "rohan", ["Kingsland", "Westfold"], None),
    ("arthedain", "Arthedain", "arnor", ["Arthedain"], None),
    ("cardolan", "Cardolan", "eriador", ["Cardolan"], r"cardolan|tharbad"),
    ("eriador", "Eriador", "eriador", ["The Shire"], None),
    ("dale", "Dale", "dale", ["Dale & Erebor"], None),
    ("erebor", "Erebor", "norgebor", ["Iron Hills"], None),
    ("khazad_dum", "Khazad-dum", "laconum", ["Khazad-dum"], None),
    ("dorwinion", "Dorwinion", "thorns", ["Dorwinion"], None),
    ("enedwaith", "Enedwaith", "dunland", ["Enedwaith"], ("dac_slot", "teutonic_order")),
    ("imladris", "Imladris", "eldar", ["Imladris"], None),
    ("lorien", "Lothlorien", "galadhrim", ["Lothlorien"], None),
    ("woodland", "Woodland Realm", "silvan", ["Northern Mirkwood"], None),
    ("anduin", "Anduin Vale", "anduin", ["Anduin Vale"], None),
]


RP = json.load(open(os.path.join(HERE, "..", "roster_plan.json"), encoding="utf-8"))
SLOT = {(f, n["name"]): n.get("dac_slot") for f, v in RP["factions"].items() for n in v.get("new", [])}


def excluded(r):
    if r["cat"] == "ship":
        return "ship"
    if r["general_unit"] or r["type"].lower().endswith(" bg"):
        return "general's bodyguard unit"
    if r["cat"] == "siege" and r["role"] != "gun":
        return "non-gunpowder siege engine"
    return None


def assign():
    out, excl = collections.OrderedDict(), collections.defaultdict(list)
    for pid, label, fac, realms, kw in PEOPLES:
        out[pid] = []
    for fac in dict.fromkeys(p[2] for p in PEOPLES):
        fiefs = [p for p in PEOPLES if p[2] == fac]
        for r in sorted(S[fac], key=lambda r: (r["tier"], r["name"])):
            why = excluded(r)
            if why:
                excl[fac].append((r, why)); continue
            hay = (r["name"] + " " + r["type"]).lower()
            hit = next((p for p in fiefs if isinstance(p[4], str) and re.search(p[4], hay)), None)
            hit = hit or next((p for p in fiefs if isinstance(p[4], tuple) and SLOT.get((fac, r["name"])) == p[4][1]), None)
            hit = hit or next((p for p in fiefs if p[4] is None), None)
            if hit is None:
                excl[fac].append((r, "not this people's unit (the protectorate takes only its own units)")); continue
            out[hit[0]].append(r)
    for pid, us in out.items():              # militia floor: a fief with no militia gets its weakest unit as militia
        if us and not any(u["tier"] == "militia" for u in us):
            w = min((u for u in us if u["cat"] != "siege"), key=lambda u: sum(u["stats"].values()))
            w["tier"] = "militia"; w["floor"] = True
    return out, excl


def main():
    out, excl = assign()
    md = ["# ME protectorates: per-fief unit lists (DRAFT for the user to check)", "",
          "Computed 2026-11-24 from the live EDU/EDB (read-only) by `_session_tools/me_build/prot_draft/fief_draft.py`, "
          "with the draft rules plan 4b's `me_protectorates.py` will own. A unit is listed when its faction owns it and "
          "has a recruit line for it. Tier = the unit's stat tier inside its whole faction (`me_stats.tier_of`); "
          "the CW gate follows it (militia `cw_mil`; professional `region_full` + `region_noncap`; elite `region_full` + `region_cap`).",
          "Gun units from plan 2 (Part C) are not built yet; they join their fief when plan 4b's tool is re-run after plan 2.", ""]
    tot = 0
    for pid, label, fac, realms, kw in PEOPLES:
        us = out[pid]; tot += len(us)
        c = collections.Counter(u["tier"] for u in us)
        md += [f"## {label} (`prot_{pid}`, faction `{fac}`, realm(s): {', '.join(realms)})", "",
               f"{len(us)} units: militia {c['militia']}, professional {c['prof']}, elite {c['elite']}"
               + (f" (keyword rule: `{kw}`)" if isinstance(kw, str) else f" (DaC source slot `{kw[1]}` = DaC's Enedwaith roster)" if kw else (" (every unit of the faction no sibling fief claims)" if sum(p[2] == fac for p in PEOPLES) > 1 else "")), "",
               "| Unit (shown as) | EDU type | Role | Tier |", "|---|---|---|---|"]
        md += [f"| {u['name']} | `{u['type']}` | {u['role']} | {u['tier']}{' (floor)' if u.get('floor') else ''} |" for u in us]
        md.append("")
    md += ["## Left out (not given to any protectorate)", "", "| Faction | Unit (shown as) | EDU type | Why |", "|---|---|---|---|"]
    for fac, rows in excl.items():
        md += [f"| {fac} | {r['name']} | `{r['type']}` | {why} |" for r, why in rows]
    md += ["", f"Total: {tot} units across {len(PEOPLES)} peoples."]
    open(os.path.join(HERE, "fief_lists.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("units", tot, {p[0]: len(out[p[0]]) for p in PEOPLES})


if __name__ == "__main__":
    main()
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
