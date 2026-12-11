import re
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
for mod in ('BOTETv3', 'SS6.3'):
    p = B + '\\' + mod + r'\data\unit_models\battle_models.modeldb'
    raw = open(p, 'rb').read()
    t = raw.decode('latin-1')
    print('=====', mod, len(raw), 'bytes | CRLF', raw.count(b'\r\n'), 'LF', raw.count(b'\n'))
    print(repr(t[:160]))
    for nm in ('thunderers', 'black_orcs', 'dwarven_warriors' if mod == 'SS6.3' else 'orc_boyz'):
        i = t.find(' ' + nm + ' ')
        if i < 0:
            i = t.find(nm)
        print('--', nm, 'at', i)
        if i >= 0:
            j = t.rfind('\n', 0, i - 6)
            print(t[j + 1:j + 1 + 900].replace('\r\n', '\n'))
