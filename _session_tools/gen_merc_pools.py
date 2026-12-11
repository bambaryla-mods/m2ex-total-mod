"""Rebuild descr_mercenaries.txt as ONE POOL PER PROVINCE (2026-11-11, user-approved plan) and add ethnic mercenaries.

 1. Every old pool is split into one pool per province ("<old>__<Province>"), each a copy of the old pool, with stock scaled
    down by the number of provinces that shared the old pool (max/initial/replenish divided by n, max >= 1) so map-wide
    availability stays about the same.
 2. European units' mercenary hire cost = their current EDU recruit price (the rescale left the old hire costs behind).
 3. Ethnic mercenaries (`religions { polish }` = Commonwealth only): in every province tagged lore_dunedain / lore_dwarven /
    lore_elven / lore_northmen (descr_regions.txt) the matching mixed-unit family is added. Units that the Auxilia buildings
    gate by an escalation event are written as SWITCHED-OFF placeholders (max 1, initial 0, replenish 0 - 0); the script
    module ss63.merc_pools switches them on when the event counter fires. Units with no gate are on from the start.
    The three ethnic gun companies (Burgher school units) are ungated.
 4. Writes script/ss63/merc_pool_data.nut (the placeholders the script manages).

Usage: python -I gen_merc_pools.py [--apply]     (backup: data/_backup_mercpools_2026-11-11/, reads the ORIGINAL from there)
"""
import sys as _sys
if "--force-superseded" not in _sys.argv:
    _sys.exit("SUPERSEDED 2026-11-14: this rebuilds its output from an older backup and would undo the school reworks (romanus/britonus/polonus/burgher_rework.py), the armour spread and the gun-unit moves. Pass --force-superseded only if you mean that.")
import os, re, shutil, sys, collections

sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(HERE)
DATA = os.path.join(MOD, 'data')
MER = os.path.join(DATA, 'world', 'maps', 'campaign', 'imperial_campaign', 'descr_mercenaries.txt')
REG = os.path.join(DATA, 'world', 'maps', 'base', 'descr_regions.txt')
EDU = os.path.join(DATA, 'export_descr_unit.txt')
BAK = os.path.join(DATA, '_backup_mercpools_2026-11-11')
OUTNUT = os.path.join(MOD, 'script', 'ss63', 'merc_pool_data.nut')

# family -> [(unit, gate)] ; gate = None (from the start) or an event counter name (same as the Auxilia building lines)
FAMILIES = {
    'lore_dunedain': [('Dunedain Foot Soldiers A', None), ('Dunedain Foot Archers', None), ('Dunedain Foot Soldiers B', None),
                      ('Dunedain Heavy Infantry A', 'ESC_ANGMAR'), ('Dunedain Heavy Infantry B', 'ESC_ANGMAR'), ('Dunedain Heavy Archers', 'ESC_ANGMAR'),
                      ('Dunedain Heavy Cavalry A', 'ESC_LEVIES'), ('Dunedain Heavy Cavalry B', 'ESC_DOMINION'),
                      ('Dunedain Arquebusier Company', None)],
    'lore_dwarven': [('Dwarven Militia Mix', None), ('Dwarven Spear Militia Mix', None),
                     ('Dwarven Archers Mix', 'ESC_ANGMAR'), ('Dwarven Crossbowmen Mix', 'ESC_ANGMAR'), ('Dwarven Line Infantry Mix', 'ESC_ANGMAR'),
                     ('Dwarven Shieldwall Mix', 'ESC_ANGMAR'), ('Thunderers', 'ESC_ANGMAR'), ('Dwarven Throwing Guard Mix', 'ESC_ANGMAR'),
                     ('Dwarven Guardians Mix', 'ESC_LEVIES'), ('Dwarven Swordguard Mix', 'ESC_LEVIES'), ('Dwarven Hammerguard Mix', 'ESC_LEVIES')],
    'lore_elven': [('Elven Archers', None), ('Elven Light Infantry', None),
                   ('Elven Heavy Infantry B', 'ESC_ANGMAR'),
                   ('Elven Heavy Archers', 'ESC_LEVIES'), ('Elven Heavy Infantry A', 'ESC_LEVIES'), ('Elven Heavy Infantry C', 'ESC_LEVIES'),
                   ('Elven Rifle Company', None)],
    'lore_northmen': [('Northmen Foot Soldiers', None), ('Northmen Foot Archers', None),
                      ('Northmen Heavy Infantry B', 'ESC_ANGMAR'),
                      ('Northmen Light Cavalry', 'ESC_LEVIES'), ('Northmen Heavy Cavalry', 'ESC_LEVIES'), ('Northmen Heavy Infantry A', 'ESC_LEVIES'),
                      ('Northmen Bandolets', None)],
}
# Commonwealth school nationality -> 4 hireable units, written as the LAST 16 entries of every province pool, switched off
# (order: polish, roman, burgher, british). script/ss63/school_pools.nut switches the right four on when a region is fully schooled.
SCHOOL_UNITS = [
    ('polish',  'Polonus',   ['Polish Swordsmen of Empire', 'Noble Pikemen', 'Polish Nobles', 'Luchniki']),
    ('roman',   'Romanus',   ['Roman Swordsmen of Empire', 'Roman legion', 'Roman Arquebusiers', 'Roman Medieval Praetorian Cavalry']),
    ('burgher', 'Burgensis', ['Halberdmen', 'Knights of origo', 'Kislev Grifon legio']),
    ('british', 'Britonus',  ['British Swordsmen of Empire', 'Greystokes Rifles', 'Privateer Hussars', 'Greystokes Cuirassers']),
]


def school_stock(price):   # (replenishMin, replenishMax, max, initial)
    if price <= 700: return 0.10, 0.30, 3, 1
    if price <= 2000: return 0.05, 0.15, 2, 1
    return 0.02, 0.06, 1, 0


ENTRY = re.compile(r'^\tunit (?P<name>[^\t]+?)(?P<sp>\t+)exp (?P<exp>\d+) cost (?P<cost>\d+) replenish (?P<r1>[\d.]+) - (?P<r2>[\d.]+) '
                   r'max (?P<max>\d+) initial (?P<ini>\d+)(?P<tail>.*)$')


def stock(price):   # (replenishMin, replenishMax, max, initial) by price tier
    if price <= 300: return 0.10, 0.30, 3, 1
    if price <= 700: return 0.05, 0.15, 2, 1
    return 0.03, 0.10, 2, 0


def edu_prices():
    t = open(EDU, 'rb').read().decode('latin-1')
    out = {}
    for m in re.finditer(r'(?ms)^type[ \t]+(.+?)[ \t]*\r?\n(.*?)(?=^type[ \t]|\Z)', t):
        c = re.search(r'(?m)^stat_cost[ \t]+\d+,\s*(\d+)', m.group(2))
        if c: out[m.group(1)] = int(c.group(1))
    return out


def lore_tags():
    t = open(REG, 'rb').read().decode('latin-1').replace('\r\n', '\n')
    tags = collections.defaultdict(set)
    for b in re.split(r'\n(?=[A-Za-z_\' -]+_Province\n)', t):
        m = re.match(r"([A-Za-z_' -]+_Province)\n", b)
        if m:
            for lo in re.findall(r'lore_[a-z]+', b): tags[m.group(1)].add(lo)
    return tags


def fmt(x): return f'{x:.2f}'


def main():
    do_apply = '--apply' in sys.argv
    os.makedirs(BAK, exist_ok=True)
    orig = os.path.join(BAK, 'descr_mercenaries.txt')
    if not os.path.exists(orig): shutil.copy2(MER, orig)
    text = open(orig, 'rb').read().decode('latin-1')
    price = edu_prices(); tags = lore_tags()
    head, *pools = re.split(r'(?m)^pool ', text)
    out = [head.rstrip('\r\n') + '\r\n\r\n;  REBUILT 2026-11-11 by _session_tools/gen_merc_pools.py: one pool per province (original in data/_backup_mercpools_2026-11-11/).\r\n;  Ethnic entries (;ethnic lore_*) are Commonwealth-only; gated ones start switched off (replenish 0.00 - 0.00) and are\r\n;  switched on by script/ss63/merc_pools.nut when their escalation event fires.\r\n\r\n']
    records = []; provinces = 0; synced = 0; eth = collections.Counter(); names = set()
    for p in pools:
        lines = p.split('\r\n'); oldname = lines[0].strip()
        regs = re.match(r'\tregions (.*)', lines[1]).group(1).split()
        n = len(regs)
        entries = [l for l in lines[2:] if l.startswith('\tunit ')]
        for prov in regs:
            pname = (oldname + '__' + prov).replace(' ', '_'); assert pname not in names; names.add(pname)
            body = []
            for l in entries:
                m = ENTRY.match(l); assert m, l
                mx = max(1, int(int(m['max']) / n + 0.5)); ini = min(mx, int(int(m['ini']) / n + 0.5))
                r1 = max(0.01, float(m['r1']) / n); r2 = max(r1, float(m['r2']) / n)
                cost = m['cost']; name = m['name'].strip()
                if n == 1: mx, ini, r1, r2 = int(m['max']), int(m['ini']), float(m['r1']), float(m['r2'])
                if name.startswith('European ') and name in price and int(cost) != price[name]:
                    cost = str(price[name]); synced += 1
                body.append(f"\tunit {m['name']}{m['sp']}exp {m['exp']} cost {cost} replenish {fmt(r1)} - {fmt(r2)} max {mx} initial {ini}{m['tail']}")
            for lo in sorted(tags.get(prov, ())):
                for unit, gate in FAMILIES.get(lo, ()):
                    assert unit in price, unit
                    a, b, mx, ini = stock(price[unit])
                    if gate is None:
                        body.append(f"\tunit {unit}\t\t\texp 1 cost {price[unit]} replenish {fmt(a)} - {fmt(b)} max {mx} initial {ini} religions {{ polish }}\t;ethnic {lo}")
                    else:
                        records.append(dict(pool=pname, idx=len(body), unit=unit, esc=gate, mx=mx, ini=ini, r1=a, r2=b))
                        body.append(f"\tunit {unit}\t\t\texp 1 cost {price[unit]} replenish 0.00 - 0.00 max 1 initial 0 religions {{ polish }}\t;ethnic {lo} (switched on at {gate})")
                    eth[lo] += 1
            for key, trait, lst in SCHOOL_UNITS:
                for unit in lst:
                    assert unit in price, unit
                    body.append(f"\tunit {unit}\t\t\texp 1 cost {price[unit]} replenish 0.00 - 0.00 max 1 initial 0 religions {{ polish }}\t;school {key} (switched on when its region is fully schooled)")
            out.append(f"pool {pname}\r\n\tregions {prov}\r\n" + '\r\n'.join(body) + '\r\n\r\n')
            provinces += 1
    newtext = ''.join(out)
    # script data
    nut = ['// GENERATED by _session_tools/gen_merc_pools.py - do not edit by hand.',
           '// ethnic: the switched-off ethnic mercenary entries ss63/merc_pools.nut turns on when their escalation event counter fires.',
           '//   pool: mercenary pool name; idx: entry position in the pool; unit: EDU name (checked); esc: event counter; the rest is the stock to give.',
           '// schools: per nationality (trait) its 4 units; they are the LAST 16 entries of every province pool, in this order (ss63/school_pools.nut).',
           'return {',
           '  ethnic = [']
    for r in records:
        nut.append(f'    {{ pool = "{r["pool"]}", idx = {r["idx"]}, unit = "{r["unit"]}", esc = "{r["esc"]}", max = {r["mx"]}, init = {r["ini"]}, r1 = {r["r1"]}, r2 = {r["r2"]} }}')
    nut.append('  ]')
    nut.append('  schools = [')
    for key, trait, lst in SCHOOL_UNITS:
        us = []
        for u in lst:
            a, b, mx, ini = school_stock(price[u])
            us.append(f'{{ unit = "{u}", max = {mx}, init = {ini}, r1 = {a}, r2 = {b} }}')
        nut.append(f'    {{ key = "{key}", trait = "{trait}", units = [{", ".join(us)}] }}')
    nut.append('  ]')
    nut.append('}\n')
    print(f'old pools {len(pools)} -> new pools {provinces} (one per province) | file {len(text)//1024} KB -> {len(newtext)//1024} KB')
    print(f'European merc hire costs synced to recruit price: {synced}')
    print('ethnic entries added by family (per province-unit):', dict(eth), '| switched-off placeholders:', len(records), '| on from the start:', sum(eth.values()) - len(records))
    ex = [l for l in newtext.split('\r\n') if 'ethnic lore_elven' in l][:3]
    for l in ex: print('  e.g.', l.replace('\t', ' ')[:170])
    if not do_apply:
        print('\ndry run - pass --apply to write'); return
    open(MER, 'wb').write(newtext.encode('latin-1'))
    open(OUTNUT, 'w', encoding='utf-8', newline='\n').write('\n'.join(nut))
    print('written:', MER, '\n         ', OUTNUT)


if __name__ == '__main__':
    main()
