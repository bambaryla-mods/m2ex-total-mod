"""Orc units speak with the orc voice (user 2026-12-01).

The orc voice in SS6.3 is the `German` accent (descr_sounds_accents.txt gives it to Mordor, Yrch, Goblins, Uruks,
Tanarukk, Scros, Ondonti, Hell Host, Rebels; its lines are the orc_* recordings - user confirmed in game).
These orc units overrode it with an `accent` line of their own:
  Uruks          - Uruk select calls but mostly human English order lines
  UrukPikes / Berserkers - Uruk mixes
  IsengardUruks  - an accent the compiled data/sounds/events.dat does not have at all
or had no line and took Angmar's English (the two Warg rider units: Mordor-orc models).
Each gets `accent German`.

usage:  python orc_accents.py            # dry run
        python orc_accents.py --apply
        python orc_accents.py --remove   # put every unit's original line back
"""
import json, re, shutil, sys
from pathlib import Path

MOD = Path(__file__).resolve().parents[1]
EDU = MOD / "data" / "export_descr_unit.txt"
BK = MOD / "_backup_orc_accents_2026-12-01"
MANIFEST = BK / "manifest.json"
ACCENT = "German"
UNITS = [
    # Yrch, accent Uruks / UrukPikes / Berserkers / IsengardUruks
    "Uruk-Hai Raiders", "Uruk Cleavers", "Uruk-Hai Infantry", "Uruk-Hai Pikemen", "Berserkers",
    "Uruk-Hai Crossbow", "Uruk-Hai Bodyguards", "me_lurtz_s_hunting_pack", "me_uruk_hai_spearguard",
    "me_uruk_hai_crossbow",
    # Tanarukk, accent Uruks
    "Mutate Boyz", "Mutate Stabbas", "Mutate Arrer Boyz", "Savage Mutates", "Black Orc Destroyers",
    "Mutate Boar Boyz",
    # Angmar's orc warg riders, no accent line (Angmar = English)
    "Warg Raiders", "Warg Javelins",
]


def blocks(text):
    return re.split(r"(?=\ntype\s)", text)


def type_of(b):
    m = re.search(r"^\s*type\s+(.+?)\s*$", b, re.M)
    return m.group(1) if m else None


def main():
    text = open(EDU, encoding="latin-1", newline="").read()   # the EDU mixes CRLF and LF: keep both
    found = {type_of(b): b for b in blocks(text) if type_of(b) in UNITS}
    missing = [u for u in UNITS if u not in found]
    if missing:
        sys.exit(f"not in the EDU: {missing}")
    if "--remove" in sys.argv:
        return remove(text)
    for u in UNITS:
        old = re.search(r"^accent[ \t]+(\S+)", found[u], re.M)
        print(f"  {u:30} {old.group(1) if old else '(none)':14} -> {ACCENT}")
    if "--apply" not in sys.argv:
        return
    BK.mkdir(parents=True, exist_ok=True)
    if not (BK / "export_descr_unit.txt").exists():
        shutil.copy2(EDU, BK / "export_descr_unit.txt")
    man = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}
    out = []
    for b in blocks(text):
        t = type_of(b)
        if t in UNITS:
            old = re.search(r"^accent[ \t]+(\S+)[^\r\n]*", b, re.M)
            if t not in man:                                  # remember the ORIGINAL line only
                man[t] = old.group(0) if old else None
            if old:
                b = b[:old.start()] + f"accent           {ACCENT}" + b[old.end():]
            else:
                vt = re.search(r"^voice_type[^\r\n]*(\r?\n)", b, re.M)
                b = b[:vt.end()] + f"accent           {ACCENT}" + vt.group(1) + b[vt.end():]
        out.append(b)
    open(EDU, "w", encoding="latin-1", newline="").write("".join(out))
    MANIFEST.write_text(json.dumps(man, indent=1), encoding="utf-8")
    print(f"{len(UNITS)} units now accent {ACCENT}")


def remove(text):
    if not MANIFEST.exists():
        print("nothing to remove")
        return
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    out = []
    for b in blocks(text):
        t = type_of(b)
        if t in man:
            line = re.search(rf"^accent[ \t]+{ACCENT}[ \t]*(\r?\n)", b, re.M)
            if line:
                b = b[:line.start()] + (man[t] + line.group(1) if man[t] else "") + b[line.end():]
        out.append(b)
    open(EDU, "w", encoding="latin-1", newline="").write("".join(out))
    MANIFEST.unlink()
    print(f"restored the accent lines of {len(man)} units")


if __name__ == "__main__":
    main()
