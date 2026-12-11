"""Generals service data pass (2026-11-21, docs/features/2026-11-21-generals-service.md).

- EDU: deletes the Commonwealth general units `Cuirassiers bg` and `Pretorian Guard bg` and adds `Volunteer Infantry BG`
  (a copy of `carlsson inf` with general_unit and without mercenary_unit)
- EDB: deletes the recruit lines of the two bg units
- descr_strat: the Commonwealth starters' bodyguard -> Volunteer Infantry BG; their Military_Career_* traits removed
  (service.nut sets the level)
- EDCT: the 6 Military_Career_* traits become 6 levels (Career_X_3..8, threshold = level, no effects); their
  win/loss/heir_becomes_king triggers are deleted; new traits Battle_Honours (Victor/Decorated Veteran/Hero at 2/5/10
  wins), CW_Regent (Loyalty +5) and CW_Was_Regent (Loyalty +3), and a Battle_Honours_win trigger
- export_vnvs: career effects text, the 3 new traits; export_units: the new unit; expanded: the heir is Kanclerz
- unit card + info picture copied from carlsson_inf
Refuses to run when Volunteer Infantry BG already exists. Backup: data/_backup_generals_service_2026-11-21/.
usage: python generals_service.py [--apply]"""
import os, re, sys, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
BK = os.path.join(DATA, "_backup_generals_service_2026-11-21")
APPLY = "--apply" in sys.argv

EDU = os.path.join(DATA, "export_descr_unit.txt")
EDB = os.path.join(DATA, "export_descr_buildings.txt")
EDCT = os.path.join(DATA, "export_descr_character_traits.txt")
STRAT = os.path.join(DATA, "world", "maps", "campaign", "imperial_campaign", "descr_strat.txt")
VNVS = os.path.join(DATA, "text", "export_vnvs.txt")
UNITS = os.path.join(DATA, "text", "export_units.txt")
EXPANDED = os.path.join(DATA, "text", "expanded.txt")
CARDS = [("ui/units/commonwealth/#carlsson_inf.tga", "ui/units/commonwealth/#volunteer_infantry_bg.tga"),
         ("ui/unit_info/commonwealth/carlsson_inf_info.tga", "ui/unit_info/commonwealth/volunteer_infantry_bg_info.tga")]

BG_OLD = ["Cuirassiers bg", "Pretorian Guard bg"]
BG_NEW = "Volunteer Infantry BG"
DICT_NEW = "volunteer_infantry_bg"
CAREERS = ["Polonus", "Romanus", "Britonus", "Burger", "Renaissance", "Native"]
YEARS = ["0-4", "5-9", "10-14", "15-19", "20-24", "25 or more"]

HONOURS = [("Victor", 2, [("Command", 1), ("Loyalty", 1)],
            "He has led the Commonwealth's men to victory, and they remember it."),
           ("Decorated Veteran", 5, [("Command", 1), ("Loyalty", 1), ("TroopMorale", 1), ("HitPoints", 1)],
            "His coat carries the ribbons of many hard-won fields."),
           ("Hero", 10, [("Command", 2), ("Loyalty", 2), ("TroopMorale", 1), ("HitPoints", 1), ("PersonalSecurity", 1)],
            "Songs are sung of his victories in every town of the Commonwealth.")]
EFFECT_TEXT = {"Command": "Command", "Loyalty": "Loyalty", "TroopMorale": "Troop Morale", "HitPoints": "Hitpoints",
               "PersonalSecurity": "Personal Security"}


def read_latin(p):
    return open(p, encoding="latin-1", newline="").read()


def write_latin(p, s):
    open(p, "w", encoding="latin-1", newline="").write(s)


def read_u16(p):
    return open(p, "rb").read().decode("utf-16")


def write_u16(p, s):
    open(p, "wb").write(b"\xff\xfe" + s.encode("utf-16-le"))


# --- EDU ------------------------------------------------------------------------------------------------------------
def edu_blocks(text):
    """[(type name or None, block text)] split at 'type' lines; each block keeps its own line endings"""
    parts = re.split(r"(?m)^(?=type\s)", text)
    out = []
    for p in parts:
        m = re.match(r"type\s+([^;\r\n]+?)\s*(?:;.*)?\r?$", p.split("\n", 1)[0])
        out.append((m.group(1) if m else None, p))
    return out


def edit_edu(text):
    blocks = edu_blocks(text)
    names = [n for n, _ in blocks]
    if BG_NEW in names:
        sys.exit(f"{BG_NEW} already exists in the EDU: already applied")
    out = []
    removed = 0
    for n, b in blocks:
        if n in BG_OLD:
            removed += 1
            continue
        out.append(b)
        if n == "carlsson inf":
            body, sep, rest = b.partition("\n\r\n") if "\n\r\n" in b else b.partition("\n\n")
            nl = "\r\n" if "\r\n" in body else "\n"
            lines = body.split("\n")
            new = []
            for l in lines:
                l = l.rstrip("\r")
                if l.startswith("type"):
                    l = f"type             {BG_NEW}"
                elif l.startswith("dictionary"):
                    l = f"dictionary       {DICT_NEW}      ; 2026-11-21 the Commonwealth's only general unit (generals_service.py)"
                elif l.startswith("attributes"):
                    attrs = [a.strip() for a in l.split(None, 1)[1].split(",")]
                    attrs = [a for a in attrs if a and a != "mercenary_unit"] + ["general_unit"]
                    l = "attributes       " + ", ".join(attrs)
                new.append(l)
            out.append(nl.join(new) + nl + nl)
    assert removed == 2, removed
    return "".join(out)


# --- EDB ------------------------------------------------------------------------------------------------------------
def edit_edb(text):
    lines = text.splitlines(keepends=True)
    pat = re.compile(r'^\s*recruit_pool\s+"(' + "|".join(re.escape(n) for n in BG_OLD) + r')"')
    keep = [l for l in lines if not pat.match(l)]
    return "".join(keep), len(lines) - len(keep)


# --- descr_strat ----------------------------------------------------------------------------------------------------
def edit_strat(text):
    lines = text.splitlines(keepends=True)
    on = False
    want_unit = False
    units = traits = 0
    for i, l in enumerate(lines):
        if re.match(r"^faction\s", l):
            on = re.match(r"^faction\s+commonwealth\b", l) is not None
            continue
        if not on:
            continue
        if re.match(r"^character\s", l):
            want_unit = True
            continue
        if want_unit and l.startswith("traits"):
            new = re.sub(r"Military_Career_(?:" + "|".join(CAREERS) + r")\s+\d+\s*,\s*", "", l)
            new = re.sub(r"\s*,\s*Military_Career_(?:" + "|".join(CAREERS) + r")\s+\d+", "", new)
            if new != l:
                traits += 1
                lines[i] = new
            continue
        if want_unit and l.startswith("unit"):
            want_unit = False
            m = re.match(r"^unit\s+(.+?)\s{2,}(exp.*)$", l.rstrip("\r\n"))
            if m and m.group(1) in BG_OLD:
                lines[i] = f"unit\t\t{BG_NEW}\t\t\t{m.group(2)}" + l[len(l.rstrip("\r\n")):]
                units += 1
    left = [l for l in lines if any(n in l for n in BG_OLD)]
    assert not left, left
    return "".join(lines), units, traits


# --- EDCT -----------------------------------------------------------------------------------------------------------
def career_trait(nation, nl):
    out = [f"Trait Military_Career_{nation}", " Characters family", ""]
    for lvl in range(1, 7):
        k = f"Career_{nation}_{lvl + 2}"
        out += [f" Level {k}", f"   Description {k}_desc", f"   EffectsDescription {k}_effects_desc",
                f"   GainMessage {k}_desc", f"   Threshold {lvl}", ""]
    return nl.join(out) + nl


def new_traits(nl):
    out = [";------------------------------------------",
           "; 2026-11-21 generals_service.py: victories (no negative points), the Regent", "",
           "Trait Battle_Honours", " Characters family", ""]
    for i, (_name, thr, eff, _d) in enumerate(HONOURS, 1):
        k = f"Battle_Honours_{i}"
        out += [f" Level {k}", f"   Description {k}_desc", f"   EffectsDescription {k}_effects_desc",
                f"   GainMessage {k}_desc", f"   Threshold {thr}", ""]
        out += [f"   Effect {e} {v}" for e, v in eff] + [""]
    for key, lvl, loy in [("CW_Regent", "CW_Regent_1", 5), ("CW_Was_Regent", "CW_Was_Regent_1", 3)]:
        out += [";------------------------------------------", f"Trait {key}", " Characters family", "",
                f" Level {lvl}", f"   Description {lvl}_desc", f"   EffectsDescription {lvl}_effects_desc",
                f"   GainMessage {lvl}_desc", "   Threshold 1", "", f"   Effect Loyalty {loy}", ""]
    return nl.join(out) + nl


def new_trigger(nl):
    return nl.join(["Trigger Battle_Honours_win", " WhenToTest PostBattle", "",
                    " Condition IsGeneral", "       and FactionType commonwealth", "       and WonBattle", "",
                    " Affects Battle_Honours 1 Chance 100", "", ";------------------------------------------", ""])


def edit_edct(text):
    nl = "\r\n"
    if "Trait Battle_Honours" in text:
        sys.exit("EDCT already has Battle_Honours: already applied")
    for nation in CAREERS:
        m = re.search(r"(?ms)^Trait Military_Career_" + nation + r"\r?\n.*?(?=^;-{10,})", text)
        assert m, nation
        repl = career_trait(nation, nl) + nl
        if nation == "Native":
            repl += new_traits(nl) + nl
        text = text[:m.start()] + repl + text[m.end():]
    # the 18 career triggers, each up to the next ';---' separator line
    n = 0
    for nation in CAREERS:
        for kind in ["win", "loss", "heir_becomes_king"]:
            m = re.search(r"(?ms)^Trigger Career_" + nation + "_" + kind + r"\r?\n.*?^;-{10,}[^\n]*\n", text)
            assert m, (nation, kind)
            text = text[:m.start()] + (new_trigger(nl) if n == 0 else "") + text[m.end():]
            n += 1
    assert "Affects Military_Career_Polonus" not in text
    return text, n


# --- texts ----------------------------------------------------------------------------------------------------------
def edit_vnvs(text):
    nl = "\r\n"
    changed = 0
    for nation in CAREERS:
        for lvl in range(1, 7):
            k = f"Career_{nation}_{lvl + 2}_effects_desc"
            up = (lvl - 1) * 1000
            val = f"Rank by years of service ({YEARS[lvl - 1]} years). No other effect" + \
                  (f"; costs {up} gold a turn in upkeep (not the King or the Kanclerz)." if up else ".")
            text, c = re.subn(r"(?m)^\{" + re.escape(k) + r"\}[^\r\n]*", lambda _m: "{" + k + "}\t" + val, text)
            assert c == 1, k
            changed += c
    add = []
    for i, (name, thr, eff, desc) in enumerate(HONOURS, 1):
        k = f"Battle_Honours_{i}"
        effs = ", ".join(f"+{v} {EFFECT_TEXT[e]}" for e, v in eff)
        add += [f"{{{k}}}\t{name}", f"{{{k}_desc}}\t{desc}", f"{{{k}_effects_desc}}\t{effs} ({thr} victories)"]
    add += ["{CW_Regent_1}\tRegent",
            "{CW_Regent_1_desc}\tHe holds the realm for the Crown while the Sejm chooses a King.",
            "{CW_Regent_1_effects_desc}\t+5 Loyalty",
            "{CW_Was_Regent_1}\tWas Regent",
            "{CW_Was_Regent_1_desc}\tHe once held the realm for the Crown, and laid the regency down when the Sejm had chosen.",
            "{CW_Was_Regent_1_effects_desc}\t+3 Loyalty"]
    if not text.endswith(nl):
        text += nl
    return text + nl.join(add) + nl, changed


def edit_units(text):
    nl = "\r\n"
    if not text.endswith(nl):
        text += nl
    return text + nl.join([
        f"{{{DICT_NEW}}}Volunteer Infantry BG",
        f"{{{DICT_NEW}_descr}}The general's own company of town volunteers: craftsmen and farmers' sons who signed on to follow him. "
        "As his years of service grow, the Crown lets him raise a finer guard in their place.",
        f"{{{DICT_NEW}_descr_short}}Bodyguard unit. Volunteer infantry."]) + nl


def edit_expanded(text):
    reps = [("EMT_COMMONWEALTH_FACTION_HEIR_NAME", "Kanclerz %S"), ("EMT_COMMONWEALTH_FACTION_HEIR_TITLE", "Kanclerz"),
            ("EMT_COMMONWEALTH_FACTION_HEIR", "Kanclerz")]
    for k, v in reps:
        text, c = re.subn(r"(?m)^\{" + k + r"\}[^\r\n]*", lambda _m: "{" + k + "}" + v, text)
        assert c == 1, k
    return text


def main():
    edu = edit_edu(read_latin(EDU))
    edb, nedb = edit_edb(read_latin(EDB))
    strat, nunits, ntraits = edit_strat(read_latin(STRAT))
    edct, ntrig = edit_edct(read_latin(EDCT))
    vnvs, nvn = edit_vnvs(read_u16(VNVS))
    units = edit_units(read_u16(UNITS))
    exp = edit_expanded(read_u16(EXPANDED))
    print(f"EDU: -2 bg units, +{BG_NEW}; EDB: -{nedb} recruit lines; descr_strat: {nunits} bodyguards, "
          f"{ntraits} trait lines; EDCT: 6 careers rewritten, -{ntrig} triggers, +3 traits; vnvs: {nvn} career texts")
    if not APPLY:
        return
    os.makedirs(BK, exist_ok=True)
    for p in [EDU, EDB, EDCT, STRAT, VNVS, UNITS, EXPANDED]:
        dst = os.path.join(BK, os.path.basename(p))
        if not os.path.exists(dst):
            shutil.copy2(p, dst)
    write_latin(EDU, edu)
    write_latin(EDB, edb)
    write_latin(STRAT, strat)
    write_latin(EDCT, edct)
    write_u16(VNVS, vnvs)
    write_u16(UNITS, units)
    write_u16(EXPANDED, exp)
    for a, b in CARDS:
        shutil.copy2(os.path.join(DATA, a), os.path.join(DATA, b))
    print("written; backup in", BK)


if __name__ == "__main__":
    main()
