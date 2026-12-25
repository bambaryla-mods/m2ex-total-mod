"""The editable number tables (stat_generator/tables/*.csv), read and checked.

Modifier tables share the columns attack, charge, armour, skill, morale, missile. A missing cell is 0; a cell that
is not a whole number stops the run (a typo must not quietly become 0).
"""
import csv, os

FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tables")
COLS = ("attack", "charge", "armour", "skill", "morale", "missile")
MODIFIERS = ("base", "armour", "helmet", "social", "kind", "level", "homeland", "species", "weapon",
             "missile", "mount")
DISCIPLINES = ("low", "normal", "disciplined", "impetuous")     # impetuous = aggressive, not a step above disciplined
SCHOOL = "school"       # nation.csv like value: the Commonwealth school the unit is recruited under (refugees only)
#: unit classes a speciality line can name instead of a weapon (from the unit file and the armour tag, model._classes)
CLASSES = ("cav", "light_cav", "heavy_cav", "inf", "light_inf", "heavy_inf", "shooters")
SPEC_COLS = ("attack", "charge", "missile", "armour", "skill", "morale")


def _int(text, where):
    text = (text or "").strip()
    if text == "":
        return 0
    try:
        return int(text)
    except ValueError:
        raise ValueError("%s: %r is not a whole number" % (where, text))


def _rows(folder, name):
    path = os.path.join(folder, name + ".csv")
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _keyed(folder, name, cols, lower=False):
    """[(key, row)] of a table's rows, key = the cells of `cols` joined by "|" (stripped; lower case if asked).
    Stops on a row with an empty key cell and on a key listed twice (final review 2026-12-09: a nameless row did
    nothing and a repeated one silently replaced the first)."""
    out, seen = [], set()
    for i, r in enumerate(_rows(folder, name), start=2):
        cells = [(r.get(c) or "").strip() for c in cols]
        if lower:
            cells = [c.lower() for c in cells]
        if not any(cells) and not any((v or "").strip() for k, v in r.items() if k is not None):
            continue                                    # a wholly empty line
        missing = [c for c, v in zip(cols, cells) if not v]
        if missing:
            raise ValueError("%s.csv line %d has no %s" % (name, i, " / ".join(missing)))
        key = "|".join(cells)
        if key in seen:
            raise ValueError("%s.csv: %s is listed twice" % (name, " ".join(cells)))
        seen.add(key)
        out.append((key, r))
    return out


def load(folder=FOLDER):
    """{table: {value: {column: int | str}}} plus "mount_words": [(word, kind)]"""
    out = {}
    for name in MODIFIERS:
        table = {}
        for key, r in _keyed(folder, name, ("value",)):
            row = {c: _int(r.get(c), "%s.csv row %s column %s" % (name, key, c)) for c in COLS}
            if "fits" in r:
                row["fits"] = set((r.get("fits") or "").split())
            table[key] = row
        out[name] = table
    out["shield"] = {k: {c: _int(r.get(c), "shield.csv row %s column %s" % (k, c))
                         for c in ("infantry", "cavalry", "from_infantry", "from_cavalry")}
                     for k, r in _keyed(folder, "shield", ("value",))}
    out["beast"] = {k: {c: _int(r.get(c), "beast.csv row %s column %s" % (k, c)) for c in ("hp",) + COLS}
                    for k, r in _keyed(folder, "beast", ("value",))}
    out["mount_words"] = [(k, (r.get("kind") or "").strip())
                          for k, r in _keyed(folder, "mount_words", ("word",), True)]
    for word, kind in out["mount_words"]:
        if kind not in out["mount"]:
            raise ValueError("mount_words.csv: %r maps to %r, which mount.csv does not have" % (word, kind))
    #: the animal's own attack on a beast mount (the secondary slot of weapon type none), by the first mount word
    #: that matches; row "default" when none does (review with the user 2026-12-09)
    out["ridden"] = {}
    for word, r in _keyed(folder, "ridden", ("word",), True):
        out["ridden"][word] = {c: _int(r.get(c), "ridden.csv row %s column %s" % (word, c))
                               for c in ("attack", "charge")}
    if "default" not in out["ridden"]:
        raise ValueError("ridden.csv needs a row 'default'")
    if "base" not in out["base"]:
        raise ValueError("base.csv needs a row 'base'")
    out["training"] = load_training(folder)
    out["men"] = load_men(folder)
    out["override"] = load_override(folder)
    out["nation"] = load_nation(folder, out["override"])
    out["speciality"] = load_speciality(folder, set(out["weapon"]) | set(out["missile"]) | {"mounted"})
    return out


def _float(text, where, default):
    text = (text or "").strip()
    if text == "":
        return default
    try:
        x = float(text)
    except ValueError:
        raise ValueError("%s: %r is not a number" % (where, text))
    if x <= 0:
        raise ValueError("%s: %r must be above 0" % (where, text))
    return x


def load_nation(folder, override):
    """nation.csv: per nation value the stat leans plus
        like        another nation row (or an override.csv row) whose leans are copied; this row's numbers add on top;
                    'school' = the Commonwealth school the unit is recruited under (refugee units, model.py)
        discipline  low / normal / disciplined / impetuous; blank = the liked row's, else today's
        speed       x today's move_speed_mod; blank = the liked row's, else 1
        hp          hit points (blank = 1); not copied by like
    -> {nation: {attack...: int, "like": str, "discipline": str, "speed": float, "hp": int}}, likes resolved"""
    raw = {}
    for key, r in _keyed(folder, "nation", ("value",)):
        row = {c: _int(r.get(c), "nation.csv row %s column %s" % (key, c)) for c in COLS}
        disc = (r.get("discipline") or "").strip().lower()
        if disc and disc not in DISCIPLINES:
            raise ValueError("nation.csv %s discipline: %r is not one of %s" % (key, disc, ", ".join(DISCIPLINES)))
        hp = _int(r.get("hp"), "nation.csv row %s column hp" % key)
        if hp < 0:
            raise ValueError("nation.csv %s hp: %d is below 0" % (key, hp))
        row.update(like=(r.get("like") or "").strip(), discipline=disc, hp=hp,
                   speed=_float(r.get("speed"), "nation.csv %s speed" % key, 0))
        raw[key] = row

    def resolve(key, seen):
        r = raw[key]
        like = r["like"]
        if not like or like == SCHOOL:
            base = {c: 0 for c in COLS}
            base.update(discipline="", speed=0)
        elif like in seen or like == key:
            raise ValueError("nation.csv: %s likes itself round a circle (%s)" % (key, " -> ".join(seen + [key, like])))
        elif like in raw:
            base = resolve(like, seen + [key])
        elif like in override:
            base = {c: override[like][c] for c in COLS}
            base.update(discipline="", speed=0, liked_overrides={like})
        else:
            raise ValueError("nation.csv %s: like %r is no nation.csv or override.csv row" % (key, like))
        out = {c: r[c] + base[c] for c in COLS}
        out.update(like=like, discipline=r["discipline"] or base["discipline"], speed=r["speed"] or base["speed"],
                   hp=r["hp"], school=like == SCHOOL or base.get("school", False),
                   liked_overrides=set(base.get("liked_overrides", ())))
        return out

    out = {}
    for key in raw:
        row = resolve(key, [])
        row["speed"] = row["speed"] or 1.0
        out[key] = row
    return out


def load_override(folder):
    """override.csv: per who - a unit's home faction id (lower case, e.g. noldor) or a nation value (e.g. Adunaim) -
    a men multiplier (blank = 1) and stat leans added to every unit of that home or nation; a unit whose home and
    nation both have a row gets both. -> {who: {"men": float, attack...: int}}"""
    out = {}
    for who, r in _keyed(folder, "override", ("who",)):
        text = (r.get("men") or "").strip() or "1"
        try:
            men = float(text)
        except ValueError:
            raise ValueError("override.csv %s men: %r is not a number" % (who, text))
        if men <= 0:
            raise ValueError("override.csv %s men: %r must be above 0" % (who, text))
        row = {c: _int(r.get(c), "override.csv %s column %s" % (who, c)) for c in COLS}
        row["men"] = men
        out[who] = row
    return out


def load_speciality(folder, gears):
    """speciality.csv: one line per (who, gear) - who = a species or nation value, gear = a weapon or missile kind,
    'mounted', or a unit class (CLASSES). A weapon / missile / mounted line adds attack, charge or missile to the slot
    carrying that gear only; a class line leans the whole unit and may also carry armour, skill and morale.
    -> {who: {gear: {SPEC_COLS}}}"""
    out = {}
    for _k, r in _keyed(folder, "speciality", ("who", "gear")):
        who, gear = (r.get("who") or "").strip(), (r.get("gear") or "").strip()
        if gear not in gears and gear not in CLASSES:
            raise ValueError("speciality.csv: %s has gear %r, which is no weapon, missile, 'mounted' or class (%s)"
                             % (who, gear, ", ".join(CLASSES)))
        row = {c: _int(r.get(c), "speciality.csv %s %s column %s" % (who, gear, c)) for c in SPEC_COLS}
        if gear not in CLASSES and (row["armour"] or row["skill"] or row["morale"]):
            raise ValueError("speciality.csv %s %s: armour / skill / morale only go on a class line" % (who, gear))
        out.setdefault(who, {})[gear] = row
    return out


def _num(x, where):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or x < 0:
        raise ValueError("men.json %s: %r is not a number >= 0" % (where, x))
    return x


def load_men(folder=FOLDER):
    """men.json: base, cavalry, min, max (numbers) and species / social / beast_men ({value: number})"""
    import json
    with open(os.path.join(folder, "men.json"), encoding="utf-8") as f:
        m = json.load(f)
    out = {k: _num(m.get(k), k) for k in ("base", "cavalry", "min", "max")}
    for k in ("species", "social", "beast_men"):
        if not isinstance(m.get(k), dict):
            raise ValueError("men.json needs an object %r" % k)
        out[k] = {v: _num(n, "%s.%s" % (k, v)) for v, n in m[k].items()}
    words = m.get("beast_words", {})
    if not isinstance(words, dict):
        raise ValueError("men.json beast_words must be an object")
    out["beast_words"] = {w.lower(): _num(n, "beast_words.%s" % w) for w, n in words.items()}
    for k in ("units", "unit_hp"):              # one unit's own men / hit points, by its type
        own = m.get(k, {})
        if not isinstance(own, dict):
            raise ValueError("men.json %s must be an object" % k)
        out[k] = {t.lower(): _num(n, "%s.%s" % (k, t)) for t, n in own.items()}
    if "default" not in out["beast_men"]:
        raise ValueError("men.json beast_men needs a 'default'")
    return out


TRAINING_WORDS = ("untrained", "trained", "highly_trained")


def load_training(folder=FOLDER):
    """training.csv: points per training kind and level; the summed score picks the stat_mental training word
    (bands = the lowest score of each word, the first at 0) -> {"kind": {}, "level": {}, "bands": [(from, word)]}"""
    out = {"kind": {}, "level": {}, "bands": []}
    for _k, r in _keyed(folder, "training", ("tag", "value")):
        tag, value = (r.get("tag") or "").strip(), (r.get("value") or "").strip()
        pts = _int(r.get("points"), "training.csv row %s %s" % (tag, value))
        if pts < 0:
            raise ValueError("training.csv %s %s: points %d are below 0 (the bands start at 0)" % (tag, value, pts))
        if tag in ("kind", "level"):
            out[tag][value] = pts
        elif tag == "band":
            out["bands"].append((pts, value))
        else:
            raise ValueError("training.csv: tag %r is not kind, level or band" % tag)
    out["bands"].sort()
    words = [w for _p, w in out["bands"]]
    points = [p for p, _w in out["bands"]]
    if (tuple(words) != TRAINING_WORDS or out["bands"][0][0] != 0
            or any(a >= b for a, b in zip(points, points[1:]))):
        raise ValueError("training.csv: bands must be %s in that order with rising points, the first from 0 (got %s)"
                         % (TRAINING_WORDS, out["bands"]))
    return out
