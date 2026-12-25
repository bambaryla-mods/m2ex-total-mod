"""Role tags of the Warcraft orcs among the Tanarukk: they beat the guesses (tag_prefill.py calls ruled() last); the user's
picks in the viewer still win. Armour levels: "armour" / "helmet" = the first one, "@n" = the n-th upgrade."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "..", "Medieval2-GUI-Toolkit", "config", "tag_prefill.json")

COMMON = dict(social="soldier", homeland="hills", species="orcs", nation="Tanarukk")
# bare leather harness / mail and leather / horned helmet and plates / black plate with a horned open helmet
MILITIA = {"kind": "militia", "level": "recruit", "armour": "leather", "helmet": "none", "armour@1": "chainmail",
           "helmet@1": "half", "armour@2": "lamellar", "helmet@2": "full", "armour@3": "halfplate", "helmet@3": "full"}
BLACKROCK = {"kind": "professional", "level": "professional", "armour": "halfplate", "helmet": "none",
             "armour@1": "plate", "helmet@1": "full"}
TABLE = {**{f"tan_militia_{k}": {**COMMON, **MILITIA} for k in ("great_axe", "axe", "spear", "javelin")},
         "tan_blackrock": {**COMMON, **BLACKROCK},
         **{t: {**COMMON, "kind": "militia", "level": "recruit", "armour": "none", "helmet": "none"}
            for t in ("tan_ballista", "tan_catapult")}}                                          # peon crews


def ruled(units):
    """guesses {type lower: tags} with the table's units set"""
    out = dict(units)
    out.update({t: dict(tags) for t, tags in TABLE.items() if t in units})
    return out


def write(on=True):
    """set (or take out) these units in the viewer's guesses file, nothing else"""
    with open(OUT, encoding="utf-8") as fh:
        doc = json.load(fh)
    for t, tags in TABLE.items():
        doc["unsure"].pop(t, None)
        if on:
            doc["units"][t] = dict(tags)
        else:
            doc["units"].pop(t, None)
    with open(OUT + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1, ensure_ascii=False, sort_keys=True)
    os.replace(OUT + ".tmp", OUT)
