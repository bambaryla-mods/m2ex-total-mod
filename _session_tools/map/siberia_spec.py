"""Far-east Siberia batch (user 2026-12-04): spec for east_regions.py + region_data.py -> regions_siberia.json.
usage: python siberia_spec.py            (writes regions_siberia.json next to this file; re-run resets the spec)

User zones (2026-12-04): a couple of provinces east of Altishahr (undead, mid garrisons); east of Semirechye the
desert-ish part undead, the green part rebels with Rhun militia; the empty land by the Irtysh realm "quite a few"
provinces, undead; north of that forest, beastmen; one big city roughly in the middle, the rest villages and
motte-and-baileys. Real Siberian names at their real places (tile = projection fitted on Tyumen..Almaliq, < 0.5 deg);
`centre` is [x, row]. owner: forest = beastmen, undead, slave = rebels.
"""
import os, json

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "regions_siberia.json")

BEAST = ["Gor Herd", "Ungor Spearmen", "Ungor Raiders"]
BEAST4 = BEAST + ["Gor Shieldbearers"]
UND = ["Undead Skeleton Spearmen", "Undead Skeleton Warriors", "Undead Zombies", "Undead Skeleton Spearmen"]
UND_BIG = UND + ["Undead Crypt Ghouls", "Undead Grave Guard Greatswords", "Undead Skeleton Spearmen",
                 "Undead Skeleton Warriors", "Undead Crypt Ghouls", "Undead Grave Guard Greatswords"]
TOMB = ["Tomb Skeleton Spearmen", "Tomb Skeleton Warriors", "Tomb Skeleton Archers", "Tomb Skeleton Horsemen"]
TOMB_MID = TOMB + ["Tomb Skeleton Spearmen", "Tomb Guard"]
RHUN = ["me_rhunnic_spears", "me_rhunnic_warriors", "me_loke_rim_spearmen", "me_rhunnic_warriors"]

# sett, display, kind, centre, owner, template, res, garrison, realm, extra
S = [
    # --- north: the Ob-Yenisei taiga and the tundra above it (beastmen)
    ("Mangazeya", "Mangazeya", "town", (1640, 10), "forest", "Tara", ["furs"], BEAST, "Mangazeya", {"rad": 7}),
    ("Turukhansk", "Turukhansk", "castle", (1698, 12), "forest", "Tara", ["furs", "fish"], BEAST, "Mangazeya", {"rad": 7}),
    ("Verkhneimbatsk", "Imbatsk", "town", (1686, 39), "forest", "Tara", ["furs"], BEAST, "Mangazeya", {}),
    ("Vakh", "Vakh", "town", (1647, 73), "forest", "Tara", ["furs"], BEAST, "Narym", {"rad": 7, "clear": True}),
    ("Narym", "Narym", "castle", (1624, 103), "forest", "Tara", ["furs", "fish"], BEAST4, "Narym", {"rad": 7, "clear": True}),
    ("Ketsk", "Ketsk", "castle", (1651, 108), "forest", "Tara", ["timber"], BEAST, "Narym", {"rad": 7, "clear": True}),
    ("Yartsevo", "Yartsevo", "castle", (1707, 84), "forest", "Tara", ["furs"], BEAST, "Yenisei", {"rad": 7, "clear": True}),
    ("Makovsky", "Makovsky", "castle", (1688, 111), "forest", "Tara", ["furs"], BEAST, "Yenisei", {"rad": 7, "clear": True}),
    ("Yeniseysk", "Yeniseysk", "town", (1711, 113), "forest", "Tara", ["furs", "fish"], BEAST4, "Yenisei", {"rad": 7, "clear": True}),
    ("Tomsk", "Tomsk", "town", (1657, 141), "forest", "Tara", ["furs", "timber"], BEAST4, "Chulym", {"rad": 6, "clear": True}),
    ("Mariinsk", "Mariinsk", "town", (1685, 146), "forest", "Tara", ["gold"], BEAST, "Chulym", {"rad": 6, "clear": True}),
    ("Achinsk", "Achinsk", "castle", (1709, 146), "forest", "Tara", ["grain"], BEAST, "Chulym", {"rad": 8, "clear": True}),
    ("Kolyvan", "Kolyvan", "town", (1637, 163), "forest", "Tara", ["timber"], BEAST, "Chulym", {"rad": 6, "clear": True}),   # beastmen: with Tomsk, so Kuznetsk is all undead
    # --- by the Irtysh realm: the upper Ob, the Altai and the upper Irtysh (undead); Biysk is the big city
    ("Barnaul", "Barnaul", "town", (1646, 189), "undead", "Semey", ["grain"], UND, "Kuznetsk", {"rad": 6, "clear": True}),
    ("Kuznetsk", "Kuznetsk", "castle", (1679, 183), "undead", "Semey", ["coal", "iron"], UND, "Kuznetsk", {"rad": 6, "clear": True}),
    ("Biysk", "Biysk", "town", (1661, 202), "undead", "Semey", ["grain", "wool"], UND_BIG, "Altai",
     {"level": "large_city", "pop": 15000, "rad": 6, "clear": True}),
    ("Ulala", "Ulala", "town", (1668, 224), "undead", "Semey", ["timber"], UND, "Altai", {"rad": 6}),
    ("Katon_Karagay", "Katon-Karagay", "town", (1665, 251), "undead", "Semey", ["wool"], UND, "Altai", {"rad": 6}),
    ("Kosh_Agach", "Kosh-Agach", "castle", (1697, 236), "undead", "Semey", ["wool"], UND, "Altai", {"rad": 9, "clear": True}),
    ("Zmeinogorsk", "Zmeinogorsk", "castle", (1630, 222), "undead", "Semey", ["silver"], UND, "Upper Irtysh", {"rad": 6}),
    ("Ust_Kamenogorsk", "Ust-Kamenogorsk", "castle", (1635, 241), "undead", "Semey", ["silver", "wool"], UND, "Upper Irtysh", {"rad": 6}),
    ("Zaysan", "Zaysan", "town", (1658, 280), "undead", "Semey", ["fish", "wool"], UND, "Upper Irtysh", {"rad": 6}),
    ("Altay", "Altay", "town", (1690, 274), "undead", "Semey", ["gold"], UND, "Upper Irtysh", {"rad": 6}),
    # --- east of Semirechye: Dzungaria (green = rebels with Rhun militia, desert = undead; by the partition's
    #     climate share 2026-12-04: Manas 62% desert -> undead, Karamay 52% green -> rebels)
    ("Chuguchak", "Chuguchak", "town", (1639, 290), "slave", "Kayalyk", ["wool"], RHUN, "Dzungaria", {"rad": 6}),
    ("Karamay", "Karamay", "town", (1658, 308), "slave", "Kayalyk", ["sulfur"], RHUN, "Dzungaria", {"rad": 6}),
    ("Manas", "Manas", "castle", (1675, 318), "undead", "Kayalyk", ["iron"], TOMB, "Dzungaria", {"rad": 7, "clear": True}),
    ("Beshbalik", "Beshbalik", "town", (1701, 334), "undead", "Kayalyk", ["silk"], TOMB, "Uyghuria", {"rad": 6}),
    ("Turpan", "Turpan", "town", (1702, 350), "undead", "Kayalyk", ["wine", "cotton"], TOMB, "Uyghuria", {"rad": 6}),
    # --- east of Altishahr: the Tarim (undead, mid garrisons)
    ("Kucha", "Kucha", "town", (1640, 368), "undead", "Aksu", ["cotton", "camels"], TOMB_MID, "Tarim Basin", {"rad": 6}),
    ("Karashahr", "Karashahr", "castle", (1676, 363), "undead", "Aksu", ["camels"], TOMB_MID, "Tarim Basin", {"rad": 6}),
    ("Cherchen", "Cherchen", "town", (1665, 408), "undead", "Aksu", ["gold"], TOMB_MID, "Tarim Basin", {"rad": 9, "clear": True}),
]

new = []
for sett, disp, kind, (x, row), owner, tmpl, res, gar, realm, extra in S:
    e = {"sett": sett, "prov": sett + "_Province", "disp": disp, "kind": kind, "level": "village",
         "pop": 800 if kind == "castle" else 900, "centre": [x, row], "owner": owner, "template": tmpl, "res": res,
         "garrison": gar, "realm": realm}
    e.update(extra)
    new.append(e)

import numpy as np
from scipy import ndimage
_nz = ndimage.gaussian_filter(np.random.default_rng(4242).standard_normal(200), 3.0)
_nz = _nz / np.abs(_nz).max()
STAGGER = [[int(round(1592 + 9 * _nz[r] + 2 * np.random.default_rng(r).random())), 1728, r, r + 1] for r in range(64)]

spec = {
    "_doc": __doc__.strip().splitlines()[0],
    # the top rows meet the Wasteland taiga west of x ~1596: a per-row staggered west edge, not a straight line
    "cand_boxes": STAGGER + [[1596, 1728, 64, 470]],
    "seam_boxes": [],
    "reach": 60,
    "ref_tile": [1553, 136],
    "preview_box": [1560, 1728, 0, 470],
    # the taiga mosaic seals the north: least-cost forest tracks to the open land (Makovsky/Tomsk side)
    "passes": [["Ketsk", "Makovsky"], ["Narym", "Ketsk"], ["Vakh", "Ketsk"], ["Yartsevo", "Makovsky"],
               ["Verkhneimbatsk", "Vakh"], ["Mangazeya", "Verkhneimbatsk"], ["Turukhansk", "Verkhneimbatsk"]],
    "new": new,
}
json.dump(spec, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(f"{len(new)} provinces -> {OUT}")
