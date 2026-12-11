"""Support Handgunners (British Handgunners) on MEDM_1185 English crossbowmen (user request 2026-11-15).
Eight MEDM crossbow models (England textures) become musket gunners with build_gunmen.py and fill a mixed
`soldiers` block, two kinds of man per armour tier.

usage:
  python britonus_handgunners.py <SS6.3 mod dir> <MEDM_1185 mod dir> import [--dry]
      adds the eight MEDM source models as medm_* modeldb entries + copies their files to medm_britonus
  python unit_models/build_gunmen.py <SS6.3/data> <stage> bh_militia_gun ... (the 8 bh_* TARGETS)
  python britonus_handgunners.py <SS6.3 mod dir> <stage dir> install [--dry]
      adds the gun models to the modeldb, copies stage files to ss63_custom, rewrites the EDU unit
Undo: copy everything in data/_backup_britonus_handgunners_2026-11-15 back (paths mirror the mod dir),
delete data/unit_models/_Units/ss63_custom/bh_* and data/unit_models/_Units/medm_britonus files listed in copied_files.txt."""
import sys, os, re, shutil, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "unit_models"))
from modeldb import parse, emit, Reader

SS, SRC, MODE = sys.argv[1], sys.argv[2], sys.argv[3]
DRY = "--dry" in sys.argv
SD = os.path.join(SS, "data")
P = lambda *a: os.path.join(SD, *a)
BK = P("_backup_britonus_handgunners_2026-11-15")
MODELDB, EDU = P("unit_models", "battle_models.modeldb"), P("export_descr_unit.txt")
CREL = "unit_models/_Units/medm_britonus"
FACS = ("commonwealth", "merc", "slave")
SRC_FAC = "england"
SOURCES = ["crossbow_militia", "crossbow_militia_ug1", "koj_sergeant_crossbowmen", "koj_sergeant_crossbowmen2",
           "pavise_crossbowmen", "pavise_crossbowmen_ug1", "koj_armoured_sergeants_crossbowmen",
           "koj_armoured_sergeants_crossbowme2"]
# armour tier -> gun models (names = build_gunmen.py TARGETS)
TIERS = [("default", ["bh_militia_gun", "bh_sergeant_gun"]),
         ("armour 1", ["bh_militia_ug1_gun", "bh_sergeant2_gun"]),
         ("armour 2", ["bh_pavise_gun", "bh_armoured_gun"]),
         ("armour 3", ["bh_pavise_ug1_gun", "bh_armoured2_gun"])]
UNIT = "British Handgunners"

rd = lambda p, enc="latin-1": open(p, encoding=enc, newline="").read()


def backup(path):
    dst = os.path.join(BK, os.path.relpath(path, SS))
    if not os.path.exists(dst) and not DRY:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(path, dst)


def wr(p, s, enc="latin-1"):
    backup(p)
    if not DRY:
        open(p, "w", encoding=enc, newline="").write(s)


def add_entries(new):
    st = rd(MODELDB)
    count, (c0, c1), E = parse(st)
    have = {e['name'].lower() for e in E}
    for e in new:
        assert e['name'].lower() not in have, ("already installed", e['name'])
    body = st[:c0] + str(count + len(new)) + st[c1:]
    if not body.endswith("\r\n"):
        body += " \r\n"
    body += "".join(emit(e) for e in new)
    c2, _, E2 = parse(body)
    assert c2 == count + len(new) and len(E2) + 1 == c2
    wr(MODELDB, body)
    print("modeldb:", count, "->", c2)
    return {e['name']: e for e in E}


if MODE == "import":
    DD = os.path.join(SRC, "data")
    mt = rd(os.path.join(DD, "unit_models", "battle_models.modeldb"))

    def medm_entry(name):
        m = re.search(r'(?mi)^%d %s ?\r?\n' % (len(name), re.escape(name)), mt)  # FIRST definition = the game's
        assert m, name
        r = Reader(mt); r.p = m.start()
        e = {'name': r.str(), 'flag': r.tok()}; n = r.int()
        e['lods'] = [(r.str(), r.int()) for _ in range(n)]
        n = r.int(); e['tex'] = [(r.str(), r.str(), r.str(), r.str()) for _ in range(n)]
        n = r.int(); e['att'] = [(r.str(), r.str(), r.str(), r.int()) for _ in range(n)]
        n = r.int(); e['mounts'] = []
        for _ in range(n):
            q = {'type': r.str(), 'pskel': r.str(), 'sskel': r.str()}
            q['pri'] = [r.str() for _ in range(r.int())]; q['sec'] = [r.str() for _ in range(r.int())]
            e['mounts'].append(q)
        e['torch'] = [r.tok() for _ in range(7)]
        return e

    files = {}

    def remap(path):
        if not path:
            return path
        rel = path.replace("\\", "/")
        if not os.path.exists(os.path.join(DD, rel)):
            return rel                                    # served from the base game's packs
        if rel.lower().startswith("unit_sprites/"):
            dst = rel if not os.path.exists(P(rel)) else "unit_sprites/medm/" + rel.split("/", 1)[1]
        else:
            dst = f"{CREL}/{rel.split('/', 1)[1]}"
        files[rel] = dst
        return dst

    new = []
    for n in SOURCES:
        e = medm_entry(n)
        t = next(x for x in e['tex'] if x[0] == SRC_FAC)
        a = next((x for x in e['att'] if x[0] == SRC_FAC), e['att'][0] if e['att'] else None)
        new.append({'name': "medm_" + n.lower(), 'flag': e['flag'] if re.fullmatch(r'\d+', e['flag']) else '1',
                    'lods': [(remap(p), d) for p, d in e['lods']],
                    'tex': [(f, remap(t[1]), remap(t[2]), remap(t[3])) for f in FACS],
                    'att': [(f, remap(a[1]), remap(a[2]), a[3]) for f in FACS] if a else [],
                    'mounts': e['mounts'], 'torch': e['torch']})
        print(" ", new[-1]['name'], new[-1]['lods'][0][0], "|", new[-1]['tex'][0][1], "|",
              new[-1]['att'][0][1] if a else "-")
    add_entries(new)
    log = []
    for s, d in sorted(files.items()):
        dst = P(*d.split("/"))
        if os.path.exists(dst):
            continue
        log.append(d)
        if not DRY:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(os.path.join(DD, s), dst)
    if not DRY:
        os.makedirs(BK, exist_ok=True)
        open(os.path.join(BK, "copied_files.txt"), "a").write("".join(x + "\n" for x in log))
    print(f"files: {len(files)} referenced, {len(log)} copied")

elif MODE == "install":
    STAGE = SRC
    CUSTOM = P("unit_models", "_Units", "ss63_custom")
    man = {m['name']: m for m in json.load(open(os.path.join(STAGE, "manifest.json")))}
    want = [x for _, ms in TIERS for x in ms]
    assert set(want) == set(man), ("manifest mismatch", set(want) ^ set(man))
    st = rd(MODELDB)
    D = {e['name']: e for e in parse(st)[2]}
    new = []
    for n in want:
        m = man[n]; src = D[m['src_entry']]
        new.append({'name': n, 'flag': src['flag'], 'lods': [(m['mesh'], src['lods'][0][1])],
                    'tex': [(f, m['body'][0], m['body'][1], m['sprite']) for f in FACS],
                    'att': [(f, m['att'][0], m['att'][1], 0) for f in FACS],
                    'mounts': [m['mount']], 'torch': src['torch']})
    add_entries(new)
    log = []
    for f in sorted(os.listdir(STAGE)):
        if f.endswith((".mesh", ".texture")):
            log.append("unit_models/_Units/ss63_custom/" + f)
            if not DRY:
                shutil.copy2(os.path.join(STAGE, f), os.path.join(CUSTOM, f))
    if not DRY:
        os.makedirs(BK, exist_ok=True)
        open(os.path.join(BK, "copied_files.txt"), "a").write("".join(x + "\n" for x in log))
    print("stage files ->", len(log))

    # ---------- EDU: soldier line -> mixed soldiers block, no officers, no armour_ug lines ----------
    edu = rd(EDU)
    m = re.search(r'(?m)^type\s+%s[ \t]*\r?$' % re.escape(UNIT), edu)
    nxt = re.compile(r'(?m)^type\s').search(edu, m.end())
    s, t = m.start(), nxt.start()
    blk = edu[s:t]
    nl = "\r\n" if "\r\n" in blk else "\n"
    sol = re.search(r'(?m)^soldier\s+[^,]+,\s*([^\r\n]*?)\s*\r?$', blk)
    assert sol, "soldier line"
    lines = [f"soldiers         {sol.group(1)}", "{", f"    skeleton  {TIERS[0][1][0]}"]
    for tier, ms in TIERS:
        lines += [f"    {tier}", "    {"] + [f"        {x}" for x in ms] + ["    }"]
    lines.append("}")
    blk = blk[:sol.start()] + nl.join(lines) + blk[sol.end():]
    blk = re.sub(r'(?m)^(officer|armour_ug_levels|armour_ug_models)\s+[^\n]*\n', "", blk)  # officers crash a soldiers block
    edu = edu[:s] + blk + edu[t:]
    wr(EDU, edu)
    print(blk)
else:
    sys.exit("mode must be import or install")
print("DRY RUN" if DRY else "done")
