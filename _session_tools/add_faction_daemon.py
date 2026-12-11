"""Add a NEW (30th) faction slot to SS6.3, cloned from a donor faction's records everywhere the data enumerates factions (Svartalfar = slot `svarta`, donor `norway` = Khazad-dum dwarves).
 stage A (infrastructure, no units yet): descr_sm_factions, descr_strat (faction block + nonplayable), descr_names (BOTET Dwarfs list) + names.txt/expanded.txt strings, descr_character, descr_model_strat, descr_faction_standing,
 sound/music/movie/lbc/offmap lists, descr_win_conditions, banner / menu symbol / captain-card / strat-flag files. The logo sprite names stay the donor's until the art step.
usage: python add_faction.py [--apply] [--restore]   (backup: snap_addfac_daemon; copied files listed in snap_addfac_daemon\\added.txt)"""
import re, sys, os, shutil
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
SS = B + r'\SS6.3\data'; BK = B + r'\BOTETv3\data'
SLOT, DONOR, NAME = 'daemon', 'cumans', 'Hell Host'
DONOR_SYM = 'norway'      # loose strat-flag cas + texture to copy (cumans' own flag lives only in the packs)
SRC_BOTET = 'denmark'            # BOTET's Chaos Undivided
STD_INDEX = 30
PRIMARY, SECONDARY = 'red 110, green 15, blue 15', 'red 20, green 20, blue 20'
STRAT = SS + r'\world\maps\campaign\imperial_campaign'
FILES = {
 'smf': SS + r'\descr_sm_factions.txt', 'strat': STRAT + r'\descr_strat.txt', 'dn': SS + r'\descr_names.txt', 'names': SS + r'\text\names.txt', 'exp': SS + r'\text\expanded.txt',
 'char': SS + r'\descr_character.txt', 'mstrat': SS + r'\descr_model_strat.txt', 'stand': SS + r'\descr_faction_standing.txt', 'acc': SS + r'\descr_sounds_accents.txt',
 'music': SS + r'\world\maps\base\descr_sounds_music_types.txt', 'sdb': SS + r'\descr_sounds_db.xml', 'lbc': SS + r'\descr_lbc_db.txt', 'off': SS + r'\descr_offmap_models.txt',
 'mt': SS + r'\descr_movies_tracks.xml', 'fm': STRAT + r'\descr_faction_movies.xml', 'win': STRAT + r'\descr_win_conditions.txt'}
BINS = [SS + r'\text\names.txt.strings.bin', SS + r'\text\expanded.txt.strings.bin', SS + r'\world\maps\base\map.rwm']
SNAP = F2 + r'\snap_addfac_daemon'; ADDED = SNAP + r'\added.txt'; APPLY = '--apply' in sys.argv
if '--restore' in sys.argv:
    for k, p in FILES.items():
        if os.path.exists(SNAP + '\\' + k): shutil.copy(SNAP + '\\' + k, p)
    if os.path.exists(ADDED):
        for l in open(ADDED, encoding='utf-8').read().split('\n'):
            if l and os.path.exists(l): os.remove(l)
    for b in BINS:
        if os.path.exists(b): os.remove(b)
    print('restored'); sys.exit(0)
def rd(p, enc='latin-1'): return open(p, 'rb').read().decode(enc)
def rd16(p): return open(p, 'rb').read().decode('utf-16')
out = {}; report = []
# ---- descr_sm_factions
smf = rd(FILES['smf'])
m = re.search(r'(?ms)^faction\t+' + DONOR + r'\b[^\r\n]*\r\n.*?(?=^faction\t|\Z)', smf); blk = m.group(0)
nb = blk.replace('faction\t\t\t\t\t\t' + DONOR, 'faction\t\t\t\t\t\t' + SLOT + ', spawned_on_event', 1)
nb = re.sub(r'symbol_' + DONOR_SYM + r'\.CAS', 'symbol_' + SLOT + '.cas', nb, flags=re.I)
nb = re.sub(r'(?m)^(primary_colour\s+).*', lambda q: q.group(1) + PRIMARY, nb); nb = re.sub(r'(?m)^(secondary_colour\s+).*', lambda q: q.group(1) + SECONDARY, nb)
nb = re.sub(r'(?m)^(standard_index\s+)\d+', lambda q: q.group(1) + str(STD_INDEX), nb)
assert SLOT in nb; out['smf'] = smf[:m.end()] + nb + smf[m.end():]; report.append('sm_factions block')
# ---- descr_strat
st = rd(FILES['strat']); i = st.index('faction\tslave')
fb = 'faction\t%s, balanced smith\r\nai_label\t\tislam\r\ndead_until_resurrected\r\ndenari\t10000\r\ndenari_kings_purse\t5000\r\n\r\n' % SLOT
assert re.search(r'(?ms)^nonplayable\r\n(.*?)^end', st); nm = re.search(r'(?ms)^nonplayable\r\n(.*?)^end', st)
st = st[:nm.end(1)] + '\t%s\r\n' % SLOT + st[nm.end(1):]; i = st.index('faction\tslave'); out['strat'] = st[:i] + fb + st[i:]; report.append('descr_strat faction block + nonplayable')
# ---- names / strings
dn = rd(FILES['dn']); bdn = rd(BK + r'\descr_names.txt')
def blocks_of(t):
    ps = re.split(r'(?m)^(?=faction:\s*\S+)', t); return {re.match(r'faction:\s*(\S+)', p).group(1): p for p in ps[1:]}
newb = re.sub(r'^faction:\s*\S+', 'faction: ' + SLOT, blocks_of(bdn)[SRC_BOTET].replace('\r\n', '\n'), count=1).replace('\n', '\r\n')
if not newb.endswith('\r\n'): newb += '\r\n'
sb = blocks_of(dn); assert SLOT not in sb
k = dn.index(sb[DONOR]) + len(sb[DONOR]); out['dn'] = dn[:k] + newb + dn[k:]
need = set(l.strip() for l in newb.replace('\r', '').split('\n') if l.strip() and not l.strip().startswith(('faction', 'characters', 'surnames', 'women', ';')))
nk = rd16(FILES['names']); dk = rd16(BK + r'\text\names.txt'); have = {mm.group(1).lower() for mm in re.finditer(r'(?m)^\{([^}]*)\}', nk)}
dkmap = {mm.group(1).lower(): (mm.group(1), mm.group(2)) for mm in re.finditer(r'(?m)^\{([^}]*)\}(.*)$', dk)}
add = []
for n in sorted(need):
    if n.lower() not in have:
        if n.lower() in dkmap: kk, v = dkmap[n.lower()]; add.append('{%s}%s' % (kk, v.rstrip('\r')))
        else: add.append('{%s}%s' % (n, n.replace('_', ' ')))
out['names'] = nk.rstrip('\r\n') + ('\r\n' + '\r\n'.join(add) if add else '') + '\r\n'
ex = rd16(FILES['exp']); bx = rd16(BK + r'\text\expanded.txt'); nex = 0; TOK = SRC_BOTET.upper(); NT = SLOT.upper()
for mm in re.finditer(r'(?m)^\{([^}]*)\}(.*?)\r?$', bx):
    kk, v = mm.group(1), mm.group(2)
    if not re.search(r'(^|_)' + TOK + r'(_|$)', kk): continue
    tk = re.sub(r'(^|_)' + TOK + r'(_|$)', lambda q: q.group(1) + NT + q.group(2), kk, count=1)
    if kk == TOK: v = NAME
    if kk == 'EMT_VICTORY_' + TOK: v = 'The Svart\u00e1lfar are Victorious!'
    pat = re.compile(r'(?m)^\{' + re.escape(tk) + r'\}.*$')
    ex = pat.sub(lambda q: '{%s}%s' % (tk, v), ex, count=1) if pat.search(ex) else ex.rstrip('\r\n') + '\r\n{%s}%s\r\n' % (tk, v); nex += 1
out['exp'] = ex; report.append('names %d strings, %d expanded keys' % (len(add), nex))
# ---- descr_character: clone the donor's sub-block of every character type
ch = rd(FILES['char']); n_ch = [0]
def clone_char(mm):
    n_ch[0] += 1; return mm.group(0) + re.sub(r'(?m)^(faction[ \t]+)' + DONOR + r'\b', lambda q: q.group(1) + SLOT, mm.group(0))
ch = re.sub(r'(?ms)^faction[ \t]+' + DONOR + r'[ \t]*\r?\n.*?(?=^faction[ \t]|^type[ \t]|\Z)', clone_char, ch); out['char'] = ch; report.append('descr_character %d blocks' % n_ch[0])
# ---- descr_model_strat
ms = rd(FILES['mstrat']); n_ms = [0]
def clone_tex(mm): n_ms[0] += 1; return mm.group(0) + mm.group(1) + SLOT + mm.group(2) + '\r\n'
ms = re.sub(r'(?m)^(texture[ \t]+)' + DONOR + r'(,[^\r\n]*)\r?\n', lambda mm: mm.group(0) + mm.group(1) + SLOT + mm.group(2) + '\r\n', ms); out['mstrat'] = ms
report.append('descr_model_strat %d texture lines' % len(re.findall(r'(?m)^texture[ \t]+' + DONOR + r',', rd(FILES['mstrat']))))
# ---- faction standing lists
sd = rd(FILES['stand']); n_sd = [0]
def addlist(mm): n_sd[0] += 1; return mm.group(1) + ', ' + SLOT
sd = '\r\n'.join(re.sub(r'(factions \{[^}]*?\b' + DONOR + r')\b(?!_)', addlist, l) if 'factions {' in l else l for l in sd.split('\r\n')); out['stand'] = sd; report.append('faction_standing %d lists' % n_sd[0])
# ---- sound / music / lbc / offmap / movies
acc = rd(FILES['acc']); out['acc'] = re.sub(r'(?m)^(\s*factions [^\r\n]*\b' + DONOR + r')\b', r'\1, ' + SLOT, acc, count=1)
mu = rd(FILES['music']); out['music'] = re.sub(r'(?m)^(factions [^\r\n]*\b' + DONOR + r')\b', r'\1 ' + SLOT, mu, count=1)
sdb = rd(FILES['sdb']); out['sdb'] = re.sub(r'([ \t]*)<Faction>' + DONOR + r'</Faction>\r?\n', lambda mm: mm.group(0) + mm.group(1) + '<Faction>' + SLOT + '</Faction>\r\n', sdb)
lbc = rd(FILES['lbc']); lm = re.search(r'(?ms)^faction ' + DONOR + r'\r?\n.*?(?=^faction |\Z)', lbc); out['lbc'] = lbc[:lm.end()] + lm.group(0).replace('faction ' + DONOR, 'faction ' + SLOT) + lbc[lm.end():]
off = rd(FILES['off']); om = re.search(r'(?ms)^[ \t]*faction ' + DONOR + r'\r?\n[ \t]*\{.*?\}\r?\n', off); out['off'] = off[:om.end()] + '\r\n' + om.group(0).replace('faction ' + DONOR, 'faction ' + SLOT) + off[om.end():]
mt = rd(FILES['mt']); out['mt'] = re.sub(r'(?ms)([ \t]*)<faction name="' + DONOR + r'">.*?</faction>\r?\n', lambda mm: mm.group(0) + mm.group(0).replace('name="' + DONOR + '"', 'name="' + SLOT + '"'), mt)
fm = rd(FILES['fm']); out['fm'] = re.sub(r'(?ms)([ \t]*)<faction>\s*<name>' + DONOR + r'</name>.*?</faction>\r?\n', lambda mm: mm.group(0) + '\r\n' + mm.group(0).replace('<name>' + DONOR, '<name>' + SLOT), fm, count=1)
win = rd(FILES['win']); i = win.index('slave\r\nhold_regions')
out['win'] = win[:i] + '%s\r\nhold_regions Mecca_Province Medina_Province Tayma_Province Baghdad_Province Damascus_Province Jerusalem_Province Cairo_Province Mosul_Province \r\ntake_regions 40\r\nshort_campaign hold_regions Astrakhan_Province Sarkel_Province \r\ntake_regions 20\r\n\r\n' % SLOT + win[i:]
report.append('sounds/music/lbc/offmap/movies/win conditions')
# ---- files
copies = []
def cp(src, dst): copies.append((src, dst))
for sub, pat in (('banners\\textures', ['faction_banner_%s.texture', 'faction_banner_%s_trans.texture', 'royal_banner_%s.texture']),
                 ('menu\\symbols\\fe_buttons_24', ['symbol24_%s.tga', 'symbol24_%s_grey.tga', 'symbol24_%s_roll.tga', 'symbol24_%s_select.tga']),
                 ('menu\\symbols\\fe_buttons_48', ['symbol48_%s.tga', 'symbol48_%s_grey.tga', 'symbol48_%s_roll.tga', 'symbol48_%s_select.tga']),
                 ('menu\\symbols\\fe_symbols_80', ['%s.tga']), ('menu\\symbols\\fe_faction_units', ['%s.tga']), ('ui\\faction_symbols', ['%s.tga']),
                 ('ui\\captain banners', ['captain_card_%s.tga', 'captain_card_%s_rebel.tga', 'captain_portrait_%s.tga', 'captain_portrait_%s_rebel.tga']), ('ui\\captain banners\\dead', ['captain_card_%s.tga']),
                 ('models_strat\\textures', ['#banner_symbol_%s.tga', '#banner_symbol_%s.tga.dds'])):
    for p in pat:
        s_ = SS + '\\' + sub + '\\' + p % DONOR
        if os.path.exists(s_): cp(s_, SS + '\\' + sub + '\\' + p % SLOT)
        else: report.append('no donor file: ' + sub + '\\' + p % DONOR)
for ext in ('.tga', '.tga.dds'):
    a_ = SS + r'\models_strat	extures\#banner_symbol_' + DONOR_SYM + ext
    if os.path.exists(a_): cp(a_, SS + r'\models_strat	extures\#banner_symbol_' + SLOT + ext)
cas_src = SS + r'\models_strat\symbol_' + DONOR_SYM + '.CAS'
if not os.path.exists(cas_src): cas_src = SS + r'\models_strat\symbol_' + DONOR_SYM + '.cas'
print('\n'.join('  ' + r for r in report)); print('files to copy:', len(copies), '+ strat flag', os.path.basename(cas_src))
if not APPLY: print('[DRY RUN]'); sys.exit(0)
os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if not os.path.exists(SNAP + '\\' + k): shutil.copy(p, SNAP + '\\' + k)
enc16 = {'names', 'exp'}
for k, t in out.items():
    if k in enc16: open(FILES[k], 'wb').write(b'\xff\xfe' + t.encode('utf-16-le'))
    else: open(FILES[k], 'wb').write(t.encode('latin-1'))
added = []
for s_, d_ in copies:
    if not os.path.exists(d_): shutil.copy(s_, d_); added.append(d_)
flag = SS + r'\models_strat\symbol_' + SLOT + '.cas'
cb = open(cas_src, 'rb').read(); cb = re.sub(rb'(?i)' + DONOR_SYM.encode(), SLOT.encode(), cb); open(flag, 'wb').write(cb); added.append(flag)
open(ADDED, 'w', encoding='utf-8').write('\n'.join(added))
for b in BINS:
    if os.path.exists(b): os.remove(b)
print('APPLIED: %d files written, %d files added' % (len(out), len(added)))
