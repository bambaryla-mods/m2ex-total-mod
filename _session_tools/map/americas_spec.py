"""Write regions_americas.json: provinces for North America, South America (+ the Caribbean meadow band) and south
India on the extended map (2026-11-13). Positions use the same projections as extend_americas.py (new frame).
usage: python americas_spec.py
"""
import json, os
import numpy as np
from scipy.special import erf

A_, C_, W_ = 2.43, 780.0, 900.0
u = np.linspace(-6000, 6000, 24001)
Gu = (u + A_ * W_ * np.sqrt(np.pi) / 2 * (erf((u - C_) / W_) + erf(C_ / W_))) / 15.0


def na(lon, lat):
    ukm = 111.2 * (lon + 96.1) * np.cos(np.radians(lat))
    row = 530.0 - np.interp(ukm, u, Gu)
    dx = 54.0 * np.exp(-((row - 222.0) / 80.0) ** 2) + 45.0 * np.exp(-((row - 565.0) / 60.0) ** 2)   # Florida bump + Mexico east (v2)
    return [int(round(396.0 - (lat - 19.0) * 7.4 + dx)), int(round(row))]


def sa(lon, lat):
    return [int(round(420 + 14.8 * (lon + 79.5) * np.cos(np.radians(lat)))), int(round(520 + (12.5 - lat) * 14.8))]   # v2: top at the Sahara frontier


def ind(lon, lat):
    return [int(round(1419.5 + (lon - 61) * 10)), int(round(119 + (58 - lat) * 14.8))]


# name, province display, projection, lon, lat (or x,row for "xy"), kind, level, template, resources, port
NA = [
 ("Tenochtitlan", "Anahuac", 99.1, 19.4, "town", "city", "Sygnak", ["gold", "dyes"], False),
 ("Tamtoc", "Huasteca", 98.9, 21.9, "town", "town", "Sygnak", ["cotton", "dyes"], False),
 ("Culiacan", "Sinaloa", 107.4, 24.8, "town", "village", "Sygnak", ["silver", "fish"], False),
 ("Ures", "Sonora", 110.3, 29.4, "town", "village", "Sygnak", ["silver"], False),
 ("Paquime", "Casas Grandes", 107.9, 30.4, "town", "town", "Sygnak", ["dyes", "wool"], False),
 ("Loreto", "Baja California", 111.3, 26.0, "town", "village", "Sygnak", ["fish"], False),
 ("Pueblo Bonito", "Chaco", 107.96, 36.06, "town", "town", "Sygnak", ["dyes", "silver"], False),
 ("Snaketown", "Hohokam", 111.9, 33.2, "town", "village", "Sygnak", ["cotton"], False),
 ("Caddo", "Caddo Lands", 95.0, 31.6, "town", "town", "Sygnak", ["grain", "furs"], False),
 ("Karankawa", "Texas Coast", 97.0, 28.0, "town", "village", "Sygnak", ["fish", "dogs"], False),
 ("Etzanoa", "Wichita", 97.0, 37.1, "town", "village", "Sygnak", ["grain", "furs"], False),
 ("Pawnee", "Platte", 98.0, 41.2, "town", "village", "Sygnak", ["furs", "dogs"], False),
 ("On-a-Slant", "Mandan", 100.9, 46.8, "town", "village", "Sygnak", ["grain", "furs"], False),
 ("Spiro", "Spiro", 94.6, 35.3, "town", "town", "Perm", ["grain", "dyes"], False),
 ("Cahokia", "Mississippi", 90.06, 38.66, "town", "large_town", "Perm", ["grain", "timber"], False),
 ("Moundville", "Black Warrior", 87.6, 33.0, "town", "town", "Perm", ["grain"], False),
 ("Emerald Mound", "Natchez", 91.3, 31.6, "town", "town", "Perm", ["cotton", "fish"], False),
 ("Etowah", "Coosa", 84.8, 34.1, "town", "town", "Perm", ["grain", "timber"], False),
 ("Ocale", "Timucua", 82.1, 29.2, "town", "village", "Perm", ["fish", "timber"], False),
 ("Mound Key", "Calusa", 81.9, 26.4, "town", "village", "Perm", ["fish"], True),
 ("Werowocomoco", "Tsenacommacah", 76.7, 37.4, "town", "town", "Perm", ["tobacco", "fish"], True),
 ("Manahatta", "Lenapehoking", 74.0, 40.7, "town", "town", "Perm", ["fish", "furs"], True),
 ("Onondaga", "Haudenosaunee", 76.1, 43.0, "castle", "town", "Perm", ["furs", "timber"], False),
 ("Ossossane", "Huronia", 79.9, 44.6, "town", "village", "Perm", ["furs", "grain"], False),
 ("Hochelaga", "Hochelaga", 73.6, 45.5, "town", "village", "Perm", ["furs", "timber"], False),
 ("Stadacona", "Stadacona", 71.2, 46.8, "town", "village", "Perm", ["furs", "fish"], False),
 ("Patuxet", "Dawnland", 70.7, 41.9, "town", "village", "Perm", ["fish", "timber"], True),
 ("Kjipuktuk", "Mikmakik", 63.6, 44.6, "town", "village", "Perm", ["fish", "timber"], True),
 ("Leifsbudir", "Vinland", 55.5, 51.6, "castle", "village", "Perm", ["timber", "fish"], True),
 ("Nain", "Labrador", 61.7, 56.5, "town", "village", "Perm", ["furs"], False),
 ("SunWatch", "Fort Ancient", 84.2, 39.7, "town", "village", "Perm", ["grain", "furs"], False),
 ("Aztalan", "Aztalan", 88.9, 43.1, "town", "village", "Perm", ["grain", "furs"], False),
 ("Michilimackinac", "Anishinaabe", 84.7, 45.8, "town", "village", "Perm", ["furs", "fish"], False),
 ("Moose Factory", "James Bay", 80.6, 51.3, "town", "village", "Perm", ["furs"], False),
 ("Kitchi", "Hudson Bay", 94.2, 58.8, "town", "village", "Perm", ["furs"], False),
 ("Red River", "Assiniboia", 97.1, 49.9, "town", "village", "Sygnak", ["furs", "grain"], False),
 ("Wanuskewin", "Saskatchewan", 106.6, 52.2, "town", "village", "Sygnak", ["furs", "dogs"], False),
 ("Napi", "Blackfoot", 112.5, 49.0, "town", "village", "Sygnak", ["furs", "dogs"], False),
 ("Wind River", "Shoshone", 109.0, 43.0, "castle", "village", "Sygnak", ["furs", "iron"], False),
 ("Yuta", "Ute", 106.5, 39.0, "castle", "village", "Sygnak", ["silver", "furs"], False),
 ("Lovelock", "Great Basin", 118.5, 40.2, "town", "village", "Sygnak", ["silver"], False),
 ("Syuxtun", "Chumash", 119.7, 34.4, "town", "village", "Sygnak", ["fish", "gold"], True),
 ("Ohlone", "Ohlone", 122.1, 37.5, "town", "village", "Sygnak", ["gold", "fish"], False),
 ("Celilo", "Columbia", 121.0, 45.6, "town", "village", "Perm", ["fish", "timber"], False),
 ("Ozette", "Makah", 124.4, 48.2, "town", "village", "Perm", ["fish", "timber"], False),
 ("Athabasca", "Athabasca", 111.5, 58.7, "town", "village", "Perm", ["furs"], False),
 ("Tinde", "Great Slave", 114.4, 62.5, "town", "village", "Perm", ["furs"], False),
 ("Sitka", "Tlingit", 135.3, 57.1, "town", "village", "Perm", ["timber", "fish"], False),
 ("Yukon", "Yukon", 147.7, 64.8, "town", "village", "Perm", ["gold", "furs"], False),
 ("Unalakleet", "Norton Sound", 160.8, 63.9, "town", "village", "Perm", ["fish", "furs"], False),
 ("Kodiak", "Alutiiq", 153.5, 59.8, "town", "village", "Perm", ["fish", "furs"], False),
]
SA = [
 ("Cartagena", "Calamar", -75.5, 10.4, "town", "town", "Kerman", ["gold", "fish"], False),
 ("Tairona", "Sierra Nevada", -73.9, 11.0, "castle", "village", "Kerman", ["gold"], False),
 ("Riohacha", "Guajira", -72.9, 11.5, "town", "village", "Kerman", ["dyes", "fish"], False),
 ("Maracaibo", "Coquivacoa", -71.6, 10.6, "town", "town", "Kerman", ["fish", "dyes"], False),
 ("Coro", "Falcon", -69.7, 11.4, "town", "village", "Kerman", ["wool", "fish"], False),
 ("Caracas", "Caracas", -66.9, 10.5, "town", "town", "Kerman", ["chocolate", "sugar"], False),
 ("Cumana", "Paria", -64.2, 10.5, "town", "village", "Kerman", ["fish", "chocolate"], False),
 ("Barinas", "Llanos", -70.2, 8.6, "town", "village", "Kerman", ["dogs", "tobacco"], False),
 ("Apure", "Apure", -67.5, 7.9, "town", "village", "Kerman", ["dogs", "wool"], False),
 ("Angostura", "Orinoco", -63.5, 8.1, "town", "town", "Kerman", ["chocolate", "timber"], False),
 ("Antioquia", "Antioquia", -75.6, 6.25, "castle", "village", "Kerman", ["gold", "silver"], False),
 ("Bacata", "Muisca", -74.1, 4.6, "town", "large_town", "Kerman", ["gold", "dyes"], False),
 ("Popayan", "Cauca", -76.6, 2.4, "town", "village", "Kerman", ["gold"], False),
 ("Quito", "Quitu", -78.5, -0.2, "castle", "town", "Kerman", ["gold", "wool"], False),
 ("Caqueta", "Caqueta", -75.6, 1.6, "town", "village", "Kerman", ["timber", "dyes"], False),
 ("Mitu", "Vaupes", -70.2, 1.2, "town", "village", "Kerman", ["timber", "dyes"], False),
 ("Sao Gabriel", "Rio Negro", -67.1, -0.1, "town", "village", "Kerman", ["timber", "spices"], False),
 ("Pacaraima", "Roraima", -61.0, 4.5, "castle", "village", "Kerman", ["gold"], False),
 ("Boa Vista", "Rio Branco", -60.7, 2.8, "town", "village", "Kerman", ["dogs", "timber"], False),
 ("Kyk-over-al", "Essequibo", -58.6, 6.4, "town", "village", "Kerman", ["sugar", "timber"], False),
 ("Paramaribo", "Suriname", -55.2, 5.8, "town", "village", "Kerman", ["sugar", "chocolate"], False),
 ("Cayenne", "Cayenne", -52.3, 4.9, "town", "village", "Kerman", ["spices", "timber"], False),
 ("Macapa", "Amapa", -51.1, 0.2, "town", "village", "Kerman", ["timber", "fish"], False),
 ("Tomebamba", "Canari", -79.0, -2.9, "castle", "town", "Kerman", ["gold", "wool"], False),
 ("Guayaquil", "Huancavilca", -79.9, -2.2, "town", "village", "Kerman", ["fish", "timber"], False),
 ("Tumbes", "Tumbes", -80.45, -3.6, "town", "village", "Kerman", ["fish", "cotton"], False),
 ("Chan_Chan", "Chimor", -79.0, -8.1, "town", "large_town", "Kerman", ["gold", "cotton"], False),
 ("Cajamarca", "Cajamarca", -78.5, -7.2, "castle", "town", "Kerman", ["silver", "wool"], False),
 ("Chachapoyas", "Kuelap", -77.9, -6.2, "castle", "village", "Kerman", ["wool", "timber"], False),
 ("Pucallpa", "Ucayali", -74.5, -8.4, "town", "village", "Kerman", ["timber", "dyes"], False),
 ("Iquitos", "Maynas", -73.25, -3.75, "town", "village", "Kerman", ["timber", "spices"], False),
 ("Tefe", "Solimoes", -64.7, -3.35, "town", "village", "Kerman", ["timber", "fish"], False),
 ("Manaus", "Manaos", -60.0, -3.1, "town", "town", "Kerman", ["timber", "spices"], False),
 ("Porto_Velho", "Madeira", -63.9, -8.76, "town", "village", "Kerman", ["timber", "gold"], False),
 ("Santarem", "Tapajos", -54.7, -2.45, "town", "town", "Kerman", ["chocolate", "fish"], False),
 ("Altamira", "Xingu", -52.2, -3.2, "town", "village", "Kerman", ["timber", "dyes"], False),
 ("Belem", "Grao-Para", -48.5, -1.45, "town", "town", "Hormuz", ["spices", "sugar"], True),
 ("Maraba", "Tocantins", -49.1, -5.4, "town", "village", "Kerman", ["timber", "iron"], False),
 ("Sao_Luis", "Maranhao", -44.3, -2.5, "town", "town", "Hormuz", ["sugar", "fish"], True),
 ("Teresina", "Parnaiba", -42.8, -5.1, "town", "village", "Kerman", ["cotton", "dogs"], False),
 ("Fortaleza", "Ceara", -38.5, -3.7, "town", "village", "Kerman", ["cotton", "fish"], False),
 ("Natal", "Potiguara", -35.2, -5.8, "town", "village", "Kerman", ["sugar", "fish"], False),
 ("Olinda", "Pernambuco", -34.85, -8.0, "town", "town", "Hormuz", ["sugar", "dyes"], True),
]
CARIB = [   # v2: the meadow transition under Libya (where South America proper would be sea): Taino chiefdoms
 ("Xaragua", "Hispaniola", 700, 572), ("Maguana", "Cibao", 770, 590), ("Higuey", "Higuey", 840, 605),
 ("Boriken", "Borinquen", 900, 615), ("Cubanacan", "Cuba", 950, 640),
]
IND = [
 ("Somnath", "Saurashtra", 70.4, 20.9, "town", "town", "Kerman", ["cotton", "fish"], False),
 ("Surat", "Lata", 72.8, 21.2, "town", "town", "Hormuz", ["textiles", "spices"], True),
 ("Sopara", "Konkan", 72.8, 19.4, "town", "village", "Kerman", ["fish", "spices"], False),
 ("Devagiri", "Seuna", 75.2, 19.9, "castle", "large_town", "Kerman", ["cotton", "iron"], False),
 ("Chanda", "Gondwana", 79.3, 19.9, "town", "village", "Kerman", ["ivory", "timber"], False),
 ("Kalyani", "Chalukya", 76.9, 17.9, "town", "town", "Kerman", ["cotton", "grain"], False),
 ("Warangal", "Kakatiya", 79.6, 18.0, "castle", "town", "Kerman", ["iron", "cotton"], False),
 ("Vengi", "Andhra", 81.1, 16.2, "town", "town", "Kerman", ["cotton", "fish"], False),
 ("Goa", "Gomantak", 73.9, 15.5, "town", "town", "Hormuz", ["spices", "fish"], True),
 ("Hampi", "Vijayanagara", 76.5, 15.3, "town", "large_town", "Kerman", ["gold", "cotton"], False),
 ("Mangalore", "Tulu Nadu", 74.9, 12.9, "town", "village", "Kerman", ["spices", "fish"], False),
 ("Calicut", "Malabar", 75.8, 11.25, "town", "town", "Hormuz", ["spices", "textiles"], True),
 ("Kanchipuram", "Tondaimandalam", 79.7, 12.8, "town", "town", "Kerman", ["silk", "textiles"], False),
 ("Thanjavur", "Chola", 79.1, 10.8, "town", "large_town", "Kerman", ["grain", "silk"], False),
 ("Madurai", "Pandya", 78.1, 9.9, "town", "town", "Kerman", ["spices", "textiles"], False),
 ("Kollam", "Venad", 76.6, 8.9, "town", "village", "Kerman", ["spices", "fish"], False),
 ("Anuradhapura", "Lanka", 80.4, 8.35, "town", "town", "Kerman", ["spices", "ivory"], True),
]
POP = {"village": 700, "town": 1800, "large_town": 4000, "city": 8000}
out = []
for n, d, lo, la, k, lv, tp, res, port in NA:
    out.append(dict(sett=n, prov=n.replace(" ", "_").replace("-", "_") + "_Province", disp=d, centre=na(-lo, la), rad=8, kind=k, level=lv,
                    pop=POP[lv], template=tp, res=res, port=port, clear=True))
for n, d, lo, la, k, lv, tp, res, port in SA:
    out.append(dict(sett=n, prov=n.replace(" ", "_").replace("-", "_") + "_Province", disp=d, centre=sa(lo, la), rad=7, kind=k, level=lv,
                    pop=POP[lv], template=tp, res=res, port=port, clear=True))
for n, d, x, r in CARIB:
    out.append(dict(sett=n, prov=n + "_Province", disp=d, centre=[x, r], rad=14, kind="town", level="village", pop=900,
                    template="Kerman", res=["sugar", "tobacco"], port=False, optional=True))
for n, d, lo, la, k, lv, tp, res, port in IND:
    out.append(dict(sett=n, prov=n.replace(" ", "_") + "_Province", disp=d, centre=ind(lo, la), rad=6, kind=k, level=lv,
                    pop=POP[lv], template=tp, res=res, port=port, clear=True))
for e in out:
    e["sett"] = e["sett"].replace(" ", "_").replace("-", "_")       # settlement keys without spaces (display name kept in disp)
spec = {"_doc": "Americas + south India provinces (2026-11-13), generated by americas_spec.py. New frame (map 1674x887).",
        "passes": [["Loreto", "Ures"], ["Yuta", "Pueblo_Bonito"], ["Moose_Factory", "Michilimackinac"], ["Cajamarca", "Chan_Chan"]], "reach": 75,
        "cand_boxes": [[0, 400, 0, 887], [400, 1080, 440, 887], [1080, 1420, 662, 887], [1420, 1674, 662, 887], [396, 460, 180, 250]],
        "seam_boxes": [[1420, 1624, 640, 690], [960, 1100, 640, 700]],
        "new": out}
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "regions_americas.json")
json.dump(spec, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(len(out), "provinces ->", p)
for e in out[:3]:
    print(e["sett"], e["centre"])
