"""Terrain tags after a map change: bm_snow / bm_shore (beast_terrain.py) and bm_steppe (pit_lords.py) on the
descr_regions resource lines + their two .nut files. Only the region parts of those tools; no unit or building edits.
Needs province_terrain.json of the new map (province_terrain.py)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); T = os.path.abspath(os.path.join(HERE, "..", "..")); sys.path[:0] = [T, os.path.join(T, "unit_models")]; os.chdir(os.path.dirname(T))
import beast_terrain as BT, pit_lords as PL
C = BT.classify(); new = BT.regions_text(C); open(BT.REGIONS, "w", encoding="latin-1", newline="").write(new); open(BT.NUT, "w", encoding="utf-8", newline="\n").write(BT.nut_text(C))
S = PL.steppe(); new = PL.regions(S); open(BT.REGIONS, "w", encoding="latin-1", newline="").write(new); open(PL.NUT, "w", encoding="utf-8", newline="\n").write(PL.nut(S))
print("snow", sum(v["kind"] == "snow" for v in C.values()), "shore", sum(v["kind"] == "shore" for v in C.values()), "steppe", len(S))
