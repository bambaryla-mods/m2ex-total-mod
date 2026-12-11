"""2026-12-04: units on MTW2_Spear-type skeletons (no *_brace* anims) flagged as pike /
phalanx / short_pike spam fatal anim asserts every soldier tick (battle lag) and play
a weapon swap + can't move in phalanx. Convert to spear-and-shield (Polish/Kievan fix).
Idempotent: only touches blocks still carrying the flags."""
import re, sys
P = 'data/export_descr_unit.txt'
b = open(P, 'rb').read().decode('latin-1')
blocks = re.split(r'(?=\ntype\s)', b)
NO_BRACE = {'mtw2_spear', 'mtw2_fast_spear'}
mdb = open('data/unit_models/battle_models.modeldb', encoding='latin-1').read()
def skel(model):
    m = re.search(r'\n\d+ ' + re.escape(model) + r' \r?\n', mdb)
    if not m: return None
    s = re.search(r'\n\d+ none \r?\n\d+ (\S+)', mdb[m.end():m.end() + 8000], re.I)
    return s.group(1).lower() if s else None
UNDEAD = {'Tomb Guard Halberdiers', 'Undead Grave Guard Halberdiers'}
changed = []
for i, blk in enumerate(blocks):
    t = re.match(r'\ntype\s+(.+)', blk)
    if not t: continue
    name = t.group(1).strip()
    if name in UNDEAD:
        nb = re.sub(r'(\nstat_pri_attr\s+)short_pike\b', r'\1spear, spear_bonus_4', blk, 1)
    elif name.endswith('Heavy Spears'):
        so = re.search(r'\nsoldier\s+([^,\s]+)', blk).group(1)
        if skel(so) not in NO_BRACE: continue
        nb = re.sub(r'(\nattributes\s+[^\n]*?)\bpike, start_phalanxing, ', r'\1', blk, 1)
        nb = re.sub(r'(\nstat_pri_attr\s+spear), long_pike\b', r'\1, spear_bonus_8', nb, 1)
        nb = re.sub(r'\nformation\s+[^\n]*phalanx[^\n]*', '\nformation        1.2, 1.2, 2.4, 2.4, 5, square, shield_wall', nb, 1)
    else:
        continue
    if nb != blk:
        blocks[i] = nb; changed.append(name)
    a = re.search(r'\nattributes\s+(.*)', blocks[i]).group(1)
    pa = re.search(r'\nstat_pri_attr\s+(.*)', blocks[i]).group(1)
    fm = re.search(r'\nformation\s+(.*)', blocks[i]).group(1)
    assert not re.search(r'\b(pike|start_phalanxing)\b', a) and 'pike' not in pa and 'phalanx' not in fm, (name, a, pa, fm)
open(P, 'wb').write(''.join(blocks).encode('latin-1'))
print(len(changed), 'changed:', ', '.join(changed))
