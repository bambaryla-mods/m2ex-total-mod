"""Register models built by build_gunmen.py in any mod: copy the files into data/ and add battle_models.modeldb entries.
usage: python register_gunmen.py <mod>/data <out_dir> --factions england,merc,slave [--dry]

<out_dir> is build_gunmen's output folder (the .mesh/.texture files and manifest.json). The files go to the folder
the manifest's paths name (build_gunmen --prefix). Each model gets one entry: the source model's flag, LOD distance and
torch, the new mesh, the body/attachment sheets for every faction given, and the gun donor's mount. List every faction
that can field the unit, plus merc if it can be hired (a missing merc line is a fatal assert in battle).
The modeldb is backed up once to battle_models.modeldb.before_gunmen. Units, buildings and text are not touched:
add the EDU block, recruit lines, export_units text and cards yourself (see install.py, or install_gunmen.py for SS6.3).
"""
import sys, os, json, shutil, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modeldb import parse, emit


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("data", help="the mod's data folder")
    ap.add_argument("out", help="build_gunmen.py's output folder")
    ap.add_argument("--factions", required=True, help="comma-separated faction names for the texture lines")
    ap.add_argument("--dry", action="store_true", help="check and report, change nothing")
    a = ap.parse_args(argv)
    facs = [f.strip() for f in a.factions.split(",") if f.strip()]
    man = json.load(open(os.path.join(a.out, "manifest.json"), encoding="utf-8"))
    db_path = os.path.join(a.data, "unit_models", "battle_models.modeldb")
    t = open(db_path, encoding="latin-1", newline="").read()
    count, (c0, c1), E = parse(t)
    D = {e['name']: e for e in E}
    clash = [m['name'] for m in man if m['name'] in D]
    if clash:
        sys.exit(f"already in the modeldb: {', '.join(clash)} (remove those entries or rename the targets)")
    missing = [m['src_entry'] for m in man if m['src_entry'] not in D]
    if missing:
        sys.exit(f"source models not in the modeldb: {', '.join(missing)}")

    new, files = [], []
    for m in man:
        src = D[m['src_entry']]
        new.append({'name': m['name'], 'flag': src['flag'], 'lods': [(m['mesh'], src['lods'][0][1])],
                    'tex': [(f, m['body'][0], m['body'][1], m['sprite']) for f in facs],
                    'att': [(f, m['att'][0], m['att'][1], 0) for f in facs],
                    'mounts': [m['mount']], 'torch': src['torch']})
        for rel in [m['mesh'], *m['body'], *m['att']]:
            local = os.path.join(a.out, os.path.basename(rel))
            if os.path.exists(local) and rel.endswith((".mesh", ".texture")) and os.path.basename(rel).startswith(m['name']):
                files.append((local, os.path.join(a.data, *rel.split("/"))))
            elif not os.path.exists(os.path.join(a.data, *rel.split("/"))):
                sys.exit(f"{m['name']}: {rel} is neither built nor in data/")

    body = t[:c0] + str(count + len(new)) + t[c1:]
    if not body.endswith("\r\n"):
        body += " \r\n"
    body += "".join(emit(e) for e in new)
    c2, _, E2 = parse(body)
    assert c2 == count + len(new) and {e['name'] for e in E2} >= {m['name'] for m in man}
    print(f"modeldb: {count} -> {c2} ({len(new)} new: {', '.join(m['name'] for m in man)}); {len(files)} files to copy")
    if a.dry:
        print("dry run: nothing written")
        return 0
    bak = db_path + ".before_gunmen"
    if not os.path.exists(bak):
        shutil.copy2(db_path, bak)
    for src, dst in files:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
    open(db_path, "w", encoding="latin-1", newline="").write(body)
    print(f"written; backup {bak}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
