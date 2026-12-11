"""Each me_ unit's TEMPLATE, persisted (plan 1 final-review fix, 2026-11-24). The template is the existing unit a new
unit copies its recruit lines, officers and fallback cards from (build_new_units._template). Ondonti's templates were
deleted by ondonti_swap, so theirs are computed against the pre-import backup ('ondonti_backup' source).
usage: python unit_templates.py            -> unit_templates.json (checked against the recruit lines already in the EDB)
       python unit_templates.py --fix-edb  -> every me_ recruit line rebuilt: one copy per template line, at that line's
                                              own building level (backup data/_backup_me_review_2026-11-24)"""
import os, re, sys, json, shutil, tempfile, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
SS = os.path.abspath(os.path.join(HERE, "..", ".."))
SD = os.path.join(SS, "data")
EDU, EDB = os.path.join(SD, "export_descr_unit.txt"), os.path.join(SD, "export_descr_buildings.txt")
OUT = os.path.join(HERE, "unit_templates.json")
UB = os.path.join(SD, "_backup_me_units_2026-11-24")
SOURCES = {"live": (EDU, EDB), "ondonti_backup": (os.path.join(UB, "ondonti__export_descr_unit.txt"),
                                                  os.path.join(UB, "ondonti__export_descr_buildings.txt"))}
BACKUP = os.path.join(SD, "_backup_me_review_2026-11-24")
rd = lambda p: open(p, encoding="latin-1", newline="").read()
RP = re.compile(r'\s*recruit_pool\s+"([^"]+)"')


def load():
    return json.load(open(OUT, encoding="utf-8"))


def slots(lines):
    """[(key, type, line)] for every recruit_pool line; key = (building, n) = the n-th capability block (= level) of
    that building. Keys do not move when recruit lines are added or removed."""
    out, bld, n = [], None, -1
    for l in lines:
        m = re.match(r"building\s+(\S+)", l)
        if m:
            bld, n = m.group(1), -1
        if re.match(r"\s*capability\s*$", l):
            n += 1
        m = RP.match(l)
        if m:
            out.append(((bld, n), m.group(1), l))
    return out


def copy_line(tline, tpl, new_type, fac):
    return re.sub(r"factions\s*\{[^}]*\}", "factions { " + fac + ", }", tline.replace(f'"{tpl}"', f'"{new_type}"', 1))


def _blocks(text):
    out = {}
    for b in re.split(r"\r?\n(?=type\s)", text):
        m = re.match(r"type\s+(.*?)\s*(;.*)?$", b.split("\n")[0])
        if m:
            out.setdefault(m.group(1), b)
    return out


_sb = {}


def source_blocks(name):
    """EDU blocks of a template source ('live' or 'ondonti_backup')."""
    if name not in _sb:
        _sb[name] = _blocks(rd(SOURCES[name][0]))
    return _sb[name]


def _use_source(name):
    """Point build_new_units/me_stats at a source's EDU + EDB (the unit index is rebuilt from it)."""
    import build_new_units as bn, me_stats as ms, me_roster_tables as mrt, ep_common as ec
    edu, edb = SOURCES[name]
    for c in (bn._c, ms._c):
        c.clear()
    if name == "live":
        mrt.SS, ms.edu_stats = SS, ec.edu_stats
        return
    tmp = tempfile.mkdtemp()
    os.makedirs(os.path.join(tmp, "data", "text"))
    shutil.copy2(edu, os.path.join(tmp, "data", "export_descr_unit.txt"))
    shutil.copy2(edb, os.path.join(tmp, "data", "export_descr_buildings.txt"))
    shutil.copy2(os.path.join(UB, "ondonti__export_units.txt"), os.path.join(tmp, "data", "text", "export_units.txt"))
    mrt.SS = tmp
    ms.edu_stats = lambda: ec.edu_stats(edu)
    idx = {}
    for l in rd(edb).split("\n"):
        m = RP.match(l)
        if m:
            idx.setdefault(m.group(1), []).append(l)
    bn._c["edb"] = idx


def compute():
    import build_new_units as bn, dac_import as di, me_stats as ms
    from ep_common import slug
    P = json.load(open(bn.PLAN, encoding="utf-8"))
    excluded = set(json.load(open(os.path.join(HERE, "excluded_skeletons.json"))))
    out = {}
    for kind, src in (("existing", "live"), ("new", "live"), ("ondonti", "ondonti_backup")):
        _use_source(src)
        sb = _blocks(rd(SOURCES[src][0]))
        for fac in bn.factions_for(kind, P):
            for e in P["factions"][fac]["new"]:
                if e["dac_type"] in excluded:
                    continue
                d = di.dac_unit(e["dac_type"])
                peers = bn._dac_peers().get(d["slot"], [d["stats"]])
                tpl, tf = bn._template(fac, e["role"], ms.tier_of(d["stats"], peers))
                out["me_" + slug(e["dac_type"])] = {
                    "faction": fac, "template": tpl, "tf": tf, "source": src,
                    "officers": [l.split(None, 1)[1].strip() for l in sb[tpl].splitlines() if l.startswith("officer")],
                    "tdic": bn._get(sb[tpl], "dictionary")}
    _use_source("live")
    return out


def check(T):
    """Every me_ recruit line already in the EDB is a copy of one of its template's lines (proves the persisted
    template is the one the importer used)."""
    src = {k: slots(rd(SOURCES[k][1]).split("\n")) for k in SOURCES}
    want = {}
    for t, v in T.items():
        want[t] = {copy_line(l, v["template"], t, v["faction"]).strip() for _, ty, l in src[v["source"]] if ty == v["template"]}
    bad = sorted({ty for _, ty, l in slots(rd(EDB).split("\n")) if ty.startswith("me_") and l.strip() not in want.get(ty, ())})
    return bad


def fix_edb(T, dry=False):
    lines = rd(EDB).split("\n")
    base = [l for l in lines if not (RP.match(l) and RP.match(l).group(1).startswith("me_"))]
    keys, cur = [], (None, -1)                        # key of every base line + where each capability block opens
    opens, last, tline_at = {}, {}, collections.defaultdict(list)
    bld, n, pending = None, -1, False
    for i, l in enumerate(base):
        m = re.match(r"building\s+(\S+)", l)
        if m:
            bld, n = m.group(1), -1
        if re.match(r"\s*capability\s*$", l):
            n, pending = n + 1, True
        elif pending and l.strip() == "{":
            opens[(bld, n)], pending = i, False
        m = RP.match(l)
        if m:
            last[(bld, n)] = i
            tline_at[((bld, n), l.strip())].append(i)
    src = {k: slots(rd(SOURCES[k][1]).split("\n")) for k in SOURCES}
    after, seen = collections.defaultdict(list), set()
    for t, v in sorted(T.items()):
        rows = src[v["source"]]
        for j, (key, ty, l) in enumerate(rows):
            if ty != v["template"]:
                continue
            new = copy_line(l, v["template"], t, v["faction"])
            if (key, new.strip()) in seen:              # template lines differing only in their faction list
                continue
            seen.add((key, new.strip()))
            at = tline_at.get((key, l.strip()))
            if not at:                                   # template gone (Ondonti): after the nearest earlier line of
                k = j - 1                                # its level that still exists, never at the level's END
                while k >= 0 and rows[k][0] == key and not tline_at.get((key, rows[k][2].strip())):
                    k -= 1                               # (that is where school boon runs live)
                at = tline_at.get((key, rows[k][2].strip())) if k >= 0 and rows[k][0] == key else None
                at = at or [opens.get(key)]
            if at[0] is None:
                raise SystemExit(f"no level {key} in the live EDB for {t}")
            after[at[0]].append(new)
    out = []
    for i, l in enumerate(base):
        out.append(l)
        out += after.get(i, [])
    n_old = len(lines) - len(base)
    print(f"me_ recruit lines: {n_old} -> {len(out) - len(base)}", "(dry)" if dry else "")
    if not dry:
        os.makedirs(BACKUP, exist_ok=True)
        dst = os.path.join(BACKUP, "export_descr_buildings.txt")
        if not os.path.exists(dst):
            shutil.copy2(EDB, dst)
        open(EDB, "w", encoding="latin-1", newline="").write("\n".join(out))


if __name__ == "__main__":
    if "--fix-edb" in sys.argv:
        fix_edb(load(), "--dry" in sys.argv)
    else:
        T = compute()
        bad = check(T)
        print(len(T), "templates; recruit lines not matching their template:", len(bad), bad[:5])
        if not bad:
            json.dump(T, open(OUT, "w", encoding="utf-8"), indent=1)
            print("written", OUT)
