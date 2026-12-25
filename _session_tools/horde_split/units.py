"""Area `units`: who owns and recruits each evil unit.
- EDU ownership: the family's faction(s) replace `forest` / `undead`; units the split does not know (ships) keep the
  template and gain the new factions of its kind.
- EDB recruit lines `requires factions { forest, }` / `{ undead, }` -> the unit's recruiting factions.
- general units: each new faction gets one (GENERAL); a faction listed in GENERAL_ONLY owns that unit without a
  recruit line (it only appears as its generals' bodyguard).
plan/unplan are exact inverses (tested)."""
import os, re
from . import common as C

EDU = os.path.join(C.SD, "export_descr_unit.txt")
EDB = os.path.join(C.SD, "export_descr_buildings.txt")
DEAD_SHARED = ["ironbound", "marshknights", "drowned", "cairndead", "deadelves"]

# unit type -> factions that OWN and RECRUIT it
FAMILY = {}
def _fam(f, *types):
    for t in types:
        FAMILY.setdefault(t, []).append(f)

_fam("forest", "Ungor Herd", "Ungor Spearmen", "Ungor Raiders", "Gor Herd", "Gor Shieldbearers", "Bestigor Herd",
     "Chieftain Bodyguard", "Minotaurs", "Centigors", "Centigor Raiders", "bt_dryads", "bt_tree_kin",
     "pit_lords")
_fam("ratswarm", "bt_skavenslaves", "bt_skavenslave_spears", "bt_skavenslave_slingers", "tw_armored_trolls",
     "tuskarr_longtusks")
_fam("ratclans", "bt_clanrats", "bt_clanrat_spears", "bt_warlords_guard", "bt_rat_ogres")
_fam("marshkin", "tw_argonian_lumbermen", "tw_argonian_swordsmen", "tw_daedroths",
     "hs_marsh_lumber_swords", "hs_marsh_lumber_spears", "hs_marsh_lumber_bows",
     "hs_marsh_sword_axes", "hs_marsh_sword_spears", "hs_marsh_sword_bows")
_fam("lizards", "bt_skink_cohort", "bt_kroxigors", "hs_skink_spears", "hs_skink_warriors")
_fam("saurians", "bt_saurus", "bt_saurus_spears", "bt_saurus_scar_veterans", "bt_cold_one_riders", "bt_carnosaur",
     "bt_stegadon")
_fam("undead", "Tomb Skeleton Warriors", "Tomb Skeleton Spearmen", "Tomb Skeleton Archers", "Tomb Guard",
     "Tomb Guard Halberdiers", "Tomb Mummies", "Tomb Ushabti", "Tomb Scorpion Legion", "Tomb Ushabti Great Bows",
     "Tomb Skeleton Horsemen", "Tomb Skeleton Horse Archers", "Tomb Royal Guard", "Tomb Skull Catapult",
     "Tomb Casket of Souls")
_fam("ironbound", "tw_thrafey_sentinels", "tw_khulari_landsknechts", "tw_montalion_grave_company",
     "tw_garlythi_chosen", "tw_vraseth_blood_knights")
_fam("marshknights", "Undead Black Knights", "Undead Barded Black Knights", "Grail knights", "Grave guard",
     "Undead Grave Guard Greatswords", "Undead Grave Guard Halberdiers", "Undead Zombies", "Undead Crypt Ghouls",
     "Undead Wight Guard", "Vampire skeleton mount", "Vampire skeleton mount chaos",
     "mire_colossus")                                               # mire_colossus.py, user 2026-12-13
_fam("drowned", "Wreck Zombie Gunners", "Wreck Zombie Pistoleers", "Wreck Zombie Firewater Mob", "Wreck Deck Gunners",
     "Wreck Men o Bones", "Wreck Carronade", "Wreck Queen Bess")
# the Cairn Lords became the Drowned Lords and the barrows got Warcraft's frozen dwarves, golems and giants
# (barrow_batch.py, user 2026-12-13)
_fam("drowned", "Warrior of chaos of Nurgl", "hs_barrow_elite_swords", "hs_barrow_elite_axes", "hs_barrow_elite_spears",
     "hs_barrow_elite_xbows")
_fam("cairndead", "tw_draugr", "tw_draugr_archers", "tw_draugr_spearmen", "hs_barrow_axes", "barrow_dwarf_militia",
     "frostborn_scouts", "frostborn_crossbows", "frostborn_bear_riders", "iron_stoneguards", "iron_steelshapers",
     "icebound_wraiths", "barrow_trolls", "dark_iron_golems", "iron_golems", "frost_giants")
_fam("deadelves", "bt_high_elf_spears", "bt_high_elf_archers", "bt_druchii_nobles", "bt_bleakswords",
     "bt_har_ganeth_executioners", "bt_dreadspears", "bt_crypt_horrors", "hs_deadelf_riders")
# the Armoured Dead and the Drowned Fleet have plated skeletons of their own (plated_skeletons.py, user 2026-12-13)
# every dead domain, but only out of battles with orcs in them (orc_skeletons.py, user 2026-12-13)
for _f in DEAD_SHARED:
    _fam(_f, "orc_skeletons", "risen_elf_swords", "risen_elf_riders")
_fam("ironbound", "skel_soldiers", "skel_spearmen", "skel_horse_archers", "skel_archers")
_fam("drowned", "skel_soldiers", "skel_spearmen", "skel_horse_archers", "skel_archers", "drowned_ghouls")
_fam("deadelves", "qt_foot_knights", "brightwing_vindicators")       # undead_batch2.py, user 2026-12-13
for _t in ("Vampire skeleton", "Vampire skeleton spears", "Vampire skeleton archer", "Undead Skeleton Warriors",
           "Undead Skeleton Spearmen"):
    for _f in DEAD_SHARED:
        if _f not in ("ironbound", "drowned"):
            _fam(_f, _t)

# general unit of each faction (forest/undead keep theirs: Chieftain Bodyguard / Tomb Royal Guard)
GENERAL = {"ratswarm": "bt_warlords_guard", "ratclans": "bt_warlords_guard", "marshkin": "tw_argonian_swordsmen",
           "lizards": "bt_saurus_scar_veterans", "saurians": "bt_saurus_scar_veterans",
           "ironbound": "Undead Wight Guard", "marshknights": "Undead Wight Guard", "drowned": "Undead Wight Guard",
           "cairndead": "Undead Wight Guard", "deadelves": "Undead Wight Guard"}
GENERAL_ONLY = {}                       # unit -> factions owning it only as a bodyguard
for _f, _u in GENERAL.items():
    if _f not in FAMILY.get(_u, []):
        GENERAL_ONLY.setdefault(_u, []).append(_f)
GENERAL_FLAG = sorted({u for u in GENERAL.values()})   # units that must carry the general_unit attribute
ORIG_GENERAL = {"Undead Wight Guard"}                   # ... and those of them that already had it


def owners(t):
    """Factions owning type t after the split (recruiters + bodyguard-only), or None if the split does not know t."""
    if t not in FAMILY and t not in GENERAL_ONLY:
        return None
    out = list(FAMILY.get(t, []))
    for f in GENERAL_ONLY.get(t, []):
        if f not in out:
            out.append(f)
    return out


def _kind_new(tmpl):
    return [f for f in C.NEW if C.FACTIONS[f]["template"] == tmpl]


def _own_line(toks, t):
    new = owners(t)
    out = []
    for x in toks:
        if x in ("forest", "undead"):
            if new is None:
                out += [x] + [n for n in _kind_new(x) if n not in toks]
            else:
                out += [n for n in new if n not in out]
        elif x not in out:
            out.append(x)
    if new is not None:                                   # unit gains owners although no template was listed
        out += [n for n in new if n not in out]
    return out


def plan_edu(text):
    out = []
    for blk in re.split(r"(?m)^(?=type\s)", text):
        m = re.match(r"type\s+([^\r\n]+?)\s*\r?\n", blk)
        if not m:
            out.append(blk); continue
        t = m.group(1)
        om = re.search(r"(?m)^(ownership\s+)([^\r\n]*)", blk)
        if om:
            toks = [x.strip() for x in om.group(2).split(",") if x.strip()]
            if ("forest" in toks or "undead" in toks) and not any(x in C.NEW for x in toks):
                blk = blk[:om.start(2)] + ", ".join(_own_line(toks, t)) + blk[om.end(2):]
        if t in GENERAL_FLAG:
            am = re.search(r"(?m)^(attributes\s+)([^\r\n]*)", blk)
            if am and "general_unit" not in am.group(2):
                blk = blk[:am.end(2)] + ", general_unit" + blk[am.end(2):]
        out.append(blk)
    return "".join(out)


def unplan_edu(text):
    out = []
    for blk in re.split(r"(?m)^(?=type\s)", text):
        om = re.search(r"(?m)^(ownership\s+)([^\r\n]*)", blk)
        if om:
            toks = [x.strip() for x in om.group(2).split(",") if x.strip()]
            if any(x in C.NEW for x in toks):
                back = []
                for x in toks:
                    y = C.FACTIONS[x]["template"] if x in C.NEW else x
                    if y not in back:
                        back.append(y)
                blk = blk[:om.start(2)] + ", ".join(back) + blk[om.end(2):]
        m = re.match(r"type\s+([^\r\n]+?)\s*\r?\n", blk)
        if m and m.group(1) in GENERAL_FLAG and m.group(1) not in ORIG_GENERAL:
            blk = re.sub(r"(?m)^(attributes\s+[^\r\n]*?), general_unit", lambda q: q.group(1), blk, count=1)
        out.append(blk)
    return "".join(out)


def recruiters(t):
    return FAMILY.get(t)


def plan_edb(text):
    def fix(m):
        line = m.group(0)
        u = m.group(1)
        fac = m.group(2).strip()
        if fac not in ("forest,", "undead,"):
            return line
        rec = recruiters(u)
        if not rec:
            return line
        return line.replace("factions { %s }" % fac, "factions { %s }" % " ".join(f + "," for f in rec), 1)
    return re.sub(r'(?m)^[ \t]*recruit_pool "([^"]+)"[^\r\n]*?factions \{([^}]*)\}[^\r\n]*', fix, text)


def unplan_edb(text):
    def fix(m):
        line = m.group(0)
        toks = [x.strip() for x in m.group(2).replace(",", " ").split()]
        if not toks or not all(x in C.NEW or x in ("forest", "undead") for x in toks) or not any(x in C.NEW for x in toks):
            return line
        tmpl = C.FACTIONS[toks[0]]["template"]
        return line.replace("factions {%s}" % m.group(2), "factions { %s, }" % tmpl, 1)
    return re.sub(r'(?m)^[ \t]*recruit_pool "([^"]+)"[^\r\n]*?factions \{([^}]*)\}[^\r\n]*', fix, text)


def edu_owners(text):
    """type -> [owners] of the current EDU text."""
    out = {}
    for blk in re.split(r"(?m)^(?=type\s)", text):
        m = re.match(r"type\s+([^\r\n]+?)\s*\r?\n", blk)
        om = re.search(r"(?m)^ownership\s+([^\r\n]*)", blk)
        if m and om:
            out[m.group(1)] = [x.strip() for x in om.group(1).split(",") if x.strip()]
    return out


def _orig(path):
    bak = os.path.join(C.BACKUP, os.path.relpath(path, C.SS))
    return C.rd(bak if os.path.exists(bak) else path)


def apply(dry=False):
    res = []
    for path, fn in ((EDU, plan_edu), (EDB, plan_edb)):
        cur = C.rd(path)
        new = fn(cur)
        if dry:
            res.append(f"{os.path.basename(path)}: {'would change' if new != cur else 'unchanged'}"); continue
        if new != cur:
            C.backup(path); C.wr(path, new)
        res.append(f"{os.path.basename(path)}: applied")
    return "units: " + ", ".join(res)


def remove():
    for path, fn in ((EDU, unplan_edu), (EDB, unplan_edb)):
        cur = C.rd(path)
        new = fn(cur)
        if new != cur:
            C.wr(path, new)
    return "units: removed"
