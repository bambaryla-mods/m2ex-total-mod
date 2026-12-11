"""Replace SS6.3 faction logos (diplomacy/campaign UI) with Divide_and_Conquer art, mapped by faction *name*.
usage: python logos_dc.py [--apply] [--restore]
"""
import json, os, re, shutil, sys
from PIL import Image
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
SS = B + r'\SS6.3\data'
DC = B + r'\Divide_and_Conquer\data'
SNAP = F + r'\snap_logos'
PV = F + r'\banner_preview'
CULT = ('southern_european', 'northern_european', 'eastern_european', 'greek', 'middle_eastern')
APPLY = '--apply' in sys.argv

# SS6.3 slot <- D&C slot (matched by faction display name)
MAP = {
    'sicily': 'sicily',          # Gondor
    'byzantium': 'turks',        # Arnor <- Northern Dunedain
    'turks': 'normans',          # Grand Duchy of Arnor <- Bree-land
    'milan': 'milan',            # Rohan
    'scotland': 'scotland',      # Dale
    'denmark': 'ireland',        # Lorien <- Lothlorien
    'mongols': 'mongols',        # Woodland Realm
    'egypt': 'saxons',           # High Elves
    'venice': 'venice',          # Rhun
    'england': 'england',        # Mordor
    'france': 'france',          # Isengard
    'hre': 'hre',                # Misty Mountain orcs / Moria
    'portugal': 'portugal',      # Angmar
    'spain': 'spain',            # Harad
    'papal_states': 'papal_states',  # Dark Lord
    'cumans': 'aztecs', 'moors': 'moors', 'norway': 'norway', 'hungary': 'hungary',          # Dunlendings
}

if '--restore' in sys.argv:
    for root, _, fs in os.walk(SNAP):
        for f in fs:
            rel = os.path.relpath(os.path.join(root, f), SNAP)
            shutil.copy(os.path.join(root, f), SS + '\\' + rel)
    print('restored')
    sys.exit(0)


def sm_logo(mod):
    t = open(B + '\\' + mod + r'\data\descr_sm_factions.txt', 'rb').read().decode('cp1252')
    out = {}
    for blk in re.split(r'(?m)^(?=faction\s)', t):
        m = re.match(r'faction\s+(\w+)', blk)
        if not m:
            continue
        a = re.search(r'(?m)^logo_index\s+(\S+)', blk)
        b = re.search(r'(?m)^small_logo_index\s+(\S+)', blk)
        out[m.group(1)] = (a.group(1), b.group(1))
    return out


def sprites(mod):
    d = {}
    for fn in ('strategy', 'shared'):
        t = open(B + '\\' + mod + r'\data\ui\%s.sd.xml' % fn, encoding='latin-1').read()
        for m in re.finditer(r'<sprite index="\d+" name="((?:SMALL_)?FACTION_LOGO_\w+)"\s+page="(\d+)"\s+left="(\d+)" right="(\d+)" top="(\d+)" bottom="(\d+)"', t):
            d[(fn, m.group(1))] = (int(m.group(2)), int(m.group(3)), int(m.group(4)), int(m.group(5)), int(m.group(6)))
    return d

# page index -> file (0-based order of <page> tags)
def pages(mod, fn):
    t = open(B + '\\' + mod + r'\data\ui\%s.sd.xml' % fn, encoding='latin-1').read()
    return re.findall(r'<page file="([^"]+)"', t)

ss_logo, dc_logo = sm_logo('SS6.3'), sm_logo('Divide_and_Conquer')
ss_sp, dc_sp = sprites('SS6.3'), sprites('Divide_and_Conquer')
ss_pg = {fn: pages('SS6.3', fn) for fn in ('strategy', 'shared')}
dc_pg = {fn: pages('Divide_and_Conquer', fn) for fn in ('strategy', 'shared')}
dc_cache = {}


def dc_img(fn, page):
    name = dc_pg[fn][page]
    if name not in dc_cache:
        dc_cache[name] = Image.open(DC + r'\ui\southern_european\interface\%s' % name).convert('RGBA')
    return dc_cache[name]

jobs = []  # (ss page file, rect, image)
for f, g in MAP.items():
    for kind, fn, idx in (('big', 'strategy', 0), ('small', 'shared', 1)):
        sname, gname = ss_logo[f][idx], dc_logo[g][idx]
        s = ss_sp[(fn, sname)]
        d = dc_sp[(fn, gname)]
        src = dc_img(fn, d[0]).crop((d[1], d[3], d[2] + 1, d[4] + 1))
        w, h = s[2] - s[1] + 1, s[4] - s[3] + 1
        im = src.resize((w, h), Image.LANCZOS)
        jobs.append((ss_pg[fn][s[0]], (s[1], s[3]), im, '%s<-%s %s' % (f, g, kind)))
        print('%-13s <- %-13s %-5s %s (%s) -> %s page %s' % (f, g, kind, gname, 'src %dx%d' % src.size, sname, ss_pg[fn][s[0]]))

# faction_symbols icons
fs_jobs = []
for f, g in MAP.items():
    sp, dp = SS + r'\ui\faction_symbols\%s.tga' % f, DC + r'\ui\faction_symbols\%s.tga' % g
    if os.path.exists(sp) and os.path.exists(dp):
        a, b = Image.open(sp), Image.open(dp)
        fs_jobs.append((sp, dp, a.size, b.size))
    else:
        print('faction_symbols missing:', f, os.path.exists(sp), g, os.path.exists(dp))
for sp, dp, a, b in fs_jobs:
    print('faction_symbols %-14s %s <- %s %s%s' % (os.path.basename(sp), a, os.path.basename(dp), b, '' if a == b else '  (will resize)'))


def render(page_file, suffix=''):
    out = {}
    for c in CULT:
        p = SS + r'\ui\%s\interface\%s%s' % (c, page_file, suffix)
        if os.path.exists(p):
            out[c] = p
    return out

if not APPLY:
    # preview on the southern_european pages
    for pf in sorted({j[0] for j in jobs}):
        im = Image.open(SS + r'\ui\southern_european\interface\%s' % pf).convert('RGBA')
        for jp, xy, g, _ in jobs:
            if jp == pf:
                im.paste(g, xy)
        bgc = Image.new('RGBA', im.size, (110, 110, 110, 255))
        bgc.alpha_composite(im)
        bgc.convert('RGB').save(PV + r'\new_%s.png' % pf)
    print('[DRY RUN] previews in banner_preview\\new_*.png')
    sys.exit(0)

# backup then apply
for pf in sorted({j[0] for j in jobs}):
    for suffix in ('', '_mouseover.tga'):
        for c, p in render(pf, suffix if suffix == '' else '' ).items():
            pass
files = []
for pf in sorted({j[0] for j in jobs}):
    for c in CULT:
        for suf in ('', '_mouseover.tga'):
            p = SS + r'\ui\%s\interface\%s%s' % (c, pf, suf)
            if os.path.exists(p):
                files.append(p)
for sp, dp, a, b in fs_jobs:
    files.append(sp)
for p in files:
    rel = os.path.relpath(p, SS)
    d = SNAP + '\\' + rel
    if not os.path.exists(d):
        os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copy(p, d)
n = 0
for p in files:
    if os.path.basename(p) in [os.path.basename(x[0]) for x in fs_jobs]:
        continue
    suf = '_mouseover.tga' if p.endswith('_mouseover.tga') else ''
    pf = os.path.basename(p)[:-len(suf)] if suf else os.path.basename(p)
    im = Image.open(p).convert('RGBA')
    for jp, xy, g, _ in jobs:
        if jp == pf:
            gg = g
            if suf:  # highlight variant: brighten the crest slightly
                r, gr, b, a = g.split()
                from PIL import ImageEnhance
                gg = Image.merge('RGBA', (*ImageEnhance.Brightness(Image.merge('RGB', (r, gr, b))).enhance(1.25).split(), a))
            im.paste(gg, xy)
    im.save(p)
    n += 1
for sp, dp, a, b in fs_jobs:
    im = Image.open(dp).convert('RGBA')
    if a != b:
        im = im.resize(a, Image.LANCZOS)
    im.save(sp)
print('pages written:', n, '| faction_symbols written:', len(fs_jobs))
