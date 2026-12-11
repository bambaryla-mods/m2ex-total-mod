"""Delete the 11 first-set TESTWUP reward units (Dawnguard Regiment x3, Hunters' Order x5, Oathkeepers x3).

User 2026-12-07: the knightly orders' own ord_dawnguard_* / ord_hunters_* / ord_oathkeepers_* units replaced them as
rewards, so these are unobtainable duplicates. The Sejm Levy tw_ units stay (still used by the Sejm levy).

Removes: EDU blocks, export_units text, unit cards, script data lines. Models stay in the modeldb (orphans).
Everything touched is copied to data/_backup_tw_dupes_2026-12-07/ first; the removed EDU blocks are kept there as
edu_blocks_removed.txt (orders_build.roster.TEMPLATE_OVERRIDE still names four of them as stat templates).

    python delete_tw_duplicates.py          dry run
    python delete_tw_duplicates.py --apply
"""
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BAK = os.path.join(ROOT, "data", "_backup_tw_dupes_2026-12-07")
TYPES = [
    "tw_dawnguard_regiment", "tw_dawnguard_regiment_crossbowmen", "tw_dawnguard_regiment_knights",
    "tw_hunters_order_infantry", "tw_hunters_order_pikemen", "tw_hunters_order_archers",
    "tw_hunters_order_cavalry", "tw_hunters_order_mounted_skirmishers",
    "tw_oathkeepers", "tw_oathkeeper_crossbowmen", "tw_oathkeeper_knights",
]
DAWN = ["ord_dawnguard_spear", "ord_dawnguard_bow", "ord_dawnguard_lcav", "ord_dawnguard_gun", "ord_dawnguard_knights",
        "ord_dawnguard_dism", "ord_dawnguard_xbow", "ord_dawnguard_twoh", "ord_dawnguard_halb"]
HUNT = [u.replace("dawnguard", "hunters") for u in DAWN]


def rd(rel):
    with open(os.path.join(ROOT, rel), "rb") as f:
        return f.read()


def edu(data):
    """drop the blocks; comment/blank lines trailing a block belong to the next one and stay"""
    lines = data.split(b"\n")
    starts = [i for i, l in enumerate(lines) if re.match(rb"type\s", l)]
    kill, removed = set(), []
    for n, i in enumerate(starts):
        name = lines[i].split(None, 1)[1].split(b";")[0].strip().decode("latin-1")
        if name not in TYPES:
            continue
        end = starts[n + 1] if n + 1 < len(starts) else len(lines)
        while end > i + 1 and (not lines[end - 1].strip() or lines[end - 1].lstrip().startswith(b";")):
            end -= 1
        kill.update(range(i, end))
        removed.append(name)
    out = b"\n".join(l for i, l in enumerate(lines) if i not in kill)
    gone = b"\n".join(l for i, l in enumerate(lines) if i in kill)
    return out, gone, removed


def text(data):
    t = data.decode("utf-16")
    keys = {k + s for k in TYPES for s in ("", "_descr", "_descr_short")}
    n = 0

    def keep(line):
        nonlocal n
        m = re.match(r"\{([^}]+)\}", line)
        if m and m.group(1) in keys:
            n += 1
            return False
        return True

    out = "".join(l for l in t.splitlines(keepends=True) if keep(l))
    return out.encode("utf-16"), n


def drop_lines(data):
    """script data: remove whole lines naming one of the types as a quoted string"""
    pat = re.compile(rb'"(' + b"|".join(re.escape(t.encode()) for t in TYPES) + rb')"')
    lines = data.split(b"\n")
    out = [l for l in lines if not pat.search(l)]
    return b"\n".join(out), len(lines) - len(out)


def sub(data, pairs):
    n = 0
    for a, b in pairs:
        c = data.count(a)
        assert c, a
        n += c
        data = data.replace(a, b)
    return data, n


def nut_list(units):
    return ("[" + ", ".join('"%s"' % u for u in units) + "]").encode()


def taint(data):
    a = data.index(b"ORDER_UNITS = {")
    b = data.index(b"}", a) + 1
    nl = b"\r\n" if b"\r\n" in data[a:b] else b"\n"
    new = (b"ORDER_UNITS = {" + nl + b"        undead = " + nut_list(DAWN) + nl + b"        hell = " + nut_list(DAWN) + nl
           + b"        forest = " + nut_list(HUNT) + nl + b"    }")
    return data[:a] + new + data[b:], 1


def main(apply):
    plan = {}
    e, gone, removed = edu(rd("data/export_descr_unit.txt"))
    assert sorted(removed) == sorted(TYPES), removed
    plan["data/export_descr_unit.txt"] = (e, "%d unit blocks" % len(removed))
    t, n = text(rd("data/text/export_units.txt"))
    assert n == 33, n
    plan["data/text/export_units.txt"] = (t, "%d text lines" % n)
    for rel in ("script/ss63/army_sort_data.nut", "script/ss63/research_groups.nut"):
        d, n = drop_lines(rd(rel))
        plan[rel] = (d, "%d lines" % n)
    d, n = taint(rd("script/ss63/taint_data.nut"))
    plan["script/ss63/taint_data.nut"] = (d, "ORDER_UNITS -> the orders' units")
    d, n = sub(rd("script/ss63/monster_bane.nut"), [(b'["ord_hunters_", "tw_hunters_order_"]', b'["ord_hunters_"]')])
    plan["script/ss63/monster_bane.nut"] = (d, "hunter prefix")
    d, n = sub(rd("script/dev/tw_rewards_hooks.nut"), [
        (b'"tw_dawnguard_regiment"', b'"ord_dawnguard_dism"'), (b'townTw("tw_dawnguard")', b'townTw("ord_dawnguard")'),
        (b'townTw("tw_hunters")', b'townTw("ord_hunters")'), (b'townTw("tw_oathkeeper")', b'townTw("ord_oathkeepers")')])
    plan["script/dev/tw_rewards_hooks.nut"] = (d, "%d test strings" % n)
    cards = []
    for t_ in TYPES:
        for rel in ("data/ui/units/commonwealth/#%s.tga" % t_, "data/ui/unit_info/commonwealth/%s_info.tga" % t_):
            if os.path.isfile(os.path.join(ROOT, rel)):
                cards.append(rel)
    for rel, (d, what) in plan.items():
        left = [t_ for t_ in TYPES if (t_.encode("utf-16-le") if rel.endswith("export_units.txt") else ('"%s"' % t_).encode()) in d
                and not rel.endswith("export_descr_unit.txt")]
        assert not left, (rel, left)
        print("%-40s %s" % (rel, what))
    print("cards: %d files" % len(cards))
    if not apply:
        print("dry run")
        return
    os.makedirs(BAK, exist_ok=True)
    with open(os.path.join(BAK, "edu_blocks_removed.txt"), "wb") as f:
        f.write(gone)
    for rel in list(plan) + cards:
        dst = os.path.join(BAK, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if not os.path.exists(dst):
            shutil.copy2(os.path.join(ROOT, rel), dst)
    for rel, (d, _) in plan.items():
        with open(os.path.join(ROOT, rel), "wb") as f:
            f.write(d)
    for rel in cards:
        os.remove(os.path.join(ROOT, rel))
    print("applied; backup in", BAK)


if __name__ == "__main__":
    main("--apply" in sys.argv)
