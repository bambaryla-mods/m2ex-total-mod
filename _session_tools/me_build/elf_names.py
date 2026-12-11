"""Plain names for the Lindon and Noldor (noldor) units (user, 2026-11-24: DaC's Sindarin/Quenya names were 'crazy';
'just Noldor Spearmen, guardsmen, knights etc'). Display names only (export_units.txt); types and descriptions stay.
usage: python elf_names.py [--dry]        backup: data/_backup_me_lookcheck_2026-11-24"""
import os, re, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))
EDU, TXT = os.path.join(SD, "export_descr_unit.txt"), os.path.join(SD, "text", "export_units.txt")
BACKUP = os.path.join(SD, "_backup_me_lookcheck_2026-11-24")
NAMES = {
    # Lindon
    "me_lindar_guards": "Lindon Swordsmen", "me_sindar_spearmen": "Lindon Spearmen", "me_lindon_longspears": "Lindon Pikemen",
    "me_lindar_bowmen": "Lindon Bowmen", "me_sindar_archers": "Lindon Archers", "me_lindar_mariners": "Lindon Mariners",
    "me_sindar_riders": "Lindon Riders", "me_sindar_axemen": "Lindon Axemen", "me_heavy_falathrim_spears": "Lindon Spear Guard",
    "me_mithlond_nobles": "Lindon Noble Pikemen", "me_heavy_falathrim_archers": "Lindon Longbowmen",
    "me_heavy_falathrim_shipwrights": "Lindon Shipwrights", "me_heavy_falathrim_skirmishers": "Lindon Horse Archers",
    "me_heavy_falathrim_wavebreakers": "Lindon Wavebreakers", "me_heavy_falathrim_axeguard": "Lindon Axeguard",
    "me_falas_lords": "Lindon Guardsmen", "me_eregion_warriors": "Lindon Blademasters", "me_lindon_chariot": "Lindon Chariots",
    # Noldor (noldor)
    "me_mornhith_warriors": "Noldor Swordsmen", "me_shadowblades_of_himring": "Noldor Shadowblades",
    "me_gathring_shieldbearers": "Noldor Shieldbearers", "me_noldorinwe_spearmen": "Noldor Spearmen",
    "me_guardians_of_eregion": "Noldor Spear Guard", "me_eregion_moon_guard": "Noldor Moon Guard",
    "me_sentinels_of_feanor": "Noldor Pikemen", "me_eregion_pikemen": "Noldor Heavy Pikemen",
    "me_helevorn_pikemen": "Noldor Shoreguard", "me_feanturi_halberdiers": "Noldor Halberdiers",
    "me_daerbor_archers": "Noldor Archers", "me_doross_archers": "Noldor Bowmen", "me_hirneryn_marchwardens": "Noldor Marchwardens",
    "me_noldorinwe_wardens": "Noldor Wardens", "me_carnil_sharpshooters": "Noldor Sharpshooters",
    "me_seregil_riders": "Noldor Riders", "me_carinquar_riders": "Noldor Horse Archers",
    "me_ost_in_edhil_rangers": "Noldor Mounted Rangers", "me_celegorm_hunters": "Noldor Hunters",
    "me_maglor_knights": "Noldor Knights", "me_feanorian_lancers": "Noldor Lancers", "me_vanda_etyangoldi": "Noldor Royal Knights",
    "me_dagnir_swordmasters": "Noldor Swordmasters", "me_ost_in_edhil_champions": "Noldor Champions",
    "me_maedhros_oathsworn": "Noldor Oathsworn", "me_noldorinwe_guardians": "Noldor Guardsmen",
    "me_noldor_honourguard": "Noldor Honour Guard", "me_eregion_smiths": "Noldor Forge Guard",
    "me_eregion_avengers": "Noldor Avengers", "me_alqualonde_accursed": "Noldor Kinslayers",
    "me_reavers_of_the_dark_coast": "Noldor Reavers",
}


def apply(dry):
    edu = open(EDU, encoding="latin-1").read()
    dic = {}
    for b in re.split(r"\r?\n(?=type\s)", edu):
        m = re.match(r"type\s+(\S+)", b)
        if m and m.group(1) in NAMES:
            dic[m.group(1)] = re.search(r"(?m)^dictionary[ \t]+([^;\s]+)", b).group(1)   # 'me_x;Comment' happens
    missing = sorted(set(NAMES) - set(dic))
    if missing:
        raise SystemExit(f"not in the EDU: {missing}")
    t = open(TXT, encoding="utf-16", newline="").read()
    n = 0
    for typ, name in NAMES.items():
        t, k = re.subn(r"(?m)^(\{" + re.escape(dic[typ]) + r"\})[^\r\n]*", lambda m: m.group(1) + name, t, count=1)
        n += k
    print(f"renamed {n} of {len(NAMES)}", "(dry)" if dry else "")
    if dry:
        return
    os.makedirs(BACKUP, exist_ok=True)
    dst = os.path.join(BACKUP, "export_units.before_elf_names.txt")
    if not os.path.exists(dst):
        shutil.copy2(TXT, dst)
    open(TXT, "w", encoding="utf-16", newline="").write(t)
    bin_ = TXT + ".strings.bin"
    if os.path.exists(bin_):
        os.remove(bin_)


if __name__ == "__main__":
    apply("--dry" in sys.argv)
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
