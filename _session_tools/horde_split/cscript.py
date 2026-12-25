"""Area `cscript`: campaign_script.txt - the scripted spawns (spawn_army) of the old forest/undead go to the faction
of their kind whose land they stand on (areas.json), else the one with the nearest settlement ("the land decides"),
and every unit the new faction does not own becomes one of its family units of the same category and class (the
first unit, the general's, becomes the faction's general unit). Values are computed from the pre-split file (the
backup), so plan is idempotent and unplan puts back exactly the changed spawn blocks.
Also: every new faction gets a copy of its template's treasury monitors (monitor_event PreFactionTurnStart FactionType
forest|undead: caps, bailouts, recruit-pool freeze) and of the AI kings-purse block, between ';hs_split clone' and
';hs_split end' lines, which unplan strips."""
import os, re
from . import common as C
from . import areas as A
from . import strat as S
from . import units as UN

PATH = os.path.join(C.STRAT_DIR, "campaign_script.txt")
BLOCK = re.compile(r"(?ms)^[ \t]*spawn_army[ \t]*\r?\n.*?^[ \t]*end[ \t]*\r?$")
FAC = re.compile(r"(?m)^([ \t]*faction[ \t]+)(\w+)")
XY = re.compile(r"(?m)^[ \t]*character[ \t]+.*?\bx[ \t]+(\d+)[ \t]*,[ \t]*y[ \t]+(\d+)")
UNIT = re.compile(r"(?m)^([ \t]*unit[ \t]+)(.+?)([ \t]+exp[ \t].*)$")
CLONES = re.compile(r"(?ms)^[ \t]*;hs_split clone[ \t]*\n.*?^[ \t]*;hs_split end[ \t]*\n")
MONITOR = re.compile(r"(?ms)^monitor_event PreFactionTurnStart FactionType (forest|undead)[ \t]*\n.*?^end_monitor[ \t]*\n")
PURSE = re.compile(r"(?m)^([ \t]*)if I_IsFactionAIControlled (forest|undead)[ \t]*\n[ \t]*increment_kings_purse \2 \d+[ \t]*\n"
                   r"[ \t]*end_if[ \t]*\n")


def original_text(strict=False):
    bak = os.path.join(C.BACKUP, os.path.relpath(PATH, C.SS))
    if strict and not os.path.exists(bak):
        raise FileNotFoundError(f"no pre-split backup {bak}: cannot restore the original")
    return C.rd(bak if os.path.exists(bak) else PATH)


_TILES = {}


def faction_at(x, y, kind):
    """The faction of this kind holding the land at (x, y), else the one with the nearest settlement."""
    areas = A.load()
    f = areas.get(S.region_at(x, y) or "")
    if f in C.FACTIONS and C.FACTIONS[f]["kind"] == kind:
        return f
    if kind not in _TILES:
        _TILES[kind] = [(S.settlement_tile(p), g) for p, g in areas.items() if C.FACTIONS[g]["kind"] == kind]
    return min(_TILES[kind], key=lambda t: (t[0][0] - x) ** 2 + (t[0][1] - y) ** 2)[1]


def spawns(text):
    """[(faction, x, y, [units])] of every spawn_army block, in file order."""
    out = []
    for m in BLOCK.finditer(text):
        b = m.group(0)
        f, xy = FAC.search(b), XY.search(b)
        out.append((f.group(2) if f else None, int(xy.group(1)) if xy else None, int(xy.group(2)) if xy else None,
                    [u.group(2).strip() for u in UNIT.finditer(b)]))
    return out


def _rewrite(block):
    fm, xy = FAC.search(block), XY.search(block)
    if not fm or fm.group(2) not in C.FACTIONS or not xy:
        return block
    f = faction_at(int(xy.group(1)), int(xy.group(2)), C.FACTIONS[fm.group(2)]["kind"])
    block = block[:fm.start(2)] + f + block[fm.end(2):]
    edu, fam = S._edu(), S._family(f)
    first = [True]

    def unit(m):
        u = m.group(2).strip()
        own = UN.owners(u)
        ok = own is None or f in own
        if first[0]:
            first[0] = False
            rep = None if ok else S._general(f)
        elif ok:
            rep = None
        else:
            want = edu.get(u, ("infantry", "light"))
            rep = next((x for x in fam if edu[x] == want), None) or \
                next((x for x in fam if edu[x][0] == want[0]), None) or fam[0]
        return m.group(0) if rep is None else m.group(1) + rep + m.group(3)
    return UNIT.sub(unit, block)


def _members(tpl):
    return [f for f in C.NEW if C.FACTIONS[f]["template"] == tpl]


def _clone(m):
    """the matched monitor / purse block, followed by one copy per new faction of its template"""
    blk = m.group(0)
    tpl, ind = (m.group(2), m.group(1)) if m.re is PURSE else (m.group(1), "")
    if "spawn_army" in blk:
        return blk
    copies = "".join(re.sub(rf"\b{tpl}\b", f, blk) for f in _members(tpl))
    return blk + f"{ind};hs_split clone\n" + copies + f"{ind};hs_split end\n"


def plan(text):
    text = CLONES.sub("", text)
    text = BLOCK.sub(lambda m: _rewrite(m.group(0)), text)
    text = MONITOR.sub(_clone, text)
    return PURSE.sub(_clone, text)


def unplan(text):
    text = CLONES.sub("", text)
    orig = [m.group(0) for m in BLOCK.finditer(original_text(strict=True))]
    cur = list(BLOCK.finditer(text))
    if len(orig) != len(cur):
        raise RuntimeError(f"campaign_script: {len(cur)} spawn_army blocks, the backup has {len(orig)}")
    out, pos = [], 0
    for m, o in zip(cur, orig):
        out += [text[pos:m.start()], o if _rewrite(o) == m.group(0) else m.group(0)]
        pos = m.end()
    return "".join(out) + text[pos:]


def apply(dry=False):
    cur = C.rd(PATH)
    new = plan(cur)
    if dry:
        n = sum(1 for a, b in zip(spawns(cur), spawns(new)) if a != b)
        return f"cscript: {'would change' if new != cur else 'unchanged'} ({n} spawns changed)"
    if new != cur:
        C.backup(PATH)
        C.wr(PATH, new)
    return "cscript: applied"


def remove():
    cur = C.rd(PATH)
    new = unplan(cur)
    if new != cur:
        C.wr(PATH, new)
    return "cscript: removed"
