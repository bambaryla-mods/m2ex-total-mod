"""Static checks after the rebel land refill (2026-12-03). usage: python -I check_refill.py   (exit 1 on any failure)
Each check returns a list of failure strings."""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
MOD = os.path.dirname(HERE)
import refill_plan  # noqa: E402

EDU = os.path.join(MOD, "data", "export_descr_unit.txt")
OVR = os.path.join(HERE, "start_garrison_overrides.json")
SGD = os.path.join(MOD, "script", "ss63", "start_garrison_data.nut")


def ownership():
    t = open(EDU, "rb").read().decode("cp1252", "replace")
    out = {}
    for m in re.finditer(r"(?ms)^type\s+(.+?)\s*\n(.*?)(?=^type\s|\Z)", t):
        o = re.search(r"(?m)^ownership\s+(.*)", m.group(2))
        out[m.group(1).strip()] = {x.strip() for x in o.group(1).split(",")} if o else set()
    return out


def garrison_data():
    """settlement -> [units] from start_garrison_data.nut (one unit or a list)."""
    out = {}
    for l in open(SGD, encoding="utf-8"):
        m = re.match(r'\s*"([^"]+)" : (.*)$', l)
        if m:
            out[m.group(1)] = re.findall(r'"([^"]+)"', m.group(2))
    return out


def garrisons_ownable():
    own, owners = ownership(), refill_plan.owners()
    fails = []
    ovr = json.load(open(OVR, encoding="utf-8"))
    for src, table in (("overrides", {k: v for k, v in ovr.items() if not k.startswith("_")}), ("data", garrison_data())):
        for sett, units in table.items():
            units = units if isinstance(units, list) else [units]
            holder = owners.get(sett)
            if holder is None:
                continue
            bad = [u for u in units if holder not in own.get(u, set())]
            if bad:
                fails.append(f"{src}: {sett} ({holder}) cannot field {bad}")
    return fails


REGIONS = os.path.join(MOD, "data", "world", "maps", "base", "descr_regions.txt")
SMF = os.path.join(MOD, "data", "descr_sm_factions.txt")
CASTLE = os.path.join(MOD, "script", "ss63", "castle_data.nut")


def regions():
    """settlement -> {creator, religions{name: pct}} from descr_regions.txt."""
    lines = [l.rstrip("\r\n") for l in open(REGIONS, encoding="latin-1")]
    out = {}
    for i, l in enumerate(lines):
        if re.match(r"^\S+_Province\s*$", l) or (l and not l[0].isspace() and not l.startswith(";") and i + 2 < len(lines)
                                                    and lines[i + 1].strip().startswith("legion:")):
            body = [x.strip() for x in lines[i + 1:i + 10]]
            j = 1 if body[0].startswith("legion:") else 0
            rel = next((x for x in body if x.startswith("religions")), "")
            out[body[j]] = {"creator": body[j + 1],
                            "religions": {k: int(v) for k, v in re.findall(r"(\w+) (\d+)", rel)}}
    return out


def faction_religion():
    out, fac = {}, None
    for l in open(SMF, encoding="latin-1"):
        m = re.match(r"^faction\s+(\w+)", l)
        if m:
            fac = m.group(1)
        m = re.match(r"^religion\s+(\w+)", l)
        if m and fac:
            out[fac] = m.group(1)
    return out


def creators_match():
    R, owners = regions(), refill_plan.owners()
    return [f"{s}: creator {R[s]['creator']} != owner {o}" for s, o in owners.items()
            if o != "slave" and s in R and R[s]["creator"] != o]


def religion_leads():
    R, owners, fr = regions(), refill_plan.owners(), faction_religion()
    need = {"forest": ("beastmen", 55), "undead": ("evil", 55), "adunaim": (fr.get("adunaim"), 85)}
    fails = []
    for s, o in owners.items():
        if o in need and s in R:
            rel, pct = need[o]
            if R[s]["religions"].get(rel, 0) < pct:
                fails.append(f"{s} ({o}): {rel} {R[s]['religions'].get(rel, 0)} < {pct}")
    return fails


def castle_zone_matches_holder():
    import me_sides
    t = open(CASTLE, encoding="utf-8").read()
    owners, T = refill_plan.owners(), refill_plan.terrain()
    fails = []
    for prov, main, zone in re.findall(r'"([^"]+)" : \{ main = "([^"]+)", name = "[^"]*", zone = (null|"\w+")', t):
        zone = zone.strip('"')
        o = owners.get(main)
        if o in ("forest", "undead") and zone not in ("null", o):   # null = castles.nut falls back to the holder
            fails.append(f"{prov}: zone {zone} but held by {o}")
        if main in T and me_sides.realm_of_settlement(main) in me_sides.EAST and zone == "forest":
            fails.append(f"{prov}: forest zone east of the Anduin")
    return fails


CHECKS = [garrisons_ownable, creators_match, religion_leads, castle_zone_matches_holder]

if __name__ == "__main__":
    total = 0
    for fn in CHECKS:
        f = fn()
        total += len(f)
        print(("PASS " if not f else f"FAIL ({len(f)}) ") + fn.__name__)
        for x in f[:15]:
            print("   ", x)
    sys.exit(1 if total else 0)
