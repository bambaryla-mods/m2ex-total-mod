"""Regional batch stats (user 2026-11-28: "absolutely CRAZY stats ... scale them back to gondor level", all regional units).
Every regional unit (dictionary Rg_* = this batch, Prot_* = the protectorates of 2026-11-23/26) had the Commonwealth
4-school average of its role + tier, and the CW template's shield. Now each slot gets Gondor's stat for its weapon at its
tier (gondor_pools, QUANT); the shield is 0 when the unit's source has none (the model carries no shield); nothing goes
above the other factions' best unit of its class. Stats are not saved: save-safe."""
import os, re, sys, json, shutil, statistics as S
HERE = os.path.dirname(os.path.abspath(__file__))
ST = os.path.abspath(os.path.join(HERE, ".."))
sys.path[:0] = [ST, os.path.join(ST, "unit_models")]
import protectorate_build as pb
from cw_tiers import TIERS
import medm_import as mi

REAL_SD = mi.SD
KEYS = ("atk", "chg", "sec", "arm", "dfn", "shd", "mor")
LINES = {"atk": ("stat_pri", 0), "chg": ("stat_pri", 1), "sec": ("stat_sec", 0), "arm": ("stat_pri_armour", 0),
         "dfn": ("stat_pri_armour", 1), "shd": ("stat_pri_armour", 2), "mor": ("stat_mental", 0)}
FALLBACK = {"halberd": ["sword", "spear"], "cav_missile": ["cav"], "xbow": ["bow"], "spear": ["sword"]}
GUN = re.compile(r"bullet|arquebus|gun|musket|rifle|pistol", re.I)
XBOW = re.compile(r"bolt|crossbow|arbalest|quarrel", re.I)
THROWN = re.compile(r"javelin|axe|throw|stone|sling", re.I)


def _num(v):
    v = v.strip()
    return int(v) if re.fullmatch(r"-?\d+", v) else 0


def read_rows(edu):
    t = "\n".join(l.split(";")[0].rstrip() for l in edu.replace("\r", "").split("\n"))
    out = []
    for b in re.split(r"(?m)^(?=type\s)", t):
        m = re.match(r"type\s+(.*\S)", b)
        if not m:
            continue
        f = {}
        for l in b.split("\n"):
            mm = re.match(r"(\w+)\s+(.*\S)", l)
            if mm:
                f.setdefault(mm.group(1), mm.group(2))
        own = [o.strip() for o in f.get("ownership", "").split(",") if o.strip()]
        pri = f.get("stat_pri", "0,0,no").split(",")
        arm = (f.get("stat_pri_armour", "0,0,0") + ",0,0").split(",")
        out.append(dict(type=m.group(1), dic=f.get("dictionary", "").split()[0] if f.get("dictionary") else "",
                        cat=f.get("category", "?"), cls=f.get("class", "?"), own=own, cw="commonwealth" in own,
                        proj=pri[2].strip().lower() if len(pri) > 2 else "no", attrs=f.get("attributes", ""),
                        atk=_num(pri[0]), chg=_num(pri[1]) if len(pri) > 1 else 0,
                        sec=_num(f.get("stat_sec", "0").split(",")[0]), arm=_num(arm[0]), dfn=_num(arm[1]), shd=_num(arm[2]),
                        mor=_num(f.get("stat_mental", "0").split(",")[0]),
                        soldier=f.get("soldier", "").split(",")[0].strip()))
    return out


def edu_role(r):
    """role of any unit from its EDU fields (Gondor's units do not follow our naming)"""
    if r["cat"] == "cavalry":
        return "cav" if r["proj"] in ("no", "") else "cav_missile"
    if r["proj"] not in ("no", "") and not THROWN.search(r["proj"]):
        return "gun" if GUN.search(r["proj"]) else ("xbow" if XBOW.search(r["proj"]) else "bow")
    if "pike" in r["attrs"] or r["cls"] == "spearmen":
        return "spear"
    return "halberd" if re.search(r"halberd|voulge|bill|poleaxe|glaive", r["type"], re.I) else "sword"


def name_role(t, r):
    """role of a regional unit from its name (labels from protectorate_build._role_and_label + the look-gate labels)"""
    if "Regiment of Foot" in t:
        return "spear" if "(Pike)" in t else "gun"
    if r["cat"] == "cavalry":
        return "cav_missile" if (" Mounted " in f" {t} " or r["proj"] not in ("no", "")) else "cav"
    for words, role in (("Handgunners Arquebusiers", "gun"), ("Crossbows", "xbow"), ("Archers", "bow"),
                        ("Pikes Spears", "spear"), ("Halberds Billmen Voulges", "halberd")):
        if any(w in t for w in words.split()):
            return role
    return "sword"


QUANT = {"militia": 0.25, "prof": 0.5, "elite": 0.85}
POOL_FALLBACK = {"halberd": ["sword", "spear"], "xbow": ["bow"], "cav_missile": ["cav"], "spear": ["sword"], "gun": ["bow"]}


def gondor_pools(rows):
    """role -> Gondor-led infantry/cavalry of that role (a role with < 3 units adds its fallback roles)"""
    gd = {}
    for r in rows:
        if r["own"][:1] == ["gondor"] and r["cat"] in ("infantry", "cavalry"):
            gd.setdefault(edu_role(r), []).append(r)
    out = {}
    for role in ("sword", "spear", "halberd", "bow", "xbow", "gun", "cav", "cav_missile"):
        pool = list(gd.get(role, []))
        for fb in POOL_FALLBACK.get(role, []):
            if len(pool) < 3:
                pool += gd.get(fb, [])
        out[role] = pool
    return out


def _q(vals, q):
    vals = sorted(vals)
    return vals[min(len(vals) - 1, int(round(q * (len(vals) - 1))))] if vals else 0


def tier_of(r, M):
    t = r["type"]
    if t in M.get("units", {}).get("tiers", {}):
        return M["units"]["tiers"][t]
    if " Light " in f" {t} ":
        return "militia"
    return "elite" if re.search(r" Heavy | Noble Court|\(Elite\)", f" {t} ") else "prof"


def class_tops(rows):
    top = {}
    for r in rows:
        if not r["cw"] and r["cat"] in ("infantry", "cavalry"):
            for k in KEYS:
                top[(r["cat"], r["cls"], k)] = max(top.get((r["cat"], r["cls"], k), 0), r[k])
    return top


def _medm_shields():
    """MEDM soldier model slug -> that unit's shield (the source of the 2026-11-23 protectorates)"""
    t = open(os.path.join(mi.MODS, "MEDM_1185", "data", "export_descr_unit.txt"), encoding="latin-1").read()
    out = {}
    for b in re.split(r"\r?\n(?=type\s)", t):
        s = re.search(r"(?m)^soldier\s+([^,\s]+)", b)
        a = re.search(r"(?m)^stat_pri_armour\s+([^\r\n;]*)", b)
        if s and a:
            out.setdefault(pb.slug(s.group(1)), _num((a.group(1) + ",0,0").split(",")[2]))
    return out


def source_shields(rows, root):
    """type -> the source unit's own shield value (None = unknown: keep a scaled shield)"""
    from regional_batch.apply import load_manifest
    from regional_batch import sources, units
    M = load_manifest(root)
    out = {}
    R = json.load(open(os.path.join(HERE, "rosters.json"), encoding="utf-8"))
    edu = open(os.path.join(root, "data", "export_descr_unit.txt"), encoding="latin-1", newline="").read()
    for u in units.plan(R, units.strip_tail(edu), set())["units"]:
        out[u["type"]] = sources.resolve(u["src"])["arm"][2]
    for sw in M.get("swaps", {}).get("list", []):
        out[sw["type"]] = sources.resolve(sw["src"])["arm"][2]
    med = _medm_shields()
    keys = sorted(med, key=len, reverse=True)
    for r in rows:
        if r["dic"].startswith("Prot_") and r["type"] not in out:
            m = next((k for k in keys if r["soldier"].lower().startswith(f"prot_{k}_")), None)
            out[r["type"]] = med[m] if m else None
    from regional_batch import shields                 # lancers given a HELD shield keep a (scaled) shield stat
    for t in shields.held_types(R):
        out[t] = None
    return out


def plan(edu, root=None):
    """each regional slot gets Gondor's stat for its weapon at its tier (militia = Gondor's lower quarter, professional
    = Gondor's median, elite = Gondor's top sixth), per stat; never above the other factions' best of its class"""
    from regional_batch.apply import load_manifest
    root = root or os.path.dirname(REAL_SD)
    M = load_manifest(root)
    rows = read_rows(edu)
    pools = gondor_pools(rows)
    top = class_tops(rows)
    shields = source_shields(rows, root)
    out = []
    for r in rows:
        if not r["dic"].startswith(("Rg_", "Prot_")):
            continue
        role, tier = name_role(r["type"], r), tier_of(r, M)
        pool, q = pools[role], QUANT[tier]
        new = {}
        for k in ("atk", "chg", "arm", "dfn", "mor"):
            new[k] = max(0 if k == "chg" else 1, _q([x[k] for x in pool], q))
        new["sec"] = _q([x["sec"] for x in pool if x["sec"] > 0], q) if r["sec"] > 0 else 0
        src_shield = shields.get(r["type"])
        new["shd"] = 0 if src_shield == 0 else _q([x["shd"] for x in pool if x["shd"] > 0], q)
        for k in KEYS:
            cap = top.get((r["cat"], r["cls"], k))
            if cap is not None:
                new[k] = min(new[k], cap)
        out.append({"type": r["type"], "role": role, "tier": tier, "old": {k: r[k] for k in KEYS}, "new": new,
                    "src_shield": src_shield})
    return out


def _span(edu, ty):
    m = re.search(r"(?m)^[ \t]*type[ \t]+%s[ \t]*\r?$" % re.escape(ty), edu)
    n = re.search(r"\r?\n(?=[ \t]*type[ \t])", edu[m.end():])
    return m.start(), (m.end() + n.start()) if n else len(edu)


def apply_text(edu, P, reverse=False):
    for p in P:
        s, e = _span(edu, p["type"])
        b = edu[s:e]
        vals = p["old"] if reverse else p["new"]
        for key in ("stat_pri", "stat_sec", "stat_pri_armour", "stat_mental"):
            idx = [(i, vals[k]) for k, (ln, i) in LINES.items() if ln == key]
            m = re.search(r"(?m)^[ \t]*%s[ \t]+[^\r\n]*" % key, b)
            b = b[:m.start()] + pb._set_nums(m.group(0), idx) + b[m.end():]
        edu = edu[:s] + b + edu[e:]
    return edu


def _path(root):
    return os.path.join(root, "data", "export_descr_unit.txt")


def original_edu(root):
    from regional_batch.apply import load_manifest
    edu = open(_path(root), encoding="latin-1", newline="").read()
    P = load_manifest(root).get("stats", {}).get("list", [])
    have = {r["type"] for r in read_rows(edu)}
    return apply_text(edu, [p for p in P if p["type"] in have], reverse=True) if P else edu


def apply(root, dry):
    from regional_batch.apply import load_manifest, save_manifest
    edu = original_edu(root)
    P = plan(edu, root if os.path.exists(os.path.join(root, "_session_tools")) else None)
    if dry:
        return f"stats for {len(P)} regional units; shield zeroed on {sum(1 for p in P if p['new']['shd'] == 0)}"
    if os.path.abspath(root) == os.path.abspath(os.path.dirname(REAL_SD)):
        bk = os.path.join(REAL_SD, "_backup_regional_batch_2026-11-28", "stats")
        os.makedirs(bk, exist_ok=True)
        if not os.path.exists(os.path.join(bk, "export_descr_unit.txt")):
            shutil.copy2(_path(root), bk)
    open(_path(root), "w", encoding="latin-1", newline="").write(apply_text(edu, P))
    M = load_manifest(root)
    M["stats"] = {"list": P}
    save_manifest(root, M)
    return f"stats for {len(P)} regional units written"


def remove(root):
    from regional_batch.apply import load_manifest, save_manifest
    M = load_manifest(root)
    if not M.get("stats"):
        return "nothing to remove"
    orig = original_edu(root)                            # read BEFORE opening for writing (that truncates)
    open(_path(root), "w", encoding="latin-1", newline="").write(orig)
    M.pop("stats")
    save_manifest(root, M)
    return "stats restored"
