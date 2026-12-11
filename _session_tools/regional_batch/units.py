"""Regional batch Task 3: EDU blocks, text and cards for the new nations' slots + the 1648 Regiment of Foot pairs.
Generalises the per-slot body of protectorate_build.plan(): the block is the same-role/tier Commonwealth template's,
with our model, name, dictionary, officers, ownership and the CW-average stats (ep_common.cw_average)."""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, os.path.join(HERE, "..", "unit_models"))
import protectorate_build as pb
import medm_import as mi
from modeldb import parse
from regional_batch import rules, sources
from regional_batch.models import model_name
from regional_batch.mounts import mount_for

MARK = "; ===== Regional batch units (regional_batch, 2026-11-28) ====="
TIER = {"Militia": "militia", "Professional": "prof", "Elite": "elite"}
TIER_WORD = {"militia": "militia", "prof": "professional", "elite": "elite"}
REAL_SD = mi.SD


def _nl(t):
    return "\r\n" if "\r\n" in t else "\n"


END_MARK = "; ===== end of regional batch units ====="


def strip_tail(edu):
    """The EDU without our block (exact inverse of apply's append). Only OUR block goes: other tools append after it
    (cross-note 2026-11-29: knightly orders). Ends at our END_MARK, or - blocks written before it existed - at the
    next '; =====' block header, else at the end of the file."""
    nl = _nl(edu)
    m = re.search(r"(?m)^" + re.escape(MARK), edu)
    if not m:
        return edu
    i = m.start()
    # our tail added two line breaks before MARK; another tool's strip may have left only one (final review
    # 2026-11-29: orders_build.units.strip keeps a single NL before what follows it) -> take up to two
    for _ in range(2):
        if i >= len(nl) and edu[i - len(nl):i] == nl:
            i -= len(nl)
    j = edu.find(END_MARK, m.start())
    if j >= 0:
        k = edu.find(nl, j)
        k = len(edu) if k < 0 else k + len(nl)
        return edu[:i] + edu[k:]
    k = edu.find(nl + nl + "; =====", m.end())
    return edu[:i] + (edu[k:] if k >= 0 else "")


def officers(nid, have_models):
    have = {m.lower() for m in have_models}
    if rules.BY_ID[nid]["kind"] == "new":
        flag = f"flag_knightfit_{nid}_user"
        return ([flag] if flag.lower() in have else []) + ["banner_europa", "bearer_knight_s_poland"]
    return [f"flag_knightfit_{pb.FLAG_KEY[nid]}", "banner_europa", "bearer_knight_s_poland"]


def _label(slot, proj, gun):
    role, label = pb._role_and_label(slot, None, proj)
    if gun:
        w = slot.split()[0].lower()
        return "gun", {"light": "Light ", "medium": "", "elite": "Heavy "}.get(w, "") + "Handgunners"
    return role, label


def _block(tb, ty, dic, models, offs, role, tier, pike, nl, mount=None):
    lv = re.search(r"(?m)^armour_ug_levels\s+([^;\r\n]*)", tb).group(1).split(",")
    final = (models + [models[-1]] * len(lv))[:len(lv)]
    b = re.sub(r"(?m)^type\s+.*$", f"type             {ty}", tb, count=1)
    b = re.sub(r"(?m)^dictionary\s+.*$", f"dictionary       {dic}      ; {ty} (regional batch)", b, count=1)
    b = re.sub(r"(?m)^(soldier\s+)[^,]+", lambda m: m.group(1) + final[0], b, count=1)
    b = re.sub(r"(?m)^officer\s+[^\r\n]*\r?\n", "", b)
    b = re.sub(r"(?m)^(soldier\s+[^\r\n]*\r?\n)", lambda m: m.group(1) + "".join(f"officer          {o}{nl}" for o in offs),
               b, count=1)
    b = re.sub(r"(?m)^ownership\s+.*$", "ownership        commonwealth, slave", b, count=1)
    if mount:                                            # the source's own horse (regional_batch.mounts)
        b = re.sub(r"(?m)^mount[ \t]+[^\r\n]*", f"mount            {mount}", b, count=1)
    b = re.sub(r"(?m)^armour_ug_models\s+.*$", "armour_ug_models " + ", ".join(final), b, count=1)
    if pike:
        b = re.sub(r"(?m)^(attributes\s+)([^;\r\n]*)", lambda m: m.group(1) + m.group(2).rstrip() +
                   ("" if "pike" in m.group(2) else ", pike"), b, count=1)
    st = pb.cw_average(role, tier)
    for key, iv in (("stat_pri", [(0, st["atk"]), (1, st["chg"])]), ("stat_pri_armour", [(0, st["arm"]), (1, st["dfn"])]),
                    ("stat_mental", [(0, st["mor"])])):
        b = re.sub(r"(?m)^%s\s+[^\r\n]*" % key, lambda mm: pb._set_nums(mm.group(0), iv), b, count=1)
    return b.rstrip("\r\n")


def plan(R, edu, have_models):
    nl = _nl(edu)
    T, _B = pb._templates(edu)
    existing = set(re.findall(r"(?m)^type\s+(.*?)\s*$", edu))
    units, taken = [], set()

    def add(nid, ty, role, tier, slot_name, r, src, pike):
        dem = rules.BY_ID[nid]["label"]
        if ty in taken or ty in existing:
            ty = f"{ty} ({slot_name})" if f"{ty} ({slot_name})" not in taken | existing else f"{ty} ({nid})"
        taken.add(ty)
        dic = "Rg_" + re.sub(r"[^A-Za-z0-9]+", "_", ty).strip("_")
        tname, tb = T[(role, tier)]
        models = [model_name(src["mod"], m, src["faction"]) for m in r["models"]]
        units.append(dict(type=ty, dic=dic, nation_id=nid, demonym=dem, tier=tier, role=role, template=tname, slot=slot_name,
                          src=src, src_dic=r["dic"], edu=_block(tb, ty, dic, models, officers(nid, have_models), role, tier,
                                                                pike, nl, mount_for(src))))

    for nid, v in R["nations"].items():
        dem = rules.BY_ID[nid]["label"]
        for s in v.get("slots", []):
            if not s.get("src"):
                continue
            r = sources.resolve(s["src"])
            gun = bool(re.search(r"bullet|arquebus|gun|musket|pistol", r["proj"] + " " + r["name"], re.I)) and \
                "Archers" in s["slot"]
            role, label = _label(s["slot"], r["proj"], gun)
            label = s.get("label") or label                     # user naming (look gate), e.g. "Heavy Axes"
            ty = f"{dem} Noble Court" if "bodyguard" in r["name"].lower() and "Cavalry" in s["slot"] else f"{dem} {label}"
            add(nid, ty, role, TIER[s["tier"]], s["slot"], r, s["src"], "pike" in s["slot"].lower())
        for e in v.get("regiment", []):
            r = sources.resolve(e["src"])
            role = "spear" if e["kind"] == "pike" else "gun"
            add(nid, f"{dem} Regiment of Foot ({'Pike' if e['kind'] == 'pike' else 'Musket'})", role, "prof", e["kind"], r,
                e["src"], e["kind"] == "pike")
    tail = nl + nl + MARK + nl + (nl + nl).join(u["edu"] for u in units) + nl + nl + END_MARK + nl
    return {"units": units, "edu_tail": tail}


def cards_for(u):
    """(unit card, info card) of the unit's source: its faction folder first (medm_import.card_paths), else any folder
    of the source mod that has a card of that dictionary."""
    uc, ic = mi.card_paths(u["src"]["mod"], u["src_dic"], u["src"]["faction"])
    if uc and ic:
        return uc, ic
    base = os.path.join(mi.MODS, u["src"]["mod"], "data", "ui")
    def any_dir(sub, name):
        d = os.path.join(base, sub)
        for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            p = os.path.join(d, f)
            if os.path.isdir(p):
                hit = next((x for x in os.listdir(p) if x.lower() == name.lower()), None)
                if hit:
                    return os.path.join(p, hit)
        return None
    return (uc or any_dir("units", "#%s.tga" % u["src_dic"]), ic or any_dir("unit_info", "%s_info.tga" % u["src_dic"]))


def _paths(root):
    d = os.path.join(root, "data")
    return d, os.path.join(d, "export_descr_unit.txt"), os.path.join(d, "text", "export_units.txt")


def apply(root, dry):
    from regional_batch.apply import load_manifest, save_manifest
    if load_manifest(root).get("units") and not dry:
        remove(root)                                     # re-apply = remove + apply (flags that arrived since)
    d, edu_p, txt_p = _paths(root)
    R = json.load(open(os.path.join(HERE, "rosters.json"), encoding="utf-8"))
    edu = open(edu_p, encoding="latin-1", newline="").read()
    E = {e["name"].lower(): e for e in parse(open(os.path.join(REAL_SD, "unit_models", "battle_models.modeldb"),
                                                  encoding="latin-1", newline="").read())[2]}
    base = strip_tail(edu)
    P = plan(R, base, set(E))
    msg = f"units {len(P['units'])} (regiments {sum(1 for u in P['units'] if 'Regiment of Foot' in u['type'])})"
    if dry:
        return msg
    if root == os.path.dirname(REAL_SD):
        bk = os.path.join(REAL_SD, "_backup_regional_batch_2026-11-28", "units")
        os.makedirs(bk, exist_ok=True)
        for p in (edu_p, txt_p):
            if not os.path.exists(os.path.join(bk, os.path.basename(p))):
                shutil.copy2(p, bk)
    open(edu_p, "w", encoding="latin-1", newline="").write(base + pb.fix_secondary(P["edu_tail"], E))
    t = open(txt_p, encoding="utf-16", newline="").read()
    nl = "\r\n" if "\r\n" in t else "\n"
    add = []
    for u in P["units"]:
        tw = TIER_WORD[u["tier"]]
        add += [f"{{{u['dic']}}}{u['type']}",
                f"{{{u['dic']}_descr}}{u['demonym']} {tw} regiment, raised only in the castles of the {u['demonym']} lands.",
                f"{{{u['dic']}_descr_short}}{u['demonym']} {tw} regiment (regional)."]
    added_nl = "" if t.endswith(("\n", "\r")) else nl
    open(txt_p, "w", encoding="utf-16", newline="").write(t + added_nl + nl.join(add) + nl)
    cards = []
    for u in P["units"]:
        uc, ic = cards_for(u)
        for src, sub, pat, folds in ((uc, "units", "#%s.tga", ("commonwealth", "mercs")),
                                     (ic, "unit_info", "%s_info.tga", ("commonwealth", "merc"))):
            if not src:
                continue
            for f in folds:
                dst = os.path.join(d, "ui", sub, f, pat % u["dic"])
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)
                cards.append(os.path.relpath(dst, d))
    M = load_manifest(root)
    M["units"] = {"types": [u["type"] for u in P["units"]], "text_len": len(t), "added_nl": added_nl, "cards": cards,
                  "nations": {u["type"]: u["nation_id"] for u in P["units"]},
                  "tiers": {u["type"]: u["tier"] for u in P["units"]}, "templates": {u["type"]: u["template"] for u in P["units"]},
                  "slots": {u["type"]: u["slot"] for u in P["units"]},
                  "cavalry": [u["type"] for u in P["units"] if re.search(r"(?m)^category[ 	]+cavalry", u["edu"])]}
    save_manifest(root, M)
    nocard = sum(1 for u in P["units"]) * 4 - len(cards)
    return msg + f"; written; cards {len(cards)} ({nocard} missing)"


def remove(root):
    from regional_batch.apply import load_manifest, save_manifest
    M = load_manifest(root)
    mu = M.get("units")
    if not mu:
        return "nothing to remove"
    d, edu_p, txt_p = _paths(root)
    edu = open(edu_p, encoding="latin-1", newline="").read()
    open(edu_p, "w", encoding="latin-1", newline="").write(strip_tail(edu))
    t = open(txt_p, encoding="utf-16", newline="").read()
    # drop exactly our lines: not a recorded length (swaps rename shown names earlier in the file, look gate) and not
    # "to the end" (other tools append after us - cross-note 2026-11-29, knightly orders {Ord_ lines)
    m = re.search(r"(?m)^\{Rg_", t)
    if m:
        head = t[:m.start()]
        rest = re.sub(r"(?m)^\{Rg_[^\r\n]*(?:\r\n|\n|\r)?", "", t[m.start():])
        if mu.get("added_nl") and not rest:
            head = head[:-len(mu["added_nl"])]
        t = head + rest
    open(txt_p, "w", encoding="utf-16", newline="").write(t)
    for rel in mu["cards"]:
        p = os.path.join(d, rel)
        if os.path.exists(p):
            os.remove(p)
    M.pop("units")
    save_manifest(root, M)
    return f"removed {len(mu['types'])} units"
