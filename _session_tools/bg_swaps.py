"""Bodyguard swaps, user rulings 2026-12-08.

- Europa: European Knights Guard is rebuilt as a copy of Europa Knights (type name kept, general_unit kept);
  European Guard loses general_unit and its arrival slots go to European Knights Guard.
- Anduin: new unit me_framsguard_bg = copy of me_framsguard (Framsguard) with general_unit, no_custom, anduin only;
  me_woodland_realm_axemen (Anduin Vale Axemen, a recruitable levy too) loses general_unit; the 4 starting Anduin
  generals in descr_strat move to the new unit.

python bg_swaps.py            dry run: checks and prints what would change
python bg_swaps.py --apply    writes, backup in SS6.3/_backup_bg_swaps_2026-12-08/
"""
import os, re, shutil, sys

MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(MOD, "data")
EDU = os.path.join(D, "export_descr_unit.txt")
STRAT = os.path.join(D, "world", "maps", "campaign", "imperial_campaign", "descr_strat.txt")
CSCRIPT = os.path.join(D, "world", "maps", "campaign", "imperial_campaign", "campaign_script.txt")
ARRIVALS = os.path.join(MOD, "script", "ss63", "arrivals_data.nut")
SORT = os.path.join(MOD, "script", "ss63", "army_sort_data.nut")
MODELDB = os.path.join(D, "unit_models", "battle_models.modeldb")
BACKUP = os.path.join(MOD, "_backup_bg_swaps_2026-12-08")
NEW = "me_framsguard_bg"


def rd(p):
    with open(p, "rb") as f:
        return f.read().decode("latin-1")


def wr(p, text):
    with open(p, "wb") as f:
        f.write(text.encode("latin-1"))


def blocks(text):
    """[(start, end, type)] of every EDU block; a block runs from its 'type' line to the next one"""
    starts = [m.start() for m in re.finditer(r"(?m)^type\s+", text)]
    out = []
    for i, s in enumerate(starts):
        e = starts[i + 1] if i + 1 < len(starts) else len(text)
        t = re.match(r"type\s+(.+?)\s*$", text[s:e], re.M).group(1)
        out.append((s, e, t))
    return out


def find(text, t):
    hits = [(s, e) for s, e, ty in blocks(text) if ty == t]
    assert len(hits) == 1, (t, len(hits))
    return hits[0]


def set_line(block, key, value):
    pat = re.compile(r"(?m)^%s[ \t]+.*?(?=\r?$)" % re.escape(key))
    assert len(pat.findall(block)) == 1, (key, block[:60])
    return pat.sub(lambda m: "%-16s %s" % (key, value), block, count=1)


def attrs(block):
    return [a.strip() for a in re.search(r"(?m)^attributes[ \t]+(.*?)\r?$", block).group(1).split(",") if a.strip()]


def copy_as(src_block, new_type, add, owners, note):
    b = re.sub(r"(?m)^type[ \t]+.*?(?=\r?$)", "type             " + new_type, src_block, count=1)
    b = re.sub(r"(?m)^(dictionary[ \t]+\S+).*?(?=\r?$)", lambda m: m.group(1) + "      ; " + note, b, count=1)
    a = attrs(b)
    for x in add:
        if x not in a:
            a.append(x)
    b = set_line(b, "attributes", ", ".join(a))
    return set_line(b, "ownership", ", ".join(owners))


def drop_attr(block, attr):
    a = attrs(block)
    assert attr in a, (attr, a)
    return set_line(block, "attributes", ", ".join(x for x in a if x != attr))


def main(apply):
    edu = rd(EDU)
    # Europa
    s, e = find(edu, "Europa Knights")
    knights = edu[s:e]
    s, e = find(edu, "European Knights Guard")
    old_guard_attrs = attrs(edu[s:e])
    new_kg = copy_as(knights, "European Knights Guard", ["general_unit"], ["europa"],
                     "Europa Knights as Europa's general bodyguard, 2026-12-08")
    edu = edu[:s] + new_kg + edu[e:]
    s, e = find(edu, "European Guard")
    edu = edu[:s] + drop_attr(edu[s:e], "general_unit") + edu[e:]
    # Anduin
    s, e = find(edu, "me_woodland_realm_axemen")
    edu = edu[:s] + drop_attr(edu[s:e], "general_unit") + edu[e:]
    s, e = find(edu, "me_framsguard")
    fg = edu[s:e]
    assert not any(t == NEW for _s, _e, t in blocks(edu)), NEW + " exists already"
    bg = copy_as(fg, NEW, ["general_unit", "no_custom"], ["anduin"], "Framsguard as Anduin's general bodyguard, 2026-12-08")
    edu = edu[:e] + bg + edu[e:]

    # model rows the owners need
    mdb = rd(MODELDB)
    for model, fac in (("eur_mailed_knights_france", "europa"),
                       (re.search(r"(?m)^soldier[ \t]+([^,\s]+)", fg).group(1), "anduin")):
        i = mdb.find(" " + model + " \r\n")
        assert i >= 0, model
        j = mdb.find("\r\n1 1 \r\n", i + len(model) + 10)          # start of the next model entry
        entry = mdb[i:j if j > 0 else len(mdb)]
        assert re.search(r"\r\n\d+ %s \r\n" % fac, entry), (model, fac)

    # who still gets the general flag
    gen_owned = {}
    for s2, e2, t in blocks(edu):
        b = edu[s2:e2]
        if "general_unit" in attrs(b):
            for o in re.search(r"(?m)^ownership[ \t]+(.*?)\r?$", b).group(1).split(","):
                gen_owned.setdefault(o.strip(), []).append(t)
    print("europa general units:", gen_owned.get("europa"))
    print("anduin general units:", gen_owned.get("anduin"))
    assert gen_owned.get("europa") == ["European Knights Guard"] and gen_owned.get("anduin") == [NEW]

    strat = rd(STRAT)
    n_strat = len(re.findall(r"(?m)^(\s*unit\s+)me_woodland_realm_axemen(\s)", strat))
    strat = re.sub(r"(?m)^(\s*unit\s+)me_woodland_realm_axemen(\s)", lambda m: m.group(1) + NEW + m.group(2), strat)
    arr = rd(ARRIVALS)
    n_arr = arr.count('"European Guard"')
    arr = arr.replace('"European Guard"', '"European Knights Guard"')
    cs = rd(CSCRIPT)
    n_cs = len(re.findall(r"(?m)^(;\s*unit\s+)European Guard(\s)", cs))
    cs = re.sub(r"(?m)^(;\s*unit\s+)European Guard(\s)", lambda m: m.group(1) + "European Knights Guard" + m.group(2), cs)
    sort = rd(SORT)
    m = re.search(r'(?m)^(\s*)\["me_framsguard"\] = (\d+),(\r?)$', sort)
    assert m and '["%s"]' % NEW not in sort
    sort = sort[:m.end()] + "\n" + '%s["%s"] = %s,%s' % (m.group(1), NEW, m.group(2), m.group(3)) + sort[m.end():]

    print("European Knights Guard: model %s -> eur_mailed_knights_france; attributes were %s"
          % ("eu_demi_lancers_aragon", ", ".join(old_guard_attrs)))
    print("descr_strat generals moved: %d; arrivals slots: %d; campaign_script comments: %d" % (n_strat, n_arr, n_cs))
    assert n_strat == 4 and n_arr > 0
    if not apply:
        print("dry run, nothing written")
        return
    os.makedirs(BACKUP, exist_ok=True)
    for p in (EDU, STRAT, CSCRIPT, ARRIVALS, SORT):
        shutil.copy2(p, os.path.join(BACKUP, os.path.basename(p)))
    wr(EDU, edu)
    wr(STRAT, strat)
    wr(CSCRIPT, cs)
    wr(ARRIVALS, arr)
    wr(SORT, sort)
    print("written; backup", BACKUP)


if __name__ == "__main__":
    main("--apply" in sys.argv)
