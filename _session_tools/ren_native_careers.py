"""Renaissance + Native sub-nations get a lineage trait, a *_Schooling trait and a career ladder like the four
national ones (2026-11-16). Rebuilds ALL six Military_Career_* traits and their triggers (the school fallback needs
every lineage trait to be absent), adds the lineage + schooling traits, inherit triggers and the text.
Run from the mod root: python _session_tools/ren_native_careers.py   (backup: data/_backup_ren_native_careers_2026-11-16)
Re-runnable: it always starts from the backup."""
import os, re, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDCT = os.path.join(ROOT, "data", "export_descr_character_traits.txt")
VNVS = os.path.join(ROOT, "data", "text", "export_vnvs.txt")
BAK = os.path.join(ROOT, "data", "_backup_ren_native_careers_2026-11-16")
os.makedirs(BAK, exist_ok=True)
for f in (EDCT, VNVS):
    b = os.path.join(BAK, os.path.basename(f))
    if not os.path.exists(b):
        shutil.copy2(f, b)
    shutil.copy2(b, f)  # always rebuild from the pristine copy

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
        "LocalPopularity": "Local Popularity", "CavalryCommand": "Cavalry Command", "SiegeEngineering": "Siege Engineering",
        "LineOfSight": "Line of Sight", "MovementPoints": "Movement", "TaxCollection": "Tax Collection"}

# career key -> (lineage trait, schooling trait, [(rank, description) x8]). The first four are unchanged.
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
    # French, medieval: the chivalric ladder of the Valois host
    "Renaissance": ("Renaissance", "Renaissance_Schooling", [
        ("Page", "A page in a great household, learning to ride and to serve."),
        ("Ecuyer", "An écuyer who has carried his lord's lance through his first battles."),
        ("Chevalier", "Dubbed a chevalier for his deeds on the field."),
        ("Chevalier Banneret", "A banneret, entitled to lead his own lances under a square banner."),
        ("Capitaine", "A capitaine of a compagnie d'ordonnance, paid and trusted by the crown."),
        ("Senechal", "A sénéchal, holding a province and its levies for the king."),
        ("Marechal", "A maréchal, commanding the royal host in the field."),
        ("Connetable", "Connétable, the first officer of the realm and supreme commander of its armies."),
    ]),
    # the native regiments of the free peoples who took service with the Commonwealth
    "Native": ("Nativus", "Native_Schooling", [
        ("Levy", "A levy of the native lands, newly called to the muster."),
        ("Warrior", "A warrior who has stood in his first fights for the Commonwealth."),
        ("Warden", "A warden, trusted to keep a stretch of the native marches."),
        ("Ranger", "A ranger who leads scouts through forest and fell."),
        ("Captain of the Marches", "A captain of the marches, leading the native companies in the field."),
        ("Warden of the Marches", "A warden of the marches, known and respected among the free peoples."),
        ("Lord-Marshal", "A lord-marshal, commanding the native hosts in the field."),
        ("Marshal of the Free Peoples", "Marshal of the Free Peoples, the supreme commander of every native host."),
    ]),
}
ALL_NATION_TRAITS = [v[0] for v in NATIONS.values()]

# new lineage traits: trait -> (display name, description)
LINEAGES = {
    "Renaissance": ("Renaissance lineage", "His house descends from the Renaissance courts of the west and passes the line on to its sons."),
    "Nativus": ("Native lineage", "His house descends from the native peoples of the Commonwealth's marches and passes the line on to its sons."),
}

# new schooling traits: trait -> (label, school name in the text, [effects per level x4])
SCHOOLING = {
    "Renaissance_Schooling": ("Renaissance", "Renaissance", [
        [("CavalryCommand", 1), ("SiegeEngineering", 1), ("Chivalry", 1), ("Trading", 1), ("Piety", -1), ("Loyalty", 1)],
        [("CavalryCommand", 1), ("TroopMorale", 1), ("SiegeEngineering", 1), ("Chivalry", 1), ("Trading", 2), ("Piety", -1), ("Loyalty", 2)],
        [("CavalryCommand", 2), ("TroopMorale", 1), ("SiegeEngineering", 2), ("Chivalry", 2), ("Trading", 3), ("Authority", 1), ("Piety", -2), ("Loyalty", 3)],
        [("CavalryCommand", 3), ("TroopMorale", 2), ("SiegeEngineering", 2), ("Chivalry", 3), ("Trading", 4), ("Authority", 1), ("Piety", -2), ("Loyalty", 4)],
    ]),
    "Native_Schooling": ("Native", "native", [
        [("Ambush", 1), ("LineOfSight", 1), ("MovementPoints", 5), ("Farming", 1), ("TaxCollection", -1), ("Loyalty", 1)],
        [("Ambush", 1), ("TroopMorale", 1), ("LineOfSight", 2), ("MovementPoints", 10), ("Farming", 1), ("TaxCollection", -1), ("Loyalty", 2)],
        [("Ambush", 2), ("TroopMorale", 1), ("LineOfSight", 3), ("MovementPoints", 15), ("Farming", 2), ("TaxCollection", -2), ("Loyalty", 3)],
        [("Ambush", 3), ("TroopMorale", 2), ("LineOfSight", 4), ("MovementPoints", 20), ("Farming", 2), ("TaxCollection", -2), ("Loyalty", 4)],
    ]),
}
SCH_THRESH = [3, 9, 18, 30]
SCH_RANK = ["Pupil", "Graduate", "Scholar", "Master"]
SCH_DESC = ["Has begun his studies in the {s} schools of the Commonwealth.",
            "Has completed his studies in the {s} schools of the Commonwealth.",
            "A respected scholar of the {s} schools of the Commonwealth.",
            "A master of the {s} schools, teaching the next generation."]

NL = "\r\n"


def eff_text(effs):
    return ", ".join("%+d %s" % (n, NICE.get(e, e)) for e, n in effs)


def career_traits():
    out = []
    for key, (nat, sch, lv) in NATIONS.items():
        out.append("Trait Military_Career_%s\r\n Characters family\r\n\r\n" % key)
        for i, (rank, _d) in enumerate(lv):
            k = "Career_%s_%d" % (key, i + 1)
            out.append(" Level %s\r\n   Description %s_desc\r\n   EffectsDescription %s_effects_desc\r\n"
                       "   GainMessage %s_desc\r\n   Threshold %d\r\n\r\n" % (k, k, k, k, THRESH[i]))
            out.append("".join("   Effect %s %d\r\n" % (e, n) for e, n in EFFECTS[i]))
            out.append("\r\n")
        out.append(";------------------------------------------\r\n\r\n")
    return "".join(out)


def career_triggers():
    base = "       and not IsFactionLeader\r\n       and FactionType commonwealth\r\n"
    sep = ";------------------------------------------\r\n"
    out = []
    for key, (nat, sch, _lv) in NATIONS.items():
        t = "Military_Career_" + key
        out.append("Trigger Career_%s_win\r\n WhenToTest PostBattle\r\n\r\n Condition IsGeneral\r\n%s"
                   "       and WonBattle\r\n       and Trait %s > 0\r\n\r\n Affects %s 1 Chance 100\r\n\r\n%s"
                   % (key, base, nat, t, sep))
        nones = "".join("       and Trait %s < 1\r\n" % n for n in ALL_NATION_TRAITS)
        out.append("Trigger Career_%s_win_school\r\n WhenToTest PostBattle\r\n\r\n Condition IsGeneral\r\n%s"
                   "       and WonBattle\r\n%s       and Trait %s > 0\r\n\r\n Affects %s 1 Chance 100\r\n\r\n%s"
                   % (key, base, nones, sch, t, sep))
        out.append("Trigger Career_%s_loss\r\n WhenToTest PostBattle\r\n\r\n Condition IsGeneral\r\n%s"
                   "       and not WonBattle\r\n       and BattleSuccess > close\r\n       and Trait %s > 0\r\n\r\n Affects %s -1 Chance 100\r\n\r\n%s"
                   % (key, base, t, t, sep))
        out.append("Trigger Career_%s_heir_becomes_king\r\n WhenToTest CharacterTurnStart\r\n\r\n"
                   " Condition IsFactionLeader\r\n       and FactionType commonwealth\r\n"
                   "       and AgentType = family\r\n       and Trait %s > 0\r\n\r\n"
                   " Affects %s -100 Chance 100\r\n\r\n%s" % (key, t, t, sep))
    return "".join(out)


def schooling_traits():
    out = []
    for tr, (_lab, _s, levels) in SCHOOLING.items():
        out.append("Trait %s\r\n Characters family\r\n\r\n" % tr)
        for i, effs in enumerate(levels):
            k = "%s_L%d" % (tr, i + 1)
            out.append(" Level %s\r\n   Description %s_desc\r\n   EffectsDescription %s_effects_desc\r\n   Threshold %d\r\n\r\n"
                       % (k, k, k, SCH_THRESH[i]))
            out.append("".join("   Effect %s %d\r\n" % (e, n) for e, n in effs))
            out.append("\r\n")
        out.append(";------------------------------------------\r\n\r\n")
    return "".join(out)


def lineage_traits():
    return "".join(";------------------------------------------\r\nTrait %s\r\n Characters family\r\n\r\n Level %s\r\n"
                   "   Description %s_desc\r\n   EffectsDescription %s_effects_desc\r\n   Threshold 1\r\n\r\n"
                   % (t, t, t, t) for t in LINEAGES)


def inherit_triggers():
    return "".join(";------------------------------------------\r\nTrigger %s_inherit\r\n WhenToTest CharacterComesOfAge\r\n\r\n"
                   " Condition FatherTrait %s > 0\r\n\r\n Affects %s 1 Chance 100\r\n\r\n" % (t, t, t) for t in LINEAGES)


s = open(EDCT, newline="").read()
# careers (traits + triggers), schooling traits right before them
a = s.index("Trait Military_Career_Polonus")
b = s.index("Trait Dwarven_Edu")
s = s[:a] + schooling_traits() + career_traits() + s[b:]
a = s.index("Trigger Career_Polonus_win")
b = s.index("Trigger Inspiring_teacher_dwarven")
s = s[:a] + career_triggers() + s[b:]
# lineage traits after Britonus (the trait section ends there)
m = re.search(r"Trait Britonus\r?\n Characters family\r?\n\r?\n Level Britonus\r?\n.*?Threshold 1\r?\n\r?\n", s, re.S)
s = s[:m.end()] + lineage_traits() + s[m.end():]
s = s.rstrip("\r\n") + NL + NL + inherit_triggers()
open(EDCT, "w", newline="").write(s)

# ---- text ----
t = open(VNVS, encoding="utf-16", newline="").read()
t = re.sub(r"\{Career_[A-Za-z]+_\d[^\r\n]*\r?\n", "", t)
lines = []
for key, (_n, _s, lv) in NATIONS.items():
    for i, (rank, desc) in enumerate(lv):
        k = "Career_%s_%d" % (key, i + 1)
        lines.append("{%s}\t%s\r\n{%s_desc}\t%s\r\n{%s_effects_desc}\t%s\r\n" % (k, rank, k, desc, k, eff_text(EFFECTS[i])))
for tr, (lab, sname, levels) in SCHOOLING.items():
    for i, effs in enumerate(levels):
        k = "%s_L%d" % (tr, i + 1)
        lines.append("{%s}\t%s %s\r\n{%s_desc}\t%s\r\n{%s_effects_desc}\t%s\r\n"
                     % (k, lab, SCH_RANK[i], k, SCH_DESC[i].format(s=sname), k, eff_text(effs)))
for tr, (name, desc) in LINEAGES.items():
    lines.append("{%s}\t%s\r\n{%s_desc}\t%s\r\n{%s_effects_desc}\tNo effect\r\n" % (tr, name, tr, desc, tr))
t = t.rstrip("\r\n") + "\r\n" + "".join(lines)
open(VNVS, "w", encoding="utf-16", newline="").write(t)
print("done: careers", list(NATIONS), "| schooling", list(SCHOOLING), "| lineages", list(LINEAGES))
