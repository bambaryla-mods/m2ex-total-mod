import re
BASE = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'

def lp_tokens(s):
    """parse a line of length-prefixed strings: '13 MTW2_HR_Spear 12 MTW2_HR_Mace' -> ('MTW2_HR_Spear','MTW2_HR_Mace')"""
    out = []
    p = s.rstrip('\r')
    while p.strip():
        m = re.match(r'\s*(\d+) ?', p)
        if not m:
            break
        n = int(m.group(1))
        p = p[m.end():]
        out.append(p[:n])
        p = p[n:]
    return tuple(out)

def load_mdb(mod):
    raw = open(BASE + '\\' + mod + r'\data\unit_models\battle_models.modeldb', encoding='latin-1', newline='').read()
    lines = raw.split('\n')
    t = [l.rstrip('\r') for l in lines]
    hdr = []
    for i in range(len(t) - 2):
        m = re.match(r'^(\d+) (.+?) ?$', t[i])
        if m and int(m.group(1)) == len(m.group(2)) and re.match(r'^[\d.]+ \d+ ?$', t[i + 1]) and re.search(r'\.mesh', t[i + 2]):
            hdr.append((i, m.group(2)))
    models = {}
    for n, (i, name) in enumerate(hdr):
        j = hdr[n + 1][0] if n + 1 < len(hdr) else None
        models[name.lower()] = (i, j)
    return raw, lines, t, hdr, models

class MDB:
    def __init__(self, mod):
        self.mod = mod
        self.raw, self.lines, self.t, self.hdr, self.rng = load_mdb(mod)

    def block(self, name):
        i, j = self.rng[name.lower()]
        return self.t[i:j]

    def has(self, name):
        return name.lower() in self.rng

    def info(self, name):
        b = self.block(name)
        facs = []
        for k, l in enumerate(b):
            m = re.match(r'^(\d+) ([A-Za-z_]+) ?$', l)
            if m and int(m.group(1)) == len(m.group(2)) and k > 3 and k + 1 < len(b) and '/' in b[k + 1]:
                facs.append(m.group(2))
        skel = None
        for k in range(len(b) - 2):
            if re.match(r'^\d+ (None|Horse|Camel|Elephant|Chariot|Wardog|Pig|Cannon|Engine) ?$', b[k + 1]):
                skel = lp_tokens(b[k + 2])
                break
        mesh = b[2] if len(b) > 2 else ''
        return {'factions': sorted(set(facs)), 'skeleton': skel, 'mesh': mesh.split(' ')[1] if ' ' in mesh else mesh}
