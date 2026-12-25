"""ME plan 1, Tasks 1.6 / 2.2 / 2.3: add the planned NEW DaC units as SS6.3 units.
usage: python build_new_units.py --factions existing|new|ondonti [--dry]     backup: data/_backup_me_units_2026-11-24
One EDU type per planned unit, `me_<slug(DaC type)>`, owned by its faction (+ slave when DaC had slave):
- soldier = DaC's soldier model (its SKELETON-model) imported as me_<slug>, men from me_stats; armour_ug_models = DaC's
  looks (as me_ names, one per armour level); officers from the template unit (the faction's own unit of the same role and
  tier); DaC era lines and info_pic_dir dropped; projectiles SS6.3 lacks mapped to the nearest one (PROJECTILE_MAP);
- stats from me_stats.stats_for (our scale; strength targets for new factions);
- recruit lines copied from the template unit with the faction list set to this faction only;
- unit/info cards from DaC (fallback: the template's cards); name/description from DaC after the rename rules."""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dac_import as di
import medm_import as mi
import mount_import as mt
import me_stats as ms
import unit_templates as ut
import engine_rules as er
from ep_common import slug, score

SS = os.path.abspath(os.path.join(HERE, "..", ".."))
SD = os.path.join(SS, "data")
EDU, EDB = os.path.join(SD, "export_descr_unit.txt"), os.path.join(SD, "export_descr_buildings.txt")
TXT = os.path.join(SD, "text", "export_units.txt")
BACKUP = os.path.join(SD, "_backup_me_units_2026-11-24")
PLAN = os.path.join(HERE, "roster_plan.json")
OVERRIDES = os.path.join(HERE, "..", "me_roster_overrides.json")
# new factions borrow recruit lines, officers and cards from these existing factions (Task 2.1 uses the same table)
TEMPLATE_FACTION = {"lindon": "eldar", "noldor": "galadhrim", "scros": "yrch", "duergar": "norgebor", "dunland": "eriador",
                    "variags": "rhun", "anduin": "dale", "rhudaur": "dominion", "ondonti": "ondonti"}
PROJECTILE_MAP = {
    "medium_arrow": "quality_arrow", "elite_horsearcher_arrow": "elite_cav_arrow", "horsearcher_arrow": "cav_arrow",
    "black_arrow": "elite_bodkin_arrow", "ranger_arrow_poison": "elite_ranger_arrow", "ranger_arrow": "elite_ranger_arrow",
    "trollmen_javelin": "elite_javelin", "troll_javelin": "elite_javelin", "rhun_elite_bolt": "rhunnic_crosbow_bolt",
    "elven_elite_arrow": "elite_elven_arrow", "elven_horsearcher_arrow": "superior_mass_elven_cav_arrow",
    "elven_multishot": "exceptional_elven_mass_arrow", "elven_silverthorn": "exceptional_elven_arrow",
    "dwarven_elite_crossbow_bolt": "dwarven_crossbow_bolt", "enedwaith_javelin": "quality_javelin",
    "enedwaith_militia_javelin": "militia_javelin", "enedwaith_cav_javelin": "quality_cav_javelin",
    "enedwaith_cha_javelin": "quality_cav_javelin", "enedwaith_elite_javelin": "elite_javelin",
    "orc_crossbow_bolt": "uruk_crossbow_bolt", "orc_militia_arrow": "uruk_arrow", "orc_elite_arrow": "uruk_heavy_arrow",
    "orc_medium_arrow": "quality_uruk_arrow", "elven_militia_arrow": "elven_arrow", "elven_medium_arrow": "eldar_elven_arrow",
    "special_elven_ammo": "exceptional_elven_arrow", "bc_militia_javelin": "militia_javelin", "bc_elite_javelin": "elite_javelin",
    "bolter_ammo": "bolt", "cragboulder": "stone", "troll_rock": "stone", "militia_poison_arrow": "militia_arrow",
    "thrown_axe": "quality_thrown_axe", "knives": "quality_thrown_axe", "khand_horsearcher_arrow": "quality_cav_composite_arrow",
    "khand_crossbow_bolt": "quality_crossbow_bolt", "hive": "stone", "fart": "stone",
    "isengard_bomb": "nahptha_bomb", "elite_javelin_divi": "elite_javelin", "elite_javelin_divi_3": "elite_javelin"}  # dac_takeover 2026-11-25
rd = lambda p: open(p, encoding="latin-1", newline="").read()
_c = {}
# look-check decisions (user, 2026-11-24, ME_Look_5): a planned unit joins another faction than its plan section
MOVES = {"me_auroch_riders": "duergar", "me_teraig_infantry": "scros", "me_teraig_halberds": "scros",
         "me_teraig_slingers": "scros"}
# one officer set per faction (user, look-check 2026-11-24: 'everything mixed in there'), replacing the templates' mix;
# every model has an entry for its use (foot: 'none'; mounted: 'horse'); elephant-class units never get officers
_EL, _LO = ["highel_captain_early_flag", "high_elves_captain"], ["lorien_captain_early_flag", "lorien_captain"]
_ER, _DA = ["banner_eriador", "eriador_captain_early_flag", "eriador_captain"], ["banner_anduin", "dale_captain_early_flag", "dale_captain"]
_RH, _AN = ["banner_rhun", "rhun_captain_early_flag", "rhun_captain"], ["banner_rhudaur", "angmarim_captain_early_flag"]
# own banners and captains since 2026-12-07 (unit_models/own_banners_2026_12_07.py); before: Lorien, Eriador, Rhun
_NO, _VA = ["banner_noldor", "high_elves_captain"], ["banner_variags", "variag_captain"]
_DU = ["banner_dunland", "dunland_captain_early_flag", "dunland_captain"]
_OR = ["angmar_captain_early_flag", "orcsmm_captain"]
OFFICERS = {
    "lindon": {"foot": _EL, "mounted": _EL}, "noldor": {"foot": _NO, "mounted": _NO},
    "scros": {"foot": ["me_crag_orc_blunt_upg_dourhands"], "mounted": []},     # the Iron Axes model (foot only)
    "duergar": {"foot": ["me_belegost_warriors"], "mounted": []},              # the Dourhand Axemen model (foot only)
    "dunland": {"foot": _DU, "mounted": _DU}, "anduin": {"foot": _DA, "mounted": _DA},
    "variags": {"foot": _VA, "mounted": _VA}, "rhudaur": {"foot": _AN, "mounted": _AN},
    "ondonti": {"foot": _OR, "mounted": _OR},
}


def factions_for(kind, P):
    if kind == "existing":
        return [f for f in P["factions"] if f not in P["new_factions"] and f != "ondonti"]
    if kind == "new":
        return [f for f in P["new_factions"] if f in P["factions"]]
    return ["ondonti"]


def _get(b, k):
    m = re.search(rf"(?m)^{k}[ \t]+([^;\r\n]*)", b)
    return m.group(1).strip() if m else ""


def _lst(b, k):
    return [x.strip() for x in _get(b, k).split(",") if x.strip()]


def _dac_peers():
    """DaC slot -> stats of its non-garrison units (the population a DaC unit's tier is ranked in)."""
    if "peers" not in _c:
        out = {}
        for b in re.split(r"\r?\n(?=type\s)", di.dac_edu_text()):
            m = re.match(r"type\s+(.*?)\s*(;.*)?$", b.split("\n")[0])
            if not m or "garrison" in m.group(1).lower():
                continue
            try:
                u = di.dac_unit(m.group(1))
            except Exception:
                continue
            out.setdefault(u["slot"], []).append(u["stats"])
        _c["peers"] = out
    return _c["peers"]


def _edb_lines():
    if "edb" not in _c:
        idx = {}
        for l in rd(EDB).split("\n"):
            m = re.match(r'\s*recruit_pool\s+"([^"]+)"', l)
            if m:
                idx.setdefault(m.group(1), []).append(l)
        _c["edb"] = idx
    return _c["edb"]


def _template(fac, role, tier):
    """The template faction's recruitable unit of this role (then similar roles) and tier (then any tier)."""
    tf = TEMPLATE_FACTION.get(fac, fac)
    us = [(t, u) for t, u in ms.ss_units().items() if tf in u["own"] and t in _edb_lines()]
    for roles in ([role] + ms.ROLE_FALLBACK.get(role, []), None):
        for need_tier in (True, False):
            pool = [(t, u) for t, u in us if (roles is None or u["role"] in roles) and (u["tier"].get(tf) == tier or not need_tier)]
            if pool:
                return sorted(pool, key=lambda tu: tu[0])[0][0], tf
    raise KeyError(f"no template unit in {tf} for {role}/{tier}")


def _planning_edu():
    """The EDU plan 1 measured its peers on: live, with dac_takeover.py's 11 blocks as they were before it."""
    pre = ms._pre_takeover_edu()
    return open(pre, encoding="latin-1", newline="").read() if pre else rd(EDU)


def projectile_range_caps():
    """projectile -> the longest missile range any of SS6.3's own (non-me_) units uses with it; the engine rejects ranges
    beyond what a projectile can reach ('missile range of 220 is impossible with projectile elite_arrow')."""
    if "caps" not in _c:
        caps = {}
        for b in re.split(r"\r?\n(?=type\s)", _planning_edu()):
            if re.match(r"type\s+me_", b):
                continue
            for k in ("stat_pri", "stat_sec"):
                v = _lst(b, k)
                if len(v) > 3 and v[2].lower() != "no" and v[3].isdigit():
                    caps[v[2].lower()] = max(caps.get(v[2].lower(), 0), int(v[3]))
        _c["caps"] = caps
    return _c["caps"]


def _ss_missile_blocks(text, own_filter):
    out = []
    for b in re.split(r"\r?\n(?=type\s)", text):
        if re.match(r"type\s+me_", b) or not own_filter(_lst(b, "ownership")):
            continue
        pri, sec = _lst(b, "stat_pri"), _lst(b, "stat_sec")
        if len(pri) > 2 and pri[2].lower() != "no" and sec and sec[0].isdigit() and int(sec[0]) > 0:
            out.append(int(sec[0]))
    return out


def sec_factor():
    """DaC -> our scale for a MISSILE unit's melee (stat_sec): median of the Middle-earth factions' own missile units'
    melee over the median of DaC's (final-review fix 2026-11-24; DaC's melee is about half ours)."""
    if "secf" not in _c:
        import statistics
        me = {f for g in ms.GROUPS.values() for f in g}
        ours = _ss_missile_blocks(_planning_edu(), lambda o: set(o) & me and len(o) <= 4)
        dac = _ss_missile_blocks(di.dac_edu_text(), lambda o: True)
        _c["secf"] = statistics.median(ours) / statistics.median(dac)
    return _c["secf"]


def ss_max_hp():
    if "hp" not in _c:
        _c["hp"] = max(int(_lst(b, "stat_health")[0]) for b in re.split(r"\r?\n(?=type\s)", rd(EDU))
                       if not re.match(r"type\s+me_", b) and _lst(b, "stat_health") and _lst(b, "stat_health")[0].isdigit())
    return _c["hp"]


def _renamed(text, fac):
    ov = json.load(open(OVERRIDES, encoding="utf-8"))
    for r in ov.get("rename", []):
        if r["scope"] in ("all", fac):
            text = re.sub(r["pattern"], r["to"], text)
    return text


def _set_nums(line_val, values):
    """Replace the first len(values) comma fields of a stat line's value."""
    parts = line_val.split(",")
    for i, v in enumerate(values):
        lead = parts[i][:len(parts[i]) - len(parts[i].lstrip())]
        parts[i] = lead + str(v)
    return ",".join(parts)


def _sub(b, key, fn):
    return re.sub(rf"(?m)^({key}[ \t]+)([^;\r\n]*)", lambda m: m.group(1) + fn(m.group(2)), b, count=1)


# DaC units that borrow another unit's dictionary (and so its name and card): their own one (user 2026-11-25)
OWN_DICTIONARY = {"me_desert_uruk_camel_riders": "me_desert_uruk_camel_riders"}


def unit_block(dac_type, new_type, dic, fac, stats, officers, tpl_block=""):
    """tpl_block = the template unit's EDU block (hit points of big creatures, final-review fix 2026-11-24)."""
    d = di.dac_unit(dac_type)
    b = d["block"].replace("\r\n", "\n")
    b = re.sub(r"^type[ \t]+[^\n]*", f"type             {new_type}", b, count=1)
    b = _sub(b, "dictionary", lambda v: dic)
    sol = _lst(b, "soldier")
    men = stats["men"]
    hp = _lst(b, "stat_health")
    if hp and hp[0].isdigit() and int(hp[0]) >= 4:      # a big creature (trolls): never an infantry head count
        thp = int((_lst(tpl_block, "stat_health") or ["1"])[0])
        new_hp, men = (thp, men) if thp > 1 else (min(int(hp[0]), ss_max_hp()), int(sol[1]))
        b = _sub(b, "stat_health", lambda v: _set_nums(v, [new_hp]))
    b = _sub(b, "soldier", lambda v: _set_nums(v, ["me_" + slug(sol[0]), men]))
    pri0, sec0 = _lst(b, "stat_pri"), _lst(b, "stat_sec")
    if sec0 and sec0[0].isdigit() and int(sec0[0]) > 0:  # the secondary weapon onto our scale too
        missile = len(pri0) > 2 and pri0[2].lower() != "no"
        f = sec_factor() if missile else stats["atk"] / max(1, int(pri0[0]))
        b = _sub(b, "stat_sec", lambda v: _set_nums(v, [max(1, min(63, round(int(sec0[0]) * f))),
                                                        min(63, round(int(sec0[1]) * f))]))
    lv = list(dict.fromkeys(_lst(b, "armour_ug_levels")))[:4]       # engine: at most 4 distinct levels
    if lv:
        b = _sub(b, "armour_ug_levels", lambda v: ", ".join(lv))
    n_lv = len(lv)                                       # some DaC units list more levels than models: pad with the last

    def looks(v):
        ms_ = ["me_" + slug(x.strip()) for x in v.split(",") if x.strip()]
        return ", ".join((ms_ + [ms_[-1]] * n_lv)[:max(n_lv, 1)] if n_lv else ms_)
    b = _sub(b, "armour_ug_models", looks)
    b = _sub(b, "stat_pri", lambda v: _set_nums(v, [stats["atk"], stats["chg"]]))
    b = _sub(b, "stat_pri_armour", lambda v: _set_nums(v, [stats["arm"], stats["dfn"]]))
    b = _sub(b, "stat_mental", lambda v: _set_nums(v, [stats["mor"]]))
    cost = _lst(b, "stat_cost")
    cr = stats["cost"] / max(1, int(cost[1]))
    upkeep = round(int(cost[2]) * cr) if len(cost) > 2 else 0
    vals = [cost[0], stats["cost"], upkeep]
    if len(cost) > 5:                                    # upgrade costs scaled with the cost, custom cost = cost
        vals += [round(int(cost[3]) * cr), round(int(cost[4]) * cr), stats["cost"]]
    b = _sub(b, "stat_cost", lambda v: _set_nums(v, vals))
    caps = projectile_range_caps()
    for k in ("stat_pri", "stat_sec", "stat_ter"):
        v = _lst(b, k)
        if len(v) > 2 and v[2].lower() in PROJECTILE_MAP:
            b = _sub(b, k, lambda s, p=PROJECTILE_MAP[v[2].lower()]: re.sub(r"^((?:[^,]*,){2}\s*)[^,]+", lambda m: m.group(1) + p, s))
        v = _lst(b, k)
        if len(v) > 3 and v[2].lower() in caps and v[3].isdigit() and int(v[3]) > caps[v[2].lower()]:
            b = _sub(b, k, lambda s, c=caps[v[2].lower()]: re.sub(r"^((?:[^,]*,){3}\s*)\d+", lambda m: m.group(1) + str(c), s))
    own = [x for x in _lst(b, "ownership")]
    b = _sub(b, "ownership", lambda v: ", ".join([fac] + (["slave"] if "slave" in own else [])))
    lines = [l for l in b.split("\n") if not re.match(r"(era \d|info_pic_dir|card_pic_dir|officer)\s", l)]
    i = next(i for i, l in enumerate(lines) if l.startswith("soldier"))
    if _get(b, "mount").lower() not in er.elephant_mounts():   # engine: elephant units may not have officers
        lines[i + 1:i + 1] = [f"officer          {o}" for o in officers]
    return "\n".join(lines).rstrip("\n") + "\n"


def plan(kind):
    P = json.load(open(PLAN, encoding="utf-8"))
    excluded = set(json.load(open(os.path.join(HERE, "excluded_skeletons.json"))))
    texts = {m.group(1).lower(): m.group(2) for m in re.finditer(r"(?m)^\{([^}]+)\}([^\r\n]*)", di._originals()[1])}
    ss_text = {m.group(1).lower(): m.group(2) for m in re.finditer(r"(?m)^\{([^}]+)\}([^\r\n]*)", open(TXT, encoding="utf-16").read())}
    ss_blocks = {}
    for b in re.split(r"(?=^type\s)", rd(EDU), flags=re.M):
        m = re.match(r"type\s+(.*?)\s*(;.*)?\r?$", b.split("\n")[0])
        if m:
            ss_blocks.setdefault(m.group(1), b)
    facs_all = mt.factions_all()
    X = {"units": [], "entries": [], "files": {}, "warnings": []}
    seen = set()
    T = ut.load() if os.path.exists(ut.OUT) else {}     # persisted templates (Ondonti's no longer exist live)
    for home in factions_for(kind, P):
        for e in P["factions"][home]["new"]:
            if e["dac_type"] in excluded:
                continue
            d = di.dac_unit(e["dac_type"])
            new_type, dic = "me_" + slug(e["dac_type"]), "me_" + slug(d["dictionary"])
            dic = OWN_DICTIONARY.get(new_type, dic)   # DaC reuses another unit's dictionary (camel_riders.py, 2026-11-25)
            fac = MOVES.get(new_type, home)
            stats = ms.stats_for(fac, e["role"], d["stats"], _dac_peers().get(d["slot"], [d["stats"]]), d["men"] or None)
            tier = ms.tier_of(d["stats"], _dac_peers().get(d["slot"], [d["stats"]]))
            if new_type in T and T[new_type]["faction"] == fac:
                v = T[new_type]
                tpl, tf, officers, tdic = v["template"], v["tf"], v["officers"], v["tdic"]
                tblock = ut.source_blocks(v["source"])[tpl]
            else:                                        # new, or moved to another faction: its own template there
                tpl, tf = _template(fac, e["role"], tier)
                officers = [l.split(None, 1)[1].strip() for l in ss_blocks[tpl].splitlines() if l.startswith("officer")]
                tdic, tblock = _get(ss_blocks[tpl], "dictionary"), ss_blocks[tpl]
            if fac in OFFICERS:
                officers = OFFICERS[fac]["mounted" if _lst(d["block"], "mount") else "foot"]
            officers = er.officers_fitting(officers, _get(d["block"], "mount"))
            import thorn_officers                       # DaC's flagless dorwin_flag bearer -> banner_thorns (2026-11-25)
            officers = thorn_officers.fix_officers(officers)
            block = unit_block(e["dac_type"], new_type, dic, fac, stats, officers, tblock)
            rl = [ut.copy_line(l, tpl, new_type, fac) for l in _edb_lines().get(tpl, [])]
            for model in [_lst(d["block"], "soldier")[0]] + d["look_models"]:
                name = "me_" + slug(model)
                if name not in seen:
                    seen.add(name)
                    X["entries"].append(di.model_entry(model, d["slot"], name, facs_all, X["files"], X["warnings"]))
            uc, ic = mi.card_paths(di.DAC_MOD, d["dictionary"], d["slot"])
            if not uc:
                uc = os.path.join(SD, "ui", "units", tf, f"#{tdic}.tga")
            if not ic:
                ic = os.path.join(SD, "ui", "unit_info", tf, f"{tdic}_info.tga")
            cards = {os.path.join(SD, "ui", "units", fac, f"#{dic}.tga"): uc,
                     os.path.join(SD, "ui", "unit_info", fac, f"{dic}_info.tga"): ic}
            name = e["name"]
            X["units"].append({"type": new_type, "dictionary": dic, "faction": fac, "dac_type": e["dac_type"], "name": name,
                               "role": e["role"], "tier": tier, "tf": tf, "officers": officers, "tdic": tdic,
                               "stats": stats, "block": block, "recruit_lines": rl, "template": tpl, "cards": cards,
                               "text": [(dic, name), (dic + "_descr", _renamed(texts.get(d["dictionary"].lower() + "_descr", ""), fac)),
                                        (dic + "_descr_short", _renamed(texts.get(d["dictionary"].lower() + "_descr_short", ""), fac))]})
    return X


def remove_units(types, dry=False):
    """Take already-applied me_ units out again: EDU block, recruit lines and text entries (models/cards stay)."""
    edu = rd(EDU)
    dics = []
    for b in re.split(r"(?=^type\s)", edu, flags=re.M):
        m = re.match(r"type\s+(\S+)", b)
        if m and m.group(1) in types:
            dics.append(_get(b, "dictionary"))
            edu = edu.replace(b, "", 1)
    lines = [l for l in rd(EDB).split("\n") if not any(f'"{t}"' in l for t in types)]
    t = open(TXT, encoding="utf-16", newline="").read()
    t = re.sub(r"(?m)^\{(" + "|".join(re.escape(d) for d in dics) + r")(_descr|_descr_short)?\}[^\r\n]*\r?\n", "", t) if dics else t
    print(f"remove: {len(dics)} units", "(dry)" if dry else "")
    if not dry:
        open(EDU, "w", encoding="latin-1", newline="").write(edu)
        open(EDB, "w", encoding="latin-1", newline="").write("\n".join(lines))
        open(TXT, "w", encoding="utf-16", newline="").write(t)


def role_of(u):
    return u["role"]


def tier_of_unit(u):
    return u["tier"]


def apply(kind, dry):
    X = plan(kind)
    from modeldb import parse
    have = {e["name"].lower() for e in parse(rd(os.path.join(SD, "unit_models", "battle_models.modeldb")))[2]}
    entries = [e for e in X["entries"] if e["name"].lower() not in have]
    edu = rd(EDU)
    existing = {m.group(1) for m in re.finditer(r"(?m)^type\s+(\S.*?)\s*$", edu)}
    dup = [u["type"] for u in X["units"] if u["type"] in existing]
    bad = di.dds_problems(X["files"])
    print(f"{kind}: units {len(X['units'])}, new models {len(entries)}, files {len(X['files'])}, already present {len(dup)}, "
          f"bad textures {len(bad)}, warnings {len(X['warnings'])}", "(dry)" if dry else "")
    if bad:
        raise SystemExit("bad texture files:\n  " + "\n  ".join(bad[:20]))
    if dry or dup:
        if dup:
            print("already applied:", dup[:5])
        return X
    os.makedirs(BACKUP, exist_ok=True)
    for p in (EDU, EDB, TXT):
        dst = os.path.join(BACKUP, f"{kind}__" + os.path.basename(p))
        if not os.path.exists(dst):
            shutil.copy2(p, dst)
    mi.install(entries, X["files"], BACKUP, False)
    nl = "\r\n" if "\r\n" in edu else "\n"
    edu = edu.rstrip("\r\n") + nl + nl + "".join(u["block"].replace("\n", nl) + nl for u in X["units"])
    open(EDU, "w", encoding="latin-1", newline="").write(edu)
    T = ut.load() if os.path.exists(ut.OUT) else {}     # recruit lines: one copy per template line, at ITS level
    T.update({u["type"]: {"faction": u["faction"], "template": u["template"], "tf": u["tf"], "officers": u["officers"],
                          "tdic": u["tdic"], "source": "live"} for u in X["units"]})
    json.dump(T, open(ut.OUT, "w", encoding="utf-8"), indent=1)
    ut.fix_edb(T)
    t = open(TXT, encoding="utf-16", newline="").read()
    t = t.rstrip("\r\n") + "\r\n" + "".join("{" + k + "}" + v + "\r\n" for u in X["units"] for k, v in u["text"])
    open(TXT, "w", encoding="utf-16", newline="").write(t)
    for u in X["units"]:
        for dst, src in u["cards"].items():
            if src and os.path.exists(src):
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)
    print("applied")
    return X


def refresh(kind, dry):
    """Rewrite already-applied unit blocks of this kind to the current plan (recruit lines, text and cards untouched)."""
    X = plan(kind)
    edu = rd(EDU)
    nl = "\r\n" if "\r\n" in edu else "\n"
    blocks = {}
    for b in re.split(r"(?=^type\s)", edu, flags=re.M):
        m = re.match(r"type\s+(\S+)", b)
        if m:
            blocks.setdefault(m.group(1), b)
    n = 0
    for u in X["units"]:
        cur = blocks.get(u["type"])
        if cur is None:
            continue
        want = u["block"]
        if "general_unit" in _lst(cur, "attributes") and "general_unit" not in _lst(want, "attributes"):
            want = _sub(want, "attributes", lambda v: v.rstrip() + ", general_unit")   # set later (ondonti_swap)
        want = want.rstrip("\n").replace("\n", nl) + cur[len(cur.rstrip("\r\n")):]
        if want != cur:
            edu = edu.replace(cur, want, 1)
            n += 1
    T = ut.load() if os.path.exists(ut.OUT) else {}
    moved = [u for u in X["units"] if u["type"] in T and T[u["type"]]["faction"] != u["faction"]]
    print(f"refresh {kind}: {n} blocks rewritten, {len(moved)} units moved to another faction", "(dry)" if dry else "")
    if not dry:
        open(EDU, "w", encoding="latin-1", newline="").write(edu)
        if moved:                                        # their recruit lines + cards follow them (MOVES)
            for u in moved:
                T[u["type"]] = {"faction": u["faction"], "template": u["template"], "tf": u["tf"], "officers": u["officers"],
                                "tdic": u["tdic"], "source": "live"}
                for dst, src in u["cards"].items():
                    if src and os.path.exists(src) and not os.path.exists(dst):
                        os.makedirs(os.path.dirname(dst), exist_ok=True)
                        shutil.copy2(src, dst)
            json.dump(T, open(ut.OUT, "w", encoding="utf-8"), indent=1)
            ut.fix_edb(T)


if __name__ == "__main__":
    kind = sys.argv[sys.argv.index("--factions") + 1]
    if "--refresh" in sys.argv:
        refresh(kind, "--dry" in sys.argv)
    else:
        apply(kind, "--dry" in sys.argv)
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
