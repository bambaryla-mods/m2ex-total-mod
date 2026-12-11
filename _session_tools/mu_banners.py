"""Ork Mutates (slot kwarezm) battle banner set + strat-map flag from BOTET Orcs & Goblins (slot turks).
 1. banners\\textures\\faction_banner_kwarezm(.texture/_trans), royal_banner_kwarezm.texture <- BOTET turks (identical file sizes)
 2. ui\\captain banners\\captain_card/portrait_kwarezm (+_rebel, dead\\) <- BOTET captain_*_turks
 3. strat flag: models_strat\\symbol_orcmu.cas = BOTET symbol_turks.cas with the texture path 'turks' -> 'orcmu' (same length),
    textures\\#banner_symbol_orcmu.tga(.dds) <- BOTET #banner_symbol_turks.tga.dds ; kwarezm `symbol` in descr_sm_factions -> models_strat/symbol_orcmu.cas
usage: python mu_banners.py [--apply] [--restore]   (backup: snap_mu_banners)"""
import os, re, shutil, sys
from PIL import Image
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
SS, BO = B + r'\SS6.3\data', B + r'\BOTETv3\data'
SNAP = F2 + r'\snap_mu_banners'
SM = SS + r'\descr_sm_factions.txt'
NEW = [SS + r'\models_strat\symbol_orcmu.cas', SS + r'\models_strat\textures\#banner_symbol_orcmu.tga', SS + r'\models_strat\textures\#banner_symbol_orcmu.tga.dds']
APPLY = '--apply' in sys.argv
if '--restore' in sys.argv:
    for r, _, fs in os.walk(SNAP):
        for f in fs:
            p = os.path.join(r, f); shutil.copy(p, SS + '\\' + os.path.relpath(p, SNAP))
    for p in NEW:
        if os.path.exists(p): os.remove(p)
    print('restored'); sys.exit()

COPIES = [(r'\banners\textures\faction_banner_turks.texture', r'\banners\textures\faction_banner_kwarezm.texture'),
          (r'\banners\textures\faction_banner_turks_trans.texture', r'\banners\textures\faction_banner_kwarezm_trans.texture'),
          (r'\banners\textures\royal_banner_turks.texture', r'\banners\textures\royal_banner_kwarezm.texture'),
          (r'\ui\captain banners\captain_card_turks.tga', r'\ui\captain banners\captain_card_kwarezm.tga'),
          (r'\ui\captain banners\captain_card_turks_rebel.tga', r'\ui\captain banners\captain_card_kwarezm_rebel.tga'),
          (r'\ui\captain banners\captain_card_turks.tga', r'\ui\captain banners\dead\captain_card_kwarezm.tga'),
          (r'\ui\captain banners\captain_portrait_turks.tga', r'\ui\captain banners\captain_portrait_kwarezm.tga'),
          (r'\ui\captain banners\captain_portrait_turks_rebel.tga', r'\ui\captain banners\captain_portrait_kwarezm_rebel.tga')]
problems = []
for s, d in COPIES:
    sp, dp = BO + s, SS + d
    if not os.path.exists(sp): problems.append('missing source ' + s); continue
    if not os.path.exists(dp): problems.append('missing target ' + d); continue
    note = ''
    if s.endswith('.tga'):
        a, b = Image.open(sp).size, Image.open(dp).size
        note = ' size %s -> %s' % (a, b)
        if a != b and (abs(a[0] - b[0]) > 1 or a[1] != b[1]): problems.append('size differs %s %s vs %s' % (s, a, b))
    print('copy %-58s -> %s (%d -> %d bytes)%s' % (s[1:], d[1:], os.path.getsize(sp), os.path.getsize(dp), note))
cas = open(BO + r'\models_strat\symbol_turks.cas', 'rb').read()
old, new = b'textures\\#banner_symbol_turks.tga', b'textures\\#banner_symbol_orcmu.tga'
if cas.count(old) != 1: problems.append('texture path not found exactly once in symbol_turks.cas (count %d)' % cas.count(old))
dds_src = BO + r'\models_strat\textures\#banner_symbol_turks.tga.dds'
if not os.path.exists(dds_src): problems.append('missing flag texture')
sm = open(SM, 'rb').read().decode('latin-1')
m = re.search(r'(?ms)^(faction\s+kwarezm\b.*?^symbol\s+)(\S+)', sm)
print('kwarezm symbol now:', m.group(2), '-> models_strat/symbol_orcmu.cas')
for p in problems: print('PROBLEM:', p)
if problems: sys.exit(1)
if not APPLY:
    print('[DRY RUN]'); sys.exit()

for s, d in COPIES:
    bk = SNAP + d
    if not os.path.exists(bk): os.makedirs(os.path.dirname(bk), exist_ok=True); shutil.copy(SS + d, bk)
if not os.path.exists(SNAP + r'\descr_sm_factions.txt'): os.makedirs(SNAP, exist_ok=True); shutil.copy(SM, SNAP + r'\descr_sm_factions.txt')
for s, d in COPIES: shutil.copy(BO + s, SS + d)
open(NEW[0], 'wb').write(cas.replace(old, new))
open(NEW[1], 'wb').close()          # SS6.3 convention: empty .tga next to the real .tga.dds
shutil.copy(dds_src, NEW[2])
open(SM, 'wb').write((sm[:m.start(2)] + 'models_strat/symbol_orcmu.cas' + sm[m.end(2):]).encode('latin-1'))
print('APPLIED: %d files copied, flag model + texture added, kwarezm symbol -> symbol_orcmu.cas' % len(COPIES))
