"""Late Game Line units: EDU blocks (between MARK / END_MARK at the EDU's end), export_units text ({Ll_ lines), cards.
Stats: the regional rule (regional_batch.stats: Gondor's stat for the role at the tier; militia = Gondor's lower quarter,
prof = median), capped at the other factions' best of the class. Mounted gunmen: missile attack from the gun pool,
the rest from the cavalry pool. Shield only when the model has a shield group.
usage: python -m late_line.units [--apply | --remove]"""
import os, re, sys, json, collections
from late_line.spec import *
from late_line.common import *
import medm_import as mi
import protectorate_build as pb
from europa_mercs import _set_nums
from modeldb import parse
from regional_batch import stats as RS

MARK = "; ===== Late Game Line units (late_line, 2026-12-03) ====="
END_MARK = "; ===== end of Late Game Line units ====="
TEMPLATES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates.json")
# weapon -> template unit (snapshotted on the first run: the Regiment of Foot units are removed by this batch)
TEMPLATE_OF = {"gun": "Danish Regiment of Foot (Musket)", "pike": "Danish Regiment of Foot (Pike)",
               "halberd": "Aragonese Light Halberds", "spear": "Aragonese Light Spears",
               "arquebus": "Croatian Mounted Arquebusiers", "pistol": "Croatian Mounted Arquebusiers",
               "cav": "Aragonese Light Horse"}
STAT_ROLE = {"gun": "gun", "pike": "spear", "spear": "spear", "halberd": "halberd", "cav": "cav"}
# Claude's calls: cheap. turns, cost, upkeep, wpn upg, arm upg, custom cost, custom limit, custom over-limit
COST = {("militia", "foot"): "1, 350, 150, 100, 100, 700, 4, 1000", ("militia", "horse"): "1, 450, 200, 100, 100, 900, 4, 1000",
        ("prof", "foot"): "1, 500, 220, 100, 100, 1000, 4, 1000", ("prof", "horse"): "1, 650, 280, 100, 100, 1300, 4, 1000"}
PISTOL = "pistol_bullet, 70, 10"             # projectile, range, ammo for the pistol riders (Claude's call)


def templates(edu):
    if os.path.exists(TEMPLATES):
        return json.load(open(TEMPLATES, encoding="utf-8"))
    out = {}
    for w, name in TEMPLATE_OF.items():
        m = re.search(r"(?ms)^type[ \t]+%s[ \t]*\r?\n.*?(?=^type[ \t])" % re.escape(name), edu)
        b = m.group(0)
        b = b[:re.search(r"(?m)^recruit_priority_offset[^\r\n]*", b).end()]   # drop trailing comment banners
        out[w] = b
    json.dump(out, open(TEMPLATES, "w", encoding="utf-8"), indent=1)
    return out


def officers(edu):
    """label -> the most common officer set of the nation's regional units (Rg_/Prot_)"""
    c = collections.defaultdict(collections.Counter)
    labels = {n[1] for n in NATIONS}
    for b in re.split(r"(?m)^(?=type\s)", edu):
        m = re.match(r"type\s+(.*\S)", b)
        d = re.search(r"(?m)^dictionary\s+(\S+)", b)
        if not m or not d or not d.group(1).startswith(("Rg_", "Prot_")) or "Regiment of Foot" in m.group(1):
            continue
        lab = next((l for l in labels if m.group(1).startswith(l + " ")), None)
        if lab:
            c[lab][tuple(re.findall(r"(?m)^officer\s+(\S+)", b))] += 1
    return {l: list(v.most_common(1)[0][0]) for l, v in c.items()}


def has_shield(E, model):
    import guns_mesh
    lod = E[model]["lods"][0][0]
    m = guns_mesh.Mesh(os.path.join(SD, *lod.split("/")))
    return any("shield" in g.cat.lower() and len(g.tris) > 1 for g in m.groups)


def regional_cav(rows, tier):
    """the existing regional / protectorate cavalry of a tier (review 2026-12-03: Gondor's lower-quarter cavalry made
    the militia horse stronger per man than the protectorates' own light horse)"""
    return [r for r in rows if r["dic"].startswith(("Prot_", "Rg_")) and r["cat"] == "cavalry"
            and RS.tier_of(r, {}) == tier]


def target_stats(rows, u, shield, cat, cls):
    pools = RS.gondor_pools(rows)
    pools["cav"] = regional_cav(rows, u["tier"])
    q = RS.QUANT[u["tier"]]
    Q = lambda role, k, nz=False, qq=None: RS._q([x[k] for x in pools[role] if (x[k] > 0 or not nz)],
                                                q if qq is None else qq)
    mounted_gun = u["weapon"] in ("arquebus", "pistol")
    horse = mounted_gun or u["weapon"] == "cav"
    role = "cav" if mounted_gun else STAT_ROLE[u["weapon"]]
    qr = 0.5 if horse else None                      # horse: the median of the regional cavalry of the same tier
    s = {k: max(0 if k == "chg" else 1, Q(role, k, qq=qr)) for k in ("atk", "chg", "arm", "dfn", "mor")}
    s["sec"] = Q(role, "sec", True, qq=qr)
    s["shd"] = Q(role, "shd", True, qq=qr) if shield else 0
    if mounted_gun:
        s["sec"], s["atk"] = Q("cav", "atk", qq=qr), Q("gun", "atk")
    if u["tier"] == "prof" and u["weapon"] in ("gun", "arquebus", "pistol"):
        # Gondor's gun pool is two values (arquebusiers 8, rifles 21): the median = the militia's. Prof guns get the
        # midpoint of its quarters (Claude's call 2026-12-03); foot ones the professional infantry's armour / morale
        g = sorted(x["atk"] for x in pools["gun"])
        s["atk"] = round((RS._q(g, 0.25) + RS._q(g, 0.75)) / 2)
        if u["weapon"] == "gun":
            for k in ("arm", "dfn", "mor"):
                s[k] = max(s[k], Q("sword", k))
    top = RS.class_tops(rows)
    for k in s:                                    # never above the other factions' best of the class
        if (cat, cls, k) in top:
            s[k] = min(s[k], top[(cat, cls, k)])
    return s


def block(T, u, offs, E, rows, nlc):
    b = T[u["weapon"]]
    b = re.sub(r"(?m)^type[ \t]+[^\r\n]*", f"type             {u['type']}", b, count=1)
    b = re.sub(r"(?m)^dictionary[ \t]+[^\r\n]*", f"dictionary       {u['dic']}      ; {u['type']} (late game line)", b, count=1)
    b = re.sub(r"(?m)^(soldier[ \t]+)[^,]+,[^,]+", lambda m: f"{m.group(1)}{u['model']}, {SOLDIERS}", b, count=1)
    b = re.sub(r"(?m)^officer[ \t]+[^\r\n]*\r?\n", "", b)
    b = re.sub(r"(?m)^(soldier[ \t]+[^\r\n]*\r?\n)", lambda m: m.group(1) + "".join(f"officer          {o}{nlc}" for o in offs),
               b, count=1)
    horse = u["role"] in ("arq", "cav")
    if horse:
        donor = donor_of(u["key"])[0]
        b = re.sub(r"(?m)^mount[ \t]+[^\r\n]*", "mount            " + ("fast pony" if donor in FAST else "heavy horse"), b, count=1)
    if u["weapon"] in ("arquebus", "pistol"):                 # riders draw a sword, not the template's spear
        b = re.sub(r"(?m)^(stat_sec[ \t]+[^\r\n]*?piercing,\s*)spear", lambda m: m.group(1) + "sword", b, count=1)
    if u["weapon"] == "pistol":
        b = re.sub(r"(?m)^(stat_pri[ \t]+[^,]+,[^,]+,)\s*[^,]+,[^,]+,[^,]+,", lambda m: f"{m.group(1)} {PISTOL},", b, count=1)
    b = re.sub(r"(?m)^ownership[ \t]+[^\r\n]*", "ownership        commonwealth, slave", b, count=1)
    b = re.sub(r"(?m)^armour_ug_levels[ \t]+[^\r\n]*", "armour_ug_levels 0", b, count=1)
    b = re.sub(r"(?m)^armour_ug_models[ \t]+[^\r\n]*", f"armour_ug_models {u['model']}", b, count=1)
    b = re.sub(r"(?m)^stat_cost[ \t]+[^\r\n]*", "stat_cost        " + COST[(u["tier"], "horse" if horse else "foot")], b, count=1)
    cat = re.search(r"(?m)^category[ \t]+(\w+)", b).group(1)
    cls = re.search(r"(?m)^class[ \t]+(\w+)", b).group(1)
    s = target_stats(rows, u, has_shield(E, u["model"]), cat, cls)
    sec = [(0, s["sec"]), (1, s["chg"])] if u["weapon"] in ("arquebus", "pistol") else [(0, s["sec"])]
    # review 2026-12-03: the templates' discipline came along (Regiment muskets impetuous/untrained, Croatian riders
    # disciplined/highly_trained) -> line troops hold: militia normal/trained, prof disciplined/trained
    if u["weapon"] in ("gun", "arquebus", "pistol"):
        mental = "normal, trained" if u["tier"] == "militia" else "disciplined, trained"
        b = re.sub(r"(?m)^(stat_mental[ \t]+[^,]+,)[^\r\n;]*", lambda m: f"{m.group(1)} {mental}", b, count=1)
    if u["weapon"] == "pike":                                  # a real pike (MTW2_Pike row): pike wall like European Pikemen
        b = re.sub(r"(?m)^stat_pri_attr[ \t]+[^\r\n]*", "stat_pri_attr    spear, long_pike", b, count=1)
        b = re.sub(r"(?m)^formation[ \t]+[^\r\n]*", "formation        1.2, 1.2, 1.2, 1.2, 8, square, phalanx", b, count=1)
    for key, iv in (("stat_pri", [(0, s["atk"]), (1, s["chg"])]), ("stat_sec", sec),
                    ("stat_pri_armour", [(0, s["arm"]), (1, s["dfn"]), (2, s["shd"])]), ("stat_mental", [(0, s["mor"])])):
        if key == "stat_sec" and re.search(r"(?m)^stat_sec[ \t]+0,\s*0,\s*no", b):
            continue                                           # no secondary weapon in the template
        b = re.sub(r"(?m)^%s[ \t]+[^\r\n]*" % key, lambda mm: _set_nums(mm.group(0), iv), b, count=1)
    u["stats"] = s
    return b.rstrip("\r\n")


def strip_tail(edu):
    i = edu.find(MARK)
    if i < 0:
        return edu
    j = edu.find(END_MARK, i)
    k = edu.find("\n", j) + 1 if j >= 0 else len(edu)
    nlc = nl(edu)
    while edu[i - len(nlc):i] == nlc:
        i -= len(nlc)
    return edu[:i] + nlc + edu[k:] if edu[k:].strip() else edu[:i] + nlc


def strip_text(t):
    return re.sub(r"(?m)^\{Ll_[^\r\n]*(?:\r\n|\n)?", "", t)


INFO_FALLBACK = os.path.join(mi.MODS, O, "data", "ui", "unit_info", "slave", "spain_halberdiers_info.tga")


def card_files(u):
    """(unit card, info card) of the OiM2 donor; the two halberdier donors have no info card -> OiM2's halberdiers'"""
    src, slot = donor_of(u["key"])
    uc, ic = mi.card_paths(O, CARD_DIC[src], slot)
    return uc, ic or INFO_FALLBACK


def cards_dst(u):
    return [(0, os.path.join(SD, "ui", "units", f, "#%s.tga" % u["dic"])) for f in ("commonwealth", "mercs")] + \
           [(1, os.path.join(SD, "ui", "unit_info", f, "%s_info.tga" % u["dic"])) for f in ("commonwealth", "merc")]


def apply():
    import shutil
    edu = strip_tail(rd(EDU))
    T = templates(edu)
    E = {e["name"]: e for e in parse(rd(MODDB))[2]}
    U = units()
    missing = [u["model"] for u in U if u["model"] not in E]
    assert not missing, missing
    offs, rows, nlc = officers(edu), RS.read_rows(edu), nl(edu)
    have = set(re.findall(r"(?m)^type[ \t]+(.*?)[ \t]*\r?$", edu))
    clash = [u["type"] for u in U if u["type"] in have]
    assert not clash, clash
    blocks = [block(T, u, offs[u["label"]], E, rows, nlc) for u in U]
    tail = pb.fix_secondary(nlc + MARK + nlc + (nlc + nlc).join(blocks) + nlc + END_MARK + nlc,
                            {k.lower(): v for k, v in E.items()})
    wr(EDU, edu.rstrip("\r\n") + nlc + tail)
    t = strip_text(rd(UNITS_TXT, "utf-16"))
    tn = nl(t)
    add = []
    for u in U:
        what = "veteran " if u["tier"] == "prof" else ""
        add += [f"{{{u['dic']}}}{u['type']}",
                f"{{{u['dic']}_descr}}{u['label']} {what}line troops of the last age. When the Dominion's hosts came, every "
                f"{u['label']} town had to raise men by the hundred: cheap, plentiful and drilled just enough to hold a line. "
                f"They do not hit hard, but there are always more of them.",
                f"{{{u['dic']}_descr_short}}{u['label']} {what}line troops (late game): " +
                ("fewer and better drilled than the other lines." if u["tier"] == "prof"
                 else "cheap and plentiful, not hard-hitting.")]
    wr(UNITS_TXT, t.rstrip("\r\n") + tn + tn.join(add) + tn, "utf-16")
    nc = 0
    for u in U:
        src = card_files(u)
        for i, dst in cards_dst(u):
            if src[i]:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src[i], dst)
                nc += 1
    st = state()
    st["units"] = {u["type"]: {k: u[k] for k in ("dic", "nation", "tier", "weapon", "model", "stats")} for u in U}
    save_state(st)
    return f"{len(U)} units, {nc} cards (of {len(U) * 4})"


def remove():
    # review 2026-12-03: EDB lines naming removed units stop the game loading -> recruit lines go first
    assert not state().get("recruit"), "run `python -m late_line.recruit --remove` first"
    wr(EDU, strip_tail(rd(EDU)))
    wr(UNITS_TXT, strip_text(rd(UNITS_TXT, "utf-16")), "utf-16")
    n = 0
    for u in units():
        for _, dst in cards_dst(u):
            if os.path.exists(dst):
                os.remove(dst); n += 1
    st = state(); st.pop("units", None); save_state(st)
    return f"removed, {n} cards"


if __name__ == "__main__":
    if "--remove" in sys.argv:
        print(remove())
    elif "--apply" in sys.argv:
        print(apply())
    else:
        for u in units():
            print(u["type"], "|", u["model"], "|", u["tier"], "|", card_files(u))
