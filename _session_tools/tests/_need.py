"""Skip a test whose SOURCE was deleted on purpose, and say which one.

Many tests here guard one-shot builders that read another mod's files, or compare the live files with a copy taken
before the build. Those sources are gone for good (user: backups deleted 2026-12-05, the unit libraries and
Divide and Conquer later), so the builders cannot run again and neither can the tests of their input side. What the
builders LEFT in the mod is checked by test_live_units.py. If a source ever comes back, its tests run again.

    @need("MEDM")          on a test method or a whole class
    missing("MEDM")        for a file that reads the source while it is imported
"""
import os
import unittest

_MOD = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
_GAME = os.path.abspath(os.path.join(_MOD, "..", ".."))
SOURCES = {
    "MEDM": os.path.join(_GAME, "UnitLibrary", "MEDM_1185"),
    "CRPFR": os.path.join(_GAME, "UnitLibrary", "CRPFR"),
    "DAC": os.path.join(_GAME, "mods", "Divide_and_Conquer_EUR"),
}


def missing(*names):
    """the sources that are gone; a name outside SOURCES is a path inside the mod folder"""
    return [n for n in names if not os.path.exists(SOURCES.get(n) or os.path.join(_MOD, n))]


def need(*names):
    gone = missing(*names)
    return unittest.skipIf(gone, "source deleted: " + ", ".join(gone))
