"""A tiny fake mod on disk for the unitlib tests."""
from __future__ import annotations

import tempfile
from pathlib import Path


def lp(s: str) -> str:
    """A modeldb length-prefixed string."""
    return f"{len(s)} {s}"


EDU = """type             Test Unit
dictionary       test_unit      ; Test Unit
category         infantry
class            heavy
voice_type       Heavy
soldier          test_model, 40, 0, 1
attributes       sea_faring
ownership        england
"""


def modeldb_text(paths) -> str:
    # not a valid modeldb: just length-prefixed strings in a row, which is all
    # the tolerant path scan looks at
    return "22 serialization::archive 3 0 0 0 0 1 0 0\n" + "\n".join(lp(p) for p in paths) + "\n"


def make_mod(root: Path | None = None, name: str = "FakeMod") -> Path:
    base = Path(root or tempfile.mkdtemp(prefix="unitlib_"))
    mod = base / name
    d = mod / "data"
    um = d / "unit_models" / "_units" / "fake"
    (um / "textures").mkdir(parents=True)
    (um / "a_lod0.mesh").write_bytes(b"MESH-A" * 10)
    (um / "b lod0.mesh").write_bytes(b"MESH-B" * 10)           # space in the name
    (um / "orphan_lod0.mesh").write_bytes(b"ORPHAN" * 10)
    (um / "textures" / "a_diff.texture").write_bytes(b"TEX" * 10)
    (um / "textures" / "a_diff.dds").write_bytes(b"DDS" * 10)   # sibling
    (d / "unit_models" / "battle_models.modeldb").write_text(modeldb_text([
        "unit_models/_units/fake/a_lod0.mesh",
        "unit_models/_units/fake/b lod0.mesh",
        "unit_models/_units/fake/textures/a_diff.texture",
        "unit_models/_units/fake/textures/missing_norm.texture",
    ]), encoding="latin-1")
    (d / "export_descr_unit.txt").write_text(EDU, encoding="latin-1")
    (d / "text").mkdir()
    (d / "text" / "export_units.txt").write_text(
        "﻿{test_unit}Test Unit\n{test_unit_descr}A test.\n{test_unit_descr_short}Test.\n",
        encoding="utf-16-le")
    (d / "descr_mount.txt").write_text("type horse\nclass horse\nmodel fake_horse\n", encoding="latin-1")
    (d / "ui" / "units" / "england").mkdir(parents=True)
    (d / "ui" / "units" / "england" / "#test_unit.tga").write_bytes(b"CARD")
    (d / "ui" / "unit_info" / "england").mkdir(parents=True)
    (d / "ui" / "unit_info" / "england" / "test_unit_info.tga").write_bytes(b"INFO")
    (d / "animations").mkdir()
    (d / "animations" / "pack.idx").write_bytes(b"IDX")
    (d / "animations" / "pack.dat").write_bytes(b"DAT")
    (d / "settlements").mkdir()
    (d / "settlements" / "big.txt").write_text("not a unit file")
    (mod / "packs" / "MTW2_axe").mkdir(parents=True)
    (mod / "packs" / "MTW2_axe" / "x.cas").write_bytes(b"CAS")
    # siege engine: mesh names its texture inside the binary; bonemap named in descr
    se = d / "siege_engines"
    (se / "textures").mkdir(parents=True)
    (se / "ram.mesh").write_bytes(b"\x00\x01siege_engines/textures/ram_tex.texture\x00"
                                  b"\x00overlaytextures/dirt_01.texture\x00")
    (d / "overlaytextures").mkdir()
    (d / "overlaytextures" / "dirt_01.texture").write_bytes(b"DIRT")
    (se / "textures" / "ram_tex.texture").write_bytes(b"RAMTEX")
    (se / "ram_bonemap.xml").write_text("<x/>")
    (se / "ram_collision.cmi").write_bytes(b"CMI")
    (d / "descr_engines.txt").write_text(
        "type ram\nmodel data/siege_engines/ram.mesh\nbone_map siege_engines/ram_bonemap.xml\n"
        "collision siege_engines/ram_collision.CAS\n", encoding="latin-1")
    mm = d / "models_missile"
    (mm / "textures").mkdir(parents=True)
    (mm / "jav.cas").write_bytes(b"\x00textures\\jav_tex.tga\x00")
    (mm / "textures" / "jav_tex.tga").write_bytes(b"JAVTGA")
    (d / "descr_projectile.txt").write_text(
        f"projectile jav\nmodel mods/{name}/data/models_missile/jav.cas, 1\n", encoding="latin-1")
    (d / "descr_animals.txt").write_text("type dog\n", encoding="latin-1")
    # a sprite named by the modeldb, and its page next to it
    (um / "fake_sprite.spr").write_bytes(b"SPR")
    (um / "fake_sprite_000.texture").write_bytes(b"PAGE")
    db = d / "unit_models" / "battle_models.modeldb"
    db.write_text(db.read_text(encoding="latin-1") + lp("unit_models/_units/fake/fake_sprite.spr") + "\n",
                  encoding="latin-1")
    # M2TWEOP unit files at the mod root
    eop = mod / "eopData" / "resources" / "EOPunits"
    eop.mkdir(parents=True)
    (eop / "variant.txt").write_text(EDU.replace("Test Unit", "Test Unit EOP"), encoding="latin-1")
    return mod
