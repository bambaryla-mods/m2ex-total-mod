"""Mercenary hire costs in descr_mercenaries.txt: read them and change only the number after `cost` (2026-12-09).

A line is keyed "<pool>|<unit>|<exp>|<k>", k = how many earlier lines of the same pool name the same unit at the same
experience, so a unit listed twice in one pool keeps two keys, and removing a line of another experience moves no key.
Bytes in, bytes out: every other byte (tabs, comments, CRLF) is kept.
"""
import os, re

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(os.path.dirname(HERE))
PATH = os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign", "descr_mercenaries.txt")

_LINE = re.compile(rb"[^\n]*\n|[^\n]+$")
_POOL = re.compile(rb"^\s*pool\s+(\S+)")
_UNIT = re.compile(rb"^(\s*unit\s+)(.+?)(\s+exp\s+)(\d+)(\s+cost\s+)(\d+)")
_COST = 6


def read(path=PATH):
    with open(path, "rb") as f:
        return f.read()


def _walk(data):
    """yield (line index, key, unit, match) of every merc unit line, plus the line list first"""
    lines = _LINE.findall(data)
    found = []
    pool, seen = "", {}
    for i, line in enumerate(lines):
        m = _POOL.match(line)
        if m:
            pool, seen = m.group(1).decode("latin-1"), {}
            continue
        m = _UNIT.match(line)
        if m:
            unit = m.group(2).decode("latin-1").strip()
            exp = int(m.group(4))
            k = seen.get((unit, exp), 0)
            seen[(unit, exp)] = k + 1
            found.append((i, "%s|%s|%d|%d" % (pool, unit, exp, k), unit, m))
    return lines, found


def read_costs(data):
    """{key: (unit, cost)} of every merc unit line"""
    return {key: (unit, int(m.group(_COST))) for _i, key, unit, m in _walk(data)[1]}


def write_costs(data, costs):
    """`data` with the costs of `costs` ({key: cost}) put in; KeyError on a key no line has"""
    lines, found = _walk(data)
    keys = {key for _i, key, _u, _m in found}
    missing = set(costs) - keys
    if missing:
        raise KeyError("no merc line for %s" % sorted(missing)[:5])
    for i, key, _unit, m in found:
        if key in costs and int(m.group(_COST)) != int(costs[key]):
            lines[i] = lines[i][:m.start(_COST)] + str(int(costs[key])).encode() + lines[i][m.end(_COST):]
    return b"".join(lines)
