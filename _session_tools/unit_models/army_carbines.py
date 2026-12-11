"""Army Horses (EDU 'Swordsmen of Empire mounted Hv') as dragoons: full-size carbines instead of pistols (2026-11-22).
usage: python army_carbines.py build              -> _stage_army_carbines/ + texpreview PNGs
       python army_carbines.py install [--dry]    -> ss63_custom files, modeldb entries, EDU, text

army_horses0/1 keep their bodies and boar spear; both pistol groups become the mounted arquebus of
eu1_mounted_arquebusiers0 (made for the MTW2_HR_Arquebus clips). New models cwp_army_carbine0/1.
Backup: data/_backup_army_carbines_2026-11-22 (first install only).
"""
import sys, os, re, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_gunmen as bg
import build_cw_power_units as cwp
from order_origo import upsert_models

DATA = cwp.DATA
STAGE = os.path.join(HERE, "_stage_army_carbines")
BK = os.path.join(DATA, "_backup_army_carbines_2026-11-22")
UNIT = "Swordsmen of Empire mounted Hv"
CARBINE = dict(model="eu1_mounted_arquebusiers0", group="arquebus_32",
               mount=dict(type="Horse", pskel="MTW2_HR_Arquebus", sskel="MTW2_HR_Spear",
                          pri=["MTW2_Arquebus_Primary"], sec=["MTW2_HR_spear_Primary"]))
TARGETS = {"cwp_army_carbine0": ("army_horses0", "commonwealth", "carbine"),
           "cwp_army_carbine1": ("army_horses1", "commonwealth", "carbine")}
UG = ["cwp_army_carbine0", "cwp_army_carbine1", "cwp_army_carbine1", "cwp_army_carbine1"]
STAT_PRI = "stat_pri         20, 3, mounted_arquebus_bullet, 120, 15, missile, missile_gunpowder, piercing, none, musket_shot_set, 0, 1"
TEXT = {"Swordsmen_of_Empire_mounted_Hv_descr": "Dragoons: armoured horsemen with full-size carbines, firing from the saddle before closing with the spear.",
        "Swordsmen_of_Empire_mounted_Hv_descr_short": "Carbine cavalry."}


def build():
    E, L = cwp.entries()
    e = E[L[CARBINE['model'].lower()]]
    bg.GUNS["carbine"] = dict(model=e['name'], mesh=e['lods'][0][0], group=CARBINE['group'], mount=CARBINE['mount'])
    bg.TARGETS.clear()
    for n, (src, fac, gun) in TARGETS.items():
        bg.TARGETS[n] = (L[src.lower()], fac, gun)
    os.makedirs(STAGE, exist_ok=True)
    man = [bg.build(DATA, STAGE, n) for n in TARGETS]
    json.dump(man, open(os.path.join(STAGE, "manifest.json"), "w"), indent=1)
    import texpreview
    full = lambda p: os.path.join(STAGE, os.path.basename(p)) if "ss63_custom" in p else bg.norm_path(DATA, p)
    for m in man:
        texpreview.render(os.path.join(STAGE, os.path.basename(m['mesh'])), full(m['body'][0]), full(m['att'][0]),
                          os.path.join(STAGE, f"{m['name']}_primary.png"), mode="primary")
    print("built", len(man), "->", STAGE)


def install(dry):
    E, _ = cwp.entries()
    man = json.load(open(os.path.join(STAGE, "manifest.json")))
    P = lambda *a: os.path.join(DATA, *a)
    MODELDB, EDU, TXT = P("unit_models", "battle_models.modeldb"), P("export_descr_unit.txt"), P("text", "export_units.txt")
    custom = P("unit_models", "_Units", "ss63_custom")

    def wr(p, s, enc="latin-1"):
        if not dry:
            open(p, "w", encoding=enc, newline="").write(s)

    if not dry:
        if not os.path.exists(BK):
            os.makedirs(BK)
            for f in (MODELDB, EDU, TXT):
                shutil.copy2(f, BK)
        for f in os.listdir(STAGE):
            if f.endswith((".mesh", ".texture")):
                shutil.copy2(os.path.join(STAGE, f), os.path.join(custom, f))
    wr(MODELDB, upsert_models(cwp.rd(MODELDB), man, E))

    edu = cwp.rd(EDU)
    m = cwp.block(edu, UNIT); b = m.group(0)
    b = re.sub(r"^(soldier\s+)[^,\r\n]+", lambda x: x.group(1) + UG[0], b, count=1, flags=re.M)
    b = re.sub(r"^armour_ug_models\s+[^\r\n]*", lambda _: "armour_ug_models " + ", ".join(UG), b, count=1, flags=re.M)
    b = re.sub(r"^stat_pri\s[^\r\n]*", lambda _: STAT_PRI, b, count=1, flags=re.M)
    edu = edu[:m.start()] + b + edu[m.end():]
    print("EDU:", UNIT, "->", UG, "| carbine range 120")
    wr(EDU, edu)

    txt = cwp.rd(TXT, "utf-16")
    for k, v in TEXT.items():
        txt, n = re.subn(r"^\{" + re.escape(k) + r"\}[^\r\n]*", lambda _: "{" + k + "}" + v, txt, flags=re.M)
        print("text:", k, n)
    wr(TXT, txt, "utf-16")
    print("DRY RUN" if dry else "installed")


if __name__ == "__main__":
    {"build": lambda: build(), "install": lambda: install("--dry" in sys.argv)}[sys.argv[1]]()
