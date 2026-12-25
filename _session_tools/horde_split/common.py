"""Shared table + helpers of the horde split (spec docs/superpowers/specs/2026-12-11-horde-split-design.md)."""
import os, json, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.abspath(os.path.join(HERE, "..", ".."))
SD = os.path.join(SS, "data")
STRAT_DIR = os.path.join(SD, "world", "maps", "campaign", "imperial_campaign")
BACKUP = os.path.join(SD, "_backup_horde_split_2026-12-11")
MANIFEST = os.path.join(HERE, "manifest.json")

# id -> kind (beast/dead), template (the old faction it splits from), shown name, horde flag, colours, adjective
FACTIONS = {
    "forest":       dict(kind="beast", template="forest", name="Forest Herds", adj="Forest Herd", horde=False,
                         colours=None),
    "ratswarm":     dict(kind="beast", template="forest", name="Gnawing Swarm", adj="Swarm", horde=False,
                         colours=((96, 84, 72), (180, 160, 120))),
    "ratclans":     dict(kind="beast", template="forest", name="Rat Clans", adj="Rat Clan", horde=False,
                         colours=((70, 110, 40), (200, 190, 60))),
    "marshkin":     dict(kind="beast", template="forest", name="Marsh Kin", adj="Marsh Kin", horde=True,
                         colours=((30, 110, 100), (200, 170, 90))),
    "lizards":      dict(kind="beast", template="forest", name="Lizard Hordes", adj="Lizard", horde=True,
                         colours=((0, 150, 170), (240, 210, 40))),
    "saurians":     dict(kind="beast", template="forest", name="Scaled Host", adj="Scaled", horde=True,
                         colours=((140, 180, 40), (120, 30, 20))),
    "undead":       dict(kind="dead", template="undead", name="Dead Kings of the Sands", adj="Sand-Dead",
                         horde=False, colours=None),
    "ironbound":    dict(kind="dead", template="undead", name="Armoured Dead", adj="Armoured Dead", horde=False,
                         colours=((150, 20, 30), (40, 40, 40))),
    "marshknights": dict(kind="dead", template="undead", name="Knights of the Marshes", adj="Marsh-Knight",
                         horde=True, colours=((70, 30, 90), (150, 200, 120))),
    "drowned":      dict(kind="dead", template="undead", name="Drowned Fleet", adj="Drowned", horde=True,
                         colours=((30, 50, 120), (110, 200, 190))),
    "cairndead":    dict(kind="dead", template="undead", name="Barrow Dead", adj="Barrow", horde=True,
                         colours=((140, 180, 205), (60, 70, 90))),
    "deadelves":    dict(kind="dead", template="undead", name="Undead Elves", adj="Dead Elf", horde=True,
                         colours=((205, 205, 230), (90, 20, 110))),
}
NEW = [f for f in FACTIONS if f not in ("forest", "undead")]
BEASTS = [f for f, v in FACTIONS.items() if v["kind"] == "beast"]
DEAD = [f for f, v in FACTIONS.items() if v["kind"] == "dead"]
HORDES = [f for f, v in FACTIONS.items() if v["horde"]]

BANNED_WORDS = ["Druchii", "Vampire", "Skaven", "Saurus", "Skink", "Kroxigor", "Argonian", "Daedroth", "Draugr",
                "Nurgl", "Thrafey", "Khulari", "Montalion", "Garlythi", "Vraseth", "Har Ganeth", "Stegadon",
                "Cold One", "Clanrat", "Bleaksword", "Dreadspear"]


def rd(path):
    """Raw text with newlines kept: latin-1 for data, utf-16 when the file has a BOM."""
    with open(path, "rb") as fh:
        raw = fh.read()
    if raw[:2] == b"\xff\xfe":
        return raw[2:].decode("utf-16-le")
    return raw.decode("latin-1")


def wr(path, text, like=None):
    """Write text in the encoding of `like` (default: path itself, if it exists)."""
    ref = like or path
    utf16 = False
    if os.path.exists(ref):
        with open(ref, "rb") as fh:
            utf16 = fh.read(2) == b"\xff\xfe"
    data = (b"\xff\xfe" + text.encode("utf-16-le")) if utf16 else text.encode("latin-1")
    tmp = path + ".tmp_hs"
    with open(tmp, "wb") as fh:
        fh.write(data)
    os.replace(tmp, path)


def backup(path):
    """Keep the first pre-split copy of a file (relative layout under BACKUP)."""
    rel = os.path.relpath(path, SS)
    dst = os.path.join(BACKUP, rel)
    if not os.path.exists(dst):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(path, dst)
    return dst


def load_manifest():
    return json.load(open(MANIFEST, encoding="utf-8")) if os.path.exists(MANIFEST) else {}


def save_manifest(m):
    json.dump(m, open(MANIFEST + ".tmp", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    os.replace(MANIFEST + ".tmp", MANIFEST)
