"""Follow-ups after the 2026-11-14 school reworks (user said "all"): upgrade chains, bodyguard tiers, boon categories,
generator guards, unit descriptions. usage: python followups_2026_11_14.py <SS6.3 mod dir> [--dry]
Backup: data/_backup_followups_2026-11-14 (paths mirror the mod dir)."""
import sys, os, re, shutil
SS = sys.argv[1]; DRY = "--dry" in sys.argv
J = lambda *a: os.path.join(SS, *a)
BK = J("data", "_backup_followups_2026-11-14")
writes = {}
def rd(p, enc="utf-8"):
    return open(p, encoding=enc, newline="").read()
def wr(p, s, enc="utf-8"):
    writes[p] = (s, enc)
def sub1(s, old, new, what):
    assert s.count(old) == 1, (what, s.count(old))
    return s.replace(old, new)

# 1-3 upgrade chains (data + generator OVERRIDES)
UP = J("script", "ss63", "unit_upgrade_data.nut")
up = rd(UP)
up = sub1(up, '"Polish Swordsmen of Empire" : "Dismounted Armored Clergy"', '"Polish Swordsmen of Empire" : "Dismounted Polish Nobles"', "1a")
up = sub1(up, '"Polish Swordsmen of Empire mounted" : "Armored Clergy"', '"Polish Swordsmen of Empire mounted" : "Polish Nobles"', "1b")
up = sub1(up, '"Swordsmen of Empire Hv" : "dismounted Reiksguard"',
          '"Swordsmen of Empire Hv" : "Knights of origo"\n    "Knights of origo" : "dismounted Reiksguard"', "3")
wr(UP, up)
GU = J("_session_tools", "gen_unit_upgrades.py")
gu = rd(GU)
gu = sub1(gu, "    'Polish Swordsmen of Empire': 'Dismounted Armored Clergy',", "    'Polish Swordsmen of Empire': 'Dismounted Polish Nobles',   # 2026-11-14", "g1")
gu = sub1(gu, "    'Polish Swordsmen of Empire mounted': 'Armored Clergy',", "    'Polish Swordsmen of Empire mounted': 'Polish Nobles',   # 2026-11-14", "g2")
gu = sub1(gu, "    'Swordsmen of Empire Hv': 'dismounted Reiksguard',", "    'Swordsmen of Empire Hv': 'Knights of origo',   # 2026-11-14", "g3")
gu = sub1(gu, "    'Knights of origo': None,", "    'Knights of origo': 'dismounted Reiksguard',   # 2026-11-14", "g4")
wr(GU, gu)

# 4-5 bodyguard window top tiers (data + generator OVERRIDES)
BG = J("script", "ss63", "bodyguard_data.nut")
if os.path.exists(BG):   # bodyguard_data.nut deleted 2026-11-29 (bodyguard_lines.py): skip this step
    bg = rd(BG)
    bg = sub1(bg, '      ["Polish Knights", "Dismounted Polish Knights"],',
              '      ["Polish Knights", "Dismounted Polish Knights", "Heavy Hussars"],', "bg pol")
    bg = sub1(bg, '      ["Swordsmen of Empire Hv", "Swordsmen of Empire mounted Hv"],',
              '      ["Swordsmen of Empire Hv", "Swordsmen of Empire mounted Hv", "Reiksguard", "dismounted Reiksguard", "Kislev Grifon legio"],', "bg bur")
    wr(BG, bg)
GB = J("_session_tools", "gen_bodyguard_tree.py")
gb = rd(GB)
gb = sub1(gb, "OVERRIDES = {}                   # e.g. {'Thunderers': None}",
          "# 2026-11-14: the bg units were deleted; the regular versions go to tier 4 (user)\n"
          "OVERRIDES = {'Heavy Hussars': 4, 'Reiksguard': 4, 'dismounted Reiksguard': 4, 'Kislev Grifon legio': 4}", "gb")
wr(GB, gb)

# 6 boon categories: crossbows are not guns any more
BO = J("script", "ss63", "school_boon_data.nut")
bo = rd(BO)
bo = sub1(bo, '["Handgunners"] = { cats = ["gun", "basic"]', '["Handgunners"] = { cats = ["basic"]', "boon hg")
bo = sub1(bo, '["Handgunners Hv"] = { cats = ["gun"]', '["Handgunners Hv"] = { cats = []', "boon hghv")
wr(BO, bo)

# 7 generators that would undo today's work
GUARD = ('import sys as _sys\nif "--force-superseded" not in _sys.argv:\n'
         '    _sys.exit("SUPERSEDED 2026-11-14: this rebuilds its output from an older backup and would undo the school '
         'reworks (romanus/britonus/polonus/burgher_rework.py), the armour spread and the gun-unit moves. '
         'Pass --force-superseded only if you mean that.")\n')
for f in ("gen_school_migration.py", "gen_merc_pools.py"):
    p = J("_session_tools", f)
    s = rd(p)
    if "SUPERSEDED 2026-11-14" not in s:
        m = re.match(r'(?s)("""(?:.*?)"""\s*\n)', s)
        s = s[:m.end()] + GUARD + s[m.end():] if m else GUARD + s
    wr(p, s)
RR = J("_session_tools", "romanus_rework.py")
rr = rd(RR)
if "legion_tag_data is owned by polonus_rework" not in rr:
    rr = sub1(rr, "wr(TAGDATA, ", "if \"tags\" not in rd(TAGDATA, \"utf-8\"):  # legion_tag_data is owned by polonus_rework.py since 2026-11-14\n  wr(TAGDATA, ", "rr tag")
wr(RR, rr)
NOTE = ("\nNOTE 2026-11-14: armour levels were spread to +3 per upgrade AFTER this ran (all 4 tiers written; Polonus Nobles "
        "top tier 18). After any re-run, re-apply that with _session_tools/apply_armour_spread.py.")
for f in ("romanus_rework.py", "britonus_rework.py", "polonus_rework.py", "unit_models/install_crpfr_halberds.py"):
    p = J("_session_tools", *f.split("/"))
    s = writes[p][0] if p in writes else rd(p)
    if "NOTE 2026-11-14: armour levels" not in s:
        i = s.index('"""', 3)
        s = s[:i] + NOTE + s[i:]
    wr(p, s)
wr(J("_session_tools", "apply_armour_spread.py"), '''"""Re-apply the user's armour rule (2026-11-14): +3 armour level per upgrade, all 4 tiers written (M2EX universal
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
    m = re.search(r"(?m)^type\\s+%s[ \\t]*\\r?$" % re.escape(u), e)
    if not m:
        print("skip (absent):", u); continue
    n = re.compile(r"(?m)^type\\s").search(e, m.end())
    b = e[m.start():n.start() if n else len(e)]
    lv = re.search(r"(?m)^(armour_ug_levels\\s+)([^;\\r\\n]*)", b); md = re.search(r"(?m)^(armour_ug_models\\s+)([^;\\r\\n]*)", b)
    L = [int(x) for x in lv.group(2).split(",")]; M = [x.strip() for x in md.group(2).split(",")]
    NL = [L[0] + 3 * i for i in range(4)]
    if u in TOP: NL[3] = TOP[u]
    NM = (M + [M[-1]] * 4)[:4]
    b2 = b.replace(lv.group(0), lv.group(1) + ", ".join(map(str, NL)), 1).replace(md.group(0), md.group(1) + ", ".join(NM), 1)
    e = e[:m.start()] + b2 + e[m.start() + len(b):]
    print(u, L, "->", NL)
open(p, "w", encoding="latin-1", newline="").write(e)
''')

# 9 descriptions for renamed / re-armed units
TXT = J("data", "text", "export_units.txt")
u = rd(TXT, "utf-16")
D = {
 "Halberdmen_pap": ("Auxiliary spearmen of the Roman school: shield, helmet and a long spear. They hold the flanks of the legions and stop horsemen cold.", "Roman auxiliary spearmen."),
 "Halberdmen_stir": ("Spearmen of the Britonus support companies, from town militia to armoured sergeants. A wall of spears for the line to form behind.", "Britonus support spearmen."),
 "Greystokes_Cuirassers": ("Britonus knights fighting on foot in mail and plate, with sword and kite shield. Slow, stubborn and very hard to kill.", "Britonus dismounted knights with shields."),
 "Kislev_Grifon_legio": ("Brother knights of the Order, sworn to the Burgher towns and kept in their pay. Heavy lance cavalry that rides to break the line.", "Heavy lance cavalry of the Order."),
 "Knights_of_origo": ("The Order's brethren on foot: mail, plate and the mace. They grind down armoured men where swords would glance off.", "Armoured mace infantry of the Order."),
 "Handgunners_Hv": ("The towns' professional crossbowmen behind their pavises, armed with steel crossbows that punch through mail at long range.", "Professional pavise crossbowmen."),
 "Handgunners": ("Burghers keeping watch from the walls with the crossbow. Cheap, steady and good at thinning an assault.", "Town crossbow militia."),
 "Halberdmen": ("The City Guard: townsmen with spear and shield, drilled to hold the streets and gates against horse and foot.", "Town spear militia."),
 "Ostland_spearman": ("Professional halberdiers of the Burgher armies in good armour. The halberd hooks riders from the saddle and splits helmets.", "Armoured halberdiers."),
 "Swordsmen_of_Empire_mounted": ("Mounted crossbowmen of the towns: they ride in, shoot, and ride out before the enemy can close.", "Mounted crossbowmen."),
 "Swordsmen_of_Empire_mounted_Hv": ("Reiters: armoured horsemen with a brace of pistols, firing at close range before closing with the spear.", "Pistol cavalry."),
 "Arnor_Cannon": ("A great bronze basilisk served by the Burgher gunners. Its shot shatters walls and anything standing behind them.", "Heavy siege gun."),
 "Swordsmen_of_Empire_mounted_mid": ("The mounted levy of the Polish lands, riding light with the spear. Quick to raise, quick to scout, quick to scatter.", "Light spear cavalry levy."),
}
for key, (descr, short) in D.items():
    assert re.search(r"\{%s\}" % re.escape(key), u), ("no name key", key)
    for k, v in ((key + "_descr", descr), (key + "_descr_short", short)):
        if re.search(r"\{%s\}" % re.escape(k), u):
            u = re.sub(r"(\{%s\})[^\r\n]*" % re.escape(k), lambda m: m.group(1) + v, u, count=1)
        else:
            u = u.rstrip("\r\n") + "\n{" + k + "}" + v + "\n"
wr(TXT, u, "utf-16")

print("planned writes:")
for p in writes:
    print("  ", os.path.relpath(p, SS))
if DRY:
    sys.exit()
os.makedirs(BK, exist_ok=True)
for p, (s, enc) in writes.items():
    if os.path.exists(p):
        d = os.path.join(BK, os.path.relpath(p, SS))
        os.makedirs(os.path.dirname(d), exist_ok=True)
        if not os.path.exists(d):
            shutil.copy2(p, d)
    open(p, "w", encoding=enc, newline="").write(s)
print("applied; backup in", BK)
