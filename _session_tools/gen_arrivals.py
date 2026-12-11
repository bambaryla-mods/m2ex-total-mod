"""A4/B9: arrival scripts for the three dead factions (they have no land at the start and wake up when their first army is spawned).
 Angmar (teutonic_order): Sinop / Ankara / Caesarea, 8 stacks  | Empire of Adunaim (timurids): Marrakesh / Fes / Melilla / Oran / Algiers, 10 stacks | Europa Individa (lithuania): Groningen / Cologne / Antwerp, 12 stacks
 Test timing (user choice): turns TURN = {dominion 10, adunaim 20, europa 30}; the real dates would be 235 / 275 / 345 (escalation turn - 5).
 Each army = a good general + a 20-unit stack of the faction's own units (exp 3, armour 1, weapon 1), spawned on free land tiles inside the target regions (>= 4 tiles from every settlement).
 The block is inserted before `wait_monitors` of campaign_script.txt. usage: python gen_arrivals.py [--apply] [--restore]   (backup: snap_arrivals)"""
import re, sys, os, json, shutil, struct, random
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
SS = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
P = SS + r'\world\maps\campaign\imperial_campaign\campaign_script.txt'
SNAP = F2 + r'\snap_arrivals\campaign_script.txt'
if '--restore' in sys.argv:
    shutil.copy(SNAP, P); print('restored'); sys.exit(0)
PLAN = [  # slot, label, turn, stacks, regions
    ('teutonic_order', 'Angmar', 235, 8, ['Sinop', 'Ankara', 'Caesarea']),
    ('timurids', 'Empire of Adunaim', 275, 10, ['Marrakesh', 'Fes', 'Melilla', 'Oran', 'Algiers']),
    ('lithuania', 'Europa Individa', 345, 12, ['Antwerp', 'Munster', 'Mainz', 'Metz']),
    ('jerusalem', 'Imperium of Man', 445, 20, ['Bordeaux', 'Pamplona', 'Toulouse']),
    ('svarta', 'Svartalfar', 115, 6, ['Astrakhan', 'Sarkel', 'Jaiksk']),
    ('portugal', 'Federation of Ondonti', 50, 8, ['Khlynov', 'Kazan', 'Yelabuga']),
    ('england', 'Clans of Uruks', 80, 6, ['Inverness', 'Aberdeen']),
    ('france', 'Isengard', 140, 6, ['Lisbon', 'Silves', 'Oporto']),
    ('hre', 'Goblins of the Misty Mountains', 170, 6, ['Kerman', 'Yazd', 'Shiraz']),
    ('kwarezm', 'Tanarukk Realms', 200, 18, ['Kalmar', 'Visby', 'Curland']),
    ('daemon', 'Hell Host', 550, 40, ['Jerusalem', 'Kerak', 'Al_Aqaba', 'Gaza', 'Damietta'])]      # real date: 115 (test: 1)      # real date: 445 (test: 4)
BG = {'jerusalem': ['Imperial Guard', 'Imperial Knights Guard'], 'lithuania': ['European Guard', 'European Knights Guard'], 'teutonic_order': ['Angmar Bodyguards'], 'timurids': ["Naru n'Aru Household Guard"], 'svarta': ['Svartalf Hammerer Guard'], 'daemon': ['Hell Guard', 'Hell Blood Guard'], 'portugal': ['Angmar Bodyguards'], 'england': ['Uruk Bodyguards'], 'france': ['Uruk-Hai Bodyguards'], 'hre': ['Moria Bodyguards'], 'kwarezm': ["Mutate Warlord's Guard"]}   # the general joins the FIRST unit of the army: a single-model bodyguard with officer models
CREATE_UNIT_GARRISON = {'svarta': [('Svartalf Hammerers', 3), ('Svartalf Longbeards', 3), ('Svartalf Thunderers', 2), ('Svartalf Quarrellers', 2), ('Svartalf Ironbreakers', 2)]}
def rd(p, enc='latin-1'): return open(p, 'rb').read().decode(enc)
# ---- map
mb = open(SS + r'\world\maps\base\map_regions.tga', 'rb').read(); W, H = struct.unpack('<HH', mb[12:16]); PIX = mb[18 + mb[0]:]
def px(x, y): o = (y * W + x) * 3; return (PIX[o + 2], PIX[o + 1], PIX[o])
rt_ = [l for l in (re.sub(r';.*', '', l).strip() for l in rd(SS + r'\world\maps\base\descr_regions.txt').split('\n')) if l]
REGCOL = {}; i = 0
while i + 4 < len(rt_):
    o_ = 5 if rt_[i + 1].startswith('legion') else 4
    if rt_[i].endswith('_Province') and i + o_ < len(rt_) and re.match(r'^\d+\s+\d+\s+\d+$', rt_[i + o_]): REGCOL[rt_[i][:-9]] = tuple(int(v) for v in rt_[i + o_].split()); i += o_ + 1
    else: i += 1
RT = json.load(open(F2 + r'\region_table.json')); SET = {n: (x, y) for n, o, l, x, y in RT}; ALLSET = list(SET.values())
# ---- units
edu = rd(SS + r'\export_descr_unit.txt', 'cp1252').replace('\r\n', '\n')
blocks = {}
for m in re.finditer(r'(?ms)^type\s+(.+?)\s*\n(.*?)(?=^type\s|\Z)', edu): blocks[m.group(1).strip()] = m.group(2)
def fld(b, k):
    m = re.search(r'(?m)^' + k + r'\s+([^\n;]*)', b); return m.group(1).strip() if m else ''
def roster(slot):
    out = {'melee': [], 'heavy': [], 'ranged': [], 'cav': []}
    for n, b in blocks.items():
        if slot not in [x.strip() for x in fld(b, 'ownership').split(',')]: continue
        if slot == 'jerusalem' and not n.startswith('Imperial'): continue
        cat = fld(b, 'category').split()[0] if fld(b, 'category') else ''; attr = fld(b, 'attributes')
        if cat not in ('infantry', 'cavalry', 'monster') or 'general_unit' in attr or 'can_sap' in attr and False: continue
        if fld(b, 'class') == 'missile' and False: continue
        sp = [x.strip() for x in fld(b, 'stat_pri').split(',')]
        if len(sp) < 6 or (fld(b, 'soldier') == '' and not re.search(r'(?m)^soldiers', b)) or 'general_unit' in attr: continue
        try: cost = int(fld(b, 'stat_cost').split(',')[1])
        except Exception: continue
        role = 'cav' if cat == 'cavalry' else ('ranged' if sp[5] in ('missile',) else 'melee')
        out[role].append((cost, n))
    for k in out: out[k].sort()
    m = out['melee']; out['heavy'] = m[len(m) * 2 // 3:]; out['melee'] = m[:len(m) * 2 // 3] or m
    return out
def stack(r, k, rnd):
    def pick(pool, n):
        pool = [u for _, u in pool] or [u for _, u in r['melee']]
        return [pool[(k + j) % len(pool)] for j in range(n)]
    return pick(r['melee'], 6) + pick(r['heavy'], 5) + pick(r['ranged'], 5) + pick(r['cav'], 4 if r['cav'] else 0) + (pick(r['heavy'], 4 - 0) if not r['cav'] else [])
# ---- spawn tiles
CUR = [None]
def tiles(region, n, taken):
    sx, sy = SET[region]; col = REGCOL[region]; cand = []; dm = False      # hell host: the tiles east of the towns turned out to be unreachable, so only the west/centre ones are used, closer together
    for y in range(max(1, sy - 10), min(H - 1, sy + 11)):
        for x in range(max(1, sx - 10), min(W - 1, sx + 11)):
            if px(x, y) != col: continue
            if min(max(abs(x - a), abs(y - b)) for a, b in ALLSET) < (3 if dm else 4): continue
            if dm and (x - sx > 2 or abs(x - sx) > 9): continue
            if any(max(abs(x - a), abs(y - b)) < (2 if dm else 3) for a, b in taken): continue
            cand.append((abs(x - sx) + abs(y - sy), x, y))
    cand.sort(); out = []
    for _, x, y in cand:
        if all(max(abs(x - a), abs(y - b)) >= (2 if dm else 3) for a, b in out + taken): out.append((x, y))
        if len(out) == n: break
    return out
dn = rd(SS + r'\descr_names.txt')
def firstnames(slot):
    b = re.search(r'(?ms)^faction:\s*' + slot + r'\b.*?characters\s*\r?\n(.*?)(?=\r?\n\s*(?:surnames|women|;|faction)|\Z)', dn).group(1)
    return [x.strip() for x in b.split(chr(10)) if x.strip() and not x.strip().startswith(';')]
lines = ['', ';=======================================================;', ';======== ARRIVALS OF THE DEAD FACTIONS (gen_arrivals.py) ========;', ';=======================================================;', '']
report = []
for slot, label, turn, nst, regs in PLAN:
    CUR[0] = slot; r = roster(slot); assert r['melee'] and r['ranged'], slot
    taken = []; spots = []; per = [nst // len(regs) + (1 if i < nst % len(regs) else 0) for i in range(len(regs))]
    for reg, c in zip(regs, per):
        t = tiles(reg, c, taken); taken += t; spots += [(reg, x, y) for x, y in t]
    report.append('%s: %d/%d spawn tiles | roster melee %d heavy %d ranged %d cav %d' % (label, len(spots), nst, len(r['melee']), len(r['heavy']), len(r['ranged']), len(r['cav'])))
    lines += [';---- %s (%s), turn %d' % (label, slot, turn), 'monitor_event PreFactionTurnStart FactionType slave', '', '\tif I_TurnNumber = %d' % turn]
    for n, (reg, x, y) in enumerate(spots):
        if n < 2:       # the first two armies carry the faction leader and heir (a dead faction needs a named family member to wake up)
            nm = firstnames(slot)[n * 5]
            lines += ['\t\tspawn_army', '\t\t\tfaction %s' % slot, '\t\t\tcharacter %s, named character, age %d, x %d, y %d, label %s%dleader, family' % (nm, 45 - 15 * n, x, y, slot, n),
                      '\t\t\ttraits %s 1, GoodCommander 2, NaturalMilitarySkill 2, ReligionStarter 1' % ('Factionleader', 'Factionheir')[n]]
        else:
            nm = firstnames(slot)[(n * 7 + 3) % len(firstnames(slot))]       # every army has a named general (a random-name general can go rogue)
            lines += ['		spawn_army', '			faction %s' % slot, '			character %s, named character, age %d, x %d, y %d' % (nm, 30 + n % 15, x, y)]
        lines += ['\t\t\tunit\t%s\t\t\texp 3 armour 1 weapon_lvl 1' % u for u in ([BG[slot][n % len(BG[slot])]] + stack(r, n, None)[:19])]
        lines += ['\t\tend', '']
    lines += ['\t\tconsole_command give_settlement %s %s' % (slot, regs[0]), '']
    gx, gy = SET[regs[0]]
    if True:                                                                                      # every arrival faction: units straight into the given capital's garrison (script create_unit); the move-in army variant did not work
        garr = CREATE_UNIT_GARRISON.get(slot) or [(u, 2) for pool in (r['melee'], r['heavy'], r['ranged']) for _, u in pool[:2]]
        lines += ['		create_unit %s, %s, num %d, exp 3, arm 1, wep 1' % (regs[0], u, n_) for u, n_ in garr]
        lines += ['\tend_if', 'end_monitor', '']
    else:
        # garrison army: spawned on a free tile right next to the given capital (a spawn ON the settlement tile fails), then ordered into it
        adj = None
        for dd in (1, 2):
            for ddy in range(-dd, dd + 1):
                for ddx in range(-dd, dd + 1):
                    if max(abs(ddx), abs(ddy)) == dd and (ddx or ddy) and px(gx + ddx, gy + ddy) == REGCOL[regs[0]] and min(max(abs(gx + ddx - a), abs(gy + ddy - b)) for a, b in ALLSET) >= 1 and not adj: adj = (gx + ddx, gy + ddy)
            if adj: break
        assert adj, regs[0]
        gname = firstnames(slot)[(nst * 7 + 3) % len(firstnames(slot))]; glabel = '%sgarrison' % slot
        lines += ['\t\tspawn_army', '\t\t\tfaction %s' % slot, '\t\t\tcharacter %s, named character, age 40, x %d, y %d, label %s' % (gname, adj[0], adj[1], glabel)]
        lines += ['\t\t\tunit\t%s\t\t\texp 3 armour 1 weapon_lvl 1' % u for u in ([BG[slot][0]] + stack(r, nst, None)[:19])]
        lines += ['\t\tend', '', '\t\tmove %s, %d, %d' % (glabel, gx, gy), '\tend_if', '']
        for dt in (1, 2):                                                                        # re-issue the order on the next two turns in case the first one was lost
            lines += ['\tif I_TurnNumber = %d' % (turn + dt), '\t\tand I_CharacterExists %s' % glabel, '\t\tmove %s, %d, %d' % (glabel, gx, gy), '\tend_if', '']
        lines += ['end_monitor', '']

    report.append('  e.g. stack 0: ' + ', '.join(stack(r, 0, None)))
print('\n'.join(report))
s = rd(P); NLA = chr(13) + chr(10) if chr(13) + chr(10) in s else chr(10); assert 'ARRIVALS OF THE DEAD FACTIONS' not in s and NLA + 'wait_monitors' in s
ANCH = s.rindex(NLA + ';' * 57 + NLA + 'wait_monitors'); new = s[:ANCH] + NLA.join(lines) + NLA + s[ANCH:]
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit(0)
os.makedirs(os.path.dirname(SNAP), exist_ok=True)
if not os.path.exists(SNAP): shutil.copy(P, SNAP)
open(P, 'wb').write(new.encode('latin-1')); print('APPLIED')
