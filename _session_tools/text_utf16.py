"""Tiny helpers for the game's UTF-16 text files: set_value(file, key, text), sub_all(file, regex, repl)."""
import re


def _rd(fn):
    b = open(fn, "rb").read()
    assert b[:2] == b"\xff\xfe", fn
    return b.decode("utf-16")


def _wr(fn, t):
    open(fn, "wb").write(t.encode("utf-16"))   # writes the BOM (LE on Windows)


def set_value(fn, key, text):
    t = _rd(fn)
    m = re.search(r"\{" + re.escape(key) + r"\}([^\r\n]*)", t)
    assert m, (fn, key)
    t = t[:m.start(1)] + text + t[m.end(1):]
    _wr(fn, t)


def sub_all(fn, pat, repl, flags=0):
    t = _rd(fn)
    t2, n = re.subn(pat, repl, t, flags=flags)
    if n:
        _wr(fn, t2)
    return n
