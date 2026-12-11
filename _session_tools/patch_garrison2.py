s = open('gen_arrivals.py', encoding='utf-8', newline='').read()
i = s.index("    gx, gy = SET[regs[0]]")
j = s.index("    lines += ['\\t\\tend', '', '\\tend_if', 'end_monitor', '']", i) + len("    lines += ['\\t\\tend', '', '\\tend_if', 'end_monitor', '']")
new = """    gx, gy = SET[regs[0]]                                                                    # garrison army: spawned on a free tile right next to the given capital (a spawn ON the settlement tile fails), then ordered into it
    adj = None
    for dd in (1, 2):
        for ddy in range(-dd, dd + 1):
            for ddx in range(-dd, dd + 1):
                if max(abs(ddx), abs(ddy)) == dd and (ddx or ddy) and px(gx + ddx, gy + ddy) == REGCOL[regs[0]] and min(max(abs(gx + ddx - a), abs(gy + ddy - b)) for a, b in ALLSET) >= 1 and not adj: adj = (gx + ddx, gy + ddy)
        if adj: break
    assert adj, regs[0]
    gname = firstnames(slot)[(nst * 7 + 3) % len(firstnames(slot))]; glabel = '%sgarrison' % slot
    lines += ['\\t\\tspawn_army', '\\t\\t\\tfaction %s' % slot, '\\t\\t\\tcharacter %s, named character, age 40, x %d, y %d, label %s' % (gname, adj[0], adj[1], glabel)]
    lines += ['\\t\\t\\tunit\\t%s\\t\\t\\texp 3 armour 1 weapon_lvl 1' % u for u in ([BG[slot][0]] + stack(r, nst, None)[:19])]
    lines += ['\\t\\tend', '', '\\t\\tmove %s, %d, %d' % (glabel, gx, gy), '\\tend_if', '']
    for dt in (1, 2):                                                                        # re-issue the order on the next two turns in case the first one was lost
        lines += ['\\tif I_TurnNumber = %d' % (turn + dt), '\\t\\tand I_CharacterExists %s' % glabel, '\\t\\tmove %s, %d, %d' % (glabel, gx, gy), '\\tend_if', '']
    lines += ['end_monitor', '']"""
s = s[:i] + new + s[j:]
open('gen_arrivals.py', 'w', encoding='utf-8', newline='').write(s)
print('patched')
