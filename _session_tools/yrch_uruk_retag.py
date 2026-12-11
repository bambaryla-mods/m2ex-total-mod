"""Yrch above the Uruks, option B (user 2026-12-09), plus Big Beast retags (Automatons, Olog-hai).

Only GUESSED rows change (picked rows are left alone, and the script refuses to overwrite one):
- Yrch rank and file: level professional -> veteran
- Uruk group (Uruks, Rath, Snow Orcs): guessed noble -> soldier, guessed oldguard -> professional,
  guessed elite -> veteran. The named leaders (Uruk Black Captains, Chieftain's Guard, Warlord's Guard)
  stay noble / oldguard / elite. Units whose noble is the user's pick keep it; their guessed oldguard / elite go down.
- tw_imperfect, tw_akhulahan (Automatons), Uruk Olog-hai + Uruk Armoured Olog-hai (trolls, review 2026-12-09):
  nation Big Beast
Run from _session_tools after backing up Medieval2-GUI-Toolkit/config/tags.json.
"""
import sys
from stat_generator import tagsrc

YRCH_VETERAN = ["gun_isengard_arq", "me_lurtz_s_hunting_pack", "me_uruk_hai_crossbow", "me_uruk_hai_spearguard",
                "uruk cleavers", "uruk-hai archers", "uruk-hai infantry", "uruk-hai pikemen", "uruk-hai raiders",
                "wargs", "yrch riflemen"]
URUK_DEMOTE = ["battle trolls", "black numenorians", "black spiders adult", "dismounted numenorians",
               "grail knights me", "me_melkor_s_chosen", "me_olog_hai", "me_temple_wards", "morgul uruks",
               "me_black_pit_berserkers", "me_mountain_deathspears", "me_mountain_uruks", "me_uruk_overseers",
               "me_blue_crag_orc_blunt", "me_bows_of_rath", "me_spears_of_rath", "me_swords_of_rath",
               "me_blue_crag_berserkers", "me_blue_crag_orc_javs",
               "me_black_hammerguard_of_angmar", "me_black_pikeguard_of_angmar"]
DOWN = {"social": {"noble": "soldier"}, "kind": {"oldguard": "professional"}, "level": {"elite": "veteran"}}
BIG_BEAST = {"tw_imperfect": "Automatons", "tw_akhulahan": "Automatons", "battle trolls": "Uruks",
             "me_olog_hai": "Uruks"}      # type: nation before
# the leaders share a body with Black Guard Riders ("black numenorians"), whose new picks would become their guesses:
# pin them as picks. (Blue Crag Arquebusiers, on the Bows of Rath body, take the soldier / professional on purpose.)
LEADERS = ["black numenorians1", "black numenorians2"]
LEADER_TAGS = {"social": "noble", "kind": "oldguard", "level": "elite"}


def plan(live):
    out = [(t, g, v, v) for t in LEADERS for g, v in LEADER_TAGS.items()]   # (type, group, old, new)
    for t in YRCH_VETERAN:
        out.append((t, "level", "professional", "veteran"))
    for t in URUK_DEMOTE:
        for g, step in DOWN.items():
            old = live[t]["tags"].get(g)
            if old in step:
                out.append((t, g, old, step[old]))
    for t, before in BIG_BEAST.items():
        out.append((t, "nation", before, "Big Beast"))
    return out


def main():
    marks, _server, _tags = tagsrc._viewer()
    live = tagsrc.load_live()
    names = {r["type"].lower(): r for r in marks.load_tags()["tags"]}
    todo, bad = [], []
    for t, g, old, new in plan(live):
        u = live[t]
        if u["tags"].get(g) == new and u["src"].get(g) == "pick":
            continue        # already done (the script can run again)
        if t in LEADERS:
            old = u["tags"].get(g)      # whatever the body share made of it
        if u["tags"].get(g) != old:
            bad.append("%s %s is %r, expected %r" % (t, g, u["tags"].get(g), old))
        elif u["src"].get(g) == "pick" and g != "nation":
            continue        # the user's pick stays
        else:
            todo.append((t, g, old, new))
    if bad:
        sys.exit("nothing changed:\n" + "\n".join(bad))
    for t, g, old, new in todo:
        name = (names.get(t) or {}).get("name") or t
        marks.set_tag(tagsrc.SOURCE, t, name, g, new)
        print("%-32s %-7s %s -> %s" % (t, g, old, new))
    print(len(todo), "tags set")


if __name__ == "__main__":
    main()
