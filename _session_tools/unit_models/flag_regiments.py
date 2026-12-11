"""RETIRED 2026-11-17: the user had the example units deleted (EDU section, text, cards, events_patch names removed).
Rerunning this script would add them back.
2026-11-17: 10 example Commonwealth units (custom battle only) to show off the flag-bearer officers from
build_officer_flags.py: each is a copy of Burgher City Handguns (1648 magnate musketeers, y1648_lemberg_m) with three
flag officers flag_<body>_<flag> in place of its own officers.
usage: python flag_regiments.py <SS6.3 mod dir> [--dry]      then: python events_patch.py <data> --apply (gun sounds)
Undo: restore EDU + export_units from data/_backup_flag_regiments_2026-11-17, delete cards #Flag_Regiment_*,
remove the names from GUN_NEW in events_patch.py. Rerunning replaces the units."""
import sys, os, re, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modeldb import parse

SS = sys.argv[1]
DRY = "--dry" in sys.argv
SD = os.path.join(SS, "data")
P = lambda *a: os.path.join(SD, *a)
EDU, TXT, MODELDB = P("export_descr_unit.txt"), P("text", "export_units.txt"), P("unit_models", "battle_models.modeldb")
BK = P("_backup_flag_regiments_2026-11-17")
SRC = "Burgher City Handguns"
HEADER = "; ===== Flag regiments: officer flag examples, custom battle only (flag_regiments.py, 2026-11-17) ====="

REGIMENTS = [  # (key, display name, [(body, flag) x 3])
    ("Crown", "Crown Banners", [("knight", "rzeczpospolita"), ("hat", "kingdom_poland"), ("plate", "poland")]),
    ("Lithuania", "Lithuanian Banners", [("plate", "pogon_banner"), ("knight", "woj_wilenskie"), ("hat", "woj_trockie")]),
    ("Roman", "Roman Standards", [("roman", "kingdom_poland"), ("roman", "rzeczpospolita"), ("roman", "ukraine_tryzub")]),
    ("Hungary", "Hungarian Banners", [("knight", "hungary_angels"), ("plate", "hungary_angels"), ("roman", "hungary_angels")]),
    ("Prussia", "Hanseatic Banners", [("hat", "lubeck"), ("knight", "woj_pomorskie"), ("plate", "woj_malborskie")]),
    ("Ruthenia", "Ruthenian Banners", [("hat", "ukraine_tryzub"), ("knight", "woj_kijowskie"), ("plate", "woj_ruskie")]),
    ("Uprising", "Uprising Banners", [("hat", "january_uprising"), ("knight", "pogon_banner"), ("roman", "poland")]),
    ("Wielkopolska", "Greater Poland Banners", [("knight", "woj_poznanskie"), ("hat", "woj_kaliskie"), ("plate", "woj_gnieznienskie")]),
    ("Malopolska", "Lesser Poland Banners", [("knight", "woj_krakowskie"), ("hat", "woj_sandomierskie"), ("roman", "woj_lubelskie")]),
    ("Mazowsze", "Masovian Banners", [("plate", "woj_mazowieckie"), ("knight", "woj_plockie"), ("hat", "woj_rawskie")]),
]
BODY = {"knight": "knight captain", "hat": "1648 hat flagger", "plate": "plate knight", "roman": "Roman signifer"}

rd = lambda p, enc="latin-1": open(p, encoding=enc, newline="").read()


def wr(p, s, enc="latin-1"):
    if not DRY:
        open(p, "w", encoding=enc, newline="").write(s)


models = {e['name'].lower() for e in parse(rd(MODELDB))[2]}
edu = rd(EDU)
nl = "\r\n" if "\r\n" in edu else "\n"
# rerun: drop our previous section
edu = re.sub(r'(?ms)^%s.*?(?=^; =====|\Z)' % re.escape(HEADER), '', edu)
src = re.search(r'(?ms)^type\s+%s[ \t]*\r?\n.*?(?=^type\s|^;\s*=====|\Z)' % re.escape(SRC), edu).group(0).rstrip("\r\n")
src = re.sub(r'(?m)^officer\s[^\r\n]*\r?\n', '', src)

units, txt, names = [], [], []
for key, disp, offs in REGIMENTS:
    ty, dic = f"Flag Regiment {key}", f"Flag_Regiment_{key}"
    b = re.sub(r'(?m)^type\s+[^\r\n]*', f"type             {ty}", src, count=1)
    b = re.sub(r'(?m)^dictionary\s+[^\r\n]*', f"dictionary       {dic}", b, count=1)
    olines = []
    for body, flag in offs:
        mn = f"flag_{body}_{flag}"
        assert mn in models, ("no officer model", mn)
        olines.append(f"officer          {mn}")
    b = re.sub(r'(?m)^(soldier\s+[^\r\n]*\r?\n)', lambda m: m.group(1) + nl.join(olines) + nl, b, count=1)
    units.append(b); names.append(ty)
    who = "; ".join(f"{f} ({BODY[bd]})" for bd, f in offs)
    txt += [f"{{{dic}}}Magnate Regiment, {disp}",
            f"{{{dic}_descr}}Example unit for the flag-bearer officers, custom battle only: 1648 magnate musketeers (City Handguns stats) with three flag officers: {who}.",
            f"{{{dic}_descr_short}}Flag-bearer example: {who}."]

edu = edu.rstrip("\r\n") + nl + nl + HEADER + nl + (nl + nl).join(units) + nl + nl
u = rd(TXT, "utf-16")
u = re.sub(r'(?m)^\{Flag_Regiment_[^\r\n]*\r?\n', '', u)
u = u.rstrip("\r\n") + "\n" + "\n".join(txt) + "\n"

if not DRY:
    os.makedirs(BK, exist_ok=True)
    for f in (EDU, TXT):
        dst = os.path.join(BK, os.path.basename(f))
        if not os.path.exists(dst):
            shutil.copy2(f, dst)
wr(EDU, edu); wr(TXT, u, "utf-16")
for key, *_ in REGIMENTS:
    if not DRY:
        shutil.copy2(P("ui", "units", "commonwealth", "#Burgher_City_Handguns.tga"), P("ui", "units", "commonwealth", f"#Flag_Regiment_{key}.tga"))
        shutil.copy2(P("ui", "unit_info", "commonwealth", "Burgher_City_Handguns_info.tga"), P("ui", "unit_info", "commonwealth", f"Flag_Regiment_{key}_info.tga"))
print(("DRY " if DRY else "") + "installed:", names)
