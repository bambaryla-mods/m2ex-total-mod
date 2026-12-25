"""Projection of the satellite world map (2026-12-17): real lon/lat <-> tiles. Tile coords are continuous:
tile x covers [x, x+1), vertex column vx sits at vx/2. Numbers agreed on the preview (mock1.py 11 0.9 50 665 165 .. 60)."""
import numpy as np
KX, SC, GAP, MDX, MDY, SLIDE = 11.0, 0.9, 50.0, 665, 165, 60.0
TOP, FRAME, CAP, PAC = 71.3, 8, 52.0, 22
KA = KX * SC


def Y(lat, k):
    """rows below the equator line (negative = north): Mercator-like to CAP degrees, then constant"""
    lat = np.asarray(lat, float); a = np.abs(lat)
    m = np.where(a <= CAP, np.degrees(np.arcsinh(np.tan(np.radians(np.minimum(a, CAP))))),
                 np.degrees(np.arcsinh(np.tan(np.radians(CAP)))) + (a - CAP) / np.cos(np.radians(CAP)))
    return -np.sign(lat) * m * k


_G = np.arange(-60, 75.01, 0.01)
inv_y = lambda r, k: np.interp(-np.asarray(r, float), -Y(_G, k), _G)


def slide(lat):
    t = np.clip((24 - np.asarray(lat, float)) / 17, 0, 1)
    return -SLIDE * t * t * (3 - 2 * t)


E0 = FRAME - float(Y(TOP, KX)); A0 = FRAME - float(Y(TOP, KA))
XI = FRAME + PAC + (-52.7 + 168) * KA + GAP                      # west tip of Ireland (10.4 W)
W = int(XI + (92 + 10.4) * KX) + FRAME
H = int(A0 + float(Y(-56, KA))) + 10 + FRAME
eur = lambda lon, lat: (float(XI + (lon + 10.4) * KX), float(E0 + Y(lat, KX)))
ame = lambda lon, lat: (float(FRAME + PAC + (lon + 168) * KA + slide(lat)), float(A0 + Y(lat, KA)))
fwd = lambda lon, lat: ame(lon, lat) if lon < -30 else eur(lon, lat)


def grid_eur(x, y):
    """x, y = 1-D tile coordinates -> lon (1-D), lat (1-D)"""
    return (np.asarray(x) - XI) / KX - 10.4, inv_y(np.asarray(y) - E0, KX)


def grid_ame(x, y):
    """-> lon (2-D, rows bend with the slide), lat (1-D)"""
    lat = inv_y(np.asarray(y) - A0, KA)
    return (np.asarray(x)[None, :] - FRAME - PAC - slide(lat)[:, None]) / KA - 168, lat
