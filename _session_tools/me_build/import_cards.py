"""Rebel and mercenary copies of the Middle-earth imports' unit cards (2026-11-25; user: 'there were some unit cards
missing on the imported units'). Plan 1 / plan 2 wrote each imported unit's card (ui/units/<faction>/#<dict>.tga) and
info picture (ui/unit_info/<faction>/<dict>_info.tga) into its owners' folders only. The engine also looks in:
  - ui/units/slave + ui/unit_info/slave   for rebel-owned units (rebel armies and garrisons in battle)
  - ui/units/mercs + ui/unit_info/merc     for mercenaries (descr_mercenaries pools, units with mercenary_unit)
This copies the unit's OWN card from its first owning faction's folder into those; it never overwrites a file.
Copied files are listed in me_build/import_cards.json; --revert deletes exactly them.
usage: python import_cards.py [--dry] [--revert]"""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))
MANIFEST = os.path.join(HERE, "import_cards.json")


def _find(folder, name):
    """case-insensitive file lookup in data/<folder>."""
    p = os.path.join(SD, *folder.split("/"))
    if not os.path.isdir(p):
        return None
    want = name.lower()
    hit = next((f for f in os.listdir(p) if f.lower() == want), None)
    return os.path.join(p, hit) if hit else None


def plan():
    edu = open(os.path.join(SD, "export_descr_unit.txt"), encoding="latin-1").read()
    mercs = open(os.path.join(SD, "world", "maps", "campaign", "imperial_campaign", "descr_mercenaries.txt"), encoding="latin-1").read()
    pool = {m.strip() for m in re.findall(r"(?m)^\s*unit\s+([^,\r\n]+?)\s*,", mercs)}
    copies, unresolved = [], []
    for b in re.split(r"\n(?=type\s)", edu):
        m = re.match(r"type\s+(.*?)\s*$", b.split("\n")[0])
        if not m or not (m.group(1).startswith(("me_", "gun_")) or m.group(1).endswith(" me")):
            continue
        t = m.group(1)
        g = lambda k: (re.search(rf"(?m)^{k}[ \t]+([^;\r\n]*)", b) or [0, ""])[1].strip()
        d = g("dictionary").split(";")[0].strip()
        own = [x.strip() for x in g("ownership").split(",") if x.strip()]
        src_fac = next((f for f in own if f != "slave" and _find(f"ui/units/{f}", f"#{d}.tga")), None)
        targets = []
        if "slave" in own:
            targets.append(("slave", "slave"))
        if t in pool or "mercenary_unit" in g("attributes"):
            targets.append(("mercs", "merc"))
        if not targets:
            continue
        if src_fac is None:
            unresolved.append(t)
            continue
        card = _find(f"ui/units/{src_fac}", f"#{d}.tga")
        info = _find(f"ui/unit_info/{src_fac}", f"{d}_info.tga")
        for cf, inf in targets:
            if not _find(f"ui/units/{cf}", f"#{d}.tga"):
                copies.append((card, f"ui/units/{cf}/{os.path.basename(card)}"))
            if info and not _find(f"ui/unit_info/{inf}", f"{d}_info.tga"):
                copies.append((info, f"ui/unit_info/{inf}/{os.path.basename(info)}"))
    return list(dict(((dst.lower(), (src, dst)) for src, dst in copies)).values()), unresolved


def apply(dry):
    copies, unresolved = plan()
    print(f"{len(copies)} files to copy, unresolved (no faction card to copy) {unresolved}", "(dry)" if dry else "")
    if dry:
        return
    done = json.load(open(MANIFEST)) if os.path.exists(MANIFEST) else []
    for src, rel in copies:
        dst = os.path.join(SD, *rel.split("/"))
        if os.path.exists(dst):
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        done.append(rel)
    json.dump(sorted(set(done)), open(MANIFEST, "w"), indent=1)


def revert():
    for rel in json.load(open(MANIFEST)):
        p = os.path.join(SD, *rel.split("/"))
        if os.path.exists(p):
            os.remove(p)
    os.remove(MANIFEST)
    print("reverted")


if __name__ == "__main__":
    revert() if "--revert" in sys.argv else apply("--dry" in sys.argv)
