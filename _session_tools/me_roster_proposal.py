"""Phase 1/3 first-pass PROPOSAL: what to do with every SS6.3 Middle-earth unit and every DaC EUR unit (planning only).
usage: python me_roster_proposal.py   -> docs/ME_ROSTER_PROPOSAL.md (read-only on both mods)

Per SS6.3 faction:
- recruitable SS6.3 units: Replace (model -> a DaC unit of the same role and a close tier) / Keep (+ reason);
- DaC units: Add as new / Skip (+ reason);
- spawn-only units (no recruit line; DaC general units) go to one table at the end: unique model or copy.
Role = category + weapon (pike, polearm, spear, melee, bow, crossbow, skirmisher, light/heavy/missile/special cav,
monster, siege, gun). Tier = cost third (0 low, 1 mid, 2 high) within the faction's own recruitable units.
Pairing is greedy on score = 3 - 1.5*|tier diff| + shared name words; |tier diff| <= 1."""
import os, re, sys, json, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from me_roster_tables import units, SS, DAC, DACN

OUT = os.path.join(SS, "docs", "ME_ROSTER_PROPOSAL.md")
AMROTH = r"amroth|swan|belfalas|tirith aear|sea-?ward|haven|talon"
ARNOR = r"d[uú]nedain|arthedain|fornost|ann[uú]minas|n[uú]menor|arnor|grey company|troll.?slayer|steelbow|blademaster|armsmen|council|ranger"
ANGMAR_NOT_MEN = r"\borc|troll|warg|gram\b|goblin|snaga|wolf"
LEGO = r"^lego_"                                # DaC's joke models live in _units/lego and are named lego_* (not belegost_*!)
DUERGAR = r"dourhand|belegost|troll|teraig"     # Blue-Crag split: Duergar get these, Scros the goblins/snaga/wolves/iron orcs/Rath
# SS6.3 faction -> list of (DaC faction, filter: None | (regex, keep_if_match))
SOURCES = {
    "gondor": [("sicily", (AMROTH, False))], "amroth": [("sicily", (AMROTH, True))],
    "arnor": [("united", None), ("turks", (ARNOR, True))], "eriador": [("turks", (ARNOR, False))],
    "rohan": [("milan", None)], "dale": [("scotland", None)], "adunaim": [("russia", None)], "harad": [("spain", None)],
    "rhun": [("venice", None)], "thorns": [("byzantium", None)], "dominion": [],
    "rhudaur": [("portugal", (ANGMAR_NOT_MEN, False))],
    "eldar": [("saxons", None)], "galadhrim": [("ireland", None)], "silvan": [("mongols", None)], "norgebor": [("moors", None)],
    "alpenluin": [("hungary", None)], "laconum": [("norway", None)], "uruks": [("england", None)], "yrch": [("france", None)],
    "goblins": [("hre", None)], "ondonti": [("gundabad", None)],
    # new factions (no SS6.3 units yet): full DaC rosters minus the agreed exclusions (user 2026-11-24)
    "lindon": [("denmark", None)], "noldor": [("egypt", None)],
    "scros": [("normans", (DUERGAR, False))], "duergar": [("normans", (DUERGAR, True))],
    "dunland": [("aztecs", None), ("teutonic_order", None)], "variags": [("khand", None)], "anduin": [("timurids", None)],
}
NEW_FACTIONS = {"rhudaur", "lindon", "noldor", "scros", "duergar", "dunland", "variags", "anduin"}
TITLE = {"gondor": "Gondor", "amroth": "Dol Amroth", "arnor": "Arnor", "eriador": "Eriador", "rohan": "Rohan", "dale": "Dale",
         "adunaim": "Adunaim", "harad": "Harad", "rhun": "Rhun", "thorns": "Thorns", "dominion": "Angmar", "eldar": "Eldar",
         "galadhrim": "Galadhrim", "silvan": "Sindar", "norgebor": "Norgebor", "alpenluin": "Altishar-Luin",
         "laconum": "Lacon-Um", "uruks": "Uruks", "yrch": "Yrch", "goblins": "Goblins", "ondonti": "Ondonti",
         "rhudaur": "Rhudaur (NEW faction, working name)", "lindon": "Lindon (NEW faction)",
         "noldor": "Noldor (NEW faction: the evil elves)", "scros": "Scros (NEW faction: Blue-Crag orcs)",
         "duergar": "Duergar (NEW faction: Dourhand dwarves)", "dunland": "Dunland (NEW faction, with Enedwaith)",
         "variags": "Variags (NEW faction)", "anduin": "Anduin Vale (NEW faction, Men only)"}
NOTE = {"eldar": "Only Imladris is proposed: DaC's Lindon and Eregion rosters go to the new Lindon and Noldor factions.",
        "laconum": "Lacon-Um is due to lose its 3 Anduin units (Phase 2); they are still listed here.",
        "dominion": "No DaC source any more: DaC Angmar goes to the new Rhudaur faction (user 2026-11-24). Our Angmar keeps its own roster.",
        "rhudaur": "New faction (user 2026-11-24): gets DaC Angmar's roster, Gondor-level strength. It arrives from the Norwegian mountains "
                   "on turn 450, when the Imperium of Man lands in Judea. DaC Angmar's orc, troll and warg units are skipped (Men only); "
                   "say if Rhudaur should keep them.",
        "lindon": "New faction: DaC Lindon's full roster minus the agreed exclusions. Meant to match other elves in strength but field bigger units at a similar price.",
        "noldor": "New faction (the evil elves): DaC Noldor of Eregion's full roster minus the agreed exclusions. Meant to match other elves but field bigger units.",
        "scros": "New faction: the Blue-Crag goblins, snaga, wolves, iron orcs and Rath. Yrch level, skill over armour.",
        "duergar": "New faction: Blue-Crag's Dourhand dwarves, with Belegost, trolls and Teraig. Meant to be stronger than any other dwarves.",
        "dunland": "New faction: DaC Dunlendings plus DaC Enedwaith. Northmen level.",
        "variags": "New faction: DaC Khand. Northmen level.",
        "anduin": "New faction: DaC Anduin Vale, human units only (bears and other creatures excluded).",
        "ondonti": "FULL REPLACEMENT (user 2026-11-24): every Ondonti unit is dropped, including the human and the mixed human-orc "
                   "regiments, and the whole DaC Gundabad roster comes in. Ondonti become pure orcs, with no reference to humans. "
                   "Their 3 gun units come back with the gun-unit plan.",
        "gondor": "DaC's Gondor roster is split: Dol Amroth / Swan / Belfalas units go to Dol Amroth.",
        "arnor": "DaC Eriador is split: Dunedain / Arthedain / Fornost / Numenor / ranger units go to Arnor, the rest to Eriador."}
GUN = r"arquebus|serpentine|ribault|rocket|bandolet|mortar|rifle|cannon|handgun|musket|\bguns?\b|carronade|fire launcher"
MONSTER = r"troll|\bents?\b|olog|great beast|war ?beast|m[uû]mak|oliphaunt|half-?troll|drake|giant|shapeshifter|skin-?changer|huorn"
SPECIAL_MOUNT = r"warg|wolf|goat|boar|stag|elk|chariot|rhino|m[uû]mak|camel|spider|bear|horror"
STOP = set("of the and a an de du men unit units guard guards warriors i ii iii 2 heavy light elite".split())
norm = lambda t: unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()


def role(u):
    n = norm(u["name"] + " " + u["type"])
    if u["engine"] or u["cat"] == "siege":
        return "gun" if re.search(GUN, n) else "siege"
    if re.search(GUN, n):
        return "gun"
    if re.search(MONSTER, n):
        return "monster"
    if u["cat"] == "cavalry":
        if re.search(SPECIAL_MOUNT, n + " " + norm(u["mount"])):
            return "cav special"
        if u["missile"]:
            return "cav missile"
        return "cav heavy" if u["cls"] == "heavy" or re.search(r"knight|lancer|lance", n) else "cav light"
    if u["missile"] and u["cls"] == "missile":
        m = u["missile"].lower()
        if "bolt" in m or "crossbow" in n:
            return "crossbow"
        if re.search(r"javelin|sling|throw|axe|knife|dart|stone", m + " " + n):
            return "skirmisher"
        return "bow"
    if "long_pike" in u["pri_attr"] or re.search(r"\bpike|phalanx", n):
        return "pike"
    if re.search(r"halberd|glaive|bill|poleax|polearm|nardubaw", n):
        return "polearm"
    if u["cls"] == "spearmen" or re.search(r"\bspear", u["pri_attr"]) or re.search(r"spear|lance", n):
        return "spear"
    return "melee"


def tiers(rows):
    ranked = sorted((u for u in rows if u["role"] not in ("siege", "gun")), key=lambda u: u["cost"])
    for i, u in enumerate(ranked):
        u["tier"] = min(2, i * 3 // max(1, len(ranked)))
    for u in rows:
        u.setdefault("tier", 1)


def beast(u):
    m = re.search(SPECIAL_MOUNT, norm(u["name"] + " " + u["type"] + " " + u["mount"]))
    return {"wolf": "warg"}.get(m.group(0), m.group(0)) if m else ""


def renamed(name, fac):
    """Display name after the user's rename rules (me_roster_overrides.json 'rename')."""
    ov = json.load(open(os.path.join(HERE, "me_roster_overrides.json"), encoding="utf-8"))
    for r in ov.get("rename", []):
        if r["scope"] in ("all", fac):
            name = re.sub(r["pattern"], r["to"], name)
    return name


def words(u):
    return {w for w in re.findall(r"[a-z]+", norm(u["name"])) if w not in STOP and len(w) > 2}


TN = ["low", "mid", "high"]
cell = lambda s: str(s).replace("|", "/")


bare = lambda t: t.split(";")[0].strip()     # DaC EDU types may carry a trailing ;comment
NEW_ORDER = ["lindon", "noldor", "scros", "duergar", "dunland", "variags", "anduin", "rhudaur"]


def build_plan():
    """The approved decisions as a dict (schema: docs/superpowers/plans/2026-11-24-me-plan1-rosters-and-factions.md, Task 0.1)."""
    return _build()[0]


def main():
    P, md = _build()
    open(OUT, "w", encoding="utf-8").write(md)
    if "--json" in sys.argv:
        path = sys.argv[sys.argv.index("--json") + 1]
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        json.dump(P, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("wrote", path)


def _build():
    hidden =json.load(open(os.path.join(HERE, "dac_hide_known.json"))) if os.path.exists(os.path.join(HERE, "dac_hide_known.json")) else {}
    era_over = {t: [re.sub(r"^era \d[ \t]+", "", e).strip() for e in v["era"]] for t, v in hidden.items()}
    from dac_preview import originals            # DaC as it was before any applied custom-battle preview
    ss_all, dac_all = units(SS), units(DAC, era_over, originals())
    mt = json.load(open(os.path.join(HERE, "dac_ss_matches.json"), encoding="utf-8"))
    OV = json.load(open(os.path.join(HERE, "me_roster_overrides.json"), encoding="utf-8"))
    for u in ss_all + dac_all:
        u["role"] = role(u)
    out, spawn, totals = [], [], {"replace": 0, "keep": 0, "new": 0, "skip": 0}
    by_name = {}
    for u in ss_all:
        by_name.setdefault(u["name"], u["type"])
    P = {"factions": {}, "delete_types": sorted(OV.get("delete_ss_units", {})),
         "drop_everywhere": sorted(by_name[n] for n in OV.get("drop_ss_everywhere", {})),
         "full_replace": sorted(OV.get("full_replace", {})), "new_factions": list(NEW_ORDER),
         "keep_everywhere": sorted(OV.get("keep_everywhere", {}))}
    for fac, srcs in SOURCES.items():
        moved = OV.get("ss_to_faction", {})
        ss = [u for u in ss_all if moved.get(u["name"]) == fac or (fac in u["own"] and len(u["own"]) <= 4 and u["name"] not in moved)]
        ovs = OV["ss"].get(fac, {})
        rec = [u for u in ss if u["recruit"] > 0 or u["name"] in ovs]
        tiers(rec)
        dac, seen_model, skips = [], {}, []
        for df, flt in srcs:
            for u in dac_all:
                if df not in u["home"]:
                    continue
                n = norm(u["name"] + " " + u["type"])
                to = next((f for pat, f in OV.get("dac_to_faction", {}).items() if re.search(pat, n)), None)
                if to and to != fac:
                    continue
                if not to and flt and bool(re.search(flt[0], n)) != flt[1]:
                    continue
                why = next((w for pat, w in OV.get("exclude_dac", {}).items() if re.search(pat, n)), None)
                if why:
                    if "garrison" not in n:
                        skips.append((u, why))
                    continue
                if "garrison" in n or re.search(LEGO, norm(u["model"])):
                    if "garrison" not in n:
                        skips.append((u, "joke 'Lego' model"))
                    continue
                if "general_unit" in u["attr"] or re.search(r"bodyguard", n):
                    spawn.append((TITLE[fac], "DaC " + DACN[df], dict(u, name=renamed(u["name"], fac)), "DaC general / bodyguard unit"))
                    continue
                if re.search(r"\bsauron\b|saruman|gandalf|witch-?king|balrog|\bdragon$|smaug", n):
                    skips.append((u, "legend / hero unit"))
                    continue
                if u["role"] == "siege":
                    skips.append((u, "DaC siege engine (we keep ours; crews come with the gun-unit plan)"))
                    continue
                m = mt["dac"].get(u["type"])
                if m:                                    # matches against SS6.3 units being deleted don't count
                    m = dict(m, mesh=[x for x in m["mesh"] if x not in OV.get("delete_ss_units", {})])
                if m and m["mesh"] and fac in NEW_FACTIONS:      # full yoink: keep it, but say who already has the model
                    u = dict(u, shared=", ".join(m["mesh"][:2]))
                elif m and m["mesh"] and fac not in OV.get("full_replace", {}):
                    skips.append((u, "SS6.3 already uses this model (" + ", ".join(m["mesh"][:2]) + ")"))
                    continue
                if u["model"].lower() in seen_model:
                    first = seen_model[u["model"].lower()]
                    skips.append((u, f"duplicate entry `{u['type']}` of {first}" if first == u["name"] else "same model as " + first))
                    continue
                seen_model[u["model"].lower()] = u["name"]
                u["src"] = DACN[df]
                u["src_id"] = df
                dac.append(u)
        tiers(dac)
        # pair
        plan, keep, top, plan_ss = {}, {}, {}, {}
        used_s, used_d = set(), set()
        rn = lambda name: renamed(name, fac)
        forced = {d["type"] for d in dac for pat in OV["dac_new"].get(fac, [])
                  if (re.search(pat[3:], d["type"]) if pat.startswith("re:") else d["type"] == pat)}
        find = lambda ty: next((d for d in dac if d["type"] == ty), None) or next((d for d in dac_all if d["type"] == ty), None)
        for s in rec:                                    # the user's decisions first
            o = ovs.get(s["name"], {})
            dropped = OV.get("drop_ss_everywhere", {}).get(s["name"]) or OV.get("delete_ss_units", {}).get(s["type"])
            if dropped:
                keep[s["type"]] = "DROP: " + dropped
                used_s.add(s["type"])
                continue
            if fac in OV.get("full_replace", {}):
                keep[s["type"]] = "DROP: the faction is replaced by the full DaC roster"
                used_s.add(s["type"])
                continue
            if s["name"] in OV["keep_everywhere"] or "keep" in o:
                keep[s["type"]] = OV["keep_everywhere"].get(s["name"]) or o["keep"]
                used_s.add(s["type"])
            if "replace" in o:
                d = find(o["replace"]); d.setdefault("src", DACN.get((d["home"] or ["?"])[0], "?"))
                plan[s["type"]] = (d, "user"); used_s.add(s["type"]); used_d.add(d["type"])
            if "top_upgrade" in o:
                d = find(o["top_upgrade"]); top[s["type"]] = d; used_d.add(d["type"])
            if "merge_into" in o:
                keep[s["type"]] = f"merged into {o['merge_into']} (this unit's model becomes that unit's clone)"
                used_s.add(s["type"])
            if "clone_from_ss" in o:
                plan_ss[s["type"]] = next(u for u in ss_all if u["name"] == o["clone_from_ss"])
                used_s.add(s["type"])
        pool = [u for u in rec if u["role"] not in ("gun", "siege") and not mt["ss_mesh"].get(u["type"])
                and not mt.get("ss_mesh_only", {}).get(u["type"]) and u["type"] not in used_s]
        key = lambda u: re.sub(r"[^a-z]", "", norm(u["name"]))
        for s in pool:                                   # same display name + same category first, whatever the tier
            d = next((d for d in dac if key(d) == key(s) and d["cat"] == s["cat"] and d["type"] not in used_d and d["type"] not in forced), None)
            if d:
                used_s.add(s["type"]); used_d.add(d["type"])
                plan[s["type"]] = (d, "high (same name)")
        pairs = []
        for s in pool:
            if s["type"] in used_s:
                continue
            for d in dac:
                if d["type"] in used_d or d["type"] in forced or d["role"] != s["role"] or abs(d["tier"] - s["tier"]) > 1:
                    continue
                if s["role"] == "cav special" and beast(s) != beast(d):
                    continue
                ov = len(words(s) & words(d))
                pairs.append((3 - 1.5 * abs(d["tier"] - s["tier"]) + 2 * ov, ov, s["type"], d["type"], s, d))
        for sc, ov, _, _, s, d in sorted(pairs, key=lambda p: (-p[0], p[2], p[3])):
            if s["type"] in used_s or d["type"] in used_d:
                continue
            used_s.add(s["type"]); used_d.add(d["type"])
            conf = "high" if s["tier"] == d["tier"] and ov else "medium" if s["tier"] == d["tier"] else "low"
            plan[s["type"]] = (d, conf)
        L = [f"## {TITLE[fac]} (`{fac}`)", ""]
        if fac in NOTE:
            L += [f"*{NOTE[fac]}*", ""]
        lost = [u for u, fs in OV.get("ownership_drop", {}).items() if fac in fs]
        if lost:
            L += ["**Units this faction loses (user):** " + ", ".join(lost) + ".", ""]
        for r in OV.get("rename", []):
            if r["scope"] == fac:
                L += [f"**Rename rule:** {r['note']}.", ""]
        if fac in OV.get("clone_factions", {}):
            L += ["**Built as clones:** every Replace line here becomes a copy of the SS6.3 unit on the DaC model; the original stays, so both can be compared side by side.", ""]
        L += ["### SS6.3 units", "", "| SS6.3 unit | Role | Tier | Proposal | Confidence | OK? |", "|---|---|---|---|---|---|"]
        for s in rec:
            if s["type"] in keep:
                p, c = (keep[s["type"]] if keep[s["type"]].startswith("DROP") else "Keep: " + keep[s["type"]]), "user"
            elif s["role"] == "gun":
                p, c = "Keep: our gun unit, rebuilt on the new models later (gun-unit plan)", ""
            elif s["role"] == "siege":
                p, c = "Keep (siege engine; crews come with the gun-unit plan)", ""
            elif mt["ss_mesh"].get(s["type"]):
                p, c = "Keep: already on a DaC model, same mesh and texture (" + ", ".join(mt["ss_mesh"][s["type"]][:2]) + ")", ""
            elif mt.get("ss_mesh_only", {}).get(s["type"]):
                p, c = "Keep: already on a DaC mesh with its own texture (" + ", ".join(mt["ss_mesh_only"][s["type"]][:2]) + ")", ""
            elif s["type"] in plan_ss:
                u = plan_ss[s["type"]]
                p, c = f"CLONE with model of SS6.3 **{u['name']}** ({u['model']})", "user"
            elif s["type"] in plan:
                d, c = plan[s["type"]]
                verb = "CLONE with model" if fac in OV.get("clone_factions", {}) else "Replace model"
                p = f"{verb} -> **{rn(d['name'])}** (DaC {d['src']}, `{d['type']}`, {d['model']})"
            else:
                p, c = "Keep: no free DaC unit of this role and tier", ""
            if s["type"] in top:
                p += f"; top armour upgrade -> **{rn(top[s['type']]['name'])}** (`{top[s['type']]['type']}`)"
                c = c or "user"
            if rn(s["name"]) != s["name"]:
                p += f"; rename -> **{rn(s['name'])}**"
            totals["replace" if s["type"] in plan or s["type"] in plan_ss else "keep"] += 1
            L.append(f"| {cell(s['name'])} | {s['role']} | {TN[s['tier']]} | {cell(p)} | {c} | |")
        owner = OV.get("dac_owner", {})
        for d in dac:                                    # a new unit goes to one faction only (model reuse elsewhere is fine)
            if d["type"] not in used_d and owner.get(d["type"], fac) != fac:
                skips.append((d, f"new unit goes to {TITLE[owner[d['type']]]} (user)"))
        new = [d for d in dac if d["type"] not in used_d and owner.get(d["type"], fac) == fac]
        totals["new"] += len(new); totals["skip"] += len(skips)
        clone = fac in OV.get("clone_factions", {})
        P["factions"][fac] = {
            "replace": [{"ss_type": t, "ss_name": next(s["name"] for s in rec if s["type"] == t), "dac_type": bare(d["type"]),
                         "dac_name": d["name"], "clone": clone} for t, (d, _) in plan.items()],
            "clone_ss": [{"ss_type": t, "ss_name": next(s["name"] for s in rec if s["type"] == t), "from_ss_type": u["type"],
                          "from_ss_name": u["name"]} for t, u in plan_ss.items()],
            "top_upgrade": [{"ss_type": t, "ss_name": next(s["name"] for s in rec if s["type"] == t), "dac_type": bare(d["type"]),
                             "dac_name": d["name"]} for t, d in top.items()],
            "rename": [{"ss_type": s["type"], "ss_name": s["name"], "name": rn(s["name"])} for s in ss if rn(s["name"]) != s["name"]],
            "lose": sorted(by_name[n] for n, fs in OV.get("ownership_drop", {}).items() if fac in fs),
            "new": [{"dac_type": bare(d["type"]), "dac_name": d["name"], "name": rn(d["name"]), "role": d["role"],
                     "dac_slot": d["src_id"]} for d in new]}
        L += ["", f"### DaC units to add as new ({len(new)})", "", "| DaC unit | EDU type | Role | Tier | Men | Model | OK? |", "|---|---|---|---|---|---|---|"]
        for d in sorted(new, key=lambda d: (d["role"], d["tier"], d["name"])):
            mdl = d["model"] + (f" (SS6.3 already has this model: {d['shared']})" if d.get("shared") else "")
            L.append(f"| {cell(rn(d['name']))} | {cell(d['type'])} | {d['role']} | {TN[d['tier']]} | {d['men']} | {cell(mdl)} | {'user' if d['type'] in forced else ''} |")
        L += ["", f"### DaC units skipped ({len(skips)})", "", "| DaC unit | Reason |", "|---|---|"]
        for d, why in skips:
            L.append(f"| {cell(rn(d['name']))} | {cell(why)} |")
        out += L + [""]
        recmodels = {u["model"].lower(): u["name"] for u in rec}
        for s in ss:
            if s["recruit"] == 0 and s["name"] not in ovs:
                why = ("DROP (" + OV["drop_ss_everywhere"][s["name"]] + ")" if s["name"] in OV.get("drop_ss_everywhere", {}) else
                       "DROP (faction fully replaced by the DaC roster)" if fac in OV.get("full_replace", {}) else
                       "copy: same model as " + recmodels[s["model"].lower()] if s["model"].lower() in recmodels else "unique model")
                spawn.append((TITLE[fac], "SS6.3", dict(s, name=renamed(s["name"], fac)), why))
    head = ["# Middle-earth roster proposal (2026-11-24, first pass, planning only)", "",
            "Claude's first pass, generated by `_session_tools/me_roster_proposal.py`. Nothing is built. Strike or change any line in the OK? column.",
            "", "How it was decided:",
            "- **Role** = category + weapon (pike, polearm, spear, melee, bow, crossbow, skirmisher, light/heavy/missile/special cavalry, monster, siege, gun).",
            "- **Tier** = low / mid / high third by cost within the faction's own roster (SS6.3 and DaC ranked separately).",
            "- **Replace** pairs an SS6.3 unit with an unused DaC unit of the same role, at most one tier apart; shared name words break ties. "
            "The SS6.3 unit keeps its name, stats and recruitment; only the model moves.",
            "- **Add as new** = every DaC unit left over that SS6.3 doesn't already have. Stats will be put on our scale (about 2x DaC) by role and tier when built.",
            "- **Skipped** = DaC garrison copies (not listed), units on a model SS6.3 already uses, a second unit on the same model, and lore misfits.",
            "- Spawn-only units (bodyguards, named regiments, script units) are in the last section.", "",
            f"Totals: {totals['replace']} SS6.3 units get a DaC model, {totals['keep']} keep theirs, {totals['new']} DaC units proposed as new, "
            f"{totals['skip']} skipped, {len(spawn)} spawn-only units listed at the end.", ""]
    so = OV.get("spawn_only", {})
    dac_sp = [x for x in spawn if x[1] != "SS6.3"]
    ss_drop = [x for x in spawn if x[1] == "SS6.3" and x[3].startswith("DROP")]
    ss_keep = [x for x in spawn if x[1] == "SS6.3" and not x[3].startswith("DROP")]
    S = ["## Spawn-only units (decided, not reviewed one by one)", "",
         f"Rule ({so.get('note', 'user')}):",
         f"- **{len(dac_sp)} DaC general / bodyguard units are dropped** (not imported).",
         f"- **{len(ss_keep)} SS6.3 spawn-only units are kept as they are** (bodyguards, named regiments, script units).",
         f"- **{len(ss_drop)} SS6.3 spawn-only units are dropped** by earlier decisions: "
         + ", ".join(sorted({x[2]['name'] for x in ss_drop})) + ".", ""]
    print("built plan", totals, "spawn", len(spawn))
    return P, "\n".join(head + out + S) + "\n"


if __name__ == "__main__":
    main()
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
