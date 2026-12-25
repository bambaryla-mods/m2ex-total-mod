"""2026-12-11: second brace-assert sweep. Units on skeletons without *_brace* anims
(MTW2_Spear, MTW2_Swordsman, MTW2_Goblin_Spear) that carry the phalanx formation / pike
flags spam fatal 'anim not valid: intermediate_brace' asserts in battle (log 17:34 battle,
ord_dawnguard_spear in the army). Same fix as fix_brace_units.py: drop pike +
start_phalanxing + long_pike, spear units get shield_wall (+ spear_bonus_8 if none),
swordsman-skeleton units just lose phalanx. Idempotent. Backup: data/_backup_brace_2026-12-11"""
import re
P = 'data/export_descr_unit.txt'
b = open(P, 'rb').read().decode('latin-1')
blocks = re.split(r'(?=\ntype\s)', b)
SPEAR = {'ord_dawnguard_spear', 'ord_oathkeepers_spear', 'ord_hunters_spear',
         'rivendell spearmen', 'Longbeard Phalanx'}
SWORD = {'Barding Hird', 'me_helevorn_pikemen'}
changed = []
for i, blk in enumerate(blocks):
    t = re.match(r'\ntype\s+(.+)', blk)
    if not t or t.group(1).strip() not in SPEAR | SWORD: continue
    name = t.group(1).strip()
    nb = re.sub(r'(\nattributes[^\n;]*?),\s*(pike|start_phalanxing)\b', r'\1', blk)
    nb = re.sub(r'(\nattributes[^\n;]*?),\s*(pike|start_phalanxing)\b', r'\1', nb)
    def pri(m):
        parts = [p.strip() for p in m.group(2).split(',') if p.strip() != 'long_pike']
        if name in SPEAR and 'spear' in parts and not any(p.startswith('spear_bonus') for p in parts):
            parts.append('spear_bonus_8')
        return m.group(1) + ', '.join(parts)
    nb = re.sub(r'(\nstat_pri_attr\s+)([^\n;\r]*?)(?=\s*(?:;|\r?\n))', pri, nb, 1)
    nb = re.sub(r'(\nformation\s+[^\n;]*?),\s*phalanx\b',
                r'\1, shield_wall' if name in SPEAR else r'\1', nb, 1)
    if nb != blk:
        blocks[i] = nb; changed.append(name)
    g = lambda k: re.search(r'\n' + k + r'\s+([^\n;]*)', blocks[i]).group(1)
    assert not re.search(r'\b(pike|start_phalanxing)\b', g('attributes')), name
    assert 'pike' not in g('stat_pri_attr') and 'phalanx' not in g('formation'), name
open(P, 'wb').write(''.join(blocks).encode('latin-1'))
print(len(changed), 'changed:', ', '.join(changed))
