"""Horde split area `newunits`: the 14 new family units (spec "Rosters and new units").

Models are built by unit_models/build_gunmen.py from newunit_recipes.json into data/unit_models/_Units/horde_split/
(manifest.json there); hs_deadelf_riders needs no build (the Dreadspear body on the skeleton horse's riding mount).
Each EDU block = the BODY unit's block (attributes, soldier, officers, mount) with the WEAPON template's class and
weapon lines; gear facts the stat generator reads (weapon sound, shield present) follow the model. Numbers are not
set here: tags + stat_generator --write own them. Recruited wherever the TWIN unit is (same family, same gates).
Cards: the body unit's card is copied as a placeholder into the template faction folder (forest / undead); the cards
area copies it on to the owner's folder and build_cards renders the real one.
plan_*/unplan_* are pure text functions (round-trip exact); apply()/remove() write files with backups.

Re-applying this area rebuilds the hs_ unit blocks from their body/weapon templates, which drops the numbers the stat
generator wrote: run `python -m stat_generator --write --force` afterwards (written.json would otherwise stop the write)."""
import os, re, json, shutil, sys
from . import common as C
from . import units as U

sys.path.insert(0, os.path.join(C.SS, "_session_tools", "unit_models"))
from modeldb import parse, emit  # noqa: E402

EDU = os.path.join(C.SD, "export_descr_unit.txt")
EDB = os.path.join(C.SD, "export_descr_buildings.txt")
TXT = os.path.join(C.SD, "text", "export_units.txt")
MODELDB = os.path.join(C.SD, "unit_models", "battle_models.modeldb")
BUILT = os.path.join(C.SD, "unit_models", "_Units", "horde_split", "manifest.json")

LUMBER, SWORDB = "tw_argonian_lumbermen", "tw_argonian_swordsmen"
NURGLE = "Warrior of chaos of Nurgl"


def _u(model, body, weapon, twin, name, desc, short, sound=None, sec_sound=None, shield=True):
    return dict(model=model, body=body, weapon=weapon, twin=twin, name=name, desc=desc, short=short,
                sound=sound, sec_sound=sec_sound, shield=shield)


UNITS = {
    "hs_marsh_lumber_swords": _u("hs_marsh_lumber_swords", LUMBER, SWORDB, LUMBER, "Marsh Kin Blades",
        "Marsh kin from the reed villages with a short blade each and nothing on their backs but their scales. They "
        "wade in where the water is deepest, and the first sign of them is often the last.",
        "Unarmoured marsh kin with blades.", sound="sword", shield=False),
    "hs_marsh_lumber_spears": _u("hs_marsh_lumber_spears", LUMBER, "tw_draugr_spearmen", LUMBER, "Marsh Kin Spears",
        "Fishing spears made long for war, carried by marsh kin with no armour at all. Few in the marshes own "
        "anything better, and few need to.",
        "Unarmoured marsh kin with spears.", shield=False),
    "hs_marsh_lumber_bows": _u("hs_marsh_lumber_bows", LUMBER, "tw_draugr_archers", LUMBER, "Marsh Kin Bows",
        "Marsh kin hunters with short bows strung for the reeds. They shoot from the water and are gone before "
        "the arrows are found.",
        "Unarmoured marsh kin archers.", shield=False),
    "hs_marsh_sword_axes": _u("hs_marsh_sword_axes", SWORDB, LUMBER, SWORDB, "Scale-Clad Axemen",
        "Warriors of the marsh kin in plates of hardened scale, swinging long axes taken from the beastfolk of the "
        "deep woods. They fight in the front rank of every raid.",
        "Armoured marsh kin with great axes.", sound="axe", shield=False),
    "hs_marsh_sword_spears": _u("hs_marsh_sword_spears", SWORDB, "tw_draugr_spearmen", SWORDB, "Scale-Clad Spearmen",
        "Marsh kin in scale plates with spear and buckler: the steady line of a raid, holding the bank while the "
        "rest come out of the water.",
        "Armoured marsh kin with spears and bucklers."),
    "hs_marsh_sword_bows": _u("hs_marsh_sword_bows", SWORDB, "tw_draugr_archers", SWORDB, "Scale-Clad Archers",
        "Marsh kin archers in scale plates, with a blade for when the reeds give out.",
        "Armoured marsh kin archers with blades.", sec_sound="sword", shield=False),
    "hs_barrow_axes": _u("hs_barrow_axes", "tw_draugr", "tw_draugr", "tw_draugr", "Barrow Axemen",
        "The barrow dead in their old mail, each with the axe he was buried with and a shield gone grey with frost. "
        "They come out of the cairns of the far north when the snow lies longest.",
        "Mailed barrow dead with axes and shields.", sound="axe"),
    "hs_barrow_elite_swords": _u("hs_barrow_elite_swords", NURGLE, "tw_draugr", "tw_draugr", "Drowned Lord Swordsmen",
        "Captains and lords who went down with their ships, swollen inside plate the sea has eaten at for centuries. "
        "Their swords are notched and green, and still cut.",
        "Elite drowned dead in great plate, with swords.", sound="sword"),
    "hs_barrow_elite_axes": _u("hs_barrow_elite_axes", NURGLE, NURGLE, "tw_draugr", "Drowned Lord Axemen",
        "Lords of the Drowned Fleet with heavy axes made for cutting rigging and boarding nets. They cut through "
        "shields as well.",
        "Elite drowned dead in great plate, with axes.", sound="axe"),
    "hs_barrow_elite_spears": _u("hs_barrow_elite_spears", NURGLE, "tw_draugr_spearmen", "tw_draugr", "Drowned Lord Spearmen",
        "Lords of the Drowned Fleet with long spears. They come up the beach first and hold it while the rest of the "
        "dead wade ashore.",
        "Elite drowned dead in great plate, with spears."),
    "hs_barrow_elite_xbows": _u("hs_barrow_elite_xbows", NURGLE, "tw_thrafey_sentinels", "tw_draugr", "Drowned Lord Crossbows",
        "Lords of the Drowned Fleet with heavy crossbows, taken from the ships they sank. They keep their maces for "
        "whatever reaches them.",
        "Elite drowned dead with crossbows and maces.", sec_sound="mace", shield=False),
    "hs_skink_spears": _u("hs_skink_spears", "bt_skink_cohort", "bt_clanrat_spears", "bt_skink_cohort",
        "Lizardling Spears",
        "The small quick ones of the lizard hordes, with spears cut down to their size from the weapons of their "
        "great kin. They swarm out of the grass in hundreds.",
        "Light lizard warriors with spears and shields."),
    "hs_skink_warriors": _u("hs_skink_warriors", "bt_skink_cohort", "bt_saurus", "bt_skink_cohort",
        "Lizardling Warriors",
        "The small quick ones of the lizard hordes, carrying the axes of their great kin made small. What they lack "
        "in weight they make up in numbers.",
        "Light lizard warriors with axes and shields.", sound="axe"),
    "hs_deadelf_riders": _u("hs_deadelf_riders", "Tomb Skeleton Horsemen", "Tomb Skeleton Horsemen", "bt_dreadspears",
        "Dead Elf Riders",
        "Dead elven spearmen on the bones of their old horses, riding in silence in their dark plate. They were "
        "an army once, and they still ride like one.",
        "Undead elven cavalry with spears and shields."),
}
RIDER_SRC, RIDER_MOUNT = "bt_fabius_de_spearmen_ug0", "tomb_spear_rider"


# ---- EDU -----------------------------------------------------------------------------------------------------------
def _blocks(text):
    return re.split(r"(?m)^(?=type\s)", text)


def _block(text, t):
    for b in _blocks(text):
        m = re.match(r"type\s+([^\r\n]+?)\s*\r?\n", b)
        if m and m.group(1) == t:
            return b
    raise KeyError(t)


def _line(b, key):
    m = re.search(r"(?m)^%s\s[^\r\n]*" % re.escape(key), b)
    return m.group(0) if m else None


def _set_field(line, idx, val):
    head, rest = re.match(r"(\S+\s+)(.*)$", line).groups()
    f = [x.strip() for x in rest.split(",")]
    f[idx] = val
    return head + ", ".join(f)


def edu_block(text, t, u):
    b = _block(text, u["body"])
    w = _block(text, u["weapon"])
    b = re.sub(r"(?m)^type(\s+)[^\r\n]*", lambda m: f"type{m.group(1)}{t}", b, count=1)
    b = re.sub(r"(?m)^dictionary(\s+)[^\r\n]*", lambda m: f"dictionary{m.group(1)}{t}", b, count=1)
    b = re.sub(r"(?m)^(soldier\s+)[^,\r\n]+", lambda m: m.group(1) + u["model"], b, count=1)
    b = re.sub(r"(?m)^(armour_ug_models\s+)([^\r\n]*)",
               lambda m: m.group(1) + ", ".join([u["model"]] * len(m.group(2).split(","))), b, count=1)
    b = re.sub(r"(?m)^(ownership\s+)[^\r\n]*", lambda m: m.group(1) + ", ".join(U.FAMILY[t] + ["slave"]), b, count=1)
    b = re.sub(r"(?m)^(attributes\s+[^\r\n]*?),\s*general_unit", lambda m: m.group(1), b, count=1)
    # recruited, not hired: with mercenary_unit the game takes the card from ui/units/mercs and the merc texture
    b = re.sub(r"(?m)^(attributes\s+[^\r\n]*?),\s*mercenary_unit\b", lambda m: m.group(1), b, count=1)
    if u["weapon"] != u["body"]:
        for key in ("class", "stat_pri", "stat_pri_attr", "stat_sec", "stat_sec_attr"):
            src = _line(w, key)
            b = re.sub(r"(?m)^%s\s[^\r\n]*" % re.escape(key), lambda m: src, b, count=1)
    if u["sound"]:
        b = re.sub(r"(?m)^stat_pri\s[^\r\n]*", lambda m: _set_field(m.group(0), 8, u["sound"]), b, count=1)
    if u["sec_sound"]:
        b = re.sub(r"(?m)^stat_sec\s[^\r\n]*", lambda m: _set_field(m.group(0), 8, u["sec_sound"]), b, count=1)
    if not u["shield"]:
        b = re.sub(r"(?m)^stat_pri_armour\s[^\r\n]*", lambda m: _set_field(m.group(0), 2, "0"), b, count=1)
    nl = "\r\n" if "\r\n" in b else "\n"
    return b.rstrip("\r\n") + nl + nl


def unplan_edu(text):
    return "".join(b for b in _blocks(text) if not re.match(r"type\s+hs_\S+\s*\r?\n", b))


def _owned(text):
    """{hs_ type: (owned values, their raw lines)} of the hs_ units already in `text` - the stat generator's numbers"""
    from tier_rebalance import edu as E
    data = text.encode("latin-1")
    vals, raw = E.read_fields(data), E.read_raw(data)
    return {t: ({k: v for k, v in vals[t].items() if k in E.WRITABLE}, raw[t]) for t in vals if t in UNITS}


def plan_edu(text):
    """the hs_ blocks rebuilt from the recipes; the owned numbers a unit already has (written by the stat generator)
    are carried over, so a re-apply never flattens them back to the body unit's"""
    keep = _owned(text)
    base = unplan_edu(text)
    assert base.endswith("\n"), "EDU must end with a newline"
    out = base + "".join(edu_block(base, t, u) for t, u in UNITS.items())
    if not keep:
        return out
    from tier_rebalance import edu as E
    data = E.write_fields(out.encode("latin-1"), {t: v for t, (v, _r) in keep.items()})
    return E.restore_raw(data, {t: r for t, (_v, r) in keep.items()}).decode("latin-1")


# ---- EDB -----------------------------------------------------------------------------------------------------------
# existing family units with no recruit line of their own: they recruit where their twin does (review M4; the pre-split
# file has no line for them, so unplan_edb drops all of theirs)
EXTRA_TWINS = {NURGLE: "tw_draugr"}


# user 2026-12-13: the five Nurgle-bodied units (the Cairn Lords of the Barrow Dead until then) are the Drowned Fleet's elites.
# Their lines stay beside the draugr's, with the new owner and the rates of an elite; barrow_batch.py --sea moved the live files
SEA = [NURGLE, "hs_barrow_elite_swords", "hs_barrow_elite_axes", "hs_barrow_elite_spears", "hs_barrow_elite_xbows"]
SEA_TEXT = {NURGLE: ("Drowned Lords",
                     "The lords of the Drowned Fleet: bloated bodies in great plate, rusted shut, with an axe in hand. They "
                     "were admirals and kings once. The sea took their ships and gave them new ones.",
                     "Elite drowned dead in rusted great plate."),
            **{t: (UNITS[t]["name"], UNITS[t]["desc"], UNITS[t]["short"]) for t in SEA[1:]}}


def sea_line(l):
    """a draugr-like recruit line of a SEA unit -> the Drowned Fleet's, at an elite's rate (0.325 -> 0.13, two at most, evil
    50); the weak placeholder lines only change owner"""
    l = l.replace("{ cairndead, }", "{ drowned, }")
    m = re.match(r'([ \t]*recruit_pool "[^"]+"[ \t]+\d+[ \t]+)(0\.3\d+)([ \t]+)\d+([ \t]+)\d+(.*)', l, re.S)
    return f"{m[1]}{float(m[2]) * .4:.3g}{m[3]}2{m[4]}2{m[5].replace('evil 35', 'evil 50')}" if m else l


def unplan_edb(text):
    text = re.sub(r'(?m)^[ \t]*recruit_pool "hs_[^"]+"[^\r\n]*\r?\n', "", text)
    for t in EXTRA_TWINS:
        text = re.sub(r'(?m)^[ \t]*recruit_pool "%s"[^\r\n]*\r?\n' % re.escape(t), "", text)
    return text


def plan_edb(text):
    base = unplan_edb(text)
    twins = {}
    for t, u in UNITS.items():
        twins.setdefault(u["twin"], []).append(t)
    for t, twin in EXTRA_TWINS.items():
        twins.setdefault(twin, []).append(t)

    def add(m):
        line, eol = m.group(1), m.group(3)
        out = line + eol
        for t in twins.get(m.group(2), []):
            twin = line.replace(f'"{m.group(2)}"', f'"{t}"', 1)
            out += (sea_line(twin) if t in SEA else twin) + eol
        return out
    return re.sub(r'(?m)^([ \t]*recruit_pool "([^"]+)"[^\r\n]*)(\r?\n)', add, base)


# ---- text ----------------------------------------------------------------------------------------------------------
def unplan_text(text):
    return re.sub(r"(?m)^\{hs_[^}]*\}[^\r\n]*\r?\n", "", text)


def plan_text(text):
    base = unplan_text(text)
    nl = "\r\n" if "\r\n" in base else "\n"
    if not base.endswith(nl):
        base += nl
    lines = []
    for t, u in UNITS.items():
        lines += [f"{{{t}}}{u['name']}", f"{{{t}_descr}}{u['desc']}", f"{{{t}_descr_short}}{u['short']}"]
    return base + nl.join(lines) + nl


# ---- modeldb -------------------------------------------------------------------------------------------------------
def _models():
    return {u["model"] for u in UNITS.values()}


def unplan_modeldb(text):
    count, (c0, c1), E = parse(text)
    drop = [e for e in E if e["name"] in _models()]
    for e in sorted(drop, key=lambda e: e["span"][0], reverse=True):
        s0, s1 = e["span"]
        s1 += len(re.match(r"[ \t]*\r?\n?", text[s1:]).group(0))   # the entry's own line ending
        text = text[:s0] + text[s1:]
    if drop:
        count, (c0, c1), _ = parse(text)
        text = text[:c0] + str(count - len(drop)) + text[c1:]
    return text


def entries(E, owner_of):
    D = {e["name"].lower(): e for e in E}
    built = {m["name"]: m for m in json.load(open(BUILT, encoding="utf-8"))}
    out = []
    for t, u in UNITS.items():
        facs = U.FAMILY[t] + ["slave", "merc"]
        if t == "hs_deadelf_riders":
            src = D[RIDER_SRC.lower()]
            body, att, sprite = src["tex"][0][1:3], src["att"][0][1:3], src["tex"][0][3]
            mount = D[RIDER_MOUNT.lower()]["mounts"][0]
            lods = src["lods"]
        else:
            m = built[u["model"]]
            src = D[m["src_entry"].lower()]
            body, att, sprite, mount = m["body"], m["att"], m["sprite"], m["mount"]
            # one mesh at every distance of the source (its first one alone is 11 m, the sprite takes over behind it)
            lods = [(m["mesh"], d) for _, d in src["lods"]]
        out.append({"name": u["model"], "flag": src["flag"], "lods": lods,
                    "tex": [(f, body[0], body[1], sprite) for f in facs],
                    "att": [(f, att[0], att[1], 0) for f in facs],
                    "mounts": [mount], "torch": src["torch"]})
    return out


def plan_modeldb(text):
    base = unplan_modeldb(text)
    count, (c0, c1), E = parse(base)
    new = entries(E, None)
    assert base.endswith("\r\n"), "modeldb must end with CRLF"
    out = base[:c0] + str(count + len(new)) + base[c1:] + "".join(emit(e) for e in new)
    c2, _, E2 = parse(out)
    assert c2 == count + len(new) and len(E2) + 1 == c2
    return out


# ---- cards (placeholders) ------------------------------------------------------------------------------------------
UI = os.path.join(C.SD, "ui")


def card_paths(t):
    """(source, destination) card files: the body unit's card copied under the new dictionary, in the template
    faction folder of the owner (forest / undead), units + unit_info"""
    u = UNITS[t]
    body_dict = re.search(r"(?m)^dictionary\s+(\S+)", _block(C.rd(EDU), u["body"])).group(1)
    fac = C.FACTIONS[U.FAMILY[t][0]]["template"]
    out = []
    for sub, src_name, dst_name in (("units", f"#{body_dict}.tga", f"#{t}.tga"),
                                    ("unit_info", f"{body_dict}_info.tga", f"{t}_info.tga")):
        cands = [os.path.join(UI, sub, fac, src_name)] + [os.path.join(UI, sub, d, src_name)
                                                          for d in sorted(os.listdir(os.path.join(UI, sub)))]
        src = next((c for c in cands if os.path.exists(c)), None)
        assert src, (t, sub, src_name)
        out.append((src, os.path.join(UI, sub, fac, dst_name)))
    return out


# ---- area ----------------------------------------------------------------------------------------------------------
FILES = ((EDU, plan_edu, unplan_edu), (EDB, plan_edb, unplan_edb), (TXT, plan_text, unplan_text),
         (MODELDB, plan_modeldb, unplan_modeldb))


def apply(dry=False):
    res = []
    for path, plan, _ in FILES:
        cur = C.rd(path)
        new = plan(cur)
        if dry:
            res.append(f"{os.path.basename(path)}: {'would change' if new != cur else 'unchanged'}"); continue
        if new != cur:
            C.backup(path); C.wr(path, new)
        res.append(f"{os.path.basename(path)}: applied")
    man = C.load_manifest()
    made = man.get("newunits_cards", [])
    for t in UNITS:
        for src, dst in card_paths(t):
            if os.path.exists(dst):
                continue
            if not dry:
                shutil.copy2(src, dst)
                made.append(os.path.relpath(dst, C.SD))
    if not dry:
        man["newunits_cards"] = sorted(set(made)); C.save_manifest(man)
    return "newunits: " + ", ".join(res) + f", cards {len(made)}"


def remove():
    for path, _, unplan in FILES:
        cur = C.rd(path)
        new = unplan(cur)
        if new != cur:
            C.wr(path, new)
    man = C.load_manifest()
    for rel in man.pop("newunits_cards", []):
        p = os.path.join(C.SD, rel)
        if os.path.exists(p):
            os.remove(p)
    C.save_manifest(man)
    return "newunits: removed"
