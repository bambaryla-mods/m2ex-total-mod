"""Card folders for the ten new factions (docs/superpowers/plans/2026-12-11-horde-split.md).

The game looks up a unit's cards as ui/units/<faction>/#<dictionary>.tga and ui/unit_info/<faction>/<dictionary>_info.tga.
Each new faction gets the cards of every unit it owns plus the agent cards, copied from its template folder
(forest / undead) or, failing that, from the first folder that has the card. Files are recorded in the manifest and
removed by --remove. Run build_cards afterwards: it renders the new units' real cards into every folder they sit in."""
import os, re, shutil
from . import common as C
from .units import EDU, edu_owners

UI = os.path.join(C.SD, "ui")
SUBS = (("units", "#{}.tga"), ("unit_info", "{}_info.tga"))


def dictionary(edu, t):
    b = re.search(r"(?ms)^type\s+%s\s*$.*?(?=^type\s|\Z)" % re.escape(t), edu).group(0)
    return re.search(r"(?m)^dictionary\s+(\S+)", b).group(1)


def _index():
    """sub -> lower file name -> [paths], template folders searched first by the caller"""
    idx = {}
    for sub, _ in SUBS:
        d = idx.setdefault(sub, {})
        root = os.path.join(UI, sub)
        for fac in sorted(os.listdir(root)):
            p = os.path.join(root, fac)
            if os.path.isdir(p) and fac not in C.NEW:
                for n in os.listdir(p):
                    d.setdefault(n.lower(), []).append(os.path.join(p, n))
    return idx


def _pick(idx, sub, name, tmpl):
    found = idx[sub].get(name.lower(), [])
    for want in (tmpl, "mercs"):
        for p in found:
            if os.path.basename(os.path.dirname(p)).lower() == want:
                return p
    return found[0] if found else None


def plan(edu):
    """([(source, destination)], [missing (faction, sub, file)])"""
    idx, own = _index(), edu_owners(edu)
    pairs, missing = [], []
    for f in C.NEW:
        tmpl = C.FACTIONS[f]["template"]
        names = {sub: set() for sub, _ in SUBS}
        for t, owners in own.items():
            if f in owners:
                d = dictionary(edu, t)
                for sub, pat in SUBS:
                    names[sub].add(pat.format(d))
        for sub, pat in SUBS:          # agent / portrait cards of the template folder
            tdir = os.path.join(UI, sub, tmpl)
            for n in os.listdir(tdir):
                if not (n.startswith("#") or n.lower().endswith("_info.tga")):
                    names[sub].add(n)
        for sub, _ in SUBS:
            for n in sorted(names[sub]):
                src = _pick(idx, sub, n, tmpl)
                if src is None:
                    missing.append((f, sub, n)); continue
                pairs.append((src, os.path.join(UI, sub, f, n)))
    return pairs, missing


def apply(dry=False):
    pairs, missing = plan(C.rd(EDU))
    todo = [(s, d) for s, d in pairs if not os.path.exists(d)]
    if dry:
        return f"cards: would copy {len(todo)} of {len(pairs)}, missing {len(missing)} {missing[:5]}"
    man = C.load_manifest()
    made = set(man.get("cards", []))
    for s, d in todo:
        os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copy2(s, d)
        made.add(os.path.relpath(d, C.SD))
    man["cards"] = sorted(made); C.save_manifest(man)
    return f"cards: copied {len(todo)}, {len(made)} in manifest, missing {len(missing)} {missing[:5]}"


def remove():
    man = C.load_manifest()
    for rel in man.pop("cards", []):
        p = os.path.join(C.SD, rel)
        if os.path.exists(p):
            os.remove(p)
    for sub, _ in SUBS:
        for f in C.NEW:
            p = os.path.join(UI, sub, f)
            if os.path.isdir(p) and not os.listdir(p):
                os.rmdir(p)
    C.save_manifest(man)
    return "cards: removed"
