"""Re-apply the user's armour rule (2026-11-14): +3 armour level per upgrade, all 4 tiers written (M2EX universal
gating pads missing tiers with only +1), last model repeated. Polonus Nobles keep 18 as their top tier.
Only non-mixed units (armour_ug_levels lines); mixed `soldiers` blocks are left alone.
usage: python apply_armour_spread.py <SS6.3 mod dir>"""
import sys, os, re
p = os.path.join(sys.argv[1], "data", "export_descr_unit.txt")
UNITS = ["Pretorian Guard", "Pretorian Guard bg", "Roman legion", "Roman Swordsmen of Empire", "Roman Empire archers",
         "Roman Swordsmen of Empire mounted", "Roman Handgunners", "Roman Halberdmen", "Roman Arquebusiers", "Legio Polonica",
         "Romanus Equites", "British Empire archers", "British Swordsmen of Empire mounted", "British Halberdmen",
         "British Swordsmen of Empire", "Greystokes Cuirassers", "Polonus Professional Infantry", "Dismounted Polish Nobles",
         "Kislev Grifon legio", "Arnor Cannon"]
TOP = {"Dismounted Polish Nobles": 18}
e = open(p, encoding="latin-1", newline="").read()
for u in UNITS:
    m = re.search(r"(?m)^type\s+%s[ \t]*\r?$" % re.escape(u), e)
    if not m:
        print("skip (absent):", u); continue
    n = re.compile(r"(?m)^type\s").search(e, m.end())
    b = e[m.start():n.start() if n else len(e)]
    lv = re.search(r"(?m)^(armour_ug_levels\s+)([^;\r\n]*)", b); md = re.search(r"(?m)^(armour_ug_models\s+)([^;\r\n]*)", b)
    L = [int(x) for x in lv.group(2).split(",")]; M = [x.strip() for x in md.group(2).split(",")]
    NL = [L[0] + 3 * i for i in range(4)]
    if u in TOP: NL[3] = TOP[u]
    NM = (M + [M[-1]] * 4)[:4]
    b2 = b.replace(lv.group(0), lv.group(1) + ", ".join(map(str, NL)), 1).replace(md.group(0), md.group(1) + ", ".join(NM), 1)
    e = e[:m.start()] + b2 + e[m.start() + len(b):]
    print(u, L, "->", NL)
open(p, "w", encoding="latin-1", newline="").write(e)
