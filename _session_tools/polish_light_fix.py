"""Polish regional light infantry fix (2026-11-30, user: "polish light swords actually javelinmen"; "halberdmen to
twohanders - just give them a twohanded sword where [the halberd] is").
usage: python polish_light_fix.py [--dry | --apply]

1. "Polish Light Swords" stood on the Baltic javelinman model (MTW2_Fast_Javelin + Fast_Mace) with sword-only stats:
   stats become javelin + mace, display name "Polish Light Javelins".
2. "Polish Light Halberds": the same Polish spearman bodies the halberd conversion used (prot_pol_spearmn_poland /
   prot_pol_spearm2_poland) get the Teutonic Order two-hander ("2h sword_47" of om_teutonic_twoh_0, the knightly
   orders' ord_twoh weapon) as the only weapon -> prot_pol_spearm{n,2}_poland_twoh; display "Polish Light Two-Handers".
Internal type names stay (army sort / recruit groups / research key on them). Afterwards re-run gen_army_sort.py.
Backup: data/_backup_polish_light_2026-11-30/.
"""
import os, re, sys, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "unit_models"))
sys.path.insert(0, os.path.join(HERE, "me_build"))
SS = os.path.dirname(HERE)
SD = os.path.join(SS, "data")
BK = os.path.join(SD, "_backup_polish_light_2026-11-30")
STAGE = os.path.join(HERE, "unit_models", "_stage_polish_twoh")
CUSTOM = os.path.join(SD, "unit_models", "_Units", "ss63_custom")
EDU = os.path.join(SD, "export_descr_unit.txt")
TXT = os.path.join(SD, "text", "export_units.txt")
MODDB = os.path.join(SD, "unit_models", "battle_models.modeldb")
FACS = ["commonwealth", "slave", "merc"]
BODIES = {"prot_pol_spearmn_poland": "prot_pol_spearmn_poland_twoh",
          "prot_pol_spearm2_poland": "prot_pol_spearm2_poland_twoh"}

JAV = {"class": "skirmish", "voice_type": "Light",
       "formation": "1.2, 1.2, 2.4, 2.4, 4, square",
       "stat_pri": "12, 4, javelin, 55, 4, thrown, missile_mechanical, piercing, spear, 0, 1",
       "stat_pri_attr": "thrown",
       "stat_sec": "12, 1, no, 0, 0, melee, melee_simple, blunt, mace, 0, 1",
       "stat_sec_attr": "no"}
TWOH = {"formation": "1.2, 1.2, 2.4, 2.4, 5, square",
        "stat_pri": "14, 3, no, 0, 0, melee, melee_blade, slashing, sword, 30, 1",
        "stat_pri_attr": "ap",
        "stat_pri_armour": "9, 10, 0, metal"}          # no shield in hand
NAMES = {"Prot_Polish_Light_Swords": ("Polish Light Javelins",
                                      "Polish militia regiment of javelinmen, raised only in the castles of the Polish lands. "
                                      "They soften the enemy line with javelins and fight on with maces."),
         "Prot_Polish_Light_Halberds": ("Polish Light Two-Handers",
                                        "Polish militia regiment armed with two-handed swords, raised only in the castles of "
                                        "the Polish lands. No shields; the great blades cut through armour.")}


def rd(p, enc="latin-1"):
    return open(p, encoding=enc, newline="").read()


def build_models():
    import build_gunmen as bg
    from modeldb import parse
    from orders_build import shields as OS
    from guns_mesh import Mesh                     # (the mesh class strip_held expects)
    E = {e["name"]: e for e in parse(rd(MODDB))[2]}
    d = E["om_teutonic_twoh_0"]
    bg.GUNS["pol_twoh"] = dict(model=d["name"], mesh=d["lods"][0][0], group="2h sword_47",
                               mount=dict(type="None", pskel="MTW2_2HSwordsman", sskel="",
                                          pri=["MTW2_2HSwordsman_Primary"], sec=[]))
    if os.path.isdir(STAGE):
        shutil.rmtree(STAGE)
    os.makedirs(STAGE)
    recs = []
    for src, out in BODIES.items():
        bg.TARGETS[out] = (src, "commonwealth", "pol_twoh", {"keep_shields": True})
        man = bg.build(SD, STAGE, out)
        mp = os.path.join(STAGE, f"{out}_lod0.mesh")
        m = Mesh(mp)
        n = OS.strip_held(m)
        if n:
            m.save(mp)
        print(f"  {out}: held shield pieces removed {n}")
        recs.append((man, E[src]))
    return recs


def install_models(recs):
    import medm_import as mi
    entries, files = [], []
    for man, src in recs:
        for f in os.listdir(STAGE):
            if f.startswith(man["name"] + "_"):
                shutil.copy2(os.path.join(STAGE, f), os.path.join(CUSTOM, f))
                files.append(f)
        entries.append({"name": man["name"], "flag": src["flag"], "lods": [(man["mesh"], 1000000)],
                        "tex": [(f, man["body"][0], man["body"][1], "") for f in FACS],
                        "att": [(f, man["att"][0], man["att"][1], 0) for f in FACS],
                        "mounts": [man["mount"]], "torch": src["torch"]})
    print(f"  copied {len(files)} files; modeldb -> {mi.install(entries, {}, BK, False)}")


def set_fields(block, vals):
    for k, v in vals.items():
        block, n = re.subn(rf"(?m)^({re.escape(k)}\s+)[^\r\n]*", lambda m: m.group(1) + v, block, count=1)
        assert n == 1, k
    return block


def edit_edu(t):
    def sub(t, typ, fn):
        m = re.search(rf"(?ms)^type\s+{re.escape(typ)}\s*$.*?(?=^type\s|\Z)", t)
        assert m, typ
        return t[:m.start()] + fn(m.group(0)) + t[m.end():]

    t = sub(t, "Polish Light Swords", lambda b: set_fields(b, JAV))

    def twoh(b):
        b = set_fields(b, TWOH)
        for src, out in BODIES.items():
            b = b.replace(f"{src}_halberd", out)
        b = re.sub(r"(?m)^mount_effect[^\r\n]*\r?\n", "", b)     # (halberd-era anti-horse bonus)
        assert "_halberd" not in b
        return b
    return sub(t, "Polish Light Halberds", twoh)


def edit_text(t):
    for dic, (name, descr) in NAMES.items():
        for key, val in ((dic, name), (dic + "_descr", descr), (dic + "_descr_short", name + " (regional).")):
            t, n = re.subn(rf"(?m)^\{{{re.escape(key)}\}}[^\r\n]*", lambda m: "{" + key + "}" + val, t, count=1)
            assert n == 1, key
    return t


def main(mode):
    recs = build_models()
    edu, txt = edit_edu(rd(EDU)), edit_text(rd(TXT, "utf-16"))
    print("EDU and text edits prepared")
    if mode != "--apply":
        print(f"DRY RUN (models staged in {STAGE})")
        return 0
    os.makedirs(BK, exist_ok=True)
    for p in (EDU, TXT, MODDB):
        if not os.path.exists(os.path.join(BK, os.path.basename(p))):
            shutil.copy2(p, BK)
    install_models(recs)
    open(EDU, "w", encoding="latin-1", newline="").write(edu)
    open(TXT, "w", encoding="utf-16", newline="").write(txt)
    print(f"written; backup {BK}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "--dry"))
