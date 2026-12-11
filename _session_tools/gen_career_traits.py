"""Split Military_Career_Polish into one career trait per Commonwealth sub-nation (2026-11-12).
Rewrites the trait block + triggers in export_descr_character_traits.txt and the PolCareer_* lines in text/export_vnvs.txt.
Run from the mod root: python _session_tools/gen_career_traits.py   (backups in data/_backup_careers_2026-11-12)
Fallback rule: nation trait first; no nation trait -> the *_Schooling trait; neither -> no career points.
"""
import os, re, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDCT = os.path.join(ROOT, "data", "export_descr_character_traits.txt")
VNVS = os.path.join(ROOT, "data", "text", "export_vnvs.txt")
BAK = os.path.join(ROOT, "data", "_backup_careers_2026-11-12")
os.makedirs(BAK, exist_ok=True)
for f in (EDCT, VNVS):
    b = os.path.join(BAK, os.path.basename(f))
    if not os.path.exists(b):
        shutil.copy2(f, b)

THRESH = [1, 2, 4, 6, 9, 12, 16, 20]
EFFECTS = [
    [("Loyalty", 1)],
    [("Loyalty", 1), ("HitPoints", 1)],
    [("Loyalty", 1), ("HitPoints", 1), ("Command", 1)],
    [("Loyalty", 1), ("Command", 1), ("TroopMorale", 1)],
    [("Loyalty", 2), ("Command", 1), ("TroopMorale", 1), ("PersonalSecurity", 1)],
    [("Loyalty", 2), ("Command", 1), ("TroopMorale", 1), ("PersonalSecurity", 1), ("LocalPopularity", 1)],
    [("Loyalty", 2), ("Command", 2), ("TroopMorale", 2), ("PersonalSecurity", 1), ("LocalPopularity", 1)],
    [("Loyalty", 3), ("Command", 2), ("TroopMorale", 2), ("PersonalSecurity", 2), ("LocalPopularity", 1), ("Authority", 1)],
]
NICE = {"HitPoints": "Hitpoints", "TroopMorale": "Troop Morale", "PersonalSecurity": "Personal Security",
        "LocalPopularity": "Local Popularity"}

# key -> (nation trait, schooling trait, [(rank, description) x8])
NATIONS = {
    "Polonus": ("Polonus", "Polonus_Schooling", [
        ("Paz", "A young page, newly sworn to the service of the Commonwealth."),
        ("Giermek", "A squire who has seen his first battles."),
        ("Rycerz", "Knighted for his deeds on the field."),
        ("Chorazy", "Trusted to carry the banner into battle."),
        ("Porucznik", "A seasoned officer who leads a company in the field."),
        ("Pulkownik", "A colonel, known and respected across the Commonwealth."),
        ("Hetman Polny", "Field Hetman, commander of the Commonwealth's armies in the field."),
        ("Hetman Wielki Koronny", "Grand Crown Hetman, the supreme military commander of the Commonwealth."),
    ]),
    "Romanus": ("Romanus", "Roman_Schooling", [
        ("Tiro", "A raw recruit, newly sworn to the standards."),
        ("Miles", "A soldier who has seen his first campaign."),
        ("Immunis", "A skilled soldier, excused the fatigues for his craft."),
        ("Signifer", "Trusted to carry the standard into battle."),
        ("Centurion", "A hard officer who drives a century in the field."),
        ("Tribune", "A tribune, known and respected across the legions."),
        ("Legate", "A legate, commanding whole legions in the field."),
        ("Imperator", "Acclaimed by the army as its supreme commander."),
    ]),
    "Britonus": ("Britonus", "British_Schooling", [
        ("Cadet", "A cadet, newly entered at the academy."),
        ("Ensign", "An ensign who carries the colours into his first battles."),
        ("Lieutenant", "A lieutenant, commissioned for his deeds on the field."),
        ("Captain", "A captain who commands a company in the line."),
        ("Major", "A major, trusted with a battalion and its discipline."),
        ("Colonel", "A colonel, known and respected across the service."),
        ("General", "A general, commanding the armies in the field."),
        ("Field Marshal", "A field marshal, the supreme military commander of the realm."),
    ]),
    "Burger": ("Burgensis", "Burger_Schooling", [
        ("Apprentice", "An apprentice, newly sworn to the town militia."),
        ("Journeyman", "A journeyman who has stood his first watch under arms."),
        ("Guardsman", "A sworn guardsman of the town, trusted with the gate."),
        ("Corporal", "A corporal, trusted with a squad of the militia."),
        ("Sergeant", "A sergeant who drills the militia and keeps it in line."),
        ("Watch-Captain", "A watch-captain, known and respected across the guilds."),
        ("Garrison Commander", "Commander of the town garrisons and their field levies."),
        ("Lord Mayor-General", "Mayor and general both, the supreme military authority of the burghers."),
    ]),
}
ALL_NATION_TRAITS = [v[0] for v in NATIONS.values()]


def eff_text(effs):
    return ", ".join("+%d %s" % (n, NICE.get(e, e)) for e, n in effs)


def trait_block():
    out = []
    for key, (nat, sch, lv) in NATIONS.items():
        out.append("Trait Military_Career_%s\r\n Characters family\r\n" % key)
        for i, (rank, _d) in enumerate(lv):
            k = "Career_%s_%d" % (key, i + 1)
            out.append(" Level %s\r\n   Description %s_desc\r\n   EffectsDescription %s_effects_desc\r\n"
                       "   GainMessage %s_desc\r\n   Threshold %d\r\n\r\n" % (k, k, k, k, THRESH[i]))
            out.append("".join("   Effect %s %d\r\n" % (e, n) for e, n in EFFECTS[i]))
            out.append("\r\n")
        out.append(";------------------------------------------\r\n\r\n")
    return "".join(out)


def trigger_block():
    base = ("       and not IsFactionLeader\r\n       and FactionType commonwealth\r\n")
    out = [";------------------------------------------\r\n"]
    for key, (nat, sch, _lv) in NATIONS.items():
        t = "Military_Career_" + key
        # a) nation trait
        out.append("Trigger Career_%s_win\r\n WhenToTest PostBattle\r\n\r\n Condition IsGeneral\r\n%s"
                   "       and WonBattle\r\n       and Trait %s > 0\r\n\r\n Affects %s 1 Chance 100\r\n\r\n"
                   ";------------------------------------------\r\n" % (key, base, nat, t))
        # b) fallback: no nation trait at all, falls back on the school trait
        nones = "".join("       and Trait %s < 1\r\n" % n for n in ALL_NATION_TRAITS)
        out.append("Trigger Career_%s_win_school\r\n WhenToTest PostBattle\r\n\r\n Condition IsGeneral\r\n%s"
                   "       and WonBattle\r\n%s       and Trait %s > 0\r\n\r\n Affects %s 1 Chance 100\r\n\r\n"
                   ";------------------------------------------\r\n" % (key, base, nones, sch, t))
        out.append("Trigger Career_%s_loss\r\n WhenToTest PostBattle\r\n\r\n Condition IsGeneral\r\n%s"
                   "       and not WonBattle\r\n       and BattleSuccess > close\r\n       and Trait %s > 0\r\n\r\n Affects %s -1 Chance 100\r\n\r\n"
                   ";------------------------------------------\r\n" % (key, base, t, t))
        out.append("Trigger Career_%s_heir_becomes_king\r\n WhenToTest CharacterTurnStart\r\n\r\n"
                   " Condition IsFactionLeader\r\n       and FactionType commonwealth\r\n"
                   "       and AgentType = family\r\n       and Trait %s > 0\r\n\r\n"
                   " Affects %s -100 Chance 100\r\n\r\n;------------------------------------------\r\n" % (key, t, t))
    return "".join(out)


# ---- EDCT ----
s = open(EDCT, newline="").read()
a = s.index("Trait Military_Career_Polish")
b = s.index("Trait Dwarven_Edu")
s = s[:a] + trait_block() + s[b:]
a = s.index("Trigger PolCareer_win")
b = s.index("Trigger Inspiring_teacher_dwarven")
s = s[:a] + trigger_block() + s[b:]
open(EDCT, "w", newline="").write(s)

# ---- text ----
t = open(VNVS, encoding="utf-16", newline="").read()
t = re.sub(r"\{PolCareer_[^\r\n]*\r\n", "", t)
lines = []
for key, (_n, _s, lv) in NATIONS.items():
    for i, (rank, desc) in enumerate(lv):
        k = "Career_%s_%d" % (key, i + 1)
        lines.append("{%s}\t%s\r\n{%s_desc}\t%s\r\n{%s_effects_desc}\t%s\r\n" % (k, rank, k, desc, k, eff_text(EFFECTS[i])))
t = t.rstrip("\r\n") + "\r\n" + "".join(lines)
open(VNVS, "w", encoding="utf-16", newline="").write(t)
print("done")
