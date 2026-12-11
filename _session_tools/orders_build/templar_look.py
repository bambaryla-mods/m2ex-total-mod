"""TEMPORARY look test (user 2026-11-29: "can we try the MEDM [Templar knights] in addition and create a historical
battle so I can set them side by side with current ones").
- imports 5 MEDM Templar knight models (Templar textures, commonwealth + slave rows) and MEDM's Templar order horse;
- 5 test units tl_* cloned from ord_templar_knights (same stats, the order's flag officer), riding the order horse;
- historical battle TL_Templars_01: the current Templar Knights (both armour looks) next to the 5 MEDM looks, on both
  sides so they are seen from the front and from behind.
Every change is its own and comes out with --remove (memory: temp changes remove their own entries, never restore a
whole-file backup). usage: python -m orders_build.templar_look [--apply | --remove]   (dry run by default)"""
import json, os, re, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ST = os.path.abspath(os.path.join(HERE, ".."))
for p in (ST, os.path.join(ST, "unit_models"), os.path.join(ST, "me_build")):
    if p not in sys.path:
        sys.path.insert(0, p)
import medm_import as mi
import modeldb as mdb

SS = os.path.abspath(os.path.join(ST, ".."))
SD = os.path.join(SS, "data")
DB = os.path.join(SD, "unit_models", "battle_models.modeldb")
EDU = os.path.join(SD, "export_descr_unit.txt")
TXT = os.path.join(SD, "text", "export_units.txt")
MOUNT = os.path.join(SD, "descr_mount.txt")
BTXT = os.path.join(SD, "text", "battle_descriptions.txt")
CUSTOM = os.path.join(SD, "world", "maps", "battle", "custom")
MAPSRC = os.path.join(SD, "..", "_session_tools", "fixtures", "AlpineRedux")
DEST = "unit_models/_Units/tl_templar_look"
MANIFEST = os.path.join(HERE, "templar_look_manifest.json")
BK = os.path.join(SD, "_backup_templar_look_2026-11-29")
EDU_MARK, EDU_END = "; ===== TEMP Templar look (templar_look.py, 2026-11-29) =====", "; ===== end of TEMP Templar look ====="
MOUNT_MARK, MOUNT_END = ";===== TEMP Templar look horse (templar_look.py) =====", ";===== end of TEMP Templar look horse ====="
HORSE = ("Mount_order_Mailed_Horse2", "tl_mount_order_mailed_horse2", "order mailed horse2", "tl order mailed horse2")
LOOKS = [  # key, shown name, MEDM model
    ("koj", "KoJ Templar Knights (MEDM)", "knights_templar_ug1"),
    ("kojbg", "KoJ Templar Bodyguard (MEDM)", "koj_templar_bodyguard"),
    ("juk", "Crusader Templar Knights (MEDM)", "knights_templae"),
    ("confrere", "Templar Confrere Knights (MEDM)", "templar_confrere_knights"),
    ("marshal", "Templar Marshal's Knights (MEDM)", "marshall_of_the_templars"),
]
FACS = ["commonwealth", "slave"]
rd = lambda p, e="latin-1": open(p, encoding=e, newline="").read()


def _slot(name):
    """the faction row that carries a Templar texture"""
    e = mi.first_entry("MEDM_1185", name)
    for r in e["tex"]:
        if "templ" in r[1].lower():
            return r[0]
    return e["tex"][0][0]


def _block(edu, ty):
    m = re.search(r"(?m)^type\s+%s\s*$" % re.escape(ty), edu)
    n = re.search(r"(?m)^type\s", edu[m.end():])
    b = edu[m.start():m.end() + n.start()] if n else edu[m.start():]
    return b.rstrip("\r\n")


def _strip(t, a, b):
    """t without the block from line a to line b (and the blank lines before it); one line break stays between"""
    nl = "\r\n" if "\r\n" in t else "\n"
    i = t.find(a)
    if i < 0:
        return t
    j = t.find(b, i)
    j = len(t) if j < 0 else (t.find("\n", j) + 1 or len(t))
    while i > 0 and t[i - 1] in "\r\n":
        i -= 1
    return t[:i] + nl + t[j:]


def plan():
    edu = rd(EDU)
    base = _block(edu, "ord_templar_knights")
    nl = "\r\n" if "\r\n" in edu else "\n"
    units, text = [], []
    for key, shown, model in LOOKS:
        b = base
        ty, dic, mname = f"tl_templar_{key}", f"Tl_templar_{key}", f"tl_medm_{key}"
        b = re.sub(r"(?m)^type\s+[^\r\n]*", f"type             {ty}", b, count=1)
        b = re.sub(r"(?m)^dictionary\s+[^\r\n]*", f"dictionary       {dic}      ; {shown} (TEMP look test)", b, count=1)
        b = re.sub(r"(?m)^soldier\s+[^,]+", f"soldier          {mname}", b, count=1)
        b = re.sub(r"(?m)^mount\s+[^\r\n]*", f"mount            {HORSE[3]}", b, count=1)
        b = re.sub(r"(?m)^armour_ug_levels\s+[^\r\n]*", "armour_ug_levels 2", b, count=1)
        b = re.sub(r"(?m)^armour_ug_models\s+[^\r\n]*", f"armour_ug_models {mname}", b, count=1)
        units.append({"type": ty, "dic": dic, "shown": shown, "model": model, "mname": mname, "edu": b})
        text += [f"{{{dic}}}{shown}", f"{{{dic}_descr}}Templar look test: {shown}.", f"{{{dic}_descr_short}}Templar look test."]
    return {"units": units, "text": text, "nl": nl}


def apply(dry):
    if os.path.exists(MANIFEST):
        return "already applied (remove first)"
    P = plan()
    files, warn, entries = {}, [], []
    for u in P["units"]:
        entries.append(mi.import_model("MEDM_1185", u["model"], _slot(u["model"]), u["mname"], FACS, DEST, files, warn))
    entries.append(mi.import_model("MEDM_1185", HORSE[0], "knights_templar", HORSE[1], FACS, DEST, files, warn))
    msg = f"{len(entries)} models ({len(files)} files), {len(P['units'])} units; warnings {warn}"
    if dry:
        return msg + " (dry)"
    os.makedirs(BK, exist_ok=True)
    mi.install(entries, files, BK, False)
    nl = P["nl"]
    edu = rd(EDU)
    open(EDU, "w", encoding="latin-1", newline="").write(edu.rstrip("\r\n") + nl + nl + EDU_MARK + nl +
                                                          (nl + nl).join(u["edu"] for u in P["units"]) + nl + EDU_END + nl)
    t = rd(TXT, "utf-16")
    tnl = "\r\n" if "\r\n" in t else "\n"
    open(TXT, "w", encoding="utf-16", newline="").write(t.rstrip("\r\n") + tnl + tnl.join(P["text"]) + tnl)
    # the horse: MEDM's block, renamed
    src = open(os.path.join(mi.MODS, "MEDM_1185", "data", "descr_mount.txt"), encoding="latin-1").read().replace("\r\n", "\n")
    blk = next(b for b in re.split(r"(?m)^(?=type\s)", src) if re.match(r"type\s+%s\s*(;|\n)" % re.escape(HORSE[2]), b))
    blk = re.sub(r"(?m)^type\s+[^\n]*", f"type\t\t\t\t{HORSE[3]}", blk, count=1)
    blk = re.sub(r"(?m)^model\s+\S+", f"model\t\t\t\t{HORSE[1]}", blk, count=1).rstrip("\n")
    m = rd(MOUNT)
    mnl = "\r\n" if "\r\n" in m else "\n"
    open(MOUNT, "w", encoding="latin-1", newline="").write(m.rstrip("\r\n") + mnl + mnl + MOUNT_MARK + mnl +
                                                            blk.replace("\n", mnl) + mnl + MOUNT_END + mnl)
    cards = []
    for u in P["units"]:
        for sub, fold, pat in (("units", "commonwealth", "#%s.tga"), ("units", "mercs", "#%s.tga"),
                               ("unit_info", "commonwealth", "%s_info.tga"), ("unit_info", "merc", "%s_info.tga")):
            s = os.path.join(SD, "ui", sub, fold, pat % "Ord_templar_knights")
            d = os.path.join(SD, "ui", sub, fold, pat % u["dic"])
            if os.path.exists(s) and not os.path.exists(d):
                shutil.copy2(s, d)
                cards.append(os.path.relpath(d, SD))
    battle = _battle(P)
    json.dump({"models": [e["name"] for e in entries], "files": sorted(set(files.values())), "cards": cards,
               "battle": battle}, open(MANIFEST, "w"), indent=1)
    return msg + "; written; battle " + battle


def _battle(P):
    import look_battles as lb
    name = "TL_Templars_01"
    cur = [("ord_templar_knights", 0), ("ord_templar_knights", 1)]
    looks = [(u["type"], 0) for u in P["units"]]
    bt = {"name": name, "title": "Templar look: current vs MEDM",
          "sides": [("commonwealth", cur + looks), ("slave", cur + looks)]}
    d = os.path.join(CUSTOM, name)
    os.makedirs(d, exist_ok=True)
    for f in ("map.wfc", "snapshot_battle.tga"):
        shutil.copy2(os.path.join(MAPSRC, f), os.path.join(d, f))
    open(os.path.join(d, "descr_battle.txt"), "w", encoding="latin-1", newline="").write(lb.descr_battle(bt))
    t = rd(BTXT, "utf-16")
    nl = "\r\n" if "\r\n" in t else "\n"
    k = name.upper()
    add = [f"{{{k}_TITLE}}Templar look: current (2 armour levels) vs 5 MEDM looks",
           f"{{{k}_DESCR}}Left to right: current Templar Knights (armour 0, 1), then KoJ knights, KoJ bodyguard, crusader-set knights, confrere knights, marshal's knights (MEDM)."]
    open(BTXT, "w", encoding="utf-16", newline="").write(t.rstrip("\r\n") + nl + nl.join(add) + nl)
    sb = BTXT + ".strings.bin"
    if os.path.exists(sb):
        os.remove(sb)
    return name


def remove():
    if not os.path.exists(MANIFEST):
        return "nothing to remove"
    M = json.load(open(MANIFEST))
    t = rd(DB)
    c, (c0, c1), E = mdb.parse(t)
    ours = [e for e in E if e["name"] in M["models"]]
    for e in sorted(ours, key=lambda e: -e["span"][0]):
        t = t[:e["span"][0]] + t[e["span"][1]:]
    c2, (d0, d1), _ = mdb.parse(t)
    t = t[:d0] + str(c - len(ours)) + t[d1:]
    assert mdb.parse(t)[0] == c - len(ours)
    open(DB, "w", encoding="latin-1", newline="").write(t)
    # read BEFORE opening for writing: open(p, "w") truncates first (this emptied both files once, 2026-11-29)
    for path, a, b in ((EDU, EDU_MARK, EDU_END), (MOUNT, MOUNT_MARK, MOUNT_END)):
        t = _strip(rd(path), a, b)
        open(path, "w", encoding="latin-1", newline="").write(t)
    tx = rd(TXT, "utf-16")
    open(TXT, "w", encoding="utf-16", newline="").write("".join(l for l in tx.splitlines(True) if not l.startswith("{Tl_templar_")))
    bt = rd(BTXT, "utf-16")
    k = M["battle"].upper()
    open(BTXT, "w", encoding="utf-16", newline="").write("".join(l for l in bt.splitlines(True) if not l.startswith("{" + k + "_")))
    shutil.rmtree(os.path.join(CUSTOM, M["battle"]), ignore_errors=True)
    for rel in M["cards"]:
        p = os.path.join(SD, rel)
        if os.path.exists(p):
            os.remove(p)
    shutil.rmtree(os.path.join(SD, DEST), ignore_errors=True)
    shutil.rmtree(os.path.join(SD, "unit_sprites", "tl_templar_look"), ignore_errors=True)   # sprite pages land here
    for f in (BTXT + ".strings.bin", TXT + ".strings.bin"):
        if os.path.exists(f):
            os.remove(f)
    os.remove(MANIFEST)
    return f"removed {len(ours)} models, the test units, horse, cards and battle"


if __name__ == "__main__":
    print(remove() if "--remove" in sys.argv else apply("--apply" not in sys.argv))
