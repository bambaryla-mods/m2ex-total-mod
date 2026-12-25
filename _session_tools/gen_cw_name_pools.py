#!/usr/bin/env python3
"""Regenerates script/ss63/cw_name_pools.nut (UTF-8, no BOM) from data/descr_names.txt (Latin-1)."""
import os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "_session_tools"))
SRC = os.path.join(ROOT, "data", "descr_names.txt")
OUT = os.path.join(ROOT, "script", "ss63", "cw_name_pools.nut")

lines = open(SRC, encoding="latin-1").read().split("\n")

def faction_block(name):
    start = next(i for i, l in enumerate(lines) if l.strip() == "faction: " + name)
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("faction:")), len(lines))
    return lines[start + 1:end]

def sections(block):
    """-> {section: [names]}; section = characters/surnames/women. ';' lines ignored."""
    out, cur = {}, None
    for l in block:
        s = l.strip()
        if not s or s.startswith(";"):
            continue
        if s in ("characters", "surnames", "women"):
            cur = s
            out[cur] = []
        elif cur:
            out[cur].append(s)
    return out

def clean(lst, bynames=False):
    seen, res = set(), []
    for n in lst:
        n = n.replace("_", " ").strip()
        if not n or n in seen or not re.match(r"^[^\W\d_][\w' .-]*$", n):
            continue
        seen.add(n)
        res.append(n)
    return res

cw = sections(faction_block("commonwealth"))
imp = sections(faction_block("imperium"))
slave = faction_block("slave")
a = next(i for i, l in enumerate(slave) if l.strip() == "Agostino")
b = next(i for i, l in enumerate(slave) if l.strip() == "Zuane")
ital_first = [l.strip() for l in slave[a:b + 1] if l.strip() and not l.strip().startswith(";")]

ENGLISH_FIRST = """William Geoffrey Ralph Walter Roger Hugh Richard Robert Henry John Thomas Simon Stephen Nicholas Gilbert Humphrey Reynold
Baldwin Godfrey Osbert Edmund Edward Edgar Alan Alured Aubrey Bartholomew Bertram Piers Miles Giles Gervase Hamo Herbert Jocelyn
Maurice Odo Oliver Payn Philip Randolph Reginald Roland Serlo Theobald Thurstan Walkelin Warin Wymond Adam Ambrose Anselm Cuthbert
Dunstan Elias Eustace Fulk Guy Harold Leofric Osmund Peter Ranulf Savaric Wulfstan""".split()
ENGLISH_LAST = """Ashby Fitzwalter Blackwood Beaumont Mortimer Percy Neville Courtenay Montfort Talbot Clifford Dacre Fairfax Grey Hastings Howard
Lacy Latimer Lovell Mandeville Marshal Mowbray Pembroke Ridley Stafford Tyrrell Umfraville Vere Warenne Wake Audley Berkeley Bohun
Braose Clare Cromwell Devereux Despenser Fitzalan Fitzgerald Fitzhugh Fitzroy Gower Harcourt Holland Kingsley Lancaster Lisle
Montagu Norville Pole Redvers Scrope Sutton Thornbury Tilney Wentworth Wyatt Yorke""".split()
LATIN_FIRST = """Gaius Marcus Lucius Publius Quintus Titus Aulus Gnaeus Decimus Sextus Servius Tiberius Manius Appius Spurius Numerius Caeso Mamercus
Flavius Aurelius Julius Claudius Antonius Octavius Valerianus Maximus Felix Severus Marcellus Fabianus Cassianus Crispus Lupus
Rufus Priscus Clemens Verus Pius Magnus Vitalis Probus Lucanus Cato Brutus Cicero Scipio Varro Plautus Sabinus Silvanus Tacitus
Urbanus Valens Aquila Camillus Drusus Gallus Nerva Piso Regulus""".split()
LATIN_LAST = """Valerius Cornelius Fabius Claudius Julius Aemilius Antonius Aurelius Caecilius Calpurnius Domitius Flavius Furius Horatius
Junius Licinius Livius Manlius Marius Minucius Octavius Pompeius Quinctius Sempronius Sergius Sulpicius Terentius Tullius Ulpius
Valerianus Vitellius Papirius Pomponius Cassius Atilius Fulvius Hortensius Lucretius Nonius Plautius Postumius Rutilius Servilius
Titinius Veturius Volusius Acilius Aquilius Cloelius Duilius Genucius Maecilius Mucius Naevius Oppius Pinarius Quintilius Scribonius
Statilius""".split()
ITAL_LAST = """Rossi Ferrari Russo Bianchi Romano Colombo Ricci Marino Greco Bruno Gallo Conti Costa Giordano Mancini Rizzo Lombardo Moretti
Barbieri Fontana Santoro Mariani Rinaldi Caruso Ferrara Galli Martini Leone Longo Gentile Martinelli Vitale Lombardi Serra Coppola
De Luca Medici Orsini Colonna Visconti Sforza Gonzaga Este Doria Spinola Grimaldi Fieschi Malatesta Montefeltro Contarini Dandolo
Morosini Mocenigo Loredan Gradenigo Venier Barbarigo Zeno Foscari Badoer Falier""".split()
# multiword fixups
ITAL_LAST = [x for x in ITAL_LAST if x not in ("De", "Luca")] + ["De Luca"]

import json
_pk = json.load(open(os.path.join(ROOT, "_session_tools", "polish_modern_keys.json")))
pools = {
    # modern names (names.txt keys, ASCII-folded; see polish_modern_names.py / polish_modern_keys.json)
    "polish":  (_pk["first"], _pk["last"]),
    "english": (ENGLISH_FIRST, ENGLISH_LAST),
    "latin":   (LATIN_FIRST, LATIN_LAST),
    "german":  (clean(imp["characters"]), clean(imp["surnames"])),
    "italian": (clean(ital_first), ITAL_LAST),
}

pools.update({k: (v["first"], v["last"]) for k, v in json.load(open(os.path.join(ROOT, "_session_tools", "burgher_keys.json"))).items()})

def q(s): return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
def arr(lst):
    out, row = [], "        "
    for n in lst:
        item = q(n) + ", "
        if len(row) + len(item) > 118:
            out.append(row.rstrip()); row = "        "
        row += item
    out.append(row.rstrip().rstrip(","))
    return "\n".join(out)

s = "// GENERATED by _session_tools/gen_cw_name_pools.py from data/descr_names.txt. Do not edit by hand.\n"
s += "// Name pools for Commonwealth generals (see cw_generals.nut). English, Latin and Italian surnames are hand-written.\n"
s += "return {\n"
for k, (f, l) in pools.items():
    s += f"    {k} = {{\n        first = [\n{arr(f)}\n        ]\n        last = [\n{arr(l)}\n        ]\n    }}\n"
# the names whose display form is not simply the key with spaces for "_" (diacritics, PL_ and BG_ keys); "shown" is no pool
from add_burgher_names import names
_listed = {l.strip() for l in lines}   # a key that is not in descr_names.txt shows as the raw key in the game
_disp, _key = {k: v for k, v in names().items() if k in _listed}, lambda n: n.replace(" ", "_")
_odd = {n: _disp[_key(n)] for f, l in pools.values() for n in f + l if _key(n) in _disp and _disp[_key(n)] != n.replace("_", " ")}
s += "    shown = {\n" + "".join(f"        [{q(k)}] = {q(v)},\n" for k, v in sorted(_odd.items())) + "    }\n"
s += "}\n"
with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
    fh.write(s)
for k, (f, l) in pools.items():
    print(k, len(f), len(l))
