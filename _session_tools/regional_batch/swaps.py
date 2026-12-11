"""Regional batch Task 4: re-point existing nations' units at better source models (soldier model + armour_ug_models +
cards). Names, stats, ownership, recruit lines: untouched. A swap whose model lacks what the unit needs (a secondary
weapon skeleton, or a mount row of the unit's mount class) is skipped and reported, never forced."""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, os.path.join(HERE, "..", "unit_models"))
import medm_import as mi
from modeldb import parse
from regional_batch import sources
from regional_batch.models import model_name
from regional_batch.mounts import mount_for

REAL_SD = mi.SD
LAST_SKIPPED = []
CARD_DIRS = (("units", "#%s.tga", "commonwealth"), ("units", "#%s.tga", "mercs"),
             ("unit_info", "%s_info.tga", "commonwealth"), ("unit_info", "%s_info.tga", "merc"))


def _mount_class():
    out = {}
    t = open(os.path.join(REAL_SD, "descr_mount.txt"), encoding="latin-1").read()
    for b in re.split(r"(?m)^(?=type\s)", t):
        m = re.match(r"type\s+([^;\r\n]*?)\s*(;|$)", b, re.M)
        c = re.search(r"(?m)^class\s+(\S+)", b)
        if m and c:
            out[m.group(1).strip().lower()] = c.group(1).lower()
    return out


def _span(edu, ty):
    m = re.search(r"(?m)^[ \t]*type[ \t]+%s[ \t]*\r?$" % re.escape(ty), edu)
    if not m:
        return None
    n = re.search(r"\r?\n(?=[ \t]*type[ \t])", edu[m.end():])
    return m.start(), (m.end() + n.start()) if n else len(edu)


def _line(block, key):
    return re.search(r"(?m)^[ \t]*%s[ \t]+[^\r\n]*" % key, block).group(0)


def plan(R, edu):
    del LAST_SKIPPED[:]
    E = {e["name"].lower(): e for e in parse(open(os.path.join(REAL_SD, "unit_models", "battle_models.modeldb"),
                                                  encoding="latin-1", newline="").read())[2]}
    mc = _mount_class()
    out = []
    for nid, v in R["nations"].items():
        for sw in v.get("swaps", []):
            sp = _span(edu, sw["type"])
            if not sp:
                LAST_SKIPPED.append(f"{sw['type']}: not in EDU"); continue
            b = edu[sp[0]:sp[1]]
            r = sources.resolve(sw["src"])
            models = [model_name(sw["src"]["mod"], m, sw["src"]["faction"]) for m in r["models"]]
            if any(m.lower() not in E for m in models):
                LAST_SKIPPED.append(f"{sw['type']}: model not imported"); continue
            levels = re.search(r"(?m)^[ \t]*armour_ug_levels[ \t]+([^;\r\n]*)", b).group(1).split(",")
            final = (models + [models[-1]] * len(levels))[:len(levels)]
            mount = re.search(r"(?m)^[ \t]*mount[ \t]+([^;\r\n]*?)\s*$", b)
            new_mount = mount_for(sw["src"]) if mount else None      # look gate 2026-11-28: the source's own horse
            need = mc.get((new_mount or mount.group(1)).strip().lower(), "horse") if mount else "none"
            sec = re.search(r"(?m)^[ \t]*stat_sec[ \t]+([^\r\n]*)", b).group(1).split(",")
            has_sec = int(sec[0]) > 0 or sec[5].strip() not in ("no", "")
            bad = None
            for m in set(final):
                rows = E[m.lower()]["mounts"]
                row = next((q for q in rows if q["type"].lower() == need), None)
                if row is None:
                    bad = f"model {m} has no '{need}' mount row"
                elif has_sec and not row["sskel"]:
                    bad = f"model {m} has no secondary skeleton"
            if bad:
                LAST_SKIPPED.append(f"{sw['type']}: {bad}"); continue
            sol = _line(b, "soldier")
            ug = _line(b, "armour_ug_models")
            new_sol = re.sub(r"^([ \t]*soldier[ \t]+)[^,]+", lambda m: m.group(1) + final[0], sol)
            new_ug = re.sub(r"^([ \t]*armour_ug_models[ \t]+).*$", lambda m: m.group(1) + ", ".join(final), ug)
            dic = re.search(r"(?m)^[ \t]*dictionary[ \t]+(\S+)", b).group(1)
            rec = {"type": sw["type"], "nation": nid, "dic": dic, "src": sw["src"], "src_dic": r["dic"],
                   "old_soldier": sol, "new_soldier": new_sol, "old_ug": ug, "new_ug": new_ug}
            if new_mount:
                ml = _line(b, "mount")
                rec["old_mount"] = ml
                rec["new_mount"] = re.sub(r"^([ \t]*mount[ \t]+)[^;\r\n]*?([ \t]*(;.*)?)$",
                                          lambda m: m.group(1) + new_mount + m.group(2), ml)
            if sw.get("display"):                              # look gate: shown name only (EDU type stays: save-safe)
                rec["display"] = sw["display"]
            if sw.get("retier"):                               # look gate: the CW-average stats of another tier
                import protectorate_build as pb
                rec["retier"] = sw["retier"]
                st = pb.cw_average(sw["retier"]["role"], sw["retier"]["tier"])
                for key, iv in (("stat_pri", [(0, st["atk"]), (1, st["chg"])]),
                                ("stat_pri_armour", [(0, st["arm"]), (1, st["dfn"])]), ("stat_mental", [(0, st["mor"])])):
                    ln = _line(b, key)
                    rec[f"old_{key}"], rec[f"new_{key}"] = ln, pb._set_nums(ln, iv)
            out.append(rec)
    return out


STAT_KEYS = ("stat_pri", "stat_pri_armour", "stat_mental")


def apply_display(txt, P, reverse=False):
    """export_units.txt: '{dic}<old>' <-> '{dic}<display>' for the renamed units (old name kept in the record)."""
    for sw in P:
        if not sw.get("display"):
            continue
        m = re.search(r"(?m)^\{%s\}([^\r\n]*)" % re.escape(sw["dic"]), txt)
        assert m, sw["dic"]
        if reverse:
            new = sw["old_display"]
        else:
            sw["old_display"] = m.group(1)
            new = sw["display"]
        txt = txt[:m.start(1)] + new + txt[m.end(1):]
    return txt


def _txt_path(root):
    return os.path.join(root, "data", "text", "export_units.txt")


def original_text(root):
    """export_units.txt with our display renames undone."""
    from regional_batch.apply import load_manifest
    t = open(_txt_path(root), encoding="utf-16", newline="").read()
    P = load_manifest(root).get("swaps", {}).get("list", [])
    return apply_display(t, P, reverse=True) if P else t


def apply_text(edu, P, reverse=False):
    for sw in P:
        s, e = _span(edu, sw["type"])
        b = edu[s:e]
        for k in ("soldier", "ug", "mount") + STAT_KEYS:
            if f"old_{k}" not in sw:
                continue
            old, new = sw[f"old_{k}"], sw[f"new_{k}"]
            if reverse:
                old, new = new, old
            assert b.count(old) == 1, (sw["type"], old)
            b = b.replace(old, new)
        edu = edu[:s] + b + edu[e:]
    return edu


def _edu_path(root):
    return os.path.join(root, "data", "export_descr_unit.txt")


def original_edu(root):
    """The EDU with our swaps undone (equal to the file when no swaps are applied)."""
    from regional_batch.apply import load_manifest
    from regional_batch import stats
    edu = stats.original_edu(root)                      # the stats layer sits on top of the swaps: peel it first
    P = load_manifest(root).get("swaps", {}).get("list", [])
    return apply_text(edu, P, reverse=True) if P else edu


def apply(root, dry):
    from regional_batch.apply import load_manifest, save_manifest
    from regional_batch.units import cards_for
    from regional_batch import stats
    restat = bool(load_manifest(root).get("stats")) and not dry
    if restat:
        stats.remove(root)                              # the stats layer sits on top: off now, back on at the end
    if load_manifest(root).get("swaps") and not dry:
        remove(root)
    R = json.load(open(os.path.join(HERE, "rosters.json"), encoding="utf-8"))
    edu = open(_edu_path(root), encoding="latin-1", newline="").read()
    P = plan(R, edu)
    nations = sorted({p["nation"] for p in P})
    msg = f"swapped {len(P)} units in {len(nations)} nations; skipped {len(LAST_SKIPPED)}" + \
          "".join("\n   skip " + s for s in LAST_SKIPPED)
    if dry:
        return msg
    real = os.path.abspath(root) == os.path.abspath(os.path.dirname(REAL_SD))
    bk = os.path.join(REAL_SD, "_backup_regional_batch_2026-11-28", "swaps")
    if real:
        os.makedirs(os.path.join(bk, "cards"), exist_ok=True)
        if not os.path.exists(os.path.join(bk, "export_descr_unit.txt")):
            shutil.copy2(_edu_path(root), bk)
    open(_edu_path(root), "w", encoding="latin-1", newline="").write(apply_text(edu, P))
    if os.path.exists(_txt_path(root)):
        if real and not os.path.exists(os.path.join(bk, "export_units.txt")):
            shutil.copy2(_txt_path(root), bk)
        t = open(_txt_path(root), encoding="utf-16", newline="").read()
        open(_txt_path(root), "w", encoding="utf-16", newline="").write(apply_display(t, P))
        sb = _txt_path(root) + ".strings.bin"
        if os.path.exists(sb):
            os.remove(sb)
    for sw in P:
        uc, ic = cards_for(sw)
        sw["cards"] = []
        for sub, pat, fold in CARD_DIRS:
            src = uc if sub == "units" else ic
            if not src:
                continue
            rel = os.path.join("ui", sub, fold, pat % sw["dic"])
            dst = os.path.join(root, "data", rel)
            keep = None
            if os.path.exists(dst):
                keep = os.path.join("_backup_regional_batch_2026-11-28", "swaps", "cards", sub, fold, pat % sw["dic"])
                kp = os.path.join(root, "data", keep)
                if not os.path.exists(kp):
                    os.makedirs(os.path.dirname(kp), exist_ok=True)
                    shutil.copy2(dst, kp)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
            sw["cards"].append([rel, keep])
    M = load_manifest(root)
    M["swaps"] = {"list": P, "skipped": list(LAST_SKIPPED)}
    save_manifest(root, M)
    if restat:
        msg += "; stats " + stats.apply(root, False)
    return msg


def remove(root):
    from regional_batch.apply import load_manifest, save_manifest
    M = load_manifest(root)
    ms = M.get("swaps")
    if not ms:
        return "nothing to remove"
    if M.get("stats"):                                    # peel the stats layer first (re-apply --stats afterwards)
        from regional_batch import stats
        stats.remove(root)
        M = load_manifest(root)
    edu = open(_edu_path(root), encoding="latin-1", newline="").read()
    open(_edu_path(root), "w", encoding="latin-1", newline="").write(apply_text(edu, ms["list"], reverse=True))
    if os.path.exists(_txt_path(root)) and any(sw.get("display") for sw in ms["list"]):
        t = open(_txt_path(root), encoding="utf-16", newline="").read()
        open(_txt_path(root), "w", encoding="utf-16", newline="").write(apply_display(t, ms["list"], reverse=True))
    for sw in ms["list"]:
        for rel, keep in sw.get("cards", []):
            dst = os.path.join(root, "data", rel)
            if keep and os.path.exists(os.path.join(root, "data", keep)):
                shutil.copy2(os.path.join(root, "data", keep), dst)
            elif os.path.exists(dst):
                os.remove(dst)
    M.pop("swaps")
    save_manifest(root, M)
    return f"restored {len(ms['list'])} units"
