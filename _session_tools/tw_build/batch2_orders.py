"""Batch 2 items 11 + 12 (user 2026-12-03): knightly-order model changes. Ledger .superpowers/sdd/2026-12-03-batch2/progress.md.
The roster (orders_build/roster.py) is the source of truth; this tool rebuilds only what changed, because a re-run
of the orders `units` area would re-derive every order unit's stats from today's CW averages (they drifted since
2026-11-29). So the EDU is edited in place: officer lines + Santiago armour_ug_models.
  11 Hospitallers: sergeant body `sgs` = Tsardoms dismounted_brothers with its own shield (the knights' shield
     transplant os_hospitaller_sgs_0 is gone) -> oc_hospitaller_spear / _sword / _lcav rebuilt on it.
     Officers of the Hospitallers and the Teutons: Tsardoms <order> Knights ug0 holding the order's banner
     (dec03.bearers: bearer_hosp_hospitallers / bearer_teut_teutonic) + ug1 without shield or lance, its sword / mace
     in hand (ofc_hospitaller / ofc_teutonic). ug2 the same way = gen_hospitaller / gen_teutonic: the battle model
     of a general sworn to that order's line (script/ss63/general_models.nut LINE_MODEL).
  12 Santiago: the knight swaps (xbow / twoh / halb) get one model per Dismounted Knights level (oc_santiago_<slot>,
     _1, _2) instead of the base level only. The sergeants keep the one sergeant model there is (MEDM has no other).
usage: python batch2_orders.py [--apply]       backup: data/_backup_tw_batch2_2026-12-03 (modeldb once, EDU once)"""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
ST = os.path.dirname(HERE)
sys.path[:0] = [HERE, ST, os.path.join(ST, "unit_models"), os.path.join(ST, "me_build")]
import tw_common as tc
from dec03 import bearers as B
from m2mesh import Mesh
from modeldb import parse
from batch2_polish import drop_models, BACKUP
from orders_build import models as MD, convert as CV, roster as RS
from orders_build.common import load_manifest, save_manifest, FACS

mi = tc.mi
SD = tc.SD
MDB = os.path.join(SD, "unit_models", "battle_models.modeldb")
EDU = os.path.join(SD, "export_descr_unit.txt")
STATE = os.path.join(HERE, "batch2_orders.json")
OUT = "unit_models/_Units/ss63_batch2/order_officers"
TSD = "Tsardoms-3.0"
# order -> (Tsardoms row, knights entry pattern, flag key of flag_knightfit_<key>, bearer tag)
KNIGHTS = {"hospitaller": ("rhodes", "hospitaller_knights_ug%d", "hospitallers", "hosp"),
           "teutonic": ("merc", "teutonic_knights_ug%d", "teutonic", "teut")}
SGS_OLD = ["om_hospitaller_sgs_0", "os_hospitaller_sgs_0"]
CONV = [CV.conv_name("hospitaller", s) for s in ("spear", "sword", "lcav")] + \
       [CV.conv_name("santiago", s, i) for s in ("xbow", "twoh", "halb") for i in range(3)]
SANTIAGO = ("xbow", "twoh", "halb")


def body_name(oid):
    return f"tsd_{KNIGHTS[oid][3]}_kn0"


def bearer_name(oid):
    return f"bearer_{KNIGHTS[oid][3]}_{KNIGHTS[oid][2]}"


def officer_names():
    return [n for oid in KNIGHTS for n in (body_name(oid), f"ofc_{oid}", f"gen_{oid}", bearer_name(oid))]


def _p(rel):
    return os.path.join(SD, *rel.split("/"))


def no_shield_mounts(weapon):
    """d3_rotmistr's no-shield officer mounts with the model's own sidearm"""
    pri = [weapon]
    return [dict(type="None", pskel="MTW2_Non_Shield", sskel="", pri=pri, sec=[]),
            dict(type="horse", pskel="MTW2_HR_Non_Shield", sskel="", pri=pri, sec=[]),
            dict(type="elephant", pskel="MTW2_Elephant_Crew", sskel="", pri=pri, sec=[]),
            dict(type="camel", pskel="MTW2_HR_Non_Shield", sskel="", pri=pri, sec=[])]


def strip_mesh(src, dst):
    """shield + lance hidden (one degenerate triangle, category renamed), the sidearm promoted to primary"""
    m = Mesh(src)
    assert m.tobytes() == open(src, "rb").read(), src
    seen = []
    for g in m.groups:
        c = g.cat.lower()
        if c.startswith("shield") or c.startswith("primaryactive"):
            g.cat = "no" + c
            g.tris = [g.tris[0][:1] * 3]
        elif c.startswith("secondaryactive"):
            g.cat = "primaryactive" + c[len("secondaryactive"):]
            seen.append(g.cat)
    assert seen, (src, "no sidearm")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    m.save(dst)


def officer_entries():
    """ug0 bodies (bearer source) + ofc_ / gen_ entries; returns [(entries, files)] per order (review 2026-12-03: one
    shared {src: dst} dict kept only the Teutons' copy of a sheet both orders import -> the Hospitaller path missing)"""
    out, warnings = [], []
    root = os.path.normpath(os.path.join(SD, "..", "..", "..", "UnitLibrary", TSD, "data"))
    for oid, (row, pat, _fk, tag) in KNIGHTS.items():
        entries, files = [], {}
        out.append((entries, files))
        e0 = mi.import_model(TSD, pat % 0, row, body_name(oid), FACS, f"{OUT}/{tag}", files, warnings)
        entries.append(e0)
        for k, kind in ((1, "ofc"), (2, "gen")):
            src = mi.first_entry(TSD, pat % k)
            e = mi.import_model(TSD, pat % k, row, f"{kind}_{oid}", FACS, f"{OUT}/{tag}", files, warnings)
            lods = []
            for n, ((sp, d), (dp, _d)) in enumerate(zip(src["lods"], e["lods"])):
                new = f"{OUT}/{tag}/{kind}_{oid}_lod{n}.mesh"
                strip_mesh(os.path.join(root, *sp.replace("\\", "/").split("/")), _p(new))
                lods.append((new, d))
                files.pop(next(s for s, t in files.items() if t == dp), None)   # the raw mesh copy is not needed
            e["lods"] = lods
            sw = src["mounts"][0]["sec"]
            e["mounts"] = no_shield_mounts(next((w for w in sw if w != "fs_test_shield"), "MTW2_Sword_Primary"))
            entries.append(e)
    for w in warnings:
        print("  warn:", w)
    return out


def bearers():
    B.OUT = f"{OUT}/bearers"
    for oid in KNIGHTS:
        B.BODIES[KNIGHTS[oid][3]] = body_name(oid)
    return B.build({KNIGHTS[oid][3]: {(KNIGHTS[oid][2], False)} for oid in KNIGHTS})


def old_sgs():
    """the old sergeant body and its shield transplant: modeldb entries, shields-area manifest key + files"""
    drop_models(SGS_OLD)
    M = load_manifest()
    sh = M.get("shields", {})
    if "hospitaller|sgs" in sh.get("names", {}):
        sh["names"].pop("hospitaller|sgs")
        gone = [f for f in sh["files"] if "/os_hospitaller_sgs_0_" in f]
        sh["files"] = [f for f in sh["files"] if f not in gone]
        for f in gone:
            if os.path.exists(_p(f)):
                os.remove(_p(f))
        save_manifest(M)
        print("shields area: hospitaller|sgs dropped,", len(gone), "files")


def edu_edit(text):
    """officer lines of every Hospitaller / Teutonic unit, Santiago knight-swap levels"""
    blocks = re.split(r"(?m)(?=^type\s)", text)
    n_off = n_san = 0
    for i, b in enumerate(blocks):
        m = re.match(r"type\s+ord_(\w+?)_(\w+)\s", b)
        if not m:
            continue
        oid, slot = m.groups()
        NL = "\r\n" if "\r\n" in b else "\n"
        if oid in KNIGHTS:
            offs = RS.BY_ID[oid]["officers"]
            b = re.sub(r"(?m)^officer\s+[^\r\n]*\r?\n", "", b)
            b = re.sub(r"(?m)^(soldier\s+[^\r\n]*\r?\n)",
                       lambda mm: mm.group(1) + "".join(f"officer          {x}{NL}" for x in offs), b, count=1)
            n_off += 1
        if oid == "santiago" and slot in SANTIAGO:
            models = [CV.conv_name(oid, slot, k) for k in range(3)]
            lv = re.search(r"(?m)^armour_ug_levels\s+([^;\r\n]*)", b).group(1).split(",")
            final = (models + [models[-1]] * len(lv))[:len(lv)]
            b = re.sub(r"(?m)^armour_ug_models\s+[^\r\n]*", "armour_ug_models " + ", ".join(final), b, count=1)
            n_san += 1
        blocks[i] = b
    assert n_off == 20 and n_san == 3, (n_off, n_san)
    return "".join(blocks)


def main():
    apply = "--apply" in sys.argv
    if not apply:
        P = MD.plan()
        print("conv targets:", [t[:4] for t in CV.targets() if t[0] in CONV])
        print("officers:", officer_names())
        return
    os.makedirs(BACKUP, exist_ok=True)
    for src, name in ((EDU, "pre_orders_export_descr_unit.txt"),):
        dst = os.path.join(BACKUP, name)
        if not os.path.exists(dst):
            shutil.copy2(src, dst)
    # 11: the new sergeant body, then its swaps (and Santiago's per-level swaps)
    old_sgs()
    have = {e["name"].lower() for e in parse(tc.rd(MDB))[2]}
    new = [e["name"] for e in MD.plan()["entries"] if e["name"].lower() not in have]
    assert new == ["om_hospitaller_sgs_0"], new
    print("[models]", MD.apply(False))
    drop_models(CONV)
    print("[convert]", CV.apply(False, only=set(CONV)))
    # officers + general models, then the banner holders on the ug0 bodies
    drop_models(officer_names())
    ents = []
    for es, files in officer_entries():
        mi.install(es, files, BACKUP, False)
        ents += es
    bs = bearers()
    mi.install(bs, {}, BACKUP, False)
    print("officer models:", [e["name"] for e in ents + bs])
    t = tc.rd(EDU)
    new_t = edu_edit(t)                       # computed before open "w" (it truncates first)
    open(EDU, "w", encoding="latin-1", newline="").write(new_t)
    json.dump({"conv": CONV, "officers": officer_names()}, open(STATE, "w"), indent=1)
    print("EDU: officers + Santiago levels written")


if __name__ == "__main__":
    main()
