"""Step 6g: unit DESCRIPTIONS (item 5 stage 5c, items 2-4). data/text/export_units.txt, `_descr` and `_descr_short` of
live units only (a unit type in export_descr_unit.txt points at the key).
What it does, in this order:
  1. roster-specific word fixes
       eldar      "Noldor" -> "Eldar"            (the Eldar's own troops were called Noldor; that now reads as the enemy)
       lindon     "Noldor" -> "Elves of Lindon"
       galadhrim  Lothlorien / Lorien -> "the Galadhrim realm"; "Noldor" -> "Galadhrim"
       noldor     "Noldor of Eregion" -> "Noldor of Arthedain", "Eregionian" -> "Noldor", Eregion -> Arthedain
       yrch       "Uruk-hai" / "Uruks" -> "Yrch"
  2. a SENTENCE that names a banished power is removed whole (the rest of the text stays true):
       everywhere        Sauron, the Dark Lord, the Eye, Nazgul, Ringwraiths, Witch-king, Khamul, Saruman, Isengard, Orthanc,
                         White Hand, the Great Evil, Tolkien deities (Melkor, Morgoth, Valar, Elbereth, Eru, Mahal, Aule, Orome)
       rosters that do not live in Middle-earth   also Mordor, Barad-dur, Morannon, Morgul, Gorgoroth, Dol Guldur, Lorien
  3. on rosters that do not live in Middle-earth, "in / of Middle-earth" -> "in / of the known world"
  4. a description left with almost nothing falls back to the short description, or to "<class> of <people>."
usage: python step6g_descriptions.py [--apply] [--show N]"""
import os, re, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from textedit import set_values, read_map
import unit_names as U

APPLY = '--apply' in sys.argv
SHOW = int(sys.argv[sys.argv.index('--show') + 1]) if '--show' in sys.argv else 0
# Review fix 2026-12-04: the names are matched in ANY letter case ("REQUIRES ISENGARD", "their dark lord") and the list
# knows the epithets (the White Wizard, the Istari, the One Ring, the banner of the eye) and more Valar.
ALWAYS = (r'(?i:Sauron|Dark Lord|Lidless|Great Eye|banner of the eye|Nazg|N[áa]zgul|Ringwraith|Witch[ -]?king|Kham[uû]l|'
          r'Saruman|Isengard|Orthanc|White[ -]Hand|White Wizard|Curun[ií]r|\bIstar(?:i)?\b|One Ring|War of the Ring|Great Evil|'
          r'Melkor|Morgoth|Elbereth|Il[uú]vatar|\bMahal\b|\bAul[eë]\b|Orom[eë]|Manw[eë]|Mandos|Tulkas|Yavanna|Nienna)|'
          r'\bthe Eye\b|\b[Tt]he Nine\b|\bValar?\b|\bEru\b|\bUlmo\b|\bVarda\b')
NOT_ME = r'(?i:Mordor|Barad[- ]d[uû]r|Morannon|Morgul|Gorgoroth|Guldur|L[oó]rien|Lothl)|Golden Wood'
# word fixes for every roster (after the unit's own old name was replaced by its new one)
EVERYWHERE = [(r'\b[Tt]he Witch-Realm\b', 'Angmar'), (r'Witch-Realm', 'Angmar'), (r'the Evil bidding', "their master's bidding")]
ME_HOME = U.ME_HOME
WORDS = {
    'eldar': [(r'[ÑN]oldorin', 'Eldar'), (r'[ÑN]oldor', 'Eldar')],
    'lindon': [(r'[ÑN]oldorin', 'High-elven'), (r'[ÑN]oldor of Eregion', 'High Elves'), (r'[ÑN]oldor', 'High Elves')],
    'galadhrim': [(r' ?\((?:Sindarin|Quenya)[^)]*\)', ''), (r"(Lothl[oó]rien|L[oó]rien)'s", "the Galadhrim realm's"),
                  (r'\bof (?:the )?(?:Lothl[oó]rien|L[oó]rien)\b', 'of the Galadhrim'),
                  (r'(?:Lothl[oó]rien|L[oó]rien) (?=[a-z])', 'Galadhrim '), (r'Lothl[oó]rien|L[oó]rien', 'the Galadhrim realm'),
                  (r'the Golden Wood', 'the golden woods'), (r'[ÑN]oldorin', 'High-elven'), (r'[ÑN]oldor', 'High Elves')],
    'noldor': [(r'[ÑN]oldor of Eregion', 'Noldor of Arthedain'), (r'Eregionian', 'Noldor'), (r'Ñoldor', 'Noldor'),
               (r'Eregion', 'Arthedain')],
    'yrch': [(r'Uruk-[Hh]ai', 'Yrch'), (r'\b[Uu]ruks\b', 'Yrch')],
}
CLASS = {('infantry', 'light'): 'Light infantry', ('infantry', 'heavy'): 'Heavy infantry', ('infantry', 'missile'): 'Missile infantry',
         ('infantry', 'spearmen'): 'Spearmen', ('cavalry', 'light'): 'Light cavalry', ('cavalry', 'heavy'): 'Heavy cavalry',
         ('cavalry', 'missile'): 'Missile cavalry', ('cavalry', 'spearmen'): 'Lancers', ('siege', 'missile'): 'Artillery',
         ('handler', 'light'): 'Beast handlers', ('ship', 'light'): 'Warship', ('ship', 'heavy'): 'Warship'}
PEOPLE = read_map(os.path.join(TEXT, 'expanded.txt'))
THE = {'Galadhrim', 'Eldar', 'Undead', 'Hell Host', 'Sindar', 'Yrch', 'Goblins', 'Uruks', 'Ondonti', 'Forest Hordes', 'Adunaim',
       'Svartálfar', 'Imperium', 'Tanarukk', 'Noldor', 'Scros', 'Duergar', 'Variags'}
# hand-written repairs of openings that sentence removal left dangling: key -> [(text in the cleaned value, replacement)]
_LOC = ('It’s located in the northwestern fork of the Hithaeglir, and founded there for the sole purpose of weakening the '
        'Kingdom of Arnor. ')
_CAPT = 'Never able to be truly defeated, they are not easily harmed by any weapon, but the harm they bring is immeasurable.'
_GUARD = ('This force now stands as', 'These riders in black plate stand as')
OVERRIDES = {
    'NE_Culverin_descr': [('It is a fearsome siege weapon, first used at the battle of Helms Deep. It utilises',
                           'The mine is a fearsome siege weapon. It utilises')],
    'Hasharii_descr': [('They use only the most agile', 'The Hasharii take only the most agile')],
    'Dismounted_Nazgul_descr_short': [(_CAPT, 'Hooded captains in black who march to war on foot. They are not easily harmed by any '
                                              'weapon, and the harm they bring is immeasurable.')],
    'Mounted_Nazgul_descr_short': [(_CAPT, 'Hooded captains in black who ride horses as dark as themselves. They are not easily '
                                           'harmed by any weapon, and the harm they bring is immeasurable.')],
    'Nimrodel_Rangers_descr': [('They were never able to make their voyage as Nirmodel was slain crossing the White Mountains.',
                                'The Elf-lord Amroth and his beloved Nimrodel were never able to make their voyage west, for '
                                'Nimrodel was lost crossing the White Mountains.')],
    'Northguard_descr': [('Those loyalist few march to war in fiercesome battalions. Each is armoured with heavy black armour forged '
                          'in the style of Angmar of old and they will see his glorious task be done!',
                          'The Northguard are the loyal few of Angmar, and they march to war in fearsome battalions. Each wears '
                          'heavy black armour forged in the style of Angmar of old.')],
    'Carn_Dum_Guardians_descr': [_GUARD],
    'me_carn_dum_guardians_descr': [_GUARD],
    'me_black_numenorians_wargs_descr': [('the iron fist of the Temple Ward', 'the iron fist of the Black Guard'),
                                         ('warriors of the Temple Ward are', 'warriors of the Black Guard are'),
                                         ('\\n\\nTEMPLE WARD RECRUITMENT LOCATIONS ONLY', '')],
    'me_gorgoroth_beast_descr': [('These rumours have been unfounded yet they continue. Whilst these beasts act more like cattle and '
                                  'are at their happiest grazing on the grasslands of Nurn, they can whipped',
                                  'These great beasts act more like cattle and are happiest when grazing on open grassland, but '
                                  'they can be whipped')],
    'me_mounted_nazg_hai_descr': [('They are well-adapted', 'The best and most disciplined of the Yrch ride armoured wolves, swing '
                                   'cleavers and wear heavy armour as they charge headlong into the enemy ranks. They are '
                                   'well-adapted')],
    'me_uruk_overseers_descr': [('These Uruks who were now designated as the hand of the chieftain were dubbed their overeers, used',
                                 'The biggest warriors of the tribe are named the hand of the chieftain and serve as his overseers, '
                                 'used')],
    'me_witch_realm_marauders_descr': [(_LOC, ''), ('Angmar Hammerguard are', 'The Rhudaur Black Hammerguard are')],
    'me_witch_realm_defenders_descr': [(_LOC, ''), ('Angmar Pikemen wield', 'The Rhudaur Black Pikeguard wield')],
    'me_khamuls_mounted_shadowguard_descr': [(_LOC, '')],
    'me_khamuls_shadowguard_descr': [('Since the Shadow has once again fallen on the Hill of Sorcery a new evil now threatens the '
                                      'surrounding lands of the Free Peoples. ',
                                      'The Shadowguard are picked warriors of Rhûn who serve its darkest lords. ')],
}
PRON = re.compile(r'\b(He|he|him|Him|his|His|She|she|her|Her)\b')
CONN = re.compile(r'^(However|Still|Thus|Therefore|Yet|Nevertheless|Nonetheless|Moreover|Furthermore|Indeed|Hence|And so|So|But|And because of that|Because of that|And),? ')
START = re.compile(r'^(It|This|These|Those|That|Such|Because of that|Now|Then|Also|Instead|Some|Others)\b')
DANG = []          # (key, removed sentence, the kept sentence that follows it) for --dangling
P = os.path.join(TEXT, 'export_units.txt')
T = {k.lower(): (k, v) for k, v, _ in text_entries(P)}
units = U.load_units()
# the texts from before the migration: the unit's OLD shown name (a description that still calls the unit by it is
# rewritten to the new name) and the original leading blanks of each value
BK = {k.lower(): v for k, v, _ in text_entries(os.path.join(BACKUP, 'data', 'text', 'export_units.txt'))}


def clean(v, ban, mid, tag=''):
    """Remove whole sentences that match `ban`; paragraphs are separated by the two characters backslash + n."""
    lead = re.match(r'(?:\\n)*', v).group(0)
    paras = []
    for para in re.split(r'\\n', v[len(lead):]):
        keep, dropped = [], False
        for s in re.split(r'(?<=[.!?])\s+', para.strip()):
            if not s:
                continue
            if ban.search(s) or (dropped and PRON.search(s)):      # a sentence that leans on the removed one goes too
                dropped = True
                last = s
                continue
            if dropped:                                            # no dangling connector after a removed sentence
                s2 = CONN.sub('', s)
                s = s2[:1].upper() + s2[1:]
                if START.match(s):
                    DANG.append((tag, last, s))
            dropped = False
            keep.append(s)
        paras.append(' '.join(keep))
    out, prev_empty = [], False
    for p in paras:                                   # drop paragraphs that became empty, keep single blank lines
        if p or not prev_empty:
            out.append(p)
        prev_empty = not p
    while out and not out[-1]:
        out.pop()
    while out and not out[0]:
        out.pop(0)
    t = lead + '\\n'.join(out)
    if mid:
        t = re.sub(r'\b(in|of|across|throughout|from) (?:all of |all )?Middle[- ][Ee]arth', r'\1 the known world', t)
        t = re.sub(r'Middle[- ][Ee]arth', 'the world', t)
    return t


V, stats, samples = {}, collections.Counter(), []
for u in units:
    own = u['real']
    me = bool(own) and set(own) <= ME_HOME
    cwonly = not own
    ban = re.compile(ALWAYS if (me or cwonly) else ALWAYS + '|' + NOT_ME)
    fixes = []
    for o in own:
        fixes += WORDS.get(o, [])
    who = PEOPLE.get(own[0].upper(), '') if len(own) == 1 else ''
    if who in THE:
        who = 'the ' + who
    generic = CLASS.get((u['cat'], u['cls']), 'Warriors') + (f' of {who}.' if who else '.')
    short_key = (u['dict'] + '_descr_short').lower()
    long_key = (u['dict'] + '_descr').lower()
    new_short = None
    for key in (short_key, long_key):
        if key not in T or T[key][0] in V:
            continue
        k, v = T[key]
        src = BK.get(key, v)                     # always derived from the ORIGINAL text, so reruns and rule changes are safe
        n = src
        for a, b in fixes:
            n = re.sub(a, b, n)
        old_name = BK.get(u['dict'].lower(), '').strip()
        if u['key'] and len(old_name) > 5 and old_name != u['name'] and old_name not in u['name']:
            n2 = re.sub(r'(?<![\w-])' + re.escape(old_name) + r'(?![\w-])', lambda m: u['name'], n)
            if n2 != n:
                stats['old unit name -> new'] += 1
                n = n2
        for a, b in EVERYWHERE:
            n = re.sub(a, b, n)
        if n.startswith(' ') and not src.startswith(' '):          # a word fix must not leave a leading blank
            n = n.lstrip(' ')
        if ban.search(n) or (not me and not cwonly and re.search(r'Middle[- ][Ee]arth', n)):
            n = clean(n, ban, mid=not me and not cwonly, tag=k)
            paras = [x for x in re.split(r'\\n', n) if x.strip()]
            req = [x.strip() for x in paras if x.strip().startswith('REQUIRES')]       # gameplay line: always kept
            body = ' '.join(x.strip() for x in paras if not x.strip().startswith('REQUIRES'))
            tail = ''.join('\\n\\n' + x for x in req)
            if key == short_key and len(body) < 12:
                n = generic + tail
                stats['short -> generic'] += 1
            elif key == long_key and len(body) < 60:
                sh = new_short if new_short is not None else T.get(short_key, ('', ''))[1]
                sh = re.split(r'\\n', sh.strip())[0].strip()
                n = '\\n\\n' + (sh if sh and not ban.search(sh) else generic) + tail
                stats['long -> short text'] += 1
        for a, b in OVERRIDES.get(k, []):
            assert a in n, ('override does not match', k, a)
            n = n.replace(a, b)
        if key == short_key:
            new_short = n
        if n != v:
            V[k] = n
            stats['short changed' if key == short_key else 'long changed'] += 1
            samples.append((','.join(own) or 'cw', k, v, n))
# keys no unit uses any more (old copies): the same sentence removal, so no banished word stays anywhere in the file
live_keys = {(u['dict'] + s).lower() for u in units for s in ('_descr', '_descr_short')}
dead_ban = re.compile(ALWAYS)
for key, (k, v) in T.items():
    if key in live_keys or k in V or not key.endswith(('_descr', '_descr_short')) or not dead_ban.search(BK.get(key, v) + v):
        continue
    n = clean(BK.get(key, v), dead_ban, mid=False)
    if len(re.sub(r'\\n', '', n).strip()) < 12:
        n = 'Warriors.'
    if n != v:
        V[k] = n
        stats['unused key cleaned'] += 1
print(dict(stats))
set_values(P, V, apply=APPLY)
if '--dangling' in sys.argv:
    for tag, a, b in DANG:
        print('==', tag)
        print('   REMOVED:', a[:240])
        print('   NEXT   :', b[:240])
    print('dangling candidates', len(DANG))
for own, k, v, n in samples[:SHOW] if SHOW > 0 else []:
    print('==', own, k)
    print('  WAS:', v[:700])
    print('  NOW:', n[:700])
left = collections.Counter()
allban = re.compile(ALWAYS)
for u in units:
    for suf in ('_descr', '_descr_short'):
        key = (u['dict'] + suf).lower()
        if key in T:
            v = V.get(T[key][0], T[key][1])
            if allban.search(v):
                left[allban.search(v).group(0)] += 1
print('banished words left in live descriptions:', dict(left))
print('applied' if APPLY else 'dry run')
