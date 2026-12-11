"""ME plan 2, model task: build every gun-unit model into a STAGE folder (nothing under data/ is written).
usage: python guns_models.py <stage_dir> [model ...]       (no names = all 34 gun models + the crews)

Output in <stage>:
  files/unit_models/_Units/me_guns/*.mesh|*.texture   new meshes and texture copies (data-relative layout)
  files/<dac path>                                    DaC files the two goblin crews need (me_dac layout)
  modeldb_entries.txt                                 the new entries, emitted by modeldb.emit (append at install)
  models.json                                         per model: source, gun, options, donor, files, mount
Gun models reuse unit_models/build_gunmen.build() unchanged; this tool only feeds it: the source entries come from the
live modeldb (plan 1 imported every DaC source look as me_<slug>), m2mesh is swapped for guns_mesh (empty group
names), textures are encoded with texconv (Pillow's DXT5 posterises) and written under me_guns/ instead of ss63_custom/."""
import os, sys, json, shutil, re, copy
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, ".."), os.path.join(HERE, "..", "unit_models")]
import guns_plan as gpn
import guns_mesh
import build_gunmen as bg
import texio
import modeldb as mdb
from build_officer_flags_lib import save_tc, TEXCONV

SD = gpn.SD
DEST = "unit_models/_Units/me_guns"
FACS_EXTRA = ("merc", "slave", "commonwealth")     # merc: mercenary_unit units render with it; commonwealth: plan 4b
DAC_SLOT = {"moria": "hre", "bluecrag": "hre"}            # Blue-Crag uses the Moria crew (user 2026-11-25)


def _save_tex(path, img, hdr):
    if os.path.exists(TEXCONV):
        save_tc(path, img, hdr)
    else:
        texio._orig_save(path, img, hdr)


def _install_hooks(overrides):
    """Point build_gunmen at the live modeldb plus our override entries, our Mesh, absolute paths, texconv."""
    if not hasattr(texio, "_orig_save"):
        texio._orig_save = texio.save
    texio.save = _save_tex
    bg.Mesh = guns_mesh.Mesh
    real_parse = mdb.parse

    def parse(t):
        c, span, E = real_parse(t)
        E = [e for e in E if e["name"] not in overrides] + list(overrides.values())
        return c, span, E
    bg.parse = parse
    bg.norm_path = lambda data, p: p if os.path.isabs(p) else os.path.join(data, *p.split("/"))


def factions_for(fac):
    return (fac,) + FACS_EXTRA


def target_options(u, mesh):
    """build_gunmen target options for a gun unit: hide quivers/arrows; tint; rifle bayonet home (donor)."""
    hide = sorted({g.name for g in mesh.groups if not g.cat.lower().startswith(bg.WEAPON_CATS)
                   and (gpn.HIDE_RX.search(g.cat) or gpn.HIDE_RX.search(g.name)
                        or (g.cat.lower().startswith("equipment") and g.name.lower().startswith("cylinder")))})
    # (DaC names its back quivers 'Equipment'/'Cylinder01|04': Dalian Longbowmen, Woodman Trackers, Loke-Rim Archers)
    opts = {"hide": hide} if hide else {}
    if u.get("tint"):
        opts["tint"] = u["tint"]
    return opts


def pick_donor(mesh):
    """For a rifle target with no secondary and no shield group: the group that becomes the bayonet's home. A variant
    of the most-repeated head/face/hair/helmet category (soldiers then draw one of the other variants); else None."""
    cats = {}
    for i, g in enumerate(mesh.groups):
        c = g.cat.lower()
        if not c.startswith(bg.WEAPON_CATS) and gpn.DONOR_RX.search(c) and len(g.tris) > 1:
            cats.setdefault(g.cat, []).append(i)
    multi = sorted(((len(v), k) for k, v in cats.items() if len(v) >= 2), reverse=True)
    if multi:
        return cats[multi[0][1]][-1]
    # no variants: give up the smallest trinket (brooch, purse, bag) - that one item is then missing from the model
    small = sorted((len(g.tris), i) for i, g in enumerate(mesh.groups)
                   if not g.cat.lower().startswith(bg.WEAPON_CATS) and len(g.tris) > 1
                   and (gpn.TRINKET_RX.search(g.cat) or gpn.TRINKET_RX.search(g.name)))
    return small[0][1] if small else None


def make_donor(mesh, i):
    """Group i becomes the bayonet's home: category shield0 (build_gunmen puts the bayonet into shield groups) and its
    own geometry collapsed to one degenerate triangle. Kept, the donor's head was drawn over the soldier's head
    (speckled helmets, split hair: user look-check 2026-11-25). Returns 'old category/name'."""
    g = mesh.groups[i]
    donor = f"{g.cat}/{g.name}"
    v0 = g.tris[0][0]
    g.cat, g.tris = "shield0", [(v0, v0, v0)]
    return donor


def has_slot(mesh):
    for g in mesh.groups:
        c = g.cat.lower()
        if c.startswith("secondaryactive") or (c.startswith("shield") and not c.startswith("shieldpassive") and c != "shieldbelts"):
            return True
    return False


def build_gun(u, stage):
    E = gpn.models()
    src = copy.deepcopy(E[u["source_model"].lower()])
    work = os.path.join(stage, "work"); os.makedirs(work, exist_ok=True)
    mpath = os.path.join(SD, *src["lods"][0][0].split("/"))
    mesh = guns_mesh.Mesh(mpath)
    donor = None
    if u["gun"] == "rifle" and not has_slot(mesh):
        i = pick_donor(mesh)
        if i is None:
            raise SystemExit(f"{u['model']}: no secondary, shield or variant group to hold the bayonet")
        donor = make_donor(mesh, i)
        pre = os.path.join(work, f"{u['model']}_pre.mesh")
        mesh.save(pre)
        src["lods"] = [(pre, src["lods"][0][1])] + src["lods"][1:]
    opts = target_options(u, mesh)
    tmp_name = "__src_" + u["model"]
    src["name"] = tmp_name
    _install_hooks({tmp_name: src})
    bg.TARGETS[u["model"]] = (tmp_name, u["faction"], u["gun"], opts)
    out = os.path.join(stage, "files", *DEST.split("/"))
    os.makedirs(out, exist_ok=True)
    m = bg.build(SD, out, u["model"])
    fix = lambda p: p.replace("unit_models/_Units/ss63_custom/", DEST + "/")
    lod_d = max(6400, max(d for _, d in src["lods"]))     # one LOD: as far as the source's furthest (121 m vanished)
    facs = factions_for(u["faction"])
    entry = {"name": u["model"], "flag": src["flag"], "lods": [(fix(m["mesh"]), lod_d)],
             "tex": [(f, fix(m["body"][0]), fix(m["body"][1]), m["sprite"]) for f in facs],
             "att": [(f, fix(m["att"][0]), fix(m["att"][1]), 0) for f in facs],
             "mounts": [m["mount"]], "torch": src["torch"]}
    made = [p for p in (entry["lods"][0][0], entry["tex"][0][1], entry["tex"][0][2], entry["att"][0][1], entry["att"][0][2])
            if p.startswith(DEST)]
    return entry, {"model": u["model"], "kind": u["kind"], "source": u["source_model"], "gun": u["gun"], "options": opts,
                   "donor": donor, "files": sorted(set(made))}


def _hide_shields(mesh):
    n = 0
    for g in mesh.groups:
        if (g.cat.lower().startswith("shield") or g.name.lower().startswith("shield")) and len(g.tris) > 1:   # DaC: cat 'cloak'
            v0 = g.tris[0][0]; g.cat = "no" + g.cat; g.tris = [(v0, v0, v0)]; n += 1
    return n


def build_crew(c, stage, built):
    """A crew entry: the people's cheap infantry mesh with shields hidden (or DaC's goblin crew), on c['mount']."""
    if c["model"] is None:
        raise SystemExit(f"{c['name']}: no crew source")
    base = c["name"] if c["name"] in built else None
    shared = next((b for b in built.values() if b["source"] == c["model"] and b["key"] == c["key"]), None)
    files = {}
    if c["origin"] == "dac":
        import dac_import as di, medm_import as mi
        warn = []
        # DaC's FIRST definition; its own crew skeleton (EUR_Goblin_Ballista, MTW2_Catapult) is replaced by the gun
        # crew mount anyway, so the files are remapped without dac_import's skeleton check
        e = mi.first_entry(di.DAC_MOD, c["model"])
        tex, att = mi.pick_rows(e, DAC_SLOT[c["key"]])
        rm = lambda p: mi._remap(di.DAC_MOD, p, di.DEST, files, warn)
        src = {"flag": e["flag"] if re.fullmatch(r"\d+", e["flag"]) else "1", "lods": [(rm(p), d) for p, d in e["lods"]],
               "tex": [(c["faction"], rm(tex[1]), rm(tex[2]), rm(tex[3]))],
               "att": [(c["faction"], rm(att[1]), rm(att[2]), att[3])] if att else [], "torch": e["torch"]}
        mesh_rel = src["lods"][0][0]
        mesh_src = next(s for s, d in files.items() if d == mesh_rel)
    else:
        src = copy.deepcopy(gpn.models()[c["model"].lower()])
        mesh_rel = src["lods"][0][0]
        mesh_src = os.path.join(SD, *mesh_rel.split("/"))
    out_rel = f"{DEST}/{c['key']}_crew_lod0.mesh"
    hidden = 0
    if shared is None:
        mesh = guns_mesh.Mesh(mesh_src)
        hidden = _hide_shields(mesh)
        dst = os.path.join(stage, "files", *out_rel.split("/"))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        mesh.save(dst)
        assert guns_mesh.Mesh(dst).tobytes() == open(dst, "rb").read()
    facs = factions_for(c["faction"])
    texd = {r[0]: r for r in src["tex"]}; attd = {r[0]: r for r in src["att"]}
    tex = texd.get(c["faction"]) or texd.get("merc") or src["tex"][0]
    att = attd.get(c["faction"]) or attd.get("merc") or (src["att"][0] if src["att"] else None)
    entry = {"name": c["name"], "flag": src["flag"], "lods": [(out_rel, 6400)],
             "tex": [(f,) + tuple(tex[1:]) for f in facs], "att": [(f,) + tuple(att[1:]) for f in facs] if att else [],
             "mounts": [copy.deepcopy(c["mount"])], "torch": src["torch"]}
    for s, d in files.items():                           # DaC crew textures/sprites (the mesh is rewritten above)
        if d == mesh_rel:
            continue
        dst = os.path.join(stage, "files", *d.split("/"))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(s, dst)
        if s.lower().endswith(".spr"):
            for i in range(16):
                pg = f"{s[:-4]}_{i:03d}.texture"
                if os.path.exists(pg):
                    shutil.copy2(pg, os.path.join(os.path.dirname(dst), os.path.basename(pg)))
    return entry, {"model": c["name"], "kind": "crew", "source": c["model"], "origin": c["origin"], "key": c["key"],
                   "from_type": c.get("from_type"), "shields_hidden": hidden, "mount": c["mount"]["pskel"],
                   "files": [out_rel] + [d for d in files.values() if d != mesh_rel]}


def main(stage, only=None):
    stage = os.path.abspath(stage)
    X = gpn.plan()
    entries, info = [], {}
    os.makedirs(stage, exist_ok=True)
    for u in X["units"]:
        if u["kind"] == "crew" or (only and u["model"] not in only):
            continue
        e, i = build_gun(u, stage)
        entries.append(e); info[u["model"]] = i
    for c in X["crews"]:
        if only and c["name"] not in only:
            continue
        e, i = build_crew(c, stage, info)
        entries.append(e); info[c["name"]] = i
    old = {}
    mp = os.path.join(stage, "models.json")
    if only and os.path.exists(mp):                      # partial rebuild: keep the other models' records
        old = json.load(open(mp, encoding="utf-8"))
        prev = {e["name"]: e for e in mdb.parse(_wrap(open(os.path.join(stage, "modeldb_entries.txt"), encoding="latin-1",
                                                                newline="").read()))[2]}
        for n, e in prev.items():
            if n not in info:
                entries.append(e)
    old.update(info)
    order = [u["model"] for u in X["units"] if u["kind"] != "crew"] + [c["name"] for c in X["crews"]]
    entries.sort(key=lambda e: order.index(e["name"]) if e["name"] in order else 999)
    for e in entries:
        e.pop("span", None)
    open(os.path.join(stage, "modeldb_entries.txt"), "w", encoding="latin-1", newline="").write("".join(mdb.emit(e) for e in entries))
    json.dump(old, open(mp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"{len(entries)} entries -> {stage}")
    return entries


def _wrap(body):
    """A parseable modeldb text around emitted entries (header of the live file, count = entries + 1)."""
    live = open(gpn.DB, encoding="latin-1", newline="").read()
    c, (c0, c1), E = mdb.parse(live)
    head = live[:E[0]["span"][0]]                        # parse() reads entries to the end; the count is not used
    return head + body


if __name__ == "__main__":
    main(sys.argv[1], set(sys.argv[2:]) or None)
