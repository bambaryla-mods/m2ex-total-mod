import re, os, collections
SS = 'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/SS6.3/data'
cur = open(SS + '/unit_models/battle_models.modeldb', 'rb').read().decode('latin-1')
old = open('snap_hell/mdb', 'rb').read().decode('latin-1')
new = cur[len(old.rstrip()):] if cur.startswith(old.rstrip()[:200]) else cur
packs = set(l.strip().lower().replace(chr(92), '/') for l in open(SS + '/unit_models/pack_contents.txt', encoding='latin-1'))
miss = collections.Counter(); tot = 0
for m in re.finditer(r'(?m)^\d+ (\S+\.(?:texture|mesh|spr))', new):
    p = m.group(1); tot += 1
    if not (os.path.exists(SS + '/' + p) or ('data/' + p.lower()) in packs): miss[p] += 1
print('paths', tot, 'missing', len(miss)); print(list(miss)[:15])
# faction groups in appended blocks: which model names lack a daemon group?
blocks = re.split(r'(?m)^(?=\d+ [A-Za-z_0-9]+ ?\r?$)', new)
print(len(blocks))
