"""Event texts of the surges and the paragraphs of every long event text (2026-12-18).
Factions that can swap homes (gen_start_shuffle.py) get no place name; those with fixed arrival towns
(script/ss63/arrivals_data.nut) name the towns. Then every body of three sentences or more without a line break is cut
into paragraphs of two sentences (an odd one first), the rule script/ss63/letters.nut uses for letters.
usage: python surge_texts.py [--apply]      then: python gen_event_schedule.py --apply   (titles)"""
import os, re, sys
MOD = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); P = os.path.join(MOD, "data", "text", "historic_events.txt")
BR = chr(92) + "n" + chr(92) + "n"
TEXT = {
    "ESC_ANGMAR": ("The Khans Ride to War", ["The Ondonti khans have stopped quarrelling over pasture. Their war-bands ride under one banner, and the camps are emptying.",
        "Along their borders our agents count more fires every night. The Ondonti do not kill for sport, but they kill, and they take slaves, and they are coming for more."]),
    "ESC_MORDOR": ("The Uruks March", ["The Uruk clans have stopped raiding one another. Their war-hosts march together in black iron, and next to them the Ondonti look like a rabble.",
        "Our agents did not stay to count them. Whoever borders the Uruks will know the number soon enough."]),
    "ESC_SVARTA": (None, ["The Svart\u00e1lfar have opened their deepest gates, and their hosts are marching out in good order.",
        "They are not the Dwarves the old world knows. They forgive nothing, not the Yrch, and least of all the Angmarim."]),
    "ESC_ISENGARD": (None, ["The Yrch have counted their iron and found it enough. Their war-bands are on the march.",
        "They do not much care about Men. It is the Elves they want, and they will walk through anyone who stands between."]),
    "ESC_GOBLINS": (None, ["The goblin lords have filled their granaries and their warg-pens. Fresh hosts are marching, and every road out of their lands is filling with them.",
        "They are not as strong as the Yrch or the Uruks, but there are so many of them that the roads are never empty."]),
    "ESC_TANARUKK": (None, ["A phase-shift has dropped the Tanarukk on the Baltic. The country around Riga, Reval and Curland is suddenly full of them, huge, strong, numerous and hungry for battle for its own sake.",
        "The quiet on the Baltic shore is over."]),
    "ESC_DOMINION": (None, ["Angmar has finished drilling its levies. Its black-armoured hosts are marching out under the Iron Crown.",
        "They are well armed, well drilled and raised to hate everyone who is not Angmarim."]),
    "ESC_ADUNAIM": (None, ["The Adunaim are on the move. They have never forgiven the Eneidain who fled rather than bow, and who are alive and building kingdoms of their own.",
        "The Adunaim mean to finish what they started. Their drilled legions have left the barracks, and Gondor, Arnor and Dol Amroth will feel the tide first."]),
    "ESC_EUROPA": (None, ["Europa Individa has ended its long council by the North Sea. Around Groningen, Bruges and Antwerp its feudal and colourful armies are gathering under banners this world has never seen.",
        "They mean to win back the world they believe the Eneidain took from them."]),
    "ESC_IMPERIUM": ("Banners in Mesopotamia", ["An expeditionary force of the Imperium of Man has appeared in Mesopotamia, out of nowhere, and its commanders are sure that home lies just beyond the desert.",
        "They march on Baghdad, Basra and Mosul in perfect order, to cleanse the deserts of the dead and to make every people within reach kneel to the Emperor."]),
}


def paragraphs(s):
    if chr(92) + "n" in s:
        return s
    cuts, quoted = [], False
    for i in range(len(s) - 2):
        ch = s[i]; quoted ^= ch == '"'
        if quoted or s[i + 1] != " ": continue
        stop = s[i - 1] if ch == '"' and i else ch
        if stop not in ".!?" or s[i + 2].islower(): continue
        if stop == "." and (i < 3 or s[i - 2] == " " or s[i - 3] == " "): continue
        cuts.append(i + 1)
    n = len(cuts) + 1
    if n < 3: return s
    out, a = "", 0
    for k in range(1 if n % 2 else 2, n, 2):
        out += s[a:cuts[k - 1]] + BR; a = cuts[k - 1] + 1
    return out + s[a:]


raw = open(P, "rb").read(); assert raw[:2] == b"\xff\xfe"; t = raw[2:].decode("utf-16-le")
for k, (title, body) in TEXT.items():
    for key, v in ((k + "_TITLE", title), (k + "_BODY", BR.join(body))):
        if v:
            t, n = re.subn(r"(?m)^\{" + key + r"\}[^\r\n]*", lambda m: "{" + key + "}" + v, t); assert n == 1, key
n = 0


def cut(m):
    global n
    q = paragraphs(m.group(2)); n += q != m.group(2); return m.group(1) + q


t = re.sub(r"(?m)^(\{\w+_BODY\})([^\r\n]+)", cut, t)
print(len(TEXT), "surge texts,", n, "bodies cut into paragraphs,", "written" if "--apply" in sys.argv else "dry run")
if "--apply" in sys.argv: open(P, "wb").write(b"\xff\xfe" + t.encode("utf-16-le"))
