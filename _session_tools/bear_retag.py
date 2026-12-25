"""Frostborn Bear Riders retagged (user 2026-12-14: "i want them more deadly"): professional, elite; were militia, professional.

Social stays slave, so they keep their 81 men. The same two values stand in barrow_batch.TAGS. Re-runnable.
Run from _session_tools, then: python -m stat_generator --write
Undo: clear the unit's two picks in the viewer (it had none before), put kind "militia" (the _D default) and level
"professional" back in barrow_batch.TAGS[FR], then --write again. Don't copy the whole backup back.
"""
import os, shutil
from stat_generator import tagsrc

BACKUP = "tags.before_bears_2026-12-14.json"
TAGS = {"frostborn_bear_riders": {"kind": "professional", "level": "elite"}}


def main():
    marks, _server, _tags = tagsrc._viewer()
    cfg = os.path.join(tagsrc.TOOLKIT, "config")
    if not os.path.exists(os.path.join(cfg, BACKUP)):
        shutil.copy2(os.path.join(cfg, "tags.json"), os.path.join(cfg, BACKUP))
    live = tagsrc.load_live()
    before = {t: dict(u["tags"]) for t, u in live.items()}
    n = 0
    for name, groups in TAGS.items():
        for group, new in groups.items():
            old = live[name]["tags"].get(group)
            if old == new:
                continue
            marks.set_tag(tagsrc.SOURCE, name, name, group, new)
            print("%s %s: %s -> %s" % (name, group, old, new))
            n += 1
    print(n, "tags set")
    for t, u in tagsrc.load_live().items():
        for g, v in u["tags"].items():
            if t not in TAGS and before[t].get(g) != v:
                print("knock-on: %s %s %s -> %s" % (t, g, before[t].get(g), v))


if __name__ == "__main__":
    main()
