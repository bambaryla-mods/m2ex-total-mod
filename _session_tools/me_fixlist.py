"""User's Middle-earth fix list (2026-12-02). usage: python me_fixlist.py [--apply]   (default: dry run)

1. Model chains: per-unit fixes from the user's list (armour levels kept; soldier line = first shown model).
2. Undo last night's promotions of cross-faction STAND-IN soldier models (_backup_promote_hidden_2026-12-01):
   a promoted model used by promoted units of 2+ factions is a stand-in, except on the unit named after it.
3. Delete units (hero regiments, Sauron, Eregion Warriors, Lindon Longspears, Eneidain Rangers, the duplicate
   Yrch Raiders, Galadhrim Archers): EDU blocks + EDB recruit lines; start armies, campaign_script spawns and
   start_garrison_overrides.json get the same-role replacement in SWAP.
4. Guards of the Orthanc -> Dunland (ownership + recruit lines). Renames: Orthanc Axe Guard, Mounted Tharbad.
Grep gate: aborts if a deleted type is still named in EDB, descr_strat, campaign_script, descr_mercenaries or a
hand-written script/ss63/*.nut (the GENERATED .nut files are rebuilt afterwards by the gen_*.py tools).
Backup: SS6.3/_backup_me_fixlist_2026-12-02 (every file it writes, first run only)."""
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.dirname(HERE)
D = os.path.join(SS, "data")
CAMP = os.path.join(D, "world", "maps", "campaign", "imperial_campaign")
BK = os.path.join(SS, "_backup_me_fixlist_2026-12-02")
PROMOTED_BEFORE = os.path.join(SS, "_backup_promote_hidden_2026-12-01", "export_descr_unit.txt")
FILES = {
    "edu": (os.path.join(D, "export_descr_unit.txt"), "latin-1"),
    "edb": (os.path.join(D, "export_descr_buildings.txt"), "latin-1"),
    "strat": (os.path.join(CAMP, "descr_strat.txt"), "latin-1"),
    "cs": (os.path.join(CAMP, "campaign_script.txt"), "latin-1"),
    "garrisons": (os.path.join(HERE, "start_garrison_overrides.json"), "utf-8"),
    "txt": (os.path.join(D, "text", "export_units.txt"), "utf-16"),
}

# type -> (levels or None to keep, models or None to keep); soldier line follows models[0]
CHAINS = {
    # the model the user named goes last ("ultimate upgrade")
    "Elf Archer3": (None, ["me_amanyar_archers", "me_amanyar_archers_upg", "elf_archer_noldor"]),
    "Elf Spear": (None, ["me_quendi_spear", "me_quendi_spear_upg", "elf_spear"]),
    "Elf Nobel": (None, ["me_quendi_sword", "me_quendi_sword_upg", "mithlond_sword"]),
    "Moria Orcs": (None, ["me_moria_orcs_upg0", "me_moria_orcs_upg1", "moria_orcs"]),
    "Moria Archers": (None, ["me_moria_archers_upg0", "me_moria_archers_upg1", "moria_archers"]),
    # back to the chain before last night's promotion (the promoted first model was the wrong one)
    "me_reavers_of_the_dark_coast": ("4, 5, 6", ["me_eregion_heavy_warriors"] * 3),
    "Silvan Sword": ("0, 3", ["me_woodland_warriors", "me_mirkwood_fwardens_axe"]),
    "Silvan Heavy Swordsmen": ("0, 5", ["me_galadhrim_axemen_upg", "me_galadhrim_axemen"]),
    "me_warband_blades": ("2, 3", ["me_dun_swordsmen", "me_dun_swordsmen_upg"]),
    "Barding Hird": ("0, 4", ["me_dismounted_earls", "me_dismounted_earls"]),
    "me_lorien_sentries": ("1, 2, 3, 5", ["me_lorien_infantry", "me_lorien_infantry_upg",
                                          "me_lorien_infantry_upg2", "me_lorien_infantry_upg2"]),
    "me_falas_lords": ("4, 5", ["me_falas_lords", "me_falas_lords"]),
    "me_angmar_shadowswords": ("4", ["me_rhudaur_light2"]),
    "Pelargir Archers": ("0, 2, 3", ["marcher", "marcher_ug1", "marcher_ug2"]),
    "Mounted Dunedain": ("0, 4", ["me_tharbad_cav", "me_tharbad_cav2"]),
    "Arnor Militia me": ("0, 2", ["me_dunedain_spearmen", "me_dunedain_spearmen_upg"]),
    "aum Rhun Eliteinf Sword": ("0, 4", ["me_darkhun_warcarvers", "me_darkhun_warcarvers"]),
    "Wargs": ("0, 3", ["me_heavy_uruk_warg", "me_heavy_uruk_warg1"]),
    "Mumakil": ("0, 2", ["me_elephant_crew2", "me_elephant_crew2"]),
    # swaps / strips
    "Lorien Infantry": (None, ["lorien_infantry", "silvan_sword", "silvan_sword"]),
    "me_watchmen_swordguard": ("2, 3, 5", ["me_watchmen_sword_upg"] * 3),
    "Lorien Spear": (None, ["lorien_spear"] * 3),
    "Bree Archer Militia": (None, ["bree_archers", "me_eriador_archers", "me_eriador_archers"]),
    "Greenway Guards": (None, ["greenway_guards"] * 3),
    "Rhunnic Swordsmen": (None, ["rhunsw"] * 3),
    "Mordor Uruks": (None, ["mordor_uruks"] * 3),
    "Mordor Scouts": (None, ["mordor_scouts"] * 3),
    "Uruk Archers": (None, ["uruk_archers", "me_mordor_uruk_archers", "me_morgul_bows"]),
    "Battle Trolls": (None, ["battle_trolls"] * 3),
    "Dunlending Axemen": (None, ["me_orthanc_axe_guard"] * 3),
    "longboat": ("0", ["Peasants"]),
}
DELETE = ["Lindon Longspears", "Elf Spear BG", "Elf Spear BG1", "Orthanc Guard BG", "Uruk-Hai Infantry BG",
          "Uruk-Hai Infantry BG1", "Arnor Bodyguard1", "Mounted Dunedain BG1", "Kingsguard Gandalf",
          "Noble Bodyguards 1", "Elf Bodyguard 1", "Elf Archer1", "Elf Bodyguard 2", "Elf Nobel Mount1",
          "Elf Nobel Mount2", "Elf Sword", "Sauron Elephants", "Sauron Elephants2", "Dunedain Rangers",
          "Uruk-Hai Raiders Mercs", "Elf Guard"]
SWAP = {"Uruk-Hai Infantry BG": "Uruk-Hai Infantry", "Uruk-Hai Infantry BG1": "Uruk-Hai Infantry",
        "Orthanc Guard BG": "Uruk-Hai Pikemen", "Uruk-Hai Raiders Mercs": "Uruk-Hai Raiders",
        "Elf Nobel Mount2": "Eldar Cavalry", "Dunedain Rangers": "Ranger Volunteers",
        "Sauron Elephants2": "Battle Trolls", "Sauron Elephants": "Battle Trolls"}
RENAME = {"Dunlending_Axemen": "Orthanc Axe Guard", "Mounted_Dunedain": "Mounted Tharbad"}
TO_DUNLAND = "Orthanc Guard"


def rd(key):
    p, enc = FILES[key]
    return open(p, "rb").read().decode(enc)


def blocks(text):
    """type -> (start, end) of each EDU block (from its 'type' line to the next)."""
    out = {}
    starts = [m.start() for m in re.finditer(r"(?m)^type[ \t]+", text)]
    for i, s in enumerate(starts):
        e = starts[i + 1] if i + 1 < len(starts) else len(text)
        name = re.match(r"type[ \t]+([^\r\n]*?)[ \t]*\r?$", text[s:text.index("\n", s) + 1].rstrip("\n")).group(1)
        out.setdefault(name, (s, e))
    return out


def set_line(block, key, value):
    m = re.search(r"(?m)^(" + key + r"[ \t]+)([^\r\n]*)", block)
    assert m, key
    return block[:m.start(2)] + value + block[m.end(2):]


def edit_chain(block, levels, models):
    lv = levels if levels is not None else re.search(r"(?m)^armour_ug_levels[ \t]+([^\r\n;]*)", block).group(1).strip()
    n = len([x for x in lv.replace(",", " ").split()])
    assert n == len(models), (lv, models)
    block = set_line(block, "armour_ug_levels", lv)
    block = set_line(block, "armour_ug_models", ", ".join(models))
    m = re.search(r"(?m)^(soldier[ \t]+)([^,\r\n]+)(,)", block)
    return block[:m.start(2)] + models[0] + block[m.end(2):]


def standins(edu_now):
    """Units whose last-night promotion put a cross-faction stand-in first: type -> (levels, models) before."""
    before = open(PROMOTED_BEFORE, "rb").read().decode("latin-1")
    bb, nb = blocks(before), blocks(edu_now)
    promoted = {}
    for t, (s, e) in nb.items():
        if t not in bb:
            continue
        old = before[bb[t][0]:bb[t][1]]
        new = edu_now[s:e]
        g = lambda b, k: (re.search(r"(?m)^" + k + r"[ \t]+([^\r\n;]*)", b) or [None, ""])[1].strip()
        om, nm = g(old, "armour_ug_models"), g(new, "armour_ug_models")
        if om and nm and nm.lower().endswith(om.lower()) and nm.lower() != om.lower():
            first = nm.split(",")[0].strip()
            own = g(new, "ownership").split(",")[0].strip()
            promoted[t] = (first.lower(), own, g(old, "armour_ug_levels"), [x.strip() for x in om.split(",")])
    by = {}
    for t, (m, own, _l, _m) in promoted.items():
        by.setdefault(m, set()).add(own)
    out = {}
    for t, (m, own, lv, ms) in promoted.items():
        if len(by[m]) < 2:
            continue                                   # one faction: a real shared base model
        stem = re.sub(r"^(me_|dc_)", "", m)
        if stem.replace("_", "") in t.lower().replace(" ", "").replace("_", ""):
            continue                                   # the unit named after the model keeps it
        out[t] = (lv, ms)
    return out


def main(apply):
    text = {k: rd(k) for k in FILES}
    edu = text["edu"]
    notes = []

    # 2. stand-in reverts (the user's explicit CHAINS win where both apply)
    revert = {t: v for t, v in standins(edu).items() if t not in CHAINS and t not in DELETE}
    # 1 + 2: chain edits, last block first so offsets stay valid
    plan = {t: (lv, ms) for t, (lv, ms) in revert.items()}
    plan.update(CHAINS)
    bl = blocks(edu)
    missing = [t for t in list(CHAINS) + DELETE + [TO_DUNLAND] if t not in bl]
    if missing:
        sys.exit(f"unit types not found: {missing}")
    for t in sorted(plan, key=lambda t: -bl[t][0]):
        s, e = bl[t]
        lv, ms = plan[t]
        edu = edu[:s] + edit_chain(edu[s:e], lv, ms) + edu[e:]
    notes.append(f"chains: {len(CHAINS)} listed units, {len(revert)} stand-in promotions undone")
    for t in sorted(revert):
        notes.append(f"   undo stand-in: {t} -> {', '.join(revert[t][1])}")

    # 4a. Guards of the Orthanc -> Dunland
    bl = blocks(edu)
    s, e = bl[TO_DUNLAND]
    blk = edu[s:e]
    own = re.search(r"(?m)^ownership[ \t]+([^\r\n;]*)", blk).group(1)
    blk = set_line(blk, "ownership", ", ".join(["dunland" if o.strip() == "yrch" else o.strip() for o in own.split(",")]))
    edu = edu[:s] + blk + edu[e:]

    # 3a. delete EDU blocks
    bl = blocks(edu)
    for t in sorted(DELETE, key=lambda t: -bl[t][0]):
        s, e = bl[t]
        edu = edu[:s] + edu[e:]
    text["edu"] = edu

    # 3b. EDB: drop recruit lines of deleted units; Orthanc Guard lines -> dunland
    lines = text["edb"].splitlines(keepends=True)
    keep, dropped = [], 0
    for ln in lines:
        m = re.search(r'recruit_pool\s+"([^"]+)"', ln)
        if m and m.group(1) in DELETE:
            dropped += 1
            continue
        if m and m.group(1) == TO_DUNLAND:
            ln = ln.replace("factions { yrch, }", "factions { dunland, }")
        keep.append(ln)
    text["edb"] = "".join(keep)
    notes.append(f"EDB: {dropped} recruit lines of deleted units dropped; Orthanc Guard recruit lines -> dunland")

    # 3c. start armies, spawn scripts, garrison overrides: same-role swap
    for k in ("strat", "cs"):
        n = 0
        for old, new in SWAP.items():
            pat = re.compile(r"(?m)^([ \t]*unit[ \t]+)" + re.escape(old) + r"([ \t]+exp\b)")
            text[k], c = pat.subn(lambda m: m.group(1) + new + m.group(2), text[k])
            n += c
        notes.append(f"{k}: {n} unit slots swapped")
    g = json.loads(text["garrisons"])
    swapped = 0

    def sw(x):
        nonlocal swapped
        if isinstance(x, str) and x in SWAP:
            swapped += 1
            return SWAP[x]
        if isinstance(x, str) and x in DELETE:
            swapped += 1
            return None
        if isinstance(x, list):
            return [y for y in (sw(i) for i in x) if y is not None]
        if isinstance(x, dict):
            return {kk: sw(v) for kk, v in x.items()}
        return x
    text["garrisons"] = json.dumps(sw(g), indent=1, ensure_ascii=False)
    notes.append(f"start_garrison_overrides: {swapped} entries swapped")

    # 4b. renames
    for key, name in RENAME.items():
        pat = re.compile(r"(?m)^\{" + re.escape(key) + r"\}[^\r\n]*")
        text["txt"], c = pat.subn("{" + key + "}" + name, text["txt"])
        assert c == 1, key
    notes.append(f"renamed: {RENAME}")

    # grep gate
    nuts = []
    for root, _dirs, files in os.walk(os.path.join(SS, "script")):
        for f in files:
            if f.endswith(".nut"):
                body = open(os.path.join(root, f), encoding="latin-1", errors="replace").read()
                if "GENERATED" not in body[:400]:
                    nuts.append((f, body))
    merc = os.path.join(CAMP, "descr_mercenaries.txt")
    merc_t = open(merc, encoding="latin-1", errors="replace").read() if os.path.exists(merc) else ""
    bad = []
    for t in DELETE:
        pat = re.compile(r"(?<![A-Za-z0-9_ ])" + re.escape(t) + r"(?![A-Za-z0-9_])")
        for k in ("edb", "strat", "cs"):
            if pat.search(text[k]):
                bad.append((t, k))
        if pat.search(merc_t):
            bad.append((t, "descr_mercenaries"))
        bad += [(t, f) for f, b in nuts if pat.search(b)]
    if bad:
        print("ABORT - still named:", bad)
        sys.exit(1)

    print("\n".join(notes))
    if not apply:
        print("dry run - nothing written")
        return
    os.makedirs(BK, exist_ok=True)
    for k, (p, enc) in FILES.items():
        dst = os.path.join(BK, os.path.basename(p))
        if not os.path.exists(dst):
            shutil.copy2(p, dst)
        tmp = p + ".tmp"
        with open(tmp, "wb") as f:
            f.write(text[k].encode(enc))
        os.replace(tmp, p)
    print("written; backup in", BK)


if __name__ == "__main__":
    main("--apply" in sys.argv)
