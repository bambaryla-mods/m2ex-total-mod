"""Make the Thorns elf units (Avari *, Moriquendi *) mercenary-only (user, 2026-11-11).

 * export_descr_unit.txt : add `mercenary_unit` to the six units (their models already have a `merc` texture group,
                          so the engine's merc texture lookup works); ownership stays `thorns`.
 * export_descr_buildings.txt : delete every `recruit_pool` line for them (all are `factions { thorns, }` only).
 * descr_mercenaries.txt : add them to the pools covering Thorns' lands (Russia_EastEU, Prussia_EastEU, Scandinavia_EastEU),
                          `religions { northmen }`, price = their current EDU recruit price, availability by price tier.
Existing units on the map (Thorns' starting armies) are untouched.

Usage: python -I thorns_elves_to_mercs.py [--apply] [--restore]   (backup: data/_backup_thorns_mercs_2026-11-11/)
"""
import os, re, shutil, sys

sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), 'data')
EDU = os.path.join(DATA, 'export_descr_unit.txt')
EDB = os.path.join(DATA, 'export_descr_buildings.txt')
MER = os.path.join(DATA, 'world', 'maps', 'campaign', 'imperial_campaign', 'descr_mercenaries.txt')
BAK = os.path.join(DATA, '_backup_thorns_mercs_2026-11-11')
UNITS = ['Avari Naharim', 'Avari Spearmen', 'Avari Shadows', 'Avari Warriors', 'Moriquendi Sentinels', 'Moriquendi Protectors']
POOLS = ['Russia_EastEU', 'Prussia_EastEU', 'Scandinavia_EastEU']


def rd(p): return open(p, 'rb').read().decode('latin-1')
def wr(p, t): open(p, 'wb').write(t.encode('latin-1'))


def merc_params(cost):
    if cost >= 1500: return '0.02 - 0.06', 1, 0     # rare, like Earls / Grave guard
    return '0.05 - 0.15', 2, 1


def main():
    if '--restore' in sys.argv:
        for p in (EDU, EDB, MER): shutil.copy2(os.path.join(BAK, os.path.basename(p)), p)
        print('restored from', BAK); return
    # ---- EDU: attribute + price
    edu = rd(EDU); price = {}
    for u in UNITS:
        m = re.search(r'(?ms)^(type[ \t]+' + re.escape(u) + r'[ \t]*\r?\n)(.*?)(^ownership[^\n]*)', edu)
        blk = m.group(0)
        am = re.search(r'(?m)^(attributes[ \t]+)([^\r\n]*)', blk)
        attrs = [a.strip() for a in am.group(2).split(',')]
        price[u] = int(re.split(r'[,\s]+', re.search(r'(?m)^stat_cost\s+([^\r\n]*)', blk).group(1).strip())[1])
        if 'mercenary_unit' not in attrs:
            new_blk = blk.replace(am.group(0), am.group(1) + am.group(2).rstrip() + ', mercenary_unit', 1)
            edu = edu.replace(blk, new_blk, 1)
            print(f'EDU  {u}: + mercenary_unit  (price {price[u]})')
    # ---- EDB: drop recruit lines
    L = rd(EDB).split('\n'); keep = []; dropped = 0
    for l in L:
        m = re.search(r'recruit_pool\s+"([^"]+)"', l)
        if m and m.group(1) in UNITS and re.search(r'factions\s*\{\s*thorns\s*,\s*\}', l): dropped += 1; continue
        keep.append(l)
    print(f'EDB  {dropped} recruit_pool lines removed')
    # ---- mercenaries
    mer = rd(MER); added = 0
    for pool in POOLS:
        i = mer.index('pool ' + pool + '\r\n'); j = mer.find('\r\npool ', i + 1)
        j = len(mer) if j < 0 else j + 2
        seg = mer[i:j]
        body = seg.rstrip('\r\n')
        add = ''
        for u in UNITS:
            if re.search(r'(?m)^\tunit ' + re.escape(u) + r'\t', seg): continue
            rep, mx, ini = merc_params(price[u])
            add += f'\r\n\tunit {u}\t\t\texp 1 cost {price[u]} replenish {rep} max {mx} initial {ini} religions {{ northmen }}\t;thorns elves'
            added += 1
        mer = mer[:i] + body + add + '\r\n\r\n' + mer[j:]
    print(f'MERC {added} unit lines added across {len(POOLS)} pools')
    if '--apply' not in sys.argv:
        print('dry run - pass --apply to write'); return
    os.makedirs(BAK, exist_ok=True)
    for p in (EDU, EDB, MER):
        d = os.path.join(BAK, os.path.basename(p))
        if not os.path.exists(d): shutil.copy2(p, d)
    wr(EDU, edu); wr(EDB, '\n'.join(keep)); wr(MER, mer)
    print('written; backup in', BAK)


if __name__ == '__main__':
    main()
