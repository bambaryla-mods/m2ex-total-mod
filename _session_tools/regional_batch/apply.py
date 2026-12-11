"""Regional batch CLI (2026-11-28; docs/superpowers/plans/2026-11-28-regional-batch.md).
usage: python -m regional_batch.apply --summary
       python -m regional_batch.apply --<area> [--<area> ...] (--dry | --apply | --remove) [--root <SS6.3 dir>]
areas: models heads mounts shields units swaps stats realms battles edb   (--remove order: edb battles realms stats swaps units shields mounts heads models)
(shields replaced the cloth repaint 2026-11-28: shields.apply removes a leftover repaint; repaint.py stays for its target list)
Every area module exposes apply(root, dry) -> str and remove(root) -> str; what it wrote is in manifest.json."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
SS = os.path.abspath(os.path.join(HERE, "..", ".."))
ROSTERS = os.path.join(HERE, "rosters.json")
ORDER = ["models", "heads", "mounts", "shields", "units", "swaps", "stats", "realms", "battles", "edb"]
AREAS = {}                                   # area name -> module (registered below as tasks land)


def _register():
    import importlib
    for a in ORDER:
        try:
            AREAS[a] = importlib.import_module(f"regional_batch.{a}")
        except ModuleNotFoundError as ex:
            if ex.name != f"regional_batch.{a}":
                raise


def manifest_path(root):
    return os.path.join(root, "_session_tools", "regional_batch", "manifest.json")


def load_manifest(root):
    p = manifest_path(root)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


def save_manifest(root, m):
    p = manifest_path(root)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(m, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def summary():
    R = json.load(open(ROSTERS, encoding="utf-8"))["nations"]
    out = []
    for nid, v in R.items():
        out.append(f"{nid}: {sum(1 for s in v.get('slots', []) if s.get('src'))} slots "
                   f"({len(v.get('swaps', []))} swaps, {len(v.get('regiment', []))} regiments)")
    return "\n".join(out)


def main(argv):
    if "--summary" in argv:
        print(summary()); return 0
    _register()
    root = argv[argv.index("--root") + 1] if "--root" in argv else SS
    areas = [a for a in ORDER if f"--{a}" in argv]
    unknown = [a for a in areas if a not in AREAS]
    if unknown or not areas:
        print(f"areas available: {sorted(AREAS)}; asked: {areas}"); return 2
    if "--remove" in argv:
        for a in reversed(areas):
            print(f"[{a}] {AREAS[a].remove(root)}")
        return 0
    dry = "--apply" not in argv
    for a in areas:
        print(f"[{a}] {AREAS[a].apply(root, dry)}")
    if dry:
        print("DRY RUN")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
