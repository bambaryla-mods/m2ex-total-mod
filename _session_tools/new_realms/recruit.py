"""Recruitment of the two realms, the Commonwealth's cuts and its Eneidain agreement (spec "When and where they are recruited",
"The Commonwealth"). usage: python -m new_realms.recruit [--apply]
EDB, the Commonwealth's ownership of the units it no longer raises, protectorate_data.nut, unit_upgrade_data.nut and the stored
castle lines. Re-runnable. Never re-run castle_keep.py: it would bring old lines back (its store is kept in step anyway).
Then: gen_agreement_data --apply, gen_recruit_filter, gen_army_sort, gen_research_data."""
import json, os, re, sys
from . import common as C
from . import units as U

CW = "commonwealth"
PROT = os.path.join(C.NUT, "protectorate_data.nut")
UPGRADES = os.path.join(C.NUT, "unit_upgrade_data.nut")
STORE = os.path.join(C.ST, "castle_keep_lines.json")
MARK = "; new_realms"
# nations whose place the one Eneidain agreement takes, and the four whose troops went to the new realms
GONE = ["gondor", "lebennin", "lamedon", "amroth", "arthedain", "cardolan", "cascadia", "republic", "yrchstomp", "ondonti_rem"]
ENE, ENE_REGIONS = "eneidain", ["Anorien", "South_Ithilien", "Lossarnach", "Anfalas", "Belfalas", "Bree", "Tharbad"]
# the seven Eneidain units: (first keep level, start, gain, max, faith)
ENE_LINES = {"ene_ref_swordsmen": (2, 1, 0.25, 3, 20), "ene_ref_halberdiers": (2, 1, 0.25, 3, 20), "ene_ref_archers": (2, 1, 0.25, 3, 20),
             "ene_ref_crossbowmen": (2, 1, 0.25, 3, 20), "gun_amroth_rifle": (2, 1, 0.25, 3, 20),
             "ene_ref_lancers": (4, 1, 0.1, 2, 65), "ene_ref_mounted_arquebusiers": (4, 1, 0.1, 2, 65)}

LEVELS = {"barracks": "town_watch town_guard city_watch militia_drill_square militia_barracks army_barracks royal_armoury",
          "castle_barracks": "mustering_hall garrison_quarters drill_square barracks armoury",
          "missiles": "bowyer practice_range archery_range marksmans_range",
          "equestrian": "stables knights_stables barons_stables earls_stables kings_stables",
          "castle_keep": "keep_motte keep_wooden keep_castle keep_fortress keep_citadel"}
LEVELS = {k: v.split() for k, v in LEVELS.items()}
# tier: (start, gain, max, faith, event counter) and the first level of each building that raises it
TIER = {"militia": (2, 0.5, 4, 20, None), "professional": (1, 0.25, 3, 35, "ESC_ANGMAR"), "elite": (1, 0.1, 2, 65, "ESC_SVARTA")}
FIRST = {"barracks": (0, 2, 4), "castle_barracks": (0, 2, 3), "missiles": (0, 1, 2), "equestrian": (0, 1, 2), "castle_keep": (0, 1, 2)}


def unit_class(edu):
    """EDU type -> foot / missile / cavalry"""
    out = {}
    for b in U.blocks(edu.replace("\r\n", "\n"))[1]:
        cat, cls = U.get(b, "category"), U.get(b, "class")
        out[U.typ(b)] = "cavalry" if cat == "cavalry" else "missile" if cls == "missile" else "foot"
    return out


def realm_lines(classes):
    """(building, level) -> [line]"""
    out = {}
    where = {"foot": ("barracks", "castle_barracks"), "missile": ("missiles",), "cavalry": ("equestrian",)}
    for f, tiers in U.ROSTER.items():
        for ti, (tier, us) in enumerate(tiers.items()):
            ini, gain, mx, faith, esc = TIER[tier]
            for u in us:
                for bld in where[classes[u["typ"]]] + ("castle_keep",):
                    for i, lvl in enumerate(LEVELS[bld]):
                        up = i - FIRST[bld][ti]
                        if up < 0:
                            continue
                        g = gain * (1 + 0.1 * min(up, 2)); m = mx + (min(up, 2) if tier == "militia" else 0)
                        cond = f"factions {{ {f}, }}" + (f" and region_religion northmen {faith}" if bld != "castle_keep" else "")
                        cond += f" and event_counter {esc} 1" if esc else ""
                        out.setdefault((bld, lvl), []).append(f'        recruit_pool "{u["typ"]}"  {ini}   {g:.3f}   {m}  0  requires {cond}')
    for u, (first, ini, gain, mx, faith) in ENE_LINES.items():
        for i, lvl in enumerate(LEVELS["castle_keep"]):
            if i >= first:
                out[("castle_keep", lvl)].append(
                    f'        recruit_pool "{u}"  {ini}   {gain * (1 + 0.1 * (i - first)):.3f}   {mx}  0  requires factions {{ {CW}, }} and '
                    f"region_religion polish {faith} and hidden_resource prot_{ENE} and hidden_resource region_full")
    return out


POOL = re.compile(r'^\s*recruit_pool\s+"([^"]+)".*?factions\s*\{([^}]*)\}(.*)$')
# the realms' own units the Commonwealth raises again through a Foreign Legion agreement (legion_nations.py, 2026-12-23):
# those lines and the units' upgrade entries stay
LEGION = re.compile(r"hidden_resource prot_(?:numeriil|sudmerigo)\b")


def edb(t, classes):
    ours = set(U.owner_of())
    lines, eol = t.split("\n"), None
    out, bld, lvl, opened, gone_cw = [], None, None, False, set()
    add = realm_lines(classes); placed = set()
    twins = {u: f for f, us in U.BORROWED.items() for u in us}
    realms = set(U.ROSTER)
    for l in lines:
        s = l.rstrip("\r"); cr = l[len(s):]
        if s.startswith("hidden_resources"):
            toks = s.split()
            if f"prot_{ENE}" not in toks:
                toks[toks.index("prot_gondor")] = f"prot_{ENE}"
            toks = [x for x in toks if x not in {f"prot_{n}" for n in GONE}]
            l = " ".join(toks) + cr
        m = re.match(r"building\s+(\S+)", s)
        if m:
            bld = m.group(1)
        m = re.match(r"^\s{2,8}(\w+)\s+(?:city|castle)\s+requires", s)
        if m:
            lvl = m.group(1)
        m = POOL.match(s)
        if m:
            unit, facs, rest = m.group(1), {x.strip() for x in m.group(2).split(",") if x.strip()}, m.group(3)
            if CW in facs and LEGION.search(rest):
                pass                                                   # a legion line (legion_nations.py)
            elif unit in U.DROPPED or unit in ours or facs <= realms or (unit in U.ENEIDAIN_UNITS and CW in facs):
                continue                                               # ours are written fresh below
            if any(re.search(rf"hidden_resource prot_{n}\b", rest) for n in GONE):
                gone_cw.add(unit)
                continue
        out.append(l)
        if s.strip() == "{" and len(out) > 1 and out[-2].strip() == "capability" and (bld, lvl) in add and (bld, lvl) not in placed:
            placed.add((bld, lvl))
            out += [x + cr for x in add[(bld, lvl)]]
        m = m and m.group(1)
        if m:
            for f, us in U.BORROWED.items():
                src = us.get(m)
                if src and re.search(rf"factions \{{ {src}, \}}", l):
                    out.append(re.sub(rf"factions \{{ {src}, \}}", f"factions {{ {f}, }}", l))
    missing = set(add) - placed
    assert not missing, missing
    from tier_rebalance import edb as TE, table as T                     # levels, pools and refill by the mod's own tier rule
    rows = {u: r for u, r in T.build_live().items() if u in ours or u in U.ENEIDAIN_UNITS}
    return TE.regate("\n".join(out), rows, set(U.ENEIDAIN_UNITS)), gone_cw


def cut_ownership(edu, edb_new, gone_cw):
    """units the Commonwealth raised only through a nation that is gone leave its ownership, when someone else owns them"""
    live = {m.group(1) for m in map(POOL.match, edb_new.split("\n")) if m and CW in m.group(2)}
    nl = "\r\n" if "\r\n" in edu else "\n"
    head, bl = U.blocks(edu.replace("\r\n", "\n")); cut = []
    for i, b in enumerate(bl):
        t = U.typ(b)
        if t in gone_cw and t not in live:
            own = [x.strip() for x in U.get(b, "ownership").split(",") if x.strip()]
            if CW in own and len([x for x in own if x != "slave"]) > 1:
                bl[i] = U.put(b, "ownership", ", ".join(x for x in own if x != CW)); cut.append(t)
            elif CW in own:
                cut.append(t + " (nobody else owns it)")
    return (head + "".join(bl)).replace("\n", nl), cut


def nations(t):
    nl = "\r\n" if "\r\n" in t else "\n"
    t = t.replace("\r\n", "\n")
    new = f'    {ENE} = {{ label = "Eneidain", title = "Eneidain Protectorate", res = "prot_{ENE}", regions = [' \
        + ", ".join(f'"{r}"' for r in ENE_REGIONS) + "] }\n"
    if not re.search(rf"(?m)^    {ENE} = ", t):
        t = re.sub(r"(?m)^(    gondor = \{[^\n]*\n)", lambda m: new + m.group(1), t, count=1)
    t = re.sub(rf"(?m)^    (?:{'|'.join(GONE)}) = \{{[^\n]*\n", "", t)
    t = re.sub(r'(?m)^(    \["[^"]+"\] = )"(?:gondor|lebennin|lamedon|amroth|arthedain|cardolan)"', rf'\1"{ENE}"', t)
    t = re.sub(r'(?m)^    \["[^"]+"\] = "(?:cascadia|republic|yrchstomp|ondonti_rem)",?\n', "", t)
    return t.replace("\n", nl)


MOUNTED = {"ene_ref_lancers", "ene_ref_mounted_arquebusiers"}


def upgrades(t, gone):
    """unit_upgrade_data.nut without the units the Commonwealth no longer raises"""
    key = re.compile(r'^    "([^"]+)" : (?:"([^"]*)")?')
    out, sec = [], None
    for l in t.split("\n"):
        m = re.match(r"^  (\w+) = \{", l)
        if m:
            sec = m.group(1)
        m = key.match(l)
        if m and (m.group(1) in gone or (sec == "next" and m.group(2) in gone)):
            continue
        if m and sec == "family" and re.search(rf'"protectorate:(?:{"|".join(GONE)})"', l) and m.group(1) not in U.ENEIDAIN_UNITS:
            continue                                        # another realm's unit, left over from its old protectorate
        if m and sec == "tier" and m.group(1) in U.ENEIDAIN_UNITS:
            continue                                        # written again below
        if m and sec == "family" and m.group(1) in U.ENEIDAIN_UNITS:
            l = re.sub(r' : "[^"]*"', f' : "protectorate:{ENE}"', l)
        out.append(l)
        if re.match(r"^  tier = \{", l):                      # foot from a castle, riders from a citadel (they had no line before)
            out += [f'    "{u}" : "{"elite" if u in MOUNTED else "prof"}"' + ("\r" if l.endswith("\r") else "") for u in U.ENEIDAIN_UNITS]
    return "\n".join(out)


def main(argv):
    dry = "--apply" not in argv
    if not dry:
        C.game_closed()
    E, t = C.rd(C.EDU), C.rd(C.EDB)
    new, gone_cw = edb(t, unit_class(E)); gone_cw = set(gone_cw) | {"gun_dol_amroth_rifle"}   # Dol Amroth's own, never hired by us
    edu, cut = cut_ownership(E, new, gone_cw)
    gone = set(U.DROPPED) | set(U.owner_of()) | {c for c in cut if "(" not in c}
    gone -= {m.group(1) for m in map(POOL.match, new.split("\n")) if m and CW in m.group(2) and LEGION.search(m.group(3))}
    prot = nations(open(PROT, encoding="utf-8", newline="").read())
    up = upgrades(open(UPGRADES, encoding="utf-8", newline="").read(), gone)
    raw = open(STORE, newline="").read(); store = [r for r in json.loads(raw) if r["unit"] not in gone
                                                   and not any(f"prot_{n} " in r["cond"] + " " for n in GONE)]
    print("recruit lines", t.count("recruit_pool"), "->", new.count("recruit_pool"), "| ownership cut:", len(cut), [c for c in cut if "(" in c])
    print("nations:", len(re.findall(r'(?m)^    \w+ = \{ label', prot)), "| stored lines", len(json.loads(raw)), "->", len(store))
    if dry:
        return new, edu, prot, up
    C.wr(C.EDB, new); C.wr(C.EDU, edu)
    for p, s in ((PROT, prot), (UPGRADES, up), (STORE, json.dumps(store, indent=0).replace("\n", "\r\n" if "\r\n" in raw else "\n"))):
        C.backup(p); open(p, "w", encoding="utf-8", newline="").write(s)
    f = os.path.join(C.HERE, "cut_from_commonwealth.json")
    if cut or not os.path.exists(f):
        json.dump(sorted(set(cut) | set(json.load(open(f)) if os.path.exists(f) else [])), open(f, "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1:])
