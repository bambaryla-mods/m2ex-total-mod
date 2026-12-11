"""ME plan 1, Task 1.5: drop / delete units and remap every reference to them.
usage: python remap_refs.py [--dry]        backup: data/_backup_me_remap_2026-11-24; table: docs/ME_REMAP_TABLE.md
Dropped = roster_plan delete_types + drop_everywhere. References: start armies (descr_strat, owner = the faction section),
campaign_script spawns (owner = the spawn's `faction` line), start-garrison overrides (owner = the settlement's start
holder) -> the owner's same-role unit of the nearest strength (remap_for); mercenary pool entries and recruit lines ->
removed; EDU blocks -> deleted. `lose` (Ranger Volunteers leaves Arnor) -> arnor taken out of ownership and recruit
lines. Then gen_start_garrisons.py regenerates start_garrison_data.nut."""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("..", HERE):
    sys.path.insert(0, p if os.path.isabs(p) else os.path.join(HERE, p))
from me_stats import ROLE_FALLBACK, score

SS = os.path.abspath(os.path.join(HERE, "..", ".."))
SD = os.path.join(SS, "data")
CAMP = os.path.join(SD, "world", "maps", "campaign", "imperial_campaign")
FILES = {"strat": os.path.join(CAMP, "descr_strat.txt"), "script": os.path.join(CAMP, "campaign_script.txt"),
         "mercs": os.path.join(CAMP, "descr_mercenaries.txt"), "edb": os.path.join(SD, "export_descr_buildings.txt"),
         "edu": os.path.join(SD, "export_descr_unit.txt"), "rebels": os.path.join(SD, "descr_rebel_factions.txt"),
         "overrides": os.path.join(SS, "_session_tools", "start_garrison_overrides.json")}
REGIONS = os.path.join(SD, "world", "maps", "base", "descr_regions.txt")
BACKUP = os.path.join(SD, "_backup_me_remap_2026-11-24")
PLAN = os.path.join(HERE, "roster_plan.json")
TABLE_MD = os.path.join(SS, "docs", "ME_REMAP_TABLE.md")
UNIT_LINE = re.compile(r"^(\s*unit\s+)(.+?)(\s+exp\b.*|\s*)$")      # rebel lists have no 'exp' part
rd = lambda p: open(p, encoding="latin-1", newline="").read()
_c = {}


def dropped_types(P):
    return set(P["delete_types"]) | set(P["drop_everywhere"])


def edu_blocks(text):
    out = {}
    for b in re.split(r"(?=^type\s)", text, flags=re.M):
        m = re.match(r"type\s+(.*?)\s*(;.*)?\r?$", b.split("\n")[0])
        if m:
            out.setdefault(m.group(1), b)
    return out


def unit_index():
    """EDU type -> {own, role, cat, score, recruit}, from the EDU as it was before this tool deleted anything (its
    backup when one exists), so dropped types can still be looked up."""
    if "u" not in _c:
        from me_roster_tables import units
        from me_roster_proposal import role
        from ep_common import edu_stats
        bk = os.path.join(BACKUP, "export_descr_unit.txt")
        src = bk if os.path.exists(bk) else FILES["edu"]
        st = edu_stats(src)
        texts = (rd(src), open(os.path.join(SD, "text", "export_units.txt"), encoding="utf-16").read())
        _c["u"] = {u["type"]: {"own": u["own"], "role": role(u), "cat": u["cat"], "recruit": u["recruit"],
                               "score": score(st[u["type"]]) if u["type"] in st else 0} for u in units(SS, texts=texts)}
    return _c["u"]


def remap_for(owner, dropped, exclude=()):
    """The owner's unit of the same role (then similar roles) nearest in strength; recruitable units first."""
    idx = unit_index()
    d = idx[dropped]
    art = ("siege", "gun")
    monsters = {"undead", "forest", "hell"}            # for rebels, a human unit is not swapped for a horde unit
    cands = [(t, u) for t, u in idx.items() if owner in u["own"] and t != dropped and t not in exclude
             and u["cat"] == d["cat"] and (u["role"] not in art or d["role"] in art)
             and not (owner == "slave" and monsters & set(u["own"]) and not monsters & set(d["own"]))]
    for roles in ([d["role"]] + ROLE_FALLBACK.get(d["role"], []), None):
        for need_rec in (True, False):
            pool = [(t, u) for t, u in cands if (roles is None or u["role"] in roles) and (u["recruit"] > 0 or not need_rec)]
            if pool:                                     # prefer units sharing another owner with the dropped one
                kin = set(d["own"]) - {owner, "slave"}
                return min(pool, key=lambda tu: (not (kin & set(tu[1]["own"])), abs(tu[1]["score"] - d["score"]), tu[0]))[0]
    return None                                       # nothing of that category: the line is removed instead


REMOVE = object()


def rename_unit_lines(text, lookup):
    """Rewrite `unit <name> exp ...` lines; lookup(name, line_index) -> new name, REMOVE (drop the line) or None
    (leave it). Whole names only."""
    out = []
    for i, l in enumerate(text.split("\n")):
        m = UNIT_LINE.match(l)
        new = lookup(m.group(2).strip(), i) if m else None
        if new is REMOVE:
            continue
        out.append(m.group(1) + new + l[m.start(2) + len(m.group(2)):] if new else l)
    return "\n".join(out)


def _owners_by_line(text, header):
    cur, out = None, []
    for l in text.split("\n"):
        m = header.match(l)
        if m:
            cur = m.group(1)
        out.append(cur)
    return out


STRAT_HEAD = re.compile(r"^faction\t+(\w+),")
SCRIPT_HEAD = re.compile(r"^\s*faction\s+(\w+)\s*$")


def _settlement_owners(strat):
    """settlement name -> start holder (descr_strat region lines + descr_regions region/settlement pairs)."""
    reg2set, cur = {}, None
    for l in rd(REGIONS).splitlines():
        if l and not l[0].isspace() and not l.startswith(";"):
            cur = l.strip()
        elif cur and l.strip() and not l.strip().startswith(";") and cur not in reg2set:
            reg2set[cur] = l.strip()
    out, owner = {}, None
    for l in strat.splitlines():
        m = STRAT_HEAD.match(l)
        if m:
            owner = m.group(1)
        m = re.match(r"\s*region\s+(\S+)", l)
        if m and owner:
            out[reg2set.get(m.group(1), m.group(1))] = owner
    return out


def build_table(P):
    """{(owner, dropped type): replacement} for every place a dropped unit is referenced with a known owner."""
    dropped = dropped_types(P)
    need = set()
    for key, head in (("strat", STRAT_HEAD), ("script", SCRIPT_HEAD)):
        t = rd(FILES[key])
        owners = _owners_by_line(t, head)
        for i, l in enumerate(t.split("\n")):
            m = UNIT_LINE.match(l)
            if m and m.group(2).strip() in dropped:
                need.add((owners[i], m.group(2).strip()))
    for l in rd(FILES["rebels"]).split("\n"):                     # rebel faction unit lists: owner = slave
        m = UNIT_LINE.match(l)
        if m and m.group(2).strip() in dropped:
            need.add(("slave", m.group(2).strip()))
    so = _settlement_owners(rd(FILES["strat"]))
    for label, v in json.load(open(FILES["overrides"], encoding="utf-8")).items():
        for name in (v if isinstance(v, list) else [v]):
            if name in dropped:
                need.add((so.get(label, "slave"), name))
    return {(o, d): remap_for(o, d, exclude=dropped) for o, d in sorted(need)}


def drop_owner(block, fac):
    """Take `fac` out of a block's ownership line (token-wise; the line break and the next line stay put)."""
    def fix(m):
        toks = [x.strip() for x in m.group(2).split(",") if x.strip() and x.strip() != fac]
        return m.group(1) + ", ".join(toks)
    return re.sub(r"(?m)^(ownership[ \t]+)([^\r\n]*)", fix, block, count=1)


def apply_to(paths, T, P):
    dropped = dropped_types(P)
    lose = {fac: set(f["lose"]) for fac, f in P["factions"].items() if f["lose"]}
    for key, head in (("strat", STRAT_HEAD), ("script", SCRIPT_HEAD)):
        t = rd(paths[key])
        owners = _owners_by_line(t, head)
        t = rename_unit_lines(t, lambda name, i: (T[(owners[i], name)] or REMOVE) if name in dropped else None)
        open(paths[key], "w", encoding="latin-1", newline="").write(t)
    t = rename_unit_lines(rd(paths["rebels"]), lambda name, i: (T[("slave", name)] or REMOVE) if name in dropped else None)
    open(paths["rebels"], "w", encoding="latin-1", newline="").write(t)
    t = rd(paths["mercs"])
    t = "\n".join(l for l in t.split("\n") if not (UNIT_LINE.match(l) and UNIT_LINE.match(l).group(2).strip() in dropped))
    open(paths["mercs"], "w", encoding="latin-1", newline="").write(t)
    t = rd(paths["edb"])
    out = []
    for l in t.split("\n"):
        m = re.match(r'\s*recruit_pool\s+"([^"]+)"', l)
        if m and m.group(1) in dropped:
            continue
        if m:
            for fac, types in lose.items():
                if m.group(1) in types:
                    l = re.sub(rf"(factions\s*\{{[^}}]*?)\b{fac},\s*", r"\1", l)
            if re.search(r"factions\s*\{\s*\}", l):
                continue
        out.append(l)
    open(paths["edb"], "w", encoding="latin-1", newline="").write("\n".join(out))
    t = rd(paths["edu"])
    for typ, b in edu_blocks(t).items():
        if typ in dropped:
            t = t.replace(b, "", 1)
        else:
            for fac, types in lose.items():
                if typ in types:
                    t = t.replace(b, drop_owner(b, fac), 1)
    open(paths["edu"], "w", encoding="latin-1", newline="").write(t)
    so = _settlement_owners(rd(paths["strat"]))
    ov = json.load(open(paths["overrides"], encoding="utf-8"))
    for label, v in ov.items():
        fix = lambda n: T[(so.get(label, "slave"), n)] if n in dropped else n
        ov[label] = [x for x in (fix(n) for n in v) if x] if isinstance(v, list) else fix(v)
    json.dump(ov, open(paths["overrides"], "w", encoding="utf-8"), ensure_ascii=False, indent=0)


def write_table(T):
    L = ["# Unit remap table (ME plan 1, Task 1.5)", "",
         "Where a dropped or deleted unit was referenced (start armies, scripted spawns, start garrisons), it is replaced by "
         "the owner's unit of the same role and the nearest strength. Mercenary-pool entries and recruit lines of dropped "
         "units are removed instead.", "", "| Owner | Dropped unit | Replaced by |", "|---|---|---|"]
    rows = {}
    if os.path.exists(TABLE_MD):                       # keep rows of earlier runs (their references are already gone)
        for m in re.finditer(r"(?m)^\| (\w+) \| ([^|]+?) \| ([^|]+?) \|$", open(TABLE_MD, encoding="utf-8").read()):
            if m.group(1) != "Owner" and not m.group(1).startswith("-"):
                rows[(m.group(1), m.group(2))] = m.group(3)
    for (o, d), r in T.items():
        rows[(o, d)] = r or "(line removed: the owner has nothing of that category)"
    L += [f"| {o} | {d} | {r} |" for (o, d), r in sorted(rows.items())]
    open(TABLE_MD, "w", encoding="utf-8").write("\n".join(L) + "\n")


def main(dry):
    P = json.load(open(PLAN, encoding="utf-8"))
    T = build_table(P)
    write_table(T)
    print(f"{len(T)} remaps; table -> {TABLE_MD}", "(dry)" if dry else "")
    if dry:
        return
    os.makedirs(BACKUP, exist_ok=True)
    for p in FILES.values():
        dst = os.path.join(BACKUP, os.path.basename(p))
        if not os.path.exists(dst):
            shutil.copy2(p, dst)
    apply_to(FILES, T, P)
    print("applied")


if __name__ == "__main__":
    main("--dry" in sys.argv)
