"""User battle-check round 4 (2026-12-03): upgraded Army Pikes / Army Guns show a face on the helmet (shevoleger1550 on
the lancer attachment sheet -> its own OiM france sheet, pike graft rebuilt); Army Horse bannermen on the unit's own
bodies; the Roman general officer rides underground on the foot Legion lines (horse-first model -> a foot-only copy);
Polish Heavy Spears carry halberds (rename).
usage: python -m dec03.round4 [--apply]"""
import sys
from dec03.common import *
from modeldb import parse, emit
import medm_import as mi
from dec03.imports import O, name
from dec03.retex import drop
from dec03.burgher import set_text

SHEV = P + "shevoleger1550"
ARMY_HORSE = {"Swordsmen of Empire mounted": ("drg", P + "dragoons_new", [("extra_0", False), ("lubeck", True), ("poland", True)]),
              "Swordsmen of Empire mounted Hv": ("lan", P + "lancer_1550", [("extra_2", False), ("lubeck", True), ("poland", True)])}
RG = P + "roman_general"
TEXT = {"Prot_Polish_Heavy_Spears": "Polish Heavy Halberds"}


def replace(t, e2, old):
    s0, s1 = old["span"]
    txt = emit(e2)
    if not t[s0:s1].endswith("\r\n") and txt.endswith(" \r\n"):
        txt = txt[:-3]
    return t[:s0] + txt + t[s1:]


def shevoleger():
    """own sheet on d3_shevoleger1550 + _foot (mesh, mounts kept); the pike graft dropped and rebuilt on it"""
    t = rd(MODDB)
    count, _, ents = parse(t)
    E = {e["name"]: e for e in ents}
    files = {}
    ne = mi.import_model(O, "shevoleger1550", "france", name("shevoleger1550"), FACS, DEST, files, [])
    assert ne["att"][0][1].endswith("/shevoleger_att_1550.texture"), ne["att"][0][1]
    for n in sorted((SHEV, SHEV + "_foot"), key=lambda n: -E[n]["span"][0]):
        t = replace(t, dict(E[n], tex=ne["tex"], att=ne["att"]), E[n])
    t, gone = drop(t, {P + "armypike_shevoleger1550"})
    assert gone, "graft not found"
    c2, _, E2 = parse(t)
    assert c2 == count - 1 and len(E2) + 1 == c2
    from regional_batch.models import _fix_dds
    for src, dst in files.items():
        d = os.path.join(SD, dst)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copy2(src, d)
        _fix_dds(d, [])
    wr(MODDB, t)
    import dec03.burgher as BG
    BG.build_models(True)           # rebuilds only the missing graft
    import dec03.unbound as UB
    for f in os.listdir(os.path.join(SD, *(DEST + "/graft").split("/"))):
        if f.startswith(P + "armypike_shevoleger1550") and f.endswith(".mesh"):
            print("unbound fixed:", UB.fix(os.path.join(SD, *(DEST + "/graft/" + f).split("/")), True), f)


def models():
    import dec03.bearers as BR
    E = {e["name"]: e for e in parse(rd(MODDB))[2]}
    new = []
    if RG + "_foot" not in E:
        e = {k: v for k, v in E[RG].items() if k != "span"}
        e.update(name=RG + "_foot", mounts=[dict(m) for m in E[RG]["mounts"] if m["type"].lower() == "none"])
        assert e["mounts"]
        new.append(e)
    for tag, body, _ in ARMY_HORSE.values():
        BR.BODIES[tag] = body
    have = {k.lower() for k in E}
    new += [e for e in BR.build({tag: set(fl) for tag, _, fl in ARMY_HORSE.values()}, write=True)
            if e["name"].lower() not in have]
    if new:
        print("modeldb +", [e["name"] for e in new], "->", mi.install(new, {}, BK, False))


def edu():
    t = rd(EDU)
    n = 0
    for u, s, e in list(edu_blocks(t))[::-1]:
        b = t[s:e]
        if get_line(b, "mount") or not re.search(r"(?m)^officer\s+" + RG + r"\s*$", b):
            continue
        b2 = re.sub(r"(?m)^(officer\s+)" + RG + r"([ \t]*\r?)$", r"\1" + RG + r"_foot\2", b)
        t = t[:s] + b2 + t[e:]
        n += 1
    print("foot units -> roman_general_foot:", n)
    for u, (tag, _, fl) in ARMY_HORSE.items():
        s, e = edu_block(t, u)
        b = re.sub(r"(?m)^officer[ \t]+\S+[ \t]*\r?\n", "", t[s:e])
        offs = "".join(f"officer          bearer_{tag}_{'s_' if sm else ''}{fk}\r\n" for fk, sm in fl)
        b = re.sub(r"(?m)^(soldier[^\r\n]*\r?\n)", lambda m: m.group(1) + offs, b, count=1)
        t = t[:s] + b + t[e:]
    wr(EDU, t)


# model -> (skeleton it has, foot skeleton it gets): single-row models used only by foot units
FOOT_ONLY = {
    # user "yes fix": row typed Horse on the FOOT mace rig; Angmar officers + Northguard soldiers rode underground
    "carn_dum_maces": ("MTW2_Mace", "MTW2_Mace"),
    # user "yes fix shadowmaces too": horse-only rider model of the foot unit me_angmar_shadowmaces (its only user)
    "me_rhudaur_light": ("MTW2_HR_Mace", "MTW2_Mace"),
}


def angmar():
    for n, (was, foot) in FOOT_ONLY.items():
        t = rd(MODDB)
        count, _, ents = parse(t)
        e = next(x for x in ents if x["name"].lower() == n)
        if e["mounts"][0]["type"].lower() == "none":
            print(n, "already foot"); continue
        assert [m["pskel"] for m in e["mounts"]] == [was], e["mounts"]
        t = replace(t, dict(e, mounts=[dict(e["mounts"][0], type="None", pskel=foot)]), e)
        c2, _, E2 = parse(t)
        assert c2 == count and len(E2) + 1 == c2
        wr(MODDB, t)
        print(n, "->", "None", foot)


def text():
    t = rd(UNITS_TXT, "utf-16")
    for k, v in TEXT.items():
        t = set_text(t, k, v)
    wr(UNITS_TXT, t, "utf-16")


if __name__ == "__main__":
    if "--angmar" in sys.argv:          # added after the first apply (user 2026-12-03 "yes fix")
        backup(MODDB); angmar(); sys.exit(0)
    if "--apply" not in sys.argv:
        print(__doc__); sys.exit(0)
    for p in (EDU, UNITS_TXT, MODDB):
        backup(p)
    shevoleger()
    models()
    edu()
    text()
