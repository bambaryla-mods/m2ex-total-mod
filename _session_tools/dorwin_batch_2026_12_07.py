"""Thorns / Moriquendi batch (user 2026-12-07). usage: python dorwin_batch_2026_12_07.py [--apply]   (default: dry run)

1. Swap base <-> upgrade model (every level, soldier line = the new level-0 model): Thornland Bowmen (Vineyard Bowmen),
   Vintner Court Spearguard (Regent Spearguard), Vintner Court Bowguard (Regent Bowguard), Moriquendi Gladeguard
   (me_nandor_gladeguard). Levels unchanged.
2. Moriquendi Gladeriders (me_nandor_glade_riders): me_ghash_rider_upg0 (an orc) -> me_nandor_glade_riders, the unit's
   own elf rider, on the soldier line and every level that used it (levels kept).
3. Delete Thornland Spearmasters (type "Dorwinion Armsmen"): EDU block, EDB recruit lines, text entries, cards
   (#Dorwinion_Armsmen.tga / Dorwinion_Armsmen_info.tga only - me_dorwinion_armsmen is another unit), and its lines in
   the generated army_sort_data.nut / unit_upgrade_data.nut (those generators are not re-run, see ss63-outremer-rework);
   recruit_groups.nut / research_groups.nut are regenerated afterwards by their gen_*.py.
Also drops its entries from castle_keep_lines.json (castle_keep.py would re-add them).
Grep gate: aborts if the deleted type is still named in EDB, descr_strat, campaign_script, descr_mercenaries,
start_garrison_overrides.json or a hand-written script/ss63/*.nut.
Backup: SS6.3/_backup_dorwin_batch_2026-12-07 (every file it writes or moves, first run only)."""
import os, re, sys, shutil, glob, json

HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.dirname(HERE)
D = os.path.join(SS, "data")
CAMP = os.path.join(D, "world", "maps", "campaign", "imperial_campaign")
BK = os.path.join(SS, "_backup_dorwin_batch_2026-12-07")
EDU = os.path.join(D, "export_descr_unit.txt")
EDB = os.path.join(D, "export_descr_buildings.txt")
TXT = os.path.join(D, "text", "export_units.txt")
NUT = os.path.join(SS, "script", "ss63")

SWAP = ["Vineyard Bowmen", "Regent Spearguard", "Regent Bowguard", "me_nandor_gladeguard"]
REPLACE = {"me_nandor_glade_riders": ("me_ghash_rider_upg0", "me_nandor_glade_riders")}
DELETE, DELETE_KEY = "Dorwinion Armsmen", "Dorwinion_Armsmen"
FMT = {"indent": 1}                                          # castle_keep_lines.json as it is on disk (text mode -> CRLF)


def blocks(text):
    """[(type, start, end)] of the EDU's unit blocks (a block runs to the next 'type' line)"""
    starts = [m.start() for m in re.finditer(r"(?m)^type\s", text)] + [len(text)]
    out = []
    for s, e in zip(starts, starts[1:]):
        out.append((re.match(r"type\s+(.+?)\s*$", text[s:e].splitlines()[0]).group(1), s, e))
    return out


def models_of(block):
    m = re.search(r"(?m)^(armour_ug_models[ \t]+)([^\r\n]*)", block)
    return [x.strip() for x in m.group(2).split(",")]


def set_models(block, models):
    block = re.sub(r"(?m)^(armour_ug_models[ \t]+)[^\r\n]*", lambda m: m.group(1) + ", ".join(models), block, count=1)
    # soldier line: first field = the level-0 model, the rest (men, extras, mass) kept
    return re.sub(r"(?m)^(soldier[ \t]+)([^,\r\n]+)(,)", lambda m: m.group(1) + models[0] + m.group(3), block, count=1)


def main(apply):
    edu = open(EDU, encoding="latin-1", newline="").read()
    notes, out = [], edu
    for typ, s, e in sorted(blocks(edu), key=lambda b: -b[1]):
        b = out[s:e]
        if typ in SWAP:
            ms = models_of(b)
            base, upg = ms[0], next(x for x in ms if x != ms[0])
            new = [upg if x == base else base if x == upg else x for x in ms]
            out = out[:s] + set_models(b, new) + out[e:]
            notes.append(f"swap {typ}: {ms} -> {new}")
        elif typ in REPLACE:
            old, rep = REPLACE[typ]
            ms = models_of(b)
            new = [rep if x == old else x for x in ms]
            assert new != ms, typ
            out = out[:s] + set_models(b, new) + out[e:]
            notes.append(f"replace {typ}: {ms} -> {new}")
        elif typ == DELETE:
            out = out[:s] + out[e:]
            notes.append(f"deleted EDU block {typ} ({e - s} chars)")
    assert len(notes) == len(SWAP) + len(REPLACE) + 1, notes

    edb = open(EDB, encoding="latin-1", newline="").read()
    pat = re.compile(r'(?m)^[ \t]*recruit_pool[ \t]+"' + re.escape(DELETE) + r'"[^\n]*\n')
    edb2, n = pat.subn("", edb)
    notes.append(f"EDB: {n} recruit lines dropped")

    txt = open(TXT, encoding="utf-16", newline="").read()
    txt2, n = re.subn(r"(?m)^\{" + DELETE_KEY + r"(_descr|_descr_short)?\}[^\r\n]*\r?\n", "", txt)
    assert n == 3, n
    notes.append(f"text: {n} entries dropped")

    nuts = {}
    for f, pat in (("army_sort_data.nut", r'^[ \t]*\["' + re.escape(DELETE) + r'"\][^\n]*\n'),
                   ("unit_upgrade_data.nut", r'^[ \t]*"' + re.escape(DELETE) + r'"[ \t]*:[^\n]*\n')):
        p = os.path.join(NUT, f)
        body = open(p, encoding="utf-8", newline="").read()
        nb, n = re.subn(pat, "", body, flags=re.M)
        nuts[p] = nb
        notes.append(f"{f}: {n} lines dropped")
    assert not re.search(r'"' + re.escape(DELETE) + r'"', nuts[os.path.join(NUT, "unit_upgrade_data.nut")])

    store = os.path.join(HERE, "castle_keep_lines.json")       # castle_keep.py's store: a re-run would bring the lines back
    st = json.load(open(store, encoding="utf-8"))
    st2 = [r for r in st if r.get("unit") != DELETE]
    notes.append(f"castle_keep_lines.json: {len(st) - len(st2)} stored lines dropped")

    cards = [p for p in glob.glob(os.path.join(D, "ui", "units", "*", "#" + DELETE_KEY + ".tga"))
             + glob.glob(os.path.join(D, "ui", "unit_info", "*", DELETE_KEY + "_info.tga"))]
    notes.append(f"cards: {len(cards)} files to backup: {[os.path.relpath(c, D) for c in cards]}")

    # grep gate
    gate = re.compile(r'(?<![A-Za-z0-9_])' + re.escape(DELETE) + r'(?![A-Za-z0-9_])')
    bad = [] if not gate.search(edb2) else ["EDB"]
    for p in (os.path.join(CAMP, f) for f in ("descr_strat.txt", "campaign_script.txt", "descr_mercenaries.txt")):
        if os.path.exists(p) and gate.search(open(p, encoding="latin-1", errors="replace").read()):
            bad.append(os.path.basename(p))
    g = os.path.join(HERE, "start_garrison_overrides.json")
    if os.path.exists(g) and gate.search(open(g, encoding="utf-8").read()):
        bad.append("start_garrison_overrides.json")
    for p in glob.glob(os.path.join(NUT, "**", "*.nut"), recursive=True):
        body = nuts.get(p) or open(p, encoding="utf-8", errors="replace").read()
        if "GENERATED" in body[:300] and os.path.basename(p) in ("recruit_groups.nut", "research_groups.nut"):
            continue
        if gate.search(body):
            bad.append(os.path.relpath(p, SS))
    if gate.search(out):
        bad.append("EDU")
    if gate.search(json.dumps(st2)):
        bad.append("castle_keep_lines.json")
    print("\n".join(notes))
    if bad:
        print("ABORT - still named:", bad)
        sys.exit(1)
    if not apply:
        print("dry run - nothing written")
        return
    os.makedirs(BK, exist_ok=True)
    for p in [EDU, EDB, TXT, store] + list(nuts):
        dst = os.path.join(BK, os.path.relpath(p, SS))
        if not os.path.exists(dst):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(p, dst)
    open(EDU, "w", encoding="latin-1", newline="").write(out)
    open(EDB, "w", encoding="latin-1", newline="").write(edb2)
    open(TXT, "w", encoding="utf-16", newline="").write(txt2)
    if os.path.exists(TXT + ".strings.bin"):
        os.remove(TXT + ".strings.bin")
    json.dump(st2, open(store, "w", encoding="utf-8"), **FMT)
    for p, body in nuts.items():
        open(p, "w", encoding="utf-8", newline="").write(body)
    for c in cards:
        dst = os.path.join(BK, os.path.relpath(c, SS))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.move(c, dst)
    print("applied; backup", BK)


if __name__ == "__main__":
    main("--apply" in sys.argv)
