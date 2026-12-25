"""ME plan 3, Task 1 (2026-11-24): the arrival table for script/ss63/arrivals.nut.
Five factions are absent at turn 0 and arrive on their turn (design Part E). Each lands with its whole old fixed-turn
surge (campaign_script, `if I_TurnNumber = N` monitors; user 2026-11-25), at least the package's `armies` stacks of 20;
the faction's top units (stats, not price) top the stacks up. The surges' AI labels and their back-switch turns carry
over. usage: python gen_me_arrivals.py [--dry]"""
import os, re, sys, json

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.abspath(os.path.join(HERE, "..", ".."))
SD = os.path.join(MOD, "data")
CS = os.path.join(SD, "world", "maps", "campaign", "imperial_campaign", "campaign_script.txt")
EDU = os.path.join(SD, "export_descr_unit.txt")
EDB = os.path.join(SD, "export_descr_buildings.txt")
OUT = os.path.join(MOD, "script", "ss63", "arrivals_data.nut")
STACK = 20
TOP = 8
# faction -> (turn, homes (capital first), armies, money, normal label, war with everyone)
ARRIVALS = {
    # homes moved with the faction moves (2026-12-18): Livonia, the Low Countries, Mesopotamia, Hudson Bay
    "tanarukk": (205, ["Riga", "Reval", "Curland"], 4, 1000000, "tanarukk", False),
    "europa": (350, ["Groningen", "Bruges", "Antwerp", "Calais"], 4, 750000, "europa", False),
    "imperium": (450, ["Baghdad", "Basra", "Mosul"], 6, 1500000, "imperium", False),
    "rhudaur": (450, ["Kitchi", "Kenora", "Pickle_Lake"], 4, 1000000, "rhudaur", True),
    "hell": (555, ["Deep_Far_Harad", "Deep_Haradwaith", "Deep_Far_Desert"], 4, 3000000, "hell", False),
}
# further landings the turn after the arrival, LANDING_STACKS full stacks each (user 2026-12-23: the Tanarukk "should not only
# get more stacks but also get spread geographically"): Sweden, Norway, Scotland, North Germany, the White Sea, Newfoundland;
# then the others too. Europa = risings across Eneidain Europe, the Imperium = the warm coasts and the road east, Rhudaur =
# all over North America, Hell = pits opening on every continent
LANDINGS = {
    "tanarukk": ["Uppsala", "Bergen", "Aberdeen", "Lubeck", "Kholmogory", "Saint_Johns"],
    "europa": ["London", "Orleans", "Barcelona", "Milan", "Prague", "Naples"],
    "imperium": ["Smyrna", "Alexandria", "Tunis", "Aden", "Debal", "Samarkand"],
    "rhudaur": ["Athabasca", "Medford", "Kansas_City", "Cleveland", "Stadacona", "Nain"],
    "hell": ["Medina", "Kandahar", "Smolensk", "Gorgoroth", "Cuzco", "Cahokia"],
}
LANDING_STACKS = 4
PRESENT = {"rhudaur"}         # holds its homes from turn 0 (2026-12-18); the surge still comes on its turn
NO_SURGE_TURNS = 40          # Rhudaur has no old surge: its label never changes, the number is only bookkeeping


def rd(p):
    return open(p, "rb").read().decode("latin-1")


def surge_monitors(path=CS, live_only=True):
    """{faction: {start, end (0-based line range of the monitor), turn, money, label, stacks, back}} for the four
    arrivers' old surges. `back` = the turn of the 'back to its normal AI label' monitor. Commented-out monitors are
    read too when live_only is False (after Task 2 retires them)."""
    L = rd(path).replace("\r\n", "\n").split("\n")
    strip = (lambda s: s) if live_only else (lambda s: s.lstrip(";").lstrip())
    turns = {d[0]: f for f, d in ARRIVALS.items()}
    out, back = {}, {}
    for i, raw in enumerate(L):
        l = strip(raw)
        m = re.match(r"\s*if I_TurnNumber = (\d+)\s*$", l)
        if not m:
            continue
        j, start = i, i
        while j > 0 and not strip(L[j]).startswith("monitor_event"):
            j -= 1
        start = j
        k = i
        while k < len(L) and not strip(L[k]).strip().startswith("end_monitor"):
            k += 1
        body = [strip(x).strip() for x in L[i:k]]
        fac = next((re.match(r"and I_NumberOfSettlements (\w+) > 0", s).group(1) for s in body
                    if re.match(r"and I_NumberOfSettlements (\w+) > 0", s)), None)
        if fac not in ARRIVALS:
            continue
        turn = int(m.group(1))
        label = next((s.split()[2] for s in body if s.startswith("link_faction_ai " + fac + " ")), None)
        if turn == ARRIVALS[fac][0]:
            stacks, cur = [], None
            for s in body:
                if s.startswith("spawn_army"):
                    cur = []; stacks.append(cur)
                elif s.startswith("unit") and cur is not None:
                    cur.append(re.split(r"\t+", s)[1].strip())
                elif s == "end":
                    cur = None
            money = next((int(s.split()[2]) for s in body if s.startswith("add_money " + fac + " ")), 0)
            out[fac] = {"start": start, "end": k, "turn": turn, "money": money, "label": label, "stacks": stacks}
        elif turn > ARRIVALS[fac][0] and label == ARRIVALS[fac][4] and not any(s.startswith("spawn_army") for s in body):
            back[fac] = (turn, start, k)
    for f, (t, s, e) in back.items():
        if f in out:
            out[f]["back"] = t
            out[f]["back_range"] = (s, e)
    return out


def _blocks():
    return [b for b in re.split(r"\r?\n(?=type\s)", rd(EDU)) if b.startswith("type")]


def ownership():
    """EDU type -> tuple of owner factions."""
    out = {}
    for b in _blocks():
        ty = re.match(r"type\s+(.*?)\s*$", b.split("\n")[0]).group(1)
        m = re.search(r"(?m)^ownership\s+([^;\r\n]*)", b)
        out[ty] = tuple(x.strip() for x in (m.group(1) if m else "").split(",") if x.strip())
    return out


def top_units(fac, n=TOP):
    """The faction's n strongest recruitable land units by stats (attack + charge + armour + defence + morale);
    generals, ships, siege engines and mercenaries left out."""
    pools = {p.lower() for p in re.findall(r'recruit_pool\s+"([^"]+)"', rd(EDB))}
    cand = []
    for b in _blocks():
        ty = re.match(r"type\s+(.*?)\s*$", b.split("\n")[0]).group(1)
        g = lambda k: (re.search(rf"(?m)^{k}[ \t]+([^;\r\n]*)", b) or [0, ""])[1].strip()
        own = [x.strip() for x in g("ownership").split(",")]
        attr = g("attributes")
        if fac not in own or ty.lower() not in pools or g("category") not in ("infantry", "cavalry"):
            continue
        if "general_unit" in attr or "mercenary_unit" in attr:
            continue
        try:
            pri, arm = ([int(x.strip()) for x in g(k).split(",")[:2]] for k in ("stat_pri", "stat_pri_armour"))
            mor = int(g("stat_mental").split(",")[0])
        except ValueError:
            continue
        cand.append((pri[0] + pri[1] + arm[0] + arm[1] + mor, ty))
    cand.sort(key=lambda c: (-c[0], c[1]))
    return [ty for _, ty in cand[:n]]


def build():
    mon = surge_monitors()
    if len(mon) < 4:                       # Task 2 has retired them: read the commented copies
        mon = surge_monitors(live_only=False)
    own = ownership()
    out = {}
    for f, (turn, homes, armies, money, label, war_all) in ARRIVALS.items():
        m = mon.get(f)
        # the FULL old surge arrives (user 2026-11-25); the package count is the floor (Rhudaur has no surge)
        armies = max(armies, len(m["stacks"]) if m else 0)
        stacks = [[u for u in st if f in own.get(u, ())] for st in (m["stacks"] if m else [])]
        out[f] = {"turn": turn, "homes": homes, "capital": homes[0], "armies": armies, "money": money,
                  "label": label, "surgeLabel": m["label"] if m else label,
                  "surgeTurns": (m["back"] - turn) if m and "back" in m else NO_SURGE_TURNS,
                  "warAll": war_all, "stacks": stacks, "top": top_units(f), "present": f in PRESENT,
                  "landings": LANDINGS.get(f, [])}
    return out


def to_nut(data):
    q = lambda v: json.dumps(v, ensure_ascii=False)
    lines = ["// Generated by _session_tools/me_build/gen_me_arrivals.py (ME plan 3, 2026-11-24). Do not edit by hand.",
             "// faction -> { turn, homes (capital first), capital, armies, money, label (normal AI label),",
             "//   surgeLabel (AI label on arrival), surgeTurns (label back after), warAll, stacks (old surge units),",
             "//   landings (towns taken the turn after, optional) with landingStacks stacks each,",
             "//   top (strongest units by stats: tops the stacks up to 20) }", "return {"]
    for f, d in data.items():
        lines.append(f"    {f} = {{")
        for k in ("turn", "armies", "money", "surgeTurns"):
            lines.append(f"        {k} = {d[k]},")
        for k in ("capital", "label", "surgeLabel"):
            lines.append(f"        {k} = {q(d[k])},")
        lines.append(f"        warAll = {'true' if d['warAll'] else 'false'},")
        if d.get("present"):
            lines.append("        present = true,")
        if d["landings"]:
            lines.append(f"        landings = [{', '.join(q(h) for h in d['landings'])}],")
            lines.append(f"        landingStacks = {LANDING_STACKS},")
        lines.append(f"        homes = [{', '.join(q(h) for h in d['homes'])}],")
        lines.append(f"        top = [{', '.join(q(u) for u in d['top'])}],")
        lines.append("        stacks = [")
        for st in d["stacks"]:
            lines.append(f"            [{', '.join(q(u) for u in st)}],")
        lines.append("        ]")
        lines.append("    }")
    lines.append("}")
    return "\n".join(lines) + "\n"


def read_data(path=OUT):
    """Parse arrivals_data.nut back (the tests read it this way)."""
    t = open(path, encoding="utf-8").read()
    out = {}
    for m in re.finditer(r"(?m)^    (\w+) = \{\n(.*?)\n    \}", t, re.S):
        b, d = m.group(2), {}
        for k in ("turn", "armies", "money", "surgeTurns"):
            d[k] = int(re.search(rf"(?m)^\s+{k} = (-?\d+),", b).group(1))
        for k in ("capital", "label", "surgeLabel"):
            d[k] = json.loads(re.search(rf"(?m)^\s+{k} = (\"[^\"]*\"),", b).group(1))
        d["warAll"] = re.search(r"(?m)^\s+warAll = (\w+),", b).group(1) == "true"
        d["present"] = bool(re.search(r"(?m)^\s+present = true,", b))
        lm = re.search(r"(?m)^\s+landings = (\[.*\]),", b)
        d["landings"] = json.loads(lm.group(1)) if lm else []
        for k in ("homes", "top"):
            d[k] = json.loads(re.search(rf"(?m)^\s+{k} = (\[.*\]),", b).group(1))
        sb = re.search(r"(?s)stacks = \[\n(.*?)\n?\s*\]$", b)
        d["stacks"] = [json.loads(x) for x in re.findall(r"(?m)^\s+(\[.*\]),$", sb.group(1))] if sb else []
        out[m.group(1)] = d
    return out


if __name__ == "__main__":
    data = build()
    for f, d in data.items():
        print(f, d["turn"], d["armies"], d["money"], d["surgeLabel"], d["surgeTurns"], [len(s) for s in d["stacks"]], d["top"][:3])
    if "--dry" not in sys.argv:
        open(OUT, "w", encoding="utf-8", newline="\n").write(to_nut(data))
        print("written", OUT)
