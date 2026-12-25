"""Four more Foreign Legion nations (user 2026-12-23): Lindon, Altishar-Luin (alpenluin), Numeriil and Sudmerigo.
usage: python legion_nations.py [--dry | --apply | --remove]          (game closed; backup data/_backup_legion_nations_2026-12-23/)
  the outposts must be out while it writes: python -m outposts --remove; python legion_nations.py --apply;
  python -m outposts --apply (the same around --remove)

The nations come from me_build/me_prot_roster.py PEOPLES (no realm region: agreements only) and their picks from
prot_trim.py KEEP (one unit per role and tier, one gun, one artillery piece, no bodyguard); everything else of theirs is
in prot_trim_cut.json, so me_prot_roster.roster() gives exactly the picks. castle_keep.py is stale, so the lines are
written here, the way new_realms/recruit.py wrote Eneidain's:
  - EDB: prot_<nation> on the hidden_resources line; Keep lines from the tier's first Keep level (castle_keep.TIER_START)
    up, pools by tier_rebalance.rules.pool_for, faith by tier (FAITH); artillery on the Keep's
    castle, fortress and citadel levels, which the outposts move into foundry_siege;
  - castle_keep_lines.json: one record per Keep unit, so tier_rebalance sees them as regional (rule B);
  - EDU: ', commonwealth' appended to each pick's ownership;
  - unit_upgrade_data.nut: cost, family protectorate:<nation>, tier, next (prot_trim.next_unit), gate;
  - battle_models.modeldb texture and banner rows, cards (me_protectorates helpers);
  - protectorate_data.nut regenerated (protectorate_build), which brings the nations onto the agreement card.
Then: outposts --apply, then gen_agreement_data, gen_recruit_filter, gen_research_data, gen_army_sort and
python -m outposts.classes (each --apply).
--remove takes all of it out again (the PEOPLES, KEEP and cut entries stay: delete them by hand after).
"""
import json, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "me_build"), os.path.join(HERE, "unit_models")]
import me_prot_roster as pr
import prot_trim as PT
import protectorate_build as pb
import me_protectorates as mp
from tier_rebalance import rules as TR, table as TT
from tier_rebalance.edb import _num

MOD = os.path.dirname(HERE)
DATA = os.path.join(MOD, "data")
NUT = os.path.join(MOD, "script", "ss63")
EDB, EDU = os.path.join(DATA, "export_descr_buildings.txt"), os.path.join(DATA, "export_descr_unit.txt")
MDB = os.path.join(DATA, "unit_models", "battle_models.modeldb")
PROT = os.path.join(NUT, "protectorate_data.nut")
UPG = os.path.join(NUT, "unit_upgrade_data.nut")
STORE = os.path.join(HERE, "castle_keep_lines.json")
MAN = os.path.join(HERE, "legion_nations_manifest.json")
BACKUP = os.path.join(DATA, "_backup_legion_nations_2026-12-23")
KEYS = ["lindon", "alpenluin", "numeriil", "sudmerigo"]
CW = "commonwealth"
KEEP_LEVELS = ["keep_motte", "keep_wooden", "keep_castle", "keep_fortress", "keep_citadel"]
TIER_START = {"militia": 0, "prof": 2, "elite": 4, "royal": 4}           # castle_keep.TIER_START
FAITH = {"militia": (20, None), "prof": (20, None), "elite": (80, "ESC_ANGMAR"), "royal": (80, "ESC_ANGMAR")}  # the ME majority
# artillery on the Keep levels the outposts move into foundry_siege (outposts/rules.py KEEP_GUNS), pools as theirs
ARTILLERY = [("keep_castle", 1, 0.25, 2), ("keep_fortress", 1, 0.3, 3), ("keep_citadel", 1, 0.35, 4)]
OUTPOSTS = ";######################## OUTPOSTS (_session_tools/outposts) ########################"
OURS = re.compile(r"factions \{ commonwealth, \}.*hidden_resource prot_(%s)\b" % "|".join(KEYS))


def rd(p, enc="latin-1"):
    with open(p, encoding=enc, newline="") as f:
        return f.read()


def wr(p, s, enc="latin-1"):
    with open(p, "w", encoding=enc, newline="") as f:
        f.write(s)


def picks():
    """[roster unit] of the four nations, checked against prot_trim.KEEP"""
    R = [u for u in pr.roster()["units"] if u["nation_id"] in KEYS]
    for k in KEYS:
        got, want = {u["type"] for u in R if u["nation_id"] == k}, set(PT.KEEP[k])
        assert got == want, (k, sorted(got ^ want))
    return R


def is_artillery(u):
    return u["role"] == "artillery"


# ---------------------------------------------------------------- EDB
def keep_line(t, start, gain, mx, cond):
    return f'        recruit_pool "{t}"  {_num(start)}   {_num(gain)}   {_num(mx)}  0  requires {cond}'


def keep_cond(key, tier, gates="hidden_resource region_full"):
    n, esc = FAITH[tier]
    return (f"factions {{ {CW}, }} and region_religion polish {n}" + (f" and event_counter {esc} 1" if esc else "")
            + f" and hidden_resource prot_{key} and {gates}")


def edb_lines(R, rows):
    """(chain, level) -> [line]"""
    out = {}
    for u in R:
        t, key = u["type"], u["nation_id"]
        if is_artillery(u):
            for lvl, ini, gain, mx in ARTILLERY:
                cond = f"factions {{ {CW}, }} and hidden_resource prot_{key} and hidden_resource region_full"
                out.setdefault(("castle_keep", lvl), []).append(keep_line(t, ini, gain, mx, cond))
            continue
        row = rows[t]
        first = TIER_START[row["tier"]]
        for li in range(first, len(KEEP_LEVELS)):
            start, gain, mx = TR.pool_for(row, li - first)
            out.setdefault(("castle_keep", KEEP_LEVELS[li]), []).append(keep_line(t, start, gain, mx, keep_cond(key, row["tier"])))
    return out


def edb_add(text, add):
    """each level's lines go after its last Commonwealth prot_ line (among the other nations'); the file mixes CRLF and
    LF, so every line keeps its own ending and the new ones take their anchor's"""
    lines = text.splitlines(keepends=True)
    hr = next(i for i, l in enumerate(lines) if l.startswith("hidden_resources"))
    body = lines[hr].rstrip("\r\n")
    toks = body.split()
    lines[hr] = " ".join(toks + [f"prot_{k}" for k in KEYS if f"prot_{k}" not in toks]) + lines[hr][len(body):]
    chain = lvl = None
    last = {}
    for i, l in enumerate(lines):
        m = re.match(r"building\s+(\S+)", l)
        if m:
            chain = m.group(1)
        m = re.match(r"^\s{2,8}(\w+)\s+(?:city|castle)\s+requires", l)
        if m:
            lvl = m.group(1)
        if (chain, lvl) in add and re.match(r'\s*recruit_pool\s+".*factions \{ commonwealth, \}.*hidden_resource prot_', l):
            last[(chain, lvl)] = i
    missing = set(add) - set(last)
    assert not missing, missing
    for key in sorted(last, key=lambda k: -last[k]):                  # bottom-up: indexes above stay valid
        a = lines[last[key]]
        eol = a[len(a.rstrip("\r\n")):] or "\r\n"
        lines[last[key] + 1:last[key] + 1] = [x + eol for x in add[key]]
    return "".join(lines)


def edb_remove(text):
    lines = [l for l in text.splitlines(keepends=True) if not (l.lstrip().startswith("recruit_pool") and OURS.search(l))]
    hr = next(i for i, l in enumerate(lines) if l.startswith("hidden_resources"))
    body = lines[hr].rstrip("\r\n")
    lines[hr] = " ".join(x for x in body.split() if x not in {f"prot_{k}" for k in KEYS}) + lines[hr][len(body):]
    return "".join(lines)


# ---------------------------------------------------------------- EDU
def edu_own(text, types, add):
    want = set(types)
    parts = re.split(r"(\r?\n(?=type\s))", text)
    done = []
    for i, b in enumerate(parts):
        m = re.match(r"type\s+(.*?)\s*(;.*)?\r?$", b.split("\n")[0])
        if not m or m.group(1) not in want:
            continue
        o = re.search(r"(?m)^(ownership[ \t]+)([^\r\n;]*?)([ \t]*(?:;[^\r\n]*)?)(?=\r?$)", b)
        own = [x.strip() for x in o.group(2).split(",") if x.strip()]
        if add and CW not in own:
            own.append(CW)
        elif not add and CW in own:
            own.remove(CW)
        else:
            continue
        parts[i] = b[:o.start(2)] + ", ".join(own) + b[o.end(2):]
        done.append(m.group(1))
    return "".join(parts), done


def recruit_cost(edu, t):
    b = mp._blocks(edu)[t]
    return int(re.search(r"(?m)^stat_cost\s+([^\r\n;]*)", b).group(1).split(",")[1])


# ---------------------------------------------------------------- unit_upgrade_data.nut
def upgrades_add(text, R, rows, edu, edb):
    nl = "\r\n" if "\r\n" in text else "\n"
    text = text.replace("\r\n", "\n")
    adds = {"next": [], "cost": [], "family": [], "gate": [], "tier": []}
    targets = set()
    for u in R:
        t = u["type"]
        tier = "prof" if is_artillery(u) else rows[t]["tier"]
        adds["cost"].append(f'    "{t}" : {recruit_cost(edu, t)}')
        adds["family"].append(f'    "{t}" : "protectorate:{u["nation_id"]}"')
        adds["tier"].append(f'    "{t}" : "{tier}"')
        nxt = None if is_artillery(u) else PT.next_unit(t, rows)
        if nxt:
            adds["next"].append(f'    "{t}" : "{nxt}"')
            targets.add(nxt)
    for t in sorted(targets):
        esc = {tuple(sorted(set(re.findall(r"event_counter (ESC_\w+) 1", l)))) for l in edb.splitlines()
               if l.lstrip().startswith(f'recruit_pool "{t}"') and OURS.search(l)}
        if esc and () not in esc:
            adds["gate"].append(f'    "{t}" : [' + ", ".join("[" + ", ".join(f'"{e}"' for e in x) + "]" for x in sorted(esc)) + "]")
    for sec, ls in adds.items():
        m = re.search(r"(?ms)^  %s = \{\n(.*?)^  \}" % sec, text)
        have = set(re.findall(r'(?m)^    "([^"]+)" : ', m.group(1)))
        ls = [l for l in ls if re.match(r'    "([^"]+)"', l).group(1) not in have]
        text = text[:m.end(1)] + "".join(l + "\n" for l in ls) + text[m.end(1):]
    return text.replace("\n", nl)


def upgrades_remove(text, types):
    nl = "\r\n" if "\r\n" in text else "\n"
    keyre = re.compile(r'^    "([^"]+)" : ')
    out = [l for l in text.replace("\r\n", "\n").split("\n") if not ((m := keyre.match(l)) and m.group(1) in types)]
    return "\n".join(out).replace("\n", nl)


# ---------------------------------------------------------------- store
def store_add(raw, R, rows, classes):
    store = json.loads(raw)
    have = {r["unit"] for r in store}
    for u in R:
        t = u["type"]
        if is_artillery(u) or t in have:
            continue
        row = rows[t]
        start, gain, mx = TR.pool_for(row, 0)
        gates = " and ".join("hidden_resource " + g for g in TR.CW_GATES[row["tier"]])
        store.append({"unit": t, "ini": float(start), "gain": gain, "max": float(mx), "xp": 0,
                      "cond": keep_cond(u["nation_id"], row["tier"], gates), "tier": row["tier"], "chain": classes[t]})
    return json.dumps(store, indent=0).replace("\n", "\r\n" if "\r\n" in raw else "\n")


def store_remove(raw):
    store = [r for r in json.loads(raw) if not re.search(r"hidden_resource prot_(%s)\b" % "|".join(KEYS), r["cond"])]
    return json.dumps(store, indent=0).replace("\n", "\r\n" if "\r\n" in raw else "\n")


def classes_of(edu, types):
    out = {}
    for t in types:
        b = mp._blocks(edu)[t]
        cat = (re.search(r"(?m)^category\s+(\w+)", b) or [0, ""])[1]
        cls = (re.search(r"(?m)^class\s+(\w+)", b) or [0, ""])[1]
        out[t] = "equestrian" if cat == "cavalry" else "missiles" if cls == "missile" else "castle_barracks"
    return out


# ---------------------------------------------------------------- main
def prot_nut():
    P = {"rosters": json.load(open(os.path.join(HERE, "protectorate_rosters.json"), encoding="utf-8"))["nations"]}
    return pb.protectorate_data(P)


def backup(paths):
    os.makedirs(BACKUP, exist_ok=True)
    for p in paths:
        bk = os.path.join(BACKUP, os.path.basename(p))
        if not os.path.exists(bk):
            shutil.copy2(p, bk)


def outposts_out():
    if OUTPOSTS in rd(EDB):
        raise SystemExit("the outposts are installed: python -m outposts --remove first, --apply after")


def apply(write):
    outposts_out()
    if os.path.exists(MAN):
        raise SystemExit("already applied (legion_nations_manifest.json): run --remove first")
    R, rows = picks(), TT.build_live()
    edu0, edb0, db0, upg0, raw0 = rd(EDU), rd(EDB), rd(MDB), rd(UPG, "utf-8"), rd(STORE)
    assert not any(OURS.search(l) for l in edb0.splitlines()), "lines of these nations already in the EDB"
    types = [u["type"] for u in R]
    edu1, owned = edu_own(edu0, types, True)
    edb1 = edb_add(edb0, edb_lines(R, rows))
    upg1 = upgrades_add(upg0, R, rows, edu1, edb1)
    raw1 = store_add(raw0, R, rows, classes_of(edu1, [t for u, t in zip(R, types) if not is_artillery(u)]))
    roster = {"units": R}
    db1, tex = mp.texture_rows(roster, db0, edu1)
    db2, ban = mp.banner_rows(roster, db1, edu1)
    gaps = {m: ts for m, ts in mp.cw_gaps(db2, edu1).items() if set(ts) & set(types)}
    copies, missing, conflicts = mp.card_copies(roster)
    nut = prot_nut()
    per = ", ".join("%s %d" % (k, sum(u["nation_id"] == k for u in R)) for k in KEYS)
    nations = len(re.findall(r"(?m)^    \w+ = \{ label", nut))
    added = edb1.count("recruit_pool") - edb0.count("recruit_pool")
    print(f"units {len(R)} ({per}); ownership +{len(owned)}; recruit lines +{added}; texture rows {len(tex)}, banner rows "
          f"{len(ban)}; cards {len(copies)} (missing {missing}, conflicts {conflicts}); CW gaps {gaps}; nations on the card "
          f"{nations}", "(dry)" if not write else "")
    if gaps or missing or conflicts:
        raise SystemExit("refusing")
    if not write:
        return
    if mp._game_running():
        raise SystemExit("M2EX is running: not writing")
    backup([EDU, EDB, MDB, UPG, STORE, PROT])
    man = {"owned_added": owned, "rows_added": tex, "banner_rows": ban, "cards_copied": [], "cards_replaced": {}}
    for src, dst in copies:
        if os.path.exists(dst):
            bk = os.path.join(BACKUP, "cards", os.path.relpath(dst, DATA))
            os.makedirs(os.path.dirname(bk), exist_ok=True)
            if not os.path.exists(bk):
                shutil.copy2(dst, bk)
            man["cards_replaced"][dst] = bk
        else:
            man["cards_copied"].append(dst)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
    wr(EDU, edu1); wr(EDB, edb1); wr(MDB, db2); wr(UPG, upg1, "utf-8"); wr(STORE, raw1); wr(PROT, nut, "utf-8")
    json.dump(man, open(MAN, "w", encoding="utf-8"), indent=1)
    print("applied; now python -m outposts --apply, then gen_agreement_data, gen_recruit_filter, gen_research_data, gen_army_sort, outposts.classes (--apply)")


def remove():
    if not os.path.exists(MAN):
        raise SystemExit("nothing applied")
    outposts_out()
    if mp._game_running():
        raise SystemExit("M2EX is running: not writing")
    man = json.load(open(MAN, encoding="utf-8"))
    types = {t for k in KEYS for t in PT.KEEP.get(k, [])}
    wr(EDU, edu_own(rd(EDU), man["owned_added"], False)[0])
    wr(EDB, edb_remove(rd(EDB)))
    wr(MDB, mp.revert_modeldb(rd(MDB), man))
    wr(UPG, upgrades_remove(rd(UPG, "utf-8"), types), "utf-8")
    wr(STORE, store_remove(rd(STORE)))
    mp._undo_cards(man)
    t = rd(PROT, "utf-8")
    wr(PROT, re.sub(r"(?m)^    (?:%s) = \{[^\n]*\n" % "|".join(KEYS), "", t), "utf-8")
    os.remove(MAN)
    print("removed; delete the four PEOPLES entries (me_prot_roster.py), their KEEP lists (prot_trim.py) and cuts "
          "(prot_trim_cut.json), then re-run the generators")


if __name__ == "__main__":
    remove() if "--remove" in sys.argv else apply("--apply" in sys.argv)
