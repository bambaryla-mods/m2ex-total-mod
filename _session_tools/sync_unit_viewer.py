"""Mirror the unit viewer's code from mods/Medieval2-GUI-Toolkit into SS6.3/unit_viewer (the repository copy).

    python sync_unit_viewer.py            copy what changed, delete what the toolkit no longer has
    python sync_unit_viewer.py --check    only report; exit code 1 when the copy is out of date

Copied: the code and docs (.py .js .html .css .bat .txt, LICENSE, NOTICE) and the toolkit's own data files
(web/i18n/*.json, unittransfer/data). Never copied: runtime/ (the bundled Python), config/ (your picks, comments,
marks and caches), __pycache__, backups (*.bak*, *.before*) and temp files. The toolkit folder is only read.
"""
import fnmatch
import os
import shutil
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(TOOLS)
SRC = os.path.join(os.path.dirname(MOD), "Medieval2-GUI-Toolkit")
DST = os.path.join(MOD, "unit_viewer")

SKIP_DIRS = {"runtime", "config", "__pycache__", ".git"}
KEEP_NAMES = {"LICENSE", "NOTICE"}
KEEP_EXT = {".py", ".js", ".html", ".css", ".bat", ".txt", ".md"}
KEEP_DATA = ("web/i18n/*.json", "unittransfer/data/*", "unittransfer/data/**/*")
SKIP_PATTERNS = ("*.bak*", "*.before*", "*.tmp", "*.pyc", "*.orig")


def wanted(rel):
    name = os.path.basename(rel)
    if any(fnmatch.fnmatch(name, p) for p in SKIP_PATTERNS):
        return False
    if name in KEEP_NAMES or os.path.splitext(name)[1].lower() in KEEP_EXT:
        return True
    return any(fnmatch.fnmatch(rel, p) for p in KEEP_DATA)


def listing(root, filt):
    out = {}
    for d, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS)
        for f in files:
            full = os.path.join(d, f)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            if filt(rel):
                out[rel] = full
    return out


def same(a, b):
    if os.path.getsize(a) != os.path.getsize(b):
        return False
    with open(a, "rb") as fa, open(b, "rb") as fb:
        return fa.read() == fb.read()


def main(argv):
    check = "--check" in argv
    if not os.path.isdir(SRC):
        print(f"no toolkit at {SRC}")
        return 2
    src = listing(SRC, wanted)
    dst = listing(DST, lambda rel: True) if os.path.isdir(DST) else {}
    new = sorted(r for r in src if r not in dst)
    changed = sorted(r for r in src if r in dst and not same(src[r], dst[r]))
    gone = sorted(r for r in dst if r not in src)
    for label, rows in (("new", new), ("changed", changed), ("removed", gone)):
        for r in rows:
            print(f"{label:8} {r}")
    if check:
        if new or changed or gone:
            print(f"unit_viewer is out of date: run python _session_tools/sync_unit_viewer.py")
            return 1
        print("unit_viewer is up to date")
        return 0
    for r in new + changed:
        os.makedirs(os.path.dirname(os.path.join(DST, r)), exist_ok=True)
        shutil.copy2(src[r], os.path.join(DST, r))
    for r in gone:
        os.remove(dst[r])
    for d, dirs, files in os.walk(DST, topdown=False):  # drop folders the removals emptied
        if d != DST and not os.listdir(d):
            os.rmdir(d)
    print(f"{len(new)} new, {len(changed)} changed, {len(gone)} removed ({len(src)} files in unit_viewer)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
