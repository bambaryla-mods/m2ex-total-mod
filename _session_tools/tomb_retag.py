"""Tomb undead one level tag down (user 2026-12-12: "the tomb guys in general are too hardcore ... need retagging").

The level tags were all guesses: plain tomb skeletons professional where the other undead skeletons are recruit.
professional -> recruit, veteran -> professional; both Ushabti stay elite (men.json already cuts them to 16 / 14).
A level the user has picked since is left alone. Re-runnable: LEVELS holds the target, so a second run sets 0 tags.
Run from _session_tools, then: python -m stat_generator --write; python -m horde_split.apply --kin --apply
"""
import os, shutil
from stat_generator import tagsrc

BACKUP = "tags.before_tomb_2026-12-12.json"
LEVELS = {
    "Tomb Skeleton Warriors": "recruit", "Tomb Skeleton Spearmen": "recruit", "Tomb Skeleton Archers": "recruit",
    "Tomb Skeleton Horsemen": "recruit", "Tomb Mummies": "recruit",
    "Tomb Skeleton Horse Archers": "professional", "Tomb Guard": "professional",
    "Tomb Guard Halberdiers": "professional", "Tomb Scorpion Legion": "professional",
    "Tomb Royal Guard": "professional",
}


def main():
    marks, _server, _tags = tagsrc._viewer()
    cfg = os.path.join(tagsrc.TOOLKIT, "config")
    if not os.path.exists(os.path.join(cfg, BACKUP)):
        shutil.copy2(os.path.join(cfg, "tags.json"), os.path.join(cfg, BACKUP))
    live = tagsrc.load_live()
    before = {t: dict(u["tags"]) for t, u in live.items()}
    n = 0
    for name, new in LEVELS.items():
        u = live[name.lower()]
        old = u["tags"].get("level")
        if old == new or u["src"].get("level") == "pick":
            continue
        marks.set_tag(tagsrc.SOURCE, name.lower(), name, "level", new)
        print("%-30s %s -> %s" % (name, old, new))
        n += 1
    print(n, "tags set")
    mine = {t.lower() for t in LEVELS}
    for t, u in tagsrc.load_live().items():
        for g, v in u["tags"].items():
            if t not in mine and before[t].get(g) != v:
                print("knock-on: %s %s %s -> %s" % (t, g, before[t].get(g), v))


if __name__ == "__main__":
    main()
