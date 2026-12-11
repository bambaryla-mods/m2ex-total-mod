"""The tier rebalance, applied. Spec: docs/superpowers/specs/2026-12-07-tier-rebalance-design.md.

    python -m tier_rebalance.apply <scope> [--apply]

    calib     stats + men + price for the four Commonwealth schools, the Tanarukk and Rohan (calibration battles)
    stats     the same for every unit
    edb       recruit gates and pool numbers (every recruit line; patches the Keep store; castle_keep.py is NOT
              re-run). Afterwards run `python rebuild_boon_data.py --apply`
    upgrades  the unit prices stored in script tables (script/ss63/unit_upgrade_data.nut, school_boon_data.nut)
    all       stats, edb, upgrades
    check     verifies the buildings file against its backup

Without --apply it prints what it would do and writes nothing but report.md.

THIS TOOL RUNS LAST. Every run derives from originals.json (each unit's pre-rebalance values, taken the first time
the unit is seen), so it is idempotent; any other stat or recruit tool run afterwards needs `all --apply` again.
Backups (made once): data/_backup_tier_rebalance_2026-12-07/.
"""
import json
import os
import re
import shutil
import statistics
import sys
from collections import defaultdict

from . import edu as E
from . import rules as R
from . import stats as S
from . import table as T

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = T.MOD
ORIG_PATH = os.path.join(HERE, "originals.json")
BACKUP = os.path.join(MOD, "data", "_backup_tier_rebalance_2026-12-07")
CALIB_HOMES = ("tanarukk", "rohan")
ANCHOR_KEYS = S.CANON + S.DEF + ("mor",)
PEER_KEYS = ("m_atk", "def")


def backup_once(path):
    os.makedirs(BACKUP, exist_ok=True)
    dst = os.path.join(BACKUP, os.path.basename(path))
    if not os.path.exists(dst):
        shutil.copy2(path, dst)
        print("backup made:", dst)


def snapshot(units, path=ORIG_PATH):
    """type -> pre-rebalance owned values (+ lock_morale). Append-only: a unit already in it is never changed."""
    snap = {}
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            snap = json.load(f)
    new = False
    for u in units:
        if u["type"] not in snap:
            snap[u["type"]] = dict(E.owned(u), lock_morale=u["lock_morale"])
            new = True
    if new or not os.path.isfile(path):
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(snap, f, indent=0, sort_keys=True)
    return snap


def _mean(dicts, keys=ANCHOR_KEYS):
    """per key, the mean over the dicts that have it (a role with no thrower has no r_atk at all)"""
    out = {}
    for k in keys:
        vals = [d[k] for d in dicts if k in d]
        if vals:
            out[k] = sum(vals) / len(vals)
    return out


def _to_level_2(c, tier, cal):
    """a Commonwealth unit of another tier read as a professional: its tier's steps taken back out"""
    st, d = cal["step"], R.TIER_NUM[tier] - 2
    out = dict(c)
    for k, step in (("m_atk", "atk"), ("s_atk", "atk"), ("r_atk", "missile"), ("m_chg", "chg"), ("s_chg", "chg")):
        if k in c:
            out[k] = c[k] - d * st[step]
    f = max(0.0, c["def"] - d * st["def"]) / c["def"] if c["def"] > 0 else 0
    for k in S.DEF + ("def",):
        if k in c:
            out[k] = c[k] * f
    out["mor"] = c["mor"] - d * st["mor"]
    return out


def anchor(orig, rows, cal):
    """role -> the Commonwealth professional's stats by weapon kind (level 2), each school weighing equally.
    A melee role none of whose units throws anything takes its thrown-weapon value from the melee roles that do."""
    from cw_tiers import TIERS
    from ep_common import ROLE_FALLBACK
    prof, other = defaultdict(lambda: defaultdict(list)), defaultdict(lambda: defaultdict(list))
    for t, (school, role, _old) in TIERS.items():
        r = rows.get(t)
        if (not r or r.get("skip") or r.get("monster") or r["home"] != "commonwealth" or r["tier_src"] != "pick"
                or t not in orig):
            continue
        c = S.canon(orig[t], S.pri_ranged(r))
        if "m_atk" not in c:                            # a missile unit with no sidearm says nothing about melee
            continue
        if r["tier"] == "prof":
            prof[role][school].append(c)
        elif r["tier"] in R.TIER_NUM:
            other[role][school].append(_to_level_2(c, r["tier"], cal))
    out = {}
    for role in S.ROLES:
        src = prof.get(role) or other.get(role)
        if src:
            out[role] = _mean([_mean(us) for us in src.values()])
    thrown = [a["r_atk"] for role, a in out.items() if role not in S.MISSILE_ROLES and "r_atk" in a]
    for role, a in out.items():
        if role not in S.MISSILE_ROLES and "r_atk" not in a and thrown:
            a["r_atk"] = sum(thrown) / len(thrown)
    for role in S.ROLES:
        if role not in out:
            for fb in ROLE_FALLBACK.get(role, []):
                if fb in out:
                    out[role] = dict(out[fb])
                    break
    return out


def peers(orig, rows):
    """(home, role) -> mean original main melee attack and total defence; (None, role) = that role in every home"""
    groups = defaultdict(list)
    for t, r in rows.items():
        if r.get("skip") or r.get("monster") or t not in orig:
            continue
        c = S.canon(orig[t], S.pri_ranged(r))
        groups[(r["home"], r["role"])].append(c)
        groups[(None, r["role"])].append(c)
    return {k: _mean(v, PEER_KEYS) for k, v in groups.items()}


def in_scope(scope, t, r):
    if r.get("skip"):
        return False
    if scope == "calib":
        from cw_tiers import TIERS
        return (r["home"] == "commonwealth" and t in TIERS) or r["home"] in CALIB_HOMES
    return True


def changes(scope="stats", edu_path=E.EDU_PATH, orig_path=ORIG_PATH, rows=None, cal=None):
    units = E.units(E.read(edu_path))
    rows = rows or T.build_live()
    cal = cal or S.load_cal()
    orig = snapshot(units, orig_path)
    anc, peer = anchor(orig, rows, cal), peers(orig, rows)
    missing = [r for r in S.ROLES if r not in anc]
    if missing:
        raise SystemExit("no Commonwealth anchor for roles %s" % missing)
    out = {}
    for u in units:
        t = u["type"]
        r = rows.get(t)
        if not r or not in_scope(scope, t, r):
            continue
        ch = S.plan_unit(orig[t], r, anc, peer.get((r["home"], r["role"])) or peer.get((None, r["role"]), {}), cal)
        if ch:
            out[t] = ch
    return out


def run(scope, edu_path=E.EDU_PATH, orig_path=ORIG_PATH, apply=False):
    """the unit file's bytes after `scope`; written to edu_path with apply=True"""
    data = E.read(edu_path)
    new = E.rewrite(data, changes(scope, edu_path, orig_path))
    if apply and new != data:
        if os.path.abspath(edu_path) == os.path.abspath(E.EDU_PATH):
            backup_once(edu_path)
        with open(edu_path, "wb") as f:
            f.write(new)
    return new


def preview(scope="stats"):
    """type -> owned values after `scope` (units out of scope keep today's)"""
    ch = changes(scope)
    return {u["type"]: dict(E.owned(u), **ch.get(u["type"], {})) for u in E.units(E.read())}


def report(scope, rows, before, after):
    """per home and tier: count and medians before -> after"""
    def med(vals):
        vals = [v for v in vals if v is not None]
        return "%g" % statistics.median(vals) if vals else "-"
    groups = defaultdict(list)
    for t, r in rows.items():
        if in_scope(scope, t, r) and not r["monster"] and t in after:
            groups[(r["home"], r["tier"])].append(t)
    kind = lambda k: lambda o, r: S.canon(o, S.pri_ranged(r)).get(k)
    cols = (("men", lambda o, r: o["men"]), ("melee", kind("m_atk")), ("charge", kind("m_chg")),
            ("ranged", kind("r_atk")), ("defence", lambda o, r: o["arm"] + o["dfn"] + o["shd"]),
            ("morale", lambda o, r: o["mor"]), ("price", lambda o, r: o["cost"]))
    out = ["# Tier rebalance report (%s)" % scope, "", "Medians per home and tier, before -> after. Melee and charge "
           "are the main melee weapon's; ranged is the bow, gun or javelin of the units that have one.", "",
           "| Home | Tier | Units | " + " | ".join(c[0].capitalize() for c in cols) + " |", "|---|---|---|" + "---|" * len(cols)]
    order = {t: i for i, t in enumerate(("volunteer", "militia", "prof", "elite", "royal"))}
    for (home, tier), ts in sorted(groups.items(), key=lambda kv: (-R.RUNG[kv[0][0]], kv[0][0], order[kv[0][1]])):
        cells = ["%s -> %s" % (med([f(before[t], rows[t]) for t in ts]), med([f(after[t], rows[t]) for t in ts]))
                 for _n, f in cols]
        out.append("| %s | %s | %d | %s |" % (home, T.TIER_LABEL[tier], len(ts), " | ".join(cells)))
    return "\n".join(out) + "\n"


UPGRADE_DATA = os.path.join(MOD, "script", "ss63", "unit_upgrade_data.nut")
BOON_DATA = os.path.join(MOD, "script", "ss63", "school_boon_data.nut")
_PAIR = re.compile(r'^(\s*"((?:[^"\\]|\\.)*)"\s*:\s*)(.*?)(\s*)$')
_BOON = re.compile(r'^(\s*\["((?:[^"\\]|\\.)*)"\]\s*=\s*\{.*?\bcost\s*=\s*)(\d+)')


def _table(text, name):
    """(index of the first line inside table `name`, index of its closing brace, the file's lines)"""
    lines = text.splitlines(keepends=True)
    start = next((i for i, l in enumerate(lines) if re.match(r"^\s*%s\s*=\s*\{\s*$" % re.escape(name), l)), None)
    if start is None:
        return 0, 0, lines
    end = next(i for i in range(start + 1, len(lines)) if lines[i].strip() == "}")
    return start + 1, end, lines


def upgrade_costs(text, prices):
    """unit_upgrade_data.nut with each listed unit's number in the `cost` table replaced; every other byte kept"""
    a, b, lines = _table(text, "cost")
    for i in range(a, b):
        body = lines[i].rstrip("\r\n")
        m = _PAIR.match(body)
        if m and m.group(2) in prices and m.group(3).isdigit():
            lines[i] = m.group(1) + str(int(prices[m.group(2)])) + m.group(4) + lines[i][len(body):]
    return "".join(lines)


def chains_out_of_order(text, rows):
    """(from, to) pairs of the upgrade table whose target's tier is not above the source's"""
    a, b, lines = _table(text, "next")
    out = []
    for i in range(a, b):
        m = _PAIR.match(lines[i].rstrip("\r\n"))
        if not m:
            continue
        src, dst = m.group(2), m.group(3).strip().strip('"')
        rs, rd = rows.get(src), rows.get(dst)
        if rs and rd and not rs.get("skip") and not rd.get("skip") and R.TIER_NUM[rd["tier"]] <= R.TIER_NUM[rs["tier"]]:
            out.append((src, dst))
    return out


def boon_costs(text, prices):
    """school_boon_data.nut with each listed unit's `cost` replaced (school_boons.nut sets a Commonwealth-only unit's
    live recruit cost from this number at every turn start)"""
    lines = text.splitlines(keepends=True)
    for i, line in enumerate(lines):
        m = _BOON.match(line)
        if m and m.group(2) in prices:
            lines[i] = m.group(1) + str(int(prices[m.group(2)])) + line[m.end():]
    return "".join(lines)


def upgrades(apply):
    """the script tables that store unit prices follow the unit file's prices after the full stats scope"""
    prices = {t: o["cost"] for t, o in preview("stats").items()}
    n = 0
    for path, patch in ((UPGRADE_DATA, upgrade_costs), (BOON_DATA, boon_costs)):
        with open(path, encoding="utf-8", newline="") as f:
            text = f.read()
        new = patch(text, prices)
        changed = sum(1 for x, y in zip(text.splitlines(), new.splitlines()) if x != y)
        n += changed
        print("%s: %d prices changed" % (os.path.basename(path), changed))
        if apply and new != text:
            backup_once(path)
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(new)
    return n


def main(argv):
    scope = next((a for a in argv if not a.startswith("-")), "")
    apply = "--apply" in argv
    if scope not in ("calib", "stats", "edb", "upgrades", "all", "check"):
        raise SystemExit(__doc__)
    if scope in ("calib", "stats", "all"):
        rows = T.build_live()
        with open(UPGRADE_DATA, encoding="utf-8", newline="") as f:
            T.write(rows, chains=chains_out_of_order(f.read(), rows))
        s = "calib" if scope == "calib" else "stats"
        units = E.units(E.read())
        orig = snapshot(units)
        before = {t: {k: v for k, v in o.items() if k != "lock_morale"} for t, o in orig.items()}
        ch = changes(s, rows=rows)
        after = {u["type"]: dict(E.owned(u), **ch.get(u["type"], {})) for u in units}
        text = report(s, rows, before, after)
        with open(os.path.join(HERE, "report.md"), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        cur = {u["type"]: E.owned(u) for u in units}
        differ = sum(1 for t, c in ch.items() if any(cur[t][k] != v for k, v in c.items()))
        print("%s: %d units in scope, %d differ from the file now; report.md written" % (s, len(ch), differ))
        if apply:
            run(s, apply=True)
            print("unit file written")
    if scope in ("edb", "all", "check"):
        from . import edb as X
        X.main(scope, apply)
    if scope in ("upgrades", "all"):
        upgrades(apply)
    if not apply and scope != "check":
        print("dry run: nothing written but table.json, review.md and report.md")


if __name__ == "__main__":
    main(sys.argv[1:])
