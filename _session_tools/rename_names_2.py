"""Second batch of faction/unit display renames (text only; no slot / unit type / dictionary-key changes).

 1. Eriador (slot `eriador`, EMT_ERIADOR_*):  Arnor / Arnorian -> Eriador   ("Grand Duchy of Arnor" -> "Grand Duchy of Eriador")
 2. Dominion of the North (slot `dominion`):  -> "Angmar"; people = Angmarim; every Teutonic Order leftover in EMT_*_DOMINION
    -> Angmar / Angmarim; every other "Dominion of the North" in the text files -> Angmar.
 3. Units owned only by `dominion` (+ slave): prefixed "Angmarim " unless already; "Angmar Cannon" -> "Angmarim Cannon".
    Shared units (Hillmen, Snow Trolls, Witch-Knights, ...) are left alone.
 Also updates the generator scripts / README so a re-run of those does not bring the old names back.

Usage: python -I rename_names_2.py [--apply] [--restore]   (backup: data/_backup_names_2026-11-11/, text .strings.bin deleted on write)
"""
import datetime, os, re, shutil, sys

sys.stdout.reconfigure(encoding='utf-8')  # python -I ignores PYTHONIOENCODING; names contain û/â
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rename_lib import SS, TXT, read_text, write_text, edu_units  # noqa: E402

MOD = os.path.dirname(HERE)
BAK = os.path.join(SS, '_backup_names_2026-11-11')
TEXT_FILES = ['expanded.txt', 'export_units.txt', 'export_ancillaries.txt', 'export_vnvs.txt', 'historic_events.txt', 'campaign_descriptions.txt']
SRC_FILES = [  # (path relative to MOD, [(old, new), ...])
    ('_session_tools/dcfac_config.py', [("label='Dominion of the North'", "label='Angmar'")]),
    ('_session_tools/dc_campaign.py', [("name='Dominion of the North'", "name='Angmar'")]),
    ('_session_tools/gen_events.py', [("The Dominion of the North's soldiers", "Angmar's soldiers")]),
    ('_session_tools/gen_arrivals.py', [("Dominion of the North", "Angmar")]),
    ('_session_tools/diplomacy.py', [("Dominion of the North", "Angmar")]),
    ('_session_tools/unit_models/install_gunmen.py', [("of the Dominion of the North", "of Angmar")]),
    ('script/ss63/schedule.nut', [('title = "Dominion of the North"', 'title = "Angmar"')]),
    ('README.md', [("| Grand Duchy of Arnor | `eriador` |", "| Grand Duchy of Eriador | `eriador` |"),
                   ("| Dominion of the North | `dominion` |", "| Angmar | `dominion` |"),
                   ("Grand Duchy of Arnor, Thorns, Dominion", "Grand Duchy of Eriador, Thorns, Angmar"),
                   ("Thorns, Adunaim, Dominion of the North, dwarf", "Thorns, Adunaim, Angmar, dwarf"),
                   ("| Dominion of the North / Empire of Adunaim arrive", "| Angmar / Empire of Adunaim arrive")]),
]

# ---- Eriador ---------------------------------------------------------------------------
ERIADOR_EXACT = {'ERIADOR': 'Grand Duchy of Eriador', 'EMT_ERIADOR_PRIEST_2': 'Eriador Loremaster'}   # PRIEST_2 was "Gondor Loremaster"
ERIADOR_SUBS = [(r'\ban army of the Arnor\b', 'an army of Eriador'), (r'\ban army of Arnor\b', 'an army of Eriador'),
                (r'\ba Arnorian navy', 'an Eriador navy'), (r'\ba Arnor navy', 'an Eriador navy'),
                (r'\bthe Arnor\b', 'Eriador'), (r'\bArnorian\b', 'Eriador'), (r'\bArnor\b', 'Eriador')]
ERI_KEY = re.compile(r'(^|_)ERIADOR(_|$)')

# ---- Dominion -> Angmar ----------------------------------------------------------------
DOM_EXACT = {
    'DOMINION': 'Angmar',
    'EMT_DOMINION_NAMED_CHARACTER_1': 'Angmarim Faction Heir',
    'EMT_VICTORY_DOMINION': 'The Angmarim are Victorious',
    'EMT_YOUR_FORCES_AMBUSH_ARMY_DOMINION': 'Your forces ambush an army of Angmar',
    'EMT_YOUR_FORCES_AMBUSHED_ARMY_DOMINION': 'Your forces are ambushed by an army of Angmar',
    'EMT_YOUR_FORCES_ATTACK_ARMY_DOMINION': 'Your forces attack an army of Angmar',
    'EMT_YOUR_FORCES_ATTACK_NAVY_DOMINION': 'Your forces attack an Angmarim navy',
    'EMT_YOUR_FORCES_ATTACKED_ARMY_DOMINION': 'Your forces are attacked by an army of Angmar',
    'EMT_YOUR_FORCES_ATTACKED_NAVY_DOMINION': 'Your forces are attacked by an Angmarim navy',
    'IMPERIAL_CAMPAIGN_DOMINION_TITLE': 'Angmar',      # was "The Teutonic Order"; the DESCR prose still needs a rewrite
}
DOM_SUBS = [(r"\b[Tt]he mighty Dominion of the North", 'mighty Angmar'), (r"\b[Tt]he Dominion of the North's", "Angmar's"),
            (r"\b[Tt]he Dominion of the North", 'Angmar'), (r"Dominion of the North", 'Angmar')]


# ---- Thorns: naming by tier (user, 2026-11-11): militia = Thornland (was Dorwinion until 2026-11-16, see
# lore_text_pass.py), professional = Thorn, noble/leader = Vintner Court.
# Avari / Moriquendi keep their people names (they are to become mercenary-only, see the recruitment work).
THORNS_UNITS = {   # EDU type -> (expected current name, new name)
    'Vineyard Levies':   ('Vineyard Levies', 'Thornland Levies'),
    'Vineyard Bowmen':   ('Vineyard Bowmen', 'Thornland Bowmen'),
    'Privateer Cavalry': ('Privateer Cavalry', 'Thorn Privateers'),
    'Regent Spearguard': ('Regent Spearguard', 'Vintner Court Spearguard'),
    'Regent Axeguard':   ('Regent Axeguard', 'Vintner Court Axeguard'),
    'Regent Bowguard':   ('Regent Bowguard', 'Vintner Court Bowguard'),
    'High Paladins':     ('High Paladins', 'Vintner Court High Paladins'),
}
THORNS_EXACT = {   # leftover Novgorod wording
    'EMT_THORNS_PRIEST_3': 'Thorns Patriarch',
    'EMT_VICTORY_THORNS': 'The Tsardom of Thorns is Victorious',
    'EMT_YOUR_FORCES_AMBUSH_ARMY_THORNS': 'Your forces ambush an army of Thorns',
    'EMT_YOUR_FORCES_AMBUSHED_ARMY_THORNS': 'Your forces are ambushed by an army of Thorns',
    'EMT_YOUR_FORCES_ATTACK_ARMY_THORNS': 'Your forces attack an army of Thorns',
    'EMT_YOUR_FORCES_ATTACK_NAVY_THORNS': 'Your forces attack a navy of Thorns',
    'EMT_YOUR_FORCES_ATTACKED_ARMY_THORNS': 'Your forces are attacked by an army of Thorns',
    'EMT_YOUR_FORCES_ATTACKED_NAVY_THORNS': 'Your forces are attacked by a navy of Thorns',
}


def thorns_dict_keys():
    """dictionary key -> new name (display text is checked against the expected old name)."""
    eu = edu_units()
    return {eu[t]['dict']: v for t, v in THORNS_UNITS.items() if t in eu and eu[t]['dict']}


def unit_renames():
    """dictionary key -> new name for units owned only by dominion (+ slave)."""
    out = {}
    for t, u in edu_units().items():
        own = [o for o in u['owners'] if o != 'slave']
        if own == ['dominion'] and u['dict']:
            out[u['dict']] = t
    return out


def main():
    apply_ = '--apply' in sys.argv
    if '--restore' in sys.argv:
        for f in os.listdir(BAK):
            shutil.copy(os.path.join(BAK, f), os.path.join(TXT, f)) if f.endswith(('.txt', '.bin')) else None
        print('restored text files from', BAK); return
    report, newtext = [], {}
    dom_units = unit_renames()
    thorns_keys = thorns_dict_keys()
    for fn in TEXT_FILES:
        text, enc = read_text(fn)
        out = []
        for ln in text.split('\n'):
            m = re.match(r'\{([^}]+)\}(.*?)(\r?)$', ln)
            if m:
                k, v, cr = m.groups(); new = v
                if k in ERIADOR_EXACT: new = ERIADOR_EXACT[k]
                elif k in DOM_EXACT: new = DOM_EXACT[k]
                elif k in THORNS_EXACT: new = THORNS_EXACT[k]
                elif fn == 'export_units.txt' and k in thorns_keys and v.strip() in (thorns_keys[k][0], thorns_keys[k][1]):
                    new = thorns_keys[k][1]
                else:
                    if ERI_KEY.search(k) and (k.startswith('EMT_') or k.startswith('ERIADOR')):
                        for pat, rep in ERIADOR_SUBS: new = re.sub(pat, rep, new)
                    for pat, rep in DOM_SUBS: new = re.sub(pat, rep, new)
                    if fn == 'export_units.txt' and k in dom_units and not k.endswith(('_descr', '_descr_short')):
                        old = new.strip()
                        if re.match(r'Angmarim\b', old): pass
                        elif old == 'Angmar Cannon': new = 'Angmarim Cannon'
                        else: new = 'Angmarim ' + old
                if new != v:
                    report.append(f'{fn} `{k}`: {v}  ->  {new}'); ln = '{%s}%s%s' % (k, new, cr)
            out.append(ln)
        newtext[fn] = ('\n'.join(out), enc)
    srcs = []
    for rel, subs in SRC_FILES:
        p = os.path.join(MOD, rel)
        raw = open(p, 'rb').read()
        try: t = raw.decode('utf-8'); enc = 'utf-8'
        except UnicodeDecodeError: t = raw.decode('latin-1'); enc = 'latin-1'
        n = 0
        for a, b in subs:
            n += t.count(a); t = t.replace(a, b)
        if n: srcs.append((p, t, enc, n)); report.append(f'{rel}: {n} replacement(s)')
    for r in report: print(' ', r[:230])
    print(f'\n{len(report)} changes ({sum(1 for r in report if r.startswith(tuple(TEXT_FILES)))} text strings)')
    if not apply_:
        print('dry run - pass --apply to write'); return
    os.makedirs(BAK, exist_ok=True)
    for fn in TEXT_FILES:
        for suffix in ('', '.strings.bin'):
            src = os.path.join(TXT, fn + suffix)
            if os.path.exists(src) and not os.path.exists(os.path.join(BAK, fn + suffix)):
                shutil.copy2(src, BAK)
    for fn, (t, enc) in newtext.items(): write_text(fn, t, enc)
    bak_src = os.path.join(BAK, 'src'); os.makedirs(bak_src, exist_ok=True)
    for p, t, enc, n in srcs:
        d = os.path.join(bak_src, os.path.relpath(p, MOD)); os.makedirs(os.path.dirname(d), exist_ok=True)
        if not os.path.exists(d): shutil.copy2(p, d)
        open(p, 'wb').write(t.encode(enc))
    print('written; backup in', BAK)


if __name__ == '__main__':
    main()
