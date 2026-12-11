"""Armour and helmet per armour-upgrade level of a unit.

A unit's armour upgrades swap its model (armour_ug_models), so the armour and the helmet are tagged once per
model: the first with the plain groups "armour" / "helmet", a later one with "armour@<i>" / "helmet@<i>", where i
is the model's place in the unit file's armour_ug_models (neighbouring levels on one model are one row, named by
the first).

A level nobody filled is guessed: from its own model when the guesses file carries one for it (a level that was
looked at), else from the level before it: the armour one step up the ladder, the helmet the one that goes with
that armour but never worse than before. `effective` is the one place that says what a unit's tags are (pick, else
guess); the stat tool reads it.

What the user picked on one unit is the guess on every unit with the same body (`shared_guesses`; user 2026-12-08:
"all hunters' order units share the same base model/textureset, they just differ in weapons ... So i end up setting
up the same relations over and over"): armour and helmet for a level with the same model or a twin of it (the same
body with other weapons, config/model_twins.json, written by SS6.3's _session_tools/model_twins.py), and class,
training kind, homeland and nation for a unit whose first level has that body. A shared guess beats the guesses
file and is not "unsure". The training level is not shared: gun crews differ from the infantry they share a body
with (on the user's picks, 88% agreed, against 96-100% for the shared rows).

The ladder is the armour list itself, for everyone (the user's upgrade picks of 2026-12-08: of 258 upgrades they
filled, 131 went one step up it, 65 two, 34 none; from chainmail they went to scaled or lamellar, hardly ever
straight to half plate). The helmets that go with an armour are the ones the user gave it most.
"""
from __future__ import annotations

PER_LEVEL = ("armour", "helmet")
SHARED_UNIT = ("social", "kind", "homeland", "nation")     # the rows of the whole unit that follow its first body
MAX_LEVELS = 63

LADDER = ("none", "leather", "chainmail", "scaled", "lamellar", "halfplate", "plate", "advplate")
HELMETS = ("none", "cap", "half", "full", "advanced")
HELMET_OF = {"none": "none", "leather": "cap", "chainmail": "half", "scaled": "half", "lamellar": "full",
             "halfplate": "full", "plate": "full", "advplate": "advanced"}


def level_group(base: str, idx: int) -> str:
    return base if idx == 0 else f"{base}@{idx}"


def split_group(group: str) -> tuple:
    """("armour", 2) for "armour@2", ("social", 0) for "social"; ValueError for a malformed level."""
    if "@" not in group:
        return group, 0
    parts = group.split("@")
    if len(parts) != 2 or not parts[1].isdigit() or not 1 <= int(parts[1]) <= MAX_LEVELS:
        raise ValueError(f"bad level in {group!r}")
    return parts[0], int(parts[1])


def level_runs(levels: list) -> list:
    """[{idx, level, model}]: one per model of the unit's armour levels ([{level, model}] in unit-file order)."""
    runs = []
    for i, x in enumerate(levels or []):
        if runs and runs[-1]["model"].lower() == str(x["model"]).lower():
            continue
        runs.append({"idx": i, "level": x["level"], "model": x["model"]})
    return runs


def next_armour(armour: str) -> str:
    """one step up the ladder (the top stays the top)"""
    if armour not in LADDER:
        return armour
    return LADDER[min(LADDER.index(armour) + 1, len(LADDER) - 1)]


def _better_helmet(a: str, b: str) -> str:
    known = [h for h in (a, b) if h in HELMETS]
    return max(known, key=HELMETS.index) if known else ""


def level_guesses(runs: list, picks: dict, base: dict) -> dict:
    """{"armour@i": ..., "helmet@i": ...} for every level after the first. ``picks`` = the user's picks of this
    unit by group, ``base`` = the unit's guesses from the guesses file: its first level and any later level that
    was looked at (those keep their own guess, whatever the level before says)."""
    armour = picks.get("armour") or base.get("armour")
    helmet = picks.get("helmet") or base.get("helmet") or ""
    out = {}
    if not armour:
        return out
    for run in runs[1:]:
        ka, kh = level_group("armour", run["idx"]), level_group("helmet", run["idx"])
        out[ka] = base.get(ka) or next_armour(armour)
        armour = picks.get(ka) or out[ka]
        out[kh] = base.get(kh) or _better_helmet(helmet, HELMET_OF.get(armour, ""))
        helmet = picks.get(kh) or out[kh]
    return out


def effective(runs: list, picks: dict, base: dict, shared: dict = None) -> dict:
    """every tag of the unit, for every level: the user's pick, else what they picked for the same body on another
    unit (``shared`` = this unit's shared_guesses()["guess"]), else the guess"""
    out = dict(base, **(shared or {}))
    out.update(level_guesses(runs, picks, out))
    out.update(picks)
    return out


def _winner(votes: list) -> tuple:
    """(value, name of the unit it comes from): the value picked most, the latest pick on a tie"""
    count, latest = {}, {}
    for value, saved, name in votes:
        count[value] = count.get(value, 0) + 1
        if value not in latest or saved >= latest[value][0]:
            latest[value] = (saved, name)
    best = max(count, key=lambda v: (count[v], latest[v][0]))
    return best, latest[best][1]


def shared_guesses(all_runs: dict, picks: list, twin: dict, source: str = None) -> dict:
    """{unit type (lower): {"guess": {group: value}, "from": {group: the unit the value was picked on}}} for the
    rows a unit has no pick of its own for. ``all_runs`` = {unit type (lower): level_runs()}, ``picks`` = the
    saved tags [{source, type, name, group, value, saved}], ``twin`` = {model (lower): body id} of the models
    that share a body, ``source`` = count only the picks of this source."""
    by_model, by_body, by_unit, own = {}, {}, {}, {}
    for t in picks:
        type_ = str(t.get("type", "")).lower()
        runs = all_runs.get(type_)
        if not runs or (source is not None and str(t.get("source", "")).lower() != source.lower()):
            continue
        try:
            base, idx = split_group(str(t.get("group", "")))
        except ValueError:
            continue
        vote = (t.get("value"), str(t.get("saved") or ""), str(t.get("name") or t.get("type")))
        if not vote[0]:
            continue
        if base in PER_LEVEL:
            model = next((r["model"].lower() for r in runs if r["idx"] == idx), None)
            if model is None:
                continue
            by_model.setdefault((model, base), []).append((type_, vote))
            if model in twin:
                by_body.setdefault((twin[model], base), []).append((type_, vote))
        elif base in SHARED_UNIT and idx == 0:
            first = runs[0]["model"].lower()
            by_unit.setdefault((twin.get(first, "model:" + first), base), []).append((type_, vote))
        else:
            continue
        own.setdefault(type_, set()).add(level_group(base, idx))
    out = {}
    for type_, runs in all_runs.items():
        mine, found = own.get(type_, ()), {}
        for r in runs:
            model = r["model"].lower()
            for base in PER_LEVEL:
                group = level_group(base, r["idx"])
                if group in mine:
                    continue
                # (the unit's own picks count here: an upgrade level with the body of an earlier one)
                votes = by_model.get((model, base)) or by_body.get((twin.get(model), base)) or []
                if votes:
                    found[group] = _winner([v for _who, v in votes])
        if runs:
            first = runs[0]["model"].lower()
            for base in SHARED_UNIT:
                votes = [v for who, v in by_unit.get((twin.get(first, "model:" + first), base), []) if who != type_]
                if votes and base not in mine:
                    found[base] = _winner(votes)
        if found:
            out[type_] = {"guess": {g: v for g, (v, _n) in found.items()},
                          "from": {g: n for g, (_v, n) in found.items()}}
    return out
