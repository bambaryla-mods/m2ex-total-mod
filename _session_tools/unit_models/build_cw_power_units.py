"""Commonwealth power pass (2026-11-22): new school units built by weapon transplant, plus Noble Archers' model swap.
usage: python build_cw_power_units.py build            -> builds meshes/textures into _stage_cw_power/ (no game files touched)
       python build_cw_power_units.py install [--dry]  -> modeldb, EDU, EDB, text and UI cards (backup first run)

Spec: docs/features/2026-11-21-cw-power-pass.md (Revision 2). Calls made: docs/features/2026-11-22-cw-power-pass-calls.md.
The transplant itself is build_gunmen.build() (THE TEXTURE RULE handled there); this file only adds donors and targets.
Stats written here are placeholders from the template unit: _session_tools/cw_power_pass.py sets the real tier stats,
and cw_recruit_rules.py sets the recruit pools.
"""
import sys, os, re, json, shutil, glob
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_gunmen as bg
from modeldb import parse, emit

SS = os.path.dirname(os.path.dirname(HERE))
DATA = os.path.join(SS, "data")
STAGE = os.path.join(HERE, "_stage_cw_power")
BK = os.path.join(DATA, "_backup_cw_power_2026-11-21", "units")

# ---------- donors (weapon group taken from <model>'s lod0 mesh; mount = modeldb mount of the NEW model) ----------
DONORS = {
    "bow_luk": dict(model="luchniki", group="luk_01",
                    mount=dict(type="None", pskel="MTW2_Mass_Bowman", sskel="MTW2_Non_Shield",
                               pri=["MTW2_Bowman_Primary"], sec=["MTW2_Sword_Primary"])),
    "bow_rom": dict(model="roman_foot_cilibinari", group="composite bow_01"),   # its own mount: Fast_Bowman / sword
    "halberd": dict(model="ren_crpf_order_halberdiers", group="halberd primary_44", sec_group="halberd secondary_46"),
    "xbow": dict(model="medm_crossbow_militia", group="crossbow_26",
                 mount=dict(type="None", pskel="MTW2_Fast_Crossbow", sskel="MTW2_Non_Shield_Fast",
                            pri=["MTW2_Crossbow_Primary"], sec=["MTW2_Sword_Primary"])),
    "spear": dict(model="triarii", group="Short Spear_01",
                  mount=dict(type="None", pskel="MTW2_Spear", sskel="",
                             pri=["MTW2_Spear_primary", "fs_test_shield"], sec=[])),
}
# new model: (target modeldb entry, texture faction, donor, opts)
TARGETS = {
    "cwp_noble_archers":    ("dismounted_polish_noble", "commonwealth", "bow_luk"),
    "cwp_knight_archers":   ("dismounted_polish_knight", "commonwealth", "bow_luk"),
    "cwp_knight_halberd":   ("dismounted_polish_knight", "commonwealth", "halberd"),
    "cwp_scot_crossbow":    ("eu_noble_swordsmen_scotland", "commonwealth", "xbow"),
    "cwp_hastati_bow":      ("roman_legionary_i", "commonwealth", "bow_rom"),
    "cwp_triarii_gun":      ("triarii", "commonwealth", "musket"),
    "cwp_order_spear":      ("Knights_of_origo", "commonwealth", "spear", {"keep_shields": True}),   # order_origo.py
    "cwp_order_gun":        ("Knights_of_origo", "commonwealth", "musket"),
    "cwp_order_xbow":       ("Knights_of_origo", "commonwealth", "xbow"),
}

# ---------- units ----------
# type: dict(dic, models, tmpl = EDU unit cloned for weapon/missile lines, base = unit whose men, officers, card and EDB
#            lines are used, name, short, desc). models may be existing modeldb entries (no build).
UNITS = {
    "Polish Knight Archers": dict(dic="Polish_Knight_Archers", models=["cwp_knight_archers"], tmpl="Luchniki",
                                  base="Dismounted Polish Knights", name="Polonus Knight Archers", short="Elite foot archers in plate.",
                                  desc="Knights of the Commonwealth who fight on foot with the war bow, in full plate, and draw the sword when the enemy closes."),
    "Polish Knight Halberdiers": dict(dic="Polish_Knight_Halberdiers", models=["cwp_knight_halberd"], tmpl="Order Halberdiers",
                                      base="Dismounted Polish Knights", name="Polonus Knight Halberdiers", short="Elite halberdiers in plate.",
                                      desc="Knights of the Commonwealth on foot with heavy halberds: a wall of plate and steel that breaks charges and armour alike."),
    "Scottish Crossbowmen": dict(dic="Scottish_Crossbowmen", models=["cwp_scot_crossbow"], tmpl="Handgunners Hv",
                                 base="Noble Pikemen", name="Scottish Crossbowmen", short="Elite crossbowmen in plate.",
                                 desc="Scottish nobles of the Britonus school, armoured in plate and armed with heavy crossbows."),
    "Hastati Bowmen": dict(dic="Hastati_Bowmen", models=["cwp_hastati_bow"], tmpl="Byzantine Guard Archers",
                           base="Roman legion", name="Hastati Bowmen", short="Professional legion archers.",
                           desc="Legionaries of the Romanus school trained to the composite bow, keeping the gladius for close work."),
    "Triarii Handgunners": dict(dic="Triarii_Handgunners", models=["cwp_triarii_gun"], tmpl="Roman Arquebusiers",
                                base="Triarii", name="Triarii Handgunners", short="Professional legion handgunners.",
                                desc="Veteran triarii of the Romanus school re-armed with arquebuses, keeping the short spear at hand."),
    "Order Spearmen": dict(dic="Order_Spearmen", models=["cwp_order_spear"], tmpl="Ostland spearman",
                           base="Knights of origo", name="Order Spearmen", short="Elite spearmen of the Order.",
                           desc="Brothers of the Order on foot with spear and shield, the steadiest line a Burgher city can field."),
    "Order Handgunners": dict(dic="Order_Handgunners", models=["cwp_order_gun"], tmpl="Burgher City Handguns",
                              base="Knights of origo", name="Order Handgunners", short="Elite handgunners of the Order.",
                              desc="Brothers of the Order armed with handguns, with the axe at the belt for when the smoke clears."),
    "Order Crossbowmen": dict(dic="Order_Crossbowmen", models=["cwp_order_xbow"], tmpl="Handgunners Hv",
                              base="Knights of origo", name="Order Crossbowmen", short="Elite crossbowmen of the Order.",
                              desc="Brothers of the Order armed with steel crossbows and the axe."),
    "Britonus Mounted Knights": dict(dic="Britonus_Mounted_Knights", models=["english_knights", "english_knights_ug1"],
                                     tmpl="Cuirassiers", base="Cuirassiers", card="english_knights",
                                     name="Britonus Mounted Knights", short="Elite heavy cavalry.",
                                     desc="The knights of the Britonus school in full plate on barded horses. Few, costly and slow to raise, but nothing on the field rides harder."),
}
NOBLE_ARCHERS = dict(type="Luchniki", model="cwp_noble_archers", officers_from="Dismounted Polish Nobles",
                     card_from="dismounted_polish_nobles", name="Noble Archers",
                     short="Professional noble archers.",
                     desc="Polish nobles on foot with the war bow, under the nobles' banners, keeping the axe for close work.")


def rd(p, enc="latin-1"):
    return open(p, encoding=enc, newline="").read()


def entries():
    t = rd(os.path.join(DATA, "unit_models", "battle_models.modeldb"))
    E = {e['name']: e for e in parse(t)[2]}
    return E, {k.lower(): k for k in E}


def build():
    E, L = entries()
    for k, d in DONORS.items():
        e = E[L[d['model'].lower()]]
        bg.GUNS[k] = dict(model=e['name'], mesh=e['lods'][0][0], group=d['group'],
                          **({"sec_group": d['sec_group']} if d.get('sec_group') else {}),
                          **({"mount": d['mount']} if d.get('mount') else {}))
    bg.TARGETS.clear()
    for n, (src, fac, gun, *rest) in TARGETS.items():
        bg.TARGETS[n] = (L[src.lower()], fac, gun, *(rest or []))
    os.makedirs(STAGE, exist_ok=True)
    man = [bg.build(DATA, STAGE, n) for n in TARGETS]
    json.dump(man, open(os.path.join(STAGE, "manifest.json"), "w"), indent=1)
    print("built", len(man), "models ->", STAGE)


def block(edu, typ):
    m = re.search(rf"^type\s+{re.escape(typ)}[ \t]*\r?$.*?(?=^\s*$)", edu, re.M | re.S)
    assert m, typ
    return m


def lines(b, key):
    return re.findall(rf"^{key}\s.*$", b, re.M)


def setline(b, key, value_line):
    return re.sub(rf"^{key}\s.*$", lambda _: value_line, b, count=1, flags=re.M)


def install(dry):
    E, L = entries()
    man = {m['name']: m for m in json.load(open(os.path.join(STAGE, "manifest.json")))}
    P = lambda *a: os.path.join(DATA, *a)
    MODELDB, EDU, EDB, TXT = P("unit_models", "battle_models.modeldb"), P("export_descr_unit.txt"), \
        P("export_descr_buildings.txt"), P("text", "export_units.txt")

    def wr(p, s, enc="latin-1"):
        if not dry:
            open(p, "w", encoding=enc, newline="").write(s)

    if not dry:
        os.makedirs(BK, exist_ok=True)
        for f in (MODELDB, EDU, EDB, TXT):
            dst = os.path.join(BK, os.path.basename(f))
            if not os.path.exists(dst):
                shutil.copy2(f, dst)
        custom = P("unit_models", "_Units", "ss63_custom")
        for f in os.listdir(STAGE):
            if f.endswith((".mesh", ".texture")):
                shutil.copy2(os.path.join(STAGE, f), os.path.join(custom, f))

    # modeldb: one entry per built model (factions commonwealth/merc/slave), as install_gunmen.py does
    t = rd(MODELDB)
    count, (c0, c1), _ = parse(t)
    new = []
    for n, m in man.items():
        if n in E:
            print("modeldb: keep existing", n); continue
        src = E[m['src_entry']]; facs = ("commonwealth", "merc", "slave")
        new.append({'name': n, 'flag': src['flag'], 'lods': [(m['mesh'], 6400)],   # one LOD: must reach far (review)
                    'tex': [(f, m['body'][0], m['body'][1], m['sprite']) for f in facs],
                    'att': [(f, m['att'][0], m['att'][1], 0) for f in facs],
                    'mounts': [m['mount']], 'torch': src['torch']})
    body = t[:c0] + str(count + len(new)) + t[c1:]
    if not body.endswith("\r\n"):
        body += " \r\n"
    body += "".join(emit(e) for e in new)
    c2, _, E2 = parse(body)
    assert c2 == count + len(new) and len(E2) + 1 == c2
    print("modeldb:", count, "->", c2)
    wr(MODELDB, body)

    # EDU
    edu = rd(EDU)
    nl = "\r\n" if "\r\n" in edu else "\n"
    out = []
    for typ, u in UNITS.items():
        if re.search(rf"^type\s+{re.escape(typ)}[ \t]*\r?$", edu, re.M):
            print("EDU: already there", typ); continue
        tb = block(edu, u['tmpl']).group(0); bb = block(edu, u['base']).group(0)
        b = re.sub(r"^type(\s+).*$", lambda x: f"type{x.group(1)}{typ}", tb, count=1, flags=re.M)
        b = re.sub(r"^dictionary(\s+).*$", lambda x: f"dictionary{x.group(1)}{u['dic']}", b, count=1, flags=re.M)
        b = re.sub(r"^ownership(\s+).*$", lambda x: f"ownership{x.group(1)}commonwealth", b, count=1, flags=re.M)
        men = re.search(r"^soldier\s+[^,]+,\s*(\d+)\s*,\s*(\d+)\s*,\s*([\d.]+)", bb, re.M)
        b = re.sub(r"^(soldier\s+)[^,\r\n]+,\s*\d+\s*,\s*\d+\s*,\s*[\d.]+",
                   lambda x: f"{x.group(1)}{u['models'][0]}, {men.group(1)}, {men.group(2)}, {men.group(3)}", b, count=1, flags=re.M)
        n_ug = len(re.search(r"^armour_ug_models\s+(.*)$", b, re.M).group(1).split(","))
        ms = (u['models'] * n_ug)[:max(n_ug, len(u['models']))]
        b = re.sub(r"^(armour_ug_models\s+).*$", lambda x: x.group(1) + ", ".join(ms), b, count=1, flags=re.M)
        lv = re.search(r"^armour_ug_levels\s+(.*)$", b, re.M)
        if lv and len(lv.group(1).split(",")) != len(ms):   # levels and models must pair up
            lv0 = [x.strip() for x in lv.group(1).split(",")]
            lv1 = (lv0 + [lv0[-1]] * len(ms))[:len(ms)]
            b = re.sub(r"^(armour_ug_levels\s+).*$", lambda x: x.group(1) + ", ".join(lv1), b, count=1, flags=re.M)
        b = re.sub(r"^officer\s.*\n?", "", b, flags=re.M)        # officers come from the base unit
        offs = "".join(x + "\n" for x in lines(bb, "officer"))
        b = re.sub(r"^(soldier\s.*\n)", lambda x: x.group(1) + offs, b, count=1, flags=re.M)
        for key in ("banner faction", "banner holy"):
            src = re.search(rf"^{key}\s.*$", bb, re.M)
            if src and re.search(rf"^{key}\s", b, re.M):
                b = setline(b, key, src.group(0))
        out.append(b.replace("\r\n", "\n").rstrip("\n").replace("\n", nl))
    # Noble Archers: Luchniki on the nobles' model + banners
    na = NOBLE_ARCHERS
    m = block(edu, na['type']); b = m.group(0); nb = block(edu, na['officers_from']).group(0)
    if na['model'] not in b:
        b = re.sub(r"^(soldier\s+)[^,\r\n]+", lambda x: x.group(1) + na['model'], b, count=1, flags=re.M)
        n_ug = len(re.search(r"^armour_ug_models\s+(.*)$", b, re.M).group(1).split(","))
        b = re.sub(r"^(armour_ug_models\s+).*$", lambda x: x.group(1) + ", ".join([na['model']] * n_ug), b, count=1, flags=re.M)
        b = re.sub(r"^officer\s.*\r?\n?", "", b, flags=re.M)
        offs = "".join(x.rstrip("\r") + nl for x in lines(nb, "officer"))
        b = re.sub(r"^(soldier\s.*\n)", lambda x: x.group(1) + offs, b, count=1, flags=re.M)
        edu = edu[:m.start()] + b + edu[m.end():]
    if out:
        edu = edu.rstrip("\r\n") + nl + nl + nl + (nl + nl).join(out) + nl + nl
    print("EDU: +%d units, Noble Archers re-modelled" % len(out))
    wr(EDU, edu)

    # EDB: every Commonwealth recruit line of the base unit, cloned (cw_recruit_rules.py re-tiers them)
    edb = rd(EDB)
    res, added = [], 0
    by_base = {}
    for typ, u in UNITS.items():
        by_base.setdefault(u['base'], []).append(typ)
    have = set(re.findall(r'recruit_pool\s+"([^"]+)"', edb))
    for ln in edb.split("\n"):
        res.append(ln)
        mm = re.match(r'(\s*recruit_pool\s+)"([^"]+)"(.*)$', ln)
        if mm and mm.group(2) in by_base and "commonwealth" in mm.group(3):
            for typ in by_base[mm.group(2)]:
                if typ not in have:
                    res.append(f'{mm.group(1)}"{typ}"{mm.group(3)}'); added += 1
    print(f"EDB: +{added} recruit lines")
    wr(EDB, "\n".join(res))

    # text (UTF-16)
    txt = rd(TXT, "utf-16")
    add = []
    for typ, u in UNITS.items():
        if "{" + u['dic'] + "}" in txt:
            continue
        add += [f"{{{u['dic']}}}{u['name']}", f"{{{u['dic']}_descr}}{u['desc']}", f"{{{u['dic']}_descr_short}}{u['short']}"]
    ldic = re.search(r"^dictionary\s+([^\s;]+)", block(edu, "Luchniki").group(0), re.M).group(1)
    for key, val in ((ldic, na['name']), (ldic + "_descr", na['desc']), (ldic + "_descr_short", na['short'])):
        txt, k = re.subn(r"^\{" + re.escape(key) + r"\}[^\r\n]*", lambda _: "{" + key + "}" + val, txt, flags=re.M)
        if not k:
            add.append("{" + key + "}" + val)
    txt = txt.rstrip("\r\n") + "\r\n" + "\r\n".join(add) + "\r\n"
    print("text: +%d lines, Noble Archers renamed (%s)" % (len(add), ldic))
    wr(TXT, txt, "utf-16")

    # UI cards: base unit's card (or u['card'])
    edu_now = edu

    def dic_of(t):
        return re.search(r"^dictionary\s+([^\s;]+)", block(edu_now, t).group(0), re.M).group(1)
    jobs = [(u['dic'], u.get('card') or dic_of(u['base'])) for u in UNITS.values()] + [(ldic, na['card_from'])]
    for dic, sdic in jobs:
        for sub, pat, dst, dirs in (("units", f"#{sdic}.tga", f"#{dic}.tga", ("commonwealth", "mercs")),
                                    ("unit_info", f"{sdic}_info.tga", f"{dic}_info.tga", ("commonwealth",))):
            cands = [P("ui", sub, "commonwealth", pat)] + glob.glob(P("ui", sub, "*", pat))
            src = next((c for c in cands if os.path.exists(c)), None)
            if not src:
                print("ui: NO SOURCE for", sub, pat); continue
            for d in dirs:
                target = P("ui", sub, d, dst)
                if not dry:
                    if os.path.exists(target) and not os.path.exists(os.path.join(BK, "ui_" + d + "_" + dst)):
                        shutil.copy2(target, os.path.join(BK, "ui_" + d + "_" + dst))
                    if os.path.normcase(os.path.abspath(src)) != os.path.normcase(os.path.abspath(target)):
                        shutil.copy2(src, target)
            print("ui:", sub, dst, "<-", os.path.relpath(src, DATA))
    print("DRY RUN" if dry else "installed")


if __name__ == "__main__":
    {"build": lambda: build(), "install": lambda: install("--dry" in sys.argv)}[sys.argv[1]]()
