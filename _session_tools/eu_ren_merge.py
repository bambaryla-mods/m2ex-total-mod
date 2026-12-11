"""European / Renaissance pass (user, 2026-11-18):
  2. European units are not recruitable by the Commonwealth: every Commonwealth recruit line of a `European *` unit is
     removed. EDU ownership keeps commonwealth (user: "keep European, bodyguard-only": generals may still hold them).
  3. The Renaissance (regional nation) units are not recruitable by Europa: Europa's lines go, `europa` leaves their
     ownership.
  4. European + Renaissance units: armour (stat_pri_armour, first value) x ARMOUR_FACTOR.
  +  The Renaissance school is merged into Native: the nation lines need `hidden_resource school_native` instead of
     school_renaissance (still gated by event_counter SS63_REN_<NATION>); the Renaissance artillery set goes (Native
     has its own).
The school boon blocks (school_boon_data.nut `lines`, the LAST n recruit lines of a level) lose the same entries, and
are verified against the new EDB afterwards. Afterwards re-run gen_renaissance_data.py, gen_recruit_filter.py --apply,
gen_bodyguard_tree.py.
usage: python eu_ren_merge.py [--apply]"""
import os, re, sys, shutil, collections

SS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDU = os.path.join(SS, "data", "export_descr_unit.txt")
EDB = os.path.join(SS, "data", "export_descr_buildings.txt")
BOON = os.path.join(SS, "script", "ss63", "school_boon_data.nut")
BK = os.path.join(SS, "data", "_backup_eu_ren_merge_2026-11-18")
APPLY = "--apply" in sys.argv
ARMOUR_FACTOR = 0.8
REN_GUNS = {"Renaissance Cannon", "Renaissance Serpentine", "Renaissance Mortar", "Renaissance Ribault",
            "Renaissance Rocket Launcher"}

edu = open(EDU, encoding="latin-1", newline="").read()
parts = re.split(r"(?m)^(?=type\s)", edu)
EU, REN = set(), set()
for b in parts:
    m = re.match(r"type\s+([^\r\n]+?)\s*$", b, re.M)
    if not m:
        continue
    t = m.group(1)
    d = re.search(r"(?m)^dictionary\s+(\S+)", b).group(1)
    if t.startswith("European "):
        EU.add(t)
    elif d.startswith("ren_"):
        REN.add(t)
print(f"{len(EU)} European, {len(REN)} Renaissance types")

# ---- EDU: ownership + armour
arm_log = []
for k, b in enumerate(parts):
    m = re.match(r"type\s+([^\r\n]+?)\s*$", b, re.M)
    if not m or (m.group(1) not in EU and m.group(1) not in REN):
        continue
    t = m.group(1)
    if t in REN:
        b, n = re.subn(r"(?m)^(ownership\s+)([^\r\n]+)",
                       lambda mm: mm.group(1) + ", ".join(f for f in re.split(r"\s*,\s*", mm.group(2).strip()) if f != "europa"), b)
        assert n == 1, t
    def arm(mm):
        a = int(mm.group(2)); na = int(round(a * ARMOUR_FACTOR))
        arm_log.append((t, a, na))
        return f"{mm.group(1)}{na}{mm.group(3)}"
    b, n = re.subn(r"(?m)^(stat_pri_armour\s+)(\d+)(,)", arm, b, count=1)
    assert n == 1, t
    parts[k] = b

# ---- EDB
raw = open(EDB, encoding="latin-1", newline="").read()
nl = "\r\n" if "\r\n" in raw else "\n"
out, removed = [], collections.defaultdict(list)    # (building, level idx) -> removed commonwealth units
bname, levels, lidx = None, [], None
stats = collections.Counter()
for l in raw.split(nl):
    m = re.match(r"^building\s+(\S+)", l)
    if m:
        bname, levels, lidx = m.group(1), [], None
    m = re.match(r"^\s+levels\s+(.*)", l)
    if m and bname:
        levels = m.group(1).split()
    m = re.match(r"^\s+(\w+)\s+(?:city|castle)\b", l)
    if m and m.group(1) in levels:
        lidx = levels.index(m.group(1))
    m = re.match(r'^\s*recruit_pool\s+"([^"]+)".*?requires factions \{([^}]*)\}', l)
    if m:
        u = m.group(1); facs = [f.strip() for f in m.group(2).split(",") if f.strip()]
        cw, eu_ = "commonwealth" in facs, "europa" in facs
        if (u in EU or u in REN_GUNS) and cw:
            assert facs == ["commonwealth"], l
            removed[(bname, lidx)].append(u); stats["cw European/ren-gun line removed"] += 1
            continue
        if u in REN and eu_:
            assert facs == ["europa"], l
            stats["europa ren line removed"] += 1
            continue
        if u in REN and cw and "hidden_resource school_renaissance" in l:
            l = l.replace("hidden_resource school_renaissance", "hidden_resource school_native")
            stats["ren line -> school_native"] += 1
        if "school_renaissance" in l:
            stats["OTHER school_renaissance left"] += 1
            print("  left:", l.strip()[:160])
    out.append(l)
edb_new = nl.join(out)
for k, v in stats.items():
    print(f"  {k}: {v}")

# ---- boon blocks
boon = open(BOON, encoding="utf8", newline="").read()
bstats = collections.Counter()
def fix_entry(mm):
    chain, level = mm.group(1), int(mm.group(2))
    gone = collections.Counter(removed.get((chain, level), []))
    items = re.findall(r'\["((?:[^"\\]|\\.)*)", ([\d.]+), ([\d.]+)\]', mm.group(4))
    keep = []
    for it in items:
        if gone[it[0]] > 0 or it[0] in REN_GUNS or it[0] in EU:
            bstats["boon entry removed"] += 1
            continue
        keep.append(it)
    return (f'{{ chain = "{chain}", level = {level}, name = "{mm.group(3)}", units = ['
            + ", ".join(f'["{a}", {b}, {c}]' for a, b, c in keep) + "] }")
boon_new = re.sub(r'\{ chain = "(\w+)", level = (\d+), name = "(\w+)", units = \[(.*?)\] \}', fix_entry, boon)
print(f"  boon entries removed: {bstats['boon entry removed']}")

# verify: each boon entry = the last n recruit lines of its level. Some levels were already out of step BEFORE this
# pass (stale data from earlier unit deletions; school_boons.nut skips them); every level that matched must still match.
def mismatches(edb_text, boon_text):
    lv_lines = collections.defaultdict(list)
    bname = levels = lidx = None
    for l in edb_text.split(nl):
        m = re.match(r"^building\s+(\S+)", l)
        if m:
            bname, levels, lidx = m.group(1), [], None
        m = re.match(r"^\s+levels\s+(.*)", l)
        if m and bname:
            levels = m.group(1).split()
        m = re.match(r"^\s+(\w+)\s+(?:city|castle)\b", l)
        if m and levels and m.group(1) in levels:
            lidx = levels.index(m.group(1))
        m = re.match(r'^\s*recruit_pool\s+"([^"]+)"\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)', l)
        if m:
            lv_lines[(bname, lidx)].append((m.group(1), float(m.group(3)), float(m.group(4))))
    bad = set()
    for mm in re.finditer(r'\{ chain = "(\w+)", level = (\d+), name = "(\w+)", units = \[(.*?)\] \}', boon_text):
        items = [(a, float(b), float(c)) for a, b, c in re.findall(r'\["((?:[^"\\]|\\.)*)", ([\d.]+), ([\d.]+)\]', mm.group(4))]
        have = lv_lines[(mm.group(1), int(mm.group(2)))]
        if have[len(have) - len(items):] != items:
            bad.add((mm.group(1), int(mm.group(2))))
    return bad
before, after = mismatches(raw, boon), mismatches(edb_new, boon_new)
print(f"  boon blocks out of step: before {len(before)}, after {len(after)}; newly broken {sorted(after - before)}")
assert after <= before

if APPLY:
    os.makedirs(BK, exist_ok=True)
    for f in (EDU, EDB, BOON):
        if not os.path.exists(os.path.join(BK, os.path.basename(f))):
            shutil.copy2(f, BK)
    open(EDU, "w", encoding="latin-1", newline="").write("".join(parts))
    open(EDB, "w", encoding="latin-1", newline="").write(edb_new)
    open(BOON, "w", encoding="utf8", newline="").write(boon_new)
    with open(os.path.join(BK, "armour_changes.tsv"), "w", encoding="utf8") as f:
        f.writelines(f"{t}\t{a}\t{n}\n" for t, a, n in arm_log)
    print("written; backup in", BK)
else:
    print("dry run")
