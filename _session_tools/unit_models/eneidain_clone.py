"""Second half of eneidain_shields.py (2026-11-17): give the Commonwealth's Eneidain units their own model entries.
SS6.3 flags these units AND the original Gondor/Arnor/Dol Amroth ones mercenary_unit, so both read the model's "merc"
texture line (battle screenshot: the Commonwealth's units still had swans and trees after only their commonwealth
lines were repointed) - no texture line can tell them apart. So:
  1. the originals' attachment lines go back to the original sheets (an earlier pass repointed commonwealth lines)
  2. clones <model>_cw from an earlier run are dropped
  3. new clones <model>_cw: same mesh, body and mounts; every faction's attachment line on the black-shield sheet
  4. the Commonwealth's "Dunedain ..." units use the clones (soldier / armour_ug_models / soldiers-block lines; the
     soldiers block's skeleton line keeps the original model)."""
import os, re, shutil
from modeldb import parse, emit


def run(modeldb_path, edu_path, backup_dir, users, sheets, cw_copy, original, skip_units):
    st = open(modeldb_path, encoding="latin-1", newline="").read()
    # 1
    count, (c0, c1), E = parse(st)
    for e in sorted([e for e in E if not e['name'].lower().endswith("_cw")], key=lambda e: e['span'][0], reverse=True):
        s0, t0 = e['span']; seg = st[s0:t0]
        seg2 = re.sub(r"(\d+) (\S+?)_cw(_diff)?\.texture ", lambda m: f"{len(m.group(2)) + len((m.group(3) or '') + '.texture')} {m.group(2)}{m.group(3) or ''}.texture ", seg)
        if seg2 != seg:
            st = st[:s0] + seg2 + st[t0:]
    # 2
    count, (c0, c1), E = parse(st)
    old = [e for e in E if e['name'].lower().endswith("_cw")]
    for e in sorted(old, key=lambda e: e['span'][0], reverse=True):
        s0, t0 = e['span']
        while t0 < len(st) and st[t0] in " \r\n":
            t0 += 1
        st = st[:s0] + st[t0:]
    count, (c0, c1), E = parse(st)
    st = st[:c0] + str(count - len(old)) + st[c1:]
    count, (c0, c1), E = parse(st)
    entries = {e['name'].lower(): e for e in E}
    # 3
    clones = []
    for src, ms in users.items():
        for mn in ms:
            e = entries[mn]
            c = {k: (list(v) if isinstance(v, list) else v) for k, v in e.items() if k != 'span'}
            c['name'] = e['name'] + "_cw"
            c['att'] = [(f, cw_copy(original(dp)) if original(dp) in sheets else dp, nm, z) for f, dp, nm, z in e['att']]
            clones.append(c)
    st = st[:c0] + str(count + len(clones)) + st[c1:]
    if not st.endswith("\r\n"):
        st += " \r\n"
    st += "".join(emit(c) for c in clones)
    c2, _, E2 = parse(st)
    assert c2 == count + len(clones) and len(E2) + 1 == c2
    open(modeldb_path, "w", encoding="latin-1", newline="").write(st)
    # 4
    if not os.path.exists(os.path.join(backup_dir, "export_descr_unit.txt")):
        shutil.copy2(edu_path, os.path.join(backup_dir, "export_descr_unit.txt"))
    edu = open(edu_path, encoding="latin-1", newline="").read()
    cl = {c['name'][:-3].lower(): c['name'] for c in clones}
    sub = lambda name: cl.get(name.lower(), name)

    def swap(b):
        out = []
        for line in b.splitlines(keepends=True):
            if re.match(r"soldier\s", line):
                line = re.sub(r"^(soldier\s+)(\w+)", lambda m: m.group(1) + sub(m.group(2)), line)
            elif re.match(r"armour_ug_models\s", line):
                head, rest = line.split(None, 1)
                lead = line[:len(line) - len(line.lstrip())]
                body = line[len(lead) + len(head):]
                line = lead + head + re.sub(r"\w+", lambda m: sub(m.group(0)), body)
            elif re.match(r"\s{8}\w+\s*$", line):
                line = re.sub(r"\w+", lambda m: sub(m.group(0)), line, count=1)
            out.append(line)
        return "".join(out)

    parts = re.split(r"(?m)^(?=type\s)", edu)
    swapped = 0
    for k, b in enumerate(parts):
        m = re.match(r"type\s+([^\r\n]+?)\s*$", b, re.M)
        if not m or not m.group(1).startswith("Dunedain") or m.group(1) in skip_units:
            continue
        own = [x.strip() for x in re.search(r"(?m)^ownership\s+([^\r\n]+)", b).group(1).split(",")]
        if "commonwealth" not in own:
            continue
        nb = swap(b)
        if nb != b:
            parts[k] = nb; swapped += 1
    open(edu_path, "w", encoding="latin-1", newline="").write("".join(parts))
    return len(clones), swapped
