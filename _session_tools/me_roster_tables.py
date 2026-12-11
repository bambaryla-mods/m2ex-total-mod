"""Phase 1/3 planning sheet: every SS6.3 Middle-earth faction roster next to the matching DaC EUR roster(s).
usage: python me_roster_tables.py     -> docs/ME_ROSTERS_SS63_VS_DAC.md (read-only on both mods)
DaC 'home' faction = the unit's era lines (taken from dac_hide_known.json for units that tool has hidden).
Matches (same mesh / same display name) come from dac_ss_matches.json."""
import os, re, json, collections
HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.abspath(os.path.join(HERE, ".."))
DAC = os.path.join(os.path.dirname(SS), "Divide_and_Conquer_EUR")
OUT = os.path.join(SS, "docs", "ME_ROSTERS_SS63_VS_DAC.md")
rd = lambda p, e="latin-1": open(p, encoding=e).read()

# SS6.3 faction -> (display name, DaC factions)
MAP = [
    ("gondor", "Gondor", ["sicily"]), ("amroth", "Dol Amroth", ["sicily"]), ("arnor", "Arnor", ["united", "turks"]),
    ("eriador", "Eriador", ["turks"]), ("rohan", "Rohan", ["milan"]), ("dale", "Dale", ["scotland"]),
    ("adunaim", "Adunaim", ["russia"]), ("harad", "Harad", ["spain"]), ("rhun", "Rhun", ["venice"]),
    ("thorns", "Thorns", ["byzantium"]), ("dominion", "Angmar", ["portugal"]),
    ("eldar", "Eldar", ["saxons", "denmark", "egypt"]), ("galadhrim", "Noldor (to be shown as Galadhrim)", ["ireland"]),
    ("silvan", "Sindar", ["mongols"]), ("norgebor", "Norgebor", ["moors"]), ("alpenluin", "Altishar-Luin", ["hungary"]),
    ("laconum", "Lacon-Um", ["norway"]), ("svart", "Svartalfar", []),
    ("uruks", "Uruks", ["england"]), ("yrch", "Yrch", ["france"]), ("goblins", "Goblins", ["hre"]),
    ("ondonti", "Ondonti", ["gundabad"]),
]
DACN = {"sicily": "Gondor", "milan": "Rohan", "scotland": "Dale", "turks": "Eriador", "united": "Reunited Kingdom",
        "denmark": "Lindon", "saxons": "Imladris", "ireland": "Lothlorien", "mongols": "Woodland Realm",
        "egypt": "Noldor of Eregion", "norway": "Khazad-dum", "moors": "Erebor", "hungary": "Ered Luin", "venice": "Rhun",
        "spain": "Harad", "russia": "Ar-Adunaim", "portugal": "Angmar", "byzantium": "Dorwinion", "france": "Isengard",
        "england": "Mordor", "hre": "Moria", "gundabad": "Gundabad", "normans": "Blue-Crag", "aztecs": "Dunlendings",
        "teutonic_order": "Enedwaith", "khand": "Khand", "timurids": "Anduin Vale", "poland": "Dol Guldur"}


def units(mod, era_override=None, texts=None):
    """texts = (EDU text, export_units text) to read instead of the files (DaC as it was before a preview)."""
    d = os.path.join(mod, "data")
    disp = {}
    for m in re.finditer(r"\{([^}]+)\}([^\r\n]*)", texts[1] if texts else rd(os.path.join(d, "text", "export_units.txt"), "utf-16")):
        disp.setdefault(m.group(1).strip().lower(), m.group(2).strip())
    pools = collections.Counter(m.lower() for m in re.findall(r'recruit_pool\s+"([^"]+)"', rd(os.path.join(d, "export_descr_buildings.txt"))))
    out = []
    for b in re.split(r"\r?\n(?=type\s)", texts[0] if texts else rd(os.path.join(d, "export_descr_unit.txt"))):
        if not b.startswith("type"):
            continue
        g = lambda k: (re.search(rf"(?m)^{k}[ \t]+([^;\r\n]*)", b) or [0, ""])[1].strip()
        ty = re.match(r"type\s+(.*?)\s*$", b.split("\n")[0]).group(1)
        eras = (era_override or {}).get(ty) or re.findall(r"(?m)^era \d[ \t]+([^\r\n]*)", b)
        home = []
        for e in eras:
            home += [x.strip() for x in e.split(";")[0].split(",") if x.strip() and x.strip() not in home]
        sol = [x.strip() for x in g("soldier").split(",")]
        pri = [x.strip() for x in g("stat_pri").split(",")]
        arm = [x.strip() for x in g("stat_pri_armour").split(",")]
        kind = g("category") + " " + g("class")
        if g("mount"):
            kind += " (" + g("mount") + ")"
        cost = [x.strip() for x in g("stat_cost").split(",")]
        out.append({"type": ty, "name": disp.get(g("dictionary").lower(), ty), "own": [x.strip() for x in g("ownership").split(",") if x.strip()],
                    "home": home, "kind": kind, "men": sol[1] if len(sol) > 1 else "", "atk": pri[0] if pri else "",
                    # the look comes from armour_ug_models (level 0) when present; DaC's soldier line is often a placeholder
                    "arm": "/".join(arm[:3]), "recruit": pools[ty.lower()],
                    "model": next((x.strip() for x in g("armour_ug_models").split(",") if x.strip()), sol[0] if sol else ""),
                    "cat": g("category"), "cls": g("class"), "mount": g("mount"), "engine": g("engine"),
                    "missile": pri[2] if len(pri) > 2 and pri[2] != "no" else "", "pri_attr": g("stat_pri_attr"),
                    "attr": g("attributes"), "cost": int(cost[1]) if len(cost) > 1 and cost[1].isdigit() else 0})
    return out


def cell(s):
    return str(s).replace("|", "/")


def main():
    hidden = json.load(open(os.path.join(HERE, "dac_hide_known.json"))) if os.path.exists(os.path.join(HERE, "dac_hide_known.json")) else {}
    era_over = {t: [re.sub(r"^era \d[ \t]+", "", e).strip() for e in v["era"]] for t, v in hidden.items()}
    ss = units(SS)
    from dac_preview import originals            # DaC as it was before any applied custom-battle preview
    dac = units(DAC, era_over, originals())
    mt = json.load(open(os.path.join(HERE, "dac_ss_matches.json"), encoding="utf-8"))
    L = ["# Middle-earth rosters: SS6.3 vs DaC EUR (2026-11-24)", "",
         "One section per SS6.3 Middle-earth faction. First its current roster, then the matching DaC EUR roster(s).",
         "Fill the last column of either table to mix and match: **Replace with** = the DaC unit whose model this SS6.3 unit "
         "should move to (Phase 1); **Take?** = a DaC unit to add as a new unit (Phase 3).", "",
         "- *Recr* = number of recruit lines in the EDB (0 = spawned only, e.g. bodyguards or script armies).",
         "- *Atk* = primary attack; *Arm* = armour / defence skill / shield.",
         "- *Same model in DaC* / *In SS6.3* = the unit shares its first mesh (or, for DaC, its display name) with the other mod.",
         "- DaC units are listed under their home faction (their custom-battle era lines); garrison copies are left out.",
         "- Tanarukk is left out: it has no DaC counterpart.", ""]
    for fac, title, dfs in MAP:
        rows = [u for u in ss if fac in u["own"] and len(u["own"]) <= 4]
        L += [f"## {title} (`{fac}`)", "", f"### SS6.3 roster ({len(rows)} units)", "",
              "| Unit | Kind | Men | Atk | Arm | Model | Recr | Same model in DaC | Replace with |", "|---|---|---|---|---|---|---|---|---|"]
        for u in rows:
            same = ", ".join(mt["ss_mesh"].get(u["type"], [])) or ""
            L.append(f"| {cell(u['name'])} | {u['kind']} | {u['men']} | {u['atk']} | {u['arm']} | {u['model']} | {u['recruit']} | {cell(same)} | |")
        if not dfs:
            L += ["", "*No DaC counterpart roster.*", ""]
            continue
        for df in dfs:
            seen, drows = set(), []
            for u in dac:
                if df not in u["home"] or "garrison" in u["type"].lower() or (u["name"], u["model"]) in seen:
                    continue
                seen.add((u["name"], u["model"]))
                drows.append(u)
            L += ["", f"### DaC {DACN[df]} (`{df}`, {len(drows)} units)", "",
                  "| Unit | EDU type | Kind | Men | Atk | Arm | Model | In SS6.3 | Take? |", "|---|---|---|---|---|---|---|---|---|"]
            for u in drows:
                m = mt["dac"].get(u["type"])
                ins = ("model: " + ", ".join(m["mesh"]) if m and m["mesh"] else "") + ("; " if m and m["mesh"] and m["name"] else "") + \
                      ("name: " + ", ".join(m["name"]) if m and m["name"] else "")
                L.append(f"| {cell(u['name'])} | {cell(u['type'])} | {u['kind']} | {u['men']} | {u['atk']} | {u['arm']} | {u['model']} | {cell(ins)} | |")
        L.append("")
    open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("wrote", OUT, len(L), "lines")


if __name__ == "__main__":
    main()
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
