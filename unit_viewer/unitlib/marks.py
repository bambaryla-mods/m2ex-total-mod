"""Units the user marked "to delete" in the viewer, kept in one JSON file.

Written on every click, so closing the browser loses nothing. Nothing is ever
deleted from here: the file is a list for Claude to act on later.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import threading
from pathlib import Path

from . import tags as _tags

MARKS_FILE = Path(__file__).resolve().parents[1] / "config" / "to_delete.json"
_LOCK = threading.Lock()


def load() -> dict:
    try:
        data = json.loads(MARKS_FILE.read_text(encoding="utf-8"))
        if isinstance(data.get("to_delete"), list):
            return data
    except (OSError, ValueError, AttributeError):
        pass
    return {"to_delete": []}


def _save(data: dict) -> None:
    MARKS_FILE.parent.mkdir(parents=True, exist_ok=True)
    data["updated"] = _dt.datetime.now().isoformat(timespec="seconds")
    data["to_delete"].sort(key=lambda m: (m["source"].lower(), m["name"].lower()))
    tmp = MARKS_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, MARKS_FILE)


#: units yeeted from sources that are not library copies (the base game, SS6.3):
#: their files are never touched, the viewer just stops listing them
HIDDEN_FILE = MARKS_FILE.with_name("hidden.json")


def hidden_set() -> set:
    try:
        rows = json.loads(HIDDEN_FILE.read_text(encoding="utf-8")).get("hidden", [])
    except (OSError, ValueError, AttributeError):
        rows = []
    return {(r.get("source", "").lower(), r.get("type", "").lower()) for r in rows}


def hide(source: str, type_: str) -> None:
    with _LOCK:
        try:
            data = json.loads(HIDDEN_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        rows = [r for r in data.get("hidden", [])
                if (r.get("source", "").lower(), r.get("type", "").lower()) != (source.lower(), type_.lower())]
        rows.append({"source": source, "type": type_,
                     "hidden": _dt.datetime.now().isoformat(timespec="seconds")})
        HIDDEN_FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = HIDDEN_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps({"hidden": rows}, indent=1, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, HIDDEN_FILE)


#: "this upgrade level looks the same as the one before it" marks from the row view
SAME_FILE = MARKS_FILE.with_name("same_models.json")


def load_same() -> dict:
    try:
        data = json.loads(SAME_FILE.read_text(encoding="utf-8"))
        if isinstance(data.get("same"), list):
            return data
    except (OSError, ValueError, AttributeError):
        pass
    return {"same": []}


def set_same(source: str, type_: str, index: int, model: str, same_as: str, on: bool,
             action: str = "same") -> dict:
    """Mark (or unmark) level ``index`` of a unit's armour chain: action "same" =
    it looks the same as the level before it (``same_as``); "remove" = take the
    model off the unit (``same_as`` = the neighbouring model that takes over)."""
    if action not in ("same", "remove"):
        raise ValueError("action must be same or remove")
    if not source or not type_ or not model or not same_as:
        raise ValueError("source, type, model and same_as are required")
    with _LOCK:
        data = load_same()
        key = (source.lower(), type_.lower(), int(index), action)
        data["same"] = [m for m in data["same"]
                        if (m.get("source", "").lower(), m.get("type", "").lower(), int(m.get("index", -1)),
                            m.get("action", "same")) != key]
        if on:
            data["same"].append({"source": source, "type": type_, "index": int(index), "model": model,
                                 "same_as": same_as, "action": action,
                                 "marked": _dt.datetime.now().isoformat(timespec="seconds")})
        data["same"].sort(key=lambda m: (m["source"].lower(), m["type"].lower(), m["index"]))
        data["updated"] = _dt.datetime.now().isoformat(timespec="seconds")
        SAME_FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = SAME_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, SAME_FILE)
        return data


def set_mark(source: str, type_: str, name: str, on: bool) -> dict:
    if not source or not type_:
        raise ValueError("source and type are required")
    with _LOCK:
        data = load()
        key = (source.lower(), type_.lower())
        data["to_delete"] = [m for m in data["to_delete"]
                             if (m.get("source", "").lower(), m.get("type", "").lower()) != key]
        if on:
            data["to_delete"].append({"source": source, "type": type_, "name": name or type_,
                                      "marked": _dt.datetime.now().isoformat(timespec="seconds")})
        _save(data)
        return data


#: free-text comments on units, typed in the viewer next to the unit's name
NOTES_FILE = MARKS_FILE.with_name("comments.json")


def load_notes() -> dict:
    try:
        data = json.loads(NOTES_FILE.read_text(encoding="utf-8"))
        if isinstance(data.get("comments"), list):
            return data
    except (OSError, ValueError, AttributeError):
        pass
    return {"comments": []}


def set_note(source: str, type_: str, name: str, text: str) -> dict:
    """Save (or, with empty text, drop) the comment on one unit."""
    if not source or not type_:
        raise ValueError("source and type are required")
    text = text.strip()
    with _LOCK:
        data = load_notes()
        key = (source.lower(), type_.lower())
        data["comments"] = [c for c in data["comments"]
                            if (c.get("source", "").lower(), c.get("type", "").lower()) != key]
        if text:
            data["comments"].append({"source": source, "type": type_, "name": name or type_, "comment": text,
                                     "saved": _dt.datetime.now().isoformat(timespec="seconds")})
        data["comments"].sort(key=lambda c: (c["source"].lower(), c["type"].lower()))
        data["updated"] = _dt.datetime.now().isoformat(timespec="seconds")
        NOTES_FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = NOTES_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, NOTES_FILE)
        return data


#: tiers the user picked in the viewer (Militia / Professional / Elite / Royal checkboxes); they override the
#: tier SS6.3's own files give a unit (unitlib/ss63meta.py). Royal = a step above Elite, not used by the mod yet.
TIERS_FILE = MARKS_FILE.with_name("tiers.json")
TIER_IDS = ("militia", "prof", "elite", "royal")


def load_tiers() -> dict:
    try:
        data = json.loads(TIERS_FILE.read_text(encoding="utf-8"))
        if isinstance(data.get("tiers"), list):
            return data
    except (OSError, ValueError, AttributeError):
        pass
    return {"tiers": []}


def set_tier(source: str, type_: str, name: str, tier: str) -> dict:
    """Pick (or, with an empty tier, drop the pick of) one unit's tier."""
    if not source or not type_:
        raise ValueError("source and type are required")
    tier = (tier or "").strip().lower()
    if tier and tier not in TIER_IDS:
        raise ValueError(f"tier must be one of {', '.join(TIER_IDS)} or empty")
    with _LOCK:
        data = load_tiers()
        key = (source.lower(), type_.lower())
        data["tiers"] = [t for t in data["tiers"]
                         if (t.get("source", "").lower(), t.get("type", "").lower()) != key]
        if tier:
            data["tiers"].append({"source": source, "type": type_, "name": name or type_, "tier": tier,
                                  "saved": _dt.datetime.now().isoformat(timespec="seconds")})
        data["tiers"].sort(key=lambda t: (t["source"].lower(), t["type"].lower()))
        data["updated"] = _dt.datetime.now().isoformat(timespec="seconds")
        TIERS_FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = TIERS_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, TIERS_FILE)
        return data


#: tags the user gives SS6.3 units in the viewer (rows of checkboxes on the unit page); they are what the
#: stat tool will build a unit's numbers from. One pick per unit and group. ``values`` None = free text.
TAGS_FILE = MARKS_FILE.with_name("tags.json")
#: Claude's guess for every unit ({"source": "SS6.3", "units": {type lower: {group: value}}}), written by
#: SS6.3's _session_tools/tag_prefill.py; the page shows a guess ticked until the user picks something else
TAG_PREFILL_FILE = MARKS_FILE.with_name("tag_prefill.json")
#: the models that share a body ({"source": "SS6.3", "twin": {model (lower): body id}}), written by SS6.3's
#: _session_tools/model_twins.py: a pick on one unit is the guess on every unit with that body (unitlib/tags.py)
MODEL_TWINS_FILE = MARKS_FILE.with_name("model_twins.json")
NATION_MAX = 60
TAG_GROUPS = (
    ("armour", "Armor", (("none", "No Armor"), ("leather", "Leather"), ("chainmail", "Chainmail"), ("scaled", "Scaled"),
                         ("lamellar", "Lamellar"), ("halfplate", "Half Plate"), ("plate", "Plate"),
                         ("advplate", "Advanced Plate"))),
    ("helmet", "Helmet", (("none", "No Helmet"), ("cap", "Cap"), ("half", "Half Helmet"), ("full", "Full Helmet"),
                          ("advanced", "Advanced Helmet"))),
    ("social", "Social class", (("slave", "Slave"), ("peasant", "Peasant"), ("citizen", "Citizen"),
                                ("sellsword", "Sellsword"), ("soldier", "Soldier"), ("noble", "Noble"))),
    ("kind", "Training kind", (("none", "None"), ("militia", "Militia"), ("professional", "Professional"),
                               ("oldguard", "Old Guard"))),
    ("level", "Training level", (("none", "None"), ("recruit", "Recruit"), ("professional", "Professional"),
                                 ("veteran", "Veteran"), ("elite", "Elite"))),
    ("homeland", "Homeland", (("grasslands", "Grasslands"), ("hills", "Hills"), ("mountains", "Mountains"),
                              ("riverside", "Riverside"), ("rural", "Rural"), ("steppes", "Steppes"),
                              ("coast", "Coast"), ("desert", "Desert"), ("forest", "Forest"))),
    ("species", "Species", (("commonwealth", "Commonwealth"), ("eneidain", "Eneidain"), ("northmen", "Northmen"),
                            ("europeans", "Europeans"), ("easterlings", "Easterlings & Southrons"), ("elves", "Elves"),
                            ("dwarves", "Dwarves"), ("orcs", "Orcs"), ("undead", "Undead"), ("beastmen", "Beastmen"),
                            ("daemons", "Daemons"))),
    ("nation", "Nation", None),
)
_TAG_VALUES = {g: (None if vals is None else tuple(v for v, _ in vals)) for g, _, vals in TAG_GROUPS}


def tag_groups() -> list:
    """The groups in page order, as the page gets them."""
    return [{"id": g, "label": label, "per_level": g in _tags.PER_LEVEL,
             "values": None if vals is None else [{"id": v, "label": text} for v, text in vals]}
            for g, label, vals in TAG_GROUPS]


def _still_offered(tag) -> bool:
    try:
        return clean_tag(tag.get("group", ""), tag.get("value", "")) == (tag.get("group"), tag.get("value"))
    except (ValueError, AttributeError):
        return False


def load_tags() -> dict:
    try:
        data = json.loads(TAGS_FILE.read_text(encoding="utf-8"))
        if isinstance(data.get("tags"), list):
            data["tags"] = [t for t in data["tags"] if _still_offered(t)]     # the lists of values have changed before
            return data
    except (OSError, ValueError, AttributeError):
        pass
    return {"tags": []}


def load_tag_prefill() -> dict:
    try:
        data = json.loads(TAG_PREFILL_FILE.read_text(encoding="utf-8"))
        if isinstance(data.get("units"), dict):
            unsure = data.get("unsure")
            return {"source": str(data.get("source") or ""), "units": data["units"],
                    # the rows whose guess wants a look: {unit type (lower): [group, ...]}
                    "unsure": {str(t).lower(): [g for g in groups if isinstance(g, str)]
                               for t, groups in unsure.items() if isinstance(groups, list)}
                    if isinstance(unsure, dict) else {}}
    except (OSError, ValueError, AttributeError):
        pass
    return {"source": "", "units": {}, "unsure": {}}


def load_model_twins() -> dict:
    try:
        data = json.loads(MODEL_TWINS_FILE.read_text(encoding="utf-8"))
        if isinstance(data.get("twin"), dict):
            return {"source": str(data.get("source") or ""),
                    "twin": {str(m).lower(): str(b) for m, b in data["twin"].items()}}
    except (OSError, ValueError, AttributeError):
        pass
    return {"source": "", "twin": {}}


def clean_tag(group: str, value: str) -> tuple:
    """(group, value) as stored; ValueError when the group or the value is not one the page offers. The armour
    and the helmet of a later armour level are the groups "armour@<i>" / "helmet@<i>" (unitlib/tags.py)."""
    base, idx = _tags.split_group((group or "").strip().lower())
    if base not in _TAG_VALUES or (idx and base not in _tags.PER_LEVEL):
        raise ValueError(f"group must be one of {', '.join(_TAG_VALUES)}"
                         f" (or {' / '.join(g + '@<level>' for g in _tags.PER_LEVEL)})")
    group = _tags.level_group(base, idx)
    value = " ".join((value or "").split())
    allowed = _TAG_VALUES[base]
    if allowed is None:
        if len(value) > NATION_MAX:
            raise ValueError(f"{group} is at most {NATION_MAX} characters")
        return group, value
    value = value.lower()
    if value and value not in allowed:
        raise ValueError(f"{group} must be one of {', '.join(allowed)} or empty")
    return group, value


def set_tag(source: str, type_: str, name: str, group: str, value: str) -> dict:
    """Pick (or, with an empty value, drop the pick of) one tag of one unit."""
    if not source or not type_:
        raise ValueError("source and type are required")
    group, value = clean_tag(group, value)
    with _LOCK:
        data = load_tags()
        key = (source.lower(), type_.lower(), group)
        data["tags"] = [t for t in data["tags"]
                        if (t.get("source", "").lower(), t.get("type", "").lower(), t.get("group", "")) != key]
        if value:
            data["tags"].append({"source": source, "type": type_, "name": name or type_, "group": group,
                                 "value": value, "saved": _dt.datetime.now().isoformat(timespec="seconds")})
        data["tags"].sort(key=lambda t: (t["source"].lower(), t["type"].lower(), t["group"]))
        data["updated"] = _dt.datetime.now().isoformat(timespec="seconds")
        TAGS_FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = TAGS_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, TAGS_FILE)
        return data
