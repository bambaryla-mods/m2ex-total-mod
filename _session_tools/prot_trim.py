"""Limited Commonwealth rosters for the 17 Middle-earth protectorates (user 2026-12-18: "the protectorates should have a
limited roster for CW, not just everything"): one unit per role and tier, one gun, one artillery piece, no general's
bodyguard. KEEP = the hand-picked units; everything else the Commonwealth recruits there is cut.

APPLIED 2026-12-18 (user: "yeah that works"). prot_trim_cut.json holds what was cut; me_prot_roster.py reads it, so a re-run
of the protectorate tools does not bring those units back.

python prot_trim.py           checks the live files against the picks
python prot_trim.py --apply   cuts whatever is still there (backup: data/_backup_prot_trim_2026-12-18/): the recruit lines
                              and their stored copy, the Commonwealth's ownership, the upgrade table, and the one unit only
                              the Commonwealth had (DELETE). Then re-run gen_agreement_data, gen_recruit_filter,
                              gen_research_data and gen_army_sort, each with --apply.
To bring a unit back: move it from prot_trim_cut.json to KEEP, then me_build/me_protectorates.py and castle_keep.py.
"""
import collections, json, os, re, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "unit_models"), os.path.join(HERE, "me_build")]
DATA = os.path.join(HERE, "..", "data")
DOC = os.path.join(HERE, "..", "docs", "PROTECTORATE_KEEP_CUT.md")

CUT_JSON = os.path.join(HERE, "prot_trim_cut.json")
EDB = os.path.join(DATA, "export_descr_buildings.txt")
EDU = os.path.join(DATA, "export_descr_unit.txt")
TXT = os.path.join(DATA, "text", "export_units.txt")
STORE = os.path.join(HERE, "castle_keep_lines.json")
MAN = os.path.join(HERE, "me_build", "me_protectorates_manifest.json")
UPGRADES = os.path.join(HERE, "..", "script", "ss63", "unit_upgrade_data.nut")
STATS = [os.path.join(HERE, "stat_generator", f) for f in ("baseline.json", "written.json")]
BACKUP = os.path.join(DATA, "_backup_prot_trim_2026-12-18")
DELETE = "cw_gondor_militia"          # a Commonwealth-only copy: nobody else recruits it, so it leaves the mod
RANK = {"militia": 0, "prof": 1, "elite": 2, "royal": 3}
OTHER = {"sword": "spear", "spear": "sword", "cav_missile": "cav"}     # an upgrade may change the weapon when it must

# Gondor, Arnor and Dol Amroth left on 2026-12-18: one Eneidain nation with seven units of its own (new_realms/recruit.py)
KEEP = {
    "eriador": ["Lumbermen", "me_watchmen_swordguard", "me_merchant_infantry", "me_helm_s_hammers", "Breeland Militia",
                "Greenway Sentries", "Woodland Hunters", "me_watchmen_bowguard", "me_gate_keepers", "Greenway Guards",
                "Mounted Dunedain", "Eriador Bandolet Infantry", "gun_eriador_cannon"],
    "rohan": ["me_peasant_militia", "Special Axemen", "me_guard_of_the_caves", "militia", "warriors", "Dismounted Royal Guard",
              "me_peasant_militia_archers", "archers", "me_guard_of_the_golden_hall", "aum Rohan Dismounted Royal Horsearcher",
              "rohan scouts", "rohan rider", "eorlingas", "Royal Guard", "Rohan Horsearchers", "me_the_red_shields_of_erkenbrand",
              "aum Rohan Royal Horsearcher", "Rohan Bandolet Infantry", "gun_rohan_cannon"],
    "dale": ["Rivermen", "Dale Swordmasters", "Barding Hird", "Watchmen", "me_dalian_billmen", "Rhovanion", "Dale Woodsmen",
             "Athala Rangers", "me_hearthguard", "Dale Yeomen", "Horseguards", "Earls", "Dale Bandolet Infantry", "gun_dale_cannon"],
    "anduin": ["me_woodman_warriors", "me_framsguard_dismounted_axemen", "me_beorning_spearmen", "me_woodman_hunters",
               "me_greenwood_foresters", "me_eotheod_cavalry", "me_eotheod_archers", "gun_anduin_arq", "gun_anduin_cannon"],
    "enedwaith": ["me_mochaini_touta", "Noble Swordsmen", "me_enedwaith_guardsmen", "me_faolan_borderguard", "me_liadan_spearmen",
                  "me_dubhshith_foresters", "me_mordag_skirmishers", "me_enedwaith_marksmen", "me_enedwaith_cavalry",
                  "me_fylani_herders", "me_fylani_war_wagons"],
    "lorien": ["me_lorien_sentries", "me_sentinels_of_cerin_amroth", "me_galadhrim_swordsmen", "Lorien Spear", "me_yavannas_chosen",
               "me_galadhrim_pikes", "Lorien Archer", "Lothlorien Ranger", "me_berio_i_ngelaidh", "me_hitherbin",
               "me_galadhrim_cavalry", "me_galadhrim_horsearcher", "gun_lorien_rifle", "gun_lorien_cannon"],
    "woodland": ["Silvan Sword", "Mirkwood Stalkers", "me_elvenking_s_zweiguard", "Galadhrim Heavy Swordsmen", "Silvan Spear",
                 "me_elder_council", "Galadhrim Heavy Spearmen", "Silvan Archer", "Mirkwood Rangers", "Mirkwood Nobles",
                 "Galadhrim Heavy Archers", "me_heavy_spear_stagriders", "me_elven_bow_stagriders", "Erynnor Riflemen",
                 "gun_woodland_cannon"],
    "dorwinion": ["me_lumbermen", "Thorn Bladesmen", "me_moriquendi_glademasters", "Vintner-Court Knights", "Regent Spearguard",
                  "Regent Axeguard", "Vineyard Bowmen", "Thorn Crossbowmen", "me_moriquendi_sentinels", "Thorn Riders",
                  "Vintner-Court Paladins", "Thorn Patrolers", "me_moriquendi_stalkers", "Thorn Riflemen", "gun_dorwinion_cannon"],
    "imladris": ["aum Eldar Shieldsword", "Elven Smiths", "Elf Spear", "rivendell spearmen", "Elf Archer2", "me_noldorin_archers",
                 "me_amanyar_riders", "Eldar Cavalry", "Imladris Riders", "Eldar Riflemen", "gun_imladris_cannon"],
    "erebor": ["Erebor Infantry", "Iron Guard", "Axemen of Erebor", "Dwarven Halberdmen", "me_iron_pikemen", "Kings Axes",
               "Kings Shields", "me_iron_crossbowmen", "Kings Warriors", "me_king_s_war_goat_spearguard", "Erebor Mortar"],
    "khazad_dum": ["Khazad Sentries", "First Legion", "Balins Guard", "Khazad-dum Guardians", "Legion Deeping Guard",
                   "Legion Shieldguard", "Hithaeglir Beast Hunters", "me_legion_crossbows", "me_khazad_war_goat_spearguard",
                   "Khazad-dum Mortar"],
    # Foreign Legion nations added 2026-12-23 (legion_nations.py writes their lines; the cuts are in prot_trim_cut.json)
    "lindon": ["me_lindar_guards", "me_sindar_axemen", "me_falas_lords", "me_eregion_warriors", "me_lindon_longspears",
               "me_sindar_spearmen", "me_heavy_falathrim_spears", "me_lindar_bowmen", "me_sindar_archers",
               "me_heavy_falathrim_archers", "me_heavy_falathrim_skirmishers", "me_lindon_chariot", "gun_lindon_rifle",
               "gun_lindon_cannon"],
    "alpenluin": ["Ered Luin Militia", "Firebeard Warriors", "Gabilgathol Guard", "Dragonslayers", "me_gabilgathol_pikemen",
                  "Longbeard Phalanx", "Dwarven Travellers", "Longbeard Crossbows", "me_buzradum_ziraknazg",
                  "me_eredluin_boar_riders", "Ered Luin Mortar"],
    "numeriil": ["tw_yrch_stompers", "tw_republican_guard", "num_mil_spearmen", "num_sol_halberdiers",
                 "tw_republican_guard_pikemen", "num_mil_crossbowmen", "num_sol_crossbowmen", "tw_republican_guard_archers",
                 "num_mil_light_cavalry", "tw_yrch_stomper_plate_cavalry", "tw_republican_guard_lancers"],
    "sudmerigo": ["tw_cascadian_legion_swordsmen", "tw_orc_ref_berserkers", "tw_ondonti_remnant_infantry",
                  "tw_cascadian_legion_phalanx", "sud_elf_spearmen", "tw_ondonti_remnant_guards",
                  "tw_cascadian_legion_archers", "sud_elf_archers", "tw_ondonti_remnant_crossbowmen",
                  "tw_cascadian_legion_cavalry", "sud_orc_cavalry", "tw_ondonti_knights"],
}
# pikes and spears that the stat tables file under swords
SPEARS = {"me_farmhand_pikemen", "Tribal Pikemen", "me_amanyar_pikes", "me_elderinwe_tirno", "Stonefoot Spearmen", "Thorn Guard",
          "Vineyard Levies", "me_moriquendi_protectors", "me_framsguard_dismounted_spearmen",
          # two-handed axes picked for the halberd slot; class heavy since 2026-12-20 (no "[spearmen]" label), so now under swords
          "Regent Axeguard", "Kings Axes", "Legion Deeping Guard"}
BODYGUARDS = {"Dismounted Bodyguards", "me_boromir_s_company"}
TITLE = {"eriador": "Eriador", "rohan": "Rohan", "dale": "Dale", "anduin": "Anduin Vale",
         "enedwaith": "Enedwaith", "lorien": "Galadhrim (Lórien)", "woodland": "Sindar (Woodland)", "dorwinion": "Thorns (Dorwinion)",
         "imladris": "Eldar (Imladris)", "erebor": "Norgebor (Erebor)", "khazad_dum": "Lacon-Um (Khazad-dûm)",
         "lindon": "Lindon", "alpenluin": "Altishar-Luin", "numeriil": "Numeriil", "sudmerigo": "Sudmerigo"}
TIERS = {"militia": "militia", "prof": "professional", "elite": "elite", "royal": "royal"}
ROLES = {"sword": "Swords, axes", "spear": "Spears, halberds", "shooter": "Bows, crossbows", "cav": "Cavalry",
         "cav_missile": "Mounted missiles", "gun": "Guns", "siege": "Artillery", "general": "Bodyguards"}


def slot(t, row):
    if t in BODYGUARDS:
        return ("general",)
    r = "spear" if t in SPEARS else row.get("role") or "siege"
    r = {"bow": "shooter", "xbow": "shooter", "halberd": "spear"}.get(r, r)
    return (r,) if r in ("siege", "gun") else (r, row["tier"])


def rosters(edb):
    """{protectorate: [units the Commonwealth recruits there]}"""
    out = collections.defaultdict(dict)
    for l in edb.splitlines():
        m = re.match(r'\s*recruit_pool\s+"([^"]+)".*?factions\s*\{([^}]*)\}(.*)', l)
        if m and "commonwealth" in m[2]:
            for n in re.findall(r"(?<!not )hidden_resource prot_(\w+)", m[3]):
                out[n][m[1]] = 1
    return {n: list(u) for n, u in out.items()}


def load():
    from tier_rebalance import table as T
    with open(os.path.join(DATA, "export_descr_buildings.txt"), encoding="latin-1") as f:
        return rosters(f.read()), T.build_live()


def check(now, rows):
    """[problem]: every pick is recruited today, and every slot of every protectorate keeps exactly one"""
    bad = []
    for n, keep in KEEP.items():
        bad += [(n, t, "not recruited there") for t in keep if t not in now[n]]
        have = collections.Counter(slot(t, rows[t]) for t in keep)
        for s in {slot(t, rows[t]) for t in now[n]}:
            if have[s] != (s != ("general",)):
                bad.append((n, s, "%d kept" % have[s]))
    return bad


def cut_units():
    with open(CUT_JSON, encoding="utf-8") as f:
        return {t for ts in json.load(f).values() for t in ts}


def rd(p, enc="latin-1"):
    with open(p, encoding=enc, newline="") as f:
        return f.read()


def wr(p, s, enc="latin-1"):
    with open(p, "w", encoding=enc, newline="") as f:
        f.write(s)


def next_unit(t, rows):
    """the unit `t` becomes: its protectorate's next tier up in the same role, else in the neighbouring one"""
    mates = next(k for k in KEEP.values() if t in k)
    me = slot(t, rows[t])
    if len(me) < 2:
        return None
    for role in (me[0], OTHER.get(me[0])):
        up = [(RANK[slot(u, rows[u])[1]], u) for u in mates if slot(u, rows[u])[0] == role]
        up = [x for x in up if x[0] > RANK[me[1]]]
        if up:
            return min(up)[1]
    return None


def upgrades(text, cut, rows, edb):
    """unit_upgrade_data.nut without the cut units; links of the units that stay lead up a tier inside their people"""
    nl = "\r\n" if "\r\n" in text else "\n"
    text = text.replace("\r\n", "\n")
    ours = {t for k in KEEP.values() for t in k}
    key = lambda l: re.match(r'    "([^"]+)" : ', l).group(1)
    span = lambda s: re.search(r"(?ms)^  %s = \{\n(.*?)^  \}" % s, text)
    rep = {"gone": [], "moved": [], "dropped": []}

    def rewrite(sec, fn):
        nonlocal text
        m = span(sec)
        text = text[:m.start(1)] + "".join(x + "\n" for x in (fn(l) for l in m.group(1).splitlines()) if x) + text[m.end(1):]

    def link(l):
        t, to = re.match(r'    "([^"]+)" : "([^"]+)"', l).groups()
        if t in cut:
            rep["gone"].append(t)
            return None
        if t not in ours or (to in ours and len(slot(t, rows[t])) > 1 and len(slot(to, rows[to])) > 1
                             and RANK[rows[to]["tier"]] > RANK[rows[t]["tier"]]):
            return l
        if t in ours and len(slot(t, rows[t])) < 2 and to in ours:
            return l
        new = next_unit(t, rows)
        rep["moved" if new else "dropped"].append((t, to, new))
        return '    "%s" : "%s"' % (t, new) if new else None

    rewrite("next", link)
    for sec in ("cost", "family", "gate"):
        rewrite(sec, lambda l: None if key(l) in cut else l)
    rewrite("tier", lambda l: None if key(l) in cut else
            '    "%s" : "%s"' % (key(l), rows[key(l)]["tier"]) if key(l) in ours and rows[key(l)].get("tier") else l)
    # the gate of every target: the escalation events all its Commonwealth recruit lines wait for
    targets = set(re.findall(r'(?m)^    "[^"]+" : "([^"]+)"', span("next").group(1))) & ours
    have = {key(l) for l in span("gate").group(1).splitlines()}
    add = []
    for t in sorted(targets - have):
        esc = {tuple(sorted(set(re.findall(r"event_counter (ESC_\w+) 1", l)))) for l in edb.splitlines()
               if l.lstrip().startswith('recruit_pool "%s"' % t) and "commonwealth" in l}
        if esc and () not in esc:
            add.append('    "%s" : [%s]\n' % (t, ", ".join("[%s]" % ", ".join('"%s"' % e for e in x) for x in sorted(esc))))
    m = span("gate")
    text = text[:m.end(1)] + "".join(add) + text[m.end(1):]
    return text.replace("\n", nl), rep


def apply(write):
    from tier_rebalance import table as T
    edb, rows = rd(EDB), T.build_live()
    now = rosters(edb)
    if os.path.exists(CUT_JSON):
        with open(CUT_JSON, encoding="utf-8") as f:
            cut = json.load(f)
    else:
        cut = {n: sorted(t for t in now[n] if t not in KEEP[n]) for n in KEEP}
    gone = {t for ts in cut.values() for t in ts}
    out = {}
    unit = lambda l: re.match(r'\s*recruit_pool\s+"([^"]+)"', l)
    ours = lambda l: unit(l) and unit(l).group(1) in gone and re.search(r"factions \{ commonwealth, \}", l) and "hidden_resource prot_" in l
    lines = edb.splitlines(keepends=True)
    keep = [l for l in lines if not ours(l)]
    out[EDB] = ("".join(keep), "latin-1")
    store = json.loads(rd(STORE))
    left = [r for r in store if r["unit"] not in gone]
    out[STORE] = (json.dumps(left, indent=0).replace("\n", "\r\n" if "\r\n" in rd(STORE) else "\n"), "latin-1")
    edu, owned = rd(EDU), 0
    blocks = re.split(r"(?m)^(?=type[ \t])", edu)
    for i, b in enumerate(blocks):
        m = re.match(r"type[ \t]+([^;\r\n]+?)[ \t]*(?:;[^\r\n]*)?\r?\n", b)
        if not m or m.group(1) not in gone:
            continue
        if m.group(1) == DELETE:
            blocks[i] = ""
            continue
        o = re.search(r"(?m)^ownership[ \t]+([^;\r\n]*)", b)
        own = [x.strip() for x in o.group(1).split(",") if x.strip()]
        if "commonwealth" in own:
            assert len(own) > 1, m.group(1)
            blocks[i] = b[:o.start(1)] + ", ".join(x for x in own if x != "commonwealth") + b[o.end(1):]
            owned += 1
    out[EDU] = ("".join(blocks), "latin-1")
    txt = rd(TXT, "utf-16")
    out[TXT] = (re.sub(r"(?m)^\{%s(?:_descr|_descr_short)?\}[^\r\n]*\r?\n" % DELETE, "", txt), "utf-16")
    man = json.loads(rd(MAN, "utf-8"))
    man["owned_added"] = [t for t in man["owned_added"] if t not in gone]
    out[MAN] = (json.dumps(man, indent=1, ensure_ascii=False).replace("\n", "\r\n" if "\r\n" in rd(MAN, "utf-8") else "\n"), "utf-8")
    new, rep = upgrades(rd(UPGRADES, "utf-8"), gone, rows, out[EDB][0])
    out[UPGRADES] = (new, "utf-8")
    for p in STATS:
        s = rd(p, "utf-8")
        d = json.loads(s)
        for part in d.values():
            part.pop(DELETE, None)
        out[p] = (json.dumps(d, indent=1, sort_keys=False).replace("\n", "\r\n" if "\r\n" in s else "\n"), "utf-8")
    print("recruit lines cut %d, stored lines %d, ownership %d, upgrades gone %d, moved %d, dropped %d" % (
        len(lines) - len(keep), len(store) - len(left), owned, len(rep["gone"]), len(rep["moved"]), len(rep["dropped"])))
    for k in ("moved", "dropped"):
        for t, to, n in rep[k]:
            print("  %s: %s -> %s  (was %s)" % (k, rows[t]["name"], rows[n]["name"] if n else "-", rows[to]["name"]))
    cards = [os.path.join(DATA, "ui", "units", "commonwealth", "#%s.tga" % DELETE),
             os.path.join(DATA, "ui", "unit_info", "commonwealth", "%s_info.tga" % DELETE)]
    if not write:
        return out
    os.makedirs(BACKUP, exist_ok=True)
    for p in list(out) + [c for c in cards if os.path.exists(c)]:
        if not os.path.exists(os.path.join(BACKUP, os.path.basename(p))):
            shutil.copy2(p, BACKUP)
    wr(CUT_JSON, json.dumps(cut, indent=1, ensure_ascii=False) + "\n", "utf-8")
    for p, (s, enc) in out.items():
        wr(p, s, enc)
    for c in cards + [TXT + ".strings.bin"]:
        if os.path.exists(c):
            os.remove(c)
    return out


def document(now, rows):
    name = lambda t: rows[t]["name"]
    order = lambda s: (list(ROLES).index(s[0]), list(TIERS).index(s[1]) if len(s) > 1 else 0)
    total, kept = sum(len(now[n]) for n in KEEP), sum(map(len, KEEP.values()))
    out = ["# Commonwealth rosters of the Middle-earth protectorates: keep and cut", "",
           "Proposal, 2026-12-18. No game file has been changed.", "",
           "Each protectorate keeps one unit per role and tier, one gun unit, one artillery piece and no general's bodyguard. "
           "%d of %d units stay, %d go. A cut unit leaves the Commonwealth's recruitment only: its own faction keeps it. "
           "Dol Amroth's Gondor Militia belongs to the Commonwealth alone, so it would leave the mod."
           % (kept, total, total - kept), "",
           "To change a pick, name the protectorate and the two units to swap."]
    for n, keep in KEEP.items():
        out += ["", "## %s: %d -> %d" % (TITLE[n], len(now[n]), len(keep)), "", "| Slot | Keep | Cut |", "|---|---|---|"]
        g = collections.defaultdict(list)
        for t in now[n]:
            g[slot(t, rows[t])].append(t)
        for s in sorted(g, key=order):
            label = ROLES[s[0]] + (", " + TIERS[s[1]] if len(s) > 1 else "")
            out.append("| %s | %s | %s |" % (label, ", ".join(name(t) for t in g[s] if t in keep),
                                             ", ".join(sorted(name(t) for t in g[s] if t not in keep))))
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    if "--apply" in sys.argv or "--dry" in sys.argv:
        apply("--apply" in sys.argv)
    else:
        now, rows = load()
        bad = check(now, rows) + [(n, t, "still recruited") for n in KEEP for t in now[n] if t not in KEEP[n]]
        print("\n".join(map(str, bad)) or "ok: %d units in %d protectorates" % (sum(map(len, KEEP.values())), len(KEEP)))
        sys.exit(1 if bad else 0)
