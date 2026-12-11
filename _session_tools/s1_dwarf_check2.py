import sys, re, os, json, collections
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F)
from edu import *
j = json.load(open(F + r'\dwarf_models.json'))
dt, du = load_units('Divide_and_Conquer')
D = {n: b for n, s, e, b in du}
st, su = load_units('SS6.3')
S = {n: b for n, s, e, b in su}
def own(b):
    return [x.strip() for x in (field(b, 'ownership') or '').split(',')]
def proj(mod):
    t = open(BASE + '\\' + mod + r'\data\unit_models\descr_projectile.txt', 'rb').read().decode('cp1252') if os.path.exists(BASE + '\\' + mod + r'\data\unit_models\descr_projectile.txt') else open(BASE + '\\' + mod + r'\data\descr_projectile.txt', 'rb').read().decode('cp1252')
    return set(x.lower() for x in re.findall(r'(?m)^projectile\s+(\S+)', t))
try:
    ps, pd = proj('SS6.3'), proj('Divide_and_Conquer')
except Exception as e:
    print('proj err', e); ps = pd = set()
enums = open(BASE + r'\SS6.3\data\export_descr_unit_enums.txt', 'rb').read().decode('cp1252').lower()
units = [u for u in j['units'] if u not in ('Iron Guard', 'Dragonslayers')]
miss_proj = collections.Counter(); attrs = collections.Counter(); offs = collections.Counter(); voices = collections.Counter(); banners = collections.Counter(); accents = collections.Counter()
for u in units:
    b = D[u]
    pri = [x.strip() for x in field(b, 'stat_pri').split(',')]
    if pri[5] == 'missile':
        pm = pri[2].lower()
        if pm not in ps:
            miss_proj[pm] += 1
    for a in (field(b, 'attributes') or '').split(','):
        a = a.strip()
        if a and a.lower() not in enums:
            attrs[a] += 1
    voices[field(b, 'voice_type')] += 1
    banners[(field(b, 'banner faction'), field(b, 'banner holy'))] += 1
    accents[field(b, 'accent')] += 1
    mt = field(b, 'mount')
print('units to port:', len(units))
print('D&C projectiles missing in SS6.3:', dict(miss_proj), '(SS6.3 has %d projectiles, D&C %d)' % (len(ps), len(pd)))
print('attributes not in SS6.3 enums:', dict(attrs))
print('voices:', dict(voices)); print('accents:', dict(accents)); print('banners:', dict(banners))
# voice/accent/banner known in SS6.3 EDU?
sv = collections.Counter(field(b, 'voice_type') for b in S.values()); sa = collections.Counter(field(b, 'accent') for b in S.values())
print('SS6.3 accents:', dict(sa))
print('SS6.3 dwarf attr example:', field(S['Dwarven Warriors'], 'attributes'), '|', field(S['Axemen of Erebor'], 'attributes'))
print('D&C dwarf attr example:', field(D['Khazad-dum Guardians'], 'attributes'))
print('mounts in units:', [(u, field(D[u], 'mount')) for u in units if field(D[u], 'mount')])
