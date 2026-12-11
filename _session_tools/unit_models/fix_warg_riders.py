"""2026-12-06: warg riders standing on their wargs = rider model uses an infantry skeleton
(or has only a 'none' mount entry). Give each a horse-rider skeleton. Idempotent."""
import shutil, os, modeldb

P = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\unit_models\battle_models.modeldb'
HR_MACE = ('MTW2_HR_Mace', ['MTW2_Mace_Primary', 'fs_test_shield'])
HR_SPEAR = ('MTW2_HR_Spear', ['MTW2_HR_spear_Primary', 'fs_test_shield'])
HR_SWORD = ('MTW2_HR_Sword', ['MTW2_Sword_Primary', 'fs_test_shield'])
GOB_HR = ('EUR_Goblin_HR_Sword', ['MTW2_Goblin_Mace_Primary', 'fs_test_shield'])  # as Crag Warg Riders
FIX = {
    'me_heavy_uruk_warg': HR_MACE,      # Yrch Warg Riders
    'me_heavy_uruk_warg1': HR_MACE,
    'me_goblin_riders_upg': HR_SPEAR,   # Goblin Warg Riders upgrade (base model already HR_Spear)
    'me_mordor_uruks_wargs': HR_SWORD,  # Black Uruk Warg-Riders upgrade
    'me_moria_warg_upg0': GOB_HR,       # Goblin Deep Pit Warg-Riders
    'me_moria_warg_upg1': GOB_HR,
    'me_moria_warg_upg2': GOB_HR,
    'me_orc_avenger_warg': HR_MACE,     # Warg Avengers
}

raw = open(P, 'rb').read()
t = raw.decode('latin-1')
count, cs, E = modeldb.parse(t)
bak = P + '.bak_wargfix_2026-12-06'
if not os.path.exists(bak):
    shutil.copy2(P, bak)
done = set()
for e in reversed(E):  # replace from the end so earlier spans stay valid
    n = e['name'].lower()
    if n not in FIX:
        continue
    sk, pri = FIX[n]
    e['mounts'] = [{'type': 'horse', 'pskel': sk, 'sskel': '', 'pri': list(pri), 'sec': []}]
    s, en = e['span']
    new = modeldb.emit(e)
    t = t[:s] + new.rstrip(' \r\n') + t[en:]  # span ends at the last token
    done.add(n)
missing = set(FIX) - done
assert not missing, missing
c2, _, E2 = modeldb.parse(t)
assert c2 == count and len(E2) == len(E)
open(P, 'wb').write(t.encode('latin-1'))
print('fixed', sorted(done))
