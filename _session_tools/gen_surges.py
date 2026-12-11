"""Rewrite the arrivals and undead waves of campaign_script.txt as on-map surges (2026-11-13 rehome pass).

Every faction now exists at turn 0 (see build_rehome.py). At its escalation turn it surges instead of arriving:
  - money, its AI label switched to <label>_surge for SURGE_TURNS turns (gen_ai_db_ex.py), then back
  - its old arrival stacks (minus the three used as starting characters) spawn at its home settlement nearest to the
    Old World, so the armies are pushed towards the mainland
  - the Goblin surge (ESC_GOBLINS) is moved to their new land; the Ondonti one (ESC_ANGMAR) is kept as it is
The undead waves no longer give away European cities: each wave rises from undead-held settlements (the ones nearest
the Old World first, rotating), and its stacks are re-typed by place: pirates near a coast, tomb kings near desert,
normal skeletons otherwise (rehome_garrisons.undead_kind). The flood (ESC_UNDEAD) rises from every undead city.
It also re-points the harad / undead AI reinforcement spawns (section "AI Reinforcements") to their new land.

usage: python gen_surges.py [--apply]          (reads the section from the backup copy when --from <file> is given)
"""
import json, os, re, sys
import numpy as np
from PIL import Image
from arrivals_parse import parse
from rehome_garrisons import undead_kind, BYS
LABEL = {"hell": "hell", "adunaim": "adunaim", "alpenluin": "altishar", "svart": "svart", "yrch": "yrch",
         "uruks": "papal_faction", "tanarukk": "papal_faction", "dominion": "default", "europa": "default", "imperium": "default"}   # = build_rehome.LABEL
CUSTOM = ("adunaim", "altishar", "svart", "yrch", "papal_faction")   # labels with a <label>_surge twin

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(HERE)
CS = os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign", "campaign_script.txt")
STRAT = os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign", "descr_strat.txt")
BASE = os.path.join(MOD, "data", "world", "maps", "base")
SRC = sys.argv[sys.argv.index("--from") + 1] if "--from" in sys.argv else CS
OLD_WORLD = (800, 560)          # central Mediterranean, tile x/y: surges start from the home settlement nearest to it
SURGE_TURNS = 40
ESC = {"uruks": ("ESC_MORDOR", 85), "svart": ("ESC_SVARTA", 115), "yrch": ("ESC_ISENGARD", 145), "tanarukk": ("ESC_TANARUKK", 205),
       "dominion": ("ESC_DOMINION", 240), "adunaim": ("ESC_ADUNAIM", 280), "europa": ("ESC_EUROPA", 350),
       "imperium": ("ESC_IMPERIUM", 450), "hell": ("ESC_HELLHOST", 555)}
MAX_STACKS = {"hell": 24, "imperium": 14, "tanarukk": 12}
MONEY = {"hell": 200000, "imperium": 40000, "europa": 30000}
HELL_INCOME = 30000            # per turn, on top of the starting hoard ("quasi infinite money")
HELL_SPAWN_EVERY = 3           # turns: hell spawns fresh daemons into Olinda

# ---------------------------------------------------------------- map: free tiles
reg = np.array(Image.open(os.path.join(BASE, "map_regions.tga")).convert("RGB"))
TH, TW = reg.shape[:2]
gro = np.array(Image.open(os.path.join(BASE, "map_ground_types.tga")).convert("RGB"))[1::2, 1::2][:TH, :TW]
hei = np.array(Image.open(os.path.join(BASE, "map_heights.tga")).convert("RGB"))[1::2, 1::2][:TH, :TW]
fea = np.array(Image.open(os.path.join(BASE, "map_features.tga")).convert("RGB"))[:TH, :TW]
bad = np.zeros((TH, TW), bool)
for c in [(196, 128, 128), (98, 65, 65), (0, 64, 0), (64, 64, 64), (64, 0, 0), (196, 0, 0), (128, 0, 0)]:
    bad |= (gro == np.array(c)).all(-1)
bad |= (reg == np.array((41, 140, 233))).all(-1) | (reg == 0).all(-1) | (reg == 255).all(-1)
bad |= (hei[..., 0] == 0) & (hei[..., 1] == 0)
bad |= fea.any(-1)
used = set()
for m in re.finditer(r"x (\d+), y (\d+)", open(STRAT, encoding="latin-1").read()):
    used.add((int(m.group(1)), int(m.group(2))))


def tiles_near(x0, y0, n, rmin=2, rmax=40):
    out = []
    for rad in range(rmin, rmax):
        for dy in range(-rad, rad + 1):
            for dx in range(-rad, rad + 1):
                if max(abs(dx), abs(dy)) != rad:
                    continue
                x, y = x0 + dx, y0 + dy
                r = TH - 1 - y
                if not (0 <= r < TH and 0 <= x < TW) or bad[r, x] or (x, y) in used:
                    continue
                if any(abs(x - a) <= 1 and abs(y - b) <= 1 for a, b in out):
                    continue        # one tile apart, so the stacks do not merge
                out.append((x, y)); used.add((x, y))
                if len(out) == n:
                    return out
    raise SystemExit(f"not enough free tiles near {x0},{y0}")


# ---------------------------------------------------------------- owners at turn 0
owner, fac = {}, None
for l in open(STRAT, encoding="latin-1"):
    m = re.match(r"faction\s+(\w+),", l)
    if m:
        fac = m.group(1)
    m = re.match(r"\s+region\s+(\S+)_Province", l)
    if m:
        owner[m.group(1)] = fac
def homes(f):
    return sorted([s for s, o in owner.items() if o == f], key=lambda s: (BYS[s]["x"] - OLD_WORLD[0]) ** 2 + (BYS[s]["y"] - OLD_WORLD[1]) ** 2)


# ---------------------------------------------------------------- undead re-typing
ROLE = {}
for u in ["Undead Skeleton Warriors", "Tomb Skeleton Warriors", "Wreck Men o Bones", "Undead Zombies", "Undead Crypt Ghouls"]:
    ROLE[u] = "line"
for u in ["Undead Skeleton Spearmen", "Tomb Skeleton Spearmen"]:
    ROLE[u] = "spear"
for u in ["Tomb Skeleton Archers", "Wreck Zombie Gunners", "Wreck Zombie Pistoleers", "Wreck Zombie Firewater Mob", "Tomb Ushabti Great Bows", "Wreck Deck Gunners"]:
    ROLE[u] = "missile"
for u in ["Tomb Guard", "Undead Grave Guard Greatswords", "Undead Wight Guard", "Grave guard", "Tomb Mummies", "Tomb Ushabti", "Tomb Scorpion Legion"]:
    ROLE[u] = "elite"
for u in ["Tomb Guard Halberdiers", "Undead Grave Guard Halberdiers"]:
    ROLE[u] = "halberd"
for u in ["Undead Black Knights", "Tomb Skeleton Horsemen", "Vampire skeleton mount chaos"]:
    ROLE[u] = "cav"
for u in ["Undead Barded Black Knights", "Tomb Skeleton Horse Archers"]:
    ROLE[u] = "hcav"
KIND = {
    "pirate": {"line": ["Wreck Men o Bones"], "spear": ["Wreck Men o Bones"], "missile": ["Wreck Zombie Gunners", "Wreck Zombie Pistoleers", "Wreck Zombie Firewater Mob", "Wreck Deck Gunners"],
               "elite": ["Undead Wight Guard", "Grave guard"], "halberd": ["Undead Grave Guard Halberdiers"], "cav": ["Vampire skeleton mount chaos"], "hcav": ["Undead Barded Black Knights"]},
    "tomb": {"line": ["Tomb Skeleton Warriors"], "spear": ["Tomb Skeleton Spearmen"], "missile": ["Tomb Skeleton Archers", "Tomb Ushabti Great Bows"],
             "elite": ["Tomb Guard", "Tomb Ushabti", "Tomb Mummies", "Tomb Scorpion Legion"], "halberd": ["Tomb Guard Halberdiers"], "cav": ["Tomb Skeleton Horsemen"], "hcav": ["Tomb Skeleton Horse Archers"]},
    "normal": {"line": ["Undead Skeleton Warriors", "Undead Zombies", "Undead Crypt Ghouls"], "spear": ["Undead Skeleton Spearmen"], "missile": ["Tomb Skeleton Archers"],
               "elite": ["Undead Grave Guard Greatswords", "Undead Wight Guard", "Grave guard"], "halberd": ["Undead Grave Guard Halberdiers"], "cav": ["Undead Black Knights", "Vampire skeleton mount chaos"], "hcav": ["Undead Barded Black Knights"]},
}
FAMILY = {"pirate": lambda u: u.startswith("Wreck"), "tomb": lambda u: u.startswith("Tomb"),
          "normal": lambda u: u.startswith("Undead") or u in ("Grave guard", "Vampire skeleton mount chaos")}


def retype(units, kind):
    out, k = [], {}
    for u in units:
        if FAMILY[kind](u) or u not in ROLE:
            out.append(u); continue
        r = ROLE[u]; lst = KIND[kind][r]
        out.append(lst[k.get(r, 0) % len(lst)]); k[r] = k.get(r, 0) + 1
    return out


# ---------------------------------------------------------------- text helpers
def unit_line(u, exp="exp 3 armour 1 weapon_lvl 1"):
    return f"\t\t\tunit\t{u}\t\t\t{exp}"


def spawn(f, name, age, x, y, traits, units, exp="exp 3 armour 1 weapon_lvl 1", indent="\t\t"):
    s = [f"{indent}spawn_army", f"{indent}\tfaction {f}", f"{indent}\tcharacter {name}, named character, age {age}, x {x}, y {y}"]
    if traits:
        s.append(f"{indent}\ttraits {traits}")
    s += [f"{indent}\tunit\t{u}\t\t\t{exp}" for u in units] + [f"{indent}end", ""]
    return s


def surge_block(f, title, key, turn, armies):
    hs = homes(f)
    assert hs, f
    k = min(len(armies), MAX_STACKS.get(f, 99))
    label = LABEL.get(f, "default")
    surge = label + "_surge" if label in CUSTOM else ("hell" if label == "hell" else "surge")
    out = [f";---- {title} ({key}), turn {turn}: the {f} surge from home towards the mainland (rehome 2026-11-13)",
           "monitor_event PreFactionTurnStart FactionType slave", "",
           f"\tif I_TurnNumber = {turn}", f"\t\tand I_NumberOfSettlements {f} > 0",
           f"\t\tadd_money {f} {MONEY.get(f, 20000)}", f"\t\tlink_faction_ai {f} {surge}"]
    per = max(1, -(-k // min(len(hs), 3)))   # stacks spread over the (up to) three homes nearest the mainland
    i = 0
    for h in hs[:3]:
        n = min(per, k - i)
        if n <= 0:
            break
        for (x, y) in tiles_near(BYS[h]["x"], BYS[h]["y"], n):
            a = armies[i]; i += 1
            out += spawn(f, a["name"], a["age"], x, y, "GoodCommander 2 , Energetic 1" if i <= 2 else "GoodCommander 1", a["units"][:20])
    out += ["\tend_if", "end_monitor", "",
            f";---- {f}: back to its normal AI label {SURGE_TURNS} turns after the surge",
            "monitor_event PreFactionTurnStart FactionType slave",
            f"\tif I_TurnNumber = {turn + SURGE_TURNS}", f"\t\tand I_NumberOfSettlements {f} > 0",
            f"\t\tlink_faction_ai {f} {label}", "\tend_if", "end_monitor", ""]
    return out, i


def hell_economy():
    return [";---- Hell Host: a bottomless treasury and fresh daemons from the pit (rehome 2026-11-13)",
            "declare_counter hell_pit", "",
            "monitor_event PreFactionTurnStart FactionType hell",
            f"\tadd_money hell {HELL_INCOME}",
            "end_monitor", "",
            "monitor_event PreFactionTurnStart FactionType slave",
            "\tif I_SettlementOwner Olinda = hell",
            f"\t\tand I_TurnNumber > 0",
            f"\t\tinc_counter hell_pit 1",
            "\tend_if",
            f"\tif I_CompareCounter hell_pit >= {HELL_SPAWN_EVERY}",
            "\t\tset_counter hell_pit 0",
            "\t\tcreate_unit Olinda, Hell Nurglings, num 1, exp 1, arm 0, wep 0",
            "\t\tcreate_unit Olinda, Hell Marauders, num 1, exp 1, arm 0, wep 0",
            "\t\tcreate_unit Olinda, Hell Bloodletters, num 1, exp 1, arm 0, wep 0",
            "\tend_if",
            "end_monitor", ""]


def goblin_surge(text):
    """Keep the existing goblin surge block, re-placing its spawns in the goblins' new land."""
    hs = homes("goblins")
    out = []
    lines = text.split("\n")
    xy = [l for l in lines if re.search(r"character .*x \d+, y \d+", l)]
    tiles = tiles_near(BYS[hs[0]]["x"], BYS[hs[0]]["y"], len(xy))
    k = 0
    for l in lines:
        if re.search(r"character .*x \d+, y \d+", l):
            l = re.sub(r"x \d+, y \d+", f"x {tiles[k][0]}, y {tiles[k][1]}", l); k += 1
        out.append(l)
    return out


def wave_blocks(waves_text):
    """Parse the old waves (turn, stacks per city, armies) and rebuild them from undead land."""
    blocks = re.split(r"\n(?=;---- )", waves_text)
    und = homes("undead")
    out, rot, nwave = [], 0, 0
    for b in blocks:
        m = re.match(r";---- (wave: turn (\d+), (\d+) cities, (\d+) stacks each|the flood: turn (\d+), (\d+) major cities, (\d+) stacks each)", b)
        if not m:
            continue
        turn = int(m.group(2) or m.group(5)); cities = int(m.group(3) or m.group(6)); per = int(m.group(4) or m.group(7))
        flood = m.group(5) is not None
        armies = []
        for a in re.finditer(r"character (\w[\w' ]*?), named character, age (\d+), x \d+, y \d+\n((?:\t+unit.*\n)+)", b):
            armies.append((a.group(1), int(a.group(2)), [re.split(r"\t+", u.strip())[1] for u in a.group(3).strip().split("\n")]))
        exp = re.search(r"unit\t[^\n]*?(exp \d+ armour \d+ weapon_lvl \d+)", b).group(1)
        if flood:
            sites = und[:min(len(und), cities)]
        else:
            sites = [und[(rot + i) % len(und)] for i in range(cities)]; rot += cities
        hdr = (f";---- the flood ({'ESC_UNDEAD'}): turn {turn}, the dead rise in {len(sites)} undead cities, {per} stacks each" if flood
               else f";---- wave: turn {turn}, from {len(sites)} undead cities, {per} stacks each")
        o = [hdr, "monitor_event PreFactionTurnStart FactionType slave", "", f"\tif I_TurnNumber = {turn}"]
        if flood:
            o += ["\t\tlink_faction_ai undead orcish"]
        k = 0
        for s in sites:
            kind = undead_kind(s)
            o += [f"\t\tif I_SettlementOwner {s} = undead"]
            for (x, y) in tiles_near(BYS[s]["x"], BYS[s]["y"], per):
                nm, age, units = armies[k % len(armies)]; k += 1
                o += spawn("undead", nm, age, x, y, "", retype(units, kind), exp, indent="\t\t\t")
            o += ["\t\tend_if", ""]
        o += ["\tend_if", "end_monitor", ""]
        out += o; nwave += 1
    return out, nwave


def fix_reinforcements(lines):
    """AI reinforcement spawns (turn 1 / turn 10 / heirs) for factions that moved: re-point to their new land."""
    target = {f: homes(f)[0] for f in ("harad", "undead", "gondor", "arnor", "galadhrim")}   # rehome 2: gondor/arnor/galadhrim moved too
    i0 = next(i for i, l in enumerate(lines) if "AI Reinforcements" in l and "=====" in l)
    i1 = next(i for i in range(i0 + 1, len(lines)) if "PLAYER PART" in lines[i] and "=====" in lines[i])
    fac_ = None; n = 0
    for i in range(i0, i1):
        m = re.match(r"\s*faction (\w+)\s*$", lines[i])
        if m:
            fac_ = m.group(1)
        if fac_ in target and re.search(r"character\s.*x \d+, y \d+", lines[i]):
            s = target[fac_]
            (x, y), = tiles_near(BYS[s]["x"], BYS[s]["y"], 1)
            lines[i] = re.sub(r"x \d+, y \d+", f"x {x}, y {y}", lines[i]); n += 1
    return n


def main():
    raw = open(SRC, "rb").read().decode("latin-1")
    NL = "\r\n" if "\r\n" in raw else "\n"
    text = raw.replace("\r\n", "\n")
    a0 = text.index(";---- Dominion of the North (dominion), turn 235")
    w0 = text.index(";;;;;;;;;; UNDEAD WAVES (gen_undead.py) START")
    w1 = text.index(";;;;;;;;;; UNDEAD WAVES (gen_undead.py) END")
    arr_text, waves_text = text[a0:w0], text[w0:w1]
    keep_ondonti = re.search(r";---- The Khans Ride West \(ESC_ANGMAR\).*?end_monitor\n", arr_text, re.S).group(0)
    gob = re.search(r";---- The Goblin Hordes Stir \(ESC_GOBLINS\).*?end_monitor\n", arr_text, re.S).group(0)
    arr = parse(SRC)
    new = [";---- (rehome 2026-11-13) every faction starts on the map; the old arrivals are now surges, generated by",
           ";---- _session_tools/gen_surges.py. Edit that tool, not these blocks.", ""]
    new += keep_ondonti.rstrip("\n").split("\n") + [""]
    new += goblin_surge(gob.rstrip("\n")) + [""]
    report = []
    for f, (key, turn) in sorted(ESC.items(), key=lambda kv: kv[1][1]):
        d = arr[f]
        blk, k = surge_block(f, d["title"], key, turn, d["armies"][3:] + d["armies"][:3] if len(d["armies"]) <= 3 else d["armies"][3:])
        new += blk; report.append(f"{f} {key} t{turn}: {k} stacks from {homes(f)[:3]}")
    new += hell_economy()
    wave_lines, nw = wave_blocks(waves_text)
    new_text = (text[:a0] + "\n".join(new) + "\n\n;;;;;;;;;; UNDEAD WAVES (gen_surges.py, from undead land) START ;;;;;;;;;;\n\n"
                + "\n".join(wave_lines) + "\n" + text[w1:].replace(";;;;;;;;;; UNDEAD WAVES (gen_undead.py) END", ";;;;;;;;;; UNDEAD WAVES (gen_surges.py) END", 1))
    L = new_text.split("\n")
    nfix = fix_reinforcements(L)
    # Setup AI: the labels of the moved / new factions
    for f, lab in LABEL.items():
        L = [re.sub(rf"^(\s*link_faction_ai {f}) \S+\s*$", rf"\1 {lab}", l) if re.match(rf"^\s*link_faction_ai {f} \S+\s*$", l) and i < 200 else l for i, l in enumerate(L)]
    new_text = "\n".join(L)
    print("\n".join(report)); print(f"{nw} undead waves rebuilt; {nfix} reinforcement spawns re-pointed")
    assert "give_settlement" not in new_text[new_text.index("rehome 2026-11-13"):], "a give_settlement survived"
    if "--apply" in sys.argv:
        open(CS, "wb").write(new_text.replace("\n", NL).encode("latin-1"))
        print("written", CS)


if __name__ == "__main__":
    main()
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
# terminology-2026-12: religion ids converted in this file (catholic -> orcish, orthodox -> elvish, islam -> eneidain, pagan -> southron). Do not convert again.
