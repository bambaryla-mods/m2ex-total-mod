"""Rebuild the `lines` part of script/ss63/school_boon_data.nut from the CURRENT export_descr_buildings.txt
(2026-11-18). gen_school_migration.py is superseded (it rebuilds from a 2026-11-12 backup), and later unit edits had
left 14 levels out of step, so school_boons.nut skipped them ("the last n recruit lines are not ours").

A level's boon block = its trailing run of Commonwealth recruit lines gated on a school hidden resource
(school_polonus/romanus/britonus/burgher/native) or on the native trickle counters SS63_NATIVE_MIL/PRO, excluding the Renaissance-nation lines (SS63_REN_*), which were
inserted before the block. Only levels already listed in the data are rebuilt. Units new to the block get categories
by the generator's own rules (imported from gen_school_migration.py).
usage: python rebuild_boon_data.py [--apply]"""
import os, re, sys, shutil, difflib, collections

HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.dirname(HERE)
EDB = os.path.join(SS, "data", "export_descr_buildings.txt")
NUT = os.path.join(SS, "script", "ss63", "school_boon_data.nut")
BK = os.path.join(SS, "data", "_backup_boon_rebuild_2026-11-18")
APPLY = "--apply" in sys.argv

sys.argv.append("--force-superseded")      # only to import its category helpers; its main() is never called
sys.path.insert(0, HERE)
import gen_school_migration as G
sys.argv.remove("--force-superseded")

SCHOOL_REQ = re.compile(r"(?<!not )hidden_resource school_(polonus|romanus|britonus|burgher|native)\b")
POOL = re.compile(r'^\s*recruit_pool\s+"([^"]+)"\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+(\d+)\s+requires\s+(.*)$')

raw = open(EDB, encoding="latin-1", newline="").read()
nl = "\r\n" if "\r\n" in raw else "\n"
levels = collections.defaultdict(list)      # (chain, level idx) -> [(unit, repl, max, ours)]
bname = lv = None
names = []
for l in raw.split(nl):
    m = re.match(r"^building\s+(\S+)", l)
    if m:
        bname, names, lv = m.group(1), [], None
    m = re.match(r"^\s+levels\s+(.*)", l)
    if m and bname:
        names = m.group(1).split()
    m = re.match(r"^\s+(\w+)\s+(?:city|castle)\b", l)
    if m and names and m.group(1) in names:
        lv = names.index(m.group(1))
    m = POOL.match(l)
    if m:
        req = m.group(6)
        ours = ("factions { commonwealth, }" in req and "SS63_REN_" not in req
                and (SCHOOL_REQ.search(req) is not None or re.search(r"event_counter SS63_NATIVE_(MIL|PRO) 1", req)))
        levels[(bname, lv)].append((m.group(1), m.group(3), m.group(4), ours))

nut = open(NUT, encoding="utf8", newline="").read()
ENTRY = re.compile(r'\{ chain = "(\w+)", level = (\d+), name = "(\w+)", units = \[(.*?)\] \}')
ITEM = re.compile(r'\["((?:[^"\\]|\\.)*)", ([\d.]+), ([\d.]+)\]')
new_units = set()
report = []

def rebuild(mm):
    chain, li, name = mm.group(1), int(mm.group(2)), mm.group(3)
    old = [(a, float(b), float(c)) for a, b, c in ITEM.findall(mm.group(4))]
    rows = levels[(chain, li)]
    k = len(rows)
    seen = set()
    while k > 0 and rows[k - 1][3]:
        # a foundry level holds nothing but Commonwealth lines: the plain Cannon lines before the block name the block's units again
        if chain.startswith("foundry_") and rows[k - 1][0] in seen:
            break
        k -= 1
        seen.add(rows[k][0])
    block = [(u, float(r), float(x)) for u, r, x, _ in rows[k:]]
    if block != old:
        sm = difflib.SequenceMatcher(a=[u for u, _, _ in old], b=[u for u, _, _ in block], autojunk=False)
        gone = [old[i][0] for op, i1, i2, _, _ in sm.get_opcodes() if op in ("delete", "replace") for i in range(i1, i2)]
        added = [block[j][0] for op, _, _, j1, j2 in sm.get_opcodes() if op in ("insert", "replace") for j in range(j1, j2)]
        report.append(f"{chain}/{name}: {len(old)} -> {len(block)} lines; gone {sorted(set(gone))}; added {sorted(set(added))}")
    new_units.update(u for u, _, _ in block)
    q = lambda s: s.replace("\\", "\\\\").replace('"', '\\"')
    fmt = lambda v: repr(float(v))
    return (f'{{ chain = "{chain}", level = {li}, name = "{name}", units = ['
            + ", ".join(f'["{q(u)}", {fmt(r)}, {fmt(x)}]' for u, r, x in block) + "] }")

nut2 = ENTRY.sub(rebuild, nut)

# categories for units not in the units map yet
have = set(re.findall(r'^\s*\["((?:[^"\\]|\\.)*)"\] = \{ cats', nut2, re.M))
edu = G.read_edu()
add = []
for u in sorted(new_units - have):
    e = edu.get(u)
    if e is None:
        print("  ! not in EDU:", u); continue
    c = []
    if G.is_gun(e) or G.kind_of(e) == "artillery": c.append("gun")
    if G.kind_of(e) == "cavalry": c.append("cavalry")
    if G.is_sword_shield(e): c.append("sword")
    if G.BASIC.match(u) or u == "Piechota": c.append("basic")
    excl = set(e.get("ownership", [])) <= {"commonwealth", "slave"}
    cost = int(e["stat_cost"][1]) if len(e.get("stat_cost", [])) > 1 else 0
    add.append(f'    ["{u}"] = {{ cats = [{", ".join(chr(34) + x + chr(34) for x in c)}], excl = {"true" if excl else "false"}, cost = {cost} }},')
if add:
    nut2 = nut2.replace("  units = {\n", "  units = {\n" + "\n".join(add) + "\n", 1)
    assert all(a in nut2 for a in add)

print("\n".join(report) or "all levels already in step")
print(f"{len(report)} levels rebuilt; {len(add)} units added to the category map:")
for a in add:
    print(" ", a.strip())
if APPLY:
    os.makedirs(BK, exist_ok=True)
    if not os.path.exists(os.path.join(BK, "school_boon_data.nut")):
        shutil.copy2(NUT, BK)
    open(NUT, "w", encoding="utf8", newline="").write(nut2)
    print("written; backup in", BK)
else:
    print("dry run")
