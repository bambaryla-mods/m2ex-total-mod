"""A unit's fighting numbers from its tags and its gear: pure, no files.

facts (from the unit file, facts.py):
    pri / sec            melee weapon kind of the slot (weapon.csv), "" when the slot is a missile or empty
    pri_missile / sec_missile   missile kind (missile.csv), "" for a melee slot
    shield               none / small / large;  mount: mount.csv kind;  cavalry: bool
    levels               the unit's armour-level indexes that have their own model (0 first)
    faction              the unit's home faction;  school: the nation.csv row of the Commonwealth school a refugee
                         unit is recruited under ("" for everyone else)
tags: tags.effective() of the unit: armour, helmet (and armour@i / helmet@i), social, kind, level, homeland,
species, nation.

Every number comes with its breakdown in "why": [(label, value)] that sums to it.
"""
LIGHT = ("none", "leather")
HEAVY = ("lamellar", "halfplate", "plate", "advplate")
UNIT_ROWS = ("social", "kind", "level", "species", "nation", "homeland")
SPEC_UNIT = ("cav", "light_cav", "heavy_cav", "inf", "light_inf", "heavy_inf", "shooters")
#: missiles that leave a unit a melee unit for the class lines (tier_rebalance does the same): thrown and pistols
NOT_SHOOTING = ("javelin", "throwaxe", "bomb", "pistol")
FLOOR = {"atk": 1, "chg": 0, "arm": 0, "dfn": 0, "mor": 1}
BIG_BEAST = "Big Beast"


def _row(tb, table, value, required=True):
    rows = tb[table]
    if value in rows:
        return rows[value]
    if required:
        raise KeyError("%s %r is not in %s.csv" % (table, value, table))
    return None


def _gear(facts, tags):
    gear = {facts.get(k) for k in ("pri", "sec", "pri_missile", "sec_missile")} - {"", None}
    if facts.get("mount", "none") != "none":
        gear.add("mounted")
    if tags.get("armour") in LIGHT:
        gear.add("light")
    if tags.get("armour") in HEAVY:
        gear.add("heavy")
    return gear


def specs(tags, tb, gear):
    """[(label, row)] of the specialities of the unit's species and nation for one gear (weapon / missile kind,
    'mounted' or a unit class); both may apply and they stack."""
    out = []
    for who in (tags.get("species"), tags.get("nation")):
        row = tb.get("speciality", {}).get(who or "", {}).get(gear)
        if row:
            out.append(("speciality %s %s" % (who, gear), row))
    return out


def _classes(facts, tags):
    """the unit classes speciality.csv can lean on: cavalry or infantry, light (armour tag none / leather) or heavy,
    shooters = the main slot is shot (bow, crossbow, gun, sling: not thrown, not pistols). Light / heavy infantry
    are the foot that are not shooters."""
    cav = bool(facts.get("cavalry"))
    light = tags.get("armour") in LIGHT
    shooter = bool(facts.get("pri_missile")) and facts.get("pri_missile") not in NOT_SHOOTING
    out = {"cav" if cav else "inf"}
    if cav:
        out.add("light_cav" if light else "heavy_cav")
    elif not shooter:
        out.add("light_inf" if light else "heavy_inf")
    if shooter:
        out.add("shooters")
    return out


def class_rows(facts, tags, tb):
    return [r for c in SPEC_UNIT if c in _classes(facts, tags) for r in specs(tags, tb, c)]


def override_rows(facts, tags, tb):
    """[(label, row)] of override.csv rows for the unit's home faction and for its nation (both may apply); a row
    the nation row already copied through `like` is not added again"""
    row = tb["nation"].get(tags.get("nation") or "") or {}
    out, seen = [], set(row.get("liked_overrides", ()))
    for who in (facts.get("faction") or "", tags.get("nation") or ""):
        row = tb.get("override", {}).get(who)
        if row and who not in seen:
            seen.add(who)
            out.append(("override " + who, row))
    return out


def nation_rows(facts, tags, tb):
    """[(label, row)]: the nation row (likes resolved), and for a row that likes 'school' the unit's school row"""
    nation = tags.get("nation") or ""
    row = tb["nation"].get(nation)
    if row is None:
        return []
    out = [("nation " + nation, row)]
    school = facts.get("school") or ""
    if row.get("school") and school in tb["nation"]:
        out.append(("school " + school, tb["nation"][school]))
    return out


def unit_rows(facts, tags, tb):
    """[(label, row)] of the tag lines that apply to the whole unit, class specialities and the overrides last"""
    out = []
    for table in UNIT_ROWS:
        value = tags.get(table) or ""
        if table == "homeland":
            row = _row(tb, "homeland", value, required=False)
            if row is None or not (row.get("fits", set()) & _gear(facts, tags)):
                continue
        elif table == "nation":
            out += nation_rows(facts, tags, tb)
            continue
        else:
            row = _row(tb, table, value)
        out.append(("%s %s" % (table, value), row))
    out += class_rows(facts, tags, tb)
    out += override_rows(facts, tags, tb)
    return out


def traits(facts, tags, tb):
    """(discipline or "" = today's, speed factor, hit points or 0 = 1) from the nation row, then the school row"""
    rows = [r for _l, r in nation_rows(facts, tags, tb)]
    disc = next((r["discipline"] for r in rows if r.get("discipline")), "")
    speed = 1.0
    for r in rows:
        speed *= r.get("speed", 1.0)
    hp = rows[0].get("hp", 0) if rows else 0
    return disc, speed, hp


def _sum(parts, col):
    return [(label, row[col]) for label, row in parts if row.get(col)]


def _floor(key, why):
    total = sum(v for _l, v in why)
    low = FLOOR.get(key, 0)
    if total < low:
        why.append(("floor", low - total))
    return why


def _armour(tags, tb, idx, extra):
    a = tags.get("armour" if idx == 0 else "armour@%d" % idx) or tags.get("armour")
    h = tags.get("helmet" if idx == 0 else "helmet@%d" % idx) or tags.get("helmet")
    if not a or not h:
        raise KeyError("the unit has no armour or helmet tag")
    why = [("armour " + a, _row(tb, "armour", a)["armour"]), ("helmet " + h, _row(tb, "helmet", h)["armour"])]
    return _floor("arm", [(l, v) for l, v in why + extra if v])


def men(facts, tags, tb, beast=False):
    """(men, why): why = [(label, factor)], first entry the base. Raises KeyError on a species or social value
    men.json does not have (a typo must not quietly count 1.0). A nation counts only through override.csv."""
    m = tb["men"]
    own = m.get("units", {}).get((facts.get("type") or "").lower())
    if own is not None:
        return int(own), [("unit", own)]                # one unit's own count, nothing multiplies it
    sp = tags.get("species")
    word = next((w for w in m.get("beast_words", {}) if w in (facts.get("words") or "")), None)
    if beast and word:
        n, why = m["beast_words"][word], [("beast " + word, m["beast_words"][word])]
    elif beast:
        key = sp if sp in m["beast_men"] else "default"
        n, why = m["beast_men"][key], [("beast " + key, m["beast_men"][key])]
    elif facts.get("crew") and facts.get("mount") == "beast":
        return facts["crew"], [("crew kept", facts["crew"])]        # as it is, no override (user 2026-12-09)
    else:
        so = tags.get("social")
        if sp not in m["species"]:
            raise KeyError("men.json has no species %r" % sp)
        if so not in m["social"]:
            raise KeyError("men.json has no social %r" % so)
        why = [("base", m["base"]), ("species " + sp, m["species"][sp]), ("social " + so, m["social"][so])]
        if facts.get("cavalry"):
            why.append(("cavalry", m["cavalry"]))
        n = 1.0
        for _l, f in why:
            n *= f
    for label, row in override_rows(facts, tags, tb):
        if row["men"] != 1:
            why.append((label, row["men"]))
            n *= row["men"]
    n = int(n + 0.5 + 1e-9)
    return max(int(m["min"]), min(int(m["max"]), n)), why


def training(tags, tb):
    """(stat_mental training word, why) from the training kind and level points (training.csv, user 2026-12-09)"""
    t = tb["training"]
    why = []
    for tag in ("kind", "level"):
        value = tags.get(tag) or "none"
        if value not in t[tag]:
            raise KeyError("training.csv has no %s %r" % (tag, value))
        why.append(("%s %s" % (tag, value), t[tag][value]))
    score = sum(p for _w, p in why)
    word = [w for start, w in t["bands"] if score >= start][-1]
    return word, why


def uses(facts, tags, tb):
    """{(table, row key)} of every table row that applies to the unit, whether or not it moves a number (the stat
    tables tab's reach, 2026-12-09). Keys: the csv's first column; speciality "who|gear"; training "kind|v" /
    "level|v"; men.json "species|v" / "social|v" / "beast_men|v" / "beast_words|w" / "units|type" / "unit_hp|type". Never raises: a missing row is
    still named (generate reports it as the unit's error)."""
    out = set()
    beast = tags.get("nation") == BIG_BEAST
    mount = "none" if beast else facts.get("mount") or "none"
    out.add(("mount", mount))
    if facts.get("mount_word"):
        out.add(("mount_words", facts["mount_word"]))
    out.add(("shield", facts.get("shield") or "none"))
    for k, v in tags.items():
        if k == "armour" or k.startswith("armour@"):
            out.add(("armour", v))
        elif k == "helmet" or k.startswith("helmet@"):
            out.add(("helmet", v))
    for tag in ("kind", "level"):
        out.add(("training", "%s|%s" % (tag, tags.get(tag) or "none")))
    t = tb.get("training", {})
    try:                        # the band the unit's points fall in (final review 2026-12-09: bands showed 0 units)
        score = sum(t[tag][tags.get(tag) or "none"] for tag in ("kind", "level"))
        out.add(("training", "band|" + [w for start, w in t["bands"] if score >= start][-1]))
    except (KeyError, IndexError):
        pass
    m = tb.get("men", {})
    sp = tags.get("species") or ""
    own = (facts.get("type") or "").lower()
    for k in ("units", "unit_hp"):
        if own in m.get(k, {}):
            out.add(("men", "%s|%s" % (k, own)))
    if beast:
        out.add(("beast", sp if sp in tb.get("beast", {}) else "default"))
        word = next((w for w in m.get("beast_words", {}) if w in (facts.get("words") or "")), None)
        out.add(("men", "beast_words|" + word) if word else
                ("men", "beast_men|" + (sp if sp in m.get("beast_men", {}) else "default")))
    else:
        out.add(("base", "base"))
        for table in ("social", "kind", "level", "species"):
            out.add((table, tags.get(table) or ""))
        if not (facts.get("crew") and facts.get("mount") == "beast"):
            out.add(("men", "species|" + sp))
            out.add(("men", "social|" + (tags.get("social") or "")))
        home = tb.get("homeland", {}).get(tags.get("homeland") or "")
        if home is not None and home.get("fits", set()) & _gear(facts, tags):
            out.add(("homeland", tags["homeland"]))
    nation = tags.get("nation") or ""
    if nation and not beast:
        out.add(("nation", nation))
        row, seen = tb.get("nation", {}).get(nation), {nation}
        while row and row.get("like") and row["like"] not in seen:      # the like chain (or an override at its end)
            like = row["like"]
            seen.add(like)
            if like in tb["nation"]:
                out.add(("nation", like))
                row = tb["nation"][like]
            elif like in tb.get("override", {}):
                out.add(("override", like))
                row = None
            else:
                row = None
        school = facts.get("school") or ""
        if (tb.get("nation", {}).get(nation) or {}).get("school") and school:
            out.add(("nation", school))
    for who in (facts.get("faction") or "", nation):
        if who in tb.get("override", {}):
            out.add(("override", who))
    for slot in ("pri", "sec"):
        weapon, missile = facts.get(slot) or "", facts.get(slot + "_missile") or ""
        if weapon == "animal":
            out.add(("ridden", facts.get("animal") or "default"))
        elif weapon:
            out.add(("weapon", weapon))
        if missile:
            out.add(("missile", missile))
    gears = {facts.get(k) for k in ("pri", "sec", "pri_missile", "sec_missile")} - {"", None, "animal"}
    if mount != "none":
        gears.add("mounted")
    if not beast:               # class lines lean the whole man; a Big Beast's unit rows are its beast row only
        gears |= _classes(facts, tags)
    for who in (sp, nation):
        for gear in gears:
            if gear in tb.get("speciality", {}).get(who, {}):
                out.add(("speciality", "%s|%s" % (who, gear)))
    return out


def generate(facts, tags, tb):
    base = ("base", tb["base"]["base"])
    beast = tags.get("nation") == BIG_BEAST
    mount = facts.get("mount") or "none"
    if beast:
        mount = "none"              # the beast row is the whole animal; a beast "mount" (spiders) is not added on top
    mrow = ("mount " + mount, _row(tb, "mount", mount))
    if beast:
        brow = tb["beast"].get(tags.get("species")) or tb["beast"]["default"]
        unit = [("beast " + (tags.get("species") if tags.get("species") in tb["beast"] else "default"), brow)]
        unit += override_rows(facts, tags, tb)
        melee_base = unit + [mrow]
    else:
        unit = unit_rows(facts, tags, tb)
        melee_base = [base] + unit + [mrow]
    why = {}

    riding = [] if beast or mount == "none" else specs(tags, tb, "mounted")
    # a lancer's sidearm gets +1 charge for riding, not the horse's charge (vanilla knights: sword charge 4)
    side_mrow = ("riding (mount %s)" % mount, dict(mrow[1], charge=min(1, mrow[1]["charge"])))
    side_base = melee_base[:-1] + [side_mrow]

    def slot(name):
        weapon, missile = facts.get(name) or "", facts.get(name + "_missile") or ""
        if weapon == "animal":          # the beast's own attack: its ridden.csv row, not the crew's tags
            kind = facts.get("animal") or "default"
            row = tb["ridden"].get(kind) or tb["ridden"]["default"]
            return [("animal " + kind, row["attack"])], [("animal " + kind, row["charge"])]
        if missile:
            mis = ("missile " + missile, _row(tb, "missile", missile))
            atk = _floor("atk", [(mis[0], mis[1]["missile"])] + _sum(unit, "missile")
                         + _sum(specs(tags, tb, missile), "missile"))
            chg = [("base", tb["base"]["base"]["charge"]), (mis[0], mis[1]["charge"])]
            chg = [(l, v) for l, v in chg if v]
            total = sum(v for _l, v in chg)
            if total < 1:
                chg.append(("floor", 1 - total))
            return atk, chg
        if weapon:
            wrow = ("weapon " + weapon, _row(tb, "weapon", weapon))
            sidearm = name == "sec" and facts.get("pri") == "lance" and not beast and mount != "none"
            parts = (side_base if sidearm else melee_base) + [wrow] + specs(tags, tb, weapon) + riding
            return _floor("atk", _sum(parts, "attack")), _floor("chg", _sum(parts, "charge"))
        return [], []

    why["pri_atk"], why["pri_chg"] = slot("pri")
    why["sec_atk"], why["sec_chg"] = slot("sec")
    melee = next((w for w in (facts.get("pri"), facts.get("sec")) if w and w != "animal"), "")
    wskill = [("weapon " + melee, _row(tb, "weapon", melee))] if melee else []
    if beast:
        why["dfn"] = _floor("dfn", _sum(unit + [mrow] + wskill, "skill"))
        why["mor"] = _floor("mor", _sum(unit + [mrow], "morale"))
        extra = _sum(unit + [mrow], "armour")
    else:
        why["dfn"] = _floor("dfn", _sum([base] + unit + [mrow] + wskill, "skill"))
        why["mor"] = _floor("mor", _sum([base] + unit + [mrow], "morale"))
        extra = _sum(unit, "armour")        # user 2026-12-08: a horse adds no armour to its rider (vanilla)
    levels = facts.get("levels") or [0]
    per_level = [(i, sum(v for _l, v in _armour(tags, tb, i, extra))) for i in levels]
    why["arm"] = _armour(tags, tb, levels[0], extra)
    shield = facts.get("shield") or "none"
    shd = _row(tb, "shield", shield)["cavalry" if facts.get("cavalry") else "infantry"]
    why["shd"] = [("shield " + shield, shd)] if shd else []
    disc, speed, nhp = ("", 1.0, 0) if beast else traits(facts, tags, tb)
    if beast:
        hp = brow["hp"]
    elif mount == "beast" and facts.get("crew_hp"):
        hp = facts["crew_hp"]           # units on a beast keep today's hit points, like their crew (user 2026-12-09)
    else:
        hp = nhp or 1
    hp = int(tb["men"].get("unit_hp", {}).get((facts.get("type") or "").lower(), hp))     # one unit's own
    out = {k: sum(v for _l, v in parts) for k, parts in why.items()}
    n_men, why_men = men(facts, tags, tb, beast)
    out["training"], out["why_training"] = training(tags, tb)
    out.update(mount_arm=mrow[1]["armour"], shd=shd, hp=hp, disc=disc, speed=speed, levels=per_level, beast=beast, why=why, men=n_men, why_men=why_men)
    return out
