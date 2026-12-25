"""'Forest Hordes' in the game texts (texts.json): the forest faction is the Forest Herds now, lines that meant every
beast say 'the Beast Hordes'. Each listed key's value is computed from the pre-split file (the backup), so plan is
idempotent and unplan puts back exactly those lines."""
import os, re, json
from . import common as C

JSON = os.path.join(C.HERE, "texts.json")
TEXT = os.path.join(C.SD, "text")


def load():
    with open(JSON, encoding="utf-8") as fh:
        return {k: v for k, v in json.load(fh).items() if not k.startswith("_")}


def _orig(f, strict=False):
    p = os.path.join(TEXT, f)
    bak = os.path.join(C.BACKUP, os.path.relpath(p, C.SS))
    if strict and not os.path.exists(bak):
        raise FileNotFoundError(f"no pre-split backup {bak}: cannot restore the original")
    return C.rd(bak if os.path.exists(bak) else p)


def _pat(key):
    return re.compile(r"(?m)^(\{%s\})([^\r\n]*)" % re.escape(key))


def _targets(f, strict=False):
    orig, out = _orig(f, strict), {}
    for key, reps in load()[f].items():
        old = _pat(key).search(orig).group(2)
        new = old
        for a, b in reps:
            new = new.replace(a, b)
        out[key] = (old, new)
    return out


def _put(text, key, val):
    pat = _pat(key)
    assert len(pat.findall(text)) == 1, key
    return pat.sub(lambda m: m.group(1) + val, text)


def plan(f, text):
    for k, (_, new) in _targets(f).items():
        text = _put(text, k, new)
    return text


def unplan(f, text):
    for k, (old, _) in _targets(f, strict=True).items():
        text = _put(text, k, old)
    return text


def apply(dry=False):
    res = []
    for f in load():
        p = os.path.join(TEXT, f)
        cur = C.rd(p)
        new = plan(f, cur)
        if dry:
            res.append(f"{f}: {'would change' if new != cur else 'unchanged'}"); continue
        if new != cur:
            C.backup(p); C.wr(p, new)
            if os.path.exists(p + ".strings.bin"):
                os.remove(p + ".strings.bin")
        res.append(f"{f}: applied")
    return "texts: " + ", ".join(res)


def remove():
    for f in load():
        p = os.path.join(TEXT, f)
        cur = C.rd(p)
        new = unplan(f, cur)
        if new != cur:
            C.wr(p, new)
    return "texts: removed"
