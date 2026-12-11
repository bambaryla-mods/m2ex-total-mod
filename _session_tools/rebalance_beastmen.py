"""Beastmen (Forest Hordes / goatmen) rebalance, 2026-11-11 (user): low tier stays bad, top tier become menaces.

Top tier (changed): Bestigor Herd ("Goat Berserker Herd"), Minotaurs, Chieftain Bodyguard.
Low tier (UNTOUCHED): Ungor Herd/Spearmen/Raiders, Gor Herd/Shieldbearers, Centigors/Centigor Raiders.

Targets are calibrated on the mod's own top units: Tanarukk Black Orc Destroyers / Bosses (Bestigor, Minotaurs) and Yrch
Bodyguards (Chieftain Bodyguard); the trolls (Snow/Cave) give the hit-point scale for the Minotaurs (hp 4-5).
Every stat = max(current, target) so nothing is lowered. Prices follow the anchor (same rule as cost_to_anchor.py, cap 1800).

Usage: python -I rebalance_beastmen.py [--apply] [--stats-only] [--restore]   (backup: data/_backup_beastmen_2026-11-11/)
"""
import os, re, shutil, sys

sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rescale_eu_imperium as rs  # noqa: E402

BAK = os.path.join(rs.DATA, '_backup_beastmen_2026-11-11')
CAP = 1800
# unit -> target stats, price anchor, extra attribute
TARGETS = {
    'Bestigor Herd': dict(men=60, hp=2, atk=36, chg=24, arm=14, skill=16, shield=0, mor=24,
                          anchor='Black Orc Destroyers', add_attr='frighten_foot'),
    'Minotaurs': dict(men=14, hp=5, atk=42, chg=26, arm=18, skill=22, shield=0, mor=25,
                      anchor='Mutate Warlord\'s Guard', add_attr=None),
    'Chieftain Bodyguard': dict(men=40, hp=2, atk=28, chg=14, arm=18, skill=16, shield=6, mor=22,
                                anchor='Uruk-Hai Bodyguards', add_attr=None),
}


def cost(lines, blk):
    return [int(float(x)) for x in rs.nums(lines[rs.find(lines, blk, 'stat_cost')], 'stat_cost')]


def r5(x): return int(round(x / 5.0) * 5)


def main():
    if '--restore' in sys.argv:
        shutil.copy2(os.path.join(BAK, 'export_descr_unit.txt'), rs.EDU); print('restored'); return
    stats_only = '--stats-only' in sys.argv
    lines = rs.read_lines(rs.EDU); blocks = rs.split_blocks(lines)
    print(f"{'unit':22}{'men':>9}{'hp':>7}{'atk/chg':>13}{'armour':>16}{'morale':>9}{'price':>14}")
    for name, t in TARGETS.items():
        blk = blocks[name]; c = rs.stats(lines, blk)
        hp_i = rs.find(lines, blk, 'stat_health'); hp_cur = [int(x) for x in rs.nums(lines[hp_i], 'stat_health')]
        new = {k: max(c[k], t[k]) for k in ('atk', 'chg', 'arm', 'skill', 'shield', 'mor')}
        new['men'] = max(c['men'], t['men']); new_hp = max(hp_cur[0], t['hp'])
        rs.apply_unit(lines, blk, new, None)
        lines[hp_i] = rs.set_fields(lines[hp_i], 'stat_health', {0: new_hp})
        if t['add_attr']:
            ai = rs.find(lines, blk, 'attributes')
            if t['add_attr'] not in lines[ai]:
                m = re.match(r'^(attributes[ \t]+)([^\r\n]*)(\r?\n)?$', lines[ai], re.S)
                lines[ai] = m.group(1) + m.group(2).rstrip() + ', ' + t['add_attr'] + (m.group(3) or '')
        price = ''
        if not stats_only:
            cc, ac = cost(lines, blk), cost(lines, blocks[t['anchor']])
            rec = min(ac[1], CAP); ratio = min(max(ac[2] / ac[1], 0.1), 1.0)
            ci = rs.find(lines, blk, 'stat_cost')
            lines[ci] = rs.set_fields(lines[ci], 'stat_cost', {1: rec, 2: r5(rec * ratio), 5: r5(cc[5] * rec / cc[1])})
            price = f"{cc[1]}>{rec} (up {cc[2]}>{r5(rec*ratio)})"
        f = lambda a, b: f'{a}' if a == b else f'{a}>{b}'
        print(f"{name:22}{f(c['men'], new['men']):>9}{f(hp_cur[0], new_hp):>7}{f(c['atk'], new['atk'])+'/'+f(c['chg'], new['chg']):>13}"
              f"{f(c['arm'], new['arm'])+'/'+f(c['skill'], new['skill'])+'/'+f(c['shield'], new['shield']):>16}{f(c['mor'], new['mor']):>9}  {price}")
    if '--apply' not in sys.argv:
        print('\ndry run - pass --apply to write'); return
    os.makedirs(BAK, exist_ok=True)
    d = os.path.join(BAK, 'export_descr_unit.txt')
    if not os.path.exists(d): shutil.copy2(rs.EDU, d)
    with open(rs.EDU, 'w', encoding='latin-1', newline='') as fh: fh.write(''.join(lines))
    print('\nwritten; backup in', BAK)


if __name__ == '__main__':
    main()
