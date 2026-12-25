"""Every model a unit shows (soldier, armour-upgrade looks, its mount's model) needs a texture row for each faction that
owns the unit - without one the engine draws nothing (look-check 2026-11-24: the Moriquendi Gladeriders' horses were
invisible, since SS6.3's Mount_Nazgul_Horse only had rows for uruks/slave/merc). gaps() lists the holes; apply() adds a
row per missing faction, copying the 'merc' row (else the first) - textures and attachment textures alike.
usage: python faction_textures.py [--dry] [--mounts-only]     backup: data/_backup_me_lookcheck_2026-11-24"""
import os, re, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "unit_models")]
from modeldb import parse, emit

SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))
EDU, MOUNT = os.path.join(SD, "export_descr_unit.txt"), os.path.join(SD, "descr_mount.txt")
DB = os.path.join(SD, "unit_models", "battle_models.modeldb")
BACKUP = os.path.join(SD, "_backup_me_lookcheck_2026-11-24")
rd = lambda p: open(p, encoding="latin-1", newline="").read()


def _get(b, k):
    m = re.search(rf"(?m)^{k}[ \t]+([^;\r\n]*)", b)
    return m.group(1).strip() if m else ""


def mount_models():
    out = {}
    for blk in re.split(r"(?m)^(?=type\s)", rd(MOUNT)):
        m, mo = re.match(r"type[ \t]+([^;\r\n]+)", blk), re.search(r"(?m)^model[ \t]+(\S+)", blk)
        if m and mo:
            out[m.group(1).strip().lower()] = mo.group(1)
    return out


def _source(rows, fac):
    """The row a missing faction copies: a new faction takes its template faction's (its banner bearer then carries
    that faction's flag, not a random one), else 'merc', else the first."""
    import new_factions as nf
    sys.path.insert(0, os.path.join(HERE, ".."))
    from horde_split.common import FACTIONS as HS          # horde split 2026-12-11: ratswarm -> forest, ...
    tmpl = nf.TEMPLATE.get(fac) or HS.get(fac, {}).get("template", "")
    by = {r[0].lower(): r for r in rows}
    return by.get(tmpl.lower()) or by.get("merc") or rows[0]


def character_models():
    """[(battle model, faction)] from descr_character.txt: the faction's generals/captains/agents in battle (crash #3
    of the look-check: 'no texture specified for model dwarf_captain and faction name duergar' = the general)."""
    out, facs = [], []
    for l in rd(os.path.join(SD, "descr_character.txt")).splitlines():
        l = l.split(";")[0].strip()
        m = re.match(r"faction\s+(.+)$", l)
        if m:
            facs = [f.strip() for f in m.group(1).split(",") if f.strip()]
        m = re.match(r"battle_model\s+(\S+)", l)
        if m:
            out += [(m.group(1), f) for f in facs]
    return out


def gaps(mounts_only=False):
    """{model (lower): set of factions without a texture row}: every EDU unit's models for its owners, and every
    faction's character battle models (descr_character)."""
    ents = {}
    for e in parse(rd(DB))[2]:
        ents.setdefault(e["name"].lower(), e)            # the first entry of a name is the one used
    mm = mount_models()
    out = {}
    for b in re.split(r"\r?\n(?=type\s)", rd(EDU)):
        own = [x.strip() for x in _get(b, "ownership").split(",") if x.strip()]
        models = [] if mounts_only else ([_get(b, "soldier").split(",")[0].strip()]
                                         + [x.strip() for x in _get(b, "armour_ug_models").split(",") if x.strip()]
                                         + re.findall(r"(?m)^officer[ \t]+([^;\s]+)", b))   # officers: fatal in battle
        if _get(b, "mount").lower() in mm:
            models.append(mm[_get(b, "mount").lower()])
        for m in models:
            e = ents.get(m.lower())
            if not e or not e["tex"]:
                continue
            have = {r[0].lower() for r in e["tex"]}
            lack = {f for f in own if f.lower() not in have}
            if lack:
                out.setdefault(m.lower(), set()).update(lack)
    if not mounts_only:
        for m, f in character_models():
            e = ents.get(m.lower())
            if e and e["tex"] and f.lower() not in {r[0].lower() for r in e["tex"]}:
                out.setdefault(m.lower(), set()).add(f)
    return out


def apply(dry, mounts_only=False):
    G = gaps(mounts_only)
    t = rd(DB)
    ents = {}
    for e in parse(t)[2]:
        ents.setdefault(e["name"].lower(), e)
    print(f"{len(G)} models, {sum(len(v) for v in G.values())} rows to add", "(dry)" if dry else "")
    for m, facs in sorted(G.items()):
        print(f"  {m}: {', '.join(sorted(facs))}")
    if dry or not G:
        return G
    os.makedirs(BACKUP, exist_ok=True)
    dst = os.path.join(BACKUP, "battle_models.modeldb")
    if not os.path.exists(dst):
        shutil.copy2(DB, dst)
    for m in sorted(G, key=lambda k: -ents[k]["span"][0]):     # bottom-up: earlier spans stay valid
        e = ents[m]
        e["tex"] = e["tex"] + [(f,) + _source(e["tex"], f)[1:] for f in sorted(G[m])]
        if e["att"]:
            e["att"] = e["att"] + [(f,) + _source(e["att"], f)[1:] for f in sorted(G[m]) if f.lower() not in {r[0].lower() for r in e["att"]}]
        s, end = e["span"]
        t = t[:s] + emit(e) + t[end:]
    open(DB, "w", encoding="latin-1", newline="").write(t)
    return G


if __name__ == "__main__":
    apply("--dry" in sys.argv, "--mounts-only" in sys.argv)
