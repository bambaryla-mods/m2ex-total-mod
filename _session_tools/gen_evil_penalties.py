"""F5: no penalty for executing prisoners of / exterminating towns after fighting the evil factions (hell, undead, forest=beastmen).
Adds `and not GeneralFoughtFaction <f>` to the penalty triggers. Idempotent. Backup: data/_backup_evil_penalties_2026-11-11/"""
import re, os
P = os.path.join(os.path.dirname(__file__), '..', 'data', 'export_descr_character_traits.txt')
TRIGGERS = ['Loyalty_Check_Prisoners1', 'Loyalty_Check_Prisoners2', 'extermination_own_2', 'extermination_foriegn_2', 'extermination4']
FACTIONS = ['undead', 'hell', 'forest']
b = open(P, 'rb').read().decode('latin-1')
for t in TRIGGERS:
    m = re.search(r'(Trigger %s\r\n.*?Condition[^\r]*\r\n(?:[ \t]+and[^\r]*\r\n)*)' % re.escape(t), b, re.S)
    assert m, t
    blk = m.group(1)
    if 'GeneralFoughtFaction' in blk:
        continue
    add = ''.join('       and not GeneralFoughtFaction %s\r\n' % f for f in FACTIONS)
    b = b.replace(blk, blk + add, 1)
open(P, 'wb').write(b.encode('latin-1'))
print('ok')
