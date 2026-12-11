"""ME plan 3, Task 2 (2026-11-24): the five arrivers (design Part E) start landless; arrivals.nut brings them in.
- descr_strat: Tanarukk, Europa and the Imperium lose their characters (and family records) and are marked
  dead_until_resurrected like Rhudaur and the Hell Host; their settlement blocks move to the rebels (Kalmar/Visby/
  Curland, Groningen/Munster/Hamburg, Cuba). Jerusalem/Acre/Gaza (undead) and Hamar (forest) keep their holders.
- campaign_script: the four fixed-turn surge monitors and their 'back to the normal AI label' monitors are commented
  out with a plan-3 marker (money, stacks and labels now come from the arrival); the Hell pit returns on The Maw
  (settlement Deep_Far_Harad), keyed to I_SettlementOwner Deep_Far_Harad = hell.
Afterwards rerun region_religions.py --apply and gen_start_garrisons.py (owner-derived data).
usage: python landless_arrivers.py [--dry]      backup: data/_backup_me_plan3_2026-11-24/"""
import os, re, sys, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "me_build"))
MOD = os.path.abspath(os.path.join(HERE, "..", ".."))
SD = os.path.join(MOD, "data")
CAMP = os.path.join(SD, "world", "maps", "campaign", "imperial_campaign")
STRAT, SCRIPT = os.path.join(CAMP, "descr_strat.txt"), os.path.join(CAMP, "campaign_script.txt")
BACKUP = os.path.join(SD, "_backup_me_plan3_2026-11-24")
MOVE_TO_REBELS = ["tanarukk", "europa", "imperium"]
MARK = "; ME plan 3 (2026-11-24): retired, the arrival (script/ss63/arrivals.nut) brings this faction in"
PIT_OLD = re.compile(r"(?m)^;monitor_event PreFactionTurnStart FactionType slave\r?\n;\tif I_SettlementOwner Olinda = hell.*?^;end_monitor[ \t]*$", re.S)
PIT = """; ME plan 3 (2026-11-24): the Hell pit on The Maw (Deep_Far_Harad), the Hell Host's capital after its arrival
monitor_event PreFactionTurnStart FactionType slave
	if I_SettlementOwner Deep_Far_Harad = hell
		and I_TurnNumber > 0
		inc_counter hell_pit 1
	end_if
	if I_CompareCounter hell_pit >= 3
		set_counter hell_pit 0
		create_unit Deep_Far_Harad, Hell Nurglings, num 1, exp 1, arm 0, wep 0
		create_unit Deep_Far_Harad, Hell Marauders, num 1, exp 1, arm 0, wep 0
		create_unit Deep_Far_Harad, Hell Bloodletters, num 1, exp 1, arm 0, wep 0
	end_if
end_monitor"""


def rd(p):
    return open(p, "rb").read().decode("latin-1")


def settlement_blocks(sec):
    """(the section without its settlement blocks, [block texts]). A block = 'settlement[ castle]' + its braces."""
    lines = sec.split("\n")
    out, blocks, i = [], [], 0
    while i < len(lines):
        if re.match(r"settlement(\s+castle)?\s*$", lines[i].strip()) and not lines[i][:1].isspace():
            j, depth, seen = i + 1, 0, False
            while j < len(lines):
                depth += lines[j].count("{") - lines[j].count("}")
                seen = seen or "{" in lines[j]
                j += 1
                if seen and depth == 0:
                    break
            blocks.append("\n".join(lines[i:j]))
            i = j
            continue
        out.append(lines[i]); i += 1
    return "\n".join(out), blocks


def dormant(sec):
    """Keep the header lines (faction, ai_label, denari...), add dead_until_resurrected, drop everything else."""
    keep = [l for l in sec.split("\n") if re.match(r"(faction\t|ai_label|denari)", l)]
    keep.insert(2, "dead_until_resurrected")
    return "\n".join(keep) + "\n\n"


def fix_strat(t):
    NL = "\r\n" if "\r\n" in t else "\n"
    t = t.replace("\r\n", "\n")
    parts = re.split(r"(?m)^(?=faction\t)", t)
    moved = []
    for k, p in enumerate(parts):
        m = re.match(r"faction\t(\w+)", p)
        if m and m.group(1) in MOVE_TO_REBELS and not re.search(r"(?m)^dead_until_resurrected", p):
            _, blocks = settlement_blocks(p)
            moved += blocks
            parts[k] = dormant(p)
    if moved:
        for k, p in enumerate(parts):
            if p.startswith("faction\tslave"):
                m = re.search(r"(?m)^denari_kings_purse[^\n]*\n", p)
                parts[k] = p[:m.end()] + "\n".join(moved) + "\n" + p[m.end():]
    import strat_fixes
    t = strat_fixes.fix("".join(parts))[0]
    return t.replace("\n", NL), len(moved)


def fix_script(t):
    import gen_me_arrivals as ga
    NL = "\r\n" if "\r\n" in t else "\n"
    L = t.replace("\r\n", "\n").split("\n")
    ranges = []
    for f, m in ga.surge_monitors().items():           # live only: a second run finds nothing
        ranges.append((m["start"], m["end"]))
        if "back_range" in m:
            ranges.append(m["back_range"])
    for s, e in sorted(ranges, reverse=True):
        L[s:e + 1] = [MARK] + [";" + l if l.strip() else l for l in L[s:e + 1]]
    t2 = "\n".join(L)
    t2, n = PIT_OLD.subn(PIT, t2)
    return t2.replace("\n", NL), len(ranges), n


OVERRIDES = os.path.join(MOD, "_session_tools", "start_garrison_overrides.json")
HOMES = {"tanarukk": ["Kalmar", "Visby", "Curland"], "europa": ["Groningen", "Munster", "Hamburg"],
         "imperium": ["Havana", "Cubanacan", "Santiago_de_Cuba", "Camaguey", "Nassau"]}


def fix_overrides(o):
    """Drop the hand-set start garrisons of the homes now held by rebels when the rebels may not field those units
    (gen_start_garrisons then falls back to the nearest rebel army's cheapest unit)."""
    import gen_me_arrivals as ga
    own = ga.ownership()
    gone = [k for k in sum(HOMES.values(), []) if k in o and not all("slave" in own.get(u, ()) for u in
                                                                    (o[k] if isinstance(o[k], list) else [o[k]]))]
    for k in gone:
        del o[k]
    return o, gone


def apply(dry):
    st, moved = fix_strat(rd(STRAT))
    sc, retired, pit = fix_script(rd(SCRIPT))
    print(f"descr_strat: {moved} settlements to the rebels; campaign_script: {retired} monitors retired, pit restored {pit}",
          "(dry)" if dry else "")
    if dry:
        return
    os.makedirs(BACKUP, exist_ok=True)
    for p in (STRAT, SCRIPT):
        bk = os.path.join(BACKUP, os.path.basename(p) + ".before_landless")
        if not os.path.exists(bk):
            shutil.copy2(p, bk)
    open(STRAT, "wb").write(st.encode("latin-1"))
    open(SCRIPT, "wb").write(sc.encode("latin-1"))
    import json
    o, gone = fix_overrides(json.load(open(OVERRIDES, encoding="utf-8")))
    if gone:
        bk = os.path.join(BACKUP, "start_garrison_overrides.json.before_landless")
        if not os.path.exists(bk):
            shutil.copy2(OVERRIDES, bk)
        json.dump(o, open(OVERRIDES, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("start garrison overrides dropped:", gone)


if __name__ == "__main__":
    apply("--dry" in sys.argv)
