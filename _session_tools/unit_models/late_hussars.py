"""2026-11-16 (user): Husaria (type Heavy Hussars) back to its own models and horse; the 1648 winged hussars become a
new unit "Late Hussars" (1648 rider + 1648 horse, which has the wings): better charge and armour, costlier, recruited
only in the Polish and Lithuanian cores (realm_data cores.commonwealth + coreSets.commonwealth.lithuania, 9 provinces,
via the new script-set hidden resource pl_lt_core). Both hussar units get the 1648 hussar officer
(y1648_hussaria_general) in place of polish_general.
usage: python late_hussars.py <SS6.3 mod dir> <1648 mod dir> [--dry]
Backup: data/_backup_late_hussars_2026-11-16 (EDU, EDB, export_units, recruit_groups.nut, legion_tag_data.nut)."""
import sys, os, re, shutil
SS, YM = sys.argv[1], sys.argv[2]
DRY = "--dry" in sys.argv
P = lambda *a: os.path.join(SS, "data", *a)
YD = os.path.join(YM, "data")
EDU, EDB, TXT = P("export_descr_unit.txt"), P("export_descr_buildings.txt"), P("text", "export_units.txt")
RG = os.path.join(SS, "script", "ss63", "recruit_groups.nut")
LT = os.path.join(SS, "script", "ss63", "legion_tag_data.nut")
BK = P("_backup_late_hussars_2026-11-16")
CORES = ["Gniezno_Province", "Krakow_Province", "Plock_Province", "Lodz_Province", "Thorn_Province", "Lviv_Province",
         "Palanga_Province", "Vilnius2_Province", "Hrodna_Province"]
rd = lambda p, enc="latin-1": open(p, encoding=enc, newline="").read()


def set_line(blk, key, value):
    nb, n = re.subn(r'(?m)^%s\s+[^\r\n]*' % re.escape(key), f"{key:<16} {value}", blk, count=1)
    assert n == 1, key
    return nb


# ---------- EDU ----------
edu = rd(EDU)
nl = "\r\n" if "\r\n" in edu else "\n"
m = re.search(r'(?ms)^type\s+Heavy Hussars[ \t]*\r?\n.*?(?=^type\s|^;\s*=====|\Z)', edu)
hh = m.group(0)
assert "y1648_hussaria," in hh and "1648 barded horse" in hh, "Husaria not in the state rework_1648_temps.py left"
hh = set_line(hh, "armour_ug_models", "Heavy_Hussars, Heavy_Hussars, Heavy_Hussars, husaria_ref")
hh = set_line(hh, "mount", "northern heavy horse")
hh, n = re.subn(r'(?m)^officer\s+polish_general\b', "officer          y1648_hussaria_general", hh)
assert n == 1
lh = hh.rstrip("\r\n")
lh = set_line(lh, "type", "Late Hussars")
lh = set_line(lh, "dictionary", "Late_Hussars")
lh = re.sub(r'(?m)^(soldier\s+)Heavy_Hussars', r'\1y1648_hussaria', lh)
lh = set_line(lh, "armour_ug_models", ", ".join(["y1648_hussaria"] * 4))
lh = set_line(lh, "mount", "1648 barded horse")
lh = set_line(lh, "stat_pri", "21, 55, no, 0, 0, melee, melee_blade, piercing, spear, 75, 1")      # charge 44 -> 55
lh = set_line(lh, "stat_pri_armour", "27, 19, 46, metal")                                          # 23/17 -> 27/19
lh = set_line(lh, "stat_cost", "4, 8000, 550, 170, 130, 1900, 4, 230")                             # ~+30%
lh = set_line(lh, "recruit_priority_offset", "55")
assert "polish_general" not in lh and "Heavy_Hussars" not in lh
edu = edu[:m.start()] + hh + edu[m.end():]
edu = edu.rstrip("\r\n") + nl + nl + "; ===== Late Hussars: 1648 winged hussars, Polish/Lithuanian cores only (late_hussars.py, 2026-11-16) =====" + nl + lh + nl + nl

# ---------- EDB: declare pl_lt_core, Late Hussars next to every Husaria line ----------
edb = rd(EDB)
assert " pl_lt_core" not in edb
edb, n = re.subn(r'(?m)^(hidden_resources [^\r\n]*?)[ \t]*(\r?\n)', r'\1 pl_lt_core\2', edb, count=1)
assert n == 1
pat = re.compile(r'(?m)^([ \t]*recruit_pool "Heavy Hussars"[^\r\n]*?)[ \t]*(\r?\n)')
nlines = len(pat.findall(edb))
edb = pat.sub(lambda x: x.group(1) + x.group(2) + x.group(1).replace('"Heavy Hussars"', '"Late Hussars"') + " and hidden_resource pl_lt_core" + x.group(2), edb)
print(f"EDB: pl_lt_core declared, {nlines} Late Hussars lines")

# ---------- legion_tag_data: the 9 core provinces ----------
lt = rd(LT, "utf-8")
assert "pl_lt_core" not in lt
entry = '    { res = "pl_lt_core", regions = {\n' + "".join(f'      ["{p}"] = true,\n' for p in CORES) + "    } }\n"
lt = re.sub(r'\n  \]\n\}\s*$', "\n" + entry + "  ]\n}\n", lt)
assert "pl_lt_core" in lt
lt = lt.replace("// polonus_lands: the same", "// pl_lt_core: the Polish + Lithuanian cores of realm_data (Late Hussars). ADDED BY HAND by late_hussars.py\n//   2026-11-16: re-add it if polonus_rework.py regenerates this file.\n// polonus_lands: the same", 1)

# ---------- text, recruit group ----------
u = rd(TXT, "utf-16")
assert "{Late_Hussars}" not in u
u = u.rstrip("\r\n") + "\n" + "\n".join([
    "{Late_Hussars}Late Hussars",
    "{Late_Hussars_descr}The winged hussars of the later wars: towarzysze in full plate and leopard skins, the feathered wings rising from their saddles, mounted on heavy barded horses bred in the Crown and Lithuanian heartlands. Their charge in close knee-to-knee formation can break any line, and they are equipped and paid at ruinous cost. Only the old cores of Poland and Lithuania can raise them.",
    "{Late_Hussars_descr_short}Elite winged lancers of the Polish and Lithuanian cores.",
]) + "\n"
rg = rd(RG, "utf-8")
a = '    ["Heavy Hussars"] = ["polonus"],'
assert a in rg and '"Late Hussars"' not in rg
rg = rg.replace(a, a + '\n    ["Late Hussars"] = ["polonus"],', 1)

if DRY:
    print("DRY RUN"); sys.exit(0)
os.makedirs(BK, exist_ok=True)
for f in (EDU, EDB, TXT, RG, LT):
    shutil.copy2(f, os.path.join(BK, os.path.basename(f)))
open(EDU, "w", encoding="latin-1", newline="").write(edu)
open(EDB, "w", encoding="latin-1", newline="").write(edb)
open(TXT, "w", encoding="utf-16", newline="").write(u)
open(RG, "w", encoding="utf-8", newline="").write(rg)
open(LT, "w", encoding="utf-8", newline="").write(lt)
card = os.path.join(YD, "ui", "units", "mercs", "#Hussaria.tga")
for d in ("commonwealth", "mercs"):
    shutil.copy2(card, P("ui", "units", d, "#Late_Hussars.tga"))
shutil.copy2(os.path.join(YD, "ui", "unit_info", "merc", "Hussaria_info.tga"), P("ui", "unit_info", "commonwealth", "Late_Hussars_info.tga"))
print("applied")
