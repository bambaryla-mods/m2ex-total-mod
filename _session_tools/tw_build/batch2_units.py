"""TESTWUP batch 2 (user 2026-12-03): the EDU units, names and cards of the batch-2 units (models: batch2_models.py).
Ledger: .superpowers/sdd/2026-12-03-batch2/progress.md.
usage: python batch2_units.py [--dry] | --remove
Idempotent: every run first takes out the units of the previous run (manifest batch2_units.json), then writes them
again. Recruit lines are NOT made here (each feature has its own EDB step); --remove only takes out EDU/text/cards.
backup: data/_backup_tw_batch2_2026-12-03 (EDU, export_units.txt; first run only)."""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
import tw_common as tc
mi = tc.mi
import ep_common as ep
from cw_tiers import TIERS

SD = tc.SD
EDU = os.path.join(SD, "export_descr_unit.txt")
TXT = os.path.join(SD, "text", "export_units.txt")
BACKUP = os.path.join(SD, "_backup_tw_batch2_2026-12-03")
MANIFEST = os.path.join(HERE, "batch2_units.json")
DROP_ATTR = {"general_unit", "general_unit_upgrade", "mercenary_unit", "legionary_name", "free_upkeep_unit"}


def school_average(school, role, tier):
    """like ep.cw_average but one school only (the Elven Refugees follow one school each)"""
    st = ep.edu_stats()
    for r in [role] + ep.ROLE_FALLBACK.get(role, []):
        us = [st[t] for t, (s, rr, ti) in TIERS.items() if s == school and rr == r and ti == tier and t in st]
        if us:
            return {k: round(sum(u[k] for u in us) / len(us)) for k in ep.KEYS}
    return ep.cw_average(role, tier)


def scaled(s, f):
    return {k: max(1, round(v * f)) for k, v in s.items()}


def set_key(b, key, value):
    """replace the first `key` line (value None: drop every `key` line); appended after stat_cost if missing"""
    lines = b.split("\n")
    idx = [i for i, l in enumerate(lines) if (l.split() or [""])[0] == key]
    if value is None:
        return "\n".join(l for i, l in enumerate(lines) if i not in idx)
    new = f"{key:<16} {value}" if len(key) < 16 else f"{key} {value}"
    if idx:
        lines[idx[0]] = new
        for i in reversed(idx[1:]):
            del lines[i]
    else:
        j = max(i for i, l in enumerate(lines) if (l.split() or [""])[0] in ("stat_cost", "stat_mental"))
        lines.insert(j + 1, new)
    return "\n".join(lines)


def get_key(b, key):
    return tc.get(b, key)


def set_stats(b, s, lock=False):
    """s = {atk, chg, arm, dfn, mor}: stat_pri attack/charge, stat_pri_armour armour/defence, stat_mental morale"""
    f = lambda k: [x.strip() for x in get_key(b, k).split(",")]
    pri, arm, men = f("stat_pri"), f("stat_pri_armour"), f("stat_mental")
    pri[0], pri[1] = str(s["atk"]), str(s["chg"])
    arm[0], arm[1] = str(s["arm"]), str(s["dfn"])
    men[0] = str(s["mor"])
    if lock and "lock_morale" not in men:
        men.append("lock_morale")
    if not lock:
        men = [m for m in men if m != "lock_morale"]
    b = set_key(b, "stat_pri", ", ".join(pri))
    b = set_key(b, "stat_pri_armour", ", ".join(arm))
    return set_key(b, "stat_mental", ", ".join(men))


def set_men(b, men):
    sol = [x.strip() for x in get_key(b, "soldier").split(",")]
    sol[1] = str(men)
    return set_key(b, "soldier", ", ".join(sol))


# ---------------------------------------------------------------------------------------------------------------
# unit table. Each spec: type (= dictionary), name, descr, src (TESTWUP type: base block + card), owners,
# soldier (model), ug (armour_ug_models, None = soldier only), officers, men, stats, lock, attrs (+), drop (attrs -),
# keys {line: value} applied last.
# ---------------------------------------------------------------------------------------------------------------
BEST = {"atk": 36, "chg": 24, "arm": 14, "dfn": 16, "mor": 24}      # Bestigor Herd (live EDU 2026-12-03)
D_TROLL = ("Armored trolls of the frozen north, herded into the warbands of the forest hordes. Where the snow lies "
           "deep they take the place of the Bestigors: slower to kill, far harder to bring down.")
D_DAED = ("Daedroths, crocodile-headed brutes of the shores and the swamps. Where the water meets the land the "
          "forest hordes send them in place of the Bestigors: they hit harder and they are easier to wound.")

D_KYN = ("Dremora Kynreeve, the officer caste of the Hell Host. Every general of the Host marches with a guard of them, "
         "and it is a Kynreeve who carries the Host's orders into battle.")
D_ADJ = ("Factotum Adjudicators, clockwork swordsmen of the Duergar forges. They are few, they do not tire, and they do "
         "not break.")
D_ARB = ("Factotum Arbalests, clockwork crossbowmen of the Duergar forges. Their steel bolts pierce plate, and they do "
         "not break.")
D_CON = ("Factotum Conduits, clockwork casters of the Duergar forges. They hurl bolts of bound fire through armour and "
         "flesh, and they do not break.")
D_IMP = ("The Imperfect, colossal clockwork giants of the Duergar forges. Only a handful take the field, and each one "
         "throws men aside like straw. They cannot be broken.")
D_AUR = ("Aurorans, golden-armoured champions bound to the Duergar forges by old magic. They swing great axes, they "
         "are few, and they cannot be broken.")
D_AKH = ("The Akhulahan, a walking engine of the Duergar forges. A few of them tread the battlefield, crushing all "
         "that stands before them. It has no crew to kill and no courage to lose.")
D_MJ = ("Duergar Elven Javelin Thralls. Sea elves taken by the Duergar and broken by dark magic, they fight as the "
        "Duergar militia: a volley of javelins, then the blade.")
D_MA = ("Duergar Elven Archer Thralls. Sea elves taken by the Duergar and broken by dark magic, they shoot for their "
        "masters as the Duergar militia.")
D_MS = ("Duergar Elven Spear Thralls. Sea elves taken by the Duergar and broken by dark magic, they hold the line for "
        "their masters as the Duergar militia.")
DUE_OWN = ["duergar", "slave"]
BEYOND = 1.25                   # "Beyond elite" (user 2026-12-03) = CW elite x 1.25 (no Beyond tier exists in the EDU)
EL = lambda r: ep.cw_average(r, "elite")
MI = lambda r: ep.cw_average(r, "militia")
SEC = lambda a, c, w="sword": f"{a}, {c}, no, 0, 0, melee, melee_blade, piercing, {w}, 25, 1"
# Factotum Conduits: TESTWUP's lighting_bolt needs effect sets SS6.3 lacks -> own projectile on the greek-fire sets
PROJECTILE = """projectile factotum_bolt          ; Duergar Factotum Conduits (tw_build/batch2_units.py 2026-12-03)

effect                  greek_fire_set
end_effect              bullet_impact_ground_set
end_man_effect          greek_fire_man_impact_set
end_package_effect      bullet_impact_wall_set
end_shatter_effect      bullet_impact_ground_set
end_shatter_man_effect  greek_fire_man_impact_set
end_shatter_package_effect      bullet_impact_wall_set

damage          2
radius          0
mass            0.05
accuracy_vs_units       0.02
min_angle       -60
max_angle       40
velocity        90
display         aimed
effect_only
"""

SPECS = [
    dict(type="tw_armored_trolls", name="Armored Trolls", descr=D_TROLL, src="Armoured Trolls", owners=["forest", "slave"],
         soldier="tw_armoured_troll", men=8,
         stats={"atk": 30, "chg": 18, "arm": 22, "dfn": 24, "mor": 24},
         keys={"category": "monster", "class": "heavy", "stat_health": "6, 0",
               "attributes": "sea_faring, can_withdraw, hardy, frighten_foot, frighten_mounted",
               "stat_cost": "2, 1700, 320, 100, 100, 1700, 3, 320"}),
    dict(type="tw_daedroths", name="Daedroths", descr=D_DAED, src="Daedroths", owners=["forest", "slave"],
         soldier="tw_daedroth", men=12,
         stats={"atk": 44, "chg": 30, "arm": 10, "dfn": 10, "mor": 24},
         keys={"category": "monster", "class": "heavy", "stat_health": "4, 0",
               "attributes": "sea_faring, can_withdraw, hardy, frighten_foot, warcry",
               "stat_cost": "2, 1700, 320, 100, 100, 1700, 3, 320"}),
    # --- Hell Host: the generals' unit (Hell Guard / Blood Guard stay as elite guards, no general_unit) ---
    dict(type="tw_dremora_kynreeve", name="Dremora Kynreeve", descr=D_KYN, src="Dremora Kinriv", owners=["hell"],
         soldier="tw_dremora_kinriv", officers=["tw_daedric_general", "ban_warrior_of_chaos"], men=28,
         stats={"atk": 33, "chg": 10, "arm": 36, "dfn": 17, "mor": 31}, attrs=["general_unit"],     # = Hell Guard
         keys={"voice_type": "General", "stat_cost": "1, 720, 155, 100, 100, 720, 1, 720"}),
    # --- Duergar: CW elite at half numbers, unbreakable (Factotums without the apostle officer) ---
    dict(type="tw_factotum_adjudicators", name="Factotum Adjudicators", descr=D_ADJ, src="Factotum Swords",
         owners=DUE_OWN, soldier="tw_factotum_swords", men=30, stats=EL("sword"), lock=True,
         keys={"stat_cost": "2, 3000, 900, 100, 100, 3000, 2, 900"}),
    dict(type="tw_factotum_arbalests", name="Factotum Arbalests", descr=D_ARB, src="Factotum CB",
         owners=DUE_OWN, soldier="tw_factotum_crossbows", men=30, stats=EL("xbow"), lock=True,
         keys={"stat_sec": SEC(EL("sword")["atk"], EL("sword")["chg"]),
               "stat_cost": "2, 3000, 900, 100, 100, 3000, 2, 900"}),
    dict(type="tw_factotum_conduits", name="Factotum Conduits", descr=D_CON, src="Factotum Mage",
         owners=DUE_OWN, soldier="tw_factotum_mage", men=7, stats=EL("gun"), lock=True,
         keys={"stat_pri": f"{EL('gun')['atk']}, {EL('gun')['chg']}, factotum_bolt, 120, 7, missile, "
                           "missile_gunpowder, blunt, spear, 0, 1",
               "stat_sec": SEC(EL("sword")["atk"], EL("sword")["chg"]),
               "stat_cost": "2, 3000, 900, 100, 100, 3000, 2, 900"}),
    # --- Duergar: beyond elite at half numbers, unbreakable ---
    dict(type="tw_imperfect", name="The Imperfect", descr=D_IMP, src="Imperfect", owners=DUE_OWN,
         soldier="tw_imperfect", men=3, stats=scaled(EL("sword"), BEYOND), lock=True,
         keys={"stat_cost": "3, 5000, 1500, 100, 100, 5000, 1, 1500"}),
    dict(type="tw_aurorans", name="Aurorans", descr=D_AUR, src="Aurorians", owners=DUE_OWN,
         soldier="tw_aurorians", men=28, stats=scaled(EL("halberd"), BEYOND), lock=True,
         keys={"stat_cost": "3, 5000, 1500, 100, 100, 5000, 1, 1500"}),
    dict(type="tw_akhulahan", name="Akhulahan", descr=D_AKH, src="Akhulahan", owners=DUE_OWN,
         soldier="tw_invisible_crew", men=2, mount="tw_akhulahan", lock=True,           # 2 crew = 1 engine (x4)
         info="ui/unit_info/duergar/me_crag_troll_engine_info.tga",
         stats={"atk": 0, "chg": 0, "arm": 60, "dfn": 30, "mor": 40},
         keys={"class": "heavy", "stat_health": "20, 40",
               "stat_sec": "90, 45, no, 0, 0, melee, melee_simple, slashing, axe, 0, 1",
               "stat_sec_armour": "50, 30, metal",
               "stat_cost": "4, 10000, 2500, 100, 100, 10000, 1, 2500"}),
    # --- Duergar militia: Maormer thralls ---
    dict(type="tw_thrall_javelins", name="Duergar Elven Javelin Thralls", descr=D_MJ, src="Maormeri MAA Merc",
         owners=DUE_OWN, soldier="tw_maormer_maa", men=64,
         stats=MI("sword"),                                     # javelin volley at the militia sword attack
         keys={"stat_sec": SEC(MI("sword")["atk"], MI("sword")["chg"]),
               "stat_cost": "1, 600, 150, 50, 50, 600, 4, 150"}),
    dict(type="tw_thrall_archers", name="Duergar Elven Archer Thralls", descr=D_MA, src="Maormeri Archers Merc",
         owners=DUE_OWN, soldier="tw_maormer_archers", men=64, stats=MI("bow"),
         keys={"stat_sec": SEC(round(MI("sword")["atk"] * 0.6), 3),
               "stat_cost": "1, 650, 150, 50, 50, 650, 4, 150"}),
    dict(type="tw_thrall_spears", name="Duergar Elven Spear Thralls", descr=D_MS, src="Maormeri Spears Merc",
         owners=DUE_OWN, soldier="tw_maormer_spears", men=64, stats=MI("spear"),
         keys={"stat_cost": "1, 600, 150, 50, 50, 600, 4, 150"}),
]

# --- Elven Refugees (item 8): one colour per school, the school's professional stats, the Polish banner held by the
# captain of their colour (batch2_refugees.py), no Commonwealth officers. Card slot: black/blue = TESTWUP altmer,
# red/green = byzantium. Recruitment: batch2_recruit.py (school castles, REFUGEE_ELF), gate: script ss63/refugees.nut.
REF_SCHOOL = {"black": ("burgher", "Burgensis", "altmer"), "red": ("romanus", "Romanus", "byzantium"),
              "blue": ("polonus", "Polonus", "altmer"), "green": ("britonus", "Britonus", "byzantium")}
REF_UNITS = [  # key, name, TESTWUP source, model base, role, men
    ("swordsmen", "Swordsmen", "Aldmeri Swordsmen", "tw_aldmeri_swordsmen", "sword", 60),
    ("spearmen", "Spearmen", "Aldmeri Halberds", "tw_aldmeri_halberds", "spear", 60),
    ("archers", "Archers", "Aldmeri Archers", "tw_aldmeri_archers", "bow", 60),
    ("cavalry", "Cavalry", "Aldmeri Cavalry", "tw_aldmeri_cavalry", "cav", 30),
]
REF_COST = {"cav": "2, 1400, 350, 100, 100, 1400, 4, 350"}
REF_COST_INF = "2, 900, 250, 100, 100, 900, 4, 250"


def ref_bearer(tag):
    return f"bearer_{'orsin' if tag == 'orc' else 'ald_' + tag}_poland"      # = batch2_refugees.bearer_name


def elven_refugee(colour, key, name, src, model, role, men):
    school, sname, slot = REF_SCHOOL[colour]
    s = school_average(school, role, "prof")
    sw = school_average(school, "sword", "prof")
    keys = {"stat_cost": REF_COST.get(role, REF_COST_INF)}
    if role == "bow":
        keys["stat_sec"] = SEC(round(sw["atk"] * 0.6), 3)
    if role == "cav":
        keys["stat_sec"] = f"{round(s['atk'] * 0.8)}, 3, no, 0, 0, melee, melee_blade, slashing, axe, 25, 1"
    descr = (f"Elven Refugee {name}. Elves driven from their homes took service with the Commonwealth, and this company "
             f"has been drilled in the manner of the {sname} school. Few in number, they come only to the castles of "
             f"that school, and only once the Commonwealth has met the elves.")
    return dict(type=f"tw_elf_ref_{key}_{colour}", name=f"Elven Refugee {name}", descr=descr, src=src,
                owners=["commonwealth"], soldier=f"{model}_{colour}", officers=[ref_bearer(colour)], men=men,
                stats=s, keys=keys, slot=slot, **({"mount": "elven horse"} if role == "cav" else {}))


ORC_UNITS = [  # type, name, TESTWUP source, model, role, men, extra keys
    ("tw_orc_ref_warriors", "Warriors", "Orsinium Warriors", "tw_orsinium_warriors", "sword", 60, {}),
    ("tw_orc_ref_berserkers", "Berserkers", "Orsinium Heavy Warriors", "tw_orsinium_heavy_warriors", "halberd", 60, {}),
    ("tw_orc_ref_halberdiers", "Halberdiers", "Orsinium Halberds", "tw_orsinium_halberds", "halberd", 60, {}),
    ("tw_orc_ref_guard", "Guard", "Orsinium Bodyguard", "tw_orsinium_bodyguard", "sword", 30, {}),
    ("tw_orc_ref_crossbowmen", "Crossbowmen", "Orsinium Warriors", "tw_orsinium_xbow", "xbow", 60, {"class": "missile"}),
]


def orc_refugee(typ, name, src, model, role, men, extra):
    s = school_average("polonus", role, "prof")
    sw = school_average("polonus", "sword", "prof")
    keys = dict(extra, stat_cost=REF_COST_INF)
    if role == "xbow":
        keys["stat_pri"] = (f"{s['atk']}, {s['chg']}, steel_crossbow_bolt, 160, 25, missile, missile_mechanical, "
                            "piercing, none, 25, 1")
        keys["stat_pri_attr"] = "no"
        keys["stat_sec"] = SEC(round(sw["atk"] * 0.6), 3)
        keys["stat_pri_armour"] = f"{s['arm']}, {s['dfn']}, 0, metal"        # the shield went for the crossbow
    descr = (f"Orc Refugee {name}. Orcs who turned their backs on the warbands and came to the Commonwealth for bread "
             f"and a lord. They fight in the Polonus manner, a few companies at a time, in any castle of the "
             f"Commonwealth - once it has met the orcs.")
    return dict(type=typ, name=f"Orc Refugee {name}", descr=descr, src=src, owners=["commonwealth"], soldier=model,
                officers=[ref_bearer("orc")], men=men, stats=s, keys=keys)


SPECS += [elven_refugee(c, *u) for c in REF_SCHOOL for u in REF_UNITS]
SPECS += [orc_refugee(*u) for u in ORC_UNITS]
REFUGEES = {"elf": {c: [f"tw_elf_ref_{u[0]}_{c}" for u in REF_UNITS] for c in REF_SCHOOL},
            "elf_school": {c: REF_SCHOOL[c][0] for c in REF_SCHOOL},
            "orc": [u[0] for u in ORC_UNITS]}


def build(spec):
    b = tc.blocks()[spec["src"]].replace("\r\n", "\n")
    out = []
    for l in b.split("\n"):
        key = (l.split() or [""])[0]
        if re.match(r"(era \d|info_pic_dir|card_pic_dir|;)", l.strip()) or key in ("officer", "armour_ug_models",
                                                                                     "armour_ug_levels"):
            continue
        out.append(l)
    while out and not out[-1].strip():
        out.pop()
    b = "\n".join(out)
    typ = spec["type"]
    b = set_key(b, "type", typ)
    b = set_key(b, "dictionary", f"{typ}      ; TESTWUP {spec['src']} (tw_build/batch2_units.py 2026-12-03)")
    sol = [x.strip() for x in get_key(b, "soldier").split(",")]
    sol[0] = spec["soldier"]
    b = set_key(b, "soldier", ", ".join(sol))
    if spec.get("men"):
        b = set_men(b, spec["men"])
    at = [a for a in tc.nums(get_key(b, "attributes")) if a and a not in DROP_ATTR and a not in spec.get("drop", [])]
    at += [a for a in spec.get("attrs", []) if a not in at]
    b = set_key(b, "attributes", ", ".join(at))
    if spec.get("stats"):
        b = set_stats(b, spec["stats"], spec.get("lock", False))
    b = set_key(b, "ownership", ", ".join(spec["owners"]))
    for k, v in spec.get("keys", {}).items():
        b = set_key(b, k, v)
    # officers right after the soldier line; armour upgrades before ownership (the EDU's usual order)
    lines = b.split("\n")
    si = next(i for i, l in enumerate(lines) if l.startswith("soldier"))
    for o in reversed(spec.get("officers", [])):
        lines.insert(si + 1, f"officer          {o}")
    oi = next(i for i, l in enumerate(lines) if l.startswith("ownership"))
    ug = spec.get("ug") or [spec["soldier"]]
    lines[oi:oi] = [f"armour_ug_levels {', '.join(str(i) for i in range(len(ug)))}",
                    f"armour_ug_models {', '.join(ug)}"]
    if spec.get("mount"):
        b2 = "\n".join(lines)
        b2 = set_key(b2, "mount", spec["mount"])
        lines = b2.split("\n")
    return "\n".join(lines)


RENDERED = os.path.join(os.path.dirname(HERE), "unit_cards", "installed", "data", "ui")


def rendered(card):
    """True when unit_cards/build_cards.py installed a card rendered from the unit's model at this path: a re-run
    must not put the TESTWUP copy back over it"""
    rel = os.path.relpath(card, os.path.join(SD, "ui"))
    return os.path.exists(os.path.join(RENDERED, os.path.splitext(rel)[0] + ".png"))


def cards(spec):
    """{dst: src}: the TESTWUP card (first owner's slot, else slave) into every owner's folder (not slave)."""
    dic = tc.get(tc.blocks()[spec["src"]], "dictionary")
    uc, ic = mi.card_paths(tc.TW_MOD, dic, spec.get("slot", "slave"))
    out = {}
    for f in spec["owners"]:
        if f == "slave":
            continue
        out[os.path.join(SD, "ui", "units", f, f"#{spec['type']}.tga")] = spec.get("card") or uc
        if not (ic and os.path.exists(ic)) and spec.get("info"):
            ic = os.path.join(SD, spec["info"])          # the source mod has no info picture
        out[os.path.join(SD, "ui", "unit_info", f, f"{spec['type']}_info.tga")] = ic
    return out


def text(spec):
    d = spec["descr"]
    short = d.split(". ")[0].rstrip(".") + "."
    return [(spec["type"], spec["name"]), (spec["type"] + "_descr", d), (spec["type"] + "_descr_short", short)]


def strip_previous(edu, t):
    if not os.path.exists(MANIFEST):
        return edu, t, []
    M = json.load(open(MANIFEST))
    parts = re.split(r"(\r?\n)(?=type\s)", edu)
    keep = [p for p in parts if not (re.match(r"type\s+(\S+)", p) and re.match(r"type\s+(\S+)", p).group(1) in M["types"])]
    edu = "".join(keep)
    keys = set(M["types"])
    t = "".join(l for l in t.splitlines(True)
                if not (re.match(r"\{([^}]+)\}", l) and re.sub(r"_descr(_short)?$", "", re.match(r"\{([^}]+)\}", l).group(1)) in keys))
    return edu, t, M.get("cards", [])


def apply(dry):
    edu = tc.rd(EDU)
    t = open(TXT, encoding="utf-16", newline="").read()
    edu, t, old_cards = strip_previous(edu, t)
    have = {m.group(1) for m in re.finditer(r"(?m)^type\s+(\S.*?)\s*$", edu)}
    dup = [s["type"] for s in SPECS if s["type"] in have]
    blocks = [build(s) for s in SPECS]
    if dry:
        for b in blocks:
            print(b, "\n")
        print("dup", dup)
        return
    assert not dup, dup
    os.makedirs(BACKUP, exist_ok=True)
    for p in (EDU, TXT):
        dst = os.path.join(BACKUP, os.path.basename(p))
        if not os.path.exists(dst):
            shutil.copy2(p, dst)
    nl = "\r\n" if "\r\n" in edu else "\n"
    edu = edu.rstrip("\r\n") + nl + nl + "".join(b.replace("\n", nl) + nl + nl for b in blocks)
    open(EDU, "w", encoding="latin-1", newline="").write(edu)
    t = t.rstrip("\r\n") + "\r\n" + "".join("{" + k + "}" + v + "\r\n" for s in SPECS for k, v in text(s))
    open(TXT, "w", encoding="utf-16", newline="").write(t)
    if os.path.exists(TXT + ".strings.bin"):
        os.remove(TXT + ".strings.bin")
    for c in old_cards:
        if os.path.exists(c) and not rendered(c):
            os.remove(c)
    copied = []
    for s in SPECS:
        for dst, src in cards(s).items():
            if rendered(dst) and os.path.exists(dst):     # keep the installed render (review 2026-12-03)
                copied.append(dst)
            elif src and os.path.exists(src):
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)
                copied.append(dst)
    json.dump({"types": [s["type"] for s in SPECS], "cards": copied}, open(MANIFEST, "w"), indent=1)
    projectile(True)
    print(f"applied {len(SPECS)} units, {len(copied)} cards")


def projectile(add):
    """the factotum_bolt projectile block (appended once; --remove cuts it)"""
    p = os.path.join(SD, "descr_projectile.txt")
    s = tc.rd(p)
    nl = "\r\n" if "\r\n" in s else "\n"
    blk = PROJECTILE.replace("\n", nl)
    has = re.search(r"(?m)^projectile factotum_bolt\b", s) is not None
    if add and not has:
        if not os.path.exists(os.path.join(BACKUP, "descr_projectile.txt")):
            shutil.copy2(p, os.path.join(BACKUP, "descr_projectile.txt"))
        new = s.rstrip("\r\n") + nl + nl + blk
        open(p, "w", encoding="latin-1", newline="").write(new)
    elif not add and has:
        new = s.replace(nl + nl + blk, "")
        assert "factotum_bolt" not in new, "projectile block changed by hand: cut it manually"
        open(p, "w", encoding="latin-1", newline="").write(new)


def remove():
    edu = tc.rd(EDU)
    t = open(TXT, encoding="utf-16", newline="").read()
    edu, t, old_cards = strip_previous(edu, t)
    open(EDU, "w", encoding="latin-1", newline="").write(edu)
    open(TXT, "w", encoding="utf-16", newline="").write(t)
    if os.path.exists(TXT + ".strings.bin"):
        os.remove(TXT + ".strings.bin")
    for c in old_cards:
        if os.path.exists(c):
            os.remove(c)
    os.remove(MANIFEST)
    projectile(False)
    print("removed")


if __name__ == "__main__":
    remove() if "--remove" in sys.argv else apply("--dry" in sys.argv)
