"""Turn-0 owners for the 2026-11-13 'rehome' pass: explicit faction homes + undead (desert-adjacent) + beastmen (forest)
for every province left unclaimed. Writes faction_moves_rehome.json 'owners' (merged into the spec by build step).
usage: python rehome_plan.py [--write]"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
T = json.load(open(os.path.join(HERE, "province_terrain.json")))
S = {v["settlement"]: k for k, v in T.items()}
HOMES = {
    "hell": ["Olinda", "Natal"],
    "adunaim": ["Mitu", "Sao_Gabriel", "Tefe"],
    "goblins": ["Hampi", "Mangalore", "Thanjavur", "Kanchipuram", "Madurai", "Anuradhapura"],
    "harad": ["Sanaa", "Zabid", "Aden", "Shibam", "Shihr", "Qishn", "Zafar", "Sur"],
    "alpenluin": ["Kashgar", "Khotan", "Yarkand", "Aksu", "Tumshuq"],
    "svart": ["Wind_River", "Yuta", "Lovelock"],
    # rehome 2 (2026-11-14, user): uruks take the old Yrch lands, Yrch go to the Mississippi, Imperium to Judea,
    # Europa to Groningen/Munster/Hamburg, Angmar to Athabasca, Arnor to Spain, Gondor to Italy, Noldor to Portugal
    "uruks": ["Onondaga", "Ossossane", "Hochelaga", "Stadacona", "Patuxet", "Kjipuktuk", "Werowocomoco", "Manahatta"],
    "yrch": ["Cahokia", "Spiro", "Moundville", "Emerald_Mound"],
    "imperium": ["Jerusalem", "Acre", "Gaza"],
    "europa": ["Groningen", "Munster", "Hamburg"],
    "dominion": ["Athabasca", "Tinde"],
    "arnor": ["Cordoba", "Toledo", "Salamanca", "Seville"],
    "gondor": ["Rome", "Ancona", "Bologna", "Pisa"],
    "galadhrim": ["Lisbon", "Silves", "Braga", "Oporto"],
    # still in their first-pass homes
    "tanarukk": ["Kalmar", "Visby", "Curland"],
}
UNDEAD_REALMS = {"Morocco", "Maghreb", "Ifriqiya", "Tripolitania", "Egypt",                       # Maghreb / N. Africa
                 "Hejaz", "Al-Hasa",                                                              # Arabia
                 "Syria", "Judea", "Nabataea", "Mesopotamia", "Jazira", "Media", "Fars", "Azarbaijan",
                 "Khorasan", "Sistan", "Zabulistan", "Tokharistan",                               # Middle East
                 "Sindh", "Punjab", "Hindustan", "Rajputana", "Malwa", "Saurashtra", "Deccan", "Konkan",
                 "Kerala", "Telingana", "Kashmir",                                                # India
                 "Oasisamerica"}
UNDEAD_REALMS |= {"Kuznetsk", "Altai", "Upper Irtysh", "Uyghuria", "Tarim Basin"}   # far-east Siberia, held by the undead (user 2026-12-04)
# Europe, the Caucasus, the steppe and Siberia: never undead, whatever the terrain (the user: undead leave Europe/Asia)
NO_UNDEAD_REALMS = set()
FOREST_MIN, DESERT_MIN, RING_MIN = 0.15, 0.20, 0.25
REAL = None


def plan():
    claimed = {}
    for f, ss in HOMES.items():
        for s in ss:
            assert s in S, s
            claimed[S[s]] = f
    owners = {}
    for p, v in T.items():
        cur = v["owner"]
        if p in claimed:
            new = claimed[p]
        elif cur in ("slave", "forest", "undead") or cur in HOMES:   # unclaimed land (or a mover's old land)
            oldworld_north = v["x"] >= 400 and v["y"] >= 450 and v["realm"] not in UNDEAD_REALMS
            desertish = v["desert"] >= DESERT_MIN or v["ring_desert"] >= RING_MIN
            if v["realm"] in UNDEAD_REALMS or (desertish and not oldworld_north):
                new = "undead"
            elif v["forest"] >= FOREST_MIN:
                new = "forest"
            else:
                new = "slave"
        else:
            new = cur
        if new != cur:
            owners[v["settlement"]] = new
    return owners


if __name__ == "__main__":
    o = plan()
    from collections import Counter, defaultdict
    by = defaultdict(list)
    for s, f in o.items():
        by[(T[S[s]]["owner"], f)].append(s)
    for k in sorted(by):
        print(k, len(by[k]), sorted(by[k]))
    after = Counter()
    for p, v in T.items():
        after[o.get(v["settlement"], v["owner"])] += 1
    print(after)
    if "--write" in sys.argv:
        json.dump(o, open(os.path.join(HERE, "rehome_owners.json"), "w"), indent=0)
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
