"""Draft realm grouping for DaC Middle-earth provinces; checks coverage and writes a markdown table."""
import os, re
S = os.path.dirname(os.path.abspath(__file__))
rows = [l.split("|") for l in open(os.path.join(S, "dac_provinces.txt")).read().splitlines()]
prov = {r[0]: tuple(map(int, r[2].split(","))) for r in rows if r[0] != "Forodwaith"}

REALMS = [
    ("Lindon", "Forlindon Harlindon Mithlond Lonehills South_Ered_Luin"),
    ("Ered Luin", "Ered_Luin Nan_i_Naugrim Lune_North Lune_land"),
    ("The Shire", "Shire_West Shire_North Shire_South Emyn_Beraid Enedwaith"),
    ("Arthedain", "Arthedain Arthedain_Rammas Evendim Lake_Evendim Far_Arthedain Bree"),
    ("Cardolan", "Cardolan East_Cardolan Girithlin Wilishar Metraith Central_Minhiriath Tharbad"),
    ("Rhudaur", "Rhudaur Angle Orc Faerdor Weather_Hills Mitheithel Rhaglaw Suduri"),
    ("Angmar", "Carn_Dum Dordholl Angsul Athilin Mt_Gram Litash Borderlands Oiolad Lone_lands"),
    ("Enedwaith", "North_Enedwaith South_Enedwaith Talsir Druwaith_Iaur Heorot Lond_Angren Edhellond"),
    ("Dunland", "Dunland Dunland_Hills Duneard"),
    ("Andrast", "Pukel Pukel_Gap Minhiriath Andrast_Cape Andrast"),
    ("Eregion", "Eregion Hollin Ettenmoors"),
    ("Imladris", "Imladris High_Pass Central_Mountains"),
    ("Gundabad", "Mt_Gundabad Lune"),
    ("Khazad-dum", "West_Moria East_Moria"),
    ("Lothlorien", "Lothlorien Border Celebrant"),
    ("Isengard", "Nan_Curunir Fords"),
    ("Westfold", "Westfold Helms_Deep Gap_of_Rohan Adorn Fortriu"),
    ("Kingsland (Rohan)", "Kings_Land West_Emnet West_Wold Wold North_Khand"),
    ("Eastfold (Rohan)", "Eastfold East_Emnet"),
    ("Anorien (Gondor)", "Anorien Anorien_Fields Cair_Andros West_Osgiliath East_Osgiliath"),
    ("Lebennin (Gondor)", "Lebennin West_Lebennin Lossarnach Fanuilond Brethil Anduin_Straits Tolfalas"),
    ("Ithilien (Gondor)", "Ithilien South_Ithilien"),
    ("Dol Amroth (Gondor)", "Belfalas Methrast Tarnost"),
    ("Lamedon & Anfalas (Gondor)", "Lamedon Ethring Pinnath_Gelin Anfalas"),
    ("Harondor", "Harondor Northern_Harondor Southharondor Barad_Harn Amon_Eithel South_Mithlond"),
    ("Umbar", "Umbar South_Umbar Erelond Gobel_Ancalimon Shafra"),
    ("Near Harad", "Near_Harad Amrun Chelkar Carnen"),
    ("Far Harad", "Far_Harad Haradwaith Far_Desert Harad"),
    ("Khand", "Khand West_Khand Far_Khand Cirith"),
    ("Mordor", "Udun Morgai Morgul_Vale Gorgoroth Gorgoroth_South East_Gorgoroth"),
    ("Brown Lands", "Dagorlad Wilderland Scorched Staddle Tirith_Thoron Farest_Rhun Isenmouthe"),
    ("Rhovanion", "Rhovanion Centre_Rhovanion North_Rhovanion Rhawburg Erech Nurunk Far_Rhovanion Wildlands"),
    ("Northern Mirkwood", "Elven_Mirkwood South_Elven_Mirkwood Central_Mirkwood Middle_Mirkwood East_Mirkwood Woodsmen"),
    ("Southern Mirkwood", "Deep_Mirkwood East_Deep_Mirkwood New_Mirkwood"),
    ("Anduin Vale", "Anduin_Vale West_Anduin Lower_Anduin_Vale Wrakyaburg Central_Vale Gladden_Fields Lowest_Anduin_Vale Pezarsan Far_Low_Anduin West_Mirkwood"),
    ("Dale & Erebor", "Dale Esgaroth Withered Celduin Celduin_North Celduin_East"),
    ("Grey Mountains", "Grey_Mountains Grey_Foothills"),
    ("Iron Hills", "Iron_Hills Logathavuld South_Logathavuld Celduin_Far Celduin_Far_East"),
    ("Dorwinion", "Dorwinion South_Dorwinion Uldonavan Scatha Wintirion"),
    ("Rhun", "Rhun Mistrand Southern_Rhun Eastrhun Morad"),
    ("Far Rhun", "North_Rhun Kelepar Near_Rhun Forochel"),
]
seen = {}
for realm, names in REALMS:
    for n in names.split():
        assert n in prov, ("unknown", n)
        assert n not in seen, ("twice", n, seen.get(n), realm)
        seen[n] = realm
missing = sorted(set(prov) - set(seen))
print("realms", len(REALMS), "assigned", len(seen), "of", len(prov), "missing", missing)
md = ["| Realm | Provinces (DaC names) | # |", "|---|---|---|"]
for realm, names in REALMS:
    ns = names.split()
    md.append(f"| {realm} | {', '.join(n.replace('_', ' ') for n in ns)} | {len(ns)} |")
open(os.path.join(S, "me_realms.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
