"""What the unit file says about a unit's gear (weapon per slot, shield, mount) and which units the game hands out.

Weapon, shield and mount are not tags (user, 2026-12-08): they are read here from export_descr_unit.txt.
"""
import glob, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
MOD = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
from tier_rebalance import edu as E

CAMPAIGN = os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign")
POLE_WORDS = ("halberd", "bill", "voulge", "glaive", "poleaxe", "pollaxe", "partisan", "guisarme", "bardiche",
              "naginata", "lochaber")
TWOHAND_WORDS = ("two-hand", "twohand", "two hand", "2h", "greatsword", "great sword", "zweihander", "claymore",
                 "great axe", "greataxe", "dane axe", "maul", "great hammer", "warhammer", "flamberge",
                 "doublehand", "double-hand")
# script files that only LIST units (sorting, recruit filter groups, research offers, upgrade chains, names): a unit
# named only there is not handed out by them
LISTING = {"army_sort_data.nut", "recruit_groups.nut", "research_groups.nut", "unit_upgrade_data.nut",
           "unit_names.nut", "battle_roster_data.nut", "letters_data.nut",
           "settlement_text_data.nut", "realm_data.nut", "region_titles.nut"}


def _fields(text):
    f = [x.strip() for x in text.split(",")]
    if len(f) > 1 and " " in f[0]:          # a missing comma ("9 3, no, ...") leaves two values in one field
        f[0:1] = f[0].split(None, 1)
    if len(f) > 1 and " " in f[1]:
        f[1:2] = f[1].split(None, 1)
    return f + [""] * (12 - len(f))


def _int(x):
    m = re.match(r"\s*(-?\d+)", x or "")
    return int(m.group(1)) if m else 0


def _speed(x):
    m = re.match(r"\s*(\d+(?:\.\d+)?)", x or "")
    return float(m.group(1)) if m else 1.0


def _slot(text, attr):
    f = _fields(text)
    return {"atk": _int(f[0]), "chg": _int(f[1]), "missile": f[2].lower(), "wtype": f[5].lower(),
            "tech": f[6].lower(), "damage": f[7].lower(), "sound": f[8].lower(),
            "attr": {a.strip().lower() for a in (attr or "").split(",") if a.strip()} - {"no"},
            "present": bool(text.strip())}


def parse(data):
    """every `type` block of a unit file: today's numbers and the raw weapon fields"""
    if isinstance(data, str):
        data = data.encode("latin-1")
    lines, blocks = E._blocks(data)
    out = []
    for s, e in blocks:
        raw = {}
        for line in lines[s:e]:
            key, _pre, val, _tail = E._split(line)
            if key is not None and key.decode() not in raw:
                raw[key.decode()] = val.decode("latin-1").strip()
        g = lambda k: raw.get(k, "")
        soldier = _fields(g("soldier"))
        arm = _fields(g("stat_pri_armour"))
        u = {"type": g("type"), "dictionary": g("dictionary"), "category": g("category").lower(),
             "cls": g("class").lower(), "mount_name": g("mount"), "own": [x.strip() for x in g("ownership").split(",") if x.strip()],
             "attributes": [x.strip() for x in g("attributes").split(",") if x.strip()],
             "men": _int(soldier[1]) if g("soldier") else _int(_fields(g("soldiers"))[0]), "hp": _int(_fields(g("stat_health"))[0]) or 1,
             "pri": _slot(g("stat_pri"), g("stat_pri_attr")), "sec": _slot(g("stat_sec"), g("stat_sec_attr")),
             "arm": _int(arm[0]), "dfn": _int(arm[1]), "shd": _int(arm[2]),
             "mor": _int(_fields(g("stat_mental"))[0]), "lock_morale": "lock_morale" in g("stat_mental"),
             "disc": _fields(g("stat_mental"))[1].lower(), "speed": _speed(g("move_speed_mod"))}
        out.append(u)
    return out


def missile_kind(s):
    name = s["missile"]
    if any(w in name for w in ("musket", "rifle")):
        return "musket"
    if "pistol" in name:
        return "pistol"
    if any(w in name for w in ("fire", "bomb", "naphtha", "nahptha", "grenade")):
        return "bomb"
    if any(w in name for w in ("bullet", "arquebus", "gun", "shot")) or "gunpowder" in s["tech"]:
        return "arquebus"
    if "ballista" in name:
        return "ballista"
    if "bolt" in name:
        return "xbow"
    if "arrow" in name:
        return "bow"
    if any(w in name for w in ("stone", "sling")):
        return "sling"
    if "axe" in name or (s["wtype"] == "thrown" and s["sound"] == "axe"):
        return "throwaxe"
    if "javelin" in name or "spear" in name or s["wtype"] == "thrown":
        return "javelin"
    return "bow"


def melee_kind(s, name, cavalry, shield, main=True):
    """``main`` = the unit's own fighting weapon (not the side arm of a missile unit or the second weapon of a
    lancer): only that one can be a lance, or a two-hander by its shape"""
    low = name.lower()
    if any(w in low for w in POLE_WORDS):          # halberds in pike formation are still halberds
        return "polearm"
    if {"long_pike", "short_pike"} & s["attr"]:
        return "pike"
    spearish = s["sound"] == "spear" or bool({"spear", "light_spear"} & s["attr"])
    if cavalry and spearish and main:
        return "lance"
    if any(w in low for w in TWOHAND_WORDS):
        return "twohand"
    if spearish:
        return "spear"
    if (main and s["sound"] in ("axe", "mace", "club") and "ap" in s["attr"] and shield == "none"
            and not cavalry):
        return "twohand"
    if s["sound"] == "axe":
        return "axe"
    if s["sound"] in ("mace", "club", "hammer"):
        return "mace"
    if s["sound"] == "knife":
        return "knife"
    return "sword"


HUGE_SHIELDS = {"qt_foot_knights", "brightwing_vindicators"}        # user 2026-12-13: "they have gigantic shields"


def shield_size(number, cavalry, tb):
    """the size whose from_* threshold is the highest one today's shield number reaches; 0 = none"""
    col = "from_cavalry" if cavalry else "from_infantry"
    reached = [(row[col], size) for size, row in tb["shield"].items() if row[col] and number >= row[col]]
    return max(reached)[1] if reached else "none"


def mount_kind(mount_name, tb):
    low = (mount_name or "").lower()
    if not low:
        return "none"
    for word, kind in tb["mount_words"]:
        if word in low:
            return kind
    return "horse"


def mount_word(mount_name, tb):
    """the mount_words.csv word that picked the mount kind ("" for no mount or the default horse)"""
    low = (mount_name or "").lower()
    return next((word for word, _kind in tb["mount_words"] if low and word in low), "")


def classify(u, tb, name=None):
    """facts for model.generate (levels are filled in by the caller from the viewer's armour-level runs)"""
    name = name or u["type"]
    cavalry = u["category"].startswith("cavalry") or bool(u["mount_name"])
    shield = "huge" if u["type"].lower() in HUGE_SHIELDS else shield_size(u["shd"], cavalry, tb)
    out = {"shield": shield, "mount": mount_kind(u["mount_name"], tb), "cavalry": cavalry, "levels": [0],
           "type": u["type"], "words": (name + " " + u["type"]).lower(), "mount_word": mount_word(u["mount_name"], tb)}
    ridden = out["mount"] == "beast"
    if ridden:
        out["crew"] = u["men"]          # crew of elephants, chariots, spiders...: keeps today's count (user 2026-12-09)
        out["crew_hp"] = u["hp"]        # and today's hit points (user 2026-12-09)
    for k in ("pri", "sec"):
        s = u[k]
        out[k], out[k + "_missile"] = "", ""
        if not s["present"] or s["wtype"] in ("", "no"):
            continue
        if s["missile"] not in ("", "no", "0"):
            out[k + "_missile"] = missile_kind(s)
        elif ridden and k == "sec" and s["atk"] > 0 and s["sound"] == "none":
            out[k] = "animal"           # the beast's own attack, from ridden.csv
            low = (u["mount_name"] or "").lower()
            out["animal"] = next((w for w in tb["ridden"] if w != "default" and w in low), "default")
        elif s["atk"] > 0 or k == "pri":
            out[k] = melee_kind(s, name, cavalry, shield, main=k == "pri")
    return out


# ------------------------------------------------------------------------------------------ obtainable units
_POOL = re.compile(r'(?m)^\s*recruit_pool\s+"([^"]+)"')
_UNIT = re.compile(r"(?m)^\s*unit\s+(.+?)\s+exp\s+\d")
_SCRIPT = re.compile(r"(?m)^[ \t]*(?:unit[ \t]+(.+?)[ \t]+exp[ \t]+\d"
                     r"|create_unit[ \t]+[^,\s]+,?[ \t]+(.+?),?[ \t]+num[ \t])")
_REBEL = re.compile(r"(?m)^[ \t]*unit[ \t]+([^\r\n;]+?)[ \t]*(?:;|\r?$)")
_QUOTED = re.compile(r'"([^"\r\n]{2,80})"')


def named_in(edb, strat, mercs, script, givers, rebels=""):
    """lower-case names of every unit the game hands out: recruit lines, start armies, mercenaries, the campaign
    script, the rebel armies the engine spawns (descr_rebel_factions) and the SS6.3 scripts that give units
    ({file name: text})"""
    out = {n.lower() for n in _POOL.findall(edb)}
    out |= {n.strip().lower() for n in _UNIT.findall(strat)}
    out |= {n.strip().lower() for n in _UNIT.findall(mercs)}
    out |= {(a or b).strip().lower() for a, b in _SCRIPT.findall(script)}
    out |= {n.strip().lower() for n in _REBEL.findall(rebels)}
    for name, text in givers.items():
        if os.path.basename(name) not in LISTING:
            out |= {q.lower() for q in _QUOTED.findall(text)}
    return out


def _read(path, enc="latin-1"):
    with open(path, encoding=enc, errors="replace") as f:
        return f.read()


def named_live():
    files = (glob.glob(os.path.join(MOD, "script", "ss63", "*.nut")) + glob.glob(os.path.join(MOD, "script", "*.nut"))
             + glob.glob(os.path.join(MOD, "youneuoy_data", "plugins", "lua", "*.lua")))
    return named_in(_read(os.path.join(MOD, "data", "export_descr_buildings.txt")),
                    _read(os.path.join(CAMPAIGN, "descr_strat.txt")),
                    _read(os.path.join(CAMPAIGN, "descr_mercenaries.txt")),
                    _read(os.path.join(CAMPAIGN, "campaign_script.txt")),
                    {p: _read(p, "utf-8") for p in files},
                    _read(os.path.join(MOD, "data", "descr_rebel_factions.txt")))


LEGION = re.compile(r"^\w+ (Militia|Professional|Elite) Legion \w")   # legion_rules.nut unitType(), built at run time

NO_LINES = set()             # units the user keeps without recruit lines (the Doomforge dwarves until they became refugees)


def handed_out(u, named):
    """named by a giver, a general's bodyguard (the engine picks general_unit units), a King's Legion type, or a unit the
    user keeps without recruit lines"""
    return (u["type"].lower() in named or "general_unit" in u["attributes"]
            or bool(LEGION.match(u["type"])) or u["type"].lower() in NO_LINES)
