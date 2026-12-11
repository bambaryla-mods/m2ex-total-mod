"""TESTWUP Phase 2 (2026-11-27, user): home-made variants.
- Oathkeeper Crossbowmen = Knights of the Circle (tw_knights_of_the_rim) + the medm crossbow, their sword as sidearm.
- Oathkeeper Knights     = Knights of the Circle + the Order cavalry lance, their sword as sidearm, on heavy horse.
- Dawnguard Regiment Knights = Dawnguard (tw_dawnguard) + the lance; one axe stays as the sidearm, shields stay.
The Circle mesh has a single weapon group and no shield group, and groups can't be added (Boost trailers). Its Body
triangles are moved into the Arms group (same sheet rule, always visible), which frees the Body group for the sidearm.
usage: python phase2_variants.py build | install [--dry]      backup: data/_backup_tw_phase2_2026-11-27
Built meshes/textures go to unit_models/_Units/ss63_custom (build_gunmen's output path)."""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
UM = os.path.join(HERE, "..", "unit_models")
sys.path.insert(0, HERE); sys.path.insert(0, UM)
import build_gunmen as bg
import build_cw_power_units as cwp
import order_origo as oo
import m2mesh

DATA = cwp.DATA
STAGE = os.path.join(UM, "_stage_tw_phase2")
BK = os.path.join(DATA, "_backup_tw_phase2_2026-11-27")
KOTR = "tw_knights_of_the_rim"
TARGETS = {
    "tw_oath_xbow":   (KOTR, "commonwealth", "xbow"),
    "tw_oath_knight": (KOTR, "commonwealth", "lance", {"keep_shields": True, "prim_to_sec": 1}),
    "tw_dawn_knight": ("tw_dawnguard", "commonwealth", "lance", {"keep_shields": True, "prim_to_sec": 1}),
}
# new EDU unit: (type, display name, template tw_ unit (stats, mount, formation), card source dictionary, models)
UNITS = [
    ("tw_oathkeeper_crossbowmen", "Oathkeeper Crossbowmen", "tw_dawnguard_regiment_crossbowmen", "tw_oathkeepers",
     "tw_oath_xbow"),
    ("tw_oathkeeper_knights", "Oathkeeper Knights", "tw_ondonti_knights", "tw_oathkeepers", "tw_oath_knight"),
    ("tw_dawnguard_regiment_knights", "Dawnguard Regiment Knights", "tw_ondonti_knights", "tw_dawnguard_regiment",
     "tw_dawn_knight"),
]
DESCR = {
    "tw_oathkeeper_crossbowmen": "Oathkeepers who carry the crossbow. They came because a general's last wishes were kept, "
                                 "and they keep their own oath as stubbornly.",
    "tw_oathkeeper_knights": "Mounted Oathkeepers with the lance. No one recruits them: they ride in when a dying "
                             "general's wishes have been honoured.",
    "tw_dawnguard_regiment_knights": "The mounted arm of the Dawnguard Regiment. The Hunters' Order grants these lances "
                                     "to commanders who hunt down the walking dead.",
}


class _SlotMesh(m2mesh.Mesh):
    """The Circle mesh with a free group: Body triangles merged into Arms. Xbow: the freed group is a shield slot (the
    sword moves there). Lance: the freed group takes the sword and the old sword group goes first, so prim_to_sec=1
    turns the freed one into the sidearm and the lance goes into the old one."""
    mode = None

    def __init__(self, path):
        super().__init__(path)
        if _SlotMesh.mode and os.path.basename(path).lower() == "kotr_lod0.mesh":
            arms = next(g for g in self.groups if g.cat == "Arms")
            body = next(g for g in self.groups if g.cat == "Body")
            sword = next(g for g in self.groups if g.cat.startswith("primaryactive"))
            arms.tris = arms.tris + body.tris
            v0 = sword.tris[0][0]
            if _SlotMesh.mode == "xbow":
                body.cat, body.name, body.tris = "shield0", "free_slot", [(v0, v0, v0)]
            else:
                body.cat, body.name, body.tris = "primaryactive0", "free_slot", sword.tris
                sword.tris = [(v0, v0, v0)]


def build():
    E, L = cwp.entries()
    donors = dict(cwp.DONORS, lance=oo.DONORS["lance"])
    for k in ("xbow", "lance"):
        d = donors[k]
        e = E[L[d['model'].lower()]]
        bg.GUNS[k] = dict(model=e['name'], mesh=e['lods'][0][0], group=d['group'], mount=d['mount'])
    bg.TARGETS.clear(); bg.TARGETS.update(TARGETS)
    bg.Mesh = _SlotMesh
    os.makedirs(STAGE, exist_ok=True)
    man = []
    for n, (src, *_rest) in TARGETS.items():
        _SlotMesh.mode = ("xbow" if n.endswith("xbow") else "lance") if src == KOTR else None
        man.append(bg.build(DATA, STAGE, n))
    _SlotMesh.mode = None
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
    edu = cwp.rd(EDU)
    have = {m.group(1) for m in re.finditer(r"(?m)^type\s+(\S+)", edu)}
    new = [u for u in UNITS if u[0] not in have]
    print("models", [m['name'] for m in man], "files", staged, "new units", [u[0] for u in new])
    if dry:
        return
    if not os.path.exists(BK):
        os.makedirs(BK)
        for f in (MODELDB, EDU, TXT):
            shutil.copy2(f, BK)
    for f in staged:                                  # all named tw_<target>_*: ours only
        assert f.startswith("tw_"), f
        shutil.copy2(os.path.join(STAGE, f), os.path.join(custom, f))
    mdb = oo.upsert_models(cwp.rd(MODELDB), man, E)        # read BEFORE opening for write (2026-11-27: emptied it once)
    open(MODELDB, "w", encoding="latin-1", newline="").write(mdb)
    nl = "\r\n"
    blocks = []
    for typ, disp, tmpl, card, model in new:
        b = cwp.block(edu, tmpl).group(0).rstrip("\r\n")
        b = re.sub(r"(?m)^type[ \t]+\S+", f"type             {typ}", b, 1)
        b = re.sub(r"(?m)^dictionary[ \t]+[^\r\n]*", f"dictionary       {typ}      ; TESTWUP phase 2 (tw_build/phase2_variants.py 2026-11-27)", b, 1)
        b = re.sub(r"(?m)^(soldier[ \t]+)[^,\r\n]+", lambda x: x.group(1) + model, b, 1)
        b = re.sub(r"(?m)^officer[^\r\n]*\r?\n", "", b)
        n = len(re.search(r"(?m)^armour_ug_models[ \t]+([^\r\n;]*)", b).group(1).split(","))
        b = re.sub(r"(?m)^(armour_ug_models[ \t]+)[^\r\n]*", lambda x: x.group(1) + ", ".join([model] * n), b, 1)
        blocks.append(b)
        for sub, pat in (("units", "#%s.tga"), ("unit_info", "%s_info.tga")):
            src, dst = P("ui", sub, "commonwealth", pat % card), P("ui", sub, "commonwealth", pat % typ)
            if os.path.exists(src) and not os.path.exists(dst):
                shutil.copy2(src, dst)
    if blocks:
        edu = edu.rstrip("\r\n") + nl + nl + (nl + nl).join(blocks) + nl
        open(EDU, "w", encoding="latin-1", newline="").write(edu)
        t = open(TXT, encoding="utf-16", newline="").read()
        t = t.rstrip("\r\n") + "\r\n" + "".join(
            "{%s}%s\r\n{%s_descr}%s\r\n{%s_descr_short}%s\r\n" % (typ, disp, typ, DESCR[typ], typ, DESCR[typ].split(". ")[0].rstrip(".") + ".")
            for typ, disp, *_ in new)
        open(TXT, "w", encoding="utf-16", newline="").write(t)
        if os.path.exists(TXT + ".strings.bin"):
            os.remove(TXT + ".strings.bin")
    M = json.load(open(os.path.join(HERE, "installed.json")))
    for typ, *_ in new:
        if typ not in M["types"]:
            M["types"].append(typ); M["dicts"].append(typ)
    json.dump(M, open(os.path.join(HERE, "installed.json"), "w"), indent=1)
    print("installed")


if __name__ == "__main__":
    {"build": lambda: build(), "install": lambda: install("--dry" in sys.argv)}[sys.argv[1]]()
