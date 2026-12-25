"""Native Protectorate units (plan Task 10, 2026-11-23; spec docs/features/2026-11-23-europa-protectorates-design.md B).
usage: python protectorate_build.py [--dry]     backup: data/_backup_protectorates_2026-11-23

From protectorate_rosters.json (medm_native_tables.build()): one EDU unit per filled slot, Commonwealth-only.
- Name: "<demonym> <slot role>" (unique per nation; the units doc names repeat when slots share a source).
- Model: the MEDM unit (by display name, the one the nation's MEDM slot owns) -> soldier + armour models, textured
  from the nation's MEDM slot (fallback slave/merc); halberd/pike slots converted (polearm_swap); reuse slots
  share the source slot's models.
- Template: the first CW unit of the same role + tier (cw_tiers order): EDU block (projectile, mount, sounds) and its
  Commonwealth recruit lines (buildings, levels, tier gates); school_<x> -> prot_<nation>. Lines go BEFORE each level's
  school-boon block (school_boon_data.nut) so that check still holds.
- Stats = ep_common.cw_average(role, tier). Officers: country flag, banner_europa, bearer_knight_s_poland.
- No Renaissance (ren_*) model is reused: the protectorate units ARE the selected units, rebuilt per nation slot."""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
INCLUDE_ME = True      # ME plan 4b: protectorate_data() also writes the Middle-earth peoples (me_protectorates --revert sets False)
INCLUDE_TW = True                                     # TESTWUP regional nations (2026-11-27)
INCLUDE_RB = None                                     # regional batch: 14 new nations (regional_batch/rules, 2026-11-28);
RB_MANIFEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "regional_batch", "manifest.json")


def _rb_on():
    """None = follow the regional batch manifest (its edb area applied?), so a regeneration by any other tool after
    `--edb --remove` leaves the 14 nations out (final review 2026-11-29); True/False forces it (edb.py does)"""
    if INCLUDE_RB is not None:
        return INCLUDE_RB
    try:
        return bool(json.load(open(RB_MANIFEST, encoding="utf-8")).get("edb"))
    except (OSError, ValueError):
        return False
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "unit_models"))
from ep_common import cw_average, slug, ROLE_FALLBACK
from cw_tiers import TIERS, GATES
from country_flags import PROTECTORATES as FLAG_KEY
from europa_mercs import _set_nums

SS = os.path.abspath(os.path.join(HERE, ".."))
SD = os.path.join(SS, "data")
MD = os.path.join(os.path.dirname(os.path.dirname(SS)), "UnitLibrary", "MEDM_1185", "data")
BK = os.path.join(SD, "_backup_protectorates_2026-11-23")
DEST = "unit_models/_Units/protectorates"
FACS = ["commonwealth", "slave", "merc"]
TIER = {"Militia": "militia", "Professional": "prof", "Elite": "elite"}
rd = lambda p, e="latin-1": open(p, encoding=e, newline="").read()
model_name = lambda model, slot: f"prot_{slug(model)}_{slug(slot)}"


def _medm_index():
    disp = {}
    for m in re.finditer(r"\{([^}]+)\}([^\r\n]*)", rd(os.path.join(MD, "text", "export_units.txt"), "utf-16")):
        k = m.group(1).strip().lower()
        if not k.endswith(("_descr", "_descr_short")):
            disp.setdefault(k, m.group(2).strip())
    idx = {}
    for b in re.split(r"\r?\n(?=type\s)", rd(os.path.join(MD, "export_descr_unit.txt"))):
        if not re.match(r"type\s", b):
            continue
        dic = (re.search(r"(?m)^dictionary\s+(\S+)", b) or [0, ""])[1]
        key = re.sub(r"\s+", " ", disp.get(dic.lower()) or re.match(r"type\s+(.*?)\s*$", b.split("\n")[0]).group(1)).strip()
        idx.setdefault(key, []).append((dic, b))
    return idx


def _medm_unit(idx, display, slot):
    """(MEDM dictionary, [models]) of the MEDM unit shown as `display` that the slot owns (first one otherwise)."""
    cands = idx[display]
    own = lambda b: [x.strip() for x in (re.search(r"(?m)^ownership\s+([^;\r\n]*)", b) or [0, ""])[1].split(",")]
    dic, b = next(((d, b) for d, b in cands if slot in own(b)), cands[0])
    sol = re.search(r"(?m)^soldier\s+([^,\r\n]+)", b).group(1).strip()
    ug = [x.strip() for x in (re.search(r"(?m)^armour_ug_models\s+([^;\r\n]*)", b) or [0, ""])[1].split(",") if x.strip()]
    proj = re.search(r"(?m)^stat_pri\s+[^,]*,[^,]*,\s*([^,\s]+)", b).group(1).lower()
    return dic, list(dict.fromkeys(ug or [sol])), proj


def _role_and_label(slot, kind, proj):
    s = slot.lower()
    if "halberd" in s:
        return "halberd", slot.replace("Halberdiers", "Halberds").replace(" (opt)", "")
    if "pike" in s:
        return "spear", "Heavy Pikes" if s.startswith("heavy") else "Pikes"
    if "mounted ranged" in s:
        return "cav_missile", "Mounted " + ("Crossbows" if "crossbow" in proj or "bolt" in proj else "Archers")
    if "cavalry" in s:
        return "cav", "Heavy Lancers" if "lance" in s else ("Heavy Horse" if s.startswith("heavy") else slot.split()[0] + " Horse")
    if "spearmen" in s:
        return "spear", slot.split()[0] + " Spears"
    if "swords" in s:
        return "sword", slot
    rng = "xbow" if ("crossbow" in proj or "bolt" in proj) else "bow"
    word = "Crossbows" if rng == "xbow" else "Archers"
    return rng, {"light": "Light ", "medium": "", "elite": "Heavy "}[s.split()[0]] + word


def _templates(edu):
    B = {re.match(r"type\s+(.*?)\s*$", b.split("\n")[0]).group(1): b for b in re.split(r"\r?\n(?=type\s)", edu) if re.match(r"type\s", b)}
    out = {}
    for tier in ("militia", "prof", "elite"):
        for role in ("sword", "spear", "halberd", "bow", "xbow", "gun", "cav", "cav_missile"):
            for r in [role] + ROLE_FALLBACK.get(role, []):
                t = next((t for t, (s, rr, ti) in TIERS.items() if rr == r and ti == tier and t in B), None)
                if t:
                    out[(role, tier)] = (t, B[t]); break
    return out, B


def _edb_caps(lines):
    caps, bname, lname, cur = [], None, None, None
    for i, l in enumerate(lines):
        m = re.match(r"^building\s+(\S+)", l)
        if m:
            bname = m.group(1); continue
        m = re.match(r"^\s+(\w+)\s+(?:city|castle)\b", l)
        if m and bname and not l.strip().startswith(("recruit", "requires")):
            lname = m.group(1); continue
        if re.match(r"^\s*capability\s*$", l):
            cur = {"b": bname, "l": lname, "rec": []}; caps.append(cur); continue
        if cur is not None and re.match(r'^\s*recruit_pool\s+"', l):
            cur["rec"].append(i)
    return caps


def _boon_n():
    bd = rd(os.path.join(SS, "script", "ss63", "school_boon_data.nut"), "utf-8")
    return {(m.group(1), m.group(3)): re.findall(r'\["([^"]+)"', m.group(4))
            for m in re.finditer(r'\{ chain = "([^"]+)", level = (\d+), name = "([^"]+)", units = \[(.*?)\] \}\s*$', bd, re.M)}


def plan():
    R = json.load(open(os.path.join(HERE, "protectorate_rosters.json"), encoding="utf-8"))["nations"]
    edu = rd(os.path.join(SD, "export_descr_unit.txt"))
    nl = "\r\n" if "\r\n" in edu else "\n"
    T, B = _templates(edu)
    global EXISTING
    EXISTING = set(re.findall(r"(?m)^type\s+(.*?)\s*$", edu.split("; ===== Native Protectorate units")[0]))
    idx = _medm_index()
    units, by_slot = [], {}
    for nation in sorted(R):
        v = R[nation]; nid, dem, mslot = v["id"], v["demonym"], v["medm_slot"]
        for s in v["slots"]:
            if s["name"] == "—":
                continue
            tier = TIER[s["tier"]]
            dic, models, proj = _medm_unit(idx, s["medm_source"], mslot)
            role, label = _role_and_label(s["slot"], s["kind"], proj)
            ty = f"{dem} Noble Court" if s["medm_source"] == "General's Bodyguard" else f"{dem} {label}"
            if ty in (u["type"] for u in units):
                ty = f"{ty} ({s['tier']})"
            if ty in EXISTING:                           # EDU ids must be unique (2026-11-23: HRE "Imperial Archers")
                ty = f"{ty} ({nation})"
            src_models = [model_name(m, mslot) for m in models]
            if s["reuse_of"]:
                ref = by_slot.get((nid, s["reuse_of"]))
                if ref:
                    src_models = ref["src_models"]
            final = [m + (f"_{s['convert']}" if s["convert"] else "") for m in src_models]
            tname, tb = T[(role, tier)]
            lv = re.search(r"(?m)^armour_ug_levels\s+([^;\r\n]*)", tb).group(1).split(",")
            final = (final + [final[-1]] * len(lv))[:len(lv)]
            b = re.sub(r"(?m)^type\s+.*$", f"type             {ty}", tb, count=1)
            dic_new = "Prot_" + re.sub(r"[^A-Za-z0-9]+", "_", ty).strip("_")
            b = re.sub(r"(?m)^dictionary\s+.*$", f"dictionary       {dic_new}      ; {ty} (native protectorate)", b, count=1)
            b = re.sub(r"(?m)^(soldier\s+)[^,]+", lambda m: m.group(1) + final[0], b, count=1)
            b = re.sub(r"(?m)^officer\s+[^\r\n]*\r?\n", "", b)
            b = re.sub(r"(?m)^(soldier\s+[^\r\n]*\r?\n)", lambda m: m.group(1) + "".join(
                f"officer          {o}{nl}" for o in (f"flag_knightfit_{FLAG_KEY[nid]}", "banner_europa", "bearer_knight_s_poland")), b, count=1)
            b = re.sub(r"(?m)^ownership\s+.*$", "ownership        commonwealth, slave", b, count=1)
            b = re.sub(r"(?m)^armour_ug_models\s+.*$", "armour_ug_models " + ", ".join(final), b, count=1)
            if s["convert"] == "pike" or "pike" in s["slot"].lower():
                b = re.sub(r"(?m)^(attributes\s+)([^;\r\n]*)", lambda m: m.group(1) + m.group(2).rstrip() +
                           ("" if "pike" in m.group(2) else ", pike"), b, count=1)
            st = cw_average(role, tier)
            for key, iv in (("stat_pri", [(0, st["atk"]), (1, st["chg"])]), ("stat_pri_armour", [(0, st["arm"]), (1, st["dfn"])]),
                            ("stat_mental", [(0, st["mor"])])):
                b = re.sub(r"(?m)^%s\s+[^\r\n]*" % key, lambda mm: _set_nums(mm.group(0), iv), b, count=1)
            u = dict(type=ty, dic=dic_new, nation=nation, nation_id=nid, demonym=dem, tier=tier, role=role, slot=s["slot"],
                     medm_dic=dic, medm_slot=mslot, models=models, src_models=src_models, final=final, convert=s["convert"],
                     template=tname, edu=b.rstrip("\r\n"))
            units.append(u); by_slot[(nid, s["name"])] = u
    # ---- EDB ----
    edb = rd(os.path.join(SD, "export_descr_buildings.txt"))
    lines = edb.split("\n")
    caps, boon = _edb_caps(lines), _boon_n()
    by_unit = {}
    for c in caps:
        for i in c["rec"]:
            m = re.match(r'^(\s*recruit_pool\s+)"([^"]+)"(.*)$', lines[i].rstrip("\r"))
            by_unit.setdefault(m.group(2), []).append((c, m.group(1), m.group(3)))
    insert = {}
    for u in units:
        for c, pre, rest in by_unit.get(u["template"], []):
            if "commonwealth" not in rest or not re.search(r"hidden_resource school_\w+", rest):
                continue
            new = re.sub(r"hidden_resource school_\w+", f"hidden_resource prot_{u['nation_id']}", rest)
            n = len(boon.get((c["b"], c["l"]), []))
            at = c["rec"][len(c["rec"]) - n] if n else c["rec"][-1] + 1
            insert.setdefault(at, []).append(f'{pre}"{u["type"]}"{new}')
    out = []
    for i, l in enumerate(lines):
        for x in insert.get(i, []):
            out.append(x + ("\r" if l.endswith("\r") else ""))
        out.append(l)
    edb2 = "\n".join(out)
    res = sorted({f"prot_{u['nation_id']}" for u in units})
    m = re.search(r"(?m)^hidden_resources[^\r\n]*", edb2)
    have = m.group(0).split()
    add = [r for r in res if r not in have]
    edb2 = edb2[:m.end()] + "".join(" " + r for r in add) + edb2[m.end():]
    # boon check
    lines2 = edb2.split("\n")
    names = lambda c: [re.match(r'^\s*recruit_pool\s+"([^"]+)"', lines2[i]).group(1) for i in c["rec"]]
    caps2 = {(c["b"], c["l"]): names(c) for c in _edb_caps(lines2)}
    bad = sum(1 for k, want in boon.items() if want and caps2.get(k, [])[len(caps2.get(k, [])) - len(want):] != want)
    return {"units": units, "edb": edb2, "resources": res, "boon_mismatches": bad,
            "edu_tail": nl + nl + "; ===== Native Protectorate units (protectorate_build.py, 2026-11-23) =====" + nl +
            (nl + nl).join(u["edu"] for u in units) + nl + nl, "rosters": R}


NO_SEC = "stat_sec         0, 0, no, 0, 0, no, melee_simple, blunt, none, 0, 1"


def fix_secondary(edu_text, E):
    """Units whose model mount has no secondary skeleton get no secondary weapon (else the engine asserts
    'Missing skeleton for secondary weapon'). E = modeldb entries by lower-case name."""
    def one(b):
        if not re.match(r"type\s", b):
            return b
        models = [m.strip().lower() for m in re.search(r"(?m)^armour_ug_models\s+([^;\r\n]*)", b).group(1).split(",")]
        if not any(E[m]["mounts"] and not E[m]["mounts"][0]["sskel"] for m in models if m in E):
            return b
        b = re.sub(r"(?m)^stat_sec\s+[^\r\n]*", NO_SEC, b, count=1)
        return re.sub(r"(?m)^stat_sec_attr\s+[^\r\n]*", "stat_sec_attr    no", b, count=1)
    return "".join(one(b) for b in re.split(r"(\r?\n(?=type\s))", edu_text))


def protectorate_data(P):
    rt = rd(os.path.join(SS, "script", "ss63", "realm_data.nut"), "utf-8")
    rid = {m.group(2): m.group(1) for m in re.finditer(r'\{ id = "([^"]+)", name = "([^"]+)"', rt)}
    lines = ["// GENERATED by _session_tools/protectorate_build.py - do not edit by hand.",
             "// nations: protectorate nation id -> label (demonym), title, hidden resource, realm region ids.",
             "// regionNation: realm region id -> nation id (the only regions that offer the native school).", "return {", "  nations = {"]
    rn = []
    for nation, v in sorted(P["rosters"].items()):
        regs = [rid[r] for r in v["regions"]]
        rn += [(r, v["id"]) for r in regs]
        lines.append(f'    {v["id"]} = {{ label = "{v["demonym"]}", title = "{v["demonym"]} Protectorate", res = "prot_{v["id"]}", '
                     f'regions = [{", ".join(chr(34) + r + chr(34) for r in regs)}] }}')
    if INCLUDE_ME:                                    # ME plan 4b: the 17 Middle-earth peoples (me_build/me_prot_roster)
        try:
            sys.path.insert(0, os.path.join(HERE, "me_build"))
            import me_prot_roster
        except ImportError:
            me_prot_roster = None
        for n in (me_prot_roster.nations() if me_prot_roster else []):
            rn += [(r, n["id"]) for r in n["regions"]]
            lines.append(f'    {n["id"]} = {{ label = "{n["label"]}", title = "{n["title"]}", res = "{n["res"]}", '
                         f'regions = [{", ".join(chr(34) + r + chr(34) for r in n["regions"])}] }}')
    if INCLUDE_TW:                                    # TESTWUP phase 3 (2026-11-27): 4 regional nations (tw_build/tw_groups)
        sys.path.insert(0, os.path.join(HERE, "tw_build"))
        import tw_groups
        for gid, g in tw_groups.GROUPS.items():
            if g["kind"] != "regional":
                continue
            rn += [(r, gid) for r in g["regions"]]
            lines.append(f'    {gid} = {{ label = "{g["nation"]}", title = "{g["nation"]} Regiments", res = "{g["res"]}", '
                         f'regions = [{", ".join(chr(34) + r + chr(34) for r in g["regions"])}] }}')
    if _rb_on():                                      # regional batch (2026-11-28): the 14 new nations (regional_batch/rules)
        from regional_batch import rules as rb_rules
        for n in rb_rules.NATIONS:
            if n["kind"] != "new":
                continue
            regs = [rid[r] for r in n["realms"]]
            rn += [(r, n["id"]) for r in regs]
            lines.append(f'    {n["id"]} = {{ label = "{n["label"]}", title = "{n["label"]} Protectorate", res = "prot_{n["id"]}", '
                         f'regions = [{", ".join(chr(34) + r + chr(34) for r in regs)}] }}')
    lines += ["  }", "  regionNation = {"] + [f'    ["{r}"] = "{n}",' for r, n in rn] + ["  }", "}", ""]   # [k] = v slots need commas
    return "\n".join(lines)


def main(dry):
    import medm_import as mi
    P = plan()
    print(f"units {len(P['units'])}, resources {len(P['resources'])}, boon mismatches {P['boon_mismatches']}")
    assert P["boon_mismatches"] == 0
    files, warn, entries, seen = {}, [], [], set()
    for u in P["units"]:
        for m, nm in zip(u["models"], u["src_models"]):
            if nm.startswith("prot_") and nm not in seen and model_name(m, u["medm_slot"]) == nm:
                seen.add(nm); entries.append(mi.import_model("MEDM_1185", m, u["medm_slot"], nm, FACS, DEST, files, warn))
    from modeldb import parse
    have = {e["name"].lower() for e in parse(rd(os.path.join(SD, "unit_models", "battle_models.modeldb")))[2]}
    entries = [e for e in entries if e["name"].lower() not in have]
    print(f"models to import {len(entries)}; texture fallbacks/shadows {len(warn)}")
    print(f"modeldb -> {mi.install(entries, files, BK, dry)}")
    if dry:
        print("DRY RUN"); return
    import polearm_swap
    stage, custom = os.path.join(BK, "stage"), os.path.join(SD, "unit_models", "_Units", "ss63_custom")
    E = {e["name"]: e for e in parse(rd(os.path.join(SD, "unit_models", "battle_models.modeldb")))[2]}
    conv = []
    for u in P["units"]:
        for src in (u["src_models"] if u["convert"] else []):
            out = f"{src}_{u['convert']}"
            if out in E or any(e["name"] == out for e in conv):
                continue
            man = polearm_swap.convert(src, u["convert"], out, stage, faction="commonwealth")
            for f in os.listdir(stage):
                if f.startswith(out):
                    shutil.copy2(os.path.join(stage, f), os.path.join(custom, f))
            conv.append({"name": out, "flag": E[src]["flag"], "lods": [(man["mesh"], 1000000)],
                         "tex": [(f, man["body"][0], man["body"][1], "") for f in FACS],
                         "att": [(f, man["att"][0], man["att"][1], 0) for f in FACS], "mounts": [man["mount"]], "torch": E[src]["torch"]})
    if conv:
        print("converted", len(conv), "->", mi.install(conv, {}, BK, False))
    targets = [(os.path.join(SD, "export_descr_unit.txt"), "latin-1"), (os.path.join(SD, "export_descr_buildings.txt"), "latin-1"),
               (os.path.join(SD, "text", "export_units.txt"), "utf-16"), (os.path.join(SS, "script", "ss63", "protectorate_data.nut"), "utf-8")]
    for p, e in targets:
        b = os.path.join(BK, os.path.basename(p))
        if os.path.exists(p) and not os.path.exists(b):
            shutil.copy2(p, b)
    edu_now = rd(targets[0][0])                          # read BEFORE opening for write: open("w") truncates first
    E_all = {e["name"].lower(): e for e in parse(rd(os.path.join(SD, "unit_models", "battle_models.modeldb")))[2]}
    open(targets[0][0], "w", encoding="latin-1", newline="").write(edu_now.rstrip("\r\n") + fix_secondary(P["edu_tail"], E_all))
    open(targets[1][0], "w", encoding="latin-1", newline="").write(P["edb"])
    t = rd(targets[2][0], "utf-16")
    tw = {"militia": "militia", "prof": "professional", "elite": "elite"}
    add = []
    for u in P["units"]:
        add += [f"{{{u['dic']}}}{u['type']}", f"{{{u['dic']}_descr}}{u['demonym']} {tw[u['tier']]} regiment, raised only in the region where its foreign legion has its headquarters.",
                f"{{{u['dic']}_descr_short}}{u['demonym']} {tw[u['tier']]} regiment (foreign legion)."]
    open(targets[2][0], "w", encoding="utf-16", newline="").write(t.rstrip("\r\n") + "\n" + "\n".join(add) + "\n")
    open(targets[3][0], "w", encoding="utf-8", newline="\n").write(protectorate_data(P))
    nocard = 0
    for u in P["units"]:
        uc, ic = mi.card_paths("MEDM_1185", u["medm_dic"], u["medm_slot"])
        for src, sub, pat in ((uc, "units", "#%s.tga"), (ic, "unit_info", "%s_info.tga")):
            if src:
                # mercenary_unit units read cards from ui/units/mercs + ui/unit_info/merc, not the faction folder
                for fold in ("commonwealth", "mercs" if sub == "units" else "merc"):
                    shutil.copy2(src, os.path.join(SD, "ui", sub, fold, pat % u["dic"]))
            else:
                nocard += 1
    json.dump([], open(os.path.join(HERE, "protectorate_kept_ren.json"), "w"))
    print(f"written; cards missing {nocard}; backup {BK}")


if __name__ == "__main__":
    main("--dry" in sys.argv)
