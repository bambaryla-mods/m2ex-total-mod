"""Regional batch Task 6: drop EVERY historical battle (moved to the backup, user 2026-11-28) and write the look
battles RB_Look_<nn>: Commonwealth vs rebels (both own the regional units), <= 20 units a side, every new and swapped
unit once, on the AlpineRedux map (its files are read from the backup after the drop)."""
import os, re, sys, json, shutil, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
ST = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, ST); sys.path.insert(0, os.path.join(ST, "me_build"))

CUSTOM = os.path.join("data", "world", "maps", "battle", "custom")
TXT = os.path.join("data", "text", "battle_descriptions.txt")
BK = os.path.join("data", "_backup_regional_batch_2026-11-28", "battles")
PER_SIDE = 20


def _p(root, rel):
    return os.path.join(root, rel)


def _md5(p):
    with open(p, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


def plan(types):
    """Battle dicts for me_build/look_battles.descr_battle: 40 units a battle, the last one split between the sides."""
    out, i, n = [], 0, 0
    while i < len(types):
        block = types[i:i + 2 * PER_SIDE]
        i += len(block)
        a, b = block[:PER_SIDE], block[PER_SIDE:]
        if not b:
            h = (len(a) + 1) // 2
            a, b = a[:h], a[h:]
        if not b:                                       # a single unit left: borrow one from the previous battle
            prev = out[-1]["sides"][1][1]
            b = [prev.pop()[0]]
        n += 1
        out.append({"name": f"RB_Look_{n:02d}", "title": f"Regional look {n:02d}",
                    "sides": [("commonwealth", [(t, 0) for t in a]), ("slave", [(t, 0) for t in b])]})
    return out


def drop(root):
    c, bk = _p(root, CUSTOM), _p(root, BK)
    os.makedirs(bk, exist_ok=True)
    moved = []
    for d in sorted(os.listdir(c)):
        if os.path.isdir(os.path.join(c, d)) and not d.startswith("RB_Look_"):
            shutil.move(os.path.join(c, d), os.path.join(bk, d))
            moved.append(d)
    t = open(_p(root, TXT), encoding="utf-16", newline="").read()
    if not os.path.exists(os.path.join(bk, "battle_descriptions.txt")):
        shutil.copy2(_p(root, TXT), bk)
    keys = {d.upper() for d in moved}
    keep = [l for l in t.splitlines(True)
            if not (m := re.match(r"\{(.+)_(TITLE|DESCR)\}", l)) or m.group(1).upper() not in keys]
    open(_p(root, TXT), "w", encoding="utf-16", newline="").write("".join(keep))
    return moved


def write(root, types):
    import look_battles as lb
    base = os.path.join(_p(root, BK), "AlpineRedux")
    bts = plan(types)
    t = open(_p(root, TXT), encoding="utf-16", newline="").read()
    nl = "\r\n" if "\r\n" in t else "\n"
    add = []
    for bt in bts:
        d = os.path.join(_p(root, CUSTOM), bt["name"])
        os.makedirs(d, exist_ok=True)
        for f in ("map.wfc", "snapshot_battle.tga"):
            shutil.copy2(os.path.join(base, f), os.path.join(d, f))
        open(os.path.join(d, "descr_battle.txt"), "w", encoding="latin-1", newline="").write(lb.descr_battle(bt))
        k = bt["name"].upper()
        names = sorted({u.split(" ")[0] for _, us in bt["sides"] for u, _ in us})
        add += [f"{{{k}_TITLE}}{bt['title']}: {', '.join(names)}",
                f"{{{k}_DESCR}}Look check of the regional batch (2026-11-28): {', '.join(names)}."]
    open(_p(root, TXT), "w", encoding="utf-16", newline="").write(t.rstrip("\r\n") + nl + nl.join(add) + nl)
    sb = _p(root, TXT) + ".strings.bin"
    if os.path.exists(sb):
        os.remove(sb)
    return bts


OURS = re.compile(r"^\{RB_LOOK_\d+_(TITLE|DESCR)\}")


def _clear_ours(root):
    """our RB_Look battles and their text lines out - nothing else"""
    c = _p(root, CUSTOM)
    for d in os.listdir(c):
        if d.startswith("RB_Look_"):
            shutil.rmtree(os.path.join(c, d))
    t = open(_p(root, TXT), encoding="utf-16", newline="").read()
    open(_p(root, TXT), "w", encoding="utf-16", newline="").write("".join(l for l in t.splitlines(True) if not OURS.match(l)))


def refresh(root, types):
    """re-apply: only our look battles are rewritten (2026-11-29: the old restore + re-drop wiped the knightly-orders
    session's ORD_Look battles and their text, added after our first drop)"""
    _clear_ours(root)
    return write(root, types)


def undo(root, moved):
    """remove: our battles/lines out, the battles the first drop moved come back with their own text lines (taken
    from the drop-time copy, appended); everything other tools added meanwhile stays"""
    _clear_ours(root)
    c, bk = _p(root, CUSTOM), _p(root, BK)
    for d in moved:
        if os.path.isdir(os.path.join(bk, d)) and not os.path.exists(os.path.join(c, d)):
            shutil.move(os.path.join(bk, d), os.path.join(c, d))
    keys = {d.upper() for d in moved}
    old = open(os.path.join(bk, "battle_descriptions.txt"), encoding="utf-16", newline="").read()
    back = [l for l in old.splitlines(True) if (m := re.match(r"\{(.+)_(TITLE|DESCR)\}", l)) and m.group(1).upper() in keys]
    t = open(_p(root, TXT), encoding="utf-16", newline="").read()
    have = set(t.splitlines())
    add = [l if l.endswith(("\n", "\r")) else l + "\r\n" for l in back if l.rstrip("\r\n") not in have]
    nl = "" if t.endswith(("\n", "\r")) or not add else "\r\n"
    open(_p(root, TXT), "w", encoding="utf-16", newline="").write(t + nl + "".join(add))
    sb = _p(root, TXT) + ".strings.bin"
    if os.path.exists(sb):
        os.remove(sb)


def restore(root):
    c, bk = _p(root, CUSTOM), _p(root, BK)
    for d in os.listdir(c):
        if d.startswith("RB_Look_"):
            shutil.rmtree(os.path.join(c, d))
    for d in sorted(os.listdir(bk)):
        if os.path.isdir(os.path.join(bk, d)):
            shutil.move(os.path.join(bk, d), os.path.join(c, d))
    shutil.copy2(os.path.join(bk, "battle_descriptions.txt"), _p(root, TXT))
    os.remove(os.path.join(bk, "battle_descriptions.txt"))
    sb = _p(root, TXT) + ".strings.bin"
    if os.path.exists(sb):
        os.remove(sb)


def flagged_types(R, M):
    """user 2026-11-28: only what they flagged in the look gate (slots/swaps with a look-gate note, a label, a shown-name
    change or a retier), the 1648 Regiments of Foot (head swap) and every cavalry unit (every horse changed)"""
    gate = lambda e: "look gate" in (e.get("note") or "") or e.get("label") or e.get("display") or e.get("retier")
    flagged = {(nid, s["slot"]) for nid, v in R["nations"].items() for s in v.get("slots", []) if gate(s)}
    mu = M.get("units", {})
    out = [t for t in mu.get("types", [])
           if (mu["nations"][t], mu["slots"][t]) in flagged or mu["slots"][t] in ("pike", "musket") or t in mu.get("cavalry", [])]
    swaps = {s["type"]: s for v in R["nations"].values() for s in v.get("swaps", [])}
    out += [sw["type"] for sw in M.get("swaps", {}).get("list", []) if gate(swaps.get(sw["type"], {})) or "old_mount" in sw]
    return list(dict.fromkeys(out))


def selected_types(R, M):
    """rosters 'look_battles': 'flagged' = the look-gate units (flagged_types); 'repaint' = the repainted units"""
    if R.get("look_battles") in ("repaint", "shields"):
        from regional_batch import repaint
        return repaint.unit_types(R, M)
    return flagged_types(R, M)


def _types(root):
    from regional_batch.apply import load_manifest
    M = load_manifest(root)
    return M.get("units", {}).get("types", []) + [s["type"] for s in M.get("swaps", {}).get("list", [])]


def apply(root, dry):
    from regional_batch.apply import load_manifest, save_manifest
    types = _types(root)
    R = json.load(open(os.path.join(HERE, "rosters.json"), encoding="utf-8"))
    if R.get("look_battles"):                                # user 2026-11-28: a selection, not every unit
        from regional_batch.apply import load_manifest as _lm
        types = selected_types(R, _lm(root))
    bts = plan(types)
    if dry:
        return f"would drop {len(os.listdir(_p(root, CUSTOM)))} battles, write {len(bts)} look battles ({len(types)} units)"
    M = load_manifest(root)
    if M.get("battles"):                              # re-apply: only our look battles change (2026-11-29)
        moved = M["battles"]["moved"]
        refresh(root, types)
    else:
        moved = drop(root)
        write(root, types)
    M = load_manifest(root)
    M["battles"] = {"moved": moved, "written": [b["name"] for b in bts]}
    save_manifest(root, M)
    return f"dropped {len(moved)} battles (first apply), wrote {len(bts)} look battles"


def remove(root):
    from regional_batch.apply import load_manifest, save_manifest
    M = load_manifest(root)
    mb = M.get("battles")
    if not mb:
        return "nothing to remove"
    undo(root, mb["moved"])                           # line-level: other tools' battles and text stay (2026-11-29)
    M.pop("battles")
    save_manifest(root, M)
    return f"restored {len(mb['moved'])} battles"
