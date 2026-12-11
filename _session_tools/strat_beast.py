"""Campaign-map characters for the Forest Hordes / rebels: Forest Hordes (kievan_rus) general+heir -> BOTET `bestigor` strat model, captain -> BOTET `gor`; rebel generals lose the `ent` / `orcsmm_general` entries (they showed ork models) and use saxon_general.
usage: python strat_beast.py [--apply]   (idempotent; no snapshot restore needed: re-run is a no-op)"""
import re, sys, os, shutil
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
SS, BO = B + r'\SS6.3\data', B + r'\BOTETv3\data'
def rd(p): return open(p, 'rb').read().decode('latin-1')
ms = rd(SS + r'\descr_model_strat.txt'); ch = rd(SS + r'\descr_character.txt')
NL = '\r\n' if '\r\n' in ms else '\n'
copies = []
for n in ('bestigor', 'gor'):
    for f in (r'\models_strat\%s.cas' % n, r'\models_strat\textures\%s.tga' % n, r'\models_strat\textures\%s.tga.dds' % n):
        if os.path.exists(BO + f) and not os.path.exists(SS + f): copies.append((BO + f, SS + f))
new = ''
if not re.search(r'(?m)^type\s+bestigor\s*$', ms):
    new += NL.join(['type\t\t\t\tbestigor', 'skeleton\t\t\tstrat_named_with_army_orc_0.6_jog', 'scale\t\t\t\t0.6', 'indiv_range\t\t\t40', 'texture\t\t\t\tkievan_rus, models_strat/textures/bestigor.tga',
                    'texture\t\t\t\tslave, models_strat/textures/bestigor.tga', 'model_flexi_m\t\t\tmodels_strat/bestigor.cas, max', 'shadow_model_flexi\t\tmodels_strat/shadow_sword.CAS, max', '', ''])
if not re.search(r'(?m)^type\s+gor\s*$', ms):
    new += NL.join(['type\t\t\t\tgor', 'skeleton\t\t\tstrat_named_with_army', 'scale\t\t\t\t0.7', 'indiv_range\t\t\t40', 'texture\t\t\t\tkievan_rus, models_strat/textures/gor.tga',
                    'texture\t\t\t\tslave, models_strat/textures/gor.tga', 'model_flexi_m\t\t\tmodels_strat/gor.cas, max', 'shadow_model_flexi\t\tmodels_strat/shadow_sword.CAS, max', '', ''])
if new: ms = ms.rstrip() + NL + NL + new
# descr_character
def block(t, f, k):          # k-th block of faction f
    ms_ = list(re.finditer(r'(?ms)^faction\s+' + f + r'\s*\r?\n.*?(?=^faction\s|\Z)', t)); return ms_[k]
c2 = ch
b = block(c2, 'kievan_rus', 0); nb = b.group(0).replace('aztec_general', 'bestigor'); c2 = c2[:b.start()] + nb + c2[b.end():]
b = block(c2, 'kievan_rus', 1); nb = b.group(0).replace('crusader_captain', 'gor'); c2 = c2[:b.start()] + nb + c2[b.end():]
b = block(c2, 'slave', 0); nb = re.sub(r'strat_model(\s+)(ent|orcsmm_general)\b', r'strat_model\1saxon_general', b.group(0)); c2 = c2[:b.start()] + nb + c2[b.end():]
print('copies', len(copies), '| model_strat blocks added:', new.count('type\t'), '| descr_character changed:', c2 != ch)
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit(0)
for s, d in copies: os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy(s, d)
open(SS + r'\descr_model_strat.txt', 'wb').write(ms.encode('latin-1')); open(SS + r'\descr_character.txt', 'wb').write(c2.encode('latin-1')); print('APPLIED')
