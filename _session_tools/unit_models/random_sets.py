"""Random-flag officer sets (2026-11-18, user): ONE officer model shows one flag of a set, picked at random per unit
spawn (each battle). The knight bearer's flag category has 5 cloth groups (pole01..05, the engine picks one per man):
group k draws its cloth from tile k % n of a 2x2 attachment atlas, so a set holds up to 4 flags and the FIRST flag
comes up 2 times in 5 (with 3 flags: 2/2/1). Only the knight body can do this; the hat and the hussar grafts have one
cloth group.
Used by unit_banners.py (builds bearer_knight_r_<set> = small flags, bearer_knight_rb_<set> = big flags) and
prune_officers.py (keeps the members' flag_knight_<flag> sources so unit_banners can be rerun).

REGIONS (user: "group them by regions like in-game and have an officer per each ... try not to add new ones"): the
voivodeship flags already built, grouped by the in-game realm region whose provinces they cover. Realms with one
existing flag keep that flag's own officer (smolenskie = Novgorod, inflanckie = Livonia, braclawskie = Wild Fields,
kijowskie = Ukraine). woj_pomorskie (Gdansk) was rendered for the knight from its existing art.
NATIONS (user: "national small flags behind the european one"): the unmixed European regiments' second officer; each
unit takes the set of the countries most of its liveries come from (EU_UNITS)."""

RANDOM = {
    # in-game realm regions (provinces in brackets)
    "rg_prussia": ["woj_pomorskie", "woj_inowroclawskie", "woj_malborskie"],                  # Gdansk, Torun (Chelmno/Kuyavia-Pomerania art), Konigsberg
    "rg_greater_poland": ["woj_poznanskie", "woj_gnieznienskie", "woj_kaliskie", "silesia"],   # Gniezno, Wroclaw
    "rg_lesser_poland": ["woj_krakowskie", "woj_sandomierskie", "woj_mazowieckie", "woj_lubelskie"],  # Krakow, Warsaw, Sandomierz, Lodz
    "rg_ruthenia": ["woj_ruskie", "woj_belskie", "woj_podolskie"],                            # Zhytomyr, Lviv
    "rg_lithuania": ["woj_wilenskie", "woj_trockie", "woj_zmudzkie"],                         # Suwalki, Grodno, Vilnius
    # medieval nations for the European regiments
    "eu_west": ["royal_banner_england", "france_royal", "castile_leon", "royal_banner_scotland"],
    "eu_north": ["hre", "denmark", "norway", "sweden"],
    "eu_east": ["hungary_angels", "kingdom_poland", "pogon_banner", "woj_ruskie"],   # no Muscovy; Ruthenia in (user, 2026-11-18)
    "eu_south": ["venice", "milan", "sicily", "senyera"],
}
# voivodeship -> its region set (unit_banners maps the per-city officers of UNITS through this)
REGION_OF = {f: k for k, fs in RANDOM.items() if k.startswith("rg_") for f in fs}
REGION_OF.update({"woj_brzeskokujawskie": "rg_greater_poland", "woj_plockie": "rg_lesser_poland"})

# unmixed European regiments -> nation set (majority of the 4 liveries mixed_single kept; ties by hand)
EU_UNITS = {
    "European Cavalry Retainers": "eu_west", "European Feudal Knights": "eu_north", "European Mailed Knights": "eu_west",
    "European Mounted Sergeants": "eu_south", "European Horse Archers": "eu_east", "European Mounted Crossbowmen": "eu_south",
    "European Pistoliers": "eu_north", "European Mounted Arquebusiers": "eu_west", "European Spear Militia": "eu_west",
    "European Spearmen": "eu_south", "European Pikemen": "eu_north", "European Landsknecht Pikemen": "eu_north",
    "European Halberdiers": "eu_west", "European Men-at-Arms": "eu_south", "European Dismounted Knights": "eu_north",
    "European Foot Knights": "eu_west", "European Axemen": "eu_north", "European Two-Handed Swordsmen": "eu_north",
    "European Sword Militia": "eu_east", "European Levy Archers": "eu_west", "European Archers": "eu_west",
    "European Longbowmen": "eu_west", "European Crossbowmen": "eu_north", "European Pavise Crossbowmen": "eu_south",
    "European Arquebusiers": "eu_east", "European Late Arquebusiers": "eu_south", "European Skirmishers": "eu_south",
}
