"""Commonwealth militia and the Tanarukk line onto the design ladder (user 2026-12-09, "yes, do the retags").

Only GUESSED rows change (the user's picks stay):
- Commonwealth militia (home faction commonwealth, kind militia): guessed level recruit -> veteran
  (Eneidain militia are guessed professional / veteran; CW = eneidain stats, so CW militia beat Northmen professionals:
  simulated 22 x 72 men vs 21 x 65)
- Tanarukk line (nation Tanarukk, not noble): guessed kind -> professional, guessed level -> veteran
  (simulated 26 x 86 men: above CW professionals 27 x 65... by men, below CW elites; the three noble units already
  equal Hell's nobles)
Picks moved by set_tag become same-body guesses on twins: the run prints every OTHER unit whose tags changed.
Re-runnable: a second run sets 0 tags. Run from _session_tools.
"""
import json, os, shutil, sys
from stat_generator import tagsrc, __main__ as GM

BACKUP = "tags.before_cw_tanarukk_2026-12-09.json"


def plan(rows):
    out = []                                            # (type, name, row, old, new)
    for r in rows:
        t, src = r["tags"], r["src"]
        if r["home"] == "commonwealth" and t.get("kind") == "militia":
            if t.get("level") == "recruit" and src.get("level") != "pick":
                out.append((r["type"].lower(), r["name"], "level", "recruit", "veteran"))
        elif t.get("nation") == "Tanarukk" and t.get("social") != "noble":
            if t.get("kind") != "professional" and src.get("kind") != "pick":
                out.append((r["type"].lower(), r["name"], "kind", t.get("kind"), "professional"))
            if t.get("level") != "veteran" and src.get("level") != "pick":
                out.append((r["type"].lower(), r["name"], "level", t.get("level"), "veteran"))
    return out


def main():
    marks, _server, _tags = tagsrc._viewer()
    cfg = os.path.join(tagsrc.TOOLKIT, "config")
    if not os.path.exists(os.path.join(cfg, BACKUP)):
        shutil.copy2(os.path.join(cfg, "tags.json"), os.path.join(cfg, BACKUP))
        print("backup", os.path.join(cfg, BACKUP))
    rows = GM.build()[0]
    todo = plan(rows)
    before = {t: dict(u["tags"]) for t, u in tagsrc.load_live().items()}
    for t, name, g, old, new in todo:
        marks.set_tag(tagsrc.SOURCE, t, name, g, new)
        print("%-40s %-6s %s -> %s" % (name, g, old, new))
    print(len(todo), "tags set")
    after = {t: u["tags"] for t, u in tagsrc.load_live().items()}
    targets = {t for t, *_ in todo}
    moved = [(t, g, before[t].get(g), v) for t in after if t in before and t not in targets
             for g, v in after[t].items() if before[t].get(g) != v]
    print("knock-on (other units whose tags changed): %d" % len(moved))
    for t, g, old, new in moved:
        print("   %-40s %-8s %s -> %s" % (t, g, old, new))


if __name__ == "__main__":
    main()
