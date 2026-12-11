"""Ondontian Folly (user 2026-12-04): one more province in the Mangazeya realm -> regions_siberia_folly.json.
usage: python siberia_folly_spec.py      (re-run resets the spec; east_regions.py writes colours/seeds into it)

User: "a place where there's like a straight forest and it meets the snow" - the straight east wall of the impassable
taiga belt at x 1560 (rows ~5-65) against the permafrost; a big city with a strong beastmen presence, simulating how
the Ondonti tried to subjugate the beastmen forests. Province = the Wasteland west of Mangazeya_Province (permafrost
strip + a band of the forest wall); the west and south edges of the candidate area are staggered per row.
"""
import os, json
import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "regions_siberia_folly.json")
GARRISON = ["Minotaurs", "Minotaurs", "Bestigor Herd", "Bestigor Herd", "Bestigor Herd", "Gor Shieldbearers",
            "Gor Shieldbearers", "Gor Shieldbearers", "Gor Herd", "Gor Herd", "Gor Herd", "Ungor Spearmen",
            "Ungor Spearmen", "Ungor Raiders", "Centigors", "Centigors"]
_nz = ndimage.gaussian_filter(np.random.default_rng(1590).standard_normal(200), 3.0); _nz = _nz / np.abs(_nz).max()
BOXES = [[int(round(1541 + 7 * _nz[r])), 1600, r, r + 1] for r in range(0, 64)]          # ragged west edge in the forest
BOXES += [[int(round(1556 + 5 * _nz[r + 100])), 1600, r, r + 1] for r in range(64, 72)]  # ragged south tail
spec = {
    "_doc": __doc__.strip().splitlines()[0],
    "cand_boxes": BOXES, "seam_boxes": [], "reach": 60, "passes": [],
    "ref_tile": [1553, 136], "preview_box": [1500, 1700, 0, 120],
    "new": [{"sett": "Ondontian_Folly", "prov": "Ondontian_Folly_Province", "disp": "Ondontian Folly",
             "sett_disp": "Ondontian Folly", "kind": "town", "level": "large_city", "pop": 15000,
             "centre": [1564, 32], "rad": 4, "owner": "forest", "template": "Mangazeya", "res": ["furs", "timber"],
             "garrison": GARRISON, "realm": "Mangazeya"}],
}
json.dump(spec, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("->", OUT)
