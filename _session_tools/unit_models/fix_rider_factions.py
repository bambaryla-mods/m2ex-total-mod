"""Invisible soldiers: every model a unit uses (soldier line, armour_ug_models, the models of a mixed `soldiers {}`
block, officers) must have a modeldb texture line for every faction that owns the unit. Missing factions get a copy
of the model's `merc` texture/attachment lines (else its first ones). Companion of fix_mount_factions.py.
usage: python fix_rider_factions.py <SS6.3/data> [--apply]      (2026-11-16; backup data/_backup_rider_factions_2026-11-16)"""
import sys, os, re, shutil, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modeldb import parse, emit

DATA = sys.argv[1]; APPLY = "--apply" in sys.argv
MODELDB = os.path.join(DATA, "unit_models", "battle_models.modeldb")
t = open(MODELDB, encoding="latin-1", newline="").read()
count, cspan, E = parse(t)
D = {e['name'].lower(): e for e in E}

need = collections.defaultdict(lambda: collections.defaultdict(list))
for b in re.split(r'\n(?=type\s)', open(os.path.join(DATA, "export_descr_unit.txt"), encoding="latin-1").read()):
    m = re.match(r'type\s+(.+?)\s*$', b.split('\n')[0])
    o = re.search(r'^ownership\s+([^;\r\n]*)', b, re.M)
    if not (m and o):
        continue
    own = [x.strip() for x in o.group(1).split(',') if x.strip()]
    models = set()
    s = re.search(r'^soldier\s+([^,\s]+)', b, re.M)
    if s:
        models.add(s.group(1))
    a = re.search(r'^armour_ug_models\s+([^;\r\n]*)', b, re.M)
    if a:
        models |= {x.strip() for x in a.group(1).split(',') if x.strip()}
    models |= set(re.findall(r'^officer\s+(\S+)', b, re.M))
    blk = re.search(r'^soldiers\s+[^\n]*\n\{(.*?)\n\}', b, re.M | re.S)
    if blk:
        for ln in blk.group(1).splitlines():
            w = ln.strip()
            if w and not w.startswith(('skeleton', 'default', 'armour', '{', '}', ';')) and ' ' not in w:
                models.add(w)
            sk = re.match(r'skeleton\s+(\S+)', w)
            if sk:
                models.add(sk.group(1))
    for md in models:
        e = D.get(md.lower())
        if e is None:
            continue
        have = {x[0] for x in e['tex']}
        for f in own:
            if f not in have:
                need[e['name'].lower()][f].append(m.group(1))

edits = []
for key, fs in sorted(need.items()):
    e = D[key]
    tex = next((x for x in e['tex'] if x[0] == "merc"), e['tex'][0])
    att = next((x for x in e['att'] if x[0] == "merc"), e['att'][0] if e['att'] else None)
    for f in sorted(fs):
        e['tex'].append((f,) + tuple(tex[1:]))
        if att is not None and f not in {x[0] for x in e['att']}:
            e['att'].append((f,) + tuple(att[1:]))
    edits.append(e)
    print(f"{e['name']}: + {', '.join(sorted(fs))}  (copy of {tex[0]}) <- {', '.join(sorted({u for us in fs.values() for u in us}))[:150]}")

out = t
for e in sorted(edits, key=lambda e: -e['span'][0]):
    a, b = e['span']
    out = out[:a] + emit(e) + out[b:]
c2, _, E2 = parse(out)
assert c2 == count and len(E2) == len(E)
print(f"{len(edits)} models, {sum(len(f) for f in need.values())} faction lines added")
if APPLY:
    bk = os.path.join(DATA, "_backup_rider_factions_2026-11-16")
    os.makedirs(bk, exist_ok=True)
    if not os.path.exists(os.path.join(bk, "battle_models.modeldb")):
        shutil.copy2(MODELDB, bk)
    open(MODELDB, "w", encoding="latin-1", newline="").write(out)
    print("written")
else:
    print("dry run; --apply to write")
