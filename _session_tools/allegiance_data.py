"""Bodyguard allegiance data edits (2026-11-29, docs/superpowers/plans/2026-11-29-bodyguard-allegiance.md Task 3).

- EDCT: traits Apostate and Hunter_of_the_Dark appended AFTER the last trait (before the first Trigger), so traits
  already held on a running save keep their positions. One level each, no effects (their faith effects are scripted).
- export_vnvs.txt: their name / description / effects text.
- export_units.txt: the Order set renamed to the Order of the Black Laurel (display names only).
Backup: data/_backup_allegiance_2026-11-29/ (made before this tool, Task 1). Refuses a second run.
Usage: python allegiance_data.py --apply
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
EDCT = os.path.join(DATA, "export_descr_character_traits.txt")
VNVS = os.path.join(DATA, "text", "export_vnvs.txt")
UNITS = os.path.join(DATA, "text", "export_units.txt")
EDU = os.path.join(DATA, "export_descr_unit.txt")

TRAITS = {
    "Apostate": ("Apostate",
                 "Forswore the schools of the realm to walk his own road. Wherever he stands, the old faith of the "
                 "Commonwealth gains ground.",
                 "Faith of the Commonwealth spreads in his province"),
    "Hunter_of_the_Dark": ("Hunter of the Dark",
                           "A sworn brother of the orders that hunt what crawls out of the dark. Where he walks, the "
                           "dark faiths wither.",
                           "Dark faiths fade in his province"),
}
RENAME = {"Knights of origo": "Foot Knights of the Black Laurel", "Order Spearmen": "Black Laurel Spearmen",
          "Order Crossbowmen": "Black Laurel Crossbowmen", "Order Handgunners": "Black Laurel Handgunners",
          "Kislev Grifon legio": "Knights of the Black Laurel"}


def rd(p, enc):
    with open(p, encoding=enc, newline="") as fh:
        return fh.read()


def wr(p, enc, text):
    with open(p, "w", encoding=enc, newline="") as fh:
        fh.write(text)


def trait_block(name, nl):
    lines = [f"Trait {name}", " Characters family", "", f" Level {name}_L1", f"   Description {name}_L1_desc",
             f"   EffectsDescription {name}_L1_effects_desc", "   Threshold 1", "", ";------------------------------------------",
             "", ""]
    return nl.join(lines)


def edit_edct(t):
    nl = "\r\n" if "\r\n" in t else "\n"
    i = t.index(nl + "Trigger ") + len(nl)
    add = "".join(trait_block(n, nl) for n in TRAITS)
    return t[:i] + add + t[i:]


def edit_vnvs(v):
    nl = "\r\n" if "\r\n" in v else "\n"
    if not v.endswith(nl):
        v += nl
    for name, (title, desc, eff) in TRAITS.items():
        v += f"{{{name}_L1}}\t{title}{nl}{{{name}_L1_desc}}\t{desc}{nl}{{{name}_L1_effects_desc}}\t{eff}{nl}"
    return v


def edit_units(u, edu):
    for typ, name in RENAME.items():
        d = re.search(r"(?m)^type\s+%s\s*\r?\n(?:.*\r?\n)*?dictionary\s+(\S+)" % re.escape(typ), edu).group(1)
        u, n = re.subn(r"(?m)^\{%s\}[^\r\n]*" % re.escape(d), "{%s}%s" % (d, name), u, count=1)
        if n != 1:
            raise SystemExit(f"unit name line for {d} not found")
    return u


def main(argv):
    if "--apply" not in argv:
        print(__doc__)
        return 2
    t = rd(EDCT, "latin-1")
    if re.search(r"(?m)^Trait (Apostate|Hunter_of_the_Dark)\s*$", t):
        print("refused: the allegiance traits already exist (second run)")
        return 1
    v = rd(VNVS, "utf-16")
    u = rd(UNITS, "utf-16")
    edu = rd(EDU, "latin-1")
    t2, v2, u2 = edit_edct(t), edit_vnvs(v), edit_units(u, edu)   # everything computed before any write
    wr(EDCT, "latin-1", t2)
    wr(VNVS, "utf-16", v2)
    wr(UNITS, "utf-16", u2)
    print("traits appended: " + ", ".join(TRAITS) + "; Black Laurel names: " + str(len(RENAME)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
