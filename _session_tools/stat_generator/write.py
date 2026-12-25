"""The write step (2026-12-09, docs/superpowers/specs/2026-12-09-stat-generator-write-design.md).

    python -m stat_generator --write [--force]     generated numbers + prices into the unit file and merc costs
    python -m stat_generator --undo [--force]      the frozen baseline values back into the owned fields

Repeatable: today's numbers are frozen in baseline.json at the first write and every run starts from them.
written.json holds exactly what the generator owns in the files now; an owned value that differs from it means
something else changed the file (an old script, a hand edit): write and undo stop unless --force. A value a later
write no longer generates (the unit was left out, a slot emptied) goes back to the baseline in that write, so no
generated number is left behind untracked.

Armour levels: the models and their order are read from the CURRENT file and never changed (the viewer keys its
per-level tags by the list position, `armour@<i>`); only armour_ug_levels is re-spaced.
"""
import datetime, json, os, shutil

from stat_generator import baseline as BL, facts, mercs as MC
from tier_rebalance import edu as E

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(os.path.dirname(HERE))
EDU_PATH = E.EDU_PATH
MERC_PATH = MC.PATH
WRITTEN = os.path.join(HERE, "written.json")
BASELINE = BL.PATH
BACKUP_ROOT = os.path.join(MOD, "data")
BATTLE_MANIFEST = os.path.join(HERE, "battle_manifest.json")
NOTES = os.path.join(HERE, "out", "armour_levels.md")
TOP_LEVEL = 27          # the highest armour level any building grants


def _runs_of(models):
    """[(list position, model)] of each run of the same model (unitlib.tags.level_runs, case ignored)"""
    out = []
    for i, m in enumerate(models):
        if out and out[-1][1].lower() == str(m).lower():
            continue
        out.append((i, m))
    return out


def respace(first, levels, models, runs, per_level, top=TOP_LEVEL):
    """(levels, note): armour_ug_levels for the unit's models as they stand (same length, same order). Each model
    run starts at `first` + the armour it gains over the first run, so the game's own per-level bonus lands it on
    its tags' armour; a model listed again right after itself takes the next levels."""
    if not levels or not models:
        return list(levels), ""
    if len(levels) != len(models):
        return list(levels), "armour_ug_levels and armour_ug_models differ in length: left as is"
    armour = dict(per_level)
    want_runs = [(i, str(m).lower()) for i, m in _runs_of(models)]
    if ([(r["idx"], str(r["model"]).lower()) for r in runs] != want_runs
            or any(r["idx"] not in armour for r in runs)):
        return list(levels), "models and tag levels do not line up: left as is"
    start = levels[0] if first is None else first
    base_arm = armour[runs[0]["idx"]]
    ends = [r["idx"] for r in runs[1:]] + [len(models)]
    out, notes = [], []
    for r, end in zip(runs, ends):
        want = start + armour[r["idx"]] - base_arm
        if out and want <= out[-1]:
            notes.append("bump %s %d -> %d" % (r["model"], want, out[-1] + 1))
            want = out[-1] + 1
        out.append(want)
        for _ in range(r["idx"] + 1, end):      # a model on several levels in a row (common): the next levels, as today
            out.append(out[-1] + 1)
    if out[-1] > top:
        notes.append("squeeze under %d (was %s)" % (top, out))
        for i in range(len(out) - 1, -1, -1):
            out[i] = min(out[i], top - (len(out) - 1 - i))
    return out, "; ".join(notes)


def _numbers(s):
    return {k: s[k] for k in ("men", "hp", "pri_atk", "pri_chg", "sec_atk", "sec_chg", "arm", "dfn", "shd", "mor")}


def _ug(t, b, now, runs, per_level, notes):
    """the unit's new armour_ug_levels, or None to leave the line alone"""
    levels, models = now.get("ug_levels") or [], now.get("ug_models") or []
    if not levels:
        if len(runs) > 1:
            notes.append("%s: no armour_ug_levels line (M2EX armour blocks?): armour levels not re-spaced" % t)
        return None
    first = b["ug_levels"][0] if b.get("ug_levels") else None
    new, note = respace(first, levels, models, runs, per_level)
    if note:
        notes.append("%s: %s" % (t, note))
    return new


def changes(rows, base, rule, cur=None):
    """(unit file changes by type, merc costs by key, notes) for every generated row. Today's numbers come from
    `base` (the frozen baseline), the armour models from `cur` (the unit file as it is now; default `base`)."""
    cur = base["edu"] if cur is None else cur
    edu, notes, repeats = {}, [], 0
    for r in rows:
        s, f, t = r.get("stats"), r["facts"], r["type"]
        b = base["edu"].get(t)
        if not s or not b:
            continue
        c = {"men": s["men"], "hp": s["hp"], "arm": s["arm"], "dfn": s["dfn"], "shd": s["shd"], "mor": s["mor"],
             "disc": s["disc"] or b["disc"]}
        if f.get("pri") or f.get("pri_missile"):
            c.update(pri_atk=s["pri_atk"], pri_chg=s["pri_chg"])
        if f.get("sec") or f.get("sec_missile"):
            c.update(sec_atk=s["sec_atk"], sec_chg=s["sec_chg"])
        if f.get("mount") == "beast":
            c["mount_arm"] = s["mount_arm"]
        c["training"] = s.get("training") or b["training"]      # training.csv spectrum (model.training)
        speed = round((1.0 if b["speed"] is None else b["speed"]) * s["speed"], 3)
        c["speed"] = None if b["speed"] is None and speed == 1.0 else speed
        c.update(rule.price(_numbers(s), f.get("cavalry"), bool(f.get("pri_missile"))))
        if facts.LEGION.match(t):
            c["upkeep"] = 0          # the King's Legion costs no upkeep (legion_upkeep.py, 2026-12-03)
        now = cur.get(t) or b
        ug = _ug(t, b, now, r.get("runs") or [], s["levels"], notes)
        if ug is not None:
            c["ug_levels"] = ug
            if len(r.get("runs") or []) < len(ug):
                repeats += 1
        edu[t] = c
    if repeats:
        notes.append("%d units list a model on several levels in a row: those repeats take the next levels "
                     "(+1 armour each, as today); a bump above can come from them" % repeats)
    merc = {}
    for key, entry in base["mercs"].items():
        unit, cost = entry[0], entry[1]
        ref = entry[2] if len(entry) > 2 else (base["edu"].get(unit) or {}).get("cost", 0)
        if unit in edu and ref > 0:
            merc[key] = int(round(edu[unit]["cost"] * cost / float(ref)))
    return edu, merc, notes


def drift(edu_fields, merc_costs, written):
    """the owned values in the files that differ from what the writes put there"""
    out = []
    for t, fields in (written or {}).get("edu", {}).items():
        now = edu_fields.get(t)
        if now is None:
            continue
        for k, v in fields.items():
            if now.get(k) != v:
                out.append("%s: %s %r -> %r" % (t, k, v, now.get(k)))
    for key, v in (written or {}).get("mercs", {}).items():
        if key in merc_costs and merc_costs[key][1] != v:
            out.append("merc %s: cost %r -> %r" % (key, v, merc_costs[key][1]))
    return out


def _back(base, t, k, now, notes):
    """(True, the baseline value) for owned value k of unit t, or (False, None) when it cannot go back"""
    v = base["edu"][t].get(k)
    if k == "ug_levels" and len(v or []) != len(now[t].get("ug_models") or []):
        notes.append("%s: armour levels not put back: the model list changed since (%d levels frozen, %d models now)"
                     % (t, len(v or []), len(now[t].get("ug_models") or [])))
        return False, None
    return True, v


def restores(written, ch, mch, base, now, mnow):
    """(unit file values, merc costs, notes) that the last write put in but this one no longer generates: they go
    back to the baseline"""
    edu, notes = {}, []
    for t, fields in (written or {}).get("edu", {}).items():
        if t not in now or t not in base["edu"]:
            continue
        for k in fields:
            if k in ch.get(t, {}):
                continue
            ok, v = _back(base, t, k, now, notes)
            if ok:
                edu.setdefault(t, {})[k] = v
    merc = {k: base["mercs"][k][1] for k in (written or {}).get("mercs", {})
            if k not in mch and k in mnow and k in base["mercs"]}
    return edu, merc, notes


def lost_from_baseline(written, base):
    """what the last write changed that the baseline does not hold (baseline.json lost or replaced)"""
    return ([t for t in (written or {}).get("edu", {}) if t not in base["edu"]]
            + ["merc " + k for k in (written or {}).get("mercs", {}) if k not in base["mercs"]])


def _read(path):
    with open(path, "rb") as f:
        return f.read()


def _replace(path, data):
    tmp = path + ".stat_write.tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


def _backup():
    d = os.path.join(BACKUP_ROOT, "_backup_stat_write_" + datetime.datetime.now().strftime("%Y-%m-%d_%H%M%S"))
    os.makedirs(d, exist_ok=True)
    shutil.copy2(EDU_PATH, os.path.join(d, "export_descr_unit.txt"))
    shutil.copy2(MERC_PATH, os.path.join(d, "descr_mercenaries.txt"))
    for p in (WRITTEN, BASELINE):
        if os.path.exists(p):
            shutil.copy2(p, os.path.join(d, os.path.basename(p)))
    return d


def _load_written():
    if not os.path.exists(WRITTEN):
        return None
    with open(WRITTEN, encoding="utf-8") as f:
        return json.load(f)


def _save_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, ensure_ascii=False, sort_keys=True)
    os.replace(tmp, path)


def save_notes(notes, path=None, title="Armour levels"):
    path = path or NOTES
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("# %s\n\n%d notes (re-spacing bumps, repeated models, units left as they are).\n\n" % (title, len(notes))
                + "".join("- %s\n" % n for n in notes))
    return path


def write_block(written, base):
    """why --write would stop before looking at drift ("" = it would not): the viewer's preview shows it (final
    review 2026-12-09). `base` as loaded from baseline.json, before any freeze."""
    if os.path.exists(BATTLE_MANIFEST):
        return ("a stat test battle's temporary numbers are in the unit file: run `python stat_battle.py --remove` "
                "first (a write stops, exit 3)")
    lost = lost_from_baseline(written, base)
    if lost:
        return ("written.json names %d values baseline.json does not hold (was baseline.json lost or replaced? take "
                "it from the newest data/_backup_stat_write_* folder; a write stops, exit 4)" % len(lost))
    return ""


def battle_applied():
    if os.path.exists(BATTLE_MANIFEST):
        print("stopped: the stat test battle's temporary numbers are in the unit file; run "
              "`python stat_battle.py --remove` first")
        return True
    return False


def _merge(a, b):
    out = {t: dict(v) for t, v in a.items()}
    for t, v in b.items():
        out.setdefault(t, {}).update(v)
    return out


def do_write(build, rule, force=False):
    """build(edu_data, base) -> rows; returns an exit code"""
    if battle_applied():
        return 3
    edu, mer = _read(EDU_PATH), _read(MERC_PATH)
    now, mnow = E.read_fields(edu), MC.read_costs(mer)
    written = _load_written()
    base = BL.load(BASELINE)
    lost = lost_from_baseline(written, base)
    if lost:
        print("stopped: written.json names %d values baseline.json does not hold (was baseline.json lost or "
              "replaced? take it from the newest data/_backup_stat_write_* folder): %s" % (len(lost), lost[:10]))
        return 4
    moved = drift(now, mnow, written)
    if moved and not force:
        print("stopped: %d owned values were changed since the last write (rerun with --force to take them over):"
              % len(moved))
        for line in moved[:40]:
            print("  " + line)
        return 2
    added = BL.freeze(base, now, mnow, E.read_raw(edu))
    BL.save(base, BASELINE)                     # before the files change: the baseline must hold today's numbers
    ch, mch, notes = changes(build(edu, base), base, rule, now)
    mch = {k: v for k, v in mch.items() if k in mnow}
    back, mback, bnotes = restores(written, ch, mch, base, now, mnow)
    new_edu = E.write_fields(edu, _merge(ch, back))
    if back:
        new_edu = E.restore_raw(new_edu, {t: base["raw"][t] for t in back if t in base["raw"]})
    new_mer = MC.write_costs(mer, dict(mback, **mch))
    if (new_edu, new_mer) == (edu, mer):
        print("nothing to change")
    else:
        print("backup", _backup())
        _replace(EDU_PATH, new_edu)
        _replace(MERC_PATH, new_mer)
    _save_json(WRITTEN, {"edu": ch, "mercs": mch})
    print("written: %d units, %d merc lines; %d units newly frozen; %d armour level notes"
          % (len(ch), len(mch), len(added), len(notes)))
    if back or mback:
        print("put back to the baseline (no longer generated): %d units, %d merc lines" % (len(back), len(mback)))
        for t in sorted(back)[:20]:
            print("  %s: %s" % (t, ", ".join(sorted(back[t]))))
    if written and added:               # frozen from a file a write already touched: check these by hand
        print("newly frozen since the last write (today's numbers taken from the file as it is):")
        for t in sorted(added):
            print("  %s (speed %s, men %s, cost %s)" % (t, now[t]["speed"], now[t]["men"], now[t]["cost"]))
    for n in (notes + bnotes)[:20]:
        print("  " + n)
    print("all notes:", save_notes(notes + bnotes))
    return 0


def do_undo(force=False):
    if battle_applied():
        return 3
    written = _load_written()
    if not written:
        print("nothing to undo: no written.json")
        return 1
    base = BL.load(BASELINE)
    edu, mer = _read(EDU_PATH), _read(MERC_PATH)
    now, mnow = E.read_fields(edu), MC.read_costs(mer)
    moved = drift(now, mnow, written)
    if moved and not force:
        print("stopped: %d owned values were changed since the last write; undo would overwrite them (rerun with "
              "--force to put the baseline back anyway):" % len(moved))
        for line in moved[:40]:
            print("  " + line)
        return 2
    lost = lost_from_baseline(written, base)
    if lost:
        print("warning: %d written values have no baseline and stay as they are: %s" % (len(lost), lost[:10]))
    ch, notes = {}, []
    for t, fields in written["edu"].items():
        if t not in now or t not in base["edu"]:
            continue
        for k in fields:
            ok, v = _back(base, t, k, now, notes)
            if ok:
                ch.setdefault(t, {})[k] = v
    mch = {k: base["mercs"][k][1] for k in written["mercs"] if k in mnow and k in base["mercs"]}
    new_edu = E.restore_raw(E.write_fields(edu, ch), {t: base["raw"][t] for t in ch if t in base["raw"]})
    print("backup", _backup())
    _replace(EDU_PATH, new_edu)
    _replace(MERC_PATH, MC.write_costs(mer, mch))
    os.remove(WRITTEN)
    print("undone: %d units, %d merc lines back to the baseline" % (len(ch), len(mch)))
    for n in notes:
        print("  " + n)
    return 0
