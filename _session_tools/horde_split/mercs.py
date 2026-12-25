"""Area `mercs` (review M3, 2026-12-12): descr_mercenaries.txt offers every dead faction (religion evil) the same
`;undead` lines in every pool, so the Drowned Fleet could hire Knights of the Marshes. Now each pool keeps only the
`;undead` lines of the dead family the land decides (family_at: the pool's first region; Europe by dead_homes.nut);
stock numbers stay as they were. plan works from the pre-split file (the backup), so it is idempotent, and unplan
puts each pool's original `;undead` lines back; a line the live pool still holds keeps its live price (the stat
generator writes those). The lines' writer, gen_merc_undead.py, predates the per-province
pools and must not be re-run (it would wipe the per-province stock); re-run this area after any merc rebuild."""
import os, re
from . import common as C
from . import strat as S
from . import cscript as CS
from . import units as U

PATH = os.path.join(C.SD, "world", "maps", "campaign", "imperial_campaign", "descr_mercenaries.txt")
POOL = re.compile(r"(?ms)^pool[ \t]+(\S+)[ \t]*\r?\n.*?(?=^pool[ \t]|\Z)")
UNDEAD = re.compile(r"(?m)^[ \t]*unit[ \t]+(.+?)[ \t]+exp\b[^\r\n]*;undead[^\r\n]*\r?\n")


def original_text(strict=False):
    bak = os.path.join(C.BACKUP, os.path.relpath(PATH, C.SS))
    if strict and not os.path.exists(bak):
        raise FileNotFoundError(f"no pre-split backup {bak}: cannot restore the original")
    t = C.rd(bak if os.path.exists(bak) else PATH)
    for old, new in (("Mainz", "Calais"), ("Linz", "Leszno")):        # provinces dropped on 2026-12-18: their pools went to new ones (world_sat/towns.py)
        t = re.sub(rf"(?m)^(pool \w+__|[ \t]*regions[ \t]+){old}_Province", rf"\g<1>{new}_Province", t)
    return t


def _pools(text):
    """{pool name: [its ;undead lines]}"""
    return {m.group(1): [u.group(0) for u in UNDEAD.finditer(m.group(0))] for m in POOL.finditer(text)}


def dead_homes():
    """{province: dead faction} of script/ss63/dead_homes.nut, the table evil_kin.holderAt reads (user 2026-12-14)"""
    src = C.rd(os.path.join(C.SS, "script", "ss63", "dead_homes.nut"))
    return {p + "_Province": f for f, body in re.findall(r"(?ms)^    (\w+) = \[(.*?)\]", src)
            for p in re.findall(r'"([^"]+)"', body)}


# the satellite world map (2026-12-17) moved these pools nearer to another dead domain; they keep the family they had
MAP_KEPT = {'Sygnak_Province': 'undead', 'Ufa_Province': 'cairndead'}


def family_at(pool_block):
    """the dead faction of the pool's first region: fixed in Europe (dead_homes), else the one whose land holds it"""
    reg = re.search(r"(?m)^[ \t]*regions[ \t]+(\S+)", pool_block).group(1)
    home = MAP_KEPT.get(reg) or dead_homes().get(reg)
    if home:
        return home
    x, y = S.settlement_tile(reg)
    return CS.faction_at(x, y, "dead")


COST = re.compile(r"\bcost[ \t]+\d+")

# units the pre-split lines never had (user 2026-12-14: the Barrow pools sold two skeleton units only). Each gets the
# pool's STOCK_LIKE line (every pool has one; scarcer than the skeleton foot) with its own name and unit file price.
ADDED = {"cairndead": ["tw_draugr", "tw_draugr_spearmen", "tw_draugr_archers"]}
STOCK_LIKE = "Tomb Skeleton Horsemen"
# no monsters for hire: a pool cannot wait for turn 85 (monster_gate.py, user 2026-12-18)
DROPPED = {"Tomb Ushabti", "Tomb Ushabti Great Bows"}


def _prices(units):
    """{unit: recruit price in the unit file}"""
    edu = C.rd(U.EDU)
    return {u: re.search(rf"(?ms)^type[ \t]+{re.escape(u)}[ \t]*\r?$.*?^stat_cost[ \t]+\d+[ \t]*,[ \t]*(\d+)", edu).group(1)
            for u in units}


def _live_prices(lines, live):
    """lines with the price of the same line (unit, experience) in live"""
    key = lambda l: (UNDEAD.match(l).group(1).strip(), re.search(r"\bexp[ \t]+(\d+)", l).group(1))
    cost = {key(l): COST.search(l).group(0) for l in live}
    return [COST.sub(cost.get(key(l)) or COST.search(l).group(0), l) for l in lines]


def _put(text, lines_of):
    """text with each pool's ;undead lines replaced by lines_of[pool] (at the first old one's place)"""
    def one(m):
        blk, name = m.group(0), m.group(1)
        if name not in lines_of:
            return blk
        new = "".join(_live_prices(lines_of[name], [u.group(0) for u in UNDEAD.finditer(blk)]))
        first = UNDEAD.search(blk)
        if first is None:
            return blk
        return blk[:first.start()] + new + UNDEAD.sub("", blk[first.start():])
    return POOL.sub(one, text)


def plan(text):
    orig = original_text()
    keep = {}
    prices = _prices([u for us in ADDED.values() for u in us])
    for m in POOL.finditer(orig):
        lines = [u.group(0) for u in UNDEAD.finditer(m.group(0))]
        if not lines:
            continue
        f = family_at(m.group(0))
        keep[m.group(1)] = [l for l in lines if f in U.FAMILY.get(UNDEAD.match(l).group(1).strip(), [f])
                            and UNDEAD.match(l).group(1).strip() not in DROPPED]
        if f in ADDED:
            stock = next(l for l in lines if UNDEAD.match(l).group(1).strip() == STOCK_LIKE)
            keep[m.group(1)] += [COST.sub(f"cost {prices[u]}", stock.replace(STOCK_LIKE, u, 1)) for u in ADDED[f]]
    return _put(text, keep)


def unplan(text):
    return _put(text, _pools(original_text(strict=True)))


def apply(dry=False):
    cur = C.rd(PATH)
    new = plan(cur)
    if dry:
        a, b = sum(map(len, _pools(cur).values())), sum(map(len, _pools(new).values()))
        return f"mercs: {'would change' if new != cur else 'unchanged'} ({a} -> {b} ;undead lines)"
    if new != cur:
        C.backup(PATH)
        C.wr(PATH, new)
    return "mercs: applied"


def remove():
    cur = C.rd(PATH)
    new = unplan(cur)
    if new != cur:
        C.wr(PATH, new)
    return "mercs: removed"
