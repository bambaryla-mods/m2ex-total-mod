"""Pospolite Ruszenie with Halberds (EDU "Polish Halberdmen") levels 0-2 carried spears + shields (2026-12-10, user:
"pospolite with halberds on unupgraded look have spears, not halberds").
The three Polish protectorate spear bodies get the CRPFR halberd (primary + secondary grip) of pospolite_halberds0
(the old Pospolite halberd look; the base-game halberd militia weapon); their held shields ('s' / 'pav' groups) become
the halberd's secondary grip, so no shield is left. Mount = MTW2_Halberd_Primary / MTW2_Halberd_Secondary.
New models: <body>_halb in data/unit_models/_Units/ss63_custom. Only the Polish Halberdmen block is edited.
usage: python pospolite_halberd_looks.py [--dry | --apply]
Backup: data/_backup_pospolite_halb_2026-12-10/.
"""
import os, re, sys, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "unit_models"))
sys.path.insert(0, os.path.join(HERE, "me_build"))
SS = os.path.dirname(HERE)
SD = os.path.join(SS, "data")
BK = os.path.join(SD, "_backup_pospolite_halb_2026-12-10")
STAGE = os.path.join(HERE, "unit_models", "_stage_pospolite_halb")
CUSTOM = os.path.join(SD, "unit_models", "_Units", "ss63_custom")
EDU = os.path.join(SD, "export_descr_unit.txt")
MODDB = os.path.join(SD, "unit_models", "battle_models.modeldb")
FACS = ["commonwealth", "slave", "merc"]
UNIT = "Polish Halberdmen"
BODIES = {  # spear body -> (new model, the body's held-shield group category)
    "prot_pol_spearmn_poland": ("prot_pol_spearmn_poland_halb", "s"),
    "prot_pol_spearm2_poland": ("prot_pol_spearm2_poland_halb", "s"),
    "prot_polish_hevyspear_poland": ("prot_polish_hevyspear_poland_halb", "pav"),
}


def rd(p, enc="latin-1"):
    return open(p, encoding=enc, newline="").read()


def build_models():
    import build_gunmen as bg
    from modeldb import parse
    E = {e["name"]: e for e in parse(rd(MODDB))[2]}
    d = E["pospolite_halberds0"]
    bg.GUNS["pos_halberd"] = dict(model=d["name"], mesh=d["lods"][0][0],
                                  group="halberd primary_44", sec_group="halberd secondary_46",
                                  mount=dict(type="None", pskel="MTW2_Halberd_Primary", sskel="MTW2_Halberd_Secondary",
                                             pri=["MTW2_Pike_primary"], sec=["MTW2_Pike_primary"]))
    if os.path.isdir(STAGE):
        shutil.rmtree(STAGE)
    os.makedirs(STAGE)
    recs = []
    for src, (out, shield_cat) in BODIES.items():
        bg.TARGETS[out] = (src, "commonwealth", "pos_halberd", {"cats": {shield_cat: "shield"}})
        man = bg.build(SD, STAGE, out)
        print(f"  built {out}")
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
                        "tex": [(f, man["body"][0], man["body"][1], src["tex"][0][3]) for f in FACS],
                        "att": [(f, man["att"][0], man["att"][1], 0) for f in FACS],
                        "mounts": [man["mount"]], "torch": src["torch"]})
    print(f"  copied {len(files)} files; modeldb -> {mi.install(entries, {}, BK, False)}")


def edit_edu(t):
    m = re.search(rf"(?ms)^type\s+{re.escape(UNIT)}\s*$.*?(?=^type\s|\Z)", t)
    assert m, UNIT
    b = m.group(0)
    for src, (out, _) in BODIES.items():
        b, n = re.subn(rf"\b{re.escape(src)}\b", out, b)
        assert n >= 1, src
    return t[:m.start()] + b + t[m.end():]


def main(mode):
    recs = build_models()
    edu = edit_edu(rd(EDU))
    if mode != "--apply":
        print(f"DRY RUN (models staged in {STAGE})")
        return 0
    os.makedirs(BK, exist_ok=True)
    for p in (EDU, MODDB):
        if not os.path.exists(os.path.join(BK, os.path.basename(p))):
            shutil.copy2(p, BK)
    install_models(recs)
    open(EDU, "w", encoding="latin-1", newline="").write(edu)
    print(f"written; backup {BK}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "--dry"))
