"""Missile range fixes (2026-12-20). Dry run by default, --apply writes. Re-runnable.

Dwarven bowmen carried thrown axes (range 50, 2 shots); seven horse archers had range 70; Angmarim Archers were short
of their own text; Southron Archers missed the comma between range and ammo.
Generated numbers are taken over for the four dwarven units ONLY (their missile changed kind): a full
`stat_generator --write --force` would also undo hand edits on other units (troll prices, Dismounted Sejmguard).
"""
import copy, re, sys

from stat_generator import __main__ as G, baseline as BL, mercs as MC, prices as P, tables, write as W
from tier_rebalance import edu as E

BOW = {"Dwarven Travellers": (150, 24), "Stiffbeard Archers": (150, 24),
       "Hithaeglir Beast Hunters": (160, 24), "Dwarven Archers Mix": (150, 24)}
RANGE = dict({t: 120 for t in ("Mount Gram Raiders", "Raiders Cavalry", "Rohan Horsearchers", "Variag Raiders",
                               "me_khandish_raiders", "me_variag_horse_archers")},
             **{"Avari Naharim": 140, "Angmarim Archers": 160, "Southron Archers": 200})
HEAD = r"(stat_pri\s+-?\d+\s*,\s*-?\d+\s*,\s*)"


def fix(t, line):
    if t in BOW:
        new, n = re.subn(HEAD + r"\w+\s*,\s*\d+\s*,\s*\d+\s*,\s*\w+\s*,",
                         lambda m: "%squality_arrow, %d, %d, missile," % ((m[1],) + BOW[t]), line, count=1)
    else:
        new, n = re.subn(HEAD + r"(\w+)\s*,\s*\d+[\s,]+(\d+)\s*,",
                         lambda m: "%s%s, %d, %s," % (m[1], m[2], RANGE[t], m[3]), line, count=1)
    assert n == 1, (t, line)
    return new


def main():
    apply = "--apply" in sys.argv
    edu, mer = W._read(W.EDU_PATH), W._read(W.MERC_PATH)
    base, written = BL.load(), W._load_written()
    text, todo = edu.decode("latin-1"), set(BOW) | set(RANGE)
    out, cur = [], None
    for line in text.splitlines(keepends=True):
        m = re.match(r"type\s+(.*?)\s*(;.*)?$", line.rstrip("\r\n"))
        if m:
            cur = m[1]
        if cur in todo and re.match(r"stat_pri\s", line):
            new = fix(cur, line)
            print("%s\n   %s\n-> %s" % (cur, line.strip(), new.strip()))
            line = new
            todo.discard(cur)
        out.append(line)
    assert not todo, todo
    new_edu = "".join(out).encode("latin-1")
    for t in list(BOW) + list(RANGE):
        raw = base["raw"].get(t)
        if raw and "stat_pri" in raw:
            raw["stat_pri"] = fix(t, raw["stat_pri"])

    tb = tables.load()
    rule = P.fit(E.read(G.VANILLA), tb)
    now, mnow = E.read_fields(new_edu), MC.read_costs(mer)
    ahead = copy.deepcopy(base)                 # units not frozen yet: in memory only, as the generator's dry run does
    BL.freeze(ahead, now, mnow, E.read_raw(new_edu))
    ch, mch, _notes = W.changes(G.build(new_edu, ahead, rule, tb)[0], ahead, rule, now)
    ch = {t: ch[t] for t in BOW}
    mch = {k: v for k, v in mch.items() if k in mnow and mnow[k][0] in BOW}
    for t in BOW:
        print(t, {k: (now[t].get(k), v) for k, v in ch[t].items() if now[t].get(k) != v})
    print("merc lines", sorted({(mnow[k][1], v) for k, v in mch.items()}))
    new_edu, new_mer = E.write_fields(new_edu, ch), MC.write_costs(mer, mch)
    a, b = edu.splitlines(), new_edu.splitlines()
    assert len(a) == len(b)
    print("unit file lines changed:", sum(x != y for x, y in zip(a, b)))
    if not apply:
        return print("dry run, nothing written")
    print("backup", W._backup())
    BL.save(base)
    W._replace(W.EDU_PATH, new_edu)
    W._replace(W.MERC_PATH, new_mer)
    written["edu"].update(ch)
    written["mercs"].update(mch)
    W._save_json(W.WRITTEN, written)


if __name__ == "__main__":
    main()
