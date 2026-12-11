"""Europa Individa's own roster (plan Task 8, 2026-11-23; spec docs/features/2026-11-23-europa-protectorates-design.md A1).
usage: python europa_roster.py [--dry]      backup: data/_backup_europa_roster_2026-11-23

17 units on MEDM_1185 / CRPFR models (one model chain per unit, the user's picks), Europa-only (ownership europa, slave).
- Each unit PAIRS with the European unit it replaces: that unit's ORIGINAL Europa recruit lines (from the Task 6 backup)
  give its buildings/levels, and its EDU block is the template (projectile, mount, sounds, formation).
- Stats one step below the CW, per role: elite = CW prof average, prof = CW militia average, militia = 40/56 of that.
- Officers: the source country's big flag (flag_knightfit_<key>, country_flags.EUROPA) replaces banner_europa.
- Halberdiers ("give them a pike") and Veteran Pikemen get pikes via polearm_swap (needs the user's look, Task 4 gate)."""
import os, re, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "unit_models"))
from ep_common import cw_average, scale_to, score, slug
from europa_mercs import _set_nums
from country_flags import EUROPA as FLAG_OF

SD = os.path.abspath(os.path.join(HERE, "..", "data"))
BK = os.path.join(SD, "_backup_europa_roster_2026-11-23")
ORIG_EDB = os.path.join(SD, "_backup_europa_mercs_2026-11-23", "export_descr_buildings.txt")
DEST = "unit_models/_Units/europa_roster"
FACS = ["europa", "slave", "merc"]
M, C = "MEDM_1185", "CRPFR"
# (name, tier, cw role, placement pair, template override, [(mod, model, slot)], convert, flag country, card (mod, dict, slot))
ROSTER = [
    ("Levy Spearmen", "militia", "spear", "European Spear Militia", None, [(M, "italian_militia_ugp", "venice")], None, "venice", (M, "Urban_Spear_Militia", "venice")),
    ("Levy Archers", "militia", "bow", "European Levy Archers", None, [(M, "Peasant_Archers", "portugal")], None, "milan", (M, "Peasant_Archers", "portugal")),
    ("Town Crossbowmen", "militia", "xbow", "European Crossbowmen", None, [(M, "Crossbow_Militia", "portugal"), (M, "Crossbow_Militia_ug1", "portugal")], None, "milan", (M, "Urban_Crossbow_Militia", "portugal")),
    ("Light Horse", "militia", "cav", "European Mounted Sergeants", None, [(M, "Hobilars", "toul")], None, "toulouse", (M, "Tolouse_Horsemen", "toul")),
    ("Swordsmen", "militia", "sword", "European Sword Militia", None, [(M, "light_men_at_armn", "sicily")], None, "sicily", (M, "Swordsmen_Militia", "sicily")),
    ("Men-at-Arms", "prof", "sword", "European Men-at-Arms", None, [(M, "light_men_at_armn", "spain"), (M, "sergeant_infantr26", "spain"), (M, "sergeant_infantr32", "spain")], None, "castile", (M, "Sergeant_Infantry", "spain")),
    ("Sergeant Spearmen", "prof", "spear", "European Spearmen", None, [(M, "Sergeant_Spearmen", "papal_states"), (M, "Sergeant_Spearmen_ug1", "papal_states"), (M, "armored_sergeant9", "papal_states")], None, "papal_states", (M, "Sergeant_Spearmen", "papal_states")),
    ("Halberdiers", "prof", "spear", "European Halberdiers", "European Pikemen", [(M, "Sergeant_Spearmen", "hre"), (M, "armored_sergeant9", "hre")], "pike", "hre", (M, "Sergeant_Spearmen", "hre")),
    ("Pavise Crossbowmen", "prof", "xbow", "European Pavise Crossbowmen", None, [(M, "pavise_crossbow_militi2", "portugal")], None, "milan", (M, "Pavise_Crossbow_Militia", "slave")),
    ("Bowmen", "prof", "bow", "European Longbowmen", None, [(M, "Longbowmen", "england"), (M, "longbowmen_ug1", "england")], None, "england", (M, "Longbowmen", "england")),
    ("Mounted Sergeants", "prof", "cav", "European Cavalry Retainers", None, [(M, "vuscarls", "denmark")], None, "denmark", (M, "Viking_Karls", "denmark")),
    ("Mounted Crossbowmen", "prof", "cav_missile", "European Mounted Crossbowmen", None, [(M, "Mounted_Crossbowmen", "aragon"), (M, "Mounted_Crossbowmen_ug1", "aragon")], None, "aragon", (M, "Mounted_Crossbowmen", "aragon")),
    ("Foot Knights", "elite", "sword", "European Foot Knights", None, [(M, "dismounted_mailed_knights", "spain"), (M, "dismounted_feudal_knights", "spain"), (M, "dismounted_feudal_knights_ug1", "spain")], None, "spain", (M, "Dismounted_Feudal_Knights", "spain")),
    ("Two-Handed Swordsmen", "elite", "sword", "European Two-Handed Swordsmen", None, [(M, "Forlorn_Hope", "hre"), (M, "Forlorn_Hope_ug1", "hre")], None, "hre", (M, "Forlorn_Hope", "hre")),
    ("Veteran Pikemen", "elite", "spear", "European Landsknecht Pikemen", None, [(M, "dismounted_mailed_knights", "sicily")], "pike", "sicily", (M, "Dismounted_Mailed_Knights", "sicily")),
    ("Knights", "elite", "cav", "European Feudal Knights", None, [(M, "Mailed_Knights", "france"), (M, "newmounted_feudal_knight5", "france")], None, "france", (M, "Feudal_Knights", "france")),
    ("Heavy Knights", "elite", "cav", "European Mailed Knights", None, [(C, "gothic_knights", "hre")], None, "hre", (C, "Gothic_Knights", "hre")),
]
model_name = lambda mod, model, slot: f"eur_{slug(model)}_{slug(slot)}"   # eur_: eu_* are the older mixed-unit sources (different meshes)
rd = lambda p, e="latin-1": open(p, encoding=e, newline="").read()


def blocks(edu):
    return {re.match(r"type\s+(.*?)\s*$", b.split("\n")[0]).group(1): b
            for b in re.split(r"\r?\n(?=type\s)", edu) if re.match(r"type\s", b)}


def stats_for(role, tier):
    mil = cw_average(role, "militia")
    return {"elite": cw_average(role, "prof"), "prof": mil, "militia": scale_to(mil, round(score(mil) * 40 / 56))}[tier]


def plan():
    edu = rd(os.path.join(SD, "export_descr_unit.txt"))
    B = blocks(edu)
    nl = "\r\n" if "\r\n" in edu else "\n"
    orig_edb = rd(ORIG_EDB)
    units = []
    for name, tier, role, pair, tmpl, srcs, conv, flag, card in ROSTER:
        ty, dic = f"Europa {name}", "Europa_" + re.sub(r"[^A-Za-z0-9]+", "_", name)
        models = [model_name(*s) + (f"_{conv}" if conv else "") for s in srcs]
        b = B[tmpl or pair]
        lv = re.search(r"(?m)^armour_ug_levels\s+([^;\r\n]*)", b).group(1).split(",")
        models += [models[-1]] * (len(lv) - len(models))
        models = models[:len(lv)]
        b = re.sub(r"(?m)^type\s+.*$", f"type             {ty}", b, count=1)
        b = re.sub(r"(?m)^dictionary\s+.*$", f"dictionary       {dic}      ; {name} (Europa Individa)", b, count=1)
        b = re.sub(r"(?m)^(soldier\s+)[^,]+", lambda m: m.group(1) + models[0], b, count=1)
        b = re.sub(r"(?m)^officer\s+banner_europa\s*$", f"officer          flag_knightfit_{FLAG_OF[flag]}", b)
        if not re.search(r"(?m)^officer\s+flag_knightfit_", b):
            b = re.sub(r"(?m)^(soldier\s+[^\r\n]*\r?\n)", lambda m: m.group(1) + f"officer          flag_knightfit_{FLAG_OF[flag]}{nl}", b, count=1)
        b = re.sub(r"(?m)^ownership\s+.*$", "ownership        europa, slave", b, count=1)
        b = re.sub(r"(?m)^armour_ug_models\s+.*$", "armour_ug_models " + ", ".join(models), b, count=1)
        b = re.sub(r"(?m)^(attributes\s+)(.*)$", lambda m: m.group(1) + ", ".join(
            a.strip() for a in m.group(2).split(";")[0].split(",") if a.strip() not in ("mercenary_unit", "no_custom")), b, count=1)
        st = stats_for(role, tier)
        for key, iv in (("stat_pri", [(0, st["atk"]), (1, st["chg"])]), ("stat_pri_armour", [(0, st["arm"]), (1, st["dfn"])]),
                        ("stat_mental", [(0, st["mor"])])):
            b = re.sub(r"(?m)^%s\s+[^\r\n]*" % key, lambda mm: _set_nums(mm.group(0), iv), b, count=1)
        n = len(re.findall(r'(?m)^[ \t]*recruit_pool\s+"%s"[^\r\n]*factions \{ europa, \}' % re.escape(pair), orig_edb))
        units.append(dict(type=ty, dic=dic, name=name, tier=tier, role=role, pair=pair, edu=b.rstrip("\r\n"), models=models,
                          sources=srcs, convert=conv, card=card, pair_lines=n))
    # EDB: the original (pre-Task-6) text, each pair's Europa line renamed to its roster unit, every other European
    # Europa line dropped (exactly what Task 6 removed)
    by_pair = {u["pair"]: u["type"] for u in units}

    def sub(m):
        pair = m.group(2)
        return m.group(0).replace(f'"{pair}"', f'"{by_pair[pair]}"', 1) if pair in by_pair else ""
    edb = re.sub(r'(?m)^([ \t]*recruit_pool\s+"(European [^"]+)"[^\r\n]*factions \{ europa, \}[^\r\n]*\r?\n)', sub, orig_edb)
    return {"units": units, "edb": edb, "edu_tail": nl + nl + "; ===== Europa Individa roster (europa_roster.py, 2026-11-23) =====" + nl +
            (nl + nl).join(u["edu"] for u in units) + nl + nl}


def main(dry):
    import medm_import as mi
    P = plan()
    for u in P["units"]:
        print(f"{u['type']:32} {u['tier']:8} {u['role']:12} lines {u['pair_lines']:3}  models {', '.join(dict.fromkeys(u['models']))}")
    files, warn, entries, seen = {}, [], [], set()
    for u in P["units"]:
        for s in u["sources"]:
            nm = model_name(*s)
            if nm not in seen:
                seen.add(nm); entries.append(mi.import_model(s[0], s[1], s[2], nm, FACS, DEST, files, warn))
    for w in warn:
        print("  warn:", w)
    from modeldb import parse as _parse                  # re-runnable: skip models a previous run already installed
    have = {e["name"].lower() for e in _parse(rd(os.path.join(SD, "unit_models", "battle_models.modeldb")))[2]}
    skipped = [e["name"] for e in entries if e["name"].lower() in have]
    entries = [e for e in entries if e["name"].lower() not in have]
    if skipped:
        print(f"  {len(skipped)} models already installed, skipped")
    c2 = mi.install(entries, files, BK, dry)
    print(f"modeldb: +{len(entries)} imported -> {c2}")
    if dry:
        print("DRY RUN (conversions, EDU, EDB, text and cards are written only for real)"); return
    import polearm_swap
    from modeldb import parse
    stage, custom = os.path.join(BK, "stage"), os.path.join(SD, "unit_models", "_Units", "ss63_custom")
    E = {e["name"]: e for e in parse(rd(os.path.join(SD, "unit_models", "battle_models.modeldb")))[2]}
    conv_entries = []
    for u in P["units"]:
        for s in (u["sources"] if u["convert"] else []):
            src = model_name(*s)
            out = f"{src}_{u['convert']}"
            if out in E or any(e["name"] == out for e in conv_entries):
                continue
            man = polearm_swap.convert(src, u["convert"], out, stage, faction="europa")
            for f in os.listdir(stage):
                if f.startswith(out):
                    shutil.copy2(os.path.join(stage, f), os.path.join(custom, f))
            conv_entries.append({"name": out, "flag": E[src]["flag"], "lods": [(man["mesh"], 1000000)],
                                 "tex": [(f, man["body"][0], man["body"][1], "") for f in FACS],
                                 "att": [(f, man["att"][0], man["att"][1], 0) for f in FACS],
                                 "mounts": [man["mount"]], "torch": E[src]["torch"]})
    if conv_entries:
        print("modeldb: +", len(conv_entries), "converted ->", mi.install(conv_entries, {}, BK, False))
    os.makedirs(BK, exist_ok=True)
    for p, e in ((os.path.join(SD, "export_descr_unit.txt"), "latin-1"), (os.path.join(SD, "export_descr_buildings.txt"), "latin-1"),
                 (os.path.join(SD, "text", "export_units.txt"), "utf-16")):
        b = os.path.join(BK, os.path.basename(p))
        if not os.path.exists(b):
            shutil.copy2(p, b)
    edu = rd(os.path.join(SD, "export_descr_unit.txt"))
    open(os.path.join(SD, "export_descr_unit.txt"), "w", encoding="latin-1", newline="").write(edu.rstrip("\r\n") + P["edu_tail"])
    open(os.path.join(SD, "export_descr_buildings.txt"), "w", encoding="latin-1", newline="").write(P["edb"])
    t = rd(os.path.join(SD, "text", "export_units.txt"), "utf-16")
    tier_word = {"militia": "militia", "prof": "professional", "elite": "elite"}
    add = []
    for u in P["units"]:
        add += [f"{{{u['dic']}}}{u['name']}",
                f"{{{u['dic']}_descr}}Europa Individa {tier_word[u['tier']]} regiment: {u['name']}.",
                f"{{{u['dic']}_descr_short}}Europa Individa {tier_word[u['tier']]} regiment."]
    open(os.path.join(SD, "text", "export_units.txt"), "w", encoding="utf-16", newline="").write(t.rstrip("\r\n") + "\n" + "\n".join(add) + "\n")
    for u in P["units"]:
        uc, ic = mi.card_paths(*u["card"])
        for src, sub, pat in ((uc, "units", "#%s.tga"), (ic, "unit_info", "%s_info.tga")):
            d = os.path.join(SD, "ui", sub, "europa")
            if src:
                os.makedirs(d, exist_ok=True); shutil.copy2(src, os.path.join(d, pat % u["dic"]))
            else:
                print("  no card:", sub, u["type"])
    print("written; backup", BK)


if __name__ == "__main__":
    main("--dry" in sys.argv)
