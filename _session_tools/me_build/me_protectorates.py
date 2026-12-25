"""ME plan 4b (rev. 2): the Commonwealth's Middle-earth protectorates on SHARED units.
- build(edu, edb, R, manifest) -> {"edu", "edb", "manifest", "report"}: reverts the old manifest's EDU/EDB entries, then
  appends ', commonwealth' to each roster unit's ownership (LAST, so own[0] stays the home faction) and copies each CW
  school line of the unit's template (protectorate_build._templates; artillery -> Polonus Serpentine) with
  school_<x> -> prot_<key>, the old gates swapped for cw_tiers.GATES[tier], pools = cw_tiers.POOLS[tier], inserted
  BEFORE the level's trailing school-boon run; hidden_resources: 17 prot_<key> in, school_renaissance out (rev. 2 A1).
- revert(edu, edb, manifest) -> (edu, edb): the exact inverse (byte for byte).
- texture rows, banner rows, cards and protectorate_data.nut: Tasks 3-4 (same module, same manifest).
usage: python me_protectorates.py [--dry | --revert]       backup: data/_backup_me_protectorates_2026-11-24/"""
import os, re, sys, json, shutil, collections
HERE = os.path.dirname(os.path.abspath(__file__))
ST = os.path.abspath(os.path.join(HERE, ".."))
SS = os.path.abspath(os.path.join(ST, ".."))
SD = os.path.join(SS, "data")
sys.path[:0] = [ST, HERE, os.path.join(ST, "unit_models")]
import protectorate_build as pb
import cw_tiers as ct
import me_prot_roster as pr

MANIFEST = os.path.join(HERE, "me_protectorates_manifest.json")
BACKUP = os.path.join(SD, "_backup_me_protectorates_2026-11-24")
KEYS = [p["key"] for p in pr.PEOPLES if not p["legion"]]      # the Foreign Legion nations: legion_nations.py
ARTILLERY_TEMPLATE = "Polonus Serpentine"
RETIRED_RESOURCES = ["school_renaissance"]          # rev. 2 A1: 0 uses; keeps the declared total at 116
OLD_GATES = ("region_full", "region_cap", "region_noncap", "cw_mil", ct.VOLUNTEER_GATE)
LINE = re.compile(r'^(\s*recruit_pool\s+)"([^"]+)"(\s+)([\d.]+)(\s+)([\d.]+)(\s+)([\d.]+)(\s+)([\d.]+)(\s+requires\s+)(.*?)(\s*)$')
PROT_LINE = re.compile(r"factions \{ commonwealth, \}.*hidden_resource prot_(%s)\b" % "|".join(KEYS))


def rd(p, enc="latin-1"):
    return open(p, encoding=enc, newline="").read()


def load_manifest():
    return json.load(open(MANIFEST, encoding="utf-8")) if os.path.exists(MANIFEST) else None


def _fmt(x):
    return str(int(x)) if float(x).is_integer() else str(x)


# ---------------------------------------------------------------- EDU ownership
def _own_edit(edu, types, add):
    """append (add=True) or remove the ', commonwealth' token on the ownership lines of `types` (byte-exact inverse)"""
    want = set(types)
    parts = re.split(r"(\r?\n(?=type\s))", edu)
    for i, b in enumerate(parts):
        m = re.match(r"type\s+(.*?)\s*(;.*)?\r?$", b.split("\n")[0])
        if not m or m.group(1) not in want:
            continue
        if add:
            parts[i] = re.sub(r"(?m)^(ownership[ \t]+[^\r\n;]*?)([ \t]*(?:;[^\r\n]*)?)(?=\r?$)",   # CRLF too
                              lambda mm: mm.group(1) + ", commonwealth" + mm.group(2), b, count=1)
        else:
            parts[i] = re.sub(r"(?m)^(ownership[ \t]+[^\r\n;]*?), commonwealth\b", r"\1", b, count=1)
    return "".join(parts)


def _owners(edu):
    out = {}
    for b in re.split(r"\r?\n(?=type\s)", edu):
        m = re.match(r"type\s+(.*?)\s*(;.*)?\r?$", b.split("\n")[0])
        o = re.search(r"(?m)^ownership[ \t]+([^\r\n;]*)", b)
        if m and o:
            out[m.group(1)] = [x.strip() for x in o.group(1).split(",") if x.strip()]
    return out


# ---------------------------------------------------------------- EDB lines
def _prot_line(tline, unit, key, tier):
    body = tline.rstrip("\r")
    m = LINE.match(body)
    req = re.sub(r"hidden_resource school_\w+", f"hidden_resource prot_{key}", m.group(12))
    for g in OLD_GATES:
        req = re.sub(r"\s+and\s+hidden_resource\s+%s\b" % g, "", req)
    req += "".join(f" and hidden_resource {g}" for g in ct.GATES[tier])
    a, b, c = ct.POOLS[tier]
    return (f'{m.group(1)}"{unit}"{m.group(3)}{_fmt(a)}{m.group(5)}{_fmt(b)}{m.group(7)}{_fmt(c)}{m.group(9)}{m.group(10)}'
            f'{m.group(11)}{req}{m.group(13)}')


def _add_lines(edb, edu, R):
    T = pb._templates(edu)[0]
    lines = edb.split("\n")
    caps, boon = pb._edb_caps(lines), pb._boon_n()
    by_unit = collections.defaultdict(list)
    for c in caps:
        for i in c["rec"]:
            m = re.match(r'^\s*recruit_pool\s+"([^"]+)"', lines[i])
            by_unit[m.group(1)].append((c, i))
    insert = collections.defaultdict(list)
    for u in R["units"]:
        tname = ARTILLERY_TEMPLATE if u["role"] == "artillery" else T[(u["role"], u["tier"])][0]
        for c, i in by_unit.get(tname, []):
            l = lines[i]
            if "factions { commonwealth, }" not in l or not re.search(r"hidden_resource school_\w+", l):
                continue
            n = len(boon.get((c["b"], c["l"]), []))
            at = c["rec"][len(c["rec"]) - n] if n else c["rec"][-1] + 1
            new = _prot_line(l, u["type"], u["nation_id"], u["tier"]) + ("\r" if l.endswith("\r") else "")
            if new not in insert[at]:
                insert[at].append(new)
    out = []
    for i, l in enumerate(lines):
        out += insert.get(i, [])
        out.append(l)
    out += insert.get(len(lines), [])
    return "\n".join(out), sum(len(v) for v in insert.values())


def _report(edb):
    lines = edb.split("\n")
    boon = pb._boon_n()
    names = lambda c: [re.match(r'^\s*recruit_pool\s+"([^"]+)"', lines[i]).group(1) for i in c["rec"]]
    caps = pb._edb_caps(lines)
    got = {(c["b"], c["l"]): names(c) for c in caps}
    bad = sum(1 for k, want in boon.items() if want and got.get(k, [])[len(got.get(k, [])) - len(want):] != want)
    hr = re.search(r"(?m)^hidden_resources([^\r\n]*)", edb).group(1).split()
    big = max(caps, key=lambda c: len(c["rec"]))
    return {"boon_mismatches": bad, "max_level_lines": len(big["rec"]), "max_level": f"{big['b']}/{big['l']}",
            "resources_total": len(hr)}


def _hr(edb, fn):
    m = re.search(r"(?m)^hidden_resources([^\r\n]*)", edb)
    return edb[:m.start()] + fn(m.group(0)) + edb[m.end():], m.group(0)


# ---------------------------------------------------------------- build / revert
def ours(R):
    """the roster without the Foreign Legion nations (their lines, rows and cards are legion_nations.py's)"""
    return dict(R, units=[u for u in R["units"] if u["nation_id"] in KEYS])


def build(edu, edb, R, manifest):
    R = ours(R)
    if manifest:
        edu, edb = revert(edu, edb, manifest)
    own = _owners(edu)
    added = [u["type"] for u in R["units"] if "commonwealth" not in own.get(u["type"], [])]
    edu2 = _own_edit(edu, added, True)
    own2 = _owners(edu2)
    lost = [u["type"] for u in R["units"] if "commonwealth" not in own2.get(u["type"], [])]
    if lost:                                  # never write CW lines for units the CW does not own (final review 3)
        raise ValueError(f"ownership edit failed for {lost[:5]}")
    edb2, n = _add_lines(edb, edu, R)
    res = [f"prot_{k}" for k in KEYS]

    def hr(line):
        toks = line.split()
        toks = [toks[0]] + [t for t in toks[1:] if t not in RETIRED_RESOURCES] + [r for r in res if r not in toks]
        return " ".join(toks)
    edb2, hr_before = _hr(edb2, hr)
    hr_after = re.search(r"(?m)^hidden_resources[^\r\n]*", edb2).group(0)
    rep = _report(edb2)
    rep["lines"] = n
    removed = [r for r in RETIRED_RESOURCES if r in hr_before.split()]
    man = {"owned_added": added, "resources": [r for r in res if r not in hr_before.split()],
           "resources_removed": removed, "hr_before": hr_before, "hr_after": hr_after,
           "rows_added": {}, "banner_rows": {}, "cards_copied": []}
    return {"edu": edu2, "edb": edb2, "manifest": man, "report": rep}


def revert(edu, edb, manifest):
    edu = _own_edit(edu, manifest["owned_added"], False)
    edb = "\n".join(l for l in edb.split("\n") if not PROT_LINE.search(l))

    def hr(line):
        if line == manifest["hr_after"]:
            return manifest["hr_before"]
        toks = [t for t in line.split() if t not in manifest["resources"]]
        return " ".join(toks + [r for r in manifest["resources_removed"] if r not in toks])
    edb, _ = _hr(edb, hr)
    return edu, edb


# ---------------------------------------------------------------- Task 3: texture rows, banner rows, cards
import modeldb as mdb
import faction_textures as ft


def _ents(db):
    E = {}
    for e in mdb.parse(db)[2]:
        E.setdefault(e["name"].lower(), e)           # the first entry of a name is the one the engine uses
    return E


def _splice(db, e):
    s0, s1 = e["span"]
    txt = mdb.emit(e)
    if not db[s0:s1].endswith("\r\n") and txt.endswith(" \r\n"):
        txt = txt[:-3]
    return db[:s0] + txt + db[s1:]


def _unit_models(b, mm):
    g = lambda k: ft._get(b, k)
    ms = [g("soldier").split(",")[0].strip()] + [x.strip() for x in g("armour_ug_models").split(",") if x.strip()]
    ms += re.findall(r"(?m)^officer[ \t]+([^;\s]+)", b)
    if g("mount").lower() in mm:
        ms.append(mm[g("mount").lower()])
    return [m for m in ms if m]


def _blocks(edu):
    out = {}
    for b in re.split(r"\r?\n(?=type\s)", edu):
        m = re.match(r"type\s+(.*?)\s*(;.*)?\r?$", b.split("\n")[0])
        if m:
            out.setdefault(m.group(1), b)
    return out


def cw_gaps(db, edu):
    """{model: [CW-owned unit types]} where a CW-owned unit shows a model with no commonwealth texture row"""
    E, mm, out = _ents(db), ft.mount_models(), {}
    for t, b in _blocks(edu).items():
        if "commonwealth" not in [x.strip() for x in ft._get(b, "ownership").split(",")]:
            continue
        for m in _unit_models(b, mm):
            e = E.get(m.lower())
            if e and e["tex"] and "commonwealth" not in {r[0].lower() for r in e["tex"]}:
                out.setdefault(m.lower(), []).append(t)
    return out


def _row(rows, fac):
    by = {r[0].lower(): r for r in rows}
    return by.get(fac) or by.get("merc") or rows[0]


def texture_rows(R, db, edu):
    """-> (db, {model: {"src": faction, "att": bool}}): a commonwealth row (tex, and att when the entry has att rows)
    for every model a roster unit shows without one, copied from the people's faction row (else merc, else first)"""
    E, mm, B = _ents(db), ft.mount_models(), _blocks(edu)
    want = {}
    for u in R["units"]:
        for m in _unit_models(B[u["type"]], mm):
            e = E.get(m.lower())
            if e and e["tex"] and "commonwealth" not in {r[0].lower() for r in e["tex"]}:
                want.setdefault(m.lower(), u["faction"])
    added = {}
    for m in sorted(want, key=lambda k: -E[k]["span"][0]):          # bottom-up: earlier spans stay valid
        e, f = E[m], want[m]
        orig = db[e["span"][0]:e["span"][1]]
        src = _row(e["tex"], f)
        e["tex"] = e["tex"] + [("commonwealth",) + tuple(src[1:])]
        att = bool(e["att"]) and "commonwealth" not in {r[0].lower() for r in e["att"]}
        if att:
            e["att"] = e["att"] + [("commonwealth",) + tuple(_row(e["att"], f)[1:])]
        db = _splice(db, e)
        added[m] = {"src": src[0].lower(), "att": att, "orig": orig}
    return db, added


def banner_rows(R, db, edu):
    """-> (db, {model: old commonwealth att row}): banner_<f> bearers carried by roster units show people f's banner
    for the Commonwealth (user 2026-11-25); banner_europa (472 CW units) stays hidden"""
    E, B = _ents(db), _blocks(edu)
    models = sorted({o.lower() for u in R["units"] for o in re.findall(r"(?m)^officer[ \t]+([^;\s]+)", B[u["type"]])
                     if o.lower().startswith("banner_") and o.lower() != "banner_europa"})
    old = {}
    for m in sorted(models, key=lambda k: -E[k]["span"][0]):
        e, f = E[m], m[len("banner_"):]
        att = {r[0].lower(): r for r in e["att"]}
        if f not in att or "commonwealth" not in att or att["commonwealth"][1:] == att[f][1:]:
            continue
        old[m] = {"row": list(att["commonwealth"]), "orig": db[e["span"][0]:e["span"][1]]}
        e["att"] = [(r[0],) + tuple(att[f][1:]) if r[0].lower() == "commonwealth" else r for r in e["att"]]
        db = _splice(db, e)
    return db, old


def revert_modeldb(db, man):
    """every entry texture_rows/banner_rows touched gets its original text back, verbatim (bottom-up)"""
    orig = {m: v["orig"] for m, v in man.get("banner_rows", {}).items()}
    orig.update({m: v["orig"] for m, v in man.get("rows_added", {}).items()})
    E = _ents(db)
    for m in sorted((k for k in orig if k in E), key=lambda k: -E[k]["span"][0]):     # a model deleted since stays gone
        s0, s1 = E[m]["span"]
        db = db[:s0] + orig[m] + db[s1:]
    return db


def _find(folder, name):
    if not os.path.isdir(folder):
        return None
    hit = next((f for f in os.listdir(folder) if f.lower() == name.lower()), None)
    return os.path.join(folder, hit) if hit else None


def card_copies(R, owned=frozenset()):
    owned = {os.path.normcase(p) for p in owned}
    """-> (copies [(src, dst)], missing [type], conflicts [dst]): each roster unit's card + info picture into the
    commonwealth folders, from its people's faction folder, then its other owners', then the merc folders"""
    edu = rd(FILES["edu"])
    own = _owners(edu)
    roster_types = {u["type"] for u in R["units"]}
    cw_dics = {ft._get(b, "dictionary").split(";")[0].strip().lower() for t, b in _blocks(edu).items()
               if t not in roster_types and "commonwealth" in own.get(t, [])}
    copies, missing, conflicts = [], [], []
    for u in R["units"]:
        facs = [u["faction"]] + [o for o in own.get(u["type"], []) if o not in (u["faction"], "commonwealth")]
        for sub, pat, merc in (("units", "#%s.tga", "mercs"), ("unit_info", "%s_info.tga", "merc")):
            name = pat % u["dic"]
            src = next((s for s in (_find(os.path.join(SD, "ui", sub, f), name) for f in facs + [merc]) if s), None)
            if not src:
                missing.append(f"{u['type']} ({sub})"); continue
            have = _find(os.path.join(SD, "ui", sub, "commonwealth"), name)
            if have and os.path.normcase(have) in owned:   # our own card from the last apply: copied again (re-run)
                copies.append((src, have))
                continue
            if have:
                if open(have, "rb").read() == open(src, "rb").read():
                    continue
                if u["dic"].lower() in cw_dics:          # a CW unit of its own shows this card: never overwritten
                    conflicts.append(have); continue
                copies.append((src, have))               # a stale CW copy from older rosters: replaced (backed up)
                continue
            copies.append((src, os.path.join(SD, "ui", sub, "commonwealth", os.path.basename(src))))
    return copies, missing, conflicts


# ---------------------------------------------------------------- CLI (one apply: EDU + EDB + rows + banners + cards + nut)
FILES = {"edu": os.path.join(SD, "export_descr_unit.txt"), "edb": os.path.join(SD, "export_descr_buildings.txt"),
         "db": os.path.join(SD, "unit_models", "battle_models.modeldb"),
         "nut": os.path.join(SS, "script", "ss63", "protectorate_data.nut"),
         "upg": os.path.join(SS, "script", "ss63", "unit_upgrade_data.nut")}


def _wr(p, t):
    open(p, "w", encoding="latin-1" if p.endswith((".txt", ".modeldb")) else "utf-8", newline="").write(t)


def _nut(include_me):
    pb.INCLUDE_ME = include_me
    try:
        P = {"rosters": json.load(open(os.path.join(ST, "protectorate_rosters.json"), encoding="utf-8"))["nations"]}
        return pb.protectorate_data(P)
    finally:
        pb.INCLUDE_ME = True


def _game_running():
    import subprocess
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq M2EX.exe"], capture_output=True, text=True).stdout
    return "M2EX.exe" in out


def _undo_cards(man):
    for p in man.get("cards_copied", []):
        if os.path.exists(p):
            os.remove(p)
    for dst, bk in man.get("cards_replaced", {}).items():
        shutil.copy2(bk, dst)


def main(dry):
    man = load_manifest()
    edu, edb, db = rd(FILES["edu"]), rd(FILES["edb"]), rd(FILES["db"])
    if man:
        db = revert_modeldb(db, man)
    R = ours(pr.roster())
    B = build(edu, edb, R, man)
    r = B["report"]
    db1, rows = texture_rows(R, db, B["edu"])
    db2, banners = banner_rows(R, db1, B["edu"])
    gaps = cw_gaps(db2, B["edu"])
    owned = {os.path.normcase(p) for p in (list(man["cards_copied"]) + list(man["cards_replaced"]))} if man else set()
    copies, missing, conflicts = card_copies(R, owned=owned)
    print(f"units {len(R['units'])}, owned_added {len(B['manifest']['owned_added'])}, lines {r['lines']}, "
          f"boon mismatches {r['boon_mismatches']}, resources {r['resources_total']}, "
          f"largest level {r['max_level_lines']} ({r['max_level']}); texture rows {len(rows)} "
          f"{dict(collections.Counter(v['src'] for v in rows.values()))}; banner rows {sorted(banners)}; "
          f"cards {len(copies)} (missing {missing}, conflicts {len(conflicts)}); CW gaps {len(gaps)}", "(dry)" if dry else "")
    if r["boon_mismatches"] or r["resources_total"] > 121 or gaps or missing or conflicts:
        raise SystemExit("refusing: " + json.dumps({"boon": r["boon_mismatches"], "res": r["resources_total"],
                                                    "gaps": list(gaps)[:5], "missing": missing[:5], "conflicts": conflicts[:5]}))
    if dry:
        return B
    if _game_running():
        raise SystemExit("M2EX is running: not writing")
    os.makedirs(BACKUP, exist_ok=True)
    for p in FILES.values():
        bk = os.path.join(BACKUP, os.path.basename(p))
        if not os.path.exists(bk):
            shutil.copy2(p, bk)
    if man:
        _undo_cards(man)
    M = B["manifest"]
    M["rows_added"], M["banner_rows"], M["cards_copied"], M["cards_replaced"] = rows, banners, [], {}
    for src, dst in copies:
        if os.path.exists(dst):
            bk = os.path.join(BACKUP, "cards", os.path.relpath(dst, SD))
            os.makedirs(os.path.dirname(bk), exist_ok=True)
            if not os.path.exists(bk):
                shutil.copy2(dst, bk)
            M["cards_replaced"][dst] = bk
        else:
            M["cards_copied"].append(dst)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
    _wr(FILES["edu"], B["edu"])
    _wr(FILES["edb"], B["edb"])
    _wr(FILES["db"], db2)
    _wr(FILES["nut"], _nut(True))
    json.dump(M, open(MANIFEST, "w", encoding="utf-8"), indent=1)
    print("applied; now run the post-EDB pipeline (cw_recruit_rules ... gen_bodyguard_tree)")
    return B


def revert_all():
    man = load_manifest()
    if not man:
        raise SystemExit("nothing applied")
    if _game_running():
        raise SystemExit("M2EX is running: not writing")
    edu, edb = revert(rd(FILES["edu"]), rd(FILES["edb"]), man)
    _wr(FILES["edu"], edu)
    _wr(FILES["edb"], edb)
    _wr(FILES["db"], revert_modeldb(rd(FILES["db"]), man))
    _undo_cards(man)
    _wr(FILES["nut"], _nut(False))
    os.remove(MANIFEST)
    print("reverted; now run the post-EDB pipeline")


if __name__ == "__main__":
    revert_all() if "--revert" in sys.argv else main("--dry" in sys.argv)
