"""Invisible horses: a mount model is only drawn for the factions listed in its modeldb entry. For every EDU unit
with a mount, each owning faction must have a texture line on every model of that mount (descr_mount `model`, or
the `models { skeleton X  A B }` pool of a mixed mount). Missing factions get a copy of the model's `merc` texture
and attachment lines (else its first ones).
usage: python fix_mount_factions.py <SS6.3/data> [--apply]      (2026-11-16; backup data/_backup_mount_factions_2026-11-16)"""
import sys, os, re, shutil, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modeldb import parse, emit

DATA = sys.argv[1]; APPLY = "--apply" in sys.argv
MODELDB = os.path.join(DATA, "unit_models", "battle_models.modeldb")
t = open(MODELDB, encoding="latin-1", newline="").read()
count, cspan, E = parse(t)
D = {e['name'].lower(): e for e in E}

mounts = {}
for blk in re.split(r'\n(?=type\s)', open(os.path.join(DATA, "descr_mount.txt"), encoding="latin-1").read()):
    m = re.match(r'type\s+([^;\r\n]+?)\s*(;.*)?$', blk.split('\n')[0])
    if not m:
        continue
    mm = re.search(r'^model\s+(\S+)', blk, re.M)
    mb = re.search(r'^models\s*\{(.*?)\}', blk, re.M | re.S)
    if mm:
        mounts[m.group(1).strip()] = [mm.group(1)]
    elif mb:
        w = [x for ln in mb.group(1).splitlines() for x in ln.split()]
        mounts[m.group(1).strip()] = [x for i, x in enumerate(w) if x != 'skeleton' and (i == 0 or w[i - 1] != 'skeleton')]

need = collections.defaultdict(lambda: collections.defaultdict(list))   # model -> faction -> units
for b in re.split(r'\n(?=type\s)', open(os.path.join(DATA, "export_descr_unit.txt"), encoding="latin-1").read()):
    m = re.match(r'type\s+(.+?)\s*$', b.split('\n')[0])
    o = re.search(r'^ownership\s+([^;\r\n]*)', b, re.M)
    mt = re.search(r'^mount\s+([^;\r\n]+?)\s*$', b, re.M)
    if not (m and o and mt) or mt.group(1).strip() not in mounts:
        continue
    for model in dict.fromkeys(mounts[mt.group(1).strip()]):
        e = D.get(model.lower())
        if e is None:
            continue
        have = {x[0] for x in e['tex']}
        for f in (x.strip() for x in o.group(1).split(',')):
            if f and f not in have:
                need[e['name'].lower()][f].append(m.group(1))

edits = []
for key, fs in need.items():
    e = D[key]
    tex = next((x for x in e['tex'] if x[0] == "merc"), e['tex'][0])
    att = next((x for x in e['att'] if x[0] == "merc"), e['att'][0] if e['att'] else None)
    for f in sorted(fs):
        e['tex'].append((f,) + tuple(tex[1:]))
        if att is not None and f not in {x[0] for x in e['att']}:
            e['att'].append((f,) + tuple(att[1:]))
    edits.append(e)
    print(f"{e['name']}: + {', '.join(sorted(fs))}  (copy of {tex[0]})")
    for f, us in sorted(fs.items()):
        print(f"    {f}: {', '.join(us)}")

out = t
for e in sorted(edits, key=lambda e: -e['span'][0]):     # back to front so the spans stay valid
    a, b = e['span']
    out = out[:a] + emit(e) + out[b:]
c2, _, E2 = parse(out)
assert c2 == count and len(E2) == len(E)
for e in edits:
    n = next(x for x in E2 if x['name'] == e['name'])
    assert len(n['tex']) == len(e['tex'])
print(f"{len(edits)} mount models, {sum(len(f) for f in need.values())} faction lines added")
if APPLY:
    bk = os.path.join(DATA, "_backup_mount_factions_2026-11-16")
    os.makedirs(bk, exist_ok=True)
    if not os.path.exists(os.path.join(bk, "battle_models.modeldb")):
        shutil.copy2(MODELDB, bk)
    open(MODELDB, "w", encoding="latin-1", newline="").write(out)
    print("written")
else:
    print("dry run; --apply to write")
