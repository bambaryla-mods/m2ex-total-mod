"""Viewer-comment batch 2 (user's comments.json + marks, 2026-12-02 afternoon). Data side only (EDU/EDB/text/armies/
modeldb rows/cards); new meshes come from comments_models2.py. Dry run by default; --apply writes.

  * DELETE the units marked to delete plus: Galadhrim Guards (aum Silvan Shieldsword, Arnor-only), Bardian Archers
    (-> Bardian Archers2), Boromir's/Denethor's/Faramir's regiments, the other Snaga Skirmishers (merged into Snaga
    Skirmishers, which takes Yrch), Gondor's Galadhrim Lancers / Iron Crossbowmen / Galadhrim Spears (Gondor was the
    only owner), and the five Numenorean units whose look becomes a Gondor top upgrade. Army slots get a same-role unit
    of the slot's faction.
  * Ownership: Beorning off Dale + Galadhrim; Dale Cavalry off Norgebor; Lindar Mariners -> Lindon; Mount Gram units ->
    Ondonti; gun_amroth_rifle -> Commonwealth Polonus (renamed Polish Riflemen) and a new Dol Amroth Riflemen takes its
    Dol Amroth + protectorate lines; Gondor Cavalry Militia -> Dol Amroth Cavalry Militia with Dol Amroth officers.
  * Angmar (dominion) gets its own Ballista + Catapult with crews on its Thrall model (off Rohan's).
  * Model orders per comment; Numenorean looks as Gondor's top armour level (23 = plate armourer); Boromir's Company =
    Gondor's general unit (Castamir look at 14 = heavy armourer); Steward's Guard = leader-only bodyguard (no recruit
    lines, super elite, Gondor officers; stewards_guard.nut does the swapping); Guardians of Carn Dum = Angmar's
    general unit (Witch-Knights deleted).
  * Dunland tier tags: recruit lines copied from a same-chain Dunland unit of the tagged tier (+ protectorate lines),
    stats scaled to the tier's median when outside its band; Guards of the Orthanc very elite.
  * Names: Lindon / Adunaim / Dale / Galadhrim '<Faction> <Tier> <Noun>'; Eneidain -> Arnor; 5 Eriador renames.
Backup: SS6.3/_backup_comments2_2026-12-02 (+ created.txt). usage: python comments_batch2.py [--apply]
"""
import json
import os
import re
import shutil
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from adunaim_batch import (FILES, rd, blocks, get, set_line, set_models, set_officers, officers, models_of,  # noqa: E402
                           scale, D, CAMP, SS, CUSTOM_REL, parse, emit, Mesh)
from ep_common import score, scale_to  # noqa: E402

BK = os.path.join(SS, "_backup_comments2_2026-12-02")
AUTO = "AUTO"
NUM_TOP = 23           # Gondor's top armour level (plate armourer)

DELETE = {
    "Troll Slayers": AUTO, "me_greenwood_watchers": AUTO, "White Knights": AUTO, "me_eregion_smiths": AUTO,
    "me_noldorinwe_wardens": AUTO, "Dunedain_sword_Volunteers": AUTO, "Ranger Volunteers": AUTO,
    "me_silvan_marchwardens": AUTO, "Rhudaur Huscarles": "Iron Crown Warriors", "Rhudaur Warriors": "Angmarim Levies",
    "Warg Raiders": "Guardians of Carn Dum", "Warg Javelins": "Guardians of Carn Dum", "djs_Elven_Rangers": AUTO, "Angmar Bodyguards": "Guardians of Carn Dum",
    "aum Silvan Shieldsword": AUTO, "Bardian Archers": "Bardian Archers2",
    "Kingsguard BG": "me_boromir_s_company", "Kingsguard BG1": "me_boromir_s_company",
    "Ithilien Rangers BG": "me_boromir_s_company", "Snaga Skirmishers Mercs": "Snaga Skirmishers",
    "me_numenorean_cohort": "Gondor Infantry", "me_numenorean_shieldguard": "Kingsguard",
    "me_numenorean_vanguard": "Knights Minas Tirith", "me_naru_n_aru_sentinels": "Citadel Guard Archers",
    "me_alcarondas_legion": "me_boromir_s_company",
    "Galadhrim Lancers": AUTO, "Iron Crossbowmen": AUTO, "Silvan Heavy Spearmen": AUTO,
}
AVOID = {"Beorning", "me_beorning_axemen"}      # user: no bear units as stand-ins
MERGE = {"Snaga Skirmishers Mercs": "Snaga Skirmishers"}           # its owners + recruit lines go to the target
REMOVE_OWNER = {"Beorning": ["dale", "galadhrim"], "Dale Cavalry": ["norgebor"]}
MOVE = {  # type -> (from, to, religion swaps on its lines, officers or None = keep minus from-banner)
    "Lindar Mariners": ("alpenluin", "lindon", {"dwarves": "elvish"}, ["highel_captain_early_flag", "high_elves_captain"]),
    "Mount Gram Marauders": ("dominion", "ondonti", {"rhun": "orcish", "angmari": "orcish"}, ["dc_angmar_captain_early_flag"]),
    "Mount Gram Raiders": ("dominion", "ondonti", {"rhun": "orcish", "angmari": "orcish"}, ["dc_angmar_captain_early_flag"]),
}
MOVE_SLOT = {"Mount Gram Marauders": "Guardians of Carn Dum", "Mount Gram Raiders": "Guardians of Carn Dum"}  # old-owner armies
SIEGE = {"Rohan Ballista": ("Angmar Ballista", "dominion_ballista_crew"),
         "Rohan Catapult": ("Angmar Catapult", "dominion_catapult_crew")}
SIEGE_DONOR = "Angmarim Levies"            # crews wear the Thralls' look
RIFLE_OLD, RIFLE_NEW, RIFLE_POLISH_TEMPLATE = "gun_amroth_rifle", "gun_dol_amroth_rifle", "Luchniki"
CAV_MILITIA = ("Gondor Cavalry Militia", "Dol Amroth Cavalry Militia",
               ["banner_amroth", "dol_amroth_banner_carrier", "dol_amroth_squire_officer"])
ORDER = {  # type -> (expected models now, new models, new levels or None)
    "aum Arnor Heavy MAA": (["aum_arnor_heavy_maa", "aum_arnor_heavy_maa", "me_eriador_sword_unupg"],
                            ["me_eriador_sword_unupg", "aum_arnor_heavy_maa", "aum_arnor_heavy_maa"], None),
    "Bree Archer Militia": (["bree_archers", "me_eriador_archers", "me_eriador_archers"],
                            ["me_eriador_archers", "bree_archers", "bree_archers"], None),
    "Hell Daemonettes": (["daemonettes", "daemonettes_ug1", "daemonettes_ug2", "daemonettes_ug3"],
                         ["daemonettes_ug2", "daemonettes", "daemonettes_ug1", "daemonettes_ug3"], None),
    "Hell Nurgle Champions": (["champion_of_nurgl", "champion_of_nurgl_ug1", "champion_of_nurgl_ug1", "champion_of_nurgl_ug1"],
                              ["champion_of_nurgl_ug1", "champion_of_nurgl", "champion_of_nurgl", "champion_of_nurgl"], None),
    "Hell Slaaneshi Champions": (["champion_of_slaanesh", "champion_of_slaanesh_ug1", "champion_of_slaanesh_ug1"],
                                 ["champion_of_slaanesh_ug1", "champion_of_slaanesh", "champion_of_slaanesh"], None),
    "Hell Tzeentchi Champions": (["champion_of_tzeentch", "champion_of_tzeentch_ug1", "champion_of_tzeentch_ug1"],
                                 ["champion_of_tzeentch_ug1", "champion_of_tzeentch", "champion_of_tzeentch"], None),
    "me_amanyar_pikes": (["me_eldarinwe_pike", "me_amanyar_pikes", "me_amanyar_pikes_upg", "me_amanyar_pikes_upg"],
                         ["me_amanyar_pikes", "me_amanyar_pikes_upg", "me_amanyar_pikes_upg", "me_eldarinwe_pike"], None),
    "me_dunedain_armsmen": (["me_arnor_knights_dis", "me_dunedain_swordsmen", "me_arnor_swordsmen", "me_rk_armsmen"],
                            ["me_dunedain_swordsmen", "me_arnor_swordsmen", "me_arnor_knights_dis", "me_rk_armsmen"], None),
    "me_riders_of_the_green_hills": (["me_pinnath_cavalry_upg", "me_pinnath_cavalry_upg"],
                                     ["me_pinnath_cavalry", "me_pinnath_cavalry_upg"], None),
    "me_shadowblades_of_himring": (["me_ostinedhil_champions_bronze", "me_e_himring_swordsmen", "me_e_himring_swordsmen_upg", "me_e_himring_swordsmen_upg"],
                                   ["me_e_himring_swordsmen", "me_ostinedhil_champions_bronze", "me_e_himring_swordsmen_upg", "me_e_himring_swordsmen_upg"], None),
    "Elf Spear": (["me_quendi_spear", "me_quendi_spear_upg", "elf_spear"], ["me_quendi_spear", "me_quendi_spear_upg"], "0, 1"),
    "rivendell spearmen": (["me_noldor_defenders"], ["me_noldor_defenders", "elf_spear"], "0, 4"),
    "Gondor Infantry": (["me_gondor_infantry", "me_gondor_infantry_ug1", "me_anorien_defender"],
                        ["me_gondor_infantry", "me_gondor_infantry_ug1", "me_anorien_defender", "me_numenorean_marines"], f"0, 3, 4, {NUM_TOP}"),
    "Kingsguard": (["kingsguard", "me_citadel_guard2"], ["kingsguard", "me_citadel_guard2", "me_numenorean_pikemen"], f"0, 1, {NUM_TOP}"),
    "Knights Minas Tirith": (["knights_minas_tirith", "me_knights_of_anorien"],
                             ["knights_minas_tirith", "me_knights_of_anorien", "me_numenorean_sentries"], f"0, 1, {NUM_TOP}"),
    "Citadel Guard Archers": (["citadel_guard_archers", "me_white_company"],
                              ["citadel_guard_archers", "me_white_company", "me_naru_royal_guard"], f"0, 1, {NUM_TOP}"),
    "me_boromir_s_company": (["me_boromir_company", "me_boromir_company"], ["me_boromir_company", "me_castamir"], "4, 14"),
}
GENERAL = ["me_boromir_s_company", "Guardians of Carn Dum", "me_stewards_guards"]
STEWARD = ("me_stewards_guards", "Kingsguard")          # unit, officers donor
# Dunland tier tags (user): unit -> tier
DUN_TAGS = {
    "me_dubhshith_elders": "prof", "me_dubhshith_foresters": "militia", "me_dunhird_slayers": "prof",
    "me_dunhird_warriors": "prof", "me_enedwaith_cavalry": "prof", "me_enedwaith_marksmen": "prof",
    "me_faolan_borderguard": "militia", "me_faolan_warriors": "militia", "me_frekkalingir_stalwarts": "elite",
    "me_fylani_herders": "militia", "me_heralds_of_the_twofold_king": "prof", "me_isen_enforcers": "elite",
    "me_isen_sentries": "elite", "me_keefei_huntsmen": "militia", "me_liadan_billmen": "prof",
    "me_liadan_spearmen": "prof", "me_mochaini_ambaxtoi": "prof", "me_mochaini_touta": "militia",
    "me_mordag_fishermen": "militia", "me_mordag_skirmishers": "militia", "me_saralainn_mercenaries": "militia",
    "me_tir_croicoill_cosantoiri": "prof", "me_warband_blades": "prof", "me_warband_host": "prof",
    "me_warband_sentries": "prof", "me_wulfguard_axemen": "elite", "me_wulfguard_pikes": "elite",
    "Orthanc Guard": "elite",
}
ORTHANC = "Orthanc Guard"
CHAINS = {"inf": ("barracks", "castle_barracks"), "mis": ("missiles",), "cav": ("equestrian",)}
DUN_TPL = {("inf", "militia"): "me_clan_axemen", ("inf", "prof"): "me_warband_blades", ("inf", "elite"): "me_wulfguard_axemen",
           ("mis", "militia"): "me_keefei_huntsmen", ("mis", "prof"): "me_dunhird_slayers",
           ("cav", "prof"): "me_heralds_of_the_twofold_king"}
CW_TPL = {"militia": "me_mochaini_touta", "prof": "me_liadan_spearmen", "elite": "me_enedwaith_guardsmen"}
REL_TIER = {20: "militia", 35: "prof", 50: "prof", 65: "elite", 80: "elite"}
TIER_REL = {"militia": 20, "prof": 35, "elite": 80}
CW_N = {5: "militia", 3: "prof", 1: "elite"}

RENAME = {
    # Lindon
    "me_lindon_longspears": "Lindon Militia Pikemen", "me_sindar_spearmen": "Lindon Militia Spearmen",
    "me_lindar_mariners": "Lindon Militia Mariners", "me_lindar_bowmen": "Lindon Militia Bowmen",
    "me_sindar_archers": "Lindon Militia Archers", "me_lindar_guards": "Lindon Militia Swordsmen",
    "me_heavy_falathrim_shipwrights": "Lindon Militia Shipwrights",
    "me_heavy_falathrim_skirmishers": "Lindon Professional Horse Archers",
    "me_heavy_falathrim_archers": "Lindon Professional Longbowmen", "gun_lindon_arq": "Lindon Professional Arquebusiers",
    "me_lindon_chariot": "Lindon Professional Chariots", "me_sindar_axemen": "Lindon Professional Axemen",
    "me_heavy_falathrim_spears": "Lindon Professional Spear Guard", "Lindar Mariners": "Lindon Professional Mariners",
    "gun_lindon_rifle": "Lindon Elite Riflemen", "me_mithlond_nobles": "Lindon Elite Pikemen",
    "me_heavy_falathrim_wavebreakers": "Lindon Elite Wavebreakers", "me_falas_lords": "Lindon Elite Guardsmen",
    "me_heavy_falathrim_axeguard": "Lindon Elite Axeguard", "me_eregion_warriors": "Lindon Elite Blademasters",
    # Adunaim
    "Azrazair Archers": "Adunaim Militia Corsair Archers", "Belegaer Levy Bowmen": "Adunaim Militia Archers",
    "me_belegaer_archers": "Adunaim Militia Bowmen", "me_azrazair_archers_swap": "Adunaim Militia Raider Archers",
    "me_beruthiels_rangers_swap": "Adunaim Militia Longbowmen", "Corsair Levy Crossbowmen": "Adunaim Militia Crossbowmen",
    "Azrazair Raiders": "Adunaim Militia Raiders", "Azrazair Warriors": "Adunaim Militia Warriors",
    "me_balaketh_axeguard": "Adunaim Militia Axemen", "Belegaer Levy Footmen": "Adunaim Militia Footmen",
    "Rozadan Bowmen": "Adunaim Professional Archers", "Azrazair Crossbowmen": "Adunaim Professional Crossbowmen",
    "Rozadan Footmen": "Adunaim Professional Footmen", "me_belegaer_footmen": "Adunaim Professional Spearmen",
    "me_belegaer_pikemen": "Adunaim Professional Pikemen", "Merchant Cavalry": "Adunaim Elite Cavalry",
    "Abrazanim Nardubawib": "Adunaim Elite Archers", "me_adunaim_shadowbows": "Adunaim Elite Shadowbows",
    "Azrazair Marines": "Adunaim Elite Marines", "Abrazanim Nardutarik": "Adunaim Elite Javelinmen",
    "Adunaim Riflemen": "Adunaim Elite Riflemen", "me_rozadan_halberdiers_swap": "Adunaim Elite Halberdiers",
    "me_abrazanim_halberdiers": "Adunaim Elite Guard Halberdiers", "me_abrazanim_narduzagar": "Adunaim Elite Phalanx",
    "Beruthiels Rangers": "Adunaim Elite Rangers", "me_melkor_s_marksmen": "Adunaim Elite Marksmen",
    "me_abrazanim_telemnarnarika": "Adunaim Elite Firethrowers", "Ar-Pharazons Faithful": "Adunaim Elite Pikemen",
    "Abrazanim Narduzagar": "Adunaim Elite Swordsmen", "Naru n'Aru Royal Knights": "Adunaim Elite Royal Knights",
    "Adunaim Armsmen": "Adunaim Elite Armsmen", "me_royal_legion_of_armenelos": "Adunaim Elite Legionaries",
    "Naru n'Aru Royal Guard": "Adunaim Elite Royal Guard", "Naru n'Aru Household Guard": "Adunaim Household Guard",
    "Adunaim Ballista": "Adunaim Ballista", "Adunaim Catapult": "Adunaim Catapult", "Adunaim Trebuchet": "Adunaim Trebuchet",
    # Dale
    "Watchmen": "Dale Militia Watchmen", "Dale Woodsmen": "Dale Militia Woodsmen", "Dale Longbowmen": "Dale Militia Longbowmen",
    "Rhovanion Spearmen": "Dale Militia Spearmen", "Rivermen": "Dale Militia Rivermen", "me_northmen_militia": "Dale Militia Northmen",
    "Dale Yeomen": "Dale Militia Yeomen", "Dale Cavalry": "Dale Militia Cavalry", "Dalesmen": "Dale Professional Axemen",
    "Rhovanion Hunters": "Dale Professional Hunters", "Dale Bandolet Infantry": "Dale Professional Arquebusiers",
    "Athala Rangers": "Dale Professional Rangers", "Rhovanion Rider": "Dale Professional Riders",
    "Dale Swordmasters": "Dale Professional Swordmasters", "me_dalian_billmen": "Dale Professional Billmen",
    "me_lake_town_pikemen": "Dale Professional Pikemen", "Swordsmen": "Dale Professional Swordsmen",
    "Bardian Archers2": "Dale Elite Marksmen", "me_hearthguard": "Dale Elite Longbowmen", "Rhovanion": "Dale Elite Spearmen",
    "Barding Hird": "Dale Elite Hird", "Dismounted Earls": "Dale Elite Dismounted Earls", "Earls": "Dale Elite Earls",
    "Horseguards": "Dale Elite Horseguards", "Dale Ballista": "Dale Ballista", "Dale Catapult": "Dale Catapult",
    # Galadhrim (faction galadhrim)
    "Lorien Archer": "Galadhrim Militia Bowmen", "Lorien Spear": "Galadhrim Militia Spearmen",
    "me_lorien_warders": "Galadhrim Militia Warders", "me_yavannas_chosen": "Galadhrim Militia Axemen",
    "Lorien Infantry": "Galadhrim Militia Sentinels", "me_lorien_sentries": "Galadhrim Militia Sentries",
    "me_gurdhinen": "Galadhrim Militia Swordsmen", "me_sentinels_of_cerin_amroth": "Galadhrim Militia Guards",
    "Lothlorien Ranger": "Galadhrim Professional Rangers", "me_lorien_scouts": "Galadhrim Professional Scouts",
    "Lorien Bandolet Infantry": "Galadhrim Professional Arquebusiers",
    "me_galadhrim_horsearcher": "Galadhrim Professional Horse Archers", "gun_lorien_rifle": "Galadhrim Elite Riflemen",
    "me_hitherbin": "Galadhrim Elite Lancers", "me_galadhrim_cavalry": "Galadhrim Elite Knights",
    "me_berio_i_ngelaidh": "Galadhrim Elite Archers", "me_gurveleg": "Galadhrim Elite Marksmen",
    "me_galadhrim_pikes": "Galadhrim Elite Pikemen", "me_galadhrim_guards": "Galadhrim Elite Guards",
    "Silvan Heavy Swordsmen": "Galadhrim Elite Axemen", "me_galadhrim_swordsmen": "Galadhrim Elite Swordsmen",
    "Lorien Serpentine": "Galadhrim Serpentine", "Lorien Rocket Launcher": "Galadhrim Rocket Launcher",
    "gun_lorien_cannon": "Galadhrim Cannon",
    # Arnor (Eneidain -> Arnor)
    "Dismounted Dunedain Knights": "Dismounted Arnor Royal Knights", "me_dunedain_volunteers": "Arnor Volunteers",
    "me_dunedain_scouts": "Arnor Scouts", "me_dunedain_armsmen": "Arnor Armsmen",
    "me_dunedain_blademasters": "Arnor Blademasters", "me_dunedain_axemen": "Arnor Axemen",
    "me_sons_of_numenor": "Sons of Arnor", "me_annuminas_gateguards": "Arnor Gateguards",
    "me_dunedain_steelbowmen": "Arnor Steelbowmen", "me_arthedain_royal_guard": "Arnor Royal Guard",
    # Eriador
    "BR Dunedain": "Eriador Swordsmen", "Mounted Dunedain BG": "Eriador Bodyguards", "Woodland Hunters": "Eriador Hunters",
    "Grey Company": "Eriador Rangers", "Arnor Militia me": "Eriador Volunteers",
    # moves
    RIFLE_OLD: "Polish Riflemen", CAV_MILITIA[0]: CAV_MILITIA[1],
}
STAT_FIX = {"Horseguards": ("stat_pri", "9, 15 no,", "9, 15, no,")}

notes, created = [], []


def main(apply):
    text = {k: rd(k) for k in FILES}
    edu = text["edu"]
    B0 = blocks(edu)

    def blk(t):
        s, e = blocks(edu)[t]
        return edu[s:e]

    def put(t, nb):
        nonlocal edu
        s, e = blocks(edu)[t]
        edu = edu[:s] + nb + edu[e:]

    def add_after(t, nb):
        nonlocal edu
        _s, e = blocks(edu)[t]
        nt = list(blocks(nb))[0]
        assert nt not in blocks(edu), f"{nt} exists"
        edu = edu[:e] + nb + edu[e:]

    def own(t):
        return [o.strip() for o in get(blk(t), "ownership").split(",") if o.strip()]

    def set_own(t, owners):
        put(t, set_line(blk(t), "ownership", ", ".join(dict.fromkeys(owners))))

    need = set(DELETE) | {v for v in DELETE.values() if v != AUTO} | set(REMOVE_OWNER) | set(MOVE) | set(SIEGE) | set(ORDER) \
        | set(GENERAL) | set(DUN_TAGS) | set(DUN_TPL.values()) | set(CW_TPL.values()) | set(RENAME) | set(STAT_FIX) \
        | {SIEGE_DONOR, RIFLE_OLD, RIFLE_POLISH_TEMPLATE, CAV_MILITIA[0], STEWARD[1]}
    miss = sorted(t for t in need if t not in B0)
    assert not miss, f"EDU types missing: {miss}"
    for t, (now, _new, _lv) in ORDER.items():
        cur = [x.strip() for x in get(blk(t), "armour_ug_models").split(",") if x.strip()]
        assert [c.lower() for c in cur] == [n.lower() for n in now], f"{t}: models are {cur}, expected {now}"

    # ---------------- modeldb ----------------
    mdb_t = text["mdb"]
    count, _c, entries = parse(mdb_t)
    E = {e["name"].lower(): e for e in entries}
    touched, new_entries = set(), []

    def skel(model):
        e = E.get(model.lower())
        return (e["mounts"][0]["pskel"].lower(), (e["mounts"][0]["sskel"] or "").lower()) if e else None

    def crew(name, donor, mount_from, facs):
        assert name.lower() not in E, f"{name} exists"
        se = E[donor.lower()]
        tex = next((x[1:] for x in se["tex"] if x[0] == facs[0]), se["tex"][0][1:])
        att = next((x[1:] for x in se["att"] if x[0] == facs[0]), se["att"][0][1:])
        mp_ = os.path.join(D, *se["lods"][0][0].split("/"))
        m = Mesh(mp_)
        assert m.tobytes() == open(mp_, "rb").read(), f"mesh does not round-trip: {mp_}"
        hidden = 0
        for g in m.groups:
            if g.cat.lower().startswith("shield"):
                v0 = g.tris[0][0]
                g.cat = "no" + g.cat
                g.tris = [(v0, v0, v0)]
                hidden += 1
        rel = f"{CUSTOM_REL}/{name}_lod0.mesh"
        created.append((os.path.join(D, *rel.split("/")), m.tobytes()))
        mount = dict(E[mount_from.lower()]["mounts"][0])
        mount["pri"], mount["sec"] = list(mount["pri"]), list(mount["sec"])
        e = {"name": name, "flag": se["flag"], "lods": [(rel, 6400)], "tex": [(f,) + tuple(tex) for f in facs],
             "att": [(f,) + tuple(att) for f in facs], "mounts": [mount], "torch": se["torch"]}
        new_entries.append(e)
        E[name.lower()] = e
        notes.append(f"  crew {name}: {donor} mesh, {hidden} shield groups hidden, mount from {mount_from}")

    # ---------------- EDU ----------------
    for t, (fld, a, b) in STAT_FIX.items():
        bb = blk(t)
        assert a in get(bb, fld), (t, get(bb, fld))
        put(t, set_line(bb, fld, get(bb, fld).replace(a, b)))
    for d_, tgt in MERGE.items():
        set_own(tgt, own(tgt) + [o for o in own(d_) if o not in own(tgt)])
        notes.append(f"merge: {d_} owners -> {tgt}: {', '.join(own(tgt))}")
    deleted_owners = {t: own(t) for t in DELETE}
    for t in DELETE:
        put(t, "")
    notes.append(f"EDU: deleted {len(DELETE)} units")
    for t, facs in REMOVE_OWNER.items():
        set_own(t, [o for o in own(t) if o not in facs])
        notes.append(f"ownership: {t} -> {', '.join(own(t))}")
    for t, (fa, fb, _rel, offs) in MOVE.items():
        set_own(t, [fb if o == fa else o for o in own(t)])
        put(t, set_officers(blk(t), offs))
        notes.append(f"move: {t} {fa} -> {fb}; officers {offs}")
    # Polish riflemen: commonwealth only, Polonus officers; new Dol Amroth Riflemen = the old unit for amroth
    old = blk(RIFLE_OLD)
    nb = re.sub(r"(?m)^(type[ \t]+)[^\r\n]*", lambda x: x.group(1) + RIFLE_NEW, old, count=1)
    nb = re.sub(r"(?m)^(dictionary[ \t]+)[^\r\n]*", lambda x: x.group(1) + RIFLE_NEW, nb, count=1)
    add_after(RIFLE_OLD, nb)
    set_own(RIFLE_OLD, ["commonwealth"])
    put(RIFLE_OLD, set_officers(blk(RIFLE_OLD), officers(blk(RIFLE_POLISH_TEMPLATE))))
    notes.append(f"rifles: {RIFLE_OLD} -> commonwealth (Polonus officers {officers(blk(RIFLE_POLISH_TEMPLATE))}); "
                 f"NEW {RIFLE_NEW} for {own(RIFLE_NEW)} (model rebuilt by comments_models2.py)")
    put(CAV_MILITIA[0], set_officers(blk(CAV_MILITIA[0]), CAV_MILITIA[2]))
    # model orders + upgrades (the soldier line follows the first look only when the skeleton family is the same)
    for t, (_now, new, lv) in ORDER.items():
        b = blk(t)
        sold = get(b, "soldier").split(",")[0].strip()
        if lv:
            b = set_line(b, "armour_ug_levels", lv)
        nb = set_models(b, new)
        if skel(new[0]) != skel(sold):
            nb = re.sub(r"(?m)^(soldier[ \t]+)([^,\r\n]+)", lambda x: x.group(1) + sold, nb, count=1)
            notes.append(f"  {t}: soldier line kept on {sold} (skeleton {skel(sold)} vs {new[0]} {skel(new[0])})")
        put(t, nb)
        notes.append(f"order: {t}: {', '.join(new)} @ {get(nb, 'armour_ug_levels')}")
    # general units
    for t in GENERAL:
        b = blk(t)
        at = [a.strip() for a in get(b, "attributes").split(",") if a.strip()]
        if "general_unit" not in at:
            at.append("general_unit")
        put(t, set_line(b, "attributes", ", ".join(at)))
    sb = blk(STEWARD[0])
    sb = set_officers(sb, officers(blk(STEWARD[1])))
    put(STEWARD[0], sb)
    set_own(STEWARD[0], [o for o in own(STEWARD[0]) if o != "commonwealth"])
    notes.append(f"general units: {', '.join(GENERAL)}; Steward's Guard owners {own(STEWARD[0])}, officers {officers(blk(STEWARD[0]))}")

    # ---------------- stats ----------------
    def stats_of(b):
        p, a, m = (get(b, k).split(",") for k in ("stat_pri", "stat_pri_armour", "stat_mental"))
        return {"atk": int(p[0]), "chg": int(p[1]), "arm": int(a[0]), "dfn": int(a[1]), "mor": int(m[0])}

    def put_stats(t, s, why):
        b = blk(t)
        old_s = stats_of(b)
        p = [x.strip() for x in get(b, "stat_pri").split(",")]
        a = [x.strip() for x in get(b, "stat_pri_armour").split(",")]
        m = [x.strip() for x in get(b, "stat_mental").split(",")]
        p[0], p[1], a[0], a[1], m[0] = str(s["atk"]), str(s["chg"]), str(s["arm"]), str(s["dfn"]), str(s["mor"])
        b = set_line(b, "stat_pri", ", ".join(p))
        b = set_line(b, "stat_pri_armour", ", ".join(a))
        b = set_line(b, "stat_mental", ", ".join(m))
        f = score(s) / max(1, score(old_s))
        b = set_line(b, "stat_cost", scale(get(b, "stat_cost"), [1, 2, 3, 4, 5, 7], f))
        put(t, b)
        notes.append(f"  stats {t} ({why}): {score(old_s)} -> {score(s)} {s}, cost x{f:.2f}")

    def kind(t):
        b = blk(t)
        if get(b, "category") == "cavalry":
            return "cav"
        return "mis" if get(b, "class") in ("missile", "skirmish") else "inf"

    def faction_units(fac):
        return [t for t in blocks(edu) if fac in own(t) and get(blk(t), "category") in ("infantry", "cavalry")
                and "general_unit" not in get(blk(t), "attributes")]

    # Steward's Guard: super elite = 15% over Gondor's best
    best = max(score(stats_of(blk(t))) for t in faction_units("gondor") if t != STEWARD[0])
    put_stats(STEWARD[0], scale_to(stats_of(blk(STEWARD[0])), round(best * 1.15)), "Gondor best x1.15")

    # ---------------- EDB ----------------
    lines = text["edb"].splitlines(keepends=True)
    info = []                  # per line: (building, level, unit, factions)
    bld = lvl = None
    for ln in lines:
        mb = re.match(r"^building\s+(\w+)", ln)
        if mb:
            bld = mb.group(1)
        ml = re.match(r"^\s*(\w+)\s+(city|castle)\s+requires", ln)
        if ml:
            lvl = ml.group(1)
        mp = re.match(r'\s*recruit_pool\s+"([^"]+)"', ln)
        fm = re.search(r"factions\s*\{([^}]*)\}", ln) if mp else None
        info.append((bld, lvl, mp.group(1) if mp else None,
                     [f.strip() for f in fm.group(1).split(",") if f.strip()] if fm else []))

    def rel_of(ln):
        m = re.search(r"region_religion \w+ (\d+)", ln)
        return int(m.group(1)) if m else None

    # Dunland tiers: current tier + chain per tagged unit
    dun = {}
    for i, (b_, _l, u, fs) in enumerate(info):
        if u and fs == ["dunland"] and rel_of(lines[i]) is not None:
            dun.setdefault(u, []).append(i)
    retier, cw_retier, tier_now = {}, {}, {}
    for u, tgt in DUN_TAGS.items():
        idx = dun.get(u, [])
        chain = next((c for c, bs in CHAINS.items() if any(info[i][0] in bs for i in idx)), None)
        cur = REL_TIER.get(min((rel_of(lines[i]) for i in idx), default=0), "militia") if idx else None
        tier_now[u] = cur
        if u == ORTHANC or (chain and cur != tgt):
            retier[u] = (chain or "inf", tgt)
        cwl = [i for i, (b_, _l, uu, fs) in enumerate(info) if uu == u and fs == ["commonwealth"] and "prot_enedwaith" in lines[i]]
        if cwl and CW_N.get(len(cwl)) != tgt:
            cw_retier[u] = tgt
    notes.append("dunland retier (recruit lines): " + ", ".join(f"{u} {tier_now[u]}->{t}" for u, (_c2, t) in retier.items()))
    notes.append("dunland retier (protectorate lines): " + ", ".join(f"{u}->{t}" for u, t in cw_retier.items()))

    def synth(ln, tier):
        """Transform a professional template line to militia / elite."""
        ln = re.sub(r"(region_religion \w+ )\d+", lambda m: m.group(1) + str(TIER_REL[tier]), ln)
        m = re.match(r'(\s*recruit_pool\s+"[^"]+"\s+)(\S+)\s+(\S+)\s+(\S+)\s+(\S+)(\s+requires.*)', ln, re.S)
        a, rep, mx, xp = float(m.group(2)), float(m.group(3)), float(m.group(4)), m.group(5)
        if tier == "elite":
            ln2 = f"{m.group(1)}{min(a, 1):g}   {round(rep * 0.6, 4):g}   1  {xp}{m.group(6)}"
            ln2 = re.sub(r"event_counter ESC_\w+ 1", "event_counter ESC_ANGMAR 1", ln2)
        else:
            ln2 = f"{m.group(1)}{max(a, 1):g}   {round(rep * 1.3, 4):g}   {max(int(mx), 2)}  {xp}{m.group(6)}"
            ln2 = re.sub(r"\s+and event_counter ESC_\w+ 1", "", ln2)
        return ln2

    def tpl_lines(chain, tier):
        """[(template line index, transform)] for this chain/tier."""
        t = DUN_TPL.get((chain, tier))
        f = None
        if not t:
            t, f = DUN_TPL[(chain, "prof")], tier
        return [(i, f) for i in dun[t] if info[i][0] in CHAINS[chain]], t

    insert_after = {}          # line index -> [new lines]
    drop = set()
    for u, (chain, tgt) in retier.items():
        for i in dun.get(u, []):
            if info[i][0] in CHAINS[chain] or u == ORTHANC:
                drop.add(i)
        if u == ORTHANC:
            drop.update(i for i, (b_, _l, uu, fs) in enumerate(info) if uu == u and fs == ["dunland"])
        tl, t = tpl_lines(chain, tgt)
        for i, f in tl:
            ln = lines[i].replace(f'"{t}"', f'"{u}"')
            insert_after.setdefault(i, []).append(synth(ln, f) if f else ln)
    for u, tgt in cw_retier.items():
        drop.update(i for i, (b_, _l, uu, fs) in enumerate(info) if uu == u and fs == ["commonwealth"] and "prot_enedwaith" in lines[i])
        t = CW_TPL[tgt]
        for i, (b_, _l, uu, fs) in enumerate(info):
            if uu == t and fs == ["commonwealth"] and "prot_enedwaith" in lines[i]:
                insert_after.setdefault(i, []).append(lines[i].replace(f'"{t}"', f'"{u}"'))
    # Polonus lines for the Polish Riflemen
    pol = [i for i, (b_, _l, uu, fs) in enumerate(info) if uu == RIFLE_POLISH_TEMPLATE and "school_polonus" in lines[i]]
    for i in pol:
        insert_after.setdefault(i, []).append(lines[i].replace(f'"{RIFLE_POLISH_TEMPLATE}"', f'"{RIFLE_OLD}"'))
    notes.append(f"Polish Riflemen: {len(pol)} Polonus lines (as {RIFLE_POLISH_TEMPLATE})")

    out, cnt = [], {"del": 0, "merge": 0, "own": 0, "move": 0, "siege": 0, "steward": 0, "rifle": 0, "drop": len(drop)}
    for i, ln in enumerate(lines):
        b_, _l, u, fs = info[i]
        keep = True
        if u and i not in drop:
            if u in MERGE:
                ln = ln.replace(f'"{u}"', f'"{MERGE[u]}"'); cnt["merge"] += 1
            elif u in DELETE:
                keep = False; cnt["del"] += 1
            elif u in REMOVE_OWNER and any(f in REMOVE_OWNER[u] for f in fs):
                left = [f for f in fs if f not in REMOVE_OWNER[u]]
                if not left:
                    keep = False
                else:
                    ln = re.sub(r"factions\s*\{[^}]*\}", "factions { " + ", ".join(left) + ", }", ln)
                cnt["own"] += 1
            elif u in MOVE and MOVE[u][0] in fs:
                fa, fb, relmap, _o = MOVE[u]
                ln = re.sub(r"factions\s*\{[^}]*\}", "factions { " + ", ".join(fb if f == fa else f for f in fs) + ", }", ln)
                for ra, rb in relmap.items():
                    ln = ln.replace(f"region_religion {ra} ", f"region_religion {rb} ")
                cnt["move"] += 1
            elif u in SIEGE and fs == ["dominion"]:
                ln = ln.replace(f'"{u}"', f'"{SIEGE[u][0]}"'); cnt["siege"] += 1
            elif u == STEWARD[0]:
                keep = False; cnt["steward"] += 1
            elif u == RIFLE_OLD:
                ln = ln.replace(f'"{u}"', f'"{RIFLE_NEW}"'); cnt["rifle"] += 1
        if keep and i not in drop:
            out.append(ln)
        for nl_ in insert_after.get(i, []):
            out.append(nl_ if nl_.endswith("\n") else nl_ + "\n")
    text["edb"] = "".join(out)
    notes.append(f"EDB: {cnt}; inserted {sum(len(v) for v in insert_after.values())} lines")

    # Dunland stats: tagged units outside their tier band -> the tier median (per kind)
    edb_t = text["edb"]

    def dun_tier(t):
        if t in DUN_TAGS:
            return DUN_TAGS[t]
        rs = [int(x) for x in re.findall(r'recruit_pool\s+"' + re.escape(t) + r'"[^\r\n]*factions \{ dunland, \}[^\r\n]*region_religion \w+ (\d+)', edb_t)]
        return REL_TIER.get(min(rs), "militia") if rs else None
    pool = {}
    for t in faction_units("dunland"):
        tr = dun_tier(t)
        if tr and t != ORTHANC:
            pool.setdefault((kind(t), tr), []).append(score(stats_of(blk(t))))
    med = {k: statistics.median(v) for k, v in pool.items()}
    order = ["militia", "prof", "elite"]

    def tier_med(k, tr):
        if (k, tr) in med:
            return med[(k, tr)]
        ref = sorted((m for m in order if (k, m) in med and ("inf", m) in med),
                     key=lambda m: abs(order.index(m) - order.index(tr)))      # the nearest tier this kind has
        if not ref or ("inf", tr) not in med:
            return None
        return med[(k, ref[0])] * med[("inf", tr)] / med[("inf", ref[0])]
    notes.append("dunland tier medians: " + ", ".join(f"{k}/{tr} {round(v)}" for (k, tr), v in sorted(med.items())))
    for t, tr in DUN_TAGS.items():
        if t == ORTHANC:
            continue
        k, s = kind(t), stats_of(blk(t))
        m = tier_med(k, tr)
        if m is None:
            continue
        i = order.index(tr)
        lo = (tier_med(k, order[i - 1]) + m) / 2 if i > 0 and tier_med(k, order[i - 1]) else 0
        hi = (tier_med(k, order[i + 1]) + m) / 2 if i < 2 and tier_med(k, order[i + 1]) else 10 ** 6
        if not (lo <= score(s) <= hi):
            put_stats(t, scale_to(s, round(m)), f"{tr} band {round(lo)}-{round(hi)}")
    top = max(score(stats_of(blk(t))) for t in faction_units("dunland") if kind(t) == "inf" and t != ORTHANC)
    put_stats(ORTHANC, scale_to(stats_of(blk(ORTHANC)), round(top * 1.15)), "Dunland best infantry x1.15")

    # ---------------- siege units + crews (EDU + modeldb) ----------------
    donor_model = models_of(blk(SIEGE_DONOR))[-1]
    d_offs = officers(blk(SIEGE_DONOR))
    for st, (nt, cname) in SIEGE.items():
        b = blk(st)
        crew(cname, donor_model, models_of(b)[0], ["dominion", "merc", "slave"])
        nd = nt.replace(" ", "_")
        nb = re.sub(r"(?m)^(type[ \t]+)[^\r\n]*", lambda x: x.group(1) + nt, b, count=1)
        nb = re.sub(r"(?m)^(dictionary[ \t]+)[^\r\n]*", lambda x: x.group(1) + nd, nb, count=1)
        nb = set_line(nb, "ownership", "dominion")
        nb = set_models(nb, [cname])
        nb = set_officers(nb, d_offs)
        add_after(st, nb)
        set_own(st, [o for o in own(st) if o != "dominion"])
        RENAME[nt] = nt
    notes.append(f"siege: Angmar Ballista/Catapult on {donor_model}, officers {d_offs}")
    text["edu"] = edu

    # modeldb text
    parts, pos = [], 0
    for e in sorted((x for x in entries if x["name"].lower() in touched), key=lambda x: x["span"][0]):
        parts += [mdb_t[pos:e["span"][0]], emit(e).rstrip("\r\n") + " "]
        pos = e["span"][1]
    body = "".join(parts) + mdb_t[pos:]
    c2, (d0, d1), _ = parse(body)
    body = body[:d0] + str(c2 + len(new_entries)) + body[d1:]
    if not body.endswith("\r\n"):
        body += " \r\n"
    body += "".join(emit(x) for x in new_entries)
    c3, _, E3 = parse(body)
    assert c3 == count + len(new_entries) and len(E3) == len(entries) + len(new_entries)
    text["mdb"] = body
    notes.append(f"modeldb: {len(new_entries)} new entries")

    # ---------------- armies ----------------
    B = blocks(edu)
    recruit = {}
    for ln in text["edb"].splitlines():
        m = re.match(r'\s*recruit_pool\s+"([^"]+)".*factions\s*\{([^}]*)\}', ln)
        if m:
            for f in [x.strip() for x in m.group(2).split(",")]:
                recruit.setdefault(f, set()).add(m.group(1))

    def bown(t):
        return [o.strip() for o in get(edu[B[t][0]:B[t][1]], "ownership").split(",")]

    auto_cache, auto_log = {}, []

    def auto(fac, t):
        key = (fac, t)
        if key in auto_cache:
            return auto_cache[key]
        ob = text_old_blocks[t]
        cat, cls = get(ob, "category"), get(ob, "class")
        sc = score({"atk": int(get(ob, "stat_pri").split(",")[0]), "chg": int(get(ob, "stat_pri").split(",")[1]),
                    "arm": int(get(ob, "stat_pri_armour").split(",")[0]), "dfn": int(get(ob, "stat_pri_armour").split(",")[1]),
                    "mor": int(get(ob, "stat_mental").split(",")[0])})
        best_ = None
        for c in B:
            if c in DELETE or c in AVOID or fac not in bown(c) or c not in recruit.get(fac, set()):
                continue
            cb = edu[B[c][0]:B[c][1]]
            if get(cb, "category") != cat or "general_unit" in get(cb, "attributes"):
                continue
            try:
                csc = score({"atk": int(get(cb, "stat_pri").split(",")[0]), "chg": int(get(cb, "stat_pri").split(",")[1]),
                             "arm": int(get(cb, "stat_pri_armour").split(",")[0]), "dfn": int(get(cb, "stat_pri_armour").split(",")[1]),
                             "mor": int(get(cb, "stat_mental").split(",")[0])})
            except ValueError:
                continue
            k = (get(cb, "class") != cls, abs(csc - sc))
            if best_ is None or k < best_[0]:
                best_ = (k, c)
        auto_cache[key] = best_[1] if best_ else None
        auto_log.append(f"{fac}: {t} -> {auto_cache[key]}")
        return auto_cache[key]

    text_old_blocks = {t: text_old_edu[B0[t][0]:B0[t][1]] for t in list(DELETE) + list(MOVE) + list(REMOVE_OWNER) + list(SIEGE)}

    def swap_for(fac, name):
        if fac is None:
            return None
        if name in DELETE:
            r = DELETE[name]
            if r != AUTO and fac in bown(r):
                return r
            return auto(fac, name)
        if name in MOVE and fac == MOVE[name][0]:
            return MOVE_SLOT.get(name) or auto(fac, name)
        if name in REMOVE_OWNER and fac in REMOVE_OWNER[name]:
            return auto(fac, name)
        if name in SIEGE and fac == "dominion":
            return SIEGE[name][0]
        return None

    for k, fac_re in (("strat", r"^faction\s+(\w+)"), ("cs", r"^\s*faction\s+(\w+)")):
        res, fac, n = [], None, 0
        for ln in text[k].splitlines(keepends=True):
            mf = re.match(fac_re, ln)
            if mf:
                fac = mf.group(1).rstrip(",")
            mu = re.match(r"(\s*unit\s+)(.+?)(\s+exp\b.*)", ln, re.S)
            if mu:
                new = swap_for(fac, mu.group(2).strip())
                if new:
                    ln = mu.group(1) + new + mu.group(3)
                    n += 1
            res.append(ln)
        text[k] = "".join(res)
        notes.append(f"{k}: {n} unit slots swapped")
    label, cur = {}, None
    for l in open(os.path.join(D, "world", "maps", "base", "descr_regions.txt"), encoding="latin-1"):
        s = l.rstrip("\r\n")
        if not s.strip() or s.lstrip().startswith(";"):
            continue
        if not s[0].isspace():
            cur = s.strip()
        elif cur and cur not in label and not s.strip().startswith("legion:"):
            label[cur] = s.split(";")[0].strip()
    owner, fac = {}, None
    for l in text["strat"].splitlines():
        mf = re.match(r"^faction\s+(\w+)", l)
        if mf:
            fac = mf.group(1)
        mr = re.match(r"^\s+region\s+(\S+)", l)
        if mr and mr.group(1) in label:
            owner[label[mr.group(1)]] = fac
    g = json.loads(text["garrisons"])
    gn = 0
    for k2, v in g.items():
        if isinstance(v, list):
            nv = []
            for u in v:
                new = swap_for(owner.get(k2), u)
                gn += bool(new)
                nv.append(new or u)
            g[k2] = nv
    text["garrisons"] = json.dumps(g, indent=1, ensure_ascii=False)
    notes.append(f"start_garrison_overrides: {gn} entries swapped")
    notes.append("auto replacements: " + "; ".join(auto_log))
    if any(x.endswith("-> None") for x in auto_log):
        print("\n".join(notes)); print("ABORT - no replacement found"); sys.exit(1)

    # ---------------- text ----------------
    t = text["txt"]
    nl = "\r\n" if "\r\n" in t else "\n"
    add, ren = [], 0
    for nt, src in [(SIEGE[s][0], s) for s in SIEGE] + [(RIFLE_NEW, RIFLE_OLD)]:
        nd = get(edu[B[nt][0]:B[nt][1]], "dictionary")
        sd = get(text_old_edu[B0[src][0]:B0[src][1]], "dictionary")
        for suf in ("", "_descr", "_descr_short"):
            mm = re.search(r"(?m)^\{" + re.escape(sd) + suf + r"\}([^\r\n]*)", t)
            assert not re.search(r"(?m)^\{" + re.escape(nd) + suf + r"\}", t), nd
            val = mm.group(1) if mm else nt
            if suf == "" and nt == RIFLE_NEW:
                val = "Dol Amroth Riflemen"
            add.append("{" + nd + suf + "}" + val)
    t = t.rstrip("\r\n") + nl + nl.join(add) + nl
    for ty, name in RENAME.items():
        if ty not in B:
            continue
        dic = get(edu[B[ty][0]:B[ty][1]], "dictionary")
        pat = re.compile(r"(?m)^(\{" + re.escape(dic) + r"\})([^\r\n]*)")
        if pat.search(t):
            t = pat.sub(lambda m: m.group(1) + name, t, count=1)
            ren += 1
        else:
            t = t.rstrip("\r\n") + nl + "{" + dic + "}" + name + nl
            ren += 1
    text["txt"] = t
    notes.append(f"text: {len(add)} entries added, {ren} names set")

    # ---------------- cards ----------------
    def card(folder, dic, info_):
        d = os.path.join(D, "ui", "unit_info" if info_ else "units", folder)
        want = (dic + "_info.tga" if info_ else "#" + dic + ".tga").lower()
        if not os.path.isdir(d):
            return None
        return next((os.path.join(d, f) for f in os.listdir(d) if f.lower() == want), None)

    jobs = []   # (src folder, src dict, dst folder, dst dict)
    for st, (nt, _c) in SIEGE.items():
        sd = get(text_old_edu[B0[st][0]:B0[st][1]], "dictionary")
        jobs.append(("rohan", sd, "dominion", nt.replace(" ", "_")))
    jobs.append(("amroth", RIFLE_OLD, "amroth", RIFLE_NEW))
    jobs.append(("amroth", RIFLE_OLD, "commonwealth", RIFLE_NEW))
    for ty, (fa, fb, _r, _o) in MOVE.items():
        dic = get(edu[B[ty][0]:B[ty][1]], "dictionary")
        jobs.append((fa, dic, fb, dic))
    for d_, tgt in MERGE.items():
        dic = get(edu[B[tgt][0]:B[tgt][1]], "dictionary")
        for f in bown(tgt):
            jobs.append(("goblins", dic, f, dic))
    jobs.append(("amroth", RIFLE_OLD, "commonwealth", RIFLE_OLD))
    nc, missing = 0, []
    for sf, sd, df, dd in jobs:
        if df in ("slave", "merc"):
            continue
        for info_ in (False, True):
            if card(df, dd, info_):
                continue
            src = card(sf, sd, info_)
            if not src:
                missing.append(f"{sf}/{sd}{' info' if info_ else ''}")
                continue
            dst = os.path.join(D, "ui", "unit_info" if info_ else "units", df, (dd + "_info.tga") if info_ else ("#" + dd + ".tga"))
            created.append((dst, open(src, "rb").read()))
            nc += 1
    notes.append(f"cards: {nc} copied" + (f"; MISSING {missing}" if missing else ""))

    # rebel unit lists: drop deleted units
    rebels_p = os.path.join(D, "descr_rebel_factions.txt")
    rebels_t = open(rebels_p, "rb").read().decode("latin-1")
    rl = rebels_t.splitlines(keepends=True)
    kept = [ln for ln in rl if not any(re.match(r"\s*unit\s+" + re.escape(d_) + r"\s*$", ln) for d_ in DELETE)]
    notes.append(f"descr_rebel_factions: {len(rl) - len(kept)} lines dropped")
    rebels_t = "".join(kept)

    # ---------------- gate ----------------
    merc_t = open(os.path.join(CAMP, "descr_mercenaries.txt"), encoding="latin-1").read()
    bad = []
    for d_ in DELETE:
        pat = re.compile(r"(?<![A-Za-z0-9_ ])" + re.escape(d_) + r"(?![A-Za-z0-9_])")
        for k in ("edb", "strat", "cs", "garrisons"):
            if pat.search(text[k]):
                bad.append((d_, k))
        if pat.search(merc_t):
            bad.append((d_, "descr_mercenaries"))
        if re.search(r"(?m)^\s*unit\s+" + re.escape(d_) + r"\s*$", rebels_t):
            bad.append((d_, "descr_rebel_factions"))
        if d_ in blocks(text["edu"]):
            bad.append((d_, "edu"))
    print("\n".join(notes))
    print(f"new files: {len(created)}")
    if bad:
        print("ABORT - deleted units still named:", bad)
        sys.exit(1)
    if not apply:
        print("dry run - nothing written")
        return
    os.makedirs(BK, exist_ok=True)
    for k, (p, enc) in FILES.items():
        dst = os.path.join(BK, os.path.basename(p))
        if not os.path.exists(dst):
            shutil.copy2(p, dst)
    with open(os.path.join(BK, "created.txt"), "a", encoding="utf-8") as f:
        for p, data in created:
            assert not os.path.exists(p), f"would overwrite {p}"
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, "wb").write(data)
            f.write(p + "\n")
    if not os.path.exists(os.path.join(BK, "descr_rebel_factions.txt")):
        shutil.copy2(rebels_p, os.path.join(BK, "descr_rebel_factions.txt"))
    for k, (p, enc) in list(FILES.items()) + [("rebels", (rebels_p, "latin-1"))]:
        tmp = p + ".tmp"
        with open(tmp, "wb") as f:
            f.write((rebels_t if k == "rebels" else text[k]).encode(enc))
        os.replace(tmp, p)
    print("written; backup in", BK)


text_old_edu = rd("edu")

if __name__ == "__main__":
    main("--apply" in sys.argv)
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
# terminology-2026-12: religion ids converted in this file (catholic -> orcish, orthodox -> elvish, islam -> eneidain, pagan -> southron). Do not convert again.
