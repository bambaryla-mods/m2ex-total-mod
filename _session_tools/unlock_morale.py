"""Undead collapse (2026-11-30): remove lock_morale from the undead RABBLE so it can break (and then falls dead,
script/ss63/undead_collapse.nut). The elite keep the lock. Only the `lock_morale` token on the stat_mental line changes; the morale number stays.

    python _session_tools/unlock_morale.py          # dry run: list what would change
    python _session_tools/unlock_morale.py --apply  # back up export_descr_unit.txt once, then write
"""
import os, re, shutil, sys

MOD = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
EDU = os.path.join(MOD, "data", "export_descr_unit.txt")
BACKUP_DIR = os.path.join(MOD, "data", "_backup_battle_doctrines_2026-11-30")

UNLOCK = [
    # undead rabble (21)
    "Undead Skeleton Warriors", "Undead Skeleton Spearmen", "Tomb Skeleton Warriors", "Tomb Skeleton Spearmen",
    "Tomb Skeleton Archers", "Undead Zombies", "Undead Crypt Ghouls", "Tomb Scorpion Legion", "Tomb Skeleton Horsemen",
    "Tomb Skeleton Horse Archers", "Wreck Zombie Gunners", "Wreck Zombie Pistoleers", "Wreck Zombie Firewater Mob",
    "Wreck Deck Gunners", "Wreck Men o Bones", "tw_draugr", "tw_draugr_archers", "tw_draugr_spearmen",
    "Tomb Skull Catapult", "Wreck Carronade", "Wreck Queen Bess",
    # the 4 hell rabble types were unlocked for the demon frenzy rule and locked again when the doctrines were
    # dropped (2026-12-01): Hell Nurglings, Hell Horrors, Hell Slaaneshi Champions, Hell Slaaneshi Knights
]

TYPE_RX = re.compile(r"^type\s+(.+?)\s*$")
LOCK_RX = re.compile(r",\s*lock_morale")


def unlock(text):
    """(new text, names changed). Idempotent: an already unlocked line is left alone."""
    want = set(UNLOCK)
    out, cur, changed = [], None, []
    for line in text.split("\n"):
        m = TYPE_RX.match(line)
        if m:
            cur = m.group(1)
        elif cur in want and line.startswith("stat_mental"):
            line, n = LOCK_RX.subn("", line)
            if n:
                changed.append(cur)
        out.append(line)
    return "\n".join(out), changed


def missing(text):
    """UNLOCK names with no type block in the EDU text (a typo would otherwise be silent)."""
    have = {m.group(1) for m in (TYPE_RX.match(l) for l in text.split("\n")) if m}
    return sorted(set(UNLOCK) - have)


def main():
    with open(EDU, encoding="utf-8", errors="surrogateescape", newline="") as f:
        text = f.read()
    gone = missing(text)
    if gone:
        print(f"NOT IN THE EDU: {', '.join(gone)}")
    new, names = unlock(text)
    print(f"{len(names)} types unlocked: {', '.join(names) if names else '-'}")
    if "--apply" not in sys.argv or not names:
        return
    os.makedirs(BACKUP_DIR, exist_ok=True)
    bak = os.path.join(BACKUP_DIR, "export_descr_unit.txt")
    if not os.path.exists(bak):
        shutil.copy2(EDU, bak)
        print(f"backup: {bak}")
    with open(EDU, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
        f.write(new)
    print("written")


if __name__ == "__main__":
    main()
