"""ME plan 4b Task 1 (rev. 2): which Middle-earth units each Commonwealth protectorate recruits.
Pure data + reads of the live EDU/EDB/text; writes only docs/ME_PROTECTORATE_FIEFS.md (CLI).
- PEOPLES: the 17 peoples (key, demonym label, faction, realm names, fief rule).
- roster(guns_path=GUNS) -> {"units": [U], "excluded": [...]}; nations() -> rows for protectorate_data.nut.
Rules (plan 4b + user answers 2026-11-25): a unit is in a people's roster when the faction owns it and recruits it in the
live EDB; ships, general's-bodyguard units and non-gunpowder siege engines are left out; plan 2's gun units
(guns_built.json) go to their people first; then the fief keyword rules, then DaC source slot (Enedwaith), then the
faction's catch-all fief. Tier = stat tier inside the faction (me_stats.tier_of), no militia floor; artillery = prof.
usage: python me_prot_roster.py"""
import os, re, sys, json, collections
HERE = os.path.dirname(os.path.abspath(__file__))
ST = os.path.abspath(os.path.join(HERE, ".."))
SS = os.path.abspath(os.path.join(ST, ".."))
sys.path[:0] = [ST, HERE]
from me_roster_tables import units
from me_roster_proposal import role as me_role_of
from ep_common import edu_stats
from me_stats import tier_of

GUNS = os.path.join(HERE, "guns_built.json")
OUT_MD = os.path.join(SS, "docs", "ME_PROTECTORATE_FIEFS.md")
REALMS_NUT = os.path.join(SS, "script", "ss63", "realm_data.nut")


def P(key, label, faction, realms, rule=None, legion=False):
    """legion: a Foreign Legion nation only, whose Commonwealth lines legion_nations.py writes (me_protectorates skips it)"""
    return {"key": key, "label": label, "faction": faction, "realms": realms, "rule": rule, "legion": legion}


PEOPLES = [   # labels = demonyms (user 2026-11-25); "Dorwinion" is an internal name, never shown
    P("rohan", "Rohirric", "rohan", ["Kingsland", "Westfold"]),
    P("eriador", "Eriadorian", "eriador", ["The Shire"]),
    P("dale", "Dalish", "dale", ["Dale & Erebor"]),
    P("erebor", "Iron Hills", "norgebor", ["Iron Hills"]),
    P("khazad_dum", "Khazad-dum", "laconum", ["Khazad-dum"]),
    P("dorwinion", "Thornland", "thorns", ["Dorwinion"]),
    P("enedwaith", "Enedwaith", "dunland", ["Enedwaith"], ("dac_slot", "teutonic_order")),
    P("imladris", "Imladris", "eldar", ["Imladris"]),
    P("lorien", "Galadhrim", "galadhrim", ["Lothlorien"]),
    P("woodland", "Woodland", "silvan", ["Northern Mirkwood"]),
    P("anduin", "Anduin Vale", "anduin", ["Anduin Vale"]),
    # Foreign Legion Agreements only (user 2026-12-23): no realm region of their own, their units come from
    # legion_nations.py (Keep lines written there, not by me_protectorates.py)
    P("lindon", "Lindon", "lindon", [], legion=True),
    P("alpenluin", "Altishar-Luin", "alpenluin", [], legion=True),
    P("numeriil", "Numeriilic", "numeriil", [], legion=True),
    P("sudmerigo", "Sudmerigan", "sudmerigo", [], legion=True),
]
# the peoples of Gondor, Arnor and Dol Amroth are one nation since 2026-12-18, with seven units of their own that only the
# Commonwealth raises (new_realms/recruit.py writes them); it is in the nation data, not among the shared rosters
ENEIDAIN = P("eneidain", "Eneidain", None, ["Anorien", "Ithilien", "Lebennin", "Lamedon & Anfalas", "Dol Amroth", "Arthedain", "Cardolan"])
FACTIONS = {p["faction"] for p in PEOPLES}
CW_ROLE = {"melee": "sword", "monster": "sword", "spear": "spear", "pike": "spear", "polearm": "halberd", "bow": "bow",
           "skirmisher": "bow", "crossbow": "xbow", "gun": "gun", "cav light": "cav", "cav heavy": "cav",
           "cav special": "cav", "cav missile": "cav_missile"}
_c = {}


def rd(p, enc="latin-1"):
    return open(p, encoding=enc).read()


def _lenient(b):
    """stats from blocks edu_stats skips ('Arnor Militia': 'stat_pri 2, 3 no, ...', a missing comma)"""
    n = lambda k: [int(x) for x in re.findall(r"\d+", (re.search(r"(?m)^%s\s+([^;\r\n]*)" % k, b) or [0, ""])[1])]
    p, a, m = n("stat_pri"), n("stat_pri_armour"), n("stat_mental")
    return {"atk": p[0], "chg": p[1], "arm": a[0], "dfn": a[1], "mor": m[0]} if len(p) > 1 and len(a) > 1 and m else None


def _survey():
    """{faction: [row]} for every faction a people uses: each unit it owns and recruits in the live EDB"""
    if "rows" in _c:
        return _c["rows"]
    edb = rd(os.path.join(SS, "data", "export_descr_buildings.txt"))
    rec = collections.defaultdict(set)
    for m in re.finditer(r'(?m)^\s*recruit_pool\s+"([^"]+)"[^\r\n]*?factions\s*\{([^}]*)\}', edb):
        rec[m.group(1)] |= {x.strip() for x in m.group(2).split(",") if x.strip()}
    edu = rd(os.path.join(SS, "data", "export_descr_unit.txt"))
    blocks = {re.match(r"type\s+(.*?)\s*$", b.split("\n")[0]).group(1): b
              for b in re.split(r"\r?\n(?=type\s)", edu) if b.startswith("type")}
    st = edu_stats()
    U = {u["type"]: u for u in units(SS)}
    out = {}
    for f in dict.fromkeys(p["faction"] for p in PEOPLES):
        rows = []
        for t, u in U.items():
            if f not in u["own"] or f not in rec.get(t, ()):
                continue
            b = blocks[t]
            attrs = (re.search(r"(?m)^attributes\s+([^;\r\n]*)", b) or [0, ""])[1]
            home = next((o for o in u["own"] if o in FACTIONS and o in rec.get(t, ())), f)
            if home != f:                            # shared by two peoples' factions (Athala Rangers: dale, thorns)
                continue                             # -> only its first owner's people offers it
            rows.append({"type": t, "name": u["name"], "me_role": me_role_of(u), "cat": u["cat"],
                         "general_unit": "general_unit" in attrs, "stats": st.get(t) or _lenient(b),
                         "dic": (re.search(r"(?m)^dictionary\s+([^;\s]+)", b) or [0, ""])[1], "faction": f})
        out[f] = rows
    _c["rows"] = out
    _c["peers"] = {f: [r["stats"] for r in rows if r["stats"] and r["me_role"] not in ("siege", "gun") and r["cat"] != "ship"]
                   for f, rows in out.items()}
    return out


def stat_tier(u):
    _survey()
    return tier_of(u["stats"], _c["peers"][u["faction"]])


with open(os.path.join(ST, "prot_trim_cut.json"), encoding="utf-8") as _f:      # limited rosters (user 2026-12-18, prot_trim.py)
    CUT = {t for ts in json.load(_f).values() for t in ts}
# units that joined a people's faction after the protectorates were built; user 2026-12-18: "i'd rather delete than add"
NOT_GIVEN = {"me_numenorean_marksmen", "me_pharazim_swordmasters", "gun_dol_amroth_rifle", "me_alqualonde_accursed",
             "me_woodland_realm_axemen", "Avari Shadows", "Avari Spearmen", "Avari Warriors", "Moriquendi Sentinels"}


def _excluded(r):
    if r["cat"] == "ship":
        return "ship"
    if r["general_unit"] or r["type"].lower().endswith(" bg"):
        return "general's bodyguard unit"
    if r["cat"] == "siege" and r["me_role"] != "gun":
        return "non-gunpowder siege engine"
    if r["faction"] == "eriador" and re.search("cardolan|tharbad", (r["name"] + " " + r["type"]).lower()):
        return "Cardolan's: part of the one Eneidain nation since 2026-12-18"
    if r["type"] in CUT or r["type"] in NOT_GIVEN:
        return "limited Commonwealth roster: one unit per role and tier (2026-12-18)"
    return None


def roster(guns_path=GUNS):
    S = _survey()
    RP = json.load(open(os.path.join(HERE, "roster_plan.json"), encoding="utf-8"))
    slot = {(f, n["name"]): n.get("dac_slot") for f, v in RP["factions"].items() for n in v.get("new", [])}
    guns = json.load(open(guns_path, encoding="utf-8")) if guns_path and os.path.exists(guns_path) else {}
    gun_of = {t: k for k, ts in guns.items() for t in ts}
    keys = {p["key"]: p for p in PEOPLES}
    units_, excl = [], []
    for fac in dict.fromkeys(p["faction"] for p in PEOPLES):
        fiefs = [p for p in PEOPLES if p["faction"] == fac]
        for r in sorted(S[fac], key=lambda r: r["name"]):
            why = _excluded(r)
            if why:
                excl.append({"type": r["type"], "name": r["name"], "faction": fac, "why": why}); continue
            hay = (r["name"] + " " + r["type"]).lower()
            hit = keys.get(gun_of.get(r["type"])) if gun_of.get(r["type"]) in keys else None
            hit = hit or next((p for p in fiefs if p["rule"] and p["rule"][0] == "kw" and re.search(p["rule"][1], hay)), None)
            hit = hit or next((p for p in fiefs if p["rule"] and p["rule"][0] == "dac_slot"
                               and slot.get((fac, r["name"])) == p["rule"][1]), None)
            hit = hit or next((p for p in fiefs if p["rule"] is None), None)
            if hit is None:
                excl.append({"type": r["type"], "name": r["name"], "faction": fac,
                             "why": "not this people's unit (the protectorate takes only its own units)"}); continue
            artillery = r["cat"] == "siege" and r["me_role"] == "gun"
            role = "artillery" if artillery else CW_ROLE[r["me_role"]]
            u = {"type": r["type"], "name": r["name"], "faction": fac, "nation_id": hit["key"], "me_role": r["me_role"],
                 "role": role, "dic": r["dic"], "cat": r["cat"], "stats": r["stats"]}
            u["tier"] = "prof" if artillery else stat_tier(u)
            units_.append(u)
    return {"units": units_, "excluded": excl}


def _realm_ids():
    t = rd(REALMS_NUT, "utf-8")
    out = collections.defaultdict(list)
    for m in re.finditer(r'\{ id = "([^"]+)", name = "([^"]+)"', t):
        out[m.group(2)].append(m.group(1))
    return out


def nations():
    ids = _realm_ids()
    out = []
    for p in [ENEIDAIN] + PEOPLES:
        regs = []
        for name in p["realms"]:
            assert len(ids[name]) == 1, (name, ids[name])
            regs.append(ids[name][0])
        out.append({"id": p["key"], "label": p["label"], "title": f"{p['label']} Protectorate", "res": f"prot_{p['key']}",
                    "regions": regs})
    return out


def fief_markdown(R):
    md = ["# Middle-earth protectorates: per-fief unit lists", "",
          "Generated by `_session_tools/me_build/me_prot_roster.py` (plan 4b) from the live EDU/EDB. A unit is listed when "
          "its faction owns and recruits it; tier = its stat tier inside its faction (artillery = professional). The CW "
          "gates follow the tier (militia `cw_mil`; professional `region_full` + `region_noncap`; elite `region_full` + `region_cap`).", ""]
    by = collections.defaultdict(list)
    for u in R["units"]:
        by[u["nation_id"]].append(u)
    for p in PEOPLES:
        us = by[p["key"]]
        c = collections.Counter(u["tier"] for u in us)
        md += [f"## {p['label']} (`prot_{p['key']}`, faction `{p['faction']}`, realm(s): {', '.join(p['realms'])})", "",
               f"{len(us)} units: militia {c['militia']}, professional {c['prof']}, elite {c['elite']}", "",
               "| Unit (shown as) | EDU type | Role | Tier |", "|---|---|---|---|"]
        md += [f"| {u['name']} | `{u['type']}` | {u['role']} | {u['tier']} |" for u in sorted(us, key=lambda u: (u["tier"], u["name"]))]
        md.append("")
    md += ["## Left out", "", "| Faction | Unit (shown as) | EDU type | Why |", "|---|---|---|---|"]
    md += [f"| {e['faction']} | {e['name']} | `{e['type']}` | {e['why']} |" for e in R["excluded"]]
    md += ["", f"Total: {len(R['units'])} units across {len(PEOPLES)} peoples."]
    return "\n".join(md) + "\n"


if __name__ == "__main__":
    R = roster()
    open(OUT_MD, "w", encoding="utf-8").write(fief_markdown(R))
    print("units", len(R["units"]), dict(collections.Counter(u["nation_id"] for u in R["units"])))
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
