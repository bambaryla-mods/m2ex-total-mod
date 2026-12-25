"""Knightly orders, units area (2026-11-29): 100 EDU units ord_<order>_<slot>, their text and cards.
Block = the Commonwealth template of the slot's role and tier (protectorate_build._templates; TESTWUP slots use their own
tw_ block, roster.TEMPLATE_OVERRIDE), stats = ep_common.cw_average(role, tier), men = 60% of the CW template's
(user), ownership commonwealth + slave, no EDB lines (never recruitable: only a won Hunters' mission brings them).
Written between markers at the end of the EDU; text appended to export_units.txt; cards copied to commonwealth + mercs."""
import os, re, shutil
from orders_build.common import SS, SD, EDU, UNITS_TXT, MODDB, rd, wr, backup, load_manifest, save_manifest
from orders_build import roster as RS, models as MD, convert as CV
import medm_import as mi
import protectorate_build as pb
from ep_common import cw_average
from europa_mercs import _set_nums
from modeldb import parse

BEGIN = "; ===== Knightly orders (orders_build, 2026-11-29) ====="
END = "; ===== end of knightly orders ====="
SIZE = 0.6
NL = "\r\n"
TIER_WORD = {"prof": "sergeants", "elite": "knights"}
LIGHT_HORSE = "eorlingas horse"          # the CW militia cavalry's horse: light cavalry rides it (Claude's call)


def dictionary(order_id, slot):
    return f"Ord_{order_id}_{slot}"


def _edu_index(text):
    """model name (lower) -> (type, dictionary) of the first unit using it."""
    out = {}
    for b in re.split(r"\r?\n(?=type\s)", text):
        m = re.match(r"type\s+(.*?)\s*$", b.split("\n")[0])
        if not m or m.group(1).startswith("ord_"):
            continue
        d = re.search(r"(?m)^dictionary\s+(\S+)", b)
        for key in ("soldier", "armour_ug_models"):
            for mm in re.finditer(r"(?m)^%s\s+([^;\r\n]*)" % key, b):
                for x in mm.group(1).split(","):
                    x = x.strip().lower()
                    if x and not x.replace(".", "").isdigit():
                        out.setdefault(x, (m.group(1), d.group(1) if d else None))
    return out


_idx = {}


def _index(mod):
    if mod not in _idx:
        d = SD if mod == "SS6.3" else os.path.join(mi.MODS, mod, "data")   # MODS = UnitLibrary since 2026-12-01
        f = next(x for x in os.listdir(d) if x.startswith("export_descr_unit") and x.endswith(".txt"))
        _idx[mod] = _edu_index(rd(os.path.join(d, f)))
    return _idx[mod]


def _ss_card(dic):
    found = []
    for sub, pat in (("units", "#%s.tga"), ("unit_info", "%s_info.tga")):
        hit = None
        base = os.path.join(SD, "ui", sub)
        for fold in ("commonwealth", "mercs", "merc", "slave"):
            p = os.path.join(base, fold, pat % dic)
            if os.path.exists(p):
                hit = p; break
        found.append(hit)
    return tuple(found)


def card_source(spec, order):
    """(unit card, info card) for a model spec, or (None, None)."""
    if spec[0] == "imp":
        _, mod, entry, row, _c = spec
        hit = _index(mod).get(entry.lower())
        return mi.card_paths(mod, hit[1], row) if hit and hit[1] else (None, None)
    if spec[0] in ("ss", "clone"):
        hit = _index("SS6.3").get(spec[1].lower())
        return _ss_card(hit[1]) if hit and hit[1] else (None, None)
    return (None, None)


def cards_for(order, slot):
    """The slot's own source cards; else the order's knights; else any card the order has."""
    def base(spec):                                   # a weapon swap shows its body (round 2: Hospitallers are all swaps)
        seen = 0
        while spec[0] == "conv" and seen < 5:
            spec = (order["slots"].get(spec[2]) or order.get("bodies", {}).get(spec[2]))[0]
            seen += 1
        return spec
    tries = [base(order["slots"][slot][0])] + order["slots"]["knights"] + [base(order["slots"][s][0]) for s in RS.SLOT_IDS] + \
        [specs[0] for specs in order.get("bodies", {}).values()]
    for spec in tries:
        uc, ic = card_source(spec, order)
        if uc:
            return uc, ic
    return None, None


def _models(order_id, slot, names, conv):
    specs = RS.BY_ID[order_id]["slots"][slot]
    if not any(s[0] == "conv" for s in specs):
        return names[(order_id, slot)]
    own, out = iter(names.get((order_id, slot), [])), []
    for i, s in enumerate(specs):                     # batch 2 (2026-12-03): a swap per level (Santiago knights)
        if s[0] == "conv":
            n = CV.conv_name(order_id, slot, i)
            assert n in conv, f"{n} not installed (run the convert area)"
            out.append(n)
        else:
            out.append(next(own))
    return out


def plan():
    edu = rd(EDU)
    edu_wo = strip(edu)
    T, B = pb._templates(edu_wo)
    names, conv = MD.names(), CV.built()
    E = {e["name"].lower(): e for e in parse(rd(MODDB))[2]}
    units = []
    for o in RS.ALL:                                  # orders + unit sets (Oathkeepers, round 2)
        for slot, suffix, role, tier in RS.SLOTS:
            if slot not in RS.pool_slots(o):          # dropped swordsmen are deleted, not kept (user 2026-11-29)
                continue
            tier = RS.tier(o, slot)                   # all-knight sets: elite everywhere (round 2)
            ty, dic = RS.unit_type(o["id"], slot), dictionary(o["id"], slot)
            tname, tb = T[(role, tier)]
            own = RS.TEMPLATE_OVERRIDE.get((o["id"], slot))
            base = B[own] if own else tb
            men = max(6, round(int(re.search(r"(?m)^soldier\s+[^,]+,\s*(\d+)", tb).group(1)) * SIZE))
            models = _models(o["id"], slot, names, conv)
            lv = re.search(r"(?m)^armour_ug_levels\s+([^;\r\n]*)", base).group(1).split(",")
            final = (models + [models[-1]] * len(lv))[:len(lv)]
            b = base.rstrip("\r\n")
            b = re.sub(r"(?m)^type\s+.*$", f"type             {ty}", b, count=1)
            b = re.sub(r"(?m)^dictionary\s+.*$", f"dictionary       {dic}      ; {RS.display(o, slot)} (knightly order)", b, count=1)
            b = re.sub(r"(?m)^(soldier\s+)[^,]+,\s*\d+", lambda m: f"{m.group(1)}{final[0]}, {men}", b, count=1)
            b = re.sub(r"(?m)^officer\s+[^\r\n]*\r?\n", "", b)
            offs = o.get("officers") or ([o["officer"]] if o.get("officer") else [])   # batch 2: several officers
            if offs:
                b = re.sub(r"(?m)^(soldier\s+[^\r\n]*\r?\n)",
                           lambda m: m.group(1) + "".join(f"officer          {x}{NL}" for x in offs), b, count=1)
            b = re.sub(r"(?m)^ownership\s+.*$", "ownership        commonwealth, slave", b, count=1)
            b = re.sub(r"(?m)^armour_ug_models\s+.*$", "armour_ug_models " + ", ".join(final), b, count=1)
            b = re.sub(r"(?m)^(attributes\s+)([^;\r\n]*)", lambda m: m.group(1) + ", ".join(
                a.strip() for a in m.group(2).split(",") if a.strip() not in ("general_unit", "general_unit_upgrade", "mercenary_unit")), b, count=1)
            pri = (E.get(final[0].lower(), {}).get("mounts") or [{}])[0].get("pskel", "") or ""
            if "pike" in pri.lower() and not re.search(r"(?m)^attributes\s+[^\r\n]*\bpike\b", b):
                b = re.sub(r"(?m)^(attributes\s+)([^;\r\n]*)", lambda m: m.group(1) + m.group(2).rstrip() + ", pike", b, count=1)
            if slot == "lcav" and re.search(r"(?m)^mount\s", b) and not own:
                b = re.sub(r"(?m)^mount\s+[^\r\n]*", f"mount            {LIGHT_HORSE}", b, count=1)
            st = cw_average("cav" if own and slot == "lcav" else role, tier)
            for key, iv in (("stat_pri", [(0, st["atk"]), (1, st["chg"])]),
                            ("stat_pri_armour", [(0, st["arm"]), (1, st["dfn"])] + ([(2, 0)] if slot in RS.NO_SHIELD else [])),
                            ("stat_mental", [(0, st["mor"])])):
                b = re.sub(r"(?m)^%s\s+[^\r\n]*" % key, lambda mm: _set_nums(mm.group(0), iv), b, count=1)
            units.append(dict(type=ty, dic=dic, order=o["id"], slot=slot, tier=tier, role=role, template=own or tname,
                              models=final, men=men, display=RS.display(o, slot), edu=b))
    tail = NL.join(u["edu"] for u in units)
    tail = pb.fix_secondary(tail, E)
    return {"units": units, "edu_block": NL + NL + BEGIN + NL + tail + NL + END + NL}


def strip(edu):
    i = edu.find(BEGIN)
    if i < 0:
        return edu
    j = edu.index(END, i) + len(END)
    while i > 0 and edu[i - 1] in "\r\n":
        i -= 1
    while j < len(edu) and edu[j] in "\r\n":
        j += 1
    # something after our block (another tool appended later): keep one line break between (review 2026-11-29)
    return edu[:i] + (NL if 0 < i and j < len(edu) else "") + edu[j:]


def _strip_text(t, keys):
    """export_units text without our {dic}, {dic_descr}, {dic_descr_short} lines."""
    if not keys:
        return t
    pat = re.compile(r"\{(%s)(_descr|_descr_short)?\}" % "|".join(map(re.escape, sorted(keys))))
    return "".join(l for l in t.splitlines(True) if not pat.match(l))


def text_lines(units):
    out = []
    for u in units:
        o = RS.BY_ID[u["order"]]
        what = {"spear": "spearmen", "sword": "swordsmen", "bow": "bowmen", "lcav": "light horsemen", "gun": "arquebusiers",
                "knights": "knights on horseback", "dism": "knights on foot", "xbow": "knights with the crossbow",
                "twoh": "knights with two-handed weapons", "halb": "knights with the halberd",
                **{x[0]: x[4] for x in o.get("extra", [])}}[u["slot"]]
        if o.get("set"):                              # a unit set, not an order (Oathkeepers, round 2)
            out += [f"{{{u['dic']}}}{u['display']}",
                    f"{{{u['dic']}_descr}}{u['display']}: {what} of {o['title']}. They come when a dying general's last "
                    f"wish is kept, and cannot be recruited.",
                    f"{{{u['dic']}_descr_short}}{what.capitalize()} of {o['title']}, sent for a kept last wish."]
            continue
        out += [f"{{{u['dic']}}}{u['display']}",
                f"{{{u['dic']}_descr}}{u['display']}: {what} of {o['title']}. The Hunters' Order cannot field its own men for "
                f"long, so when one of its hunts is won the orders send their brothers, and {o['title']} answered. They "
                f"cannot be recruited, and the order has only so many to give.\\n\\n{o['trait']}",
                f"{{{u['dic']}_descr_short}}{what.capitalize()} of {o['title']}. {o['trait']}"]
    return out


def apply(dry):
    P = plan()
    msg = f"units {len(P['units'])}"
    if dry:
        return msg + " (dry)"
    backup(EDU, "units"); backup(UNITS_TXT, "units")
    M = load_manifest()
    old = M.get("units", {})
    edu = strip(rd(EDU))                                  # read BEFORE writing (open('w') truncates)
    edu_tail = old.get("edu_tail", edu[len(edu.rstrip("\r\n")):])
    wr(EDU, edu.rstrip("\r\n") + P["edu_block"])
    keys = {u["dic"] for u in P["units"]}
    t = _strip_text(rd(UNITS_TXT, "utf-16"), keys | set(old.get("dics", [])))
    txt_tail = old.get("txt_tail", t[len(t.rstrip("\r\n")):])
    nl = "\r\n" if "\r\n" in t else "\n"
    wr(UNITS_TXT, t.rstrip("\r\n") + nl + nl.join(text_lines(P["units"])) + nl, "utf-16")
    files, nocard = write_cards(P)
    M["units"] = {"types": [u["type"] for u in P["units"]], "dics": sorted(keys), "files": sorted(set(files)), "nocard": nocard,
                  "edu_tail": edu_tail, "txt_tail": txt_tail}
    save_manifest(M)
    return msg + f"; cards {len(set(files))} files, no card for {len(nocard)}"


def write_cards(P):
    """copy every order unit's cards fresh and style the small ones like the other Commonwealth cards: eggshell
    background + weapon badge (card_weapon_icons, user 2026-11-30). Safe to run alone: touches only the card files."""
    files, nocard = [], []
    import card_weapon_icons as cw
    cw.SKEL.update(cw.load_skeletons())
    for u in P["units"]:
        uc, ic = cards_for(RS.BY_ID[u["order"]], u["slot"])
        if not uc:
            nocard.append(u["type"]); continue
        for src, sub, pat in ((uc, "units", "#%s.tga"), (ic, "unit_info", "%s_info.tga")):
            if not src:
                continue
            for fold in ("commonwealth", "mercs" if sub == "units" else "merc"):
                d = os.path.join(SD, "ui", sub, fold, pat % u["dic"])
                os.makedirs(os.path.dirname(d), exist_ok=True)
                # 2026-12-01: a card rendered from the unit's own model (unit_cards/build_cards.py) wins over the copy
                rendered = os.path.join(SS, "_session_tools", "unit_cards", "installed", "data", "ui", sub, fold,
                                        (pat % u["dic"])[:-4] + ".png")
                if sub == "units" and os.path.exists(rendered):
                    from PIL import Image
                    cw.save_card(Image.open(rendered).convert("RGBA"), d)
                else:
                    shutil.copy2(cw.clean_source(src) if sub == "units" else src, d)
                if sub == "units":
                    cw.stamp(d, cw.weapon(u["edu"]), "orders")
                files.append(os.path.relpath(d, SD).replace("\\", "/"))
    return files, nocard


def remove():
    M = load_manifest()
    mu = M.get("units")
    if not mu:
        return "nothing to remove"
    edu = rd(EDU)
    wr(EDU, strip(edu).rstrip("\r\n") + mu.get("edu_tail", NL))
    t = _strip_text(rd(UNITS_TXT, "utf-16"), set(mu["dics"]))
    wr(UNITS_TXT, t.rstrip("\r\n") + mu.get("txt_tail", ""), "utf-16")
    gone = 0
    for rel in mu["files"]:
        p = os.path.join(SD, rel)
        if os.path.exists(p):
            os.remove(p); gone += 1
    M.pop("units")
    save_manifest(M)
    return f"removed {len(mu['types'])} units, {gone} card files"
