"""Faction attitudes, the single source of truth (2026-11-14, user spec).
Used by gen_ai_db_ex.py (AI labels) and apply_attitudes.py (descr_strat standings / alliances / labels).

relations() -> (REL, NOALLY, NOALLY_NEAR)
  REL[(a, b)] = kind: how faction a treats faction b (directed)
  NOALLY      = {(a, b)}: a never allies b
  NOALLY_NEAR = {(a, b)}: a never allies b while b is a neighbour (Tanarukk vs other orcs)

kinds (standing a->b at turn 0, then AI behaviour):
  ally      0.80  wants peace + alliance, never invades b (unless at war)
  like      0.50  same, weaker alliance wish
  appease   0.40  same (Northmen towards Thorns)
  dawi      0.50  like + offers b protectorate; late (turn 80+), unallied and 2.5x stronger -> may invade b
  backstab  0.40  like, but invades an ally/neutral neighbour when 1.5x stronger (Sindar -> Eldar)
  aloof     0.10  peace, no alliance, no invasion (Dol Amroth -> Gondor/Arnor)
  opportune 0.20  allies only while both are at war with someone; alliance cools after 20 turns (Adunaim -> Imperium)
  kin       0.20  orc towards orc: no AI entries (the base label decides)
  neutral   0.00  explicit neutral (no AI entries)
  cool     -0.10  semi-neutral (no AI entries)
  wary     -0.20  no alliance; holds the border with b (defend_frontline)
  rival    -0.40  no alliance; extra invade priority if neighbour
  dislike  -0.50  no alliance (everyone -> orcs)
  prey     -0.40  wants b's land: invades a neighbouring b when not weaker
  hate     -0.80  invades a neighbouring b when the front is 0.8+, never wants peace
  fury     -1.00  attacks b at every chance (front 0.5+), at war from turn 0
  horde    -1.00  undead / forest / hell towards everyone
"""

FACTIONS = ("rhun gondor rohan galadhrim eldar dale undead hell silvan eriador yrch goblins uruks ondonti commonwealth "
            "arnor norgebor thorns harad alpenluin amroth europa forest dominion adunaim laconum svart imperium tanarukk "
            "lindon noldor scros duergar dunland variags anduin rhudaur "
            "ratswarm ratclans marshkin lizards saurians ironbound marshknights drowned cairndead deadelves "
            "numeriil sudmerigo").split()   # horde split 2026-12-11
ORCS = ["yrch", "goblins", "uruks", "ondonti", "tanarukk", "scros"]
ELVES = ["galadhrim", "eldar", "silvan", "lindon"]     # noldor (the evil Noldor) is not in the friendly elf group
DWARVES = ["norgebor", "alpenluin", "laconum", "svart", "duergar"]
NORTHMEN = ["rohan", "dale", "eriador", "thorns"]
DUNEDAIN = ["gondor", "arnor", "amroth"]          # + adunaim, who betrays them
BEASTS = ["forest", "ratswarm", "ratclans", "marshkin", "lizards", "saurians"]            # horde split 2026-12-11
DEAD = ["undead", "ironbound", "marshknights", "drowned", "cairndead", "deadelves"]
HORDES = DEAD + BEASTS + ["hell"]
MEN = ["rhun", "gondor", "rohan", "dale", "eriador", "commonwealth", "arnor", "thorns", "harad", "amroth", "europa", "dominion",
       "adunaim", "imperium", "dunland", "variags", "anduin", "rhudaur", "numeriil", "sudmerigo"]

STANDING = {"ally": 0.8, "like": 0.5, "appease": 0.4, "dawi": 0.5, "backstab": 0.4, "aloof": 0.1, "opportune": 0.2, "kin": 0.2, "neutral": 0.0,
            "cool": -0.1, "wary": -0.2, "rival": -0.4, "dislike": -0.5, "prey": -0.4, "hate": -0.8, "fury": -1.0, "horde": -1.0}
NO_ALLY_KINDS = {"aloof", "wary", "rival", "dislike", "prey", "hate", "fury", "horde"}

# AI style per faction (gen_ai_db_ex.py) and economic personality (descr_strat faction line)
STYLE = {**{d: "hold" for d in ["undead", "ironbound", "marshknights", "drowned", "cairndead", "deadelves"]},
         **{b: "frenzy" for b in ["forest", "ratswarm", "ratclans", "marshkin", "lizards", "saurians"]}, "hell": "methodical", "norgebor": "turtle", "laconum": "turtle", "lindon": "turtle"}
PERSONALITY = {"harad": "trader", "norgebor": "fortified", "laconum": "fortified", "lindon": "fortified"}
START_ALLIANCES = [("imperium", "europa"), ("silvan", "galadhrim")]
START_WARS = [("thorns", "ondonti")]


def relations():
    REL, NOALLY, NEAR = {}, set(), set()

    def s(a, bs, kind):
        for b in ([bs] if isinstance(bs, str) else bs):
            if a != b:
                REL[(a, b)] = kind

    def no(a, bs):
        for b in ([bs] if isinstance(bs, str) else bs):
            if a != b:
                NOALLY.add((a, b))

    others = [f for f in FACTIONS if f not in ORCS and f not in HORDES]
    # everyone hates orcs; the orc group is never befriended by (and never befriends) other groups
    for a in others:
        s(a, ORCS, "dislike")
    for o in ORCS:
        no(o, others)
        s(o, ORCS, "kin")
    # undead, forest and hell never ally anyone, not even each other; everyone answers in kind
    for h in HORDES:
        s(h, FACTIONS, "horde")
        for f in FACTIONS:
            s(f, h, "horde")
    # horde split 2026-12-11 (user): the dead are indifferent to each other - neutral, never allied, never at war
    for d in DEAD:
        s(d, DEAD, "neutral")
        no(d, DEAD)
    # elves like one another, hate orcs and attack them at every chance
    for e in ELVES:
        s(e, ELVES, "like")
        s(e, ORCS, "fury")
    s("silvan", "eldar", "backstab")             # Sindar backstab the Eldar given the chance
    s("silvan", "galadhrim", "ally")                # ... but work together with the Galadhrim
    # dwarves like each other; the Dawi like them underfoot (help first, conquer later)
    for d in DWARVES:
        s(d, DWARVES, "like")
    s("alpenluin", DWARVES, "dawi")
    # orcs
    s("ondonti", ["rohan", "dale", "eriador"], "hate"); s("ondonti", "thorns", "fury")
    s("tanarukk", "commonwealth", "fury")
    for o in ORCS:
        if o != "tanarukk":
            NEAR.add(("tanarukk", o))
    s("goblins", DWARVES, "hate")
    s("uruks", MEN, "hate")
    s("yrch", ELVES, "hate"); s("yrch", MEN, "cool")
    # Gondor
    s("gondor", ["arnor", "amroth"], "ally"); s("gondor", ["eldar", "europa"], "rival")
    s("gondor", "norgebor", "like"); s("gondor", "commonwealth", "neutral")
    # Europa Individa / Imperium of Man
    s("europa", "commonwealth", "neutral"); s("europa", ["gondor", "eldar"], "rival"); s("europa", "imperium", "ally")
    s("imperium", "europa", "ally"); s("imperium", ["rhun", "harad", "alpenluin", "eriador", "amroth"], "prey")
    # Dol Amroth: own thing, likes Rohan (and is liked back), wary of the Imperium
    s("amroth", ["gondor", "arnor"], "aloof"); s("amroth", "rohan", "ally"); s("rohan", "amroth", "ally")
    s("amroth", "imperium", "wary")
    # Dale
    s("dale", ["commonwealth", "norgebor"], "like"); s("dale", "rohan", "rival")
    # Thorns: war on Ondonti, conquer the other Northmen, who try to appease them
    s("thorns", ["rohan", "dale", "eriador"], "prey")
    s("thorns", "ondonti", "fury")
    for n in ["rohan", "dale", "eriador"]:
        s(n, "thorns", "appease")
    # Angmar conquers everyone
    s("dominion", [f for f in FACTIONS if f not in HORDES], "prey")
    no("dominion", FACTIONS)
    # Ar Adunaim: never allies Northmen, betrays the other Dunedain, may ally the Imperium when it suits
    no("adunaim", NORTHMEN)
    s("adunaim", DUNEDAIN, "hate")
    s("adunaim", "imperium", "opportune")
    for d in DUNEDAIN:
        s(d, "adunaim", "wary")
    # Harad befriends everyone (but orcs and hordes) and trades
    s("harad", [f for f in FACTIONS if f not in ORCS and f not in HORDES], "like")
    # Rhun: likes its local dwarves, hates Goblins + Ondonti, dislikes Eriador
    s("rhun", "alpenluin", "ally"); s("alpenluin", "rhun", "ally")
    s("rhun", ["goblins", "ondonti"], "hate"); s("rhun", "eriador", "wary")
    s("alpenluin", ["goblins", "ondonti"], "hate")
    # Norgebor: likes Gondor and Poland, turtles
    s("norgebor", ["gondor", "commonwealth"], "like")
    # Lacon-Um (Greek dwarves): turtles, not fond of Dol Amroth
    s("laconum", "amroth", "wary")
    # Svartalfar
    s("svart", ["yrch", "adunaim"] + ELVES, "hate")
    for e in ELVES:
        s(e, "svart", "wary")
    # Commonwealth (player) returns Dale's and Norgebor's friendship
    s("commonwealth", ["dale", "norgebor"], "like")

    # --- Middle-earth factions (user, 2026-11-24) ---
    nonhorde = [f for f in FACTIONS if f not in HORDES]
    # Lindon: defensive (STYLE/PERSONALITY), rivals with the Adunaim
    s("lindon", "adunaim", "rival"); s("adunaim", "lindon", "rival")
    # Noldor (noldor), the evil elves: hate everyone, the other elves a bit less; everyone is wary of them
    s("noldor", nonhorde, "hate"); s("noldor", ELVES, "rival")
    for f in nonhorde:
        if f not in ORCS:
            s(f, "noldor", "wary")
    # Variags: not hateful, but like nobody except Rhun and Harad
    s("variags", [f for f in nonhorde if f not in ORCS], "cool"); s("variags", ["rhun", "harad"], "like")
    s("rhun", "variags", "like")
    # Dunland fights the Noldor and the Adunaim
    s("dunland", ["noldor", "adunaim"], "hate")
    # Scros follow the Yrch
    s("scros", ELVES, "hate"); s("scros", MEN, "cool")
    # Rhudaur: hostile to everyone
    s("rhudaur", nonhorde, "hate")
    no("rhudaur", FACTIONS)

    # --- the two realms of the Americas (user's factions 2026-12-18; attitudes are Claude's) ---
    s("numeriil", ["commonwealth", *DUNEDAIN], "like"); s("numeriil", ORCS, "cool")
    for f in ("commonwealth", *DUNEDAIN):
        s(f, "numeriil", "like")
    for f in ("commonwealth", *ORCS, *ELVES, *DWARVES):          # Sudmerigo takes in elves, orcs and dwarves
        s("sudmerigo", f, "neutral"); s(f, "sudmerigo", "neutral")
        NOALLY.discard((f, "sudmerigo")); NOALLY.discard(("sudmerigo", f))

    for (a, b), k in REL.items():
        if k in NO_ALLY_KINDS:
            NOALLY.add((a, b))
    for a, b in list(NOALLY):
        if REL.get((a, b)) in ("ally", "like", "appease", "dawi", "backstab"):
            raise ValueError(f"{a}->{b} is {REL[(a, b)]} but never-ally")
    return REL, NOALLY, NEAR


if __name__ == "__main__":
    from collections import Counter
    R, N, NN = relations()
    print(len(R), "relations", Counter(R.values()))
    print(len(N), "never-ally pairs,", len(NN), "never-ally-near")
    for a in FACTIONS:
        line = {}
        for (x, b), k in R.items():
            if x == a and k not in ("horde", "dislike"):
                line.setdefault(k, []).append(b)
        print(f"{a:12}", "; ".join(f"{k}: {','.join(v)}" for k, v in sorted(line.items())))
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
