"""Task 3: Burgher rebuild (user note "burgher rebuilt.md", 2026-12-03; plan rulings 1-7).
usage: python -m dec03.burgher [--apply]   (models, EDU, text, drops; the regen chain runs in Task 5)"""
import sys, json
from dec03.common import *
from dec03 import graft as G
from dec03.imports import FOOT_PISTOL
from modeldb import parse
import numpy as np
from PIL import Image
import texio
from build_officer_flags_lib import save_tc

BLK = DEST + "/blk"
# graft jobs: out -> (target, donor, swaps, mount donor)
WALL = [("primaryactive0", "primaryactive0", None), ("shield", "shield0", None)]
GRAFTS = {
    P + "wallg_avangard": (P + "avangard1550_p", P + "paveseir1550", WALL, P + "paveseir1550"),
    P + "wallg_rondashier": (P + "rondashier1550", P + "paveseir1550", WALL, P + "paveseir1550"),
    P + "wallg_rundashir": (P + "rundashir1550", P + "paveseir1550", WALL, P + "paveseir1550"),
    P + "townwatch": (P + "rundashir1550", P + "nma_dragoons_new",
                      [("primaryactive0", "primaryactive0", None), ("shield", "secondaryactive0", "secondaryactive0")],
                      P + "nma_dragoons_new"),
    P + "armypike_karabiners6": (P + "karabiners6", P + "pikemen1550", [("primaryactive0", "primaryactive0", None)],
                                 P + "pikemen1550"),
    P + "armypike_shevoleger1550": (P + "shevoleger1550", P + "pikemen1550", [("primaryactive0", "primaryactive0", None)],
                                    P + "pikemen1550"),
}
# ruling 5: every Burgher militia model darkened
MILITIA = [P + "avangard1550_p", P + "rondashier1550", P + "rundashir1550", P + "swiss_guard1550", P + "halberdier_1550",
           P + "swiss_guard_new", P + "wallg_avangard", P + "wallg_rondashier", P + "wallg_rundashir", P + "townwatch",
           P + "dragoons_new"]
B = lambda n: n + "_blk"
FOOT_REITERS = P + "black_reiters_foot"     # the dismounted Sejmguard look: black_reiters with only the foot pistol mount

ARTILLERY = ["Arnor Cannon", "Army Serpentines", "Army Mortars", "Army Ribaults", "Army Rocket Launchers"]
DROP = ["Handgunners", "Handgunners Hv"]      # Keep Guard, Army Crossbows

PISTOL = "quality_pistol_bullet, 35, 1, missile, missile_gunpowder, piercing, none, musket_shot_set, 0, 1"
UNITS = {
    "Swordsmen of Empire": dict(models=[B(P + "avangard1550_p"), B(P + "rondashier1550"), B(P + "rundashir1550")]),
    "Halberdmen": dict(models=[B(P + "swiss_guard1550"), B(P + "halberdier_1550"), B(P + "swiss_guard_new")]),
    "Empire archers": dict(   # Wall Guard: archers -> spearmen with paveseir's spear and pavise
        models=[B(P + "wallg_avangard"), B(P + "wallg_rondashier"), B(P + "wallg_rundashir")],
        lines={"class": "spearmen", "attributes": "sea_faring, can_withdraw, free_upkeep_unit, mercenary_unit",
               "formation": "1, 1, 2, 2, 5, square, shield_wall",
               "stat_pri": "8, 4, no, 0, 0, melee, melee_simple, piercing, spear, 25, 1",
               "stat_pri_attr": "spear, spear_bonus_4",
               "stat_sec": "0, 0, no, 0, 0, no, melee_simple, blunt, none, 0, 1", "stat_sec_attr": "no",
               "stat_pri_armour": "10, 7, 5, leather", "stat_charge_dist": "20", "stat_fire_delay": "0",
               "banner faction": "main_infantry"}),
    "Burgher Town Watch": dict(models=[B(P + "townwatch")]),
    "Swordsmen of Empire mounted": dict(   # Mounted Hold Guard -> Dragoons
        models=[B(P + "dragoons_new")],
        lines={"attributes": "sea_faring, can_withdraw, mercenary_unit, gunpowder_unit",
               "stat_pri": "9, 1, mounted_arquebus_bullet, 120, 15, missile, missile_gunpowder, piercing, none, "
                           "musket_shot_set, 0, 1", "stat_pri_attr": "ap"}),
    "Swordsmen of Empire Hv": dict(        # Army Swords -> Army Longswords (two-handed)
        models=[P + "master_new"],
        lines={"formation": "1, 1, 2, 2, 5, square",
               "stat_pri": "32, 6, no, 0, 0, melee, melee_blade, slashing, sword, 0, 1", "stat_pri_attr": "ap",
               "stat_pri_armour": "24, 17, 0, metal"}),
    "Ostland spearman": dict(              # Army Spears -> Army Pikes: carbineer riders on foot with a pike
        models=[P + "armypike_karabiners6", P + "armypike_shevoleger1550"],
        lines={"class": "spearmen",
               "attributes": "sea_faring, can_withdraw, free_upkeep_unit, mercenary_unit, pike",
               "formation": "1.0, 0, 2.0, 2.0, 5, square",
               "stat_pri": "19, 7, no, 0, 0, melee, melee_blade, piercing, spear, 25, 1",
               "stat_pri_attr": "long_pike, spear_bonus_8", "stat_pri_armour": "25, 16, 0, metal"}),
    "Burgher City Handguns": dict(models=[P + "karabiners6", P + "shevoleger1550"]),   # -> Army Handguns
    "Swordsmen of Empire mounted Hv": dict(  # Army Horses: lancers now
        models=[P + "lancer_1550", P + "max_knights", P + "knights_1550"],
        lines={"class": "heavy", "attributes": "sea_faring, can_withdraw, mercenary_unit",
               "formation": "1.5, 1.5, 3, 3, 4, square, wedge",
               "stat_pri": "16, 30, no, 0, 0, melee, melee_blade, piercing, spear, 0, 1", "stat_pri_attr": "no",
               "stat_sec": "17, 6, no, 0, 0, melee, melee_blade, piercing, sword, 0, 1", "stat_sec_attr": "no",
               "stat_charge_dist": "45", "banner faction": "main_cavalry"}),
    "Reiksguard": dict(                    # Sejmguard Cavalry: one pistol shot, then the sword (ruling 6)
        models=[P + "black_reiters"],
        lines={"attributes": "sea_faring, knight, can_withdraw, command, mercenary_unit, gunpowder_unit, start_not_skirmishing",
               "stat_pri": "16, 6, " + PISTOL, "stat_pri_attr": "ap",
               "stat_sec": "31, 30, no, 0, 0, melee, melee_blade, piercing, sword, 0, 1", "stat_sec_attr": "no"}),
    "dismounted Reiksguard": dict(
        models=[FOOT_REITERS],
        lines={"attributes": "sea_faring, knight, can_withdraw, command, mercenary_unit, gunpowder_unit, start_not_skirmishing",
               "formation": "1, 1, 2, 2, 6, square",
               "stat_pri": "16, 2, " + PISTOL, "stat_pri_attr": "ap",
               "stat_sec": "34, 9, no, 0, 0, melee, melee_blade, piercing, sword, 0, 1", "stat_sec_attr": "no",
               "stat_pri_armour": "26, 25, 0, metal"}),
    **{a: dict(models=[P + "pistolers1550"]) for a in ARTILLERY},   # Burgher crews (ruling 7)
}

TEXT = {   # dictionary key -> (name, short, long); None keeps the current text
    "Empire_archers": (None, "Town spear militia.",
                       "This division is responsible for defending the walls. They stand behind tall pavises with long "
                       "spears, and no rabble gets over a wall they hold. Against an army in the open they are a cheap "
                       "line, not a battle winner.\\n\\nAs with other support formations, they are best suited to "
                       "supporting the main force, while not able to carry entire battles on their own."),
    "Swordsmen_of_Empire_mounted": ("Dragoons", "Mounted arquebusiers of the towns.",
                                    "Townsmen who ride to the fight and shoot from the saddle with short arquebuses. "
                                    "They keep pace with an army on the march and harass what they cannot hold."
                                    "\\n\\nAs with other support formations, they are best suited to supporting the main "
                                    "force, while not able to carry entire battles on their own."),
    "Swordsmen_of_Empire_Hv": ("Army Longswords", "Professional two-handed swordsmen.",
                               "Veterans of the Guard retrained with the great two-handed sword. They break pike blocks "
                               "and halberd lines, but without shields they suffer under missiles.\\n\\nThey work best "
                               "in battles when supported by Guard formations."),
    "Ostland_spearman": ("Army Pikes", "Professional pikemen.",
                         "The Army's pike blocks: men who served as carbineers and now hold the long pike in close "
                         "order. Nothing on horseback goes through them from the front.\\n\\nThey work best in battles "
                         "when supported by Guard formations."),
    "Burgher_City_Handguns": ("Army Handguns", "Professional carbine infantry.",
                              "The Army's own shooters, armed with the carbine and trained to fire in ranks. They hold "
                              "the line between the pike blocks.\\n\\nThey work best in battles when supported by Guard "
                              "formations."),
    "Swordsmen_of_Empire_mounted_Hv": (None, "Professional lancers.",
                                       "The Army's heavy horse: armoured lancers who charge home in wedge and finish "
                                       "with the sword.\\n\\nThey work best in battles when supported by Guard "
                                       "formations."),
    "Reiksguard": (None, "Elite pistol cavalry.",
                   "The Sejm's guard rides in black armour. Each man fires his pistol once at close range and then "
                   "charges home with the sword.\\n\\nIn peace, their role is to protect the Sejm assemblies, to "
                   "ensure the safety of decision processes."),
    "dismounted_Reiksguard": (None, "Elite pistol infantry.",
                              "The Sejm's guard on foot, in black armour. Each man fires his pistol once at close range "
                              "and then fights with the sword.\\n\\nIn peace, their role is to protect the Sejm "
                              "assemblies, to ensure the safety of decision processes."),
}


# ---------------- models ----------------
def darken(img):
    """coloured cloth -> near black; leather, wood and tan (hue 22-50 deg) and greys stay. Salmon/pink cloth goes too:
    the OiM2 1550 bodies keep skin on the attachment sheet (heads, hands), so the body sheet has none to protect."""
    a = np.array(img.convert("RGBA")).astype(np.float32) / 255.0
    rgb = a[..., :3]
    mx, mn = rgb.max(-1), rgb.min(-1)
    s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    hsv = np.array(Image.fromarray((rgb * 255).astype(np.uint8)).convert("HSV")).astype(np.float32)
    hue = hsv[..., 0] * 360.0 / 255.0
    warm = (hue >= 22) & (hue <= 50)
    m = (s > 0.15) & ~warm
    grey = rgb.mean(-1, keepdims=True)
    out = rgb.copy()
    dark = grey * 0.28 + 0.02
    out[m] = (rgb[m] * 0.12 + dark[m] * 0.88)
    a[..., :3] = out
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), "RGBA").convert(img.mode)


def blacken(e):
    rel = e["tex"][0][1]
    img, hdr = G._tex(rel)
    out_rel = f"{BLK}/{e['name']}_body_blk.texture"
    return dict(e, name=B(e["name"]), tex=[(f, out_rel, n, s) for f, _, n, s in e["tex"]]), (out_rel, darken(img), hdr)


def foot_reiters(E):
    e = E[P + "black_reiters"]
    return dict(e, name=FOOT_REITERS, mounts=[dict(FOOT_PISTOL)])


def build_models(apply, preview=None):
    import medm_import as mi
    E = {e["name"]: e for e in parse(rd(MODDB))[2]}
    new, files = [], []
    for out, (t, d, sw, md) in GRAFTS.items():
        if out not in E:
            ne = G.graft(t, d, sw, out, E[md]["mounts"], E=E, write=apply or bool(preview))
            new.append(ne); E[out] = ne
            if preview:
                G.preview(ne, os.path.join(preview, out + ".png"))
    for n in MILITIA:
        if B(n) not in E:
            ne, (rel, img, hdr) = blacken(E[n])
            new.append(ne); E[B(n)] = ne
            if apply or preview:
                os.makedirs(G._p(BLK), exist_ok=True); save_tc(G._p(rel), img, hdr)
            if preview:
                G.preview(ne, os.path.join(preview, B(n) + ".png"))
    if FOOT_REITERS not in E:
        new.append(foot_reiters(E))
    print(f"models: {len(new)} new")
    if apply and new:
        print("modeldb ->", mi.install(new, {}, BK, False))


# ---------------- EDU ----------------
def edu(apply):
    t = rd(EDU)
    for name, spec in UNITS.items():
        s, e = edu_block(t, name)
        b = t[s:e]
        for k, v in spec.get("lines", {}).items():
            b = set_line(b, k, v)
        ms = spec["models"]
        n = len([x for x in get_line(b, "armour_ug_levels").split(",") if x.strip()])
        ms = (ms + [ms[-1]] * n)[:n]
        sold = get_line(b, "soldier").split(",")
        b = set_line(b, "soldier", ", ".join([ms[0]] + [x.strip() for x in sold[1:]]))
        b = set_line(b, "armour_ug_models", ", ".join(ms))
        t = t[:s] + b + t[e:]
    for name in DROP:
        try:
            s, e = edu_block(t, name)
        except KeyError:
            continue
        t = t[:s] + t[e:]
    if apply:
        wr(EDU, t)
    print("EDU:", len(UNITS), "units edited,", len(DROP), "dropped")


# ---------------- text ----------------
def set_text(t, key, value):
    m = re.search(r"\{" + re.escape(key) + r"\}", t)
    if not m:       # missing entry (some units never had a _descr_short): insert it before the unit's _descr
        base = key[:-len("_descr_short")] if key.endswith("_descr_short") else key
        at = re.search(r"\{" + re.escape(base) + r"_descr\}", t)
        assert at, key
        return t[:at.start()] + "{" + key + "}" + value.replace("\\n", "\r\n") + "\r\n\r\n" + t[at.start():]
    # the value ends at the next line that starts a key or a separator - CRLF OR bare LF (2026-12-03: the regional
    # Polish block is LF-only; a CRLF-only search swallowed 44 keys)
    nxt = re.compile(r"\r?\n[{¬]").search(t, m.end())
    end = nxt.start() if nxt else len(t)
    return t[:m.end()] + value.replace("\\n", "\r\n") + t[end:]


def text(apply):
    t = rd(UNITS_TXT, "utf-16")
    for key, (name, short, long_) in TEXT.items():
        if name:
            t = set_text(t, key, name)
        if short:
            t = set_text(t, key + "_descr_short", short)
        if long_:
            t = set_text(t, key + "_descr", long_)
    if apply:
        wr(UNITS_TXT, t, "utf-16")
    print("text:", len(TEXT), "entries")


# ---------------- drops outside the EDU ----------------
def drops(apply):
    quoted = "|".join(re.escape(d) for d in DROP)
    edb = rd(EDB)
    edb2, n = re.subn(r'(?m)^[^\r\n]*recruit_pool\s+"(?:' + quoted + r')"[^\r\n]*\r?\n', "", edb)
    mer_p = os.path.join(SD, "world", "maps", "campaign", "imperial_campaign", "descr_mercenaries.txt")
    mer = rd(mer_p)
    mer2, m = re.subn(r"(?m)^[ \t]*unit[ \t]+(?:" + quoted + r")[ \t]+exp[^\r\n]*\r?\n", "", mer)
    mp = os.path.join(SS, "script", "ss63", "merc_pool_data.nut")
    mpd = rd(mp)
    mpd2, k = re.subn(r',? ?\{ unit = "(?:' + quoted + r')"[^}]*\}', "", mpd)
    print(f"drops: EDB {n} lines, mercenaries {m} lines, merc_pool_data {k} entries")
    if apply:
        wr(EDB, edb2); wr(mer_p, mer2); wr(mp, mpd2)
    # generator tables (so later reruns agree)
    tools = {
        "bodyguard_lines.py": [('"Empire archers", "Handgunners", _, _, "Swordsmen of Empire mounted"]',
                                '"Empire archers", _, _, _, "Swordsmen of Empire mounted"]'),
                               ('"Ostland spearman", "Handgunners Hv", "Burgher City Handguns"',
                                '"Ostland spearman", _, "Burgher City Handguns"')],
        "gen_merc_pools.py": [("'Kislev Grifon legio', 'Handgunners Hv']", "'Kislev Grifon legio']")],
        "gen_unit_upgrades.py": [("    'Handgunners': 'Handgunners Hv',\n    'Handgunners Hv': None,\n", "")],
        "cw_tiers.py": [('    ("Handgunners", "xbow"),                           # Keep Guard (crossbows)\n', ""),
                        ('    ("Handgunners Hv", "xbow"),                        # Army Crossbows\n', ""),
                        ('("Empire archers", "bow"),                         # Wall Guard',
                         '("Empire archers", "spear"),                       # Wall Guard (spearmen 2026-12-03)'),
                        ('("Swordsmen of Empire mounted Hv", "cav_missile"), # Army Horses (pistols)',
                         '("Swordsmen of Empire mounted Hv", "cav"),         # Army Horses (lancers 2026-12-03)')],
    }
    for f, reps in tools.items():
        p = os.path.join(ST, f)
        raw = open(p, "rb").read()
        crlf = b"\r\n" in raw
        s = raw.decode("utf-8").replace("\r\n", "\n")
        for a, b in reps:
            assert s.count(a) == 1, (f, a[:50])
            s = s.replace(a, b)
        if apply:
            backup_tool(p)
            open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
    print("generator tables patched:", list(tools))


def backup_tool(p):
    os.makedirs(os.path.join(BK, "tools"), exist_ok=True)
    d = os.path.join(BK, "tools", os.path.basename(p))
    if not os.path.exists(d):
        shutil.copy2(p, d)


if __name__ == "__main__":
    apply = "--apply" in sys.argv
    pv = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
    if "--text-drops" not in sys.argv:
        build_models(apply, pv)
    if apply:
        if "--text-drops" not in sys.argv:
            edu(True)
        text(True); drops(True)
    else:
        print("(dry: EDU/text/drops need the models installed first)")
