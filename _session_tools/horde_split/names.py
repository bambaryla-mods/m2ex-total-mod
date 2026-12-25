"""Lore names for family units (spec: Names). names.json maps an EDU dictionary to name / short / lore; the lore
paragraph replaces the text after the stat lines of {dict_descr}. Values are always computed from the pre-split
export_units.txt (the backup), so plan is idempotent and unplan puts back exactly the lines it changed."""
import os, re, json
from . import common as C

TXT = os.path.join(C.SD, "text", "export_units.txt")
JSON = os.path.join(C.HERE, "names.json")


def load():
    with open(JSON, encoding="utf-8") as fh:
        return {k: v for k, v in json.load(fh).items() if not k.startswith("_")}


def _orig_text(strict=False):
    bak = os.path.join(C.BACKUP, os.path.relpath(TXT, C.SS))
    if strict and not os.path.exists(bak):
        raise FileNotFoundError(f"no pre-split backup {bak}: cannot restore the original")
    return C.rd(bak if os.path.exists(bak) else TXT)


def _get(text, key):
    m = re.search(r"(?m)^\{%s\}([^\r\n]*)" % re.escape(key), text)
    if not m:
        raise KeyError(key)
    return m.group(1)


def _set(text, key, val):
    pat = re.compile(r"(?m)^(\{%s\})[^\r\n]*" % re.escape(key))
    assert len(pat.findall(text)) == 1, key
    return pat.sub(lambda m: m.group(1) + val, text)


def _targets(orig):
    """key -> (original value, new value)"""
    out = {}
    for d, v in load().items():
        if "name" in v:
            out[d] = (_get(orig, d), v["name"])
        if "short" in v:
            out[d + "_descr_short"] = (_get(orig, d + "_descr_short"), v["short"])
        if "lore" in v:
            o = _get(orig, d + "_descr")
            i = o.find("\\n\\n")
            out[d + "_descr"] = (o, (o[:i] + "\\n\\n" + v["lore"]) if i >= 0 else v["lore"])
    return out


def plan(text):
    for k, (_, new) in _targets(_orig_text()).items():
        text = _set(text, k, new)
    return text


def unplan(text):
    for k, (old, _) in _targets(_orig_text(strict=True)).items():
        text = _set(text, k, old)
    return text


def apply(dry=False):
    cur = C.rd(TXT)
    new = plan(cur)
    if dry:
        return f"names: export_units.txt {'would change' if new != cur else 'unchanged'}, {len(load())} units"
    if new != cur:
        C.backup(TXT); C.wr(TXT, new)
    return f"names: applied, {len(load())} units"


def remove():
    cur = C.rd(TXT)
    new = unplan(cur)
    if new != cur:
        C.wr(TXT, new)
    return "names: removed"
