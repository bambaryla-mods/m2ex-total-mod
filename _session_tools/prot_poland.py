"""Poland as the 29th regional nation (2026-11-26; secondary castles design goal 7, plan Task 8).
usage: python prot_poland.py [--dry | --apply]

The 10 MEDM units only Poland holds were PARKED in medm_native_tables.py (2026-11-23). This adds ONE nation to the
protectorate set without touching the other 28 (protectorate_build.py rebuilds every nation and appends their EDU
blocks again, so it is not re-run): the Polish roster is taken from medm_native_tables with Poland unparked, its slots
re-pointed at the parked units (SLOT_PICKS), then protectorate_build's own plan() builds only Poland: EDU blocks, MEDM
models, recruit lines beside the Commonwealth templates (castle_keep.py then moves them into the Keep), text, cards,
hidden resource prot_poland and protectorate_data.nut (all nations). Regions: Prussia, Greater Poland, Lesser Poland
(the realm regions holding the 8 legion = "Polonia" provinces). Officer: the Kingdom of Poland flag
(flag_knight_kingdom_poland) instead of a flag_knightfit_<key> model, then banner_europa + the small Polish bearer.
Refuses to run twice (EDU marker). Backup: data/_backup_castles_2026-11-26/poland/.
After --apply: python castle_keep.py --apply, then the rest of the EDB re-run order.
"""
import json, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "unit_models"))
SS = os.path.dirname(HERE)
SD = os.path.join(SS, "data")
ROSTERS = os.path.join(HERE, "protectorate_rosters.json")
BK = os.path.join(SD, "_backup_castles_2026-11-26", "poland")
MARK = "; ===== Poland regional units (prot_poland.py, 2026-11-26) ====="
REGIONS = ["Prussia", "Greater Poland", "Lesser Poland"]
OFFICER = "flag_knight_kingdom_poland"
# slot -> MEDM source (None = empty); everything else stays as medm_native_tables filled it
SLOT_PICKS = {
    ("Militia", "Light Swords"): "Light Infantry",
    ("Militia", "Light Archers"): "Baltic Hunters",
    ("Militia", "Light Cavalry"): "Piast Nobles",
    ("Professional", "Medium Swords"): "Samogitia Heavy Infantry",
    ("Professional", "Medium Cavalry"): "Polish Retainers",
    ("Professional", "Medium Archers or Crossbows"): "Latin Crossbowmen",
    ("Professional", "Medium Mounted Ranged"): "Strzelcy",
    ("Elite", "Heavy Cavalry (maces or swords)"): "Polish Knights",
}


def poland_roster():
    src = open(os.path.join(HERE, "medm_native_tables.py"), encoding="utf-8").read()
    src = src.replace('PARK_FACS = {"Poland"}', "PARK_FACS = set()")
    src = src.replace('    "Jerusalem": ["Judea"],\n}', '    "Jerusalem": ["Judea"], "Poland": ' + json.dumps(REGIONS) + ',\n}')
    assert '"Poland": ["Prussia"' in src, "NATIVE_REGIONS anchor moved"
    src = src.split('if __name__ == "__main__":')[0]
    ns = {"__name__": "medm_poland", "__file__": os.path.join(HERE, "medm_native_tables.py")}
    argv, sys.argv = sys.argv, ["medm_native_tables.py"]
    try:
        exec(compile(src, "medm_poland", "exec"), ns)
    finally:
        sys.argv = argv
    p = ns["build"]()["nations"]["Poland"]
    kinds = {x["src"]: x["kind"] for x in ns["pool_for"]("Poland")}
    for s in p["slots"]:
        pick = SLOT_PICKS.get((s["tier"], s["slot"]))
        if pick is None:
            continue
        assert pick in kinds, f"{pick} is not in Poland's MEDM pool"
        s.update(medm_source=pick, kind=kinds[pick], convert=None, reuse_of=None, note="parked Polish unit (2026-11-26)",
                 name=f"Polish {pick}")
    # a reuse whose source slot was re-pointed would copy the wrong model: drop the link
    names = {s["name"] for s in p["slots"]}
    for s in p["slots"]:
        if s["reuse_of"] and s["reuse_of"] not in names:
            s["reuse_of"] = None
    return p


def main(mode):
    import protectorate_build as PB
    R = json.load(open(ROSTERS, encoding="utf-8"))
    pol = R["nations"].get("Poland") or poland_roster()
    print(f"Poland roster: {sum(1 for s in pol['slots'] if s['name'] != '—')} slots, regions {pol['regions']}")
    for s in pol["slots"]:
        print(f"  {s['tier']:12} {s['slot']:34} {s['medm_source'] or '-':28} {s['kind']} {s['convert'] or ''}")
    edu_path = os.path.join(SD, "export_descr_unit.txt")
    if MARK in PB.rd(edu_path):
        print("Poland is already built (EDU marker found); nothing to do")
        return 0
    # plan() for Poland alone: its json.load sees only the Polish roster
    real_load = PB.json.load

    class _J:
        @staticmethod
        def load(f, **kw):
            d = real_load(f, **kw)
            if isinstance(d, dict) and "nations" in d and getattr(f, "name", "").endswith("protectorate_rosters.json"):
                return {"nations": {"Poland": pol}}
            return d
        dump = staticmethod(json.dump)
    PB.json = _J
    PB.FLAG_KEY = dict(PB.FLAG_KEY, poland="kingdom_poland")
    P = PB.plan()
    PB.json = json
    for u in P["units"]:
        u["edu"] = u["edu"].replace("flag_knightfit_kingdom_poland", OFFICER)
    print(f"units {len(P['units'])}: " + ", ".join(f"{u['type']} [{u['tier']}]" for u in P["units"]))
    print(f"resources {P['resources']}, boon mismatches {P['boon_mismatches']}")
    if mode != "--apply":
        print("DRY RUN")
        return 0
    assert P["boon_mismatches"] == 0
    import medm_import as mi
    from modeldb import parse
    os.makedirs(BK, exist_ok=True)
    targets = [edu_path, os.path.join(SD, "export_descr_buildings.txt"), os.path.join(SD, "text", "export_units.txt"),
               os.path.join(SS, "script", "ss63", "protectorate_data.nut"), ROSTERS,
               os.path.join(SD, "unit_models", "battle_models.modeldb")]
    for p in targets:
        if not os.path.exists(os.path.join(BK, os.path.basename(p))):
            shutil.copy2(p, BK)
    files, warn, entries, seen = {}, [], [], set()
    for u in P["units"]:
        for m, nm in zip(u["models"], u["src_models"]):
            if nm.startswith("prot_") and nm not in seen and PB.model_name(m, u["medm_slot"]) == nm:
                seen.add(nm)
                entries.append(mi.import_model("MEDM_1185", m, u["medm_slot"], nm, PB.FACS, PB.DEST, files, warn))
    have = {e["name"].lower() for e in parse(PB.rd(targets[5]))[2]}
    entries = [e for e in entries if e["name"].lower() not in have]
    print(f"models to import {len(entries)}; warnings {len(warn)}")
    print(f"modeldb -> {mi.install(entries, files, BK, False)}")
    import polearm_swap
    stage, custom = os.path.join(BK, "stage"), os.path.join(SD, "unit_models", "_Units", "ss63_custom")
    os.makedirs(stage, exist_ok=True)
    E = {e["name"]: e for e in parse(PB.rd(targets[5]))[2]}
    conv, failed = [], set()
    for u in P["units"]:
        for src in (u["src_models"] if u["convert"] else []):
            out = f"{src}_{u['convert']}"
            if out in E or any(e["name"] == out for e in conv):
                continue
            try:
                man = polearm_swap.convert(src, u["convert"], out, stage, faction="commonwealth")
            except Exception as ex:          # e.g. a MEDM attachment texture SS6.3 does not have: the unit is left out
                print(f"  conversion {out} failed ({ex}); dropping {u['type']}")
                failed.add(u["type"])
                continue
            for f in os.listdir(stage):
                if f.startswith(out):
                    shutil.copy2(os.path.join(stage, f), os.path.join(custom, f))
            conv.append({"name": out, "flag": E[src]["flag"], "lods": [(man["mesh"], 1000000)],
                         "tex": [(f, man["body"][0], man["body"][1], "") for f in PB.FACS],
                         "att": [(f, man["att"][0], man["att"][1], 0) for f in PB.FACS], "mounts": [man["mount"]], "torch": E[src]["torch"]})
    if conv:
        print("converted", len(conv), "->", mi.install(conv, {}, BK, False))
    if failed:
        P["units"] = [u for u in P["units"] if u["type"] not in failed]
        P["edb"] = re.sub(r'(?m)^[^\n]*recruit_pool\s+"(' + "|".join(re.escape(t) for t in failed) + r')"[^\n]*\n', "", P["edb"])
        print(f"dropped {sorted(failed)}; {len(P['units'])} units left")
    edu_now = PB.rd(edu_path)
    E_all = {e["name"].lower(): e for e in parse(PB.rd(targets[5]))[2]}
    nl = "\r\n" if "\r\n" in edu_now else "\n"
    tail = nl + nl + MARK + nl + (nl + nl).join(u["edu"] for u in P["units"]) + nl + nl
    open(edu_path, "w", encoding="latin-1", newline="").write(edu_now.rstrip("\r\n") + PB.fix_secondary(tail, E_all))
    open(targets[1], "w", encoding="latin-1", newline="").write(P["edb"])
    t = PB.rd(targets[2], "utf-16")
    tw = {"militia": "militia", "prof": "professional", "elite": "elite"}
    add = []
    for u in P["units"]:
        add += [f"{{{u['dic']}}}{u['type']}", f"{{{u['dic']}_descr}}Polish {tw[u['tier']]} regiment, raised only in the castles of the Polish lands.",
                f"{{{u['dic']}_descr_short}}Polish {tw[u['tier']]} regiment (regional)."]
    open(targets[2], "w", encoding="utf-16", newline="").write(t.rstrip("\r\n") + "\n" + "\n".join(add) + "\n")
    R["nations"]["Poland"] = pol
    json.dump(R, open(ROSTERS, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    open(targets[3], "w", encoding="utf-8", newline="\n").write(PB.protectorate_data({"rosters": R["nations"]}))
    nocard = 0
    for u in P["units"]:
        uc, ic = mi.card_paths("MEDM_1185", u["medm_dic"], u["medm_slot"])
        for src, sub, pat in ((uc, "units", "#%s.tga"), (ic, "unit_info", "%s_info.tga")):
            if src:
                for fold in ("commonwealth", "mercs" if sub == "units" else "merc"):
                    shutil.copy2(src, os.path.join(SD, "ui", sub, fold, pat % u["dic"]))
            else:
                nocard += 1
    print(f"written; cards missing {nocard}; backup {BK}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "--dry"))
