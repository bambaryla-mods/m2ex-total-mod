"""Read a battle_models.modeldb even when one entry in it is broken.

The toolkit's reader (:func:`unittransfer.modeldb.parse_text`) stops at the
first entry it cannot follow, which is right for an editor and wrong for a
viewer: MEDM_1185's file has one bad entry (#1467 ``scotland_debruce``) and
1,800-odd good ones. Here the strict read is tried first; when it fails, the
file is read entry by entry with the same reader, and after a bad entry the
read jumps forward to the next place where two entries in a row read cleanly.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from unittransfer import keyblock as kb
from unittransfer import modeldb as mdb

_CANDIDATE = re.compile(r"\s(\d{1,3}) (\S+)\s")


def _try_entry(text: str, at: int) -> Optional[Tuple["mdb.ModelEntry", int]]:
    r = mdb._Reader(text)
    r.i = at
    try:
        e = mdb._read_entry(r)
    except Exception:
        return None
    return e, r.i


def _name_at(text: str, at: int) -> str:
    """The name of the entry that starts at ``at`` (it is the first string)."""
    r = mdb._Reader(text)
    r.i = at
    try:
        return r.get_string().lower()
    except Exception:
        return ""


def _resync(text: str, start: int) -> Optional[int]:
    """The first offset after ``start`` where an entry, and the one after it
    (or the end of the file), read cleanly."""
    for m in _CANDIDATE.finditer(text, start):
        if int(m.group(1)) != len(m.group(2)):
            continue
        at = m.start(1)
        first = _try_entry(text, at)
        if first is None:
            continue
        end = first[1]
        if not text[end:].strip() or _try_entry(text, end) is not None:
            return at
    return None


def _lenient(text: str) -> Tuple[Dict[str, "mdb.ModelEntry"], List[str]]:
    r = mdb._Reader(text)
    for mark in kb.BOMS:
        if text.startswith(mark):
            r.i = len(mark)
            break
    if r.get_string() != mdb.ARCHIVE_MAGIC:
        raise ValueError("not a battle_models.modeldb")
    header = [r.get_int() for _ in range(8)]
    count = header[5]
    r._skip_ws()
    entries: Dict[str, mdb.ModelEntry] = {}
    skipped: List[str] = []
    for n in range(count):
        if r.i >= r.n or not text[r.i:].strip():
            break
        at = r.i
        pad = False
        try:
            if n == 0:
                name = r.get_string().lower()
                if name == "blank":
                    r.skip_blank_fields(39)
                    continue
                r.i = at
                pad = True
            e = mdb._read_entry(r, pad=pad)
            entries.setdefault(e.name.lower(), e)
        except Exception:
            skipped.append(_name_at(text, at) or f"#{n}")
            nxt = _resync(text, at + 1)
            if nxt is None:
                break
            r.i = nxt
    return entries, skipped


def read_modeldb(path: Path) -> Tuple[Optional["mdb.ModelDb"], Dict[str, "mdb.ModelEntry"], List[str]]:
    """(strict db or None, entries by lower-case name, names of skipped entries)."""
    text = Path(path).read_text(encoding=mdb.ENCODING)
    try:
        db = mdb.parse_text(text)
        return db, db.by_name(), []
    except ValueError:
        entries, skipped = _lenient(text)
        return None, entries, skipped
