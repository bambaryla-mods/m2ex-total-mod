"""Spear -> halberd / pike conversion (plan Task 4, 2026-11-23). A thin wrapper over build_gunmen.build: the "gun" is a
polearm donor, every primaryactive group gets it, shield groups become the sidearm (two-handed weapons, no shield).

Donors (loose meshes in SS6.3, human rig):
  halberd: crp_halb_krakow (base-game halberd militia mesh via CRPFR), primary + secondary halberd grips and its own
           MTW2_Halberd_Primary / MTW2_Halberd_Secondary mount
  pike:    Pike_Militia (base-game pike militia: pike_0 + its own sword secondary_10), MTW2_Pike with a sword sidearm

convert(src_entry, weapon, out_name, out_dir, faction) -> build_gunmen manifest record
  (name, mesh, body, att, sprite, mount; textures it changed are written to out_dir and referenced as
   unit_models/_Units/ss63_custom/<file>, like the gunmen, so install_gunmen-style installs copy out_dir there)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_gunmen as bg

DATA = os.path.abspath(os.path.join(HERE, "..", "..", "data"))
bg.GUNS.setdefault("halberd", dict(
    model="crp_halb_krakow", mesh="unit_models/_Units/crpfr_halberds/_Units/LN_Peasant_Padded/halberd_militia_lod0.mesh",
    group="halberd primary_44", sec_group="halberd secondary_46"))          # mount + textures from the donor entry
# pike donor carries its OWN sword: spear targets usually have no sword, and without sec_group build_gunmen reuses the
# target's old spear as the sidearm (2026-11-23 test). Pike_Militia = the base-game pike militia mesh (7 arrays, as
# build_gunmen needs; southron_pikemen has only 5), pike_0 + sword secondary_10.
bg.GUNS.setdefault("pike", dict(
    model="Pike_Militia", mesh="unit_models/_Units/LN_Peasant_Padded/pike_militia_lod0.mesh",
    group="pike_0", sec_group="sword secondary_10",
    # its own sheets are base-game (packed); the same layouts exist loose in SS6.3
    body="unit_models/_Units/LN_Peasant_Padded/textures/LN_peasant_france.texture",
    body_norm="unit_models/_Units/LN_Peasant_Padded/textures/LN_peasant_normal.texture",
    att="unit_models/AttachmentSets/final european light_england_diff.texture",
    mount=dict(type="None", pskel="MTW2_Pike", sskel="MTW2_Non_Shield", pri=["MTW2_Pike_primary"], sec=["MTW2_Sword_Primary"])))


# targets with neither shields nor sidearm groups (MEDM Sergeant Spearmen): the polearm alone, no secondary weapon
bg.GUNS.setdefault("pike_nosec", dict({k: v for k, v in bg.GUNS["pike"].items() if k != "sec_group"},
                                      mount=dict(type="None", pskel="MTW2_Pike", sskel="", pri=["MTW2_Pike_primary"], sec=[])))
bg.GUNS.setdefault("halberd_nosec", dict({k: v for k, v in bg.GUNS["halberd"].items() if k != "sec_group"},
                                         mount=dict(type="None", pskel="MTW2_Halberd_Primary", sskel="", pri=["MTW2_Pike_primary"], sec=[])))


def convert(src_entry, weapon, out_name, out_dir, faction="commonwealth", **opts):
    assert weapon in ("halberd", "pike"), weapon
    bg.TARGETS[out_name] = (src_entry, faction, weapon, opts)
    try:
        return bg.build(DATA, out_dir, out_name)
    except AssertionError as e:
        if "nowhere to put the secondary weapon" not in str(e):
            raise
    # no shield and no sidearm groups: replace the primary only (build_gunmen's keep_shields path touches nothing else)
    bg.TARGETS[out_name] = (src_entry, faction, weapon + "_nosec", dict(opts, keep_shields=True))
    return bg.build(DATA, out_dir, out_name)
