"""Byte-safe reading and rewriting of export_descr_unit.txt.

The file is latin-1 with MIXED line endings. Everything works on bytes; a rewrite replaces single numbers in place and
leaves every other byte (comments, spacing, each line's own ending) alone.
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(os.path.dirname(HERE))
EDU_PATH = os.path.join(MOD, "data", "export_descr_unit.txt")

_LINE = re.compile(rb"[^\n]*\n|[^\n]+$")
_KEY = re.compile(rb"^(\s*)([A-Za-z_]+)(\s+)")
_INT = re.compile(rb"^(\s*)(-?\d+)")
_TWO = re.compile(rb"^(\s*-?\d+\s+)(-?\d+)")       # "9 3": attack and charge with the comma missing
# owned value -> (line key, field index); "men" is special (soldier field 1 / soldiers field 0)
_WHERE = {"hp": (b"stat_health", 0), "pri_atk": (b"stat_pri", 0), "pri_chg": (b"stat_pri", 1),
          "sec_atk": (b"stat_sec", 0), "sec_chg": (b"stat_sec", 1), "arm": (b"stat_pri_armour", 0),
          "dfn": (b"stat_pri_armour", 1), "shd": (b"stat_pri_armour", 2), "mor": (b"stat_mental", 0),
          "cost": (b"stat_cost", 1), "upkeep": (b"stat_cost", 2), "custom": (b"stat_cost", 5)}
OWNED = ("men", "hp", "pri_atk", "pri_chg", "sec_atk", "sec_chg", "arm", "dfn", "shd", "mor", "cost", "upkeep", "custom")


def read(path=EDU_PATH):
    with open(path, "rb") as f:
        return f.read()


def _split(line):
    """(prefix incl. key and spacing, value text, tail = comment + line ending); key None for other lines"""
    m = _KEY.match(line)
    if not m:
        return None, line, b"", b""
    body = line[m.end():]
    cut = len(body)
    semi = body.find(b";")
    if semi >= 0:
        cut = semi
    else:
        cut = len(body.rstrip(b"\r\n"))
    return m.group(2), line[:m.end()], body[:cut], body[cut:]


def _num(field):
    m = _INT.match(field)
    return int(m.group(2)) if m else 0


def _blocks(data):
    """[(start line index, end line index)] of every `type` block, plus the line list"""
    lines = _LINE.findall(data)
    starts = [i for i, l in enumerate(lines) if re.match(rb"type\s", l)]
    return lines, [(s, starts[n + 1] if n + 1 < len(starts) else len(lines)) for n, s in enumerate(starts)]


def _weapon(fields):
    f = [x.strip().decode("latin-1") for x in fields]
    # a missing comma leaves two values in one field: attack + charge ("9 3, no") or charge + missile ("29 no")
    if f and _TWO.match(fields[0]):
        f[0:1] = f[0].split(None, 1)
    if len(f) > 1 and " " in f[1]:
        f[1:2] = f[1].split(None, 1)
    g = lambda i: f[i] if i < len(f) else ""
    return {"atk": _num(fields[0]) if fields else 0, "chg": _num(g(1).encode()), "missile": g(2),
            "range": _num(g(3).encode()), "ammo": _num(g(4).encode()), "wtype": g(5), "tech": g(6)}


def units(data):
    lines, blocks = _blocks(data)
    out = []
    for s, e in blocks:
        u = {"type": "", "dictionary": "", "category": "", "cls": "", "own": [], "attributes": [], "mount": "",
             "men": 0, "hp": 1, "pri": _weapon([]), "sec": _weapon([]), "pri_attr": [], "arm": 0, "dfn": 0, "shd": 0,
             "mor": 0, "lock_morale": False, "cost": 0, "upkeep": 0, "custom": 0}
        for line in lines[s:e]:
            key, _pre, val, _tail = _split(line)
            if key is None:
                continue
            text = val.decode("latin-1").strip()
            fields = val.split(b",")
            names = [x.strip() for x in text.split(",") if x.strip()]
            if key == b"type":
                u["type"] = text
            elif key == b"dictionary":
                u["dictionary"] = text
            elif key == b"category":
                u["category"] = text
            elif key == b"class":
                u["cls"] = text
            elif key == b"ownership":
                u["own"] = names
            elif key == b"attributes":
                u["attributes"] = names
            elif key == b"mount":
                u["mount"] = text
            elif key == b"soldier":
                u["men"] = _num(fields[1]) if len(fields) > 1 else 0
            elif key == b"soldiers":
                u["men"] = _num(fields[0])
            elif key == b"stat_health":
                u["hp"] = _num(fields[0])
            elif key == b"stat_pri":
                u["pri"] = _weapon(fields)
            elif key == b"stat_sec":
                u["sec"] = _weapon(fields)
            elif key == b"stat_pri_attr":
                u["pri_attr"] = names
            elif key == b"stat_pri_armour":
                u["arm"], u["dfn"], u["shd"] = (_num(fields[i]) if i < len(fields) else 0 for i in range(3))
            elif key == b"stat_mental":
                u["mor"] = _num(fields[0])
                u["lock_morale"] = "lock_morale" in names
            elif key == b"stat_cost":
                g = lambda i: _num(fields[i]) if i < len(fields) else 0
                u["cost"], u["upkeep"], u["custom"] = g(1), g(2), g(5)
        out.append(u)
    return out


def owned(u):
    return {"men": u["men"], "hp": u["hp"], "pri_atk": u["pri"]["atk"], "pri_chg": u["pri"]["chg"],
            "sec_atk": u["sec"]["atk"], "sec_chg": u["sec"]["chg"], "arm": u["arm"], "dfn": u["dfn"], "shd": u["shd"],
            "mor": u["mor"], "cost": u["cost"], "upkeep": u["upkeep"], "custom": u["custom"]}


def _set_field(line, index, value):
    """replace the leading integer of comma field `index` (a missing comma: second number of the field before)"""
    key, pre, val, tail = _split(line)
    fields = val.split(b",")
    two = _TWO.match(fields[0]) if key in (b"stat_pri", b"stat_sec") and fields else None
    if two and index == 1:                  # "9 3, no, ...": the charge is the second number of field 0
        fields[0] = two.group(1) + str(int(value)).encode() + fields[0][two.end():]
        return pre + b",".join(fields) + tail
    if two and index > 1:
        index -= 1
    m = _INT.match(fields[index]) if index < len(fields) else None
    if not m:
        if int(value) == 0:                 # "stat_pri no" (ships): reads as 0, and writing 0 back is a no-op
            return line
        raise ValueError("field %d of %r is not a number" % (index, line))
    fields[index] = m.group(1) + str(int(value)).encode() + fields[index][m.end():]
    return pre + b",".join(fields) + tail


def rewrite(data, changes):
    if not changes:
        return data
    lines, blocks = _blocks(data)
    for s, e in blocks:
        name = _split(lines[s])[2].decode("latin-1").strip()
        ch = changes.get(name)
        if not ch:
            continue
        unknown = set(ch) - set(OWNED)
        if unknown:
            raise KeyError("%s: not owned values %s" % (name, sorted(unknown)))
        for i in range(s, e):
            key = _split(lines[i])[0]
            if key is None:
                continue
            if key in (b"soldier", b"soldiers") and "men" in ch:
                lines[i] = _set_field(lines[i], 1 if key == b"soldier" else 0, ch["men"])
                continue
            for k, (lk, idx) in _WHERE.items():
                if k in ch and key == lk:
                    lines[i] = _set_field(lines[i], idx, ch[k])
    return b"".join(lines)


# ------------------------------------------------------------------ every field the stat generator's writer owns
# (2026-12-09, docs/superpowers/specs/2026-12-09-stat-generator-write-design.md). Only the FIRST line of a key in a
# block is read or written (facts.parse reads the first too).
_FIELDS = {"hp": (b"stat_health", 0, "int"), "pri_atk": (b"stat_pri", 0, "int"), "pri_chg": (b"stat_pri", 1, "int"),
           "sec_atk": (b"stat_sec", 0, "int"), "sec_chg": (b"stat_sec", 1, "int"),
           "arm": (b"stat_pri_armour", 0, "int"), "dfn": (b"stat_pri_armour", 1, "int"),
           "shd": (b"stat_pri_armour", 2, "int"), "mount_arm": (b"stat_sec_armour", 0, "int"),
           "mor": (b"stat_mental", 0, "int"), "disc": (b"stat_mental", 1, "word"),
           "training": (b"stat_mental", 2, "word"), "cost": (b"stat_cost", 1, "int"),
           "upkeep": (b"stat_cost", 2, "int"), "wpn_upg": (b"stat_cost", 3, "int"), "arm_upg": (b"stat_cost", 4, "int"),
           "custom": (b"stat_cost", 5, "int"), "speed": (b"move_speed_mod", 0, "float"),
           "ug_levels": (b"armour_ug_levels", None, "ints"), "ug_models": (b"armour_ug_models", None, "words")}
WRITABLE = ("men",) + tuple(_FIELDS)
_DEFAULT = {"int": 0, "word": "", "float": None, "ints": [], "words": []}
_SPEED_KEY = b"move_speed_mod"


def _first_lines(lines, s, e):
    """{key: line index} of the first line of each key in a block"""
    first = {}
    for i in range(s, e):
        key = _split(lines[i])[0]
        if key is not None and key not in first:
            first[key] = i
    return first


def _read_one(line, idx, kind):
    _key, _pre, val, _tail = _split(line)
    if kind in ("ints", "words"):
        items = [x.strip().decode("latin-1") for x in val.split(b",") if x.strip()]
        return [_num(x.encode()) for x in items] if kind == "ints" else items
    fields = val.split(b",")
    if kind == "int" and _key in (b"stat_pri", b"stat_sec"):
        return _weapon(fields)["atk" if idx == 0 else "chg"]
    if idx >= len(fields):
        return _DEFAULT[kind] if kind != "int" else 0
    text = fields[idx].strip().decode("latin-1")
    if kind == "int":
        return _num(fields[idx])
    if kind == "float":
        m = re.match(r"\d+(?:\.\d+)?", text)
        return float(m.group(0)) if m else None
    return text.split()[0] if text else text      # a comment without ';' can follow the word


def read_fields(data):
    """{type: {owned value: today's value}} of every unit (see _FIELDS; plus men and the read-only lock_morale)"""
    lines, blocks = _blocks(data)
    out = {}
    for s, e in blocks:
        first = _first_lines(lines, s, e)
        name = _split(lines[s])[2].decode("latin-1").strip()
        f = {}
        if b"soldier" in first:
            fields = _split(lines[first[b"soldier"]])[2].split(b",")
            f["men"] = _num(fields[1]) if len(fields) > 1 else 0
        elif b"soldiers" in first:
            f["men"] = _num(_split(lines[first[b"soldiers"]])[2].split(b",")[0])
        else:
            f["men"] = 0
        for k, (lk, idx, kind) in _FIELDS.items():
            f[k] = _read_one(lines[first[lk]], idx, kind) if lk in first else (1 if k == "hp" else _DEFAULT[kind])
        mental = _split(lines[first[b"stat_mental"]])[2] if b"stat_mental" in first else b""
        f["lock_morale"] = b"lock_morale" in mental
        out[name] = f
    return out


def _set_text(line, index, text):
    """replace comma field `index` (keeping the spacing around it) with `text` (bytes)"""
    key, pre, val, tail = _split(line)
    fields = val.split(b",")
    if index >= len(fields):
        raise ValueError("field %d of %r is missing" % (index, line))
    m = re.match(rb"^(\s*)(.*?)(\s*)$", fields[index], re.S)
    fields[index] = m.group(1) + text + m.group(3)
    return pre + b",".join(fields) + tail


def _set_word(line, index, text):
    """replace the first word of comma field `index`; a comment without ';' after it stays"""
    key, pre, val, tail = _split(line)
    fields = val.split(b",")
    if index >= len(fields):
        raise ValueError("field %d of %r is missing" % (index, line))
    m = re.match(rb"^(\s*)(\S+)(.*)$", fields[index], re.S)
    if not m:
        return _set_text(line, index, text)
    fields[index] = m.group(1) + text + m.group(3)
    return pre + b",".join(fields) + tail


def _set_list(line, items):
    key, pre, val, tail = _split(line)
    trail = val[len(val.rstrip()):]
    return pre + b", ".join(items) + trail + tail


def _speed_text(x):
    return ("%g" % round(float(x), 3)).encode()


def write_fields(data, changes):
    """`data` with the owned values of `changes` ({type: {value: new}}) put in; every other byte kept. speed None
    removes a unit's move_speed_mod line, a speed on a unit without one adds the line after `attributes`."""
    lines, blocks = _blocks(data)
    found, inserts, removes = set(), {}, set()
    for s, e in blocks:
        name = _split(lines[s])[2].decode("latin-1").strip()
        ch = changes.get(name)
        if ch is None:
            continue
        found.add(name)
        unknown = set(ch) - set(WRITABLE)
        if unknown:
            raise KeyError("%s: not writable %s" % (name, sorted(unknown)))
        first = _first_lines(lines, s, e)
        for k, v in ch.items():
            if k == "men":
                lk = b"soldier" if b"soldier" in first else b"soldiers" if b"soldiers" in first else None
                if lk is None:
                    raise KeyError("%s: no soldier line" % name)
                i = first[lk]
                lines[i] = _set_field(lines[i], 1 if lk == b"soldier" else 0, v)
                continue
            lk, idx, kind = _FIELDS[k]
            if lk not in first:
                if k == "speed" and v is not None:
                    if b"attributes" not in first:
                        raise KeyError("%s: no attributes line to put move_speed_mod after" % name)
                    a = lines[first[b"attributes"]]
                    pre = _split(a)[1]
                    ending = a[len(a.rstrip(b"\r\n")):]
                    inserts[first[b"attributes"]] = (_SPEED_KEY.ljust(max(len(pre), len(_SPEED_KEY) + 1))
                                                     + _speed_text(v) + ending)
                    continue
                if v == (1 if k == "hp" else _DEFAULT[kind]):
                    continue
                raise KeyError("%s: no %s line for %s" % (name, lk.decode(), k))
            i = first[lk]
            if _read_one(lines[i], idx, kind) == v:
                continue                    # unchanged: keep today's spelling ("0.70", "4 ,5")
            if kind == "int":
                lines[i] = _set_field(lines[i], idx, v)
            elif kind == "word":
                lines[i] = _set_word(lines[i], idx, str(v).encode("latin-1"))
            elif kind == "float":
                if v is None:
                    removes.add(i)
                else:
                    lines[i] = _set_text(lines[i], idx, _speed_text(v))
            else:
                lines[i] = _set_list(lines[i], [str(x).encode("latin-1") for x in v])
    missing = set(changes) - found
    if missing:
        raise KeyError("not in the unit file: %s" % sorted(missing))
    out = []
    for i, line in enumerate(lines):
        if i not in removes:
            out.append(line)
        if i in inserts:
            out.append(inserts[i])
    return b"".join(out)


# ------------------------------------------------------------------ exact spelling for --undo
RAW_KEYS = sorted({lk for lk, _i, _k in _FIELDS.values()} | {b"soldier", b"soldiers"})


def _body(line):
    return line[:len(line.rstrip(b"\r\n"))]


def _tokens(body):
    """the line as values: spacing and commas ignored, numbers compared as numbers ("0.70" = "0.7", "4 ,5" = "4, 5")"""
    out = []
    for t in re.split(rb"[\s,]+", body):
        if not t:
            continue
        try:
            out.append(float(t))
        except ValueError:
            out.append(t)
    return out


def read_raw(data):
    """{type: {line key: the first such line, latin-1, without its ending}} of every line the writer owns a field of"""
    lines, blocks = _blocks(data)
    out = {}
    for s, e in blocks:
        first = _first_lines(lines, s, e)
        name = _split(lines[s])[2].decode("latin-1").strip()
        out[name] = {k.decode(): _body(lines[first[k]]).decode("latin-1") for k in RAW_KEYS if k in first}
    return out


def restore_raw(data, raw):
    """`data` with each owned line put back to its frozen spelling (`raw`, from read_raw) where it holds the same
    values; a line whose values differ (something else changed it) is left as it is"""
    lines, blocks = _blocks(data)
    for s, e in blocks:
        name = _split(lines[s])[2].decode("latin-1").strip()
        keep = raw.get(name)
        if not keep:
            continue
        first = _first_lines(lines, s, e)
        for k, text in keep.items():
            i = first.get(k.encode())
            if i is None:
                continue
            want = text.encode("latin-1")
            body = _body(lines[i])
            if body != want and _tokens(body) == _tokens(want):
                lines[i] = want + lines[i][len(body):]
    return b"".join(lines)
