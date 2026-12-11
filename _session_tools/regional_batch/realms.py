"""Regional batch Task 5: the Italian/Adriatic realm restructure (user 2026-11-28).
How: tagged lines (TAG) go into the generator tables (gen_realms.py POLISH/POLISH_REGIONS/CAPITALS, gen_unit_name_data.py
REGIONS) and the hand tables (realm_words.nut, region_genitive.nut); Ragusa's display name becomes Dubrovnik in the names
text; a freeze file with the new realm lines drives gen_realms --freeze; then the dependent generators run.
remove(): restores every generated file from the backup ONLY if it still has the hash we wrote (else it refuses and
names the file), and deletes the tagged lines. This area always works on the real SS6.3 (the generators write there)."""
import os, re, sys, json, shutil, hashlib, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
ST = os.path.abspath(os.path.join(HERE, ".."))
SS = os.path.abspath(os.path.join(ST, ".."))
NUT = os.path.join(SS, "script", "ss63")
SD = os.path.join(SS, "data")
BK = os.path.join(SD, "_backup_regional_batch_2026-11-28", "realms")
FREEZE = os.path.join(ST, "map", "realm_freeze_regional_2026-11-28.nut")
TAG = "rb-2026-11-28"
NAMES_TXT = os.path.join(SD, "text", "imperial_campaign_regions_and_settlement_names.txt")

# realm name -> (capital province, [provinces]) after the restructure; realms not listed keep their frozen line
FREEZE_EDITS = {
    "Milano": ("Milan_Province", ["Milan_Province", "Ajaccio_Province"]),
    "Emilia-Romagna": ("Venice_Province", ["Venice_Province", "Aquileia_Province"]),
    "Tuscany": ("Florence_Province", ["Bologna_Province", "Florence_Province"]),
    "Liguria": ("Genoa_Province", ["Genoa_Province", "Pisa_Province", "Bastia_Province"]),
    "Lazio": ("Rome_Province", ["Rome_Province", "Ancona_Province", "Rimini_Province"]),
    "Dalmatia": ("Zagreb_Province", ["Zagreb_Province", "Zara_Province"]),
    "Bosnia": ("Bobovac_Province", ["Bobovac_Province", "Ragusa_Province"]),
    "Bavaria": ("Munich_Province", ["Munich_Province", "Augsburg_Province", "Staufen_Province", "Regensburg_Province"]),
}
DROPPED = ["Lombardy", "Corsica", "Swabia"]
POLISH_REGION = {"Milano": "Mediolan", "Emilia-Romagna": "Emilia-Romania", "Tuscany": "Toskania", "Bavaria": "Bawaria"}
ADJ = {"Milano": "Mediolański", "Emilia-Romagna": "Emiliański", "Tuscany": "Toskański", "Bavaria": "Bawarski"}
WORD = {"Milano": "Duke", "Emilia-Romagna": "Doge", "Tuscany": "Grand Duke", "Bavaria": "Grand Duke"}
GENITIVE = {"Milano": "Mediolanu", "Emilia-Romagna": "Emilii-Romanii", "Tuscany": "Toskanii", "Bavaria": "Bawarii"}

GENERATED = [os.path.join(NUT, f) for f in ("realm_data.nut", "settlement_text_data.nut", "unit_name_data.nut",
                                             "region_map_colours.nut", "region_map_rects.nut")] + \
    [os.path.join(ST, "realms_review.md"), NAMES_TXT, os.path.join(SD, "export_descr_ancillaries.txt"),
     os.path.join(SD, "text", "export_ancillaries.txt")] + \
    [os.path.join(SD, "ui", "ss63", f) for f in ("region_map_bg.png", "region_map_bg.tga", "region_map_lines.png")]
TABLES = [os.path.join(ST, "gen_realms.py"), os.path.join(ST, "gen_unit_name_data.py"),
          os.path.join(NUT, "realm_words.nut"), os.path.join(NUT, "region_genitive.nut")]


def rd(p, e="utf-8"):
    return open(p, encoding=e, newline="").read()


def wr(p, t, e="utf-8"):
    open(p, "w", encoding=e, newline="").write(t)


def md5(p):
    with open(p, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


def _insert_before_close(t, header, lines, nl):
    i = t.index(header)
    j = t.index(nl + "}", i)
    return t[:j] + "".join(nl + l for l in lines) + t[j:]


def _insert_after(t, anchor_line, lines, nl):
    i = t.index(anchor_line) + len(anchor_line)
    return t[:i] + "".join(nl + l for l in lines) + t[i:]


def _tables():
    """(path, new text) for every tagged table edit."""
    out = []
    p = TABLES[0]; t = rd(p); nl = "\r\n" if "\r\n" in t else "\n"
    t = _insert_before_close(t, "POLISH = {", [f'    "Ragusa": "Dubrownik",  # {TAG}'], nl)
    t = _insert_before_close(t, "POLISH_REGIONS = {", [f'    "{k}": "{v}",  # {TAG}' for k, v in POLISH_REGION.items()], nl)
    t = _insert_before_close(t, "CAPITALS = {", [f'    "{k}": "{v[0]}",  # {TAG}' for k, v in FREEZE_EDITS.items()], nl)
    out.append((p, t))
    p = TABLES[1]; t = rd(p); nl = "\r\n" if "\r\n" in t else "\n"
    for gone in DROPPED:                              # the generator asserts every key is a live realm name
        t, n = re.subn(r'"%s":"[^"]*",' % re.escape(gone), "", t, count=1)
        assert n == 1, gone
    out.append((p, _insert_before_close(t, "REGIONS = {", [f'"{k}":"{v}",  # {TAG}' for k, v in ADJ.items()], nl)))
    p = TABLES[2]; t = rd(p); nl = "\r\n" if "\r\n" in t else "\n"
    out.append((p, _insert_after(t, '    "Lombardy" : "Duke"', [f'    "{k}" : "{v}"  // {TAG}' for k, v in WORD.items()], nl)))
    p = TABLES[3]; t = rd(p); nl = "\r\n" if "\r\n" in t else "\n"
    out.append((p, _insert_after(t, '    "Lombardy" : "Lombardii"', [f'    "{k}" : "{v}"  // {TAG}' for k, v in GENITIVE.items()], nl)))
    return out


def _freeze_text():
    t = rd(os.path.join(NUT, "realm_data.nut"))
    rows = re.findall(r'(\s*\{ id = "[^"]+", name = "([^"]+)", capital = "[^"]+", provinces = \[[^\]]*\] \})', t)
    moved = {p for _, ps in FREEZE_EDITS.values() for p in ps}
    out = []
    for line, name in rows:
        if name in FREEZE_EDITS or name in DROPPED:
            continue
        provs = re.findall(r'"([^"]+_Province)"', line.split("provinces")[1])
        left = [p for p in provs if p not in moved]
        if not left:
            continue
        if len(left) != len(provs):
            raise AssertionError(f"realm {name} loses {sorted(set(provs) - set(left))}: add it to FREEZE_EDITS")
        out.append(line.strip())
    for name, (cap, provs) in FREEZE_EDITS.items():
        out.append(f'{{ id = "{cap.replace("_Province", "")}", name = "{name}", capital = "{cap}", '
                   f'provinces = [{", ".join(chr(34) + p + chr(34) for p in provs)}] }}')
    return "// regional batch 2026-11-28: realm lines for gen_realms.py --freeze\nreturn [\n    " + "\n    ".join(out) + "\n]\n"


def _run(*args):
    r = subprocess.run([sys.executable] + list(args), cwd=SS, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise RuntimeError(f"{args}: {r.stdout[-800:]} {r.stderr[-1500:]}")
    return r.stdout


def _keep_old_ancillaries(old_eda, old_txt):
    """gen_realm_ancillaries rewrites its block; a running save may hold an ancillary of a realm id that is gone
    (region_Bastia): put any vanished ancillary (and its text) back, so the save still loads."""
    eda_p, txt_p = GENERATED[7], GENERATED[8]
    eda, txt = rd(eda_p, "latin-1"), rd(txt_p, "utf-16")
    have = set(re.findall(r"(?im)^ancillary\s+(\S+)", eda))
    blocks = {re.match(r"(?i)ancillary\s+(\S+)", b).group(1): b for b in re.split(r"(?im)^(?=ancillary\s)", old_eda)
              if re.match(r"(?i)ancillary\s", b)}
    gone = [n for n in blocks if n not in have]
    if not gone:
        return []
    end = eda.index(";--- SS63 REALMS END")
    add = "".join(blocks[n].split(";--- SS63 REALMS END")[0] for n in gone)
    wr(eda_p, eda[:end] + add + eda[end:], "latin-1")
    keys = [l for l in old_txt.splitlines(True) if any(l.startswith("{" + n) for n in gone)]
    tend = txt.index("¬--- SS63 REALMS END") if "¬--- SS63 REALMS END" in txt else len(txt)
    wr(txt_p, txt[:tend] + "".join(keys) + txt[tend:], "utf-16")
    return gone


def apply(root, dry):
    from regional_batch.apply import load_manifest, save_manifest
    M = load_manifest(SS)
    if M.get("realms"):
        return "already applied (remove first)"
    tables = _tables()
    freeze = _freeze_text()
    if dry:
        return f"freeze {freeze.count('{ id')} realms; tables {len(tables)}"
    os.makedirs(BK, exist_ok=True)
    for p in GENERATED + TABLES:
        if os.path.exists(p) and not os.path.exists(os.path.join(BK, os.path.basename(p))):
            shutil.copy2(p, BK)
    old_eda, old_txt = rd(GENERATED[7], "latin-1"), rd(GENERATED[8], "utf-16")
    for p, t in tables:
        wr(p, t)
    wr(FREEZE, freeze)
    names = rd(NAMES_TXT, "utf-16")
    assert names.count("{Ragusa}Ragusa") == 1
    wr(NAMES_TXT, rename_ragusa(names), "utf-16")
    if os.path.exists(NAMES_TXT + ".strings.bin"):
        os.remove(NAMES_TXT + ".strings.bin")
    log = [_run(os.path.join(ST, "gen_realms.py"), "--freeze", FREEZE, "--apply").strip().splitlines()[-1:]]
    for g in ("gen_settlement_text.py", "gen_unit_name_data.py", "gen_region_map_colours.py", "gen_region_map_bg.py"):
        _run(os.path.join(ST, g))
    _run(os.path.join(ST, "gen_realm_ancillaries.py"), "--apply")
    kept = _keep_old_ancillaries(old_eda, old_txt)
    for b in (GENERATED[8] + ".strings.bin",):
        if os.path.exists(b):
            os.remove(b)
    M["realms"] = {"hash": {os.path.relpath(p, SS): md5(p) for p in GENERATED + TABLES if os.path.exists(p)},
                   "freeze": os.path.relpath(FREEZE, SS), "kept_ancillaries": kept}
    save_manifest(SS, M)
    return f"realms rebuilt; kept old ancillaries {kept}; {log}"


def remove_plan(root):
    from regional_batch.apply import load_manifest
    mr = load_manifest(SS).get("realms")
    if not mr:
        return {"ok": False, "problems": ["not applied"], "files": []}
    probs, files = [], []
    for rel, h in mr["hash"].items():
        p = os.path.join(SS, rel)
        b = os.path.join(BK, os.path.basename(p))
        if not os.path.exists(b):
            probs.append(f"no backup for {rel}")
        elif not os.path.exists(p) or md5(p) != h:
            probs.append(f"{rel} changed since the batch wrote it: restore by hand")
        files.append(rel)
    return {"ok": not probs, "problems": probs, "files": files}


def rename_ragusa(names):
    """Ragusa shown as Dubrovnik, and its province label too (final review minor 2026-11-29: it still read 'Dalmatia',
    now Croatia's realm, though the province is Bosnia's; single-town provinces use the town: Zara_Province = Zara)"""
    return names.replace("{Ragusa}Ragusa", "{Ragusa}Dubrovnik").replace("{Ragusa_Province}Dalmatia",
                                                                          "{Ragusa_Province}Dubrovnik")


def finish_rosters(R, pending):
    """put back the roster regions edb.remove had to leave (they named realms this area had renamed)"""
    import copy
    out = copy.deepcopy(R)
    for k, regs in pending.items():
        out[k]["regions"] = list(regs)
    return out


def _finish_pending(M):
    """after our files are back: finish edb.remove's parked roster regions, regenerate protectorate_data.nut and the
    castle data from them (final review 2026-11-29)"""
    from regional_batch import edb
    pending = M.pop("rosters_pending", None)
    if not pending:
        return ""
    rj = json.load(open(edb.ROSTERS, encoding="utf-8"))
    rj["nations"] = finish_rosters(rj["nations"], pending)
    edb._write_rosters(rj)
    open(edb.NUT, "w", encoding="utf-8", newline="\n").write(edb._nut(rj["nations"], False))
    for cmd in (["castle_sites.py", os.path.join(SS, "docs", "castle_sites_preview"), "--nations"],
                ["gen_castle_data.py", "--apply"], ["check_castle_data.py"]):
        r = subprocess.run([sys.executable, "-I", cmd[0]] + cmd[1:], cwd=ST, capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(f"{cmd} failed:\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}")
    return f"; rosters finished {sorted(pending)}"


def remove(root):
    from regional_batch.apply import load_manifest, save_manifest
    plan = remove_plan(root)
    if not plan["ok"]:
        return "REFUSED: " + "; ".join(plan["problems"])
    for rel in plan["files"]:
        shutil.copy2(os.path.join(BK, os.path.basename(rel)), os.path.join(SS, rel))
    for b in (NAMES_TXT + ".strings.bin", GENERATED[8] + ".strings.bin"):
        if os.path.exists(b):
            os.remove(b)
    M = load_manifest(SS)
    M.pop("realms")
    done = _finish_pending(M)
    save_manifest(SS, M)
    if os.path.exists(FREEZE):
        os.remove(FREEZE)
    return f"restored {len(plan['files'])} files{done}"
