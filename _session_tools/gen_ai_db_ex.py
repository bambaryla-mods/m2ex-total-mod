"""Build data/descr_campaign_ai_db_ex.xml (2026-11-13, per-faction attitudes 2026-11-14).

M2EX only reads descr_campaign_ai_db_ex.xml (it never opens descr_campaign_ai_db.xml). This copies SavageAI
(data/descr_campaign_ai_db.xml, the source of truth) and appends one label per faction plus a "<faction>_surge" twin
for the factions that surge (campaign_script switches with link_faction_ai for ~40 turns after their escalation).

Every label = a SavageAI base label + entries built from attitudes.py (who likes / hates / never allies whom):
  base: "default" for everyone, "orcish" (the war-on-all horde label; the SavageAI label that was called "catholic" until 2026-12-04) for undead / forest / hell (undead style "hold" = turtle at war with all, 2026-12-06).
  The attitude entries go right AFTER the base's want_ally / want_peace modifiers and BEFORE its first terminal
  invade entry, so they have the last word on alliance/peace wishes and pick the invade type for their targets.
  Defend entries (alliance_against, pts_desire, border holding) go at the top of defend_decisions.
Also kept: "surge" (generic, unused unless a script links it).

run: python gen_ai_db_ex.py [--apply]
"""
import os, re, sys
from attitudes import relations, FACTIONS, STYLE, ORCS, DEAD

MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(MOD, "data", "descr_campaign_ai_db.xml")
OUT = os.path.join(MOD, "data", "descr_campaign_ai_db_ex.xml")
CS = os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign", "campaign_script.txt")
# factions that get a <faction>_surge twin: those campaign_script switches to a surge label
SURGERS = set(re.findall(r"link_faction_ai\s+(\w+)\s+\w*surge(?!\w)", open(CS, encoding="latin-1").read())) | {"hell"}
FRIENDLY = {"ally": 20, "like": 10, "appease": 5, "dawi": 10, "backstab": 10}


def entry(comment, mn, mx, att):
    a = lambda d: " ".join(f'{k}="{v}"' for k, v in d.items())
    s = f"\t\t\t<decision_entry>\n\t\t\t\t<!-- {comment} -->\n"
    if mn:
        s += f"\t\t\t\t<min_entry\t{a(mn)}/>\n"
    if mx:
        s += f"\t\t\t\t<max_entry\t{a(mx)}/>\n"
    return s + f"\t\t\t\t<faction_attitude\t{a(att)}/>\n\t\t\t</decision_entry>\n\n"


def E(comment, cond, att, cont, mx=None):
    """entry with the same min/max conditions unless mx is given; cont = continue flag."""
    att = dict(att); att["continue"] = "true" if cont else "false"
    return entry(comment, cond, cond if mx is None else mx, att)


def target_entries(a, t, kind, noally, near):
    """(defend, invade_modifiers, invade_terminals) for faction a towards t"""
    T = {"target_faction": t}
    TN = {"target_faction": t, "is_neighbour": "true"}
    d, m, x = "", "", ""
    if kind in FRIENDLY:
        m += E(f"{kind.upper()} {t}: want peace and an alliance", T,
               {"want_peace": "true", "want_ally": "true", "pts_alliance": FRIENDLY[kind]}, True)
        if kind == "dawi":
            m += E(f"DAWI {t}: offer to take them under our wing", T, {"want_offer_protect": "true"}, True)
            x += entry(f"DAWI {t}: late, unallied and far stronger -> bring them underfoot",
                       {"target_faction": t, "stance": "Neutral", "is_neighbour": "true", "turn_number": "80", "military_balance": "2.5"},
                       {"target_faction": t, "stance": "Neutral", "is_neighbour": "true"},
                       {"invade": "invade_buildup", "invade_priority": "600", "continue": "false"})
        if kind == "backstab":
            x += entry(f"BACKSTAB {t}: neighbour, ally or not, and we are 1.5x stronger -> strike",
                       {"target_faction": t, "stance": "Allied", "is_neighbour": "true", "military_balance": "1.5", "frontline_balance": "1.2"},
                       {"target_faction": t, "stance": "Neutral", "is_neighbour": "true"},
                       {"invade": "invade_opportunistic", "invade_priority": "800", "can_force_invade": "true", "continue": "false"})
        x += entry(f"{kind.upper()} {t}: never invade while not at war", {"target_faction": t, "stance": "Allied"},
                   {"target_faction": t, "stance": "Neutral"}, {"invade": "invade_none", "can_force_invade": "false", "continue": "false"})
    elif kind == "aloof":
        m += E(f"ALOOF {t}: peace, but we go our own way", T, {"want_peace": "true", "want_ally": "false", "pts_alliance": "-10"}, True)
        x += entry(f"ALOOF {t}: no invasion while not at war", {"target_faction": t, "stance": "Allied"},
                   {"target_faction": t, "stance": "Neutral"}, {"invade": "invade_none", "can_force_invade": "false", "continue": "false"})
    elif kind == "opportune":
        m += entry(f"OPPORTUNE {t}: both at war with someone -> an alliance of convenience",
                   {"target_faction": t, "stance": "Neutral", "num_enemies": "1", "target_num_enemies": "1"},
                   {"target_faction": t, "stance": "Neutral"}, {"want_ally": "true", "pts_alliance": "10", "continue": "true"})
        m += entry(f"OPPORTUNE {t}: after 20 turns the alliance has served its purpose",
                   {"target_faction": t, "stance": "Allied", "num_turns_allied": "20"}, {"target_faction": t, "stance": "Allied"},
                   {"want_ally": "false", "pts_alliance": "-40", "continue": "true"})
    elif kind == "wary":
        d += E(f"WARY {t}: hold the border", TN, {"defense": "defend_frontline"}, False)
    elif kind == "rival":
        d += E(f"RIVAL {t}: covet their land", T, {"pts_desire": "5", "alliance_against": "5"}, True)
        m += E(f"RIVAL {t}: neighbour -> extra invade priority", TN, {"invade_priority": "250"}, True)
    elif kind == "prey":
        d += E(f"PREY {t}: we want their land", T, {"pts_desire": "10", "alliance_against": "5"}, True)
        x += entry(f"PREY {t}: neighbour and not weaker -> conquer",
                   {"target_faction": t, "is_neighbour": "true", "frontline_balance": "1.0", "military_balance": "1.0"}, TN,
                   {"invade": "invade_buildup", "invade_priority": "1000", "can_force_invade": "true", "continue": "false"})
        m += E(f"PREY {t}: otherwise extra priority", T, {"invade_priority": "350"}, True)
    elif kind == "hate":
        d += E(f"HATED {t}: rally allies against them", T, {"alliance_against": "10", "pts_desire": "10"}, True)
        m += E(f"HATED {t}: no peace while at war", {"target_faction": t, "stance": "AtWar"}, {"want_peace": "false"}, True)
        x += entry(f"HATED {t}: neighbour and we hold the front -> invade",
                   {"target_faction": t, "is_neighbour": "true", "frontline_balance": "0.8"}, TN,
                   {"invade": "invade_buildup", "invade_priority": "900", "want_peace": "false", "continue": "false"})
        m += E(f"HATED {t}: otherwise extra priority", T, {"invade_priority": "400"}, True)
    elif kind == "fury":
        d += E(f"FURY {t}: rally everyone against them", T, {"alliance_against": "20", "pts_desire": "15"}, True)
        m += E(f"FURY {t}: war, never peace", T, {"at_war": "true", "want_peace": "false"}, True)
        x += entry(f"FURY {t}: neighbour and the front is not hopeless -> attack now",
                   {"target_faction": t, "is_neighbour": "true", "frontline_balance": "0.5"}, TN,
                   {"invade": "invade_immediate", "invade_priority": "1300", "can_force_invade": "true", "continue": "false"})
        m += E(f"FURY {t}: otherwise big extra priority", T, {"invade_priority": "600"}, True)
    if noally:
        m += E(f"NEVER ALLY {t}", T, {"want_ally": "false", "pts_alliance": "-50"}, True)
    if near:
        m += E(f"NEVER ALLY {t} while they are our neighbour", TN, {"want_ally": "false", "pts_alliance": "-50"}, True)
    return d, m, x


SURGE_INV = (entry("SURGE: neighbours we are not allied to are invaded", {"is_neighbour": "true", "frontline_balance": "0.7", "stance": "Neutral"},
                   {"is_neighbour": "true"},
                   {"invade": "invade_immediate", "invade_priority": "1100", "can_force_invade": "true", "continue": "false"})
             + entry("SURGE: any other neighbour gets extra priority", {"is_neighbour": "true"}, {"is_neighbour": "true"},
                     {"invade_priority": "500", "continue": "true"}))
WAR = {"at_war": "true", "want_peace": "false", "want_ally": "false"}
STYLE_INV = {
    # undead / forest: attack whoever is nearby, at once
    "frenzy": entry("FRENZY: every neighbour is attacked at once", {"is_neighbour": "true"}, {"is_neighbour": "true"},
                    {**WAR, "invade": "invade_immediate", "invade_priority": "1500", "can_force_invade": "true", "continue": "false"})
              + entry("FRENZY: everyone further away when a chance appears", None, None,
                      {**WAR, "invade": "invade_opportunistic", "invade_priority": "400", "can_force_invade": "true", "continue": "false"}),
    # hell: build up, strike where it is strongest, then the next one
    "methodical": entry("METHODICAL: a neighbour we clearly outmatch on the front -> the next conquest",
                        {"is_neighbour": "true", "frontline_balance": "1.2"}, {"is_neighbour": "true"},
                        {**WAR, "invade": "invade_buildup", "invade_priority": "1600", "can_force_invade": "true", "continue": "false"})
                  + entry("METHODICAL: other neighbours: build up first", {"is_neighbour": "true"}, {"is_neighbour": "true"},
                          {**WAR, "invade": "invade_buildup", "invade_priority": "600", "can_force_invade": "true", "continue": "false"})
                  + entry("METHODICAL: distant lands later, by sea", None, None,
                          {**WAR, "invade": "invade_buildup", "invade_priority": "150", "can_force_invade": "true", "continue": "false"}),
    # undead (user, 2026-12-06): turtle while at war with everyone - no invasion of anyone (only PLAYER_FIRST, placed
    # before this, still sends them at a human player)
    "hold": entry("HOLD: invade no one, at war or not", None, None,
                  {**WAR, "invade": "invade_none", "can_force_invade": "false", "continue": "false"}),
    # turtles: never start a war, take peace when offered
    "turtle": entry("TURTLE: never start a war", {"stance": "Allied"}, {"stance": "Neutral"},
                    {"invade": "invade_none", "can_force_invade": "false", "continue": "false"}),
}
# the undead go for the human player before anyone else (user, 2026-12-05); placed before the style's terminal
# entries, which match every target and would otherwise shadow them
PLAYER_FIRST = {
    "undead": entry("PLAYER FIRST: a human neighbour is attacked at once, before anyone else", {"is_neighbour": "true", "target_human": "true"},
                    {"is_neighbour": "true", "target_human": "true"},
                    {**WAR, "invade": "invade_immediate", "invade_priority": "3000", "can_force_invade": "true", "continue": "false"})
              + entry("PLAYER FIRST: a distant human player outranks every AI neighbour", {"is_neighbour": "false", "target_human": "true"},
                      {"is_neighbour": "false", "target_human": "true"},
                      {**WAR, "invade": "invade_buildup", "invade_priority": "1600", "can_force_invade": "true", "continue": "false"}),
}
TURTLE_MOD = entry("TURTLE: at war -> want peace", {"stance": "AtWar"}, {"stance": "AtWar"}, {"want_peace": "true", "continue": "true"})


def label_block(text, name):
    m = re.search(r'\n\t<faction_ai_label name="' + re.escape(name) + r'">.*?\n\t</faction_ai_label>', text, re.S)
    assert m, name
    return m.group(0)


def inject(block, new_name, defend="", invade=""):
    """defend -> top of defend_decisions; invade -> just after the last want_peace modifier (before the first terminal invade)."""
    block = re.sub(r'name="[^"]+"', f'name="{new_name}"', block, count=1)
    block = block.replace("<defend_decisions>\n", "<defend_decisions>\n\n" + defend, 1)
    k = block.index("<invasion_decisions>")
    ents = list(re.finditer(r"\t\t\t<decision_entry>.*?</decision_entry>\n", block[k:], re.S))
    last = max(i for i, e in enumerate(ents) if re.search(r'<faction_attitude[^>]*want_peace="\w+"[^>]*continue="true"', e.group(0)))
    pos = k + ents[last].end()
    return block[:pos] + "\n" + invade + block[pos:]


# the dead are indifferent to each other (user, horde split 2026-12-11): never at war, never allied, no invasion -
# a terminal entry per dead target, placed before PLAYER FIRST and the style's catch-all war entries (review I1)
def kin_peace(t):
    return entry(f"KIN {t}: the dead leave each other be", {"target_faction": t}, {"target_faction": t},
                 {"at_war": "false", "want_peace": "true", "want_ally": "false", "invade": "invade_none",
                  "can_force_invade": "false", "continue": "false"})


def build_n():
    raw = open(SRC, "rb").read().decode("latin-1")
    text = raw.replace("\r\n", "\n")
    REL, NOALLY, NEAR = relations()
    extra = []
    for a in FACTIONS:
        base = "orcish" if STYLE.get(a) in ("frenzy", "methodical", "hold") else "default"
        d = m = x = ""
        for t in FACTIONS + ["slave"]:
            if t == a:
                continue
            dd, mm, xx = target_entries(a, t, REL.get((a, t)), (a, t) in NOALLY, (a, t) in NEAR)
            if a in DEAD and t in DEAD:
                xx = kin_peace(t) + xx
            d += dd; m += mm; x += xx
        style = STYLE.get(a)
        if style == "turtle":
            m += TURTLE_MOD
        tail = PLAYER_FIRST.get("undead" if a in DEAD else a, "") + STYLE_INV.get(style, "")   # every dead domain (horde split 2026-12-11)
        extra.append((a, inject(label_block(text, base), a, d, m + x + tail)))
        if a in SURGERS:
            extra.append((a + "_surge", inject(label_block(text, base), a + "_surge", d, m + x + SURGE_INV + tail)))
    extra.append(("surge", inject(label_block(text, "default"), "surge", "", SURGE_INV)))
    names = [n for n, _ in extra]
    assert len(set(names)) == len(names)
    body = "\n\n\t<!-- ///// SS6.3 per-faction labels, generated by _session_tools/gen_ai_db_ex.py from attitudes.py ///// -->\n" + "\n".join(b for _, b in extra) + "\n"
    k = text.rindex("</root>")
    out = text[:k] + body + text[k:]
    assert out.count("<faction_ai_label ") == text.count("<faction_ai_label ") + len(extra)
    assert out.count("<decision_entry>") == out.count("</decision_entry>")
    return out, len(names)


def build():
    return build_n()[0]


def main():
    out, n = build_n()
    print(n, "labels added; file", len(out) // 1024, "KB")
    if "--apply" in sys.argv:
        open(OUT, "wb").write(out.replace("\n", "\r\n").encode("latin-1"))
        print("written", OUT, len(out.splitlines()), "lines")
    else:
        print("dry run")


main()
