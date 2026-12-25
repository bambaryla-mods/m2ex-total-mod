"""Starting religions of every province in descr_regions.txt (2026-11-15, user spec).
Rule: the holder's religion leads; the land's NATIVE religion (zone table below) is the substrate.
  real faction holds it   -> owner 85, native 10, heretic 5   (owner == native: 90 / heretic 10)
  undead / beastmen hold  -> holder 55, native 40, heretic 5   (occupiers; undead top units need evil 50)
  rebels hold it          -> native 90, heretic 10
User zones: Arabian peninsula = Harad (southron); lands around Rhun = rhun; all Russia, the pre-Urals and the
Caucasus (Georgia, Armenia) = northmen. The rest was Claude's call (see ZONES).
Religion gates recruitment (EDB `region_religion X N`, N in 20/35/50/65/80), so owner 85 meets every tier.
Rerun after any faction move or new province; needs a new campaign. usage: python region_religions.py [--apply]"""
import os, re, sys
from collections import Counter
MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REG = os.path.join(MOD, "data", "world", "maps", "base", "descr_regions.txt")
STRAT = os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign", "descr_strat.txt")
REALMS = os.path.join(MOD, "script", "ss63", "realm_data.nut")
FACS = os.path.join(MOD, "data", "descr_sm_factions.txt")
OCCUPIERS = {"undead", "forest"}

ZONES = {  # native religion -> realm names (realm_data.nut `name`)
    "southron": ["Hejaz", "Yemen", "Hadramaut", "Dhofar", "Al-Hasa", "Nabataea",            # Arabia (user)
              "Judea", "Syria", "Jazira", "Mesopotamia", "Egypt"],                         # Harad's north
    "rhun": ["Khorezm", "Transoxiana", "Sogdiana", "Ferghana", "Turkestan", "Semirechye",  # Rhun itself
             "Tokharistan", "Khorasan", "Zabulistan", "Sistan", "Kazakh Steppe", "Kipchak Steppe",
             "Irtysh", "Altishahr", "Azarbaijan", "Media", "Fars", "Kashmir", "Punjab"],   # around it (user)
    "northmen": ["Muscovy", "Novgorod", "Pomorie", "Vyatka", "Tatarstan", "Perm", "Ukraine",  # Russia (user)
                 "Wild Fields", "Crimea", "Ciscaucasia", "Astrakhan", "Sibir", "Baraba",
                 "Georgia", "Armenia",                                                     # Caucasus (user)
                 "Livonia", "Finland", "Sweden", "Denmark", "Skane", "Uplands", "Norway",
                 "Scotland", "Argyll", "Ireland", "Munster",
                 "Bulgaria", "Moldova", "Transylvania", "Hungary", "Dalmatia", "Bosnia"],
    "polish": ["Greater Poland", "Lesser Poland", "Prussia", "Lithuania", "Belarus", "Ruthenia"],
    "european": ["Low Countries", "Westphalia", "Lower Saxony", "Franconia", "Pomerania", "Bohemia", "Austria"],
    "dwarves": ["Switzerland", "Serbia", "Macedonia", "Albania", "Colorado", "Deseret", "Sonora", "Cascadia"],
    "elvish": ["Brittany", "Champagne", "Burgundy", "Occitania", "Wessex", "Northumbria", "Dumnonia", "Portugal"],
    "eneidain": ["Lazio", "Liguria", "Milano", "Southern Italy", "Sicily", "Sardinia",   # Gondor
              "Andalusia", "Leon", "New Castile", "Aragon", "Valencia",                            # Arnor
              "Thrace", "Bithynia", "Ionia", "Lycaonia", "Cappadocia", "Paphlagonia", "Peloponnese",  # Amroth
              "Maghreb", "Morocco", "Ifriqiya", "Tripolitania",                                    # Adunaim cores
              # Middle-earth (plan 4, 2026-11-24): the Dunedain lands
              "Arthedain", "Cardolan", "Anorien", "Lebennin", "Ithilien", "Dol Amroth", "Lamedon & Anfalas",
              "Harondor", "Umbar"],
    "orcish": ["Sindh", "Hindustan", "Rajputana", "Malwa", "Saurashtra", "Deccan", "Konkan",     # goblin India
                 "Telingana", "Kerala", "Karnata", "Tamilakam"],
    "angmari": ["Athabasca",
                "Angmar", "Rhudaur"],                                                             # Middle-earth
}
# Middle-earth (plan 4, 2026-11-24): native faiths by people, the same ids the factions use (descr_sm_factions)
ZONES["elvish"] += ["Lindon", "Imladris", "Lothlorien", "Eregion", "Northern Mirkwood"]          # elves
ZONES["northmen"] += ["The Shire", "Enedwaith", "Dunland", "Andrast", "Westfold", "Kingsland", "Eastfold",
                      "Anduin Vale", "Rhovanion", "Dale & Erebor", "Dorwinion"]                       # Northmen and hillfolk
ZONES["dwarves"] += ["Ered Luin", "Khazad-dum", "Grey Mountains", "Iron Hills"]
ZONES["evil"] = ["Mordor", "Isengard", "Gundabad", "Southern Mirkwood", "Brown Lands"]            # Sauron's lands
ZONES["rhun"] += ["Rhun", "Far Rhun", "Khand",                                                     # Easterlings
                  "Bahia Sertao", "Minas Gerais", "Espirito Santo", "Ceara", "Piaui", "Sao Francisco", "Cariri",
                  "Chapada", "Rio Doce", "Jequitinhonha"]                                          # the Variags' steppe strip
ZONES["southron"] += ["Near Harad", "Far Harad", "The Abyss"]                                        # Haradrim
ZONES["orcish"] += ["Sikkim", "Bengal", "Kalinga", "Gorkha", "Jharkhand", "Videha"]              # next to goblin India
ZONES["northmen"] += ["Mangazeya", "Narym", "Yenisei", "Chulym", "Kuznetsk"]  # far-east Siberia, sib-2026-12-04
ZONES["rhun"] += ["Altai", "Upper Irtysh", "Dzungaria", "Uyghuria", "Tarim Basin"]  # far-east Siberia, sib-2026-12-04
ZONES["northmen"] += ["Halogaland", "Norrland", "Lapland", "Bjarmia", "Komi", "Yugra", "Yamal", "Hy-Brasil"]  # towns-2026-12-18
ZONES["southron"] += ["Najd"]  # split-3-2026-12-24
ZONES["northmen"] += ["Belomorie"]  # split-3-2026-12-24
ZONES["orcish"] += ["Inupiat Land", "Yupik Land", "Tanana", "Klondike", "Nunavik"]  # split-na-2026-12-24
ZONES["angmari"] += ["Mackenzie", "Kitikmeot", "Netsilik", "Keewatin"]  # split-na-2026-12-24
ZONES["northmen"] += ["Missinipi"]  # split-na-2026-12-24
ZONES["northmen"] += ["Nenets Land", "Yugorsky", "Taz", "Pur", "Taymyr", "Putorana", "Iset", "Kulunda"]  # split-2026-12-24
ZONES["rhun"] += ["Torgai", "Sary-Arka", "Betpak-Dala", "Ustyurt", "Kyzylkum"]  # split-2026-12-24
ZONES["eneidain"] += ["Tafilalt", "Mzab", "Djerid", "Fezzan"]  # split-2026-12-24
ZONES["southron"] += ["Libyan Desert", "Thebaid", "Nubia"]  # split-2026-12-24
ZONES.setdefault("eneidain", []).extend(["Anahuac", "Jalisco", "Nuevo Leon", "Yucatan", "Peten", "Honduras", "Nicaragua", "Darien", "Tairona", "Muisca", "Coquivacoa", "Paria", "Quitu", "Chimor", "Chinchaysuyu", "Cuzco", "Collasuyu", "Atacama", "Tucuman"])  # the Americas, world-2026-12-17
ZONES.setdefault("orcish", []).extend(["Orinoco", "Guiana", "Rio Negro", "Caqueta", "Maynas", "Ucayali", "Solimoes", "Madeira", "Tapajos", "Xingu", "Grao-Para", "Maranhao", "Mato Grosso", "Moxos", "Chiquitania", "Bahia", "Minas", "Guanabara", "Pernambuco", "Goias", "Guayra", "Paraguay", "Gran Chaco"])  # the Americas, world-2026-12-17
ZONES.setdefault("northmen", []).extend(["Rio Grande", "Rio de la Plata", "Banda Oriental", "Cuyo", "Chile", "Araucania", "Pampas"])  # the Americas, world-2026-12-17
ZONES.setdefault("angmari", []).extend(["Patagonia", "Tierra del Fuego"])  # the Americas, world-2026-12-17
PROVINCE = {  # per-province exceptions to the realm zone
    "Ahvaz": "southron",                                  # Khuzestan, Mesopotamian side of Fars
    "Trebizond": "northmen", "Samsun": "northmen",     # Pontus, with Georgia
    "Innsbruck": "dwarves",                            # Alps
    "Bergen": "dwarves", "Eikundarsund": "dwarves",    # Norgebor's fjords
    "Lovelock": "dwarves",                             # Svart's Rockies
    "Fort_Nelson": "angmari",
}
NATIVE = {r: rel for rel, rs in ZONES.items() for r in rs}

def main():
    fr, fac = {}, None
    for l in open(FACS, encoding="latin-1"):
        m = re.match(r"\s*faction\s+(\w+)", l); fac = m.group(1) if m else fac
        m = re.match(r"\s*religion\s+(\w+)", l)
        if m and fac: fr[fac] = m.group(1)
    owner, fac = {}, None
    for l in open(STRAT, encoding="latin-1"):
        m = re.match(r"faction\s+(\w+),", l); fac = m.group(1) if m else fac
        m = re.match(r"\s+region\s+(\S+)", l)      # indented = settlement block; col-0 lines are watchtowers
        if m: owner[m.group(1)] = fac
    realm = {}
    for m in re.finditer(r'name = "([^"]+)", capital = "[^"]+", provinces = \[([^\]]*)\]', open(REALMS, encoding="utf-8").read()):
        for p in re.findall(r'"([^"]+)"', m.group(2)): realm[p] = m.group(1)
    unknown = sorted(set(sum(ZONES.values(), [])) - set(realm.values()))
    assert not unknown, f"zone realms not in realm_data: {unknown}"
    raw = open(REG, "rb").read().decode("latin-1"); NL = "\r\n" if "\r\n" in raw else "\n"
    L = raw.split(NL); cur = None; changed = 0; stats = Counter(); kept = Counter()
    # unlisted realms (most of the Americas): the realm's majority main faith, so donor-copied odd ones out align
    votes = {}
    for l in L:
        m = re.match(r"^(\S+_Province)\s*$", l)
        if m: cur = m.group(1); continue
        m = re.match(r"^\s*religions\s*\{(.*)\}", l)
        if m and cur:
            vals = dict((a, int(b)) for a, b in re.findall(r"(\w+)\s+(\d+)", m.group(1)))
            cand = {k: v for k, v in vals.items() if v and k != "heretic"}
            if len(cand) > 1: cand.pop(fr[owner[cur]], None)      # the holder's share is not the land's faith
            votes.setdefault(realm.get(cur, "?"), Counter())[max((v, k) for k, v in cand.items())[1]] += 1
    cur = None
    for i, l in enumerate(L):
        m = re.match(r"^(\S+)_Province\s*$", l)
        if m: cur = m.group(1); continue
        m = re.match(r"^(\s*religions\s*\{)(.*)\}(.*)$", l)
        if not (m and cur): continue
        vals = dict((a, int(b)) for a, b in re.findall(r"(\w+)\s+(\d+)", m.group(2)))
        p = cur + "_Province"; o = owner[p]; rn = realm.get(p, "?")
        nat = PROVINCE.get(cur) or NATIVE.get(rn)
        if not nat:
            nat = votes[rn].most_common(1)[0][0]; kept[f"{rn}={nat}"] += 1
        assert nat in vals, (p, nat)
        new = dict.fromkeys(vals, 0)
        if o == "slave":
            new[nat] = 90; new["heretic"] = 10; kind = "rebel"
        else:
            hr = fr[o]
            if hr == nat:
                new[hr] = 90; new["heretic"] = 10
            elif o in OCCUPIERS:
                new[hr] = 55; new[nat] = 40; new["heretic"] = 5
            else:
                new[hr] = 85; new[nat] = 10; new["heretic"] = 5
            kind = "occupier" if o in OCCUPIERS else "faction"
        assert sum(new.values()) == 100
        stats[(kind, nat)] += 1
        if new != vals:
            L[i] = m.group(1) + " " + " ".join(f"{k} {v}" for k, v in new.items()) + " }" + m.group(3); changed += 1
        if "-v" in sys.argv:
            print(f"{cur:22} {rn:16} {o:12} native={nat:9} " + " ".join(f"{k}{v}" for k, v in new.items() if v))
    print(changed, "of", sum(stats.values()), "religion lines changed")
    for (k, n), c in sorted(stats.items()): print(f"  {k:9} native {n:9} {c}")
    print("realms kept at their current faith:", ", ".join(sorted(kept)))
    if "--apply" in sys.argv:
        open(REG, "wb").write(NL.join(L).encode("latin-1"))
        rwm = os.path.join(MOD, "data", "world", "maps", "base", "map.rwm")
        if os.path.exists(rwm): os.remove(rwm)
        print("written; map.rwm deleted (rebuilds on launch)")

main()
# terminology-2026-12: religion ids converted in this file (catholic -> orcish, orthodox -> elvish, islam -> eneidain, pagan -> southron). Do not convert again.
