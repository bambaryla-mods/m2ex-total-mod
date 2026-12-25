"""Put the Warcraft orders into SS6.3 (user 2026-12-14).   python wtw_orders/install.py [--apply]

Livonians -> Knights of the Tau, Red Cross -> Eagle Watch (their unit ids are renamed), Teutons and Lazarites in full, Montesa:
the old knights' model for its sergeants, Warcraft knights. New units: a sergeant crossbow company per order and the special
units of orders_build/roster.py. The models of the old units leave the mod; a copy of them and of every replaced entry, unit
block, text line and tag goes to data/_backup_wtw_orders_2026-12-14. A second run rebuilds the same result.
Afterwards: order_sidearms.py --apply, then wtw_light.py --apply (smooth light), stat_generator --write --force,
orders_build.apply script_data + battles, the generators, the cards."""
import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from wtw_orders.common import DIR, ORDERS, STAGE, TOOLS, M  # noqa: E402
from wtw_orders import models as W  # noqa: E402
from orders_build import roster as RS, units as UN  # noqa: E402

DATA = TOOLS.parent / "data"
EDU, MDB, DMOUNT = DATA / "export_descr_unit.txt", DATA / "unit_models/battle_models.modeldb", DATA / "descr_mount.txt"
TXT = DATA / "text/export_units.txt"
CONFIG = TOOLS.parents[1] / "Medieval2-GUI-Toolkit/config/tag_prefill.json"
VISUAL = TOOLS / "tag_visual.json"
BACKUP = DATA / "_backup_wtw_orders_2026-12-14"
CUSTOM = "unit_models/_Units/ss63_custom"
OLD = {"tau": "livonian", "eaglewatch": "redcross"}                  # new id -> the order it replaces
GONE = re.compile(r"^(?:o[mcs]_(?:teutonic|livonian|lazarus|redcross)_.*|om_montesa_sword_0|oc_montesa_(?:knights|twoh|halb)"
                  r"|knights_of_stlazarus(?:_ug[12])?|ofc_teutonic|bearer_teut_teutonic)$", re.I)
MONTESA = ["oc_montesa_spear", "oc_montesa_bow", "oc_montesa_gun", "oc_montesa_lcav"]     # same names, new bodies
CLONE = {"sxbow": "xbow", "marines": "gun", "vanguard": "twoh", "royalguard": "halb", "tyr": "knights", "silverhand": "twoh",
         "paladins": "twoh"}
SGT = ["spear", "sword", "bow", "lcav", "gun", "sxbow"]


def rd(p, enc="latin-1"):
    return open(p, encoding=enc, newline="").read()


def wr(p, s, enc="latin-1"):
    open(p, "w", encoding=enc, newline="").write(s)


# ---- models ----------------------------------------------------------------------------------------------------------
def general():
    """the figure of a general sworn to the Teutons (script/ss63/general_models.nut): the best knight on foot, no shield"""
    e = W.entry("gen_teutonic", "gen_teutonic.mesh", "teutonic_3_body.texture", "orders_3_normal.texture", None)
    s = [W.SWORD]
    e["mounts"] = [W.row("None", "MTW2_Non_Shield", s), W.row("horse", "MTW2_HR_Non_Shield", s),
                   W.row("elephant", "MTW2_Elephant_Crew", s), W.row("camel", "MTW2_HR_Non_Shield", s)]
    return e


def general_mesh():
    from wtw_orders.common import Mesh, empty
    m = Mesh(str(STAGE / "teutonic_dism_4.mesh"))
    gone = [g.name for g in m.groups if g.cat.lower().startswith("shield") and len(g.tris) > 1]
    for g in m.groups:
        if g.name in gone:
            empty(g, "noshield")
    assert gone
    m.save(str(STAGE / "gen_teutonic.mesh"))


def files_of(e):
    """(files, texture lists) an entry names, sprites left out"""
    return {f.lower() for f, _ in e["lods"]} | {x.lower() for k in ("tex", "att") for r in e[k] for x in r[1:3]}


def new_entries():
    if not (STAGE / "montesa.json").exists():
        from wtw_orders import montesa
        (STAGE / "montesa.json").write_text(json.dumps(montesa.build()))
    mont = json.loads((STAGE / "montesa.json").read_text())
    for e in mont:
        e["lods"] = [tuple(x) for x in e["lods"]]
        e["tex"], e["att"] = [tuple(x) for x in e["tex"]], [tuple(x) for x in e["att"]]
    assert [e["name"] for e in mont] and {e["name"] for e in mont} == set(MONTESA)
    return W.all_entries() + [general()] + mont


def edit_mdb(s, new):
    """-> (text, the entries taken out, files nothing names any more)"""
    count, (c0, c1), E = M.parse(s)
    names = {e["name"].lower() for e in new}
    out = [e for e in E if GONE.match(e["name"]) or e["name"].lower() in names]
    for e in sorted(out, key=lambda e: -e["span"][0]):
        a, b = e["span"]
        s = s[:a].rstrip(" \r\n") + " \r\n" + s[b:].lstrip(" \r\n")
    s = s[:c0] + str(count - len(out) + len(new)) + s[c1:]
    s = s.rstrip(" \r\n") + " \r\n" + "".join(M.emit(e) for e in new)
    c2, _, E2 = M.parse(s)
    assert c2 == len(E2) + 1 and len(E2) == len(E) - len(out) + len(new)         # the count has the `blank` entry too
    got = {e["name"]: e for e in E2}
    for e in new:
        assert all(got[e["name"]][k] == e[k] for k in ("lods", "tex", "att", "mounts")), e["name"]
    used = set().union(*(files_of(e) for e in E2))
    return s, out, sorted(set().union(*(files_of(e) for e in out)) - used) if out else []


# ---- units -----------------------------------------------------------------------------------------------------------
def blocks(s):
    return re.split(r"(?m)^(?=type[ \t])", s)


def typ(b):
    m = re.match(r"type[ \t]+([^;\r\n]*)", b)
    return m.group(1).strip() if m else None


def get(b, key):
    return re.search(rf"(?m)^{key}[ \t]+([^;\r\n]*)", b).group(1).strip()


def put(b, key, value):
    b, n = re.subn(rf"(?m)^{key}[ \t]+[^\r\n]*", lambda m: f"{key:<16} {value}", b, count=1)
    assert n == 1, (typ(b), key)
    return b


def unit(o, slot, b, like):
    """the order's block for this slot from `b`; `like(slot)` = the Montesa block of a slot (for lines that are missing)"""
    oid = o["id"]
    b = put(b, "type", RS.unit_type(oid, slot))
    b = put(b, "dictionary", f"{UN.dictionary(oid, slot)}      ; {RS.display(o, slot)} (knightly order)")
    b = re.sub(r"(?m)^officer[ \t][^\n]*\n", "", b)
    models = [x[1] for x in o["slots"][slot]]
    n = len(models) if len(models) > 2 else max(len(models), len(get(b, "armour_ug_levels").split(",")))
    first = 0 if slot in ("xbow", "halb", "gun", "sxbow", "marines", "royalguard") else 2
    if len(get(b, "armour_ug_levels").split(",")) != n:
        b = put(b, "armour_ug_levels", ", ".join(str(first + i) for i in range(n)))
    models = (models + [models[-1]] * n)[:n]
    b = put(b, "armour_ug_models", ", ".join(models))
    b = put(b, "soldier", ", ".join([models[0]] + [x.strip() for x in get(b, "soldier").split(",")[1:]]))
    b = re.sub(r"(?m)^(soldier[ \t][^\r\n]*(\r?\n))", lambda m: m.group(1) + f"officer          {o['officer']}{m.group(2)}", b, count=1)
    if slot in ("knights", "tyr"):
        b = put(b, "mount", f"wo_{oid}_horse")
    src = {"halb": "halb", "royalguard": "halb", "xbow": "xbow", "sxbow": "xbow"}.get(slot)
    if src:                                             # the old models of two orders had no second weapon
        for k in ("stat_sec", "stat_sec_attr"):
            b = put(b, k, get(like(src), k))
    if slot == "sword":                                 # they carry swords
        b = put(b, "stat_pri", get(b, "stat_pri").replace("slashing, axe", "piercing, sword"))
    if slot == "bow":
        b = put(b, "stat_sec", get(b, "stat_sec").replace("slashing, axe", "piercing, sword"))
    if slot in ("silverhand", "paladins"):              # war hammers
        b = put(put(b, "stat_pri", get(b, "stat_pri").replace("piercing, sword", "blunt, mace")), "stat_pri_attr", "ap")
    if slot == "sxbow":                                 # sergeants, not knights: numbers and voice of the arquebusiers, drill of the bowmen
        g = like("gun")
        b = put(b, "soldier", ", ".join([models[0]] + [x.strip() for x in get(g, "soldier").split(",")[1:]]))
        for k in ("voice_type", "stat_pri_armour"):
            b = put(b, k, get(g, k))
        b = put(b, "stat_mental", get(like("bow"), "stat_mental"))
    return b


def edit_edu(s):
    """-> (text, the blocks replaced)"""
    B = blocks(s)
    at = {typ(b): i for i, b in enumerate(B)}
    old = {}

    def block(oid, slot):
        for k in (oid, OLD.get(oid)):
            if RS.unit_type(k, slot) in at:
                return B[at[RS.unit_type(k, slot)]]
        return None
    orig = {(o, sl): block(o, sl) for o in ORDERS for sl in RS.SLOT_IDS}
    assert all(orig.values())
    like = lambda sl: orig[("montesa", sl)]
    keep, put_at = [], {}
    for o in ORDERS:
        mine = {RS.unit_type(k, sl) for k in (o, OLD.get(o)) if k for sl in RS.pool_slots(RS.BY_ID[o])}
        idx = [i for i, b in enumerate(B) if typ(b) in mine]
        old.update({typ(B[i]): B[i] for i in idx})
        tail = re.search(r"(?:[ \t]*(?:;[^\n]*)?\r?\n)*$", B[idx[-1]]).group(0)       # comment lines that belong to what follows
        new = [unit(RS.BY_ID[o], sl, orig[(o, sl)] if sl in RS.SLOT_IDS else orig[(o, CLONE[sl])], like)
               for sl in RS.pool_slots(RS.BY_ID[o])]
        new = [re.sub(r"(?:[ \t]*(?:;[^\n]*)?\r?\n)*$", "", b).rstrip() + "\n\n" for b in new]
        put_at[idx[0]] = "".join(new)[:-2] + tail
        keep += idx
    out = [put_at.get(i, "") if i in keep else b for i, b in enumerate(B)]
    s = "".join(out)
    names = [typ(b) for b in blocks(s)[1:]]
    assert len(names) == len(set(names)) == len(B) - 1 - len(keep) + sum(len(RS.pool_slots(RS.BY_ID[o])) for o in ORDERS)
    return s, old


# ---- texts and tags --------------------------------------------------------------------------------------------------
def edit_txt(t):
    keys = {UN.dictionary(k, sl) for o in ORDERS for k in (o, OLD.get(o)) if k for sl in RS.pool_slots(RS.BY_ID[o])}
    units = [dict(dic=UN.dictionary(o, sl), order=o, slot=sl, display=RS.display(RS.BY_ID[o], sl))
             for o in ORDERS for sl in RS.pool_slots(RS.BY_ID[o])]
    kept = UN._strip_text(t, keys)
    old = [l for l in t.splitlines() if l not in set(kept.splitlines())]
    return kept.rstrip("\r\n") + "\r\n" + "\r\n".join(UN.text_lines(units)) + "\r\n", old


ARMOUR = {1: "lamellar", 2: "halfplate", 3: "plate", 4: "advplate"}
SPECIAL = {"marines": ("halfplate", "full", "veteran", "soldier"), "vanguard": ("plate", "full", "elite", "noble"),
           "royalguard": ("plate", "advanced", "elite", "noble"), "tyr": ("plate", "full", "elite", "noble"),
           "silverhand": ("plate", "full", "elite", "noble"), "paladins": ("plate", "full", "elite", "noble")}


def looks(oid, slot):
    """[(armour, helmet)] per model"""
    if slot in SGT:
        return [("scaled", "half" if oid == "montesa" else "full")]
    if slot in SPECIAL:
        a, h = SPECIAL[slot][:2]
        return [(a, h), ("advplate", h)] if slot == "vanguard" else [(a, h)]
    return [(ARMOUR[k], "full") for k in RS.LEVELS[slot]]


def tags():
    out = {}
    for o in ORDERS:
        for sl in RS.pool_slots(RS.BY_ID[o]):
            level, social = ("professional", "soldier") if sl in SGT else SPECIAL[sl][2:] if sl in SPECIAL else ("veteran", "noble")
            e = dict(homeland="rural", kind="professional", level=level, nation="Knightly Orders", social=social, species="commonwealth")
            for i, (a, h) in enumerate(looks(o, sl)):
                k = f"@{i}" if i else ""
                e["armour" + k], e["helmet" + k] = a, h
            out[RS.unit_type(o, sl)] = dict(sorted(e.items()))
    return out


def as_was(p, d, indent):
    return dump(d, rd(p, "utf-8"), indent)


def dump(d, t, indent=1):
    """the JSON text in the line ends of the old text"""
    s = json.dumps(d, indent=indent, ensure_ascii=False)
    s += "\n" if t.endswith("\n") else ""
    return s.replace("\n", "\r\n") if "\r\n" in t else s


def edit_json(new_entries_, removed):
    """-> [(path, text)]: the viewer's prefilled tags and the readings per model (only our keys change)"""
    cfg = json.loads(rd(CONFIG, "utf-8"))
    mine = re.compile(r"ord_(?:%s)_" % "|".join(ORDERS + list(OLD.values())))
    for part in ("units", "unsure"):
        cfg[part] = {k: v for k, v in cfg[part].items() if not mine.match(k)}
    cfg["units"].update(tags())
    for part in ("units", "unsure"):
        cfg[part] = dict(sorted(cfg[part].items()))
    vis = json.loads(rd(VISUAL, "utf-8"))
    d = vis["models"] if "models" in vis else vis
    gone = {e["name"].lower() for e in removed}
    for k in [k for k in d if k.lower() in gone]:
        del d[k]
    for o in ORDERS:
        for sl in RS.pool_slots(RS.BY_ID[o]):
            for (_, m), (a, h) in zip(RS.BY_ID[o]["slots"][sl], looks(o, sl)):
                d[m.lower()] = {"armour": a, "helmet": h}
    return [(CONFIG, as_was(CONFIG, cfg, 1)), (VISUAL, as_was(VISUAL, vis, 0))]


def rename_stores():
    """the stat tools' own stores carry the old ids"""
    out = []
    for f in ("stat_generator/baseline.json", "stat_generator/written.json", "tier_rebalance/originals.json", "tier_rebalance/table.json"):
        s = t = rd(TOOLS / f, "utf-8")
        for new, old in OLD.items():
            t = t.replace(f'"ord_{old}_', f'"ord_{new}_')
        t = t.replace('"Livonian ', '"Tau ').replace('"Red Cross ', '"Eagle Watch ')
        if "baseline" in f:                             # three of the old units had no second weapon: Montesa's numbers
            d = json.loads(t)
            for k in ("eaglewatch_xbow", "eaglewatch_halb", "lazarus_halb"):
                like = d["edu"]["ord_montesa_" + k.split("_")[1]]
                d["edu"]["ord_" + k].update(sec_atk=like["sec_atk"], sec_chg=like["sec_chg"])
            t = dump(d, t)
        out += [(TOOLS / f, t)] if t != s else []
    return out


# ---- cards: renamed files as stand-ins, unit_cards/build_cards.py draws the real ones ------------------------------------
def cards():
    ui = DATA / "ui"
    moved = []
    for o in ORDERS:
        for sl in RS.pool_slots(RS.BY_ID[o]):
            src, dst = UN.dictionary(OLD.get(o, o), CLONE.get(sl, sl)), UN.dictionary(o, sl)
            for d, pat in (("units/commonwealth", "#%s.tga"), ("units/mercs", "#%s.tga"), ("unit_info/commonwealth", "%s_info.tga"),
                           ("unit_info/merc", "%s_info.tga")):
                a, b = ui / d / (pat % src), ui / d / (pat % dst)
                if a.exists() and not b.exists():
                    shutil.copy2(a, b)
        if o in OLD:
            for d in ("units/commonwealth", "units/mercs", "unit_info/commonwealth", "unit_info/merc"):
                moved += [p for p in (ui / d).glob(f"*Ord_{OLD[o]}_*")]
    return moved


def main():
    assert b"medieval2" not in (tl := subprocess.run(["tasklist"], capture_output=True).stdout.lower()) and b"m2ex" not in tl, "the game runs"
    general_mesh()
    new = new_entries()
    mdb, removed, dead = edit_mdb(rd(MDB), new)
    edu, old_units = edit_edu(rd(EDU))
    txt, old_text = edit_txt(rd(TXT, "utf-16"))
    mount = rd(DMOUNT)
    if "wo_teutonic_horse" not in mount:
        mount = mount.rstrip("\r\n \t") + "\r\n\r\n\r\n" + W.mount_blocks()
    js, stores = edit_json(new, removed), rename_stores()
    have = {e["name"].lower() for e in M.parse(mdb)[2]}
    for b in blocks(edu)[1:]:                                        # every model any unit names must exist
        for k in ("soldier", "armour_ug_models", "officer"):
            for m in re.findall(rf"(?m)^{k}[ \t]+([^;\r\n]*)", b):
                for x in m.split(",")[: 1 if k == "soldier" else None]:
                    assert x.strip().lower() in have, (typ(b), x)
    files = {f"{DIR}/{p.name}": p for p in STAGE.iterdir() if p.is_file() and p.suffix in (".mesh", ".texture")}
    files |= {f"{CUSTOM}/{p.name}": p for p in (STAGE / "montesa").iterdir()}
    own = {f.lower() for f in files}
    dead = [f for f in dead if (DATA / f).exists() and f not in own]
    for e in new:
        for f in files_of(e):
            assert f in own or (DATA / f).exists(), (e["name"], f)
    size = sum((DATA / f).stat().st_size for f in dead)
    strat = rd(DATA / "descr_model_strat.txt").lower()
    assert not [f for f in dead if Path(f).name in strat]
    print(f"{len(new)} models in, {len(removed)} out, {len(dead)} files ({size / 1e6:.0f} MB) go, {len(files)} files come, "
          f"{len(old_units)} unit blocks replaced, {len(old_text)} text lines out, {len(stores)} stores renamed")
    if "--apply" not in sys.argv:
        (STAGE / "preview_edu.txt").write_text("".join(b for b in blocks(edu) if re.match(r"ord_(%s)_" % "|".join(ORDERS), typ(b) or "")), "latin-1")
        return print("dry run, nothing written; unit blocks in", STAGE / "preview_edu.txt")
    if not BACKUP.exists():                                          # the first run only: later ones would save our own work
        BACKUP.mkdir()
        spans = rd(MDB)
        (BACKUP / "modeldb_entries.txt").write_text("".join(spans[slice(*e["span"])] for e in removed), "latin-1")
        (BACKUP / "unit_blocks.txt").write_text("".join(old_units.values()), "latin-1")
        (BACKUP / "texts.txt").write_text("\n".join(old_text), "utf-8")
        for p in (CONFIG, VISUAL, DMOUNT):
            shutil.copy2(p, BACKUP / p.name)
        with zipfile.ZipFile(BACKUP / "models_and_cards.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=3) as z:
            for f in dead + [f"{CUSTOM}/{p.name}" for p in (STAGE / "montesa").iterdir()]:
                if (DATA / f).exists():
                    z.write(DATA / f, f)
            for p in (DATA / "ui").glob("unit*/*/*Ord_*"):
                z.write(p, p.relative_to(DATA))
    for d, p in files.items():
        (DATA / d).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, DATA / d)
    wr(MDB, mdb), wr(EDU, edu), wr(TXT, txt, "utf-16"), wr(DMOUNT, mount)
    Path(str(TXT) + ".strings.bin").unlink(missing_ok=True)
    for p, t in js + stores:
        wr(p, t, "utf-8")
    for f in dead:
        (DATA / f).unlink()
    for p in cards():
        p.unlink()
    print("applied")


if __name__ == "__main__":
    main()
