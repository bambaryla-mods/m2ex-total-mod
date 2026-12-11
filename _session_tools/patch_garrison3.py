s = open('gen_arrivals.py', encoding='utf-8', newline='').read()
i = s.index("    gx, gy = SET[regs[0]]")
j = s.index("    lines += ['end_monitor', '']", i) + len("    lines += ['end_monitor', '']")
old = s[i:j]
body = ''.join('    ' + l + '\n' for l in old.split('\n'))
new = """    gx, gy = SET[regs[0]]
    if slot in CREATE_UNIT_GARRISON:                                                             # test: put units straight into the given capital's garrison (engine console command create_unit <settlement> "<unit>" <n>)
        lines += ['\\t\\tconsole_command create_unit %s "%s" %d' % (regs[0], u, n_) for u, n_ in CREATE_UNIT_GARRISON[slot]]
        lines += ['\\tend_if', 'end_monitor', '']
    else:
""" + body.replace("    gx, gy = SET[regs[0]]                                                                    # garrison army", "    # garrison army", 1).rstrip(' ')
s = s[:i] + new + s[j:]
s = s.replace("def rd(p, enc='latin-1')", "CREATE_UNIT_GARRISON = {'svarta': [('Svartalf Hammerers', 3), ('Svartalf Longbeards', 3), ('Svartalf Thunderers', 2), ('Svartalf Quarrellers', 2), ('Svartalf Ironbreakers', 2)]}\ndef rd(p, enc='latin-1')", 1)
open('gen_arrivals.py', 'w', encoding='utf-8', newline='').write(s)
print('patched')
