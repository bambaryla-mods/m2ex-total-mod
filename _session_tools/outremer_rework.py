"""Outremer (Jerusalem protectorate) model rework, user notes 2026-12-07.
usage: python outremer_rework.py build            stage the weapon swaps in _stage_outremer + texpreview sheets
       python outremer_rework.py apply [--dry]    backup, install textures/models, EDU/EDB/text edits

  * Light Spears / Light Halberds  -> the Light Swords bodies (KoJ sergeant L0, KoJ templar brother L1+) with a spear /
    a halberd. Halberds: no shield. Light Swords + Light Spears kite shields: the Jerusalem cross (outremer_cross.py).
  * Medium Halberds                -> the Medium Swords body (dismounted Jerusalem knights) with a halberd, no shield.
  * Outremer Archers stays the professional (medium) archer, on the Medium Swords body with a bow (sword sidearm);
    NEW Outremer Light Archers (militia) on the Light Swords bodies with a bow (sword sidearm, no shield).
  * Light Crossbows <-> Heavy Crossbows: models swapped (soldier line + armour_ug_models), stats stay.
  * Outremer Heavy Spears          -> the Heavy Swords body (Antioch foot knights) with a spear, shield kept;
    NEW Outremer Medium Spears (professional) takes the old Heavy Spears model (dismounted Jerusalem knights 4).
New units' stats: Byzantine Medium Spears / English Light Archers (the same CW-average tier stats every nation uses).
Backup: data/_backup_outremer_2026-12-07."""
import os, sys, re, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "unit_models"))
import build_gunmen as bg
from modeldb import parse, emit
import medm_import as mi
import outremer_cross

SS = os.path.abspath(os.path.join(HERE, ".."))
SD = os.path.join(SS, "data")
MODDB = os.path.join(SD, "unit_models", "battle_models.modeldb")
EDU = os.path.join(SD, "export_descr_unit.txt")
EDB = os.path.join(SD, "export_descr_buildings.txt")
TXT = os.path.join(SD, "text", "export_units.txt")
BK = os.path.join(SD, "_backup_outremer_2026-12-07")
STAGE = os.path.join(HERE, "_stage_outremer")
CUSTOM = "unit_models/_Units/ss63_custom"
FACS = ["commonwealth", "slave", "merc"]

LS0, LS1 = "prot_koj_sergeant_men_at_arms_jerusalem", "prot_koj_templar_brothers2_jerusalem"   # Light Swords L0 / L1+
MS = "prot_dismounted_jerusalem_knights_jerusalem"                                           # Medium Swords
HS = "prot_caval_antioch_inf_jerusalem"                                                      # Heavy Swords
OLD_HSPEAR = "prot_dismounted_jerusalem_knights4_jerusalem"                                  # old Heavy Spears
LXB = ["prot_koj_armoured_sergeants_crossbowmen_jerusalem", "prot_koj_armoured_sergeants_crossbowme2_jerusalem"]
HXB = "prot_peasant_crossbowme2_jerusalem"
CROSS_TEX = f"{CUSTOM}/outremer_kite_cross_diff.texture"
KITE_NORM = "unit_models/_Units/protectorates/koj/textures/9koj_kite_shields_norm_1.texture"

# donors: the proven ones of orders_build/convert.py + build_cw_power_units.py
DONORS = {
    "o_spear": dict(model="triarii", group="Short Spear_01",
                    mount=dict(type="None", pskel="MTW2_Spear", sskel="", pri=["MTW2_Spear_primary", "fs_test_shield"], sec=[])),
    # the CRPFR halberd the Outremer halberds already carry (crp_halb_krakow is no longer in the modeldb; this mesh holds
    # its halberd as gun_1 + the secondary grip as secondary_1, with the mount of the halberd units)
    "o_halberd": dict(model="prot_peasants_jerusalem_halberd", group="gun_1", sec_group="secondary_1"),
    "o_bow": dict(model="luchniki", group="luk_01", extra=["colchan_01"],        # + its quiver (extra_into)
                  mount=dict(type="None", pskel="MTW2_Mass_Bowman", sskel="MTW2_Non_Shield",
                             pri=["MTW2_Bowman_Primary"], sec=["MTW2_Sword_Primary"])),
}
KOJ = {"cats": {"Att": "shield"}}         # the KoJ sergeant kite shields sit in category 'Att' (always drawn)
# bows: no donor hip parts (luchniki's axe), its quiver goes into the body's single hands group
BOW_KOJ = dict(KOJ, gun_hip=False, extra_into="hands2")
BOW_MS = {"gun_hip": False, "extra_into": "hands01"}
TARGETS = {  # new model: (body entry, donor, opts)
    "prot_outremer_lspear0": (LS0, "o_spear", {"keep_shields": True, "grip": True}),
    "prot_outremer_lspear1": (LS1, "o_spear", {"keep_shields": True, "grip": True}),
    "prot_outremer_lhalb0": (LS0, "o_halberd", KOJ),
    "prot_outremer_lhalb1": (LS1, "o_halberd", KOJ),
    "prot_outremer_lbow0": (LS0, "o_bow", BOW_KOJ),
    "prot_outremer_lbow1": (LS1, "o_bow", BOW_KOJ),
    "prot_outremer_mhalb": (MS, "o_halberd", {}),
    "prot_outremer_mbow": (MS, "o_bow", BOW_MS),
    "prot_outremer_hspear": (HS, "o_spear", {"keep_shields": True, "grip": True}),
}


def rd(p, enc="latin-1"):
    return open(p, encoding=enc, newline="").read()


def wr(p, s, enc="latin-1"):
    open(p, "w", encoding=enc, newline="").write(s)


def entries():
    return {e["name"]: e for e in parse(rd(MODDB))[2]}


def register():
    E = entries()
    for k, d in DONORS.items():
        g = dict(d); g["mesh"] = E[d["model"]]["lods"][0][0]
        bg.GUNS[k] = g


def build():
    register()
    if os.path.isdir(STAGE):
        shutil.rmtree(STAGE)
    os.makedirs(STAGE)
    recs = []
    for new, (body, donor, opts) in TARGETS.items():
        bg.TARGETS[new] = (body, "commonwealth", donor, opts)
        m = bg.build(SD, STAGE, new); m["base"] = body
        if body in (LS0, LS1) and opts.get("keep_shields"):     # kite shields stay: they get the Jerusalem cross
            if m["att"][0].startswith(CUSTOM + "/"):             # weapon packed into an att copy: paint that copy
                import texio
                f = os.path.join(STAGE, os.path.basename(m["att"][0]))
                im, hdr = texio.load(f); texio.save(f, outremer_cross.paint(im), hdr)
            else:
                m["att"] = [CROSS_TEX, KITE_NORM]
        recs.append(m)
    json.dump(recs, open(os.path.join(STAGE, "manifest.json"), "w"), indent=1)
    return recs


def stage_path(p):
    """a manifest texture path: staged copies live in STAGE until apply copies them to ss63_custom"""
    if p.startswith(CUSTOM + "/") and os.path.exists(os.path.join(STAGE, os.path.basename(p))):
        return os.path.join(STAGE, os.path.basename(p))
    return os.path.join(SD, p)


def previews(recs):
    from PIL import Image
    import texpreview
    tiles = []
    for m in recs:
        for mode in ("primary", "secondary"):
            out = os.path.join(STAGE, f"_prev_{m['name']}_{mode}.png")
            texpreview.render(os.path.join(STAGE, os.path.basename(m["mesh"])), stage_path(m["body"][0]),
                              stage_path(m["att"][0]), out, mode)
            tiles.append(out)
    return tiles


def _entry(man, E):
    b = E[man["base"]]
    return {"name": man["name"], "flag": b["flag"], "lods": [(man["mesh"], 1000000)],
            "tex": [(f, man["body"][0], man["body"][1], man["sprite"]) for f in FACS],
            "att": [(f, man["att"][0], man["att"][1], 0) for f in FACS],
            "mounts": [dict(man["mount"], **({"sskel": "", "sec": []} if man.get("sidearm") is False else {}))],
            "torch": b["torch"]}


def set_cross_att(t):
    """Light Swords bodies (only the Outremer Light Swords use them): att -> the cross sheet"""
    count, span, E = parse(t)
    for name in (LS0, LS1):
        e = [x for x in E if x["name"] == name][0]
        e2 = dict(e, att=[(f, CROSS_TEX, KITE_NORM, z) for f, _a, _b, z in e["att"]])
        s0, s1 = e["span"]
        t = t[:s0] + emit(e2).rstrip("\r\n") + t[s1:]
        count, span, E = parse(t)
    return t


# ---------------------------------------------------------------- EDU
def block(t, ty):
    m = re.search(r"(?ms)^type\s+" + re.escape(ty) + r"[ \t]*\r?\n.*?(?=^type\s|\Z)", t)
    assert m, ty
    return m


def set_line(b, key, val):
    nb, n = re.subn(r"(?m)^%s\s+[^\r\n]*" % re.escape(key), lambda _m: f"{key:<16} {val}" if len(key) < 16 else f"{key} {val}", b, count=1)
    assert n == 1, key
    return nb


def soldier(b, model):
    nb, n = re.subn(r"(?m)^(soldier\s+)[^,]+", lambda m: m.group(1) + model, b, count=1)
    assert n == 1
    return nb


def models(b, ms):
    return set_line(b, "armour_ug_models", ", ".join(ms))


STAT_KEYS = ("class", "voice_type", "banner faction", "mount_effect", "attributes", "formation", "stat_health", "stat_pri",
             "stat_pri_attr", "stat_sec", "stat_sec_attr", "stat_pri_armour", "stat_sec_armour", "stat_heat", "stat_ground",
             "stat_mental", "stat_charge_dist", "stat_fire_delay", "stat_food", "stat_cost", "armour_ug_levels",
             "recruit_priority_offset")


def take_stats(b, tmpl, soldier_count_from):
    """b gets every stat line of tmpl (block text) and its soldier count/size; lines tmpl lacks are dropped from b"""
    def lines(x):
        return {k: re.search(r"(?m)^%s\s+[^\r\n]*" % re.escape(k), x) for k in STAT_KEYS}
    tl, bl = lines(tmpl), lines(b)
    for k in STAT_KEYS:
        if tl[k] and bl[k]:
            b = b.replace(bl[k].group(0), tl[k].group(0), 1)
        elif bl[k] and not tl[k]:
            b = re.sub(r"(?m)^%s\s+[^\r\n]*\r?\n" % re.escape(k), "", b, count=1)
        elif tl[k] and not bl[k]:
            raise AssertionError(("template line missing in target", k))
    sc = re.search(r"(?m)^soldier\s+[^,]+(,[^\r\n]*)", soldier_count_from).group(1)
    return re.sub(r"(?m)^(soldier\s+[^,]+)[^\r\n]*", lambda m: m.group(1) + sc, b, count=1)


def edu_edit(t):
    nl = "\r\n"
    # Light Spears / Light Halberds: Light Swords bodies, chain like Light Swords (L0 sergeant, L1+ templar brother)
    for ty, a, z in (("Outremer Light Spears", "prot_outremer_lspear0", "prot_outremer_lspear1"),
                     ("Outremer Light Halberds", "prot_outremer_lhalb0", "prot_outremer_lhalb1")):
        m = block(t, ty); b = m.group(0)
        n = len(re.search(r"(?m)^armour_ug_levels\s+([^\r\n]*)", b).group(1).split(","))
        b = models(soldier(b, a), [a] + [z] * (n - 1))
        t = t[:m.start()] + b + t[m.end():]
    # Medium Halberds: Medium Swords body + halberd, no shield -> shield armour 0
    m = block(t, "Outremer Medium Halberds"); b = m.group(0)
    b = models(soldier(b, "prot_outremer_mhalb"), ["prot_outremer_mhalb"] * 2)
    b = re.sub(r"(?m)^(stat_pri_armour\s+\d+,\s*\d+,\s*)\d+", r"\g<1>0", b, count=1)
    t = t[:m.start()] + b + t[m.end():]
    # Archers (medium): Medium Swords body + bow
    m = block(t, "Outremer Archers"); b = m.group(0)
    b = models(soldier(b, "prot_outremer_mbow"), ["prot_outremer_mbow"] * 2)
    b = re.sub(r"(?m)^(stat_pri_armour\s+\d+,\s*\d+,\s*)\d+", r"\g<1>0", b, count=1)       # no shield (bow + sword)
    t = t[:m.start()] + b + t[m.end():]
    # NEW Light Archers: cloned from Outremer Archers, English Light Archers' stats, Light Swords bodies + bow
    arch = block(t, "Outremer Archers").group(0)
    ela = block(t, "English Light Archers").group(0)
    la = take_stats(arch, ela, ela)
    la = re.sub(r"(?m)^type\s+[^\r\n]*", "type             Outremer Light Archers", la, count=1)
    la = re.sub(r"(?m)^dictionary\s+[^\r\n]*",
                "dictionary       Prot_Outremer_Light_Archers      ; Outremer Light Archers (native protectorate)", la, count=1)
    n = len(re.search(r"(?m)^armour_ug_levels\s+([^\r\n]*)", la).group(1).split(","))
    la = models(soldier(la, "prot_outremer_lbow0"), ["prot_outremer_lbow0"] + ["prot_outremer_lbow1"] * (n - 1))
    la = re.sub(r"(?m)^(stat_pri_armour\s+\d+,\s*\d+,\s*)\d+", r"\g<1>0", la, count=1)
    la = re.sub(r"(?m)^category\s+[^\r\n]*", "category         infantry", la, count=1)
    m = block(t, "Outremer Light Crossbows")              # roster order: light archers before the light crossbows
    t = t[:m.start()] + la.rstrip("\r\n") + nl + nl + t[m.start():]
    # crossbow model swap
    ml, mh = block(t, "Outremer Light Crossbows"), block(t, "Outremer Heavy Crossbows")
    bl, bh = ml.group(0), mh.group(0)
    nl_ = len(re.search(r"(?m)^armour_ug_levels\s+([^\r\n]*)", bl).group(1).split(","))
    nh_ = len(re.search(r"(?m)^armour_ug_levels\s+([^\r\n]*)", bh).group(1).split(","))
    bl = models(soldier(bl, HXB), [HXB] * nl_)
    bl = re.sub(r"(?m)^(stat_pri_armour\s+\d+,\s*\d+,\s*)\d+", r"\g<1>0", bl, count=1)   # the unarmoured xbow men carry no shield
    bh = models(soldier(bh, LXB[0]), (LXB + [LXB[1]] * nh_)[:nh_])
    t = t[:ml.start()] + bl + t[ml.end():mh.start()] + bh + t[mh.end():]
    # Heavy Spears: Heavy Swords body + spear; NEW Medium Spears = old Heavy Spears model with medium spear stats
    m = block(t, "Outremer Heavy Spears"); hb = m.group(0)
    bms = block(t, "Byzantine Medium Spears").group(0)
    ms = take_stats(hb, bms, bms)
    ms = re.sub(r"(?m)^type\s+[^\r\n]*", "type             Outremer Medium Spears", ms, count=1)
    ms = re.sub(r"(?m)^dictionary\s+[^\r\n]*",
                "dictionary       Prot_Outremer_Medium_Spears      ; Outremer Medium Spears (native protectorate)", ms, count=1)
    ms = re.sub(r"(?m)^category\s+[^\r\n]*", "category         infantry ;Quality Spear", ms, count=1)
    n = len(re.search(r"(?m)^armour_ug_levels\s+([^\r\n]*)", ms).group(1).split(","))
    ms = models(soldier(ms, OLD_HSPEAR), [OLD_HSPEAR] * n)
    hb = models(soldier(hb, "prot_outremer_hspear"), ["prot_outremer_hspear"] * 2)
    t = t[:m.start()] + ms.rstrip("\r\n") + nl + nl + hb + t[m.end():]
    return t


# ---------------------------------------------------------------- EDB
def edb_edit(t):
    out = []
    for l in t.split("\n"):
        m = re.match(r'^(\s*recruit_pool\s+)"Outremer (Light Crossbows|Medium Halberds)"(.*)$', l)
        if m and m.group(2) == "Light Crossbows":         # light archers: the light crossbows' lines, just before them
            out.append(f'{m.group(1)}"Outremer Light Archers"{m.group(3)}')
        out.append(l)
        if m and m.group(2) == "Medium Halberds":         # medium spears: the medium halberds' lines, just after them
            out.append(f'{m.group(1)}"Outremer Medium Spears"{m.group(3)}')
    return "\n".join(out)


# ---------------------------------------------------------------- text
NEW_TEXT = {
    "Prot_Outremer_Light_Archers": ("Outremer Light Archers", "Outremer militia regiment, raised only in the region where its foreign legion has its headquarters.",
                                    "Outremer militia regiment (foreign legion)."),
    "Prot_Outremer_Medium_Spears": ("Outremer Medium Spears", "Outremer professional regiment, raised only in the region where its foreign legion has its headquarters.",
                                    "Outremer professional regiment (foreign legion)."),
}


def text_edit(t):
    for dic, (name, descr, short) in NEW_TEXT.items():
        assert "{" + dic + "}" not in t, dic
        anchor = {"Prot_Outremer_Light_Archers": "{Prot_Outremer_Light_Crossbows}",
                  "Prot_Outremer_Medium_Spears": "{Prot_Outremer_Medium_Swords}"}[dic]
        i = t.index(anchor)
        nl = "\r\n" if t[t.index("\n", i) - 1] == "\r" else "\n"
        add = f"{{{dic}}}{name}{nl}{{{dic}_descr}}{descr}{nl}{{{dic}_descr_short}}{short}{nl}"
        t = t[:i] + add + t[i:]
    return t


def apply(dry):
    recs = json.load(open(os.path.join(STAGE, "manifest.json")))
    E = entries()
    assert not any(n in E for n in TARGETS), "already installed"
    edu2 = edu_edit(rd(EDU)); edb2 = edb_edit(rd(EDB)); txt2 = text_edit(rd(TXT, "utf-16"))
    print("EDU types +%d" % (len(re.findall(r"(?m)^type\s", edu2)) - len(re.findall(r"(?m)^type\s", rd(EDU)))),
          "EDB lines +%d" % (edb2.count("recruit_pool") - rd(EDB).count("recruit_pool")))
    if dry:
        return
    os.makedirs(BK, exist_ok=True)
    for p in (MODDB, EDU, EDB, TXT):
        b = os.path.join(BK, os.path.basename(p))
        if not os.path.exists(b):
            shutil.copy2(p, b)
    # cross sheet + Light Swords att
    im, hdr = outremer_cross.build()
    import texio
    texio.save(os.path.join(SD, CROSS_TEX), im, hdr)
    wr(MODDB, set_cross_att(rd(MODDB)))
    # built models (their att copies were made from the ORIGINAL kite sheet: repaint the KoJ ones with the cross)
    for m in recs:
        for f in os.listdir(STAGE):
            if f.startswith(m["name"] + "_") and not f.endswith(".png"):
                shutil.copy2(os.path.join(STAGE, f), os.path.join(SD, CUSTOM, f))
    E = entries()
    mi.install([_entry(m, E) for m in recs], {}, BK, False)
    wr(EDU, edu2); wr(EDB, edb2); wr(TXT, txt2, "utf-16")
    print("applied; backup", BK)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    if cmd == "build":
        r = build()
        print("\n".join(previews(r)))
    elif cmd == "apply":
        apply("--dry" in sys.argv)
