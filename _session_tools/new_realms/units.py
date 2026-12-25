"""Units of the two new realms (spec "Rosters"): who keeps, who changes name or owner, the 21 new units, what leaves the game.
usage: python -m new_realms.units [--apply]       EDU, export_units, model rows, small cards (placeholder), tags
Then: stat_generator --write --force, infantry_mass.py --apply, unit_cards, gen_army_sort, gen_recruit_filter.
Re-runnable: a unit already in place keeps its generated numbers, only the fields named here are put back."""
import json, os, re, shutil, sys
from . import common as C
from . import models as M
sys.path.insert(0, os.path.join(C.ST, "unit_models"))
import modeldb

NUM, SUD, CW = "numeriil", "sudmerigo", "commonwealth"
TAGS = os.path.join(C.HERE, "tags.json")
GUI = os.path.join(os.path.dirname(C.SS), "Medieval2-GUI-Toolkit", "config", "tag_prefill.json")

# ------------------------------------------------------------------------------------------------ shown texts
D_MIL = ("The militia of Numeriil. Every town of the Republic keeps a muster roll and an armoury, and its men drill on market "
         "days in the colours of their own town. They hold the river forts until the Soldiers come up.")
D_SOL = ("The standing army of Numeriil, in heavy plate made for fighting orcs at arm's length. The men sign on for ten years, "
         "and the Republic pays them on time, which is more than most kings can say.")
D_REP = ("The Republican Guard, raised from the old families of the Ohio valley. They swear their oath to the Republic and to no "
         "man in it, and the First Consul has to ask them politely.")
D_CAS = ("Legionaries from the Pacific coast, who marched south when their country fell and sold their drill to the Crown of "
         "Sudmerigo. They train the militia of the coast in the old way: shield, short sword and a steady line.")
D_ELF = ("Elves who lost their woods and came ashore in Sudmerigo. The Crown asked them no questions. Four houses serve in one "
         "company, each still in the colour of its own armour.")
D_ORC = ("Orcs who walked away from the warbands and kept walking until they reached the sea. Sudmerigo gave them land and a "
         "fixed wage. They are the only orcs on the coast who pay taxes, and they complain about it like everyone else.")
D_DWF = ("Dwarves whose halls were taken from them. The Crown of Sudmerigo gave them a hill to dig in, and they pay for it the "
         "way dwarves pay for things, in full.")
D_DUE = ("Refugees of the Duergar, from the deep forges where the soot never leaves the skin. The Duergar count everything "
         "twice and forgive nothing, and these are the ones who came out wrong in the count.")
D_OND = ("The men of old Ondonti, driven out when the orcs took their country. They crossed the sea with their armour and their "
         "horses, and the Crown of Sudmerigo made them its household troops.")
D_ENE = ("Eneidain who would not serve the new lords when their realms broke apart, and who trained with Commonwealth officers "
         "instead. They keep their own harness and fight with Commonwealth arms.")

T_MIL = dict(species="commonwealth", nation="Numeriil", homeland="rural", social="citizen", kind="militia", level="recruit",
             armour="chainmail", helmet="half")                 # level, armour, helmet: the user's own tags on the Sejm Levy
T_SOL = dict(species="commonwealth", nation="Yrch Stomper", homeland="rural", social="soldier", kind="professional",
             level="veteran", armour="halfplate", helmet="full")
T_REP = dict(species="commonwealth", nation="Republican", homeland="rural", social="noble", kind="oldguard", level="veteran",
             armour="halfplate", helmet="full")
T_CAS = dict(species="commonwealth", nation="Cascadian", homeland="forest", social="citizen", kind="militia", level="veteran",
             armour="lamellar", helmet="full")
T_OND = dict(species="northmen", nation="Ondonti Remnant", homeland="steppes", social="noble", kind="oldguard", level="veteran",
             armour="plate", helmet="half")
T_ELF = dict(species="elves", nation="Elves", homeland="forest", social="soldier", kind="professional", level="veteran",
             armour="halfplate", helmet="full")
T_ORC = dict(species="orcs", nation="Orsimer", homeland="forest", social="soldier", kind="professional", level="professional",
             armour="halfplate", helmet="full")


def unit(typ, name, text, tags, short=None, base=None, mix=None, model=None, ug=None, **keys):
    """base: EDU type a new unit's block is copied from. mix: the eight looks (model prefix) or a list of models in one
    unit. model/ug: soldier model, armour upgrade models. keys: EDU fields set here (stat_* only at creation)."""
    return dict(typ=typ, name=name, text=text, tags=tags, short=short, base=base, mix=mix, model=model, ug=ug, keys=keys)


LOOKS = list(M.GUARDS)
MIX = lambda kind: [f"num_mil_{kind}_{k}" for k in LOOKS]
ELVES = lambda kind: [f"tw_aldmeri_{kind}_{c}" for c in ("black", "red", "blue", "green")]
FOOT = "sea_faring, hide_forest, hardy, can_withdraw, free_upkeep_unit"
RIDE = "sea_faring, hide_forest, hardy, can_withdraw, can_formed_charge, free_upkeep_unit"
SPEAR = {"stat_pri": "8, 3, no, 0, 0, melee, melee_blade, piercing, spear, 25, 1", "stat_pri_attr": "light_spear, spear_bonus_4",
         "class": "spearmen", "banner faction": "main_spear"}
HALBERD = {"stat_pri_attr": "ap, spear_bonus_4", "attributes": FOOT, "formation": "1.2, 1.2, 2.4, 2.4, 4, square"}
SWORD2 = "8, 3, no, 0, 0, melee, melee_blade, piercing, sword, 25, 1"
AXE2 = "8, 3, no, 0, 0, melee, melee_blade, slashing, axe, 25, 1.2"
NO2 = "0, 0, no, 0, 0, no, melee_simple, blunt, none, 25, 1"
XBOW = {"attributes": FOOT, "formation": "1.2, 1.2, 2.4, 2.4, 2, square", "banner faction": "main_missile"}
LIGHT = {"class": "light", "attributes": RIDE, "formation": "2, 4.4, 3, 6, 2, square, wedge", "move_speed_mod": "1.2",
         "stat_sec": NO2, "stat_sec_attr": "no"}
LIGHT_SWORD = {**LIGHT, "stat_pri": "8, 4, no, 0, 0, melee, melee_blade, piercing, sword, 25, 1", "stat_pri_attr": "no"}
HX, XX, BX, SX, CX = "ene_ref_halberdiers", "ene_ref_crossbowmen", "tw_cascadian_legion_archers", "tw_republican_guard", "tw_yrch_stomper_plate_cavalry"

NUMERIIL = {
    "militia": [
        unit("tw_sejm_levy_infantry", "Numeriilic Militia Swordsmen", D_MIL, T_MIL, weapon="melee_blade, piercing, sword, 25, 1", attributes=FOOT),
        unit("num_mil_spearmen", "Numeriilic Militia Spearmen", D_MIL, T_MIL, base="tw_sejm_levy_infantry", mix=MIX("spear"), **SPEAR, attributes=FOOT,
             stat_pri_armour="4, 1, 3, leather"),
        unit("num_mil_halberdiers", "Numeriilic Militia Halberdiers", D_MIL, T_MIL, base=HX, mix=MIX("halb"), **HALBERD, soldiers="86, 0, 1.6",
             stat_pri_armour="4, 1, 0, leather"),
        unit("tw_sejm_levy_archers", "Numeriilic Militia Bowmen", D_MIL, T_MIL),
        unit("num_mil_crossbowmen", "Numeriilic Militia Crossbowmen", D_MIL, T_MIL, base=XX, mix=MIX("xbow"), **XBOW, soldiers="86, 0, 0.8",
             stat_pri="9, 1, crossbow_bolt, 130, 20, missile, missile_mechanical, piercing, none, 25, 1", stat_sec=AXE2,
             stat_sec_attr="ap", stat_pri_armour="4, 1, 0, leather"),
        unit("num_mil_light_cavalry", "Numeriilic Militia Light Cavalry", D_MIL, T_MIL, base="tw_sejm_levy_patrolmen", mix=MIX("axerider"), **LIGHT,
             mount="mixed northmen light cavalry", stat_pri="6, 4, no, 0, 0, melee, melee_blade, slashing, axe, 25, 1.2", stat_pri_attr="ap"),
        unit("tw_sejm_levy_patrolmen", "Numeriilic Militia Heavy Cavalry", D_MIL, T_MIL, **{"class": "heavy"}),
    ],
    "professional": [
        unit("tw_yrch_stompers", "Numeriilic Soldiers (Swords)", D_SOL, T_SOL),
        unit("num_sol_spearmen", "Numeriilic Soldiers (Spears)", D_SOL, T_SOL, base="tw_yrch_stompers", model="num_sol_spear", **SPEAR),
        unit("num_sol_halberdiers", "Numeriilic Soldiers (Halberds)", D_SOL, T_SOL, base=HX, model="num_sol_halb", **HALBERD),
        unit("tw_yrch_stomper_plate_warriors", "Numeriilic Soldiers (Great Axes)", D_SOL, T_SOL),
        unit("num_sol_archers", "Numeriilic Soldiers (Bows)", D_SOL, T_SOL, base=BX, model="num_sol_bow", attributes=FOOT,
             stat_pri="9, 1, arrow, 135, 25, missile, missile_mechanical, piercing, none, 25, 1", stat_sec=SWORD2, stat_sec_attr="no"),
        unit("num_sol_crossbowmen", "Numeriilic Soldiers (Crossbows)", D_SOL, T_SOL, base=XX, model="num_sol_xbow", **XBOW, stat_sec=SWORD2),
        unit("num_sol_light_cavalry", "Numeriilic Soldiers (Light Cavalry)", D_SOL, T_SOL, base=CX, model="num_sol_lightcav", **LIGHT_SWORD,
             mount="mixed northmen light cavalry"),
        unit("tw_yrch_stomper_plate_cavalry", "Numeriilic Soldiers (Heavy Cavalry)", D_SOL, dict(T_SOL, armour="plate")),
    ],
    "elite": [
        unit("tw_republican_guard", "Republican Guard", D_REP, T_REP),
        unit("tw_republican_guard_pikemen", "Republican Guard Pikemen", D_REP, T_REP),
        unit("num_rep_halberdiers", "Republican Guard Halberdiers", D_REP, T_REP, base=HX, model="num_rep_halb", **HALBERD),
        unit("tw_republican_guard_archers", "Republican Guard Archers", D_REP, T_REP),
        unit("num_rep_crossbowmen", "Republican Guard Crossbowmen", D_REP, T_REP, base=XX, model="num_rep_xbow", **XBOW, stat_sec=SWORD2),
        unit("num_rep_light_cavalry", "Republican Guard Light Cavalry", D_REP, T_REP, base=CX, model="num_rep_lightcav", **LIGHT_SWORD,
             mount="horse marka_G", stat_pri_armour="8, 5, 0, metal"),
        unit("tw_republican_guard_lancers", "Republican Guard Lancers", D_REP, dict(T_REP, armour="plate"), model="num_rep_lancer",
             mount="armoured horse", stat_pri="8, 7, no, 0, 0, melee, melee_blade, piercing, spear, 75, 1", mount_effect="elephant -4, camel -4"),
    ]}
SUDMERIGO = {
    "militia": [
        unit("tw_cascadian_legion_swordsmen", "Cascadian Legion Swordsmen", D_CAS, T_CAS,
             ug=["tw_elite_swordsmen", "tw_elite_swordsmen", "tw_legion_swordsmen", "tw_legion_swordsmen_ug1"]),
        unit("tw_cascadian_legion_phalanx", "Cascadian Legion Phalanx", D_CAS, T_CAS),
        unit("sud_cas_halberdiers", "Cascadian Legion Halberdiers", D_CAS, T_CAS, base=HX, model="sud_cas_halb", **HALBERD),
        unit("tw_cascadian_legion_archers", "Cascadian Legion Archers", D_CAS, T_CAS,
             ug=["tw_elite_archers", "tw_elite_archers", "tw_legion_archers"]),
        unit("sud_cas_crossbowmen", "Cascadian Legion Crossbowmen", D_CAS, T_CAS, base=XX, model="sud_cas_xbow", **XBOW, stat_sec=SWORD2,
             stat_pri="9, 1, crossbow_bolt, 140, 20, missile, missile_mechanical, piercing, none, 25, 1"),
        unit("sud_cas_light_cavalry", "Cascadian Legion Light Cavalry", D_CAS, T_CAS, base=CX, model="sud_cas_lightcav", **LIGHT_SWORD,
             mount="horse marka_G", stat_pri_armour="7, 5, 0, metal"),
        unit("tw_cascadian_legion_cavalry", "Cascadian Legion Cavalry", D_CAS, T_CAS,
             ug=["tw_elite_cavalry", "tw_elite_cavalry", "tw_legion_cavalry"]),
    ],
    "professional": [
        unit("dwf_ref_warriors", "Dwarven Men-at-Arms", D_DWF, None),
        unit("sud_elf_spearmen", "Elven Spearmen", D_ELF, T_ELF, base="tw_elf_ref_spearmen_red", mix=ELVES("halberds")),
        unit("tw_orc_ref_halberdiers", "Orc Halberdiers", D_ORC, T_ORC),
        unit("tw_orc_ref_berserkers", "Orc Double Handers", D_ORC, T_ORC),
        unit("dwf_ref_axemen", "Dwarven Double Handers", D_DWF, None),
        unit("sud_elf_archers", "Elven Archers", D_ELF, T_ELF, base="tw_elf_ref_archers_red", mix=ELVES("archers")),
        unit("tw_orc_ref_crossbowmen", "Orc Crossbowmen", D_ORC, T_ORC),
        unit("sud_elf_cavalry", "Elven Light Cavalry", D_ELF, T_ELF, base="tw_elf_ref_cavalry_red", mix=ELVES("cavalry")),
        unit("sud_orc_cavalry", "Orc Heavy Cavalry", D_ORC, T_ORC, base=CX, model="sud_orc_cav", mount="armoured horse",
             attributes=RIDE, stat_pri="10, 5, no, 0, 0, melee, melee_blade, slashing, axe, 25, 1", stat_pri_attr="ap",
             stat_pri_armour="8, 6, 4, metal"),
    ],
    "elite": [
        unit("tw_ondonti_remnant_infantry", "Ondonti Infantry", D_OND, T_OND),
        unit("tw_ondonti_remnant_guards", "Ondonti Guards", D_OND, T_OND, **{k: v for k, v in SPEAR.items() if k != "stat_pri"},
             weapon="melee_blade, piercing, spear, 25, 1"),
        unit("sud_ond_halberdiers", "Ondonti Halberdiers", D_OND, T_OND, base=HX, model="sud_ond_halb", **HALBERD),
        unit("tw_ondonti_remnant_crushers", "Ondonti Crushers", D_OND, T_OND),
        unit("doomforge_overseers", "Doomforge Overseers", D_DUE, None),
        unit("moltenfist_harbingers", "Moltenfist Harbingers", D_DUE, None),
        unit("sud_ond_archers", "Ondonti Archers", D_OND, T_OND, base=BX, model="sud_ond_bow", attributes=FOOT, stat_sec=SWORD2),
        unit("tw_ondonti_remnant_crossbowmen", "Ondonti Crossbowmen", D_OND, T_OND),
        unit("sud_ond_light_cavalry", "Ondonti Light Cavalry", D_OND, T_OND, base=CX, model="sud_ond_lightcav", **LIGHT_SWORD,
             mount="horse marka_G", stat_pri_armour="8, 5, 0, metal"),
        unit("tw_ondonti_knights", "Ondonti Knights", D_OND, T_OND),
    ]}
ROSTER = {NUM: NUMERIIL, SUD: SUDMERIGO}
ENEIDAIN = [unit("ene_ref_swordsmen", "Eneidain Swordsmen", D_ENE, None), unit("ene_ref_halberdiers", "Eneidain Halberdiers", D_ENE, None),
            unit("ene_ref_archers", "Eneidain Archers", D_ENE, None), unit("ene_ref_crossbowmen", "Eneidain Crossbowmen", D_ENE, None),
            unit("ene_ref_lancers", "Eneidain Lancers", D_ENE, None),
            unit("ene_ref_mounted_arquebusiers", "Eneidain Mounted Arquebusiers", D_ENE, None)]
ENEIDAIN_UNITS = [u["typ"] for u in ENEIDAIN] + ["gun_amroth_rifle"]
# siege engines and ships of the neighbours, shared: {realm: {EDU type: whose recruit lines are copied}}
BORROWED = {NUM: {"Rohan Catapult": "rohan", "Rohan Ballista": "rohan", "longboat": "rohan", "dragon boat": "rohan"},
            SUD: {"Rohan Catapult": "rohan", "Rohan Ballista": "rohan", "cog": "amroth", "holk": "amroth"}}
DROPPED = ["tw_sejm_levy_veterans", *[f"tw_cascadian_legion_{x}" for x in ("elite_infantry", "swordmasters", "elite_archers", "elite_cavalry", "knights")],
           *[f"tw_elf_ref_{k}_{c}" for k in ("swordsmen", "spearmen", "archers", "cavalry") for c in ("black", "red", "blue", "green")],
           "cw_gondor_cavalry_militia", "tw_orc_ref_warriors", "tw_orc_ref_guard", "dwf_ref_ram_riders", "dwf_ref_ram_guard", "dwf_ref_ram_hammerers"]
BEARERS = {NUM: "bearer_num_numeriil", SUD: "bearer_sud_sudmerigo"}       # new_realms/bearers.py; a mixed unit can hold none
# general's bodyguard: the elite horse again with the general's flag (like me_framsguard_bg), never recruited, same cards and name
BODYGUARDS = {"num_lancers_bg": (NUM, "tw_republican_guard_lancers"), "sud_knights_bg": (SUD, "tw_ondonti_knights")}
SMALL = ("dwf_ref_", "doomforge_", "moltenfist_")                          # dwarves: a man's bearer towers over them


def units(fac=None):
    return [u for f in ([fac] if fac else ROSTER) for tier in ROSTER[f].values() for u in tier]


def owner_of():
    return {u["typ"]: f for f in ROSTER for u in units(f)}


# ------------------------------------------------------------------------------------------------ EDU
def blocks(t):
    """(head, [block]) of the unit file in \\n form; a block runs from its type line to the next"""
    parts = re.split(r"(?m)^(?=type[ \t])", t)
    return parts[0], parts[1:]


def typ(b):
    return re.match(r"type\s+(.*?)[ \t]*(?:;.*)?$", b, re.M).group(1)


def get(b, key):
    m = re.search(rf"(?m)^{re.escape(key)}[ \t]+([^;\n]*?)[ \t]*(?:;.*)?$", b)
    return m.group(1) if m else None


def put(b, key, value, after="attributes"):
    """field set in place, or added below `after`"""
    pat = re.compile(rf"(?m)^({re.escape(key)}[ \t]+)[^;\n]*?([ \t]*;[^\n]*)?$")
    if pat.search(b):
        return pat.sub(lambda m: m.group(1) + value + (m.group(2) or ""), b, count=1)
    return re.sub(rf"(?m)^({after}[ \t][^\n]*\n)", lambda m: m.group(0) + f"{key:<16} {value}\n", b, count=1)


def drop(b, *keys):
    for k in keys:
        b = re.sub(rf"(?m)^;?{re.escape(k)}[ \t][^\n]*\n", "", b)
    return b


def looks(b, men, models):
    """the block's soldier line(s) -> one unit with several looks"""
    body = "\n".join("        " + m for m in models)
    new = f"soldiers         {men}\n{{\n    skeleton  {models[0]}\n    default\n    {{\n{body}\n    }}\n}}\n"
    if re.search(r"(?m)^soldiers[ \t]", b):
        return re.sub(r"(?ms)^soldiers[ \t].*?^\}\n", lambda m: new, b, count=1)
    return re.sub(r"(?m)^soldier[ \t][^\n]*\n", lambda m: new, b, count=1)


def make(u, fac, have, bearers):
    """the unit's block: its own when it exists, else built from the base block"""
    fresh = u["typ"] not in have
    b = have[u["base"]] if fresh else have[u["typ"]]
    keys = dict(u["keys"])
    if fresh:
        b = put(b, "type", u["typ"])
        b = re.sub(r"(?m)^dictionary[^\n]*", f"dictionary       {u['typ']}      ; {u['name']} (new_realms/units.py 2026-12-18)", b, count=1)
        b = drop(b, "stat_pri_ex", "stat_sec_ex", "stat_armour_ex")
    elif u["base"]:                                        # already built: generated numbers stay
        keys = {k: v for k, v in keys.items() if not k.startswith("stat_") and k != "soldiers"}
    fields = lambda v: [x.strip() for x in v.split(",")]
    for k, v in keys.items():
        if k == "stat_pri" and not fresh and fields(get(b, k))[2:] == fields(v)[2:]:
            continue                                       # the weapon is set already: attack and charge are the generator's
        if k == "weapon":                                  # the weapon half of stat_pri; the numbers are the generator's
            b = put(b, "stat_pri", re.sub(r"(, melee), melee_.*$", rf"\1, {v}", get(b, "stat_pri")))
        elif k != "soldiers":
            b = put(b, k, v, after="mount" if k in ("mount_effect",) else "attributes")
    if u["mix"]:
        if fresh or not re.search(r"(?m)^soldiers[ \t]", b):
            sol = keys.get("soldiers") or get(b, "soldiers") or ", ".join(x.strip() for x in get(b, "soldier").split(",")[1:4])
            b = looks(b, sol, u["mix"])
        b = drop(b, "officer", "armour_ug_levels", "armour_ug_models")
    elif u["model"]:
        sol = [x.strip() for x in get(b, "soldier").split(",")]
        b = put(b, "soldier", ", ".join([u["model"], *sol[1:]]))
        n = len((get(b, "armour_ug_levels") or "0").split(",")) if not fresh or not u["base"] else 1
        b = put(b, "armour_ug_models", ", ".join([u["model"]] * n), after="stat_cost")
        if n == 1:
            b = put(b, "armour_ug_levels", "0", after="stat_cost")
    if u["ug"]:
        old = [int(x) for x in get(b, "armour_ug_levels").split(",")]
        b = put(b, "armour_ug_models", ", ".join(u["ug"]))
        b = put(b, "armour_ug_levels", ", ".join(str(x) for x in (old + list(range(old[-1] + 1, old[-1] + 9)))[:len(u["ug"])]))
    if not u["mix"] and "\nsoldiers" not in b:
        b = drop(b, "officer")
        if bearers.get(fac) and not u["typ"].startswith(SMALL):
            b = re.sub(r"(?m)^(soldier[ \t][^\n]*\n)", lambda m: m.group(1) + f"officer          {bearers[fac]}\n", b, count=1)
    return put(b, "ownership", f"{fac}, slave" + (f", {CW}" if u["typ"] in legion_units() else ""))


def legion_units():
    """the realms' units the Commonwealth raises through a Foreign Legion agreement (legion_nations.py, 2026-12-23)"""
    import prot_trim
    return {t for k in ("numeriil", "sudmerigo") for t in prot_trim.KEEP.get(k, [])}


def edu(t, bearers):
    nl = "\r\n" if "\r\n" in t else "\n"
    head, bl = blocks(t.replace("\r\n", "\n"))
    have = {typ(b): b for b in bl}
    done = {}
    for f in ROSTER:
        for u in units(f):
            if u["base"] and u["typ"] not in have and u["base"] not in have:
                raise SystemExit(f"{u['typ']}: base {u['base']} is gone")
            done[u["typ"]] = make(u, f, have, bearers)
    out = [done.pop(typ(b), b) for b in bl if typ(b) not in DROPPED and typ(b) not in BODYGUARDS]
    out = [put(b, "ownership", CW) if typ(b) in ENEIDAIN_UNITS else b for b in out]
    for i, b in enumerate(out):
        add = [f for f in ROSTER if typ(b) in BORROWED[f] and f not in re.split(r"[,\s]+", get(b, "ownership"))]
        if add:
            out[i] = put(b, "ownership", ", ".join([get(b, "ownership").rstrip(", "), *add]))
    out[-1] = out[-1].rstrip("\n") + "\n\n\n"
    out += [b.rstrip("\n") + "\n\n\n" for b in done.values()]
    for n, (f, src) in BODYGUARDS.items():
        b = next(b for b in out if typ(b) == src)
        b = put(put(b, "type", n), "ownership", f)
        out.append(put(b, "attributes", ", ".join(dict.fromkeys([*re.split(r",\s*", get(b, "attributes")), "command", "general_unit", "no_custom"]))))
    return (head + "".join(out)).replace("\n", nl)


# ------------------------------------------------------------------------------------------------ texts
def texts(t):
    nl = "\r\n" if "\r\n" in t else "\n"
    gone = "|".join(map(re.escape, DROPPED))
    t = re.sub(rf"(?m)^\{{(?:{gone})(?:_descr|_descr_short)?\}}[^\r\n]*\r?\n", "", t)
    for u in units() + ENEIDAIN:
        short = u["short"] or u["text"].split(". ")[0].rstrip(".") + "."
        for k, v in ((u["typ"], u["name"]), (u["typ"] + "_descr", u["text"]), (u["typ"] + "_descr_short", short)):
            pat = re.compile(rf"(?m)^\{{{re.escape(k)}\}}[^\r\n]*")
            line = f"{{{k}}}{v}"
            t = pat.sub(lambda m: line, t, count=1) if pat.search(t) else t.rstrip("\r\n") + nl + line + nl
    return t


# ------------------------------------------------------------------------------------------------ model rows
def rows(t, edu_text):
    """every model a unit of the realms can show gets a row of its owner (a copy of the slave / merc / first row)"""
    _, bl = blocks(edu_text.replace("\r\n", "\n"))
    own = owner_of()
    mounts = C.rd(os.path.join(C.SD, "descr_mount.txt")).replace("\r\n", "\n")
    need = {}
    for b in bl:
        facs = {own.get(typ(b)), BODYGUARDS.get(typ(b), (None,))[0]} - {None} | {f for f in ROSTER if typ(b) in BORROWED[f]}
        if not facs:
            continue
        names = {x.strip().lower() for k in ("armour_ug_models",) for x in (get(b, k) or "").split(",") if x.strip()}
        names |= {m.lower() for m in re.findall(r"(?m)^officer[ \t]+(\S+)", b)}
        s = get(b, "soldier")
        if s:
            names.add(s.split(",")[0].strip().lower())
        mm = re.search(r"(?ms)^soldiers[ \t].*?^\}\n", b)
        if mm:
            names |= {x.lower() for x in re.search(r"default\s*\{([^}]*)\}", mm.group(0)).group(1).split()}
        mt = get(b, "mount")
        if mt:
            blk = re.search(rf"(?ms)^type[ \t]+{re.escape(mt)}[ \t]*(?:;[^\n]*)?\n.*?(?=^type[ \t]|\Z)", mounts).group(0)
            one = re.search(r"(?m)^model[ \t]+(\S+)", blk)
            names |= {one.group(1).lower()} if one else {x.lower() for x in re.findall(r"[A-Za-z_]\w+", re.search(r"(?ms)^models.*?\}", blk).group(0))[1:]} - {"skeleton", "default"}
        for n in names:
            need.setdefault(n, set()).update(facs)
    n = 0
    for e in modeldb.parse(t)[2][::-1]:
        facs = need.pop(e["name"].lower(), None)
        if not facs:
            continue
        add = False
        for part in ("tex", "att"):
            have = {r[0] for r in e[part]}
            for f in sorted(facs - have) if e[part] else ():
                src = next((r for k in ("slave", "merc", CW) for r in e[part] if r[0] == k), e[part][0])
                e[part].append((f, *src[1:])); add = True
        if add:
            a, b = e["span"]; t = t[:a] + modeldb.emit(e).rstrip("\r\n") + t[b:]; n += 1
    return t, n, sorted(need)


# ------------------------------------------------------------------------------------------------ cards + tags
def cards(dry):
    """small + large card of every unit in its owner's folder and the mercenaries' (copies until unit_cards renders them)"""
    ui = os.path.join(C.SD, "ui"); miss = []
    for f in ROSTER:
        for u in units(f):
            for sub, pat in (("units", "#{}.tga"), ("unit_info", "{}_info.tga")):
                for fol in (f, "mercs" if sub == "units" else "merc"):
                    dst = os.path.join(ui, sub, fol, pat.format(u["typ"]))
                    if os.path.exists(dst):
                        continue
                    srcs = [os.path.join(ui, sub, d, pat.format(n)) for n in (u["typ"], u["base"]) if n for d in (CW, "mercs", "merc", "slave")]
                    src = next((s for s in srcs if os.path.exists(s)), None)
                    if not src:
                        miss.append(dst); continue
                    if not dry:
                        os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(src, dst)
    return miss


def ruled(units_, unsure=None):
    """guesses with ours set (tag_prefill.py calls it)"""
    mine = json.load(open(TAGS, encoding="utf-8")) if os.path.exists(TAGS) else {}
    out = {k: v for k, v in units_.items() if k not in DROPPED}
    return {**out, **{t: dict(g) for t, g in mine.items() if t in out or t in BODYGUARDS}}


def tags(dry):
    """our entries of the viewer's guesses, nothing else in that file"""
    d = json.load(open(GUI, encoding="utf-8")); g = d["units"]; mine = {}
    for u in units():
        if not u["tags"]:
            continue
        t = dict(u["tags"])
        if u["ug"]:                                        # the better-armoured Cascadian looks as upgrades
            first = u["ug"].index(next(x for x in u["ug"] if x != u["ug"][0]))
            t[f"armour@{first}"] = "plate"; t[f"helmet@{first}"] = "full"
            if len(set(u["ug"])) > 2:
                t[f"armour@{first + 1}"] = "advplate"; t[f"helmet@{first + 1}"] = "full"
        elif u["typ"] == "tw_yrch_stomper_plate_cavalry":
            t["armour@1"] = "advplate"; t["helmet@1"] = "full"
        elif u["typ"] == "tw_yrch_stomper_plate_warriors" and "armour@2" in g.get(u["typ"], {}):
            t.update({k: v for k, v in g[u["typ"]].items() if "@" in k})
        mine[u["typ"]] = t
    for n, (f, src) in BODYGUARDS.items():
        mine[n] = dict(mine.get(src) or g[src])
    for x in DROPPED:
        g.pop(x, None); d.get("unsure", {}).pop(x, None)
    g.update(mine)
    for x in mine:
        d.get("unsure", {}).pop(x, None)
    if not dry:
        json.dump(mine, open(TAGS, "w", encoding="utf-8"), indent=1, sort_keys=True)
        C.backup_outside(GUI)
        json.dump(d, open(GUI, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    return len(mine)


def main(argv):
    dry = "--apply" not in argv
    if not dry:
        C.game_closed()
    E = C.rd(C.EDU); t = C.rd(C.MDB)
    known = {e["name"].lower() for e in modeldb.parse(t)[2]}
    bearers = {f: b for f, b in BEARERS.items() if b in known}
    new = edu(E, bearers)
    nm, n, lost = rows(t, new)
    if lost:
        print("models not in the modeldb:", lost)
    txt = texts(C.rd(C.TXT))
    if not dry:
        C.wr(C.EDU, new); C.wr(C.TXT, txt)
        if n:
            C.wr(C.MDB, nm)
    print("cards without a source:", cards(dry)); print("tags:", tags(dry), "| model rows added:", n, "| bearers:", bearers)
    print("units:", {f: {k: len(v) for k, v in r.items()} for f, r in ROSTER.items()}, "dropped", len(DROPPED), "dry" if dry else "written")
    if dry:
        open(os.path.join(C.HERE, "_edu_preview.txt"), "w", encoding="latin-1").write(new)


if __name__ == "__main__":
    main(sys.argv[1:])
