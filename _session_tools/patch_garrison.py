s = open('gen_arrivals.py', encoding='utf-8', newline='').read()
old = "    lines += ['\\t\\tconsole_command give_settlement %s %s' % (slot, regs[0]), '', '\\tend_if', 'end_monitor', '']"
assert old in s
new = """    lines += ['\\t\\tconsole_command give_settlement %s %s' % (slot, regs[0]), '']
    gx, gy = SET[regs[0]]                                                                    # a garrison army stands INSIDE the given capital (spawned after the town changed hands, so the tile is the faction's own)
    gname = firstnames(slot)[(nst * 7 + 3) % len(firstnames(slot))]
    lines += ['\\t\\tspawn_army', '\\t\\t\\tfaction %s' % slot, '\\t\\t\\tcharacter %s, named character, age 40, x %d, y %d' % (gname, gx, gy)]
    lines += ['\\t\\t\\tunit\\t%s\\t\\t\\texp 3 armour 1 weapon_lvl 1' % u for u in ([BG[slot][0]] + stack(r, nst, None)[:19])]
    lines += ['\\t\\tend', '', '\\tend_if', 'end_monitor', '']"""
s = s.replace(old, new, 1)
open('gen_arrivals.py', 'w', encoding='utf-8', newline='').write(s)
print('patched')
