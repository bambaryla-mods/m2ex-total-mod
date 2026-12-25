"""Warcraft knightly orders for SS6.3 (user 2026-12-14): Livonians -> Knights of the Tau, Teutons and Lazarites full replacement,
Red Cross -> the Eagle Watch, Montesa: old knights' model -> sergeants, Warcraft footmen -> knights.
Sergeants = Warcraft's human archers and crossbowmen with swords, spears, bows, crossbows, arquebuses and horses."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
sys.path[:0] = [str(TOOLS), str(TOOLS / "unit_models")]
import numpy as np  # noqa: E402

import lazarus_footmen as F  # noqa: E402
import build_gunmen as bg  # noqa: E402
import modeldb as M  # noqa: E402
import texio  # noqa: E402
from m2mesh import Mesh  # noqa: E402

LIB = F.DATA                                                         # UnitLibrary/WTW/data
SS = TOOLS.parent / "data"
SHIELDS = LIB.parents[1] / "Shields" / "wtw_militia"
STAGE = HERE / "_stage"
DIR = "unit_models/_Units/wtw_orders"                                # where everything goes in SS6.3
WARCRAFT = "unit_models/_Units/warcraft/"
AW, AH = 2048, 2048                                                  # weapon sheet (attachment half of every model here)

ORDERS = ["teutonic", "montesa", "tau", "eaglewatch", "lazarus"]
SERGEANTS = ["teutonic", "tau", "eaglewatch", "lazarus"]             # Montesa's sergeants wear the order's old knights
HELMET = {"teutonic": "LORDAERONhelm", "tau": "kulHELM", "eaglewatch": "stromHELM", "lazarus": "STORMhelm"}


def lib_entries():
    return {e["name"].lower(): e for e in M.parse(F.rd(F.DB))[2]}


def uv(m):
    return np.frombuffer(m.array(0), "<f4").reshape(-1, 2)


def bones(m):
    return bg.bone_names(m)


def group(m, name):
    return next(g for g in m.groups if g.name == name)


def empty(g, cat=None):
    g.tris = [(g.tris[0][0],) * 3]
    if cat:
        g.cat = cat
