"""Every unit's tags exactly as the unit viewer shows them, read through the viewer's own code.

A tag = the user's pick, else what they picked for the same body on another unit, else the guess
(`unitlib/tags.effective`, user 2026-12-08). Each row also gets where it came from, for the sheet:
pick / "body: <unit>" / guess / UNSURE (a guess the guesses file flags for a look) / step (an upgrade level
nobody filled, one step up the ladder from the level before).
"""
import os, sys
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
MOD = os.path.dirname(TOOLS)
TOOLKIT = os.path.join(os.path.dirname(MOD), "Medieval2-GUI-Toolkit")
SOURCE = "SS6.3"


def _viewer():
    if TOOLKIT not in sys.path:
        sys.path.insert(0, TOOLKIT)
    from unitlib import marks, server, tags
    return marks, server, tags


def sources(runs, picks, base, shared, unsure=()):
    """(effective tags, {row: where it came from}) of one unit"""
    _marks, _server, vtags = _viewer()
    guess = (shared or {}).get("guess", {})
    eff = vtags.effective(runs, picks, base, guess)
    src = {}
    for row in eff:
        if row in picks:
            src[row] = "pick"
        elif row in guess:
            src[row] = "body: " + str((shared or {}).get("from", {}).get(row, "?"))
        elif row in base:
            src[row] = "UNSURE" if row in unsure else "guess"
        else:
            src[row] = "step"
    return eff, src


def load_live():
    """{type lower: {"runs", "tags", "src"}} for every unit of the SS6.3 source that the guesses file covers
    or the user picked tags on"""
    marks, server, _vtags = _viewer()
    prune, server.prune_cache = server.prune_cache, lambda *a, **k: 0    # read-only: no icon-cache cleanup thread
    try:
        st = server.State(Path(MOD).parent.parent)
    finally:
        server.prune_cache = prune
    src = st.source(SOURCE)
    runs = st.runs(src)
    shared = server._shared(st, src)
    pre = marks.load_tag_prefill()
    if pre["source"].lower() != SOURCE.lower():
        raise RuntimeError("the guesses file is for %r, not %s" % (pre["source"], SOURCE))
    picks = {}
    for t in marks.load_tags()["tags"]:
        if str(t.get("source", "")).lower() == SOURCE.lower():
            picks.setdefault(str(t["type"]).lower(), {})[t["group"]] = t["value"]
    out = {}
    for t, unit_runs in runs.items():
        base = dict(pre["units"].get(t) or {})
        if not base and t not in picks:
            continue
        eff, where = sources(unit_runs, picks.get(t, {}), base, shared.get(t, {}), pre["unsure"].get(t, []))
        out[t] = {"runs": unit_runs, "tags": eff, "src": where}
    return out
