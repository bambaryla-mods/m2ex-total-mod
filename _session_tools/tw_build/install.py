"""TESTWUP_Enhanced units -> SS6.3, Phase 1 (2026-11-27): models, EDU units, names, cards. Look check only:
- ownership commonwealth (Draugr: undead), NO recruit lines yet (Phase 3 adds regional recruiting / rewards / tier stats);
- stats are TESTWUP's own for now; era lines, info/card_pic_dir dropped; general_unit / mercenary_unit / legionary_name off;
- the Sejm Levy (Whiterun units) are MIXED units: every hold texture of the same mesh except the Reach (Markarth);
- skeleton Warhammer_2H_Axe_Fast (Nord Plate Warriors, Whiterun Veterans) is merged from TESTWUP's animation DB.
usage: python install.py [--dry] | --remove      backups: data/_backup_tw_import_2026-11-27, data/_backup_tw_anim_2026-11-27
--remove takes out exactly our EDU blocks, text keys and cards (modeldb entries + model files stay: unused is harmless)
and reverts the skeleton merge."""
import os, re, sys, json, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tw_common as tc
mi = tc.mi
from ep_common import slug

SD = tc.SD
EDU = os.path.join(SD, "export_descr_unit.txt")
TXT = os.path.join(SD, "text", "export_units.txt")
BACKUP = os.path.join(SD, "_backup_tw_import_2026-11-27")
ANIM_BACKUP = os.path.join(SD, "_backup_tw_anim_2026-11-27")
MANIFEST = os.path.join(tc.HERE, "installed.json")
MERGE_SKELETONS = ["Warhammer_2H_Axe_Fast"]

D_LEGION = ("A Cascadian legion, raised in Yukon, Cascadia and Oregon. The legions keep the old drill of the Pacific "
            "coast: shield, short sword and the steady line.")
D_REPUB = ("The Republican Guard of the Mississippi lands: Kentucky, Ohio, Illinois and Mississippi send their sons to "
           "a guard that remembers when the river towns ruled themselves.")
D_YRCH = ("Yrch Stompers of Colorado, Alberta and Dakota. They were raised to break orc warbands in the high passes "
          "and they still wear the plate that did it.")
D_DAWN = ("The Dawnguard Regiment of the Hunters' Order. The Order grants these companies to commanders who hunt down "
          "the walking dead.")
D_REN = ("A company of the Hunters' Order, granted to commanders who hunt down the forest hordes. They know the deep "
         "woods and they do not take prisoners.")
D_OND = "The remnants of Ondonti, still serving under their old banners in the Ondonti lands."
D_OATH = ("The Oathkeepers ride for the Commonwealth because a general asked it as he died, and his last wishes were "
          "kept. No one recruits them; they come.")
D_SEJM = ("A Sejm Levy, called up by the Sejm's levy motion. They serve their twelve turns and then they want to go "
          "home.")
D_DRAUGR = "The ancient dead of the northern barrows, risen in rusted mail and still keeping their old ranks."

# (TESTWUP type, new display name, owner, description). Order = the look battles' order.
UNITS = [
    ("Elite Swordsmen", "Cascadian Legion Swordsmen", "commonwealth", D_LEGION),
    ("Elite Archers", "Cascadian Legion Archers", "commonwealth", D_LEGION),
    ("Elite Falanx", "Cascadian Legion Phalanx", "commonwealth", D_LEGION),
    ("Elite Cavalry", "Cascadian Legion Cavalry", "commonwealth", D_LEGION),
    ("Legion Swordsmen", "Cascadian Legion Elite Infantry", "commonwealth", D_LEGION),
    ("Legion Knights", "Cascadian Legion Swordmasters", "commonwealth", D_LEGION),
    ("Legion Archers", "Cascadian Legion Elite Archers", "commonwealth", D_LEGION),
    ("Legion Cavalry", "Cascadian Legion Elite Cavalry", "commonwealth", D_LEGION),
    ("TE Bodyguard", "Cascadian Legion Knights", "commonwealth", D_LEGION),
    ("Dismounted Daggerfall Guard", "Republican Guard", "commonwealth", D_REPUB),
    ("Dismounted Daggerfall Pikemen", "Republican Guard Pikemen", "commonwealth", D_REPUB),
    ("Dismounted Daggerfall Bowmen", "Republican Guard Archers", "commonwealth", D_REPUB),
    ("Daggerfall Lances", "Republican Guard Lancers", "commonwealth", D_REPUB),
    ("Skyrim Huscarles", "Yrch Stompers", "commonwealth", D_YRCH),
    ("Nordplate Warriors", "Yrch Stomper Plate Warriors", "commonwealth", D_YRCH),
    ("Nordplate Cavalry", "Yrch Stomper Plate Cavalry", "commonwealth", D_YRCH),
    ("Dawnguard", "Dawnguard Regiment", "commonwealth", D_DAWN),
    ("Dawnguard CB", "Dawnguard Regiment Crossbowmen", "commonwealth", D_DAWN),
    ("Camlorn Infantry", "Ondonti Remnant Infantry", "commonwealth", D_OND),
    ("Camlorn Crushers", "Ondonti Remnant Crushers", "commonwealth", D_OND),
    ("Camlorn Guards", "Ondonti Remnant Guards", "commonwealth", D_OND),
    ("Camlorn Crossbowmen", "Ondonti Remnant Crossbowmen", "commonwealth", D_OND),
    ("Camlorn Knights", "Ondonti Knights", "commonwealth", D_OND),
    ("Renegade Infantry", "Hunters' Order Infantry", "commonwealth", D_REN),
    ("Renegade Pikemen", "Hunters' Order Pikemen", "commonwealth", D_REN),
    ("Renegade Archers", "Hunters' Order Archers", "commonwealth", D_REN),
    ("Renegade Cavalry", "Hunters' Order Cavalry", "commonwealth", D_REN),
    ("Renegade Mounted Skirmishers", "Hunters' Order Mounted Skirmishers", "commonwealth", D_REN),
    ("Knights of the Rim", "Oathkeepers", "commonwealth", D_OATH),
    ("Whiterun Guard", "Sejm Levy Infantry", "commonwealth", D_SEJM),
    ("Whiterun Archers", "Sejm Levy Archers", "commonwealth", D_SEJM),
    ("Whiterun Veterans", "Sejm Levy Veterans", "commonwealth", D_SEJM),
    ("Whiterun Patrols", "Sejm Levy Patrolmen", "commonwealth", D_SEJM),
    ("Draugr Infantry", "Draugr", "undead", D_DRAUGR),
    ("Draugr Archers", "Draugr Archers", "undead", D_DRAUGR),
    ("Draugr Spearmen", "Draugr Spearmen", "undead", D_DRAUGR),
]
# Sejm Levy = every hold's look of the same mesh, the Reach (Markarth) excluded (user)
MIXED = {"Whiterun Guard": "guard", "Whiterun Archers": "archers", "Whiterun Veterans": "swordmasters",
         "Whiterun Patrols": "patrol"}
REACH = re.compile(r"markarth|mrk_|pale|ple_|rift|riften|rft_", re.I)   # + Pale, Rift (user 2026-11-27: pink/purple looks stupid)
DROP_ATTR = {"general_unit", "general_unit_upgrade", "mercenary_unit", "legionary_name"}


def new_type(name):
    return "tw_" + slug(name)


def tex_factions(owner):
    return [owner, "slave", "merc"]


def variants(model):
    """[(new model name, source model, source faction slot)]: every TESTWUP model on the same mesh as `model` (first
    definitions), one per distinct body texture, the Reach left out."""
    m = mi._mod(tc.TW_MOD)
    mesh = tc.entry(model)["lods"][0][0].lower()
    out, seen = [], set()
    for k, pos in m.first.items():
        try:
            e = mi._entry_at(m.mt, pos)
        except Exception:
            continue
        if not e["lods"] or e["lods"][0][0].lower() != mesh or REACH.search(e["name"]):
            continue
        for row in e["tex"]:
            if REACH.search(row[1]) or row[1].lower() in seen:
                continue
            seen.add(row[1].lower())
            tail = os.path.splitext(os.path.basename(row[1]))[0]
            out.append((f"tw_{slug(e['name'])}_{slug(tail)}", e["name"], row[0]))
    return sorted(out)


def respell_all(entry, exact, case):
    for q in entry["mounts"]:
        for k in ("pskel", "sskel"):
            if q[k]:
                q[k] = q[k] if q[k] in exact else case.get(q[k].lower(), q[k])
        for k in ("pri", "sec"):
            q[k] = [s if s in exact else case.get(s.lower(), s) for s in q[k]]


def plan():
    B = tc.blocks()
    N = tc.names()
    entries, files, warnings, units, made = [], {}, [], [], {}
    sk = tc.ss_skeletons() | set(MERGE_SKELETONS)
    exact, case = sk, {s.lower(): s for s in sk}
    mi._skeletons = lambda: {s.lower() for s in sk}         # the merged skeleton counts as present

    def model(src, slot, owner, name=None):
        name = name or "tw_" + slug(src)
        if name.lower() not in made:
            e = mi.import_model(tc.TW_MOD, src, slot, name, tex_factions(owner), tc.DEST, files, warnings)
            respell_all(e, exact, case)
            made[name.lower()] = e
            entries.append(e)
        elif owner not in [r[0] for r in made[name.lower()]["tex"]]:   # shared by two owners: add rows
            e = made[name.lower()]
            e["tex"].append((owner,) + e["tex"][0][1:])
            if e["att"]:
                e["att"].append((owner,) + e["att"][0][1:])
        return name

    for tw_type, disp, owner, descr in UNITS:
        b = B[tw_type]
        own = [f for f in tc.nums(tc.get(b, "ownership")) if f and f != "slave"]
        slot = own[0] if own else "slave"
        typ = new_type(disp)
        dic = typ
        sol = tc.nums(tc.get(b, "soldier"))
        lines = []
        for l in b.split("\n"):
            l = l.rstrip("\r")
            key = (l.split() or [""])[0]
            if re.match(r"(era \d|info_pic_dir|card_pic_dir|;unit_info)", l) or key in ("officer", "armour_ug_models",
                                                                                         "armour_ug_levels") and tw_type in MIXED:
                continue
            if key == "type":
                l = f"type             {typ}"
            elif key == "dictionary":
                l = f"dictionary       {dic}      ; TESTWUP {tw_type} (tw_build/install.py 2026-11-27)"
            elif key == "voice_type" and "General" in l:
                l = "voice_type       Heavy"
            elif key == "soldier":
                if tw_type in MIXED:
                    V = variants(tc.look_models(b)[0])
                    names = [model(src, s, owner, nm) for nm, src, s in V]
                    l = (f"soldiers         {sol[1]}, {sol[2]}, {sol[3]}\n{{\n    skeleton  {names[0]}\n    default\n    {{\n"
                         + "".join(f"        {n}\n" for n in names) + "    }\n}")
                else:
                    l = f"soldier          {model(sol[0], slot, owner)}, {', '.join(sol[1:])}"
            elif key == "officer":
                l = f"officer          {model(l.split()[1], slot, owner)}"
            elif key == "armour_ug_models":
                l = "armour_ug_models " + ", ".join(model(x, slot, owner) for x in tc.nums(l.split(None, 1)[1].split(";")[0]))
            elif key == "attributes":
                at = [a for a in tc.nums(l.split(None, 1)[1].split(";")[0]) if a and a not in DROP_ATTR]
                l = "attributes       " + ", ".join(at)
            elif key == "ownership":
                l = f"ownership        {owner}"
            lines.append(l)
        while lines and (not lines[-1].strip() or lines[-1].lstrip().startswith(";#")):
            lines.pop()
        uc, ic = mi.card_paths(tc.TW_MOD, tc.get(b, "dictionary"), slot)
        if not uc or not ic:
            warnings.append(f"{tw_type}: card missing unit={uc} info={ic}")
        cards = {os.path.join(SD, "ui", "units", owner, f"#{dic}.tga"): uc,
                 os.path.join(SD, "ui", "unit_info", owner, f"{dic}_info.tga"): ic}
        short = descr.split(". ")[0].rstrip(".") + "."
        units.append({"tw_type": tw_type, "type": typ, "name": disp, "owner": owner, "block": "\n".join(lines),
                      "cards": cards, "text": [(dic, disp), (dic + "_descr", descr), (dic + "_descr_short", short)]})
    return {"entries": entries, "files": files, "warnings": warnings, "units": units}


def merge_anims(dry):
    sys.path.insert(0, os.path.join(tc.HERE, "..", "me_build"))
    import anim_merge_dac as am
    am.DA = os.path.join(tc.TD, "animations")
    am.BACKUP = ANIM_BACKUP
    have = {s.lower() for s in tc.ss_skeletons()}
    names = [n for n in MERGE_SKELETONS if n.lower() not in have]
    mp = am.merge_plan(names) if names else {"skeletons": [], "clips": [], "missing_clips": [], "bytes": 0}
    print(f"anim merge: {mp['skeletons']} +{len(mp['clips'])} clips, missing {len(mp['missing_clips'])}")
    if names and not dry:
        am.apply(names)
    return am


def apply(dry):
    from modeldb import parse
    X = plan()
    for w in X["warnings"]:
        print("warn:", w)
    have = {e["name"].lower() for e in parse(tc.rd(os.path.join(SD, "unit_models", "battle_models.modeldb")))[2]}
    entries = [e for e in X["entries"] if e["name"].lower() not in have]
    edu = tc.rd(EDU)
    existing = {m.group(1) for m in re.finditer(r"(?m)^type\s+(\S.*?)\s*$", edu)}
    dup = [u["type"] for u in X["units"] if u["type"] in existing]
    import dac_import as di
    bad = di.dds_problems(X["files"])
    sizes = []
    for src in X["files"]:
        if src.lower().endswith(".texture"):
            h = open(src, "rb").read(48 + 20)[48:]
            hgt, wid = int.from_bytes(h[12:16], "little"), int.from_bytes(h[16:20], "little")
            if wid % 4 or hgt % 4:
                sizes.append((src, wid, hgt))
    print(f"units {len(X['units'])}, new models {len(entries)}, files {len(X['files'])}, already present {dup}, "
          f"bad textures {bad}, odd sizes {sizes}", "(dry)" if dry else "")
    merge_anims(True)
    if dry:
        for u in X["units"][:1] + [u for u in X["units"] if u["tw_type"] in MIXED][:1]:
            print(u["block"])
        return
    if bad or sizes or dup:
        raise SystemExit("refusing: fix the problems above first")
    os.makedirs(BACKUP, exist_ok=True)
    for p in (EDU, TXT):
        dst = os.path.join(BACKUP, os.path.basename(p))
        if not os.path.exists(dst):
            shutil.copy2(p, dst)
    merge_anims(False)
    mi.install(entries, X["files"], BACKUP, False)
    nl = "\r\n" if "\r\n" in edu else "\n"
    edu = edu.rstrip("\r\n") + nl + nl + "".join(u["block"].replace("\n", nl) + nl + nl for u in X["units"])
    open(EDU, "w", encoding="latin-1", newline="").write(edu)
    t = open(TXT, encoding="utf-16", newline="").read()
    t = t.rstrip("\r\n") + "\r\n" + "".join("{" + k + "}" + v + "\r\n" for u in X["units"] for k, v in u["text"])
    open(TXT, "w", encoding="utf-16", newline="").write(t)
    if os.path.exists(TXT + ".strings.bin"):
        os.remove(TXT + ".strings.bin")
    copied = []
    for u in X["units"]:
        for dst, src in u["cards"].items():
            if src and os.path.exists(src) and not os.path.exists(dst):
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)
                copied.append(dst)
    json.dump({"types": [u["type"] for u in X["units"]], "dicts": [u["type"] for u in X["units"]], "cards": copied,
               "models": [e["name"] for e in entries]}, open(MANIFEST, "w"), indent=1)
    print("applied")


def remove():
    M = json.load(open(MANIFEST))
    edu = tc.rd(EDU)
    parts = re.split(r"(\r?\n)(?=type\s)", edu)
    keep = []
    for p in parts:
        m = re.match(r"type\s+(\S+)", p)
        if m and m.group(1) in M["types"]:
            continue
        keep.append(p)
    open(EDU, "w", encoding="latin-1", newline="").write("".join(keep))
    t = open(TXT, encoding="utf-16", newline="").read()
    keys = set(M["dicts"])
    t = "".join(l for l in t.splitlines(True)
                if not (re.match(r"\{([^}]+)\}", l) and re.sub(r"_descr(_short)?$", "", re.match(r"\{([^}]+)\}", l).group(1)) in keys))
    open(TXT, "w", encoding="utf-16", newline="").write(t)
    if os.path.exists(TXT + ".strings.bin"):
        os.remove(TXT + ".strings.bin")
    for c in M["cards"]:
        if os.path.exists(c):
            os.remove(c)
    am = merge_anims(True)
    if os.path.exists(os.path.join(ANIM_BACKUP, "state.json")):
        am.revert()
    print("removed", len(M["types"]), "units")


if __name__ == "__main__":
    remove() if "--remove" in sys.argv else apply("--dry" in sys.argv)
