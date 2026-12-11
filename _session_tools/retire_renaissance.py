"""Retire the old Renaissance units (plan Task 14, 2026-11-24). The Renaissance school was merged into Native
(2026-11-18) and Native is now the Protectorate school (Tasks 10-13); the user kept only the units picked in the MEDM
tables, which live on as protectorate units, so protectorate_kept_ren.json = [] and all 140 types go.
usage: python retire_renaissance.py [--dry]     backup: data/_backup_retire_renaissance_2026-11-24 (first run only)

- Renaissance type = an EDU type with a Commonwealth recruit line on an SS63_REN_<NATION> counter (140).
- Removes each type's EDU block, every SS63_REN_ recruit line, and its text keys ({key}, {key_descr}, {key_descr_short}).
- descr_strat: the Native start army (Jarogniew) was made of Renaissance units; STRAT_SWAP puts the nearest protectorate
  unit (Lithuania / Hungary / Kievan Rus, same role) in each slot.
- start_garrison_overrides.json: hand-set rebel garrisons named 17 Renaissance types; GARRISON_SWAP = European mercenary.
- Grep gate: aborts if a removed type is still named in campaign_script, descr_strat, descr_mercenaries or a
  hand-written script/ss63/*.nut (GENERATED files are rebuilt by the pipeline afterwards)."""
import os, re, sys, json, glob, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.dirname(HERE)
SD = os.path.join(SS, "data")
CAMP = os.path.join(SD, "world", "maps", "campaign", "imperial_campaign")
BK = os.path.join(SD, "_backup_retire_renaissance_2026-11-24")
FILES = {"edu": (os.path.join(SD, "export_descr_unit.txt"), "latin-1"),
         "edb": (os.path.join(SD, "export_descr_buildings.txt"), "latin-1"),
         "txt": (os.path.join(SD, "text", "export_units.txt"), "utf-16"),
         "strat": (os.path.join(CAMP, "descr_strat.txt"), "latin-1"),
         "garrisons": (os.path.join(HERE, "start_garrison_overrides.json"), "utf-8")}
KEPT = json.load(open(os.path.join(HERE, "protectorate_kept_ren.json"), encoding="utf-8"))
STRAT_SWAP = {
    "Greater Poland Guard": "Lithuanian Heavy Lancers", "Bajorija": "Lithuanian Heavy Horse",
    "Hussar Lancers": "Hungarian Heavy Lancers", "Cossack Cavalry": "Kievan Mounted Archers",
    "Samogitian Archers": "Lithuanian Archers", "Cossack Musketeers": "Kievan Crossbows",
    "Kievan Palace Guard": "Kievan Heavy Spears", "Silesian Mailed Swordsmen": "Hungarian Heavy Swords",
    "Czersk Guard": "Lithuanian Heavy Swords", "Giltine's Chosen": "Lithuanian Medium Swords",
    "Hajduks": "Hungarian Heavy Crossbows", "Vitezi Heavy Horse Archers": "Hungarian Heavy Horse",
}
# hand-set rebel garrisons (settlement_presets.py, mostly the Americas) -> the European mercenary of the same role
GARRISON_SWAP = {
    "Rodeleros Swordsmen": "European Men-at-Arms", "Reislaufer Pikemen": "European Pikemen",
    "Scots Pikemen": "European Pikemen", "Almogavar Skirmishers": "European Skirmishers",
    "Catalan Crossbowmen": "European Crossbowmen", "Genoese Pavise Arbalestiers": "European Pavise Crossbowmen",
    "Uskok Arquebusiers": "European Arquebusiers", "Sienese Handgunners": "European Arquebusiers",
    "Jinetes": "European Mounted Sergeants", "Hobilars": "European Mounted Sergeants",
    "Knights of Santiago": "European Feudal Knights", "Gendarmes": "European Mailed Knights",
    "Catalan Knights": "European Cavalry Retainers", "Billmen": "European Halberdiers",
    "Welsh Longbowmen": "European Longbowmen", "Burgundian Archers": "European Archers",
    "Banner of Saint George": "European Dismounted Knights",
}


def source_dir():
    return BK if os.path.exists(os.path.join(BK, "export_descr_unit.txt")) else None


def read_files(src=None):
    out = {}
    for k, (p, enc) in FILES.items():
        b = os.path.join(src, os.path.basename(p)) if src else p
        if not os.path.exists(b):
            b = p                      # added to the tool after its first run: the live file is still the original
        out[k] = open(b, encoding=enc, newline="").read()
    return out


def read_scripts():
    """hand-written script/ss63/*.nut + campaign_script + descr_mercenaries -> {name: text}"""
    out = {}
    for p in glob.glob(os.path.join(SS, "script", "ss63", "*.nut")):
        t = open(p, encoding="utf-8", errors="replace").read()
        if "GENERATED" not in t[:300]:
            out[os.path.basename(p)] = t
    for f in ("campaign_script.txt", "descr_mercenaries.txt"):
        out[f] = open(os.path.join(CAMP, f), encoding="latin-1").read()
    return out


def renaissance_types(edb):
    return set(re.findall(r'(?m)^[ \t]*recruit_pool\s+"([^"]+)"[^\r\n]*factions \{ commonwealth, \}[^\r\n]*SS63_REN_', edb))


def dict_keys(edu, types):
    return [m.group(2) for m in re.finditer(r"(?m)^type\s+(.+?)\s*\r?\ndictionary\s+(\S+)", edu) if m.group(1) in types]


def _drop_blocks(edu, gone):
    """remove each `type X` block up to the next type line; comment lines in its tail belong to the next unit"""
    parts = re.split(r"(?m)^(?=type\s)", edu)
    out, n = [], 0
    for b in parts:
        m = re.match(r"type\s+(.+?)\s*$", b.split("\n")[0])
        if not m or m.group(1) not in gone:
            out.append(b); continue
        n += 1
        lines = b.splitlines(keepends=True)
        i = len(lines)
        while i > 0 and (lines[i - 1].strip() == "" or lines[i - 1].startswith(";")):
            i -= 1
        out.append("".join(l for l in lines[i:] if l.startswith(";")))
    return "".join(out), n


def transform(cur, ren):
    gone = ren - set(KEPT)
    new = dict(cur)
    new["edu"], removed = _drop_blocks(cur["edu"], gone)
    new["edb"] = re.sub(r"(?m)^[ \t]*recruit_pool[^\r\n]*SS63_REN_[^\r\n]*\r?\n", "", cur["edb"])
    keys = dict_keys(cur["edu"], gone)
    pat = re.compile(r"(?m)^\{(?:%s)(?:_descr|_descr_short)?\}[^\r\n]*(?:\r?\n)?" % "|".join(re.escape(k) for k in keys)) if keys else None
    new["txt"], nk = pat.subn("", cur["txt"]) if pat else (cur["txt"], 0)

    def swap(m):
        return m.group(1) + STRAT_SWAP.get(m.group(2), m.group(2)) + m.group(3)
    new["strat"] = re.sub(r"(?m)^(\s*unit\s+)(.+?)(\s+exp\b)", swap, cur["strat"])
    new["garrisons"] = re.sub(r'"([^"\r\n]+)"', lambda m: '"%s"' % GARRISON_SWAP.get(m.group(1), m.group(1)), cur["garrisons"])
    return new, {"removed": removed, "kept": len(ren & set(KEPT)), "edb_lines": cur["edb"].count("SS63_REN_") - new["edb"].count("SS63_REN_"),
                 "text_keys": nk}


def offenders(new, ren, scripts):
    gone = ren - set(KEPT)
    bad = []
    texts = dict(scripts, descr_strat=new["strat"], start_garrison_overrides=new["garrisons"])
    for name, t in texts.items():
        for u in gone:
            if re.search(r'(?<![\w ])%s(?![\w]| \w)' % re.escape(u), t) and (name != "descr_strat" or re.search(r"(?m)^\s*unit\s+%s\s+exp" % re.escape(u), t)):
                bad.append((name, u))
    return sorted(bad)


def main(dry):
    # the type list comes from the backup (the live EDB no longer has the lines); the transform runs on the LIVE files
    # (idempotent), so a re-run never undoes later tools such as europa_refs.py
    src = source_dir()
    ren = renaissance_types(read_files(src)["edb"])
    cur = read_files(None)
    new, rep = transform(cur, ren)
    print({"renaissance types": len(ren), **rep})
    missing = [u for u in list(STRAT_SWAP.values()) + list(GARRISON_SWAP.values()) if not re.search(r"(?m)^type\s+%s\s*$" % re.escape(u), new["edu"])]
    bad = offenders(new, ren, read_scripts())
    if missing or bad:
        print("ABORT: missing swap targets", missing, "references", bad); sys.exit(1)
    if dry:
        print("DRY RUN"); return
    os.makedirs(BK, exist_ok=True)
    for k, (p, enc) in FILES.items():
        b = os.path.join(BK, os.path.basename(p))
        if not os.path.exists(b):
            shutil.copy2(p, b)
        open(p, "w", encoding=enc, newline="").write(new[k])
    print("written; backup", BK)


if __name__ == "__main__":
    main("--dry" in sys.argv)
