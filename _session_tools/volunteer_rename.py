"""Renames the 7 Commonwealth "Mercenary ..." barracks units to "Volunteer ..." in data/text/export_units.txt and
rewrites their descriptions from sell-swords to town volunteers (user, 2026-11-19; FEATURES_army.md section 3).

Only the display name and _descr lines of these keys change; EDU type names stay, so nothing else breaks.
The file is UTF-16LE with CRLF; the BOM and line ends are kept. Backup: data/_backup_volunteer_text_<date>/.
Run: python _session_tools/volunteer_rename.py [--apply]
"""
import shutil
import sys
from datetime import date
from pathlib import Path

MOD = Path(__file__).resolve().parent.parent
TXT = MOD / "data/text/export_units.txt"

OPEN = ("Not every man of the Commonwealth is a soldier by trade. When the Crown calls, the towns answer: craftsmen, "
        "journeymen and farmers' sons sign on for a few years under a captain from their own town, and the company "
        "carries the town's name into the field. They are no professionals, but they know what they fight for: their "
        "town, their families and the Rzeczpospolita.")
CLOSE = ("Volunteers serve for a term, not for life. When it runs out they want to go home, and the Crown must pay "
         "them to stay, hold them by force, or let them go back to their town.")
MIDDLE = {
    "LuchnikiC": "This archer band's equipment is based on the Ruthenian archers, and will surely fill any space where there is a lack of archers.",
    "carlsson_cav": "This cavalry band's equipment and tactics are based on the Britonus cuirassier platoons. They additionally use shields, and can replace light or heavy cavalry where none other is available.",
    "bord_spe": "This spearmen band's equipment and tactics are based on the common spearmen of the world. They are medium-armoured spearmen with spears and shields.",
    "carlsson_inf": "This infantry band's equipment and tactics are based on the Polonus knights. Their armours are lighter and they are generally less skilled, but they can fill the void of a general purpose heavy infantry if needed.",
    "Crusader_Sergeants": "These lightly equipped spearmen are used as common watchmen. They are not fit for frontline combat and should be mostly used for securing trade routes and garrison duty.",
    "merc_cuirassiers": "The only unique formation among the volunteer companies are the reiters. The reiters are mounted shooters, carrying shortened rifles. Their main use is the harassment of the enemy lines, though they do fare well in quick hit-and-run charges, due to their full-body armours.",
    "Wolosi": "These are men from the town's poorer streets, refugees and displaced villagers among them, who took up the town's colours on horseback. They are not very skilful nor durable, but they are cheap and may be raised in droves. Mounted and armed with bows.",
}
NAMES = {
    "LuchnikiC": "Volunteer Archers",
    "carlsson_cav": "Volunteer Cavalry",
    "bord_spe": "Volunteer Spearmen",
    "carlsson_inf": "Volunteer Infantry",
    "Crusader_Sergeants": "Volunteer Watchmen",
    "merc_cuirassiers": "Volunteer Reiters",
    "Wolosi": "Volunteer Horse Archers",
}
SHORT = {"Crusader_Sergeants": "Town volunteers with spears, fit for watch and garrison duty rather than the battle line."}


def main():
    raw = TXT.read_bytes()
    bom = raw[:2] == b"\xff\xfe"
    text = raw[2:].decode("utf-16-le") if bom else raw.decode("utf-16-le")
    lines = text.split("\r\n")
    out, i, changed = [], 0, 0
    while i < len(lines):
        ln = lines[i]
        key = ln[1:ln.index("}")] if ln.startswith("{") and "}" in ln else None
        if key in NAMES and ln[len(key) + 2:] != NAMES[key]:
            out.append("{%s}%s" % (key, NAMES[key])); changed += 1; i += 1; continue
        if key and key.endswith("_descr_short") and key[:-12] in SHORT:
            out.append("{%s}%s" % (key, SHORT[key[:-12]])); changed += 1; i += 1; continue
        if key and key.endswith("_descr") and key[:-6] in MIDDLE:
            # the description runs until the next "{" line or the "¬---" separator
            j = i + 1
            while j < len(lines) and not lines[j].startswith("{") and not lines[j].startswith("¬"):
                j += 1
            out.extend(["{%s}%s" % (key, OPEN), "", MIDDLE[key[:-6]], "", CLOSE])
            changed += 1
            i = j
            continue
        out.append(ln)
        i += 1
    print(f"{changed} entries changed")
    if "--apply" not in sys.argv:
        print("dry run; --apply writes the file")
        return
    bdir = MOD / f"data/_backup_volunteer_text_{date.today().isoformat()}"
    bdir.mkdir(exist_ok=True)
    if not (bdir / TXT.name).exists():
        shutil.copy2(TXT, bdir / TXT.name)
    data = "\r\n".join(out).encode("utf-16-le")
    TXT.write_bytes((b"\xff\xfe" if bom else b"") + data)
    print(f"written; backup in {bdir}")


if __name__ == "__main__":
    main()
