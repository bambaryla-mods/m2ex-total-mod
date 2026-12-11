"""ME plan 1, Task 1.4: existing units onto DaC models - replacements, Arnor clones, the Gondor top upgrade, renames.
usage: python build_models.py [--dry]           backup: data/_backup_me_models_2026-11-24
Reads me_build/roster_plan.json. A replaced unit keeps every line except `soldier` (model only) and `armour_ug_models`;
the new model list keeps the unit's number of armour levels (padded with the last DaC model / truncated). Arnor lines
become clones `<type> me` (display "<name> (DaC)") next to the untouched originals, with copied recruit lines. Unit and
info cards follow the new look (DaC's card for the DaC model; the SS6.3 card for SS-model clones)."""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dac_import as di
import medm_import as mi
import mount_import as mt
from ep_common import slug

SS = os.path.abspath(os.path.join(HERE, "..", ".."))
SD = os.path.join(SS, "data")
EDU, EDB = os.path.join(SD, "export_descr_unit.txt"), os.path.join(SD, "export_descr_buildings.txt")
TXT = os.path.join(SD, "text", "export_units.txt")
BACKUP = os.path.join(SD, "_backup_me_models_2026-11-24")
PLAN = os.path.join(HERE, "roster_plan.json")
rd = lambda p: open(p, encoding="latin-1", newline="").read()


def baseline_edu():
    """The EDU as it was before this tool ran (its backup), else the live file."""
    bk = os.path.join(BACKUP, "export_descr_unit.txt")
    return rd(bk if os.path.exists(bk) else EDU)


def ss_blocks(text):
    out = {}
    for b in re.split(r"(?=^type\s)", text, flags=re.M):
        m = re.match(r"type\s+(.*?)\s*(;.*)?\r?$", b.split("\n")[0])
        if m:
            out.setdefault(m.group(1), b)
    return out


def _get(b, k):
    m = re.search(rf"(?m)^{k}[ \t]+([^;\r\n]*)", b)
    return m.group(1).strip() if m else ""


def _models(b):
    return [x.strip() for x in _get(b, "armour_ug_models").split(",") if x.strip()]


def _fit(models, n):
    n = max(1, n)
    return (models + [models[-1]] * n)[:n]


def _levels(b):
    return [x.strip() for x in _get(b, "armour_ug_levels").split(",") if x.strip()]


def _n_looks(b):
    """How many look models the unit has room for: its ug models, else its ug levels, else 1."""
    return max(1, len(_models(b)) or len(_levels(b)))


def _set_models(b, models):
    """Put the LOOK models into armour_ug_models. The soldier line is left alone: the engine takes the unit's skeleton
    from it ('skeleton-model'), so it must keep matching the unit's own weapons."""
    if re.search(r"(?m)^armour_ug_models", b):
        return re.sub(r"(?m)^(armour_ug_models[ \t]+)[^\r\n]*", lambda m: m.group(1) + ", ".join(models), b, count=1)
    nl = "\r\n" if "\r\n" in b else "\n"
    add = ("" if _levels(b) else "armour_ug_levels 0" + nl) + "armour_ug_models " + ", ".join(models) + nl
    anchor = re.search(r"(?m)^armour_ug_levels[^\r\n]*\r?\n", b) or re.search(r"(?m)^stat_cost[^\r\n]*\r?\n", b)
    return b[:anchor.end()] + add + b[anchor.end():]


FAMILY_WORDS = (("dwarf", "short"), ("goblin", "short"), ("trollmen", "trollmen"), ("troll", "troll"))


def family(skeleton):
    """Body family of a skeleton; DaC animates its dwarves on goblin skeletons, so both count as 'short'."""
    return next((f for w, f in FAMILY_WORDS if w in skeleton.lower()), "human")


KINDS = [("halberd", "polearm"), ("poleaxe", "polearm"), ("pike", "pike"), ("2h", "two-handed"), ("2swordsman", "dual"),
         ("2sword", "dual"), ("lance", "lance"), ("spear", "spear"), ("crossbow", "crossbow"), ("musket", "gun"),
         ("arquebus", "gun"), ("bow", "bow"), ("javelin", "javelin"), ("pilum", "javelin"), ("sling", "sling"),
         ("sword", "one-handed"), ("axe", "one-handed"), ("mace", "one-handed"), ("knife", "one-handed")]
MISSILE_KINDS = {"bow", "crossbow", "gun", "javelin", "sling"}


def weapon_kind(skeleton):
    """The weapon a soldier skeleton animates (look-check 2026-11-24: Eorling Swordsmen held spears with mace
    animations, Dalesmen sword-and-shield with two-handed ones)."""
    return next((k for w, k in KINDS if w in skeleton.lower()), "?")


def _is_ship(block):
    return bool(re.search(r"(?m)^category[ \t]+ship", block))


def has_elephant_mount(block):
    import engine_rules as er
    return _get(block, "mount").lower() in er.elephant_mounts()


def _needs_secondary(block):
    """The unit has a real secondary weapon (stat_sec attack > 0, not an elephant crew): its soldier model then needs a
    secondary skeleton ('Missing skeleton for secondary weapon in skeleton-model me_merchants', Gondor Cavalry)."""
    sec = [x.strip() for x in _get(block, "stat_sec").split(",")]
    return bool(sec and sec[0].isdigit() and int(sec[0]) > 0) and not has_elephant_mount(block)


def _swap_blocked(orig_block, dac_soldier):
    e = mi.first_entry(di.DAC_MOD, dac_soldier)
    return _needs_secondary(orig_block) and not any(q["sskel"] for q in (e or {}).get("mounts", []))


def soldier_swaps():
    """{ss_type: DaC soldier model} for re-modelled units whose kept skeleton animates another MELEE weapon than the
    DaC look carries: they take DaC's own soldier (skeleton) model, so the animation follows the look. (A missile
    weapon on either side is a mismatches() case: the look is refused instead.) Ships are left alone."""
    P = json.load(open(PLAN, encoding="utf-8"))
    orig = ss_blocks(baseline_edu())
    out = {}
    for f in P["factions"].values():
        for r in f["replace"]:
            if r["clone"] or _is_ship(orig[r["ss_type"]]):
                continue
            d = di.dac_unit(r["dac_type"])
            dsol = _get(d["block"], "soldier").split(",")[0].strip()
            a, b = _soldier_skeleton(SS, orig[r["ss_type"]]), _soldier_skeleton(di.DAC_MOD, d["block"])
            if (a and b and weapon_kind(a) != weapon_kind(b) and not {weapon_kind(a), weapon_kind(b)} & MISSILE_KINDS
                    and not _swap_blocked(orig[r["ss_type"]], dsol)):
                out[r["ss_type"]] = dsol
    return out


def weapon_class(block):
    p = [x.strip() for x in _get(block, "stat_pri").split(",")]
    return "missile" if len(p) > 2 and p[2].lower() != "no" else "melee"


def _soldier_skeleton(mod, block):
    e = mi.first_entry(mod, _get(block, "soldier").split(",")[0].strip())
    q = (e or {}).get("mounts", [])
    return q[0]["pskel"] if q else ""


def mismatches(live=False):
    """Replaced units whose own soldier skeleton (kept, see _set_models) cannot animate the DaC look: a different
    skeleton AND another weapon class (missile/melee) or body family (final-review fix 2026-11-24). live=True: only
    those whose live block still carries DaC's looks. -> [(ss_type, dac_type, reason)]"""
    P = json.load(open(PLAN, encoding="utf-8"))
    orig = ss_blocks(baseline_edu())
    cur = ss_blocks(rd(EDU)) if live else {}
    out = []
    for fac, f in P["factions"].items():
        for r in f["replace"]:
            if r["clone"]:
                continue
            b, d = orig[r["ss_type"]], di.dac_unit(r["dac_type"])
            s1, s2 = _soldier_skeleton(SS, b), _soldier_skeleton(di.DAC_MOD, d["block"])
            if not s1 or not s2 or s1.lower() == s2.lower():
                continue
            why = [f"{k} {a} -> {c}" for k, a, c in (("class", weapon_class(b), weapon_class(d["block"])),
                                                     ("family", family(s1), family(s2))) if a != c]
            k1, k2 = weapon_kind(s1), weapon_kind(s2)
            if k1 != k2 and {k1, k2} & MISSILE_KINDS and not _is_ship(b):     # bow vs javelin, spear vs bow, ...
                why.append(f"weapon {k1} -> {k2}")
            elif k1 != k2 and not _is_ship(b) and _swap_blocked(b, _get(d["block"], "soldier").split(",")[0].strip()):
                why.append(f"weapon {k1} -> {k2}, DaC soldier has no secondary skeleton")
            if live and cur.get(r["ss_type"]) is not None:   # taken over whole (dac_takeover.py): DaC's own skeleton
                dsol = "me_" + slug(_get(d["block"], "soldier").split(",")[0].strip())
                if _get(cur[r["ss_type"]], "soldier").split(",")[0].strip().lower() == dsol.lower():
                    continue
            if why and (not live or _models(cur[r["ss_type"]]) != _models(b)):
                out.append((r["ss_type"], r["dac_type"], ", ".join(why)))
    return sorted(set(out))


def revert_mismatches(dry=False):
    """Put each mismatched unit's original look back: its armour_ug lines and soldier MODEL (from the pre-tool backup;
    a unit refused after a soldier swap, e.g. Gondor Cavalry, had the DaC soldier) and its card files (from this
    tool's backup); every other line of the live block stays as it is."""
    orig, edu = ss_blocks(baseline_edu()), rd(EDU)
    live = ss_blocks(edu)
    for t, dac, why in mismatches(live=True):
        b, o = live[t], orig[t]
        osol = _get(o, "soldier").split(",")[0].strip()
        nb = re.sub(r"(?m)^(soldier[ \t]+)[^,\r\n]+", lambda m: m.group(1) + osol, b, count=1)
        for key in ("armour_ug_levels", "armour_ug_models"):
            line = re.search(rf"(?m)^{key}[ \t][^\r\n]*", o)
            nb = (re.sub(rf"(?m)^{key}[ \t][^\r\n]*", lambda m: line.group(0), nb, count=1) if line
                  else re.sub(rf"(?m)^{key}[ \t][^\r\n]*\r?\n", "", nb, count=1))
        edu = edu.replace(b, nb, 1)
        owners = [x.strip() for x in _get(o, "ownership").split(",") if x.strip()]
        cards = [(p, os.path.join(BACKUP, os.path.relpath(p, SD).replace(os.sep, "__"))) for _, p in _card_targets(_get(o, "dictionary"), owners)]
        cards = [(p, bk) for p, bk in cards if os.path.exists(bk)]
        print(f"revert {t} (was {dac}: {why}); {len(cards)} cards", "(dry)" if dry else "")
        if not dry:
            for p, bk in cards:
                shutil.copy2(bk, p)
    if not dry:
        open(EDU, "w", encoding="latin-1", newline="").write(edu)


def _texts():
    t = open(TXT, encoding="utf-16", newline="").read()
    return {m.group(1): m.group(2) for m in re.finditer(r"(?m)^\{([^}]+)\}([^\r\n]*)", t)}


def _card_targets(dictionary, owners):
    """Existing SS6.3 card files of a unit, per owner faction folder."""
    out = []
    for f in owners:
        for sub, name in (("units", f"#{dictionary}.tga"), ("unit_info", f"{dictionary}_info.tga")):
            d = os.path.join(SD, "ui", sub, f)
            if os.path.isdir(d):
                hit = next((x for x in os.listdir(d) if x.lower() == name.lower()), None)
                if hit:
                    out.append((sub, os.path.join(d, hit)))
    return out


def plan():
    P = json.load(open(PLAN, encoding="utf-8"))
    orig = ss_blocks(baseline_edu())
    texts = _texts()
    facs = mt.factions_all()
    X = {"blocks": {}, "clones": [], "recruit_clones": {}, "text_set": {}, "text_add": [], "entries": [], "files": {},
         "cards": {}, "warnings": []}
    seen = set()

    def looks(dac_type):
        u = di.dac_unit(dac_type)
        entries, files, warns = di.plan_models(dac_type, "me_" + slug(dac_type), facs)
        for e in entries:
            if e["name"] not in seen:
                seen.add(e["name"]); X["entries"].append(e)
        X["files"].update(files); X["warnings"] += warns
        return ["me_" + slug(m) for m in u["look_models"]], u

    def dac_cards(u, dictionary, owners, new_dict=None):
        unit_card, info_card = mi.card_paths(di.DAC_MOD, u["dictionary"], u["slot"])
        for f in owners:
            for sub, src, name in (("units", unit_card, f"#{new_dict or dictionary}.tga"),
                                   ("unit_info", info_card, f"{new_dict or dictionary}_info.tga")):
                d = os.path.join(SD, "ui", sub, f)
                if src and os.path.isdir(d):
                    hit = next((x for x in os.listdir(d) if x.lower() == name.lower()), name)
                    X["cards"][os.path.join(d, hit)] = src

    def clone(src_type, block, models, name_suffix=" (DaC)"):
        dic = _get(block, "dictionary")
        ctype, cdic = f"{src_type} me", f"{dic}_me"
        b = re.sub(r"^type[ \t]+[^\r\n]*", f"type             {ctype}", block, count=1)
        b = re.sub(r"(?m)^(dictionary[ \t]+)\S+", lambda m: m.group(1) + cdic, b, count=1)
        b = _set_models(b, _fit(models, _n_looks(block)))
        X["clones"].append({"source": src_type, "type": ctype, "dictionary": cdic, "block": b})
        X["recruit_clones"][src_type] = ctype
        X["text_add"] += [(cdic, texts.get(dic, src_type) + name_suffix), (cdic + "_descr", texts.get(dic + "_descr", "")),
                          (cdic + "_descr_short", texts.get(dic + "_descr_short", ""))]
        return cdic

    refused = {t for t, _, _ in mismatches()}
    import undead_split                                 # undead units keep their own look (DaC look = Uruk copies)
    refused |= set(undead_split.REMODELLED)
    X["refused"] = sorted(refused)
    swaps = {t: m for t, m in soldier_swaps().items() if t not in refused}
    X["soldier_swaps"] = swaps
    for fac, f in P["factions"].items():
        for r in f["replace"]:
            if r["ss_type"] in refused and not r["clone"]:
                continue                                 # its skeleton cannot animate that DaC look
            b = orig[r["ss_type"]]
            owners = [x.strip() for x in _get(b, "ownership").split(",") if x.strip()]
            models, u = looks(r["dac_type"])
            if r["clone"]:
                cdic = clone(r["ss_type"], b, models)
                dac_cards(u, None, owners, new_dict=cdic)
            else:
                nb = _set_models(b, _fit(models, _n_looks(b)))
                if r["ss_type"] in swaps:                # the animation follows the DaC look: DaC's soldier model
                    sm = swaps[r["ss_type"]]
                    name = "me_" + slug(sm)
                    nb = re.sub(r"(?m)^(soldier[ \t]+)[^,\r\n]+", lambda m: m.group(1) + name, nb, count=1)
                    if name not in seen:
                        seen.add(name)
                        X["entries"].append(di.model_entry(sm, u["slot"], name, facs, X["files"], X["warnings"]))
                X["blocks"][r["ss_type"]] = nb
                dac_cards(u, _get(b, "dictionary"), owners)
        for c in f["clone_ss"]:
            b, src = orig[c["ss_type"]], orig[c["from_ss_type"]]
            owners = [x.strip() for x in _get(b, "ownership").split(",") if x.strip()]
            cdic = clone(c["ss_type"], b, _models(src) or [_get(src, "soldier").split(",")[0].strip()])
            for sub, path in _card_targets(_get(src, "dictionary"), [x.strip() for x in _get(src, "ownership").split(",")]):
                for o in owners:
                    name = f"#{cdic}.tga" if sub == "units" else f"{cdic}_info.tga"
                    if os.path.isdir(os.path.join(SD, "ui", sub, o)):
                        X["cards"][os.path.join(SD, "ui", sub, o, name)] = path
        for t in f["top_upgrade"]:
            models, _ = looks(t["dac_type"])
            b = X["blocks"].get(t["ss_type"], orig[t["ss_type"]])
            ms = _models(b)
            X["blocks"][t["ss_type"]] = _set_models(b, ms[:-1] + [models[0]]) if len(ms) > 1 else _set_models(b, ms + [models[0]])
        for r in f["rename"]:
            X["text_set"][_get(orig[r["ss_type"]], "dictionary")] = r["name"]
    return X


def write_units_text(path, text_set, text_add):
    t = open(path, encoding="utf-16", newline="").read()
    t = re.sub(r"(?m)^\{([^}]+)\}([^\r\n]*)", lambda m: "{" + m.group(1) + "}" + text_set[m.group(1)] if m.group(1) in text_set else m.group(0), t)
    if not t.endswith("\r\n"):
        t += "\r\n"
    t += "".join("{" + k + "}" + v + "\r\n" for k, v in text_add)
    open(path, "w", encoding="utf-16", newline="").write(t)


def _backup(path):
    os.makedirs(BACKUP, exist_ok=True)
    dst = os.path.join(BACKUP, os.path.relpath(path, SD).replace(os.sep, "__"))
    if os.path.basename(path) in ("export_descr_unit.txt",):
        dst = os.path.join(BACKUP, "export_descr_unit.txt")
    if os.path.exists(path) and not os.path.exists(dst):
        shutil.copy2(path, dst)


def apply(dry):
    X = plan()
    edu = rd(EDU)
    live = ss_blocks(edu)
    if any(c["type"] in live for c in X["clones"]):
        raise SystemExit("already applied (clone types exist)")
    have = {e["name"].lower() for e in __import__("modeldb").parse(rd(os.path.join(SD, "unit_models", "battle_models.modeldb")))[2]}
    entries = [e for e in X["entries"] if e["name"].lower() not in have]
    bad = di.dds_problems(X["files"])
    print(f"blocks {len(X['blocks'])}, clones {len(X['clones'])}, renames {len(X['text_set'])}, new models {len(entries)}, "
          f"files {len(X['files'])}, cards {len(X['cards'])}, warnings {len(X['warnings'])}, bad textures {len(bad)}", "(dry)" if dry else "")
    if bad:
        raise SystemExit("bad texture files:\n  " + "\n  ".join(bad[:20]))
    if dry:
        return X
    for p in (EDU, EDB, TXT):
        _backup(p)
    for dst in X["cards"]:
        _backup(dst)
    mi.install(entries, X["files"], BACKUP, False)
    for t, b in X["blocks"].items():
        edu = edu.replace(live[t], b, 1)
    for c in X["clones"]:
        src = ss_blocks(edu)[c["source"]]
        nl = "\r\n" if "\r\n" in src else "\n"
        blk = c["block"] if c["block"].endswith(nl) else c["block"] + nl
        edu = edu.replace(src, src + (nl if not src.endswith(nl + nl) else "") + blk.rstrip("\r\n") + nl + nl, 1)
    open(EDU, "w", encoding="latin-1", newline="").write(edu)
    edb = rd(EDB)
    for src, ct in X["recruit_clones"].items():
        edb = re.sub(rf'(?m)^([ \t]*recruit_pool[ \t]+)"{re.escape(src)}"([^\r\n]*\r?\n)',
                     lambda m: m.group(0) + m.group(1) + f'"{ct}"' + m.group(2), edb)
    open(EDB, "w", encoding="latin-1", newline="").write(edb)
    write_units_text(TXT, X["text_set"], X["text_add"])
    for dst, src in X["cards"].items():
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
    print("applied")
    return X


def repair(dry):
    """Bring already-applied blocks in line with the current plan. Only soldier / armour_ug_levels / armour_ug_models
    lines may differ between a live block and its planned block; anything else is a conflict and stops the repair."""
    X = plan()
    edu = rd(EDU)
    live = ss_blocks(edu)
    model_lines = re.compile(r"^(soldier|armour_ug_levels|armour_ug_models)\s")
    strip = lambda b: [l for l in b.replace("\r\n", "\n").rstrip("\n").split("\n") if not model_lines.match(l)]
    pairs = [(t, b) for t, b in X["blocks"].items()] + [(c["type"], c["block"]) for c in X["clones"]]
    n = 0
    for t, want in pairs:
        cur = live[t]
        if strip(cur) != strip(want):
            raise SystemExit(f"repair: {t} differs outside its model lines; not touching it")
        nl = "\r\n" if "\r\n" in cur else "\n"
        fixed = want.replace("\r\n", "\n").rstrip("\n").replace("\n", nl) + cur[len(cur.rstrip("\r\n")):]
        if fixed != cur:
            edu = edu.replace(cur, fixed, 1)
            n += 1
    print(f"repair: {n} blocks rewritten", "(dry)" if dry else "")
    if not dry:
        _install_new(X)
        open(EDU, "w", encoding="latin-1", newline="").write(edu)


def _install_new(X, dry=False):
    """Install the plan's model entries the modeldb lacks, copying only THEIR files (re-copying the rest would undo
    later fixes such as texture_sizes.py). Returns the new entries."""
    have = {e["name"].lower() for e in __import__("modeldb").parse(rd(os.path.join(SD, "unit_models", "battle_models.modeldb")))[2]}
    new = [e for e in X["entries"] if e["name"].lower() not in have]
    need = {os.path.normcase(p.replace("/", os.sep)) for e in new for p in
            [l for l, _ in e["lods"]] + [x for r in e["tex"] for x in r[1:3] if x] + [x for r in e["att"] for x in r[1:3] if x]}
    files = {s: d for s, d in X["files"].items() if any(os.path.normcase(d).endswith(p) for p in need)}
    print(f"new models {len(new)} ({len(files)} files)", "(dry)" if dry else "")
    if new and not dry:
        bad = di.dds_problems(files)
        if bad:
            raise SystemExit("bad texture files:\n  " + "\n  ".join(bad[:20]))
        mi.install(new, files, BACKUP, False)
    return new


def apply_soldier_swaps(dry):
    """Live: the soldier_swaps units take DaC's soldier model (only their soldier line changes) + its modeldb entry."""
    X = plan()
    edu = rd(EDU)
    live = ss_blocks(edu)
    n = 0
    for t in X["soldier_swaps"]:
        want = re.search(r"(?m)^soldier[ \t]+([^,\r\n]+)", X["blocks"][t]).group(1).strip()
        cur = live[t]
        nb = re.sub(r"(?m)^(soldier[ \t]+)[^,\r\n]+", lambda m: m.group(1) + want, cur, count=1)
        if nb != cur:
            edu = edu.replace(cur, nb, 1)
            n += 1
    print(f"soldier swaps: {n} of {len(X['soldier_swaps'])} units", "(dry)" if dry else "")
    _install_new(X, dry)
    if not dry:
        open(EDU, "w", encoding="latin-1", newline="").write(edu)


if __name__ == "__main__":
    if "--soldier-swaps" in sys.argv:
        apply_soldier_swaps("--dry" in sys.argv)
    elif "--revert-mismatches" in sys.argv:
        revert_mismatches("--dry" in sys.argv)
    elif "--repair" in sys.argv:
        repair("--dry" in sys.argv)
    else:
        apply("--dry" in sys.argv)
