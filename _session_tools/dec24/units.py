"""Units of the 2026-12-24 batch, after `python -m dec24.models --apply`. Safe to re-run.

    python -m dec24.units --apply     unit file, texts, recruit lines, upgrade chain, bodyguard grid, tags
    python -m dec24.units --stats     the stat generator's numbers for THIS batch's units only (a full --write would undo
                                      the troll prices edited by hand)
The Britonus professional tier on foot: two units on the Uhlans' men, two on the Mounted Cuirassiers'.
"""
import json, os, re, shutil, sys
from dec03.common import SD, SS, EDU, EDB, UNITS_TXT, MODDB, edu_block, edu_blocks, get_line, rd, set_line
from dec24.models import BACKUP

CFG = os.path.abspath(os.path.join(SS, "..", "Medieval2-GUI-Toolkit", "config"))
NUT = os.path.join(SS, "script", "ss63")
UPG = os.path.join(NUT, "unit_upgrade_data.nut")
GEN = os.path.join(SS, "_session_tools", "stat_generator")

LORE = ("Main force of the British Corps are the riflemen, and the entire formation is build around their safety and "
        "maximizing their efficiency. Serving in the Corps for two years straight grants the British citizenship.\\n\\n")
UHLAN = LORE + "When an Uhlan loses a horse and cannot replace it, he serves on foot. "
CUIR = LORE + ("After two years of service a man may choose to stay in the Corps and be trained as a cuirassier. Not every "
               "cuirassier rides: ")
# type: (unit it starts from, officers of, models, long text, short text, the militia unit it follows, the elite one after it)
NEW = {
    "Uhlan Spearmen": ("British Halberdmen", "Privateer Hussars", ["d24_uhlan_spear_0", "d24_uhlan_spear_1"],
                       UHLAN + "These men keep the lance's trade and hold cavalry off the riflemen with spears.",
                       "Professional Britonus spearmen, Uhlans on foot.", "British Halberdmen", "Noble Pikemen"),
    "Uhlan Crossbowmen": ("Scottish Crossbowmen", "Privateer Hussars", ["d24_uhlan_xbow_0", "d24_uhlan_xbow_1"],
                          UHLAN + "These men took up the crossbow and kept the sabre.",
                          "Professional Britonus crossbowmen, Uhlans on foot.", "British Empire archers", "Scottish Crossbowmen"),
    "Cuirassier Greatswords": ("Swordsmen of Empire Hv", "Cuirassiers", ["d24_cuir_twoh"],
                               CUIR + "these fight on foot in half-armour with two-handed swords.",
                               "Professional Britonus two-handers in half-armour.", None, "Greystokes Cuirassers"),
    "Cuirassier Handgunners": ("British Handgunners", "Cuirassiers", ["d24_cuir_gun"],
                               CUIR + "these stand beside the riflemen in half-armour, with a handgun and the sword.",
                               "Professional Britonus handgunners in half-armour.", "British Handgunners", "Greystokes Rifles"),
}
MODELS = {      # units that change their looks
    "Noble Spearmen": [f"d24_noble_guard_{i}" for i in range(3)],
    "Piechota": [f"d24_noble_bandolet_{i}" for i in range(3)],
    "Britonus Mounted Knights": ["d24_brit_rider_0", "d24_brit_rider_1"],
    "Noble Pikemen": ["d24_scot_pike", "Noble_Pikemen", "Noble_Pikemen_ug1"],
    "Scottish Crossbowmen": ["cwp_scot_crossbow", "d24_scot_xbow_1", "d24_scot_xbow_2"],
}
BATCH = [*NEW, *MODELS]
# armour and helmet per look, as the men they were taken from are tagged
_N = [("chainmail", "half"), ("scaled", "half"), ("plate", "full")]
_S = [("scaled", "full"), ("plate", "full"), ("advplate", "full")]
_U = [("none", "cap"), ("leather", "cap")]
_C = [("lamellar", "half")]
LOOKS = {"Noble Spearmen": _N, "Piechota": _N, "Noble Pikemen": _S, "Scottish Crossbowmen": _S,
         "Britonus Mounted Knights": [("scaled", "full"), ("lamellar", "full")],
         "Uhlan Spearmen": _U, "Uhlan Crossbowmen": _U, "Cuirassier Greatswords": _C, "Cuirassier Handgunners": _C}
KIND = {"homeland": "coast", "kind": "professional", "level": "professional", "nation": "British", "social": "soldier",
        "species": "commonwealth"}


def put(path, text, enc="latin-1"):
    with open(path + ".tmp", "w", encoding=enc, newline="") as f:
        f.write(text)
    os.replace(path + ".tmp", path)


def backup():
    os.makedirs(BACKUP, exist_ok=True)
    files = [EDU, EDB, UNITS_TXT, os.path.join(GEN, "written.json"), os.path.join(GEN, "baseline.json"),
             os.path.join(SD, "sounds", "events.dat"), os.path.join(SD, "sounds", "events.idx")]
    files += [os.path.join(CFG, f) for f in ("tags.json", "tag_prefill.json", "comments.json")]
    files += [os.path.join(NUT, f) for f in ("unit_upgrade_data.nut", "bodyguard_lines.nut", "army_sort_data.nut",
              "recruit_groups.nut", "research_groups.nut", "school_boon_data.nut", "outpost_data.nut")]
    for f in files:
        dst = os.path.join(BACKUP, os.path.basename(f))
        if not os.path.exists(dst):
            shutil.copy2(f, dst)


def unit_file():
    t = rd(EDU)
    models = {k.lower() for k in re.findall(r"(?m)^\d+ (\S+) *\r?$", rd(MODDB))}
    for unit, looks in MODELS.items():
        s, e = edu_block(t, unit)
        b = t[s:e]
        assert all(m.lower() in models for m in looks), looks
        if get_line(b, "armour_ug_models") == ", ".join(looks):
            continue
        first = int(get_line(b, "armour_ug_levels").split(",")[0])
        b = set_line(b, "soldier", ", ".join([looks[0]] + [x.strip() for x in get_line(b, "soldier").split(",")][1:]))
        b = set_line(b, "armour_ug_levels", ", ".join(str(first + i) for i in range(len(looks))))
        b = set_line(b, "armour_ug_models", ", ".join(looks))
        t = t[:s] + b + t[e:]
    have = {n for n, _, _ in edu_blocks(t)}
    for unit, (base, officers, looks, *_x) in NEW.items():
        if unit in have:
            continue
        assert all(m.lower() in models for m in looks), looks
        s, e = edu_block(t, base)
        b = re.sub(r"(?m)^;[^\r\n]*\r\n", "", t[s:e]).rstrip()
        os_, oe = edu_block(t, officers)
        own = re.findall(r"(?m)^officer[^\r\n]*", t[os_:oe])
        b = set_line(b, "type", unit)
        b = set_line(b, "dictionary", unit.replace(" ", "_"))
        sol = [x.strip() for x in get_line(b, "soldier").split(",")]
        b = set_line(b, "soldier", f"{looks[0]}, 65, {sol[2]}, {sol[3]}")
        b = re.sub(r"(?m)^officer[^\r\n]*\r\n", "", b)
        b = re.sub(r"(?m)^(soldier[^\r\n]*\r\n)", lambda m: m[1] + "".join(o.rstrip() + "\r\n" for o in own), b)
        arm = [x.strip() for x in get_line(b, "stat_pri_armour").split(",")]
        arm[2], arm[3] = "0", "metal" if officers == "Cuirassiers" else "leather"
        b = set_line(b, "stat_pri_armour", ", ".join(arm))
        b = set_line(b, "armour_ug_levels", ", ".join(str(2 + i) for i in range(len(looks))))
        b = set_line(b, "armour_ug_models", ", ".join(looks))
        t = t.rstrip() + "\r\n\r\n" + b + "\r\n"
    put(EDU, t.rstrip() + "\r\n\r\n")


def texts():
    t = rd(UNITS_TXT, "utf-16")
    assert t.count("{Noble_Spearmen}") == 1
    t = re.sub(r"\{Noble_Spearmen\}[^\r\n]*", "{Noble_Spearmen}Polonus Noble Guard", t)
    t = re.sub(r"Heavy spearmen in Polonus service, this were the holy guards in Papal service\.[^\r\n]*",
               "The household guard of the Polonus nobles, with spears and big shields.", t)
    for unit, (_b, _o, _l, long, short, *_x) in NEW.items():
        k = unit.replace(" ", "_")
        if "{" + k + "}" not in t:
            t = t.rstrip("\r\n") + f"\r\n{{{k}}}{unit}\r\n{{{k}_descr}}{long}\r\n{{{k}_descr_short}}{short}\r\n"
    put(UNITS_TXT, t, "utf-16")


def recruit():
    """beside every Riflemen line (12 levels of the town and castle barracks), with the pools of the other schools'
    professionals"""
    out, n = [], 0
    text = rd(EDB)
    rate = {"0.1": "0.25", "0.11": "0.275", "0.12": "0.3"}
    lines = [l for l in text.splitlines(True) if not any(f'recruit_pool "{u}"' in l for u in NEW)]
    for l in lines:
        out.append(l)
        m = re.match(r'(\s*recruit_pool )"Greystokes Rifles"(  1   )(\S+)(   )2(  \d+  requires .*school_britonus.*)region_cap(\s*)$', l)
        if m:
            n += 1
            out += [f'{m[1]}"{u}"{m[2]}{rate[m[3]]}{m[4]}3{m[5]}region_noncap{m[6]}' for u in NEW]
    assert n == 12, n
    put(EDB, "".join(out))


def upgrades():
    t = rd(UPG, "utf-8")

    def table(t, name):
        s = t.index(f"\r\n  {name} = {{") + 2
        return s, t.index("\r\n  }", s)

    def add(t, name, key, value):
        s, e = table(t, name)
        body = re.sub(r'\r\n    "%s" : [^\r\n]*' % re.escape(key), "", t[s:e])
        return t[:s] + body + f'\r\n    "{key}" : {value}' + t[e:]
    for unit, (*_x, before, after) in NEW.items():
        if before:
            s, e = table(t, "next")
            line = re.search(r'"%s" : "[^"]*"' % re.escape(before), t[s:e])
            assert line, before
            t = t[:s] + t[s:e].replace(line[0], f'"{before}" : "{unit}"') + t[e:]
        t = add(t, "next", unit, f'"{after}"')
        t = add(t, "cost", unit, 0)                     # refresh_upgrade_costs.py fills it
        t = add(t, "family", unit, '"british"')
        t = add(t, "tier", unit, '"prof"')
    put(UPG, t, "utf-8")


def tags():
    """new looks = their new men's tags. A guess where the user clicked nothing; the user's own armour clicks on the two
    Polonus units described the old looks and are replaced"""
    p = os.path.join(CFG, "tag_prefill.json")
    d = json.load(open(p, encoding="utf-8"))
    for u in BATCH:
        old = d["units"].get(u.lower(), KIND)
        new = {k: v for k, v in old.items() if not k.startswith(("armour", "helmet"))}
        for i, (a, h) in enumerate(LOOKS[u]):
            at = f"@{i}" if i else ""
            new["armour" + at], new["helmet" + at] = a, h
        d["units"][u.lower()] = dict(sorted(new.items()))
    put(p, json.dumps(d, indent=1, ensure_ascii=False), "utf-8")
    p = os.path.join(CFG, "tags.json")
    d = json.load(open(p, encoding="utf-8"))
    d["tags"] = [x for x in d["tags"] if not (x["source"] == "SS6.3" and x["type"] in LOOKS
                                              and x["group"].startswith(("armour", "helmet")))]
    put(p, json.dumps(d, indent=1, ensure_ascii=False), "utf-8")


def stats():
    from stat_generator import __main__ as M, baseline as BL, mercs as MC, prices, tables, write as W
    from tier_rebalance import edu as E
    assert not W.battle_applied()
    rule = prices.fit(E.read(M.VANILLA), tables.load())
    edu, mer = W._read(W.EDU_PATH), W._read(W.MERC_PATH)
    now, mnow = E.read_fields(edu), MC.read_costs(mer)
    base, written = BL.load(W.BASELINE), W._load_written()
    raw = E.read_raw(edu)
    BL.freeze(base, {u: now[u] for u in NEW}, {}, {u: raw[u] for u in NEW})
    BL.save(base, W.BASELINE)
    ch, mch, notes = W.changes(M.build(edu, base, rule)[0], base, rule, now)
    assert set(BATCH) <= set(ch), set(BATCH) - set(ch)
    ch = {u: ch[u] for u in BATCH}
    mch = {k: v for k, v in mch.items() if k in mnow and base["mercs"][k][0] in BATCH}
    for u in BATCH:
        print(u, {k: (now[u].get(k), v) for k, v in ch[u].items() if now[u].get(k) != v})
    W._replace(W.EDU_PATH, E.write_fields(edu, ch))
    W._replace(W.MERC_PATH, MC.write_costs(mer, mch))
    written["edu"].update(ch)
    written["mercs"].update(mch)
    W._save_json(W.WRITTEN, written)
    print(len(mch), "mercenary prices;", *[n for n in notes if n.split(":")[0] in BATCH], sep="\n  ")


def main(argv):
    if argv == ["--apply"]:
        backup()
        unit_file(); texts(); recruit(); upgrades(); tags()
        print("done:", len(NEW), "new units,", len(MODELS), "with new looks")
    elif argv == ["--stats"]:
        stats()
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
