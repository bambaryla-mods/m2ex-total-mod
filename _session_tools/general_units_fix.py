"""Give galadhrim and dale a general unit again (2026-12-04).

Comment batches of 2026-12-02 removed their only general_unit units (Elf Archer1 deleted by me_fixlist.py,
Bardian Archers folded into Bardian Archers2), so character_comes_of_age asserted "Unable to find suitable
general unit" for both. The replacements are co-owned by the commonwealth, so flagging them would hand CW
generals a new bodyguard. Instead the old units come back as BODYGUARD-ONLY units: new type names, owned by
their faction alone, general_unit + no_custom, not in the EDB, old dictionaries (text + cards still on disk).
Bardian Archers' missing Bardian_Archers_upg look -> me_bardian_archers_upg (Bardian Archers2's top look).
{Elf_Archer1} display "Haldir's regiment" -> "Galadhrim Household Archers" (every Lorien general gets it).

Idempotent: a unit already present is left alone.
usage: python general_units_fix.py [--apply]     backup: data/_backup_general_units_2026-12-04/
test:  python test_general_units.py
"""
import os, re, shutil, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
EDU = os.path.join(ROOT, "export_descr_unit.txt")
TXT = os.path.join(ROOT, "text", "export_units.txt")
BACKUP = os.path.join(ROOT, "_backup_general_units_2026-12-04")

LORIEN = """type             Lorien Archers BG
dictionary       Elf_Archer1
category         infantry
class            missile
voice_type       General
banner faction   main_missile
banner holy      crusade
soldier          elf_guard2, 35, 0, 2.75
attributes       sea_faring, hide_improved_forest, extreme_range, very_hardy, can_withdraw, cannot_skirmish, general_unit, no_custom
move_speed_mod   1.15
formation        1.2, 1.2, 2.4, 2.4, 4, square
stat_health      1, 3
stat_pri         14, 3, sindar_elven_galadhrim_arrow, 200, 30, missile, missile_mechanical, piercing, none, 0, 1
stat_pri_attr    area
stat_sec         22, 1, no, 0, 0, melee, melee_blade, slashing, sword, 0, 1
stat_sec_attr    no
stat_pri_armour  24, 5, 0, metal
stat_sec_armour  0, 0, flesh
stat_heat        4
stat_ground      0, -2, 3, 0
stat_mental      23, normal, trained
stat_charge_dist 6
stat_fire_delay  0
stat_food        60, 300
stat_cost        4, 180, 200, 75, 75, 800, 4, 250
armour_ug_levels 0, 5
armour_ug_models me_galadhrim_archers, me_galadhrim_archers_upg
ownership        galadhrim
recruit_priority_offset   96
"""

BARDIAN = """type             Bardian Archers BG
dictionary       Bardian_Archers
category         infantry
class            missile
voice_type       General
banner faction   main_missile
banner holy      crusade
soldier          bardian_archers, 45, 0, 2.75
officer          banner_dale
attributes       sea_faring, hide_forest, extreme_range, hardy, can_withdraw, free_upkeep_unit, start_not_skirmishing, general_unit, no_custom
formation        1.2, 1.2, 2.4, 2.4, 4, square
stat_health      1, 3
stat_pri         14, 0, exceptional_ranger_arrow, 170, 30, missile, missile_mechanical, piercing, none, 0, 1
stat_pri_attr    area
stat_sec         20, 10, no, 0, 0, melee, melee_blade, piercing, sword, 15, 1
stat_sec_attr    no
stat_pri_armour  21, 10, 12, metal
stat_sec_armour  0, 0, flesh
stat_heat        4
stat_ground      0, -2, 2, 0
stat_mental      25, disciplined, highly_trained
stat_charge_dist 6
stat_fire_delay  0
stat_food        60, 300
stat_cost        4, 3000, 200, 100, 100, 540, 4, 150
armour_ug_levels 0, 4
armour_ug_models bardian_archers, me_bardian_archers_upg
ownership        dale
recruit_priority_offset   10
"""

# new unit -> (block, unit it is inserted after)
UNITS = {"Lorien Archers BG": (LORIEN, "Lorien Archer"), "Bardian Archers BG": (BARDIAN, "Bardian Archers2")}
RENAME_TEXT = {"Elf_Archer1": ("Haldir's regiment", "Galadhrim Household Archers")}


def block_span(text, name):
    m = re.search(r"(?m)^type[ \t]+" + re.escape(name) + r"[ \t]*\r?$", text)
    if not m:
        return None
    n = re.search(r"(?m)^type[ \t]", text[m.end():])
    return m.start(), (m.end() + n.start()) if n else len(text)


def patch_edu(text, notes):
    for name, (blk, after) in UNITS.items():
        if block_span(text, name):
            notes.append(f"EDU: {name} already present")
            continue
        span = block_span(text, after)
        assert span, after
        s, e = span
        nl = "\r\n" if "\r\n" in text[s:e] else "\n"
        ins = blk.replace("\n", nl) + nl + nl
        text = text[:e] + ins + text[e:]
        notes.append(f"EDU: {name} inserted after {after}")
    return text


def patch_text(text, notes):
    for key, (old, new) in RENAME_TEXT.items():
        tag = "{" + key + "}"
        if tag + new in text:
            notes.append(f"text: {tag} already {new!r}")
            continue
        assert text.count(tag + old) == 1, (tag, old)
        text = text.replace(tag + old, tag + new)
        notes.append(f"text: {tag} {old!r} -> {new!r}")
    return text


def main():
    apply = "--apply" in sys.argv
    notes = []
    edu_raw = open(EDU, "rb").read()
    edu_new = patch_edu(edu_raw.decode("cp1252"), notes).encode("cp1252")
    txt_raw = open(TXT, "rb").read()
    assert txt_raw[:2] == b"\xff\xfe", "export_units.txt is not UTF-16 LE with BOM"
    txt_new = b"\xff\xfe" + patch_text(txt_raw[2:].decode("utf-16-le"), notes).encode("utf-16-le")
    print("\n".join(notes))
    if not apply:
        print("[DRY RUN] --apply writes")
        return
    os.makedirs(BACKUP, exist_ok=True)
    for p in (EDU, TXT):
        dst = os.path.join(BACKUP, os.path.basename(p))
        if not os.path.exists(dst):
            shutil.copy2(p, dst)
    if edu_new != edu_raw:
        open(EDU, "wb").write(edu_new)
    if txt_new != txt_raw:
        open(TXT, "wb").write(txt_new)
    print("APPLIED")


if __name__ == "__main__":
    main()
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
