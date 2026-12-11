"""Dol Amroth (slot aragon) strat-map flag (the banner over settlements/armies): D&C's symbol_denmark.cas under a new name + its own texture.
 - models_strat\\symbol_dolamroth.cas = D&C symbol_denmark.cas with the texture path 'denmark' -> 'dolamro' (same length, so the model structure is unchanged)
 - models_strat\\textures\\#banner_symbol_dolamro.tga + .tga.dds = D&C #banner_symbol_denmark.tga + .dds
 - descr_sm_factions.txt: aragon symbol -> models_strat/symbol_dolamroth.cas   (was symbol_carthage_rebel.cas)
usage: python da_flag.py [--apply] [--restore]   (backup: snap_da_flag)"""
import os, re, shutil, sys
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
SS, DC = B + r'\SS6.3\data', B + r'\Divide_and_Conquer\data'
SNAP = F2 + r'\snap_da_flag'
NEW = [SS + r'\models_strat\symbol_dolamroth.cas', SS + r'\models_strat\textures\#banner_symbol_dolamro.tga', SS + r'\models_strat\textures\#banner_symbol_dolamro.tga.dds']
SM = SS + r'\descr_sm_factions.txt'
if '--restore' in sys.argv:
    shutil.copy(SNAP + r'\descr_sm_factions.txt', SM)
    for p in NEW:
        if os.path.exists(p): os.remove(p)
    print('restored'); sys.exit()
cas = open(DC + r'\models_strat\symbol_denmark.cas', 'rb').read()
old, new = b'textures\\#banner_symbol_denmark.tga', b'textures\\#banner_symbol_dolamro.tga'
assert len(old) == len(new) and cas.count(old) == 1, 'texture path not found exactly once in the model'
cas2 = cas.replace(old, new)
print('model %d bytes, texture path patched (%d -> %d chars, same length)' % (len(cas2), len(old), len(new)))
sm = open(SM, 'rb').read().decode('latin-1')
m = re.search(r'(?ms)^(faction\s+aragon\b.*?^symbol\s+)(\S+)', sm)
print('aragon symbol now:', m.group(2))
if '--apply' not in sys.argv:
    print('[DRY RUN]'); sys.exit()
os.makedirs(SNAP, exist_ok=True)
if not os.path.exists(SNAP + r'\descr_sm_factions.txt'): shutil.copy(SM, SNAP + r'\descr_sm_factions.txt')
open(NEW[0], 'wb').write(cas2)
shutil.copy(DC + r'\models_strat\textures\#banner_symbol_denmark.tga', NEW[1])
shutil.copy(DC + r'\models_strat\textures\#banner_symbol_denmark.tga.dds', NEW[2])
sm2 = sm[:m.start(2)] + 'models_strat/symbol_dolamroth.cas' + sm[m.end(2):]
open(SM, 'wb').write(sm2.encode('latin-1'))
print('APPLIED: aragon symbol -> models_strat/symbol_dolamroth.cas')
