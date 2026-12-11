"""Viewer-comment batch 5, model side (2026-12-08). Run after comments_batch5.py. Dry run by default (builds into the
stage dir, writes nothing under data/); --apply installs.

  * Lamedon / Lebennin Arquebusiers: rebuilt on the gun crews' bodies (me_lamedon_clansmen, maspear) as new models
    gun_lamedon_clan_arq (musket + the clansmen's own mace as sidearm) and gun_lebennin_pel_arq (the old Lebennin
    model's musket + long knife).
  * Europa Foot Knights, first look: longsword of the 2nd look instead of the two-handed axe, the kite shield comes
    off the back onto the arm (same shield mesh as the Europa sergeants hold: their pose is copied vertex for vertex),
    sword-and-shield skeleton -> eur_dismounted_mailed_knights_sword_spain.
  * Europa Halberdiers: arm shields to the back on both looks (cosmetic).
  * Goblin Arquebusiers: the musket scaled to 75% about the grip.
  * Lindon Professional Horse Archers: Falathrim archers' bow + quiver instead of javelins (both looks), horse-archer
    skeleton, arrow stats of the Galadhrim horse archers.
  * Rohan Militia Archers: NEW unit me_peasant_militia_archers = Rohan Peasant Militia with the Rohan archers' bow,
    hip quiver and hand axe (both looks); recruit lines, keep store, text, sort/upgrade data copied from the militia.
  * Rhudaur Shadowknights: voulge turned 180 deg about its shaft (the blade faced the rider).
  * Adunaim Militia Axemen: model row -> the two-handed axe skeleton the unit already fights with; soldier line = model.
Backup: SS6.3/_backup_comments5_2026-12-08/models (+ created.txt). usage: python comments_models5.py [--apply]
"""
import copy
import json
import os
import re
import shutil
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.dirname(HERE)
D = os.path.join(SS, "data")
BK = os.path.join(SS, "_backup_comments5_2026-12-08", "models")
STAGE = os.path.join(HERE, "_stage_comments5_models")
OUT = os.path.join(STAGE, "build")
CUSTOM = "unit_models/_Units/ss63_custom"
GUNS_DEST = "unit_models/_Units/me_guns"
sys.path[:0] = [HERE, os.path.join(HERE, "unit_models"), os.path.join(HERE, "me_build")]
import comments_models3 as c3  # noqa: E402  (load, edu_get/edu_set, to_back, write_vertex, hide)
from modeldb import parse, emit  # noqa: E402
import build_gunmen as bg  # noqa: E402
import guns_models  # noqa: E402
import guns_mesh  # noqa: E402

EDU = os.path.join(D, "export_descr_unit.txt")
EDB = os.path.join(D, "export_descr_buildings.txt")
MDB = os.path.join(D, "unit_models", "battle_models.modeldb")
TXT = os.path.join(D, "text", "export_units.txt")
KEEP = os.path.join(HERE, "castle_keep_lines.json")
SORT = os.path.join(SS, "script", "ss63", "army_sort_data.nut")
UPG = os.path.join(SS, "script", "ss63", "unit_upgrade_data.nut")

SWORDSMAN = dict(type="None", pskel="MTW2_Swordsman", sskel="", pri=["MTW2_Sword_Primary", "fs_test_shield"], sec=[])
HR_BOW = dict(type="horse", pskel="MTW2_HR_Bow", sskel="MTW2_HR_Sword", pri=["MTW2_HR_Bow_Primary", "fs_test_shield"],
              sec=["MTW2_Sword_Primary", "fs_test_shield"])
AXE_2H = dict(type="none", pskel="MTW2_2H_Axe", sskel="", pri=["MTW2_2H_Axe_primary"], sec=[])
GUN_SCALE = 0.75
NEW_UNIT = "me_peasant_militia_archers"
SRC_UNIT = "me_peasant_militia"
NEW_TEXT = {
    NEW_UNIT: "Rohan Militia Archers",
    NEW_UNIT + "_descr": "\\n\\nWhen the villages of the Mark are threatened, not every farmer takes up spear and shield: "
                         "herdsmen and hunters bring the bows they use against wolves and deer. These militia archers wear "
                         "no armour to speak of and carry only a hand axe for close work, but massed behind the spears of "
                         "their neighbours they can thin an enemy line before it reaches the shieldwall.",
    NEW_UNIT + "_descr_short": "The lowest class of Eorlingas, armed with hunting bows and hand axes.",
}
LINDON_SHORT = ("me_falathrim_skirmishers_descr_short", "Mounted Elven soldiers of the Falas, equipped with bows and swords.")
notes = []


def rd(p):
    return open(p, "rb").read().decode("latin-1")


def mesh_of(e):
    return c3.load(e["lods"][0][0])


def far(e):
    return max(d for _p, d in e["lods"])


def verts(g):
    return sorted({i for t in g.tris for i in t})


def group(m, name):
    gs = [g for g in m.groups if g.name == name]
    assert len(gs) == 1, (name, len(gs))
    return gs[0]


class Job:
    def __init__(self):
        self.edu = rd(EDU)
        self.mdb_t = rd(MDB)
        self.count, _c, self.entries = parse(self.mdb_t)
        self.E = {e["name"].lower(): e for e in self.entries}
        self.E0 = copy.deepcopy(self.E)
        self.touched, self.new_entries, self.files = set(), [], []      # files: (rel under data, staged abs path)
        self.previews = []                                                # (label, mesh abs, body abs, att abs)

    # ------------------------------------------------------------------ helpers
    def staged(self, rel, data=None):
        p = os.path.join(STAGE, "files", *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if data is not None:
            open(p, "wb").write(data)
        self.files.append((rel, p))
        return p

    def abs_tex(self, rel):
        for r, p in self.files:
            if r == rel:
                return p
        return os.path.join(D, *rel.split("/"))

    def preview(self, label, e):
        self.previews.append((label, self.abs_tex(e["lods"][0][0]), self.abs_tex(e["tex"][0][1]), self.abs_tex(e["att"][0][1])))

    def build(self, new, src, fac, gun, opts, dest=CUSTOM):
        """bg.build through the guns_models hooks (texconv, lenient Mesh, absolute paths). src = live entry name.
        -> manifest with the built files' paths under dest (the files are staged)"""
        assert new.lower() not in self.E, new + " already installed"
        e = copy.deepcopy(self.E0[src.lower()])
        tmp = "__src_" + new
        e["name"] = tmp
        guns_models._install_hooks({tmp: e})
        bg.TARGETS[new] = (tmp, fac, gun, opts)
        m = bg.build(D, OUT, new)

        def fix(p):
            b = os.path.basename(p)
            if b.startswith(new + "_") and os.path.exists(os.path.join(OUT, b)):
                rel = f"{dest}/{b}"
                if not any(r == rel for r, _ in self.files):
                    self.files.append((rel, os.path.join(OUT, b)))
                return rel
            return p
        m["mesh"] = fix(m["mesh"]); m["body"] = [fix(x) for x in m["body"]]; m["att"] = [fix(x) for x in m["att"]]
        return m

    def add_entry(self, new, m, base, facs, mount=None):
        e = {"name": new, "flag": base["flag"], "lods": [(m["mesh"], far(base))],
             "tex": [(f, m["body"][0], m["body"][1], m["sprite"]) for f in facs],
             "att": [(f, m["att"][0], m["att"][1], 0) for f in facs],
             "mounts": [copy.deepcopy(mount or m["mount"])], "torch": base["torch"]}
        self.new_entries.append(e)
        self.preview(new, e)
        return e

    def hand_only(self, model, names, tag):
        """a copy of the model's mesh in which the named groups keep only their right-hand-bound triangles (DaC sidearm
        groups also hold the slung bow / back shield) -> abs path of the temp mesh"""
        m = mesh_of(self.E0[model.lower()])
        B = m.bone_idx()

        def hand(v):
            return int(B[v, 2]) in (12, 20) or int(B[v, 1]) == 12
        for g in m.groups:
            if g.name in names:
                keep = [t for t in g.tris if all(hand(i) for i in t)]
                assert keep, (model, g.name)
                notes.append(f"  donor {model}/{g.name}: {len(keep)} of {len(g.tris)} triangles are in the hand")
                g.tris = keep
        p = os.path.join(STAGE, "tmp", tag + ".mesh")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        m.save(p)
        return p

    # ------------------------------------------------------------------ jobs
    def gunners(self):
        E0 = self.E0
        facs = guns_models.factions_for("gondor")
        # Lamedon: Ostland musket; the clansmen's mace moves into the 4 shield groups (sword-and-shield recipe)
        src = E0["me_lamedon_clansmen"]
        opts = guns_models.target_options({}, mesh_of(src))
        opts["hide"] = sorted(set(opts.get("hide", [])) | {"shieldgrips"})
        old = E0["gun_lamedon_arq"]                       # (the Handgunners_mid entry is gone: the old model's musket)
        bg.GUNS["lam_arq"] = dict(model=old["name"], mesh=old["lods"][0][0], group="gun_1")
        m = self.build("gun_lamedon_clan_arq", "me_lamedon_clansmen", "gondor", "lam_arq", opts, GUNS_DEST)
        self.add_entry("gun_lamedon_clan_arq", m, src, facs, mount=old["mounts"][0])
        self.edu = c3.set_look(self.edu, "gun_lamedon_arq", ["gun_lamedon_clan_arq"])
        notes.append(f"Lamedon Arquebusiers: gun_lamedon_clan_arq from me_lamedon_clansmen (hidden {opts['hide']})")
        # Lebennin: gun + long knife of the old Lebennin model onto the Pelargir spearman
        old = E0["gun_lebennin_arq"]
        donor = self.hand_only("gun_lebennin_arq", ["longknife01"], "lebennin_donor")
        bg.GUNS["leb_arq"] = dict(model=old["name"], mesh=donor, group="gun_1", sec_group="longknife01")
        src = E0["maspear"]
        m = self.build("gun_lebennin_pel_arq", "maspear", "gondor", "leb_arq", {}, GUNS_DEST)
        self.add_entry("gun_lebennin_pel_arq", m, src, facs, mount=old["mounts"][0])
        self.edu = c3.set_look(self.edu, "gun_lebennin_arq", ["gun_lebennin_pel_arq"])
        notes.append("Lebennin Arquebusiers: gun_lebennin_pel_arq from maspear (Pelargir spearmen)")

    def foot_knights(self):
        E0 = self.E0
        base, donor, ref = (E0["eur_dismounted_mailed_knights_spain"], E0["eur_dismounted_feudal_knights_spain"],
                            E0["eur_sergeant_spearmen_hre_pike"])
        new = "eur_dismounted_mailed_knights_sword_spain"
        bg.GUNS["fk_sword"] = dict(model=donor["name"], mesh=donor["lods"][0][0], group="longsword_02", mount=SWORDSMAN)
        m = self.build(new, base["name"], "europa", "fk_sword", {"keep_shields": True, "gun_hip": False})
        # the back kite shields -> the arm: same mesh as the sergeants' held kites, so their vertices' pose is copied
        path = os.path.join(OUT, os.path.basename(m["mesh"]))
        tm = guns_mesh.Mesh(path)
        rm = mesh_of(ref)
        refs = {}
        for g in rm.groups:
            if g.cat == "Att" and len(g.tris) > 1:
                refs.setdefault(len(g.tris), g)
        n = 0
        for g in tm.groups:
            if g.cat != "shield0":
                continue
            r = refs[len(g.tris)]
            va, vb = verts(g), verts(r)
            ia, ib = {v: k for k, v in enumerate(va)}, {v: k for k, v in enumerate(vb)}
            assert [tuple(ia[i] for i in t) for t in g.tris] == [tuple(ib[i] for i in t) for t in r.tris], g.name
            for a, b in zip(va, vb):
                src = rm.vertex_bytes(b)
                for k in (1, 2, 3, 4, 5, 6):
                    c3.write_vertex(tm, a, k, src[k])
            n += 1
        tm.rest = bytes(tm.rest)
        tm.save(path)
        assert guns_mesh.Mesh(path).tobytes() == open(path, "rb").read()
        self.add_entry(new, m, base, [r[0] for r in base["tex"]], mount=SWORDSMAN)
        unit = "Europa Foot Knights"
        ms = [x.strip() for x in c3.edu_get(self.edu, unit, "armour_ug_models").split(",")]
        assert ms[0] == base["name"], ms
        self.edu = c3.set_look(self.edu, unit, [new] + ms[1:])
        notes.append(f"Europa Foot Knights: {new} = longsword + {n} kite shields moved to the arm; MTW2_Swordsman")

    def halberdiers(self):
        def arm_shields(m):
            B = m.bone_idx()
            out = []
            for g in m.groups:
                if g.cat in ("Att", "sh") and len(g.tris) > 1:
                    vs = verts(g)
                    if np.isin(B[vs, 2], c3.ARM_BONES).mean() >= 0.8:
                        out.append(g)
            return out
        orig = c3.shield_parts
        c3.shield_parts = arm_shields
        try:
            # (the armoured sergeants' shield art lies sideways on its sheet: its long axis is stood up explicitly)
            for mn, long_up in (("eur_sergeant_spearmen_hre_pike", False), ("eur_armored_sergeant9_hre_pike", True)):
                e = self.E[mn]
                m = mesh_of(e)
                c3.to_back(m, mn, long_up=long_up)
                rel = f"{CUSTOM}/{mn}_backshield_lod0.mesh"
                self.staged(rel, m.tobytes())
                e["lods"] = [(rel, far(e))]
                self.touched.add(mn)
                self.preview(mn + " (back shields)", e)
        finally:
            c3.shield_parts = orig
        notes.extend(c3.notes); c3.notes.clear()

    def goblin_gun(self):
        e = self.E["gun_moria_arq"]
        m = mesh_of(e)
        P = m.positions().astype(np.float64)
        B = m.bone_idx()
        pivot = bg.rhand_centroid(m).astype(np.float64)
        vs = sorted({i for g in m.groups if g.cat.lower().startswith("primaryactive") for i in verts(g)
                     if int(B[i, 2]) in (12, 16, 20)})
        assert vs
        for v in vs:
            c3.write_vertex(m, v, 2, (pivot + (P[v] - pivot) * GUN_SCALE).astype("<f4").tobytes())
        m.rest = bytes(m.rest)
        rel = f"{GUNS_DEST}/gun_moria_arq_small_lod0.mesh"
        self.staged(rel, m.tobytes())
        e["lods"] = [(rel, far(e))]
        self.touched.add("gun_moria_arq")
        self.preview("gun_moria_arq (small gun)", e)
        notes.append(f"Goblin Arquebusiers: musket scaled to {GUN_SCALE} about the grip ({len(vs)} vertices)")

    def lindon_bows(self):
        E0 = self.E0
        unit = "me_heavy_falathrim_skirmishers"
        looks = []
        for tgt, don, suf in (("me_falathrim_skirmishers", "me_falathrim_archers", ".002"),
                              ("me_falathrim_skirmishers_upg", "me_falathrim_archers_upg", ".001")):
            base, de = E0[tgt], E0[don]
            key = "fal_bow" + suf
            bg.GUNS[key] = dict(model=de["name"], mesh=de["lods"][0][0], group="bow1" + suf,
                                extra=["quiver_01" + suf, "quiver_belt_01" + suf], mount=HR_BOW)
            hands = [g.name for g in mesh_of(base).groups if g.cat == "Hands"]
            assert len(hands) == 1, hands
            new = tgt.replace("skirmishers", "horsearchers")
            # the kept sword groups also hold the spare javelins in the left hand: dropped
            m = self.build(new, tgt, "lindon", key, {"gun_hip": False, "extra_into": hands[0], "sec_drop_bones": [15, 16]})
            self.add_entry(new, m, base, ["lindon", "slave", "merc"], mount=HR_BOW)
            looks.append(new)
        self.edu = c3.set_look(self.edu, unit, [looks[0], looks[1], looks[1]])
        ref = c3.edu_get(self.edu, "me_galadhrim_horsearcher", "stat_pri")
        self.edu = c3.edu_set(self.edu, unit, "stat_pri", ref)
        self.edu = c3.edu_set(self.edu, unit, "stat_pri_attr", "area")
        attrs = [a.strip() for a in c3.edu_get(self.edu, unit, "attributes").split(",")]
        attrs = [a for a in attrs if a != "start_not_skirmishing"] + ["cantabrian_circle"]
        self.edu = c3.edu_set(self.edu, unit, "attributes", ", ".join(attrs))
        notes.append(f"Lindon Professional Horse Archers: {looks}, stat_pri {ref}")

    def rohan_archers(self):
        E0 = self.E0
        de = E0["me_rohan_archers"]
        donor = self.hand_only("me_rohan_archers", ["axe_schield_5"], "rohan_donor")
        bg.GUNS["rohan_bow"] = dict(model=de["name"], mesh=donor, group="bow1", sec_group="axe_schield_5", extra=["quiver_69"])
        looks = []
        for tgt in ("me_militia", "me_militia_upg"):
            base = E0[tgt]
            new = tgt.replace("me_militia", "me_militia_bow")
            m = self.build(new, tgt, "rohan", "rohan_bow", {"extra_into": "hands"})
            self.add_entry(new, m, base, ["rohan", "slave", "commonwealth", "merc"], mount=de["mounts"][0])
            looks.append(new)
        # EDU: a copy of the militia block
        mm = c3.edu_block(self.edu, SRC_UNIT)
        b = mm.group(0)
        end = re.search(r"(?m)^recruit_priority_offset[^\r\n]*\r?\n", b).end()
        head = b[:end]
        nb, k = re.subn(r"(?m)^(type[ \t]+)" + re.escape(SRC_UNIT) + r"[ \t]*(?=\r?\n)", lambda x: x.group(1) + NEW_UNIT, head, count=1)
        assert k == 1
        assert not re.search(r"(?m)^type[ \t]+" + re.escape(NEW_UNIT) + r"[ \t]*\r?$", self.edu), "unit exists"
        nl = "\r\n" if "\r\n" in head else "\n"
        self.edu = self.edu[:mm.start() + end] + nl + nb + self.edu[mm.start() + end:]
        for key, val in (("dictionary", NEW_UNIT), ("class", "missile"),
                         ("banner faction", c3.edu_get(self.edu, "archers", "banner faction")),
                         ("formation", c3.edu_get(self.edu, "archers", "formation")),
                         ("stat_pri", "2, 0, militia_arrow, 100, 30, missile, missile_mechanical, piercing, none, 25, 1"),
                         ("stat_pri_attr", "area"),
                         ("stat_sec", "6, 0, no, 0, 0, melee, melee_blade, slashing, axe, 25, 1"),
                         ("stat_pri_armour", "0, 8, 0, leather")):
            self.edu = c3.edu_set(self.edu, NEW_UNIT, key, val)
        self.edu = c3.set_look(self.edu, NEW_UNIT, looks)
        notes.append(f"NEW unit {NEW_UNIT} (Rohan Militia Archers): {looks}")

    def voulge(self):
        e = self.E["me_rhudaur_spear"]
        m = mesh_of(e)
        P = m.positions().astype(np.float64)
        n = 0
        for g in m.groups:
            if not g.cat.lower().startswith("primaryactive"):
                continue
            vs = verts(g)
            Q = P[vs]
            shaft = Q[Q[:, 2] < 0.6]
            cx, cy = np.median(shaft[:, 0]), np.median(shaft[:, 1])
            for v in vs:
                x, y, z = P[v]
                c3.write_vertex(m, v, 2, np.array([2 * cx - x, 2 * cy - y, z], "<f4").tobytes())
                for k in (4, 5, 6):                       # packed unit vectors (b / 127.5 - 1): x and y negated
                    q = bytearray(m.vertex_bytes(v)[k])
                    q[0], q[1] = 255 - q[0], 255 - q[1]
                    c3.write_vertex(m, v, k, bytes(q))
            n += len(vs)
            P = m.positions().astype(np.float64)          # (groups do not share vertices; re-read all the same)
        m.rest = bytes(m.rest)
        rel = f"{CUSTOM}/me_rhudaur_spear_voulge_lod0.mesh"
        self.staged(rel, m.tobytes())
        e["lods"] = [(rel, far(e))]
        self.touched.add("me_rhudaur_spear")
        self.preview("me_rhudaur_spear (voulge turned)", e)
        notes.append(f"Rhudaur Shadowknights: voulge turned 180 deg about the shaft ({n} vertices)")

    def axemen(self):
        e = self.E["me_belegaer_swordmasters"]
        e["mounts"] = [copy.deepcopy(AXE_2H)]
        self.touched.add("me_belegaer_swordmasters")
        unit = "me_balaketh_axeguard"
        sold = [s.strip() for s in c3.edu_get(self.edu, unit, "soldier").split(",")]
        self.edu = c3.edu_set(self.edu, unit, "soldier", ", ".join(["me_belegaer_swordmasters"] + sold[1:]))
        notes.append("Adunaim Militia Axemen: me_belegaer_swordmasters row -> MTW2_2H_Axe; soldier line = the model")

    # ------------------------------------------------------------------ output
    def modeldb_text(self):
        parts, pos = [], 0
        for e in sorted((x for x in self.entries if x["name"].lower() in self.touched), key=lambda x: x["span"][0]):
            parts += [self.mdb_t[pos:e["span"][0]], emit(e).rstrip("\r\n") + " "]
            pos = e["span"][1]
        body = "".join(parts) + self.mdb_t[pos:]
        c2, (d0, d1), _ = parse(body)
        body = body[:d0] + str(c2 + len(self.new_entries)) + body[d1:]
        if not body.endswith("\r\n"):
            body += " \r\n"
        body += "".join(emit(x) for x in self.new_entries)
        c3_, _, E3 = parse(body)
        assert c3_ == self.count + len(self.new_entries) and len(E3) == len(self.entries) + len(self.new_entries)
        return body, {x["name"].lower() for x in E3}


def edb_dup(edb):
    out, n = [], 0
    for line in edb.split("\n"):
        out.append(line)
        if re.search(r'recruit_pool\s+"%s"' % re.escape(SRC_UNIT), line):
            out.append(line.replace('"%s"' % SRC_UNIT, '"%s"' % NEW_UNIT))
            n += 1
    return "\n".join(out), n


def text_edit(t):
    nl = "\r\n" if "\r\n" in t else "\n"
    assert "{%s}" % NEW_UNIT not in t
    m = re.search(r"(?m)^\{%s_descr_short\}[^\r\n]*" % re.escape(SRC_UNIT), t)
    assert m
    add = "".join(nl + nl + "{%s}%s" % (k, v) for k, v in NEW_TEXT.items())
    t = t[:m.end()] + add + t[m.end():]
    t, n = re.subn(r"(?m)^(\{%s\})[^\r\n]*" % re.escape(LINDON_SHORT[0]), lambda x: x.group(1) + LINDON_SHORT[1], t)
    assert n == 1
    return t


def nut_edit(raw, pairs):
    """insert a line for the new unit after each line of the source unit (binary: the files keep their line ends).
    pairs: [(source line regex, new line text built from the match)]"""
    n = 0
    for rx, repl in pairs:
        def sub(m):
            nonlocal n
            n += 1
            return m.group(0) + repl(m)
        raw = re.sub(rx, sub, raw)
    return raw, n


def sheet(previews, out, cols=2):
    from PIL import Image, ImageDraw
    import texpreview
    tw, tiles = 620, []
    for k, (label, mesh, body, att) in enumerate(previews):
        for mode in ("primary", "secondary"):
            p = os.path.join(STAGE, f"_prev_{k}_{mode}.png")
            texpreview.render(mesh, body, att, p, mode)
            im = Image.open(p).convert("RGB")
            im = im.resize((tw, int(im.size[1] * tw / im.size[0])), Image.LANCZOS)
            ImageDraw.Draw(im).text((4, 2), f"{label} [{mode}]", fill="yellow")
            tiles.append(im)
    th = max(i.size[1] for i in tiles)
    per = cols * 4
    outs = []
    for s in range(0, len(tiles), per):
        chunk = tiles[s:s + per]
        rows = (len(chunk) + cols - 1) // cols
        sh = Image.new("RGB", (tw * cols, th * rows), "white")
        for k, im in enumerate(chunk):
            sh.paste(im, ((k % cols) * tw, (k // cols) * th))
        p = f"{out}_{s // per}.png"
        sh.save(p)
        outs.append(p)
    return outs


def main(apply):
    if os.path.isdir(STAGE):
        shutil.rmtree(STAGE)
    os.makedirs(OUT)
    J = Job()
    J.gunners()
    J.foot_knights()
    J.halberdiers()
    J.goblin_gun()
    J.lindon_bows()
    J.rohan_archers()
    J.voulge()
    J.axemen()
    body, names = J.modeldb_text()
    for t in re.finditer(r"(?ms)^type[ \t]+([^\r\n]+?)[ \t]*\r?\n(.*?)(?=^type[ \t]|\Z)", J.edu):
        for mm in re.finditer(r"(?m)^(soldier|armour_ug_models)[ \t]+([^\r\n;]*)", t.group(2)):
            ms = [mm.group(2).split(",")[0].strip()] if mm.group(1) == "soldier" else [x.strip() for x in mm.group(2).split(",")]
            for x in ms:
                assert not x or x.lower() in names, (t.group(1), x)
    edb, n_edb = edb_dup(rd(EDB))
    txt = text_edit(open(TXT, encoding="utf-16").read())
    keep = json.load(open(KEEP, encoding="utf-8"))
    keep2 = []
    for x in keep:
        keep2.append(x)
        if x.get("unit") == SRC_UNIT:
            keep2.append(dict(x, unit=NEW_UNIT))
    q = re.escape(SRC_UNIT)
    sort_raw, n_sort = nut_edit(open(SORT, "rb").read().decode("latin-1"),
                                [(r'(?m)^([ \t]*)\["%s"\] = \d+,[ \t]*(\r?\n)' % q,
                                  lambda m: '%s["%s"] = 8,%s' % (m.group(1), NEW_UNIT, m.group(2)))])
    upg_vals = {'"Special Axemen"': '"archers"'}
    upg_raw, n_upg = nut_edit(open(UPG, "rb").read().decode("latin-1"),
                              [(r'(?m)^([ \t]*)"%s" : ([^\r\n]*?)[ \t]*(\r?\n)' % q,
                                lambda m: '%s"%s" : %s%s' % (m.group(1), NEW_UNIT, upg_vals.get(m.group(2), m.group(2)), m.group(3)))])
    assert (n_edb, n_sort, n_upg, len(keep2) - len(keep)) == (11, 1, 4, 12), (n_edb, n_sort, n_upg, len(keep2) - len(keep))
    print("\n".join(notes))
    print(f"files: {len(J.files)}; modeldb +{len(J.new_entries)} entries, {len(J.touched)} edited; EDB +{n_edb}, keep +"
          f"{len(keep2) - len(keep)}")
    json.dump({"files": [f for f, _ in J.files], "new": [e["name"] for e in J.new_entries], "touched": sorted(J.touched)},
              open(os.path.join(STAGE, "manifest.json"), "w"), indent=1)
    if "--noprev" not in sys.argv:
        print("\n".join(sheet(J.previews, os.path.join(STAGE, "sheet"))))
    if not apply:
        print("dry run - staged in", STAGE)
        return
    os.makedirs(BK, exist_ok=True)
    for p in (EDU, EDB, MDB, TXT, KEEP, SORT, UPG):
        if not os.path.exists(os.path.join(BK, os.path.basename(p))):
            shutil.copy2(p, os.path.join(BK, os.path.basename(p)))
    with open(os.path.join(BK, "created.txt"), "a", encoding="utf-8") as f:
        for rel_, src in J.files:
            dst = os.path.join(D, *rel_.split("/"))
            assert not os.path.exists(dst), f"would overwrite {dst}"
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
            f.write(dst + "\n")
        # cards: the militia's, until the card renderer gives the unit its own
        for sub, pat in (("units", "#%s.tga"), ("unit_info", "%s_info.tga")):
            base = os.path.join(D, "ui", sub)
            for fac in os.listdir(base):
                s = os.path.join(base, fac, pat % SRC_UNIT)
                d = os.path.join(base, fac, pat % NEW_UNIT)
                if os.path.exists(s) and not os.path.exists(d):
                    shutil.copy2(s, d)
                    f.write(d + "\n")

    def put(p, data):
        tmp = p + ".tmp"
        open(tmp, "wb").write(data)
        os.replace(tmp, p)
    put(EDU, J.edu.encode("latin-1"))
    put(EDB, edb.encode("latin-1"))
    put(MDB, body.encode("latin-1"))
    put(TXT, txt.encode("utf-16"))
    sb = TXT + ".strings.bin"
    if os.path.exists(sb):
        os.remove(sb)
    put(KEEP, json.dumps(keep2, indent=0, ensure_ascii=False).encode("utf-8"))
    put(SORT, sort_raw.encode("latin-1"))
    put(UPG, upg_raw.encode("latin-1"))
    print("written; backup in", BK)


if __name__ == "__main__":
    main("--apply" in sys.argv)
