"""Renaissance school build (design: renaissance_design.md, 2026-11-14). Imports the nation units from CRPFR /
MEDM_1185 / Tsardoms-3.0 and writes EDU, modeldb, text, cards, EDB lines and script/ss63/renaissance_data.nut.
usage: python renaissance_build.py [--dry]
Undo: copy everything in data/_backup_renaissance_2026-11-14 back (paths mirror the mod dir) and delete the copied
files listed in copied_files.txt there.

Rules (user + design):
- model: the source mod's FIRST modeldb definition; texture rows for commonwealth, europa, merc, slave (source row of
  the unit's own source faction); attachments likewise; missing skeletons -> renaissance_units.SKEL_MAP
- EDU: source block, comments/era/card dirs/accent/officers stripped, voice + banners from the paired European unit,
  every stat = max(source, pair) for matching weapon kinds, squad size + price from the pair, +3 armour per upgrade
  (4 tiers), ownership commonwealth+europa+slave (non-European nations: commonwealth+slave)
- EDB: commonwealth lines = the pair's full school_native lines with `hidden_resource school_renaissance and
  event_counter SS63_REN_<NATION> 1`; europa lines = the pair's europa lines. Inserted BEFORE each level's
  school_boons block (its last n recruit lines, school_boon_data.nut), so that check still holds.
"""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "unit_models"))
from modeldb import parse, emit, Reader
from renaissance_units import NATIONS, SRC, SKEL_MAP

DRY = "--dry" in sys.argv
SS = os.path.dirname(HERE); MODS = os.path.join(os.path.dirname(os.path.dirname(SS)), "UnitLibrary")
SD = os.path.join(SS, "data"); P = lambda *a: os.path.join(SD, *a)
BK = P("_backup_renaissance_2026-11-14")
MODELDB, EDU, EDB, TXT = P("unit_models", "battle_models.modeldb"), P("export_descr_unit.txt"), \
    P("export_descr_buildings.txt"), P("text", "export_units.txt")
DATA_NUT = os.path.join(SS, "script", "ss63", "renaissance_data.nut")
FACS = ("commonwealth", "europa", "merc", "slave")
CARD_DIRS = {"units": ("commonwealth", "europa", "mercs", "slave"), "unit_info": ("commonwealth", "europa", "merc", "slave")}
RES = "school_renaissance"

rd = lambda p, enc="latin-1": open(p, encoding=enc, errors="replace", newline="").read()
writes = {}
def wr(p, s, enc="latin-1"):
    writes[p] = (s, enc)

MOUNT_MAP = {
    "mailed horse": "mailed horse2", "order mailed horse2": "mailed horse2",
    "heavy horse lancer": "heavy horse", "heavy horse charger": "heavy horse", "heavy horse brawler": "heavy horse",
    "french heavy horse": "heavy horse",
    "european armoured horse charger": "barded horse", "gothic armoured horse": "barded horse",
    "sforza barded horse": "barded horse", "barded horse catalon": "barded horse",
    "medium horse lancer and ha": "simple horse", "medium horse charger": "simple horse",
    "pony": "fast pony",
    "bc scale horse": "eastern armoured horse", "heavy horse marka": "eastern armoured horse",
    "late eastern armoured horse brawler": "eastern armoured horse", "bc full cat": "eastern armoured horse",
}


def ascii_name(s):
    tr = {"ä": "a", "ç": "c", "é": "e", "ö": "o", "ü": "u", "ß": "ss", "’": "'"}
    return "".join(tr.get(c, c) for c in s)


# ---------------- SS6.3 state ----------------
def names(path, kw):
    out = set()
    for l in rd(path).replace("\r", "").split("\n"):
        l = l.split(";")[0]
        if re.match(kw + r"\s", l) and len(l.split(None, 1)) == 2:
            out.add(l.split(None, 1)[1].strip())
    return out
ss_mounts = names(P("descr_mount.txt"), "type")
ss_proj = names(P("descr_projectile.txt"), "projectile")
ss_skel = rd(P("animations", "skeletons.idx")).lower()


def map_projectile(p):
    if p in ss_proj or p == "no":
        return p
    q = p.lower()
    tier = "elite" if re.search(r"elite|exceptional|superior", q) else "quality"
    if "bullet" in q:
        if "hand_gun" in q: return "hand_gun_bullet"
        if "early" in q: return "early_arquebus_bullet"
        if "musket" in q: return f"{tier}_musket_bullet"
        if "pistol" in q: return "quality_pistol_bullet"
        if "mounted" in q: return "mounted_arquebus_bullet"
        return f"{tier}_arquebus_bullet"
    if "bolt" in q:
        if "steel" in q: return f"{tier}_steel_crossbow_bolt"
        if "heavy" in q: return f"{tier}_heavy_crossbow_bolt"
        if "light" in q or "mounted" in q: return "quality_cav_light_crossbow_bolt"
        return f"{tier}_crossbow_bolt"
    if "javelin" in q:
        return f"{tier}_cav_javelin" if ("mounted" in q or "cav" in q) else f"{tier}_javelin"
    if "arrow" in q:
        cav = "mounted" in q or "cav" in q
        if "longbow" in q or "bodkin" in q: return f"{tier}_bodkin_arrow" if not cav else f"{tier}_cav_bodkin_arrow"
        if "composite" in q: return f"{tier}_cav_composite_arrow" if cav else f"{tier}_composite_arrow"
        return f"{tier}_cav_arrow" if cav else f"{tier}_arrow"
    if "axe" in q: return "quality_thrown_axe"
    if "grenade" in q or "bomb" in q: return "nahptha_bomb"
    raise SystemExit("unmapped projectile " + p)


# ---------------- source data ----------------
def edu_blocks(text):
    text = text.replace("\r", "")
    out = {}
    for b in re.split(r"(?m)^(?=type\s)", text):
        if b.startswith("type"):
            out[b.split("\n", 1)[0].split(None, 1)[1].split(";")[0].strip()] = b
    return out


def text_table(mod):
    t = rd(os.path.join(MODS, mod, "data", "text", "export_units.txt"), "utf-16")
    return {m.group(1): m.group(2) for m in re.finditer(r"\{([^}]+)\}([^{]*)", t)}


class Src:
    def __init__(self, tag):
        self.mod = SRC[tag]; self.dd = os.path.join(MODS, self.mod, "data")
        self.edu = edu_blocks(rd(os.path.join(self.dd, "export_descr_unit.txt")))
        self.txt = text_table(self.mod)
        self.mt = rd(os.path.join(self.dd, "unit_models", "battle_models.modeldb"))
        self.first = {}
        for m in re.finditer(r"(?<!\S)(\d+) ([A-Za-z0-9_\-]+) ?\r?\n", self.mt):
            if len(m.group(2)) == int(m.group(1)) and m.group(2).lower() not in self.first:
                self.first[m.group(2).lower()] = m.start(1)

    def model(self, name):
        pos = self.first.get(name.lower())
        if pos is None:
            return None
        r = Reader(self.mt); r.p = pos
        e = {"name": r.str(), "flag": r.tok()}; n = r.int()
        e["lods"] = [(r.str(), r.int()) for _ in range(n)]
        n = r.int(); e["tex"] = [(r.str(), r.str(), r.str(), r.str()) for _ in range(n)]
        n = r.int(); e["att"] = [(r.str(), r.str(), r.str(), r.int()) for _ in range(n)]
        n = r.int(); e["mounts"] = []
        for _ in range(n):
            q = {"type": r.str(), "pskel": r.str(), "sskel": r.str()}
            q["pri"] = [r.str() for _ in range(r.int())]; q["sec"] = [r.str() for _ in range(r.int())]
            e["mounts"].append(q)
        e["torch"] = [r.tok() for _ in range(7)]
        return e
srcs = {t: Src(t) for t in SRC}

resolved = {(r["nation"], r["disp"]): r for r in json.load(open(os.path.join(HERE, "renaissance_resolve.json"), encoding="utf-8"))}


# ---------------- EDU helpers ----------------
def field(blk, key):
    m = re.search(r"(?m)^%s\s+([^\n]*)" % re.escape(key), blk)
    return m.group(1).split(";")[0].strip() if m else None


def setf(blk, key, value, after=None):
    pat = re.compile(r"(?m)^%s\b[^\n]*" % re.escape(key))
    if pat.search(blk):
        return pat.sub(lambda _: f"{key:<17}{value}", blk, count=1)
    assert after, key
    m = re.search(r"(?m)^%s\b[^\n]*\n" % re.escape(after), blk)
    return blk[:m.end()] + f"{key:<17}{value}\n" + blk[m.end():]


def nums(s):
    return [x.strip() for x in s.split(",")]


def kind(stat):
    v = nums(stat)
    return "missile" if len(v) > 5 and v[5] in ("missile", "thrown", "siege_missile") else "melee"


ss_edu_text = rd(EDU)
ss_blocks = edu_blocks(ss_edu_text)


PAIR_OVERRIDE = {"White Company Men-at-Arms": "European Men-at-Arms", "Croatian Cuirassiers": "European Mailed Knights"}


def pair_for(blk, disp):
    if disp in PAIR_OVERRIDE:
        return PAIR_OVERRIDE[disp]
    cat, cls = field(blk, "category"), field(blk, "class")
    pri = nums(field(blk, "stat_pri")); attrs = field(blk, "attributes") or ""
    pri_attr = field(blk, "stat_pri_attr") or ""
    proj = pri[2].lower() if len(pri) > 2 else "no"
    n = disp.lower()
    if cat == "cavalry":
        if kind(field(blk, "stat_pri")) == "missile" or cls == "missile":
            if "bullet" in proj: return "European Pistoliers" if "pistol" in proj else "European Mounted Arquebusiers"
            if "bolt" in proj: return "European Mounted Crossbowmen"
            if "javelin" in proj: return "European Mounted Sergeants"
            return "European Horse Archers"
        if cls == "heavy":
            return "European Feudal Knights" if re.search(r"knight|guard|gendarm|templar|hospital|bolyar|boier|vlastel|cuirass|sipahi|khassak|monaspa|nakharar|noble|banner|bajor|vityaz|swan", n) \
                else "European Mailed Knights"
        return "European Mounted Sergeants"
    if kind(field(blk, "stat_pri")) == "missile" or cls == "missile":
        if "bullet" in proj: return "European Arquebusiers"
        if "bolt" in proj: return "European Pavise Crossbowmen" if "pavise" in n or "pavise" in attrs else "European Crossbowmen"
        if "longbow" in proj or "longbow" in n or "bodkin" in proj: return "European Longbowmen"
        if "javelin" in proj or "grenad" in n or "bomb" in proj or "axe" in proj: return "European Skirmishers"
        return "European Archers"
    if cls == "spearmen":
        return "European Pikemen" if ("long_pike" in pri_attr or "pike" in n) else "European Spearmen"
    if re.search(r"halberd|bill|voulg|ronc|berdich|atgeir|poleax|oklopnic", n): return "European Halberdiers"
    if re.search(r"zwei|doppel|two.handed|longsword", n): return "European Two-Handed Swordsmen"
    if re.search(r"axe", n): return "European Axemen"
    if re.search(r"knight|guard|asbed|hospital|templar", n): return "European Foot Knights"
    if cls == "light": return "European Sword Militia"
    return "European Men-at-Arms"


def strip_block(blk):
    out = []
    for l in blk.split("\n"):
        l = l.split(";")[0].rstrip()
        if not l.strip():
            continue
        k = l.split()[0]
        if k in ("era", "card_pic_dir", "info_pic_dir", "accent", "officer", "banner", "voice_type", "recruit_priority_offset"):
            continue
        out.append(l)
    return "\n".join(out) + "\n"


def maxed(src_stat, pair_stat, idx=(0, 1)):
    s, p = nums(src_stat), nums(pair_stat)
    for i in idx:
        try:
            s[i] = str(max(int(s[i]), int(p[i])))
        except (ValueError, IndexError):
            pass
    return ", ".join(s)


def soldiers_count(pblk):
    s = field(pblk, "soldier") or field(pblk, "soldiers")
    return int(nums(s)[1] if field(pblk, "soldier") else nums(s)[0])


# ---------------- build ----------------
mdb = rd(MODELDB)
count, (c0, c1), E = parse(mdb)
have_models = {e["name"].lower() for e in E}
units_out, edu_add, txt_add, new_models, files, cards, report, problems = [], [], [], [], {}, [], [], []
used_types = set(ss_blocks)


def remap(src, rel_path):
    if not rel_path:
        return rel_path
    rel = rel_path.replace("\\", "/")
    if not os.path.exists(os.path.join(src.dd, rel)):
        return rel                                   # served by the base game's packs
    if rel.lower().startswith("unit_sprites/"):
        dst = "unit_sprites/ren_" + src.mod.lower() + "/" + rel.split("/", 1)[1]
    else:
        dst = f"unit_models/_Units/ren_{src.mod.lower()}/" + rel.split("/", 1)[1]
    files[(src.mod, rel)] = dst
    return dst


def import_model(src, name, src_factions):
    new = f"ren_{src.mod[:4].lower()}_{name.lower()}"
    if new in have_models or any(m["name"] == new for m in new_models):
        return new
    e = src.model(name)
    if e is None:
        return None
    tex = next((t for f in src_factions for t in e["tex"] if t[0] == f), e["tex"][0])
    att = next((a for f in src_factions for a in e["att"] if a[0] == f), e["att"][0] if e["att"] else None)
    mounts = []
    for q in e["mounts"]:
        q = dict(q)
        for k in ("pskel", "sskel"):
            if q[k] and q[k].lower() not in ss_skel:
                q[k] = SKEL_MAP[q[k]]
                assert q[k].lower() in ss_skel, q[k]
        mounts.append(q)
    new_models.append({"name": new, "flag": e["flag"] if re.fullmatch(r"\d+", e["flag"]) else "1",
                       "lods": [(remap(src, p), d) for p, d in e["lods"]],
                       "tex": [(f, remap(src, tex[1]), remap(src, tex[2]), remap(src, tex[3])) for f in FACS],
                       "att": [(f, remap(src, att[1]), remap(src, att[2]), att[3]) for f in FACS] if att else [],
                       "mounts": mounts, "torch": e["torch"]})
    return new


def find_card(dict_name, disp, sub, pat):
    for tag in ("C", "M", "T"):
        s = srcs[tag]
        keys = [dict_name] + [k for k, v in s.txt.items() if v.strip().lower() == disp.lower() and not k.endswith("descr") and not k.endswith("short")]
        base = os.path.join(s.dd, "ui", sub)
        if not os.path.isdir(base):
            continue
        for k in keys:
            for fac in sorted(os.listdir(base)):
                fp = os.path.join(base, fac, pat % k)
                if os.path.exists(fp):
                    return fp
    return None


for nid, label, realms, european, ulist in NATIONS:
    for disp, tag in ulist:
        r = resolved[(nid, disp)]
        src = srcs[tag]
        blk = strip_block(src.edu[r["type"]])
        pname = pair_for(src.edu[r["type"]], disp)
        pblk = ss_blocks[pname]
        tname = ascii_name(disp)
        if tname in used_types:
            tname = "Ren " + tname
        assert tname not in used_types, tname
        used_types.add(tname)
        dic = "ren_" + r["dict"]
        own = [x.strip() for x in field(src.edu[r["type"]], "ownership").split(",")]
        # models
        lv = [int(x) for x in nums(field(blk, "armour_ug_levels"))]
        ms = [x for x in nums(field(blk, "armour_ug_models"))]
        new_ms = []
        for mname in ms:
            nm = import_model(src, mname, own)
            if nm is None:
                problems.append(f"{disp}: model {mname} missing, dropped")
                continue
            new_ms.append(nm)
        assert new_ms, disp
        NL = [lv[0] + 3 * i for i in range(4)]
        NM = (new_ms + [new_ms[-1]] * 4)[:4]
        sol = nums(field(blk, "soldier"))
        sol[0] = NM[0]; sol[1] = str(soldiers_count(pblk))
        blk = setf(blk, "soldier", ", ".join(sol))
        blk = setf(blk, "armour_ug_levels", ", ".join(map(str, NL)))
        blk = setf(blk, "armour_ug_models", ", ".join(NM))
        blk = setf(blk, "type", tname)
        blk = setf(blk, "dictionary", dic)
        # voice + banners + priority from the pair
        head = []
        for k in ("voice_type",):
            v = field(pblk, k)
            if v: head.append(f"{k:<17}{v}")
        head += [l for l in pblk.replace("\r", "").split("\n") if l.startswith("banner")]
        m = re.search(r"(?m)^class[^\n]*\n", blk)
        blk = blk[:m.end()] + "\n".join(head) + "\n" + blk[m.end():]
        # mount
        mt = field(blk, "mount")
        if mt:
            mt2 = mt if mt in ss_mounts else MOUNT_MAP[mt]
            assert mt2 in ss_mounts, mt2
            blk = setf(blk, "mount", mt2)
        # attributes
        at = [a.strip() for a in (field(blk, "attributes") or "").split(",") if a.strip()]
        at = [a for a in at if a not in ("mercenary_unit", "general_unit", "general_unit_upgrade", "legionary_name", "no_custom", "is_peasant")]
        blk = setf(blk, "attributes", ", ".join(at))
        # stats: max(source, pair) per matching weapon kind
        pk = {kind(field(pblk, k)): field(pblk, k) for k in ("stat_sec", "stat_pri") if field(pblk, k)}
        for k in ("stat_pri", "stat_sec", "stat_ter"):
            v = field(blk, k)
            if not v:
                continue
            vv = nums(v)
            if len(vv) > 2 and vv[2] != "no":
                vv[2] = map_projectile(vv[2]); v = ", ".join(vv)
            if vv[0] not in ("0",) and kind(v) in pk:
                v = maxed(v, pk[kind(v)])
            blk = setf(blk, k, v)
        blk = setf(blk, "stat_pri_armour", maxed(field(blk, "stat_pri_armour"), field(pblk, "stat_pri_armour"), (0, 1, 2)))
        blk = setf(blk, "stat_health", maxed(field(blk, "stat_health"), field(pblk, "stat_health"), (0,)))
        sm = nums(field(blk, "stat_mental")); pm = nums(field(pblk, "stat_mental"))
        sm[0] = str(max(int(sm[0]), int(pm[0]))); blk = setf(blk, "stat_mental", ", ".join(sm))
        blk = setf(blk, "stat_cost", field(pblk, "stat_cost"))
        blk = setf(blk, "ownership", "commonwealth, europa, slave" if european else "commonwealth, slave")
        rpo = field(pblk, "recruit_priority_offset")
        if rpo:
            blk = blk.rstrip("\n") + f"\nrecruit_priority_offset    {rpo}\n"
        edu_add.append(blk)
        # text
        for suf in ("", "_descr", "_descr_short"):
            v = src.txt.get(r["dict"] + suf)
            if v is None and suf:
                v = src.txt.get(r["dict"] + "_descr" if suf == "_descr_short" else r["dict"])
            v = (v or disp).strip("\r\n")
            if not suf:
                v = disp
            txt_add.append(f"{{{dic}{suf}}}{v}")
        # cards
        for sub, pat in (("units", "#%s.tga"), ("unit_info", "%s_info.tga")):
            fp = find_card(r["dict"], disp, sub, pat)
            if not fp:
                fp = os.path.join(SD, "ui", sub, "europa", pat % ss_blocks[pname].split("\n")[1].split()[1])
                problems.append(f"{disp}: no {sub} card, using {pname}'s")
            for fac in CARD_DIRS[sub]:
                cards.append((fp, P("ui", sub, fac, pat % dic)))
        units_out.append({"nation": nid, "unit": tname, "pair": pname, "src": tag})
        report.append(f"| {label} | {tname} | {SRC[tag]} {r['type']} | {pname} | {sol[1]} men | {field(blk,'stat_pri')} | {field(blk,'stat_pri_armour')} |")

# ---------------- modeldb ----------------
body = mdb[:c0] + str(count + len(new_models)) + mdb[c1:]
if not body.endswith("\r\n"):
    body += " \r\n"
body += "".join(emit(e) for e in new_models)
c2, _, E2 = parse(body)
assert c2 == count + len(new_models) and len(E2) + 1 == c2
wr(MODELDB, body)

# ---------------- EDU / text ----------------
nl = "\r\n" if "\r\n" in ss_edu_text else "\n"
wr(EDU, ss_edu_text.rstrip("\r\n") + nl + nl + (nl + nl).join(b.rstrip("\n").replace("\n", nl) for b in edu_add) + nl)
u = rd(TXT, "utf-16")
unl = "\r\n" if "\r\n" in u else "\n"
wr(TXT, u.rstrip("\r\n") + unl + unl.join(txt_add) + unl, "utf-16")

# ---------------- EDB ----------------
bd = rd(os.path.join(SS, "script", "ss63", "school_boon_data.nut"), "utf-8")
boon_n = {}
for m in re.finditer(r'\{ chain = "([^"]+)", level = (\d+), name = "([^"]+)", units = \[(.*?)\] \}\s*$', bd, re.M):
    boon_n[(m.group(1), m.group(3))] = len(re.findall(r'\["', m.group(4)))

edb = rd(EDB)
lines = edb.split("\n")
# locate capability blocks: building, level name, [recruit line indices]
caps, bname, lname, cur = [], None, None, None
for i, l in enumerate(lines):
    m = re.match(r"^building\s+(\S+)", l)
    if m:
        bname = m.group(1); continue
    m = re.match(r"^\s+(\w+)\s+(?:city|castle)\b", l)
    if m and bname and not l.strip().startswith(("recruit", "requires")):
        lname = m.group(1); continue
    if re.match(r"^\s*capability\s*$", l):
        cur = {"b": bname, "l": lname, "rec": [], "start": i}; caps.append(cur); continue
    if cur is not None and re.match(r'^\s*recruit_pool\s+"', l):
        cur["rec"].append(i)

by_unit = {}
for c in caps:
    for i in c["rec"]:
        m = re.match(r'^(\s*recruit_pool\s+)"([^"]+)"(.*)$', lines[i].rstrip("\r"))
        by_unit.setdefault(m.group(2), []).append((c, i, m.group(1), m.group(3)))

insert = {}   # line index -> [new lines]  (inserted BEFORE that index)
n_cw = n_eu = 0
nat_of = {}
for nid, label, realms, european, ulist in NATIONS:
    for disp, tag in ulist:
        nat_of[ascii_name(disp) if ascii_name(disp) in [x["unit"] for x in units_out] else "Ren " + ascii_name(disp)] = (nid, european)
for uo in units_out:
    nid, european = nat_of[uo["unit"]]
    ctr = "SS63_REN_" + nid.upper()
    for c, i, pre, rest in by_unit.get(uo["pair"], []):
        cr = None
        if "commonwealth" in rest and re.search(r"(?<!not )hidden_resource school_native\b", rest) and "SS63_NATIVE" not in rest:
            cr = rest.replace("hidden_resource school_native", f"hidden_resource {RES} and event_counter {ctr} 1")
            n_cw += 1
        elif european and re.search(r"factions \{ europa, \}", rest):
            cr = rest; n_eu += 1
        if cr is None:
            continue
        n = boon_n.get((c["b"], c["l"]), 0)
        recs = c["rec"]
        at = recs[len(recs) - n] if n else recs[-1] + 1
        if n == 0 and recs[-1] + 1 in insert and at != recs[-1] + 1:
            pass
        insert.setdefault(at, []).append(f'{pre}"{uo["unit"]}"{cr}')
out = []
for i, l in enumerate(lines):
    for nl_ in insert.get(i, []):
        out.append(nl_ + ("\r" if l.endswith("\r") else ""))
    out.append(l)
edb2 = "\n".join(out)
# hidden resource
m = re.search(r"(?m)^hidden_resources[^\r\n]*", edb2)
assert RES not in m.group(0)
assert len(m.group(0).split()) - 1 == 63, len(m.group(0).split()) - 1
edb2 = edb2[:m.end()] + " " + RES + edb2[m.end():]
wr(EDB, edb2)

# boon consistency check on the new EDB
lines2 = edb2.split("\n"); bname = lname = None; cur = None; caps2 = []
for i, l in enumerate(lines2):
    mm = re.match(r"^building\s+(\S+)", l)
    if mm: bname = mm.group(1); continue
    mm = re.match(r"^\s+(\w+)\s+(?:city|castle)\b", l)
    if mm and bname and not l.strip().startswith(("recruit", "requires")): lname = mm.group(1); continue
    if re.match(r"^\s*capability\s*$", l): cur = {"b": bname, "l": lname, "rec": []}; caps2.append(cur); continue
    if cur is not None and re.match(r'^\s*recruit_pool\s+"', l): cur["rec"].append(re.match(r'^\s*recruit_pool\s+"([^"]+)"', l).group(1))
bad = 0
for m in re.finditer(r'\{ chain = "([^"]+)", level = (\d+), name = "([^"]+)", units = \[(.*?)\] \}\s*$', bd, re.M):
    want = re.findall(r'\["([^"]+)"', m.group(4))
    c = next(c for c in caps2 if c["b"] == m.group(1) and c["l"] == m.group(3))
    if c["rec"][len(c["rec"]) - len(want):] != want:
        bad += 1; print("BOON MISMATCH", m.group(1), m.group(3))
print(f"boon check: {'ok' if not bad else bad} ; EDB lines +{n_cw} commonwealth, +{n_eu} europa")

# ---------------- renaissance_data.nut ----------------
q = lambda s: '"' + s.replace('"', '\\"') + '"'
o = ["// GENERATED by _session_tools/renaissance_build.py. Do not edit by hand.",
     "// nations: id, label, counter, realms (realm_data region names), units (EDU types).",
     "return {", "  nations = ["]
for nid, label, realms, european, ulist in NATIONS:
    us = [x["unit"] for x in units_out if x["nation"] == nid]
    o.append(f'    {{ id = {q(nid)}, label = {q(label)}, counter = {q("SS63_REN_" + nid.upper())}, european = {"true" if european else "false"}, '
             f'realms = [{", ".join(map(q, realms))}], units = [{", ".join(map(q, us))}] }}')
o += ["  ]", "}", ""]
wr(DATA_NUT, "\n".join(o), "utf-8")

with open(os.path.join(HERE, "renaissance_pairs.md"), "w", encoding="utf-8") as f:
    f.write("| nation | unit | source | paired European unit | men | stat_pri | armour |\n|---|---|---|---|---|---|---|\n" + "\n".join(report) + "\n")
print(f"units {len(units_out)}, models +{len(new_models)}, files {len(files)}, cards {len(cards)}")
for p in problems:
    print("  NOTE", p)
if DRY:
    print("DRY RUN"); sys.exit()

os.makedirs(BK, exist_ok=True)
for p in list(writes) + [c[1] for c in cards]:
    if os.path.exists(p):
        dst = os.path.join(BK, os.path.relpath(p, SS))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if not os.path.exists(dst):
            shutil.copy2(p, dst)
for p, (s, enc) in writes.items():
    open(p, "w", encoding=enc, newline="").write(s)
copied = []
for (mod, s), d in files.items():
    sp, dp = os.path.join(MODS, mod, "data", s), P(d)
    os.makedirs(os.path.dirname(dp), exist_ok=True); shutil.copy2(sp, dp); copied.append(d)
    if s.lower().endswith(".spr"):
        for i in range(10):
            tx = f"{sp[:-4]}_{i:03d}.texture"
            if os.path.exists(tx):
                dd = os.path.join(os.path.dirname(dp), os.path.basename(tx)); shutil.copy2(tx, dd); copied.append(os.path.relpath(dd, SD))
for s, d in cards:
    os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy2(s, d); copied.append(os.path.relpath(d, SD))
open(os.path.join(BK, "copied_files.txt"), "w").write("\n".join(copied))
print("installed; files", len(copied), "; backup in", BK)
