"""ME plan 2, Task 5: install the gun-unit stage into data/ (and --revert it). 2026-11-25.
Order: refuse if any gun_ type/entry exists or a re-modelled block changed since staging; back up every file once;
modeldb (append the staged entries, add texture_rows.json rows to existing models, count fixed, re-parsed);
files (stage/files -> data, overwritten ones backed up); EDU (append new blocks, swap changed blocks);
EDB (each new line right after its template line at its level; fief_<key> hidden resources declared);
descr_regions (fief_<key> on its realm's provinces; map.rwm deleted); export_units (add / set texts);
events_patch.py lists (sound names); me_build/guns_built.json (plan 4b's input). Everything it adds is written to the
manifest (me_build/guns_installed.json), and --revert removes exactly that (never a whole-file restore).
After a real install: python ../unit_models/events_patch.py ../../data --apply (game NOT running) and the EDB re-run
order (cw_recruit_rules, rebuild_boon_data --apply, gen_recruit_filter --apply, gen_volunteer_data, gen_unit_upgrades,
gen_bodyguard_tree).
usage: python guns_install.py [--dry] [--revert] [stage]      backup: data/_backup_me_guns_2026-11-24/"""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, ".."), os.path.join(HERE, "..", "unit_models")]
import modeldb as mdb

SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))
STAGE = os.path.join(HERE, "guns_stage")
MANIFEST = os.path.join(HERE, "guns_installed.json")
BUILT = os.path.join(HERE, "guns_built.json")
EVENTS_PY = os.path.join(HERE, "..", "unit_models", "events_patch.py")
BACKUP = "_backup_me_guns_2026-11-24"
REL = {"db": "unit_models/battle_models.modeldb", "edu": "export_descr_unit.txt", "edb": "export_descr_buildings.txt",
       "txt": "text/export_units.txt", "regions": "world/maps/base/descr_regions.txt"}
EV_MARK = "# ME plan 2 guns (guns_install.py)"


def _p(data, k):
    return os.path.join(data, *REL[k].split("/"))


def _rd(p):
    return open(p, encoding="latin-1", newline="").read()


def _wr(p, t):
    open(p, "w", encoding="latin-1", newline="").write(t)


def _rd16(p):
    return open(p, encoding="utf-16", newline="").read()


def _wr16(p, t):
    open(p, "w", encoding="utf-16", newline="").write(t)


def _nl(t):
    return "\r\n" if "\r\n" in t[:20000] else "\n"


def _blocks(edu):
    """type -> its block text up to the first blank line (as guns_plan.blocks)."""
    out = {}
    for b in re.split(r"\r?\n(?=type\s)", edu):
        m = re.match(r"type\s+(.*?)\s*(;.*)?$", b.split("\n")[0])
        if m:
            out.setdefault(m.group(1), re.split(r"\r?\n[ \t]*\r?\n", b)[0])
    return out


def _norm(b):
    """block text for comparisons; plan 4b appends ', commonwealth' to protectorate units' ownership (ignored)"""
    b = re.sub(r"(?m)^(ownership[ \t]+[^\r\n;]*?), commonwealth\b", r"\1", b, count=1)
    return b.replace("\r\n", "\n").rstrip()


def _stage(stage):
    rdj = lambda n: json.load(open(os.path.join(stage, n), encoding="utf-8"))
    nb = open(os.path.join(stage, "edu_new.txt"), encoding="utf-8").read()
    new_blocks = {re.match(r"type\s+(\S+)", b).group(1): b.rstrip() for b in re.split(r"\n(?=type\s)", nb) if b.startswith("type")}
    return {"changes": rdj("edu_changes.json"), "edb": rdj("edb_lines.json"), "text": rdj("text.json"),
            "sounds": rdj("sound_names.json"), "rows": rdj("texture_rows.json"), "built": rdj("guns_built.json"),
            "fiefs": rdj("fief_resources.json"), "new_blocks": new_blocks,
            "body": open(os.path.join(stage, "modeldb_entries.txt"), encoding="latin-1", newline="").read()}


def _files(stage):
    root = os.path.join(stage, "files")
    out = []
    for r, _, fs in os.walk(root):
        for f in fs:
            out.append(os.path.relpath(os.path.join(r, f), root).replace(os.sep, "/"))
    return sorted(out)


def _backup(data, rel, bdir):
    src = os.path.join(data, *rel.split("/"))
    dst = os.path.join(bdir, *rel.split("/"))
    if os.path.exists(src) and not os.path.exists(dst):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
    return dst


# ---- pieces (pure text in -> text out) -------------------------------------------------------------------------------

def _splice(db, e):
    """db with entry e re-emitted over its span (the span stops before emit's trailing ' CRLF')."""
    s0, s1 = e["span"]
    txt = mdb.emit(e)
    if not db[s0:s1].endswith("\r\n") and txt.endswith(" \r\n"):
        txt = txt[:-3]
    return db[:s0] + txt + db[s1:]


def add_modeldb(db, body, rows):
    """Append the staged entries (count fixed) and add the texture rows to existing models. -> (text, names)"""
    count, (c0, c1), E = mdb.parse(db)
    have = {e["name"].lower(): e for e in E}
    new = mdb.parse(db[:E[0]["span"][0]] + body)[2]
    names = [e["name"] for e in new]
    dup = [n for n in names if n.lower() in have]
    if dup:
        raise ValueError(f"modeldb already has {dup[:5]}")
    for r in sorted(rows, key=lambda r: -have[r["model"].lower()]["span"][0]):       # back to front: spans stay valid
        e = dict(have[r["model"].lower()])
        if r["faction"] in {x[0] for x in e["tex"]}:
            continue
        src = next(x for x in e["tex"] if x[0] == r["from"])
        e["tex"] = list(e["tex"]) + [(r["faction"],) + tuple(src[1:])]
        if e["att"]:
            a = next(x for x in e["att"] if x[0] == r["from"])
            e["att"] = list(e["att"]) + [(r["faction"],) + tuple(a[1:])]
        db = _splice(db, e)
    count, (c0, c1), _ = mdb.parse(db)
    body_out = db[:c0] + str(count + len(new)) + db[c1:]
    if not body_out.endswith("\r\n"):
        body_out += " \r\n"
    body_out += body
    c2, _, E2 = mdb.parse(body_out)
    assert c2 == count + len(new) and len(E2) + 1 == c2, (c2, len(E2))
    return body_out, names


def remove_modeldb(db, names, rows):
    count, (c0, c1), E = mdb.parse(db)
    drop = {n.lower() for n in names}
    for e in sorted(E, key=lambda e: -e["span"][0]):
        if e["name"].lower() in drop:
            s0, s1 = e["span"]
            if db[s1:s1 + 3] == " \r\n":                 # the separator emit() wrote after it
                s1 += 3
            db = db[:s0] + db[s1:]
    _, _, E = mdb.parse(db)
    by = {e["name"].lower(): e for e in E}
    for r in sorted(rows, key=lambda r: -by[r["model"].lower()]["span"][0]):
        e = dict(by[r["model"].lower()])
        e["tex"] = [x for x in e["tex"] if x[0] != r["faction"]]
        e["att"] = [x for x in e["att"] if x[0] != r["faction"]]
        db = _splice(db, e)
    count, (c0, c1), E = mdb.parse(db)
    db = db[:c0] + str(len(E) + 1) + db[c1:]
    return db


def _swap(edu, old, new, nl):
    """old block -> new block, keeping old's trailing whitespace (the blank line before the next type)."""
    tail = old[len(old.rstrip()):]
    return edu.replace(old, new.replace("\n", nl).rstrip() + tail, 1)


def edit_edu(edu, new_blocks, changes, revert=False):
    """Install: swap the changed blocks, append each new block as NL + block + NL. Revert: the exact inverse (each new
    block is found by its live text, so later edits to it, e.g. plan 4b's ownership, do not stop the revert)."""
    nl = _nl(edu)
    live = _blocks(edu)
    if not revert:
        stale = [t for t, c in changes.items() if _norm(live.get(t, "")) != _norm(c["before"])]
        if stale:
            raise ValueError(f"re-modelled blocks changed since staging: {stale}")
        dup = [t for t in new_blocks if t in live]
        if dup:
            raise ValueError(f"EDU already has {dup[:5]}")
        for t, c in changes.items():
            edu = _swap(edu, live[t], c["after"], nl)
        return edu + "".join(nl + b.replace("\n", nl).rstrip() + nl for b in new_blocks.values())
    for t, c in changes.items():
        if t in live and _norm(live[t]) == _norm(c["after"]):
            edu = _swap(edu, live[t], c["before"], nl)
    for t in new_blocks:
        b = live.get(t)
        if b is not None:
            piece = nl + b.rstrip() + nl
            i = edu.find(piece)
            if i >= 0:
                edu = edu[:i] + edu[i + len(piece):]
    return edu


def add_edb(edb, rows, fief_names):
    nl = _nl(edb)
    L = edb.split(nl)
    bld, n, pos = None, -1, {}
    for i, l in enumerate(L):
        m = re.match(r"building\s+(\S+)", l)
        if m:
            bld, n = m.group(1), -1
        if re.match(r"\s*capability\s*$", l):
            n += 1
        if "recruit_pool" in l:
            pos.setdefault((bld, n, l.strip()), i)
    ins = []
    for r in rows:
        k = (r["key"][0], r["key"][1], r["after"])
        if k not in pos:
            raise ValueError(f"template line not found at {r['key']}: {r['after'][:60]}")
        if r["line"].strip() in {x.strip() for x in L}:
            raise ValueError(f"EDB already has {r['line'].strip()[:60]}")
        ins.append((pos[k], r["line"]))
    for i, line in sorted(ins, key=lambda x: -x[0]):
        L.insert(i + 1, line)
    j = next(i for i, l in enumerate(L) if l.startswith("hidden_resources "))
    have = L[j].split()
    L[j] = L[j].rstrip() + "".join(f" {f}" for f in fief_names if f not in have)
    return nl.join(L)


def remove_edb(edb, lines, fief_names):
    nl = _nl(edb)
    drop = {l.strip() for l in lines}
    L = [l for l in edb.split(nl) if l.strip() not in drop]
    j = next(i for i, l in enumerate(L) if l.startswith("hidden_resources "))
    L[j] = " ".join(w for w in L[j].split(" ") if w not in set(fief_names))
    return nl.join(L)


def edit_regions(t, fiefs, revert=False):
    """fief_<key> appended to (removed from) the resources line of each province (the line after its RGB line)."""
    nl = _nl(t)
    L = t.split(nl)
    want = {p: f for f, ps in fiefs.items() for p in ps}
    cur, seen_rgb = None, False
    done = set()
    for i, l in enumerate(L):
        if l and not l[0].isspace() and not l.startswith(";"):
            cur, seen_rgb = l.strip(), False
            continue
        if cur in want and not seen_rgb and re.fullmatch(r"\s*\d+ \d+ \d+\s*", l):
            seen_rgb = True
            continue
        if cur in want and seen_rgb and cur not in done:
            f = want[cur]
            items = [x.strip() for x in l.split(",") if x.strip()]
            if revert:
                items = [x for x in items if x != f]
            elif f not in items:
                items.append(f)
            lead = re.match(r"\s*", l).group(0)
            L[i] = lead + ", ".join(items)
            done.add(cur)
    missing = sorted(set(want) - done)
    if missing:
        raise ValueError(f"provinces not found in descr_regions: {missing}")
    return nl.join(L)


def edit_text(t, add, setx, revert=False, old=None):
    nl = "\r\n" if "\r\n" in t else "\n"
    keys = {m.group(1).lower(): m for m in re.finditer(r"(?m)^\{([^}]+)\}([^\r\n]*)", t)}
    olds = {}
    if not revert:
        dup = [k for k, _ in add if k.lower() in keys]
        if dup:
            raise ValueError(f"text keys already exist: {dup[:5]}")
        for k, v in setx:
            m = keys[k.lower()]
            olds[k] = m.group(2)
            t = t[:m.start()] + "{" + m.group(1) + "}" + v + t[m.end():]
            keys = {mm.group(1).lower(): mm for mm in re.finditer(r"(?m)^\{([^}]+)\}([^\r\n]*)", t)}
        t = t.rstrip("\r\n") + nl + nl.join("{" + k + "}" + v for k, v in add) + nl
        return t, olds
    drop = {k.lower() for k, _ in add}
    t = nl.join(l for l in t.split(nl) if not (re.match(r"^\{([^}]+)\}", l) and re.match(r"^\{([^}]+)\}", l).group(1).lower() in drop))
    for k, v in (old or {}).items():
        m = re.search(r"(?m)^\{" + re.escape(k) + r"\}[^\r\n]*", t, re.I)
        if m:
            t = t[:m.start()] + m.group(0)[:m.group(0).index("}") + 1] + v + t[m.end():]
    return t, {}


def edit_events_py(src, sounds, revert=False):
    """Add (remove) the new gun types to events_patch.GUN_NEW and its ART['NE Cannon'] list, between markers."""
    src = re.sub(r"\n" + re.escape(EV_MARK) + r" BEGIN\n.*?\n" + re.escape(EV_MARK) + r" END\n", "\n", src, flags=re.S)
    if revert:
        return src
    block = (f"\n{EV_MARK} BEGIN\nGUN_NEW += {json.dumps(sounds['Handgunners'])}\n"
             f"ART[\"NE Cannon\"] += {json.dumps(sounds['NE Cannon'])}\n{EV_MARK} END\n")
    i = src.index("# fire/reload lists")
    return src[:i].rstrip("\n") + "\n" + block + "\n" + src[i:]


# ---- install / revert ------------------------------------------------------------------------------------------------

def install(stage=STAGE, data=SD, dry=False, files=True, manifest=MANIFEST, events_py=EVENTS_PY, built=BUILT):
    if os.path.exists(manifest):
        raise ValueError(f"already installed (manifest {manifest}); --revert first")
    S = _stage(stage)
    db, names = add_modeldb(_rd(_p(data, "db")), S["body"], S["rows"])
    edu = edit_edu(_rd(_p(data, "edu")), S["new_blocks"], S["changes"])
    edb = add_edb(_rd(_p(data, "edb")), S["edb"], sorted(S["fiefs"]))
    regions = edit_regions(_rd(_p(data, "regions")), S["fiefs"])
    txt, olds = edit_text(_rd16(_p(data, "txt")), S["text"]["add"], S["text"]["set"])
    ev = edit_events_py(open(events_py, encoding="utf-8").read(), S["sounds"])
    fl = _files(stage) if files else []
    over = [r for r in fl if os.path.exists(os.path.join(data, *r.split("/")))]
    M = {"stage": os.path.abspath(stage), "modeldb_entries": names, "texture_rows": S["rows"],
         "edu_new": list(S["new_blocks"]), "edu_changes": S["changes"], "edb_lines": [r["line"] for r in S["edb"]],
         "hidden_resources": sorted(S["fiefs"]), "region_tags": S["fiefs"], "text_add": S["text"]["add"],
         "text_old": olds, "files_new": [r for r in fl if r not in over], "files_overwritten": over,
         "sounds": S["sounds"], "backup": os.path.join(data, BACKUP)}
    summary = {"modeldb": len(names), "edu_new": len(S["new_blocks"]), "edu_changed": len(S["changes"]),
               "edb_lines": len(S["edb"]), "text_add": len(S["text"]["add"]), "text_set": len(olds),
               "files_new": len(M["files_new"]), "files_overwritten": len(over), "fief_provinces":
               sum(len(v) for v in S["fiefs"].values())}
    if dry:
        return summary
    bdir = os.path.join(data, BACKUP)
    for k in REL:
        _backup(data, REL[k], bdir)
    for r in over:
        _backup(data, r, bdir)
    _wr(_p(data, "db"), db)
    _wr(_p(data, "edu"), edu)
    _wr(_p(data, "edb"), edb)
    _wr(_p(data, "regions"), regions)
    _wr16(_p(data, "txt"), txt)
    for f in ("text/export_units.txt.strings.bin", "world/maps/base/map.rwm"):
        q = os.path.join(data, *f.split("/"))
        if os.path.exists(q):
            os.remove(q)
    for r in fl:
        dst = os.path.join(data, *r.split("/"))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(stage, "files", *r.split("/")), dst)
    open(events_py, "w", encoding="utf-8").write(ev)
    json.dump(S["built"], open(built, "w", encoding="utf-8"), indent=1)
    json.dump(M, open(manifest, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    return summary


def revert(data=SD, dry=False, manifest=MANIFEST, events_py=EVENTS_PY, built=BUILT):
    M = json.load(open(manifest, encoding="utf-8"))
    db = remove_modeldb(_rd(_p(data, "db")), M["modeldb_entries"], M["texture_rows"])
    new_blocks = {t: None for t in M["edu_new"]}
    edu = edit_edu(_rd(_p(data, "edu")), new_blocks, M["edu_changes"], revert=True)
    edb = remove_edb(_rd(_p(data, "edb")), M["edb_lines"], M["hidden_resources"])
    regions = edit_regions(_rd(_p(data, "regions")), M["region_tags"], revert=True)
    txt, _ = edit_text(_rd16(_p(data, "txt")), M["text_add"], [], revert=True, old=M["text_old"])
    ev = edit_events_py(open(events_py, encoding="utf-8").read(), M["sounds"], revert=True)
    if dry:
        return {"modeldb": len(M["modeldb_entries"]), "edu_new": len(M["edu_new"])}
    _wr(_p(data, "db"), db)
    _wr(_p(data, "edu"), edu)
    _wr(_p(data, "edb"), edb)
    _wr(_p(data, "regions"), regions)
    _wr16(_p(data, "txt"), txt)
    for f in ("text/export_units.txt.strings.bin", "world/maps/base/map.rwm"):
        q = os.path.join(data, *f.split("/"))
        if os.path.exists(q):
            os.remove(q)
    for r in M["files_new"]:
        q = os.path.join(data, *r.split("/"))
        if os.path.exists(q):
            os.remove(q)
    for r in M["files_overwritten"]:
        b = os.path.join(M["backup"], *r.split("/"))
        if os.path.exists(b):
            shutil.copy2(b, os.path.join(data, *r.split("/")))
    open(events_py, "w", encoding="utf-8").write(ev)
    if os.path.exists(built):
        os.remove(built)
    os.remove(manifest)
    return {"reverted": True}


DELETED_SINCE = {"gun_lamedon_rifle"}       # removed from the mod in a later comment batch


def checks_live(data=SD, manifest=MANIFEST):
    """After an install: every manifest item is in the live files (the per-rule engine checks are the plan-1 tools'
    --dry runs over the whole mod, which now include the gun_ units)."""
    M = json.load(open(manifest, encoding="utf-8"))
    R = []
    add = lambda n, ok, d: R.append((n, bool(ok), d))
    _, _, E = mdb.parse(_rd(_p(data, "db")))
    have = {e["name"].lower(): e for e in E}
    miss = [n for n in M["modeldb_entries"] if n.lower() not in have]
    add("modeldb_entries_live", not miss, f"{len(M['modeldb_entries'])} entries, missing {miss[:5]}")
    rows = [r for r in M["texture_rows"] if r["faction"] not in {x[0] for x in have[r["model"].lower()]["tex"]}]
    add("texture_rows_live", not rows, f"missing {rows[:3]}")
    paths = {p for n in M["modeldb_entries"] for e in [have[n.lower()]] for p in
             [x for x, _ in e["lods"]] + [x for r in e["tex"] for x in r[1:3]]}
    nofile = [p for p in paths if not os.path.exists(os.path.join(data, *p.split("/")))
              and not os.path.exists(os.path.join(os.path.dirname(data), *p.split("/")))]
    add("model_files_live", not nofile, f"{len(paths)} files, missing {nofile[:5]}")
    # numbers, prices, men and upgrade lists belong to the stat generator since 2026-12-09, pools and gates to the tier
    # rebalance (2026-12-07): what is checked here is that each unit, its look and a recruit line for it are still there
    B = _blocks(_rd(_p(data, "edu")))
    gone = [t for t in list(M["edu_new"]) + list(M["edu_changes"]) if t not in B and t not in DELETED_SINCE]
    look = lambda b: [m.group(1).strip().lower() for m in re.finditer(r"(?m)^\s*(?:soldier|engine|mounted_engine)\s+([^,;\r\n]+)", b)]
    other = [t for t, c in M["edu_changes"].items() if t in B and look(_norm(B[t])) != look(_norm(c["after"]))]
    add("edu_live", not gone and not other, f"{len(M['edu_new'])} new, {len(M['edu_changes'])} changed; gone {gone}, other look {other}")
    edb = _rd(_p(data, "edb"))
    units = {re.search(r'"([^"]+)"', l).group(1) for l in M["edb_lines"]} - DELETED_SINCE
    none = sorted(t for t in units if f'recruit_pool "{t}"' not in edb)
    add("edb_live", units and not none, f"{len(units)} units, without a recruit line {none}")
    hr = next(l for l in _rd(_p(data, "edb")).split("\n") if l.startswith("hidden_resources ")).split()
    add("hidden_resources_live", all(f in hr for f in M["hidden_resources"]), f"declared {len(hr) - 1}")
    txt = {m.group(1).lower() for m in re.finditer(r"(?m)^\{([^}]+)\}", _rd16(_p(data, "txt")))}
    keys = {k.lower() for k, _ in M["text_add"] if re.sub(r"_descr(_short)?$", "", k) not in DELETED_SINCE}
    add("text_live", keys <= txt, f"{len(keys)} keys, missing {sorted(keys - txt)[:5]}")
    return R


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry" in sys.argv
    if "--live" in sys.argv:
        for n, ok, d in checks_live():
            print(f"{'PASS' if ok else 'FAIL'} {n}: {d}")
    elif "--revert" in sys.argv:
        print(revert(dry=dry), "(dry)" if dry else "")
    else:
        print(install(args[0] if args else STAGE, dry=dry), "(dry)" if dry else "")
