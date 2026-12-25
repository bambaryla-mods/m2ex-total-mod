"""Recruit gates and pool numbers in export_descr_buildings.txt. Spec: "Recruit requirements" and "Pools".

Every recruit line whose unit has a tier gets its pool numbers from rules.pool(tier, size class, step). Gates move
with the tier in three kinds of line; every other line keeps its gates and its building level:

  A  Commonwealth school lines that carry a tier gate (cw_mil / region_noncap / region_cap): the gate becomes the
     tier's; a royal stays only on the top level of the chain.
  B  Keep lines of units in castle_keep_lines.json (regional units): first Keep level by tier, as castle_keep.py
     would place them (castle_keep.py is NOT re-run: a re-run wipes the lines other tools twin into the Keep).
  C  other factions' faith-gated lines in barracks / castle_barracks / missiles / equestrian: faith threshold by tier
     (capped at the highest that faction uses), first building level by tier. Guns keep their levels.

Left exactly as they are: the outposts' own chains (outpost_*), lines of units that are skipped, unknown or untiered, and on/off pools (max below 1 or
refill at or below 0.001).
"""
import json
import os
import re
from collections import OrderedDict, defaultdict

from . import rules as R
from . import table as T

EDB_PATH = T.EDB_PATH
STORE = os.path.join(T.TOOLS, "castle_keep_lines.json")
KEEP = "castle_keep"
CW = "commonwealth"
TIER_GATES = ("cw_mil", "region_full", "region_noncap", "region_cap")
TIER_IDX = {"volunteer": 0, "militia": 0, "prof": 1, "elite": 2, "royal": 3}
_POOL = re.compile(r'^(\s*recruit_pool\s+"([^"]+)"\s+)([\d.]+)(\s+)([\d.]+)(\s+)([\d.]+)(\s+)(\d+)(\s+requires\s+)(.*?)(\s*)$')
_FACTIONS = re.compile(r"factions\s*\{([^}]*)\}")
_FAITH = re.compile(r"\bregion_religion (\w+) (\d+)")


def _eol(line):
    body = line.rstrip("\r\n")
    return body, line[len(body):]


def _num(x):
    s = ("%.3f" % x).rstrip("0").rstrip(".")
    return s or "0"


def _scan(lines):
    """records (one per line), chain -> its levels, (chain, level) -> index of the capability block's opening brace"""
    recs, levels_of, cap_open = [], {}, {}
    chain, level, depth, opened, want_cap = None, None, 0, False, False
    for i, line in enumerate(lines):
        body, _e = _eol(line)
        code = body.split(";", 1)[0]
        st = code.strip()
        m = re.match(r"^building\s+(\S+)", code)
        if m and depth == 0:
            chain, level, opened = m.group(1), None, False
            levels_of[chain] = []
        rec = {"raw": line, "chain": chain, "level": None}
        if chain:
            lm = re.match(r"^\s*levels\s+(.*)$", code)
            if lm and not levels_of[chain]:
                levels_of[chain] = lm.group(1).split()
            first = st.split()[0] if st else ""
            if first in levels_of[chain] and not lm:
                nxt = next((lines[j].split(";", 1)[0].strip() for j in range(i + 1, len(lines))
                            if lines[j].split(";", 1)[0].strip()), "")
                if nxt == "{":
                    level = first
            if level and st == "capability":
                want_cap = True
            elif want_cap and st == "{":
                cap_open[(chain, level)] = i
                want_cap = False
            rec["level"] = level
            pm = _POOL.match(body)
            if pm and level:
                fm = _FACTIONS.search(pm.group(11))
                rec.update(unit=pm.group(2), start=_n(pm.group(3)), gain=float(pm.group(5)), max=_n(pm.group(7)),
                           xp=int(pm.group(9)), cond=pm.group(11), li=levels_of[chain].index(level),
                           factions=[f.strip() for f in fm.group(1).split(",") if f.strip()] if fm else [])
            depth += code.count("{") - code.count("}")
            if "{" in code:
                opened = True
            if opened and depth <= 0:
                chain, level, depth = None, None, 0
        recs.append(rec)
    return recs, levels_of, cap_open


def _n(s):
    x = float(s)
    return int(x) if x == int(x) else x


def parse(text):
    """one record per line: raw, chain, level; recruit lines also unit, start, gain, max, xp, cond, factions"""
    return _scan(text.splitlines(keepends=True))[0]


def _eligible(r, rows):
    if (r.get("chain") or "").startswith("outpost_"):       # one man every few years, whatever the tier (outposts/rules.py)
        return False
    row = rows.get(r.get("unit"))
    return bool(row) and not row.get("skip") and row.get("tier") in TIER_IDX and r["max"] >= 1 and r["gain"] > 0.001


def _kind(r, keep_units):
    """(rule letter, what else tells this unit's lines apart inside a chain)"""
    cond, facs = r["cond"], r["factions"]
    if CW in facs:
        schools = tuple(sorted(set(re.findall(r"(?<!not )hidden_resource school_(\w+)", cond))))
        if schools and re.search(r"hidden_resource (cw_mil|region_noncap|region_cap)\b", cond):
            return "A", schools
        if r["chain"] == KEEP and r["unit"] in keep_units and "hidden_resource prot_" in cond:
            return "B", tuple(sorted(set(re.findall(r"hidden_resource (prot_\w+)", cond))))
        return "D", ()
    fm = _FAITH.search(cond)
    if fm and r["chain"] in R.CHAIN_START:
        return "C", (fm.group(1),)
    return "D", ()


def _school_cond(cond, tier):
    for g in TIER_GATES:
        cond = re.sub(r"\s+and\s+hidden_resource " + g + r"\b", "", cond)
    return cond + "".join(" and hidden_resource " + g for g in R.CW_GATES.get(tier, R.CW_GATES["militia"]))


def _keep_start():
    import castle_keep
    return castle_keep.TIER_START


def _wanted(kind, tier, role, chain, levels, have):
    """level indexes this unit's lines belong on"""
    last = len(levels) - 1
    if kind == "A":
        return {last} if tier == "royal" else set(have)
    if kind == "B":
        return set(range(min(last, _keep_start().get(tier, 0)), last + 1))
    if kind == "C" and role != "gun":
        s = min(last, R.CHAIN_START[chain][TIER_IDX[tier]])
        if min(have) == s:
            return set(have)
        return set(range(s, (max(have) if max(have) > s else last) + 1))
    return set(have)


def regate(text, rows, keep_units=(), stats=None):
    lines = text.splitlines(keepends=True)
    recs, levels_of, cap_open = _scan(lines)
    caps, groups = {}, OrderedDict()
    for i, r in enumerate(recs):
        if "unit" not in r:
            continue
        for rel, n in _FAITH.findall(r["cond"]):
            key = (tuple(r["factions"]), rel)
            caps[key] = max(caps.get(key, 0), int(n))
        if _eligible(r, rows):
            kind, sub = _kind(r, keep_units)
            groups.setdefault((r["unit"], tuple(r["factions"]), r["chain"], kind, sub), []).append(i)

    def render(r, li, lowest, kind, row):
        tier = row["tier"]
        cond = r["cond"]
        if kind == "A":
            cond = _school_cond(cond, tier)
        elif kind == "C":
            fm = _FAITH.search(cond)
            n = min(R.REL_N["militia" if tier == "volunteer" else tier], caps[(tuple(r["factions"]), fm.group(1))])
            cond = cond[:fm.start(2)] + str(n) + cond[fm.end(2):]
        start, gain, mx = R.pool_for(row, li - lowest)
        body, eol = _eol(r["raw"])
        m = _POOL.match(body)
        return (m.group(1) + _num(start) + m.group(4) + _num(gain) + m.group(6) + _num(mx) + m.group(8) + m.group(9)
                + m.group(10) + cond + m.group(12)), eol

    new, inserts = {}, defaultdict(list)
    for (unit, facs, chain, kind, _sub), idxs in groups.items():
        row, levels = rows[unit], levels_of[chain]
        by_level = defaultdict(list)
        for i in idxs:
            by_level[recs[i]["li"]].append(i)
        want = _wanted(kind, row["tier"], row.get("role"), chain, levels, set(by_level))
        lowest = min(want)
        for li, here in by_level.items():
            for i in here:
                if li in want:
                    body, eol = render(recs[i], li, lowest, kind, row)
                    new[i] = body + eol
                else:
                    new[i] = None
        for li in sorted(want - set(by_level)):
            below = [l for l in by_level if l <= li]
            src = by_level[max(below) if below else min(by_level)]
            # after this faction list's last recruit line on that level; else, for another faction, after the last
            # line that is not the Commonwealth's (school_boons.nut finds the Commonwealth's school lines as the LAST
            # recruit lines of a level), else at the top of the block
            on_level = [j for j, r in enumerate(recs) if r["chain"] == chain and r.get("li") == li and "unit" in r]
            same = [j for j in on_level if tuple(recs[j]["factions"]) == facs]
            others = on_level if CW in facs else [j for j in on_level if CW not in recs[j]["factions"]]
            at = (same or others or [cap_open.get((chain, levels[li]))])[-1]
            if at is None:
                continue
            for i in src:
                body, _e = render(recs[i], li, lowest, kind, row)
                inserts[at].append((CW in facs, body + (_eol(lines[at])[1] or "\n")))

    out = []
    for i, line in enumerate(lines):
        if new.get(i, line) is not None:
            out.append(new.get(i, line))
        out.extend(t for _cw, t in sorted(inserts.get(i, []), key=lambda x: x[0]))     # the Commonwealth's last
    if stats is not None:
        for i, r in enumerate(recs):
            for f in r.get("factions", []):
                s = stats.setdefault(f, {"before": 0, "changed": 0, "dropped": 0, "added": 0})
                s["before"] += 1
                if i in new:
                    s["dropped" if new[i] is None else "changed"] += new[i] is None or new[i] != line_of(lines, i)
        for at, added in inserts.items():
            for _cw, text_ in added:
                for f in _FACTIONS.search(text_).group(1).split(","):
                    if f.strip():
                        stats.setdefault(f.strip(), {"before": 0, "changed": 0, "dropped": 0, "added": 0})["added"] += 1
    return "".join(out)


def line_of(lines, i):
    return lines[i]


def patch_store(records, rows):
    """castle_keep_lines.json records with tier and base pool numbers from the table (a later castle_keep.py run
    then rebuilds the Keep on the right levels)"""
    out = []
    for rec in records:
        row = rows.get(rec["unit"])
        if not row or row.get("skip") or row.get("tier") not in TIER_IDX:
            out.append(rec)
            continue
        tier = "militia" if row["tier"] == "volunteer" else row["tier"]
        start, gain, mx = R.pool_for(dict(row, tier=tier), 0)
        out.append(dict(rec, tier=tier, ini=type(rec["ini"])(start), gain=gain, max=type(rec["max"])(mx)))
    return out


def check(text, before, rows):
    """problems found in `text` against the file it was made from; empty when clean"""
    a, b = parse(text), parse(before)
    problems = []
    for ch in "{}":                                     # the file's structure: recruit lines carry braces of their own
        n_a, n_b = (sum(r["raw"].count(ch) for r in recs if "unit" not in r) for recs in (a, b))
        if n_a != n_b:
            problems.append("count of %s outside recruit lines changed: %d -> %d" % (ch, n_b, n_a))
    pairs = lambda recs: {(r["unit"], f) for r in recs if "unit" in r for f in r["factions"]}
    lost = sorted(pairs(b) - pairs(a))
    problems += ["%s can no longer recruit %s" % (f, u) for u, f in lost]
    old_units = {r["unit"] for r in b if "unit" in r}
    for r in a:
        if "unit" not in r:
            continue
        row = rows.get(r["unit"])
        if row is None and r["unit"] not in old_units:
            problems.append("recruit line for a unit not in the unit file: %s" % r["unit"])
        if row and not row.get("skip") and row.get("tier") == "royal" and not row.get("social") and r["max"] > 1:
            problems.append("royal %s has pool max %s on %s/%s" % (r["unit"], r["max"], r["chain"], r["level"]))
    other = lambda recs: sum(1 for r in recs if "unit" not in r)
    if other(a) != other(b):
        problems.append("non-recruit lines: %d -> %d" % (other(b), other(a)))
    return problems


def _read(path):
    with open(path, encoding="latin-1", newline="") as f:
        return f.read()


def main(scope, apply):
    from . import apply as A
    rows = T.build_live()
    text = _read(EDB_PATH)
    backup = os.path.join(A.BACKUP, os.path.basename(EDB_PATH))
    if scope == "check":
        if not os.path.isfile(backup):
            raise SystemExit("no backup of the buildings file yet: nothing to check against")
        problems = check(text, _read(backup), rows)
        print("\n".join(problems) if problems else "clean")
        return problems
    with open(STORE, encoding="utf-8") as f:
        store = json.load(f)
    new_store = patch_store(store, rows)
    stats = {}
    new = regate(text, rows, {r["unit"] for r in store}, stats)
    problems = check(new, text, rows)
    old_lines, new_lines = set(text.splitlines()), set(new.splitlines())
    print("buildings file: %d recruit lines -> %d; %d lines rewritten or added, %d removed; Keep store: %d of %d records "
          "changed" % (sum(1 for r in parse(text) if "unit" in r), sum(1 for r in parse(new) if "unit" in r),
                       len(new_lines - old_lines), len(old_lines - new_lines),
                       sum(1 for x, y in zip(store, new_store) if x != y), len(store)))
    print("%-16s %7s %8s %8s %7s" % ("faction", "before", "changed", "dropped", "added"))
    for f, s in sorted(stats.items(), key=lambda kv: -kv[1]["before"]):
        flag = "  <-- loses more than a fifth" if s["dropped"] - s["added"] > s["before"] / 5 else ""
        print("%-16s %7d %8d %8d %7d%s" % (f, s["before"], s["changed"], s["dropped"], s["added"], flag))
    print("check:", "clean" if not problems else "%d problems" % len(problems))
    for p in problems[:40]:
        print("  " + p)
    if apply:
        if problems:
            raise SystemExit("not written: the check found problems")
        A.backup_once(EDB_PATH)
        A.backup_once(STORE)
        if new_store != store:
            with open(STORE, "w", encoding="utf-8", newline="\n") as f:
                json.dump(new_store, f, indent=0)
        if new != text:
            with open(EDB_PATH, "w", encoding="latin-1", newline="") as f:
                f.write(new)
        print("buildings file and Keep store written" if new != text or new_store != store else "0 lines changed")
    return problems
