"""Legion lines, install (docs/features/2026-12-02-legion-lines.md). Needs legion_assets.py's stage.
  * files: 81 meshes, 4 attachment sheets + normal, body textures -> data/unit_models/_Units/ss63_legion/
  * modeldb: 324 entries leg_<look>_<role>_<colour> (commonwealth/merc/slave rows)
  * EDU: 108 units "<Line> <Tier> Legion <Role>" (4 lines x 3 tiers x 9 roles), commonwealth, NOT recruitable
    (no EDB lines); armour looks = the tier's upgrade path; stats = the Commonwealth's own units of that role at the
    tier (lower quarter / median / top sixth); officers = the line's school officers
  * text names + descriptions; cards = the europe_ancient card of the role/tier in the line's colour
Dry run by default; --apply writes. Backup: SS6.3/_backup_legion_lines_2026-12-02 (+ created.txt)."""
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from adunaim_batch import FILES, rd, blocks, get, set_line, set_officers, officers, scale, D, SS, parse, emit  # noqa: E402
from ep_common import score  # noqa: E402
from regional_batch import stats as rstats  # noqa: E402
import legion_assets as A  # noqa: E402

BK = os.path.join(SS, "_backup_legion_lines_2026-12-02")
REL = A.REL
TIERS = {"Militia": ["watch", "aux", "triarii"], "Professional": ["hastati", "principes", "early"],
         "Elite": ["legion", "praet", "urban"]}
LEVELS = {"Militia": "0, 3, 6", "Professional": "2, 5, 8", "Elite": "4, 7, 10"}
QUANT = {"Militia": 0.25, "Professional": 0.5, "Elite": 0.85}
LINES = {"Romanus": "red", "Britonus": "green", "Polonus": "blue", "Burgensis": "grey"}
SCHOOL = {"Romanus": "school_romanus", "Britonus": "school_britonus", "Polonus": "school_polonus", "Burgensis": "school_burgher"}
ROLE_NAME = {"spear": "Spearmen", "halberd": "Halberdiers", "archer": "Archers", "xbow": "Crossbowmen", "inf": "Infantry",
             "gun": "Handgunners", "mskirm": "Mounted Skirmishers", "lcav": "Light Cavalry", "hcav": "Heavy Cavalry"}
TPL = {"spear": "Bohemian Light Spears", "halberd": "Polish Knight Halberdiers", "archer": "Hastati Bowmen",
       "xbow": "Scottish Crossbowmen", "inf": "Roman legion", "gun": "Triarii Handgunners",
       "mskirm": "Roman Medieval Praetorian Cavalry", "lcav": "Bohemian Light Horse", "hcav": "Polish Heavy Horse"}
POOL_ROLE = {"spear": "spear", "halberd": "halberd", "archer": "bow", "xbow": "xbow", "inf": "sword", "gun": "gun",
             "mskirm": "cav_missile", "lcav": "cav", "hcav": "cav"}
Q_SHIFT = {"lcav": -0.1, "hcav": 0.1}
MOUNT = {("Militia", "hcav"): "fast pony", ("Professional", "hcav"): "heavy horse", ("Elite", "hcav"): "armoured horse",
         ("Militia",): "fast pony", ("Professional",): "fast pony", ("Elite",): "heavy horse"}
DMG = {"spear": ("piercing", "spear"), "halberd": ("piercing", "axe"), "inf": None, "lcav": ("piercing", "spear"),
       "hcav": ("slashing", "sword")}
SEC = {"archer": ("slashing", "sword"), "xbow": ("slashing", "axe"), "inf": None, "gun": ("slashing", "axe"),
       "mskirm": ("piercing", "spear")}
NO_SEC = "0, 0, no, 0, 0, no, melee_simple, blunt, none, 0, 1"
CARD = {"spear": None, "halberd": None, "inf": None, "xbow": None, "gun": None, "archer": "roman_archers",
        "mskirm": "roman_auxilia_cavalry_velites", "lcav": "roman_equites", "hcav": "roman_legionary_cavalry"}
TIER_CARD = {"Militia": "roman_town_watch", "Professional": "roman_hastati", "Elite": "roman_legionary"}
DESC = {"spear": "short spears and the great legion shield", "halberd": "halberds, the legion shield slung on the back, able to close into a pike wall",
        "archer": "the bow and the gladius, the legion shield slung on the back", "xbow": "crossbows and axes, the legion shield slung on the back",
        "inf": "pila and the gladius behind the great legion shield", "gun": "arquebuses and axes, the legion shield slung on the back",
        "mskirm": "javelins and a stabbing spear on horseback", "lcav": "spears on light horses", "hcav": "swords on heavy horses"}
notes, created = [], []


def dic(line, tier, role):
    return f"legion_{line}_{tier}_{role}".lower()


def mname(look, role, colour):
    return f"leg_{look}_{role}_{colour}"


def main(apply):
    man = json.load(open(os.path.join(A.STAGE, "manifest.json")))
    assert len(man["meshes"]) == 81, len(man["meshes"])
    text = {k: rd(k) for k in ("edu", "mdb", "txt", "edb")}
    edu = text["edu"]
    B = blocks(edu)

    # ---- files ----
    files = []          # (rel under data, abs source)
    for k, fn in man["meshes"].items():
        files.append((f"{REL}/{fn}", os.path.join(A.STAGE, fn)))
    for k, fn in man["sheets"].items():
        files.append((f"{REL}/{fn}", os.path.join(A.STAGE, fn)))
    body_rel, normal_rel = {}, {}
    for key, b in man["bodies"].items():
        if "lib" in b:
            src = os.path.join(A.LIB, b["lib"])
            rel = f"{REL}/textures/{os.path.basename(b['lib'])}"
        else:
            src = os.path.join(A.STAGE, b["stage"])
            rel = f"{REL}/textures/{b['stage']}"
        body_rel[key] = rel
        if rel not in dict(files):
            files.append((rel, src))
        nrel = f"{REL}/textures/{os.path.basename(b['normal'])}"
        normal_rel[key] = nrel
        if nrel not in dict(files):
            files.append((nrel, A.libp(b["normal"])))

    # ---- modeldb ----
    count, _c, entries = parse(text["mdb"])
    E = {e["name"].lower(): e for e in entries}
    ref = E["roman_legionary_i"]
    sprite = ref["tex"][0][3]
    new_entries = []
    for key, mesh_fn in man["meshes"].items():
        look, role = key.split("|")
        for colour in A.COLOURS:
            n = mname(look, role, colour)
            assert n.lower() not in E, n
            body, nrm = body_rel[f"{look}|{colour}"], normal_rel[f"{look}|{colour}"]
            att = f"{REL}/{man['sheets'][colour]}"
            attn = f"{REL}/{man['sheets']['norm']}"
            facs = ("commonwealth", "merc", "slave")
            new_entries.append({"name": n, "flag": ref["flag"], "lods": [(f"{REL}/{mesh_fn}", 6400)],
                                "tex": [(f, body, nrm, sprite) for f in facs], "att": [(f, att, attn, 0) for f in facs],
                                "mounts": [dict(A.MOUNTS[role], pri=list(A.MOUNTS[role]["pri"]), sec=list(A.MOUNTS[role]["sec"]))],
                                "torch": ref["torch"]})
    body = text["mdb"]
    c2, (d0, d1), _ = parse(body)
    body = body[:d0] + str(c2 + len(new_entries)) + body[d1:]
    if not body.endswith("\r\n"):
        body += " \r\n"
    body += "".join(emit(x) for x in new_entries)
    c3, _, E3 = parse(body)
    assert c3 == count + len(new_entries) and len(E3) == len(entries) + len(new_entries)
    text["mdb"] = body
    notes.append(f"modeldb: +{len(new_entries)} entries")

    # ---- officers per line (a unit recruited through the school's lines) ----
    offs = {}
    for line, res in SCHOOL.items():
        units = re.findall(r'recruit_pool\s+"([^"]+)"[^\r\n]*hidden_resource ' + res + r"\b", text["edb"])
        for u in dict.fromkeys(units):
            if u in B and get(edu[B[u][0]:B[u][1]], "category") == "infantry" and officers(edu[B[u][0]:B[u][1]]):
                offs[line] = (u, officers(edu[B[u][0]:B[u][1]]))
                break
        assert line in offs, line
    notes.append("officers: " + "; ".join(f"{k} from {v[0]} {v[1]}" for k, v in offs.items()))

    # ---- stats pools: the Commonwealth's own units ----
    rows = [r for r in rstats.read_rows(edu) if r["cw"] and r["cat"] in ("infantry", "cavalry")
            and "general_unit" not in r["attrs"] and not r["dic"].lower().startswith("legion_")]
    pools = {}
    for r in rows:
        pools.setdefault(rstats.edu_role(r), []).append(r)

    def stat(role, tier, k, sec=False):
        pool = pools[POOL_ROLE[role]]
        q = min(0.95, max(0.05, QUANT[tier] + Q_SHIFT.get(role, 0)))
        vals = [x[k] for x in pool if (x[k] > 0 or k == "chg")]
        return rstats._q(vals, q)

    # ---- EDU ----
    add = []
    for line, colour in LINES.items():
        for tier, looks in TIERS.items():
            for role in A.ROLES:
                tpl = edu[B[TPL[role]][0]:B[TPL[role]][1]]
                t = f"{line} {tier} Legion {ROLE_NAME[role]}"
                d_ = dic(line, tier, role)
                models = [mname(lk, role, colour) for lk in looks]
                b = re.sub(r"(?m)^(type[ \t]+)[^\r\n]*", lambda x: x.group(1) + t, tpl, count=1)
                b = re.sub(r"(?m)^(dictionary[ \t]+)[^\r\n]*", lambda x: x.group(1) + d_ + "      ; legion lines 2026-12-02", b, count=1)
                men = [x.strip() for x in get(b, "soldier").split(",")]
                b = set_line(b, "soldier", ", ".join([models[0]] + men[1:]))
                b = set_officers(b, offs[line][1])
                if role in A.CAV:
                    mt = MOUNT.get((tier, role)) or MOUNT[(tier,)]
                    b = set_line(b, "mount", mt)
                b = set_line(b, "armour_ug_levels", LEVELS[tier])
                if re.search(r"(?m)^armour_ug_models[ \t]", b):
                    b = set_line(b, "armour_ug_models", ", ".join(models))
                b = set_line(b, "ownership", "commonwealth")
                at = [a.strip() for a in get(b, "attributes").split(",") if a.strip()]
                at = [a for a in at if a not in ("general_unit", "mercenary_unit")]
                if role == "halberd" and "pike" not in at:
                    at.append("pike")
                b = set_line(b, "attributes", ", ".join(at))
                # weapons + stats
                p = [x.strip() for x in get(b, "stat_pri").split(",")]
                if DMG.get(role):
                    p[7], p[8] = DMG[role]
                    if role == "hcav":
                        p[2:5] = ["no", "0", "0"]
                        p[5], p[6] = "melee", "melee_blade"
                p[0] = str(stat(role, tier, "atk"))
                p[1] = str(stat(role, tier, "chg"))
                b = set_line(b, "stat_pri", ", ".join(p))
                if role in SEC:
                    s_ = [x.strip() for x in get(b, "stat_sec").split(",")]
                    if s_[0] in ("0", "") or len(s_) < 11:
                        s_ = [x.strip() for x in "10, 2, no, 0, 0, melee, melee_blade, slashing, sword, 25, 1".split(",")]
                    if SEC[role]:
                        s_[7], s_[8] = SEC[role]
                    s_[0] = str(max(1, stat(role, tier, "sec") or round(int(p[0]) * 0.8)))
                    b = set_line(b, "stat_sec", ", ".join(s_))
                else:
                    b = set_line(b, "stat_sec", NO_SEC)
                    if re.search(r"(?m)^stat_sec_attr[ 	]", b):
                        b = set_line(b, "stat_sec_attr", "no")
                a = [x.strip() for x in get(b, "stat_pri_armour").split(",")]
                a[0], a[1] = str(stat(role, tier, "arm")), str(stat(role, tier, "dfn"))
                a[2] = "0" if role in A.BACK - A.SWAP_SHIELD else str(max(4, stat(role, tier, "shd")))   # archers/xbow/guns take it up
                b = set_line(b, "stat_pri_armour", ", ".join(a))
                m = [x.strip() for x in get(b, "stat_mental").split(",")]
                m[0] = str(stat(role, tier, "mor"))
                b = set_line(b, "stat_mental", ", ".join(m))
                old = rstats.read_rows(tpl)[0]
                f = (int(p[0]) + int(p[1]) + int(a[0]) + int(a[1]) + int(m[0])) / max(1, old["atk"] + old["chg"] + old["arm"] + old["dfn"] + old["mor"])
                b = set_line(b, "stat_cost", scale(get(b, "stat_cost"), [1, 2, 3, 4, 5, 7], f))
                assert t not in B
                add.append((t, d_, b, line, tier, role, colour))
    nl = "\r\n" if "\r\n" in edu else "\n"
    edu = edu.rstrip("\r\n") + nl + nl + (nl).join(x[2].rstrip("\r\n") + nl for x in add)
    text["edu"] = edu
    notes.append(f"EDU: +{len(add)} units")

    # ---- text ----
    t = text["txt"]
    tnl = "\r\n" if "\r\n" in t else "\n"
    lines_ = []
    for typ, d_, _b, line, tier, role, _c in add:
        assert not re.search(r"(?m)^\{" + re.escape(d_) + r"\}", t), d_
        desc = (f"{tier} legionaries of the {line} school, armed with {DESC[role]}. Raised on the old Roman pattern: "
                f"the {line} line's colours on the great shield, drilled cohorts, and upgrades that dress them as "
                f"{', '.join(TIERS[tier])} by turns. Not yet recruitable.")
        lines_ += ["{" + d_ + "}" + typ, "{" + d_ + "_descr}" + desc,
                   "{" + d_ + "_descr_short}" + f"{tier} {line} legionaries: {DESC[role].split(',')[0]}."]
    text["txt"] = t.rstrip("\r\n") + tnl + tnl.join(lines_) + tnl
    notes.append(f"text: {len(lines_)} lines")

    # ---- cards ----
    ui = os.path.join(A.LIB, "ui")
    for typ, d_, _b, line, tier, role, colour in add:
        src = CARD[role] or TIER_CARD[tier]
        fac = A.COLOURS[colour]
        for info_ in (False, True):
            sub = "unit_info" if info_ else "units"
            fn = f"{src}_info.tga" if info_ else f"#{src}.tga"
            cand = [os.path.join(ui, sub, f_, fn) for f_ in (fac, "france")]
            s = next((c for c in cand if os.path.exists(c)), None)
            dst = os.path.join(D, "ui", sub, "commonwealth", (f"{d_}_info.tga" if info_ else f"#{d_}.tga"))
            if s and not os.path.exists(dst):
                created.append((dst, s))
    notes.append(f"cards: {len(created)}")

    print("\n".join(notes))
    print(f"files: {len(files)}")
    open(os.path.join(A.STAGE, "edu_preview.txt"), "w", encoding="latin-1").write("".join(x[2] for x in add))
    if not apply:
        print("dry run - nothing written")
        return
    os.makedirs(BK, exist_ok=True)
    for k in ("edu", "mdb", "txt"):
        p, enc = FILES[k]
        if not os.path.exists(os.path.join(BK, os.path.basename(p))):
            shutil.copy2(p, os.path.join(BK, os.path.basename(p)))
    with open(os.path.join(BK, "created.txt"), "a", encoding="utf-8") as fh:
        for rel, src in files:
            dst = os.path.join(D, *rel.split("/"))
            assert not os.path.exists(dst), dst
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
            fh.write(dst + "\n")
        for dst, src in created:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
            fh.write(dst + "\n")
    for k in ("edu", "mdb", "txt"):
        p, enc = FILES[k]
        open(p + ".tmp", "wb").write(text[k].encode(enc))
        os.replace(p + ".tmp", p)
    print("written; backup in", BK)


if __name__ == "__main__":
    main("--apply" in sys.argv)
