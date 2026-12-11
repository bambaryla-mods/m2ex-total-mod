"""Install the two experimental commonwealth units into SS6.3.
usage: python install.py <SS6.3/data> <stage_dir> [--dry]"""
import sys, os, re, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modeldb import parse, emit

DATA, STAGE = sys.argv[1], sys.argv[2]
DRY = "--dry" in sys.argv
BK = os.path.join(DATA, "_backup_units_2026-11-09")
CUSTOM_REL = "unit_models/_Units/ss63_custom"
CUSTOM = os.path.join(DATA, CUSTOM_REL)
P = lambda *a: os.path.join(DATA, *a)

MODELDB = P("unit_models", "battle_models.modeldb")
EDU = P("export_descr_unit.txt")
EDB = P("export_descr_buildings.txt")
TXT = P("text", "export_units.txt")


def rd(p, enc="latin-1"):
    return open(p, encoding=enc, newline="").read()


def wr(p, s, enc="latin-1"):
    if not DRY:
        open(p, "w", encoding=enc, newline="").write(s)


# ---------- backups ----------
if not DRY:
    os.makedirs(BK, exist_ok=True)
    for f in (MODELDB, EDU, EDB, TXT):
        dst = os.path.join(BK, os.path.basename(f))
        if not os.path.exists(dst):
            shutil.copy2(f, dst)

# ---------- files ----------
if not DRY:
    os.makedirs(CUSTOM, exist_ok=True)
    for f in os.listdir(STAGE):
        if f.endswith((".mesh", ".texture")):
            shutil.copy2(os.path.join(STAGE, f), os.path.join(CUSTOM, f))

# ---------- modeldb ----------
t = rd(MODELDB)
count, (c0, c1), E = parse(t)
D = {e['name']: e for e in E}
assert "pl_men_at_arms_sword" not in D and "gondor_infantry_arquebus" not in D, "already installed"
new = []
for src, dst, mesh in (("pl_armats", "pl_men_at_arms_sword", "men_at_arms_sword"),
                       ("pl_armats_ug1", "pl_men_at_arms_sword_ug1", "men_at_arms_sword_ug1")):
    e = {k: v for k, v in D[src].items() if k != 'span'}
    e['name'] = dst
    e['lods'] = [(f"{CUSTOM_REL}/{mesh}_lod{i}.mesh", d) for i, (_, d) in enumerate(e['lods'])]
    e['mounts'] = [{'type': 'Horse', 'pskel': 'MTW2_HR_Sword', 'sskel': '',
                    'pri': ['MTW2_Sword_Primary', 'fs_test_shield'], 'sec': []}]
    new.append(e)
g = D["gondor_infantry"]
sprite = g['tex'][0][3]
facs = ("commonwealth", "merc", "slave")
new.append({
    'name': "gondor_infantry_arquebus", 'flag': g['flag'],
    'lods': [(f"{CUSTOM_REL}/gondor_arquebusier_lod0.mesh", g['lods'][0][1])],
    'tex': [(f, f"{CUSTOM_REL}/gondor_arq_body_diff.texture", f"{CUSTOM_REL}/gondor_arq_body_norm.texture", sprite) for f in facs],
    'att': [(f, f"{CUSTOM_REL}/gondor_arq_att_diff.texture", f"{CUSTOM_REL}/gondor_arq_att_norm.texture", 0) for f in facs],
    'mounts': [{'type': 'None', 'pskel': 'MTW2_Musket', 'sskel': 'MTW2_Swordsman',
                'pri': ['MTW2_Musket_Primary'], 'sec': ['MTW2_Sword_Primary', 'fs_test_shield']}],
    'torch': g['torch'],
})
body = t[:c0] + str(count + len(new)) + t[c1:]
if not body.endswith("\r\n"):
    body += " \r\n"
body += "".join(emit(e) for e in new)
# verify
c2, _, E2 = parse(body)
assert c2 == count + len(new) and len(E2) + 1 == c2, (c2, len(E2))
assert [e['name'] for e in E2[-3:]] == [e['name'] for e in new]
print("modeldb:", count, "->", c2, "entries parsed", len(E2) + 1)
wr(MODELDB, body)

# ---------- EDU ----------
edu = rd(EDU)
assert "Commonwealth_Men_at_Arms" not in edu
nl = "\r\n" if "\r\n" in edu else "\n"
UNIT1 = """type             Commonwealth Men at Arms
dictionary       Commonwealth_Men_at_Arms
category         cavalry
class            heavy
voice_type       Heavy
banner faction   main_cavalry
banner holy      crusade_cavalry
soldier          pl_men_at_arms_sword, 44, 0, 1
officer          northern_captain_early_flag
officer          polish_general
officer          northern_captain_early_flag
mount            ciezka jazda horse
mount_effect     elephant -4, camel -4
attributes       sea_faring, hide_forest, hardy, can_withdraw, knight, free_upkeep_unit, mercenary_unit, legionary_name
move_speed_mod         0.95
formation        1.5, 4.4, 2, 6, 2, square, wedge
stat_health      1, 3
stat_pri         12, 21, no, 0, 0, melee, melee_blade, piercing, sword, 30, 1
stat_pri_attr    no
stat_sec         0, 0, no, 0, 0, no, melee_simple, blunt, none, 25, 1
stat_sec_attr    no
stat_pri_armour  23, 14, 55, metal
stat_sec_armour  0, 0, flesh
stat_heat        8
stat_ground      -1, -2, -3, 0
stat_mental      29, disciplined, highly_trained
stat_charge_dist 45
stat_fire_delay  0
stat_food        60, 300
stat_cost        4, 6000, 600, 120, 95, 1110, 4, 180
armour_ug_levels 2, 4, 6
armour_ug_models pl_men_at_arms_sword, pl_men_at_arms_sword_ug1, pl_men_at_arms_sword_ug1
ownership        commonwealth
recruit_priority_offset    35
"""
UNIT2 = """type             Gondor Arquebusiers
dictionary       Gondor_Arquebusiers
category         infantry
class            missile
voice_type       Heavy
banner faction   main_missile
banner holy      crusade
soldier          gondor_infantry_arquebus, 60, 0, 2
officer          northern_captain_early_flag
officer          Sergeant_Republican_Guard
mount_effect     elephant -4
attributes       sea_faring, hide_forest, can_withdraw, cannot_skirmish, gunmen, gunpowder_unit, hardy, mercenary_unit, legionary_name
formation        1.2, 1.5, 2.4, 3, 2, square
stat_health      1, 2
stat_pri         7, 0, musket_bullet, 100, 6, missile, missile_gunpowder, piercing, none, musket_shot_set, 0, 1
stat_pri_attr    ap
stat_sec         12, 1, no, 0, 0, melee, melee_blade, piercing, sword, 30, 1
stat_sec_attr    no
stat_pri_armour  9, 11, 9, metal
stat_sec_armour  0, 0, flesh
stat_heat        7
stat_ground      -1, -2, 0, -3
stat_mental      13, normal, trained
stat_charge_dist 40
stat_fire_delay  0
stat_food        60, 300
stat_cost        1, 400, 300, 90, 75, 1000, 4, 200
armour_ug_levels 0, 3, 4
armour_ug_models gondor_infantry_arquebus, gondor_infantry_arquebus, gondor_infantry_arquebus
ownership        commonwealth
recruit_priority_offset   30
"""
add = (UNIT1 + "\n\n" + UNIT2).replace("\n", nl)
edu2 = edu.rstrip("\r\n") + nl + nl + nl + add + nl + nl
wr(EDU, edu2)
print("EDU: +2 units, total type lines", len(re.findall(r'^type\s', edu2, re.M)))

# ---------- EDB ----------
edb = rd(EDB)
assert '"Commonwealth Men at Arms"' not in edb
lines = edb.split("\n"); out = []; added = {"Commonwealth Men at Arms": 0, "Gondor Arquebusiers": 0}
for ln in lines:
    out.append(ln)
    m = re.match(r'(\s*recruit_pool\s+)"(Ciezka Jazda Zawodowa|Handgunners)"(.*)$', ln)
    if m and "commonwealth" in m.group(3):
        newname = "Commonwealth Men at Arms" if m.group(2).startswith("Ciezka") else "Gondor Arquebusiers"
        out.append(f'{m.group(1)}"{newname}"{m.group(3)}')
        added[newname] += 1
print("EDB recruit lines added:", added)
assert all(added.values())
wr(EDB, "\n".join(out))

# ---------- text ----------
u = rd(TXT, "utf-16")
assert "{Commonwealth_Men_at_Arms}" not in u
u2 = u.rstrip("\n") + "\n" + "\n".join([
    "{Commonwealth_Men_at_Arms}Men-at-Arms",
    "{Commonwealth_Men_at_Arms_descr}The professional heavy horse of the Commonwealth, fielded without lances. They ride straight into the press with the sword, trading the shock of the couched lance for staying power in the melee.",
    "{Commonwealth_Men_at_Arms_descr_short}Heavy cavalry fighting with the sword alone.",
    "{Gondor_Arquebusiers}Gondor Arquebusiers",
    "{Gondor_Arquebusiers_descr}Men of Gondor serving the Commonwealth, issued arquebuses from the Empire's armouries. They keep their shields and swords for when the enemy closes in.",
    "{Gondor_Arquebusiers_descr_short}Shield-bearing infantry armed with arquebuses, with swords as a sidearm.",
]) + "\n"
wr(TXT, u2, "utf-16")
print("text: +6 lines")

# ---------- ui ----------
for src, dst in ((("ui/units/commonwealth", "#Ciezka_Jazda_Zawodowa.tga"), "#Commonwealth_Men_at_Arms.tga"),
                 (("ui/unit_info/commonwealth", "Ciezka_Jazda_Zawodowa_info.tga"), "Commonwealth_Men_at_Arms_info.tga"),
                 (("ui/units/commonwealth", "#gondor_infantry.tga"), "#Gondor_Arquebusiers.tga"),
                 (("ui/unit_info/commonwealth", "Gondor_Infantry_info.tga"), "Gondor_Arquebusiers_info.tga")):
    s = P(*src); d = os.path.join(os.path.dirname(s), dst)
    assert os.path.exists(s), s
    if not DRY:
        shutil.copy2(s, d)
    print("ui:", dst)
print("DRY RUN" if DRY else "installed")
