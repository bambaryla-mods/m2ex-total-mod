"""Planning aid (2026-11-23): MEDM_1185 units by real faction, for the native-school redesign.
Writes docs/features/2026-11-23-medm-native-units.md with
  1. units unique to one real faction:  Real Faction | Unit | Role
  2. units shared by several factions:   Unit | Role | Factions
Units are grouped by DISPLAY name (MEDM has many per-faction copies of one unit under typo'd type names).
Ships, siege engines and animal handlers are left out. † = no recruit_pool line in MEDM's EDB."""
import os, re, sys
from collections import defaultdict

GAME = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War"
MD = os.path.join(GAME, "UnitLibrary", "MEDM_1185", "data")
OUT = os.path.join(GAME, "mods", "SS6.3", "docs", "features", "2026-11-23-medm-native-units.md")

FAC = {"venice": "Venice", "sicily": "Sicily", "milan": "Abbasids", "papal_states": "Papal States", "denmark": "Denmark",
       "egypt": "Ayyubids", "scotland": "Scotland", "cumans": "Kipchaks", "mongols": "Khwarazm", "turks": "Volga Bulgharia",
       "france": "France", "hre": "HRE", "england": "Angevin England", "portugal": "Milan", "poland": "Poland",
       "byzantium": "Byzantium", "moors": "Almohads", "russia": "Pskov", "spain": "León-Castile", "hungary": "Hungary",
       "aragon": "Aragon", "lithuania": "Lithuania", "kievan_rus": "Kievan Rus", "teutonic_order": "Serbia",
       "timurids": "Georgia", "norway": "Norway", "jerusalem": "Jerusalem", "kwarezm": "Bulgaria", "rum": "Rum",
       "pisa": "Cilicia", "ptgl": "Portugal", "vlad": "Vladimir-Suzdal", "toul": "Toulouse"}

# user 2026-11-23: Turkey / Middle East / Arabia were eaten by the undead before the campaign, so drop by HOMELAND.
# Borderline kept by the user: Almohads, Cilicia, Jerusalem.
DROP_FACS = {"Abbasids", "Ayyubids", "Rum", "Papal States"}  # Papal States: user 'need to go'
DROP_UNIT = re.compile(r"hashashi|mutatawwi|kwarizmian mercenaries"  # user: 'sound pretty random'
                       r"|nubia|sudan|makuria", re.I)  # user: Nubia / Sudan don't exist in this world (Makuria = Nubian kingdom)
PARK_FACS = {"Poland"}  # user: we already have Poland - PARKED (not removed), they have ideas for it
dropped, parked = [], defaultdict(set)

# Native-school regions (realm_data.nut region clusters). User 2026-11-23: originally big nations get 2 NEIGHBOURING
# regions, small ones 1 (Scotland 1, England 1, Byzantium 2). Which nations count as big = Claude's proposal.
NATIVE_REGIONS = {
    "Byzantium": ["Thrace", "Macedonia"], "HRE": ["Franconia"], "France": ["Champagne", "Burgundy"],
    "Almohads": ["Morocco", "Maghreb"], "Khwarazm": ["Khorezm", "Transoxiana"], "Kipchaks": ["Wild Fields"],
    "Angevin England": ["Wessex"], "Scotland": ["Scotland"], "Denmark": ["Denmark"], "Norway": ["Norway"],
    "Milan": ["Milano"], "Venice": ["Emilia-Romagna"], "Sicily": ["Sicily"], "León-Castile": ["Leon"], "Aragon": ["Aragon"],
    "Portugal": ["Portugal"], "Toulouse": ["Occitania"], "Hungary": ["Hungary"], "Serbia": ["Serbia"],
    "Bulgaria": ["Bulgaria"], "Pskov": ["Novgorod"], "Kievan Rus": ["Ukraine"], "Vladimir-Suzdal": ["Muscovy"],
    "Lithuania": ["Lithuania"], "Volga Bulgharia": ["Tatarstan"], "Georgia": ["Georgia"], "Cilicia": ["Cappadocia"],
    "Jerusalem": ["Judea"],
}
NATIVE_NOTES = {
    "Pskov": "MEDM's Novgorod slot (russia), renamed Pskov by the user; Pskov is one of the region's provinces",
    "Venice": "regional batch 2026-11-29: Emilia-Romagna (Venice, Aquileia) - Dalmatia went to the Croatian nation, Swabia (now Bavaria) and Crimea to the Bavarian and Tatar nations",
    "Vladimir-Suzdal": "no Vladimir province on the map; Muscovy (Moscow, Ryazan) was Vladimir-Suzdal land",
    "Kipchaks": "MEDM's Kipchaks are the western Cumans of the Pontic steppe, not the Kazakh 'Kipchak Steppe' region",
    "Cilicia": "Cilicia proper is Adana, inside Cappadocia",
    "León-Castile": "New Castile (Madrid, Burgos) is the alternative",
}

rd = lambda p, enc="latin-1": open(p, encoding=enc, errors="replace").read()
edu = rd(os.path.join(MD, "export_descr_unit.txt"))
edb = rd(os.path.join(MD, "export_descr_buildings.txt"))
names = {}
for m in re.finditer(r'\{([^}]+)\}([^\r\n]*)', rd(os.path.join(MD, "text", "export_units.txt"), "utf-16")):
    k = m.group(1).strip().lower()
    if not k.endswith(("_descr", "_descr_short")) and k not in names:
        names[k] = m.group(2).strip()
recruitable = {m.group(1).lower() for m in re.finditer(r'recruit_pool\s+"([^"]+)"', edb)}


def role(b, disp):
    g = lambda k: (re.search(r'(?m)^%s\s+([^;\r\n]*)' % k, b) or [None, ''])[1].strip()
    cat, cls = g('category'), g('class')
    attrs = g('attributes').lower()
    pri = [x.strip().lower() for x in g('stat_pri').split(',')]
    arm = int((g('stat_pri_armour').split(',') or ['0'])[0] or 0)
    chg = int(pri[1]) if len(pri) > 1 and pri[1].isdigit() else 0
    proj = pri[2] if len(pri) > 2 else 'no'
    snd = pri[8] if len(pri) > 8 else ''
    n = disp.lower()
    missile = None
    if proj != 'no':
        missile = ('Crossbowmen' if 'crossbow' in proj or 'xbow' in proj else
                   'Gunners' if any(k in proj for k in ('arquebus', 'gun', 'musket', 'pistol', 'hand')) else
                   'Javelinmen' if 'jav' in proj or 'dart' in proj else
                   'Slingers' if 'sling' in proj else 'Archers')
    bg = ' (bodyguard)' if 'general_unit' in attrs else ''
    if cat == 'cavalry':
        mount = g('mount').lower()
        kind = 'Camel ' if 'camel' in mount else 'Elephant ' if 'elephant' in mount else ''
        if missile:
            return {'Archers': f'{kind}Horse Archers', 'Crossbowmen': 'Mounted Crossbowmen', 'Gunners': 'Mounted Gunners',
                    'Javelinmen': f'{kind}Javelin Cavalry'}.get(missile, f'{kind}Missile Cavalry') + bg
        if cls == 'heavy':
            return f'{kind}Heavy Cavalry' + (' (lance)' if chg >= 10 and snd in ('spear', '') else '') + bg
        return f'{kind}{"Light" if cls in ("light", "skirmish") else "Medium"} Cavalry' + bg
    if cat != 'infantry':
        return None
    weight = 'Heavy' if arm >= 9 or cls == 'heavy' else 'Medium' if arm >= 5 else 'Light'
    if missile:
        if missile in ('Archers', 'Crossbowmen', 'Gunners') and weight == 'Heavy':
            return f'Armoured {missile}' + bg
        return missile + bg
    if 'pike' in attrs or 'pike' in n:
        return f'{"Heavy " if weight == "Heavy" else ""}Pikemen' + bg
    if any(k in n for k in ('halberd', 'bill', 'guisarm', 'voulge', 'glaive', 'poleax', 'polearm', 'partisan')):
        return f'{weight} Polearms' + bg
    if any(k in n for k in ('two-hand', 'two hand', '2h', 'dvoru', 'zweih', 'verlorene', 'forlorn', 'greatsword')):
        return 'Two-Handed Swordsmen' + bg
    if snd == 'spear' or cls == 'spearmen':
        return f'{weight} Spearmen' + bg
    w = {'axe': 'axe', 'mace': 'mace', 'sword': 'sword', 'knife': 'knife'}.get(snd, 'melee')
    return f'{weight} Infantry ({w})' + bg


groups = defaultdict(lambda: {'facs': set(), 'roles': set(), 'rec': False})
for b in re.split(r'\r?\n(?=type\s)', edu):
    if not b.startswith('type'):
        continue
    dic = (re.search(r'(?m)^dictionary\s+(\S+)', b) or [None, ''])[1]
    ty = re.match(r'type\s+(.*?)\s*$', b.split('\n')[0]).group(1)
    disp = names.get(dic.lower()) or ty
    r = role(b, disp)
    if r is None:
        continue
    own = [x.strip().lower() for x in (re.search(r'(?m)^ownership\s+([^;\r\n]*)', b) or [None, ''])[1].split(',')]
    facs = {FAC[o] for o in own if o in FAC} - DROP_FACS
    if DROP_UNIT.search(disp) or DROP_UNIT.search(r):
        if facs:
            dropped.append(f"{disp} ({', '.join(sorted(facs))})")
        continue
    for pf in facs & PARK_FACS:
        parked[re.sub(r'\s+', ' ', disp).strip()].add((pf, r, ty.lower() in recruitable))
    facs -= PARK_FACS
    if not facs:
        continue
    key = re.sub(r'\s+', ' ', disp).strip()
    G = groups[key]
    G['facs'] |= facs; G['roles'].add(r); G['rec'] |= ty.lower() in recruitable

uniq = sorted(((sorted(G['facs'])[0], k, ' / '.join(sorted(G['roles'])), G['rec']) for k, G in groups.items() if len(G['facs']) == 1))


def role_key(r):
    """User 2026-11-23: within a faction sort by role group, then Light < Medium < Heavy.
    Groups: Infantry, Spearmen, Archers, Crossbows, (other foot missile), Cavalry, Javelin Cavalry, Archer Cavalry."""
    r = r.split(' / ')[0].replace(' (bodyguard)', '')
    w = 2 if r.startswith(('Heavy', 'Armoured')) or 'Two-Handed' in r else 1 if r.startswith('Medium') else 0
    if 'Horse Archers' in r or 'Mounted' in r:
        g = 7
    elif 'Javelin Cavalry' in r:
        g = 6
    elif 'Cavalry' in r:
        g, w = 5, (3 if '(lance)' in r else w)
    elif 'Crossbowmen' in r:
        g = 3
    elif 'Archers' in r:
        g = 2
    elif any(k in r for k in ('Javelinmen', 'Slingers', 'Gunners')):
        g = 4
    elif any(k in r for k in ('Spearmen', 'Pikemen', 'Polearms')):
        g, w = 1, (2 if r == 'Pikemen' else w)
    else:
        g = 0
    return g, w


uniq.sort(key=lambda u: (u[0], role_key(u[2]), u[1]))

# Descriptive names (user 2026-11-23): "<demonym> <weight> <weapon>", e.g. "Almohadi Light Axes", "Toulousian Light Axes".
DEMONYM = {"Almohads": "Almohadi", "Angevin England": "English", "Aragon": "Aragonese", "Bulgaria": "Bulgarian",
           "Byzantium": "Byzantine", "Cilicia": "Cilician", "Denmark": "Danish", "France": "French", "Georgia": "Georgian",
           "HRE": "Imperial", "Hungary": "Hungarian", "Jerusalem": "Outremer", "Khwarazm": "Khwarazmian",
           "Kievan Rus": "Kievan", "Kipchaks": "Kipchak", "León-Castile": "Castilian", "Lithuania": "Lithuanian",
           "Milan": "Milanese", "Norway": "Norse", "Pskov": "Pskovian", "Poland": "Polish", "Portugal": "Portuguese",
           "Scotland": "Scottish", "Serbia": "Serbian", "Sicily": "Sicilian", "Toulouse": "Toulousian",
           "Venice": "Venetian", "Vladimir-Suzdal": "Vladimir", "Volga Bulgharia": "Volga Bulgar"}
WEAPON = {"sword": "Swords", "axe": "Axes", "mace": "Maces", "knife": "Knives", "melee": "Infantry"}


def short_role(r):
    r0 = r.split(' / ')[0]
    guard = r0.endswith('(bodyguard)')
    r0 = r0.replace(' (bodyguard)', '')
    m = re.match(r'(Light|Medium|Heavy) Infantry \((\w+)\)', r0)
    cm = re.match(r'(Camel|Elephant) (Light |Medium |Heavy )?(.*)', r0)
    if cm:  # "Camel Heavy Cavalry" -> "Heavy Camels"
        kind = cm.group(1) + 's'
        rest = cm.group(3)
        s = (f"{(cm.group(2) or '').strip()} {kind}".strip() if rest in ('Cavalry', 'Cavalry (lance)')
             else f"{kind} " + rest.replace('Horse Archers', 'Archers').replace('Javelin Cavalry', 'Javelins'))
    elif m:
        s = f"{m.group(1)} {WEAPON.get(m.group(2), 'Infantry')}"
    elif r0 == 'Two-Handed Swordsmen':
        s = 'Heavy Greatswords'
    elif r0.endswith('Spearmen'):
        s = r0.replace('Spearmen', 'Spears')
    elif r0.endswith('Pikemen'):
        s = 'Heavy Pikes' if r0.startswith('Heavy') else 'Pikes'
    elif r0.endswith('Polearms'):
        s = r0
    elif r0.startswith('Armoured '):
        s = 'Heavy ' + {'Archers': 'Archers', 'Crossbowmen': 'Crossbows', 'Gunners': 'Gunners'}[r0.split()[1]]
    elif r0 in ('Archers', 'Crossbowmen', 'Gunners', 'Javelinmen', 'Slingers'):
        s = {'Archers': 'Archers', 'Crossbowmen': 'Crossbows', 'Gunners': 'Gunners', 'Javelinmen': 'Javelins',
             'Slingers': 'Slingers'}[r0]
    elif 'Cavalry (lance)' in r0:
        s = r0.replace(' Cavalry (lance)', ' Lancers')
    elif r0.endswith('Javelin Cavalry'):
        s = 'Javelin Horse'
    elif r0.endswith('Cavalry'):
        s = r0.replace('Cavalry', 'Horse')
    elif r0 == 'Mounted Crossbowmen':
        s = 'Mounted Crossbows'
    else:
        s = r0
    return s + (' Guard' if guard else '')


def name_units(rows):
    """rows of (faction, medm name, role, recruitable) -> + descriptive name; duplicates numbered I, II, III."""
    base = [f"{DEMONYM.get(f, f)} {short_role(r)}" for f, u, r, rec in rows]
    tot = defaultdict(int)
    for b in base:
        tot[b] += 1
    seen, out = defaultdict(int), []
    for row, b in zip(rows, base):
        seen[b] += 1
        out.append((*row, b + (f" {['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII'][seen[b] - 1]}" if tot[b] > 1 else '')))
    return out
shared = sorted(((k, ' / '.join(sorted(G['roles'])), ', '.join(sorted(G['facs'])), len(G['facs']), G['rec'])
                 for k, G in groups.items() if len(G['facs']) > 1), key=lambda r: (-r[3], r[0]))

RULES = """## Native protectorates: rules (user 2026-11-23)

- **Where:** the native school can be chosen only in the native regions listed in section 3 (2 neighbouring regions for
  originally big nations, 1 for small ones). Everywhere else it is not on offer.
- **How it is chosen:** like any other school. You set foot in the region, choose the school there, and full-region
  rules (elite pool, mercenaries etc.) apply once the whole region is held. In a native region the FIRST option of the
  school choice is "Establish <Nation> Protectorate" (e.g. "Establish Serbian Protectorate").
- **What it gives:** once established, the ONLY units recruitable in that region are that nation's units, from the
  roster still to be built. They can be recruited only in that region.
- **Stats:** paired to the matching CW units (same role and tier), so the protectorate units are mostly flavour.
  The interest is the units unique to a country (section 1).
- **CW school boons and penalties:** native regions do NOT count. They neither join nor break a CW school cluster,
  and never cause a neighbour penalty.
- **Banners:** each protectorate unit carries 3 officer banners:
  1. big banner: its country's historical flag (e.g. Serbia);
  2. big banner: the Europa flag. This flag moves from the Europa Individa units to these CW native units;
  3. small banner: the Polish white/red rectangle.
  The rebuilt Europa Individa units instead carry their source country's big historical flag (a Milan-model unit
  carries Milan's flag).
- **Replaces** the current Native nation units (the 140 Renaissance units, SS63_REN_<NATION>). Those units are
  removed, except the ones the rosters below select. An existing SS6.3 unit on the same model as a selected roster
  unit is kept and folded into that roster.
- **Stats:** each unit takes the AVERAGE of the four CW schools' units of the same role and tier, so no nation is a
  reskinned school and no near-identical copies are needed.
- **Generals:** protectorates do NOT school generals and do NOT rename them. It is a recruitment-only school.
- **Mercenaries in a fully held protectorate region:** the European mixed mercenary units (see the Europa rebuild plan),
  not the nation's own units.
- **Upgrades:** the chevron chain (militia -> professional -> elite at 4 / 7 chevrons) runs inside the nation's own roster,
  e.g. Serbian Light Spears -> Serbian Medium Spears -> Serbian Heavy Spears.
- **Noble Court:** where MEDM's generic General's Bodyguard fills a slot, it stays and is named "<country> Noble Court".

"""
L = ["# Native protectorates: MEDM units by real faction (planning)", "", RULES,
     f"Source: MEDM_1185 export_descr_unit.txt, grouped by display name. Ships, siege and handlers left out. "
     f"Role is derived from category, class, weapon, missile and name, so check it. † = no recruit line in MEDM (custom battle or script only).", "",
     f"## 1. Units unique to one faction ({len(uniq)})", "",
     "Names say nation + weight + weapon (user 2026-11-23), so there is no role column. Duplicates within a nation are "
     "numbered I, II, III. MEDM source = MEDM's in-game name, kept so the model can be found.", "",
     "| Real Faction | Unit | MEDM source |", "|---|---|---|"]
L += [f"| {f} | {nm} | {u}{'' if rec else ' †'} |" for f, u, r, rec, nm in name_units(uniq)]
# user 2026-11-23: from the shared list drop mercenaries (fanatics, crusaders etc.); knightly orders are parked at the end
ORDER = re.compile(r"templar|hospitaller|teutonic|order sergeant|santiago|calatrava|lazarus|sword brethren|montesa", re.I)
MERC = re.compile(r"mercenar|crusader|fanatic|christian volunteer|turkopole|ghazi", re.I)
orders = [s for s in shared if ORDER.search(s[0])]
merc_dropped = [s for s in shared if not ORDER.search(s[0]) and MERC.search(s[0])]
shared = [s for s in shared if not ORDER.search(s[0]) and not MERC.search(s[0])]
L += ["", f"## 2. Units shared between factions ({len(shared)})", "",
      "Mercenaries, crusade and holy-war levies are dropped; knightly orders are parked at the end of the file.", "",
      "| Unit | Role | Factions holding it |", "|---|---|---|"]
L += [f"| {u}{'' if rec else ' †'} | {r} | {fs} ({n}) |" for u, r, fs, n, rec in shared]
# ---- native-school regions, checked against realm_data.nut (names exist, pairs are neighbours) ----
import numpy as np
from PIL import Image
SSD = os.path.join(GAME, "mods", "SS6.3")
rt = open(os.path.join(SSD, "script", "ss63", "realm_data.nut"), encoding="utf-8", errors="replace").read()
CL = {m.group(2): (m.group(1), re.findall(r'"([^"]+)"', m.group(4))) for m in re.finditer(
    r'\{ id = "([^"]+)", name = "([^"]+)", capital = "([^"]+)", provinces = \[([^\]]*)\] \}', rt)}
col, cur = {}, None
for l in open(os.path.join(SSD, "data", "world", "maps", "base", "descr_regions.txt"), encoding="latin-1"):
    l = l.split(';')[0].rstrip()
    if not l.strip():
        continue
    if not l[0].isspace():
        cur = l.strip()
    elif cur and re.fullmatch(r'\d+\s+\d+\s+\d+', l.strip()) and cur not in col.values():
        col[tuple(map(int, l.split()))] = cur
im = np.array(Image.open(os.path.join(SSD, "data", "world", "maps", "base", "map_regions.tga")).convert("RGB")).astype(np.int64)
key = im[:, :, 0] * 65536 + im[:, :, 1] * 256 + im[:, :, 2]
names_cl = list(CL)
p2c = {p: i for i, n in enumerate(names_cl) for p in CL[n][1]}
lab = np.full(key.shape, -1)
for (r_, g_, b_), p in col.items():
    if p in p2c:
        lab[key == r_ * 65536 + g_ * 256 + b_] = p2c[p]
nbr = set()
for a, b in ((lab[:, :-1], lab[:, 1:]), (lab[:-1, :], lab[1:, :])):
    m = (a >= 0) & (b >= 0) & (a != b)
    nbr |= {(names_cl[x], names_cl[y]) for x, y in set(zip(a[m].tolist(), b[m].tolist()))}
# regional batch (2026-11-29) re-homed these four; without its realm restructure (realms area removed) the realm names
# are the old ones again (final review 2026-11-29)
if "Milano" not in CL:
    NATIVE_REGIONS.update({"HRE": ["Franconia", "Swabia"], "Kipchaks": ["Wild Fields", "Crimea"],
                           "Milan": ["Lombardy"], "Venice": ["Dalmatia"]})
used = defaultdict(list)
for f, regs in NATIVE_REGIONS.items():
    for r_ in regs:
        assert r_ in CL, ("no such region", f, r_)
        used[r_].append(f)
    if len(regs) == 2:
        assert (regs[0], regs[1]) in nbr, ("not neighbours", f, regs)
assert all(len(v) == 1 for v in used.values()), {k: v for k, v in used.items() if len(v) > 1}
kept = sorted({f for f, *_ in uniq} | {f for *_, fs, n, rec in shared for f in fs.split(', ')})
missing = [f for f in kept if f not in NATIVE_REGIONS]
L += ["", f"## 3. Native-school regions ({sum(len(v) for v in NATIVE_REGIONS.values())} regions, {len(NATIVE_REGIONS)} nations)", "",
      "Rule (user): originally big nations get 2 neighbouring regions, small ones 1. Which nations count as big "
      "(the 2-region rows) is Claude's proposal. Regions are SS6.3 realm-region clusters (realm_data.nut).", "",
      "| Real Faction | Region(s) | Provinces | Note |", "|---|---|---|---|"]
for f in sorted(NATIVE_REGIONS, key=lambda f: (-len(NATIVE_REGIONS[f]), f)):
    regs = NATIVE_REGIONS[f]
    provs = "; ".join(", ".join(p.replace("_Province", "") for p in CL[r_][1]) for r_ in regs)
    L.append(f"| {f} | {' + '.join(regs)} | {provs} | {NATIVE_NOTES.get(f, '')} |")
if missing:
    L += ["", "Nations in the tables without a region yet: " + ", ".join(missing)]

# ---- 4. proposed rosters (user 2026-11-23 slot list; [[optional]] slots marked opt) ----
def classify(r):
    r0 = r.split(' / ')[0]
    guard = '(bodyguard)' in r0
    r0 = re.sub(r'^(Camel|Elephant) ', '', r0.replace(' (bodyguard)', ''))
    w = 'Heavy' if r0.startswith(('Heavy', 'Armoured')) else 'Medium' if r0.startswith('Medium') else 'Light'
    m = re.match(r'(Light|Medium|Heavy) Infantry \((\w+)\)', r0)
    if m:
        return ('sword' if m.group(2) == 'sword' else 'melee'), m.group(1), guard
    if r0 == 'Two-Handed Swordsmen':
        return 'melee', 'Heavy', guard
    if r0.endswith('Spearmen'):
        return 'spear', w, guard
    if r0.endswith('Pikemen'):
        return 'pike', w, guard
    if r0.endswith('Polearms'):
        return 'halberd', w, guard
    if r0 in ('Horse Archers',) or r0.endswith('Horse Archers'):
        return 'mranged', 'Medium', guard
    if r0 in ('Mounted Crossbowmen', 'Javelin Cavalry', 'Mounted Gunners') or r0.endswith('Javelin Cavalry'):
        return 'mranged', 'Medium', guard
    if '(lance)' in r0:
        return 'lance', w, guard
    if r0.endswith('Cavalry'):
        return 'cav', w, guard
    if r0.endswith(('Archers', 'Crossbowmen', 'Gunners')):
        return 'ranged', w, guard
    if r0 in ('Javelinmen', 'Slingers'):
        return 'skirm', 'Light', guard
    return 'other', w, guard


L3, M3, H3 = {'Light'}, {'Medium'}, {'Heavy'}
ANY = {'Light', 'Medium', 'Heavy'}
# slot: (tier, name, optional, [(kind, weights, note-if-used)], convertible-to weapon or None)
SLOTS = [
    ("Elite", "Heavy Cavalry (lances + swords)", False, [("lance", H3, ""), ("lance", M3, "medium lancers"), ("cav", H3, "heavy horse given lances")], None),
    ("Elite", "Heavy Cavalry (maces or swords)", False, [("cav", H3, ""), ("lance", H3, "lancers without lances"), ("cav", M3, "medium horse")], None),
    ("Elite", "Heavy Spearmen", False, [("spear", H3, ""), ("spear", M3, "medium spears")], None),
    ("Elite", "Heavy Swords", False, [("sword", H3, ""), ("melee", H3, "axes/maces/greatswords"), ("sword", M3, "medium swords")], None),
    ("Elite", "Elite Archers or Crossbows", False, [("ranged", H3, ""), ("ranged", ANY, "unarmoured missile")], None),
    ("Professional", "Medium Cavalry", False, [("cav", M3, ""), ("cav", L3, "light horse"), ("cav", H3, "heavy horse")], None),
    ("Professional", "Medium Swords", False, [("sword", M3, ""), ("melee", M3, "axes/maces"), ("sword", H3, "heavy swords"),
                                               ("melee", H3, "heavy axes/maces"), ("sword", L3, "light swords"), ("melee", L3, "light axes/maces")], None),
    ("Professional", "Medium Archers or Crossbows", False, [("ranged", L3 | M3, ""), ("ranged", H3, "armoured missile")], None),
    ("Professional", "Medium Halberds", False, [("halberd", ANY, "")], "halberd"),
    ("Professional", "Medium Pikes", False, [("pike", ANY, "")], "pike"),
    ("Militia", "Light Spearmen", False, [("spear", L3, ""), ("spear", M3, "medium spears")], None),
    ("Militia", "Light Swords", False, [("sword", L3, ""), ("melee", L3, "axes/maces"), ("sword", M3, "medium swords"), ("melee", M3, "medium axes/maces")], None),
    ("Militia", "Light Archers", False, [("ranged", L3, ""), ("skirm", ANY, "javelins/slings"), ("ranged", ANY, "armoured missile")], None),
    ("Militia", "Light Cavalry", False, [("cav", L3, ""), ("mranged", ANY, "mounted skirmishers"), ("cav", M3, "medium horse")], None),
    ("Professional", "Medium Spearmen", True, [("spear", M3, "")], None),
    ("Professional", "Medium Mounted Ranged", True, [("mranged", ANY, "")], None),
    ("Militia", "Light Halberdiers", True, [("halberd", L3, ""), ("halberd", M3, "medium halberds")], "halberd"),
    ("Elite", "Heavy Halberds", True, [("halberd", H3, "")], None),
    ("Elite", "Heavy Pikemen", True, [("pike", H3, "")], None),
]
TIER_ORDER = {"Militia": 0, "Professional": 1, "Elite": 2}
SLOT_ORDER = {s[1]: i for i, s in enumerate([
    ("", "Light Spearmen"), ("", "Light Halberdiers"), ("", "Light Swords"), ("", "Light Archers"), ("", "Light Cavalry"),
    ("", "Medium Swords"), ("", "Medium Spearmen"), ("", "Medium Halberds"), ("", "Medium Pikes"), ("", "Medium Cavalry"),
    ("", "Medium Archers or Crossbows"), ("", "Medium Mounted Ranged"), ("", "Elite Archers or Crossbows"), ("", "Heavy Swords"),
    ("", "Heavy Spearmen"), ("", "Heavy Halberds"), ("", "Heavy Pikemen"), ("", "Heavy Cavalry (maces or swords)"),
    ("", "Heavy Cavalry (lances + swords)")])}

named_uniq = {(f, u): nm for f, u, r, rec, nm in name_units(uniq)}


def pool_for(nation):
    P = []
    for f, u, r, rec in uniq:
        if f == nation:
            k, w, g = classify(r)
            P.append(dict(name=named_uniq[(f, u)], src=u, kind=k, w=w, guard=g, rec=rec, shared=False))
    taken = {p['name'] for p in P}
    for u, r, fs, n, rec in shared:
        if nation in fs.split(', '):
            k, w, g = classify(r)
            nm = f"{DEMONYM.get(nation, nation)} {short_role(r)}"
            if u == "General's Bodyguard":  # user 2026-11-23: keep it, named "<country> Noble Court"
                nm = f"{DEMONYM.get(nation, nation)} Noble Court"
            elif nm in taken:
                nm = f"{DEMONYM.get(nation, nation)} {short_role(r)} ({u})"
            taken.add(nm)
            P.append(dict(name=nm, src=u, kind=k, w=w, guard=g, rec=rec, shared=True))
    # preference: unique before shared, recruitable before †, non-guard before guard
    P.sort(key=lambda p: (p['shared'], not p['rec'], p['guard']))
    return P


def fill(nation):
    """Passes: required exact -> required near matches -> required spear conversions -> optional slots (same order)."""
    P, used, got = pool_for(nation), set(), {}
    spears_used = []

    def take(slot, pick, why):
        if pick['src'] not in used:
            used.add(pick['src'])
            if pick['kind'] == 'spear':
                spears_used.append(pick)
        got[slot] = (pick, why)

    def find(alts):
        for kind, ws, note in alts:
            p = next((p for p in P if p['src'] not in used and p['kind'] == kind and p['w'] in ws), None)
            if p:
                return p, note
        return None, None

    def convert(conv):  # user: halberds / pikes can reuse a spare (doubled) spear unit
        spare = next((p for p in P if p['src'] not in used and p['kind'] == 'spear'), None)
        if spare:
            return spare, f"spare spear model given a {conv}"
        if spears_used:
            return spears_used[0], f"same model as {spears_used[0]['name']}, given a {conv}"
        return None, None

    for optional in (False, True):
        todo = [s for s in SLOTS if s[2] == optional]
        for stage in ("exact", "near", "convert"):
            for tier, slot, opt, alts, conv in todo:
                if slot in got:
                    continue
                if stage == "exact":
                    p, why = find(alts[:1])
                elif stage == "near":
                    p, why = find(alts[1:])
                else:
                    p, why = convert(conv) if conv else (None, None)
                if p:
                    take(slot, p, why)
        # last resort for required slots: reuse a model already in the roster with the right kind of weapon
        if not optional:
            for tier, slot, opt, alts, conv in todo:
                if slot in got:
                    continue
                for kind, ws, note in alts:
                    prev = next((got[s][0] for s in got if got[s][0]['kind'] == kind and got[s][0]['w'] in ws), None) or \
                           next((got[s][0] for s in got if got[s][0]['kind'] == kind), None)
                    if prev:
                        got[slot] = (prev, f"reuses the {prev['name']} model at another tier")
                        break
    rows = []
    for tier, slot, opt, alts, conv in SLOTS:
        if slot in got:
            pick, why = got[slot]
            notes = [why] if why else []
            if pick['shared']:
                notes.append("shared unit")
            if not pick['rec']:
                notes.append("† not recruitable in MEDM")
            if pick['guard']:
                notes.append("MEDM bodyguard")
            rows.append((tier, slot, opt, pick['name'], pick['src'], "; ".join(notes)))
        else:
            rows.append((tier, slot, opt, "—", "", "nothing suitable" if not opt else "none (optional)"))
    rows.sort(key=lambda r: (TIER_ORDER[r[0]], SLOT_ORDER[r[1]]))
    return rows


L += ["", "## 4. Proposed protectorate rosters", "",
      "Slots from the user's list (opt = optional). Filled from the nation's unique units first, then its shared units "
      "(those will use the nation's own textures). Halberd/pike slots reuse a spare spear unit when the nation has no real "
      "one. The Note says when a slot takes a near match instead of the exact role.", ""]
summary = []
for nation in sorted(NATIVE_REGIONS):
    rows = fill(nation)
    req_missing = [s for t, s, o, n, src, note in rows if n == "—" and not o]
    subs = sum(1 for t, s, o, n, src, note in rows if n != "—" and note and not note.startswith(("shared unit", "†", "MEDM")))
    summary.append((nation, sum(1 for r in rows if r[3] != "—"), req_missing, subs))
    L += [f"### {nation} ({DEMONYM.get(nation, nation)}) - {' + '.join(NATIVE_REGIONS[nation])}", "",
          "| Tier | Slot | Unit | MEDM source | Note |", "|---|---|---|---|---|"]
    L += [f"| {t} | {s}{' (opt)' if o else ''} | {n} | {src} | {note} |" for t, s, o, n, src, note in rows]
    L.append("")
L += ["### Roster summary", "", "| Nation | Slots filled (of 19) | Required slots missing | Near-match substitutions |", "|---|---|---|---|"]
L += [f"| {n} | {c} | {', '.join(m) or '-'} | {s} |" for n, c, m, s in summary]

pk = sorted((k for k in parked if k not in groups))
L += ["", f"## Parked: {', '.join(sorted(PARK_FACS))} (not removed, user has ideas; {len(pk)} units only they hold)", "",
      "| Real Faction | Unit | MEDM source |", "|---|---|---|"]
prows = sorted(((f, k, r, rec) for k in pk for f, r, rec in sorted(parked[k])), key=lambda u: (u[0], role_key(u[2]), u[1]))
L += [f"| {f} | {nm} | {u}{'' if rec else ' †'} |" for f, u, r, rec, nm in name_units(prows)]
L += ["", "Parked factions were also taken out of the shared table's holder lists.", "",
      "## Dropped (user 2026-11-23)", "",
      "Factions: " + ", ".join(sorted(DROP_FACS)) + " (Turkey / Middle East / Arabia were eaten by the undead; "
      "Papal States: 'need to go').", "",
      "Units dropped by name (sound random; Nubia / Sudan don't exist in this world):", ""]
L += [f"- {d}" for d in sorted(set(dropped))]
L += ["", "Shared units dropped as mercenaries / crusade or holy-war levies (user):", ""]
L += [f"- {u} ({fs})" for u, r, fs, n, rec in merc_dropped]
L += ["", f"## Parked: knightly orders ({len(orders)}, user 2026-11-23)", "", "| Unit | Role | Factions holding it |", "|---|---|---|"]
L += [f"| {u}{'' if rec else ' †'} | {r} | {fs} ({n}) |" for u, r, fs, n, rec in orders]
os.makedirs(os.path.dirname(OUT), exist_ok=True)
SLOT_OF = {v: k for k, v in FAC.items()}   # real faction -> MEDM faction slot
JSON_OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "protectorate_rosters.json")


def build():
    """Plan Task 2: the rosters as data, no side effects. Consumed by protectorate_build.py / gen_unit_upgrades.py."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from ep_common import slug
    out = {}
    for nation in sorted(NATIVE_REGIONS):
        kinds = {p['src']: p['kind'] for p in pool_for(nation)}
        slots = []
        for t, s, o, n, src, note in fill(nation):
            conv = re.search(r"given a (halberd|pike)", note)
            reuse = re.search(r"same model as (.+?), given|reuses the (.+?) model", note)
            slots.append({"tier": t, "slot": s, "optional": o, "name": n, "medm_source": src,
                          "note": note, "kind": kinds.get(src), "convert": conv.group(1) if conv else None,
                          "reuse_of": (reuse.group(1) or reuse.group(2)) if reuse else None})
        out[nation] = {"id": slug(nation), "demonym": DEMONYM.get(nation, nation), "regions": NATIVE_REGIONS[nation],
                       "medm_slot": SLOT_OF[nation], "slots": slots}
    return {"nations": out}


if __name__ == "__main__":
    import json
    open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
    json.dump(build(), open(JSON_OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("unique", len(uniq), "shared", len(shared), "->", OUT, "+", JSON_OUT)
    from collections import Counter
    print(Counter(f for f, *_ in uniq).most_common())
