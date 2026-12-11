"""Order units on the Knights of Origo model (2026-11-22).
usage: python order_origo.py build              -> meshes/textures into _stage_order_origo/ + texpreview PNGs
       python order_origo.py install [--dry]    -> ss63_custom files, modeldb entries (replaced in place), EDU, text

The Commonwealth "Order" set (Foot Knights = EDU 'Knights of origo', Order Spearmen/Crossbowmen/Handgunners,
Knights of the Order = EDU 'Kislev Grifon legio') all take the Origo soldier. The three weapon units are rebuilt
by build_gunmen on Knights_of_origo instead of order_foot0 (same model names, so the EDU lines stay). The mounted
unit gets a new model cwp_order_knight: Origo + the Order cavalry's lance, the last 3 Origo swords kept as the
sidearm; it keeps the EDU mount 'heavy horse' (Grifon legio's own horse).
Backup: data/_backup_order_origo_2026-11-22 (first install only).
"""
import sys, os, re, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_gunmen as bg
import build_cw_power_units as cwp
from modeldb import parse, emit

DATA = cwp.DATA
STAGE = os.path.join(HERE, "_stage_order_origo")
BK = os.path.join(DATA, "_backup_order_origo_2026-11-22")
ORIGO = "Knights_of_origo"

DONORS = dict(cwp.DONORS)
DONORS["lance"] = dict(model="crp_ordcav0_teut", group="heavy lance_1",
                       mount=dict(type="Horse", pskel="MTW2_HR_Lance", sskel="MTW2_HR_Sword",
                                  pri=["MTW2_HR_Lance_Primary", "fs_test_shield"],
                                  sec=["MTW2_Sword_Primary", "fs_test_shield"]))
TARGETS = {
    "cwp_order_spear":  (ORIGO, "commonwealth", "spear", {"keep_shields": True}),
    "cwp_order_gun":    (ORIGO, "commonwealth", "musket"),
    "cwp_order_xbow":   (ORIGO, "commonwealth", "xbow"),
    "cwp_order_knight": (ORIGO, "commonwealth", "lance", {"keep_shields": True, "prim_to_sec": 3}),
}
# EDU type -> model for every armour level
EDU_MODELS = {"Knights of origo": ORIGO, "Kislev Grifon legio": "cwp_order_knight"}
# Grifon legio's black/white/red horse = modeldb mount_horse_marka_G (rus_horse_light_kis, merc-only entry).
# 'horse marka_G' itself now points at mount_gondor_horse (Kislev Winged Lancers keep that), so a new mount type
# 'horse marka_G black' = the marka_G block on model mount_horse_marka_G (user, 2026-11-22).
BLACK_MOUNT, BLACK_MODEL = "horse marka_G black", "mount_horse_marka_G"
EDU_MOUNTS = {"Kislev Grifon legio": BLACK_MOUNT}
TEXT = {"Order_Crossbowmen_descr": "Brothers of the Order armed with steel crossbows, with the sword at the belt.",
        "Order_Handgunners_descr": "Brothers of the Order armed with handguns, with the sword at the belt for when the smoke clears."}


def build():
    E, L = cwp.entries()
    for k, d in DONORS.items():
        e = E[L[d['model'].lower()]]
        bg.GUNS[k] = dict(model=e['name'], mesh=e['lods'][0][0], group=d['group'],
                          **({"sec_group": d['sec_group']} if d.get('sec_group') else {}),
                          **({"mount": d['mount']} if d.get('mount') else {}))
    bg.TARGETS.clear(); bg.TARGETS.update(TARGETS)
    os.makedirs(STAGE, exist_ok=True)
    man = [bg.build(DATA, STAGE, n) for n in TARGETS]
    json.dump(man, open(os.path.join(STAGE, "manifest.json"), "w"), indent=1)
    import texpreview
    full = lambda p: p if os.path.isabs(p) and os.path.exists(p) else (
        os.path.join(STAGE, os.path.basename(p)) if "ss63_custom" in p else bg.norm_path(DATA, p))
    for m in man:
        for mode in ("primary", "secondary"):
            texpreview.render(os.path.join(STAGE, os.path.basename(m['mesh'])), full(m['body'][0]), full(m['att'][0]),
                              os.path.join(STAGE, f"{m['name']}_{mode}.png"), mode=mode)
    print("built", len(man), "->", STAGE)


def install(dry):
    E, L = cwp.entries()
    man = json.load(open(os.path.join(STAGE, "manifest.json")))
    P = lambda *a: os.path.join(DATA, *a)
    MODELDB, EDU, TXT = P("unit_models", "battle_models.modeldb"), P("export_descr_unit.txt"), P("text", "export_units.txt")
    custom = P("unit_models", "_Units", "ss63_custom")
    staged = [f for f in os.listdir(STAGE) if f.endswith((".mesh", ".texture"))]

    def wr(p, s, enc="latin-1"):
        if not dry:
            open(p, "w", encoding=enc, newline="").write(s)

    if not dry and not os.path.exists(BK):
        os.makedirs(os.path.join(BK, "ss63_custom"))
        for f in (MODELDB, EDU, TXT):
            shutil.copy2(f, BK)
        for f in staged:
            if os.path.exists(os.path.join(custom, f)):
                shutil.copy2(os.path.join(custom, f), os.path.join(BK, "ss63_custom", f))
    if not dry:
        for f in staged:
            shutil.copy2(os.path.join(STAGE, f), os.path.join(custom, f))

    wr(MODELDB, black_horse_textures(upsert_models(cwp.rd(MODELDB), man, E)))
    install_black_mount(P("descr_mount.txt"), wr, dry)
    install_edu_text(EDU, TXT, wr)
    print("DRY RUN" if dry else "installed")


def upsert_models(t, man, E):
    """modeldb text with each built model's entry replaced in place (same name) or appended."""
    count, (c0, c1), ents = parse(t)
    byname = {e['name']: e for e in ents}
    repl, new = [], []
    for m in man:
        src = E[m['src_entry']]; facs = ("commonwealth", "merc", "slave")
        e = {'name': m['name'], 'flag': src['flag'], 'lods': [(m['mesh'], 6400)],
             'tex': [(f, m['body'][0], m['body'][1], m['sprite']) for f in facs],
             'att': [(f, m['att'][0], m['att'][1], 0) for f in facs],
             'mounts': [m['mount']], 'torch': src['torch']}
        (repl.append((byname[m['name']]['span'], emit(e))) if m['name'] in byname else new.append(emit(e)))
        print("modeldb:", "replace" if m['name'] in byname else "add", m['name'])
    for (s, x), txt in sorted(repl, key=lambda r: -r[0][0]):
        t = t[:s] + txt.rstrip("\r\n ") + t[x:]
    count, (c0, c1), _ = parse(t)
    t = t[:c0] + str(count + len(new)) + t[c1:]
    if new:
        t = (t if t.endswith("\r\n") else t + " \r\n") + "".join(new)
    c2, _, E2 = parse(t)
    assert c2 == len(E2) + 1 and all(m['name'] in {e['name'] for e in E2} for m in man)
    print("modeldb entries:", c2)
    return t


def black_horse_textures(t):
    """give mount_horse_marka_G the merc texture for commonwealth and slave too (it only lists merc)."""
    count, _, ents = parse(t)
    e = next(x for x in ents if x['name'] == BLACK_MODEL)
    have = {f for f, *_ in e['tex']}
    add = [f for f in ("commonwealth", "slave") if f not in have]
    if not add:
        return t
    merc = next(x for x in e['tex'] if x[0] == "merc")
    e2 = dict(e, tex=e['tex'] + [(f,) + tuple(merc[1:]) for f in add])
    s, x = e['span']
    t = t[:s] + emit(e2).rstrip("\r\n ") + t[x:]
    assert parse(t)[0] == count
    print("modeldb:", BLACK_MODEL, "+ textures for", add)
    return t


def install_black_mount(path, wr, dry):
    dm = cwp.rd(path)
    if re.search(rf"^type\s+{re.escape(BLACK_MOUNT)}\s*$", dm, re.M):
        print("descr_mount: already has", BLACK_MOUNT); return
    bk = os.path.join(BK, "descr_mount.txt")
    if not dry and not os.path.exists(bk):
        shutil.copy2(path, bk)
    m = re.search(r"^type\s+horse marka_G[ \t]*\r?\n.*?(?=\r?\n[ \t]*\r?\n)", dm, re.M | re.S)
    blk = m.group(0)
    blk = re.sub(r"^type(\s+)horse marka_G", lambda x: f"type{x.group(1)}{BLACK_MOUNT}", blk, count=1, flags=re.M)
    blk = re.sub(r"^model(\s+)\S+", lambda x: f"model{x.group(1)}{BLACK_MODEL}", blk, count=1, flags=re.M)
    nl = "\r\n" if "\r\n" in dm else "\n"
    dm = dm[:m.end()] + nl + nl + blk + dm[m.end():]
    print("descr_mount: +", BLACK_MOUNT, "->", BLACK_MODEL)
    wr(path, dm)


def install_edu_text(EDU, TXT, wr):
    # EDU: soldier + armour_ug_models of the two knight units
    edu = cwp.rd(EDU)
    for typ, model in EDU_MODELS.items():
        m = cwp.block(edu, typ); b = m.group(0)
        b = re.sub(r"^(soldier\s+)[^,\r\n]+", lambda x: x.group(1) + model, b, count=1, flags=re.M)
        n = len(re.search(r"^armour_ug_models\s+(.*)$", b, re.M).group(1).split(","))
        b = re.sub(r"^(armour_ug_models\s+)[^\r\n]*", lambda x: x.group(1) + ", ".join([model] * n), b, count=1, flags=re.M)
        if typ in EDU_MOUNTS:
            b = re.sub(r"^(mount\s+)[^\r\n]*", lambda x: x.group(1) + EDU_MOUNTS[typ], b, count=1, flags=re.M)
        edu = edu[:m.start()] + b + edu[m.end():]
        print("EDU:", typ, "->", model, EDU_MOUNTS.get(typ, ""))
    wr(EDU, edu)

    txt = cwp.rd(TXT, "utf-16")
    for k, v in TEXT.items():
        txt, n = re.subn(r"^\{" + re.escape(k) + r"\}[^\r\n]*", lambda _: "{" + k + "}" + v, txt, flags=re.M)
        print("text:", k, n)
    wr(TXT, txt, "utf-16")


if __name__ == "__main__":
    {"build": lambda: build(), "install": lambda: install("--dry" in sys.argv)}[sys.argv[1]]()
