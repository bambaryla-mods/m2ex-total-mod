"""Batch 2 item 7 (user 2026-12-03): Pospolite Ruszenie looks, Polish Mounted Crossbows into the Pospolite.
Ledger .superpowers/sdd/2026-12-03-batch2/progress.md.
  * Swords (Polish Swordsmen of Empire, had spears): the three Polish protectorate spear looks with the swords of the
    Polish retainer (d3_polretainer2_sw, same family + rig) -> pr_sword0..2, then the High Rock sword+shield ('ever').
  * Halberds (Polish Halberdmen): the swords' former looks (the 3 spear looks), then the High Rock halberdier. The spear
    skeleton has no pike stances -> formation loses `phalanx`.
  * Bows (Polish Empire archers): d3_polnobles_sw + d3_polretainer2_sw on foot with luchniki's war bow + bow case, their
    shields turned onto the back (cosmetic; comments_models3.to_back), swords as the sidearm -> pr_bow0/1, then the
    High Rock archer.
  * Mounted: nobles -> retainer -> Polish Guard with the helmets (heads) of Tsardoms' dismounted_frankish_knights_ug1
    (pr_polguard) -> High Rock lancer.
  * High Rock sword/lancer shields: the 4 shield faces of their sheet get Gdansk, Krakow, Poznan, Gniezno (burgher arms).
  * Polish Mounted Crossbows -> "Pospolite Ruszenie Mounted Crossbows": Polonus militia (cw_tiers cav_missile), the
    Pospolite Mounted recruit lines instead of its Keep (protectorate) lines, crossbow bolts instead of bullets, the
    Pospolite Mounted officers.
usage: python batch2_polish.py [--apply] [--preview DIR] | --remove
state: batch2_polish.json (old EDU blocks, EDB lines, Keep store entries, text); backup data/_backup_tw_batch2_2026-12-03
"""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
ST = os.path.dirname(HERE)
sys.path[:0] = [HERE, ST, os.path.join(ST, "unit_models"), os.path.join(ST, "me_build")]
import numpy as np
import tw_common as tc
from dec03.common import edu_block, set_line, get_line
from dec03 import graft as G
from dec03.burgher import set_text
import comments_models3 as cm3
import ep_common as ep
from modeldb import parse
from build_gunmen import rhand_centroid
from build_officer_flags_lib import save_tc
import texio
_argv = sys.argv
sys.argv = [_argv[0], os.path.dirname(tc.SD)]          # burgher_shields reads its mod dir at import
import burgher_shields as BS
sys.argv = _argv

mi = tc.mi
SD = tc.SD
P = lambda rel: os.path.join(SD, *rel.replace("\\", "/").split("/"))
MDB = os.path.join(SD, "unit_models", "battle_models.modeldb")
EDU = os.path.join(SD, "export_descr_unit.txt")
EDB = os.path.join(SD, "export_descr_buildings.txt")
TXT = os.path.join(SD, "text", "export_units.txt")
STORE = os.path.join(ST, "castle_keep_lines.json")
BACKUP = os.path.join(SD, "_backup_tw_batch2_2026-12-03")
STATE = os.path.join(HERE, "batch2_polish.json")
DEST = "unit_models/_Units/ss63_batch2"
G.OUT = DEST + "/graft"
CW = ["commonwealth", "slave", "merc"]

SWORD_FOOT = dict(type="None", pskel="MTW2_Swordsman", sskel="", pri=["MTW2_Sword_Primary", "fs_test_shield"], sec=[])
BOW_FOOT = dict(type="None", pskel="MTW2_Mass_Bowman", sskel="MTW2_Non_Shield", pri=["MTW2_Bowman_Primary"],
                sec=["MTW2_Sword_Primary"])                 # = build_cw_power_units bow_luk
SWORDS = {"pr_sword0": "prot_pol_spearmn_poland", "pr_sword1": "prot_pol_spearm2_poland",
          "pr_sword2": "prot_polish_hevyspear_poland"}
SWORD_DONOR = "d3_polretainer2_sw"
BOWS = {"pr_bow0": "d3_polnobles_sw", "pr_bow1": "d3_polretainer2_sw"}
BOW_DONOR = "luchniki"
BACK_SHIELDS = ("schild", "pav")
HELM = ("Tsardoms-3.0", "dismounted_frankish_knights_ug1", "merc", "tsd_frankish_knights_ug1")
GUARD = ("pr_polguard", "d3_polguard_sw")
NEW = list(SWORDS) + list(BOWS) + [GUARD[0]]
HR_SHIELDED = ("tw_hr_swords_ever", "tw_hr_lancers_ever")

LOOKS = {
    "Polish Swordsmen of Empire": ["pr_sword0", "pr_sword1", "pr_sword2", "tw_hr_swords_ever"],
    "Polish Halberdmen": ["prot_pol_spearmn_poland", "prot_pol_spearm2_poland", "prot_polish_hevyspear_poland",
                          "tw_hr_halberds_ever"],
    "Polish Empire archers": ["pr_bow0", "pr_bow1", "tw_hr_archers_ever"],
    "Polish Swordsmen of Empire mounted": ["d3_polnobles_sw", "d3_polretainer2_sw", "pr_polguard", "tw_hr_lancers_ever"],
}
PMC, PR_MOUNTED = "Polish Mounted Crossbows", "Polish Swordsmen of Empire mounted"
PMC_TEXT = ("Prot_Polish_Mounted_Crossbows", "Pospolite Ruszenie Mounted Crossbows",
            "Lesser nobles and their retainers answering the levy on horseback, crossbows in hand.",
            "When the levy is called, not every noble can afford a knight's harness. Many ride out with a crossbow "
            "and a sabre instead, and the Pospolite Ruszenie gathers them into mounted companies that shoot from the "
            "saddle, harass the enemy flanks and ride down stragglers.")


# ------------------------------------------------------------------ models
def entries():
    return {e["name"]: e for e in parse(tc.rd(MDB))[2]}


def load(rel):
    return cm3.load(rel)


def delta(E, target, donor):
    return tuple(float(x) for x in rhand_centroid(load(E[target]["lods"][0][0])) -
                 rhand_centroid(load(E[donor]["lods"][0][0])))


def stage_bow(E, src, new):
    """the rider on foot as an archer: shields to the back, sword -> sidearm, the hidden lance groups become the hosts
    of the bow (primary) and the bow case; registered in E as <new>_pre"""
    m = load(E[src]["lods"][0][0])
    cm3.shield_parts = lambda mm: [g for g in mm.groups if g.cat in BACK_SHIELDS and len(g.tris) > 1]
    cm3.to_back(m, src)
    for g in m.groups:
        if g.cat == "primaryactive0":
            g.cat = "secondaryactive0"
    hosts = [g for g in m.groups if g.cat == "noprimary"]
    assert len(hosts) >= 2, (src, "needs 2 hidden groups for bow + case")
    for k, g in enumerate(hosts):
        v = g.tris[0][0]
        g.tris = [(v, v, v), (v, v, v)]                     # graft only takes groups with > 1 triangle
        g.cat = "noquiver" if k == 0 else "nobow"
    rel = f"{DEST}/stage/{new}_pre_lod0.mesh"
    os.makedirs(os.path.dirname(P(rel)), exist_ok=True)
    m.save(P(rel))
    E[new + "_pre"] = dict(E[src], name=new + "_pre", lods=[(rel, E[src]["lods"][0][1])])
    return new + "_pre"


def stage_guard(E):
    """the Polish Guard without its horned crest (corna0, part of the 'ridiculous helmet'), as <pr_polguard>_pre"""
    new, src = GUARD
    m = load(E[src]["lods"][0][0])
    crest = [g for g in m.groups if g.cat == "corna0" and len(g.tris) > 1]
    assert crest, src
    for g in crest:
        cm3.hide(g)
    rel = f"{DEST}/stage/{new}_pre_lod0.mesh"
    os.makedirs(os.path.dirname(P(rel)), exist_ok=True)
    m.save(P(rel))
    E[new + "_pre"] = dict(E[src], name=new + "_pre", lods=[(rel, E[src]["lods"][0][1])])
    return new + "_pre"


def import_helm(E):
    """Tsardoms' dismounted_frankish_knights_ug1 (the helmet donor), as tsd_frankish_knights_ug1"""
    if HELM[3] in E:
        return
    import importlib.util as ilu
    spec = ilu.spec_from_file_location("tw_install", os.path.join(HERE, "install.py"))
    tw_install = ilu.module_from_spec(spec); spec.loader.exec_module(tw_install)
    files, warnings = {}, []
    e = mi.import_model(HELM[0], HELM[1], HELM[2], HELM[3], CW, DEST, files, warnings)
    sk = tc.ss_skeletons()
    tw_install.respell_all(e, sk, {s.lower(): s for s in sk})
    for w in warnings:
        print("warn:", w)
    mi.install([e], files, BACKUP, False)
    E[e["name"]] = e


def drop_models(names):
    """take our previous build's entries out of the modeldb (re-runs rebuild them)"""
    st = tc.rd(MDB)
    count, (c0, c1), Es = parse(st)
    drop = [e for e in Es if e["name"].lower() in {n.lower() for n in names}]
    if not drop:
        return
    for e in sorted(drop, key=lambda e: -e["span"][0]):
        s, t = e["span"]
        st = st[:s].rstrip(" \r\n") + " \r\n" + st[t:].lstrip(" \r\n")
    st = st[:c0] + str(count - len(drop)) + st[c1:]
    c2, _, E2 = parse(st)
    assert c2 == count - len(drop) and len(E2) + 1 == c2, (c2, len(E2))
    open(MDB, "w", encoding="latin-1", newline="").write(st)


def build_models():
    os.makedirs(BACKUP, exist_ok=True)
    if not os.path.exists(os.path.join(BACKUP, "pre_polish_battle_models.modeldb")):
        shutil.copy2(MDB, os.path.join(BACKUP, "pre_polish_battle_models.modeldb"))
    drop_models(NEW)
    E = entries()
    import_helm(E)
    out = []
    for new, src in SWORDS.items():
        out.append(G.graft(src, SWORD_DONOR, [("primaryactive0", "primaryactive0", None)], new, [SWORD_FOOT],
                           delta(E, src, SWORD_DONOR), E=E))
    for new, src in BOWS.items():
        pre = stage_bow(E, src, new)
        out.append(G.graft(pre, BOW_DONOR, [("noquiver", "Attachments2", "quiver"),
                                            ("nobow", "primaryactive0", "primaryactive0")],
                           new, [BOW_FOOT], delta(E, src, BOW_DONOR), E=E))
    g = E[GUARD[1]]
    pre = stage_guard(E)
    out.append(G.graft(pre, HELM[3], [("Helmet", "Head", None)], GUARD[0], g["mounts"],
                       delta(E, GUARD[1], HELM[3]), E=E))
    mi.install(out, {}, BACKUP, False)
    print("models:", [e["name"] for e in out])


def paint_shields():
    """city arms on the 4 shield faces of the High Rock sheet (body half), from the original sheet every run"""
    E = entries()
    rel = E[HR_SHIELDED[0]]["tex"][0][1]
    bk = os.path.join(BACKUP, "pre_polish_" + os.path.basename(rel))
    if not os.path.exists(bk):
        shutil.copy2(P(rel), bk)
    sheet, hdr = texio.load(bk)
    sheet = sheet.convert("RGBA")
    faces = {}
    for n in HR_SHIELDED:
        assert E[n]["tex"][0][1] == rel
        m = load(E[n]["lods"][0][0])
        for box, fm, turns in BS.faces_of(m, sheet.size[0], sheet.size[1], 0):
            faces[box] = (fm, turns)
    for k, (box, (fm, turns)) in enumerate(sorted(faces.items(), key=lambda kv: (kv[0][1], kv[0][0]))):
        up = sheet.crop(box).rotate(-90 * turns, expand=True)
        res = BS.paint(up, np.rot90(fm, k=-turns), BS.CITIES[k % len(BS.CITIES)]).rotate(90 * turns, expand=True)
        sheet.paste(res, box[:2])
    save_tc(P(rel), sheet, hdr)
    print("shield faces painted:", len(faces))


# ------------------------------------------------------------------ EDU / EDB / text
def block(t, name):
    s, e = edu_block(t, name)
    return t[s:e]


def put(t, name, new):
    s, e = edu_block(t, name)
    return t[:s] + new + t[e:]


def edu_text(t, mounted_officers):
    for typ, models in LOOKS.items():
        t = cm3.set_look(t, typ, models)
    # swords: sword sound + delay, no spear attributes
    b = block(t, "Polish Swordsmen of Empire")
    f = [x.strip() for x in get_line(b, "stat_pri").split(",")]
    f[8], f[9] = "sword", "25"
    b = set_line(b, "stat_pri", ", ".join(f))
    b = set_line(b, "stat_pri_attr", "no")
    t = put(t, "Polish Swordsmen of Empire", b)
    # halberds: spear skeleton, no pike formation
    b = block(t, "Polish Halberdmen")
    b = set_line(b, "formation", re.sub(r",\s*phalanx\b", "", get_line(b, "formation")))
    t = put(t, "Polish Halberdmen", b)
    # mounted crossbows -> Pospolite (militia cav_missile)
    s = ep.cw_average("cav_missile", "militia")
    b = block(t, PMC)
    b = set_line(b, "attributes", ", ".join(a.strip() for a in get_line(b, "attributes").split(",")
                                            if a.strip() != "gunpowder_unit"))
    b = set_line(b, "stat_pri", f"{s['atk']}, {s['chg']}, cav_light_crossbow_bolt, 120, 15, missile, "
                                "missile_mechanical, piercing, none, 0, 1")
    b = set_line(b, "stat_pri_attr", "no")
    arm = [x.strip() for x in get_line(b, "stat_pri_armour").split(",")]
    arm[0], arm[1] = str(s["arm"]), str(s["dfn"])
    b = set_line(b, "stat_pri_armour", ", ".join(arm))
    b = set_line(b, "stat_mental", f"{s['mor']}, normal, trained")
    b = set_line(b, "stat_cost", get_line(block(t, PR_MOUNTED), "stat_cost"))
    nl = "\r\n" if "\r\n" in b else "\n"
    lines = [l for l in b.split(nl) if not re.match(r"officer\s", l)]
    si = next(i for i, l in enumerate(lines) if l.startswith("soldier"))
    lines[si + 1:si + 1] = [f"officer          {o}" for o in mounted_officers]
    t = put(t, PMC, nl.join(lines))
    return t


def edb_text(edb):
    """drop the Mounted Crossbows' own lines; twin every Pospolite Mounted line for them"""
    removed, added, out = [], [], []
    for l in edb.split("\n"):
        if f'recruit_pool "{PMC}"' in l:
            removed.append(l)
            continue
        out.append(l)
        if f'recruit_pool "{PR_MOUNTED}"' in l:
            tw = l.replace(f'"{PR_MOUNTED}"', f'"{PMC}"')
            out.append(tw)
            added.append(tw)
    return "\n".join(out), removed, added


def apply():
    st = json.load(open(STATE)) if os.path.exists(STATE) else None
    assert st is None, "already applied: --remove first (state batch2_polish.json)"
    for p in (EDU, EDB, TXT, STORE):
        dst = os.path.join(BACKUP, "pre_polish_" + os.path.basename(p))
        if not os.path.exists(dst):
            shutil.copy2(p, dst)
    build_models()
    paint_shields()
    edu = tc.rd(EDU)
    old_blocks = {n: block(edu, n) for n in list(LOOKS) + [PMC]}
    officers = re.findall(r"(?m)^officer\s+(\S+)", block(edu, PR_MOUNTED))
    new_edu = edu_text(edu, officers)
    open(EDU, "w", encoding="latin-1", newline="").write(new_edu)
    edb = tc.rd(EDB)
    new_edb, removed, added = edb_text(edb)
    open(EDB, "w", encoding="latin-1", newline="").write(new_edb)
    store = json.load(open(STORE))
    gone = [x for x in store if x["unit"] == PMC]
    json.dump([x for x in store if x["unit"] != PMC], open(STORE + ".tmp", "w"), indent=1)
    os.replace(STORE + ".tmp", STORE)
    t = open(TXT, encoding="utf-16", newline="").read()
    key = PMC_TEXT[0]
    old_text = {k: re.search(r"\{" + re.escape(k) + r"\}([^\r\n]*)", t).group(1)
                for k in (key, key + "_descr", key + "_descr_short") if re.search(r"\{" + re.escape(k) + r"\}", t)}
    t = set_text(t, key, PMC_TEXT[1])
    t = set_text(t, key + "_descr_short", PMC_TEXT[2])
    t = set_text(t, key + "_descr", PMC_TEXT[3])
    open(TXT, "w", encoding="utf-16", newline="").write(t)
    if os.path.exists(TXT + ".strings.bin"):
        os.remove(TXT + ".strings.bin")
    json.dump({"edu": old_blocks, "edb_removed": removed, "edb_added": added, "store": gone, "text": old_text},
              open(STATE, "w"), indent=1)
    print(f"EDU {len(old_blocks)} units, EDB -{len(removed)} +{len(added)}, store -{len(gone)}")


def remove():
    st = json.load(open(STATE))
    edu = tc.rd(EDU)
    for n, b in st["edu"].items():
        edu = put(edu, n, b)
    open(EDU, "w", encoding="latin-1", newline="").write(edu)
    edb = tc.rd(EDB)
    added = set(st["edb_added"])
    lines = [l for l in edb.split("\n") if l not in added]
    # the removed Keep lines go back where castle_keep writes them: re-run castle_keep (the store has them again)
    open(EDB, "w", encoding="latin-1", newline="").write("\n".join(lines))
    store = json.load(open(STORE))
    json.dump(store + st["store"], open(STORE + ".tmp", "w"), indent=1)
    os.replace(STORE + ".tmp", STORE)
    t = open(TXT, encoding="utf-16", newline="").read()
    for k, v in st["text"].items():
        t = set_text(t, k, v)
    open(TXT, "w", encoding="utf-16", newline="").write(t)
    drop_models(NEW)
    rel = entries()[HR_SHIELDED[0]]["tex"][0][1]
    bk = os.path.join(BACKUP, "pre_polish_" + os.path.basename(rel))
    if os.path.exists(bk):
        shutil.copy2(bk, P(rel))
    os.remove(STATE)
    print("removed; re-run castle_keep.py --apply to restore the Mounted Crossbows' Keep lines")


def preview(d):
    import texpreview as tp
    E = entries()
    os.makedirs(d, exist_ok=True)
    for n in NEW + list(HR_SHIELDED):
        e = E[n]
        for mode in (("primary", "secondary") if n in BOWS else ("primary",)):
            tp.render(P(e["lods"][0][0]), P(e["tex"][0][1]), P(e["att"][0][1]), os.path.join(d, f"{n}_{mode}.png"), mode)
    print("previews in", d)


if __name__ == "__main__":
    if "--remove" in sys.argv:
        remove()
    elif "--apply" in sys.argv:
        apply()
    elif "--models" in sys.argv:                            # models + shields only (rerunnable), for previews
        build_models()
        paint_shields()
    if "--preview" in sys.argv:
        preview(sys.argv[sys.argv.index("--preview") + 1])
    if len(sys.argv) == 1:
        print(__doc__)
